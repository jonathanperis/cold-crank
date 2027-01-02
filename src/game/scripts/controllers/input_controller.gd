extends Node

## Manages keyboard/mouse input, build mode & grid snapping, screen-space rotated
## box selection, single-click combat selection + roof fallback, right-click RTS
## orders, sticky-drag release, follow camera, and overlay toggles.

const SQUARE_PLOT_SIZE := 8

var main: Node3D = null
var build_items_flat: Array[Dictionary] = []
var build_cat_index: int = 0
var build_mode: bool = false
var build_index: int = 0
var rotation_step_45: int = 0
var last_active_speed: int = 1
var overlay_mode: int = 0
var additive_diesel: bool = false
var climate_cycle_idx: int = 0
var local_alarm_on: bool = false

var selected_entity_raw: int = 0
var follow_entity_raw: int = 0
var is_drag_painting: bool = false
var last_drag_tile: Vector2i = Vector2i(99999, 99999)
var box_selecting: bool = false
var box_civil_mode: bool = false
var box_start: Vector2 = Vector2.ZERO
var artillery_target_mode: bool = false


func setup(p_main: Node3D, categories: Array[Dictionary]) -> void:
	main = p_main
	build_items_flat.clear()
	for cat in categories:
		for item in cat["items"]:
			build_items_flat.append(item)
	_ensure_joypad_ui_binding("ui_accept", JOY_BUTTON_A)
	_ensure_joypad_ui_binding("ui_cancel", JOY_BUTTON_B)


func _ensure_joypad_ui_binding(action: String, btn: JoyButton) -> void:
	if not InputMap.has_action(action):
		return
	for ev in InputMap.action_get_events(action):
		if ev is InputEventJoypadButton and (ev as InputEventJoypadButton).button_index == btn:
			return
	var j := InputEventJoypadButton.new()
	j.button_index = btn
	InputMap.action_add_event(action, j)


func get_active_build_item() -> Dictionary:
	if build_index >= 0 and build_index < build_items_flat.size():
		return build_items_flat[build_index]
	return build_items_flat[0]


func select_build_item_by_kind(target_kind: int) -> void:
	clear_selection()
	artillery_target_mode = false
	for fi in range(build_items_flat.size()):
		if int(build_items_flat[fi]["kind"]) == target_kind:
			build_index = fi
			break
	build_mode = true


func snap_build_tile(raw_tile: Vector2i, kind: int) -> Vector2i:
	if Input.is_key_pressed(KEY_SHIFT) or kind >= 100:
		return raw_tile
	if kind in [22, 23, 31, 44]:
		return Vector2i(int(roundf(float(raw_tile.x) / 4.0)) * 4, int(roundf(float(raw_tile.y) / 4.0)) * 4)
	return Vector2i(int(roundf(float(raw_tile.x) / float(SQUARE_PLOT_SIZE))) * SQUARE_PLOT_SIZE, int(roundf(float(raw_tile.y) / float(SQUARE_PLOT_SIZE))) * SQUARE_PLOT_SIZE)


func _modals_blocking_gameplay() -> bool:
	var hud = main.hud_coord
	if hud == null:
		return false
	return hud.title_open or hud.system_open or (hud.confirm_overlay != null and hud.confirm_overlay.visible) or (hud.outcome_overlay != null and hud.outcome_overlay.visible)


func cancel_drag_and_box() -> void:
	is_drag_painting = false
	if box_selecting:
		box_selecting = false
		if main != null and main.hud_coord != null:
			main.hud_coord.hide_box_select_ui()


func trigger_demolish_action() -> void:
	if main.sim == null:
		return
	var hud = main.hud_coord
	if selected_entity_raw == 0:
		hud.show_toast(tr("UI_TOAST_SELECT_DEMOLISH"))
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
		return
	var ekind: int = main.sim.get_entity_kind(selected_entity_raw)
	var cap_ent := selected_entity_raw
	if ekind == 3:
		hud.request_confirm(tr("UI_CONFIRM_SALVAGE"), func():
			main.sim.set_ruin_destiny(cap_ent, 1)
			main.world_renderer.overlay_dirty = true
			if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_confirm()
		)
	elif ekind in [4, 5, 6]:
		hud.request_confirm(tr("UI_CONFIRM_DEMOLISH"), func():
			if main.sim.demolish_building(cap_ent):
				clear_selection()
				main.world_renderer.overlay_dirty = true
				main.world_renderer.refresh_visuals()
				hud.show_toast(tr("UI_TOAST_DEMOLISHED"))
				if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_confirm()
			else:
				hud.show_toast(tr("UI_TOAST_DEMOLISH_DENIED"))
				if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
		)


