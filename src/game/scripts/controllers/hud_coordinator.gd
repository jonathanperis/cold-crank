extends Node

## Manages all 2D HUD panels, cached StyleBox instances, HudAtlas icons,
## dirty-gated button styling, Citizen Dossier vital bars (via raw C# telemetry),
## alerts, drawers, System/Pause modal, Title Screen, Outcome Banner, toasts, and locale refresh.

var main: Node3D = null
var hud_layer: CanvasLayer = null
var gameplay_root: Control = null
var title_overlay: Control = null
var title_panel: PanelContainer = null
var seed_input: LineEdit = null
var title_open: bool = false
var system_overlay: ColorRect = null
var system_panel: PanelContainer = null
var system_open: bool = false
var confirm_overlay: ColorRect = null
var confirm_label: Label = null
var _confirm_callback: Callable = Callable()
var ui_scale: float = 1.0
var colorblind_mode: bool = false
var overlay_legend_panel: PanelContainer = null
var overlay_legend_label: Label = null
var _catalog_costs_synced: bool = false
var _alert_targets: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
var _locale_labels: Dictionary = {}
var _locale_btns: Dictionary = {}
var _slot_meta_labels: Array[Label] = []
var _slot_save_btns: Array[Button] = []
var _slot_load_btns: Array[Button] = []
var _title_mode_btns: Array[Button] = []
var _alert_tag_labels: Array[Label] = []
var outcome_panel: PanelContainer = null
var outcome_title: Label = null
var outcome_continue_btn: Button = null
var milestones_panel: PanelContainer = null
var milestones_text: Label = null
var milestones_btn: Button = null
var milestones_open: bool = false
var diplo_panel: PanelContainer = null
var diplo_text: Label = null
var diplo_btn: Button = null
var diplo_open: bool = false
var selected_difficulty: int = 0
var diff_btns: Array[Button] = []
var onboarding_panel: PanelContainer = null
var onboarding_steps_lbl: Label = null
var onboarding_dismissed: bool = false
var ultimatum_panel: PanelContainer = null
var ultimatum_text: Label = null
var district_panel: PanelContainer = null
var district_text: Label = null
var district_open: bool = false
var active_district: int = 0
var _entity_district_map: Dictionary = {}

var res_console: Control = null
var gauge_cluster: Control = null
var crt_radar: Control = null
var build_dock: Control = null
var voices_btn: Button = null
var voices_led: ColorRect = null
var policy_btn: Button = null
var policy_led: ColorRect = null
var menu_btn: Button = null
var citizen_panel: PanelContainer = null
var citizen_text: Label = null
var cit_bars: Dictionary = {}
var follow_btn: Button = null
var inspector_label: Label = null
var build_row: HBoxContainer = null
var inspect_row: HBoxContainer = null
var valve_btns: Array[Button] = []
var ruin_btns: Array[Button] = []
var retool_btn: Button = null
var unit_cmd_btns: Array[Button] = []
var dual_queue_btns: Array[Button] = []
var train_queue_btn: Button = null
var dist_assign_btn: Button = null
var f_btns: Dictionary = {}
var alert_badges: Array[Button] = []
var alert_wrappers: Array[Control] = []
var toast_label: Label = null
var toast_timer: float = 0.0
var achievements_label: Label = null
var locale_btn: OptionButton = null
var preset_high_btn: Button = null
var preset_deck_btn: Button = null
var box_rect_ui: Panel = null
var box_style: StyleBoxFlat = null
var alert_pulse_t: float = 0.0
var hud_timer: float = 0.0

var _sb_metal_n: StyleBox = null
var _sb_metal_h: StyleBox = null
var _sb_metal_p: StyleBox = null
var _accent_sb_cache: Dictionary = {}
var _btn_state_cache: Dictionary = {}


func setup(p_main: Node3D) -> void:
	main = p_main
	_cache_metal_styleboxes()
	_build_hud()


func _make_metal_stylebox(tex_path: String, margin: int = 10, pad_x: int = 10, pad_y: int = 6) -> StyleBox:
	var tex := load(tex_path) as Texture2D
	if tex != null:
		var st := StyleBoxTexture.new()
		st.texture = tex
		st.texture_margin_left = margin; st.texture_margin_right = margin
		st.texture_margin_top = margin; st.texture_margin_bottom = margin
		st.content_margin_left = pad_x; st.content_margin_right = pad_x
		st.content_margin_top = pad_y; st.content_margin_bottom = pad_y
		return st
	var fb := StyleBoxFlat.new()
	fb.bg_color = Color(0.10, 0.12, 0.14, 0.94)
	fb.border_color = Color(0.36, 0.40, 0.46, 1.0)
	fb.set_border_width_all(1)
	fb.content_margin_left = pad_x; fb.content_margin_right = pad_x
	fb.content_margin_top = pad_y; fb.content_margin_bottom = pad_y
	return fb


func _cache_metal_styleboxes() -> void:
	_sb_metal_n = _make_metal_stylebox("res://assets/ui/btn_metal_normal.png", 10, 10, 5)
	_sb_metal_h = _make_metal_stylebox("res://assets/ui/btn_metal_hover.png", 10, 10, 5)
	_sb_metal_p = _make_metal_stylebox("res://assets/ui/btn_metal_active.png", 10, 10, 5)


func _apply_metal_btn(btn: Button) -> void:
	btn.add_theme_stylebox_override("normal", _sb_metal_n)
	btn.add_theme_stylebox_override("hover", _sb_metal_h)
	btn.add_theme_stylebox_override("pressed", _sb_metal_p)
	btn.add_theme_color_override("font_color", main.SNOW_TEXT)
	btn.focus_mode = Control.FOCUS_NONE


func _apply_accent_btn(btn: Button, accent: Color, bg_mult: float = 0.24, pad_x: int = 10, pad_y: int = 5) -> void:
	var key := "%s_%.2f_%d_%d" % [accent.to_html(), bg_mult, pad_x, pad_y]
	var trio: Array
	if _accent_sb_cache.has(key):
		trio = _accent_sb_cache[key]
	else:
		var n := StyleBoxFlat.new()
		n.bg_color = accent * Color(bg_mult, bg_mult, bg_mult, 0.96); n.bg_color.a = 0.96
		n.border_color = accent * Color(0.85, 0.85, 0.85, 1.0)
		n.set_border_width_all(1); n.border_width_top = 2; n.set_corner_radius_all(2)
		n.content_margin_left = pad_x; n.content_margin_right = pad_x
		n.content_margin_top = pad_y; n.content_margin_bottom = pad_y
		var h := n.duplicate() as StyleBoxFlat
		h.bg_color = accent * Color(bg_mult + 0.14, bg_mult + 0.14, bg_mult + 0.14, 0.98); h.bg_color.a = 0.98
		h.border_color = accent.lightened(0.32)
		var p := n.duplicate() as StyleBoxFlat
		p.bg_color = accent * Color(bg_mult + 0.22, bg_mult + 0.22, bg_mult + 0.22, 1.0); p.bg_color.a = 1.0
		trio = [n, h, p]
		_accent_sb_cache[key] = trio
	btn.add_theme_stylebox_override("normal", trio[0])
	btn.add_theme_stylebox_override("hover", trio[1])
	btn.add_theme_stylebox_override("pressed", trio[2])
	btn.add_theme_color_override("font_color", accent.lightened(0.45))
	btn.focus_mode = Control.FOCUS_NONE


func _set_btn_active(key: String, btn: Button, active: bool, accent: Color, bg_mult: float = 0.22, pad_x: int = 10, pad_y: int = 4) -> void:
	if btn == null:
		return
	var prev = _btn_state_cache.get(key, null)
	if prev != null and bool(prev) == active:
		return
	_btn_state_cache[key] = active
	if active:
		_apply_accent_btn(btn, accent, bg_mult, pad_x, pad_y)
	else:
		_apply_metal_btn(btn)


func _build_hud_theme(font_semi: Font, font_bold: Font) -> Theme:
	var t := Theme.new()
	if font_semi != null: t.default_font = font_semi
	var le_n := StyleBoxFlat.new()
	le_n.bg_color = Color(0.04, 0.05, 0.068, 0.98); le_n.border_color = Color(0.34, 0.40, 0.48, 1.0)
	le_n.set_border_width_all(1); le_n.border_width_top = 2; le_n.set_corner_radius_all(2)
	le_n.content_margin_left = 8; le_n.content_margin_right = 8; le_n.content_margin_top = 5; le_n.content_margin_bottom = 5
	var le_f := le_n.duplicate() as StyleBoxFlat; le_f.border_color = main.AMBER
	t.set_stylebox("normal", "LineEdit", le_n); t.set_stylebox("focus", "LineEdit", le_f)
	t.set_color("font_color", "LineEdit", main.SNOW_TEXT); t.set_color("caret_color", "LineEdit", main.AMBER)
	var sl_bg := StyleBoxFlat.new()
	sl_bg.bg_color = Color(0.05, 0.06, 0.08, 0.98); sl_bg.border_color = Color(0.30, 0.35, 0.42, 0.9)
	sl_bg.set_border_width_all(1); sl_bg.set_corner_radius_all(2); sl_bg.content_margin_top = 3; sl_bg.content_margin_bottom = 3
	var sl_fill := StyleBoxFlat.new(); sl_fill.bg_color = main.AMBER; sl_fill.set_corner_radius_all(2)
	var sl_hi := StyleBoxFlat.new(); sl_hi.bg_color = main.AMBER.lightened(0.25); sl_hi.set_corner_radius_all(2)
	t.set_stylebox("slider", "HSlider", sl_bg); t.set_stylebox("grabber_area", "HSlider", sl_fill); t.set_stylebox("grabber_area_highlight", "HSlider", sl_hi)
	t.set_stylebox("normal", "OptionButton", _make_metal_stylebox("res://assets/ui/btn_metal_normal.png", 8, 10, 4))
	t.set_stylebox("hover", "OptionButton", _make_metal_stylebox("res://assets/ui/btn_metal_hover.png", 8, 10, 4))
	t.set_stylebox("pressed", "OptionButton", _make_metal_stylebox("res://assets/ui/btn_metal_active.png", 8, 10, 4))
	t.set_color("font_color", "OptionButton", main.SNOW_TEXT)
	var pm_bg := StyleBoxFlat.new()
	pm_bg.bg_color = Color(0.06, 0.075, 0.095, 0.98); pm_bg.border_color = Color(0.55, 0.48, 0.30, 1.0)
	pm_bg.set_border_width_all(1); pm_bg.content_margin_left = 6; pm_bg.content_margin_right = 6; pm_bg.content_margin_top = 6; pm_bg.content_margin_bottom = 6
	t.set_stylebox("panel", "PopupMenu", pm_bg); t.set_color("font_color", "PopupMenu", main.SNOW_TEXT)
	var tt_bg := StyleBoxFlat.new()
	tt_bg.bg_color = Color(0.05, 0.065, 0.085, 0.97); tt_bg.border_color = Color(0.76, 0.59, 0.29, 0.95)
	tt_bg.set_border_width_all(1); tt_bg.border_width_top = 2; tt_bg.set_corner_radius_all(2)
	tt_bg.content_margin_left = 9; tt_bg.content_margin_right = 9; tt_bg.content_margin_top = 6; tt_bg.content_margin_bottom = 6
	t.set_stylebox("panel", "TooltipPanel", tt_bg); t.set_color("font_color", "TooltipLabel", main.SNOW_TEXT)
	if font_bold != null: t.set_font("font", "Button", font_bold)
	return t


