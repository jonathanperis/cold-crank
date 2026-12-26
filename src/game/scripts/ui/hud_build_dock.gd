extends Control

## Bottom-Center Custom-Drawn Trapezoidal Brutalist Build Dock + 3D Miniature Sockets
## + Floating Hover Spec Card.
## Zero blurry 9-slice stretching; pixel-sharp chamfered cast-iron chassis hosting:
##   - Welded top-left Category Nameplate Tab
##   - 5 Category icon sockets with glowing amber bottom LED strip
##   - Up to 7 58x58 recessed 3D miniature sockets (ico_bld_<kind>.png) with Steel cost pill
##     (crimson when unaffordable), brass hotkey keycap (Q..U), and active amber brackets
##   - Contextual Inspector slot seamlessly swapping in when a structure/valve/ruin is selected.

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
const HOTKEYS := ["Q", "W", "E", "R", "T", "Y", "U"]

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
var _hovered_item: Dictionary = {}
var _hovered_slot_idx: int = -1

var build_row: HBoxContainer = null
var items_row: HBoxContainer = null
var inspect_row: HBoxContainer = null
var _cat_btns: Array[Button] = []
var _hover_card: PanelContainer = null
var _hover_title: Label = null
var _hover_cost: Label = null
var _hover_desc: Label = null
var _ico_cache: Dictionary = {}


func _ready() -> void:
	custom_minimum_size = Vector2(768, 96)
	size = Vector2(768, 96)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf"):
		_bold_font = load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-SemiBold.ttf"):
		_semi_font = load("res://assets/fonts/BarlowCondensed-SemiBold.ttf") as Font

	build_row = HBoxContainer.new()
	build_row.position = Vector2(36, 28)
	build_row.size = Vector2(696, 60)
	build_row.alignment = BoxContainer.ALIGNMENT_CENTER
	build_row.add_theme_constant_override("separation", 6)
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

	_build_hover_card()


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
	for c in build_row.get_children():
		c.queue_free()
	_cat_btns.clear()

	for c_idx in range(_categories.size()):
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(46, 52)
		btn.focus_mode = Control.FOCUS_NONE
		btn.tooltip_text = CAT_TITLES[c_idx] if c_idx < CAT_TITLES.size() else tr(_categories[c_idx]["name"])
		var ip: String = "res://assets/ui/" + String(CAT_ICONS[c_idx])
		if ResourceLoader.exists(ip):
			btn.icon = load(ip) as Texture2D
			btn.expand_icon = true
			btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_apply_cat_style(btn, c_idx == _active_cat)
		var captured := c_idx
		btn.pressed.connect(func(): category_selected.emit(captured))
		build_row.add_child(btn)
		_cat_btns.append(btn)

	# Machined vertical steel divider separating categories from 3D miniature build sockets
	var sep_holder := Control.new()
	sep_holder.custom_minimum_size = Vector2(12, 48)
	sep_holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sep_bar := ColorRect.new()
	sep_bar.color = Color(0.36, 0.42, 0.50, 0.90)
	sep_bar.position = Vector2(5, 4)
	sep_bar.size = Vector2(2, 40)
	sep_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sep_holder.add_child(sep_bar)
	build_row.add_child(sep_holder)

	items_row = HBoxContainer.new()
	items_row.add_theme_constant_override("separation", 5)
	items_row.alignment = BoxContainer.ALIGNMENT_CENTER
	items_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	build_row.add_child(items_row)

	populate_items(_active_cat)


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


func _apply_cat_style(btn: Button, active: bool) -> void:
	if active:
		btn.add_theme_stylebox_override("normal", _make_socket_sb(Color(0.22, 0.16, 0.08, 0.98), AMBER, 2, 2))
		btn.add_theme_stylebox_override("hover", _make_socket_sb(Color(0.28, 0.20, 0.10, 0.98), BRASS_HI, 2, 2))
		btn.add_theme_stylebox_override("pressed", _make_socket_sb(Color(0.32, 0.22, 0.09, 0.98), BRASS_HI, 2, 2))
	else:
		btn.add_theme_stylebox_override("normal", _make_socket_sb(Color(0.08, 0.10, 0.13, 0.98), Color(0.28, 0.34, 0.41, 0.95), 1, 2))
		btn.add_theme_stylebox_override("hover", _make_socket_sb(Color(0.13, 0.18, 0.23, 0.98), CYAN, 1, 2))
		btn.add_theme_stylebox_override("pressed", _make_socket_sb(Color(0.20, 0.15, 0.08, 0.98), AMBER, 2, 2))
	btn.modulate = Color.WHITE