func handle_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT and not mb.pressed:
			is_drag_painting = false
			if box_selecting:
				if _modals_blocking_gameplay():
					cancel_drag_and_box()
				else:
					finish_box_select(mb.position)


func handle_unhandled_input(event: InputEvent) -> void:
	if main.sim == null:
		return
	var hud = main.hud_coord
	var focus := main.get_viewport().gui_get_focus_owner()
	if focus is LineEdit or focus is TextEdit:
		return
	if hud.confirm_overlay != null and hud.confirm_overlay.visible:
		var is_esc: bool = event is InputEventKey and event.pressed and not event.echo and (event as InputEventKey).physical_keycode == KEY_ESCAPE
		if is_esc or event.is_action_pressed("ui_cancel"):
			if hud.confirm_allow_cancel and not main.session_ctrl.faulted:
				hud.confirm_overlay.visible = false
				hud._confirm_callback = Callable()
		return
	if hud.outcome_overlay != null and hud.outcome_overlay.visible:
		return
	if hud.title_open:
		return
	var sys_key_allowed: bool = (event is InputEventKey and ((event as InputEventKey).physical_keycode in [KEY_ESCAPE, KEY_F10])) or event.is_action_pressed("ui_cancel") or event.is_action_pressed("system_menu_toggle")
	if hud.system_open and not sys_key_allowed:
		return
	if event.is_action_pressed("system_menu_toggle"):
		cancel_drag_and_box()
		main.session_ctrl.toggle_system_menu()
		return
	if event.is_action_pressed("ui_cancel") and not (event is InputEventKey):
		cancel_drag_and_box()
		if hud.system_open:
			main.session_ctrl.toggle_system_menu()
		elif artillery_target_mode:
			artillery_target_mode = false
			hud.show_toast(tr("UI_TOAST_FIRE_CANCEL"))
		elif hud.milestones_open:
			hud.milestones_open = false
			hud.relayout_hud()
		elif hud.diplo_open:
			hud.diplo_open = false
			hud.relayout_hud()
		elif hud.district_open:
			hud.district_open = false
			hud.relayout_hud()
		elif build_mode:
			build_mode = false
		elif selected_entity_raw != 0:
			clear_selection()
		else:
			main.session_ctrl.toggle_system_menu()
		return

	# Action-based bindings (keyboard + Steam Deck / gamepad buttons)
	if event.is_action_pressed("build_tab_prev"):
		build_cat_index = (build_cat_index + main.BUILD_CATEGORIES.size() - 1) % main.BUILD_CATEGORIES.size()
		if hud.build_dock != null: hud.build_dock.populate_items(build_cat_index)
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_cue(10)
		return
	if event.is_action_pressed("build_tab_next"):
		build_cat_index = (build_cat_index + 1) % main.BUILD_CATEGORIES.size()
		if hud.build_dock != null: hud.build_dock.populate_items(build_cat_index)
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_cue(10)
		return
	if event.is_action_pressed("sim_pause_toggle"):
		toggle_pause()
		return
	if event.is_action_pressed("build_toggle"):
		cancel_drag_and_box()
		artillery_target_mode = false
		if not build_mode:
			build_mode = true
		else:
			build_index = (build_index + 1) % build_items_flat.size()
		return

	if event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo:
			return
		var mod_held: bool = k.ctrl_pressed or k.meta_pressed
		match k.physical_keycode:
			KEY_Z: if not mod_held: set_speed(1)
			KEY_X: if not mod_held: set_speed(2)
			KEY_C: if not mod_held: set_speed(4)
			KEY_MINUS: if not mod_held: step_speed(-1)
			KEY_EQUAL: if not mod_held: step_speed(1)
			KEY_HOME: main._camera_rig.position = Vector3(0.0, 0.0, -3.0)
			KEY_F1: toggle_overlay(1)
			KEY_F2: toggle_overlay(2)
			KEY_F3: toggle_overlay(3)
			KEY_F4: toggle_overlay(4)
			KEY_F5: toggle_overlay(5)
			KEY_F9:
				if OS.is_debug_build():
					main.sim.spawn_nomad_raid()
					main.world_renderer.overlay_dirty = true
			KEY_N:
				if not mod_held and hud.has_method("toggle_milestones"): hud.toggle_milestones()
			KEY_Y:
				if not mod_held and hud.has_method("toggle_diplo"): hud.toggle_diplo()
			KEY_F10:
				cancel_drag_and_box()
				main.session_ctrl.toggle_system_menu()
			KEY_S:
				if mod_held:
					main.session_ctrl.save_slot(1)
			KEY_L:
				if mod_held:
					main.session_ctrl.load_slot(1)
			KEY_G:
				if not mod_held:
					local_alarm_on = not local_alarm_on
					main.sim.toggle_district_alarm(0, local_alarm_on)
					main.world_renderer.overlay_dirty = true
			KEY_M:
				if not mod_held:
					main.sim.toggle_militia_mobilization()
					main.world_renderer.overlay_dirty = true
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9:
				var g_idx := int(k.physical_keycode - KEY_1) + 1
				if k.ctrl_pressed or k.meta_pressed:
					main.sim.save_control_group(g_idx)
					if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_confirm()
				elif build_mode and g_idx <= 7 and hud.build_dock != null:
					var cat_items: Array = main.BUILD_CATEGORIES[clampi(build_cat_index, 0, main.BUILD_CATEGORIES.size() - 1)]["items"]
					if g_idx - 1 < cat_items.size():
						select_build_item_by_kind(int(cat_items[g_idx - 1]["kind"]))
						if main.atmosphere.audio != null: main.atmosphere.audio.trigger_cue(10)
				elif main.sim.recall_control_group(g_idx) > 0:
					clear_selection()
					if main.atmosphere.audio != null: main.atmosphere.audio.trigger_cue(10)
			KEY_DELETE, KEY_BACKSPACE:
				if selected_entity_raw != 0:
					trigger_demolish_action()
				elif build_mode:
					build_mode = false
					if main.atmosphere.audio != null: main.atmosphere.audio.trigger_cue(10)
			KEY_R:
				if not mod_held and build_mode:
					rotation_step_45 = (rotation_step_45 + 2) % 8
			KEY_ESCAPE:
				cancel_drag_and_box()
				if hud.system_open:
					main.session_ctrl.toggle_system_menu()
				elif artillery_target_mode:
					artillery_target_mode = false
					hud.show_toast(tr("UI_TOAST_FIRE_CANCEL"))
				elif hud.milestones_open:
					hud.milestones_open = false
					hud.relayout_hud()
				elif hud.diplo_open:
					hud.diplo_open = false
					hud.relayout_hud()
				elif hud.district_open:
					hud.district_open = false
					hud.relayout_hud()
				elif build_mode:
					build_mode = false
				elif selected_entity_raw != 0:
					clear_selection()
				else:
					main.session_ctrl.toggle_system_menu()
			KEY_V:
				if OS.is_debug_build():
					additive_diesel = not additive_diesel
					main.sim.toggle_additive_diesel(additive_diesel)
					main.world_renderer.overlay_dirty = true
			KEY_K:
				if OS.is_debug_build():
					var temps := [-15.0, -30.0, -45.0, -62.0]
					climate_cycle_idx = (climate_cycle_idx + 1) % temps.size()
					main.sim.set_ambient_temp(temps[climate_cycle_idx])
					main.world_renderer.overlay_dirty = true
			KEY_P:
				if not mod_held:
					main.sim.trigger_engineer_purge(selected_entity_raw)
					main.world_renderer.overlay_dirty = true
	elif event is InputEventMouseMotion:
		if hud.title_open or hud.system_open:
			return
		var mm := event as InputEventMouseMotion
		if box_selecting and not build_mode:
			hud.update_box_select_ui(box_start, mm.position, box_civil_mode)
			return
		if is_drag_painting and build_mode:
			var kind: int = get_active_build_item()["kind"]
			var tile: Vector2i = snap_build_tile(main._camera_rig.screen_to_ground_tile(mm.position), kind)
			if tile != last_drag_tile:
				last_drag_tile = tile
				if kind >= 100:
					main.sim.place_road(tile.x, tile.y, kind - 100)
					# Coalesce surface + urban dressing rebuild to next _process frame (prevents high-Hz mouse stalls!)
					main.world_renderer.surface_timer = 999.0
					main.world_renderer.overlay_dirty = true
				elif kind == 22 or kind == 31:
					main.sim.place_building(tile.x, tile.y, kind, rotation_step_45)
					main.world_renderer.overlay_dirty = true
	elif event is InputEventMouseButton:
		if hud.title_open or hud.system_open:
			return
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT and not mb.pressed:
			is_drag_painting = false
			if box_selecting:
				finish_box_select(mb.position)
			return
		if not mb.pressed:
			return
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			cancel_drag_and_box()
			if artillery_target_mode:
				artillery_target_mode = false
				hud.show_toast(tr("UI_TOAST_FIRE_CANCEL"))
			elif build_mode:
				build_mode = false
			elif main.sim.get_selected_combat_count() > 0:
				var order_pos: Vector3 = main._camera_rig.screen_to_ground_pos(mb.position)
				main.sim.issue_rts_order(order_pos.x, order_pos.z)
			else:
				clear_selection()
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			if artillery_target_mode:
				var fpos: Vector3 = main._camera_rig.screen_to_ground_pos(mb.position)
				main.sim.order_artillery_fire_mission(fpos.x, fpos.z)
				artillery_target_mode = false
				hud.show_toast(tr("UI_TOAST_FIRE_ORDERED"))
				return
			if build_mode:
				var kind: int = get_active_build_item()["kind"]
				var tile: Vector2i = snap_build_tile(main._camera_rig.screen_to_ground_tile(mb.position), kind)
				if kind >= 100:
					main.sim.place_road(tile.x, tile.y, kind - 100)
					main.world_renderer.update_surface_texture(true)
					is_drag_painting = true
					last_drag_tile = tile
				else:
					var is_full_bld: bool = not (kind in [22, 23, 31, 44])
					var wr = main.world_renderer
					var on_road: bool = is_full_bld and main.urban_dressing.road_at_world(float(tile.x) + 0.5, float(tile.y) + 0.5, wr.last_surface_bytes, wr.win_origin_x, wr.win_origin_y) >= 35
					if on_road:
						hud.show_toast(tr("UI_ERR_ROAD_BLOCK"))
						if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
					else:
						var perr: int = main.sim.get_placement_error(tile.x, tile.y, kind)
						if perr != 0:
							var live_cost: float = main.sim.get_building_catalog_cost(kind)
							if live_cost <= 0.0: live_cost = float(get_active_build_item()["cost"])
							hud.show_toast(_placement_error_text(perr, live_cost))
							if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
						else:
							main.sim.place_building(tile.x, tile.y, kind, rotation_step_45)
							if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_confirm()
					if kind == 22 or kind == 31:
						is_drag_painting = true
						last_drag_tile = tile
				main.world_renderer.overlay_dirty = true
				main.world_renderer.refresh_visuals()
			else:
				box_selecting = true
				box_civil_mode = mb.alt_pressed
				box_start = mb.position
				hud.update_box_select_ui(box_start, mb.position, box_civil_mode)


