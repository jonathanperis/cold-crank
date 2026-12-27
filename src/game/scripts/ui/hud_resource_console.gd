extends Control

## Top-Left Unified L-Shaped Battleship Steel Resource & Workforce Console.
## Static chassis, cavities, dividers, nameplate, and rivets baked once to SubViewport;
## icons drawn from the shared HudAtlas texture, trend arrows & morale cells batched.

var _bold_font: Font = null
var _semi_font: Font = null
var _icons: Dictionary = {}
var _chrome_baked: bool = false

var _res_vals := ["0", "0", "0", "0", "0", "0"]
var _res_trends := [0, 0, 0, 0, 0, 0]
var _wrk_vals := ["0", "0", "0", "0"]
var _morale_pct: float = 75.0
var _morale_text: String = "75%"
var colorblind_mode: bool = false
var _prev_add: float = -1.0
var _add_trend_cached: int = 0
var _add_trend_t: float = 0.0
var _last_eco: PackedFloat32Array = PackedFloat32Array()
var _last_extra_tip: String = ""
var res_labels: Dictionary = {}

const STEEL_DARK := Color(0.068, 0.084, 0.104, 0.97)
const STEEL_BODY := Color(0.112, 0.134, 0.162, 0.97)
const STEEL_TOP := Color(0.172, 0.202, 0.238, 0.98)
const CAVITY := Color(0.042, 0.052, 0.066, 0.98)
const RIM_LO := Color(0.024, 0.030, 0.038, 1.0)
const RIM_MID := Color(0.36, 0.42, 0.49, 1.0)
const RIM_HI := Color(0.76, 0.84, 0.92, 0.92)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const MINT := Color(0.36, 0.88, 0.66, 1.0)
const CORAL := Color(0.94, 0.39, 0.28, 1.0)
const SNOW := Color(0.91, 0.95, 0.98, 1.0)

const RES_ICON_FILES := [
	"ico_diesel_common.png",
	"ico_diesel_additive.png",
	"ico_steel.png",
	"ico_chemicals.png",
	"ico_food.png",
	"ico_ammo.png",
]
const WRK_ICON_FILES := [
	"ico_worker.png",
	"ico_engineer.png",
	"ico_driver.png",
	"ico_soldier.png",
]


func _ready() -> void:
	custom_minimum_size = Vector2(382, 100)
	size = Vector2(382, 100)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_bold_font = UiFonts.bold()
	_semi_font = UiFonts.semi()
	for f: String in RES_ICON_FILES + WRK_ICON_FILES + ["ico_morale.png"]:
		var tex := HudAtlas.get_icon(f)
		if tex != null:
			_icons[f] = tex
	_chrome_baked = HudAtlas.make_chrome_bake_layer(self, size, _draw_static_chrome) != null


func _trend_dir(v: float) -> int:
	if v > 0.5:
		return 1
	if v < -0.5:
		return -1
	return 0


func update_telemetry(eco: PackedFloat32Array, p_tooltip: String = "", sim_speed: int = 1) -> void:
	_last_extra_tip = p_tooltip
	if eco.size() < 19:
		return
	_last_eco = eco
	var add_tot: float = eco[3] # Show physical tank Additive Diesel only (zero phantom reserve pool)
	var chm: float = eco[19] if eco.size() >= 25 else 0.0
	var chm_tr: int = _trend_dir(eco[20]) if eco.size() >= 25 else 0
	var am: float = eco[25] if eco.size() >= 31 else 0.0
	var am_tr: int = _trend_dir(eco[26]) if eco.size() >= 31 else 0

	var now_s := float(Time.get_ticks_msec()) * 0.001
	if _prev_add < 0.0:
		_prev_add = add_tot
		_add_trend_t = now_s
	elif sim_speed > 0 and (now_s - _add_trend_t) >= 1.0:
		_add_trend_cached = _trend_dir(add_tot - _prev_add)
		_prev_add = add_tot
		_add_trend_t = now_s
	var add_tr := _add_trend_cached
	var next_res := ["%.0f" % eco[2], "%.0f" % add_tot, "%.0f" % eco[0], "%.0f" % chm, "%.0f" % eco[5], "%.0f" % am]
	var next_tr := [_trend_dir(eco[17]), add_tr, _trend_dir(eco[16]), chm_tr, _trend_dir(eco[18]), am_tr]
	var next_wrk := ["%d" % int(eco[7]), "%d" % int(eco[8]), "%d" % int(eco[9]), "%d" % int(eco[10])]
	var next_mor := clampf(eco[6], 0.0, 100.0)
	var next_mor_txt := "%.0f%%" % next_mor

	if next_res == _res_vals and next_tr == _res_trends and next_wrk == _wrk_vals and next_mor_txt == _morale_text:
		return
	_res_vals = next_res
	_res_trends = next_tr
	_wrk_vals = next_wrk
	_morale_pct = next_mor
	_morale_text = next_mor_txt
	queue_redraw()