func _make_modal_header(title_txt: String, title_col: Color, on_close: Callable, font_bold: Font) -> VBoxContainer:
	var wrap := VBoxContainer.new(); wrap.add_theme_constant_override("separation", 4)
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 8); wrap.add_child(row)
	var lbl := Label.new(); lbl.text = title_txt; lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if font_bold != null: lbl.add_theme_font_override("font", font_bold)
	lbl.add_theme_font_size_override("font_size", 15); lbl.add_theme_color_override("font_color", title_col)
	row.add_child(lbl)
	var xbtn := Button.new(); xbtn.text = "×"; xbtn.custom_minimum_size = Vector2(26, 24)
	_apply_metal_btn(xbtn); xbtn.pressed.connect(on_close); row.add_child(xbtn)
	var rule := ColorRect.new(); rule.color = Color(0.76, 0.59, 0.29, 0.65); rule.custom_minimum_size = Vector2(0, 1); wrap.add_child(rule)
	return wrap


func _attach_fallback_font(base: Font) -> Font:
	if base is FontFile and ResourceLoader.exists("res://assets/fonts/DejaVuSans.ttf"):
		var fb := load("res://assets/fonts/DejaVuSans.ttf") as Font
		if fb != null and not (base as FontFile).fallbacks.has(fb):
			(base as FontFile).fallbacks = [fb]
	return base


