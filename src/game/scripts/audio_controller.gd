extends Node

## Studio 44.1 kHz industrial/arctic audio controller with:
##   - AudioServer buses: Master / Ambience / SFX / UI / Music
##   - Pause AudioEffectLowPassFilter (750 Hz paused, 20.5 kHz active)
##   - 16 priority-protected AudioStreamPlayer3D voices + speed-of-sound delay for artillery
##   - Round-robin v1/v2/v3 variations + ±6% pitch / ±1.5 dB gain jitter
##   - 4-stem adaptive industrial OST crossfaded by climate/combat state
##   - Preserves get_loaded_sample_count() == 14 for verify_m9_headless.gd compatibility.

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
const EXTRA_VARIATIONS: Dictionary = {
	4: ["res://assets/audio/sfx_cold_crank_stall_v2.wav", "res://assets/audio/sfx_cold_crank_stall_v3.wav"],
	5: ["res://assets/audio/sfx_radar_ping_v2.wav", "res://assets/audio/sfx_radar_ping_v3.wav"],
	7: ["res://assets/audio/sfx_gunfire_burst_v2.wav", "res://assets/audio/sfx_gunfire_burst_v3.wav"],
	8: ["res://assets/audio/sfx_building_collapse_v2.wav", "res://assets/audio/sfx_building_collapse_v3.wav"],
	9: ["res://assets/audio/sfx_chemical_explosion_v2.wav", "res://assets/audio/sfx_chemical_explosion_v3.wav"],
	11: ["res://assets/audio/sfx_cannon_artillery_v2.wav", "res://assets/audio/sfx_cannon_artillery_v3.wav"],
}
const UI_CONFIRM_PATH: String = "res://assets/audio/sfx_ui_confirm.wav"
const UI_ERROR_PATH: String = "res://assets/audio/sfx_ui_error.wav"
const OST_PATHS: Dictionary = {
	"calm": "res://assets/audio/mus_calm_stem.wav",
	"blizzard": "res://assets/audio/mus_blizzard_stem.wav",
	"combat": "res://assets/audio/mus_combat_stem.wav",
	"whiteout": "res://assets/audio/mus_whiteout_stem.wav",
}

const SFX_3D_VOICE_COUNT: int = 16
const BUS_MASTER: String = "Master"
const BUS_AMBIENCE: String = "Ambience"
const BUS_SFX: String = "SFX"
const BUS_UI: String = "UI"
const BUS_MUSIC: String = "Music"

var _is_headless: bool = false
var _paused: bool = false
var _blizzard_level: float = 0.0
var _climate_tier: int = 1
var _combat_active: bool = false
var _zoom_t: float = 0.25
var _master_db: float = -14.0
var _ambience_scale: float = 1.0
var _sfx_scale: float = 1.0
var _music_scale: float = 0.55
var _mix_dirty: bool = true
var _duck_timer: float = 0.0
var _amb_bus_idx: int = -1
var _sfx_bus_idx: int = -1
var _ui_bus_idx: int = -1
var _music_bus_idx: int = -1
var _pause_lpf_amb: AudioEffectLowPassFilter = null
var _pause_lpf_sfx: AudioEffectLowPassFilter = null
var _pause_lpf_mus: AudioEffectLowPassFilter = null
var _master_limiter: AudioEffectLimiter = null
var _master_bus_idx: int = -1
var _cur_lpf_hz: float = 20500.0
var _listener_pos: Vector3 = Vector3.ZERO

var _amb_streams: Dictionary = {}
var _cue_streams: Dictionary = {}
var _cue_variants: Dictionary = {}
var _cue_rr_idx: Dictionary = {}
var _ui_confirm: AudioStream = null
var _ui_error: AudioStream = null
var _ost_streams: Dictionary = {}
var _loaded_sample_count: int = 0
var _extended_audio_count: int = 0

