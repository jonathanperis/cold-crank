extends Node3D

const OVERLAY_MIN_X := -64
const OVERLAY_MIN_Y := -64
const OVERLAY_SIZE := 128

# 3 compact categories so all tools fit cleanly inside 1280x720 & Steam Deck 1280x800 (zero overflow)
const BUILD_CATEGORIES: Array[Dictionary] = [
	{"name": "Térmico", "items": [
		{"kind": 21, "label": "Poço (15)"},
		{"kind": 3, "label": "Refinaria (30)"},
		{"kind": 22, "label": "Duto (2)"},
		{"kind": 23, "label": "Válvula (5)"},
		{"kind": 24, "label": "Tanque (20)"},
		{"kind": 1, "label": "Caldeira (30)"},
	]},
	{"name": "Base/Ind.", "items": [
		{"kind": 2, "label": "Habitação (25)"},
		{"kind": 4, "label": "Estufa (30)"},
		{"kind": 25, "label": "Refeitório (15)"},
		{"kind": 26, "label": "Fundição (30)"},
		{"kind": 27, "label": "Garagem (30)"},
	]},
	{"name": "Vias", "items": [
		{"kind": 101, "label": "Compactada (1)"},
		{"kind": 102, "label": "Concreto (3)"},
		{"kind": 103, "label": "Corredor Aq. (6)"},
	]},
]

var _build_items_flat: Array[Dictionary] = []
var _build_cat_index: int = 0

var skip_auto_init: bool = false
var sim: Node = null

var _last_active_speed: int = 1
var _overlay_mode: int = 0 # 0=off, 1=F1 Calor, 2=F2 Diesel, 3=F3 Neve/Vias
var _additive_diesel: bool = false
var _blizzard_mode: bool = false
var _build_mode: bool = false
var _build_index: int = 0
var _rotation_step_45: int = 0
var _selected_entity_raw: int = 0

var _overlay_dirty: bool = true
var _overlay_timer: float = 0.0
var _surface_timer: float = 0.0
var _overlay_image: Image = null
var _overlay_texture: ImageTexture = null
var _surface_image: Image = null
var _surface_texture: ImageTexture = null

var _hud_resources: Label = null
var _hud_clock: Label = null
var _hud_alerts_panel: PanelContainer = null
var _hud_alerts_label: Label = null
var _hud_inspector: Label = null
var _hud_build_row: HBoxContainer = null
var _hud_build_items_row: HBoxContainer = null
var _hud_inspect_row: HBoxContainer = null
var _hud_f1_btn: Button = null
var _hud_f2_btn: Button = null
var _hud_f3_btn: Button = null

@onready var _camera_rig: Node3D = $TacticalCameraRig
@onready var _ground_mesh: MeshInstance3D = $GroundMesh
@onready var _buildings_mmi: MultiMeshInstance3D = $BuildingsMultiMesh
@onready var _citizens_mmi: MultiMeshInstance3D = $CitizensMultiMesh
@onready var _vehicles_mmi: MultiMeshInstance3D = $VehiclesMultiMesh
@onready var _overlay_mesh: MeshInstance3D = $OverlayMesh
@onready var _ghost_preview: MeshInstance3D = $GhostPreview
@onready var _selection_ring: MeshInstance3D = $SelectionRing


func _ready() -> void:
	_build_items_flat.clear()
	for cat in BUILD_CATEGORIES:
		for item in cat["items"]:
			_build_items_flat.append(item)
	_setup_multimeshes()
	_build_hud()
	if not skip_auto_init:
		_create_sim_bridge()
		sim.init_m1_starter_city(0x1337C01DC2A4)
		_refresh_visuals()
		_update_surface_texture()
		_refresh_hud()


func _create_sim_bridge() -> void:
	if sim != null:
		return
	sim = ClassDB.instantiate("ColdCrankSimBridge") as Node
	sim.name = "ColdCrankSimBridge"
	add_child(sim)


