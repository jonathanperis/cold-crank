extends Node

## Manages simulation bridge creation (with graceful missing-GDExtension error dialog),
## atomic disk saves (.tmp -> flush -> .bak rotation w/ rollback -> rename),
## rolling 3-slot autosaves, corrupt-load .bak fallback, atomic companion metadata,
## persistent user://settings.cfg & user://achievements.cfg (with clamping & allowlists),
## rotating user://logs/coldcrank.log, localization sync, and mode/seed transitions.

const MAX_SAVE_BYTES := 16 * 1024 * 1024
const AUTOSAVE_INTERVAL_S := 120.0
const AUTOSAVE_SLOTS := 3
const LOG_MAX_BYTES := 512 * 1024
const SETTINGS_PATH := "user://settings.cfg"
const ACH_PATH := "user://achievements.cfg"
const LOG_PATH := "user://logs/coldcrank.log"
const VALID_PRESETS := ["High", "Steam Deck"]
const VALID_LOCALES := ["en", "pt_BR", "es", "de"]
const ALL_ACH_IDS := [
	"ACH_FIRST_BLIZZARD",
	"ACH_RAID_REPELLED",
	"ACH_BLUEPRINT_REBUILT",
	"ACH_RAIL_SABOTAGE",
	"ACH_DIPLOMACY_CONVOY",
	"ACH_OUTPOST_INTERDICTED",
]

var main: Node3D = null
var current_seed: int = 0x1337C01DC2A4
var faulted: bool = false
var _autosave_accum: float = 0.0
var _autosave_cursor: int = 0
var _last_ach_text: String = ""
var _local_achievements: Dictionary = {}


func setup(p_main: Node3D) -> void:
	main = p_main
	_load_achievements_local()


func log_event(msg: String) -> void:
	DirAccess.make_dir_recursive_absolute("user://logs")
	if FileAccess.file_exists(LOG_PATH):
		var chk := FileAccess.open(LOG_PATH, FileAccess.READ)
		if chk != null:
			var sz := chk.get_length()
			chk.close()
			if sz > LOG_MAX_BYTES:
				var abs_log := ProjectSettings.globalize_path(LOG_PATH)
				if FileAccess.file_exists(LOG_PATH + ".1"):
					DirAccess.remove_absolute(abs_log + ".1")
				DirAccess.rename_absolute(abs_log, abs_log + ".1")
	var fa: FileAccess = FileAccess.open(LOG_PATH, FileAccess.READ_WRITE if FileAccess.file_exists(LOG_PATH) else FileAccess.WRITE)
	if fa != null:
		fa.seek_end()
		fa.store_line("[%s] %s" % [Time.get_datetime_string_from_system(true), msg])
		fa.close()


func create_sim_bridge() -> bool:
	if main.sim != null:
		return true
	if not ClassDB.class_exists("ColdCrankSimBridge"):
		var err_msg := "ColdCrankSimBridge native GDExtension library failed to load.\nCheck src/game/bin/ for libcoldcrank.so / coldcrank.dll / libcoldcrank.dylib."
		printerr("FATAL: " + err_msg)
		log_event("FATAL: " + err_msg.replace("\n", " "))
		if DisplayServer.get_name() != "headless":
			var dlg := AcceptDialog.new()
			dlg.title = "Cold Crank — Native Runtime Error"
			dlg.dialog_text = err_msg
			main.add_child(dlg)
			dlg.popup_centered()
		return false
	main.sim = ClassDB.instantiate("ColdCrankSimBridge") as Node
	main.sim.name = "ColdCrankSimBridge"
	main.add_child(main.sim)
	sync_sim_localization()
	for aid in _local_achievements.keys():
		main.sim.sync_achievement_unlocked(String(aid).to_utf8_buffer())
	log_event("Initialized ColdCrankSimBridge (seed=%d)" % current_seed)
	return true


func sync_sim_localization() -> void:
	if main.sim == null:
		return
	var lines := PackedStringArray()
	for key in SimLocaleKeys.SIM_KEYS:
		lines.append(key + "\t" + TranslationServer.translate(key))
	if lines.size() > 0:
		main.sim.apply_localization_utf8(("\n".join(lines) + "\n").to_utf8_buffer())