func _build_hud() -> void:
	var vig_layer := CanvasLayer.new(); vig_layer.name = "VignetteLayer"; vig_layer.layer = 0; main.add_child(vig_layer)
	if ResourceLoader.exists("res://shaders/cold_vignette.gdshader"):
		var vig_sh := load("res://shaders/cold_vignette.gdshader") as Shader
		main.atmosphere.vignette_mat = ShaderMaterial.new()
		main.atmosphere.vignette_mat.shader = vig_sh
		var vig_rect := ColorRect.new()
		vig_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
		vig_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		vig_rect.material = main.atmosphere.vignette_mat
		vig_layer.add_child(vig_rect)

	hud_layer = CanvasLayer.new(); hud_layer.name = "HudLayer"; hud_layer.layer = 1; main.add_child(hud_layer)
	var font_semi: Font = _attach_fallback_font(load("res://assets/fonts/BarlowCondensed-SemiBold.ttf") as Font) if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-SemiBold.ttf") else null
	var font_bold: Font = _attach_fallback_font(load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font) if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf") else null
	if OS.has_feature("steamos") or OS.get_environment("SteamDeck") == "1":
		ui_scale = 1.25
	var hud_theme := _build_hud_theme(font_semi, font_bold)

	gameplay_root = Control.new()
	gameplay_root.name = "GameplayHudRoot"
	gameplay_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	gameplay_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	gameplay_root.theme = hud_theme
	hud_layer.add_child(gameplay_root)

	box_style = StyleBoxFlat.new()
	box_style.bg_color = Color(main.CYAN.r, main.CYAN.g, main.CYAN.b, 0.12)
	box_style.border_color = main.CYAN; box_style.set_border_width_all(2)
	box_rect_ui = Panel.new(); box_rect_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box_rect_ui.add_theme_stylebox_override("panel", box_style); box_rect_ui.visible = false
	gameplay_root.add_child(box_rect_ui)

	var metal_panel_sb := _make_metal_stylebox("res://assets/ui/panel_metal_9slice.png", 26, 22, 16)
	var metal_amber_sb := _make_metal_stylebox("res://assets/ui/panel_metal_amber.png", 26, 22, 16)

	var res_script := load("res://scripts/ui/hud_resource_console.gd") as Script
	if res_script != null:
		res_console = res_script.new(); res_console.position = Vector2(8, 4)
		gameplay_root.add_child(res_console)

	voices_btn = Button.new()
	voices_btn.offset_left = 10; voices_btn.offset_top = 106; voices_btn.offset_right = 330; voices_btn.offset_bottom = 132
	voices_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT; voices_btn.clip_text = true
	voices_btn.add_theme_font_size_override("font_size", 12)
	var v_sb := StyleBoxFlat.new()
	v_sb.bg_color = Color(0.06, 0.075, 0.095, 0.94); v_sb.border_color = Color(0.82, 0.50, 0.20, 0.92)
	v_sb.set_border_width_all(1); v_sb.border_width_left = 3; v_sb.set_corner_radius_all(2)
	v_sb.content_margin_left = 20; v_sb.content_margin_right = 10; v_sb.content_margin_top = 3; v_sb.content_margin_bottom = 3
	voices_btn.add_theme_stylebox_override("normal", v_sb)
	voices_btn.add_theme_stylebox_override("hover", v_sb)
	voices_btn.add_theme_stylebox_override("pressed", v_sb)
	voices_btn.add_theme_color_override("font_color", Color(0.98, 0.88, 0.68))
	voices_btn.visible = false
	voices_led = ColorRect.new(); voices_led.color = main.AMBER
	voices_led.position = Vector2(8, 10); voices_led.size = Vector2(6, 6); voices_led.mouse_filter = Control.MOUSE_FILTER_IGNORE
	voices_btn.add_child(voices_led)
	voices_btn.pressed.connect(func():
		var cid: int = main.sim.find_citizen_with_top_thought(0)
		if cid != 0:
			main.input_ctrl.selected_entity_raw = cid
			main.input_ctrl.follow_entity_raw = cid
			var pos: PackedFloat32Array = main.sim.get_entity_world_pos(cid)
			if pos.size() == 2:
				main._camera_rig.position = Vector3(pos[0], 0.0, pos[1])
				main._selection_ring.scale = Vector3(0.55, 1.0, 0.55)
				main._selection_ring.position = Vector3(pos[0], 0.17, pos[1])
				main._selection_ring.visible = true
	)
	gameplay_root.add_child(voices_btn)

	var gauge_script := load("res://scripts/ui/climate_gauge_cluster.gd") as Script
	if gauge_script != null:
		gauge_cluster = gauge_script.new()
		gauge_cluster.anchor_left = 0.5; gauge_cluster.anchor_right = 0.5
		gauge_cluster.offset_left = -240; gauge_cluster.offset_right = 240; gauge_cluster.offset_top = 4; gauge_cluster.offset_bottom = 132
		gauge_cluster.play_pressed.connect(func(): main.input_ctrl.set_speed(main.input_ctrl.last_active_speed))
		gauge_cluster.pause_toggled.connect(main.input_ctrl.toggle_pause)
		gauge_cluster.speed_selected.connect(func(spd: int): main.input_ctrl.set_speed(spd))
		gameplay_root.add_child(gauge_cluster)

	var tr_panel := PanelContainer.new()
	tr_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	tr_panel.add_theme_stylebox_override("panel", _make_metal_stylebox("res://assets/ui/panel_metal_9slice.png", 16, 10, 6))
	tr_panel.anchor_left = 1.0; tr_panel.anchor_right = 1.0
	tr_panel.offset_left = -366; tr_panel.offset_right = -8; tr_panel.offset_top = 6; tr_panel.offset_bottom = 44
	gameplay_root.add_child(tr_panel)
	var tr_row := HBoxContainer.new(); tr_row.add_theme_constant_override("separation", 4); tr_row.alignment = BoxContainer.ALIGNMENT_CENTER
	tr_panel.add_child(tr_row)

	policy_btn = Button.new(); policy_btn.add_theme_font_size_override("font_size", 12); policy_btn.custom_minimum_size = Vector2(104, 26)
	policy_btn.text = tr("UI_POLICY_MANUAL"); _apply_metal_btn(policy_btn)
	policy_led = ColorRect.new(); policy_led.color = main.CYAN; policy_led.position = Vector2(7, 10); policy_led.size = Vector2(5, 5); policy_led.mouse_filter = Control.MOUSE_FILTER_IGNORE
	policy_btn.add_child(policy_led)
	policy_btn.pressed.connect(func(): main.sim.toggle_district_blizzard_policy(0); main.world_renderer.overlay_dirty = true)
	tr_row.add_child(policy_btn)

	diplo_btn = Button.new(); diplo_btn.add_theme_font_size_override("font_size", 12); diplo_btn.custom_minimum_size = Vector2(78, 26)
	diplo_btn.text = tr("UI_DIPLO_BTN"); _apply_metal_btn(diplo_btn); diplo_btn.pressed.connect(func(): diplo_open = not diplo_open); tr_row.add_child(diplo_btn)
	milestones_btn = Button.new(); milestones_btn.add_theme_font_size_override("font_size", 12); milestones_btn.custom_minimum_size = Vector2(78, 26)
	milestones_btn.text = tr("UI_MILESTONES_BTN"); _apply_metal_btn(milestones_btn); milestones_btn.pressed.connect(func(): milestones_open = not milestones_open); tr_row.add_child(milestones_btn)
	menu_btn = Button.new(); menu_btn.add_theme_font_size_override("font_size", 12); menu_btn.custom_minimum_size = Vector2(58, 26)
	menu_btn.text = tr("UI_MENU_BTN"); _apply_metal_btn(menu_btn); menu_btn.pressed.connect(main.session_ctrl.toggle_system_menu); tr_row.add_child(menu_btn)

	# Citizen Dossier
	citizen_panel = PanelContainer.new(); citizen_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	citizen_panel.offset_left = 10; citizen_panel.offset_top = 148; citizen_panel.offset_right = 374; citizen_panel.offset_bottom = 412
	citizen_panel.visible = false; gameplay_root.add_child(citizen_panel)
	var cit_vbox := VBoxContainer.new(); cit_vbox.add_theme_constant_override("separation", 6); citizen_panel.add_child(cit_vbox)
	cit_vbox.add_child(_make_modal_header("CITIZEN DOSSIER", main.AMBER, main.input_ctrl.clear_selection, font_bold))
	var bars_grid := GridContainer.new(); bars_grid.columns = 2; bars_grid.add_theme_constant_override("h_separation", 10); bars_grid.add_theme_constant_override("v_separation", 4); cit_vbox.add_child(bars_grid)
	cit_bars.clear()
	for bspec in [["temp", "TEMP", main.CYAN], ["health", "HEALTH", Color(0.36, 0.88, 0.62)], ["hunger", tr("UI_CIT_SATIETY"), main.AMBER], ["morale", "MORALE", Color(0.95, 0.78, 0.34)]]:
		var bv := VBoxContainer.new(); bv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; bv.add_theme_constant_override("separation", 2)
		var bh := HBoxContainer.new()
		var bl := Label.new(); bl.text = bspec[1]; bl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; bl.add_theme_font_size_override("font_size", 10); bl.add_theme_color_override("font_color", Color(0.72, 0.80, 0.88)); bh.add_child(bl)
		var bval := Label.new(); bval.text = "--"; bval.add_theme_font_size_override("font_size", 10); bval.add_theme_color_override("font_color", main.SNOW_TEXT); bh.add_child(bval)
		bv.add_child(bh)
		var pb := ProgressBar.new(); pb.min_value = 0.0; pb.max_value = 100.0; pb.value = 75.0; pb.show_percentage = false; pb.custom_minimum_size = Vector2(0, 7)
		var pbg := StyleBoxFlat.new(); pbg.bg_color = Color(0.04, 0.05, 0.07, 1.0); pbg.border_color = Color(0.24, 0.29, 0.35, 0.9); pbg.set_border_width_all(1)
		var pfg := StyleBoxFlat.new(); pfg.bg_color = bspec[2]
		pb.add_theme_stylebox_override("background", pbg); pb.add_theme_stylebox_override("fill", pfg)
		bv.add_child(pb); bars_grid.add_child(bv); cit_bars[bspec[0]] = [pb, bval]
	citizen_text = Label.new(); citizen_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; citizen_text.size_flags_vertical = Control.SIZE_EXPAND_FILL; citizen_text.add_theme_font_size_override("font_size", 12); citizen_text.add_theme_color_override("font_color", main.SNOW_TEXT); cit_vbox.add_child(citizen_text)
	var cit_btns := HBoxContainer.new(); cit_btns.add_theme_constant_override("separation", 6); cit_vbox.add_child(cit_btns)
	follow_btn = Button.new(); follow_btn.text = tr("UI_FOLLOW_CAM"); follow_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL; _apply_accent_btn(follow_btn, main.CYAN, 0.20)
	follow_btn.pressed.connect(func(): main.input_ctrl.follow_entity_raw = 0 if main.input_ctrl.follow_entity_raw == main.input_ctrl.selected_entity_raw else main.input_ctrl.selected_entity_raw)
	cit_btns.add_child(follow_btn)
	var close_cit_btn := Button.new(); close_cit_btn.text = tr("UI_CLOSE"); _apply_metal_btn(close_cit_btn); close_cit_btn.pressed.connect(main.input_ctrl.clear_selection); cit_btns.add_child(close_cit_btn)

	# Alert badges via shared HudAtlas
	var alert_col := VBoxContainer.new()
	alert_col.anchor_left = 1.0; alert_col.anchor_right = 1.0
	alert_col.offset_left = -74; alert_col.offset_right = -8; alert_col.offset_top = 56; alert_col.offset_bottom = 320
	alert_col.add_theme_constant_override("separation", 10); gameplay_root.add_child(alert_col)
	alert_badges.clear(); alert_wrappers.clear(); _alert_tag_labels.clear()
	var badge_idx := 0
	for aspec in [
		["alert_badge_red.png", "ico_alert_coldcrank.png", tr("UI_ALERT_TAG_CRANK"), main.RED],
		["alert_badge_red.png", "ico_alert_raid.png", tr("UI_ALERT_TAG_RAID"), main.RED],
		["alert_badge_amber.png", "ico_alert_fuel.png", tr("UI_ALERT_TAG_FUEL"), main.AMBER],
	]:
		var aw := VBoxContainer.new(); aw.add_theme_constant_override("separation", 2); aw.alignment = BoxContainer.ALIGNMENT_CENTER; aw.visible = false
		var ab := Button.new(); ab.custom_minimum_size = Vector2(62, 62); ab.focus_mode = Control.FOCUS_ALL
		var bg_sb := StyleBoxTexture.new(); bg_sb.texture = HudAtlas.get_icon(aspec[0])
		ab.add_theme_stylebox_override("normal", bg_sb); ab.add_theme_stylebox_override("hover", bg_sb); ab.add_theme_stylebox_override("pressed", bg_sb)
		ab.icon = HudAtlas.get_icon(aspec[1]); ab.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER; ab.expand_icon = true
		var cap_bi: int = badge_idx
		ab.pressed.connect(func():
			var tpos: Vector2 = _alert_targets[cap_bi]
			if tpos.length_squared() > 0.01:
				main.input_ctrl.jump_to_world_pos(tpos.x, tpos.y)
			else:
				main.input_ctrl.jump_to_first_alert()
		)
		badge_idx += 1
		aw.add_child(ab)
		var tag_p := PanelContainer.new(); var tsb := StyleBoxFlat.new()
		tsb.bg_color = Color(0.05, 0.06, 0.08, 0.94); tsb.border_color = aspec[3]; tsb.set_border_width_all(1); tsb.set_corner_radius_all(2)
		tsb.content_margin_left = 2; tsb.content_margin_right = 2; tsb.content_margin_top = 1; tsb.content_margin_bottom = 1
		tag_p.add_theme_stylebox_override("panel", tsb)
		var tag_l := Label.new(); tag_l.text = aspec[2]; tag_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		if font_bold != null: tag_l.add_theme_font_override("font", font_bold)
		tag_l.add_theme_font_size_override("font_size", 9); tag_l.add_theme_color_override("font_color", (aspec[3] as Color).lightened(0.35))
		tag_p.add_child(tag_l); aw.add_child(tag_p); alert_col.add_child(aw)
		alert_badges.append(ab); alert_wrappers.append(aw); _alert_tag_labels.append(tag_l)

	milestones_panel = PanelContainer.new(); milestones_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	milestones_panel.anchor_left = 1.0; milestones_panel.anchor_right = 1.0
	milestones_panel.offset_left = -386; milestones_panel.offset_top = 56; milestones_panel.offset_right = -86; milestones_panel.offset_bottom = 236
	milestones_panel.visible = false; gameplay_root.add_child(milestones_panel)
	var ms_vbox := VBoxContainer.new(); ms_vbox.add_theme_constant_override("separation", 6); milestones_panel.add_child(ms_vbox)
	ms_vbox.add_child(_make_modal_header(tr("SIM_MS_TITLE"), main.AMBER, func(): milestones_open = false, font_bold))
	milestones_text = Label.new(); milestones_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; milestones_text.add_theme_font_size_override("font_size", 12); milestones_text.add_theme_color_override("font_color", main.SNOW_TEXT); ms_vbox.add_child(milestones_text)

	diplo_panel = PanelContainer.new(); diplo_panel.add_theme_stylebox_override("panel", metal_panel_sb)
	diplo_panel.anchor_left = 1.0; diplo_panel.anchor_right = 1.0
	diplo_panel.offset_left = -386; diplo_panel.offset_top = 244; diplo_panel.offset_right = -86; diplo_panel.offset_bottom = 478
	diplo_panel.visible = false; gameplay_root.add_child(diplo_panel)
	var dip_vbox := VBoxContainer.new(); dip_vbox.add_theme_constant_override("separation", 6); diplo_panel.add_child(dip_vbox)
	dip_vbox.add_child(_make_modal_header(tr("UI_DIPLO_TITLE"), main.CYAN, func(): diplo_open = false, font_bold))
	diplo_text = Label.new(); diplo_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; diplo_text.add_theme_font_size_override("font_size", 12); diplo_text.add_theme_color_override("font_color", main.SNOW_TEXT); dip_vbox.add_child(diplo_text)
	for ds in [["UI_DIP_NOMAD_TRIBUTE", 1, 1, main.AMBER], ["UI_DIP_TRENCH_TRUCE", 2, 2, main.CYAN], ["UI_DIP_RAIL_TRADE", 3, 3, Color(0.36, 0.88, 0.62)]]:
		var db := Button.new(); db.text = tr(ds[0]); db.add_theme_font_size_override("font_size", 12); _apply_accent_btn(db, ds[3], 0.18, 10, 5)
		var fid: int = ds[1]; var akind: int = ds[2]
		db.pressed.connect(func(): show_toast("Convoy dispatched." if main.sim.issue_diplomacy_action(fid, akind) else "Insufficient resources."))
		dip_vbox.add_child(db)

	var radar_script := load("res://scripts/ui/crt_radar_minimap.gd") as Script
	if radar_script != null:
		crt_radar = radar_script.new()
		crt_radar.anchor_top = 1.0; crt_radar.anchor_bottom = 1.0
		crt_radar.offset_left = 8; crt_radar.offset_right = 220; crt_radar.offset_top = -252; crt_radar.offset_bottom = -8
		crt_radar.pan_requested.connect(func(wpos: Vector2): main._camera_rig.position = Vector3(wpos.x, 0.0, wpos.y))
		crt_radar.overlay_requested.connect(func(mode: int): main.input_ctrl.toggle_overlay(mode))
		gameplay_root.add_child(crt_radar)
		f_btns = crt_radar.get_overlay_buttons()

	_build_system_modal(hud_theme, metal_amber_sb, font_bold)
	_build_title_and_outcome(hud_theme, metal_amber_sb, font_bold)
	_build_wave3_panels(metal_panel_sb, metal_amber_sb, font_bold)
	_build_dock(font_bold)


