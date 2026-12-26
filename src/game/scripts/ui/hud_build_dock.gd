extends Control

## Bottom-Center Custom-Drawn Trapezoidal Brutalist Build Dock + 3D Miniature Sockets
## + Floating Hover Spec Card.
## Static chassis/bevels/trough/rivets baked once into SubViewport chrome layer;
## icons loaded from shared HudAtlas; StyleBoxFlat instances cached once in _ready().

signal category_selected(cat_idx: int)
signal build_item_selected(kind: int)

const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const BRASS := Color(0.84, 0.66, 0.34, 1.0)
const BRASS_HI := Color(0.98, 0.86, 0.56, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const CORAL := Color(0.94, 0.35, 0.26, 1.0)
const STEEL_DARK := Color(0.066, 0.080, 0.100, 0.98)
const STEEL_BODY := Color(0.112, 0.134, 0.162, 0.98)
const STEEL_TOP := Color(0.175, 0.205, 0.242, 0.98)
const RIM_HI := Color(0.78, 0.86, 0.94, 0.88)
const SNOW := Color(0.92, 0.96, 0.99, 1.0)
const MUTED := Color(0.68, 0.76, 0.84, 1.0)

const CAT_TITLES := [
	"THERMAL & FUEL",
	"CIVIC & BASE",
	"TIER 2 INDUSTRY",
	"MILITARY & RAIL",
	"ROADS",
]
const CAT_ICONS := [
	"ico_cat_thermal.png",
	"ico_cat_base.png",
	"ico_cat_t2.png",
	"ico_cat_military.png",
	"ico_cat_roads.png",
]
const HOTKEYS := ["1", "2", "3", "4", "5", "6", "7"]

const ITEM_SPECS := {
	21: "Extracts 3.2 Crude Oil/s · 2 Workers · 24h",
	3: "Refines 2.4 Diesel/s · 3 Workers · 24h",
	22: "Connects Diesel flow across 8-tile spans",
	23: "Isolates segments, sets Priority & Additive",
	24: "Stores 180 L Diesel buffer on the pipe grid",
	1: "Heats 24-tile radius · 0.45 Diesel/s · 2W",
	2: "Houses 18 Citizens · Needs Boiler heat",
	4: "Grows 0.45 Food/s · Must stay above -1°C",
	25: "Serves Hot Meals (+Cold Resist) · 1 Worker",
	26: "Forges 0.55 Steel/s · 3 Workers · 12h",
	27: "Dispatches Snowplow · 1W + 1 Driver",
	28: "Extracts 1.4 Chem/s · 2W + 1 Eng · 24h",
	29: "Blends 2.2 Additive/s · Stops pipe gel",
	31: "Insulated pipe · Resists -45°C blizzard gel",
	5: "Treats hypothermia · 8 Beds · 2 Engineers",
	6: "48h forecast + radar blips · 1 Engineer",
	32: "Trains Engineers · 1 Instructor · 12h",
	33: "Trains Drivers · 1 Instructor · 12h",
	34: "Trains Soldiers · 1 Worker · 12h",
	35: "Mobilizes up to 4 emergency Militia",
	36: "Produces 0.85 Ammo/s · Chem + Steel",
	37: "Retools between Half-Tracks & Tractors",
	7: "Fortified infantry cover · 0 Staff",
	44: "Armored rail line · Connects Train Stations",
	43: "Rail hub & cargo depot · 2W + 1 Driver",
	101: "Packed snow path · Faster commutes",
	102: "Concrete avenue · Easy snowplow clearing",
	103: "Heated corridor · +14°C & always clear",
}

var _bold_font: Font = null
var _semi_font: Font = null
var _categories: Array[Dictionary] = []
var _active_cat: int = 0
var _active_build_kind: int = -1
var _current_steel: float = 999.0
var _inspect_mode: bool = false
var _custom_tab: String = ""
var _unlocked_map: Dictionary = {}
var _live_costs: Dictionary = {}
var _hovered_item: Dictionary = {}
var _hovered_slot_idx: int = -1
var _hovered_cat_idx: int = -1
var _chrome_baked: bool = false
var _cat_rects: Array[Rect2] = []
var _item_rects: Array[Rect2] = []
var _sep_rect: Rect2 = Rect2()
var _cat_icon_texs: Array[Texture2D] = []
var _item_icon_texs: Array[Texture2D] = []
var _active_items: Array = []

var build_row: HBoxContainer = null
var items_row: HBoxContainer = null
var inspect_row: HBoxContainer = null
var _cat_btns: Array[Button] = []
var _hover_card: PanelContainer = null
var _hover_title: Label = null
var _hover_cost: Label = null
var _hover_desc: Label = null

var _sb_cat_active_n: StyleBoxFlat = null
var _sb_cat_active_h: StyleBoxFlat = null
var _sb_cat_active_p: StyleBoxFlat = null
var _sb_cat_idle_n: StyleBoxFlat = null
var _sb_cat_idle_h: StyleBoxFlat = null
var _sb_cat_idle_p: StyleBoxFlat = null
var _sb_sock_active: StyleBoxFlat = null
var _sb_sock_idle: StyleBoxFlat = null
var _sb_sock_hover: StyleBoxFlat = null
var _sb_sock_pressed: StyleBoxFlat = null


func _ready() -> void:
	custom_minimum_size = Vector2(768, 96)
	size = Vector2(768, 96)
	mouse_filter = Control.MOUSE_FILTER_STOP
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf"):
		_bold_font = load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-SemiBold.ttf"):
		_semi_font = load("res://assets/fonts/BarlowCondensed-SemiBold.ttf") as Font
	_cache_styleboxes()

	# Kept empty/hidden for coordinator compatibility; build buttons are 3-phase batched in _draw().
	build_row = HBoxContainer.new()
	build_row.position = Vector2(36, 28)
	build_row.size = Vector2(696, 60)
	build_row.visible = false
	build_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(build_row)

	inspect_row = HBoxContainer.new()
	inspect_row.position = Vector2(38, 28)
	inspect_row.size = Vector2(692, 58)
	inspect_row.alignment = BoxContainer.ALIGNMENT_CENTER
	inspect_row.add_theme_constant_override("separation", 6)
	inspect_row.visible = false
	inspect_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(inspect_row)

	mouse_exited.connect(_on_dock_mouse_exited)
	_build_hover_card()
	_chrome_baked = HudAtlas.make_chrome_bake_layer(self, size, _draw_static_chrome) != null


func _make_socket_sb(bg: Color, border: Color, border_w: int = 1, top_w: int = 2) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.border_width_top = top_w
	sb.set_corner_radius_all(3)
	sb.content_margin_left = 3
	sb.content_margin_right = 3
	sb.content_margin_top = 3
	sb.content_margin_bottom = 3
	return sb


func _cache_styleboxes() -> void:
	_sb_cat_active_n = _make_socket_sb(Color(0.22, 0.16, 0.08, 0.98), AMBER, 2, 2)
	_sb_cat_active_h = _make_socket_sb(Color(0.28, 0.20, 0.10, 0.98), BRASS_HI, 2, 2)
	_sb_cat_active_p = _make_socket_sb(Color(0.32, 0.22, 0.09, 0.98), BRASS_HI, 2, 2)
	_sb_cat_idle_n = _make_socket_sb(Color(0.08, 0.10, 0.13, 0.98), Color(0.28, 0.34, 0.41, 0.95), 1, 2)
	_sb_cat_idle_h = _make_socket_sb(Color(0.13, 0.18, 0.23, 0.98), CYAN, 1, 2)
	_sb_cat_idle_p = _make_socket_sb(Color(0.20, 0.15, 0.08, 0.98), AMBER, 2, 2)
	_sb_sock_active = _make_socket_sb(Color(0.20, 0.14, 0.06, 0.98), AMBER, 2, 2)
	_sb_sock_idle = _make_socket_sb(Color(0.055, 0.068, 0.088, 0.98), Color(0.32, 0.38, 0.46, 0.95), 1, 2)
	_sb_sock_hover = _make_socket_sb(Color(0.10, 0.15, 0.21, 0.98), CYAN, 2, 2)
	_sb_sock_pressed = _make_socket_sb(Color(0.26, 0.18, 0.08, 0.98), AMBER, 2, 2)


func _build_hover_card() -> void:
	_hover_card = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.055, 0.068, 0.088, 0.96)
	sb.border_color = BRASS
	sb.set_border_width_all(1)
	sb.border_width_top = 2
	sb.set_corner_radius_all(3)
	sb.shadow_color = Color(0, 0, 0, 0.65)
	sb.shadow_size = 6
	sb.shadow_offset = Vector2(0, 3)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	_hover_card.add_theme_stylebox_override("panel", sb)
	_hover_card.custom_minimum_size = Vector2(260, 0)
	_hover_card.visible = false
	_hover_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hover_card)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 3)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hover_card.add_child(vb)

	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(top)

	_hover_title = Label.new()
	_hover_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if _bold_font != null:
		_hover_title.add_theme_font_override("font", _bold_font)
	_hover_title.add_theme_font_size_override("font_size", 16)
	_hover_title.add_theme_color_override("font_color", AMBER)
	_hover_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(_hover_title)

	_hover_cost = Label.new()
	if _bold_font != null:
		_hover_cost.add_theme_font_override("font", _bold_font)
	_hover_cost.add_theme_font_size_override("font_size", 14)
	_hover_cost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(_hover_cost)

	_hover_desc = Label.new()
	if _semi_font != null:
		_hover_desc.add_theme_font_override("font", _semi_font)
	_hover_desc.add_theme_font_size_override("font_size", 12)
	_hover_desc.add_theme_color_override("font_color", MUTED)
	_hover_desc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(_hover_desc)


