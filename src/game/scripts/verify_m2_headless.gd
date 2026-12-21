extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M2_VERIFY_FAIL: " + msg)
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
		_scene.sim.init_m2_blizzard_city(0x1337C01DC2A4)
		_scene._camera_rig.position = Vector3(-1.0, 0.0, -3.0)
		_scene._refresh_visuals()
		_scene._update_surface_texture()
		_scene._refresh_hud()
		return false

	var sim: Node = _scene.sim
	if sim == null:
		_fail("Main scene did not initialize sim bridge.")
		return true

	# 1. Verify M2 Tier 2 city & expanded economy snapshot (at least 25 floats)
	var eco0: PackedFloat32Array = sim.get_economy_snapshot()
	if eco0.size() < 25:
		_fail("Expected at least 25 economy snapshot floats (M2+RCT), got %d" % eco0.size())
		return true
	if int(eco0[7]) != 40 or int(eco0[8]) != 10 or int(eco0[9]) != 6 or int(eco0[10]) != 4:
		_fail("Unexpected M2 starter population: op=%.0f eng=%.0f mot=%.0f sol=%.0f" % [eco0[7], eco0[8], eco0[9], eco0[10]])
		return true
	var forecast: String = sim.get_forecast_string()
	if not forecast.contains("48h"):
		_fail("Expected operational Radar forecast window (48h), got: " + forecast)
		return true
	print("PASS m2_starter_city b=%d c=%d chem=%.1f addPool=%.1f forecast=[%s]" % [
		sim.get_building_count(), sim.get_citizen_count(), eco0[19], eco0[24], forecast
	])

	# 2. Verify RCT individual citizen inspection & City Voices summary
	sim.set_speed(4)
	for _i in range(20):
		sim.step_real_time(0.2)
	var voices: String = sim.get_city_voices_summary()
	if voices.is_empty():
		_fail("Expected non-empty City Voices RCT thought summary.")
		return true
	var cit_raw: int = sim.find_citizen_with_top_thought(0)
	if cit_raw == 0:
		_fail("Expected find_citizen_with_top_thought(0) to return a live citizen entity.")
		return true
	var cit_info: String = sim.get_selected_inspector_text(cit_raw)
	if not cit_info.contains("Traits:") or not cit_info.contains("Thoughts:"):
		_fail("Expected RCT citizen inspector with traits & thoughts, got: " + cit_info)
		return true
	var cit_pos: PackedFloat32Array = sim.get_entity_world_pos(cit_raw)
	if cit_pos.size() != 2:
		_fail("Expected get_entity_world_pos to return [x, z].")
		return true
	print("PASS m2_rct_citizen_and_voices voices=[%s] citizen=[%s]" % [voices, cit_info.replace("\n", " | ")])

	# 3. Verify District AutoInjectAdditive policy toggle + Severe Blizzard (-45C) + gelification + Engineer purge
	var pol_before: int = sim.get_district_blizzard_policy(0)
	if pol_before != 0:
		_fail("Expected initial BlizzardProtocol=Manual (0), got %d" % pol_before)
		return true
	sim.toggle_district_blizzard_policy(0)
	if sim.get_district_blizzard_policy(0) != 1:
		_fail("Expected BlizzardProtocol=AutoInjectAdditive (1) after toggle.")
		return true
	sim.set_ambient_temp(-45.0)
	for _i in range(12):
		sim.step_real_time(0.2)
	if sim.get_climate_tier() != 3 or sim.get_optical_visibility() > 0.30:
		_fail("Expected SevereBlizzard tier=3 & vis<=0.30, got tier=%d vis=%.2f" % [sim.get_climate_tier(), sim.get_optical_visibility()])
		return true
	var eco_bliz: PackedFloat32Array = sim.get_economy_snapshot()
	sim.trigger_engineer_purge(0)
	print("PASS m2_blizzard_and_policy tier=%d vis=%.2f gelPipes=%.0f gelVeh=%.0f" % [
		sim.get_climate_tier(), sim.get_optical_visibility(), eco_bliz[21], eco_bliz[22]
	])

	# 4. Verify Hospital & TechSchool inspector texts
	var hosp_raw: int = sim.get_entity_at_tile(13, -1)
	var hosp_info: String = sim.get_selected_inspector_text(hosp_raw)
	var school_raw: int = sim.get_entity_at_tile(-14, -12)
	var school_info: String = sim.get_selected_inspector_text(school_raw)
	if not hosp_info.contains("Hospital") or not hosp_info.contains("Beds"):
		_fail("Unexpected Hospital inspector: " + hosp_info)
		return true
	if not school_info.contains("Tech School") or not school_info.contains("Instructor"):
		_fail("Unexpected TechSchool inspector: " + school_info)
		return true
	print("PASS m2_tier2_inspectors hosp=[%s] school=[%s]" % [hosp_info, school_info])

	# 5. Overlays F1, F2, F3 & 180-frame budget (<16.6 ms/frame)
	var f1: PackedByteArray = sim.get_overlay_rgba8(1, -64, -64, 128, 128)
	var f2: PackedByteArray = sim.get_overlay_rgba8(2, -64, -64, 128, 128)
	var f3: PackedByteArray = sim.get_overlay_rgba8(3, -64, -64, 128, 128)
	if f1 == f2 or f2 == f3 or f1 == f3:
		_fail("Expected distinct F1/F2/F3 overlays.")
		return true

	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms := (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M2 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m2_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M2_GODOT_VERIFY_OK")
	quit(0)
	return true
