extends Node

## Portable procedural 1940s mechanical/radio audio controller (docs/12).
## Zero external WAV assets required; safe no-op when running on Godot --headless.

const SAMPLE_RATE := 22050.0

var _is_headless: bool = false
var _player: AudioStreamPlayer = null
var _playback: AudioStreamGeneratorPlayback = null
var _phase: float = 0.0
var _active_cue: int = 0
var _cue_time: float = 0.0
var _cue_duration: float = 0.0
var _paused: bool = false
var _blizzard_level: float = 0.0
var _noise_seed: int = 1337
var _master_db: float = -14.0
var _ambience_scale: float = 1.0
var _sfx_scale: float = 1.0


func _ready() -> void:
	_is_headless = DisplayServer.get_name() == "headless"
	if _is_headless:
		return

	var gen := AudioStreamGenerator.new()
	gen.mix_rate = SAMPLE_RATE
	gen.buffer_length = 0.12

	_player = AudioStreamPlayer.new()
	_player.stream = gen
	_player.volume_db = -14.0
	add_child(_player)
	_player.play()
	_playback = _player.get_stream_playback() as AudioStreamGeneratorPlayback


func set_state(is_paused: bool, climate_tier: int) -> void:
	_paused = is_paused
	_blizzard_level = clampf(float(climate_tier - 1) / 3.0, 0.0, 1.0)


func set_volumes(master_db: float, ambience_scale: float, sfx_scale: float) -> void:
	_master_db = clampf(master_db, -48.0, 0.0)
	_ambience_scale = clampf(ambience_scale, 0.0, 1.5)
	_sfx_scale = clampf(sfx_scale, 0.0, 1.5)
	if _player != null:
		_player.volume_db = _master_db


func trigger_cue(cue_kind: int) -> void:
	if _is_headless or cue_kind <= 0:
		return
	# Never speed up pitch on 2x/4x; keep real-time audio durations clean (docs/12 §4).
	_active_cue = cue_kind
	_cue_time = 0.0
	match cue_kind:
		1: _cue_duration = 0.55 # ShiftWhistleDay
		2: _cue_duration = 0.70 # ShiftWhistleNight
		3: _cue_duration = 0.42 # BlizzardMorseWarning
		4: _cue_duration = 0.36 # ColdCrankStall
		5: _cue_duration = 0.22 # RadarPing
		6: _cue_duration = 0.65 # LocalAlarmSiren
		7: _cue_duration = 0.14 # GunfireBurst
		8: _cue_duration = 0.50 # BuildingCollapse
		9: _cue_duration = 0.68 # ChemicalExplosion
		10: _cue_duration = 0.04 # UiClick
		_: _cue_duration = 0.15


func _process(delta: float) -> void:
	if _is_headless or _playback == null:
		return

	var frames := _playback.get_frames_available()
	if frames <= 0:
		return

	var dt_sample := 1.0 / SAMPLE_RATE
	var wind_gain := lerpf(0.035, 0.11, _blizzard_level) * (0.45 if _paused else 1.0) * _ambience_scale

	for _i in range(frames):
		_noise_seed = (_noise_seed * 1103515245 + 12345) & 0x7fffffff
		var white := (float(_noise_seed) / 1073741824.0) - 1.0
		var s := white * wind_gain

		if _active_cue != 0 and _cue_time < _cue_duration:
			var t := _cue_time / maxf(0.001, _cue_duration)
			var env := sin(t * PI)
			var cue_sample := 0.0
			match _active_cue:
				1: # Steam/diesel factory whistle (day, warm fifth)
					cue_sample = (sin(_phase * TAU * 310.0) + 0.5 * sin(_phase * TAU * 465.0)) * 0.20 * env
				2: # Night shift horn (lower grave)
					cue_sample = (sin(_phase * TAU * 185.0) + 0.55 * sin(_phase * TAU * 277.0)) * 0.22 * env
				3: # Morse warning beep
					var pulse := 1.0 if fmod(_cue_time, 0.14) < 0.08 else 0.0
					cue_sample = sin(_phase * TAU * 740.0) * 0.18 * pulse
				4: # Cold crank metallic cough
					var cough := 1.0 if fmod(_cue_time, 0.12) < 0.06 else 0.15
					cue_sample = (sin(_phase * TAU * 68.0) * 0.5 + white * 0.5) * 0.24 * cough * (1.0 - t)
				5: # Radar ping
					cue_sample = sin(_phase * TAU * 880.0) * 0.16 * (1.0 - t)
				6: # Industrial alarm siren
					var freq := lerpf(360.0, 580.0, 0.5 + 0.5 * sin(_cue_time * TAU * 2.5))
					cue_sample = sin(_phase * TAU * freq) * 0.18 * env
				7: # Gunfire burst
					cue_sample = white * 0.28 * (1.0 - t)
				8: # Building collapse rumble
					cue_sample = (white * 0.7 + sin(_phase * TAU * 54.0) * 0.6) * 0.30 * (1.0 - t)
				9: # Chemical explosion
					cue_sample = (white * 0.8 + sin(_phase * TAU * 42.0) * 0.7) * 0.34 * (1.0 - t * 0.85)
				10: # Mechanical UI click
					cue_sample = sin(_phase * TAU * 1200.0) * 0.12 * (1.0 - t)
			s += cue_sample * (0.35 if (_paused and _active_cue != 10) else 1.0) * _sfx_scale
			_cue_time += dt_sample
			if _cue_time >= _cue_duration:
				_active_cue = 0

		_phase += dt_sample
		if _phase > 10.0:
			_phase -= 10.0
		s = clampf(s, -0.95, 0.95)
		_playback.push_frame(Vector2(s, s))
	# Suppress unused parameter warning
	if delta < 0.0:
		pass
