extends Node

## Multi-voice 1940s mechanical/industrial WAV audio controller (docs/12, Milestone 9).
## Loads all 14 procedural .wav assets from res://assets/audio/, configures AudioServer buses
## (Master / Ambience / SFX / UI) with real ducking, zoom-scaled ambience, and dirty-flag mixing,
## and dispatches cues 1..12 across a 4-voice SFX pool without speeding up pitch at 2x/4x.

const AMB_WIND_PATH: String = "res://assets/audio/amb_arctic_wind_loop.wav"
const AMB_CITY_PATH: String = "res://assets/audio/amb_diesel_city_loop.wav"
const CUE_PATHS: Dictionary = {
	1: "res://assets/audio/sfx_shift_whistle_day.wav",
	2: "res://assets/audio/sfx_shift_whistle_night.wav",
	3: "res://assets/audio/sfx_morse_blizzard.wav",
	4: "res://assets/audio/sfx_cold_crank_stall.wav",
	5: "res://assets/audio/sfx_radar_ping.wav",
	6: "res://assets/audio/sfx_alarm_siren.wav",
	7: "res://assets/audio/sfx_gunfire_burst.wav",
	8: "res://assets/audio/sfx_building_collapse.wav",
	9: "res://assets/audio/sfx_chemical_explosion.wav",
	10: "res://assets/audio/sfx_ui_switch.wav",
	11: "res://assets/audio/sfx_cannon_artillery.wav",
	12: "res://assets/audio/sfx_train_horn.wav",
}
const SFX_VOICE_COUNT: int = 4
const BUS_MASTER: String = "Master"
const BUS_AMBIENCE: String = "Ambience"
const BUS_SFX: String = "SFX"
const BUS_UI: String = "UI"

var _is_headless: bool = false
var _paused: bool = false
var _blizzard_level: float = 0.0
var _zoom_t: float = 0.25
var _master_db: float = -10.0
var _ambience_scale: float = 1.0
var _sfx_scale: float = 1.0
var _mix_dirty: bool = true
var _duck_timer: float = 0.0
var _amb_bus_idx: int = -1
var _sfx_bus_idx: int = -1
var _ui_bus_idx: int = -1

var _amb_streams: Dictionary = {}
var _cue_streams: Dictionary = {}
var _loaded_sample_count: int = 0

var _wind_player: AudioStreamPlayer = null
var _city_player: AudioStreamPlayer = null
var _sfx_pool: Array[AudioStreamPlayer] = []
var _next_voice: int = 0


func _ready() -> void:
	_is_headless = DisplayServer.get_name() == "headless"
	_ensure_audio_buses()
	_load_all_samples()
	if _is_headless:
		return

	_wind_player = AudioStreamPlayer.new()
	_wind_player.bus = BUS_AMBIENCE
	var wind_stream: AudioStream = _amb_streams.get("amb_wind") as AudioStream
	if wind_stream != null:
		_wind_player.stream = wind_stream
	add_child(_wind_player)
	if wind_stream != null:
		_wind_player.play()

	_city_player = AudioStreamPlayer.new()
	_city_player.bus = BUS_AMBIENCE
	var city_stream: AudioStream = _amb_streams.get("amb_city") as AudioStream
	if city_stream != null:
		_city_player.stream = city_stream
	add_child(_city_player)
	if city_stream != null:
		_city_player.play()

	for _i in range(SFX_VOICE_COUNT):
		var vp := AudioStreamPlayer.new()
		vp.bus = BUS_SFX
		vp.pitch_scale = 1.0
		add_child(vp)
		_sfx_pool.append(vp)

	_mix_dirty = true
	_apply_ambience_mix()


func _ensure_audio_buses() -> void:
	_amb_bus_idx = _ensure_bus(BUS_AMBIENCE)
	_sfx_bus_idx = _ensure_bus(BUS_SFX)
	_ui_bus_idx = _ensure_bus(BUS_UI)


func _ensure_bus(bus_name: String) -> int:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx >= 0:
		return idx
	idx = AudioServer.bus_count
	AudioServer.add_bus(idx)
	AudioServer.set_bus_name(idx, bus_name)
	AudioServer.set_bus_send(idx, BUS_MASTER)
	return idx


func _load_all_samples() -> void:
	_amb_streams.clear()
	_cue_streams.clear()
	_loaded_sample_count = 0

	var wind_res: AudioStream = _load_wav(AMB_WIND_PATH, true)
	if wind_res != null:
		_amb_streams["amb_wind"] = wind_res
		_loaded_sample_count += 1

	var city_res: AudioStream = _load_wav(AMB_CITY_PATH, true)
	if city_res != null:
		_amb_streams["amb_city"] = city_res
		_loaded_sample_count += 1

	for cue_key in CUE_PATHS.keys():
		var path: String = str(CUE_PATHS[cue_key])
		var s: AudioStream = _load_wav(path, false)
		if s != null:
			_cue_streams[int(cue_key)] = s
			_loaded_sample_count += 1