func _setup_multimeshes() -> void:
	_buildings_mmi.multimesh = _make_box_multimesh(Vector3(1.0, 1.0, 1.0), 0.72, 0.22)
	_citizens_mmi.multimesh = _make_box_multimesh(Vector3(0.45, 0.9, 0.45), 0.65, 0.0)
	_vehicles_mmi.multimesh = _make_box_multimesh(Vector3(1.0, 1.0, 1.0), 0.58, 0.35)


func _make_box_multimesh(box_size: Vector3, rough: float, metal: float) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var mesh := BoxMesh.new()
	mesh.size = box_size
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = rough
	mat.metallic = metal
	mesh.material = mat
	mm.mesh = mesh
	return mm


func _process(delta: float) -> void:
	if sim == null:
		return
	sim.step_real_time(delta)
	_refresh_visuals()

	_surface_timer += delta
	if _surface_timer >= 0.35:
		_surface_timer = 0.0
		_update_surface_texture()

	if _overlay_mode != 0:
		_overlay_timer += delta
		if _overlay_dirty or _overlay_timer >= 0.25:
			_overlay_timer = 0.0
			_overlay_dirty = false
			_update_overlay_texture()

	_update_ghost_preview()
	_refresh_hud()


func _refresh_visuals() -> void:
	var b_count: int = sim.get_building_count()
	var b_buf: PackedFloat32Array = sim.get_building_multimesh_buffer()
	if _buildings_mmi.multimesh.instance_count != b_count:
		_buildings_mmi.multimesh.instance_count = b_count
	if b_buf.size() == b_count * 16:
		_buildings_mmi.multimesh.buffer = b_buf

	var c_count: int = sim.get_citizen_count()
	var c_buf: PackedFloat32Array = sim.get_citizen_multimesh_buffer()
	if _citizens_mmi.multimesh.instance_count != c_count:
		_citizens_mmi.multimesh.instance_count = c_count
	if c_buf.size() == c_count * 16:
		_citizens_mmi.multimesh.buffer = c_buf

	var v_count: int = sim.get_vehicle_count()
	var v_buf: PackedFloat32Array = sim.get_vehicle_multimesh_buffer()
	if _vehicles_mmi.multimesh.instance_count != v_count:
		_vehicles_mmi.multimesh.instance_count = v_count
	if v_buf.size() == v_count * 16:
		_vehicles_mmi.multimesh.buffer = v_buf


func _update_surface_texture() -> void:
	var bytes: PackedByteArray = sim.get_surface_rgba8(OVERLAY_MIN_X, OVERLAY_MIN_Y, OVERLAY_SIZE, OVERLAY_SIZE)
	if bytes.size() != OVERLAY_SIZE * OVERLAY_SIZE * 4:
		return
	var mat := _ground_mesh.material_override as ShaderMaterial
	if mat == null:
		return
	if _surface_image == null:
		_surface_image = Image.create_from_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		_surface_texture = ImageTexture.create_from_image(_surface_image)
		mat.set_shader_parameter("surface_tex", _surface_texture)
		mat.set_shader_parameter("has_surface_tex", 1.0)
	else:
		_surface_image.set_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		_surface_texture.update(_surface_image)


func _update_overlay_texture() -> void:
	if _overlay_mode == 0:
		_overlay_mesh.visible = false
		return
	var bytes: PackedByteArray = sim.get_overlay_rgba8(_overlay_mode, OVERLAY_MIN_X, OVERLAY_MIN_Y, OVERLAY_SIZE, OVERLAY_SIZE)
	if bytes.size() != OVERLAY_SIZE * OVERLAY_SIZE * 4:
		return
	if _overlay_image == null:
		_overlay_image = Image.create_from_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		_overlay_texture = ImageTexture.create_from_image(_overlay_image)
		var mat := _overlay_mesh.material_override as ShaderMaterial
		if mat != null:
			mat.set_shader_parameter("overlay_tex", _overlay_texture)
	else:
		_overlay_image.set_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		_overlay_texture.update(_overlay_image)
	_overlay_mesh.visible = true


