extends Control

## Top-Left Unified L-Shaped Battleship Steel Resource & Workforce Console.
## Single continuous riveted gunmetal chassis with welded COLD CRANK nameplate,
## 6 recessed resource cells (with semantic mint/coral trend arrows), 4 workforce
## cells, and a live 8-segment backlit Morale gauge bar.

var _bold_font: Font = null
var _semi_font: Font = null
var _icons: Dictionary = {}

# Current values cached for crisp single-pass _draw()
var _res_vals := ["0", "0", "0", "0", "0", "0"]
var _res_trends := [0, 0, 0, 0, 0, 0] # -1=down, 0=flat, +1=up
var _wrk_vals := ["0", "0", "0", "0"]
var _morale_pct: float = 75.0
var _morale_text: String = "75%"
var _pulse_t: float = 0.0

# Legacy-compatible text mirrors for diagnostics/tooltips
var res_labels: Dictionary = {}

const STEEL_DARK := Color(0.068, 0.084, 0.104, 0.97)
const STEEL_BODY := Color(0.112, 0.134, 0.162, 0.97)
const STEEL_TOP := Color(0.172, 0.202, 0.238, 0.98)
const CAVITY := Color(0.042, 0.052, 0.066, 0.98)
const RIM_LO := Color(0.024, 0.030, 0.038, 1.0)
const RIM_MID := Color(0.36, 0.42, 0.49, 1.0)
const RIM_HI := Color(0.76, 0.84, 0.92, 0.92)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const MINT := Color(0.36, 0.88, 0.66, 1.0)
const CORAL := Color(0.94, 0.39, 0.28, 1.0)
const SNOW := Color(0.91, 0.95, 0.98, 1.0)
const MUTED := Color(0.64, 0.72, 0.80, 1.0)

const RES_KEYS := ["dsl", "add", "stl", "chm", "fd", "am"]
const RES_ICON_FILES := [
	"ico_diesel_common.png",
	"ico_diesel_additive.png",
	"ico_steel.png",
	"ico_chemicals.png",
	"ico_food.png",
	"ico_ammo.png",
]
const WRK_KEYS := ["w", "e", "d", "s"]
const WRK_ICON_FILES := [
	"ico_worker.png",
	"ico_engineer.png",
	"ico_driver.png",
	"ico_soldier.png",
]


func _ready() -> void:
	custom_minimum_size = Vector2(382, 100)
	size = Vector2(382, 100)
	mouse_filter = Control.MOUSE_FILTER_PASS
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf"):
		_bold_font = load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-SemiBold.ttf"):
		_semi_font = load("res://assets/fonts/BarlowCondensed-SemiBold.ttf") as Font
	for f: String in RES_ICON_FILES + WRK_ICON_FILES + ["ico_morale.png"]:
		var p: String = "res://assets/ui/" + f
		if ResourceLoader.exists(p):
			_icons[f] = load(p) as Texture2D


func _trend_dir(v: float) -> int:
	if v > 0.5:
		return 1
	if v < -0.5:
		return -1
	return 0


func update_telemetry(eco: PackedFloat32Array, p_tooltip: String = "") -> void:
	if not p_tooltip.is_empty():
		tooltip_text = p_tooltip
	if eco.size() < 19:
		return
	var add_tot: float = eco[3] + (eco[24] if eco.size() >= 25 else 0.0)
	var chm: float = eco[19] if eco.size() >= 25 else 0.0
	var chm_tr: int = _trend_dir(eco[20]) if eco.size() >= 25 else 0
	var am: float = eco[25] if eco.size() >= 31 else 0.0
	var am_tr: int = _trend_dir(eco[26]) if eco.size() >= 31 else 0

	_res_vals = [
		"%.0f" % eco[2],
		"%.0f" % add_tot,
		"%.0f" % eco[0],
		"%.0f" % chm,
		"%.0f" % eco[5],
		"%.0f" % am,
	]
	_res_trends = [
		_trend_dir(eco[17]),
		0,
		_trend_dir(eco[16]),
		chm_tr,
		_trend_dir(eco[18]),
		am_tr,
	]
	_wrk_vals = [
		"%d" % int(eco[7]),
		"%d" % int(eco[8]),
		"%d" % int(eco[9]),
		"%d" % int(eco[10]),
	]
	_morale_pct = clampf(eco[6], 0.0, 100.0)
	_morale_text = "%.0f%%" % _morale_pct
	queue_redraw()