func _load_tex(path: String) -> Texture2D:
	if not _ico_cache.has(path):
		_ico_cache[path] = load(path) as Texture2D if ResourceLoader.exists(path) else null
	return _ico_cache[path]


func populate_items(cat_idx: int) -> void:
	_active_cat = clampi(cat_idx, 0, maxi(0, _categories.size() - 1))
	for i in range(_cat_btns.size()):
		_apply_cat_style(_cat_btns[i], i == _active_cat)
		for child in _cat_btns[i].get_children():
			child.queue_free()
		if i == _active_cat:
			var led := ColorRect.new()
			led.color = AMBER
			led.anchor_left = 0.20
			led.anchor_right = 0.80
			led.anchor_top = 1.0
			led.anchor_bottom = 1.0
			led.offset_top = -3
			led.offset_bottom = -1
			led.mouse_filter = Control.MOUSE_FILTER_IGNORE
			_cat_btns[i].add_child(led)

	if items_row == null or _categories.is_empty():
		return
	for ch in items_row.get_children():
		ch.queue_free()
	_hide_hover_card()

	var items: Array = _categories[_active_cat]["items"]
	for i_idx in range(items.size()):
		var item: Dictionary = items[i_idx]
		var kind: int = item["kind"]
		var cost: float = float(item["cost"])
		var hk: String = HOTKEYS[i_idx] if i_idx < HOTKEYS.size() else ""
		var can_afford := _current_steel >= cost
		var is_active := (kind == _active_build_kind)

		var btn := Button.new()
		btn.custom_minimum_size = Vector2(58, 58)
		btn.focus_mode = Control.FOCUS_NONE
		btn.set_meta("bld_kind", kind)
		btn.set_meta("bld_cost", cost)
		if is_active:
			btn.add_theme_stylebox_override("normal", _make_socket_sb(Color(0.20, 0.14, 0.06, 0.98), AMBER, 2, 2))
		else:
			btn.add_theme_stylebox_override("normal", _make_socket_sb(Color(0.055, 0.068, 0.088, 0.98), Color(0.32, 0.38, 0.46, 0.95), 1, 2))
		btn.add_theme_stylebox_override("hover", _make_socket_sb(Color(0.10, 0.15, 0.21, 0.98), CYAN, 2, 2))
		btn.add_theme_stylebox_override("pressed", _make_socket_sb(Color(0.26, 0.18, 0.08, 0.98), AMBER, 2, 2))

		# Real 3D transparent miniature centered inside recessed spotlight cavity
		var tex := _load_tex("res://assets/ui/ico_bld_%d.png" % kind)
		if tex != null:
			var pic := TextureRect.new()
			pic.texture = tex
			pic.set_anchors_preset(Control.PRESET_FULL_RECT)
			pic.offset_left = 4
			pic.offset_top = 4
			pic.offset_right = -4
			pic.offset_bottom = -4
			pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
			if not can_afford:
				pic.modulate = Color(0.75, 0.62, 0.62, 0.85)
			btn.add_child(pic)

		# Top-left compact Steel cost pill (turns coral when unaffordable)
		var cost_bg := ColorRect.new()
		cost_bg.name = "CostBg"
		cost_bg.color = Color(0.03, 0.04, 0.06, 0.90) if can_afford else Color(0.36, 0.08, 0.06, 0.92)
		cost_bg.position = Vector2(2, 2)
		cost_bg.size = Vector2(21 if cost >= 10.0 else 15, 14)
		cost_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
		btn.add_child(cost_bg)
		var cost_lbl := Label.new()
		cost_lbl.name = "CostLbl"
		cost_lbl.text = "%.0f" % cost
		cost_lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
		cost_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		cost_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		if _bold_font != null:
			cost_lbl.add_theme_font_override("font", _bold_font)
		cost_lbl.add_theme_font_size_override("font_size", 10)
		cost_lbl.add_theme_color_override("font_color", Color(0.86, 0.92, 0.98) if can_afford else CORAL.lightened(0.25))
		cost_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cost_bg.add_child(cost_lbl)

		# Bottom-right beveled brass hotkey chip (Q..U)
		if not hk.is_empty():
			var key_bg := ColorRect.new()
			key_bg.color = Color(0.16, 0.12, 0.06, 0.96)
			key_bg.anchor_left = 1.0
			key_bg.anchor_right = 1.0
			key_bg.anchor_top = 1.0
			key_bg.anchor_bottom = 1.0
			key_bg.offset_left = -17
			key_bg.offset_right = -2
			key_bg.offset_top = -17
			key_bg.offset_bottom = -2
			key_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
			btn.add_child(key_bg)
			var key_rim := ReferenceRect.new()
			key_rim.set_anchors_preset(Control.PRESET_FULL_RECT)
			key_rim.border_color = BRASS * Color(1, 1, 1, 0.78)
			key_rim.border_width = 1.0
			key_rim.editor_only = false
			key_rim.mouse_filter = Control.MOUSE_FILTER_IGNORE
			key_bg.add_child(key_rim)
			var key_lbl := Label.new()
			key_lbl.text = hk
			key_lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
			key_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			key_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			if _semi_font != null:
				key_lbl.add_theme_font_override("font", _semi_font)
			key_lbl.add_theme_font_size_override("font_size", 10)
			key_lbl.add_theme_color_override("font_color", BRASS_HI)
			key_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
			key_bg.add_child(key_lbl)

		var captured_item: Dictionary = item
		var captured_idx: int = i_idx
		var captured_hk: String = hk
		btn.pressed.connect(func(): build_item_selected.emit(kind))
		btn.mouse_entered.connect(func(): show_hover_for_slot(captured_idx, captured_item, captured_hk))
		btn.mouse_exited.connect(_hide_hover_card)
		items_row.add_child(btn)

	queue_redraw()


