extends Control

## Analog 1940s mechanical temperature gauge & 2x12h shift dial widget (docs/concepts/07-hud-mockup.jpg).

var temp_c: float = -18.0
var is_day: bool = true
var day_progress: float = 0.25 # 0..1 within 24h cycle
var climate_tier: int = 1
var is_paused: bool = false
var forecast_temps: PackedFloat32Array = PackedFloat32Array([-20.0, -28.0, -34.0, -45.0])

const GUNMETAL := Color(0.14, 0.16, 0.19, 0.96)
const BEZEL := Color(0.42, 0.47, 0.53, 1.0)
const BEZEL_HI := Color(0.68, 0.74, 0.80, 1.0)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const RED := Color(0.851, 0.220, 0.161, 1.0)
const SNOW := Color(0.89, 0.93, 0.97, 1.0)


func _ready() -> void:
	custom_minimum_size = Vector2(216, 62)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func update_state(p_temp: float, p_is_day: bool, p_progress: float, p_tier: int, p_paused: bool, p_forecast: PackedFloat32Array) -> void:
	temp_c = p_temp
	is_day = p_is_day
	day_progress = p_progress
	climate_tier = p_tier
	is_paused = p_paused
	if p_forecast.size() > 0:
		forecast_temps = p_forecast
	queue_redraw()


func _draw() -> void:
	# 1. Left Circular Analog Pressure/Thermometer Dial
	var tc := Vector2(31, 31)
	var tr_r := 25.0
	draw_circle(tc, tr_r + 3.0, Color(0.06, 0.08, 0.10, 1.0))
	draw_circle(tc, tr_r + 1.0, BEZEL)
	draw_circle(tc, tr_r - 2.0, GUNMETAL)
	# Color arc scale (-5°C amber/safe -> -60°C cyan/critical)
	draw_arc(tc, tr_r - 6.0, deg_to_rad(135.0), deg_to_rad(250.0), 16, AMBER, 3.0)
	draw_arc(tc, tr_r - 6.0, deg_to_rad(250.0), deg_to_rad(335.0), 12, CYAN, 3.0)
	draw_arc(tc, tr_r - 6.0, deg_to_rad(335.0), deg_to_rad(405.0), 10, RED, 3.0)
	# Tick marks
	for i in range(9):
		var ang := deg_to_rad(135.0 + float(i) * 33.75)
		var p0 := tc + Vector2(cos(ang), sin(ang)) * (tr_r - 9.0)
		var p1 := tc + Vector2(cos(ang), sin(ang)) * (tr_r - 3.0)
		draw_line(p0, p1, SNOW, 1.4)
	# Needle maps temp (-5C -> left/135deg, -65C -> right/405deg)
	var cold_norm := clampf((-temp_c - 5.0) / 60.0, 0.0, 1.0)
	var nang := deg_to_rad(135.0 + cold_norm * 270.0)
	draw_line(tc, tc + Vector2(cos(nang), sin(nang)) * (tr_r - 7.0), RED if cold_norm > 0.65 else AMBER, 2.4)
	draw_circle(tc, 3.5, BEZEL_HI)

	# 2. Digital Temperature Readout & Thermal Bar
	var tcol := RED if temp_c <= -45.0 else (CYAN if temp_c <= -30.0 else SNOW)
	var fnt := ThemeDB.fallback_font
	draw_string(fnt, Vector2(64, 30), "%d°C" % int(roundf(temp_c)), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, tcol)
	# Thermal bar track
	draw_rect(Rect2(64, 38, 68, 7), Color(0.08, 0.10, 0.12, 1.0))
	var bar_col := RED if temp_c <= -45.0 else (CYAN if temp_c <= -28.0 else AMBER)
	draw_rect(Rect2(65, 39, maxf(6.0, 66.0 * (1.0 - cold_norm)), 5), bar_col)
	draw_rect(Rect2(64, 38, 68, 7), BEZEL, false, 1.0)
	var status_txt := "PAUSED" if is_paused else ("TIER %d" % climate_tier)
	draw_string(fnt, Vector2(64, 56), status_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, AMBER if is_paused else Color(0.70, 0.78, 0.86))

	# 3. Right Circular Mechanical 2x12h Day/Night Sun/Moon Dial
	var dc := Vector2(174, 31)
	var dr := 26.0
	draw_circle(dc, dr + 3.0, Color(0.06, 0.08, 0.10, 1.0))
	draw_circle(dc, dr + 1.0, BEZEL)
	# Upper/right half Day (warm amber sky), lower/left half Night (deep slate blue)
	draw_circle(dc, dr - 2.0, Color(0.09, 0.14, 0.22, 1.0))
	var pts := PackedVector2Array()
	pts.append(dc)
	for i in range(17):
		var a := -PI * 0.5 + (float(i) / 16.0) * PI
		pts.append(dc + Vector2(cos(a), sin(a)) * (dr - 2.0))
	draw_colored_polygon(pts, Color(0.68, 0.45, 0.16, 0.90))
	# Rotating shift pointer hand
	var hang := -PI * 0.5 + clampf(day_progress, 0.0, 1.0) * TAU
	var tip := dc + Vector2(cos(hang), sin(hang)) * (dr - 5.0)
	draw_line(dc, tip, SNOW, 2.5)
	draw_circle(dc, 4.0, AMBER if is_day else CYAN)
	draw_arc(dc, dr - 2.0, 0.0, TAU, 28, BEZEL_HI, 1.3)
	# Tiny cardinal rivet ticks
	for i in range(4):
		var a := float(i) * PI * 0.5
		draw_circle(dc + Vector2(cos(a), sin(a)) * (dr - 1.0), 1.5, SNOW)
