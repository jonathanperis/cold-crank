extends Control

## Heavy 1940s riveted analog temperature dial & oversized brass-bezel 2x12h Sun/Moon wheel (docs/concepts/07-hud-mockup.jpg).

var temp_c: float = -18.0
var is_day: bool = true
var day_progress: float = 0.25 # 0..1 within 24h cycle
var climate_tier: int = 1
var is_paused: bool = false
var clock_text: String = "D1 06:00"
var forecast_temps: PackedFloat32Array = PackedFloat32Array([-20.0, -28.0, -34.0, -45.0])
var _bold_font: Font = null

const GUNMETAL := Color(0.09, 0.11, 0.135, 0.98)
const FACE_DARK := Color(0.055, 0.068, 0.085, 1.0)
const BEZEL_DARK := Color(0.20, 0.23, 0.27, 1.0)
const BEZEL := Color(0.46, 0.51, 0.57, 1.0)
const BEZEL_HI := Color(0.76, 0.82, 0.88, 1.0)
const BRASS := Color(0.76, 0.59, 0.29, 1.0)
const BRASS_HI := Color(0.95, 0.80, 0.48, 1.0)
const BRASS_LO := Color(0.38, 0.27, 0.12, 1.0)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const RED := Color(0.86, 0.22, 0.15, 1.0)
const SNOW := Color(0.91, 0.95, 0.98, 1.0)


func _ready() -> void:
	custom_minimum_size = Vector2(268, 72)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf"):
		_bold_font = load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font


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