func _draw_rivet(p: Vector2, r: float = 2.6) -> void:
	draw_circle(p + Vector2(0.6, 1.0), r + 0.6, Color(0, 0, 0, 0.72))
	draw_circle(p, r, Color(0.28, 0.33, 0.39, 1.0))
	draw_circle(p + Vector2(-r * 0.25, -r * 0.25), r * 0.45, Color(0.84, 0.90, 0.96, 0.92))


func _draw() -> void:
	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font
	var f_semi: Font = _semi_font if _semi_font != null else f_bold

	# Single continuous L-shaped battleship steel silhouette (382px wide — zero overlap with center climate pod!)
	var hull_poly := PackedVector2Array([
		Vector2(14, 2), Vector2(154, 2), Vector2(164, 20),
		Vector2(372, 20), Vector2(380, 28),
		Vector2(380, 56), Vector2(372, 64),
		Vector2(344, 64), Vector2(326, 98),
		Vector2(10, 98), Vector2(2, 90),
		Vector2(2, 28), Vector2(10, 20),
	])
	var sh_poly := PackedVector2Array()
	for pt in hull_poly:
		sh_poly.append(pt + Vector2(2, 4))
	draw_colored_polygon(sh_poly, Color(0.0, 0.0, 0.0, 0.56))
	draw_colored_polygon(hull_poly, STEEL_DARK)

	# Upper specular gradient plate (seamless bevel across nameplate + upper + stepped decks)
	draw_rect(Rect2(6, 23, 368, 18), STEEL_TOP)
	draw_rect(Rect2(6, 41, 368, 20), STEEL_BODY)
	var lower_fill := PackedVector2Array([
		Vector2(6, 61), Vector2(341, 61), Vector2(324, 94), Vector2(6, 94),
	])
	draw_colored_polygon(lower_fill, STEEL_DARK.lerp(STEEL_BODY, 0.45))

	# Recessed dark-slate cavities for the 2 telemetry decks
	draw_rect(Rect2(10, 25, 360, 34), CAVITY)
	draw_rect(Rect2(10, 25, 360, 34), Color(0.24, 0.29, 0.35, 0.9), false, 1.0)
	draw_line(Vector2(11, 26), Vector2(369, 26), Color(0, 0, 0, 0.85), 1.4)

	var lower_cav := PackedVector2Array([
		Vector2(10, 64), Vector2(332, 64), Vector2(318, 92), Vector2(10, 92),
	])
	draw_colored_polygon(lower_cav, CAVITY)
	draw_polyline(PackedVector2Array([lower_cav[0], lower_cav[1], lower_cav[2], lower_cav[3], lower_cav[0]]), Color(0.24, 0.29, 0.35, 0.9), 1.0)

	# Crisp outer bevel & frost-kissed top edge sheen
	var closed := PackedVector2Array()
	closed.append_array(hull_poly)
	closed.append(hull_poly[0])
	draw_polyline(closed, RIM_LO, 2.6)
	var inner_hi := PackedVector2Array([Vector2(16, 4), Vector2(152, 4), Vector2(163, 22), Vector2(370, 22)])
	draw_polyline(inner_hi, RIM_HI * Color(1, 1, 1, 0.72), 1.4)
	draw_line(Vector2(343, 64), Vector2(326, 97), RIM_MID, 1.4)

	# Welded COLD CRANK nameplate text + twin brass rivets
	draw_rect(Rect2(20, 6, 130, 14), Color(0.06, 0.075, 0.095, 0.92))
	draw_string(f_bold, Vector2(20, 17), "COLD CRANK", HORIZONTAL_ALIGNMENT_CENTER, 130, 13, AMBER)
	_draw_rivet(Vector2(16, 13), 2.1)
	_draw_rivet(Vector2(152, 13), 2.1)
	_draw_rivet(Vector2(372, 27), 2.1)
	_draw_rivet(Vector2(372, 56), 2.1)
	_draw_rivet(Vector2(10, 90), 2.1)
	_draw_rivet(Vector2(320, 90), 2.1)

	# Upper Deck: 6 compact recessed resource cells (dsl, add, stl, chm, fd, am)
	var cell_w := 360.0 / 6.0
	for i in range(6):
		var cx := 10.0 + float(i) * cell_w
		if i > 0:
			draw_line(Vector2(cx, 29), Vector2(cx, 55), Color(0.24, 0.29, 0.36, 0.78), 1.0)
		var tex: Texture2D = _icons.get(RES_ICON_FILES[i], null)
		if tex != null:
			draw_texture_rect(tex, Rect2(cx + 3, 33, 18, 18), false)
		var v_str: String = _res_vals[i]
		draw_string(f_bold, Vector2(cx + 22, 47), v_str, HORIZONTAL_ALIGNMENT_LEFT, 30, 15, SNOW)
		var tr_dir: int = _res_trends[i]
		if tr_dir != 0:
			var t_col := MINT if tr_dir > 0 else CORAL
			var tx := cx + cell_w - 6.5
			var ty := 42.0
			var arrow := PackedVector2Array([
				Vector2(tx, ty - 3.6 * tr_dir),
				Vector2(tx - 3.4, ty + 2.6 * tr_dir),
				Vector2(tx + 3.4, ty + 2.6 * tr_dir),
			])
			draw_colored_polygon(arrow, t_col)

	# Lower Stepped Deck: 4 Workforce cells + Hairline Divider + Live 8-Segment Morale Gauge
	var w_cell := 52.0
	for i in range(4):
		var wx := 10.0 + float(i) * w_cell
		if i > 0:
			draw_line(Vector2(wx, 68), Vector2(wx, 88), Color(0.22, 0.27, 0.34, 0.72), 1.0)
		var wtex: Texture2D = _icons.get(WRK_ICON_FILES[i], null)
		if wtex != null:
			draw_texture_rect(wtex, Rect2(wx + 5, 69, 18, 18), false)
		draw_string(f_bold, Vector2(wx + 25, 83), _wrk_vals[i], HORIZONTAL_ALIGNMENT_LEFT, 26, 15, SNOW)

	# Live Morale Gauge Cell (x=220..320)
	draw_line(Vector2(218, 67), Vector2(218, 89), Color(0.38, 0.44, 0.52, 0.90), 1.3)
	var m_tex: Texture2D = _icons.get("ico_morale.png", null)
	if m_tex != null:
		draw_texture_rect(m_tex, Rect2(223, 69, 18, 18), false)
	var m_col := MINT if _morale_pct >= 75.0 else (AMBER if _morale_pct >= 55.0 else CORAL)
	var lit_segs := int(roundf(clampf(_morale_pct / 100.0, 0.0, 1.0) * 8.0))
	for si in range(8):
		var sx := 244.0 + float(si) * 6.0
		var active := si < lit_segs
		var sc := m_col if active else Color(0.11, 0.14, 0.18, 1.0)
		draw_rect(Rect2(sx, 74, 4.6, 8.5), sc)
		draw_rect(Rect2(sx, 74, 4.6, 8.5), Color(0.02, 0.03, 0.04, 0.8), false, 0.7)
	draw_string(f_semi, Vector2(293, 83), _morale_text, HORIZONTAL_ALIGNMENT_LEFT, 30, 13, m_col)
