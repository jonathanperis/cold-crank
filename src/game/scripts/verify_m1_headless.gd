extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M1_VERIFY_FAIL: " + msg)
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
	_scene.skip_auto_init = true
	root.add_child(_scene)


func _process(_delta: float) -> bool:
	if _failed or _scene == null:
		return true
	if _frame_step == 0:
		_frame_step = 1
		_scene._create_sim_bridge()
		_scene.sim.init_m1_starter_city(0x1337C01DC2A4)
		_scene._camera_rig.position = Vector3(0.0, 0.0, -3.0)
		_scene._refresh_visuals()
		_scene._update_surface_texture()
		_scene._refresh_hud()
		return false

	var sim: Node = _scene.sim
	if sim == null:
		_fail("Main scene did not initialize sim bridge.")
		return true

	# 1. Starter city economy & 4-class pool + active snowplow
	var eco0: PackedFloat32Array = sim.get_economy_snapshot()
	if eco0.size() < 19:
		_fail("Expected at least 19 economy snapshot floats (incl. trends), got %d" % eco0.size())
		return true
	if eco0[0] <= 0.0 or int(eco0[7]) != 38 or int(eco0[8]) != 6 or int(eco0[9]) != 4 or int(eco0[10]) != 4:
		_fail("Unexpected starter city economy/population: steel=%.1f op=%.0f eng=%.0f mot=%.0f sol=%.0f" % [eco0[0], eco0[7], eco0[8], eco0[9], eco0[10]])
		return true
	if sim.get_vehicle_count() < 1:
		_fail("Expected at least 1 physical snowplow vehicle.")
		return true
	var detail_buf: PackedFloat32Array = sim.get_detail_multimesh_buffer()
	if detail_buf.size() < 16 * 15:
		_fail("Expected architectural detail/pipeline instances in detail MultiMesh buffer, got %d floats." % detail_buf.size())
		return true
	if sim.can_place_building(8, -8, 2):
		_fail("can_place_building must reject overlapping Boiler tile (8, -8).")
		return true
	if sim.can_place_building(0, -4, 2):
		_fail("can_place_building must reject Grand Boulevard road tile (0, -4).")
		return true
	if not sim.can_place_building(-8, 8, 2):
		_fail("can_place_building must allow open 8x8 square lot (-8, 8).")
		return true
	print("PASS m1_starter_city b=%d d=%d c=%d v=%d steel=%.1f clock=%s" % [
		sim.get_building_count(), detail_buf.size() / 16, sim.get_citizen_count(), sim.get_vehicle_count(), eco0[0], sim.get_clock_string()
	])

	# 2. Valve inspection, open/close toggle, priority cycle & shift mode cycle
	var valve_raw: int = sim.get_entity_at_tile(-12, -8)
	if valve_raw == 0:
		_fail("Main isolation valve at (-12, -8) not found.")
		return true
	var info_open: String = sim.get_selected_inspector_text(valve_raw)
	if not info_open.contains("OPEN"):
		_fail("Expected valve inspector to report OPEN, got: " + info_open)
		return true
	sim.toggle_valve_open(valve_raw)
	var info_closed: String = sim.get_selected_inspector_text(valve_raw)
	if not info_closed.contains("CLOSED"):
		_fail("Expected valve inspector to report CLOSED after toggle, got: " + info_closed)
		return true
	sim.toggle_valve_open(valve_raw)
	sim.cycle_valve_priority(valve_raw)
	sim.cycle_valve_fluid(valve_raw)
	var info_prio: String = sim.get_selected_inspector_text(valve_raw)
	if not info_prio.contains("Critical") or not info_prio.contains("Additive"):
		_fail("Expected valve priority=Critical and fluid=Additive, got: " + info_prio)
		return true
	sim.cycle_valve_fluid(valve_raw)
	var foundry_raw: int = sim.get_entity_at_tile(-8, 0)
	sim.cycle_building_shift_mode(foundry_raw)
	var info_shift: String = sim.get_selected_inspector_text(foundry_raw)
	if not info_shift.contains("2x12h"):
		_fail("Expected foundry shift mode to cycle 1x12h -> 2x12h, got: " + info_shift)
		return true
	print("PASS m1_valve_and_shift_inspector valve=[%s] foundry=[%s]" % [info_prio, info_shift])

	# 3. Pause 0x road & heated corridor placement + live surface_rgba8 check
	sim.set_speed(0)
	var tick_before: int = sim.get_tick()
	sim.place_road(10, -4, 2) # Concrete
	sim.place_road(11, -4, 3) # Heated Corridor
	sim.step_real_time(1.0)
	if sim.get_tick() != tick_before:
		_fail("Tick advanced during Pause 0x road placement.")
		return true
	var surf: PackedByteArray = sim.get_surface_rgba8(-64, -64, 128, 128)
	var idx_concrete := ((-4 - (-64)) * 128 + (10 - (-64))) * 4
	var idx_heated := ((-4 - (-64)) * 128 + (11 - (-64))) * 4
	if surf[idx_concrete + 1] != 170 or surf[idx_heated + 1] != 255 or surf[idx_heated] != 0:
		_fail("Surface texture mismatch after road placement: concG=%d heatG=%d heatSnow=%d" % [surf[idx_concrete + 1], surf[idx_heated + 1], surf[idx_heated]])
		return true
	print("PASS m1_pause_roads_and_surface concG=%d heatG=%d" % [surf[idx_concrete + 1], surf[idx_heated + 1]])

	# 4. Overlays F1, F2, F3 distinct valid buffers
	var f1: PackedByteArray = sim.get_overlay_rgba8(1, -64, -64, 128, 128)
	var f2: PackedByteArray = sim.get_overlay_rgba8(2, -64, -64, 128, 128)
	var f3: PackedByteArray = sim.get_overlay_rgba8(3, -64, -64, 128, 128)
	if f1.size() != 128 * 128 * 4 or f2.size() != 128 * 128 * 4 or f3.size() != 128 * 128 * 4:
		_fail("Overlay F1/F2/F3 buffer sizes invalid.")
		return true
	if f1 == f2 or f2 == f3 or f1 == f3:
		_fail("Expected F1, F2, and F3 overlays to differ visually.")
		return true
	print("PASS m1_overlays_f1_f2_f3 bytes=%d" % f1.size())

	# 5. Resume 4x speed and benchmark 180 frames (<16.6ms/frame budget)
	sim.set_speed(4)
	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var elapsed_ms := float(Time.get_ticks_usec() - t0) / 1000.0
	var avg_ms := elapsed_ms / 180.0
	var eco1: PackedFloat32Array = sim.get_economy_snapshot()
	if avg_ms >= 16.6:
		_fail("M1 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	if sim.get_tick() <= tick_before + 20:
		_fail("M1 simulation did not advance enough ticks at 4x speed.")
		return true
	print("PASS m1_180_frames tick=%d steel=%.1f avg_ms=%.3f total_ms=%.1f" % [sim.get_tick(), eco1[0], avg_ms, elapsed_ms])

	_scene.queue_free()
	print("M1_GODOT_VERIFY_OK")
	quit(0)
	return true
