extends Node

## Manages all 2D HUD panels, responsive multi-resolution / UI-scale layout,
## cached StyleBox instances, HudAtlas icons, keyboard/gamepad FOCUS_ALL navigation,
## Citizen Dossier vital bars, numeric AlertKind routing, ScrollContainer modals,
## confirm/outcome scrims, colorblind propagation, audio cues, and full 4-locale refresh.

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
var confirm_panel: PanelContainer = null
var confirm_label: Label = null
var confirm_allow_cancel: bool = true
var _confirm_yes_btn: Button = null
var _confirm_no_btn: Button = null
var _confirm_callback: Callable = Callable()
var _pre_confirm_focus: Control = null
var _pre_sys_focus: Control = null
var _sys_resume_btn: Button = null
var _alert_bucket1_key: String = "UI_ALERT_TAG_RAID"
var _title_fw_btn: Button = null
var _outcome_restart_btn: Button = null
var _prev_outcome_visible: bool = false
var _diplo_btns: Array[Button] = []
var outcome_overlay: ColorRect = null
var outcome_panel: PanelContainer = null
var outcome_title: Label = null
var outcome_continue_btn: Button = null
var ui_scale: float = 1.0
var colorblind_mode: bool = false
var overlay_legend_panel: PanelContainer = null
var overlay_legend_label: Label = null
var _catalog_costs_synced: bool = false
var _alert_targets: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
var _alert_has_target: Array[bool] = [false, false, false]
var _alert_tag_panels: Array[PanelContainer] = []
var _alert_tag_labels: Array[Label] = []
var _locale_labels: Dictionary = {}
var _locale_btns: Dictionary = {}
var _slot_meta_labels: Array[Label] = []
var _slot_save_btns: Array[Button] = []
var _slot_load_btns: Array[Button] = []
var _autosave_load_btn: Button = null
var _cb_btn: Button = null
var _display_mode_btn: Button = null
var _vsync_btn: Button = null
var _ui_scale_slider: HSlider = null
var _ui_scale_val: Label = null
var _audio_sliders: Array[HSlider] = []
var _audio_val_labels: Array[Label] = []
var _last_vp_size: Vector2 = Vector2.ZERO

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
var tr_panel: PanelContainer = null
var alert_col: VBoxContainer = null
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
var bunker_btns: Array[Button] = []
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
var modal_status_lbl: Label = null
var _modal_status_timer: float = 0.0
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
var _sb_metal_d: StyleBoxFlat = null
var _sb_focus: StyleBoxFlat = null
var _accent_sb_cache: Dictionary = {}
var _btn_state_cache: Dictionary = {}


func _sfx_click() -> void:
	if main != null and main.atmosphere != null and main.atmosphere.audio != null:
		main.atmosphere.audio.trigger_cue(10)


func _sfx_confirm() -> void:
	if main != null and main.atmosphere != null and main.atmosphere.audio != null:
		main.atmosphere.audio.trigger_ui_confirm()


func _sfx_error() -> void:
	if main != null and main.atmosphere != null and main.atmosphere.audio != null:
		main.atmosphere.audio.trigger_ui_error()


func setup(p_main: Node3D) -> void:
	main = p_main
	_cache_metal_styleboxes()
	_build_hud()
	var vp := main.get_viewport()
	if vp != null and not vp.size_changed.is_connected(relayout_hud):
		vp.size_changed.connect(relayout_hud)
	relayout_hud()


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
	_sb_metal_d = StyleBoxFlat.new()
	_sb_metal_d.bg_color = Color(0.06, 0.075, 0.095, 0.72)
	_sb_metal_d.border_color = Color(0.22, 0.26, 0.32, 0.75)
	_sb_metal_d.set_border_width_all(1)
	_sb_metal_d.set_corner_radius_all(2)
	_sb_metal_d.content_margin_left = 10; _sb_metal_d.content_margin_right = 10
	_sb_metal_d.content_margin_top = 5; _sb_metal_d.content_margin_bottom = 5
	_sb_focus = StyleBoxFlat.new()
	_sb_focus.bg_color = Color(0.0, 0.0, 0.0, 0.0)
	_sb_focus.border_color = Color(0.98, 0.72, 0.24, 0.96)
	_sb_focus.set_border_width_all(2)
	_sb_focus.set_corner_radius_all(3)


func _apply_metal_btn(btn: Button) -> void:
	btn.add_theme_stylebox_override("normal", _sb_metal_n)
	btn.add_theme_stylebox_override("hover", _sb_metal_h)
	btn.add_theme_stylebox_override("pressed", _sb_metal_p)
	btn.add_theme_stylebox_override("disabled", _sb_metal_d)
	btn.add_theme_stylebox_override("focus", _sb_focus)
	btn.add_theme_color_override("font_color", main.SNOW_TEXT)
	btn.add_theme_color_override("font_disabled_color", Color(0.46, 0.52, 0.58, 0.85))
	btn.focus_mode = Control.FOCUS_ALL


func _apply_accent_btn(btn: Button, accent: Color, bg_mult: float = 0.24, pad_x: int = 10, pad_y: int = 5) -> void:
	var key := "%s_%.2f_%d_%d" % [accent.to_html(), bg_mult, pad_x, pad_y]
	var quad: Array
	if _accent_sb_cache.has(key):
		quad = _accent_sb_cache[key]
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
		var d := n.duplicate() as StyleBoxFlat
		d.bg_color = Color(0.06, 0.075, 0.095, 0.72)
		d.border_color = Color(0.22, 0.26, 0.32, 0.75)
		d.border_width_top = 1
		quad = [n, h, p, d]
		_accent_sb_cache[key] = quad
	btn.add_theme_stylebox_override("normal", quad[0])
	btn.add_theme_stylebox_override("hover", quad[1])
	btn.add_theme_stylebox_override("pressed", quad[2])
	btn.add_theme_stylebox_override("disabled", quad[3])
	btn.add_theme_stylebox_override("focus", _sb_focus)
	btn.add_theme_color_override("font_color", accent.lightened(0.45))
	btn.add_theme_color_override("font_disabled_color", Color(0.46, 0.52, 0.58, 0.85))
	btn.focus_mode = Control.FOCUS_ALL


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
	t.set_font_size("font_size", "Button", 12)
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
	t.set_stylebox("focus", "HSlider", _sb_focus)
	var ob_n := _make_metal_stylebox("res://assets/ui/btn_metal_normal.png", 8, 10, 4)
	ob_n.content_margin_left = 14
	ob_n.content_margin_right = 24
	var ob_h := _make_metal_stylebox("res://assets/ui/btn_metal_hover.png", 8, 10, 4)
	ob_h.content_margin_left = 14
	ob_h.content_margin_right = 24
	var ob_p := _make_metal_stylebox("res://assets/ui/btn_metal_active.png", 8, 10, 4)
	ob_p.content_margin_left = 14
	ob_p.content_margin_right = 24
	t.set_stylebox("normal", "OptionButton", ob_n)
	t.set_stylebox("hover", "OptionButton", ob_h)
	t.set_stylebox("pressed", "OptionButton", ob_p)
	t.set_stylebox("focus", "OptionButton", _sb_focus)
	t.set_stylebox("focus", "Button", _sb_focus)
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
	var vs_bg := StyleBoxFlat.new()
	vs_bg.bg_color = Color(0.05, 0.065, 0.085, 0.92); vs_bg.border_color = Color(0.22, 0.27, 0.34, 0.85)
	vs_bg.set_border_width_all(1); vs_bg.set_corner_radius_all(2)
	vs_bg.content_margin_left = 4; vs_bg.content_margin_right = 4
	var vs_gr := StyleBoxFlat.new()
	vs_gr.bg_color = Color(0.38, 0.44, 0.52, 0.92); vs_gr.set_corner_radius_all(2)
	var vs_gh := StyleBoxFlat.new()
	vs_gh.bg_color = Color(0.76, 0.59, 0.29, 0.95); vs_gh.set_corner_radius_all(2)
	var vs_gp := StyleBoxFlat.new()
	vs_gp.bg_color = main.AMBER; vs_gp.set_corner_radius_all(2)
	t.set_stylebox("scroll", "VScrollBar", vs_bg)
	t.set_stylebox("grabber", "VScrollBar", vs_gr)
	t.set_stylebox("grabber_highlight", "VScrollBar", vs_gh)
	t.set_stylebox("grabber_pressed", "VScrollBar", vs_gp)
	if font_bold != null: t.set_font("font", "Button", font_bold)
	return t


func toggle_milestones() -> void:
	milestones_open = not milestones_open
	if milestones_open and gameplay_root != null and gameplay_root.get_viewport_rect().size.y <= 680.0:
		diplo_open = false
	relayout_hud()
	refresh_hud()


func toggle_diplo() -> void:
	diplo_open = not diplo_open
	if diplo_open and gameplay_root != null and gameplay_root.get_viewport_rect().size.y <= 680.0:
		milestones_open = false
	relayout_hud()
	refresh_hud()