func _write_atomic_text(target_path: String, text: String) -> bool:
	var tmp_path := target_path + ".tmp"
	var abs_tmp := ProjectSettings.globalize_path(tmp_path)
	var fa := FileAccess.open(tmp_path, FileAccess.WRITE)
	if fa == null:
		return false
	fa.store_string(text)
	fa.flush()
	var err := fa.get_error()
	fa.close()
	if err != OK:
		if FileAccess.file_exists(tmp_path): DirAccess.remove_absolute(abs_tmp)
		return false
	var abs_tgt := ProjectSettings.globalize_path(target_path)
	var abs_bak := abs_tgt + ".bak"
	var had_orig := FileAccess.file_exists(target_path)
	if had_orig:
		if FileAccess.file_exists(target_path + ".bak"):
			DirAccess.remove_absolute(abs_bak)
		if DirAccess.rename_absolute(abs_tgt, abs_bak) != OK:
			if FileAccess.file_exists(tmp_path): DirAccess.remove_absolute(abs_tmp)
			return false
	if DirAccess.rename_absolute(abs_tmp, abs_tgt) != OK:
		if FileAccess.file_exists(tmp_path): DirAccess.remove_absolute(abs_tmp)
		if had_orig:
			DirAccess.rename_absolute(abs_bak, abs_tgt)
		return false
	return true


func _save_cfg_atomic(cfg: ConfigFile, target_path: String) -> bool:
	return _write_atomic_text(target_path, cfg.encode_to_text())


func save_settings() -> void:
	var cfg := ConfigFile.new()
	var atm = main.atmosphere
	var hud = main.hud_coord
	cfg.set_value("audio", "master_db", clampf(atm.master_db, -48.0, 0.0))
	cfg.set_value("audio", "ambience_scale", clampf(atm.ambience_scale, 0.0, 1.5))
	cfg.set_value("audio", "sfx_scale", clampf(atm.sfx_scale, 0.0, 1.5))
	cfg.set_value("audio", "music_scale", clampf(atm.music_scale, 0.0, 1.5))
	var preset: String = atm.current_graphics_preset if VALID_PRESETS.has(atm.current_graphics_preset) else "High"
	cfg.set_value("graphics", "preset", preset)
	cfg.set_value("graphics", "fullscreen", bool(atm.current_fullscreen))
	cfg.set_value("graphics", "vsync", bool(atm.current_vsync))
	cfg.set_value("ui", "scale", clampf(hud.ui_scale, 1.0, 1.5))
	cfg.set_value("ui", "colorblind", bool(hud.colorblind_mode))
	var loc := TranslationServer.get_locale()
	if not VALID_LOCALES.has(loc):
		loc = "en"
	cfg.set_value("ui", "locale", loc)
	_save_cfg_atomic(cfg, SETTINGS_PATH)


func _load_cfg_capped(cfg: ConfigFile, path: String) -> bool:
	if not FileAccess.file_exists(path):
		return false
	var fa := FileAccess.open(path, FileAccess.READ)
	if fa == null:
		return false
	var length := fa.get_length()
	if length <= 0 or length > 256 * 1024:
		fa.close()
		return false
	var txt := fa.get_as_text()
	fa.close()
	return cfg.parse(txt) == OK


