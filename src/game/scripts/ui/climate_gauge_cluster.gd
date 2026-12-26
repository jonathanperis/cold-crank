extends Control

## Top-Center Unified Brutalist Climate Instrument Pod.
## Static riveted steel chassis, bezels, dial ticks, and brass medallion baked once
## into a SubViewport chrome layer; dynamic needles, bars, LEDs, and forecast readouts
## batched cleanly on top.

signal speed_selected(spd: int)
signal pause_toggled()
signal play_pressed()
signal ui_clicked()

var temp_c: float = -18.0
var _display_temp: float = -18.0
var is_day: bool = true
var day_progress: float = 0.25
var climate_tier: int = 1
var is_paused: bool = false
var colorblind_mode: bool = false
var clock_text: String = "D1 06:00"
var forecast_temps: PackedFloat32Array = PackedFloat32Array([-20.0, -28.0, -34.0, -45.0])
var _active_speed: int = 1
var _hover_spd_code: int = -99
var _bold_font: Font = null
var _semi_font: Font = null
var _wx_icons: Dictionary = {}
var _speed_rects: Array[Dictionary] = []
var _pulse_t: float = 0.0
var _pause_redraw_accum: float = 0.0
var _chrome_baked: bool = false
var speed_bay: HBoxContainer = null

var _sb_spd_normal: StyleBoxFlat = null
var _sb_spd_hover: StyleBoxFlat = null
var _sb_spd_pressed: StyleBoxFlat = null
var _sb_spd_active: StyleBoxFlat = null

const GUNMETAL := Color(0.072, 0.088, 0.108, 0.98)
const STEEL_TOP := Color(0.165, 0.194, 0.230, 0.98)
const STEEL_MID := Color(0.108, 0.130, 0.158, 0.98)
const FACE_DARK := Color(0.044, 0.054, 0.068, 1.0)
const BEZEL_DARK := Color(0.19, 0.22, 0.26, 1.0)
const BEZEL := Color(0.48, 0.54, 0.61, 1.0)
const BEZEL_HI := Color(0.80, 0.87, 0.94, 1.0)
const BRASS := Color(0.78, 0.60, 0.29, 1.0)
const BRASS_HI := Color(0.97, 0.83, 0.50, 1.0)
const BRASS_LO := Color(0.36, 0.25, 0.11, 1.0)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const RED := Color(0.88, 0.24, 0.17, 1.0)
const SNOW := Color(0.92, 0.96, 0.99, 1.0)


func _ready() -> void:
	custom_minimum_size = Vector2(480, 128)
	size = Vector2(480, 128)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_bold_font = UiFonts.bold()
	_semi_font = UiFonts.semi()
	for name_f: String in ["ico_wx_snow.png", "ico_wx_wind.png", "ico_wx_blizzard.png", "ico_wx_whiteout.png"]:
		var tex := HudAtlas.get_icon(name_f)
		if tex != null:
			_wx_icons[name_f] = tex
	_cache_speed_styleboxes()
	_build_speed_bay()
	mouse_exited.connect(_on_mouse_exited)
	_chrome_baked = HudAtlas.make_chrome_bake_layer(self, size, _draw_static_chrome) != null