func _build_wave3_panels(metal_panel_sb: StyleBox, metal_amber_sb: StyleBox, font_bold: Font) -> void:
	onboarding_panel = PanelContainer.new(); onboarding_panel.add_theme_stylebox_override("panel", metal_panel_sb)
	onboarding_panel.offset_left = 10; onboarding_panel.offset_top = 142; onboarding_panel.offset_right = 342; onboarding_panel.offset_bottom = 278
	onboarding_panel.visible = false; gameplay_root.add_child(onboarding_panel)
	var ob_vbox := VBoxContainer.new(); ob_vbox.add_theme_constant_override("separation", 4); onboarding_panel.add_child(ob_vbox)
	ob_vbox.add_child(_make_modal_header("EXPEDITION CHECKLIST", main.CYAN, func(): onboarding_dismissed = true, font_bold))
	onboarding_steps_lbl = Label.new(); onboarding_steps_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	onboarding_steps_lbl.add_theme_font_size_override("font_size", 11); onboarding_steps_lbl.add_theme_color_override("font_color", main.SNOW_TEXT)
	ob_vbox.add_child(onboarding_steps_lbl)

	ultimatum_panel = PanelContainer.new(); ultimatum_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	ultimatum_panel.anchor_left = 0.5; ultimatum_panel.anchor_right = 0.5
	ultimatum_panel.offset_left = -240; ultimatum_panel.offset_right = 240; ultimatum_panel.offset_top = 140; ultimatum_panel.offset_bottom = 228
	ultimatum_panel.visible = false; gameplay_root.add_child(ultimatum_panel)
	var uv := VBoxContainer.new(); uv.add_theme_constant_override("separation", 6); ultimatum_panel.add_child(uv)
	ultimatum_text = Label.new(); ultimatum_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if font_bold != null: ultimatum_text.add_theme_font_override("font", font_bold)
	ultimatum_text.add_theme_font_size_override("font_size", 13); ultimatum_text.add_theme_color_override("font_color", main.AMBER)
	uv.add_child(ultimatum_text)
	var urow := HBoxContainer.new(); urow.alignment = BoxContainer.ALIGNMENT_CENTER; urow.add_theme_constant_override("separation", 10); uv.add_child(urow)
	var upay := Button.new(); upay.text = "PAY TRIBUTE"; upay.add_theme_font_size_override("font_size", 11); _apply_accent_btn(upay, main.AMBER, 0.24, 10, 4)
	upay.pressed.connect(func(): main.sim.respond_radio_ultimatum(true); show_toast("Tribute dispatched.")); urow.add_child(upay)
	var uref := Button.new(); uref.text = "REFUSE"; uref.add_theme_font_size_override("font_size", 11); _apply_accent_btn(uref, main.RED, 0.24, 10, 4)
	uref.pressed.connect(func(): main.sim.respond_radio_ultimatum(false); show_toast("Ultimatum refused — brace for raid!")); urow.add_child(uref)

	district_panel = PanelContainer.new(); district_panel.add_theme_stylebox_override("panel", metal_panel_sb)
	district_panel.offset_left = 10; district_panel.offset_top = 286; district_panel.offset_right = 342; district_panel.offset_bottom = 420
	district_panel.visible = false; gameplay_root.add_child(district_panel)
	var dv := VBoxContainer.new(); dv.add_theme_constant_override("separation", 5); district_panel.add_child(dv)
	dv.add_child(_make_modal_header("DISTRICT ZONING (F5)", main.CYAN, func(): district_open = false, font_bold))
	var dnav := HBoxContainer.new(); dnav.add_theme_constant_override("separation", 6); dv.add_child(dnav)
	var dprev := Button.new(); dprev.text = "<"; dprev.custom_minimum_size = Vector2(28, 22); _apply_metal_btn(dprev)
	dprev.pressed.connect(func(): active_district = (active_district + 7) % 8; refresh_hud()); dnav.add_child(dprev)
	district_text = Label.new(); district_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL; district_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	district_text.add_theme_font_size_override("font_size", 11); district_text.add_theme_color_override("font_color", main.SNOW_TEXT); dnav.add_child(district_text)
	var dnext := Button.new(); dnext.text = ">"; dnext.custom_minimum_size = Vector2(28, 22); _apply_metal_btn(dnext)
	dnext.pressed.connect(func(): active_district = (active_district + 1) % 8; refresh_hud()); dnav.add_child(dnext)
	var dbtns := HBoxContainer.new(); dbtns.add_theme_constant_override("separation", 4); dbtns.alignment = BoxContainer.ALIGNMENT_CENTER; dv.add_child(dbtns)
	var dprio := Button.new(); dprio.text = "Priority"; dprio.add_theme_font_size_override("font_size", 11); _apply_metal_btn(dprio)
	dprio.pressed.connect(func(): main.sim.cycle_district_logistics_priority(active_district); refresh_hud()); dbtns.add_child(dprio)
	var dbliz := Button.new(); dbliz.text = "Blizzard"; dbliz.add_theme_font_size_override("font_size", 11); _apply_accent_btn(dbliz, main.CYAN, 0.20, 6, 4)
	dbliz.pressed.connect(func(): main.sim.toggle_district_blizzard_policy(active_district); main.world_renderer.overlay_dirty = true; refresh_hud()); dbtns.add_child(dbliz)
	var dalrm := Button.new(); dalrm.text = "Alarm"; dalrm.add_theme_font_size_override("font_size", 11); _apply_accent_btn(dalrm, main.AMBER, 0.20, 6, 4)
	dalrm.pressed.connect(func(): main.input_ctrl.local_alarm_on = not main.input_ctrl.local_alarm_on; main.sim.toggle_district_alarm(active_district, main.input_ctrl.local_alarm_on); main.world_renderer.overlay_dirty = true); dbtns.add_child(dalrm)
	overlay_legend_panel = PanelContainer.new()
	overlay_legend_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	var leg_sb := StyleBoxFlat.new()
	leg_sb.bg_color = Color(0.05, 0.065, 0.085, 0.94)
	leg_sb.border_color = main.CYAN
	leg_sb.set_border_width_all(1); leg_sb.border_width_left = 3; leg_sb.set_corner_radius_all(2)
	leg_sb.content_margin_left = 12; leg_sb.content_margin_right = 12; leg_sb.content_margin_top = 6; leg_sb.content_margin_bottom = 6
	overlay_legend_panel.add_theme_stylebox_override("panel", leg_sb)
	overlay_legend_panel.anchor_top = 1.0; overlay_legend_panel.anchor_bottom = 1.0
	overlay_legend_panel.offset_left = 228; overlay_legend_panel.offset_right = 528; overlay_legend_panel.offset_top = -152; overlay_legend_panel.offset_bottom = -114
	overlay_legend_panel.visible = false; gameplay_root.add_child(overlay_legend_panel)
	overlay_legend_label = Label.new(); overlay_legend_label.add_theme_font_size_override("font_size", 11); overlay_legend_label.add_theme_color_override("font_color", main.SNOW_TEXT)
	overlay_legend_panel.add_child(overlay_legend_label)

	var devac := Button.new(); devac.text = "Evacuate"; devac.add_theme_font_size_override("font_size", 11); _apply_accent_btn(devac, main.RED, 0.20, 6, 4)
	devac.pressed.connect(func(): main.sim.toggle_district_evacuate(active_district); refresh_hud()); dbtns.add_child(devac)


func request_confirm(message: String, on_yes: Callable) -> void:
	if confirm_overlay == null:
		on_yes.call()
		return
	confirm_label.text = message
	_confirm_callback = on_yes
	confirm_overlay.visible = true