func load_settings() -> void:
	var atm = main.atmosphere
	var hud = main.hud_coord
	if not FileAccess.file_exists(SETTINGS_PATH) and not FileAccess.file_exists(SETTINGS_PATH + ".bak"):
		if OS.has_feature("steamos") or OS.get_environment("SteamDeck") == "1":
			atm.apply_graphics_preset("Steam Deck")
			hud.ui_scale = 1.25
			if main.get_window() != null:
				main.get_window().content_scale_factor = 1.25
		hud.sync_settings_widgets()
		return
	var cfg := ConfigFile.new()
	if not _load_cfg_capped(cfg, SETTINGS_PATH):
		if _load_cfg_capped(cfg, SETTINGS_PATH + ".bak"):
			log_event("WARN: recovered settings.cfg from .bak")
		else:
			log_event("WARN: failed to parse settings.cfg, keeping defaults.")
			hud.sync_settings_widgets()
			return
	var m_raw := float(cfg.get_value("audio", "master_db", atm.master_db))
	var a_raw := float(cfg.get_value("audio", "ambience_scale", atm.ambience_scale))
	var s_raw := float(cfg.get_value("audio", "sfx_scale", atm.sfx_scale))
	var mu_raw := float(cfg.get_value("audio", "music_scale", atm.music_scale))
	atm.master_db = clampf(m_raw, -48.0, 0.0) if is_finite(m_raw) else -14.0
	atm.ambience_scale = clampf(a_raw, 0.0, 1.5) if is_finite(a_raw) else 1.0
	atm.sfx_scale = clampf(s_raw, 0.0, 1.5) if is_finite(s_raw) else 1.0
	atm.music_scale = clampf(mu_raw, 0.0, 1.5) if is_finite(mu_raw) else 0.55
	if atm.audio != null:
		atm.audio.set_volumes(atm.master_db, atm.ambience_scale, atm.sfx_scale, atm.music_scale)
	var preset := String(cfg.get_value("graphics", "preset", "High"))
	if not VALID_PRESETS.has(preset):
		preset = "High"
	atm.apply_graphics_preset(preset)
	atm.apply_display_mode(bool(cfg.get_value("graphics", "fullscreen", false)))
	atm.apply_vsync(bool(cfg.get_value("graphics", "vsync", true)))
	var u_raw := float(cfg.get_value("ui", "scale", 1.0))
	hud.ui_scale = clampf(u_raw, 1.0, 1.5) if is_finite(u_raw) else 1.0
	if main.get_window() != null:
		main.get_window().content_scale_factor = hud.ui_scale
	hud.colorblind_mode = bool(cfg.get_value("ui", "colorblind", false))
	var loc := String(cfg.get_value("ui", "locale", "en"))
	if not VALID_LOCALES.has(loc):
		loc = "en"
	hud.apply_locale(loc)
	hud.sync_settings_widgets()


func _load_achievements_local() -> void:
	_local_achievements.clear()
	if not FileAccess.file_exists(ACH_PATH) and not FileAccess.file_exists(ACH_PATH + ".bak"):
		return
	var cfg := ConfigFile.new()
	if _load_cfg_capped(cfg, ACH_PATH) or _load_cfg_capped(cfg, ACH_PATH + ".bak"):
		if cfg.has_section("unlocked"):
			for k in cfg.get_section_keys("unlocked"):
				if ALL_ACH_IDS.has(k) and bool(cfg.get_value("unlocked", k, false)):
					_local_achievements[k] = true


func sync_achievements_local() -> void:
	if main.sim == null:
		return
	var txt: String = main.sim.get_achievements_unlocked()
	if txt == _last_ach_text:
		return
	_last_ach_text = txt
	var changed := false
	for aid in ALL_ACH_IDS:
		if txt.contains(aid) and not _local_achievements.has(aid):
			_local_achievements[aid] = true
			changed = true
	if changed:
		var cfg := ConfigFile.new()
		for k in _local_achievements.keys():
			cfg.set_value("unlocked", k, true)
		_save_cfg_atomic(cfg, ACH_PATH)


var _was_paused_before_menu: bool = false


func toggle_system_menu() -> void:
	if faulted:
		return
	var hud = main.hud_coord
	hud.system_open = not hud.system_open
	if hud.system_overlay != null: hud.system_overlay.visible = hud.system_open
	if hud.system_panel != null: hud.system_panel.visible = hud.system_open
	if main.sim == null:
		return
	if hud.system_open:
		if hud._sys_resume_btn != null:
			hud._sys_resume_btn.grab_focus()
		_was_paused_before_menu = (main.sim.get_speed() == 0)
		if main.sim.get_speed() > 0:
			main.input_ctrl.last_active_speed = main.sim.get_speed()
		main.sim.set_speed(0)
	else:
		main.sim.set_speed(0 if _was_paused_before_menu else main.input_ctrl.last_active_speed)


func is_ironman() -> bool:
	return main.sim != null and main.sim.has_method("get_difficulty") and int(main.sim.get_difficulty()) == 2


