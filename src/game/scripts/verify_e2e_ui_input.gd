extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("E2E_VERIFY_FAIL: " + msg)
	quit(1)


func _send_key(keycode: Key, ctrl: bool = false) -> void:
	var ev := InputEventKey.new()
	ev.keycode = keycode
	ev.physical_keycode = keycode
	ev.ctrl_pressed = ctrl
	ev.pressed = true
	_scene._unhandled_input(ev)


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
		_fail("Sim bridge missing.")
		return true

	# 1. Title screen -> launch First Whiteout Expedition (Minute-0)
	_scene.open_title_screen()
	if not _scene._hud_title_open or sim.get_speed() != 0:
		_fail("Title screen failed to pause sim.")
		return true
	_scene.start_expedition_first_whiteout(20260505, 0)
	if _scene._hud_title_open or sim.get_speed() != 1:
		_fail("First Whiteout failed to start cleanly.")
		return true
	print("PASS e2e_title_and_first_whiteout")

	# 2. Keyboard build toggle (B) + hotkey slot 1 (Oil Well) + placement check on non-deposit vs West Oil seep
	_send_key(KEY_B)
	if not _scene.input_ctrl.build_mode:
		_fail("KEY_B did not enable build mode.")
		return true
	_send_key(KEY_1)
	var active_item: Dictionary = _scene.input_ctrl.get_active_build_item()
	if int(active_item["kind"]) != 21:
		_fail("KEY_1 inside build mode did not pick Oil Well (21), got %d" % int(active_item["kind"]))
		return true
	var err_bad: int = sim.get_placement_error(8, 8, 21)
	if err_bad != 4: # RequiresOilDeposit
		_fail("Expected RequiresOilDeposit (4) on (8,8), got %d" % err_bad)
		return true
	var err_oil: int = sim.get_placement_error(-16, -8, 21)
	if err_oil != 0:
		_fail("Expected Ok (0) on West Oil seep (-16,-8), got %d" % err_oil)
		return true
	sim.place_building(-16, -8, 21, 0)
	_send_key(KEY_ESCAPE)
	if _scene.input_ctrl.build_mode:
		_fail("KEY_ESCAPE did not exit build mode.")
		return true
	print("PASS e2e_build_hotkey_deposit_placement")

	# 3. Cycle F1–F5 overlays via real keyboard events
	for fkey in [KEY_F1, KEY_F2, KEY_F3, KEY_F4, KEY_F5]:
		_send_key(fkey)
	if _scene.input_ctrl.overlay_mode != 5:
		_fail("KEY_F5 did not activate overlay 5.")
		return true
	_send_key(KEY_F5)
	print("PASS e2e_overlay_keys_f1_to_f5")

	# 4. System modal scrim + pause + atomic save/load slot 1 + settings.cfg round-trip
	_send_key(KEY_F10)
	if not _scene._hud_system_open or sim.get_speed() != 0:
		_fail("KEY_F10 did not open system modal and pause.")
		return true
	if _scene.hud_coord.system_overlay == null or not _scene.hud_coord.system_overlay.visible:
		_fail("System modal scrim did not become visible.")
		return true
	var h0: String = sim.get_state_hash_hex()
	if not _scene.save_slot(1):
		_fail("Atomic save_slot(1) failed.")
		return true
	if not _scene.load_slot(1) or sim.get_state_hash_hex() != h0:
		_fail("Atomic load_slot(1) failed hash parity.")
		return true
	_scene.session_ctrl.save_settings()
	_scene.session_ctrl.load_settings()
	_send_key(KEY_ESCAPE)
	if _scene._hud_system_open:
		_fail("KEY_ESCAPE did not close system modal.")
		return true
	print("PASS e2e_system_scrim_atomic_save_and_settings")

	# 5. Live 4-locale round-trip (en -> pt_BR -> es -> de -> en)
	for loc in ["pt_BR", "es", "de", "en"]:
		_scene.apply_locale(loc)
		if TranslationServer.get_locale() != loc:
			_fail("Locale switch failed for " + loc)
			return true
	if TranslationServer.translate("UI_SYS_TITLE") != "COLD CRANK — SYSTEM":
		_fail("English restore mismatch after 4-locale switch.")
		return true
	print("PASS e2e_4_locale_round_trip")

	_scene.queue_free()
	print("E2E_UI_INPUT_VERIFY_OK")
	quit(0)
	return true