func _get_tooltip(at_position: Vector2) -> String:
	if _last_eco.size() < 19:
		return _last_extra_tip
	var eco := _last_eco
	var add_tot: float = eco[3] # Show physical tank Additive Diesel only (zero phantom reserve pool)
	var chm: float = eco[19] if eco.size() >= 25 else 0.0
	var am: float = eco[25] if eco.size() >= 31 else 0.0
	var crude: float = eco[1]
	var raw_food: float = eco[4]
	if at_position.y >= 24.0 and at_position.y <= 60.0:
		var cell_w := 360.0 / 6.0
		var idx := clampi(int((at_position.x - 10.0) / cell_w), 0, 5)
		match idx:
			0: return tr("UI_TIP_RES_COMMON") % [eco[2], crude]
			1: return tr("UI_TIP_RES_ADDITIVE") % add_tot
			2: return tr("UI_TIP_RES_STEEL") % eco[0]
			3: return tr("UI_TIP_RES_CHEM") % chm
			4: return tr("UI_TIP_RES_FOOD") % [eco[5], raw_food]
			5: return tr("UI_TIP_RES_AMMO") % am
	if at_position.y > 60.0:
		if at_position.x < 218.0:
			var widx := clampi(int((at_position.x - 10.0) / 52.0), 0, 3)
			match widx:
				0: return tr("UI_TIP_WRK_W") % int(eco[7])
				1: return tr("UI_TIP_WRK_E") % int(eco[8])
				2: return tr("UI_TIP_WRK_D") % int(eco[9])
				3: return tr("UI_TIP_WRK_S") % int(eco[10])
		return "%s\n%s" % [tr("UI_TIP_MORALE") % _morale_pct, _last_extra_tip]
	return _last_extra_tip


static func _draw_rivet_on(ci: CanvasItem, p: Vector2, r: float = 2.6) -> void:
	ci.draw_circle(p + Vector2(0.6, 1.0), r + 0.6, Color(0, 0, 0, 0.72))
	ci.draw_circle(p, r, Color(0.28, 0.33, 0.39, 1.0))
	ci.draw_circle(p + Vector2(-r * 0.25, -r * 0.25), r * 0.45, Color(0.84, 0.90, 0.96, 0.92))


static func _append_quad(pts: PackedVector2Array, cols: PackedColorArray, rect: Rect2, col: Color) -> void:
	var tl := rect.position
	var tr := Vector2(rect.end.x, rect.position.y)
	var br := rect.end
	var bl := Vector2(rect.position.x, rect.end.y)
	pts.append(tl); pts.append(tr); pts.append(br)
	pts.append(tl); pts.append(br); pts.append(bl)
	for _k in range(6):
		cols.append(col)


func _draw_static_chrome(ci: CanvasItem) -> void:
	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font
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
	ci.draw_colored_polygon(sh_poly, Color(0.0, 0.0, 0.0, 0.56))
	ci.draw_colored_polygon(hull_poly, STEEL_DARK)

	ci.draw_rect(Rect2(6, 23, 368, 18), STEEL_TOP)
	ci.draw_rect(Rect2(6, 41, 368, 20), STEEL_BODY)
	ci.draw_colored_polygon(PackedVector2Array([
		Vector2(6, 61), Vector2(341, 61), Vector2(324, 94), Vector2(6, 94),
	]), STEEL_DARK.lerp(STEEL_BODY, 0.45))

	ci.draw_rect(Rect2(10, 25, 360, 34), CAVITY)
	ci.draw_rect(Rect2(10, 25, 360, 34), Color(0.24, 0.29, 0.35, 0.9), false, 1.0)
	ci.draw_line(Vector2(11, 26), Vector2(369, 26), Color(0, 0, 0, 0.85), 1.4)

	var lower_cav := PackedVector2Array([
		Vector2(10, 64), Vector2(332, 64), Vector2(318, 92), Vector2(10, 92),
	])
	ci.draw_colored_polygon(lower_cav, CAVITY)
	ci.draw_polyline(PackedVector2Array([lower_cav[0], lower_cav[1], lower_cav[2], lower_cav[3], lower_cav[0]]), Color(0.24, 0.29, 0.35, 0.9), 1.0)

	var closed := PackedVector2Array()
	closed.append_array(hull_poly)
	closed.append(hull_poly[0])
	ci.draw_polyline(closed, RIM_LO, 2.6)
	ci.draw_polyline(PackedVector2Array([Vector2(16, 4), Vector2(152, 4), Vector2(163, 22), Vector2(370, 22)]), RIM_HI * Color(1, 1, 1, 0.72), 1.4)
	ci.draw_line(Vector2(343, 64), Vector2(326, 97), RIM_MID, 1.4)

	ci.draw_rect(Rect2(20, 6, 130, 14), Color(0.06, 0.075, 0.095, 0.92))
	ci.draw_string(f_bold, Vector2(20, 17), "COLD CRANK", HORIZONTAL_ALIGNMENT_CENTER, 130, 13, AMBER)
	for rp in [Vector2(16, 13), Vector2(155, 10), Vector2(375, 24), Vector2(372, 56), Vector2(10, 90), Vector2(324, 92)]:
		_draw_rivet_on(ci, rp, 2.1)

	var cell_w := 360.0 / 6.0
	for i in range(1, 6):
		var cx := 10.0 + float(i) * cell_w
		ci.draw_line(Vector2(cx, 29), Vector2(cx, 55), Color(0.24, 0.29, 0.36, 0.78), 1.0)
	for i in range(1, 4):
		var wx := 10.0 + float(i) * 52.0
		ci.draw_line(Vector2(wx, 68), Vector2(wx, 88), Color(0.22, 0.27, 0.34, 0.72), 1.0)
	ci.draw_line(Vector2(218, 67), Vector2(218, 89), Color(0.38, 0.44, 0.52, 0.90), 1.3)