func _update_ghost_preview() -> void:
	_ghost_preview.visible = _build_mode
	if not _build_mode:
		return
	var mouse_pos := get_viewport().get_mouse_position()
	var tile: Vector2i = _camera_rig.screen_to_ground_tile(mouse_pos)
	_ghost_preview.position = Vector3(float(tile.x) + 0.5, 1.5, float(tile.y) + 0.5)
	_ghost_preview.rotation = Vector3(0.0, float(_rotation_step_45) * (PI / 4.0), 0.0)


func _unhandled_input(event: InputEvent) -> void:
	if sim == null:
		return
	if event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo:
			return
		match k.keycode:
			KEY_SPACE: _toggle_pause()
			KEY_Z: _set_speed(1)
			KEY_X: _set_speed(2)
			KEY_C: _set_speed(4)
			KEY_MINUS: _step_speed(-1)
			KEY_EQUAL: _step_speed(1)
			KEY_F1: _toggle_overlay(1)
			KEY_F2: _toggle_overlay(2)
			KEY_F3: _toggle_overlay(3)
			KEY_B:
				if not _build_mode:
					_build_mode = true
				else:
					_build_index = (_build_index + 1) % _build_items_flat.size()
			KEY_R:
				if _build_mode:
					_rotation_step_45 = (_rotation_step_45 + 1) % 8
			KEY_ESCAPE:
				if _build_mode:
					_build_mode = false
				else:
					_clear_selection()
			KEY_V:
				_additive_diesel = not _additive_diesel
				sim.toggle_additive_diesel(_additive_diesel)
				_overlay_dirty = true
			KEY_K:
				_blizzard_mode = not _blizzard_mode
				sim.set_ambient_temp(-42.0 if _blizzard_mode else -15.0)
				_overlay_dirty = true
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if not mb.pressed:
			return
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			if _build_mode:
				_build_mode = false
			else:
				_clear_selection()
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			var tile: Vector2i = _camera_rig.screen_to_ground_tile(mb.position)
			if _build_mode:
				var kind: int = _build_items_flat[_build_index]["kind"]
				if kind >= 100:
					sim.place_road(tile.x, tile.y, kind - 100)
					_update_surface_texture()
				else:
					sim.place_building(tile.x, tile.y, kind, _rotation_step_45)
				_overlay_dirty = true
				_refresh_visuals()
			else:
				var ent: int = sim.get_entity_at_tile(tile.x, tile.y)
				if ent != 0:
					_selected_entity_raw = ent
					_selection_ring.visible = true
					_selection_ring.position = Vector3(float(tile.x) + 0.5, 0.2, float(tile.y) + 0.5)
				else:
					_clear_selection()


func _clear_selection() -> void:
	_selected_entity_raw = 0
	_selection_ring.visible = false


func _toggle_pause() -> void:
	if sim.get_speed() == 0:
		sim.set_speed(_last_active_speed)
	else:
		_last_active_speed = sim.get_speed()
		sim.set_speed(0)


func _set_speed(speed_code: int) -> void:
	_last_active_speed = speed_code
	sim.set_speed(speed_code)


func _step_speed(dir: int) -> void:
	var levels := [0, 1, 2, 4]
	var cur: int = sim.get_speed()
	var idx := levels.find(cur)
	if idx < 0:
		idx = 1
	idx = clampi(idx + dir, 0, levels.size() - 1)
	if levels[idx] > 0:
		_last_active_speed = levels[idx]
	sim.set_speed(levels[idx])