func _make_modal_header(title_key: String, title_col: Color, on_close: Callable, font_bold: Font) -> VBoxContainer:
	var wrap := VBoxContainer.new(); wrap.add_theme_constant_override("separation", 4)
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 8); wrap.add_child(row)
	var lbl := Label.new(); lbl.text = tr(title_key); lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if font_bold != null: lbl.add_theme_font_override("font", font_bold)
	lbl.add_theme_font_size_override("font_size", 15); lbl.add_theme_color_override("font_color", title_col)
	row.add_child(lbl)
	_locale_labels[title_key] = lbl
	var xbtn := Button.new(); xbtn.text = "×"; xbtn.custom_minimum_size = Vector2(32, 32)
	_apply_metal_btn(xbtn); xbtn.pressed.connect(func(): _sfx_click(); on_close.call()); row.add_child(xbtn)
	var rule := ColorRect.new(); rule.color = Color(0.76, 0.59, 0.29, 0.65); rule.custom_minimum_size = Vector2(0, 1); wrap.add_child(rule)
	return wrap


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
	var font_semi: Font = UiFonts.semi()
	var font_bold: Font = UiFonts.bold()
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

	var metal_panel_sb := _make_metal_stylebox("res://assets/ui/panel_metal_9slice.png", 26, 26, 20)
	var metal_amber_sb := _make_metal_stylebox("res://assets/ui/panel_metal_amber.png", 26, 26, 20)

	var res_script := load("res://scripts/ui/hud_resource_console.gd") as Script
	if res_script != null:
		res_console = res_script.new(); res_console.position = Vector2(8, 4)
		gameplay_root.add_child(res_console)

	voices_btn = Button.new()
	voices_btn.position = Vector2(10, 108); voices_btn.size = Vector2(320, 32)
	voices_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT; voices_btn.clip_text = true
	voices_btn.focus_mode = Control.FOCUS_ALL
	voices_btn.add_theme_font_size_override("font_size", 12)
	var v_sb := StyleBoxFlat.new()
	v_sb.bg_color = Color(0.06, 0.075, 0.095, 0.94); v_sb.border_color = Color(0.82, 0.50, 0.20, 0.92)
	v_sb.set_border_width_all(1); v_sb.border_width_left = 3; v_sb.set_corner_radius_all(2)
	v_sb.content_margin_left = 20; v_sb.content_margin_right = 10; v_sb.content_margin_top = 3; v_sb.content_margin_bottom = 3
	voices_btn.add_theme_stylebox_override("normal", v_sb)
	voices_btn.add_theme_stylebox_override("hover", v_sb)
	voices_btn.add_theme_stylebox_override("pressed", v_sb)
	voices_btn.add_theme_stylebox_override("focus", _sb_focus)
	voices_btn.add_theme_color_override("font_color", Color(0.98, 0.88, 0.68))
	voices_btn.visible = false
	voices_led = ColorRect.new(); voices_led.color = main.AMBER
	voices_led.position = Vector2(8, 13); voices_led.size = Vector2(6, 6); voices_led.mouse_filter = Control.MOUSE_FILTER_IGNORE
	voices_btn.add_child(voices_led)
	voices_btn.pressed.connect(func():
		_sfx_click()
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
		gauge_cluster.play_pressed.connect(func(): main.input_ctrl.set_speed(main.input_ctrl.last_active_speed))
		gauge_cluster.pause_toggled.connect(main.input_ctrl.toggle_pause)
		gauge_cluster.speed_selected.connect(func(spd: int): main.input_ctrl.set_speed(spd))
		gauge_cluster.ui_clicked.connect(_sfx_click)
		gameplay_root.add_child(gauge_cluster)

	tr_panel = PanelContainer.new()
	tr_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	tr_panel.add_theme_stylebox_override("panel", _make_metal_stylebox("res://assets/ui/panel_metal_9slice.png", 16, 10, 6))
	gameplay_root.add_child(tr_panel)
	var tr_row := HBoxContainer.new(); tr_row.add_theme_constant_override("separation", 4); tr_row.alignment = BoxContainer.ALIGNMENT_CENTER
	tr_panel.add_child(tr_row)

	policy_btn = Button.new(); policy_btn.add_theme_font_size_override("font_size", 12); policy_btn.custom_minimum_size = Vector2(104, 32)
	policy_btn.text = tr("UI_POLICY_MANUAL"); _apply_metal_btn(policy_btn)
	policy_led = ColorRect.new(); policy_led.color = main.CYAN; policy_led.position = Vector2(7, 13); policy_led.size = Vector2(5, 5); policy_led.mouse_filter = Control.MOUSE_FILTER_IGNORE
	policy_btn.add_child(policy_led)
	policy_btn.pressed.connect(func(): _sfx_click(); main.sim.toggle_district_blizzard_policy(0); main.world_renderer.overlay_dirty = true)
	tr_row.add_child(policy_btn)

	diplo_btn = Button.new(); diplo_btn.add_theme_font_size_override("font_size", 12); diplo_btn.custom_minimum_size = Vector2(78, 32)
	diplo_btn.text = tr("UI_DIPLO_BTN"); _apply_metal_btn(diplo_btn); diplo_btn.pressed.connect(func():
		_sfx_click()
		toggle_diplo()
	); tr_row.add_child(diplo_btn)
	milestones_btn = Button.new(); milestones_btn.add_theme_font_size_override("font_size", 12); milestones_btn.custom_minimum_size = Vector2(78, 32)
	milestones_btn.text = tr("UI_MILESTONES_BTN"); _apply_metal_btn(milestones_btn); milestones_btn.pressed.connect(func():
		_sfx_click()
		toggle_milestones()
	); tr_row.add_child(milestones_btn)
	menu_btn = Button.new(); menu_btn.add_theme_font_size_override("font_size", 12); menu_btn.custom_minimum_size = Vector2(58, 32)
	menu_btn.text = tr("UI_MENU_BTN"); _apply_metal_btn(menu_btn); menu_btn.pressed.connect(func(): _sfx_click(); main.session_ctrl.toggle_system_menu()); tr_row.add_child(menu_btn)

	# Citizen Dossier
	citizen_panel = PanelContainer.new(); citizen_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	citizen_panel.visible = false; gameplay_root.add_child(citizen_panel)
	var cit_vbox := VBoxContainer.new(); cit_vbox.add_theme_constant_override("separation", 6); citizen_panel.add_child(cit_vbox)
	cit_vbox.add_child(_make_modal_header("UI_CIT_DOSSIER", main.AMBER, main.input_ctrl.clear_selection, font_bold))
	var bars_grid := GridContainer.new(); bars_grid.columns = 2; bars_grid.add_theme_constant_override("h_separation", 10); bars_grid.add_theme_constant_override("v_separation", 4); cit_vbox.add_child(bars_grid)
	cit_bars.clear()
	for bspec in [["temp", "UI_CIT_TEMP", main.CYAN], ["health", "UI_CIT_HEALTH", Color(0.36, 0.88, 0.62)], ["hunger", "UI_CIT_SATIETY", main.AMBER], ["morale", "UI_CIT_MORALE", Color(0.95, 0.78, 0.34)]]:
		var bv := VBoxContainer.new(); bv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; bv.add_theme_constant_override("separation", 2)
		var bh := HBoxContainer.new()
		var bl := Label.new(); bl.text = tr(bspec[1]); bl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; bl.add_theme_font_size_override("font_size", 11); bl.add_theme_color_override("font_color", Color(0.72, 0.80, 0.88)); bh.add_child(bl)
		_locale_labels[bspec[1]] = bl
		var bval := Label.new(); bval.text = "--"; bval.add_theme_font_size_override("font_size", 11); bval.add_theme_color_override("font_color", main.SNOW_TEXT); bh.add_child(bval)
		bv.add_child(bh)
		var pb := ProgressBar.new(); pb.min_value = 0.0; pb.max_value = 100.0; pb.value = 75.0; pb.show_percentage = false; pb.custom_minimum_size = Vector2(0, 7)
		var pbg := StyleBoxFlat.new(); pbg.bg_color = Color(0.04, 0.05, 0.07, 1.0); pbg.border_color = Color(0.24, 0.29, 0.35, 0.9); pbg.set_border_width_all(1)
		var pfg := StyleBoxFlat.new(); pfg.bg_color = bspec[2]
		pb.add_theme_stylebox_override("background", pbg); pb.add_theme_stylebox_override("fill", pfg)
		bv.add_child(pb); bars_grid.add_child(bv); cit_bars[bspec[0]] = [pb, bval]
	var cit_scroll := ScrollContainer.new(); cit_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; cit_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cit_vbox.add_child(cit_scroll)
	citizen_text = Label.new(); citizen_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; citizen_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL; citizen_text.add_theme_font_size_override("font_size", 12); citizen_text.add_theme_color_override("font_color", main.SNOW_TEXT); cit_scroll.add_child(citizen_text)
	var cit_btns := HBoxContainer.new(); cit_btns.add_theme_constant_override("separation", 6); cit_vbox.add_child(cit_btns)
	follow_btn = Button.new(); follow_btn.text = tr("UI_FOLLOW_CAM"); follow_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL; _apply_accent_btn(follow_btn, main.CYAN, 0.20)
	follow_btn.pressed.connect(func(): _sfx_click(); main.input_ctrl.follow_entity_raw = 0 if main.input_ctrl.follow_entity_raw == main.input_ctrl.selected_entity_raw else main.input_ctrl.selected_entity_raw)
	cit_btns.add_child(follow_btn)
	var close_cit_btn := Button.new(); close_cit_btn.text = tr("UI_CLOSE"); _apply_metal_btn(close_cit_btn); close_cit_btn.pressed.connect(func(): _sfx_click(); main.input_ctrl.clear_selection()); cit_btns.add_child(close_cit_btn)
	_locale_btns["UI_CLOSE"] = close_cit_btn

	# Alert badges via shared HudAtlas
	alert_col = VBoxContainer.new()
	alert_col.add_theme_constant_override("separation", 10); gameplay_root.add_child(alert_col)
	alert_badges.clear(); alert_wrappers.clear(); _alert_tag_labels.clear(); _alert_tag_panels.clear()
	var badge_idx := 0
	for aspec in [
		["alert_badge_red.png", "ico_alert_coldcrank.png", "UI_ALERT_TAG_CRANK", main.RED],
		["alert_badge_red.png", "ico_alert_raid.png", "UI_ALERT_TAG_RAID", main.RED],
		["alert_badge_amber.png", "ico_alert_fuel.png", "UI_ALERT_TAG_FUEL", main.AMBER],
	]:
		var aw := VBoxContainer.new(); aw.add_theme_constant_override("separation", 2); aw.alignment = BoxContainer.ALIGNMENT_CENTER; aw.visible = false
		var ab := Button.new(); ab.custom_minimum_size = Vector2(60, 60); ab.focus_mode = Control.FOCUS_ALL
		var bg_sb := StyleBoxTexture.new(); bg_sb.texture = HudAtlas.get_icon(aspec[0])
		ab.add_theme_stylebox_override("normal", bg_sb); ab.add_theme_stylebox_override("hover", bg_sb); ab.add_theme_stylebox_override("pressed", bg_sb); ab.add_theme_stylebox_override("focus", _sb_focus)
		ab.icon = HudAtlas.get_icon(aspec[1]); ab.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER; ab.expand_icon = true
		var cap_bi: int = badge_idx
		ab.pressed.connect(func():
			_sfx_click()
			if _alert_has_target[cap_bi]:
				var tpos: Vector2 = _alert_targets[cap_bi]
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
		var tag_l := Label.new(); tag_l.text = tr(aspec[2]); tag_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		if font_bold != null: tag_l.add_theme_font_override("font", font_bold)
		tag_l.add_theme_font_size_override("font_size", 11); tag_l.add_theme_color_override("font_color", (aspec[3] as Color).lightened(0.35))
		tag_p.add_child(tag_l); aw.add_child(tag_p); alert_col.add_child(aw)
		alert_badges.append(ab); alert_wrappers.append(aw); _alert_tag_labels.append(tag_l); _alert_tag_panels.append(tag_p)

	milestones_panel = PanelContainer.new(); milestones_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	milestones_panel.visible = false; gameplay_root.add_child(milestones_panel)
	var ms_vbox := VBoxContainer.new(); ms_vbox.add_theme_constant_override("separation", 6); milestones_panel.add_child(ms_vbox)
	ms_vbox.add_child(_make_modal_header("SIM_MS_TITLE", main.AMBER, func(): milestones_open = false, font_bold))
	var ms_scroll := ScrollContainer.new(); ms_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; ms_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO; ms_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL; ms_vbox.add_child(ms_scroll)
	milestones_text = Label.new(); milestones_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; milestones_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL; milestones_text.add_theme_font_size_override("font_size", 12); milestones_text.add_theme_color_override("font_color", main.SNOW_TEXT); ms_scroll.add_child(milestones_text)

	diplo_panel = PanelContainer.new(); diplo_panel.add_theme_stylebox_override("panel", metal_panel_sb)
	diplo_panel.visible = false; gameplay_root.add_child(diplo_panel)
	var dip_vbox := VBoxContainer.new(); dip_vbox.add_theme_constant_override("separation", 6); diplo_panel.add_child(dip_vbox)
	dip_vbox.add_child(_make_modal_header("UI_DIPLO_TITLE", main.CYAN, func(): diplo_open = false, font_bold))
	var dip_scroll := ScrollContainer.new(); dip_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; dip_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO; dip_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL; dip_vbox.add_child(dip_scroll)
	var dip_inner := VBoxContainer.new(); dip_inner.size_flags_horizontal = Control.SIZE_EXPAND_FILL; dip_inner.add_theme_constant_override("separation", 5); dip_scroll.add_child(dip_inner)
	diplo_text = Label.new(); diplo_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; diplo_text.add_theme_font_size_override("font_size", 12); diplo_text.add_theme_color_override("font_color", main.SNOW_TEXT); dip_inner.add_child(diplo_text)
	_diplo_btns.clear()
	for ds in [["UI_DIP_NOMAD_TRIBUTE", 1, 1, main.AMBER, "UI_TIP_DIP_1"], ["UI_DIP_TRENCH_TRUCE", 2, 2, main.CYAN, "UI_TIP_DIP_2"], ["UI_DIP_RAIL_TRADE", 3, 3, Color(0.36, 0.88, 0.62), "UI_TIP_DIP_3"]]:
		var db := Button.new(); db.text = tr(ds[0]); db.tooltip_text = tr(ds[4]); db.add_theme_font_size_override("font_size", 12); _apply_accent_btn(db, ds[3], 0.18, 10, 5)
		_locale_btns[ds[0]] = db
		_diplo_btns.append(db)
		var fid: int = ds[1]; var akind: int = ds[2]
		db.pressed.connect(func():
			if main.sim.issue_diplomacy_action(fid, akind):
				_sfx_confirm(); show_toast(tr("UI_TOAST_CONVOY_OK"))
			else:
				_sfx_error(); show_toast(tr("UI_TOAST_INSUFFICIENT"))
		)
		dip_inner.add_child(db)

	var radar_script := load("res://scripts/ui/crt_radar_minimap.gd") as Script
	if radar_script != null:
		crt_radar = radar_script.new()
		crt_radar.pan_requested.connect(func(wpos: Vector2): main._camera_rig.position = Vector3(wpos.x, 0.0, wpos.y))
		crt_radar.overlay_requested.connect(func(mode: int): main.input_ctrl.toggle_overlay(mode))
		crt_radar.ui_clicked.connect(_sfx_click)
		gameplay_root.add_child(crt_radar)
		f_btns = crt_radar.get_overlay_buttons()

	_build_system_modal(hud_theme, metal_amber_sb, font_bold)
	_build_title_and_outcome(hud_theme, metal_amber_sb, font_bold)
	_build_wave3_panels(metal_panel_sb, metal_amber_sb, font_bold)
	_build_dock(font_bold)


func _build_wave3_panels(metal_panel_sb: StyleBox, metal_amber_sb: StyleBox, font_bold: Font) -> void:
	onboarding_panel = PanelContainer.new(); onboarding_panel.add_theme_stylebox_override("panel", metal_panel_sb)
	onboarding_panel.clip_contents = true
	onboarding_panel.visible = false; gameplay_root.add_child(onboarding_panel)
	var ob_vbox := VBoxContainer.new(); ob_vbox.add_theme_constant_override("separation", 4); onboarding_panel.add_child(ob_vbox)
	ob_vbox.add_child(_make_modal_header("UI_CHECKLIST_TITLE", main.CYAN, func(): onboarding_dismissed = true, font_bold))
	var ob_scroll := ScrollContainer.new(); ob_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; ob_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO; ob_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL; ob_vbox.add_child(ob_scroll)
	onboarding_steps_lbl = Label.new(); onboarding_steps_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; onboarding_steps_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	onboarding_steps_lbl.add_theme_font_size_override("font_size", 12); onboarding_steps_lbl.add_theme_color_override("font_color", main.SNOW_TEXT)
	ob_scroll.add_child(onboarding_steps_lbl)

	ultimatum_panel = PanelContainer.new(); ultimatum_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	ultimatum_panel.visible = false; gameplay_root.add_child(ultimatum_panel)
	var uv := VBoxContainer.new(); uv.add_theme_constant_override("separation", 6); ultimatum_panel.add_child(uv)
	ultimatum_text = Label.new(); ultimatum_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if font_bold != null: ultimatum_text.add_theme_font_override("font", font_bold)
	ultimatum_text.add_theme_font_size_override("font_size", 13); ultimatum_text.add_theme_color_override("font_color", main.AMBER)
	uv.add_child(ultimatum_text)
	var urow := HBoxContainer.new(); urow.alignment = BoxContainer.ALIGNMENT_CENTER; urow.add_theme_constant_override("separation", 10); uv.add_child(urow)
	var upay := Button.new(); upay.text = tr("UI_ULT_PAY"); upay.add_theme_font_size_override("font_size", 12); _apply_accent_btn(upay, main.AMBER, 0.24, 10, 4)
	_locale_btns["UI_ULT_PAY"] = upay
	upay.pressed.connect(func():
		if main.sim.respond_radio_ultimatum(true):
			_sfx_confirm(); show_toast(tr("UI_TOAST_TRIBUTE_OK"))
		else:
			_sfx_error(); show_toast(tr("UI_TOAST_INSUFFICIENT"))
	)
	urow.add_child(upay)
	var uref := Button.new(); uref.text = tr("UI_ULT_REFUSE"); uref.add_theme_font_size_override("font_size", 12); _apply_accent_btn(uref, main.RED, 0.24, 10, 4)
	_locale_btns["UI_ULT_REFUSE"] = uref
	uref.pressed.connect(func():
		main.sim.respond_radio_ultimatum(false)
		_sfx_click(); show_toast(tr("UI_TOAST_ULT_REFUSED"))
	)
	urow.add_child(uref)

	district_panel = PanelContainer.new(); district_panel.add_theme_stylebox_override("panel", metal_panel_sb)
	district_panel.clip_contents = true
	district_panel.visible = false; gameplay_root.add_child(district_panel)
	var dv := VBoxContainer.new(); dv.add_theme_constant_override("separation", 5); district_panel.add_child(dv)
	dv.add_child(_make_modal_header("UI_DISTRICT_TITLE", main.CYAN, func(): district_open = false, font_bold))
	var dnav := HBoxContainer.new(); dnav.add_theme_constant_override("separation", 6); dv.add_child(dnav)
	var dprev := Button.new(); dprev.text = "<"; dprev.custom_minimum_size = Vector2(32, 32); _apply_metal_btn(dprev)
	dprev.pressed.connect(func(): _sfx_click(); active_district = (active_district + 7) % 8; refresh_hud()); dnav.add_child(dprev)
	var d_scroll := ScrollContainer.new(); d_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; d_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL; d_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL; dnav.add_child(d_scroll)
	district_text = Label.new(); district_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL; district_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	district_text.add_theme_font_size_override("font_size", 12); district_text.add_theme_color_override("font_color", main.SNOW_TEXT); d_scroll.add_child(district_text)
	var dnext := Button.new(); dnext.text = ">"; dnext.custom_minimum_size = Vector2(32, 32); _apply_metal_btn(dnext)
	dnext.pressed.connect(func(): _sfx_click(); active_district = (active_district + 1) % 8; refresh_hud()); dnav.add_child(dnext)
	var dbtns := HBoxContainer.new(); dbtns.add_theme_constant_override("separation", 4); dbtns.alignment = BoxContainer.ALIGNMENT_CENTER; dv.add_child(dbtns)
	var dprio := Button.new(); dprio.text = tr("UI_BTN_PRIORITY"); dprio.add_theme_font_size_override("font_size", 11); _apply_metal_btn(dprio)
	_locale_btns["UI_BTN_PRIORITY_DIST"] = dprio
	dprio.pressed.connect(func(): _sfx_click(); main.sim.cycle_district_logistics_priority(active_district); refresh_hud()); dbtns.add_child(dprio)
	var dbliz := Button.new(); dbliz.text = tr("UI_DIST_BLIZZARD"); dbliz.add_theme_font_size_override("font_size", 11); _apply_accent_btn(dbliz, main.CYAN, 0.20, 6, 4)
	_locale_btns["UI_DIST_BLIZZARD"] = dbliz
	dbliz.pressed.connect(func(): _sfx_click(); main.sim.toggle_district_blizzard_policy(active_district); main.world_renderer.overlay_dirty = true; refresh_hud()); dbtns.add_child(dbliz)
	var dalrm := Button.new(); dalrm.text = tr("UI_DIST_ALARM"); dalrm.add_theme_font_size_override("font_size", 11); _apply_accent_btn(dalrm, main.AMBER, 0.20, 6, 4)
	_locale_btns["UI_DIST_ALARM"] = dalrm
	dalrm.pressed.connect(func(): _sfx_click(); main.input_ctrl.local_alarm_on = not main.input_ctrl.local_alarm_on; main.sim.toggle_district_alarm(active_district, main.input_ctrl.local_alarm_on); main.world_renderer.overlay_dirty = true); dbtns.add_child(dalrm)
	var devac := Button.new(); devac.text = tr("UI_DIST_EVAC"); devac.add_theme_font_size_override("font_size", 11); _apply_accent_btn(devac, main.RED, 0.20, 6, 4)
	_locale_btns["UI_DIST_EVAC"] = devac
	devac.pressed.connect(func(): _sfx_click(); main.sim.toggle_district_evacuate(active_district); refresh_hud()); dbtns.add_child(devac)

	overlay_legend_panel = PanelContainer.new()
	overlay_legend_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	var leg_sb := StyleBoxFlat.new()
	leg_sb.bg_color = Color(0.05, 0.065, 0.085, 0.94)
	leg_sb.border_color = main.CYAN
	leg_sb.set_border_width_all(1); leg_sb.border_width_left = 3; leg_sb.set_corner_radius_all(2)
	leg_sb.content_margin_left = 10; leg_sb.content_margin_right = 10; leg_sb.content_margin_top = 5; leg_sb.content_margin_bottom = 5
	overlay_legend_panel.add_theme_stylebox_override("panel", leg_sb)
	overlay_legend_panel.visible = false; gameplay_root.add_child(overlay_legend_panel)
	overlay_legend_label = Label.new(); overlay_legend_label.add_theme_font_size_override("font_size", 12); overlay_legend_label.add_theme_color_override("font_color", main.SNOW_TEXT)
	overlay_legend_panel.add_child(overlay_legend_label)


func _restore_focus(ctrl: Control) -> void:
	if ctrl != null and is_instance_valid(ctrl) and ctrl.is_visible_in_tree():
		ctrl.grab_focus()


func restore_pre_system_focus() -> void:
	var prev := _pre_sys_focus
	_pre_sys_focus = null
	_restore_focus(prev)


func capture_pre_system_focus() -> void:
	var vp := main.get_viewport() if main != null else null
	_pre_sys_focus = vp.gui_get_focus_owner() if vp != null else null


func close_confirm_modal(run_callback: bool) -> void:
	var cb := _confirm_callback
	_confirm_callback = Callable()
	if confirm_overlay != null:
		confirm_overlay.visible = false
	var prev := _pre_confirm_focus
	_pre_confirm_focus = null
	if run_callback and cb.is_valid():
		cb.call()
	if confirm_overlay == null or not confirm_overlay.visible:
		_restore_focus(prev)


func request_confirm(message: String, on_yes: Callable, allow_cancel: bool = true) -> void:
	if confirm_overlay == null:
		on_yes.call()
		return
	var vp := main.get_viewport() if main != null else null
	_pre_confirm_focus = vp.gui_get_focus_owner() if vp != null else null
	confirm_allow_cancel = allow_cancel
	confirm_label.text = message
	_confirm_callback = on_yes
	if _confirm_no_btn != null:
		_confirm_no_btn.visible = allow_cancel
	confirm_overlay.visible = true
	if allow_cancel and _confirm_no_btn != null:
		_confirm_no_btn.grab_focus()
	elif _confirm_yes_btn != null:
		_confirm_yes_btn.grab_focus()
	if toast_label != null: toast_label.visible = false


func _build_system_modal(hud_theme: Theme, sys_style: StyleBox, font_bold: Font) -> void:
	system_overlay = ColorRect.new(); system_overlay.name = "SystemModalScrim"
	system_overlay.color = Color(0.01, 0.02, 0.03, 0.76)
	system_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	system_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	system_overlay.visible = false; hud_layer.add_child(system_overlay)

	system_panel = PanelContainer.new(); system_panel.theme = hud_theme; system_panel.add_theme_stylebox_override("panel", sys_style)
	system_panel.visible = false; system_overlay.add_child(system_panel)
	var sys_scroll := ScrollContainer.new()
	sys_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sys_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sys_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	system_panel.add_child(sys_scroll)
	var sys_vbox := VBoxContainer.new(); sys_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL; sys_vbox.add_theme_constant_override("separation", 6); sys_scroll.add_child(sys_vbox)

	var sys_hdr := HBoxContainer.new(); sys_hdr.add_theme_constant_override("separation", 6); sys_vbox.add_child(sys_hdr)
	var sys_title := Label.new(); sys_title.text = tr("UI_SYS_TITLE"); sys_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if font_bold != null: sys_title.add_theme_font_override("font", font_bold)
	sys_title.add_theme_font_size_override("font_size", 19); sys_title.add_theme_color_override("font_color", main.AMBER); sys_hdr.add_child(sys_title)
	_locale_labels["UI_SYS_TITLE"] = sys_title
	var resume_btn := Button.new(); resume_btn.text = tr("UI_SYS_RESUME"); _apply_accent_btn(resume_btn, main.AMBER, 0.22); resume_btn.pressed.connect(func(): _sfx_click(); main.session_ctrl.toggle_system_menu()); sys_hdr.add_child(resume_btn)
	_sys_resume_btn = resume_btn
	_locale_btns["UI_SYS_RESUME"] = resume_btn
	var sandbox_sys_btn := Button.new(); sandbox_sys_btn.text = tr("UI_BTN_SANDBOX"); _apply_accent_btn(sandbox_sys_btn, main.CYAN, 0.20)
	_locale_btns["UI_BTN_SANDBOX"] = sandbox_sys_btn
	sandbox_sys_btn.pressed.connect(func(): _sfx_click(); request_confirm(tr("UI_CONFIRM_SANDBOX"), func(): system_open = false; system_panel.visible = false; system_overlay.visible = false; main.session_ctrl.start_sandbox_metropolis(main.session_ctrl.current_seed)))
	sys_hdr.add_child(sandbox_sys_btn)
	var new_seed_btn := Button.new(); new_seed_btn.text = tr("UI_BTN_NEW_SEED"); _apply_metal_btn(new_seed_btn)
	_locale_btns["UI_BTN_NEW_SEED"] = new_seed_btn
	new_seed_btn.pressed.connect(func(): _sfx_click(); request_confirm(tr("UI_CONFIRM_TITLE_RET"), func(): system_open = false; main.session_ctrl.open_title_screen())); sys_hdr.add_child(new_seed_btn)
	var sys_rule := ColorRect.new(); sys_rule.color = Color(0.76, 0.59, 0.29, 0.65); sys_rule.custom_minimum_size = Vector2(0, 1); sys_vbox.add_child(sys_rule)

	var saves_hdr := HBoxContainer.new(); saves_hdr.add_theme_constant_override("separation", 8); sys_vbox.add_child(saves_hdr)
	var saves_lbl := Label.new(); saves_lbl.text = tr("UI_SYS_SAVES"); saves_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; saves_lbl.add_theme_font_size_override("font_size", 12); saves_lbl.add_theme_color_override("font_color", main.CYAN); saves_hdr.add_child(saves_lbl)
	_locale_labels["UI_SYS_SAVES"] = saves_lbl
	_autosave_load_btn = Button.new(); _autosave_load_btn.text = tr("UI_SYS_LOAD_AUTOSAVE"); _autosave_load_btn.custom_minimum_size = Vector2(0, 32); _autosave_load_btn.add_theme_font_size_override("font_size", 12); _apply_accent_btn(_autosave_load_btn, main.CYAN, 0.16, 8, 4)
	_locale_btns["UI_SYS_LOAD_AUTOSAVE"] = _autosave_load_btn
	_autosave_load_btn.pressed.connect(func(): _sfx_click(); request_confirm(tr("UI_CONFIRM_LOAD_AUTO"), func(): main.session_ctrl.load_latest_autosave()))
	saves_hdr.add_child(_autosave_load_btn)

	_slot_meta_labels.clear(); _slot_save_btns.clear(); _slot_load_btns.clear()
	for slot in [1, 2, 3]:
		var srow := HBoxContainer.new(); srow.add_theme_constant_override("separation", 8); sys_vbox.add_child(srow)
		var slbl := Label.new(); slbl.text = main.session_ctrl.get_slot_meta_label(slot); slbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; slbl.add_theme_font_size_override("font_size", 12); slbl.add_theme_color_override("font_color", main.SNOW_TEXT); srow.add_child(slbl)
		_slot_meta_labels.append(slbl)
		var cs: int = slot
		var sb := Button.new(); sb.text = "%s %d" % [tr("UI_SYS_SAVE_SLOT"), slot]; _apply_metal_btn(sb); sb.pressed.connect(func():
			_sfx_click()
			if FileAccess.file_exists("user://saves/slot_%d.ccsv" % cs):
				request_confirm(tr("UI_CONFIRM_OVERWRITE") % cs, func(): main.session_ctrl.save_slot(cs))
			else:
				main.session_ctrl.save_slot(cs)
		); srow.add_child(sb); _slot_save_btns.append(sb)
		var lb := Button.new(); lb.text = "%s %d" % [tr("UI_SYS_LOAD_SLOT"), slot]; _apply_accent_btn(lb, main.CYAN, 0.16); lb.pressed.connect(func():
			_sfx_click(); request_confirm(tr("UI_CONFIRM_LOAD") % cs, func(): main.session_ctrl.load_slot(cs))
		); srow.add_child(lb); _slot_load_btns.append(lb)

	var aud_lbl := Label.new(); aud_lbl.text = tr("UI_SYS_AUDIO"); aud_lbl.add_theme_font_size_override("font_size", 12); aud_lbl.add_theme_color_override("font_color", main.CYAN); sys_vbox.add_child(aud_lbl)
	_locale_labels["UI_SYS_AUDIO"] = aud_lbl
	var atm = main.atmosphere
	_audio_sliders.clear()
	_audio_val_labels.clear()
	for spec in [["UI_SYS_MASTER", -48.0, 0.0, atm.master_db, 0], ["UI_SYS_WIND", 0.0, 1.5, atm.ambience_scale, 1], ["UI_SYS_SFX", 0.0, 1.5, atm.sfx_scale, 2], ["UI_SYS_MUSIC", 0.0, 1.5, atm.music_scale, 3]]:
		var arow := HBoxContainer.new(); arow.add_theme_constant_override("separation", 8); sys_vbox.add_child(arow)
		var al := Label.new(); al.text = tr(spec[0]); al.custom_minimum_size = Vector2(76, 0); al.add_theme_font_size_override("font_size", 12); arow.add_child(al)
		_locale_labels[spec[0]] = al
		var sl := HSlider.new(); sl.min_value = spec[1]; sl.max_value = spec[2]; sl.step = 0.05 if spec[4] > 0 else 1.0; sl.value = spec[3]; sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var aval := Label.new(); aval.custom_minimum_size = Vector2(52, 0); aval.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; aval.add_theme_font_size_override("font_size", 12); aval.add_theme_color_override("font_color", main.SNOW_TEXT)
		var ch: int = spec[4]
		aval.text = ("%d dB" % int(round(spec[3]))) if ch == 0 else ("%d%%" % int(round(spec[3] * 100.0)))
		sl.value_changed.connect(func(v: float):
			if ch == 0: atm.master_db = v
			elif ch == 1: atm.ambience_scale = v
			elif ch == 2: atm.sfx_scale = v
			else: atm.music_scale = v
			aval.text = ("%d dB" % int(round(v))) if ch == 0 else ("%d%%" % int(round(v * 100.0)))
			if atm.audio != null: atm.audio.set_volumes(atm.master_db, atm.ambience_scale, atm.sfx_scale, atm.music_scale)
		)
		sl.drag_ended.connect(func(_changed: bool): main.session_ctrl.save_settings())
		arow.add_child(sl); arow.add_child(aval); _audio_sliders.append(sl); _audio_val_labels.append(aval)

	var gfx_row := HBoxContainer.new(); gfx_row.add_theme_constant_override("separation", 8); sys_vbox.add_child(gfx_row)
	var gfx_lbl := Label.new(); gfx_lbl.text = tr("UI_SYS_GRAPHICS"); gfx_lbl.add_theme_font_size_override("font_size", 12); gfx_lbl.add_theme_color_override("font_color", main.CYAN); gfx_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; gfx_row.add_child(gfx_lbl)
	_locale_labels["UI_SYS_GRAPHICS"] = gfx_lbl
	preset_high_btn = Button.new(); preset_high_btn.text = tr("UI_SYS_PRESET_HIGH"); preset_high_btn.add_theme_font_size_override("font_size", 12); _apply_metal_btn(preset_high_btn); preset_high_btn.pressed.connect(func():
		_sfx_click(); atm.apply_graphics_preset("High")
		_set_btn_active("preset_high", preset_high_btn, true, main.CYAN, 0.22)
		_set_btn_active("preset_deck", preset_deck_btn, false, main.AMBER, 0.22)
		main.session_ctrl.save_settings()
	); gfx_row.add_child(preset_high_btn)
	_locale_btns["UI_SYS_PRESET_HIGH"] = preset_high_btn
	preset_deck_btn = Button.new(); preset_deck_btn.text = tr("UI_SYS_PRESET_DECK"); preset_deck_btn.add_theme_font_size_override("font_size", 12); _apply_metal_btn(preset_deck_btn); preset_deck_btn.pressed.connect(func():
		_sfx_click(); atm.apply_graphics_preset("Steam Deck")
		_set_btn_active("preset_high", preset_high_btn, false, main.CYAN, 0.22)
		_set_btn_active("preset_deck", preset_deck_btn, true, main.AMBER, 0.22)
		main.session_ctrl.save_settings()
	); gfx_row.add_child(preset_deck_btn)
	_cb_btn = Button.new(); _cb_btn.text = "%s: %s" % [tr("UI_SYS_COLORBLIND"), tr("UI_SYS_OFF")]; _cb_btn.add_theme_font_size_override("font_size", 12); _apply_metal_btn(_cb_btn)
	_cb_btn.pressed.connect(func():
		_sfx_click()
		set_colorblind_mode(not colorblind_mode)
		main.session_ctrl.save_settings()
		show_toast(tr("UI_TOAST_CB_ON") if colorblind_mode else tr("UI_TOAST_CB_OFF"))
		show_modal_status(tr("UI_TOAST_CB_ON") if colorblind_mode else tr("UI_TOAST_CB_OFF"))
	)
	gfx_row.add_child(_cb_btn)

	var disp_row := HBoxContainer.new(); disp_row.add_theme_constant_override("separation", 8); sys_vbox.add_child(disp_row)
	var disp_lbl := Label.new(); disp_lbl.text = tr("UI_SYS_DISPLAY_MODE"); disp_lbl.add_theme_font_size_override("font_size", 12); disp_lbl.add_theme_color_override("font_color", main.CYAN); disp_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; disp_row.add_child(disp_lbl)
	_locale_labels["UI_SYS_DISPLAY_MODE"] = disp_lbl
	_display_mode_btn = Button.new(); _display_mode_btn.text = "%s: %s" % [tr("UI_SYS_FULLSCREEN"), tr("UI_SYS_OFF")]; _display_mode_btn.add_theme_font_size_override("font_size", 12); _apply_metal_btn(_display_mode_btn)
	_display_mode_btn.pressed.connect(func():
		_sfx_click()
		atm.apply_display_mode(not atm.current_fullscreen)
		sync_settings_widgets()
		main.session_ctrl.save_settings()
	)
	disp_row.add_child(_display_mode_btn)
	_vsync_btn = Button.new(); _vsync_btn.text = "%s: %s" % [tr("UI_SYS_VSYNC"), tr("UI_SYS_ON")]; _vsync_btn.add_theme_font_size_override("font_size", 12); _apply_metal_btn(_vsync_btn)
	_vsync_btn.pressed.connect(func():
		_sfx_click()
		atm.apply_vsync(not atm.current_vsync)
		sync_settings_widgets()
		main.session_ctrl.save_settings()
	)
	disp_row.add_child(_vsync_btn)

	var scale_row := HBoxContainer.new(); scale_row.add_theme_constant_override("separation", 8); sys_vbox.add_child(scale_row)
	var sc_lbl := Label.new(); sc_lbl.text = tr("UI_SYS_UI_SCALE"); sc_lbl.custom_minimum_size = Vector2(76, 0); sc_lbl.add_theme_font_size_override("font_size", 12); sc_lbl.add_theme_color_override("font_color", main.CYAN); scale_row.add_child(sc_lbl)
	_locale_labels["UI_SYS_UI_SCALE"] = sc_lbl
	_ui_scale_slider = HSlider.new(); _ui_scale_slider.min_value = 1.0; _ui_scale_slider.max_value = 1.5; _ui_scale_slider.step = 0.05; _ui_scale_slider.value = ui_scale; _ui_scale_slider.tick_count = 11; _ui_scale_slider.ticks_on_borders = true; _ui_scale_slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_ui_scale_val = Label.new(); _ui_scale_val.text = "%d%%" % int(round(ui_scale * 100.0)); _ui_scale_val.custom_minimum_size = Vector2(52, 0); _ui_scale_val.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; _ui_scale_val.add_theme_font_size_override("font_size", 12)
	_ui_scale_slider.value_changed.connect(func(v: float):
		ui_scale = v
		_ui_scale_val.text = "%d%%" % int(round(v * 100.0))
		if main.get_window() != null: main.get_window().content_scale_factor = v
		relayout_hud()
	)
	_ui_scale_slider.drag_ended.connect(func(_changed: bool): main.session_ctrl.save_settings())
	scale_row.add_child(_ui_scale_slider); scale_row.add_child(_ui_scale_val)

	var lang_row := HBoxContainer.new(); lang_row.add_theme_constant_override("separation", 8); sys_vbox.add_child(lang_row)
	var lang_lbl := Label.new(); lang_lbl.text = tr("UI_SYS_LANGUAGE"); lang_lbl.add_theme_font_size_override("font_size", 12); lang_lbl.add_theme_color_override("font_color", main.CYAN); lang_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; lang_row.add_child(lang_lbl)
	_locale_labels["UI_SYS_LANGUAGE"] = lang_lbl
	locale_btn = OptionButton.new()
	locale_btn.custom_minimum_size = Vector2(180, 32)
	var locales := TranslationServer.get_loaded_locales()
	if locales.is_empty(): locales = PackedStringArray(["en"])
	var loc_names := {"en": "English (EN)", "pt_BR": "Português (BR)", "es": "Español (ES)", "de": "Deutsch (DE)"}
	for li in range(locales.size()):
		var loc: String = locales[li]
		locale_btn.add_item(loc_names.get(loc, loc.to_upper()))
		locale_btn.set_item_metadata(li, loc)
	locale_btn.item_selected.connect(func(idx: int):
		_sfx_click()
		var meta = locale_btn.get_item_metadata(idx)
		apply_locale(String(meta) if meta != null else locale_btn.get_item_text(idx))
		main.session_ctrl.save_settings()
	)
	lang_row.add_child(locale_btn)
	var ach_hdr := Label.new(); ach_hdr.text = tr("UI_SYS_ACHIEVEMENTS"); ach_hdr.add_theme_font_size_override("font_size", 12); ach_hdr.add_theme_color_override("font_color", main.AMBER); sys_vbox.add_child(ach_hdr)
	_locale_labels["UI_SYS_ACHIEVEMENTS"] = ach_hdr
	achievements_label = Label.new(); achievements_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; achievements_label.add_theme_font_size_override("font_size", 12); achievements_label.add_theme_color_override("font_color", main.SNOW_TEXT); sys_vbox.add_child(achievements_label)
	modal_status_lbl = Label.new(); modal_status_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; modal_status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	modal_status_lbl.add_theme_font_size_override("font_size", 12); modal_status_lbl.add_theme_color_override("font_color", main.CYAN); modal_status_lbl.visible = false; sys_vbox.add_child(modal_status_lbl)
	var quit_btn := Button.new(); quit_btn.text = tr("UI_SYS_QUIT"); _apply_accent_btn(quit_btn, main.RED, 0.22, 10, 5)
	_locale_btns["UI_SYS_QUIT"] = quit_btn
	quit_btn.pressed.connect(func(): _sfx_click(); request_confirm(tr("UI_CONFIRM_QUIT"), func(): main.get_tree().quit()))
	sys_vbox.add_child(quit_btn)

	confirm_overlay = ColorRect.new(); confirm_overlay.name = "ConfirmModalScrim"
	confirm_overlay.color = Color(0.0, 0.0, 0.0, 0.76)
	confirm_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	confirm_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	confirm_overlay.visible = false; hud_layer.add_child(confirm_overlay)
	confirm_panel = PanelContainer.new(); confirm_panel.theme = hud_theme; confirm_panel.add_theme_stylebox_override("panel", sys_style)
	confirm_overlay.add_child(confirm_panel)
	var cv := VBoxContainer.new(); cv.add_theme_constant_override("separation", 12); cv.alignment = BoxContainer.ALIGNMENT_CENTER; confirm_panel.add_child(cv)
	confirm_label = Label.new(); confirm_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; confirm_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	confirm_label.add_theme_font_size_override("font_size", 14); confirm_label.add_theme_color_override("font_color", main.SNOW_TEXT); cv.add_child(confirm_label)
	var crow := HBoxContainer.new(); crow.alignment = BoxContainer.ALIGNMENT_CENTER; crow.add_theme_constant_override("separation", 12); cv.add_child(crow)
	var cyes := Button.new(); cyes.text = tr("UI_CONFIRM_YES"); _apply_accent_btn(cyes, main.AMBER, 0.28, 16, 6)
	_confirm_yes_btn = cyes
	_locale_btns["UI_CONFIRM_YES"] = cyes
	cyes.pressed.connect(func():
		_sfx_confirm()
		close_confirm_modal(true)
	)
	crow.add_child(cyes)
	var cno := Button.new(); cno.text = tr("UI_CONFIRM_NO"); _apply_metal_btn(cno)
	_confirm_no_btn = cno
	_locale_btns["UI_CONFIRM_NO"] = cno
	cno.pressed.connect(func(): _sfx_click(); close_confirm_modal(false))
	crow.add_child(cno)

	toast_label = Label.new()
	toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	toast_label.clip_text = true
	var toast_sb := StyleBoxFlat.new()
	toast_sb.bg_color = Color(0.04, 0.055, 0.075, 0.90)
	toast_sb.border_color = Color(0.949, 0.624, 0.239, 0.78)
	toast_sb.set_border_width_all(1); toast_sb.set_corner_radius_all(3)
	toast_sb.content_margin_left = 10; toast_sb.content_margin_right = 10
	toast_sb.content_margin_top = 4; toast_sb.content_margin_bottom = 4
	toast_label.add_theme_stylebox_override("normal", toast_sb)
	if font_bold != null: toast_label.add_theme_font_override("font", font_bold)
	toast_label.add_theme_font_size_override("font_size", 15); toast_label.add_theme_color_override("font_color", main.AMBER)
	toast_label.visible = false; hud_layer.add_child(toast_label)


func _build_title_and_outcome(hud_theme: Theme, metal_amber_sb: StyleBox, font_bold: Font) -> void:
	title_overlay = Control.new(); title_overlay.name = "TitleScreenOverlay"; title_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	title_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	title_overlay.theme = hud_theme; title_overlay.visible = false; hud_layer.add_child(title_overlay)
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.36, 0.68, 1.0])
	grad.colors = PackedColorArray([Color(0.02, 0.03, 0.05, 0.88), Color(0.02, 0.035, 0.055, 0.58), Color(0.02, 0.035, 0.055, 0.14), Color(0.02, 0.035, 0.055, 0.0)])
	var gtex := GradientTexture2D.new(); gtex.gradient = grad; gtex.width = 512; gtex.height = 16; gtex.fill = GradientTexture2D.FILL_LINEAR; gtex.fill_from = Vector2(0.0, 0.5); gtex.fill_to = Vector2(1.0, 0.5)
	var scrim := TextureRect.new(); scrim.texture = gtex; scrim.set_anchors_preset(Control.PRESET_FULL_RECT); scrim.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; scrim.stretch_mode = TextureRect.STRETCH_SCALE; scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title_overlay.add_child(scrim)

	title_panel = PanelContainer.new(); title_panel.add_theme_stylebox_override("panel", _make_metal_stylebox("res://assets/ui/panel_metal_amber.png", 26, 28, 24))
	title_overlay.add_child(title_panel)
	var title_scroll := ScrollContainer.new(); title_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; title_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL; title_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL; title_panel.add_child(title_scroll)
	var tv := VBoxContainer.new(); tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; tv.add_theme_constant_override("separation", 9); tv.alignment = BoxContainer.ALIGNMENT_CENTER; title_scroll.add_child(tv)
	var t_name := Label.new(); t_name.text = "COLD CRANK"
	if font_bold != null: t_name.add_theme_font_override("font", font_bold)
	t_name.add_theme_font_size_override("font_size", 46); t_name.add_theme_color_override("font_color", main.AMBER); tv.add_child(t_name)
	var t_rule := ColorRect.new(); t_rule.color = Color(0.82, 0.64, 0.30, 0.85); t_rule.custom_minimum_size = Vector2(0, 2); tv.add_child(t_rule)
	var t_sub := Label.new(); t_sub.text = tr("UI_TITLE_SUBTITLE")
	if font_bold != null: t_sub.add_theme_font_override("font", font_bold)
	t_sub.add_theme_font_size_override("font_size", 13); t_sub.add_theme_color_override("font_color", main.CYAN); tv.add_child(t_sub)
	_locale_labels["UI_TITLE_SUBTITLE"] = t_sub
	var seed_lbl := Label.new(); seed_lbl.text = tr("UI_TITLE_SEED").to_upper(); seed_lbl.add_theme_font_size_override("font_size", 11); seed_lbl.add_theme_color_override("font_color", Color(0.68, 0.76, 0.84)); tv.add_child(seed_lbl)
	_locale_labels["UI_TITLE_SEED"] = seed_lbl
	var seed_row := HBoxContainer.new(); seed_row.add_theme_constant_override("separation", 6); tv.add_child(seed_row)
	seed_input = LineEdit.new(); seed_input.text = str(main.session_ctrl.current_seed); seed_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL; seed_row.add_child(seed_input)
	var rng_btn := Button.new(); rng_btn.text = tr("UI_TITLE_RNG"); rng_btn.custom_minimum_size = Vector2(54, 0); _apply_metal_btn(rng_btn)
	_locale_btns["UI_TITLE_RNG"] = rng_btn
	rng_btn.pressed.connect(func(): _sfx_click(); seed_input.text = str(absi(randi() * 48271 + 1337))); seed_row.add_child(rng_btn)

	var diff_row := HBoxContainer.new(); diff_row.add_theme_constant_override("separation", 6); tv.add_child(diff_row)
	diff_btns.clear()
	for dspec in [["UI_DIFF_STANDARD", 0], ["UI_DIFF_HARSH", 1], ["UI_DIFF_IRONMAN", 2]]:
		var db_d := Button.new(); db_d.text = tr(dspec[0]); db_d.size_flags_horizontal = Control.SIZE_EXPAND_FILL; db_d.add_theme_font_size_override("font_size", 12)
		_locale_btns[dspec[0]] = db_d
		var di: int = dspec[1]
		db_d.pressed.connect(func():
			_sfx_click()
			selected_difficulty = di
			for bi in range(diff_btns.size()):
				_set_btn_active("diff_%d" % bi, diff_btns[bi], bi == selected_difficulty, main.AMBER if bi != 2 else main.RED, 0.24, 6, 4)
		)
		diff_row.add_child(db_d); diff_btns.append(db_d)
		_set_btn_active("diff_%d" % di, db_d, di == selected_difficulty, main.AMBER if di != 2 else main.RED, 0.24, 6, 4)

	var fw_btn := Button.new(); fw_btn.text = tr("UI_TITLE_MODE_FW"); fw_btn.custom_minimum_size = Vector2(0, 42)
	_title_fw_btn = fw_btn
	if font_bold != null: fw_btn.add_theme_font_override("font", font_bold)
	fw_btn.add_theme_font_size_override("font_size", 16); _apply_accent_btn(fw_btn, main.AMBER, 0.28, 12, 7)
	_locale_btns["UI_TITLE_MODE_FW"] = fw_btn
	fw_btn.pressed.connect(func():
		_sfx_confirm()
		var s := seed_input.text.strip_edges(); var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		main.session_ctrl.start_expedition_first_whiteout(parsed if parsed != 0 else 0x1337C01DC2A4, selected_difficulty)
	); tv.add_child(fw_btn)
	var start_btn := Button.new(); start_btn.text = tr("UI_TITLE_MODE_SKIRMISH"); start_btn.custom_minimum_size = Vector2(0, 38)
	if font_bold != null: start_btn.add_theme_font_override("font", font_bold)
	start_btn.add_theme_font_size_override("font_size", 14); _apply_accent_btn(start_btn, main.CYAN, 0.22, 12, 6)
	_locale_btns["UI_TITLE_MODE_SKIRMISH"] = start_btn
	start_btn.pressed.connect(func():
		_sfx_confirm()
		var s := seed_input.text.strip_edges(); var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		main.session_ctrl.start_new_expedition(parsed if parsed != 0 else 0x1337C01DC2A4)
	); tv.add_child(start_btn)
	var sandbox_btn := Button.new(); sandbox_btn.text = tr("UI_TITLE_MODE_SANDBOX"); sandbox_btn.custom_minimum_size = Vector2(0, 34)
	if font_bold != null: sandbox_btn.add_theme_font_override("font", font_bold)
	sandbox_btn.add_theme_font_size_override("font_size", 13); _apply_metal_btn(sandbox_btn)
	_locale_btns["UI_TITLE_MODE_SANDBOX"] = sandbox_btn
	sandbox_btn.pressed.connect(func():
		_sfx_confirm()
		var s := seed_input.text.strip_edges(); var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		main.session_ctrl.start_sandbox_metropolis(parsed if parsed != 0 else 0xC01DC2A45A4DB07)
	); tv.add_child(sandbox_btn)
	var foot_lbl := Label.new(); foot_lbl.text = tr("UI_TITLE_FOOTER"); foot_lbl.add_theme_font_size_override("font_size", 11); foot_lbl.add_theme_color_override("font_color", Color(0.56, 0.64, 0.72)); tv.add_child(foot_lbl)
	_locale_labels["UI_TITLE_FOOTER"] = foot_lbl

	outcome_overlay = ColorRect.new(); outcome_overlay.name = "OutcomeModalScrim"
	outcome_overlay.color = Color(0.01, 0.02, 0.03, 0.66)
	outcome_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	outcome_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	outcome_overlay.visible = false; hud_layer.add_child(outcome_overlay)
	outcome_panel = PanelContainer.new(); outcome_panel.theme = hud_theme; outcome_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	outcome_panel.visible = false; outcome_overlay.add_child(outcome_panel)
	var ov := VBoxContainer.new(); ov.add_theme_constant_override("separation", 10); ov.alignment = BoxContainer.ALIGNMENT_CENTER; outcome_panel.add_child(ov)
	outcome_title = Label.new(); outcome_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if font_bold != null: outcome_title.add_theme_font_override("font", font_bold)
	outcome_title.add_theme_font_size_override("font_size", 24); outcome_title.add_theme_color_override("font_color", main.AMBER); ov.add_child(outcome_title)
	var obtn_row := HBoxContainer.new(); obtn_row.alignment = BoxContainer.ALIGNMENT_CENTER; obtn_row.add_theme_constant_override("separation", 12); ov.add_child(obtn_row)
	outcome_continue_btn = Button.new(); outcome_continue_btn.text = tr("UI_BTN_CONTINUE_ENDLESS"); _apply_accent_btn(outcome_continue_btn, main.CYAN, 0.22)
	_locale_btns["UI_BTN_CONTINUE_ENDLESS"] = outcome_continue_btn
	outcome_continue_btn.pressed.connect(func(): _sfx_confirm(); main.sim.accept_endless_continue(); outcome_panel.visible = false; outcome_overlay.visible = false); obtn_row.add_child(outcome_continue_btn)
	var restart_btn := Button.new(); restart_btn.text = tr("UI_BTN_RESTART"); _apply_accent_btn(restart_btn, main.AMBER, 0.22)
	_outcome_restart_btn = restart_btn
	_locale_btns["UI_BTN_RESTART"] = restart_btn
	restart_btn.pressed.connect(func(): _sfx_click(); outcome_panel.visible = false; outcome_overlay.visible = false; main.session_ctrl.open_title_screen()); obtn_row.add_child(restart_btn)
	if confirm_overlay != null:
		hud_layer.move_child(confirm_overlay, -1)