func clear_ironman_autosave() -> void:
	for p in ["user://saves/autosave_0.ccsv", "user://saves/autosave_0.ccsv.bak", "user://saves/autosave_0.ccsv.tmp", "user://saves/autosave_0.meta.json", "user://saves/autosave_0.meta.json.bak", "user://saves/autosave_0.meta.json.tmp"]:
		if FileAccess.file_exists(p):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(p))


func tick_autosave(delta: float) -> void:
	if faulted or main.sim == null or main.hud_coord.title_open or main.hud_coord.system_open:
		return
	if is_ironman() and main.sim.has_method("get_match_status"):
		var ms: PackedFloat32Array = main.sim.get_match_status()
		if ms.size() > 0 and int(ms[0]) == 2:
			clear_ironman_autosave()
			return
	if main.sim.get_speed() <= 0:
		return
	sync_achievements_local()
	_autosave_accum += delta
	if _autosave_accum >= AUTOSAVE_INTERVAL_S:
		_autosave_accum = 0.0
		if is_ironman():
			_write_atomic_save("user://saves/autosave_0.ccsv", "autosave_0")
		else:
			_autosave_cursor = (_autosave_cursor % AUTOSAVE_SLOTS) + 1
			_write_atomic_save("user://saves/autosave_%d.ccsv" % _autosave_cursor, "autosave_%d" % _autosave_cursor)


func get_slot_meta_label(slot_idx: int) -> String:
	if slot_idx < 1 or slot_idx > 3:
		return ""
	var meta_path := "user://saves/slot_%d.meta.json" % slot_idx
	var read_p := meta_path if FileAccess.file_exists(meta_path) else (meta_path + ".bak" if FileAccess.file_exists(meta_path + ".bak") else "")
	if read_p.is_empty():
		return tr("UI_SLOT_EMPTY") % slot_idx
	var fa := FileAccess.open(read_p, FileAccess.READ)
	if fa == null:
		return tr("UI_SLOT_FALLBACK") % slot_idx
	if fa.get_length() > 64 * 1024:
		fa.close()
		return tr("UI_SLOT_FALLBACK") % slot_idx
	var parsed = JSON.parse_string(fa.get_as_text())
	fa.close()
	if parsed is Dictionary:
		var raw_seed := str(parsed.get("seed", "")).left(24).replace("\n", "").replace("\r", "")
		return tr("UI_SLOT_META") % [
			slot_idx,
			maxi(1, int(parsed.get("day", 1))),
			maxi(0, int(parsed.get("bytes", 0)) / 1024),
			raw_seed,
		]
	return tr("UI_SLOT_FALLBACK") % slot_idx


func _write_atomic_save(target_path: String, label: String) -> bool:
	if main.sim == null:
		return false
	DirAccess.make_dir_recursive_absolute("user://saves")
	var bytes: PackedByteArray = main.sim.save_portable_bytes()
	if bytes.size() < 64 or bytes.size() > MAX_SAVE_BYTES:
		log_event("ERROR: save %s invalid size=%d" % [label, bytes.size()])
		return false
	var tmp_path := target_path + ".tmp"
	var abs_tmp := ProjectSettings.globalize_path(tmp_path)
	var fa := FileAccess.open(tmp_path, FileAccess.WRITE)
	if fa == null:
		log_event("ERROR: save %s cannot open tmp" % label)
		return false
	fa.store_buffer(bytes)
	fa.flush()
	var err := fa.get_error()
	fa.close()
	if err != OK:
		if FileAccess.file_exists(tmp_path): DirAccess.remove_absolute(abs_tmp)
		log_event("ERROR: save %s write error=%d" % [label, err])
		return false
	var abs_target := ProjectSettings.globalize_path(target_path)
	var abs_bak := abs_target + ".bak"
	var had_target := FileAccess.file_exists(target_path)
	if had_target:
		if FileAccess.file_exists(target_path + ".bak"):
			DirAccess.remove_absolute(abs_bak)
		if DirAccess.rename_absolute(abs_target, abs_bak) != OK:
			if FileAccess.file_exists(tmp_path): DirAccess.remove_absolute(abs_tmp)
			log_event("ERROR: save %s backup rotation failed" % label)
			return false
	var ren_err := DirAccess.rename_absolute(abs_tmp, abs_target)
	if ren_err != OK:
		if FileAccess.file_exists(tmp_path): DirAccess.remove_absolute(abs_tmp)
		if had_target:
			DirAccess.rename_absolute(abs_bak, abs_target)
		log_event("ERROR: save %s rename error=%d" % [label, ren_err])
		return false
	var meta_path := target_path.trim_suffix(".ccsv") + ".meta.json"
	var clk: String = main.sim.get_clock_string()
	var day_num := 1
	if clk.length() >= 2 and clk.substr(1, 1).is_valid_int():
		day_num = clk.substr(1).split(" ")[0].to_int()
	var meta_json := JSON.stringify({
		"day": day_num,
		"seed": str(main.sim.get_seed()),
		"bytes": bytes.size(),
		"timestamp": Time.get_datetime_string_from_system(true),
		"unix_time": int(Time.get_unix_time_from_system()),
	})
	_write_atomic_text(meta_path, meta_json)
	log_event("Saved %s (%d bytes)" % [label, bytes.size()])
	return true


