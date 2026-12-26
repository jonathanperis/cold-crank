extends Control

## Top-Center Unified Brutalist Climate Instrument Pod.
## Single continuous riveted steel chassis (480x128) seamlessly framing:
##   1. Smoothly damped analog thermometer dial
##   2. Recessed smoked-glass digital readout + 10-segment thermal bar + clock
##   3. Protruding antique-brass 2x12h Sun/Moon horological medallion
##   4. Integrated right steel switch bay hosting [▶] [||] [1x] [2x] [4x]
##   5. Suspended 48h weather forecast tray bolted below via twin hanger brackets

signal speed_selected(spd: int)
signal pause_toggled()
signal play_pressed()

var temp_c: float = -18.0
var _display_temp: float = -18.0
var is_day: bool = true
var day_progress: float = 0.25
var climate_tier: int = 1
var is_paused: bool = false
var clock_text: String = "D1 06:00"
var forecast_temps: PackedFloat32Array = PackedFloat32Array([-20.0, -28.0, -34.0, -45.0])
var _active_speed: int = 1
var _bold_font: Font = null
var _semi_font: Font = null
var _wx_icons: Dictionary = {}
var _speed_btns: Dictionary = {}
var _speed_led_rects: Array[Rect2] = []
var _pulse_t: float = 0.0
var speed_bay: HBoxContainer = null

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
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf"):
		_bold_font = load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-SemiBold.ttf"):
		_semi_font = load("res://assets/fonts/BarlowCondensed-SemiBold.ttf") as Font
	for name_f: String in ["ico_wx_snow.png", "ico_wx_wind.png", "ico_wx_blizzard.png", "ico_wx_whiteout.png"]:
		var p: String = "res://assets/ui/" + name_f
		if ResourceLoader.exists(p):
			_wx_icons[name_f] = load(p) as Texture2D

	_build_speed_bay()


func _make_bay_btn_sb(bg: Color, border: Color, top_hi: Color) -> StyleBoxFlat:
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


func _build_speed_bay() -> void:
	speed_bay = HBoxContainer.new()
	speed_bay.position = Vector2(292, 26)
	speed_bay.size = Vector2(174, 38)
	speed_bay.alignment = BoxContainer.ALIGNMENT_CENTER
	speed_bay.add_theme_constant_override("separation", 3)
	speed_bay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(speed_bay)

	var specs := [
		["play", "▶", -1],
		["pause", "||", 0],
		["1x", "1x", 1],
		["2x", "2x", 2],
		["4x", "4x", 4],
	]
	for sp in specs:
		var btn := Button.new()
		btn.text = sp[1]
		btn.custom_minimum_size = Vector2(31, 34)
		if _bold_font != null:
			btn.add_theme_font_override("font", _bold_font)
		btn.add_theme_font_size_override("font_size", 13 if sp[2] > 0 else 11)
		btn.add_theme_stylebox_override("normal", _make_bay_btn_sb(Color(0.14, 0.17, 0.21, 0.98), Color(0.32, 0.37, 0.44, 1.0), BEZEL_HI))
		btn.add_theme_stylebox_override("hover", _make_bay_btn_sb(Color(0.20, 0.26, 0.32, 0.98), CYAN, CYAN))
		btn.add_theme_stylebox_override("pressed", _make_bay_btn_sb(Color(0.32, 0.22, 0.10, 0.98), AMBER, AMBER))
		btn.add_theme_color_override("font_color", SNOW)
		btn.focus_mode = Control.FOCUS_NONE
		var code: int = sp[2]
		if code == -1:
			btn.pressed.connect(func(): play_pressed.emit())
		elif code == 0:
			btn.pressed.connect(func(): pause_toggled.emit())
		else:
			btn.pressed.connect(func(): speed_selected.emit(code))
		speed_bay.add_child(btn)
		if code >= 0:
			_speed_btns[code] = btn
	_refresh_speed_styles()


func set_active_speed(spd: int) -> void:
	_active_speed = spd
	is_paused = (spd == 0)
	_refresh_speed_styles()
	queue_redraw()