func configure_categories(p_categories: Array[Dictionary]) -> void:
	_categories = p_categories
	_cat_btns.clear()
	_cat_icon_texs.clear()
	for c_idx in range(_categories.size()):
		var icon_name := String(CAT_ICONS[c_idx]) if c_idx < CAT_ICONS.size() else ""
		_cat_icon_texs.append(HudAtlas.get_icon(icon_name) if not icon_name.is_empty() else null)
	populate_items(_active_cat)


func _item_cost(item_d: Dictionary) -> float:
	return float(_live_costs.get(int(item_d["kind"]), item_d["cost"]))


func sync_catalog_costs(sim_node: Node) -> void:
	if sim_node == null:
		return
	for cat in _categories:
		for item_d in cat["items"]:
			var kind: int = item_d["kind"]
			if kind < 100:
				var c: float = sim_node.get_building_catalog_cost(kind)
				if c > 0.0:
					_live_costs[kind] = c
	queue_redraw()


func _compute_layout_rects() -> void:
	_cat_rects.clear()
	_item_rects.clear()
	var n_cats := _categories.size()
	var n_items := _active_items.size()
	var cats_w := float(n_cats) * 46.0 + float(maxi(0, n_cats - 1)) * 6.0
	var sep_gap := 6.0 + 12.0 + 6.0
	var items_w := float(n_items) * 58.0 + float(maxi(0, n_items - 1)) * 5.0
	var total_w := cats_w + sep_gap + items_w
	var x := 36.0 + (696.0 - total_w) * 0.5
	for _ci in range(n_cats):
		_cat_rects.append(Rect2(x, 32.0, 46.0, 52.0))
		x += 52.0
	_sep_rect = Rect2(x + 5.0, 38.0, 2.0, 40.0)
	x += 18.0
	for _ii in range(n_items):
		_item_rects.append(Rect2(x, 29.0, 58.0, 58.0))
		x += 63.0