func save_slot(slot_idx: int) -> bool:
	if faulted or main.sim == null or slot_idx < 1 or slot_idx > 3:
		return false
	if is_ironman():
		main.hud_coord.show_toast(tr("UI_IRONMAN_LOCKED"))
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
		return false
	var ok := _write_atomic_save("user://saves/slot_%d.ccsv" % slot_idx, "slot_%d" % slot_idx)
	if ok:
		var fa := FileAccess.open("user://saves/slot_%d.ccsv" % slot_idx, FileAccess.READ)
		var sz := fa.get_length() if fa != null else 0
		if fa != null: fa.close()
		main.hud_coord.show_toast(tr("UI_SAVE_OK") % [slot_idx, sz / 1024])
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_confirm()
	else:
		main.hud_coord.show_toast(tr("UI_SAVE_ERR"))
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
	return ok


func _try_load_file(path: String) -> bool:
	if not FileAccess.file_exists(path):
		return false
	var fa := FileAccess.open(path, FileAccess.READ)
	if fa == null:
		return false
	var length := fa.get_length()
	if length < 64 or length > MAX_SAVE_BYTES:
		fa.close()
		log_event("ERROR: rejected load %s length=%d" % [path, length])
		return false
	var bytes := fa.get_buffer(length)
	fa.close()
	return bool(main.sim.load_portable_bytes(bytes))


func _reset_client_after_load() -> void:
	current_seed = int(main.sim.get_seed())
	_autosave_accum = 0.0
	var hud = main.hud_coord
	hud.title_open = false
	hud.system_open = false
	hud.diplo_open = false
	hud.milestones_open = false
	hud.district_open = false
	hud.onboarding_dismissed = false
	if hud.gameplay_root != null: hud.gameplay_root.visible = true
	if hud.title_overlay != null: hud.title_overlay.visible = false
	if hud.title_panel != null: hud.title_panel.visible = false
	if hud.system_overlay != null: hud.system_overlay.visible = false
	if hud.system_panel != null: hud.system_panel.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	if hud.outcome_overlay != null: hud.outcome_overlay.visible = false
	if hud.confirm_overlay != null: hud.confirm_overlay.visible = false
	main.input_ctrl.cancel_drag_and_box()
	main.input_ctrl.build_mode = false
	main.input_ctrl.overlay_mode = 0
	main.input_ctrl.artillery_target_mode = false
	main.input_ctrl.rotation_step_45 = 0
	main.input_ctrl.last_active_speed = maxi(1, int(main.sim.get_speed()))
	main.input_ctrl.local_alarm_on = false
	main.input_ctrl.clear_selection()
	if main.atmosphere != null and main.atmosphere.audio != null:
		main.atmosphere.audio.clear_delayed_cues()
	main._camera_rig.position = Vector3(0.0, 0.0, 2.0)
	main.world_renderer.active_tracers.clear()
	main.world_renderer.last_stream_chunk = Vector2i(99999, 99999)
	main.world_renderer.invalidate_render_caches()
	main.world_renderer.overlay_dirty = true
	main.world_renderer.update_overlay_texture(0)
	main.world_renderer.refresh_visuals()
	main.world_renderer.update_surface_texture(true)
	main.sim.set_colorblind_mode(hud.colorblind_mode)
	for aid in _local_achievements.keys():
		main.sim.sync_achievement_unlocked(String(aid).to_utf8_buffer())
	hud.refresh_hud()


