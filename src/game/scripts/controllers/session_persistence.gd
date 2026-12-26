extends Node

## Manages simulation bridge creation, localization sync, slot save/load,
## system menu toggle, title screen transitions, and new game starts.

var main: Node3D = null
var current_seed: int = 0x1337C01DC2A4


func setup(p_main: Node3D) -> void:
	main = p_main


func create_sim_bridge() -> void:
	if main.sim != null:
		return
	main.sim = ClassDB.instantiate("ColdCrankSimBridge") as Node
	main.sim.name = "ColdCrankSimBridge"
	main.add_child(main.sim)
	sync_sim_localization()


func sync_sim_localization() -> void:
	if main.sim == null:
		return
	var fa := FileAccess.open("res://localization/strings.csv", FileAccess.READ)
	if fa == null:
		return
	var lines := PackedStringArray()
	while not fa.eof_reached():
		var row := fa.get_line()
		if row.begins_with("SIM_"):
			var comma := row.find(",")
			if comma > 0:
				var key := row.substr(0, comma)
				lines.append(key + "\t" + TranslationServer.translate(key))
	fa.close()
	if lines.size() > 0:
		main.sim.apply_localization_utf8(("\n".join(lines) + "\n").to_utf8_buffer())


func toggle_system_menu() -> void:
	var hud = main.hud_coord
	hud.system_open = not hud.system_open
	if hud.system_overlay != null: hud.system_overlay.visible = hud.system_open
	if hud.system_panel != null: hud.system_panel.visible = hud.system_open
	if main.sim == null:
		return
	if hud.system_open:
		if main.sim.get_speed() > 0:
			main.input_ctrl.last_active_speed = main.sim.get_speed()
		main.sim.set_speed(0)
	else:
		main.sim.set_speed(main.input_ctrl.last_active_speed)


func save_slot(slot_idx: int) -> bool:
	if main.sim == null or slot_idx < 1 or slot_idx > 3:
		return false
	DirAccess.make_dir_recursive_absolute("user://saves")
	var bytes: PackedByteArray = main.sim.save_portable_bytes()
	if bytes.size() < 64:
		main.hud_coord.show_toast("Save failed.")
		return false
	var fa := FileAccess.open("user://saves/slot_%d.ccsv" % slot_idx, FileAccess.WRITE)
	if fa == null:
		main.hud_coord.show_toast("Save write error.")
		return false
	fa.store_buffer(bytes)
	fa.close()
	main.hud_coord.show_toast("Saved Slot %d (%d KB)" % [slot_idx, bytes.size() / 1024])
	return true


func load_slot(slot_idx: int) -> bool:
	if main.sim == null or slot_idx < 1 or slot_idx > 3:
		return false
	var path := "user://saves/slot_%d.ccsv" % slot_idx
	if not FileAccess.file_exists(path):
		main.hud_coord.show_toast("Slot %d empty." % slot_idx)
		return false
	var fa := FileAccess.open(path, FileAccess.READ)
	if fa == null:
		return false
	var bytes := fa.get_buffer(fa.get_length())
	fa.close()
	var ok: bool = main.sim.load_portable_bytes(bytes)
	if ok:
		main.world_renderer.invalidate_render_caches()
		main.world_renderer.overlay_dirty = true
		main.world_renderer.refresh_visuals()
		main.world_renderer.update_surface_texture(true)
		main.hud_coord.refresh_hud()
		main.hud_coord.show_toast("Loaded Slot %d." % slot_idx)
	else:
		main.hud_coord.show_toast("Invalid save file.")
	return ok


func open_title_screen() -> void:
	var hud = main.hud_coord
	hud.title_open = true
	if hud.gameplay_root != null: hud.gameplay_root.visible = false
	if hud.title_overlay != null: hud.title_overlay.visible = true
	if hud.title_panel != null: hud.title_panel.visible = true
	if main.sim != null:
		if main.sim.get_speed() > 0:
			main.input_ctrl.last_active_speed = main.sim.get_speed()
		main.sim.set_speed(0)


func start_expedition_first_whiteout(seed_val: int, difficulty: int = 0) -> void:
	current_seed = seed_val
	var hud = main.hud_coord
	hud.title_open = false; hud.system_open = false; hud.diplo_open = false
	hud.onboarding_dismissed = false
	if hud.gameplay_root != null: hud.gameplay_root.visible = true
	if hud.title_overlay != null: hud.title_overlay.visible = false
	if hud.title_panel != null: hud.title_panel.visible = false
	if hud.system_panel != null: hud.system_panel.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	main.input_ctrl.clear_selection()
	main.world_renderer.invalidate_render_caches()
	main.world_renderer.last_stream_chunk = Vector2i(99999, 99999)
	if main.sim != null:
		main.sim.init_expedition_first_whiteout(seed_val, difficulty)
		main.sim.set_speed(1)
	main._camera_rig.position = Vector3(0.0, 0.0, 2.0)
	main.world_renderer.refresh_sliding_window()
	main.world_renderer.refresh_visuals()
	main.world_renderer.update_surface_texture(true)
	hud.refresh_hud()
	var dnames := ["Standard", "Harsh", "Ironman"]
	var dn: String = dnames[clampi(difficulty, 0, 2)]
	hud.show_toast("First Whiteout [%s] — Seed %d" % [dn, seed_val])


func start_new_expedition(seed_val: int) -> void:
	current_seed = seed_val
	var hud = main.hud_coord
	hud.title_open = false; hud.system_open = false; hud.diplo_open = false
	if hud.gameplay_root != null: hud.gameplay_root.visible = true
	if hud.title_overlay != null: hud.title_overlay.visible = false
	if hud.title_panel != null: hud.title_panel.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	main.input_ctrl.clear_selection()
	main.world_renderer.invalidate_render_caches()
	main.world_renderer.last_stream_chunk = Vector2i(99999, 99999)
	if main.sim != null:
		main.sim.init_m8_infinite_frontier(seed_val)
		main.sim.set_speed(1)
	main._camera_rig.position = Vector3(3.5, 0.0, -1.5)
	main.world_renderer.refresh_sliding_window()
	main.world_renderer.refresh_visuals()
	main.world_renderer.update_surface_texture(true)
	hud.refresh_hud()
	hud.show_toast("Expedition started (Seed %d)" % seed_val)


func start_sandbox_metropolis(seed_val: int) -> void:
	current_seed = seed_val
	var hud = main.hud_coord
	hud.title_open = false; hud.system_open = false; hud.diplo_open = false
	if hud.gameplay_root != null: hud.gameplay_root.visible = true
	if hud.title_overlay != null: hud.title_overlay.visible = false
	if hud.title_panel != null: hud.title_panel.visible = false
	if hud.system_panel != null: hud.system_panel.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	main.input_ctrl.clear_selection()
	main.world_renderer.invalidate_render_caches()
	main.world_renderer.last_stream_chunk = Vector2i(99999, 99999)
	if main.sim != null:
		main.sim.init_sandbox_metropolis(seed_val)
		main.sim.set_speed(1)
	main._camera_rig.position = Vector3(4.0, 0.0, -3.0)
	main.world_renderer.refresh_sliding_window()
	main.world_renderer.refresh_visuals()
	main.world_renderer.update_surface_texture(true)
	hud.refresh_hud()
	hud.show_toast(tr("UI_TOAST_SANDBOX"))