func show_hover_for_slot(slot_idx: int, item: Dictionary, hk: String) -> void:
	_hovered_slot_idx = slot_idx
	_hovered_item = item
	if _hover_card == null or items_row == null:
		return
	var kind: int = item["kind"]
	var cost: float = float(item["cost"])
	var nm: String = tr(item["label"]).split("(")[0].strip_edges()
	_hover_title.text = "%s%s" % [nm, ("  [%s]" % hk) if not hk.is_empty() else ""]
	var can_afford := _current_steel >= cost
	_hover_cost.text = "%.0f STEEL" % cost
	_hover_cost.add_theme_color_override("font_color", SNOW if can_afford else CORAL.lightened(0.2))
	_hover_desc.text = ITEM_SPECS.get(kind, "Constructs structure on 8×8 grid")
	_hover_card.visible = true
	_hover_card.reset_size()
	var card_w := maxf(260.0, _hover_card.size.x)
	var target_x := 290.0 + float(slot_idx) * 63.0 - card_w * 0.45
	target_x = clampf(target_x, 8.0, size.x - card_w - 8.0)
	_hover_card.position = Vector2(target_x, -_hover_card.size.y - 8.0)


func _hide_hover_card() -> void:
	_hovered_slot_idx = -1
	_hovered_item = {}
	if _hover_card != null:
		_hover_card.visible = false