func _build_dock(_font_bold: Font) -> void:
	var dock_script := load("res://scripts/ui/hud_build_dock.gd") as Script
	if dock_script != null:
		build_dock = dock_script.new()
		gameplay_root.add_child(build_dock)
		build_dock.configure_categories(main.BUILD_CATEGORIES)
		build_dock.category_selected.connect(func(c_idx: int):
			main.input_ctrl.build_cat_index = c_idx
			main.input_ctrl.build_mode = true
			build_dock.populate_items(c_idx)
		)
		build_dock.build_item_selected.connect(func(target_kind: int): main.input_ctrl.select_build_item_by_kind(target_kind))
		build_dock.demolish_requested.connect(func(): main.input_ctrl.trigger_demolish_action())
		build_dock.cancel_build_requested.connect(func(): main.input_ctrl.build_mode = false)
		build_dock.ui_clicked.connect(_sfx_click)
		build_row = build_dock.build_row
		inspect_row = build_dock.inspect_row
	else:
		build_row = HBoxContainer.new(); inspect_row = HBoxContainer.new()
		gameplay_root.add_child(build_row); gameplay_root.add_child(inspect_row)

	inspector_label = Label.new(); inspector_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inspector_label.clip_text = true; inspector_label.add_theme_font_size_override("font_size", 12)
	inspector_label.add_theme_color_override("font_color", main.SNOW_TEXT)
	if build_dock != null and build_dock.inspect_header_row != null:
		build_dock.inspect_header_row.add_child(inspector_label)
	else:
		inspect_row.add_child(inspector_label)

	valve_btns.clear()
	var valve_btn := Button.new(); valve_btn.text = tr("UI_BTN_OPEN_CLOSE"); valve_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(valve_btn, main.CYAN, 0.20, 6, 4)
	_locale_btns["UI_BTN_OPEN_CLOSE"] = valve_btn
	valve_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			_sfx_click(); main.sim.toggle_valve_open(main.input_ctrl.selected_entity_raw); main.world_renderer.overlay_dirty = true
	); inspect_row.add_child(valve_btn); valve_btns.append(valve_btn)
	var prio_btn := Button.new(); prio_btn.text = tr("UI_BTN_PRIORITY"); prio_btn.add_theme_font_size_override("font_size", 11); _apply_metal_btn(prio_btn)
	_locale_btns["UI_BTN_PRIORITY"] = prio_btn
	prio_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0: _sfx_click(); main.sim.cycle_valve_priority(main.input_ctrl.selected_entity_raw)
	); inspect_row.add_child(prio_btn); valve_btns.append(prio_btn)
	var fluid_btn := Button.new(); fluid_btn.text = tr("UI_BTN_FLUID"); fluid_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(fluid_btn, main.CYAN, 0.20, 6, 4)
	_locale_btns["UI_BTN_FLUID"] = fluid_btn
	fluid_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			_sfx_click(); main.sim.cycle_valve_fluid(main.input_ctrl.selected_entity_raw); main.world_renderer.overlay_dirty = true
	); inspect_row.add_child(fluid_btn); valve_btns.append(fluid_btn)
	var shift_btn := Button.new(); shift_btn.text = tr("UI_BTN_SHIFT"); shift_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(shift_btn, main.AMBER, 0.20, 6, 4)
	_locale_btns["UI_BTN_SHIFT"] = shift_btn
	shift_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0: _sfx_click(); main.sim.cycle_building_shift_mode(main.input_ctrl.selected_entity_raw)
	); inspect_row.add_child(shift_btn); valve_btns.append(shift_btn)
	var purge_btn := Button.new(); purge_btn.text = tr("UI_BTN_PURGE"); purge_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(purge_btn, main.CYAN, 0.22, 6, 4)
	_locale_btns["UI_BTN_PURGE"] = purge_btn
	purge_btn.pressed.connect(func():
		_sfx_click(); main.sim.trigger_engineer_purge(main.input_ctrl.selected_entity_raw); main.world_renderer.overlay_dirty = true
	); inspect_row.add_child(purge_btn); valve_btns.append(purge_btn)

	ruin_btns.clear()
	for rs in [["UI_BTN_RECONSTRUCT", 0, main.CYAN], ["UI_BTN_CANNIBALIZE", 1, main.RED], ["UI_BTN_FORTIFY", 2, Color(0.36, 0.88, 0.56)]]:
		var rb := Button.new(); rb.text = tr(rs[0]); rb.add_theme_font_size_override("font_size", 11); _apply_accent_btn(rb, rs[2], 0.20, 6, 4); var rd_code: int = rs[1]
		_locale_btns[rs[0]] = rb
		rb.pressed.connect(func():
			if main.input_ctrl.selected_entity_raw != 0:
				_sfx_click(); main.sim.set_ruin_destiny(main.input_ctrl.selected_entity_raw, rd_code); main.world_renderer.overlay_dirty = true
		); rb.visible = false; inspect_row.add_child(rb); ruin_btns.append(rb)

	bunker_btns.clear()
	var garr_btn := Button.new(); garr_btn.text = tr("UI_BTN_GARRISON"); garr_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(garr_btn, Color(0.36, 0.88, 0.56), 0.20, 6, 4); garr_btn.visible = false
	_locale_btns["UI_BTN_GARRISON"] = garr_btn
	garr_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			if main.sim.garrison_bunker(main.input_ctrl.selected_entity_raw):
				_sfx_confirm(); show_toast(tr("UI_TOAST_GARRISON_OK"))
			else:
				_sfx_error(); show_toast(tr("UI_TOAST_GARRISON_FAIL"))
	); inspect_row.add_child(garr_btn); bunker_btns.append(garr_btn)
	var ungarr_btn := Button.new(); ungarr_btn.text = tr("UI_BTN_UNGARRISON"); ungarr_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(ungarr_btn, main.AMBER, 0.20, 6, 4); ungarr_btn.visible = false
	_locale_btns["UI_BTN_UNGARRISON"] = ungarr_btn
	ungarr_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			if main.sim.ungarrison_bunker(main.input_ctrl.selected_entity_raw):
				_sfx_confirm(); show_toast(tr("UI_TOAST_UNGARRISON_OK"))
			else:
				_sfx_error(); show_toast(tr("UI_TOAST_UNGARRISON_FAIL"))
	); inspect_row.add_child(ungarr_btn); bunker_btns.append(ungarr_btn)

	retool_btn = Button.new(); retool_btn.text = tr("UI_BTN_RETOOL"); retool_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(retool_btn, main.AMBER, 0.22, 6, 4); retool_btn.visible = false
	_locale_btns["UI_BTN_RETOOL"] = retool_btn
	retool_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0: _sfx_click(); main.sim.toggle_dual_factory_retool(main.input_ctrl.selected_entity_raw)
	); inspect_row.add_child(retool_btn)

	dual_queue_btns.clear()
	for qs in [["UI_Q_PLOW", 30, main.CYAN], ["UI_Q_TRACTOR", 41, Color(0.36, 0.88, 0.62)], ["UI_Q_HT", 39, main.AMBER], ["UI_Q_TANK", 46, main.AMBER], ["UI_Q_ARTY", 47, main.RED]]:
		var qb := Button.new(); qb.text = tr(qs[0]); qb.add_theme_font_size_override("font_size", 11); _apply_accent_btn(qb, qs[2], 0.18, 6, 4); qb.visible = false
		_locale_btns[qs[0]] = qb
		var uk: int = qs[1]
		qb.pressed.connect(func():
			if main.input_ctrl.selected_entity_raw != 0:
				if bool(main.sim.queue_vehicle_production(main.input_ctrl.selected_entity_raw, uk)):
					_sfx_confirm()
					show_toast(tr("UI_TOAST_QUEUED_UNIT"))
				else:
					if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
					show_toast(tr("UI_TOAST_INSUFFICIENT"))
		); inspect_row.add_child(qb); dual_queue_btns.append(qb)

	train_queue_btn = Button.new(); train_queue_btn.text = tr("UI_Q_TRAIN"); train_queue_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(train_queue_btn, main.AMBER, 0.22, 6, 4); train_queue_btn.visible = false
	_locale_btns["UI_Q_TRAIN"] = train_queue_btn
	train_queue_btn.pressed.connect(func():
		if main.input_ctrl.selected_entity_raw != 0:
			if bool(main.sim.queue_vehicle_production(main.input_ctrl.selected_entity_raw, 48)):
				_sfx_confirm()
				show_toast(tr("UI_TOAST_QUEUED_TRAIN"))
			else:
				if main.atmosphere.audio != null: main.atmosphere.audio.trigger_ui_error()
				show_toast(tr("UI_TOAST_INSUFFICIENT"))
	); inspect_row.add_child(train_queue_btn)

	unit_cmd_btns.clear()
	for us in [["UI_CMD_ATK_MOVE", 0, main.AMBER], ["UI_CMD_HOLD", 1, main.CYAN], ["UI_CMD_RETREAT", 2, main.RED]]:
		var ub := Button.new(); ub.text = tr(us[0]); ub.add_theme_font_size_override("font_size", 11); _apply_accent_btn(ub, us[2], 0.20, 6, 4); ub.visible = false
		_locale_btns[us[0]] = ub
		var st_code: int = us[1]
		ub.pressed.connect(func(): _sfx_click(); main.sim.set_selected_units_stance(st_code); refresh_hud())
		inspect_row.add_child(ub); unit_cmd_btns.append(ub)
	var warm_btn := Button.new(); warm_btn.text = tr("UI_CMD_IDLE_WARM"); warm_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(warm_btn, main.AMBER, 0.20, 6, 4); warm_btn.visible = false
	_locale_btns["UI_CMD_IDLE_WARM"] = warm_btn
	warm_btn.pressed.connect(func():
		_sfx_click()
		if main.input_ctrl.selected_entity_raw != 0: main.sim.toggle_vehicle_idle_warm(main.input_ctrl.selected_entity_raw)
		refresh_hud()
	); inspect_row.add_child(warm_btn); unit_cmd_btns.append(warm_btn)
	var fmsn_btn := Button.new(); fmsn_btn.text = tr("UI_CMD_FIRE_MSN"); fmsn_btn.add_theme_font_size_override("font_size", 11); _apply_accent_btn(fmsn_btn, main.RED, 0.22, 6, 4); fmsn_btn.visible = false
	_locale_btns["UI_CMD_FIRE_MSN"] = fmsn_btn
	fmsn_btn.pressed.connect(func():
		_sfx_click()
		main.input_ctrl.artillery_target_mode = true
		show_toast(tr("UI_TOAST_FIRE_TARGET"))
	); inspect_row.add_child(fmsn_btn); unit_cmd_btns.append(fmsn_btn)

	dist_assign_btn = Button.new(); dist_assign_btn.text = tr("UI_BTN_DIST_NEXT"); dist_assign_btn.add_theme_font_size_override("font_size", 11); _apply_metal_btn(dist_assign_btn); dist_assign_btn.visible = false
	_locale_btns["UI_BTN_DIST_NEXT"] = dist_assign_btn
	dist_assign_btn.pressed.connect(func():
		var sr: int = main.input_ctrl.selected_entity_raw
		if sr != 0:
			_sfx_click()
			var next_d := (int(_entity_district_map.get(sr, 0)) + 1) % 8
			_entity_district_map[sr] = next_d
			main.sim.set_building_district(sr, next_d)
			show_toast(tr("UI_TOAST_DIST_ASSIGN") % next_d)
	); inspect_row.add_child(dist_assign_btn)

	var insp_close_btn := Button.new(); insp_close_btn.text = "×"; insp_close_btn.custom_minimum_size = Vector2(32, 32); insp_close_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_apply_metal_btn(insp_close_btn); insp_close_btn.pressed.connect(func(): _sfx_click(); main.input_ctrl.clear_selection())
	if build_dock != null and build_dock.inspect_header_row != null:
		build_dock.inspect_header_row.add_child(insp_close_btn)
	else:
		inspect_row.add_child(insp_close_btn)