func _load_save_path(path: String, label: String) -> bool:
	if faulted or main.sim == null:
		return false
	if not FileAccess.file_exists(path) and not FileAccess.file_exists(path + ".bak"):
		main.hud_coord.show_toast(tr("UI_SAVE_EMPTY") % label)
		return false
	var ok := _try_load_file(path)
	var used_bak := false
	if not ok and FileAccess.file_exists(path + ".bak"):
		ok = _try_load_file(path + ".bak")
		used_bak = ok
	if ok:
		_reset_client_after_load()
		main.hud_coord.show_toast((tr("UI_SAVE_LOADED_BAK") if used_bak else tr("UI_SAVE_LOADED")) % label)
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_confirm()
		log_event("Loaded %s (backup=%s seed=%d)" % [label, str(used_bak), current_seed])
	else:
		main.hud_coord.show_toast(tr("UI_SAVE_INVALID"))
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
	return ok


func load_slot(slot_idx: int) -> bool:
	if faulted or slot_idx < 1 or slot_idx > 3:
		return false
	if is_ironman():
		main.hud_coord.show_toast(tr("UI_IRONMAN_LOCKED"))
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
		return false
	return _load_save_path("user://saves/slot_%d.ccsv" % slot_idx, "%s %d" % [tr("UI_SLOT_WORD"), slot_idx])


func has_any_autosave() -> bool:
	var candidates: Array[String] = ["user://saves/autosave_0.ccsv"]
	if not is_ironman() or (main != null and main.hud_coord != null and main.hud_coord.title_open):
		for i in range(1, AUTOSAVE_SLOTS + 1):
			candidates.append("user://saves/autosave_%d.ccsv" % i)
	for p: String in candidates:
		if FileAccess.file_exists(p) or FileAccess.file_exists(p + ".bak"):
			return true
	return false


func load_latest_autosave() -> bool:
	if faulted:
		return false
	if is_ironman() and not main.hud_coord.title_open:
		main.hud_coord.show_toast(tr("UI_IRONMAN_LOCKED"))
		if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
		return false
	var ranked: Array = []
	var candidates: Array[String] = ["user://saves/autosave_0.ccsv"]
	if not is_ironman() or main.hud_coord.title_open:
		for i in range(1, AUTOSAVE_SLOTS + 1):
			candidates.append("user://saves/autosave_%d.ccsv" % i)
	for p: String in candidates:
		var check_p: String = p if FileAccess.file_exists(p) else (p + ".bak" if FileAccess.file_exists(p + ".bak") else "")
		if check_p.is_empty():
			continue
		ranked.append([FileAccess.get_modified_time(check_p), p])
	if ranked.is_empty():
		main.hud_coord.show_toast(tr("UI_SAVE_NO_AUTO"))
		return false
	ranked.sort_custom(func(a, b): return int(a[0]) > int(b[0]))
	for entry in ranked:
		if _load_save_path(String(entry[1]), tr("UI_AUTOSAVE_WORD")):
			return true
	return false


func open_title_screen() -> void:
	var hud = main.hud_coord
	hud.title_open = true
	if hud.gameplay_root != null: hud.gameplay_root.visible = false
	if hud.system_overlay != null: hud.system_overlay.visible = false
	if hud.system_panel != null: hud.system_panel.visible = false
	if hud.outcome_overlay != null: hud.outcome_overlay.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	if hud.title_overlay != null: hud.title_overlay.visible = true
	if hud.title_panel != null: hud.title_panel.visible = true
	if hud._title_fw_btn != null: hud._title_fw_btn.grab_focus()
	if main.sim != null:
		if main.sim.get_speed() > 0:
			main.input_ctrl.last_active_speed = main.sim.get_speed()
		main.sim.set_speed(0)


