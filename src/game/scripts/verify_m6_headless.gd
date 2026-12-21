extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M6_VERIFY_FAIL: " + msg)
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

	# 1. Verify Steam Pause/System menu freezes sim to 0x and restores speed
	sim.set_speed(2)
	_scene._toggle_system_menu()
	if not _scene._hud_system_open or sim.get_speed() != 0:
		_fail("System menu did not open and pause simulation.")
		return true
	_scene._toggle_system_menu()
	if _scene._hud_system_open or sim.get_speed() != 2:
		_fail("Closing system menu did not restore previous speed.")
		return true
	print("PASS m6_system_menu_pause_resume")

	# 2. Verify Disk Save/Load Slot 1 (user://saves/slot_1.ccsv) exact hash parity!
	var hash_saved: String = sim.get_state_hash_hex()
	if not _scene.save_slot(1):
		_fail("save_slot(1) failed.")
		return true
	sim.step_real_time(0.5)
	var hash_moved: String = sim.get_state_hash_hex()
	if hash_moved == hash_saved:
		_fail("Simulation did not advance before load test.")
		return true
	if not _scene.load_slot(1):
		_fail("load_slot(1) failed.")
		return true
	var hash_loaded: String = sim.get_state_hash_hex()
	if hash_loaded != hash_saved:
		_fail("Disk Save/Load hash mismatch: saved=%s loaded=%s" % [hash_saved, hash_loaded])
		return true
	print("PASS m6_disk_save_load_slot1 hash=%s" % hash_loaded)

	# 3. Verify Audio volumes & Graphics Preset (Steam Deck vs High) + Locale refresh
	if _scene._audio != null:
		_scene._audio.set_volumes(-20.0, 0.5, 0.8)
		if absf(_scene._audio._master_db - (-20.0)) > 0.01 or absf(_scene._audio._ambience_scale - 0.5) > 0.01:
			_fail("Audio set_volumes did not persist.")
			return true
	_scene.apply_graphics_preset("Steam Deck")
	if _scene._snow_particles.amount != 140 or _scene._world_env.environment.ssao_enabled:
		_fail("Steam Deck graphics preset did not disable SSAO / lower snow particles.")
		return true
	_scene.apply_graphics_preset("High")
	if _scene._snow_particles.amount != 380 or not _scene._world_env.environment.ssao_enabled:
		_fail("High graphics preset did not restore SSAO / snow particles.")
		return true
	_scene.apply_locale("en")
	if TranslationServer.translate("UI_SYS_TITLE") != "COLD CRANK — SYSTEM":
		_fail("Locale translation mismatch for UI_SYS_TITLE.")
		return true
	print("PASS m6_settings_audio_deck_locale")

	# 4. Verify Achievements readout & Diplomacy panel toggle
	sim.issue_diplomacy_action(3, 3)
	sim.set_speed(4)
	for _i in range(40):
		sim.step_real_time(0.25)
	var ach: String = sim.get_achievements_unlocked()
	if not ach.contains("ACH_DIPLOMACY_CONVOY"):
		_fail("Expected ACH_DIPLOMACY_CONVOY unlocked after trade convoy, got: " + ach)
		return true
	print("PASS m6_achievements ach=[%s]" % ach)

	# 5. 180 continuous frames budget (< 16.6 ms/frame)
	sim.set_speed(1)
	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms := (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M6 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m6_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M6_GODOT_VERIFY_OK")
	quit(0)
	return true