var _wind_player: AudioStreamPlayer = null
var _city_player: AudioStreamPlayer = null
var _ost_players: Dictionary = {}
var _ost_gains: Dictionary = {"calm": 1.0, "blizzard": 0.0, "combat": 0.0, "whiteout": 0.0}
var _sfx_3d_pool: Array[AudioStreamPlayer3D] = []
var _sfx_3d_prio: Array[int] = []
var _ui_player: AudioStreamPlayer = null
var _delayed_cues: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 0xC01DC2A4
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

	for stem in OST_PATHS.keys():
		var mp := AudioStreamPlayer.new()
		mp.bus = BUS_MUSIC
		var st: AudioStream = _ost_streams.get(stem) as AudioStream
		if st != null:
			mp.stream = st
		add_child(mp)
		if st != null:
			var init_g := float(_ost_gains.get(stem, 0.0))
			mp.volume_db = -80.0 if (init_g * _music_scale) <= 0.0001 else clampf(linear_to_db(init_g * _music_scale * 0.48), -80.0, 0.0)
			mp.play()
		_ost_players[stem] = mp

	_ui_player = AudioStreamPlayer.new()
	_ui_player.bus = BUS_UI
	add_child(_ui_player)

	for _i in range(SFX_3D_VOICE_COUNT):
		var vp := AudioStreamPlayer3D.new()
		vp.bus = BUS_SFX
		vp.unit_size = 24.0
		vp.max_distance = 130.0
		vp.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		vp.pitch_scale = 1.0
		add_child(vp)
		_sfx_3d_pool.append(vp)
		_sfx_3d_prio.append(0)

	_mix_dirty = true
	_apply_ambience_mix()


func _remove_bus_effect_ref(bus_idx: int, eff: AudioEffect) -> void:
	if bus_idx < 0 or bus_idx >= AudioServer.bus_count or eff == null:
		return
	for i in range(AudioServer.get_bus_effect_count(bus_idx) - 1, -1, -1):
		if AudioServer.get_bus_effect(bus_idx, i) == eff:
			AudioServer.remove_bus_effect(bus_idx, i)


func _exit_tree() -> void:
	_remove_bus_effect_ref(_amb_bus_idx, _pause_lpf_amb)
	_remove_bus_effect_ref(_sfx_bus_idx, _pause_lpf_sfx)
	_remove_bus_effect_ref(_music_bus_idx, _pause_lpf_mus)
	_remove_bus_effect_ref(_master_bus_idx, _master_limiter)
	_pause_lpf_amb = null
	_pause_lpf_sfx = null
	_pause_lpf_mus = null
	_master_limiter = null


func _ensure_audio_buses() -> void:
	_master_bus_idx = AudioServer.get_bus_index(BUS_MASTER)
	if _master_bus_idx >= 0 and _master_bus_idx < AudioServer.bus_count and _master_limiter == null:
		_master_limiter = AudioEffectLimiter.new()
		_master_limiter.ceiling_db = -0.8
		_master_limiter.threshold_db = -3.0
		AudioServer.add_bus_effect(_master_bus_idx, _master_limiter)
	_amb_bus_idx = _ensure_bus(BUS_AMBIENCE)
	_sfx_bus_idx = _ensure_bus(BUS_SFX)
	_ui_bus_idx = _ensure_bus(BUS_UI)
	_music_bus_idx = _ensure_bus(BUS_MUSIC)
	if _amb_bus_idx >= 0 and _amb_bus_idx < AudioServer.bus_count and _pause_lpf_amb == null:
		_pause_lpf_amb = AudioEffectLowPassFilter.new()
		_pause_lpf_amb.cutoff_hz = 20500.0
		AudioServer.add_bus_effect(_amb_bus_idx, _pause_lpf_amb)
	if _sfx_bus_idx >= 0 and _sfx_bus_idx < AudioServer.bus_count and _pause_lpf_sfx == null:
		_pause_lpf_sfx = AudioEffectLowPassFilter.new()
		_pause_lpf_sfx.cutoff_hz = 20500.0
		AudioServer.add_bus_effect(_sfx_bus_idx, _pause_lpf_sfx)
	if _music_bus_idx >= 0 and _music_bus_idx < AudioServer.bus_count and _pause_lpf_mus == null:
		_pause_lpf_mus = AudioEffectLowPassFilter.new()
		_pause_lpf_mus.cutoff_hz = 20500.0
		AudioServer.add_bus_effect(_music_bus_idx, _pause_lpf_mus)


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
	_cue_variants.clear()
	_ost_streams.clear()
	_loaded_sample_count = 0
	_extended_audio_count = 0

	var wind_res: AudioStream = _load_wav(AMB_WIND_PATH, true)
	if wind_res != null:
		_amb_streams["amb_wind"] = wind_res
		_loaded_sample_count += 1

	var city_res: AudioStream = _load_wav(AMB_CITY_PATH, true)
	if city_res != null:
		_amb_streams["amb_city"] = city_res
		_loaded_sample_count += 1

	for cue_key in CUE_PATHS.keys():
		var cid := int(cue_key)
		var s: AudioStream = _load_wav(str(CUE_PATHS[cue_key]), false)
		if s != null:
			_cue_streams[cid] = s
			_cue_variants[cid] = [s]
			_loaded_sample_count += 1
		if EXTRA_VARIATIONS.has(cid):
			for vpath in EXTRA_VARIATIONS[cid]:
				var vs: AudioStream = _load_wav(vpath, false)
				if vs != null:
					var arr: Array = _cue_variants.get(cid, [])
					arr.append(vs)
					_cue_variants[cid] = arr
					_extended_audio_count += 1

	_ui_confirm = _load_wav(UI_CONFIRM_PATH, false)
	if _ui_confirm != null: _extended_audio_count += 1
	_ui_error = _load_wav(UI_ERROR_PATH, false)
	if _ui_error != null: _extended_audio_count += 1

	for stem in OST_PATHS.keys():
		var st := _load_wav(str(OST_PATHS[stem]), true)
		if st != null:
			_ost_streams[stem] = st
			_extended_audio_count += 1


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
		wav.loop_end = maxi(0, int(round(wav.get_length() * float(wav.mix_rate))))
	return res as AudioStream


