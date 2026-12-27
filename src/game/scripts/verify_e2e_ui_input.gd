extends SceneTree

## Real E2E UI & Input verification gate dispatching actual events via root.push_input(ev):
## Title screen -> First Whiteout -> keyboard/gamepad actions -> real button clicks ->
## modal scrim click-blocking -> automatic settings.cfg persistence -> rotated box-select &
## RMB order -> Demolish -> 4-locale rendered text check -> full client reset on load_slot(1)
## -> zero-overlap & zero-clipping bounding-box assertions across 5 resolution/scale layouts.

var _scene: Node = null
var _failed: bool = false
var _phase: int = 0
var _wait_frames: int = 0
var _saved_hash: String = ""
var _paused_ffi_u0: int = 0
var _layout_idx: int = 0
const LAYOUTS := [
	[1280, 720, 1.0],
	[1280, 800, 1.25],
	[1280, 720, 1.5],
	[1920, 1080, 1.0],
	[2560, 1080, 1.0],
]


func _fail(msg: String) -> void:
	_failed = true
	printerr("E2E_VERIFY_FAIL: " + msg)
	quit(1)


func _push_key(phys: Key, pressed: bool = true, ctrl: bool = false) -> void:
	var ev := InputEventKey.new()
	ev.keycode = phys
	ev.physical_keycode = phys
	ev.ctrl_pressed = ctrl
	ev.pressed = pressed
	root.push_input(ev)


func _push_joy_btn(btn: JoyButton, pressed: bool = true) -> void:
	var ev := InputEventJoypadButton.new()
	ev.button_index = btn
	ev.pressed = pressed
	root.push_input(ev)


func _push_mouse_btn(pos: Vector2, btn: MouseButton, pressed: bool) -> void:
	var ev := InputEventMouseButton.new()
	ev.position = pos
	ev.global_position = pos
	ev.button_index = btn
	ev.pressed = pressed
	root.push_input(ev)


func _push_mouse_move(pos: Vector2, rel: Vector2 = Vector2.ZERO) -> void:
	var ev := InputEventMouseMotion.new()
	ev.position = pos
	ev.global_position = pos
	ev.relative = rel
	root.push_input(ev)


func _click_control_center(ctrl: Control) -> void:
	var c := root.get_final_transform() * ctrl.get_global_rect().get_center()
	_push_mouse_move(c)
	_push_mouse_btn(c, MOUSE_BUTTON_LEFT, true)
	_push_mouse_btn(c, MOUSE_BUTTON_LEFT, false)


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
	root.size = Vector2i(1280, 720)
	root.add_child(_scene)


func _check_layout_no_overlap(label: String) -> bool:
	var hud = _scene.hud_coord
	var vp: Vector2 = hud.gameplay_root.get_viewport_rect().size
	var named := [
		["res_console", hud.res_console],
		["gauge_cluster", hud.gauge_cluster],
		["tr_panel", hud.tr_panel],
		["crt_radar", hud.crt_radar],
		["build_dock", hud.build_dock],
		["overlay_legend", hud.overlay_legend_panel],
		["citizen_panel", hud.citizen_panel],
		["onboarding_panel", hud.onboarding_panel],
		["district_panel", hud.district_panel],
		["milestones_panel", hud.milestones_panel],
		["diplo_panel", hud.diplo_panel],
		["alert_col", hud.alert_col],
		["voices_btn", hud.voices_btn],
		["toast_label", hud.toast_label],
		["ultimatum_panel", hud.ultimatum_panel],
	]
	var rects: Array[Array] = []
	for pair in named:
		var ctrl := pair[1] as Control
		if ctrl == null or not ctrl.visible:
			continue
		var r := ctrl.get_global_rect()
		if r.size.x < 1.0 or r.size.y < 1.0:
			continue
		# Zero clipping outside viewport bounds (2px rounding tolerance)
		if r.position.x < -2.0 or r.position.y < -2.0 or r.end.x > vp.x + 2.0 or r.end.y > vp.y + 2.0:
			_fail("Layout %s clipped %s rect=%s outside vp=%s" % [label, pair[0], str(r), str(vp)])
			return false
		rects.append([pair[0], r])
	for i in range(rects.size()):
		for j in range(i + 1, rects.size()):
			var ra: Rect2 = rects[i][1]
			var rb: Rect2 = rects[j][1]
			var inter := ra.intersection(rb)
			if inter.size.x > 2.0 and inter.size.y > 2.0:
				_fail("Layout %s overlap %s %s vs %s %s (inter=%s)" % [label, rects[i][0], str(ra), rects[j][0], str(rb), str(inter)])
				return false
	return true


