extends Control

## Bottom-Left Unified Armored Phosphor CRT Radar Cabinet + Fused F1-F5 Overlay Collar.
## Static cabinet/bezel/rings/ticks/scanlines baked once to a SubViewport chrome layer;
## dynamic sweep, blips, LEDs, and reticle batched via draw_primitive at 20 Hz.

signal pan_requested(world_pos: Vector2)
signal overlay_requested(mode: int)
signal ui_clicked()

var sweep_angle: float = 0.0
var radar_range: float = 96.0
var cam_world: Vector2 = Vector2.ZERO
var cam_yaw_rad: float = 0.55
var colorblind_mode: bool = false
var active_overlay: int = 0
var blips: PackedVector3Array = PackedVector3Array()
var _dragging: bool = false
var _drag_anchor_world: Vector2 = Vector2.ZERO
var _bold_font: Font = null
var _f_btns: Dictionary = {}
var _pulse_t: float = 0.0
var _redraw_accum: float = 0.0
var _chrome_baked: bool = false

var _f_sb_idle: StyleBoxFlat = null
var _f_sb_hover_by_mode: Dictionary = {}
var _f_sb_active_by_mode: Dictionary = {}

const CAB_DARK := Color(0.068, 0.082, 0.102, 0.98)
const CAB_PLATE := Color(0.145, 0.172, 0.208, 1.0)
const BEZEL_OUT := Color(0.24, 0.28, 0.33, 1.0)
const BEZEL_RIM := Color(0.56, 0.63, 0.70, 1.0)
const BEZEL_HI := Color(0.84, 0.90, 0.96, 1.0)
const BRASS := Color(0.80, 0.62, 0.30, 1.0)
const BG_CRT_CORE := Color(0.048, 0.165, 0.195, 1.0)
const BG_CRT_EDGE := Color(0.012, 0.044, 0.058, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const RED := Color(0.94, 0.24, 0.16, 1.0)
const EMERALD := Color(0.36, 0.88, 0.56, 1.0)
const ICE := Color(0.68, 0.88, 1.0, 1.0)

const OVERLAY_KEYS := {
	1: "UI_OVL_NAME_HEAT",
	2: "UI_OVL_NAME_DIESEL",
	3: "UI_OVL_NAME_SNOW",
	4: "UI_OVL_NAME_RADAR",
	5: "UI_OVL_NAME_DIST",
}
const OVERLAY_COLORS := {
	1: AMBER,
	2: CYAN,
	3: ICE,
	4: EMERALD,
	5: RED,
}
const OVERLAY_COLORS_CB := {
	1: Color(0.90, 0.62, 0.0, 1.0),   # Okabe-Ito orange
	2: Color(0.34, 0.71, 0.91, 1.0),  # Okabe-Ito sky blue
	3: Color(0.80, 0.86, 0.92, 1.0),  # high-contrast frost white
	4: Color(0.00, 0.62, 0.45, 1.0),  # Okabe-Ito bluish green
	5: Color(0.84, 0.37, 0.00, 1.0),  # Okabe-Ito vermilion
}


func _overlay_color(fm: int) -> Color:
	return OVERLAY_COLORS_CB[fm] if colorblind_mode else OVERLAY_COLORS[fm]


func _ready() -> void:
	custom_minimum_size = Vector2(212, 248)
	size = Vector2(212, 248)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_bold_font = UiFonts.bold()
	_cache_overlay_styleboxes()
	_build_overlay_collar()
	_chrome_baked = HudAtlas.make_chrome_bake_layer(self, size, _draw_static_chrome) != null


func _make_f_sb(bg: Color, border: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.border_width_top = 2
	sb.set_corner_radius_all(2)
	sb.content_margin_left = 1
	sb.content_margin_right = 1
	sb.content_margin_top = 2
	sb.content_margin_bottom = 3
	return sb


func _cache_overlay_styleboxes() -> void:
	_f_sb_idle = _make_f_sb(Color(0.11, 0.14, 0.18, 0.98), Color(0.28, 0.33, 0.40, 1.0))
	for fm in [1, 2, 3, 4, 5]:
		var col: Color = OVERLAY_COLORS[fm]
		_f_sb_hover_by_mode[fm] = _make_f_sb(col * Color(0.36, 0.36, 0.36, 0.98), col)
		_f_sb_active_by_mode[fm] = _make_f_sb(col * Color(0.28, 0.28, 0.28, 0.98), col)


func _build_overlay_collar() -> void:
	var row := HBoxContainer.new()
	row.position = Vector2(10, 6)
	row.size = Vector2(192, 32)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 3)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(row)

	var tips := {
		1: "UI_OVERLAY_HEAT",
		2: "UI_OVERLAY_DIESEL",
		3: "UI_OVERLAY_SNOW",
		4: "UI_OVERLAY_RADAR",
		5: "UI_OVERLAY_DIST",
	}
	for fm in [1, 2, 3, 4, 5]:
		var btn := Button.new()
		btn.text = "F%d" % fm
		btn.tooltip_text = tr(tips[fm])
		btn.custom_minimum_size = Vector2(36, 32)
		btn.focus_mode = Control.FOCUS_ALL
		var fsb := StyleBoxFlat.new()
		fsb.bg_color = Color(0.0, 0.0, 0.0, 0.0)
		fsb.border_color = AMBER
		fsb.set_border_width_all(2)
		fsb.set_corner_radius_all(3)
		btn.add_theme_stylebox_override("focus", fsb)
		if _bold_font != null:
			btn.add_theme_font_override("font", _bold_font)
		btn.add_theme_font_size_override("font_size", 12)
		var cap_mode: int = fm
		btn.pressed.connect(func():
			ui_clicked.emit()
			overlay_requested.emit(cap_mode)
		)
		row.add_child(btn)
		_f_btns[fm] = btn
	_refresh_overlay_btns()


func get_overlay_buttons() -> Dictionary:
	return _f_btns


func set_active_overlay(mode: int) -> void:
	active_overlay = mode
	_refresh_overlay_btns()
	queue_redraw()


func _refresh_overlay_btns() -> void:
	for fm in _f_btns.keys():
		var btn: Button = _f_btns[fm]
		var col: Color = _overlay_color(fm)
		if fm == active_overlay:
			var sb_a: StyleBoxFlat = _f_sb_active_by_mode[fm]
			sb_a.border_color = col
			sb_a.bg_color = col * Color(0.28, 0.28, 0.28, 0.98)
			btn.add_theme_stylebox_override("normal", sb_a)
			var sb_h: StyleBoxFlat = _f_sb_hover_by_mode[fm]
			sb_h.border_color = col
			btn.add_theme_stylebox_override("hover", sb_h)
			btn.add_theme_color_override("font_color", col.lightened(0.35))
		else:
			btn.add_theme_stylebox_override("normal", _f_sb_idle)
			var sb_h2: StyleBoxFlat = _f_sb_hover_by_mode[fm]
			sb_h2.border_color = col
			btn.add_theme_stylebox_override("hover", sb_h2)
			btn.add_theme_color_override("font_color", Color(0.80, 0.86, 0.92))


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_pulse_t += delta
	sweep_angle = fmod(sweep_angle + delta * 1.45, TAU)
	_redraw_accum += delta
	if _redraw_accum >= 0.05: # 20 Hz dynamic sweep/blip redraw
		_redraw_accum = 0.0
		queue_redraw()


func update_radar(p_cam_world: Vector2, p_blips: PackedVector3Array, p_overlay_mode: int = -1, p_yaw_rad: float = 0.55) -> void:
	cam_world = p_cam_world
	cam_yaw_rad = p_yaw_rad
	blips = p_blips
	if p_overlay_mode >= 0 and p_overlay_mode != active_overlay:
		active_overlay = p_overlay_mode
		_refresh_overlay_btns()


func _crt_center() -> Vector2:
	return Vector2(106.0, 142.0)


func _crt_radius() -> float:
	return 82.0


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		var in_scope: bool = event.position.distance_to(_crt_center()) <= _crt_radius() + 6.0
		_dragging = event.pressed and in_scope
		if _dragging:
			# World-anchored drag prevents exponential runaway pan when moving across the CRT scope.
			_drag_anchor_world = cam_world
			_emit_pan(event.position)
	elif event is InputEventMouseMotion and _dragging:
		_emit_pan(event.position)


func _emit_pan(local_pos: Vector2) -> void:
	var c := _crt_center()
	var rad := _crt_radius()
	var rel := (local_pos - c) / maxf(rad, 1.0)
	if rel.length() > 1.0:
		rel = rel.normalized()
	# Rotate screen-relative CRT vector by cam_yaw_rad so clicking matches rotated blips & camera forward.
	var cs := cos(-cam_yaw_rad)
	var sn := sin(-cam_yaw_rad)
	var world_rel := Vector2(rel.x * cs - rel.y * sn, rel.x * sn + rel.y * cs)
	pan_requested.emit(_drag_anchor_world + world_rel * radar_range)


static func _draw_rivet_on(ci: CanvasItem, p: Vector2, r: float = 2.8) -> void:
	ci.draw_circle(p + Vector2(0.7, 1.1), r + 0.5, Color(0, 0, 0, 0.72))
	ci.draw_circle(p, r, Color(0.32, 0.37, 0.44, 1.0))
	ci.draw_circle(p + Vector2(-r * 0.25, -r * 0.25), r * 0.45, BEZEL_HI)


static func _append_quad(pts: PackedVector2Array, cols: PackedColorArray, rect: Rect2, col: Color) -> void:
	var tl := rect.position
	var tr := Vector2(rect.end.x, rect.position.y)
	var br := rect.end
	var bl := Vector2(rect.position.x, rect.end.y)
	pts.append(tl); pts.append(tr); pts.append(br)
	pts.append(tl); pts.append(br); pts.append(bl)
	for _k in range(6):
		cols.append(col)


static func _append_diamond(pts: PackedVector2Array, cols: PackedColorArray, center: Vector2, r: float, col: Color) -> void:
	var top := center + Vector2(0.0, -r)
	var right := center + Vector2(r, 0.0)
	var bot := center + Vector2(0.0, r)
	var left := center + Vector2(-r, 0.0)
	pts.append(top); pts.append(right); pts.append(bot)
	pts.append(top); pts.append(bot); pts.append(left)
	for _k in range(6):
		cols.append(col)


func _draw_static_chrome(ci: CanvasItem) -> void:
	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font
	var c := _crt_center()
	var rad := _crt_radius()

	var ch := 12.0
	var cab_poly := PackedVector2Array([
		Vector2(ch, 0), Vector2(size.x - ch, 0),
		Vector2(size.x, ch), Vector2(size.x, size.y - ch),
		Vector2(size.x - ch, size.y), Vector2(ch, size.y),
		Vector2(0, size.y - ch), Vector2(0, ch),
	])
	var sh_poly := PackedVector2Array()
	for pt in cab_poly:
		sh_poly.append(pt + Vector2(2, 4))
	ci.draw_colored_polygon(sh_poly, Color(0, 0, 0, 0.58))
	ci.draw_colored_polygon(cab_poly, CAB_DARK)
	var closed := PackedVector2Array()
	closed.append_array(cab_poly)
	closed.append(cab_poly[0])
	ci.draw_polyline(closed, Color(0.02, 0.03, 0.04), 2.4)
	ci.draw_rect(Rect2(5, 5, size.x - 10, size.y - 10), CAB_PLATE, false, 1.8)
	ci.draw_line(Vector2(ch, 2), Vector2(size.x - ch, 2), BEZEL_HI * Color(1, 1, 1, 0.65), 1.4)
	ci.draw_line(Vector2(2, ch), Vector2(2, size.y - ch), BEZEL_RIM * Color(1, 1, 1, 0.55), 1.2)
	ci.draw_rect(Rect2(6, 40, size.x - 12, 6), Color(0.04, 0.05, 0.07, 1.0))
	ci.draw_line(Vector2(6, 46), Vector2(size.x - 6, 46), BEZEL_RIM * Color(1, 1, 1, 0.42), 1.0)

	for rp in [
		Vector2(16, 56), Vector2(size.x - 16, 56),
		Vector2(16, size.y - 16), Vector2(size.x - 16, size.y - 16),
		Vector2(106, 49),
		Vector2(10, 142), Vector2(size.x - 10, 142),
	]:
		_draw_rivet_on(ci, rp, 2.7)

	ci.draw_circle(c, rad + 9.0, Color(0.02, 0.03, 0.04, 1.0))
	ci.draw_circle(c, rad + 6.4, BEZEL_OUT)
	ci.draw_arc(c, rad + 5.2, deg_to_rad(195.0), deg_to_rad(325.0), 34, BEZEL_HI, 1.9)
	ci.draw_circle(c, rad + 2.0, Color(0.015, 0.04, 0.055, 1.0))

	ci.draw_circle(c, rad, BG_CRT_EDGE)
	for gi in range(7):
		var gf := 1.0 - float(gi) * 0.13
		ci.draw_circle(c, rad * gf, BG_CRT_EDGE.lerp(BG_CRT_CORE, float(gi) / 6.0))

	for ti in range(36):
		var ta := float(ti) * (TAU / 36.0)
		var major := (ti % 9 == 0)
		var t_in := rad - (6.8 if major else (4.0 if ti % 3 == 0 else 2.2))
		var tcol := BRASS if major else Color(CYAN.r, CYAN.g, CYAN.b, 0.48 if ti % 3 == 0 else 0.22)
		ci.draw_line(c + Vector2(cos(ta), sin(ta)) * t_in, c + Vector2(cos(ta), sin(ta)) * rad, tcol, 1.5 if major else 0.9)
	for f in [0.33, 0.66, 1.0]:
		ci.draw_arc(c, rad * f, 0.0, TAU, 52, Color(CYAN.r, CYAN.g, CYAN.b, 0.26 if f < 1.0 else 0.68), 1.2)
	ci.draw_line(c - Vector2(rad, 0), c + Vector2(rad, 0), Color(CYAN.r, CYAN.g, CYAN.b, 0.20), 0.9)
	ci.draw_line(c - Vector2(0, rad), c + Vector2(0, rad), Color(CYAN.r, CYAN.g, CYAN.b, 0.20), 0.9)

	var scan_y := -rad + 2.0
	while scan_y < rad:
		var span_s := sqrt(maxf(0.0, rad * rad - scan_y * scan_y))
		ci.draw_line(c + Vector2(-span_s, scan_y), c + Vector2(span_s, scan_y), Color(0.0, 0.025, 0.035, 0.15), 1.0)
		scan_y += 3.0

	ci.draw_arc(c, rad - 4.0, deg_to_rad(202.0), deg_to_rad(282.0), 18, Color(0.92, 0.98, 1.0, 0.18), 3.2)


func _draw() -> void:
	if not _chrome_baked:
		_draw_static_chrome(self)

	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font
	var c := _crt_center()
	var rad := _crt_radius()

	# Batch 1: F1-F5 collar LEDs + 20-wedge sweep + all radar blips in a single draw_primitive call
	var pts := PackedVector2Array()
	var cols := PackedColorArray()

	for i in range(5):
		var fm := i + 1
		var lx := 28.0 + float(i) * 39.0
		var col: Color = _overlay_color(fm)
		var is_on := (fm == active_overlay)
		if is_on:
			_append_quad(pts, cols, Rect2(lx - 12, 40.5, 24, 5.0), Color(col.r, col.g, col.b, 0.25))
		_append_quad(pts, cols, Rect2(lx - 10, 41.5, 20, 3.0), col if is_on else col * Color(0.35, 0.35, 0.35, 0.65))

	var wedges := 20
	var trail_rad := 0.92
	for wi in range(wedges):
		var f0 := float(wi) / float(wedges)
		var f1 := float(wi + 1) / float(wedges)
		var a0 := sweep_angle - trail_rad * (1.0 - f0)
		var a1 := sweep_angle - trail_rad * (1.0 - f1)
		var wc := Color(0.28, 0.89, 0.96, 0.01 + f1 * f1 * 0.26)
		pts.append(c)
		pts.append(c + Vector2(cos(a0), sin(a0)) * rad)
		pts.append(c + Vector2(cos(a1), sin(a1)) * rad)
		cols.append(wc); cols.append(wc); cols.append(wc)

	var hpulse := 0.72 + 0.28 * sin(_pulse_t * 6.0)
	var cy_cos := cos(cam_yaw_rad)
	var cy_sin := sin(cam_yaw_rad)
	for b in blips:
		var rel_w := (Vector2(b.x, b.y) - cam_world) / radar_range
		var rel := Vector2(rel_w.x * cy_cos - rel_w.y * cy_sin, rel_w.x * cy_sin + rel_w.y * cy_cos)
		if rel.length() > 0.92:
			continue
		var bp := c + rel * rad
		var kind := int(b.z)
		if kind == 0:
			_append_diamond(pts, cols, bp, 5.0, Color(AMBER.r, AMBER.g, AMBER.b, 0.26))
			_append_diamond(pts, cols, bp, 2.5, AMBER)
		elif kind == 1:
			# Hostile: distinct sharp upward triangle (never collides with Ore diamond/ring!)
			var hcol := Color(0.84, 0.37, 0.0, 1.0) if colorblind_mode else RED
			var ho := 6.6 * hpulse
			pts.append_array([bp + Vector2(0, -ho), bp + Vector2(ho * 0.9, ho * 0.72), bp + Vector2(-ho * 0.9, ho * 0.72)])
			var hc := Color(hcol.r, hcol.g, hcol.b, 0.34 * hpulse)
			cols.append_array([hc, hc, hc])
			pts.append_array([bp + Vector2(0, -4.4), bp + Vector2(4.0, 3.2), bp + Vector2(-4.0, 3.2)])
			cols.append_array([hcol, hcol, hcol])
		elif kind == 4:
			# Radar-only unconfirmed contact echo: drawn as a hollow cyan circle below (distinct from hollow ore diamond!)
			pass
		elif kind == 2:
			# Chemical fire: bold cross (+)
			var fcol := Color(0.90, 0.62, 0.0, 1.0) if colorblind_mode else Color(1.0, 0.62, 0.18, 0.98)
			_append_quad(pts, cols, Rect2(bp - Vector2(5.2, 1.6), Vector2(10.4, 3.2)), fcol)
			_append_quad(pts, cols, Rect2(bp - Vector2(1.6, 5.2), Vector2(3.2, 10.4)), fcol)
		elif kind == 3:
			_append_quad(pts, cols, Rect2(bp - Vector2(5.2, 4.0), Vector2(10.4, 8.0)), Color(CYAN.r, CYAN.g, CYAN.b, 0.32))
			_append_quad(pts, cols, Rect2(bp - Vector2(3.0, 2.0), Vector2(6.0, 4.0)), Color(0.68, 0.96, 1.0, 1.0))
		elif kind == 5: # Oil seep: outlined gold square + dark core
			var ocol := Color(0.94, 0.89, 0.26, 0.92) if colorblind_mode else Color(0.96, 0.78, 0.22, 0.92)
			_append_quad(pts, cols, Rect2(bp - Vector2(3.8, 3.8), Vector2(7.6, 7.6)), ocol)
			_append_quad(pts, cols, Rect2(bp - Vector2(1.8, 1.8), Vector2(3.6, 3.6)), BG_CRT_EDGE)
		elif kind == 6: # Ore outcrop: distinct hollow ring (never shares shape with hostile triangle!)
			var rcol := Color(0.84, 0.37, 0.0, 0.92) if colorblind_mode else Color(0.88, 0.56, 0.38, 0.92)
			_append_diamond(pts, cols, bp, 4.8, rcol)
			_append_diamond(pts, cols, bp, 2.2, BG_CRT_EDGE)
		elif kind == 7: # Chemical vent: solid small square badge (distinct from hollow echo diamond)
			var ccol := Color(0.34, 0.71, 0.91, 0.92) if colorblind_mode else Color(0.36, 0.90, 0.76, 0.92)
			_append_quad(pts, cols, Rect2(bp - Vector2(3.4, 3.4), Vector2(6.8, 6.8)), ccol)

	_append_diamond(pts, cols, c, 2.2, AMBER)
	if pts.size() >= 3:
		var idx := PackedInt32Array()
		idx.resize(pts.size())
		for ii in range(pts.size()):
			idx[ii] = ii
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), idx, pts, cols)

	# Radar-only unconfirmed contact echoes as crisp hollow cyan circles
	for b in blips:
		if int(b.z) != 4:
			continue
		var rel_w := (Vector2(b.x, b.y) - cam_world) / radar_range
		var rel := Vector2(rel_w.x * cy_cos - rel_w.y * cy_sin, rel_w.x * cy_sin + rel_w.y * cy_cos)
		if rel.length() > 0.92:
			continue
		var bp := c + rel * rad
		var ecol := Color(0.34, 0.71, 0.91, 0.85 * hpulse) if colorblind_mode else Color(0.28, 0.88, 0.96, 0.82 * hpulse)
		draw_arc(bp, 6.2 * hpulse, 0.0, TAU, 16, ecol, 1.8)

	# Sweep lead line + rotating N/E/S/W compass markers aligned with cam_yaw_rad
	var card_r := rad - 11.0
	for card in [["N", 0.0, -1.0, 1.0], ["E", 1.0, 0.0, 0.78], ["S", 0.0, 1.0, 0.78], ["W", -1.0, 0.0, 0.78]]:
		var cw := Vector2(card[1], card[2])
		var cr := Vector2(cw.x * cy_cos - cw.y * cy_sin, cw.x * cy_sin + cw.y * cy_cos) * card_r
		draw_string(f_bold, c + cr + Vector2(-6.0, 4.0), String(card[0]), HORIZONTAL_ALIGNMENT_CENTER, 12, 10, BRASS * Color(1, 1, 1, float(card[3])))
	draw_line(c, c + Vector2(cos(sweep_angle), sin(sweep_angle)) * rad, Color(0.70, 1.0, 1.0, 0.96), 2.1)
	var rw := 14.0
	var rh := 9.0
	var bsz := 5.0
	var ret_pts := PackedVector2Array()
	for sx in [-1.0, 1.0]:
		for sy in [-1.0, 1.0]:
			var corner := c + Vector2(sx * rw, sy * rh)
			var px_e := corner + Vector2(-sx * bsz, 0.0)
			var py_e := corner + Vector2(0.0, -sy * bsz)
			ret_pts.append(corner); ret_pts.append(px_e)
			ret_pts.append(corner); ret_pts.append(py_e)
	draw_multiline(ret_pts, Color(0.90, 0.98, 1.0, 0.85), 1.4)

	if active_overlay > 0 and OVERLAY_KEYS.has(active_overlay):
		var ocol: Color = _overlay_color(active_overlay)
		draw_rect(Rect2(44, 223, 124, 18), Color(0.03, 0.04, 0.06, 0.94))
		draw_rect(Rect2(44, 223, 124, 18), ocol, false, 1.2)
		draw_string(f_bold, Vector2(46, 236), tr(OVERLAY_KEYS[active_overlay]), HORIZONTAL_ALIGNMENT_CENTER, 120, 12, ocol.lightened(0.25))