func populate_items(cat_idx: int) -> void:
	_active_cat = clampi(cat_idx, 0, maxi(0, _categories.size() - 1))
	_active_items = []
	_item_icon_texs.clear()
	_hide_hover_card()
	if not _categories.is_empty():
		_active_items = _categories[_active_cat]["items"]
		for item_d in _active_items:
			var kind: int = item_d["kind"]
			_item_icon_texs.append(HudAtlas.get_icon("ico_bld_%d.png" % kind))
	_compute_layout_rects()
	queue_redraw()


func _on_dock_mouse_exited() -> void:
	var dirty := (_hovered_cat_idx != -1) or (_hovered_slot_idx != -1)
	_hovered_cat_idx = -1
	_hide_hover_card()
	if dirty:
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if _inspect_mode:
		return
	if event is InputEventMouseMotion:
		var pos: Vector2 = event.position
		var hit_cat := -1
		for ci in range(_cat_rects.size()):
			if _cat_rects[ci].has_point(pos):
				hit_cat = ci
				break
		var hit_slot := -1
		if hit_cat == -1:
			for si in range(_item_rects.size()):
				if _item_rects[si].has_point(pos):
					hit_slot = si
					break
		var dirty := (hit_cat != _hovered_cat_idx) or (hit_slot != _hovered_slot_idx)
		_hovered_cat_idx = hit_cat
		if hit_slot != -1 and hit_slot < _active_items.size():
			var item_d: Dictionary = _active_items[hit_slot]
			var hk: String = HOTKEYS[hit_slot] if hit_slot < HOTKEYS.size() else ""
			if hit_slot != _hovered_slot_idx:
				show_hover_for_slot(hit_slot, item_d, hk)
		elif _hovered_slot_idx != -1:
			_hide_hover_card()
		if dirty:
			queue_redraw()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var pos: Vector2 = event.position
		for ci in range(_cat_rects.size()):
			if _cat_rects[ci].has_point(pos):
				category_selected.emit(ci)
				accept_event()
				return
		for si in range(_item_rects.size()):
			if _item_rects[si].has_point(pos) and si < _active_items.size():
				var kind: int = _active_items[si]["kind"]
				build_item_selected.emit(kind)
				accept_event()
				return