func set_colorblind_mode(enabled: bool) -> void:
	colorblind_mode = enabled
	if main.sim != null:
		main.sim.set_colorblind_mode(enabled)
	if main.world_renderer != null:
		main.world_renderer.overlay_dirty = true
	if crt_radar != null:
		crt_radar.colorblind_mode = enabled
		crt_radar._refresh_overlay_btns()
		crt_radar.queue_redraw()
	if res_console != null: res_console.colorblind_mode = enabled; res_console.queue_redraw()
	if gauge_cluster != null: gauge_cluster.colorblind_mode = enabled; gauge_cluster.queue_redraw()
	var badge_cols := [
		Color(0.84, 0.37, 0.0) if enabled else main.RED,
		Color(0.84, 0.37, 0.0) if enabled else main.RED,
		Color(0.90, 0.62, 0.0) if enabled else main.AMBER,
	]
	var badge_icon_tints := [
		Color(1.0, 0.78, 0.32) if enabled else Color.WHITE,
		Color(1.0, 0.78, 0.32) if enabled else Color.WHITE,
		Color(1.0, 0.88, 0.42) if enabled else Color.WHITE,
	]
	for bi in range(mini(_alert_tag_panels.size(), 3)):
		var tp := _alert_tag_panels[bi]
		var sb := tp.get_theme_stylebox("panel") as StyleBoxFlat
		if sb != null: sb.border_color = badge_cols[bi]
		_alert_tag_labels[bi].add_theme_color_override("font_color", badge_cols[bi].lightened(0.32))
		if bi < alert_badges.size(): alert_badges[bi].self_modulate = badge_icon_tints[bi]
	if _cb_btn != null:
		_cb_btn.text = "%s: %s" % [tr("UI_SYS_COLORBLIND"), tr("UI_SYS_ON" if enabled else "UI_SYS_OFF")]
		_set_btn_active("cb_mode", _cb_btn, enabled, main.CYAN, 0.22, 8, 4)