func _placement_error_text(code: int, steel_cost: float) -> String:
	match code:
		1: return tr("UI_ERR_NEED_STEEL") % steel_cost
		2: return tr("UI_ERR_BLOCKED")
		3: return tr("UI_ERR_LOCKED_TIER")
		4: return tr("UI_ERR_OIL_DEPOSIT")
		5: return tr("UI_ERR_CHEM_DEPOSIT")
		6: return tr("UI_ERR_RIDGE")
		7: return tr("UI_ERR_INVALID_KIND")
		_: return tr("UI_ERR_GENERIC")


func clear_selection() -> void:
	selected_entity_raw = 0
	follow_entity_raw = 0
	if main._selection_ring != null:
		main._selection_ring.visible = false
	main.world_renderer.selection_dirty = true
	if main.sim != null:
		main.sim.clear_combat_selection()


func finish_box_select(end_pos: Vector2) -> void:
	box_selecting = false
	main.hud_coord.hide_box_select_ui()
	if end_pos.distance_to(box_start) >= 10.0:
		var tl := Vector2(minf(box_start.x, end_pos.x), minf(box_start.y, end_pos.y))
		var sz := Vector2(absf(end_pos.x - box_start.x), absf(end_pos.y - box_start.y))
		var screen_rect := Rect2(tl, sz)
		var packed_units: PackedByteArray = main.sim.get_selectable_units_packed(box_civil_mode)
		var sel_ids := PackedByteArray()
		for ui in range(packed_units.size() / 12):
			var off := ui * 12
			var wp := Vector3(packed_units.decode_float(off + 4), 0.8, packed_units.decode_float(off + 8))
			if main._camera_rig.is_world_pos_behind_camera(wp):
				continue
			if screen_rect.has_point(main._camera_rig.unproject_world_pos(wp)):
				var o_sel := sel_ids.size()
				sel_ids.resize(o_sel + 4)
				sel_ids.encode_u32(o_sel, packed_units.decode_u32(off))
		var count: int = main.sim.select_units_packed(sel_ids)
		main.world_renderer.selection_dirty = true
		if count > 0:
			selected_entity_raw = 0
			follow_entity_raw = 0
			main._selection_ring.visible = false
		return
	var hit: Vector3 = main._camera_rig.screen_to_ground_pos(end_pos)
	var ent: int = main.sim.get_selectable_entity_at_world(hit.x, hit.z)
	if ent == 0:
		var roof_hit: Vector3 = main._camera_rig.screen_to_plane_pos(end_pos, 1.6)
		ent = main.sim.get_selectable_entity_at_world(roof_hit.x, roof_hit.z)
	if ent == 0:
		var tall_hit: Vector3 = main._camera_rig.screen_to_plane_pos(end_pos, 4.0)
		ent = main.sim.get_selectable_entity_at_world(tall_hit.x, tall_hit.z)
	if ent != 0:
		selected_entity_raw = ent
		follow_entity_raw = 0
		var ekind: int = main.sim.get_entity_kind(ent)
		if ekind == 2:
			var one := PackedByteArray(); one.resize(4); one.encode_u32(0, ent)
			main.sim.select_units_packed(one)
		else:
			main.sim.clear_combat_selection()
		main.world_renderer.selection_dirty = true
		var epos: PackedFloat32Array = main.sim.get_entity_world_pos(ent)
		if epos.size() == 2:
			main._selection_ring.scale = Vector3(0.55, 1.0, 0.55) if ekind == 1 else Vector3(1.0, 1.0, 1.0)
			main._selection_ring.position = Vector3(epos[0], 0.17, epos[1])
		main._selection_ring.visible = true
	else:
		clear_selection()