func _make_bay_btn_sb(bg: Color, border: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.border_width_top = 2
	sb.set_corner_radius_all(2)
	sb.shadow_color = Color(0, 0, 0, 0.55)
	sb.shadow_size = 1
	sb.shadow_offset = Vector2(0, 1)
	sb.content_margin_left = 2
	sb.content_margin_right = 2
	sb.content_margin_top = 2
	sb.content_margin_bottom = 4
	return sb


func _cache_speed_styleboxes() -> void:
	_sb_spd_normal = _make_bay_btn_sb(Color(0.13, 0.16, 0.20, 0.98), Color(0.30, 0.35, 0.42, 1.0))
	_sb_spd_hover = _make_bay_btn_sb(Color(0.20, 0.26, 0.32, 0.98), CYAN)
	_sb_spd_pressed = _make_bay_btn_sb(Color(0.32, 0.22, 0.10, 0.98), AMBER)
	_sb_spd_active = _make_bay_btn_sb(Color(0.28, 0.19, 0.08, 0.98), AMBER)


func _build_speed_bay() -> void:
	_speed_rects.clear()
	var specs := [
		["▶", -1],
		["||", 0],
		["1x", 1],
		["2x", 2],
		["4x", 4],
	]
	var x := 295.5
	for sp in specs:
		_speed_rects.append({"label": sp[0], "code": int(sp[1]), "rect": Rect2(x, 28.0, 31.0, 34.0)})
		x += 34.0


func _on_mouse_exited() -> void:
	if _hover_spd_code != -99:
		_hover_spd_code = -99
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var pos: Vector2 = event.position
		var hit := -99
		for sr in _speed_rects:
			if (sr["rect"] as Rect2).has_point(pos):
				hit = int(sr["code"])
				break
		if hit != _hover_spd_code:
			_hover_spd_code = hit
			queue_redraw()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var pos: Vector2 = event.position
		for sr in _speed_rects:
			if (sr["rect"] as Rect2).has_point(pos):
				var code := int(sr["code"])
				ui_clicked.emit()
				if code == -1:
					play_pressed.emit()
				elif code == 0:
					pause_toggled.emit()
				else:
					speed_selected.emit(code)
				accept_event()
				return


func _get_tooltip(at_position: Vector2) -> String:
	for sr in _speed_rects:
		if (sr["rect"] as Rect2).has_point(at_position):
			var code := int(sr["code"])
			match code:
				-1: return tr("UI_TIP_SPD_PLAY")
				0: return tr("UI_TIP_SPD_PAUSE")
				_: return tr("UI_TIP_SPD_MULT") % code
	if Rect2(86, 88, 308, 36).has_point(at_position):
		return tr("UI_TIP_FORECAST")
	if at_position.distance_to(Vector2(240, 45)) <= 40.0:
		return tr("UI_TIP_CLOCK_DIAL")
	if at_position.x < 200.0:
		return tr("UI_TIP_THERMOMETER") % [int(roundf(temp_c)), climate_tier]
	return ""


func set_active_speed(spd: int) -> void:
	if _active_speed == spd and is_paused == (spd == 0):
		return
	_active_speed = spd
	is_paused = (spd == 0)
	queue_redraw()


func get_speed_buttons() -> Dictionary:
	return {}


func _process(delta: float) -> void:
	_pulse_t += delta
	var prev := _display_temp
	_display_temp = lerpf(_display_temp, temp_c, clampf(delta * 4.5, 0.0, 1.0))
	if absf(_display_temp - prev) > 0.04:
		queue_redraw()
	elif is_paused:
		_pause_redraw_accum += delta
		if _pause_redraw_accum >= 0.066: # 15 Hz pause pulse
			_pause_redraw_accum = 0.0
			queue_redraw()


func update_state(p_temp: float, p_is_day: bool, p_progress: float, p_tier: int, p_paused: bool, p_forecast: PackedFloat32Array, p_clock: String = "") -> void:
	temp_c = p_temp
	is_day = p_is_day
	day_progress = p_progress
	climate_tier = p_tier
	is_paused = p_paused
	if not p_clock.is_empty():
		clock_text = p_clock
	if p_forecast.size() > 0:
		forecast_temps = p_forecast
	queue_redraw()


static func _draw_rivet_on(ci: CanvasItem, p: Vector2, r: float = 2.6, brass: bool = false) -> void:
	ci.draw_circle(p + Vector2(0.6, 1.0), r + 0.6, Color(0, 0, 0, 0.72))
	ci.draw_circle(p, r, BRASS_LO if brass else Color(0.24, 0.29, 0.35, 1.0))
	ci.draw_circle(p + Vector2(-r * 0.25, -r * 0.25), r * 0.48, BRASS_HI if brass else BEZEL_HI)


static func _append_quad(pts: PackedVector2Array, cols: PackedColorArray, rect: Rect2, col: Color) -> void:
	var tl := rect.position
	var tr := Vector2(rect.end.x, rect.position.y)
	var br := rect.end
	var bl := Vector2(rect.position.x, rect.end.y)
	pts.append(tl); pts.append(tr); pts.append(br)
	pts.append(tl); pts.append(br); pts.append(bl)
	for _k in range(6):
		cols.append(col)


static func _append_line_quad(pts: PackedVector2Array, cols: PackedColorArray, p0: Vector2, p1: Vector2, width: float, col: Color) -> void:
	var d := p1 - p0
	var len_d := d.length()
	if len_d < 0.001:
		return
	var perp := Vector2(-d.y, d.x) * (width * 0.5 / len_d)
	pts.append(p0 + perp); pts.append(p1 + perp); pts.append(p1 - perp)
	pts.append(p0 + perp); pts.append(p1 - perp); pts.append(p0 - perp)
	for _k in range(6):
		cols.append(col)


static func _append_disc(pts: PackedVector2Array, cols: PackedColorArray, center: Vector2, radius: float, segs: int, col: Color) -> void:
	for i in range(segs):
		var a0 := (float(i) / float(segs)) * TAU
		var a1 := (float(i + 1) / float(segs)) * TAU
		pts.append(center)
		pts.append(center + Vector2(cos(a0), sin(a0)) * radius)
		pts.append(center + Vector2(cos(a1), sin(a1)) * radius)
		cols.append(col); cols.append(col); cols.append(col)


static func _append_framed_box(pts: PackedVector2Array, cols: PackedColorArray, rect: Rect2, bg: Color, border: Color, bw: float = 1.0, top_w: float = 2.0) -> void:
	_append_quad(pts, cols, rect, border)
	_append_quad(pts, cols, Rect2(rect.position.x + bw, rect.position.y + top_w, rect.size.x - bw * 2.0, rect.size.y - top_w - bw), bg)


func _draw_static_chrome(ci: CanvasItem) -> void:
	for bx in [168.0, 312.0]:
		ci.draw_rect(Rect2(bx - 5, 76, 10, 16), Color(0.08, 0.10, 0.12, 1.0))
		ci.draw_rect(Rect2(bx - 3, 76, 6, 16), Color(0.24, 0.29, 0.35, 1.0))
		_draw_rivet_on(ci, Vector2(bx, 82), 1.8)

	var tray_poly := PackedVector2Array([
		Vector2(86, 88), Vector2(394, 88), Vector2(382, 124), Vector2(98, 124),
	])
	var tray_sh := PackedVector2Array()
	for p in tray_poly:
		tray_sh.append(p + Vector2(1, 3))
	ci.draw_colored_polygon(tray_sh, Color(0, 0, 0, 0.56))
	ci.draw_colored_polygon(tray_poly, GUNMETAL)
	var tray_closed := PackedVector2Array()
	tray_closed.append_array(tray_poly)
	tray_closed.append(tray_poly[0])
	ci.draw_polyline(tray_closed, Color(0.02, 0.03, 0.04, 1.0), 2.2)
	ci.draw_line(Vector2(90, 90), Vector2(390, 90), BEZEL_HI * Color(1, 1, 1, 0.55), 1.2)
	var s_w := 284.0 / 4.0
	for si in range(1, 4):
		var sx := 98.0 + float(si) * s_w
		ci.draw_line(Vector2(sx, 93), Vector2(sx, 119), Color(0.28, 0.34, 0.42, 0.85), 1.0)

	var wing_pts := PackedVector2Array([
		Vector2(14, 12), Vector2(466, 12), Vector2(474, 20),
		Vector2(474, 70), Vector2(466, 78),
		Vector2(14, 78), Vector2(6, 70), Vector2(6, 20),
	])
	var wing_sh := PackedVector2Array()
	for p in wing_pts:
		wing_sh.append(p + Vector2(2, 4))
	ci.draw_colored_polygon(wing_sh, Color(0, 0, 0, 0.58))
	ci.draw_colored_polygon(wing_pts, GUNMETAL)
	ci.draw_rect(Rect2(10, 15, 460, 22), STEEL_TOP)
	ci.draw_rect(Rect2(10, 37, 460, 38), STEEL_MID)
	var wing_closed := PackedVector2Array()
	wing_closed.append_array(wing_pts)
	wing_closed.append(wing_pts[0])
	ci.draw_polyline(wing_closed, Color(0.02, 0.03, 0.04, 1.0), 2.5)
	ci.draw_line(Vector2(16, 14), Vector2(464, 14), BEZEL_HI * Color(1, 1, 1, 0.72), 1.5)
	ci.draw_line(Vector2(16, 76), Vector2(464, 76), BEZEL_DARK, 1.6)
	for rp in [Vector2(15, 21), Vector2(15, 69), Vector2(468, 17), Vector2(465, 69)]:
		_draw_rivet_on(ci, rp, 2.3)

	ci.draw_rect(Rect2(286, 22, 178, 46), FACE_DARK)
	ci.draw_rect(Rect2(286, 22, 178, 46), Color(0.28, 0.34, 0.42, 0.9), false, 1.2)
	ci.draw_line(Vector2(287, 23), Vector2(463, 23), Color(0, 0, 0, 0.9), 1.5)

	var tc := Vector2(40, 45)
	var tr_r := 26.0
	ci.draw_circle(tc + Vector2(1, 2), tr_r + 5.0, Color(0, 0, 0, 0.62))
	ci.draw_circle(tc, tr_r + 4.4, BEZEL_DARK)
	ci.draw_arc(tc, tr_r + 3.0, 0.0, TAU, 40, BEZEL, 2.4)
	ci.draw_arc(tc, tr_r + 3.4, deg_to_rad(198.0), deg_to_rad(322.0), 18, BEZEL_HI, 1.6)
	ci.draw_circle(tc, tr_r + 0.4, FACE_DARK)
	ci.draw_circle(tc, tr_r - 1.2, GUNMETAL)
	var hot_col := Color(0.84, 0.37, 0.0, 1.0) if colorblind_mode else RED
	var mild_col := Color(0.34, 0.71, 0.91, 1.0) if colorblind_mode else CYAN
	var warm_col := Color(0.90, 0.62, 0.0, 1.0) if colorblind_mode else AMBER
	ci.draw_arc(tc, tr_r - 5.6, deg_to_rad(135.0), deg_to_rad(245.0), 16, warm_col, 3.4)
	ci.draw_arc(tc, tr_r - 5.6, deg_to_rad(245.0), deg_to_rad(335.0), 12, mild_col, 3.4)
	ci.draw_arc(tc, tr_r - 5.6, deg_to_rad(335.0), deg_to_rad(405.0), 10, hot_col, 3.4)
	for i in range(13):
		var ang := deg_to_rad(135.0 + float(i) * 22.5)
		var inner := tr_r - (9.8 if i % 2 == 0 else 7.4)
		ci.draw_line(tc + Vector2(cos(ang), sin(ang)) * inner, tc + Vector2(cos(ang), sin(ang)) * (tr_r - 2.6), SNOW if i % 2 == 0 else Color(0.62, 0.70, 0.78), 1.5 if i % 2 == 0 else 1.0)
	ci.draw_arc(tc, tr_r - 2.6, deg_to_rad(202.0), deg_to_rad(292.0), 14, Color(0.92, 0.97, 1.0, 0.18), 2.4)

	ci.draw_rect(Rect2(76, 19, 120, 52), FACE_DARK)
	ci.draw_rect(Rect2(76, 19, 120, 52), Color(0.26, 0.32, 0.38, 0.95), false, 1.6)
	ci.draw_line(Vector2(77, 20), Vector2(195, 20), Color(0, 0, 0, 0.9), 1.6)

	var dc := Vector2(240, 45)
	var dr := 36.0
	ci.draw_circle(dc + Vector2(1.5, 3.5), dr + 6.5, Color(0, 0, 0, 0.68))
	ci.draw_circle(dc, dr + 6.0, Color(0.06, 0.07, 0.09, 1.0))
	ci.draw_circle(dc, dr + 4.8, BRASS_LO)
	ci.draw_circle(dc, dr + 2.8, BRASS)
	ci.draw_arc(dc, dr + 2.8, deg_to_rad(195.0), deg_to_rad(328.0), 26, BRASS_HI, 2.2)
	ci.draw_circle(dc, dr - 1.2, Color(0.06, 0.10, 0.19, 1.0))

	var day_pts := PackedVector2Array([dc])
	for i in range(19):
		var a := -PI * 0.5 + (float(i) / 18.0) * PI
		day_pts.append(dc + Vector2(cos(a), sin(a)) * (dr - 1.4))
	ci.draw_colored_polygon(day_pts, Color(0.74, 0.48, 0.15, 0.97))

	for hi in range(24):
		var ha := -PI * 0.5 + float(hi) * (TAU / 24.0)
		var r_in := dr - (6.8 if hi % 6 == 0 else (4.8 if hi % 2 == 0 else 3.4))
		ci.draw_line(dc + Vector2(cos(ha), sin(ha)) * r_in, dc + Vector2(cos(ha), sin(ha)) * (dr - 1.8), BRASS_HI if hi % 6 == 0 else Color(0.95, 0.88, 0.72, 0.55), 1.4 if hi % 6 == 0 else 0.9)

	var sc := dc + Vector2(14.0, 0.0)
	ci.draw_circle(sc, 5.4, Color(1.0, 0.88, 0.42, 1.0))
	for ri in range(8):
		var ra := float(ri) * (TAU / 8.0)
		ci.draw_line(sc + Vector2(cos(ra), sin(ra)) * 6.8, sc + Vector2(cos(ra), sin(ra)) * 9.8, Color(1.0, 0.90, 0.50, 0.94), 1.4)
	var mc := dc + Vector2(-14.5, 0.0)
	ci.draw_circle(mc, 6.4, Color(0.88, 0.94, 1.0, 1.0))
	ci.draw_circle(mc + Vector2(3.0, -2.0), 5.3, Color(0.06, 0.10, 0.19, 1.0))
	ci.draw_circle(dc + Vector2(-11.0, -16.0), 1.3, SNOW)
	ci.draw_circle(dc + Vector2(-20.0, 11.0), 1.1, SNOW)
	ci.draw_circle(dc + Vector2(-9.5, 16.5), 1.0, CYAN)
	for i in range(8):
		var a := float(i) * (TAU / 8.0)
		_draw_rivet_on(ci, dc + Vector2(cos(a), sin(a)) * (dr + 2.2), 1.9, true)
	ci.draw_arc(dc, dr - 4.2, deg_to_rad(202.0), deg_to_rad(290.0), 18, Color(0.95, 0.99, 1.0, 0.20), 2.8)


func _draw() -> void:
	if not _chrome_baked:
		_draw_static_chrome(self)

	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font

	# Phase 1: Single batched triangle array (thermal cells, speed buttons, LED, blizzard frames,
	# missing-forecast slashes, thermometer needle/pivot, clock hand/pivot)
	var pts := PackedVector2Array()
	var cols := PackedColorArray()
	var cb_hot := Color(0.84, 0.37, 0.0, 1.0) if colorblind_mode else RED
	var cb_mild := Color(0.34, 0.71, 0.91, 1.0) if colorblind_mode else CYAN
	var cb_warm := Color(0.90, 0.62, 0.0, 1.0) if colorblind_mode else AMBER
	var cold_norm := clampf((-_display_temp - 5.0) / 60.0, 0.0, 1.0)
	var lit_cells := int(roundf((1.0 - cold_norm) * 10.0))
	for si in range(10):
		var sx := 84.0 + float(si) * 10.5
		var cell_col := Color(0.11, 0.14, 0.18, 1.0)
		if si < maxi(1, lit_cells):
			cell_col = cb_hot if si < 2 else (cb_mild if si < 5 else cb_warm)
		_append_quad(pts, cols, Rect2(sx, 48, 8.5, 6.2), cell_col)

	for sr in _speed_rects:
		var code := int(sr["code"])
		var r: Rect2 = sr["rect"]
		var active := (code == _active_speed)
		var hovered := (code == _hover_spd_code)
		var s_bg := Color(0.28, 0.19, 0.08, 0.98) if active else (Color(0.20, 0.26, 0.32, 0.98) if hovered else Color(0.13, 0.16, 0.20, 0.98))
		var s_bd := AMBER if active else (CYAN if hovered else Color(0.30, 0.35, 0.42, 1.0))
		_append_framed_box(pts, cols, r, s_bg, s_bd, 1.0, 2.0)

	var led_x_by_code := {0: 329.0, 1: 363.0, 2: 397.0, 4: 431.0}
	if led_x_by_code.has(_active_speed):
		var lx: float = led_x_by_code[_active_speed]
		var led_col := AMBER if _active_speed > 0 else Color(1.0, 0.42, 0.24)
		_append_quad(pts, cols, Rect2(lx + 1, 61, 29, 5.0), Color(led_col.r, led_col.g, led_col.b, 0.24))
		_append_quad(pts, cols, Rect2(lx + 4, 62, 23, 3.0), led_col)

	var slot_count := mini(4, forecast_temps.size())
	var s_w := 284.0 / 4.0
	for si in range(4):
		var sx := 98.0 + float(si) * s_w
		if si >= slot_count:
			_append_line_quad(pts, cols, Vector2(sx + 10, 114), Vector2(sx + 22, 98), 1.4, Color(0.32, 0.38, 0.46, 0.42))
			_append_line_quad(pts, cols, Vector2(sx + 20, 114), Vector2(sx + 32, 98), 1.4, Color(0.32, 0.38, 0.46, 0.42))
		elif forecast_temps[si] <= -35.0:
			var f_bg := Color(0.36, 0.16, 0.0, 0.46) if colorblind_mode else Color(0.42, 0.08, 0.06, 0.42)
			var f_bd := Color(0.84, 0.37, 0.0, 0.92) if colorblind_mode else Color(0.95, 0.28, 0.20, 0.88)
			_append_framed_box(pts, cols, Rect2(sx + 2, 91, s_w - 4, 29), f_bg, f_bd, 1.3, 1.3)

	var tc := Vector2(40, 45)
	var tr_r := 26.0
	var nang := deg_to_rad(135.0 + cold_norm * 270.0)
	var n_dir := Vector2(cos(nang), sin(nang))
	_append_line_quad(pts, cols, tc - n_dir * 4.8 + Vector2(1, 1.2), tc + n_dir * (tr_r - 5.8) + Vector2(1, 1.2), 3.0, Color(0, 0, 0, 0.7))
	_append_line_quad(pts, cols, tc - n_dir * 4.8, tc + n_dir * (tr_r - 5.8), 2.6, cb_hot if cold_norm > 0.55 else cb_warm)
	_append_disc(pts, cols, tc, 4.6, 12, BRASS)
	_append_disc(pts, cols, tc, 2.2, 8, BRASS_HI)

	var dc := Vector2(240, 45)
	var dr := 36.0
	var hang := -PI * 0.5 + clampf(day_progress, 0.0, 1.0) * TAU
	var h_dir := Vector2(cos(hang), sin(hang))
	var h_perp := Vector2(-h_dir.y, h_dir.x)
	pts.append(dc - h_dir * 7.5 + h_perp * 1.4 + Vector2(1, 1.6))
	pts.append(dc + h_dir * (dr - 5.2) + Vector2(1, 1.6))
	pts.append(dc - h_dir * 7.5 - h_perp * 1.4 + Vector2(1, 1.6))
	for _k in range(3): cols.append(Color(0, 0, 0, 0.6))
	pts.append(dc - h_dir * 7.5 + h_perp * 2.0)
	pts.append(dc + h_dir * (dr - 5.0))
	pts.append(dc - h_dir * 7.5 - h_perp * 2.0)
	for _k in range(3): cols.append(SNOW)
	_append_disc(pts, cols, dc, 5.4, 12, BRASS_HI)
	_append_disc(pts, cols, dc, 2.5, 8, AMBER if is_day else CYAN)

	if pts.size() >= 3:
		var idx := PackedInt32Array()
		idx.resize(pts.size())
		for ii in range(pts.size()):
			idx[ii] = ii
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), idx, pts, cols)

	# Phase 2: All forecast HudAtlas icons in 1 texture draw call
	for si in range(slot_count):
		var sx := 98.0 + float(si) * s_w
		var tval := forecast_temps[si]
		var icon_name := "ico_wx_snow.png"
		if tval <= -45.0:
			icon_name = "ico_wx_whiteout.png"
		elif tval <= -35.0:
			icon_name = "ico_wx_blizzard.png"
		elif tval <= -25.0:
			icon_name = "ico_wx_wind.png"
		var wtex: Texture2D = _wx_icons.get(icon_name, null)
		if wtex != null:
			draw_texture_rect(wtex, Rect2(sx + 7, 94, 24, 24), false)

	# Phase 3: All strings batched with single font atlas into 1 draw call
	for sr in _speed_rects:
		var code := int(sr["code"])
		var r: Rect2 = sr["rect"]
		var active := (code == _active_speed)
		var fcol := Color(1.0, 0.88, 0.56) if active else Color(0.84, 0.90, 0.95)
		draw_string(f_bold, Vector2(r.position.x, r.position.y + (22.0 if code > 0 else 21.0)), String(sr["label"]), HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 13 if code > 0 else 11, fcol)

	for si in range(4):
		var sx := 98.0 + float(si) * s_w
		if si >= slot_count:
			draw_string(f_bold, Vector2(sx + 33, 111), "--°", HORIZONTAL_ALIGNMENT_LEFT, 30, 13, Color(0.46, 0.54, 0.62, 0.58))
		else:
			var tval := forecast_temps[si]
			var is_blizz := tval <= -35.0
			var is_cold := tval <= -25.0
			var tc_col := (Color(0.84, 0.37, 0.0) if colorblind_mode else Color(1.0, 0.46, 0.36)) if is_blizz else (cb_mild if is_cold else SNOW)
			draw_string(f_bold, Vector2(sx + 33, 112), "%d°" % int(roundf(tval)), HORIZONTAL_ALIGNMENT_LEFT, 36, 15, tc_col)

	var tcol := (Color(0.84, 0.37, 0.0) if colorblind_mode else Color(1.0, 0.36, 0.28)) if temp_c <= -45.0 else (CYAN if temp_c <= -30.0 else SNOW)
	draw_string(f_bold, Vector2(78, 43), "%d°C" % int(roundf(temp_c)), HORIZONTAL_ALIGNMENT_CENTER, 116, 29, tcol)
	var pause_alpha := 0.65 + 0.35 * sin(_pulse_t * 5.0)
	var st_col := Color(AMBER.r, AMBER.g, AMBER.b, pause_alpha) if is_paused else Color(0.76, 0.84, 0.91)
	var status_txt := "%s · %s" % [tr("UI_PAUSED"), clock_text] if is_paused else clock_text
	draw_string(f_bold, Vector2(78, 66), status_txt, HORIZONTAL_ALIGNMENT_CENTER, 116, 12, st_col)
