extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M5_VERIFY_FAIL: " + msg)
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

	# 1. Verify M5 Armored Trains, Tank Turrets, Artillery & Rival Outpost buffers
	var train_p: PackedFloat32Array = sim.get_archetype_multimesh_buffer(48)
	var train_c: PackedFloat32Array = sim.get_archetype_multimesh_buffer(50)
	var rail_b: PackedFloat32Array = sim.get_archetype_multimesh_buffer(44)
	var station_b: PackedFloat32Array = sim.get_archetype_multimesh_buffer(43)
	var outpost_b: PackedFloat32Array = sim.get_archetype_multimesh_buffer(45)
	var tank_turrets: PackedFloat32Array = sim.get_articulated_multimesh_buffer(9)
	if train_p.size() < 16 or train_c.size() < 16 or rail_b.size() < 16 * 30 or station_b.size() < 16 or outpost_b.size() < 16 or tank_turrets.size() < 32:
		_fail("M5 buffers missing: trainP=%d trainC=%d rail=%d stn=%d outpost=%d turrets=%d" % [
			train_p.size()/16, train_c.size()/16, rail_b.size()/16, station_b.size()/16, outpost_b.size()/16, tank_turrets.size()/16
		])
		return true
	print("PASS m5_archetypes_and_turrets trainP=%d trainC=%d rails=%d turrets=%d" % [
		train_p.size()/16, train_c.size()/16, rail_b.size()/16, tank_turrets.size()/16
	])

	# 2. Verify Diplomacy summary + physical convoy dispatch
	var dip0: String = sim.get_diplomacy_summary()
	if not dip0.contains("Nomads") or not dip0.contains("Trench State") or not dip0.contains("Rail Consortium"):
		_fail("Diplomacy summary missing rival factions: " + dip0)
		return true
	var sent: bool = sim.issue_diplomacy_action(3, 3) # Consortium Rail Trade
	if not sent:
		_fail("Failed to dispatch Consortium Trade convoy.")
		return true
	sim.set_speed(4)
	for _i in range(40):
		sim.step_real_time(0.25)
	var m5: PackedFloat32Array = sim.get_m5_status_snapshot()
	if m5.size() != 12 or int(m5[0]) != 1 or int(m5[3]) < 1:
		_fail("Expected operational train and delivered diplomatic deal: size=%d trainOp=%.0f deals=%.0f" % [m5.size(), m5[0], m5[3]])
		return true
	print("PASS m5_trains_and_diplomacy trainOp=%.0f deals=%.0f salvos=%.0f" % [m5[0], m5[3], m5[2]])

	# 3. Verify M5 portable Save/Load hash parity via GDExtension C-ABI
	var bytes: PackedByteArray = sim.save_portable_bytes()
	var h0: String = sim.get_state_hash_hex()
	if not sim.load_portable_bytes(bytes):
		_fail("M5 load_portable_bytes failed.")
		return true
	var h1: String = sim.get_state_hash_hex()
	if h0 != h1:
		_fail("M5 save/load hash mismatch: %s vs %s" % [h0, h1])
		return true
	print("PASS m5_save_load bytes=%d hash=%s" % [bytes.size(), h1])

	# 4. 180 continuous frames budget (< 16.6 ms/frame)
	sim.set_speed(1)
	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms := (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M5 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m5_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M5_GODOT_VERIFY_OK")
	quit(0)
	return true