var _last_sel_ring_ent: int = 0
var _last_sel_ring_tick: int = -1


func update_selection_ring_and_follow(delta: float) -> void:
	if main._camera_rig != null:
		main._camera_rig.input_blocked = _modals_blocking_gameplay()
	if selected_entity_raw != 0:
		var cur_tick: int = main.world_renderer.last_sim_tick
		if selected_entity_raw == _last_sel_ring_ent and cur_tick == _last_sel_ring_tick and main.sim.get_speed() == 0 and follow_entity_raw != selected_entity_raw:
			return
		_last_sel_ring_ent = selected_entity_raw
		_last_sel_ring_tick = cur_tick
		var pos: PackedFloat32Array = main.sim.get_entity_world_pos(selected_entity_raw)
		if pos.size() == 2:
			var kind_sel: int = main.sim.get_entity_kind(selected_entity_raw)
			main._selection_ring.scale = Vector3(0.55, 1.0, 0.55) if kind_sel == 1 else Vector3(1.0, 1.0, 1.0)
			main._selection_ring.visible = true
			main._selection_ring.position = Vector3(pos[0], 0.17, pos[1])
			if follow_entity_raw == selected_entity_raw:
				main._camera_rig.position = main._camera_rig.position.lerp(Vector3(pos[0], 0.0, pos[1]), minf(1.0, delta * 6.0))
		else:
			clear_selection()
	else:
		_last_sel_ring_ent = 0