func _load_wav(path: String, enable_loop: bool) -> AudioStream:
	if not ResourceLoader.exists(path):
		return null
	var res: Resource = load(path)
	if res == null or not (res is AudioStream):
		return null
	if enable_loop and res is AudioStreamWAV:
		var wav := res as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		# Use decoded length * mix_rate (works identically for QOA-compressed and PCM WAVs; data.size()/2 truncates QOA ~80%!)
		wav.loop_end = maxi(0, int(round(wav.get_length() * float(wav.mix_rate))))
	return res as AudioStream


func get_loaded_sample_count() -> int:
	return _loaded_sample_count


func set_state(is_paused: bool, climate_tier: int) -> void:
	var new_blizzard := clampf(float(climate_tier - 1) / 3.0, 0.0, 1.0)
	if is_paused == _paused and absf(new_blizzard - _blizzard_level) < 0.0001:
		return
	_paused = is_paused
	_blizzard_level = new_blizzard
	_mix_dirty = true
	if not _is_headless:
		_apply_ambience_mix()


func set_zoom(zoom_t: float) -> void:
	var clamped := clampf(zoom_t, 0.0, 1.0)
	if absf(clamped - _zoom_t) < 0.002:
		return
	_zoom_t = clamped
	_mix_dirty = true


func set_volumes(master_db: float, ambience_scale: float, sfx_scale: float) -> void:
	var m := clampf(master_db, -48.0, 0.0)
	var a := clampf(ambience_scale, 0.0, 1.5)
	var s := clampf(sfx_scale, 0.0, 1.5)
	if absf(m - _master_db) < 0.001 and absf(a - _ambience_scale) < 0.001 and absf(s - _sfx_scale) < 0.001:
		return
	_master_db = m
	_ambience_scale = a
	_sfx_scale = s
	_mix_dirty = true
	if not _is_headless:
		_apply_ambience_mix()


func trigger_cue(cue_kind: int) -> void:
	if _is_headless or cue_kind <= 0:
		return
	var stream: AudioStream = _cue_streams.get(cue_kind) as AudioStream
	if stream == null or _sfx_pool.is_empty():
		return
	# Never speed up pitch on 2x/4x; keep real-time 1940s mechanical durations intact (docs/12 §4).
	var voice: AudioStreamPlayer = _sfx_pool[_next_voice]
	_next_voice = (_next_voice + 1) % _sfx_pool.size()
	var is_ui := cue_kind == 10
	voice.bus = BUS_UI if is_ui else BUS_SFX
	var pause_duck: float = 1.0 if is_ui else (0.35 if _paused else 1.0)
	var linear_gain: float = clampf(_sfx_scale * pause_duck, 0.0001, 2.0)
	voice.stream = stream
	voice.pitch_scale = 1.0
	voice.volume_db = clampf(linear_to_db(linear_gain), -60.0, 0.0)
	voice.play()

	if cue_kind in [6, 8, 9, 11]:
		_duck_timer = 0.85
		_mix_dirty = true


func _process(delta: float) -> void:
	if _is_headless:
		return
	if _duck_timer > 0.0:
		_duck_timer = maxf(0.0, _duck_timer - delta)
		_mix_dirty = true
	if _mix_dirty:
		_apply_ambience_mix()


func _apply_ambience_mix() -> void:
	_mix_dirty = false
	var master_idx := AudioServer.get_bus_index(BUS_MASTER)
	if master_idx >= 0:
		AudioServer.set_bus_volume_db(master_idx, _master_db)
	if _amb_bus_idx >= 0:
		var duck_db := -6.0 if _paused else (-4.5 * clampf(_duck_timer / 0.85, 0.0, 1.0))
		AudioServer.set_bus_volume_db(_amb_bus_idx, duck_db)
	if _sfx_bus_idx >= 0:
		AudioServer.set_bus_volume_db(_sfx_bus_idx, 0.0)
	if _ui_bus_idx >= 0:
		AudioServer.set_bus_volume_db(_ui_bus_idx, 0.0)

	# Zoom-scaled ambience: high altitude emphasizes arctic wind; close zoom warms city diesel hum.
	var wind_zoom := lerpf(0.75, 1.25, _zoom_t)
	var city_zoom := lerpf(1.20, 0.55, _zoom_t)
	if _wind_player != null:
		var wind_lin: float = lerpf(0.28, 1.0, _blizzard_level) * wind_zoom * _ambience_scale
		_wind_player.volume_db = clampf(linear_to_db(maxf(0.0001, wind_lin)), -60.0, 0.0)
	if _city_player != null:
		var city_lin: float = lerpf(0.55, 0.25, _blizzard_level) * city_zoom * _ambience_scale
		_city_player.volume_db = clampf(linear_to_db(maxf(0.0001, city_lin)), -60.0, 0.0)