func _build_system_modal(hud_theme: Theme, sys_style: StyleBox, font_bold: Font) -> void:
	system_overlay = ColorRect.new(); system_overlay.name = "SystemModalScrim"
	system_overlay.color = Color(0.01, 0.02, 0.03, 0.62)
	system_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	system_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	system_overlay.visible = false; hud_layer.add_child(system_overlay)

	system_panel = PanelContainer.new(); system_panel.theme = hud_theme; system_panel.add_theme_stylebox_override("panel", sys_style)
	system_panel.anchor_left = 0.5; system_panel.anchor_right = 0.5; system_panel.anchor_top = 0.5; system_panel.anchor_bottom = 0.5
	system_panel.offset_left = -285; system_panel.offset_right = 285; system_panel.offset_top = -316; system_panel.offset_bottom = 260
	system_panel.visible = false; system_overlay.add_child(system_panel)
	var sys_vbox := VBoxContainer.new(); sys_vbox.add_theme_constant_override("separation", 6); system_panel.add_child(sys_vbox)
	var sys_hdr := HBoxContainer.new(); sys_hdr.add_theme_constant_override("separation", 6); sys_vbox.add_child(sys_hdr)
	var sys_title := Label.new(); sys_title.text = tr("UI_SYS_TITLE"); sys_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if font_bold != null: sys_title.add_theme_font_override("font", font_bold)
	sys_title.add_theme_font_size_override("font_size", 19); sys_title.add_theme_color_override("font_color", main.AMBER); sys_hdr.add_child(sys_title)
	_locale_labels["UI_SYS_TITLE"] = sys_title
	var resume_btn := Button.new(); resume_btn.text = tr("UI_SYS_RESUME"); _apply_accent_btn(resume_btn, main.AMBER, 0.22); resume_btn.pressed.connect(main.session_ctrl.toggle_system_menu); sys_hdr.add_child(resume_btn)
	_locale_btns["UI_SYS_RESUME"] = resume_btn
	var sandbox_sys_btn := Button.new(); sandbox_sys_btn.text = tr("UI_BTN_SANDBOX"); _apply_accent_btn(sandbox_sys_btn, main.CYAN, 0.20)
	_locale_btns["UI_BTN_SANDBOX"] = sandbox_sys_btn
	sandbox_sys_btn.pressed.connect(func(): request_confirm("Switch to Sandbox Metropolis?", func(): system_open = false; system_panel.visible = false; system_overlay.visible = false; main.session_ctrl.start_sandbox_metropolis(main.session_ctrl.current_seed)))
	sys_hdr.add_child(sandbox_sys_btn)
	var new_seed_btn := Button.new(); new_seed_btn.text = tr("UI_BTN_NEW_SEED"); _apply_metal_btn(new_seed_btn)
	_locale_btns["UI_BTN_NEW_SEED"] = new_seed_btn
	new_seed_btn.pressed.connect(func(): request_confirm("Return to Title Screen? Unsaved progress will be lost.", func(): system_open = false; main.session_ctrl.open_title_screen())); sys_hdr.add_child(new_seed_btn)
	var sys_rule := ColorRect.new(); sys_rule.color = Color(0.76, 0.59, 0.29, 0.65); sys_rule.custom_minimum_size = Vector2(0, 1); sys_vbox.add_child(sys_rule)

	var saves_lbl := Label.new(); saves_lbl.text = tr("UI_SYS_SAVES"); saves_lbl.add_theme_font_size_override("font_size", 12); saves_lbl.add_theme_color_override("font_color", main.CYAN); sys_vbox.add_child(saves_lbl)
	_locale_labels["UI_SYS_SAVES"] = saves_lbl
	_slot_meta_labels.clear(); _slot_save_btns.clear(); _slot_load_btns.clear()
	for slot in [1, 2, 3]:
		var srow := HBoxContainer.new(); srow.add_theme_constant_override("separation", 8); sys_vbox.add_child(srow)
		var slbl := Label.new(); slbl.text = main.session_ctrl.get_slot_meta_label(slot); slbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; slbl.add_theme_font_size_override("font_size", 12); slbl.add_theme_color_override("font_color", main.SNOW_TEXT); srow.add_child(slbl)
		_slot_meta_labels.append(slbl)
		var cs: int = slot
		var sb := Button.new(); sb.text = "%s %d" % [tr("UI_SYS_SAVE_SLOT"), slot]; _apply_metal_btn(sb); sb.pressed.connect(func():
			if FileAccess.file_exists("user://saves/slot_%d.ccsv" % cs):
				request_confirm("Overwrite Save Slot %d?" % cs, func(): main.session_ctrl.save_slot(cs))
			else:
				main.session_ctrl.save_slot(cs)
		); srow.add_child(sb); _slot_save_btns.append(sb)
		var lb := Button.new(); lb.text = "%s %d" % [tr("UI_SYS_LOAD_SLOT"), slot]; _apply_accent_btn(lb, main.CYAN, 0.16); lb.pressed.connect(func():
			request_confirm("Load Slot %d? Current unsaved progress will be lost." % cs, func(): main.session_ctrl.load_slot(cs))
		); srow.add_child(lb); _slot_load_btns.append(lb)

	var aud_lbl := Label.new(); aud_lbl.text = tr("UI_SYS_AUDIO"); aud_lbl.add_theme_font_size_override("font_size", 12); aud_lbl.add_theme_color_override("font_color", main.CYAN); sys_vbox.add_child(aud_lbl)
	_locale_labels["UI_SYS_AUDIO"] = aud_lbl
	var atm = main.atmosphere
	for spec in [["UI_SYS_MASTER", -48.0, 0.0, atm.master_db, 0], ["UI_SYS_WIND", 0.0, 1.5, atm.ambience_scale, 1], ["UI_SYS_SFX", 0.0, 1.5, atm.sfx_scale, 2], ["UI_SYS_MUSIC", 0.0, 1.5, atm.music_scale, 3]]:
		var arow := HBoxContainer.new(); arow.add_theme_constant_override("separation", 8); sys_vbox.add_child(arow)
		var al := Label.new(); al.text = tr(spec[0]); al.custom_minimum_size = Vector2(72, 0); al.add_theme_font_size_override("font_size", 12); arow.add_child(al)
		_locale_labels[spec[0]] = al
		var sl := HSlider.new(); sl.min_value = spec[1]; sl.max_value = spec[2]; sl.step = 0.05 if spec[4] > 0 else 1.0; sl.value = spec[3]; sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var ch: int = spec[4]
		sl.value_changed.connect(func(v: float):
			if ch == 0: atm.master_db = v
			elif ch == 1: atm.ambience_scale = v
			elif ch == 2: atm.sfx_scale = v
			else: atm.music_scale = v
			if atm.audio != null: atm.audio.set_volumes(atm.master_db, atm.ambience_scale, atm.sfx_scale, atm.music_scale)
		)
		arow.add_child(sl)

	var gfx_row := HBoxContainer.new(); gfx_row.add_theme_constant_override("separation", 8); sys_vbox.add_child(gfx_row)
	var gfx_lbl := Label.new(); gfx_lbl.text = tr("UI_SYS_GRAPHICS"); gfx_lbl.add_theme_font_size_override("font_size", 12); gfx_lbl.add_theme_color_override("font_color", main.CYAN); gfx_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; gfx_row.add_child(gfx_lbl)
	_locale_labels["UI_SYS_GRAPHICS"] = gfx_lbl
	preset_high_btn = Button.new(); preset_high_btn.text = tr("UI_SYS_PRESET_HIGH"); _apply_metal_btn(preset_high_btn); preset_high_btn.pressed.connect(func(): atm.apply_graphics_preset("High")); gfx_row.add_child(preset_high_btn)
	_locale_btns["UI_SYS_PRESET_HIGH"] = preset_high_btn
	preset_deck_btn = Button.new(); preset_deck_btn.text = tr("UI_SYS_PRESET_DECK"); _apply_metal_btn(preset_deck_btn); preset_deck_btn.pressed.connect(func(): atm.apply_graphics_preset("Steam Deck")); gfx_row.add_child(preset_deck_btn)
	var cb_btn := Button.new(); cb_btn.text = tr("UI_SYS_COLORBLIND"); cb_btn.add_theme_font_size_override("font_size", 11); _apply_metal_btn(cb_btn)
	_locale_btns["UI_SYS_COLORBLIND"] = cb_btn
	cb_btn.pressed.connect(func():
		colorblind_mode = not colorblind_mode
		if crt_radar != null: crt_radar.colorblind_mode = colorblind_mode
		_set_btn_active("cb_mode", cb_btn, colorblind_mode, main.CYAN, 0.22, 8, 4)
		show_toast("Colorblind palette: %s" % ("ON" if colorblind_mode else "OFF"))
	)
	gfx_row.add_child(cb_btn)

	var scale_row := HBoxContainer.new(); scale_row.add_theme_constant_override("separation", 8); sys_vbox.add_child(scale_row)
	var sc_lbl := Label.new(); sc_lbl.text = tr("UI_SYS_UI_SCALE"); sc_lbl.custom_minimum_size = Vector2(72, 0); sc_lbl.add_theme_font_size_override("font_size", 12); sc_lbl.add_theme_color_override("font_color", main.CYAN); scale_row.add_child(sc_lbl)
	_locale_labels["UI_SYS_UI_SCALE"] = sc_lbl
	var sc_sl := HSlider.new(); sc_sl.min_value = 1.0; sc_sl.max_value = 1.5; sc_sl.step = 0.05; sc_sl.value = ui_scale; sc_sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var sc_val := Label.new(); sc_val.text = "%d%%" % int(round(ui_scale * 100.0)); sc_val.custom_minimum_size = Vector2(44, 0); sc_val.add_theme_font_size_override("font_size", 12)
	sc_sl.value_changed.connect(func(v: float):
		ui_scale = v
		sc_val.text = "%d%%" % int(round(v * 100.0))
		if main.get_window() != null: main.get_window().content_scale_factor = v
	)
	scale_row.add_child(sc_sl); scale_row.add_child(sc_val)

	var lang_row := HBoxContainer.new(); lang_row.add_theme_constant_override("separation", 8); sys_vbox.add_child(lang_row)
	var lang_lbl := Label.new(); lang_lbl.text = tr("UI_SYS_LANGUAGE"); lang_lbl.add_theme_font_size_override("font_size", 12); lang_lbl.add_theme_color_override("font_color", main.CYAN); lang_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; lang_row.add_child(lang_lbl)
	_locale_labels["UI_SYS_LANGUAGE"] = lang_lbl
	locale_btn = OptionButton.new()
	var locales := TranslationServer.get_loaded_locales()
	if locales.is_empty(): locales = PackedStringArray(["en"])
	var loc_names := {"en": "English (EN)", "pt_BR": "Português (BR)", "es": "Español (ES)", "de": "Deutsch (DE)"}
	for li in range(locales.size()):
		var loc: String = locales[li]
		locale_btn.add_item(loc_names.get(loc, loc.to_upper()))
		locale_btn.set_item_metadata(li, loc)
	locale_btn.item_selected.connect(func(idx: int):
		var meta = locale_btn.get_item_metadata(idx)
		apply_locale(String(meta) if meta != null else locale_btn.get_item_text(idx))
	)
	lang_row.add_child(locale_btn)
	var ach_hdr := Label.new(); ach_hdr.text = tr("UI_SYS_ACHIEVEMENTS"); ach_hdr.add_theme_font_size_override("font_size", 12); ach_hdr.add_theme_color_override("font_color", main.AMBER); sys_vbox.add_child(ach_hdr)
	_locale_labels["UI_SYS_ACHIEVEMENTS"] = ach_hdr
	achievements_label = Label.new(); achievements_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; achievements_label.add_theme_font_size_override("font_size", 12); achievements_label.add_theme_color_override("font_color", main.SNOW_TEXT); sys_vbox.add_child(achievements_label)
	var quit_btn := Button.new(); quit_btn.text = tr("UI_SYS_QUIT"); _apply_accent_btn(quit_btn, main.RED, 0.22, 10, 5)
	_locale_btns["UI_SYS_QUIT"] = quit_btn
	quit_btn.pressed.connect(func(): request_confirm("Quit Cold Crank to Desktop?", func(): main.get_tree().quit()))
	sys_vbox.add_child(quit_btn)

	confirm_overlay = ColorRect.new(); confirm_overlay.name = "ConfirmModalScrim"
	confirm_overlay.color = Color(0.0, 0.0, 0.0, 0.72)
	confirm_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	confirm_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	confirm_overlay.visible = false; hud_layer.add_child(confirm_overlay)
	var cp := PanelContainer.new(); cp.theme = hud_theme; cp.add_theme_stylebox_override("panel", sys_style)
	cp.anchor_left = 0.5; cp.anchor_right = 0.5; cp.anchor_top = 0.5; cp.anchor_bottom = 0.5
	cp.offset_left = -210; cp.offset_right = 210; cp.offset_top = -78; cp.offset_bottom = 78
	confirm_overlay.add_child(cp)
	var cv := VBoxContainer.new(); cv.add_theme_constant_override("separation", 12); cv.alignment = BoxContainer.ALIGNMENT_CENTER; cp.add_child(cv)
	confirm_label = Label.new(); confirm_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; confirm_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	confirm_label.add_theme_font_size_override("font_size", 14); confirm_label.add_theme_color_override("font_color", main.SNOW_TEXT); cv.add_child(confirm_label)
	var crow := HBoxContainer.new(); crow.alignment = BoxContainer.ALIGNMENT_CENTER; crow.add_theme_constant_override("separation", 12); cv.add_child(crow)
	var cyes := Button.new(); cyes.text = tr("UI_CONFIRM_YES"); _apply_accent_btn(cyes, main.AMBER, 0.28, 16, 6)
	cyes.pressed.connect(func():
		confirm_overlay.visible = false
		if _confirm_callback.is_valid():
			_confirm_callback.call()
	)
	crow.add_child(cyes)
	var cno := Button.new(); cno.text = tr("UI_CONFIRM_NO"); _apply_metal_btn(cno)
	cno.pressed.connect(func(): confirm_overlay.visible = false; _confirm_callback = Callable())
	crow.add_child(cno)

	toast_label = Label.new()
	toast_label.anchor_left = 0.5; toast_label.anchor_right = 0.5
	toast_label.offset_left = -220; toast_label.offset_right = 220; toast_label.offset_top = 142; toast_label.offset_bottom = 170
	toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if font_bold != null: toast_label.add_theme_font_override("font", font_bold)
	toast_label.add_theme_font_size_override("font_size", 16); toast_label.add_theme_color_override("font_color", main.AMBER)
	toast_label.add_theme_color_override("font_outline_color", Color(0.02, 0.03, 0.05, 0.94)); toast_label.add_theme_constant_override("outline_size", 4)
	toast_label.visible = false; hud_layer.add_child(toast_label)


