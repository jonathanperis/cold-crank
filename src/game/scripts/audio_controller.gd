extends Node

## Multi-voice 1940s mechanical/industrial WAV audio controller (docs/12, Milestone 9).
## Loads all 14 procedural .wav assets from res://assets/audio/, crossfades dual looping
## ambience beds (arctic wind + diesel city hum) dynamically by blizzard tier & pause state,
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

var _is_headless: bool = false
var _paused: bool = false
var _blizzard_level: float = 0.0
var _master_db: float = -10.0
var _ambience_scale: float = 1.0
var _sfx_scale: float = 1.0

var _amb_streams: Dictionary = {}
var _cue_streams: Dictionary = {}
var _loaded_sample_count: int = 0

var _wind_player: AudioStreamPlayer = null
var _city_player: AudioStreamPlayer = null
var _sfx_pool: Array[AudioStreamPlayer] = []
var _next_voice: int = 0


func _ready() -> void:
	_is_headless = DisplayServer.get_name() == "headless"
	_load_all_samples()
	if _is_headless:
		return

	_wind_player = AudioStreamPlayer.new()
	var wind_stream: AudioStream = _amb_streams.get("amb_wind") as AudioStream
	if wind_stream != null:
		_wind_player.stream = wind_stream
	add_child(_wind_player)
	if wind_stream != null:
		_wind_player.play()

	_city_player = AudioStreamPlayer.new()
	var city_stream: AudioStream = _amb_streams.get("amb_city") as AudioStream
	if city_stream != null:
		_city_player.stream = city_stream
	add_child(_city_player)
	if city_stream != null:
		_city_player.play()

	for _i in range(SFX_VOICE_COUNT):
		var vp := AudioStreamPlayer.new()
		vp.pitch_scale = 1.0
		add_child(vp)
		_sfx_pool.append(vp)

	_apply_ambience_mix()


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
		wav.loop_end = maxi(0, int(wav.data.size() / 2))
	return res as AudioStream


func get_loaded_sample_count() -> int:
	return _loaded_sample_count


func set_state(is_paused: bool, climate_tier: int) -> void:
	_paused = is_paused
	_blizzard_level = clampf(float(climate_tier - 1) / 3.0, 0.0, 1.0)
	if not _is_headless:
		_apply_ambience_mix()


func set_volumes(master_db: float, ambience_scale: float, sfx_scale: float) -> void:
	_master_db = clampf(master_db, -48.0, 0.0)
	_ambience_scale = clampf(ambience_scale, 0.0, 1.5)
	_sfx_scale = clampf(sfx_scale, 0.0, 1.5)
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
	var pause_duck: float = 1.0 if cue_kind == 10 else (0.35 if _paused else 1.0)
	var linear_gain: float = clampf(_sfx_scale * pause_duck, 0.0001, 2.0)
	voice.stream = stream
	voice.pitch_scale = 1.0
	voice.volume_db = clampf(_master_db + linear_to_db(linear_gain), -60.0, 0.0)
	voice.play()


func _process(delta: float) -> void:
	if _is_headless:
		return
	_apply_ambience_mix()
	if delta < 0.0:
		pass


func _apply_ambience_mix() -> void:
	if _wind_player != null:
		var wind_lin: float = lerpf(0.28, 1.0, _blizzard_level) * (0.45 if _paused else 1.0) * _ambience_scale
		_wind_player.volume_db = clampf(_master_db + linear_to_db(maxf(0.0001, wind_lin)), -60.0, 0.0)
	if _city_player != null:
		var city_lin: float = lerpf(0.55, 0.25, _blizzard_level) * (0.30 if _paused else 1.0) * _ambience_scale
		_city_player.volume_db = clampf(_master_db + linear_to_db(maxf(0.0001, city_lin)), -60.0, 0.0)