func get_loaded_sample_count() -> int:
	return _loaded_sample_count


func get_extended_audio_count() -> int:
	return _extended_audio_count


func set_listener_world_pos(pos: Vector3) -> void:
	_listener_pos = pos


func set_state(is_paused: bool, climate_tier: int, combat_active: bool = false) -> void:
	var new_blizzard := clampf(float(climate_tier - 1) / 3.0, 0.0, 1.0)
	if is_paused == _paused and climate_tier == _climate_tier and combat_active == _combat_active:
		return
	_paused = is_paused
	_climate_tier = climate_tier
	_combat_active = combat_active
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


func set_volumes(master_db: float, ambience_scale: float, sfx_scale: float, music_scale: float = -1.0) -> void:
	var m := clampf(master_db, -48.0, 0.0)
	var a := clampf(ambience_scale, 0.0, 1.5)
	var s := clampf(sfx_scale, 0.0, 1.5)
	var mu := _music_scale if music_scale < 0.0 else clampf(music_scale, 0.0, 1.5)
	if absf(m - _master_db) < 0.001 and absf(a - _ambience_scale) < 0.001 and absf(s - _sfx_scale) < 0.001 and absf(mu - _music_scale) < 0.001:
		return
	_master_db = m
	_ambience_scale = a
	_sfx_scale = s
	_music_scale = mu
	_mix_dirty = true
	if not _is_headless:
		_apply_ambience_mix()


var _cue_last_ms: Dictionary = {}
var _cue_last_dist: Dictionary = {}


func clear_delayed_cues() -> void:
	_delayed_cues.clear()
	_cue_last_ms.clear()
	_cue_last_dist.clear()


func trigger_ui_confirm() -> void:
	if _is_headless or _ui_player == null or _ui_confirm == null or _sfx_scale <= 0.0001 or _master_db <= -47.9: return
	var now_ms := Time.get_ticks_msec()
	if now_ms - int(_cue_last_ms.get(-1001, -1000)) < 60:
		return
	_cue_last_ms[-1001] = now_ms
	_ui_player.stream = _ui_confirm
	_ui_player.pitch_scale = 1.0
	_ui_player.volume_db = clampf(linear_to_db(maxf(0.0001, _sfx_scale * 0.65)), -80.0, 0.0)
	_ui_player.play()


func trigger_ui_error() -> void:
	if _is_headless or _ui_player == null or _ui_error == null or _sfx_scale <= 0.0001 or _master_db <= -47.9: return
	var now_ms := Time.get_ticks_msec()
	if now_ms - int(_cue_last_ms.get(-1002, -1000)) < 60:
		return
	_cue_last_ms[-1002] = now_ms
	_ui_player.stream = _ui_error
	_ui_player.pitch_scale = 1.0
	_ui_player.volume_db = clampf(linear_to_db(maxf(0.0001, _sfx_scale * 0.72)), -80.0, 0.0)
	_ui_player.play()


func trigger_cue(cue_kind: int) -> void:
	trigger_cue_3d(cue_kind, _listener_pos.x, _listener_pos.z, 1.0)


