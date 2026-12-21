extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M8_VERIFY_FAIL: " + msg)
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

	var sim: Node = _scene.sim
	if sim == null:
		_fail("Main scene did not initialize sim bridge.")
		return true

	# 1. Verify initial Zone 0 deposits readout & match status
	var dep0: String = sim.get_active_deposits_summary(0, 0)
	var ms0: PackedFloat32Array = sim.get_match_status()
	if not dep0.contains("Zone 0") or ms0.size() != 5:
		_fail("Unexpected initial M8 status: dep=[%s] ms=%s" % [dep0, str(ms0)])
		return true

	# 2. Pan camera deep into Zone 2+ frontier (320, -320) -> sliding window & chunk streaming!
	_scene._camera_rig.position = Vector3(320.0, 0.0, -320.0)
	_scene._refresh_sliding_window()
	var ms1: PackedFloat32Array = sim.get_match_status()
	var dep2: String = sim.get_active_deposits_summary(320, -320)
	if int(ms1[1]) <= int(ms0[1]) or int(ms1[2]) < 2 or not dep2.contains("Zone 2+"):
		_fail("Chunk streaming failed at Zone 2+: streamed %d->%d maxZone=%d dep=[%s]" % [int(ms0[1]), int(ms1[1]), int(ms1[2]), dep2])
		return true
	if _scene._win_origin_x == -64 or _scene._win_origin_y == -64:
		_fail("Sliding window did not follow camera into Zone 2+.")
		return true
	print("PASS m8_infinite_streaming streamed=%d->%d maxZone=%d win=(%d,%d)" % [
		int(ms0[1]), int(ms1[1]), int(ms1[2]), _scene._win_origin_x, _scene._win_origin_y
	])

	# 3. Verify Title Screen & New Expedition seed restart!
	_scene.open_title_screen()
	if not _scene._hud_title_open or sim.get_speed() != 0:
		_fail("Title screen did not pause simulation.")
		return true
	_scene.start_new_expedition(99887766)
	if _scene._hud_title_open or sim.get_speed() != 1:
		_fail("start_new_expedition did not resume cleanly.")
		return true
	print("PASS m8_title_and_new_expedition seed=99887766")

	# 4. Verify M8 portable save/load hash parity
	var bytes: PackedByteArray = sim.save_portable_bytes()
	var h0: String = sim.get_state_hash_hex()
	if not sim.load_portable_bytes(bytes) or sim.get_state_hash_hex() != h0:
		_fail("M8 save/load hash mismatch.")
		return true
	print("PASS m8_save_load bytes=%d hash=%s" % [bytes.size(), h0])

	# 5. 180 continuous frames budget (< 16.6 ms/frame)
	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms := (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M8 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m8_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M8_GODOT_VERIFY_OK")
	quit(0)
	return true