func show_modal_status(msg: String) -> void:
	if modal_status_lbl == null:
		return
	modal_status_lbl.text = msg
	modal_status_lbl.visible = true
	_modal_status_timer = 2.6


func sync_settings_widgets() -> void:
	var atm = main.atmosphere
	if _audio_sliders.size() >= 4:
		_audio_sliders[0].set_value_no_signal(atm.master_db)
		_audio_sliders[1].set_value_no_signal(atm.ambience_scale)
		_audio_sliders[2].set_value_no_signal(atm.sfx_scale)
		_audio_sliders[3].set_value_no_signal(atm.music_scale)
	if _audio_val_labels.size() >= 4:
		_audio_val_labels[0].text = "%d dB" % int(round(atm.master_db))
		_audio_val_labels[1].text = "%d%%" % int(round(atm.ambience_scale * 100.0))
		_audio_val_labels[2].text = "%d%%" % int(round(atm.sfx_scale * 100.0))
		_audio_val_labels[3].text = "%d%%" % int(round(atm.music_scale * 100.0))
	if _ui_scale_slider != null:
		_ui_scale_slider.set_value_no_signal(ui_scale)
	if _ui_scale_val != null:
		_ui_scale_val.text = "%d%%" % int(round(ui_scale * 100.0))
	_set_btn_active("preset_high", preset_high_btn, atm.current_graphics_preset == "High", main.CYAN, 0.22)
	_set_btn_active("preset_deck", preset_deck_btn, atm.current_graphics_preset == "Steam Deck", main.AMBER, 0.22)
	if _display_mode_btn != null:
		_display_mode_btn.text = "%s: %s" % [tr("UI_SYS_FULLSCREEN"), tr("UI_SYS_ON" if atm.current_fullscreen else "UI_SYS_OFF")]
		_set_btn_active("disp_mode", _display_mode_btn, atm.current_fullscreen, main.CYAN, 0.22, 8, 4)
	if _vsync_btn != null:
		_vsync_btn.text = "%s: %s" % [tr("UI_SYS_VSYNC"), tr("UI_SYS_ON" if atm.current_vsync else "UI_SYS_OFF")]
		_set_btn_active("vsync", _vsync_btn, atm.current_vsync, main.CYAN, 0.22, 8, 4)
	set_colorblind_mode(colorblind_mode)
	relayout_hud()


