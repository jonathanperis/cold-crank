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
	custom_minimum_size = Vector2(280, 82)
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

	# Sculpted beveled steel wing plate spanning y=12..70 so oversized brass medallion BREAKS outside!
	var wing_pts := PackedVector2Array([
		Vector2(10, 12), Vector2(276, 12), Vector2(270, 70), Vector2(18, 70),
	])
	draw_colored_polygon(wing_pts, GUNMETAL)
	draw_polyline(PackedVector2Array([wing_pts[0], wing_pts[1], wing_pts[2], wing_pts[3], wing_pts[0]]), Color(0.03, 0.04, 0.05, 1.0), 2.5)
	draw_line(Vector2(12, 14), Vector2(274, 14), BEZEL_HI * Color(1, 1, 1, 0.65), 1.6)
	draw_line(Vector2(20, 68), Vector2(268, 68), BEZEL_DARK, 2.0)

	# 1. Left Circular Heavy Beveled Analog Thermometer Dial (r=25)
	var tc := Vector2(36, 41)
	var tr_r := 25.0
	draw_circle(tc + Vector2(1, 2), tr_r + 4.5, Color(0.0, 0.0, 0.0, 0.58))
	draw_circle(tc, tr_r + 4.0, BEZEL_DARK)
	draw_arc(tc, tr_r + 2.8, 0.0, TAU, 36, BEZEL, 2.2)
	draw_arc(tc, tr_r + 3.2, deg_to_rad(200.0), deg_to_rad(320.0), 16, BEZEL_HI, 1.5)
	draw_circle(tc, tr_r + 0.4, FACE_DARK)
	draw_circle(tc, tr_r - 1.0, GUNMETAL)
	# Color danger arc (-5°C amber -> -35°C cyan -> -65°C red)
	draw_arc(tc, tr_r - 5.5, deg_to_rad(135.0), deg_to_rad(245.0), 16, AMBER, 3.2)
	draw_arc(tc, tr_r - 5.5, deg_to_rad(245.0), deg_to_rad(335.0), 12, CYAN, 3.2)
	draw_arc(tc, tr_r - 5.5, deg_to_rad(335.0), deg_to_rad(405.0), 10, RED, 3.2)
	for i in range(13):
		var ang := deg_to_rad(135.0 + float(i) * 22.5)
		var inner := tr_r - (9.5 if i % 2 == 0 else 7.2)
		var p0 := tc + Vector2(cos(ang), sin(ang)) * inner
		var p1 := tc + Vector2(cos(ang), sin(ang)) * (tr_r - 2.6)
		draw_line(p0, p1, SNOW if i % 2 == 0 else Color(0.62, 0.68, 0.75), 1.5 if i % 2 == 0 else 1.0)
	var cold_norm := clampf((-temp_c - 5.0) / 60.0, 0.0, 1.0)
	var nang := deg_to_rad(135.0 + cold_norm * 270.0)
	var n_dir := Vector2(cos(nang), sin(nang))
	draw_line(tc - n_dir * 4.5 + Vector2(1, 1), tc + n_dir * (tr_r - 5.5) + Vector2(1, 1), Color(0, 0, 0, 0.65), 2.8)
	draw_line(tc - n_dir * 4.5, tc + n_dir * (tr_r - 5.5), RED if cold_norm > 0.55 else AMBER, 2.4)
	draw_circle(tc, 4.2, BEZEL)
	draw_circle(tc, 2.0, BEZEL_HI)
	draw_arc(tc, tr_r - 2.5, deg_to_rad(205.0), deg_to_rad(290.0), 14, Color(0.92, 0.96, 1.0, 0.16), 2.2)

	# 2. Center Recessed Enamel Readout + Segmented Thermal Bar + Clock
	var tcol := RED if temp_c <= -45.0 else (CYAN if temp_c <= -30.0 else SNOW)
	draw_rect(Rect2(68, 17, 118, 48), Color(0.045, 0.055, 0.07, 0.96))
	draw_rect(Rect2(68, 17, 118, 48), BEZEL_DARK, false, 2.0)
	draw_line(Vector2(69, 18), Vector2(185, 18), Color(0.0, 0.0, 0.0, 0.8), 1.5)
	draw_string(fnt, Vector2(73, 40), "%d°C" % int(roundf(temp_c)), HORIZONTAL_ALIGNMENT_CENTER, 108, 28, tcol)
	var bx := 77.0
	var lit_cells := int(roundf((1.0 - cold_norm) * 10.0))
	for si in range(10):
		var sx := bx + float(si) * 10.0
		var cell_col := Color(0.11, 0.13, 0.16, 1.0)
		if si < maxi(1, lit_cells):
			cell_col = RED if si < 2 else (CYAN if si < 5 else AMBER)
		draw_rect(Rect2(sx, 45, 8.0, 6.0), cell_col)
		draw_rect(Rect2(sx, 45, 8.0, 6.0), Color(0.02, 0.03, 0.04, 0.7), false, 0.8)
	var status_txt := "PAUSED · %s" % clock_text if is_paused else clock_text
	draw_string(fnt, Vector2(72, 62), status_txt, HORIZONTAL_ALIGNMENT_CENTER, 110, 11, AMBER if is_paused else Color(0.76, 0.83, 0.90))

	# 3. Oversized Brass-Rimmed Astronomical 2x12h Sun/Moon Medallion (r=34 — PROTRUDES ABOVE & BELOW BAR!)
	var dc := Vector2(232, 41)
	var dr := 34.0
	draw_circle(dc + Vector2(1, 3), dr + 7.0, Color(0.0, 0.0, 0.0, 0.65))
	draw_circle(dc, dr + 6.5, Color(0.09, 0.10, 0.12, 1.0))
	draw_circle(dc, dr + 5.0, BRASS_LO)
	draw_circle(dc, dr + 2.8, BRASS)
	draw_arc(dc, dr + 2.8, deg_to_rad(195.0), deg_to_rad(325.0), 22, BRASS_HI, 2.0)
	draw_circle(dc, dr - 1.5, Color(0.07, 0.11, 0.20, 1.0))
	var pts := PackedVector2Array()
	pts.append(dc)
	for i in range(17):
		var a := -PI * 0.5 + (float(i) / 16.0) * PI
		pts.append(dc + Vector2(cos(a), sin(a)) * (dr - 1.5))
	draw_colored_polygon(pts, Color(0.76, 0.50, 0.16, 0.96))
	var sc := dc + Vector2(14.0, 0.0)
	draw_circle(sc, 5.2, Color(1.0, 0.86, 0.38, 1.0))
	for ri in range(8):
		var ra := float(ri) * (TAU / 8.0)
		draw_line(sc + Vector2(cos(ra), sin(ra)) * 6.5, sc + Vector2(cos(ra), sin(ra)) * 9.2, Color(1.0, 0.88, 0.46, 0.92), 1.4)
	var mc := dc + Vector2(-14.0, 0.0)
	draw_circle(mc, 6.0, Color(0.86, 0.92, 0.99, 1.0))
	draw_circle(mc + Vector2(2.8, -1.8), 5.0, Color(0.07, 0.11, 0.20, 1.0))
	draw_circle(dc + Vector2(-11.0, -15.0), 1.2, SNOW)
	draw_circle(dc + Vector2(-19.0, 11.0), 1.1, SNOW)
	draw_circle(dc + Vector2(-9.0, 16.0), 1.0, CYAN)
	var hang := -PI * 0.5 + clampf(day_progress, 0.0, 1.0) * TAU
	var h_dir := Vector2(cos(hang), sin(hang))
	draw_line(dc - h_dir * 4.5 + Vector2(1, 1), dc + h_dir * (dr - 4.0) + Vector2(1, 1), Color(0, 0, 0, 0.65), 3.2)
	draw_line(dc - h_dir * 4.5, dc + h_dir * (dr - 4.0), SNOW, 2.5)
	draw_circle(dc, 5.0, BRASS_HI)
	draw_circle(dc, 2.4, AMBER if is_day else CYAN)
	draw_arc(dc, dr - 1.5, 0.0, TAU, 40, BRASS_LO, 1.6)
	for i in range(8):
		var a := float(i) * (TAU / 8.0)
		var rp := dc + Vector2(cos(a), sin(a)) * (dr + 1.8)
		draw_circle(rp + Vector2(0.5, 0.8), 2.1, Color(0, 0, 0, 0.65))
		draw_circle(rp, 1.7, BRASS_HI)
	draw_arc(dc, dr - 4.0, deg_to_rad(202.0), deg_to_rad(292.0), 16, Color(0.95, 0.98, 1.0, 0.16), 2.8)
