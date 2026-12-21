extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M3_VERIFY_FAIL: " + msg)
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
		_scene._create_sim_bridge()
		_scene.sim.init_m3_slice_city(0x1337C01DC2A4)
		_scene._refresh_visuals()
		_scene._update_surface_texture()
		_scene._refresh_hud()
		_frame_step = 1
		return false

	var sim: Node = _scene.sim
	if sim == null:
		_fail("Main scene did not initialize sim bridge.")
		return true

	# 1. Verify M3 vertical slice economy snapshot (31 floats), Bunkers, Half-Track, RubbleTractor & Milestones
	var eco0: PackedFloat32Array = sim.get_economy_snapshot()
	if eco0.size() != 31:
		_fail("Expected 31 economy snapshot floats (M3), got %d" % eco0.size())
		return true
	if eco0[25] < 40.0:
		_fail("Expected starter physical Ammo >= 40, got %.1f" % eco0[25])
		return true
	var ms: String = sim.get_milestones_summary()
	if not ms.contains("MILESTONES"):
		_fail("Expected populated Milestones summary, got: " + ms)
		return true
	var bunker_raw: int = sim.get_entity_at_tile(-24, -1)
	var bunker_txt: String = sim.get_selected_inspector_text(bunker_raw)
	if not bunker_txt.contains("Bunker") or not bunker_txt.contains("HP") or not bunker_txt.contains("COVER"):
		_fail("Expected Bunker combat inspector, got: " + bunker_txt)
		return true
	# End-to-end i18n check: Godot TranslationServer + runtime C# LocalizationTable override + entity kind
	if TranslationServer.translate("UI_OVERLAY_HEAT") != "F1 Heat":
		_fail("Expected TranslationServer UI_OVERLAY_HEAT='F1 Heat', got: " + TranslationServer.translate("UI_OVERLAY_HEAT"))
		return true
	if sim.get_entity_kind(bunker_raw) != 6:
		_fail("Expected Bunker entity_kind=6, got %d" % sim.get_entity_kind(bunker_raw))
		return true
	sim.apply_localization_utf8("SIM_BLD_BUNKER\tBUNKER_I18N_TEST\n".to_utf8_buffer())
	if not sim.get_selected_inspector_text(bunker_raw).contains("BUNKER_I18N_TEST"):
		_fail("Expected runtime apply_localization_utf8 override on Bunker inspector.")
		return true
	sim.apply_localization_utf8("SIM_BLD_BUNKER\tBunker\n".to_utf8_buffer())
	print("PASS m3_slice_boot b=%d c=%d v=%d ammo=%.1f bunker=[%s]" % [
		sim.get_building_count(), sim.get_citizen_count(), sim.get_vehicle_count(), eco0[25], bunker_txt
	])

	# 2. Verify Box Select (military vs Alt civil), Control Group 1 & RTS Order
	var mil_sel: int = sim.box_select_units(-26.0, -14.0, -12.0, 2.0, false)
	if mil_sel < 2 or sim.get_selected_combat_count() != mil_sel:
		_fail("Expected military box select >= 2, got %d" % mil_sel)
		return true
	sim.save_control_group(1)
	sim.box_select_units(80.0, 80.0, 90.0, 90.0, false)
	var rec: int = sim.recall_control_group(1)
	if rec != mil_sel:
		_fail("Control group 1 recall mismatch: expected %d got %d" % [mil_sel, rec])
		return true
	sim.issue_rts_order(-12.0, -3.0)
	var civ_sel: int = sim.box_select_units(-9.0, -1.0, -3.0, 5.0, true)
	if civ_sel < 1:
		_fail("Expected civil box select to pick RubbleTractor, got %d" % civ_sel)
		return true
	print("PASS m3_box_select_and_groups mil=%d recalled=%d civ=%d" % [mil_sel, rec, civ_sel])

	# 3. Emergency Militia toggle (0 -> 4 -> 0)
	sim.toggle_militia_mobilization()
	var eco_m1: PackedFloat32Array = sim.get_economy_snapshot()
	if int(eco_m1[30]) != 4:
		_fail("Expected MilitiaCount=4 after mobilization, got %.0f" % eco_m1[30])
		return true
	sim.toggle_militia_mobilization()
	var eco_m0: PackedFloat32Array = sim.get_economy_snapshot()
	if int(eco_m0[30]) != 0:
		_fail("Expected MilitiaCount=0 after demobilization, got %.0f" % eco_m0[30])
		return true
	print("PASS m3_militia_toggle 0->4->0")

	# 4. Nomad Raid spawn, audio cues & Severe Blizzard (-45C)
	sim.set_ambient_temp(-45.0)
	sim.spawn_nomad_raid()
	sim.set_speed(2)
	for _i in range(6):
		sim.step_real_time(0.2)
	var eco_raid: PackedFloat32Array = sim.get_economy_snapshot()
	if int(eco_raid[29]) < 1:
		_fail("Expected active Nomad Raiders >= 1, got %.0f" % eco_raid[29])
		return true
	var evs: PackedFloat32Array = sim.drain_audio_events()
	if evs.size() < 4:
		_fail("Expected audio cues emitted by raid/siren, got %d floats" % evs.size())
		return true
	print("PASS m3_raid_and_audio raiders=%.0f audio_cues=%d" % [eco_raid[29], evs.size() / 4])

	# 5. Distinct F1..F5 overlays (128x128x4)
	var overlays: Array[PackedByteArray] = []
	for m in range(1, 6):
		var buf: PackedByteArray = sim.get_overlay_rgba8(m, -64, -64, 128, 128)
		if buf.size() != 128 * 128 * 4:
			_fail("Overlay F%d wrong byte length: %d" % [m, buf.size()])
			return true
		for prev in overlays:
			if prev == buf:
				_fail("Overlay F%d matched an earlier overlay!" % m)
				return true
		overlays.append(buf)
	print("PASS m3_overlays_f1_to_f5_distinct")

	# 6. Portable binary Save/Load parity via GDExtension C-ABI!
	var save_bytes: PackedByteArray = sim.save_portable_bytes()
	if save_bytes.size() < 1000:
		_fail("Portable save too small: %d bytes" % save_bytes.size())
		return true
	var hash_before: String = sim.get_state_hash_hex()
	var loaded_ok: bool = sim.load_portable_bytes(save_bytes)
	if not loaded_ok:
		_fail("load_portable_bytes returned false.")
		return true
	var hash_after: String = sim.get_state_hash_hex()
	if hash_before != hash_after:
		_fail("Save/Load hash mismatch: before=%s after=%s" % [hash_before, hash_after])
		return true
	# Advance 20 ticks after load and confirm deterministic continuation against reference bytes
	sim.set_speed(2)
	for _i in range(20):
		sim.step_real_time(0.05)
	var hash_loaded_20: String = sim.get_state_hash_hex()
	sim.load_portable_bytes(save_bytes)
	sim.set_speed(2)
	for _i in range(20):
		sim.step_real_time(0.05)
	var hash_replay_20: String = sim.get_state_hash_hex()
	if hash_loaded_20 != hash_replay_20:
		_fail("Post-load 20-tick determinism mismatch: %s vs %s" % [hash_loaded_20, hash_replay_20])
		return true
	print("PASS m3_portable_save_load bytes=%d hash=%s replay20=%s" % [save_bytes.size(), hash_after, hash_replay_20])

	# 7. 180 continuous frames budget (< 16.6 ms/frame)
	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms := (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M3 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m3_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M3_GODOT_VERIFY_OK")
	quit(0)
	return true
