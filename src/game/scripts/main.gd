extends Node3D

const OVERLAY_MIN_X := -64
const OVERLAY_MIN_Y := -64
const OVERLAY_SIZE := 128

const BUILD_KINDS: Array[int] = [1, 2, 3, 6, 7]
const BUILD_NAMES: Array[String] = ["Boiler", "Housing", "Refinery", "Radar", "Bunker"]

var skip_auto_init: bool = false
var sim: Node = null

var _last_active_speed: int = 1
var _overlay_mode: int = 0 # 0 = off, 1 = F1 thermal, 2 = F2 diesel
var _additive_diesel: bool = false
var _blizzard_mode: bool = false
var _build_mode: bool = false
var _build_index: int = 0
var _rotation_step_45: int = 0
var _overlay_dirty: bool = true
var _overlay_timer: float = 0.0
var _overlay_image: Image = null
var _overlay_texture: ImageTexture = null

var _hud_status: Label = null
var _hud_sub: Label = null
var _hud_pause_btn: Button = null
var _hud_f1_btn: Button = null
var _hud_f2_btn: Button = null
var _hud_build_btn: Button = null

@onready var _camera_rig: Node3D = $TacticalCameraRig
@onready var _buildings_mmi: MultiMeshInstance3D = $BuildingsMultiMesh
@onready var _citizens_mmi: MultiMeshInstance3D = $CitizensMultiMesh
@onready var _overlay_mesh: MeshInstance3D = $OverlayMesh
@onready var _ghost_preview: MeshInstance3D = $GhostPreview


func _ready() -> void:
	_setup_multimeshes()
	_build_hud()
	if not skip_auto_init:
		_create_sim_bridge()
		sim.init_demo_world(0x1337C01DC2A4, 1000)
		_refresh_visuals()
		_refresh_hud()


func _create_sim_bridge() -> void:
	if sim != null:
		return
	sim = ClassDB.instantiate("ColdCrankSimBridge") as Node
	sim.name = "ColdCrankSimBridge"
	add_child(sim)


func _setup_multimeshes() -> void:
	var b_mm := MultiMesh.new()
	b_mm.transform_format = MultiMesh.TRANSFORM_3D
	b_mm.use_colors = true
	var b_mesh := BoxMesh.new()
	b_mesh.size = Vector3(1.0, 1.0, 1.0)
	var b_mat := StandardMaterial3D.new()
	b_mat.vertex_color_use_as_albedo = true
	b_mat.roughness = 0.72
	b_mat.metallic = 0.18
	b_mesh.material = b_mat
	b_mm.mesh = b_mesh
	_buildings_mmi.multimesh = b_mm

	var c_mm := MultiMesh.new()
	c_mm.transform_format = MultiMesh.TRANSFORM_3D
	c_mm.use_colors = true
	var c_mesh := BoxMesh.new()
	c_mesh.size = Vector3(0.45, 0.9, 0.45)
	var c_mat := StandardMaterial3D.new()
	c_mat.vertex_color_use_as_albedo = true
	c_mat.roughness = 0.65
	c_mesh.material = c_mat
	c_mm.mesh = c_mesh
	_citizens_mmi.multimesh = c_mm