func relayout_hud() -> void:
	if gameplay_root == null:
		return
	var vp := gameplay_root.get_viewport_rect().size
	if vp.x < 100.0 or vp.y < 100.0:
		return
	_last_vp_size = vp

	# Top bar: res_console (382x100) + gauge_cluster (480x128) + tr_panel (dynamic min width)
	var tr_w := maxf(358.0, tr_panel.get_combined_minimum_size().x + 8.0) if tr_panel != null else 358.0
	var tr_h := 44.0
	var compact_v := vp.y <= 680.0
	var top_s := clampf((vp.x - 32.0) / (382.0 + 480.0 + tr_w + 24.0), 0.55, 1.0)
	var res_h := 100.0 * top_s
	var gauge_w := 480.0 * top_s
	var gauge_h := 128.0 * top_s
	var tr_sw := tr_w * top_s
	var tr_sh := tr_h * top_s

	if res_console != null:
		res_console.scale = Vector2(top_s, top_s)
		res_console.position = Vector2(6.0, 4.0)
	if gauge_cluster != null:
		gauge_cluster.scale = Vector2(top_s, top_s)
		gauge_cluster.position = Vector2((vp.x - gauge_w) * 0.5, 4.0)
	if tr_panel != null:
		tr_panel.size = Vector2(tr_w, tr_h)
		tr_panel.scale = Vector2(top_s, top_s)
		tr_panel.position = Vector2(vp.x - tr_sw - 6.0, 6.0)

	# Bottom bar: crt_radar (212x244) + build_dock (768x96)
	var bot_s := clampf((vp.x - 28.0) / (212.0 + 768.0 + 16.0), 0.55, 1.0)
	var rad_s := minf(bot_s, clampf((vp.y - gauge_h - 48.0) / 244.0, 0.52, 1.0))
	var rad_w := 212.0 * rad_s
	var rad_h := 244.0 * rad_s
	var dock_s := minf(bot_s, clampf((vp.x - rad_w - 24.0) / 768.0, 0.55, 1.0))
	var dock_w := 768.0 * dock_s
	var dock_h := 96.0 * dock_s

	if crt_radar != null:
		crt_radar.scale = Vector2(rad_s, rad_s)
		crt_radar.position = Vector2(8.0, vp.y - rad_h - 8.0)
	var dock_x := clampf(rad_w + 16.0 + maxf(0.0, (vp.x - rad_w - 24.0 - dock_w) * 0.5), rad_w + 14.0, vp.x - dock_w - 8.0)
	var dock_y := vp.y - dock_h - 8.0
	if build_dock != null:
		build_dock.scale = Vector2(dock_s, dock_s)
		build_dock.position = Vector2(dock_x, dock_y)

	# Voices ribbon right below res_console
	var voices_top := 4.0 + res_h + 4.0
	if voices_btn != null:
		voices_btn.position = Vector2(8.0, voices_top)
		voices_btn.size = Vector2(minf(330.0, vp.x * 0.40), 32.0)

	# Alert badges right-aligned below tr_panel
	var alert_s := clampf(top_s, 0.72, 1.0)
	var alert_w := 64.0 * alert_s
	var alert_top := 6.0 + tr_sh + 8.0
	if alert_col != null:
		alert_col.scale = Vector2(alert_s, alert_s)
		alert_col.position = Vector2(vp.x - alert_w - 8.0, alert_top)
		alert_col.size = Vector2(64.0, minf(260.0, maxf(120.0, (dock_y - alert_top - 48.0) / alert_s)))

	# Overlay legend sits clear of radar, dock, and build hover card (bottom-right above dock)
	if overlay_legend_panel != null:
		var leg_w := minf(340.0, vp.x - rad_w - 30.0)
		overlay_legend_panel.position = Vector2(vp.x - leg_w - 10.0, maxf(alert_top + 8.0, dock_y - 40.0))
		overlay_legend_panel.size = Vector2(leg_w, 32.0)

	# Left drawer column (strictly below voices ribbon and above radar)
	var left_top := voices_top + 36.0
	var left_bot := maxf(left_top + 80.0, vp.y - rad_h - 14.0)
	var left_avail := left_bot - left_top
	var left_w := minf(364.0, maxf(230.0, vp.x * 0.34))
	if citizen_panel != null:
		citizen_panel.position = Vector2(8.0, left_top)
		citizen_panel.size = Vector2(left_w, clampf(left_avail, 120.0, 264.0))
	if onboarding_panel != null:
		if district_panel != null and district_panel.visible and left_avail < 260.0:
			onboarding_panel.visible = false
		var ob_h := clampf(left_avail, 110.0, 168.0)
		onboarding_panel.position = Vector2(8.0, left_top)
		onboarding_panel.size = Vector2(minf(342.0, left_w), ob_h)
	if district_panel != null:
		var d_y := left_top
		if onboarding_panel != null and onboarding_panel.visible and left_avail >= 260.0:
			d_y = onboarding_panel.position.y + onboarding_panel.size.y + 8.0
		district_panel.position = Vector2(8.0, d_y)
		district_panel.size = Vector2(minf(342.0, left_w), clampf(left_bot - d_y, 110.0, 142.0))

	# Right drawer column (strictly left of alert badges, below gauge_cluster & tr_panel, above dock/legend)
	var right_x_end := vp.x - alert_w - 16.0
	var right_w := minf(300.0, maxf(210.0, right_x_end - maxf(left_w + 24.0, vp.x * 0.52)))
	var right_top := maxf(alert_top, 4.0 + gauge_h + 6.0)
	var leg_reserve := 48.0 if (overlay_legend_panel != null and overlay_legend_panel.visible) else 10.0
	var right_bot := maxf(right_top + 120.0, dock_y - leg_reserve)
	var right_avail := right_bot - right_top
	if compact_v and milestones_open and diplo_open:
		milestones_open = false
		if milestones_panel != null:
			milestones_panel.visible = false
	var both_open := (not compact_v) and milestones_open and diplo_open
	var ms_h := clampf(right_avail * 0.44, 72.0, 176.0) if both_open else clampf(right_avail, 120.0, 240.0)
	if milestones_panel != null:
		milestones_panel.position = Vector2(right_x_end - right_w, right_top)
		milestones_panel.size = Vector2(right_w, ms_h)
	if diplo_panel != null:
		var dip_top := right_top + (ms_h + 8.0 if both_open else 0.0)
		var dip_h := clampf(right_bot - dip_top, 72.0, 224.0) if both_open else clampf(right_avail, 120.0, 240.0)
		diplo_panel.position = Vector2(right_x_end - right_w, dip_top)
		diplo_panel.size = Vector2(right_w, dip_h)

	# Center banners (Ultimatum + Toast constrained to true free horizontal corridor)
	var ult_y := maxf(voices_top + 30.0, 4.0 + gauge_h + 6.0)
	var left_edge := 12.0
	if citizen_panel != null and citizen_panel.visible:
		left_edge = maxf(left_edge, citizen_panel.position.x + citizen_panel.size.x + 8.0)
	if onboarding_panel != null and onboarding_panel.visible:
		left_edge = maxf(left_edge, onboarding_panel.position.x + onboarding_panel.size.x + 8.0)
	if district_panel != null and district_panel.visible:
		left_edge = maxf(left_edge, district_panel.position.x + district_panel.size.x + 8.0)
	var right_edge := vp.x - 12.0
	if alert_col != null and alert_col.visible:
		right_edge = minf(right_edge, alert_col.position.x - 8.0)
	if milestones_panel != null and milestones_panel.visible:
		right_edge = minf(right_edge, milestones_panel.position.x - 8.0)
	if diplo_panel != null and diplo_panel.visible:
		right_edge = minf(right_edge, diplo_panel.position.x - 8.0)
	var corr_w := maxf(160.0, right_edge - left_edge)
	var ult_w := minf(480.0, corr_w)
	var ult_x := clampf((vp.x - ult_w) * 0.5, left_edge, maxf(left_edge, right_edge - ult_w))
	if ultimatum_panel != null:
		ultimatum_panel.position = Vector2(ult_x, ult_y)
		ultimatum_panel.size = Vector2(ult_w, 88.0)
	if toast_label != null:
		var tw := minf(480.0, corr_w)
		var tx := clampf((vp.x - tw) * 0.5, left_edge, maxf(left_edge, right_edge - tw))
		var ty := ult_y + (96.0 if (ultimatum_panel != null and ultimatum_panel.visible) else 14.0)
		toast_label.position = Vector2(tx, ty)
		toast_label.size = Vector2(tw, 48.0 if tw < 340.0 else 28.0)

	# Modals clamped inside viewport (with ScrollContainer handling overflow cleanly)
	if system_panel != null:
		var sw := minf(570.0, vp.x - 32.0)
		var sh := minf(604.0, vp.y - 24.0)
		system_panel.position = Vector2((vp.x - sw) * 0.5, (vp.y - sh) * 0.5)
		system_panel.size = Vector2(sw, sh)
	if title_panel != null:
		var tw2 := minf(424.0, vp.x - 32.0)
		var th2 := minf(490.0, vp.y - 32.0)
		var tx2 := 48.0 if vp.x >= 960.0 else (vp.x - tw2) * 0.5
		title_panel.position = Vector2(tx2, (vp.y - th2) * 0.5)
		title_panel.size = Vector2(tw2, th2)
	if confirm_panel != null:
		var cw := minf(420.0, vp.x - 32.0)
		var ch := minf(164.0, vp.y - 32.0)
		confirm_panel.position = Vector2((vp.x - cw) * 0.5, (vp.y - ch) * 0.5)
		confirm_panel.size = Vector2(cw, ch)
	if outcome_panel != null:
		var ow := minf(440.0, vp.x - 32.0)
		var oh := minf(176.0, vp.y - 32.0)
		outcome_panel.position = Vector2((vp.x - ow) * 0.5, (vp.y - oh) * 0.5)
		outcome_panel.size = Vector2(ow, oh)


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
	if title_open or system_open or (confirm_overlay != null and confirm_overlay.visible) or (outcome_overlay != null and outcome_overlay.visible):
		toast_label.visible = false
		return
	toast_label.text = msg; toast_label.visible = true; toast_timer = 2.6