func start_expedition_first_whiteout(seed_val: int, difficulty: int = 0) -> void:
	if faulted or main.sim == null:
		return
	current_seed = seed_val
	_autosave_accum = 0.0
	var hud = main.hud_coord
	hud.title_open = false; hud.system_open = false; hud.diplo_open = false
	hud.onboarding_dismissed = false
	if hud.gameplay_root != null: hud.gameplay_root.visible = true
	if hud.title_overlay != null: hud.title_overlay.visible = false
	if hud.title_panel != null: hud.title_panel.visible = false
	if hud.system_overlay != null: hud.system_overlay.visible = false
	if hud.system_panel != null: hud.system_panel.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	if hud.outcome_overlay != null: hud.outcome_overlay.visible = false
	main.input_ctrl.clear_selection()
	main.world_renderer.invalidate_render_caches()
	main.world_renderer.last_stream_chunk = Vector2i(99999, 99999)
	if main.sim != null:
		main.sim.init_expedition_first_whiteout(seed_val, difficulty)
		main.sim.set_colorblind_mode(hud.colorblind_mode)
		main.sim.set_speed(1)
	main._camera_rig.position = Vector3(0.0, 0.0, 2.0)
	main.world_renderer.refresh_sliding_window()
	main.world_renderer.refresh_visuals()
	main.world_renderer.update_surface_texture(true)
	hud.refresh_hud()
	var dnames := [tr("UI_DIFF_STD_NAME"), tr("UI_DIFF_HARSH_NAME"), tr("UI_DIFF_IRON_NAME")]
	var dn: String = dnames[clampi(difficulty, 0, 2)]
	hud.show_toast(tr("UI_TOAST_FW_START") % [dn, seed_val])
	log_event("Started First Whiteout diff=%s seed=%d" % [dn, seed_val])


func start_new_expedition(seed_val: int) -> void:
	if faulted or main.sim == null:
		return
	current_seed = seed_val
	_autosave_accum = 0.0
	var hud = main.hud_coord
	hud.title_open = false; hud.system_open = false; hud.diplo_open = false
	if hud.gameplay_root != null: hud.gameplay_root.visible = true
	if hud.title_overlay != null: hud.title_overlay.visible = false
	if hud.title_panel != null: hud.title_panel.visible = false
	if hud.system_overlay != null: hud.system_overlay.visible = false
	if hud.system_panel != null: hud.system_panel.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	if hud.outcome_overlay != null: hud.outcome_overlay.visible = false
	main.input_ctrl.clear_selection()
	main.world_renderer.invalidate_render_caches()
	main.world_renderer.last_stream_chunk = Vector2i(99999, 99999)
	if main.sim != null:
		main.sim.init_m8_infinite_frontier(seed_val)
		main.sim.set_colorblind_mode(hud.colorblind_mode)
		main.sim.set_speed(1)
	main._camera_rig.position = Vector3(3.5, 0.0, -1.5)
	main.world_renderer.refresh_sliding_window()
	main.world_renderer.refresh_visuals()
	main.world_renderer.update_surface_texture(true)
	hud.refresh_hud()
	hud.show_toast(tr("UI_TOAST_EXP_START") % seed_val)


func start_sandbox_metropolis(seed_val: int) -> void:
	if faulted or main.sim == null:
		return
	current_seed = seed_val
	_autosave_accum = 0.0
	var hud = main.hud_coord
	hud.title_open = false; hud.system_open = false; hud.diplo_open = false
	if hud.gameplay_root != null: hud.gameplay_root.visible = true
	if hud.title_overlay != null: hud.title_overlay.visible = false
	if hud.title_panel != null: hud.title_panel.visible = false
	if hud.system_overlay != null: hud.system_overlay.visible = false
	if hud.system_panel != null: hud.system_panel.visible = false
	if hud.outcome_panel != null: hud.outcome_panel.visible = false
	if hud.outcome_overlay != null: hud.outcome_overlay.visible = false
	main.input_ctrl.clear_selection()
	main.world_renderer.invalidate_render_caches()
	main.world_renderer.last_stream_chunk = Vector2i(99999, 99999)
	if main.sim != null:
		main.sim.init_sandbox_metropolis(seed_val)
		main.sim.set_colorblind_mode(hud.colorblind_mode)
		main.sim.set_speed(1)
	main._camera_rig.position = Vector3(4.0, 0.0, -3.0)
	main.world_renderer.refresh_sliding_window()
	main.world_renderer.refresh_visuals()
	main.world_renderer.update_surface_texture(true)
	hud.refresh_hud()
	hud.show_toast(tr("UI_TOAST_SANDBOX"))