func _process(delta: float) -> void:
	if sim == null:
		return
	sim.step_real_time(delta)
	_refresh_visuals()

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
			KEY_SPACE:
				_toggle_pause()
			KEY_Z:
				_set_speed(1)
			KEY_X:
				_set_speed(2)
			KEY_C:
				_set_speed(4)
			KEY_MINUS:
				_step_speed(-1)
			KEY_EQUAL:
				_step_speed(1)
			KEY_F1:
				_toggle_overlay(1)
			KEY_F2:
				_toggle_overlay(2)
			KEY_B:
				if not _build_mode:
					_build_mode = true
				else:
					_build_index = (_build_index + 1) % BUILD_KINDS.size()
			KEY_R:
				if _build_mode:
					_rotation_step_45 = (_rotation_step_45 + 1) % 8
			KEY_ESCAPE:
				_build_mode = false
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
		if mb.pressed and _build_mode:
			if mb.button_index == MOUSE_BUTTON_RIGHT:
				_build_mode = false
			elif mb.button_index == MOUSE_BUTTON_LEFT:
				var tile: Vector2i = _camera_rig.screen_to_ground_tile(mb.position)
				var kind := BUILD_KINDS[_build_index]
				sim.place_building(tile.x, tile.y, kind, _rotation_step_45)
				_overlay_dirty = true
				_refresh_visuals()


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

	var bg_style := StyleBoxFlat.new()
	bg_style.bg_color = Color(0.102, 0.122, 0.141, 0.90) # #1A1F24
	bg_style.border_color = Color(0.29, 0.314, 0.337, 1.0)
	bg_style.set_border_width_all(1)
	bg_style.content_margin_left = 10
	bg_style.content_margin_right = 10
	bg_style.content_margin_top = 6
	bg_style.content_margin_bottom = 6

	var top_bar := PanelContainer.new()
	top_bar.add_theme_stylebox_override("panel", bg_style)
	top_bar.anchor_left = 0.0
	top_bar.anchor_right = 1.0
	top_bar.offset_left = 8
	top_bar.offset_top = 8
	top_bar.offset_right = -8
	top_bar.offset_bottom = 52
	layer.add_child(top_bar)

	var top_row := HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 16)
	top_bar.add_child(top_row)

	_hud_status = Label.new()
	_hud_status.text = "COLD CRANK M0b"
	_hud_status.add_theme_color_override("font_color", Color(0.949, 0.624, 0.239)) # #F29F3D
	top_row.add_child(_hud_status)

	_hud_sub = Label.new()
	_hud_sub.text = "Initializing..."
	_hud_sub.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_sub.add_theme_color_override("font_color", Color(0.863, 0.902, 0.933))
	top_row.add_child(_hud_sub)

	_hud_pause_btn = Button.new()
	_hud_pause_btn.text = "Pause (Space)"
	_hud_pause_btn.pressed.connect(_toggle_pause)
	top_row.add_child(_hud_pause_btn)

	for spd in [1, 2, 4]:
		var btn := Button.new()
		btn.text = "%dx" % spd
		btn.pressed.connect(func(): _set_speed(spd))
		top_row.add_child(btn)

	var bot_bar := PanelContainer.new()
	bot_bar.add_theme_stylebox_override("panel", bg_style)
	bot_bar.anchor_left = 0.0
	bot_bar.anchor_right = 1.0
	bot_bar.anchor_top = 1.0
	bot_bar.anchor_bottom = 1.0
	bot_bar.offset_left = 8
	bot_bar.offset_top = -48
	bot_bar.offset_right = -8
	bot_bar.offset_bottom = -8
	layer.add_child(bot_bar)

	var bot_row := HBoxContainer.new()
	bot_row.add_theme_constant_override("separation", 10)
	bot_bar.add_child(bot_row)

	_hud_f1_btn = Button.new()
	_hud_f1_btn.text = "F1 Calor"
	_hud_f1_btn.pressed.connect(func(): _toggle_overlay(1))
	bot_row.add_child(_hud_f1_btn)

	_hud_f2_btn = Button.new()
	_hud_f2_btn.text = "F2 Diesel"
	_hud_f2_btn.pressed.connect(func(): _toggle_overlay(2))
	bot_row.add_child(_hud_f2_btn)

	_hud_build_btn = Button.new()
	_hud_build_btn.text = "B Construir"
	_hud_build_btn.pressed.connect(func():
		if not _build_mode:
			_build_mode = true
		else:
			_build_index = (_build_index + 1) % BUILD_KINDS.size()
	)
	bot_row.add_child(_hud_build_btn)

	var hint := Label.new()
	hint.text = "WASD Pan | Q/E Giro 360° | Scroll Zoom 45°-80° | R Girar 45° | V Aditivado | K Nevasca"
	hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	hint.add_theme_color_override("font_color", Color(0.60, 0.67, 0.73))
	bot_row.add_child(hint)


func _refresh_hud() -> void:
	if _hud_status == null or sim == null:
		return
	var shift_label := "DIA" if sim.get_shift_phase() == 0 else "NOITE"
	var spd: int = sim.get_speed()
	var spd_label := "PAUSA 0x" if spd == 0 else "%dx" % spd
	var diesel_label := "ADITIVADO" if _additive_diesel else "COMUM"
	_hud_status.text = "%.1f°C | D%d %s | %s | %s" % [sim.get_ambient_temp(), sim.get_day_number(), shift_label, spd_label, diesel_label]
	_hud_sub.text = "Tick %d | Pred %d | Cid %d | Chunks %d | Pitch %.0f° | %d FPS" % [
		sim.get_tick(),
		sim.get_building_count(),
		sim.get_citizen_count(),
		sim.get_active_chunk_count(),
		_camera_rig.get_pitch_deg(),
		Engine.get_frames_per_second()
	]
	if _hud_build_btn != null:
		_hud_build_btn.text = "B %s (%d°)" % [BUILD_NAMES[_build_index], _rotation_step_45 * 45] if _build_mode else "B Construir"
	if _hud_f1_btn != null:
		_hud_f1_btn.modulate = Color(0.95, 0.62, 0.24) if _overlay_mode == 1 else Color.WHITE
	if _hud_f2_btn != null:
		_hud_f2_btn.modulate = Color(0.25, 0.82, 0.91) if _overlay_mode == 2 else Color.WHITE