func show_hover_for_slot(slot_idx: int, item: Dictionary, hk: String) -> void:
	_hovered_slot_idx = slot_idx
	_hovered_item = item
	if _hover_card == null:
		return
	var kind: int = item["kind"]
	var cost: float = _item_cost(item)
	var nm: String = tr(item["label"]).split("(")[0].strip_edges()
	_hover_title.text = "%s%s" % [nm, ("  [%s]" % hk) if not hk.is_empty() else ""]
	var can_afford := _current_steel >= cost
	_hover_cost.text = "%.0f STEEL" % cost
	_hover_cost.add_theme_color_override("font_color", SNOW if can_afford else CORAL.lightened(0.2))
	_hover_desc.text = ITEM_SPECS.get(kind, "Constructs structure on 8×8 grid")
	if not bool(_unlocked_map.get(kind, true)):
		_hover_desc.text += "  [LOCKED — Build prerequisite Tier first]"
	_hover_card.visible = true
	_hover_card.reset_size()
	var card_w := maxf(260.0, _hover_card.size.x)
	var anchor_x := (_item_rects[slot_idx].get_center().x) if slot_idx < _item_rects.size() else (290.0 + float(slot_idx) * 63.0)
	var target_x := clampf(anchor_x - card_w * 0.5, 8.0, size.x - card_w - 8.0)
	_hover_card.position = Vector2(target_x, -_hover_card.size.y - 8.0)


func _hide_hover_card() -> void:
	_hovered_slot_idx = -1
	_hovered_item = {}
	if _hover_card != null:
		_hover_card.visible = false