func trigger_cue_3d(cue_kind: int, world_x: float, world_z: float, intensity: float = 1.0) -> void:
	if _is_headless or cue_kind <= 0 or _sfx_scale <= 0.0001 or _master_db <= -47.9:
		return
	var dist := Vector2(world_x - _listener_pos.x, world_z - _listener_pos.z).length()
	var now_ms := Time.get_ticks_msec()
	var prev_ms: int = int(_cue_last_ms.get(cue_kind, -1000))
	var prev_dist: float = float(_cue_last_dist.get(cue_kind, 99999.0))
	var foreground_preempt := (dist < 28.0 and prev_dist >= 28.0)
	if (now_ms - prev_ms < 60) and not foreground_preempt:
		return
	_cue_last_ms[cue_kind] = now_ms
	_cue_last_dist[cue_kind] = dist
	if cue_kind == 10 and _ui_player != null:
		var ui_s: AudioStream = _cue_streams.get(10) as AudioStream
		if ui_s != null:
			_ui_player.stream = ui_s
			_ui_player.pitch_scale = _rng.randf_range(0.96, 1.04)
			_ui_player.volume_db = clampf(linear_to_db(maxf(0.0001, _sfx_scale * 0.75)), -80.0, 0.0)
			_ui_player.play()
		return
	if cue_kind == 11:
		if dist > 26.0:
			if _delayed_cues.size() < 32:
				_delayed_cues.append({"kind": cue_kind, "x": world_x, "z": world_z, "intensity": intensity, "t": minf(0.32, (dist - 26.0) / 340.0)})
			return
	_play_3d_now(cue_kind, world_x, world_z, intensity)


func _cue_priority(cue_kind: int) -> int:
	if cue_kind in [6, 8, 9, 11]: return 3
	if cue_kind in [1, 2, 3, 4, 12]: return 2
	return 1


func _play_3d_now(cue_kind: int, world_x: float, world_z: float, intensity: float) -> void:
	var variants: Array = _cue_variants.get(cue_kind, [])
	if variants.is_empty() or _sfx_3d_pool.is_empty():
		return
	var rr: int = int(_cue_rr_idx.get(cue_kind, 0)) % variants.size()
	_cue_rr_idx[cue_kind] = rr + 1
	var stream: AudioStream = variants[rr] as AudioStream
	var prio := _cue_priority(cue_kind)

	# Pick free voice first, else steal lowest-priority voice <= prio.
	var pick := -1
	for i in range(_sfx_3d_pool.size()):
		if not _sfx_3d_pool[i].playing:
			pick = i
			break
	if pick == -1:
		var lowest := 99
		for i in range(_sfx_3d_pool.size()):
			if _sfx_3d_prio[i] <= prio and _sfx_3d_prio[i] < lowest:
				lowest = _sfx_3d_prio[i]
				pick = i
	if pick == -1:
		return

	var voice := _sfx_3d_pool[pick]
	_sfx_3d_prio[pick] = prio
	voice.global_position = Vector3(world_x, 1.5, world_z)
	voice.stream = stream
	voice.pitch_scale = _rng.randf_range(0.94, 1.06)
	var db_jitter := _rng.randf_range(-1.5, 1.5)
	var pause_duck := 0.35 if _paused else 1.0
	var linear_gain := clampf(_sfx_scale * intensity * pause_duck, 0.0, 2.0)
	if linear_gain <= 0.0001 or _master_db <= -47.9:
		return
	voice.volume_db = clampf(linear_to_db(linear_gain) + db_jitter, -80.0, 2.0)
	voice.play()

	if prio == 3:
		_duck_timer = 0.85
		_mix_dirty = true


