extends Control

## Bottom-Center Custom-Drawn Trapezoidal Brutalist Build Dock + 3D Miniature Sockets
## + Floating Hover Spec Card.
## Static chassis/bevels/trough/rivets baked once into SubViewport chrome layer;
## icons loaded from shared HudAtlas; StyleBoxFlat instances cached once in _ready().

signal category_selected(cat_idx: int)
signal build_item_selected(kind: int)
signal demolish_requested()
signal cancel_build_requested()
signal ui_clicked()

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

const CAT_TITLE_KEYS := [
	"UI_CAT_TAB_THERMAL",
	"UI_CAT_TAB_BASE",
	"UI_CAT_TAB_T2",
	"UI_CAT_TAB_MILITARY",
	"UI_CAT_TAB_ROADS",
]
const CAT_ICONS := [
	"ico_cat_thermal.png",
	"ico_cat_base.png",
	"ico_cat_t2.png",
	"ico_cat_military.png",
	"ico_cat_roads.png",
]
const HOTKEYS := ["1", "2", "3", "4", "5", "6", "7"]

const ITEM_SPEC_KEYS := {
	21: "UI_SPEC_21",
	3: "UI_SPEC_3",
	22: "UI_SPEC_22",
	23: "UI_SPEC_23",
	24: "UI_SPEC_24",
	1: "UI_SPEC_1",
	2: "UI_SPEC_2",
	4: "UI_SPEC_4",
	25: "UI_SPEC_25",
	26: "UI_SPEC_26",
	27: "UI_SPEC_27",
	28: "UI_SPEC_28",
	29: "UI_SPEC_29",
	31: "UI_SPEC_31",
	5: "UI_SPEC_5",
	6: "UI_SPEC_6",
	32: "UI_SPEC_32",
	33: "UI_SPEC_33",
	34: "UI_SPEC_34",
	35: "UI_SPEC_35",
	36: "UI_SPEC_36",
	37: "UI_SPEC_37",
	7: "UI_SPEC_7",
	44: "UI_SPEC_44",
	43: "UI_SPEC_43",
	101: "UI_SPEC_101",
	102: "UI_SPEC_102",
	103: "UI_SPEC_103",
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
var _demolish_rect: Rect2 = Rect2()
var _cancel_rect: Rect2 = Rect2()
var _hovered_action: int = -1
var _sep_rect: Rect2 = Rect2()
var _cat_icon_texs: Array[Texture2D] = []
var _item_icon_texs: Array[Texture2D] = []
var _active_items: Array = []

var build_row: HBoxContainer = null
var items_row: HBoxContainer = null
var inspect_box: VBoxContainer = null
var inspect_header_row: HBoxContainer = null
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
	focus_mode = Control.FOCUS_ALL
	_bold_font = UiFonts.bold()
	_semi_font = UiFonts.semi()
	_cache_styleboxes()

	# Kept empty/hidden for coordinator compatibility; build buttons are 3-phase batched in _draw().
	build_row = HBoxContainer.new()
	build_row.position = Vector2(36, 28)
	build_row.size = Vector2(696, 60)
	build_row.visible = false
	build_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(build_row)

	inspect_box = VBoxContainer.new()
	inspect_box.position = Vector2(34, 24)
	inspect_box.size = Vector2(700, 66)
	inspect_box.add_theme_constant_override("separation", 3)
	inspect_box.visible = false
	inspect_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(inspect_box)

	inspect_header_row = HBoxContainer.new()
	inspect_header_row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inspect_header_row.custom_minimum_size = Vector2(0, 26)
	inspect_header_row.add_theme_constant_override("separation", 6)
	inspect_header_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inspect_box.add_child(inspect_header_row)

	inspect_row = HBoxContainer.new()
	inspect_row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inspect_row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	inspect_row.alignment = BoxContainer.ALIGNMENT_CENTER
	inspect_row.add_theme_constant_override("separation", 4)
	inspect_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inspect_box.add_child(inspect_row)

	focus_entered.connect(_on_dock_focus_entered)
	focus_exited.connect(_on_dock_focus_exited)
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
	_hover_card.custom_minimum_size = Vector2(256, 0)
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
	_hover_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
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
	var compact := n_items >= 7
	var cat_w := 40.0 if compact else 44.0
	var cat_gap := 4.0 if compact else 5.0
	var sep_gap := 12.0 if compact else 18.0
	var slot_w := 50.0 if compact else 56.0
	var slot_gap := 3.0 if compact else 4.0
	var act_w := 64.0 if compact else 68.0
	var act_gap := 6.0 if compact else 10.0
	var cats_w := float(n_cats) * cat_w + float(maxi(0, n_cats - 1)) * cat_gap
	var items_w := float(n_items) * slot_w + float(maxi(0, n_items - 1)) * slot_gap
	var total_w := cats_w + sep_gap + items_w + act_gap + act_w
	var x := maxf(28.0, 28.0 + (712.0 - total_w) * 0.5)
	for _ci in range(n_cats):
		_cat_rects.append(Rect2(x, 32.0, cat_w, 52.0))
		x += cat_w + cat_gap
	_sep_rect = Rect2(x + (sep_gap - cat_gap) * 0.5 - 1.0, 38.0, 2.0, 40.0)
	x += sep_gap - cat_gap
	for _ii in range(n_items):
		_item_rects.append(Rect2(x, 29.0, slot_w, 58.0))
		x += slot_w + slot_gap
	x += act_gap - slot_gap
	var act_x := minf(x, 740.0 - act_w)
	_demolish_rect = Rect2(act_x, 26.0, act_w, 30.0)
	_cancel_rect = Rect2(act_x, 59.0, act_w, 30.0)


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


func _on_dock_focus_entered() -> void:
	if not _inspect_mode and _hovered_slot_idx < 0 and _hovered_action < 0 and not _active_items.is_empty():
		show_hover_for_slot(0, _active_items[0], HOTKEYS[0] if HOTKEYS.size() > 0 else "")
		queue_redraw()


func _on_dock_focus_exited() -> void:
	var dirty := (_hovered_slot_idx != -1) or (_hovered_action != -1) or (_hovered_cat_idx != -1)
	_hovered_cat_idx = -1
	_hovered_action = -1
	_hide_hover_card()
	if dirty:
		queue_redraw()


func _on_dock_mouse_exited() -> void:
	var dirty := (_hovered_cat_idx != -1) or (_hovered_slot_idx != -1) or (_hovered_action != -1)
	_hovered_cat_idx = -1
	_hovered_action = -1
	_hide_hover_card()
	if dirty:
		queue_redraw()


func _get_tooltip(at_position: Vector2) -> String:
	if _inspect_mode:
		return ""
	for ci in range(_cat_rects.size()):
		if _cat_rects[ci].has_point(at_position) and ci < CAT_TITLE_KEYS.size():
			return tr(CAT_TITLE_KEYS[ci])
	if _demolish_rect.has_point(at_position):
		return tr("UI_TIP_DEMOLISH")
	if _cancel_rect.has_point(at_position):
		return tr("UI_TIP_CANCEL_BUILD")
	return ""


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
		var hit_act := -1
		if hit_cat == -1:
			if _demolish_rect.has_point(pos):
				hit_act = 0
			elif _cancel_rect.has_point(pos):
				hit_act = 1
		var hit_slot := -1
		if hit_cat == -1 and hit_act == -1:
			for si in range(_item_rects.size()):
				if _item_rects[si].has_point(pos):
					hit_slot = si
					break
		var dirty := (hit_cat != _hovered_cat_idx) or (hit_slot != _hovered_slot_idx) or (hit_act != _hovered_action)
		_hovered_cat_idx = hit_cat
		_hovered_action = hit_act
		if hit_slot != -1 and hit_slot < _active_items.size():
			var item_d: Dictionary = _active_items[hit_slot]
			var hk: String = HOTKEYS[hit_slot] if hit_slot < HOTKEYS.size() else ""
			if hit_slot != _hovered_slot_idx:
				show_hover_for_slot(hit_slot, item_d, hk)
		elif _hovered_slot_idx != -1:
			_hide_hover_card()
		if dirty:
			queue_redraw()
	elif not (event is InputEventMouseButton) and event.is_pressed() and (not (event is InputEventKey) or not (event as InputEventKey).echo):
		var n_items := _active_items.size()
		if event.is_action("ui_left"):
			if _hovered_action == 1:
				_hovered_action = 0
				_hide_hover_card()
				queue_redraw()
				accept_event()
			elif _hovered_action == 0:
				_hovered_action = -1
				if n_items > 0:
					show_hover_for_slot(n_items - 1, _active_items[n_items - 1], HOTKEYS[n_items - 1] if (n_items - 1) < HOTKEYS.size() else "")
				queue_redraw()
				accept_event()
			elif _hovered_slot_idx > 0:
				var prev_s := _hovered_slot_idx - 1
				show_hover_for_slot(prev_s, _active_items[prev_s], HOTKEYS[prev_s] if prev_s < HOTKEYS.size() else "")
				queue_redraw()
				accept_event()
		elif event.is_action("ui_right"):
			if _hovered_action == 0:
				_hovered_action = 1
				queue_redraw()
				accept_event()
			elif _hovered_action == 1:
				pass
			elif _hovered_slot_idx >= 0 and _hovered_slot_idx < n_items - 1:
				var next_s := _hovered_slot_idx + 1
				show_hover_for_slot(next_s, _active_items[next_s], HOTKEYS[next_s] if next_s < HOTKEYS.size() else "")
				queue_redraw()
				accept_event()
			elif _hovered_slot_idx == n_items - 1:
				_hide_hover_card()
				_hovered_action = 0
				queue_redraw()
				accept_event()
			elif n_items > 0:
				show_hover_for_slot(0, _active_items[0], HOTKEYS[0] if HOTKEYS.size() > 0 else "")
				queue_redraw()
				accept_event()
		elif event.is_action("ui_accept"):
			if _hovered_action == 0:
				ui_clicked.emit()
				demolish_requested.emit()
				accept_event()
			elif _hovered_action == 1:
				ui_clicked.emit()
				_hide_hover_card()
				_hovered_action = -1
				cancel_build_requested.emit()
				queue_redraw()
				accept_event()
			elif _hovered_slot_idx >= 0 and _hovered_slot_idx < n_items:
				ui_clicked.emit()
				build_item_selected.emit(int(_active_items[_hovered_slot_idx]["kind"]))
				accept_event()
		elif event.is_action("ui_cancel"):
			if _active_build_kind >= 0 or _hovered_slot_idx >= 0 or _hovered_action >= 0:
				_hide_hover_card()
				_hovered_action = -1
				cancel_build_requested.emit()
				queue_redraw()
				accept_event()
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var pos: Vector2 = event.position
		for ci in range(_cat_rects.size()):
			if _cat_rects[ci].has_point(pos):
				ui_clicked.emit()
				category_selected.emit(ci)
				accept_event()
				return
		if _demolish_rect.has_point(pos):
			ui_clicked.emit()
			demolish_requested.emit()
			accept_event()
			return
		if _cancel_rect.has_point(pos):
			ui_clicked.emit()
			cancel_build_requested.emit()
			accept_event()
			return
		for si in range(_item_rects.size()):
			if _item_rects[si].has_point(pos) and si < _active_items.size():
				ui_clicked.emit()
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
	_hover_cost.text = "%.0f %s" % [cost, tr("UI_HUD_STEEL_CAP")]
	_hover_cost.add_theme_color_override("font_color", SNOW if can_afford else CORAL.lightened(0.2))
	_hover_desc.text = tr(ITEM_SPEC_KEYS[kind]) if ITEM_SPEC_KEYS.has(kind) else tr("UI_SPEC_GENERIC")
	if not bool(_unlocked_map.get(kind, true)):
		var lock_key := "UI_SPEC_LOCKED_T3" if kind in [43, 44] else "UI_SPEC_LOCKED_T2"
		_hover_desc.text += "  " + tr(lock_key)
	_hover_card.visible = true
	_hover_card.custom_minimum_size = Vector2(276.0, 0.0)
	_hover_desc.custom_minimum_size = Vector2(252.0, 0.0)
	_hover_card.size = Vector2(276.0, 0.0)
	_hover_card.reset_size()
	var card_w := clampf(_hover_card.size.x, 256.0, 296.0)
	_hover_card.size = Vector2(card_w, _hover_card.size.y)
	var anchor_x := (_item_rects[slot_idx].get_center().x) if slot_idx < _item_rects.size() else (290.0 + float(slot_idx) * 60.0)
	var vp_w := get_viewport_rect().size.x
	var local_max_x := ((vp_w - global_position.x - 8.0) / maxf(scale.x, 0.01)) - card_w
	var target_x := clampf(anchor_x - card_w * 0.5, 8.0, minf(size.x - card_w - 8.0, local_max_x))
	_hover_card.position = Vector2(target_x, -_hover_card.size.y - 10.0)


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
	inspect_box.visible = p_inspect_mode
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
	var tab_txt: String = (_custom_tab if not _custom_tab.is_empty() else tr("UI_INSPECT_TAB")) if _inspect_mode else (tr(CAT_TITLE_KEYS[_active_cat]) if _active_cat < CAT_TITLE_KEYS.size() else tr("UI_BUILD_TAB"))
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
			var cost_w := 32.0 if cost >= 100.0 else (28.0 if cost >= 10.0 else 22.0)
			var unlocked := bool(_unlocked_map.get(kind, true))
			_append_quad(pts, cols, Rect2(ir.position.x + 2.0, ir.position.y + 2.0, cost_w, 14.0), Color(0.03, 0.04, 0.06, 0.90) if (can_afford and unlocked) else Color(0.36, 0.08, 0.06, 0.92))
			if not unlocked:
				var lk_rect := Rect2(ir.end.x - 29.0, ir.end.y - 16.0, 27.0, 14.0)
				_append_framed_box(pts, cols, lk_rect, Color(0.24, 0.08, 0.07, 0.96), CORAL * Color(1, 1, 1, 0.85), 1.0, 1.0)
			elif si < HOTKEYS.size():
				var hk_rect := Rect2(ir.end.x - 17.0, ir.end.y - 17.0, 15.0, 15.0)
				_append_framed_box(pts, cols, hk_rect, Color(0.16, 0.12, 0.06, 0.96), BRASS * Color(1, 1, 1, 0.78), 1.0, 1.0)
		_append_framed_box(pts, cols, _demolish_rect, Color(0.28, 0.09, 0.08, 0.98) if _hovered_action == 0 else Color(0.14, 0.07, 0.07, 0.98), CORAL if _hovered_action == 0 else Color(0.58, 0.24, 0.22, 0.95), 1.0, 2.0)
		_append_framed_box(pts, cols, _cancel_rect, Color(0.14, 0.19, 0.25, 0.98) if _hovered_action == 1 else Color(0.08, 0.10, 0.13, 0.98), CYAN if _hovered_action == 1 else Color(0.32, 0.38, 0.46, 0.95), 1.0, 2.0)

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
			var cost_w := 32.0 if cost >= 100.0 else (28.0 if cost >= 10.0 else 22.0)
			var unlocked := bool(_unlocked_map.get(int(_active_items[si]["kind"]), true))
			draw_string(f_bold, Vector2(ir.position.x + 2.0, ir.position.y + 12.5), "%.0f%s" % [cost, tr("UI_HUD_STL")], HORIZONTAL_ALIGNMENT_CENTER, cost_w, 9, Color(0.86, 0.92, 0.98) if (can_afford and unlocked) else CORAL.lightened(0.25))
			if not unlocked:
				draw_string(f_bold, Vector2(ir.end.x - 31.0, ir.end.y - 5.5), tr("UI_DOCK_LOCK"), HORIZONTAL_ALIGNMENT_CENTER, 29.0, 9, CORAL.lightened(0.28))
			elif si < HOTKEYS.size():
				draw_string(f_bold, Vector2(ir.end.x - 17.0, ir.end.y - 6.0), HOTKEYS[si], HORIZONTAL_ALIGNMENT_CENTER, 15.0, 10, BRASS_HI)
		draw_string(f_bold, Vector2(_demolish_rect.position.x, _demolish_rect.position.y + 17.0), tr("UI_DEMOLISH_BTN").to_upper(), HORIZONTAL_ALIGNMENT_CENTER, _demolish_rect.size.x, 10, CORAL.lightened(0.28))
		draw_string(f_bold, Vector2(_cancel_rect.position.x, _cancel_rect.position.y + 17.0), tr("UI_CONFIRM_NO").to_upper(), HORIZONTAL_ALIGNMENT_CENTER, _cancel_rect.size.x, 10, SNOW)
	if has_focus():
		draw_rect(Rect2(4, 20, size.x - 8, size.y - 24), AMBER, false, 2.0)