func update_runtime_state(p_steel: float, p_active_build_kind: int, p_inspect_mode: bool, p_unlocked: Dictionary = {}, p_custom_tab: String = "") -> void:
	var dirty_kind := (p_active_build_kind != _active_build_kind)
	var dirty_mode := (_inspect_mode != p_inspect_mode)
	var dirty_tab := (p_custom_tab != _custom_tab)
	var lock_flip := false
	for item_d in _active_items:
		var k: int = item_d["kind"]
		var prev_u: bool = bool(_unlocked_map.get(k, true))
		var next_u: bool = bool(p_unlocked.get(k, true)) if not p_unlocked.is_empty() else true
		if prev_u != next_u:
			lock_flip = true
			break
	var steel_flip := false
	for item_d in _active_items:
		var cost: float = _item_cost(item_d)
		if (_current_steel >= cost) != (p_steel >= cost):
			steel_flip = true
			break
	_current_steel = p_steel
	_active_build_kind = p_active_build_kind
	_inspect_mode = p_inspect_mode
	_custom_tab = p_custom_tab
	if not p_unlocked.is_empty():
		_unlocked_map = p_unlocked.duplicate()
	elif not _unlocked_map.is_empty():
		_unlocked_map.clear()
		lock_flip = true
	build_row.visible = false
	inspect_row.visible = p_inspect_mode
	if p_inspect_mode:
		_hide_hover_card()
		_hovered_cat_idx = -1
	if dirty_kind or steel_flip or dirty_mode or dirty_tab or lock_flip:
		queue_redraw()


static func _append_quad(pts: PackedVector2Array, cols: PackedColorArray, rect: Rect2, col: Color) -> void:
	var tl := rect.position
	var tr := Vector2(rect.end.x, rect.position.y)
	var br := rect.end
	var bl := Vector2(rect.position.x, rect.end.y)
	pts.append(tl); pts.append(tr); pts.append(br)
	pts.append(tl); pts.append(br); pts.append(bl)
	for _k in range(6):
		cols.append(col)


static func _append_framed_box(pts: PackedVector2Array, cols: PackedColorArray, rect: Rect2, bg: Color, border: Color, bw: float = 1.0, top_w: float = 2.0) -> void:
	_append_quad(pts, cols, rect, border)
	_append_quad(pts, cols, Rect2(rect.position.x + bw, rect.position.y + top_w, rect.size.x - bw * 2.0, rect.size.y - top_w - bw), bg)


static func _draw_rivet_on(ci: CanvasItem, p: Vector2, r: float = 2.6) -> void:
	ci.draw_circle(p + Vector2(0.6, 1.0), r + 0.5, Color(0, 0, 0, 0.72))
	ci.draw_circle(p, r, Color(0.32, 0.37, 0.44, 1.0))
	ci.draw_circle(p + Vector2(-r * 0.25, -r * 0.25), r * 0.45, Color(0.86, 0.92, 0.98, 0.92))