func tick_hud(delta: float) -> void:
	if gameplay_root != null and gameplay_root.get_viewport_rect().size != _last_vp_size:
		relayout_hud()
	var blocked_toast := title_open or system_open or (confirm_overlay != null and confirm_overlay.visible) or (outcome_overlay != null and outcome_overlay.visible)
	if toast_timer > 0.0:
		toast_timer -= delta
		if toast_timer <= 0.0 and toast_label != null:
			toast_label.visible = false
	if toast_label != null and blocked_toast:
		toast_label.visible = false
	if modal_status_lbl != null:
		if not system_open:
			modal_status_lbl.visible = false
			_modal_status_timer = 0.0
		elif _modal_status_timer > 0.0:
			_modal_status_timer -= delta
			if _modal_status_timer <= 0.0:
				modal_status_lbl.visible = false
	if main.sim == null or main.sim.get_speed() > 0:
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
	var prefix := ""
	var body := raw
	if body.begins_with("Steam("):
		var sep := body.find(": ")
		if sep != -1:
			prefix = body.substr(0, sep + 2)
			body = body.substr(sep + 2)
	var slash := body.find("/")
	if slash == -1:
		return raw
	var got_n := body.substr(0, slash).to_int()
	var after_slash := body.substr(slash + 1)
	var tot_n := after_slash.to_int()
	var colon := after_slash.find(": ")
	if colon == -1:
		return prefix + (tr("UI_ACH_NONE") % [got_n, tot_n])
	var names: PackedStringArray = []
	for raw_id in after_slash.substr(colon + 2).split(",", false):
		var aid := raw_id.strip_edges()
		var key := "UI_" + aid
		names.append(tr(key) if TranslationServer.translate(key) != key else aid)
	return prefix + (tr("UI_ACH_COUNT") % [got_n, tot_n, ", ".join(names)])