func _refresh_speed_styles() -> void:
	for code in _speed_btns.keys():
		var btn: Button = _speed_btns[code]
		var active: bool = (code == _active_speed)
		if active:
			btn.add_theme_stylebox_override("normal", _make_bay_btn_sb(Color(0.28, 0.19, 0.08, 0.98), AMBER, AMBER))
			btn.add_theme_color_override("font_color", Color(1.0, 0.88, 0.56))
		else:
			btn.add_theme_stylebox_override("normal", _make_bay_btn_sb(Color(0.13, 0.16, 0.20, 0.98), Color(0.30, 0.35, 0.42, 1.0), BEZEL_HI))
			btn.add_theme_color_override("font_color", Color(0.84, 0.90, 0.95))


func get_speed_buttons() -> Dictionary:
	return _speed_btns


func _process(delta: float) -> void:
	_pulse_t += delta
	var prev := _display_temp
	_display_temp = lerpf(_display_temp, temp_c, clampf(delta * 4.5, 0.0, 1.0))
	if absf(_display_temp - prev) > 0.04 or is_paused:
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


func _draw_rivet(p: Vector2, r: float = 2.6, brass: bool = false) -> void:
	draw_circle(p + Vector2(0.6, 1.0), r + 0.6, Color(0, 0, 0, 0.72))
	draw_circle(p, r, BRASS_LO if brass else Color(0.24, 0.29, 0.35, 1.0))
	draw_circle(p + Vector2(-r * 0.25, -r * 0.25), r * 0.48, BRASS_HI if brass else BEZEL_HI)