func toggle_pause() -> void:
	if main.sim.get_speed() == 0:
		main.sim.set_speed(last_active_speed)
	else:
		last_active_speed = main.sim.get_speed()
		main.sim.set_speed(0)


func set_speed(speed_code: int) -> void:
	last_active_speed = speed_code
	main.sim.set_speed(speed_code)


func step_speed(dir: int) -> void:
	var levels := [0, 1, 2, 4]
	var idx := levels.find(main.sim.get_speed())
	if idx < 0: idx = 1
	idx = clampi(idx + dir, 0, levels.size() - 1)
	if levels[idx] > 0: last_active_speed = levels[idx]
	main.sim.set_speed(levels[idx])


func toggle_overlay(mode: int) -> void:
	overlay_mode = 0 if overlay_mode == mode else mode
	main.world_renderer.update_overlay_texture(overlay_mode)
	main.world_renderer.overlay_dirty = false


func jump_to_first_alert() -> void:
	var tgt: PackedFloat32Array = main.sim.get_alert_target_tile(0)
	if tgt.size() == 2:
		main._camera_rig.position = Vector3(tgt[0], 0.0, tgt[1])


func jump_to_world_pos(wx: float, wz: float) -> void:
	main._camera_rig.position = Vector3(wx, 0.0, wz)