func _draw() -> void:
	var fnt: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font

	# 1. Left Circular Heavy Beveled Analog Thermometer Dial (r=28)
	var tc := Vector2(36, 36)
	var tr_r := 28.0
	draw_circle(tc + Vector2(1, 2), tr_r + 5.0, Color(0.0, 0.0, 0.0, 0.55))
	draw_circle(tc, tr_r + 4.5, BEZEL_DARK)
	draw_arc(tc, tr_r + 3.0, 0.0, TAU, 36, BEZEL, 2.2)
	draw_arc(tc, tr_r + 3.5, deg_to_rad(200.0), deg_to_rad(320.0), 16, BEZEL_HI, 1.4)
	draw_circle(tc, tr_r + 0.5, FACE_DARK)
	draw_circle(tc, tr_r - 1.0, GUNMETAL)
	# Color danger arc (-5°C amber -> -35°C cyan -> -65°C red)
	draw_arc(tc, tr_r - 6.5, deg_to_rad(135.0), deg_to_rad(245.0), 16, AMBER, 3.5)
	draw_arc(tc, tr_r - 6.5, deg_to_rad(245.0), deg_to_rad(335.0), 12, CYAN, 3.5)
	draw_arc(tc, tr_r - 6.5, deg_to_rad(335.0), deg_to_rad(405.0), 10, RED, 3.5)
	# Major & minor graduation ticks
	for i in range(13):
		var ang := deg_to_rad(135.0 + float(i) * 22.5)
		var inner := tr_r - (10.5 if i % 2 == 0 else 8.0)
		var p0 := tc + Vector2(cos(ang), sin(ang)) * inner
		var p1 := tc + Vector2(cos(ang), sin(ang)) * (tr_r - 3.0)
		draw_line(p0, p1, SNOW if i % 2 == 0 else Color(0.62, 0.68, 0.75), 1.6 if i % 2 == 0 else 1.0)
	# Needle maps temp (-5C -> left/135deg, -65C -> right/405deg)
	var cold_norm := clampf((-temp_c - 5.0) / 60.0, 0.0, 1.0)
	var nang := deg_to_rad(135.0 + cold_norm * 270.0)
	var n_dir := Vector2(cos(nang), sin(nang))
	draw_line(tc - n_dir * 5.0 + Vector2(1, 1), tc + n_dir * (tr_r - 6.0) + Vector2(1, 1), Color(0, 0, 0, 0.6), 3.0)
	draw_line(tc - n_dir * 5.0, tc + n_dir * (tr_r - 6.0), RED if cold_norm > 0.55 else AMBER, 2.6)
	draw_circle(tc, 4.5, BEZEL)
	draw_circle(tc, 2.2, BEZEL_HI)
	# Subtle curved glass highlight arc
	draw_arc(tc, tr_r - 3.0, deg_to_rad(205.0), deg_to_rad(290.0), 14, Color(0.92, 0.96, 1.0, 0.16), 2.5)

	# 2. Center Stencil Temperature Readout + Segmented Thermal Bar + Clean Clock Status (NO FPS!)
	var tcol := RED if temp_c <= -45.0 else (CYAN if temp_c <= -30.0 else SNOW)
	draw_rect(Rect2(72, 10, 114, 52), Color(0.05, 0.06, 0.075, 0.92))
	draw_rect(Rect2(72, 10, 114, 52), BEZEL_DARK, false, 2.0)
	draw_line(Vector2(73, 11), Vector2(185, 11), Color(0.0, 0.0, 0.0, 0.7), 1.0)
	draw_string(fnt, Vector2(78, 34), "%d°C" % int(roundf(temp_c)), HORIZONTAL_ALIGNMENT_CENTER, 102, 28, tcol)
	# Segmented thermal gauge bar (10 cells)
	var bx := 79.0
	var lit_cells := int(roundf((1.0 - cold_norm) * 10.0))
	for si in range(10):
		var sx := bx + float(si) * 10.0
		var cell_col := Color(0.11, 0.13, 0.16, 1.0)
		if si < maxi(1, lit_cells):
			cell_col = RED if si < 2 else (CYAN if si < 5 else AMBER)
		draw_rect(Rect2(sx, 39, 8.0, 7.0), cell_col)
		draw_rect(Rect2(sx, 39, 8.0, 7.0), Color(0.02, 0.03, 0.04, 0.7), false, 0.8)
	var status_txt := "PAUSED · %s" % clock_text if is_paused else clock_text
	draw_string(fnt, Vector2(75, 59), status_txt, HORIZONTAL_ALIGNMENT_CENTER, 108, 12, AMBER if is_paused else Color(0.76, 0.83, 0.90))

	# 3. Right Oversized Brass-Rimmed 2x12h Sun/Moon Shift Wheel (r=32)
	var dc := Vector2(226, 36)
	var dr := 30.0
	draw_circle(dc + Vector2(1, 2), dr + 5.5, Color(0.0, 0.0, 0.0, 0.6))
	draw_circle(dc, dr + 5.0, BRASS_LO)
	draw_circle(dc, dr + 3.0, BRASS)
	draw_arc(dc, dr + 3.0, deg_to_rad(195.0), deg_to_rad(325.0), 18, BRASS_HI, 1.8)
	# Deep navy night disk
	draw_circle(dc, dr - 1.5, Color(0.07, 0.11, 0.20, 1.0))
	# Warm golden day semicircle (right half)
	var pts := PackedVector2Array()
	pts.append(dc)
	for i in range(17):
		var a := -PI * 0.5 + (float(i) / 16.0) * PI
		pts.append(dc + Vector2(cos(a), sin(a)) * (dr - 1.5))
	draw_colored_polygon(pts, Color(0.72, 0.48, 0.15, 0.96))
	# Sun icon with crisp rays on day half
	var sc := dc + Vector2(12.5, 0.0)
	draw_circle(sc, 4.6, Color(1.0, 0.84, 0.36, 1.0))
	for ri in range(8):
		var ra := float(ri) * (TAU / 8.0)
		draw_line(sc + Vector2(cos(ra), sin(ra)) * 5.8, sc + Vector2(cos(ra), sin(ra)) * 8.2, Color(1.0, 0.86, 0.44, 0.9), 1.3)
	# Crescent moon + tiny stars on night half
	var mc := dc + Vector2(-12.5, 0.0)
	draw_circle(mc, 5.4, Color(0.84, 0.91, 0.98, 1.0))
	draw_circle(mc + Vector2(2.6, -1.6), 4.6, Color(0.07, 0.11, 0.20, 1.0))
	draw_circle(dc + Vector2(-10.0, -13.0), 1.1, SNOW)
	draw_circle(dc + Vector2(-17.0, 10.0), 1.0, SNOW)
	draw_circle(dc + Vector2(-8.0, 14.0), 0.9, CYAN)
	# Rotating shift pointer hand
	var hang := -PI * 0.5 + clampf(day_progress, 0.0, 1.0) * TAU
	var h_dir := Vector2(cos(hang), sin(hang))
	draw_line(dc - h_dir * 4.0 + Vector2(1, 1), dc + h_dir * (dr - 4.0) + Vector2(1, 1), Color(0, 0, 0, 0.6), 3.0)
	draw_line(dc - h_dir * 4.0, dc + h_dir * (dr - 4.0), SNOW, 2.4)
	draw_circle(dc, 4.5, BRASS_HI)
	draw_circle(dc, 2.2, AMBER if is_day else CYAN)
	draw_arc(dc, dr - 1.5, 0.0, TAU, 36, BRASS_LO, 1.5)
	# 4 cardinal brass bezel rivets
	for i in range(4):
		var a := float(i) * PI * 0.5
		var rp := dc + Vector2(cos(a), sin(a)) * (dr + 1.5)
		draw_circle(rp + Vector2(0.5, 0.8), 2.0, Color(0, 0, 0, 0.65))
		draw_circle(rp, 1.8, BRASS_HI)
	# Subtle curved glass highlight
	draw_arc(dc, dr - 3.5, deg_to_rad(205.0), deg_to_rad(290.0), 14, Color(0.95, 0.98, 1.0, 0.14), 2.5)