func _process(_delta: float) -> bool:
	if _failed or _scene == null:
		return true
	if _wait_frames > 0:
		_wait_frames -= 1
		return false

	var sim: Node = _scene.sim
	var hud = _scene.hud_coord
	if sim == null or hud == null:
		_fail("Sim bridge or hud_coord missing.")
		return true

	match _phase:
		0:
			# Phase 0: Start Title Screen -> click/launch First Whiteout Expedition
			_scene.open_title_screen()
			if not hud.title_open or sim.get_speed() != 0:
				_fail("Title screen failed to pause sim.")
				return true
			_scene.start_expedition_first_whiteout(20260505, 0)
			if hud.title_open or sim.get_speed() != 1:
				_fail("First Whiteout failed to start cleanly.")
				return true
			print("PASS e2e_title_and_first_whiteout")
			_phase = 1
			_wait_frames = 2
			return false
		1:
			# Phase 1: Real push_input keyboard build toggle + hotkey + gamepad LB/RB tab switch
			_push_key(KEY_B, true)
			_push_key(KEY_B, false)
			if not _scene.input_ctrl.build_mode:
				_fail("push_input KEY_B did not enable build mode.")
				return true
			_push_key(KEY_1, true)
			_push_key(KEY_1, false)
			if int(_scene.input_ctrl.get_active_build_item()["kind"]) != 21:
				_fail("push_input KEY_1 did not pick Oil Well (21).")
				return true
			var cat_before: int = _scene.input_ctrl.build_cat_index
			_push_joy_btn(JOY_BUTTON_RIGHT_SHOULDER, true)
			_push_joy_btn(JOY_BUTTON_RIGHT_SHOULDER, false)
			if _scene.input_ctrl.build_cat_index == cat_before:
				_fail("Gamepad RB (build_tab_next) did not switch build tab.")
				return true
			_push_joy_btn(JOY_BUTTON_LEFT_SHOULDER, true)
			_push_joy_btn(JOY_BUTTON_LEFT_SHOULDER, false)
			if _scene.input_ctrl.build_cat_index != cat_before:
				_fail("Gamepad LB (build_tab_prev) did not restore build tab.")
				return true
			# Place Oil Well on West seep, verify placement errors
			if sim.get_placement_error(8, 8, 21) != 4 or sim.get_placement_error(-16, -8, 21) != 0:
				_fail("Oil Well deposit placement check mismatch.")
				return true
			sim.place_building(-16, -8, 21, 0)
			_push_key(KEY_ESCAPE, true)
			_push_key(KEY_ESCAPE, false)
			if _scene.input_ctrl.build_mode:
				_fail("push_input KEY_ESCAPE did not exit build mode.")
				return true
			print("PASS e2e_push_input_build_and_gamepad_tabs")
			_phase = 2
			_wait_frames = 2
			return false
		2:
			# Phase 2: Rotated camera drag box-select over starting squad + RMB order + real Demolish on player building
			_scene._camera_rig.position = Vector3(-4.5, 0.0, 0.0)
			_scene._camera_rig.set_yaw_rad(1.15)
			var xf := root.get_final_transform()
			var p0 := xf * Vector2(100, 120)
			var p1 := xf * Vector2(1180, 620)
			var pr := xf * Vector2(660, 380)
			_push_mouse_btn(p0, MOUSE_BUTTON_LEFT, true)
			_push_mouse_move(p1, p1 - p0)
			_push_mouse_btn(p1, MOUSE_BUTTON_LEFT, false)
			if sim.get_selected_combat_count() <= 0:
				_fail("Rotated box-select failed to select any combat unit.")
				return true
			var sq_pre: PackedFloat32Array = sim.get_archetype_multimesh_buffer(13)
			var sq_pos0 := Vector2(sq_pre[3], sq_pre[11]) if sq_pre.size() >= 12 else Vector2.ZERO
			_push_mouse_btn(pr, MOUSE_BUTTON_RIGHT, true)
			_push_mouse_btn(pr, MOUSE_BUTTON_RIGHT, false)
			var sq_summary_pre: String = sim.get_selected_units_summary()
			sim.step_real_time(1.5)
			var sq_post: PackedFloat32Array = sim.get_archetype_multimesh_buffer(13)
			var sq_pos1 := Vector2(sq_post[3], sq_post[11]) if sq_post.size() >= 12 else Vector2.ZERO
			if sq_pre.size() < 12 or sq_post.size() < 12 or sq_pos1.distance_to(sq_pos0) < 0.25:
				_fail("RMB unit order produced insufficient displacement (p0=%s p1=%s dist=%.3f pre=%d post=%d sel=%d sum=%s)." % [str(sq_pos0), str(sq_pos1), sq_pos1.distance_to(sq_pos0), sq_pre.size(), sq_post.size(), sim.get_selected_combat_count(), sq_summary_pre])
				return true
			var well_ent: int = sim.get_entity_at_tile(-16, -8)
			if well_ent == 0:
				_fail("Placed Oil Well missing for Demolish test.")
				return true
			var steel_before: float = sim.get_economy_snapshot()[0]
			if not sim.demolish_building(well_ent):
				_fail("Demolish of player Oil Well returned false.")
				return true
			if sim.get_economy_snapshot()[0] <= steel_before:
				_fail("Demolish did not refund Steel.")
				return true
			print("PASS e2e_rotated_box_select_rmb_and_demolish")
			_phase = 25
			_wait_frames = 2
			return false
		25:
			# Phase 2.5: Clear combat selection so build_dock exits inspect mode, then test gamepad DPAD + A
			_scene.input_ctrl.clear_selection()
			hud.refresh_hud()
			hud.build_dock.grab_focus()
			_push_joy_btn(JOY_BUTTON_DPAD_RIGHT, true)
			_push_joy_btn(JOY_BUTTON_DPAD_RIGHT, false)
			_push_joy_btn(JOY_BUTTON_A, true)
			_push_joy_btn(JOY_BUTTON_A, false)
			if not _scene.input_ctrl.build_mode:
				_fail("Gamepad DPAD_RIGHT + A inside focused build_dock did not enter build mode (inspect=%s slot=%d)." % [str(hud.build_dock._inspect_mode), int(hud.build_dock._hovered_slot_idx)])
				return true
			# Release focus from build_dock must hide _hover_card
			hud.build_dock.release_focus()
			if hud.build_dock._hover_card.visible:
				_fail("build_dock.release_focus() did not hide _hover_card.")
				return true
			# JOY_BUTTON_B cancels build mode cleanly during gameplay
			_push_joy_btn(JOY_BUTTON_B, true)
			_push_joy_btn(JOY_BUTTON_B, false)
			if _scene.input_ctrl.build_mode:
				_fail("JOY_BUTTON_B did not cancel active build mode.")
				return true
			# JOY_BUTTON_BACK opens System Menu, JOY_BUTTON_B closes it
			_push_joy_btn(JOY_BUTTON_BACK, true)
			_push_joy_btn(JOY_BUTTON_BACK, false)
			if not hud.system_open:
				_fail("JOY_BUTTON_BACK did not open System Menu.")
				return true
			_push_joy_btn(JOY_BUTTON_B, true)
			_push_joy_btn(JOY_BUTTON_B, false)
			if hud.system_open:
				_fail("JOY_BUTTON_B did not close System Menu.")
				return true
			# Selecting BuildingSnowplowGarage (27) exposes dual_queue_btns[0] (Plow 25)
			sim.place_building(8, -8, 27, 0)
			var gar_ent: int = sim.get_entity_at_tile(8, -8)
			if gar_ent == 0:
				_fail("Could not place BuildingSnowplowGarage for queue UI test.")
				return true
			_scene.input_ctrl.selected_entity_raw = gar_ent
			hud.refresh_hud()
			if not hud.dual_queue_btns[0].visible:
				_fail("Selecting BuildingSnowplowGarage did not show Plow 25 button (dual_queue_btns[0]).")
				return true
			_scene.input_ctrl.clear_selection()
			hud.refresh_hud()
			# Verify manual pause is preserved when opening & closing System modal
			_scene.input_ctrl.set_speed(0)
			_scene.session_ctrl.toggle_system_menu()
			if not hud.system_open or sim.get_speed() != 0:
				_fail("toggle_system_menu failed to open paused.")
				return true
			_scene.session_ctrl.toggle_system_menu()
			if hud.system_open or sim.get_speed() != 0:
				_fail("toggle_system_menu failed to preserve manual pause (speed=%d)." % sim.get_speed())
				return true
			_scene.input_ctrl.set_speed(1)
			print("PASS e2e_gamepad_dock_and_pause_preserve")
			_phase = 3
			_wait_frames = 2
			return false
		3:
			# Phase 3: F1-F5 overlays + System modal scrim click-blocking + auto settings.cfg save
			for fkey in [KEY_F1, KEY_F2, KEY_F3, KEY_F4, KEY_F5]:
				_push_key(fkey, true)
				_push_key(fkey, false)
			if _scene.input_ctrl.overlay_mode != 5:
				_fail("push_input KEY_F5 did not activate overlay 5.")
				return true
			_push_key(KEY_F10, true)
			_push_key(KEY_F10, false)
			if not hud.system_open or sim.get_speed() != 0 or not hud.system_overlay.visible:
				_fail("push_input KEY_F10 did not open System modal + scrim + pause.")
				return true
			# Click behind modal scrim over live viewport — must NOT select any entity or start box select
			_scene.input_ctrl.clear_selection()
			_push_mouse_btn(Vector2(640, 360), MOUSE_BUTTON_LEFT, true)
			_push_mouse_btn(Vector2(640, 360), MOUSE_BUTTON_LEFT, false)
			_push_mouse_btn(Vector2(20, 360), MOUSE_BUTTON_LEFT, true)
			_push_mouse_btn(Vector2(20, 360), MOUSE_BUTTON_LEFT, false)
			if _scene.input_ctrl.box_selecting or _scene.input_ctrl.selected_entity_raw != 0:
				_fail("System modal scrim failed to block click-through.")
				return true
			# Wait 2 frames for System modal layout pass at 1280x720 before real button click
			_phase = 31
			_wait_frames = 2
			return false
		31:
			# Verify settings.cfg written automatically by real click on Colorblind button in System UI
			if FileAccess.file_exists("user://settings.cfg"):
				DirAccess.remove_absolute(ProjectSettings.globalize_path("user://settings.cfg"))
			var cb_btn: Button = hud._cb_btn
			if cb_btn == null:
				_fail("Colorblind button missing in System UI.")
				return true
			_click_control_center(cb_btn)
			if not hud.colorblind_mode or not FileAccess.file_exists("user://settings.cfg"):
				_fail("Clicking colorblind button did not enable mode and auto-save settings.cfg (cb=%s rect=%s vp=%s)." % [str(hud.colorblind_mode), str(cb_btn.get_global_rect()), str(root.size)])
				return true
			# Verify settings.cfg reload actually restores colorblind_mode == true
			hud.set_colorblind_mode(false)
			_scene.session_ctrl.load_settings()
			if not hud.colorblind_mode:
				_fail("load_settings() did not restore colorblind_mode=true from settings.cfg.")
				return true
			_click_control_center(cb_btn)
			if hud.colorblind_mode:
				_fail("Second click on colorblind button did not restore mode to false.")
				return true
			# Save state before mutating camera/ticks/overlay
			_saved_hash = sim.get_state_hash_hex()
			if not _scene.save_slot(1):
				_fail("Atomic save_slot(1) failed.")
				return true
			_push_key(KEY_ESCAPE, true)
			_push_key(KEY_ESCAPE, false)
			if hud.system_open:
				_fail("push_input KEY_ESCAPE did not close System modal.")
				return true
			# Mutate ticks, camera, build mode, overlay — then load_slot(1) and verify FULL reset!
			sim.step_real_time(2.0)
			_scene._camera_rig.position = Vector3(88.0, 0.0, -77.0)
			_scene.input_ctrl.build_mode = true
			if not _scene.load_slot(1):
				_fail("Atomic load_slot(1) failed.")
				return true
			if sim.get_state_hash_hex() != _saved_hash:
				_fail("load_slot(1) hash mismatch.")
				return true
			if _scene.input_ctrl.build_mode or _scene.input_ctrl.overlay_mode != 0:
				_fail("load_slot(1) did not reset build_mode/overlay_mode.")
				return true
			if _scene._camera_rig.position.distance_to(Vector3(0.0, 0.0, 2.0)) > 0.1:
				_fail("load_slot(1) did not reset camera position.")
				return true
			print("PASS e2e_scrim_settings_and_full_reset_load")
			_phase = 4
			_wait_frames = 2
			return false
		4:
			# Phase 4: 4-locale switch verifying real rendered widget text differs (pt_BR != en)
			_scene.apply_locale("pt_BR")
			var pt_ms: String = hud.milestones_btn.text
			var pt_diplo: String = hud.diplo_btn.text
			if pt_ms != "Marcos" or pt_diplo != "Diplomacia":
				_fail("pt_BR rendered widget text did not change from English (ms=%s diplo=%s)." % [pt_ms, pt_diplo])
				return true
			if SimLocaleKeys.SIM_KEYS.size() < 100:
				_fail("SimLocaleKeys.SIM_KEYS unexpectedly small (%d)." % SimLocaleKeys.SIM_KEYS.size())
				return true
			var prev_bpol: int = sim.get_district_blizzard_policy(0)
			if prev_bpol == 0:
				sim.toggle_district_blizzard_policy(0)
			var pt_dist: String = sim.get_district_summary(0)
			if prev_bpol == 0:
				sim.toggle_district_blizzard_policy(0)
			if not pt_dist.contains("Auto-Injeção") or TranslationServer.translate("SIM_PHASE_GARRISONED") != "Guarnecido":
				_fail("pt_BR SIM_* translation missing via SimLocaleKeys (dist=%s garrison=%s)." % [pt_dist, TranslationServer.translate("SIM_PHASE_GARRISONED")])
				return true
			for loc in ["es", "de", "en"]:
				_scene.apply_locale(loc)
				if TranslationServer.get_locale() != loc:
					_fail("Locale switch failed for " + loc)
					return true
			if hud.menu_btn.text != "Menu" or TranslationServer.translate("UI_SYS_TITLE") != "COLD CRANK — SYSTEM":
				_fail("English restore mismatch after 4-locale round-trip.")
				return true
			print("PASS e2e_4_locale_rendered_widgets")
			# Check German (longest strings) with onboarding, right drawers & toast visible
			_scene.apply_locale("de")
			hud.onboarding_dismissed = false
			hud.milestones_open = true
			hud.diplo_open = true
			_scene.input_ctrl.overlay_mode = 1
			hud.show_toast(tr("UI_TOAST_ULT_REFUSED"))
			root.size = Vector2i(1280, 720)
			root.content_scale_factor = 1.0
			hud.ui_scale = 1.0
			hud.relayout_hud()
			hud.refresh_hud()
			_phase = 7
			_wait_frames = 2
			return false
		7:
			if not _check_layout_no_overlap("de_1280x720@1.00_drawers"):
				return true
			print("PASS e2e_de_locale_drawer_layout")
			_scene.apply_locale("en")
			_scene.input_ctrl.set_speed(0)
			_phase = 8
			_wait_frames = 2
			return false
		8:
			_paused_ffi_u0 = _scene.world_renderer.debug_ffi_uploads
			_phase = 9
			_wait_frames = 5
			return false
		9:
			var u1: int = _scene.world_renderer.debug_ffi_uploads
			if u1 != _paused_ffi_u0:
				_fail("Paused FFI uploads incremented from %d to %d over 5 frames." % [_paused_ffi_u0, u1])
				return true
			print("PASS e2e_paused_zero_ffi_uploads delta=0")
			_scene.input_ctrl.set_speed(1)
			_phase = 5
			_wait_frames = 2
			return false
		5:
			# Phase 5: Multi-resolution & UI-scale zero-overlap / zero-clipping checks (5 layouts)
			hud.milestones_open = true
			hud.diplo_open = true
			_scene.input_ctrl.overlay_mode = 1
			hud.refresh_hud()
			if _layout_idx < LAYOUTS.size():
				var cfg: Array = LAYOUTS[_layout_idx]
				root.size = Vector2i(int(cfg[0]), int(cfg[1]))
				root.content_scale_factor = float(cfg[2])
				hud.ui_scale = float(cfg[2])
				hud.relayout_hud()
				_phase = 6
				_wait_frames = 2
				return false
			print("PASS e2e_5_layout_zero_overlap_and_clip")
			hud.request_confirm("Fault Test", func(): pass, false)
			_push_key(KEY_ESCAPE, true)
			_push_key(KEY_ESCAPE, false)
			if not hud.confirm_overlay.visible:
				_fail("KEY_ESCAPE erroneously dismissed non-cancellable confirm_overlay.")
				return true
			hud.confirm_overlay.visible = false
			hud.confirm_allow_cancel = true
			print("PASS e2e_non_cancellable_confirm_blocks_esc")
			_scene.queue_free()
			print("E2E_UI_INPUT_VERIFY_OK")
			quit(0)
			return true
		6:
			var cfg2: Array = LAYOUTS[_layout_idx]
			var lbl := "%dx%d@%.2f" % [int(cfg2[0]), int(cfg2[1]), float(cfg2[2])]
			if lbl == "1280x720@1.00" and not hud.onboarding_panel.visible:
				_fail("onboarding_panel should be visible at 1280x720@1.00.")
				return true
			if lbl == "1280x800@1.25" or lbl == "1280x720@1.50":
				if hud.milestones_panel.visible and hud.diplo_panel.visible:
					_fail("Compact %s should keep right drawers mutually exclusive." % lbl)
					return true
				_click_control_center(hud.milestones_btn)
				if not hud.milestones_panel.visible or hud.diplo_panel.visible:
					_fail("Compact %s milestones_btn click failed strict exclusivity (ms=%s dip=%s)." % [lbl, str(hud.milestones_panel.visible), str(hud.diplo_panel.visible)])
					return true
				if hud.milestones_panel.size.y < 140.0:
					_fail("Compact %s milestones drawer crushed: h=%.1f" % [lbl, hud.milestones_panel.size.y])
					return true
				_click_control_center(hud.diplo_btn)
				if not hud.diplo_panel.visible or hud.milestones_panel.visible:
					_fail("Compact %s diplo_btn click failed strict exclusivity (ms=%s dip=%s)." % [lbl, str(hud.milestones_panel.visible), str(hud.diplo_panel.visible)])
					return true
				if hud.diplo_panel.size.y < 140.0:
					_fail("Compact %s diplo drawer crushed: h=%.1f" % [lbl, hud.diplo_panel.size.y])
					return true
				if lbl == "1280x800@1.25":
					hud.onboarding_dismissed = false
					hud.district_open = true
					hud.relayout_hud()
					hud.refresh_hud()
					if hud.onboarding_panel.visible and hud.district_panel.visible:
						_fail("Compact Deck 1280x800@1.25 must hide onboarding_panel when district_panel is visible.")
						return true
					hud.district_open = false
					hud.relayout_hud()
			if not _check_layout_no_overlap(lbl):
				return true
			_layout_idx += 1
			_phase = 5
			return false
	return true