func _draw() -> void:
	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font
	var f_semi: Font = _semi_font if _semi_font != null else f_bold

	# Twin short steel hanger brackets connecting main chassis down to suspended forecast tray
	for bx in [168.0, 312.0]:
		draw_rect(Rect2(bx - 5, 76, 10, 16), Color(0.08, 0.10, 0.12, 1.0))
		draw_rect(Rect2(bx - 3, 76, 6, 16), Color(0.24, 0.29, 0.35, 1.0))
		_draw_rivet(Vector2(bx, 82), 1.8)

	# 5. Suspended 48h Weather Forecast Tray (x=86..394, y=88..124)
	var tray_poly := PackedVector2Array([
		Vector2(86, 88), Vector2(394, 88), Vector2(382, 124), Vector2(98, 124),
	])
	var tray_sh := PackedVector2Array()
	for p in tray_poly:
		tray_sh.append(p + Vector2(1, 3))
	draw_colored_polygon(tray_sh, Color(0, 0, 0, 0.56))
	draw_colored_polygon(tray_poly, GUNMETAL)
	var tray_closed := PackedVector2Array()
	tray_closed.append_array(tray_poly)
	tray_closed.append(tray_poly[0])
	draw_polyline(tray_closed, Color(0.02, 0.03, 0.04, 1.0), 2.2)
	draw_line(Vector2(90, 90), Vector2(390, 90), BEZEL_HI * Color(1, 1, 1, 0.55), 1.2)

	var slot_count := mini(4, forecast_temps.size())
	var s_w := 284.0 / 4.0
	for si in range(4):
		var sx := 98.0 + float(si) * s_w
		if si > 0:
			draw_line(Vector2(sx, 93), Vector2(sx, 119), Color(0.28, 0.34, 0.42, 0.85), 1.0)
		if si >= slot_count:
			draw_line(Vector2(sx + 10, 114), Vector2(sx + 22, 98), Color(0.32, 0.38, 0.46, 0.42), 1.4)
			draw_line(Vector2(sx + 20, 114), Vector2(sx + 32, 98), Color(0.32, 0.38, 0.46, 0.42), 1.4)
			draw_string(f_semi, Vector2(sx + 33, 111), "--°", HORIZONTAL_ALIGNMENT_LEFT, 30, 13, Color(0.46, 0.54, 0.62, 0.58))
			continue
		var tval := forecast_temps[si]
		var is_blizz := tval <= -35.0
		var is_cold := tval <= -25.0
		if is_blizz:
			draw_rect(Rect2(sx + 2, 91, s_w - 4, 29), Color(0.42, 0.08, 0.06, 0.42))
			draw_rect(Rect2(sx + 2, 91, s_w - 4, 29), Color(0.95, 0.28, 0.20, 0.88), false, 1.3)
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
		var tc_col := Color(1.0, 0.46, 0.36) if is_blizz else (CYAN if is_cold else SNOW)
		draw_string(f_bold, Vector2(sx + 33, 112), "%d°" % int(roundf(tval)), HORIZONTAL_ALIGNMENT_LEFT, 36, 15, tc_col)

	# 1. Single Seamless Main Steel Instrument Wing Plate (x=6..474, y=12..78)
	var wing_pts := PackedVector2Array([
		Vector2(14, 12), Vector2(466, 12), Vector2(474, 20),
		Vector2(474, 70), Vector2(466, 78),
		Vector2(14, 78), Vector2(6, 70), Vector2(6, 20),
	])
	var wing_sh := PackedVector2Array()
	for p in wing_pts:
		wing_sh.append(p + Vector2(2, 4))
	draw_colored_polygon(wing_sh, Color(0, 0, 0, 0.58))
	draw_colored_polygon(wing_pts, GUNMETAL)
	draw_rect(Rect2(10, 15, 460, 22), STEEL_TOP)
	draw_rect(Rect2(10, 37, 460, 38), STEEL_MID)
	var wing_closed := PackedVector2Array()
	wing_closed.append_array(wing_pts)
	wing_closed.append(wing_pts[0])
	draw_polyline(wing_closed, Color(0.02, 0.03, 0.04, 1.0), 2.5)
	draw_line(Vector2(16, 14), Vector2(464, 14), BEZEL_HI * Color(1, 1, 1, 0.72), 1.5)
	draw_line(Vector2(16, 76), Vector2(464, 76), BEZEL_DARK, 1.6)
	for rp in [Vector2(15, 21), Vector2(15, 69), Vector2(465, 21), Vector2(465, 69)]:
		_draw_rivet(rp, 2.3)

	# Recessed right switch bay framing [▶] [||] [1x] [2x] [4x]
	draw_rect(Rect2(286, 22, 178, 46), FACE_DARK)
	draw_rect(Rect2(286, 22, 178, 46), Color(0.28, 0.34, 0.42, 0.9), false, 1.2)
	draw_line(Vector2(287, 23), Vector2(463, 23), Color(0, 0, 0, 0.9), 1.5)
	# Active glowing amber LED strip under selected speed button inside bay
	var led_x_by_code := {0: 329.0, 1: 363.0, 2: 397.0, 4: 431.0}
	if led_x_by_code.has(_active_speed):
		var lx: float = led_x_by_code[_active_speed]
		var led_col := AMBER if _active_speed > 0 else Color(1.0, 0.42, 0.24)
		draw_rect(Rect2(lx + 4, 62, 23, 3.0), led_col)
		draw_rect(Rect2(lx + 1, 61, 29, 5.0), Color(led_col.r, led_col.g, led_col.b, 0.24))

	# 2. Left Circular Heavy Beveled Analog Thermometer Dial (cx=40, cy=45, r=26)
	var tc := Vector2(40, 45)
	var tr_r := 26.0
	draw_circle(tc + Vector2(1, 2), tr_r + 5.0, Color(0, 0, 0, 0.62))
	draw_circle(tc, tr_r + 4.4, BEZEL_DARK)
	draw_arc(tc, tr_r + 3.0, 0.0, TAU, 40, BEZEL, 2.4)
	draw_arc(tc, tr_r + 3.4, deg_to_rad(198.0), deg_to_rad(322.0), 18, BEZEL_HI, 1.6)
	draw_circle(tc, tr_r + 0.4, FACE_DARK)
	draw_circle(tc, tr_r - 1.2, GUNMETAL)
	draw_arc(tc, tr_r - 5.6, deg_to_rad(135.0), deg_to_rad(245.0), 16, AMBER, 3.4)
	draw_arc(tc, tr_r - 5.6, deg_to_rad(245.0), deg_to_rad(335.0), 12, CYAN, 3.4)
	draw_arc(tc, tr_r - 5.6, deg_to_rad(335.0), deg_to_rad(405.0), 10, RED, 3.4)
	for i in range(13):
		var ang := deg_to_rad(135.0 + float(i) * 22.5)
		var inner := tr_r - (9.8 if i % 2 == 0 else 7.4)
		draw_line(tc + Vector2(cos(ang), sin(ang)) * inner, tc + Vector2(cos(ang), sin(ang)) * (tr_r - 2.6), SNOW if i % 2 == 0 else Color(0.62, 0.70, 0.78), 1.5 if i % 2 == 0 else 1.0)
	var cold_norm := clampf((-_display_temp - 5.0) / 60.0, 0.0, 1.0)
	var nang := deg_to_rad(135.0 + cold_norm * 270.0)
	var n_dir := Vector2(cos(nang), sin(nang))
	draw_line(tc - n_dir * 4.8 + Vector2(1, 1.2), tc + n_dir * (tr_r - 5.8) + Vector2(1, 1.2), Color(0, 0, 0, 0.7), 3.0)
	draw_line(tc - n_dir * 4.8, tc + n_dir * (tr_r - 5.8), RED if cold_norm > 0.55 else AMBER, 2.6)
	draw_circle(tc, 4.6, BRASS)
	draw_circle(tc, 2.2, BRASS_HI)
	draw_arc(tc, tr_r - 2.6, deg_to_rad(202.0), deg_to_rad(292.0), 14, Color(0.92, 0.97, 1.0, 0.18), 2.4)

	# 3. Recessed Smoked-Glass Digital Readout + 10-Segment Bar + Clock (x=76..196, y=19..71)
	var tcol := Color(1.0, 0.36, 0.28) if temp_c <= -45.0 else (CYAN if temp_c <= -30.0 else SNOW)
	draw_rect(Rect2(76, 19, 120, 52), FACE_DARK)
	draw_rect(Rect2(76, 19, 120, 52), Color(0.26, 0.32, 0.38, 0.95), false, 1.6)
	draw_line(Vector2(77, 20), Vector2(195, 20), Color(0, 0, 0, 0.9), 1.6)
	draw_string(f_bold, Vector2(78, 43), "%d°C" % int(roundf(temp_c)), HORIZONTAL_ALIGNMENT_CENTER, 116, 29, tcol)
	var lit_cells := int(roundf((1.0 - cold_norm) * 10.0))
	for si in range(10):
		var sx := 84.0 + float(si) * 10.5
		var cell_col := Color(0.11, 0.14, 0.18, 1.0)
		if si < maxi(1, lit_cells):
			cell_col = RED if si < 2 else (CYAN if si < 5 else AMBER)
		draw_rect(Rect2(sx, 48, 8.5, 6.2), cell_col)
		draw_rect(Rect2(sx, 48, 8.5, 6.2), Color(0.02, 0.03, 0.04, 0.8), false, 0.8)
	var pause_alpha := 0.65 + 0.35 * sin(_pulse_t * 5.0)
	var st_col := Color(AMBER.r, AMBER.g, AMBER.b, pause_alpha) if is_paused else Color(0.76, 0.84, 0.91)
	var status_txt := "PAUSED · %s" % clock_text if is_paused else clock_text
	draw_string(f_semi, Vector2(78, 66), status_txt, HORIZONTAL_ALIGNMENT_CENTER, 116, 11, st_col)

	# 4. Protruding Antique-Brass 2x12h Sun/Moon Horological Medallion (cx=240, cy=45, r=36)
	var dc := Vector2(240, 45)
	var dr := 36.0
	draw_circle(dc + Vector2(1.5, 3.5), dr + 6.5, Color(0, 0, 0, 0.68))
	draw_circle(dc, dr + 6.0, Color(0.06, 0.07, 0.09, 1.0))
	draw_circle(dc, dr + 4.8, BRASS_LO)
	draw_circle(dc, dr + 2.8, BRASS)
	draw_arc(dc, dr + 2.8, deg_to_rad(195.0), deg_to_rad(328.0), 26, BRASS_HI, 2.2)
	draw_circle(dc, dr - 1.2, Color(0.06, 0.10, 0.19, 1.0))

	# Golden ochre day half (+X) over starry indigo night half (-X)
	var day_pts := PackedVector2Array([dc])
	for i in range(19):
		var a := -PI * 0.5 + (float(i) / 18.0) * PI
		day_pts.append(dc + Vector2(cos(a), sin(a)) * (dr - 1.4))
	draw_colored_polygon(day_pts, Color(0.74, 0.48, 0.15, 0.97))

	# 24 engraved horological hour graduations around inner bezel
	for hi in range(24):
		var ha := -PI * 0.5 + float(hi) * (TAU / 24.0)
		var r_in := dr - (6.8 if hi % 6 == 0 else (4.8 if hi % 2 == 0 else 3.4))
		draw_line(dc + Vector2(cos(ha), sin(ha)) * r_in, dc + Vector2(cos(ha), sin(ha)) * (dr - 1.8), BRASS_HI if hi % 6 == 0 else Color(0.95, 0.88, 0.72, 0.55), 1.4 if hi % 6 == 0 else 0.9)

	# Radiant engraved sun (day) & crisp crescent moon + stars (night)
	var sc := dc + Vector2(14.0, 0.0)
	draw_circle(sc, 5.4, Color(1.0, 0.88, 0.42, 1.0))
	for ri in range(8):
		var ra := float(ri) * (TAU / 8.0)
		draw_line(sc + Vector2(cos(ra), sin(ra)) * 6.8, sc + Vector2(cos(ra), sin(ra)) * 9.8, Color(1.0, 0.90, 0.50, 0.94), 1.4)
	var mc := dc + Vector2(-14.5, 0.0)
	draw_circle(mc, 6.4, Color(0.88, 0.94, 1.0, 1.0))
	draw_circle(mc + Vector2(3.0, -2.0), 5.3, Color(0.06, 0.10, 0.19, 1.0))
	draw_circle(dc + Vector2(-11.0, -16.0), 1.3, SNOW)
	draw_circle(dc + Vector2(-20.0, 11.0), 1.1, SNOW)
	draw_circle(dc + Vector2(-9.5, 16.5), 1.0, CYAN)

	# Tapered counterweighted brass-rimmed clock hand
	var hang := -PI * 0.5 + clampf(day_progress, 0.0, 1.0) * TAU
	var h_dir := Vector2(cos(hang), sin(hang))
	var h_perp := Vector2(-h_dir.y, h_dir.x)
	var hand_sh := PackedVector2Array([
		dc - h_dir * 7.5 + h_perp * 1.4 + Vector2(1, 1.6),
		dc + h_dir * (dr - 5.2) + Vector2(1, 1.6),
		dc - h_dir * 7.5 - h_perp * 1.4 + Vector2(1, 1.6),
	])
	draw_colored_polygon(hand_sh, Color(0, 0, 0, 0.6))
	var hand_poly := PackedVector2Array([
		dc - h_dir * 7.5 + h_perp * 2.0,
		dc + h_dir * (dr - 5.0),
		dc - h_dir * 7.5 - h_perp * 2.0,
	])
	draw_colored_polygon(hand_poly, SNOW)
	draw_circle(dc, 5.4, BRASS_HI)
	draw_circle(dc, 2.5, AMBER if is_day else CYAN)

	# 8 domed brass bolts around outer knurled ring + curved watch-glass glare arc
	for i in range(8):
		var a := float(i) * (TAU / 8.0)
		_draw_rivet(dc + Vector2(cos(a), sin(a)) * (dr + 2.2), 1.9, true)
	draw_arc(dc, dr - 4.2, deg_to_rad(202.0), deg_to_rad(290.0), 18, Color(0.95, 0.99, 1.0, 0.20), 2.8)