func _build_title_and_outcome(hud_theme: Theme, metal_amber_sb: StyleBox, font_bold: Font) -> void:
	title_overlay = Control.new(); title_overlay.name = "TitleScreenOverlay"; title_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	title_overlay.theme = hud_theme; title_overlay.visible = false; hud_layer.add_child(title_overlay)
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.36, 0.68, 1.0])
	grad.colors = PackedColorArray([Color(0.02, 0.03, 0.05, 0.88), Color(0.02, 0.035, 0.055, 0.58), Color(0.02, 0.035, 0.055, 0.14), Color(0.02, 0.035, 0.055, 0.0)])
	var gtex := GradientTexture2D.new(); gtex.gradient = grad; gtex.width = 512; gtex.height = 16; gtex.fill = GradientTexture2D.FILL_LINEAR; gtex.fill_from = Vector2(0.0, 0.5); gtex.fill_to = Vector2(1.0, 0.5)
	var scrim := TextureRect.new(); scrim.texture = gtex; scrim.set_anchors_preset(Control.PRESET_FULL_RECT); scrim.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; scrim.stretch_mode = TextureRect.STRETCH_SCALE; scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title_overlay.add_child(scrim)

	title_panel = PanelContainer.new(); title_panel.add_theme_stylebox_override("panel", _make_metal_stylebox("res://assets/ui/panel_metal_amber.png", 26, 28, 24))
	title_panel.anchor_top = 0.5; title_panel.anchor_bottom = 0.5; title_panel.offset_left = 48; title_panel.offset_right = 472; title_panel.offset_top = -245; title_panel.offset_bottom = 245
	title_overlay.add_child(title_panel)
	var tv := VBoxContainer.new(); tv.add_theme_constant_override("separation", 9); tv.alignment = BoxContainer.ALIGNMENT_CENTER; title_panel.add_child(tv)
	var t_name := Label.new(); t_name.text = "COLD CRANK"
	if font_bold != null: t_name.add_theme_font_override("font", font_bold)
	t_name.add_theme_font_size_override("font_size", 48); t_name.add_theme_color_override("font_color", main.AMBER); tv.add_child(t_name)
	var t_rule := ColorRect.new(); t_rule.color = Color(0.82, 0.64, 0.30, 0.85); t_rule.custom_minimum_size = Vector2(0, 2); tv.add_child(t_rule)
	var t_sub := Label.new(); t_sub.text = tr("UI_TITLE_SUBTITLE")
	if font_bold != null: t_sub.add_theme_font_override("font", font_bold)
	t_sub.add_theme_font_size_override("font_size", 13); t_sub.add_theme_color_override("font_color", main.CYAN); tv.add_child(t_sub)
	var seed_lbl := Label.new(); seed_lbl.text = tr("UI_TITLE_SEED").to_upper(); seed_lbl.add_theme_font_size_override("font_size", 11); seed_lbl.add_theme_color_override("font_color", Color(0.68, 0.76, 0.84)); tv.add_child(seed_lbl)
	var seed_row := HBoxContainer.new(); seed_row.add_theme_constant_override("separation", 6); tv.add_child(seed_row)
	seed_input = LineEdit.new(); seed_input.text = str(main.session_ctrl.current_seed); seed_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL; seed_row.add_child(seed_input)
	var rng_btn := Button.new(); rng_btn.text = tr("UI_TITLE_RNG"); rng_btn.custom_minimum_size = Vector2(54, 0); _apply_metal_btn(rng_btn)
	rng_btn.pressed.connect(func(): seed_input.text = str(absi(randi() * 48271 + 1337))); seed_row.add_child(rng_btn)

	var diff_row := HBoxContainer.new(); diff_row.add_theme_constant_override("separation", 6); tv.add_child(diff_row)
	diff_btns.clear()
	for dspec in [["STANDARD", 0], ["HARSH", 1], ["IRONMAN", 2]]:
		var db_d := Button.new(); db_d.text = dspec[0]; db_d.size_flags_horizontal = Control.SIZE_EXPAND_FILL; db_d.add_theme_font_size_override("font_size", 12)
		var di: int = dspec[1]
		db_d.pressed.connect(func():
			selected_difficulty = di
			for bi in range(diff_btns.size()):
				_set_btn_active("diff_%d" % bi, diff_btns[bi], bi == selected_difficulty, main.AMBER if bi != 2 else main.RED, 0.24, 6, 4)
		)
		diff_row.add_child(db_d); diff_btns.append(db_d)
		_set_btn_active("diff_%d" % di, db_d, di == selected_difficulty, main.AMBER if di != 2 else main.RED, 0.24, 6, 4)

	var fw_btn := Button.new(); fw_btn.text = "EXPEDITION — FIRST WHITEOUT"; fw_btn.custom_minimum_size = Vector2(0, 42)
	if font_bold != null: fw_btn.add_theme_font_override("font", font_bold)
	fw_btn.add_theme_font_size_override("font_size", 16); _apply_accent_btn(fw_btn, main.AMBER, 0.28, 12, 7)
	fw_btn.pressed.connect(func():
		var s := seed_input.text.strip_edges(); var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		main.session_ctrl.start_expedition_first_whiteout(parsed if parsed != 0 else 0x1337C01DC2A4, selected_difficulty)
	); tv.add_child(fw_btn)
	var start_btn := Button.new(); start_btn.text = "SKIRMISH — FRONTIER"; start_btn.custom_minimum_size = Vector2(0, 38)
	if font_bold != null: start_btn.add_theme_font_override("font", font_bold)
	start_btn.add_theme_font_size_override("font_size", 14); _apply_accent_btn(start_btn, main.CYAN, 0.22, 12, 6)
	start_btn.pressed.connect(func():
		var s := seed_input.text.strip_edges(); var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		main.session_ctrl.start_new_expedition(parsed if parsed != 0 else 0x1337C01DC2A4)
	); tv.add_child(start_btn)
	var sandbox_btn := Button.new(); sandbox_btn.text = "SANDBOX METROPOLIS"; sandbox_btn.custom_minimum_size = Vector2(0, 34)
	if font_bold != null: sandbox_btn.add_theme_font_override("font", font_bold)
	sandbox_btn.add_theme_font_size_override("font_size", 13); _apply_metal_btn(sandbox_btn)
	sandbox_btn.pressed.connect(func():
		var s := seed_input.text.strip_edges(); var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		main.session_ctrl.start_sandbox_metropolis(parsed if parsed != 0 else 0xC01DC2A45A4DB07)
	); tv.add_child(sandbox_btn)
	var foot_lbl := Label.new(); foot_lbl.text = tr("UI_TITLE_FOOTER"); foot_lbl.add_theme_font_size_override("font_size", 10); foot_lbl.add_theme_color_override("font_color", Color(0.56, 0.64, 0.72)); tv.add_child(foot_lbl)

	outcome_panel = PanelContainer.new(); outcome_panel.theme = hud_theme; outcome_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	outcome_panel.anchor_left = 0.5; outcome_panel.anchor_right = 0.5; outcome_panel.anchor_top = 0.5; outcome_panel.anchor_bottom = 0.5
	outcome_panel.offset_left = -220; outcome_panel.offset_right = 220; outcome_panel.offset_top = -88; outcome_panel.offset_bottom = 88
	outcome_panel.visible = false; hud_layer.add_child(outcome_panel)
	var ov := VBoxContainer.new(); ov.add_theme_constant_override("separation", 10); ov.alignment = BoxContainer.ALIGNMENT_CENTER; outcome_panel.add_child(ov)
	outcome_title = Label.new(); outcome_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if font_bold != null: outcome_title.add_theme_font_override("font", font_bold)
	outcome_title.add_theme_font_size_override("font_size", 24); outcome_title.add_theme_color_override("font_color", main.AMBER); ov.add_child(outcome_title)
	var obtn_row := HBoxContainer.new(); obtn_row.alignment = BoxContainer.ALIGNMENT_CENTER; obtn_row.add_theme_constant_override("separation", 12); ov.add_child(obtn_row)
	outcome_continue_btn = Button.new(); outcome_continue_btn.text = tr("UI_BTN_CONTINUE_ENDLESS"); _apply_accent_btn(outcome_continue_btn, main.CYAN, 0.22)
	outcome_continue_btn.pressed.connect(func(): main.sim.accept_endless_continue(); outcome_panel.visible = false); obtn_row.add_child(outcome_continue_btn)
	var restart_btn := Button.new(); restart_btn.text = tr("UI_BTN_RESTART"); _apply_accent_btn(restart_btn, main.AMBER, 0.22)
	restart_btn.pressed.connect(func(): outcome_panel.visible = false; main.session_ctrl.open_title_screen()); obtn_row.add_child(restart_btn)