func _process(delta: float) -> void:
	if _is_headless:
		return
	if not _paused and not _delayed_cues.is_empty():
		var rem: Array[Dictionary] = []
		for dc in _delayed_cues:
			dc["t"] = float(dc["t"]) - delta
			if float(dc["t"]) <= 0.0:
				_play_3d_now(int(dc["kind"]), float(dc["x"]), float(dc["z"]), float(dc["intensity"]))
			else:
				rem.append(dc)
		_delayed_cues = rem

	# Smooth pause LPF ramp (~0.18s) across Ambience, SFX & Music (zero 1-frame snap pop).
	var tgt_lpf := 750.0 if _paused else 20500.0
	if absf(tgt_lpf - _cur_lpf_hz) > 5.0:
		_cur_lpf_hz = lerpf(_cur_lpf_hz, tgt_lpf, minf(1.0, delta * 14.0))
		if _pause_lpf_amb != null: _pause_lpf_amb.cutoff_hz = _cur_lpf_hz
		if _pause_lpf_sfx != null: _pause_lpf_sfx.cutoff_hz = _cur_lpf_hz
		if _pause_lpf_mus != null: _pause_lpf_mus.cutoff_hz = _cur_lpf_hz

	# Smooth crossfade across 4 bar-aligned adaptive industrial OST stems (zero per-frame Dictionary alloc!).
	var pause_mult := 0.45 if _paused else 1.0
	var tgt_calm := (1.0 if (_climate_tier <= 1 and not _combat_active) else 0.0) * pause_mult
	var tgt_blizz := (0.85 if (_climate_tier >= 2 and _climate_tier <= 3 and not _combat_active) else 0.0) * pause_mult
	var tgt_combat := ((0.58 if _climate_tier >= 4 else 0.90) if _combat_active else 0.0) * pause_mult
	var tgt_whiteout := ((0.60 if _combat_active else 1.0) if _climate_tier >= 4 else 0.0) * pause_mult
	for stem in _ost_players.keys():
		var cur_g := float(_ost_gains.get(stem, 0.0))
		var tgt_g := tgt_calm if stem == "calm" else (tgt_blizz if stem == "blizzard" else (tgt_combat if stem == "combat" else tgt_whiteout))
		if absf(cur_g - tgt_g) > 0.0005:
			var next_g := lerpf(cur_g, tgt_g, minf(1.0, delta * 1.4))
			if absf(next_g - tgt_g) < 0.002:
				next_g = tgt_g
			_ost_gains[stem] = next_g
			var mp: AudioStreamPlayer = _ost_players[stem]
			mp.volume_db = -80.0 if (next_g * _music_scale) <= 0.0001 else clampf(linear_to_db(next_g * _music_scale * 0.48), -80.0, 0.0)

	if _duck_timer > 0.0:
		_duck_timer = maxf(0.0, _duck_timer - delta)
		_mix_dirty = true
	if _mix_dirty:
		_apply_ambience_mix()


func _apply_ambience_mix() -> void:
	_mix_dirty = false
	var master_idx := _master_bus_idx if _master_bus_idx >= 0 else AudioServer.get_bus_index(BUS_MASTER)
	if master_idx >= 0 and master_idx < AudioServer.bus_count:
		var muted := _master_db <= -47.9
		AudioServer.set_bus_mute(master_idx, muted)
		AudioServer.set_bus_volume_db(master_idx, -80.0 if muted else _master_db)
	if _amb_bus_idx >= 0 and _amb_bus_idx < AudioServer.bus_count:
		var duck_db := -6.0 if _paused else (-4.5 * clampf(_duck_timer / 0.85, 0.0, 1.0))
		AudioServer.set_bus_volume_db(_amb_bus_idx, duck_db)
	if _sfx_bus_idx >= 0 and _sfx_bus_idx < AudioServer.bus_count:
		AudioServer.set_bus_volume_db(_sfx_bus_idx, 0.0)
	if _ui_bus_idx >= 0 and _ui_bus_idx < AudioServer.bus_count:
		AudioServer.set_bus_volume_db(_ui_bus_idx, 0.0)
	if _music_bus_idx >= 0 and _music_bus_idx < AudioServer.bus_count:
		AudioServer.set_bus_volume_db(_music_bus_idx, -2.5 * clampf(_duck_timer / 0.85, 0.0, 1.0))
	# Immediately push Music volume slider updates to every converged OST player!
	for stem in _ost_players.keys():
		var mp: AudioStreamPlayer = _ost_players[stem]
		var g := float(_ost_gains.get(stem, 0.0))
		mp.volume_db = -80.0 if (g * _music_scale) <= 0.0001 else clampf(linear_to_db(g * _music_scale * 0.48), -80.0, 0.0)

	var wind_zoom := lerpf(0.75, 1.25, _zoom_t)
	var city_zoom := lerpf(1.20, 0.55, _zoom_t)
	if _wind_player != null:
		var wind_lin: float = lerpf(0.28, 1.0, _blizzard_level) * wind_zoom * _ambience_scale
		_wind_player.volume_db = -80.0 if wind_lin <= 0.0001 else clampf(linear_to_db(wind_lin), -80.0, 0.0)
	if _city_player != null:
		var city_lin: float = lerpf(0.55, 0.25, _blizzard_level) * city_zoom * _ambience_scale
		_city_player.volume_db = -80.0 if city_lin <= 0.0001 else clampf(linear_to_db(city_lin), -80.0, 0.0)