func _toggle_overlay(mode: int) -> void:
	_overlay_mode = 0 if _overlay_mode == mode else mode
	_overlay_dirty = true
	_update_overlay_texture()


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "HudLayer"
	add_child(layer)

	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.102, 0.122, 0.141, 0.90) # #1A1F24
	bg.border_color = Color(0.29, 0.314, 0.337, 1.0)
	bg.set_border_width_all(1)
	bg.content_margin_left = 8
	bg.content_margin_right = 8
	bg.content_margin_top = 4
	bg.content_margin_bottom = 4

	var alert_bg := bg.duplicate() as StyleBoxFlat
	alert_bg.border_color = Color(0.851, 0.220, 0.161, 1.0)

	# Top bar (<8% height)
	var top_bar := PanelContainer.new()
	top_bar.add_theme_stylebox_override("panel", bg)
	top_bar.anchor_left = 0.0
	top_bar.anchor_right = 1.0
	top_bar.offset_left = 8
	top_bar.offset_top = 6
	top_bar.offset_right = -8
	top_bar.offset_bottom = 44
	layer.add_child(top_bar)

	var top_row := HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 12)
	top_bar.add_child(top_row)

	_hud_resources = Label.new()
	_hud_resources.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_resources.add_theme_color_override("font_color", Color(0.863, 0.902, 0.933))
	top_row.add_child(_hud_resources)

	_hud_clock = Label.new()
	_hud_clock.add_theme_color_override("font_color", Color(0.949, 0.624, 0.239))
	top_row.add_child(_hud_clock)

	var pause_btn := Button.new()
	pause_btn.text = "||"
	pause_btn.pressed.connect(_toggle_pause)
	top_row.add_child(pause_btn)

	for spd in [1, 2, 4]:
		var btn := Button.new()
		btn.text = "%dx" % spd
		btn.pressed.connect(func(): _set_speed(spd))
		top_row.add_child(btn)

	# Right-edge alert stack (hidden when empty)
	_hud_alerts_panel = PanelContainer.new()
	_hud_alerts_panel.add_theme_stylebox_override("panel", alert_bg)
	_hud_alerts_panel.anchor_left = 1.0
	_hud_alerts_panel.anchor_right = 1.0
	_hud_alerts_panel.offset_left = -240
	_hud_alerts_panel.offset_top = 52
	_hud_alerts_panel.offset_right = -8
	_hud_alerts_panel.offset_bottom = 132
	_hud_alerts_panel.visible = false
	layer.add_child(_hud_alerts_panel)

	_hud_alerts_label = Label.new()
	_hud_alerts_label.add_theme_color_override("font_color", Color(0.98, 0.80, 0.72))
	_hud_alerts_panel.add_child(_hud_alerts_label)

	# Bottom dock (<7% height)
	var bot_bar := PanelContainer.new()
	bot_bar.add_theme_stylebox_override("panel", bg)
	bot_bar.anchor_left = 0.0
	bot_bar.anchor_right = 1.0
	bot_bar.anchor_top = 1.0
	bot_bar.anchor_bottom = 1.0
	bot_bar.offset_left = 8
	bot_bar.offset_top = -46
	bot_bar.offset_right = -8
	bot_bar.offset_bottom = -6
	layer.add_child(bot_bar)

	var bot_root := HBoxContainer.new()
	bot_root.add_theme_constant_override("separation", 8)
	bot_bar.add_child(bot_root)

	_hud_f1_btn = Button.new()
	_hud_f1_btn.text = "F1 Calor"
	_hud_f1_btn.pressed.connect(func(): _toggle_overlay(1))
	bot_root.add_child(_hud_f1_btn)

	_hud_f2_btn = Button.new()
	_hud_f2_btn.text = "F2 Diesel"
	_hud_f2_btn.pressed.connect(func(): _toggle_overlay(2))
	bot_root.add_child(_hud_f2_btn)

	_hud_f3_btn = Button.new()
	_hud_f3_btn.text = "F3 Neve"
	_hud_f3_btn.pressed.connect(func(): _toggle_overlay(3))
	bot_root.add_child(_hud_f3_btn)

	_hud_build_row = HBoxContainer.new()
	_hud_build_row.add_theme_constant_override("separation", 6)
	_hud_build_row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bot_root.add_child(_hud_build_row)

	for c_idx in range(BUILD_CATEGORIES.size()):
		var cat_btn := Button.new()
		cat_btn.text = BUILD_CATEGORIES[c_idx]["name"]
		var captured_cat := c_idx
		cat_btn.pressed.connect(func():
			_build_cat_index = captured_cat
			_populate_build_category_buttons()
		)
		_hud_build_row.add_child(cat_btn)

	_hud_build_items_row = HBoxContainer.new()
	_hud_build_items_row.add_theme_constant_override("separation", 4)
	_hud_build_items_row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_build_row.add_child(_hud_build_items_row)
	_populate_build_category_buttons()

	_hud_inspect_row = HBoxContainer.new()
	_hud_inspect_row.add_theme_constant_override("separation", 8)
	_hud_inspect_row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_inspect_row.visible = false
	bot_root.add_child(_hud_inspect_row)

	_hud_inspector = Label.new()
	_hud_inspector.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_inspector.add_theme_color_override("font_color", Color(0.863, 0.902, 0.933))
	_hud_inspect_row.add_child(_hud_inspector)

	var valve_btn := Button.new()
	valve_btn.text = "Abrir/Fechar"
	valve_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.toggle_valve_open(_selected_entity_raw)
			_overlay_dirty = true
	)
	_hud_inspect_row.add_child(valve_btn)

	var prio_btn := Button.new()
	prio_btn.text = "Prioridade"
	prio_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.cycle_valve_priority(_selected_entity_raw)
	)
	_hud_inspect_row.add_child(prio_btn)

	var fluid_btn := Button.new()
	fluid_btn.text = "Fluido"
	fluid_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.cycle_valve_fluid(_selected_entity_raw)
			_overlay_dirty = true
	)
	_hud_inspect_row.add_child(fluid_btn)

	var shift_btn := Button.new()
	shift_btn.text = "Turno"
	shift_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.cycle_building_shift_mode(_selected_entity_raw)
	)
	_hud_inspect_row.add_child(shift_btn)


