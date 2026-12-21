extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M9_VERIFY_FAIL: " + msg)
	quit(1)


func _init() -> void:
	if not ClassDB.class_exists("ColdCrankSimBridge"):
		_fail("ColdCrankSimBridge missing from ClassDB.")
		return
	var packed := load("res://scenes/main.tscn") as PackedScene
	if packed == null:
		_fail("Could not load res://scenes/main.tscn.")
		return
	_scene = packed.instantiate()
	_scene.skip_auto_init = false
	root.add_child(_scene)


func _process(_delta: float) -> bool:
	if _failed or _scene == null:
		return true
	if _frame_step == 0:
		_frame_step = 1
		return false

	var audio: Node = _scene._audio
	if audio == null:
		_fail("Main scene missing _audio controller.")
		return true

	# 1. Verify all 14 procedural 1940s WAV files loaded cleanly
	var sample_count: int = audio.get_loaded_sample_count()
	if sample_count != 14:
		_fail("Expected 14 loaded WAV audio samples, got %d." % sample_count)
		return true
	print("PASS m9_audio_bank samples=%d" % sample_count)

	# 2. Exercise volume controls, blizzard crossfade, and cues 1..12 headless-safely
	audio.set_volumes(-16.0, 0.85, 1.0)
	audio.set_state(false, 4)
	for cue in range(1, 13):
		audio.trigger_cue(cue)
	audio.set_state(true, 1)
	if absf(audio._master_db - (-16.0)) > 0.01 or absf(audio._ambience_scale - 0.85) > 0.01:
		_fail("Audio volume fields did not persist.")
		return true
	print("PASS m9_audio_cues_1_to_12")

	# 3. Verify 3-OS Steam export presets exist and declare all targets
	var presets_path: String = "res://export_presets.cfg"
	if not FileAccess.file_exists(presets_path):
		_fail("Missing res://export_presets.cfg.")
		return true
	var fa := FileAccess.open(presets_path, FileAccess.READ)
	var cfg: String = fa.get_as_text()
	fa.close()
	for target in ["win-x64", "linux-x64", "osx-arm64"]:
		if not cfg.contains(target):
			_fail("export_presets.cfg missing target: " + target)
			return true
	print("PASS m9_export_presets_3os")

	# 4. 180 continuous frames budget (< 16.6 ms/frame)
	var sim: Node = _scene.sim
	sim.set_speed(1)
	var t0: int = Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms: float = (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M9 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m9_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M9_GODOT_VERIFY_OK")
	quit(0)
	return true