func _build_dock(_font_bold: Font) -> void:
	var dock_script := load("res://scripts/ui/hud_build_dock.gd") as Script
	if dock_script != null:
		build_dock = dock_script.new()
		build_dock.anchor_left = 0.5; build_dock.anchor_right = 0.5; build_dock.anchor_top = 1.0; build_dock.anchor_bottom = 1.0
		build_dock.offset_left = -332; build_dock.offset_right = 436; build_dock.offset_top = -104; build_dock.offset_bottom = -8
		gameplay_root.add_child(build_dock)
		build_dock.configure_categories(main.BUILD_CATEGORIES)
		build_dock.category_selected.connect(func(c_idx: int):
			main.input_ctrl.build_cat_index = c_idx
			build_dock.populate_items(c_idx)
		)
		build_dock.build_item_selected.connect(func(target_kind: int): main.input_ctrl.select_build_item_by_kind(target_kind))
		build_row = build_dock.build_row
		inspect_row = build_dock.inspect_row
	else:
		build_row = HBoxContainer.new(); inspect_row = HBoxContainer.new()
		gameplay_root.add_child(build_row); gameplay_root.add_child(inspect_row)

	inspector_label = Label.new(); inspector_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inspector_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; inspector_label.add_theme_font_size_override("font_size", 12)
	inspector_label.add_theme_color_override("font_color", main.SNOW_TEXT); inspect_row.add_child(inspector_label)

	valve_btns.clear()
	var valve_btn := Button.new(); valve_btn.text = tr("UI_BTN_OPEN_CLOSE"); _apply_accent_btn(valve_btn, main.CYAN, 0.20, 8, 5)
	valve_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			main.sim.toggle_valve_open(main.input_ctrl.selected_entity_raw); main.world_renderer.overlay_dirty = true
	); inspect_row.add_child(valve_btn); valve_btns.append(valve_btn)
	var prio_btn := Button.new(); prio_btn.text = tr("UI_BTN_PRIORITY"); _apply_metal_btn(prio_btn)
	prio_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0: main.sim.cycle_valve_priority(main.input_ctrl.selected_entity_raw)
	); inspect_row.add_child(prio_btn); valve_btns.append(prio_btn)
	var fluid_btn := Button.new(); fluid_btn.text = tr("UI_BTN_FLUID"); _apply_accent_btn(fluid_btn, main.CYAN, 0.20, 8, 5)
	fluid_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			main.sim.cycle_valve_fluid(main.input_ctrl.selected_entity_raw); main.world_renderer.overlay_dirty = true
	); inspect_row.add_child(fluid_btn); valve_btns.append(fluid_btn)
	var shift_btn := Button.new(); shift_btn.text = tr("UI_BTN_SHIFT"); _apply_accent_btn(shift_btn, main.AMBER, 0.20, 8, 5)
	shift_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0: main.sim.cycle_building_shift_mode(main.input_ctrl.selected_entity_raw)
	); inspect_row.add_child(shift_btn); valve_btns.append(shift_btn)
	var purge_btn := Button.new(); purge_btn.text = tr("UI_BTN_PURGE"); _apply_accent_btn(purge_btn, main.CYAN, 0.22, 8, 5)
	purge_btn.pressed.connect(func():
		main.sim.trigger_engineer_purge(main.input_ctrl.selected_entity_raw); main.world_renderer.overlay_dirty = true
	); inspect_row.add_child(purge_btn); valve_btns.append(purge_btn)

	ruin_btns.clear()
	for rs in [[tr("UI_BTN_RECONSTRUCT"), 0, main.CYAN], [tr("UI_BTN_CANNIBALIZE"), 1, main.RED], [tr("UI_BTN_FORTIFY"), 2, Color(0.36, 0.88, 0.56)]]:
		var rb := Button.new(); rb.text = rs[0]; _apply_accent_btn(rb, rs[2], 0.20, 8, 5); var rd_code: int = rs[1]
		rb.pressed.connect(func():
			if main.input_ctrl.selected_entity_raw != 0:
				main.sim.set_ruin_destiny(main.input_ctrl.selected_entity_raw, rd_code); main.world_renderer.overlay_dirty = true
		); rb.visible = false; inspect_row.add_child(rb); ruin_btns.append(rb)

	retool_btn = Button.new(); retool_btn.text = tr("UI_BTN_RETOOL"); _apply_accent_btn(retool_btn, main.AMBER, 0.22, 6, 4); retool_btn.visible = false
	retool_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0: main.sim.toggle_dual_factory_retool(main.input_ctrl.selected_entity_raw)
	); inspect_row.add_child(retool_btn)

	dual_queue_btns.clear()
	for qs in [["Plow 25", 30, main.CYAN], ["HT 45", 39, main.AMBER], ["Tank 85", 46, main.AMBER], ["Arty 95", 47, main.RED]]:
		var qb := Button.new(); qb.text = qs[0]; qb.add_theme_font_size_override("font_size", 11); _apply_accent_btn(qb, qs[2], 0.18, 6, 4); qb.visible = false
		var uk: int = qs[1]
		qb.pressed.connect(func():
			if main.input_ctrl.selected_entity_raw != 0:
				main.sim.queue_vehicle_production(main.input_ctrl.selected_entity_raw, uk)
				show_toast("Queued unit production.")
		); inspect_row.add_child(qb); dual_queue_btns.append(qb)

	train_queue_btn = Button.new(); train_queue_btn.text = "Train 120"; train_queue_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(train_queue_btn, main.AMBER, 0.22, 6, 4); train_queue_btn.visible = false
	train_queue_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			main.sim.queue_vehicle_production(main.input_ctrl.selected_entity_raw, 48)
			show_toast("Queued Armored Train.")
	); inspect_row.add_child(train_queue_btn)

	unit_cmd_btns.clear()
	for us in [["Atk-Move", 0, main.AMBER], ["Hold", 1, main.CYAN], ["Retreat", 2, main.RED]]:
		var ub := Button.new(); ub.text = us[0]; ub.add_theme_font_size_override("font_size", 11); _apply_accent_btn(ub, us[2], 0.20, 6, 4); ub.visible = false
		var st_code: int = us[1]
		ub.pressed.connect(func(): main.sim.set_selected_units_stance(st_code); refresh_hud())
		inspect_row.add_child(ub); unit_cmd_btns.append(ub)
	var warm_btn := Button.new(); warm_btn.text = "Idle Warm"; warm_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(warm_btn, main.AMBER, 0.20, 6, 4); warm_btn.visible = false
	warm_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0: main.sim.toggle_vehicle_idle_warm(main.input_ctrl.selected_entity_raw)
		refresh_hud()
	); inspect_row.add_child(warm_btn); unit_cmd_btns.append(warm_btn)
	var fmsn_btn := Button.new(); fmsn_btn.text = "Fire Msn"; fmsn_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(fmsn_btn, main.RED, 0.22, 6, 4); fmsn_btn.visible = false
	fmsn_btn.pressed.connect(func():
		main.input_ctrl.artillery_target_mode = true
		show_toast("Left-click ground target for artillery fire mission.")
	); inspect_row.add_child(fmsn_btn); unit_cmd_btns.append(fmsn_btn)

	dist_assign_btn = Button.new(); dist_assign_btn.text = "Dist +"; dist_assign_btn.add_theme_font_size_override("font_size", 11); _apply_metal_btn(dist_assign_btn); dist_assign_btn.visible = false
	dist_assign_btn.pressed.connect(func():
		var sr: int = main.input_ctrl.selected_entity_raw
		if sr != 0:
			var next_d := (int(_entity_district_map.get(sr, 0)) + 1) % 8
			_entity_district_map[sr] = next_d
			main.sim.set_building_district(sr, next_d)
			show_toast("Assigned to District %d" % next_d)
	); inspect_row.add_child(dist_assign_btn)

	var insp_close_btn := Button.new(); insp_close_btn.text = "×"; insp_close_btn.custom_minimum_size = Vector2(32, 32); insp_close_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_apply_metal_btn(insp_close_btn); insp_close_btn.pressed.connect(main.input_ctrl.clear_selection); inspect_row.add_child(insp_close_btn)


func update_box_select_ui(start_pos: Vector2, cur: Vector2, civil_mode: bool) -> void:
	if box_rect_ui == null: return
	if cur.distance_to(start_pos) < 10.0:
		box_rect_ui.visible = false; return
	box_rect_ui.position = Vector2(minf(start_pos.x, cur.x), minf(start_pos.y, cur.y))
	box_rect_ui.size = Vector2(absf(cur.x - start_pos.x), absf(cur.y - start_pos.y))
	var c: Color = main.AMBER if civil_mode else main.CYAN
	if box_style != null:
		box_style.border_color = c; box_style.bg_color = Color(c.r, c.g, c.b, 0.12)
	box_rect_ui.visible = true


func hide_box_select_ui() -> void:
	if box_rect_ui != null: box_rect_ui.visible = false


func show_toast(msg: String) -> void:
	if toast_label == null: return
	toast_label.text = msg; toast_label.visible = true; toast_timer = 2.6


func tick_hud(delta: float) -> void:
	if toast_timer > 0.0:
		toast_timer -= delta
		if toast_timer <= 0.0 and toast_label != null:
			toast_label.visible = false
	if toast_label != null and (system_open or title_open):
		toast_label.visible = false
	alert_pulse_t += delta
	for ai in range(alert_wrappers.size()):
		var aw: Control = alert_wrappers[ai]
		if aw.visible:
			var p := 0.84 + 0.16 * sin(alert_pulse_t * 5.2 + float(ai) * 1.1)
			aw.modulate = Color(1.0, 0.94 + 0.06 * p, 0.94 + 0.06 * p, p)
	if voices_led != null and voices_btn != null and voices_btn.visible:
		voices_led.modulate.a = 0.55 + 0.45 * sin(alert_pulse_t * 4.2)
	hud_timer += delta
	if hud_timer >= 0.10:
		hud_timer = 0.0
		refresh_hud()


func _update_citizen_bars(ent_raw: int) -> void:
	if cit_bars.is_empty() or ent_raw == 0 or main.sim == null: return
	var vitals: PackedFloat32Array = main.sim.get_citizen_vitals(ent_raw)
	if vitals.size() < 4: return
	if cit_bars.has("temp"):
		var pair: Array = cit_bars["temp"]
		(pair[0] as ProgressBar).value = clampf((vitals[0] - 28.0) / 9.0 * 100.0, 0.0, 100.0)
		(pair[1] as Label).text = "%.1f°C" % vitals[0]
	for kv in [["health", vitals[1]], ["hunger", 100.0 - vitals[2]], ["morale", vitals[3]]]:
		if cit_bars.has(kv[0]):
			var pair: Array = cit_bars[kv[0]]
			(pair[0] as ProgressBar).value = clampf(kv[1], 0.0, 100.0)
			(pair[1] as Label).text = "%.0f%%" % kv[1]


func _format_achievements_display(raw: String) -> String:
	return raw.replace("ACH_FIRST_BLIZZARD", "First Blizzard").replace("ACH_RAID_REPELLED", "Raid Repelled").replace("ACH_BLUEPRINT_REBUILT", "Blueprint Rebuilt").replace("ACH_RAIL_SABOTAGE", "Rail Sabotage").replace("ACH_DIPLOMACY_CONVOY", "Diplomacy Convoy").replace("ACH_OUTPOST_INTERDICTED", "Outpost Interdicted")