func _populate_build_category_buttons() -> void:
	if _hud_build_items_row == null:
		return
	for child in _hud_build_items_row.get_children():
		child.queue_free()
	var items: Array = BUILD_CATEGORIES[_build_cat_index]["items"]
	for item in items:
		var btn := Button.new()
		btn.text = item["label"]
		var target_kind: int = item["kind"]
		btn.pressed.connect(func():
			_clear_selection()
			for fi in range(_build_items_flat.size()):
				if int(_build_items_flat[fi]["kind"]) == target_kind:
					_build_index = fi
					break
			_build_mode = true
		)
		_hud_build_items_row.add_child(btn)


func _refresh_hud() -> void:
	if _hud_resources == null or sim == null:
		return
	var eco: PackedFloat32Array = sim.get_economy_snapshot()
	if eco.size() == 16:
		_hud_resources.text = "Aço %.0f | Petr %.0f | Dies %.0f/%.0f | Com %.0f/%.0f | Op%d Eng%d Mot%d Sol%d | Mor %.0f%%" % [
			eco[0], eco[1], eco[2], eco[3], eco[4], eco[5],
			int(eco[7]), int(eco[8]), int(eco[9]), int(eco[10]), eco[6]
		]
	var spd: int = sim.get_speed()
	var spd_txt := "PAUSA" if spd == 0 else "%dx" % spd
	_hud_clock.text = "%.0f°C | %s | %s | %d FPS" % [
		sim.get_ambient_temp(),
		sim.get_clock_string(),
		spd_txt,
		Engine.get_frames_per_second()
	]

	var alert_txt: String = sim.get_alert_summary()
	_hud_alerts_panel.visible = not alert_txt.is_empty()
	_hud_alerts_label.text = alert_txt

	var inspecting := _selected_entity_raw != 0
	_hud_build_row.visible = not inspecting
	_hud_inspect_row.visible = inspecting
	if inspecting:
		_hud_inspector.text = sim.get_selected_inspector_text(_selected_entity_raw)

	if _hud_f1_btn != null:
		_hud_f1_btn.modulate = Color(0.95, 0.62, 0.24) if _overlay_mode == 1 else Color.WHITE
	if _hud_f2_btn != null:
		_hud_f2_btn.modulate = Color(0.25, 0.82, 0.91) if _overlay_mode == 2 else Color.WHITE
	if _hud_f3_btn != null:
		_hud_f3_btn.modulate = Color(0.45, 0.85, 0.55) if _overlay_mode == 3 else Color.WHITE