func update_runtime_state(p_steel: float, p_active_build_kind: int, p_inspect_mode: bool) -> void:
	var dirty_kind := (p_active_build_kind != _active_build_kind)
	var dirty_mode := (_inspect_mode != p_inspect_mode)
	var steel_flip := false
	_current_steel = p_steel
	_active_build_kind = p_active_build_kind
	_inspect_mode = p_inspect_mode
	build_row.visible = not p_inspect_mode
	inspect_row.visible = p_inspect_mode
	if p_inspect_mode:
		_hide_hover_card()

	if items_row != null:
		for ch in items_row.get_children():
			if ch is Button and ch.has_meta("bld_cost"):
				var c_val: float = float(ch.get_meta("bld_cost"))
				var k_val: int = int(ch.get_meta("bld_kind"))
				var can := _current_steel >= c_val
				var lbl := ch.get_node_or_null("CostBg/CostLbl") as Label
				var bg := ch.get_node_or_null("CostBg") as ColorRect
				if lbl != null and bg != null:
					var was_can := bg.color.r < 0.2
					if was_can != can:
						steel_flip = true
						bg.color = Color(0.03, 0.04, 0.06, 0.90) if can else Color(0.36, 0.08, 0.06, 0.92)
						lbl.add_theme_color_override("font_color", Color(0.86, 0.92, 0.98) if can else CORAL.lightened(0.25))
				if dirty_kind:
					var active := (k_val == _active_build_kind)
					if active:
						ch.add_theme_stylebox_override("normal", _make_socket_sb(Color(0.20, 0.14, 0.06, 0.98), AMBER, 2, 2))
					else:
						ch.add_theme_stylebox_override("normal", _make_socket_sb(Color(0.055, 0.068, 0.088, 0.98), Color(0.32, 0.38, 0.46, 0.95), 1, 2))
	if dirty_kind or steel_flip or dirty_mode:
		queue_redraw()


func _draw_rivet(p: Vector2, r: float = 2.6) -> void:
	draw_circle(p + Vector2(0.6, 1.0), r + 0.5, Color(0, 0, 0, 0.72))
	draw_circle(p, r, Color(0.32, 0.37, 0.44, 1.0))
	draw_circle(p + Vector2(-r * 0.25, -r * 0.25), r * 0.45, Color(0.86, 0.92, 0.98, 0.92))


func _draw() -> void:
	var f_bold: Font = _bold_font if _bold_font != null else ThemeDB.fallback_font

	# Trapezoidal chamfered cast-iron battleship dock silhouette (zero 9-slice stretching!)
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
	draw_colored_polygon(sh, Color(0, 0, 0, 0.60))
	draw_colored_polygon(hull, STEEL_DARK)

	# Upper bevel band + body sheen
	var body_band := PackedVector2Array([
		Vector2(24, 22), Vector2(w - 29, 22), Vector2(w - 6, 46), Vector2(6, 46),
	])
	draw_colored_polygon(body_band, STEEL_TOP)
	draw_rect(Rect2(6, 46, w - 12, h - 50), STEEL_BODY)
	# Subtle recessed floor trough under socket row
	draw_rect(Rect2(24, 26, w - 48, h - 34), Color(0.038, 0.048, 0.062, 0.75))
	draw_rect(Rect2(24, 26, w - 48, h - 34), Color(0.24, 0.30, 0.37, 0.85), false, 1.0)

	# Crisp outer bevel & frost-lit top rim
	var closed := PackedVector2Array()
	closed.append_array(hull)
	closed.append(hull[0])
	draw_polyline(closed, Color(0.02, 0.03, 0.04, 1.0), 2.5)
	draw_polyline(PackedVector2Array([Vector2(31, 2), Vector2(213, 2), Vector2(225, 22), Vector2(w - 29, 22)]), RIM_HI * Color(1, 1, 1, 0.72), 1.5)
	draw_line(Vector2(6, h - 6), Vector2(w - 6, h - 6), Color(0.03, 0.04, 0.05, 0.9), 2.0)

	# Welded Category Nameplate Tab
	var tab_txt: String = "STRUCTURE INSPECTOR" if _inspect_mode else (String(CAT_TITLES[_active_cat]) if _active_cat < CAT_TITLES.size() else "BUILD")
	var tab_col := CYAN if _inspect_mode else AMBER
	draw_rect(Rect2(38, 4, 168, 15), Color(0.055, 0.068, 0.088, 0.95))
	draw_string(f_bold, Vector2(38, 16), tab_txt, HORIZONTAL_ALIGNMENT_CENTER, 168, 12, tab_col)

	for rp in [Vector2(34, 11), Vector2(210, 11), Vector2(14, 83), Vector2(w - 14, 83), Vector2(14, 52), Vector2(w - 14, 52)]:
		_draw_rivet(rp, 2.4)