func _draw() -> void:
	if not _chrome_baked:
		_draw_static_chrome(self)

	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font
	var cell_w := 360.0 / 6.0

	# Phase 1: All atlas icons batched into 1 draw call
	for i in range(6):
		var cx := 10.0 + float(i) * cell_w
		var tex: Texture2D = _icons.get(RES_ICON_FILES[i], null)
		if tex != null:
			draw_texture_rect(tex, Rect2(cx + 3, 33, 18, 18), false)
	for i in range(4):
		var wx := 10.0 + float(i) * 52.0
		var wtex: Texture2D = _icons.get(WRK_ICON_FILES[i], null)
		if wtex != null:
			draw_texture_rect(wtex, Rect2(wx + 5, 69, 18, 18), false)
	var m_tex: Texture2D = _icons.get("ico_morale.png", null)
	if m_tex != null:
		draw_texture_rect(m_tex, Rect2(220, 69, 18, 18), false)

	# Phase 2: All trend triangles + morale bar cells in 1 triangle array call
	var pts := PackedVector2Array()
	var cols := PackedColorArray()
	var col_pos := Color(0.34, 0.71, 0.91) if colorblind_mode else MINT
	var col_neg := Color(0.84, 0.37, 0.0) if colorblind_mode else CORAL
	for i in range(6):
		var cx := 10.0 + float(i) * cell_w
		var tr_dir: int = _res_trends[i]
		if tr_dir != 0:
			var t_col := col_pos if tr_dir > 0 else col_neg
			var tx := cx + cell_w - 6.5
			var ty := 42.0
			pts.append(Vector2(tx, ty - 3.6 * tr_dir))
			pts.append(Vector2(tx - 3.4, ty + 2.6 * tr_dir))
			pts.append(Vector2(tx + 3.4, ty + 2.6 * tr_dir))
			cols.append(t_col); cols.append(t_col); cols.append(t_col)
	var col_mid := Color(0.94, 0.89, 0.26) if colorblind_mode else AMBER
	var m_col := col_pos if _morale_pct >= 75.0 else (col_mid if _morale_pct >= 55.0 else col_neg)
	var lit_segs := int(roundf(clampf(_morale_pct / 100.0, 0.0, 1.0) * 8.0))
	for si in range(8):
		var sx := 240.0 + float(si) * 5.6
		var sc := m_col if si < lit_segs else Color(0.11, 0.14, 0.18, 1.0)
		_append_quad(pts, cols, Rect2(sx, 74, 4.4, 8.5), sc)
	if pts.size() >= 3:
		var idx := PackedInt32Array()
		idx.resize(pts.size())
		for ii in range(pts.size()):
			idx[ii] = ii
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), idx, pts, cols)

	# Phase 3: All strings batched with single font atlas into 1 draw call
	for i in range(6):
		var cx := 10.0 + float(i) * cell_w
		draw_string(f_bold, Vector2(cx + 21, 47), _res_vals[i], HORIZONTAL_ALIGNMENT_LEFT, 33, 14, SNOW)
	for i in range(4):
		var wx := 10.0 + float(i) * 52.0
		draw_string(f_bold, Vector2(wx + 25, 83), _wrk_vals[i], HORIZONTAL_ALIGNMENT_LEFT, 26, 15, SNOW)
	draw_string(f_bold, Vector2(286, 83), _morale_text, HORIZONTAL_ALIGNMENT_LEFT, 34, 13, m_col)