func refresh_hud() -> void:
	if main.sim == null: return
	if not _catalog_costs_synced and build_dock != null:
		_catalog_costs_synced = true
		build_dock.sync_catalog_costs(main.sim)
	var eco: PackedFloat32Array = main.sim.get_economy_snapshot()
	var z_txt_cur: String = main.sim.get_active_deposits_summary(int(floor(main._camera_rig.position.x)), int(floor(main._camera_rig.position.z)))
	if res_console != null and eco.size() >= 19:
		res_console.update_telemetry(eco, "%s  |  %s: %.0f%%" % [z_txt_cur, tr("UI_CIT_MORALE"), eco[6]], main.sim.get_speed())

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

	if crt_radar != null:
		var rbuf: PackedFloat32Array = main.sim.get_radar_contacts_packed()
		var blips := PackedVector3Array()
		for ri in range(rbuf.size() / 4):
			var ro := ri * 4
			var rkind := rbuf[ro + 2]
			var optical := rbuf[ro + 3]
			if absf(rkind - 1.0) < 0.1 and optical < 0.5:
				rkind = 4.0
			blips.append(Vector3(rbuf[ro], rbuf[ro + 1], rkind))
		crt_radar.update_radar(Vector2(main._camera_rig.position.x, main._camera_rig.position.z), blips, main.input_ctrl.overlay_mode, main._camera_rig.yaw_rad if main._camera_rig != null else 0.55)
	if overlay_legend_panel != null:
		var om: int = int(main.input_ctrl.overlay_mode)
		overlay_legend_panel.visible = om > 0 and not title_open and not system_open
		if om > 0 and overlay_legend_label != null:
			var leg_key := "UI_LEG_CB_%d" % om if colorblind_mode else "UI_LEG_%d" % om
			overlay_legend_label.text = tr(leg_key)

	if policy_btn != null:
		var auto_pol: bool = main.sim.get_district_blizzard_policy(0) == 1
		policy_btn.text = tr("UI_POLICY_AUTO") if auto_pol else tr("UI_POLICY_MANUAL")
		_set_btn_active("policy", policy_btn, auto_pol, main.CYAN, 0.22, 16, 4)
		if policy_led != null:
			policy_led.visible = auto_pol
			policy_led.color = main.AMBER if (auto_pol and eco.size() > 3 and eco[3] <= 0.1) else main.CYAN
	if outcome_panel != null and outcome_overlay != null:
		var ms_arr: PackedFloat32Array = main.sim.get_match_status()
		if ms_arr.size() >= 5:
			var outcome := int(ms_arr[0])
			var show_out := outcome != 0 and not title_open
			outcome_panel.visible = show_out
			outcome_overlay.visible = show_out
			if outcome == 1:
				outcome_title.text = tr("UI_VICTORY_TITLE"); outcome_continue_btn.visible = true
			elif outcome == 2:
				outcome_title.text = tr("UI_DEFEAT_TITLE"); outcome_continue_btn.visible = false
			if show_out and not _prev_outcome_visible:
				if outcome_continue_btn.visible:
					outcome_continue_btn.grab_focus()
				elif _outcome_restart_btn != null:
					_outcome_restart_btn.grab_focus()
			_prev_outcome_visible = show_out
	if voices_btn != null:
		var voices: String = main.sim.get_city_voices_summary()
		var top_code: int = main.sim.get_top_voice_code()
		var is_warn := top_code in [2, 4, 5, 6, 7, 8, 9, 11, 14]
		voices_btn.visible = not voices.is_empty() and is_warn
		voices_btn.text = voices

	# Exact AlertKind classification (all 28 AlertKind values) with per-badge targets & filtered tooltips
	var alert_lines: PackedStringArray = main.sim.get_alert_summary().split("\n", false)
	var a_buf: PackedFloat32Array = main.sim.get_alert_entries_packed()
	if alert_badges.size() >= 3 and alert_wrappers.size() >= 3:
		var show_crank := false
		var show_raid := false
		var show_fuel := false
		var has_fuel_alert := false
		var has_raid_ak := false
		var has_fire_ak := false
		var has_radar_ak := false
		var tips: Array[PackedStringArray] = [PackedStringArray(), PackedStringArray(), PackedStringArray()]
		_alert_targets = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
		_alert_has_target = [false, false, false]
		for ai in range(a_buf.size() / 4):
			var ao := ai * 4
			var ak := int(a_buf[ao])
			var tpos := Vector2(a_buf[ao + 2], a_buf[ao + 3])
			var txt := alert_lines[ai] if ai < alert_lines.size() else _alert_kind_label(ak)
			if ak in [1, 2, 3, 9, 10, 13, 25, 28]:
				if not show_crank:
					_alert_targets[0] = tpos
					_alert_has_target[0] = true
				show_crank = true
				tips[0].append(txt)
			elif ak in [14, 15, 16, 17, 19, 21, 26]:
				if not show_raid:
					_alert_targets[1] = tpos
					_alert_has_target[1] = true
				show_raid = true
				if ak in [15, 19, 21]: has_raid_ak = true
				elif ak == 17: has_fire_ak = true
				elif ak in [14, 26]: has_radar_ak = true
				tips[1].append(txt)
			elif ak in [4, 5, 6, 7, 8, 11, 12, 18, 20, 22, 23, 24, 27]:
				if not show_fuel:
					_alert_targets[2] = tpos
					_alert_has_target[2] = true
				show_fuel = true
				if ak in [6, 7, 12]:
					has_fuel_alert = true
				tips[2].append(txt)
		_alert_bucket1_key = "UI_ALERT_TAG_RAID" if has_raid_ak else ("UI_ALERT_TAG_FIRE" if has_fire_ak else ("UI_ALERT_TAG_RADAR" if has_radar_ak else "UI_ALERT_TAG_ALERT"))
		var tag2_key := "UI_ALERT_TAG_FUEL" if has_fuel_alert else "UI_ALERT_TAG_LOGI"
		if _alert_tag_labels.size() >= 3:
			_alert_tag_labels[1].text = tr(_alert_bucket1_key)
			_alert_tag_labels[2].text = tr(tag2_key)
		alert_wrappers[0].visible = show_crank; alert_badges[0].tooltip_text = "\n".join(tips[0]) if not tips[0].is_empty() else tr("UI_ALERT_TAG_CRANK")
		alert_wrappers[1].visible = show_raid; alert_badges[1].tooltip_text = "\n".join(tips[1]) if not tips[1].is_empty() else tr(_alert_bucket1_key)
		alert_wrappers[2].visible = show_fuel; alert_badges[2].tooltip_text = "\n".join(tips[2]) if not tips[2].is_empty() else tr(tag2_key)

	var sel_raw: int = main.input_ctrl.selected_entity_raw
	var inspecting: bool = sel_raw != 0
	var has_squad: bool = main.sim.get_selected_combat_count() > 0
	var ekind: int = main.sim.get_entity_kind(sel_raw) if inspecting else 0
	var sel_def_id: int = main.sim.get_selected_building_def_id(sel_raw) if inspecting else 0
	var insp_txt: String = main.sim.get_selected_inspector_text(sel_raw) if inspecting else ""
	var is_citizen: bool = inspecting and ekind == 1
	var is_vehicle: bool = inspecting and ekind == 2
	var is_ruin: bool = inspecting and ekind == 3
	var is_dual: bool = inspecting and ekind == 4
	var is_valve: bool = inspecting and ekind == 5
	var is_garage: bool = inspecting and sel_def_id == 27
	var is_station: bool = inspecting and sel_def_id == 43
	var is_bunker: bool = inspecting and sel_def_id == 7
	var t3_unlocked: bool = main.sim.is_building_unlocked(43)
	var unit_mode: bool = has_squad or is_vehicle
	var dock_inspect: bool = has_squad or (inspecting and not is_citizen)
	var active_b_kind := int(main.input_ctrl.get_active_build_item()["kind"]) if main.input_ctrl.build_mode else -1
	var unlocked_map := {}
	for bcat in main.BUILD_CATEGORIES:
		for bitem in bcat["items"]:
			var bk: int = bitem["kind"]
			unlocked_map[bk] = true if bk >= 100 else main.sim.is_building_unlocked(bk)
	if build_dock != null:
		build_dock.update_runtime_state(eco[0] if eco.size() > 0 else 0.0, active_b_kind, dock_inspect, unlocked_map, tr("UI_UNIT_COMMAND") if unit_mode else "")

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
			valve_btns[vi].visible = false if unit_mode else (is_valve if vi < 3 else (not is_ruin and not is_dual and not is_garage and not is_station and not is_bunker))
		for rb in ruin_btns: rb.visible = is_ruin and not unit_mode
		for bb in bunker_btns: bb.visible = is_bunker and not unit_mode
		if retool_btn != null: retool_btn.visible = is_dual and not unit_mode
		for qi in range(dual_queue_btns.size()):
			var qb: Button = dual_queue_btns[qi]
			qb.visible = ((is_dual or is_garage) if qi == 0 else is_dual) and not unit_mode
			if qi >= 3:
				qb.disabled = not t3_unlocked
		if train_queue_btn != null:
			train_queue_btn.visible = is_station and not unit_mode
			train_queue_btn.disabled = not t3_unlocked
		for uci in range(unit_cmd_btns.size()):
			var ub: Button = unit_cmd_btns[uci]
			ub.visible = (has_squad if uci != 3 else (is_vehicle or has_squad))
		if dist_assign_btn != null: dist_assign_btn.visible = (ekind in [4, 5, 6]) and not unit_mode

	var ob: PackedFloat32Array = main.sim.get_onboarding_status()
	if onboarding_panel != null:
		var dist_vis: bool = (district_open or int(main.input_ctrl.overlay_mode) == 5) and not is_citizen and not title_open and not system_open
		var left_h := (gameplay_root.get_viewport_rect().size.y - 260.0) if gameplay_root != null else 400.0
		var show_ob: bool = ob.size() >= 7 and int(ob[1]) == 1 and int(ob[0]) < 4 and not onboarding_dismissed and not is_citizen and not title_open and not system_open and not (dist_vis and left_h < 420.0)
		onboarding_panel.visible = show_ob
		if show_ob and onboarding_steps_lbl != null:
			var st := int(ob[0])
			onboarding_steps_lbl.text = "%s %s\n%s %s\n%s %s\n%s %s" % [
				"✓" if st > 0 else "○", tr("UI_OB_STEP_1"),
				"✓" if st > 1 else "○", tr("UI_OB_STEP_2"),
				"✓" if st > 2 else "○", tr("UI_OB_STEP_3"),
				"✓" if st > 3 else "○", tr("UI_OB_STEP_4"),
			]
	if ultimatum_panel != null:
		var show_ult: bool = ob.size() >= 6 and ob[3] >= 0.5 and not title_open
		var ult_changed := ultimatum_panel.visible != show_ult
		ultimatum_panel.visible = show_ult
		if show_ult and ultimatum_text != null:
			var fnames := {1: tr("SIM_FAC_NOMADS"), 2: tr("SIM_FAC_TRENCH"), 3: tr("SIM_FAC_CONSORTIUM")}
			var fn: String = fnames.get(int(ob[4]), tr("UI_ULT_GENERIC_FAC"))
			ultimatum_text.text = tr("UI_ULT_TITLE") % [fn, ob[5]]
		if ult_changed:
			relayout_hud()
	if district_panel != null:
		var show_dist: bool = (district_open or int(main.input_ctrl.overlay_mode) == 5) and not is_citizen and not title_open and not system_open
		var dist_changed := district_panel.visible != show_dist
		district_panel.visible = show_dist
		if show_dist and district_text != null:
			district_text.text = main.sim.get_district_summary(active_district)
		if dist_changed:
			relayout_hud()

	if milestones_panel != null:
		milestones_panel.visible = milestones_open
		if milestones_open:
			var ms_txt: String = main.sim.get_milestones_summary()
			var ms_hdr := tr("SIM_MS_TITLE") + "\n"
			if ms_txt.begins_with(ms_hdr): ms_txt = ms_txt.substr(ms_hdr.length())
			milestones_text.text = ms_txt
	_set_btn_active("milestones", milestones_btn, milestones_open, main.AMBER, 0.24, 10, 4)

	if diplo_panel != null:
		var dip_changed := diplo_panel.visible != diplo_open
		diplo_panel.visible = diplo_open
		if diplo_open:
			diplo_text.text = main.sim.get_diplomacy_summary()
			if _diplo_btns.size() >= 3 and main.sim.has_method("get_m5_status_snapshot"):
				var m5: PackedFloat32Array = main.sim.get_m5_status_snapshot()
				if m5.size() >= 15:
					var f_status := [int(m5[11]), int(m5[9]), int(m5[10])]
					var f_cd := [m5[12], m5[13], m5[14]]
					for di in range(3):
						var cd := float(f_cd[di])
						_diplo_btns[di].disabled = (f_status[di] == 3) or (cd > 0.5)
						var base_tip := tr("UI_TIP_DIP_%d" % (di + 1))
						if cd > 0.5:
							var cds := int(cd)
							_diplo_btns[di].tooltip_text = "%s [%d:%02d]" % [base_tip, cds / 60, cds % 60]
						else:
							_diplo_btns[di].tooltip_text = base_tip
		if dip_changed:
			relayout_hud()
	_set_btn_active("diplo", diplo_btn, diplo_open, main.CYAN, 0.22, 10, 4)

	if system_panel != null:
		system_panel.visible = system_open
		if system_overlay != null: system_overlay.visible = system_open
		if system_open and achievements_label != null:
			achievements_label.text = _format_achievements_display(main.sim.get_achievements_unlocked())
		if system_open:
			var ironman: bool = main.sim.has_method("get_difficulty") and main.sim.get_difficulty() == 2
			for si in range(_slot_meta_labels.size()):
				_slot_meta_labels[si].text = main.session_ctrl.get_slot_meta_label(si + 1)
			for sb in _slot_save_btns:
				sb.disabled = ironman
			for si in range(_slot_load_btns.size()):
				var sp := "user://saves/slot_%d.ccsv" % (si + 1)
				var has_slot := FileAccess.file_exists(sp) or FileAccess.file_exists(sp + ".bak")
				_slot_load_btns[si].disabled = ironman or (not has_slot)
			if _autosave_load_btn != null:
				var has_auto: bool = main.session_ctrl.has_any_autosave()
				_autosave_load_btn.disabled = (ironman and not title_open) or (not has_auto)
				if ironman and not title_open:
					_autosave_load_btn.tooltip_text = tr("UI_IRONMAN_LOCKED")
				elif not has_auto:
					_autosave_load_btn.tooltip_text = tr("UI_SAVE_NO_AUTO")
				else:
					_autosave_load_btn.tooltip_text = tr("UI_SYS_LOAD_AUTOSAVE")
	_set_btn_active("menu", menu_btn, system_open, main.AMBER, 0.24, 10, 4)
	_set_btn_active("preset_high", preset_high_btn, main.atmosphere.current_graphics_preset == "High", main.CYAN, 0.22)
	_set_btn_active("preset_deck", preset_deck_btn, main.atmosphere.current_graphics_preset == "Steam Deck", main.AMBER, 0.22)


func _alert_kind_label(ak: int) -> String:
	match ak:
		1: return tr("SIM_ALERT_BOILER_LOW")
		2: return tr("SIM_ALERT_GREENHOUSE_COOL")
		3: return tr("SIM_ALERT_HYPOTHERMIA")
		4: return tr("SIM_ALERT_ROADS_SNOW")
		5: return tr("SIM_ALERT_SHIFT_DELAY")
		6: return tr("SIM_ALERT_OIL_LOW")
		7: return tr("SIM_ALERT_STARVED")
		8: return tr("SIM_ALERT_BLIZZARD_ACTIVE")
		9: return tr("SIM_ALERT_PIPE_GEL")
		10: return tr("SIM_ALERT_VEH_COLDCRANK")
		11: return tr("SIM_ALERT_HOSP_FULL")
		12: return tr("SIM_ALERT_ADD_EMPTY")
		13: return tr("SIM_ALERT_DOUBLE_REFUSE")
		14: return tr("SIM_ALERT_RADAR_CONTACT")
		15: return tr("SIM_ALERT_UNDER_ATTACK")
		16: return tr("SIM_ALERT_CRITICAL_BLD")
		17: return tr("SIM_ALERT_CHEM_FIRE")
		18: return tr("SIM_ALERT_AMMO_LOW")
		19: return tr("SIM_ALERT_NOMAD_RAID")
		20: return tr("SIM_ALERT_TRAIN_HALTED")
		21: return tr("SIM_ALERT_TRENCH_BOMBARD")
		22: return tr("SIM_ALERT_CONSORTIUM_TRAIN")
		23: return tr("SIM_ALERT_OUTPOST_CAPTURE")
		24: return tr("SIM_ALERT_CONVOY_ARRIVED")
		25: return tr("SIM_ALERT_CASUALTY")
		26: return tr("SIM_ALERT_ULTIMATUM")
		27: return tr("SIM_ALERT_REFUGEES")
		28: return tr("SIM_ALERT_STRIKE")
		_: return tr("SIM_ALERT_GENERIC")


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
		_alert_tag_labels[1].text = tr(_alert_bucket1_key)
		_alert_tag_labels[2].text = tr("UI_ALERT_TAG_FUEL")
	for lk in _locale_labels.keys():
		var lbl: Label = _locale_labels[lk]
		if lbl != null:
			lbl.text = tr(lk).to_upper() if lk == "UI_TITLE_SEED" else tr(lk)
	for bk in _locale_btns.keys():
		var btn_l: Button = _locale_btns[bk]
		if btn_l != null:
			btn_l.text = tr("UI_BTN_PRIORITY") if bk == "UI_BTN_PRIORITY_DIST" else tr(bk)
	for si in range(_slot_save_btns.size()):
		_slot_save_btns[si].text = "%s %d" % [tr("UI_SYS_SAVE_SLOT"), si + 1]
	for si in range(_slot_load_btns.size()):
		_slot_load_btns[si].text = "%s %d" % [tr("UI_SYS_LOAD_SLOT"), si + 1]
	if locale_btn != null:
		for li in range(locale_btn.item_count):
			if String(locale_btn.get_item_metadata(li)) == locale_code:
				locale_btn.select(li)
				break
	if _cb_btn != null:
		_cb_btn.text = "%s: %s" % [tr("UI_SYS_COLORBLIND"), tr("UI_SYS_ON" if colorblind_mode else "UI_SYS_OFF")]
		_set_btn_active("cb_mode", _cb_btn, colorblind_mode, main.CYAN, 0.22, 8, 4)
	if _display_mode_btn != null:
		_display_mode_btn.text = "%s: %s" % [tr("UI_SYS_FULLSCREEN"), tr("UI_SYS_ON" if main.atmosphere.current_fullscreen else "UI_SYS_OFF")]
	for di in range(mini(_diplo_btns.size(), 3)):
		_diplo_btns[di].tooltip_text = tr("UI_TIP_DIP_%d" % (di + 1))
	if _vsync_btn != null:
		_vsync_btn.text = "%s: %s" % [tr("UI_SYS_VSYNC"), tr("UI_SYS_ON" if main.atmosphere.current_vsync else "UI_SYS_OFF")]
	if build_dock != null: build_dock.populate_items(main.input_ctrl.build_cat_index)
	if crt_radar != null: crt_radar.queue_redraw()
	if gauge_cluster != null: gauge_cluster.queue_redraw()
	if res_console != null: res_console.queue_redraw()
	refresh_hud()
	relayout_hud()