func _draw_static_chrome(ci: CanvasItem) -> void:
	var w := size.x
	var h := size.y
	var hull := PackedVector2Array([
		Vector2(30, 0), Vector2(214, 0), Vector2(226, 20),
		Vector2(w - 28, 20), Vector2(w - 4, 46),
		Vector2(w - 4, h - 4), Vector2(4, h - 4),
		Vector2(4, 46), Vector2(22, 20),
	])
	var sh := PackedVector2Array()
	for p in hull:
		sh.append(p + Vector2(2, 4))
	ci.draw_colored_polygon(sh, Color(0, 0, 0, 0.60))
	ci.draw_colored_polygon(hull, STEEL_DARK)
	ci.draw_colored_polygon(PackedVector2Array([
		Vector2(24, 22), Vector2(w - 29, 22), Vector2(w - 6, 46), Vector2(6, 46),
	]), STEEL_TOP)
	ci.draw_rect(Rect2(6, 46, w - 12, h - 50), STEEL_BODY)
	ci.draw_rect(Rect2(24, 26, w - 48, h - 34), Color(0.038, 0.048, 0.062, 0.75))
	ci.draw_rect(Rect2(24, 26, w - 48, h - 34), Color(0.24, 0.30, 0.37, 0.85), false, 1.0)
	var closed := PackedVector2Array()
	closed.append_array(hull)
	closed.append(hull[0])
	ci.draw_polyline(closed, Color(0.02, 0.03, 0.04, 1.0), 2.5)
	ci.draw_polyline(PackedVector2Array([Vector2(31, 2), Vector2(213, 2), Vector2(225, 22), Vector2(w - 29, 22)]), RIM_HI * Color(1, 1, 1, 0.72), 1.5)
	ci.draw_line(Vector2(6, h - 6), Vector2(w - 6, h - 6), Color(0.03, 0.04, 0.05, 0.9), 2.0)
	for rp in [Vector2(34, 11), Vector2(210, 11), Vector2(14, 83), Vector2(w - 14, 83), Vector2(14, 52), Vector2(w - 14, 52)]:
		_draw_rivet_on(ci, rp, 2.4)