func refresh_hud() -> void:
	if main.sim == null: return
	if not _catalog_costs_synced and build_dock != null:
		_catalog_costs_synced = true
		build_dock.sync_catalog_costs(main.sim)
	var eco: PackedFloat32Array = main.sim.get_economy_snapshot()
	var z_txt_cur: String = main.sim.get_active_deposits_summary(int(floor(main._camera_rig.position.x)), int(floor(main._camera_rig.position.z)))
	if res_console != null and eco.size() >= 19:
		res_console.update_telemetry(eco, "%s  |  Morale: %.0f%%" % [z_txt_cur, eco[6]])

	var spd: int = main.sim.get_speed()
	var fc_nums := PackedFloat32Array()
	for tok in main.sim.get_forecast_string().split(" "):
		var clean: String = tok.replace("°", "").replace("C", "")
		if clean.is_valid_int() or clean.is_valid_float():
			fc_nums.append(clean.to_float())
	if gauge_cluster != null:
		var clk: String = main.sim.get_clock_string()
		var is_day: bool = main.sim.get_shift_phase() == 0
		var prog := 0.25 if is_day else 0.75
		var colon := clk.find(":")
		if colon >= 2:
			prog = fmod((clk.substr(colon - 2, 2).to_float() + clk.substr(colon + 1, 2).to_float() / 60.0) / 24.0, 1.0)
		gauge_cluster.set_active_speed(spd)
		gauge_cluster.update_state(main.sim.get_ambient_temp(), is_day, prog, main.sim.get_climate_tier(), spd == 0, fc_nums, clk)

	# Build radar blips strictly from authoritative C# FoW contact stream (true 2-way FoW!)
	if crt_radar != null:
		var rbuf: PackedFloat32Array = main.sim.get_radar_contacts_packed()
		var blips := PackedVector3Array()
		for ri in range(rbuf.size() / 4):
			var ro := ri * 4
			var rkind := rbuf[ro + 2]
			var optical := rbuf[ro + 3]
			if absf(rkind - 1.0) < 0.1 and optical < 0.5:
				rkind = 4.0 # Radar-only unconfirmed hostile contact echo
			blips.append(Vector3(rbuf[ro], rbuf[ro + 1], rkind))
		crt_radar.update_radar(Vector2(main._camera_rig.position.x, main._camera_rig.position.z), blips, main.input_ctrl.overlay_mode, main._camera_rig.yaw_rad if main._camera_rig != null else 0.55)
	if overlay_legend_panel != null:
		var om: int = int(main.input_ctrl.overlay_mode)
		overlay_legend_panel.visible = om > 0 and not title_open and not system_open
		if om > 0 and overlay_legend_label != null:
			var leg := {
				1: "HEAT: Blue=Freezing · Amber=Heated",
				2: "DIESEL: Cyan=Additive · Amber=Common · Red=Dry",
				3: "SNOW: Deep White=Blocked · Dark=Cleared",
				4: "RADAR: Green=Optical+Radar · Grey=Blind",
				5: "DISTRICTS: Sector Borders 0–7",
			}
			overlay_legend_label.text = leg.get(om, "")

	if policy_btn != null:
		var auto_pol: bool = main.sim.get_district_blizzard_policy(0) == 1
		policy_btn.text = tr("UI_POLICY_AUTO") if auto_pol else tr("UI_POLICY_MANUAL")
		_set_btn_active("policy", policy_btn, auto_pol, main.CYAN, 0.22, 16, 4)
		if policy_led != null: policy_led.visible = auto_pol
	if outcome_panel != null:
		var ms_arr: PackedFloat32Array = main.sim.get_match_status()
		if ms_arr.size() >= 5:
			var outcome := int(ms_arr[0])
			outcome_panel.visible = outcome != 0 and not title_open
			if outcome == 1:
				outcome_title.text = tr("UI_VICTORY_TITLE"); outcome_continue_btn.visible = true
			elif outcome == 2:
				outcome_title.text = tr("UI_DEFEAT_TITLE"); outcome_continue_btn.visible = false
	# Numeric CitizenThoughtKind routing (zero English substring checks!)
	if voices_btn != null:
		var voices: String = main.sim.get_city_voices_summary()
		var top_code: int = main.sim.get_top_voice_code()
		var is_warn := top_code in [2, 4, 5, 6, 7, 8, 9, 11, 14]
		voices_btn.visible = not voices.is_empty() and is_warn
		voices_btn.text = voices

	# Numeric AlertKind routing + per-badge entity jump targets (zero English substring checks!)
	var alert_txt: String = main.sim.get_alert_summary()
	var a_buf: PackedFloat32Array = main.sim.get_alert_entries_packed()
	if alert_badges.size() >= 3 and alert_wrappers.size() >= 3:
		var show_crank := false
		var show_raid := false
		var show_fuel := false
		_alert_targets = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
		for ai in range(a_buf.size() / 4):
			var ao := ai * 4
			var ak := int(a_buf[ao])
			var tpos := Vector2(a_buf[ao + 2], a_buf[ao + 3])
			if ak in [1, 3, 9, 10, 12, 25, 28]:
				if not show_crank: _alert_targets[0] = tpos
				show_crank = true
			elif ak in [14, 15, 16, 17, 19, 21, 22, 26]:
				if not show_raid: _alert_targets[1] = tpos
				show_raid = true
			elif ak in [6, 7, 11, 18, 20]:
				if not show_fuel: _alert_targets[2] = tpos
				show_fuel = true
		alert_wrappers[0].visible = show_crank; alert_badges[0].tooltip_text = alert_txt
		alert_wrappers[1].visible = show_raid; alert_badges[1].tooltip_text = alert_txt
		alert_wrappers[2].visible = show_fuel; alert_badges[2].tooltip_text = alert_txt

	var sel_raw: int = main.input_ctrl.selected_entity_raw
	var inspecting: bool = sel_raw != 0
	var has_squad: bool = main.sim.get_selected_combat_count() > 0
	var ekind: int = main.sim.get_entity_kind(sel_raw) if inspecting else 0
	var insp_txt: String = main.sim.get_selected_inspector_text(sel_raw) if inspecting else ""
	var is_citizen: bool = inspecting and ekind == 1
	var is_vehicle: bool = inspecting and ekind == 2
	var is_ruin: bool = inspecting and ekind == 3
	var is_dual: bool = inspecting and ekind == 4
	var is_valve: bool = inspecting and ekind == 5
	var is_station: bool = inspecting and ekind == 6 and insp_txt.contains(tr("SIM_BLD_TRAIN_STATION"))
	var unit_mode: bool = has_squad or is_vehicle
	var dock_inspect: bool = has_squad or (inspecting and not is_citizen)
	var active_b_kind := int(main.input_ctrl.get_active_build_item()["kind"]) if main.input_ctrl.build_mode else -1
	var unlocked_map := {}
	for bcat in main.BUILD_CATEGORIES:
		for bitem in bcat["items"]:
			var bk: int = bitem["kind"]
			unlocked_map[bk] = true if bk >= 100 else main.sim.is_building_unlocked(bk)
	if build_dock != null:
		build_dock.update_runtime_state(eco[0] if eco.size() > 0 else 0.0, active_b_kind, dock_inspect, unlocked_map, "UNIT COMMAND" if unit_mode else "")

	citizen_panel.visible = is_citizen
	if is_citizen:
		_update_citizen_bars(sel_raw)
		citizen_text.text = insp_txt
		if follow_btn != null:
			follow_btn.text = tr("UI_FOLLOWING") if main.input_ctrl.follow_entity_raw == sel_raw else tr("UI_FOLLOW_CAM")
	elif dock_inspect:
		if unit_mode:
			var sq_txt: String = main.sim.get_selected_units_summary() if has_squad else ""
			inspector_label.text = sq_txt if not sq_txt.is_empty() else insp_txt
		else:
			inspector_label.text = insp_txt
		for vi in range(valve_btns.size()):
			valve_btns[vi].visible = false if unit_mode else (is_valve if vi < 3 else (not is_ruin and not is_dual and not is_station))
		for rb in ruin_btns: rb.visible = is_ruin and not unit_mode
		if retool_btn != null: retool_btn.visible = is_dual and not unit_mode
		for qb in dual_queue_btns: qb.visible = is_dual and not unit_mode
		if train_queue_btn != null: train_queue_btn.visible = is_station and not unit_mode
		for uci in range(unit_cmd_btns.size()):
			var ub: Button = unit_cmd_btns[uci]
			ub.visible = (has_squad if uci != 3 else (is_vehicle or has_squad))
		if dist_assign_btn != null: dist_assign_btn.visible = (ekind in [4, 5, 6]) and not unit_mode

	var ob: PackedFloat32Array = main.sim.get_onboarding_status()
	if onboarding_panel != null:
		var show_ob: bool = ob.size() >= 7 and int(ob[1]) == 1 and int(ob[0]) < 4 and not onboarding_dismissed and not is_citizen and not title_open and not system_open
		onboarding_panel.visible = show_ob
		if show_ob and onboarding_steps_lbl != null:
			var st := int(ob[0])
			onboarding_steps_lbl.text = "%s 1. Oil Well (West seep) + Refinery\n%s 2. Boiler + Housing (45 Citizens)\n%s 3. Greenhouse + Canteen (Hot Meals)\n%s 4. Radar Tower (48h Forecast & FoW)" % [
				"✓" if st > 0 else "○",
				"✓" if st > 1 else "○",
				"✓" if st > 2 else "○",
				"✓" if st > 3 else "○",
			]
	if ultimatum_panel != null:
		var show_ult: bool = ob.size() >= 6 and ob[3] >= 0.5 and not title_open
		ultimatum_panel.visible = show_ult
		if show_ult and ultimatum_text != null:
			var fnames := {1: "Nomad Warband", 2: "Trench Command", 3: "Rail Consortium"}
			var fn: String = fnames.get(int(ob[4]), "Frontier Faction")
			ultimatum_text.text = "RADIO ULTIMATUM — %s (%.0fs left)" % [fn, ob[5]]
	if district_panel != null:
		var show_dist: bool = (district_open or int(main.input_ctrl.overlay_mode) == 5) and not title_open and not system_open
		district_panel.visible = show_dist
		if show_dist and district_text != null:
			district_text.text = main.sim.get_district_summary(active_district)

	if milestones_panel != null:
		milestones_panel.visible = milestones_open
		if milestones_open:
			var ms_txt: String = main.sim.get_milestones_summary()
			var ms_hdr := tr("SIM_MS_TITLE") + "\n"
			if ms_txt.begins_with(ms_hdr): ms_txt = ms_txt.substr(ms_hdr.length())
			milestones_text.text = ms_txt
	_set_btn_active("milestones", milestones_btn, milestones_open, main.AMBER, 0.24, 10, 4)

	if diplo_panel != null:
		diplo_panel.visible = diplo_open
		if diplo_open: diplo_text.text = main.sim.get_diplomacy_summary()
	_set_btn_active("diplo", diplo_btn, diplo_open, main.CYAN, 0.22, 10, 4)

	if system_panel != null:
		system_panel.visible = system_open
		if system_overlay != null: system_overlay.visible = system_open
		if system_open and achievements_label != null:
			achievements_label.text = _format_achievements_display(main.sim.get_achievements_unlocked())
		if system_open:
			for si in range(_slot_meta_labels.size()):
				_slot_meta_labels[si].text = main.session_ctrl.get_slot_meta_label(si + 1)
	_set_btn_active("menu", menu_btn, system_open, main.AMBER, 0.24, 10, 4)
	_set_btn_active("preset_high", preset_high_btn, main.atmosphere.current_graphics_preset == "High", main.CYAN, 0.22)
	_set_btn_active("preset_deck", preset_deck_btn, main.atmosphere.current_graphics_preset == "Steam Deck", main.AMBER, 0.22)


func apply_locale(locale_code: String) -> void:
	TranslationServer.set_locale(locale_code)
	main.session_ctrl.sync_sim_localization()
	if f_btns.has(1): f_btns[1].tooltip_text = tr("UI_OVERLAY_HEAT")
	if f_btns.has(2): f_btns[2].tooltip_text = tr("UI_OVERLAY_DIESEL")
	if f_btns.has(3): f_btns[3].tooltip_text = tr("UI_OVERLAY_SNOW")
	if f_btns.has(4): f_btns[4].tooltip_text = tr("UI_OVERLAY_RADAR")
	if f_btns.has(5): f_btns[5].tooltip_text = tr("UI_OVERLAY_DIST")
	if diplo_btn != null: diplo_btn.text = tr("UI_DIPLO_BTN")
	if milestones_btn != null: milestones_btn.text = tr("UI_MILESTONES_BTN")
	if menu_btn != null: menu_btn.text = tr("UI_MENU_BTN")
	if _alert_tag_labels.size() >= 3:
		_alert_tag_labels[0].text = tr("UI_ALERT_TAG_CRANK")
		_alert_tag_labels[1].text = tr("UI_ALERT_TAG_RAID")
		_alert_tag_labels[2].text = tr("UI_ALERT_TAG_FUEL")
	for lk in _locale_labels.keys():
		var lbl: Label = _locale_labels[lk]
		if lbl != null: lbl.text = tr(lk)
	for bk in _locale_btns.keys():
		var btn_l: Button = _locale_btns[bk]
		if btn_l != null: btn_l.text = tr(bk)
	for si in range(_slot_save_btns.size()):
		_slot_save_btns[si].text = "%s %d" % [tr("UI_SYS_SAVE_SLOT"), si + 1]
	for si in range(_slot_load_btns.size()):
		_slot_load_btns[si].text = "%s %d" % [tr("UI_SYS_LOAD_SLOT"), si + 1]
	if locale_btn != null:
		for li in range(locale_btn.item_count):
			if String(locale_btn.get_item_metadata(li)) == locale_code:
				locale_btn.select(li)
				break
	if build_dock != null: build_dock.populate_items(main.input_ctrl.build_cat_index)
	refresh_hud()