func _draw() -> void:
	if not _chrome_baked:
		_draw_static_chrome(self)

	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font
	var tab_txt: String = (_custom_tab if not _custom_tab.is_empty() else "STRUCTURE INSPECTOR") if _inspect_mode else (String(CAT_TITLES[_active_cat]) if _active_cat < CAT_TITLES.size() else "BUILD")
	var tab_col := CYAN if _inspect_mode else AMBER

	# Phase 1: Single batched triangle array for nameplate + all cat/item sockets, borders, pills, LED
	var pts := PackedVector2Array()
	var cols := PackedColorArray()
	_append_quad(pts, cols, Rect2(38, 4, 168, 15), Color(0.055, 0.068, 0.088, 0.95))

	if not _inspect_mode:
		for ci in range(_cat_rects.size()):
			var cr := _cat_rects[ci]
			var active := (ci == _active_cat)
			var hovered := (ci == _hovered_cat_idx)
			var c_bg := Color(0.22, 0.16, 0.08, 0.98) if active else (Color(0.13, 0.18, 0.23, 0.98) if hovered else Color(0.08, 0.10, 0.13, 0.98))
			var c_bd := (BRASS_HI if hovered else AMBER) if active else (CYAN if hovered else Color(0.28, 0.34, 0.41, 0.95))
			_append_framed_box(pts, cols, cr, c_bg, c_bd, 2.0 if active else 1.0, 2.0)
			if active:
				_append_quad(pts, cols, Rect2(cr.position.x + cr.size.x * 0.20, cr.end.y - 3.0, cr.size.x * 0.60, 2.0), AMBER)

		if _sep_rect.size.x > 0.0:
			_append_quad(pts, cols, _sep_rect, Color(0.36, 0.42, 0.50, 0.90))

		for si in range(_item_rects.size()):
			if si >= _active_items.size():
				break
			var ir := _item_rects[si]
			var item_d: Dictionary = _active_items[si]
			var kind: int = item_d["kind"]
			var cost: float = _item_cost(item_d)
			var can_afford := _current_steel >= cost
			var is_active := (kind == _active_build_kind)
			var is_hov := (si == _hovered_slot_idx)
			var s_bg := Color(0.20, 0.14, 0.06, 0.98) if is_active else (Color(0.10, 0.15, 0.21, 0.98) if is_hov else Color(0.055, 0.068, 0.088, 0.98))
			var s_bd := AMBER if is_active else (CYAN if is_hov else Color(0.32, 0.38, 0.46, 0.95))
			_append_framed_box(pts, cols, ir, s_bg, s_bd, 2.0 if (is_active or is_hov) else 1.0, 2.0)
			var cost_w := 21.0 if cost >= 10.0 else 15.0
			var unlocked := bool(_unlocked_map.get(kind, true))
			_append_quad(pts, cols, Rect2(ir.position.x + 2.0, ir.position.y + 2.0, cost_w, 14.0), Color(0.03, 0.04, 0.06, 0.90) if (can_afford and unlocked) else Color(0.36, 0.08, 0.06, 0.92))
			if not unlocked:
				var lk_rect := Rect2(ir.end.x - 29.0, ir.end.y - 16.0, 27.0, 14.0)
				_append_framed_box(pts, cols, lk_rect, Color(0.24, 0.08, 0.07, 0.96), CORAL * Color(1, 1, 1, 0.85), 1.0, 1.0)
			elif si < HOTKEYS.size():
				var hk_rect := Rect2(ir.end.x - 17.0, ir.end.y - 17.0, 15.0, 15.0)
				_append_framed_box(pts, cols, hk_rect, Color(0.16, 0.12, 0.06, 0.96), BRASS * Color(1, 1, 1, 0.78), 1.0, 1.0)

	if pts.size() >= 3:
		var idx := PackedInt32Array()
		idx.resize(pts.size())
		for ii in range(pts.size()):
			idx[ii] = ii
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), idx, pts, cols)

	# Phase 2: All HudAtlas icons batched into 1 texture draw call
	if not _inspect_mode:
		for ci in range(_cat_rects.size()):
			var ctex: Texture2D = _cat_icon_texs[ci] if ci < _cat_icon_texs.size() else null
			if ctex != null:
				var cr := _cat_rects[ci]
				var pad := 7.0
				draw_texture_rect(ctex, Rect2(cr.position.x + pad, cr.position.y + pad + 2.0, cr.size.x - pad * 2.0, cr.size.y - pad * 2.0 - 4.0), false)
		for si in range(_item_rects.size()):
			if si >= _active_items.size():
				break
			var itex: Texture2D = _item_icon_texs[si] if si < _item_icon_texs.size() else null
			if itex != null:
				var ir := _item_rects[si]
				var can_afford := _current_steel >= _item_cost(_active_items[si])
				var unlocked := bool(_unlocked_map.get(int(_active_items[si]["kind"]), true))
				var tint := Color.WHITE if (can_afford and unlocked) else (Color(0.45, 0.45, 0.50, 0.60) if not unlocked else Color(0.75, 0.62, 0.62, 0.85))
				draw_texture_rect(itex, Rect2(ir.position.x + 4.0, ir.position.y + 4.0, ir.size.x - 8.0, ir.size.y - 8.0), false, tint)

	# Phase 3: All strings batched with single font atlas into 1 draw call
	draw_string(f_bold, Vector2(38, 16), tab_txt, HORIZONTAL_ALIGNMENT_CENTER, 168, 12, tab_col)
	if not _inspect_mode:
		for si in range(_item_rects.size()):
			if si >= _active_items.size():
				break
			var ir := _item_rects[si]
			var cost: float = _item_cost(_active_items[si])
			var can_afford := _current_steel >= cost
			var cost_w := 21.0 if cost >= 10.0 else 15.0
			var unlocked := bool(_unlocked_map.get(int(_active_items[si]["kind"]), true))
			draw_string(f_bold, Vector2(ir.position.x + 2.0, ir.position.y + 12.5), "%.0f" % cost, HORIZONTAL_ALIGNMENT_CENTER, cost_w, 10, Color(0.86, 0.92, 0.98) if (can_afford and unlocked) else CORAL.lightened(0.25))
			if not unlocked:
				draw_string(f_bold, Vector2(ir.end.x - 29.0, ir.end.y - 5.5), "LOCK", HORIZONTAL_ALIGNMENT_CENTER, 27.0, 9, CORAL.lightened(0.28))
			elif si < HOTKEYS.size():
				draw_string(f_bold, Vector2(ir.end.x - 17.0, ir.end.y - 6.0), HOTKEYS[si], HORIZONTAL_ALIGNMENT_CENTER, 15.0, 10, BRASS_HI)
