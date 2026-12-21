extends Node3D

const OVERLAY_MIN_X := -64
const OVERLAY_MIN_Y := -64
const OVERLAY_SIZE := 128

const AMBER := Color(0.949, 0.624, 0.239, 1.0) # #F29F3D
const CYAN := Color(0.247, 0.820, 0.910, 1.0)  # #3FD1E8
const RED := Color(0.851, 0.220, 0.161, 1.0)   # #D93829
const SNOW_TEXT := Color(0.863, 0.902, 0.933, 1.0)

const BUILD_CATEGORIES: Array[Dictionary] = [
	{"name": "Térmico", "items": [
		{"kind": 21, "label": "Poço (15)", "cost": 15.0},
		{"kind": 3, "label": "Refinaria (30)", "cost": 30.0},
		{"kind": 22, "label": "Duto (2)", "cost": 2.0},
		{"kind": 23, "label": "Válvula (5)", "cost": 5.0},
		{"kind": 24, "label": "Tanque (20)", "cost": 20.0},
		{"kind": 1, "label": "Caldeira (30)", "cost": 30.0},
	]},
	{"name": "Base/Ind.", "items": [
		{"kind": 2, "label": "Habitação (25)", "cost": 25.0},
		{"kind": 4, "label": "Estufa (30)", "cost": 30.0},
		{"kind": 25, "label": "Refeitório (15)", "cost": 15.0},
		{"kind": 26, "label": "Fundição (30)", "cost": 30.0},
		{"kind": 27, "label": "Garagem (30)", "cost": 30.0},
	]},
	{"name": "T2 / Clima", "items": [
		{"kind": 28, "label": "Pl. Química (45)", "cost": 45.0},
		{"kind": 29, "label": "Ref. Adit. (50)", "cost": 50.0},
		{"kind": 31, "label": "Duto Aq. (6)", "cost": 6.0},
		{"kind": 5, "label": "Hospital (40)", "cost": 40.0},
		{"kind": 6, "label": "Radar (30)", "cost": 30.0},
		{"kind": 32, "label": "Esc. Téc. (35)", "cost": 35.0},
		{"kind": 33, "label": "C. Cond. (35)", "cost": 35.0},
	]},
	{"name": "Vias", "items": [
		{"kind": 101, "label": "Compactada (1)", "cost": 1.0},
		{"kind": 102, "label": "Concreto (3)", "cost": 3.0},
		{"kind": 103, "label": "Corredor Aq. (6)", "cost": 6.0},
	]},
]

var _build_items_flat: Array[Dictionary] = []
var _build_cat_index: int = 0

var skip_auto_init: bool = false
var sim: Node = null

var _last_active_speed: int = 1
var _overlay_mode: int = 0
var _additive_diesel: bool = false
var _blizzard_mode: bool = false
var _build_mode: bool = false
var _build_index: int = 0
var _rotation_step_45: int = 0
var _selected_entity_raw: int = 0
var _is_drag_painting: bool = false
var _last_drag_tile: Vector2i = Vector2i(99999, 99999)
var _day_blend: float = 1.0
var _follow_entity_raw: int = 0
var _climate_cycle_idx: int = 0

var _snow_particles: CPUParticles3D = null
var _hud_forecast: Label = null
var _hud_policy_btn: Button = null
var _hud_voices_btn: Button = null
var _hud_citizen_panel: PanelContainer = null
var _hud_citizen_text: Label = null
var _hud_follow_btn: Button = null

var _overlay_dirty: bool = true
var _overlay_timer: float = 0.0
var _surface_timer: float = 0.0
var _overlay_image: Image = null
var _overlay_texture: ImageTexture = null
var _surface_image: Image = null
var _surface_texture: ImageTexture = null
var _ghost_mat: StandardMaterial3D = null

var _hud_top_panel: PanelContainer = null
var _hud_top_style: StyleBoxFlat = null
var _hud_resources: Label = null
var _hud_clock: Label = null
var _hud_pause_badge: Label = null
var _hud_speed_btns: Dictionary = {}
var _hud_cat_btns: Array[Button] = []
var _hud_alerts_panel: PanelContainer = null
var _hud_alerts_btn: Button = null
var _hud_inspector: Label = null
var _hud_build_row: HBoxContainer = null
var _hud_build_items_row: HBoxContainer = null
var _hud_inspect_row: HBoxContainer = null
var _hud_f1_btn: Button = null
var _hud_f2_btn: Button = null
var _hud_f3_btn: Button = null

@onready var _camera_rig: Node3D = $TacticalCameraRig
@onready var _world_env: WorldEnvironment = $WorldEnvironment
@onready var _sun_light: DirectionalLight3D = $DirectionalLight3D
@onready var _boiler_light: OmniLight3D = $BoilerLight
@onready var _ground_mesh: MeshInstance3D = $GroundMesh
@onready var _buildings_mmi: MultiMeshInstance3D = $BuildingsMultiMesh
@onready var _details_mmi: MultiMeshInstance3D = $DetailsMultiMesh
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
	_setup_snow_particles()
	_build_hud()
	if not skip_auto_init:
		_create_sim_bridge()
		sim.init_m2_blizzard_city(0x1337C01DC2A4)
		_camera_rig.position = Vector3(-1.0, 0.0, -3.0)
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
	var brutalist_shader := load("res://shaders/building_greybox.gdshader") as Shader
	var b_mat := ShaderMaterial.new()
	b_mat.shader = brutalist_shader

	_buildings_mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), b_mat)
	_details_mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), b_mat)
	_vehicles_mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), b_mat)

	var c_mat := StandardMaterial3D.new()
	c_mat.vertex_color_use_as_albedo = true
	c_mat.roughness = 0.65
	_citizens_mmi.multimesh = _make_box_multimesh_mat(Vector3(0.45, 0.9, 0.45), c_mat)

	_ghost_mat = StandardMaterial3D.new()
	_ghost_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ghost_mat.albedo_color = Color(CYAN.r, CYAN.g, CYAN.b, 0.45)
	_ghost_preview.material_override = _ghost_mat


func _make_box_multimesh_mat(box_size: Vector3, mat: Material) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var mesh := BoxMesh.new()
	mesh.size = box_size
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

	_update_lighting_and_atmosphere(delta)
	_update_ghost_preview()
	_refresh_hud()


func _setup_snow_particles() -> void:
	_snow_particles = CPUParticles3D.new()
	_snow_particles.name = "BlizzardSnow"
	_snow_particles.amount = 380
	_snow_particles.lifetime = 2.6
	_snow_particles.preprocess = 1.2
	_snow_particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_snow_particles.emission_box_extents = Vector3(52.0, 3.0, 52.0)
	_snow_particles.position = Vector3(0.0, 22.0, 0.0)
	_snow_particles.direction = Vector3(0.35, -1.0, 0.15)
	_snow_particles.spread = 10.0
	_snow_particles.gravity = Vector3(0.0, -2.5, 0.0)
	_snow_particles.initial_velocity_min = 4.0
	_snow_particles.initial_velocity_max = 7.0
	var pmesh := BoxMesh.new()
	pmesh.size = Vector3(0.06, 0.06, 0.42)
	var pmat := StandardMaterial3D.new()
	pmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pmat.albedo_color = Color(0.90, 0.94, 0.99, 0.58)
	pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pmesh.material = pmat
	_snow_particles.mesh = pmesh
	_camera_rig.add_child(_snow_particles)


func _update_lighting_and_atmosphere(delta: float) -> void:
	var target_day := 1.0 if sim.get_shift_phase() == 0 else 0.0
	_day_blend = lerpf(_day_blend, target_day, minf(1.0, delta * 2.5))
	var tier: int = sim.get_climate_tier()
	var blizzard_factor := clampf(float(tier - 1) / 3.0, 0.0, 1.0)
	if _sun_light != null:
		var base_energy := lerpf(0.42, 1.35, _day_blend)
		_sun_light.light_energy = lerpf(base_energy, base_energy * 0.68, blizzard_factor)
		var base_col := Color(0.42, 0.56, 0.78).lerp(Color(0.84, 0.90, 0.97), _day_blend)
		_sun_light.light_color = base_col.lerp(Color(0.66, 0.77, 0.88), blizzard_factor * 0.6)
	if _boiler_light != null:
		_boiler_light.light_energy = lerpf(3.9, 2.7, _day_blend) + blizzard_factor * 0.8
	if _world_env != null and _world_env.environment != null:
		var env := _world_env.environment
		env.ambient_light_energy = lerpf(0.24, 0.50, _day_blend)
		var bg_base := Color(0.055, 0.082, 0.125).lerp(Color(0.106, 0.149, 0.192), _day_blend)
		env.background_color = bg_base.lerp(Color(0.56, 0.65, 0.73), blizzard_factor * (0.45 + 0.35 * _day_blend))
		var fog_base := Color(0.12, 0.17, 0.24).lerp(Color(0.32, 0.41, 0.49), _day_blend)
		env.fog_light_color = fog_base.lerp(Color(0.68, 0.76, 0.84), blizzard_factor * 0.8)
		env.fog_density = 0.0040 + (blizzard_factor * blizzard_factor * 0.0155)
	if _snow_particles != null:
		_snow_particles.speed_scale = lerpf(0.75, 2.45, blizzard_factor)
		_snow_particles.direction = Vector3(lerpf(0.2, 2.4, blizzard_factor), -1.0, lerpf(0.1, 0.6, blizzard_factor)).normalized()
		_snow_particles.gravity = Vector3(lerpf(0.5, 16.0, blizzard_factor), -3.0, lerpf(0.2, 4.0, blizzard_factor))
		_snow_particles.initial_velocity_min = lerpf(4.0, 14.0, blizzard_factor)
		_snow_particles.initial_velocity_max = lerpf(7.0, 22.0, blizzard_factor)

	# Follow-camera & live selection ring tracking for moving citizens/vehicles.
	if _selected_entity_raw != 0:
		var pos: PackedFloat32Array = sim.get_entity_world_pos(_selected_entity_raw)
		if pos.size() == 2:
			_selection_ring.visible = true
			_selection_ring.position = Vector3(pos[0], 0.2, pos[1])
			if _follow_entity_raw == _selected_entity_raw:
				_camera_rig.position = _camera_rig.position.lerp(Vector3(pos[0], 0.0, pos[1]), minf(1.0, delta * 6.0))
		else:
			_clear_selection()


func _refresh_visuals() -> void:
	_apply_mm(_buildings_mmi.multimesh, sim.get_building_multimesh_buffer())
	_apply_mm(_details_mmi.multimesh, sim.get_detail_multimesh_buffer())
	_apply_mm(_citizens_mmi.multimesh, sim.get_citizen_multimesh_buffer())
	_apply_mm(_vehicles_mmi.multimesh, sim.get_vehicle_multimesh_buffer())


func _apply_mm(mm: MultiMesh, buf: PackedFloat32Array) -> void:
	var count := buf.size() / 16
	if mm.instance_count != count:
		mm.instance_count = count
	if count > 0 and buf.size() == count * 16:
		mm.buffer = buf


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
	var item: Dictionary = _build_items_flat[_build_index]
	var kind: int = item["kind"]
	var valid := false
	if kind >= 100:
		var eco: PackedFloat32Array = sim.get_economy_snapshot()
		valid = eco.size() >= 1 and eco[0] >= float(item["cost"])
	else:
		valid = sim.can_place_building(tile.x, tile.y, kind)
	if _ghost_mat != null:
		var c := CYAN if valid else RED
		_ghost_mat.albedo_color = Color(c.r, c.g, c.b, 0.48)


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
			KEY_HOME: _camera_rig.position = Vector3(0.0, 0.0, -3.0)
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
				var temps := [-15.0, -30.0, -45.0, -62.0]
				_climate_cycle_idx = (_climate_cycle_idx + 1) % temps.size()
				sim.set_ambient_temp(temps[_climate_cycle_idx])
				_overlay_dirty = true
			KEY_P:
				sim.trigger_engineer_purge(_selected_entity_raw)
				_overlay_dirty = true
	elif event is InputEventMouseMotion:
		if _is_drag_painting and _build_mode:
			var mm := event as InputEventMouseMotion
			var tile: Vector2i = _camera_rig.screen_to_ground_tile(mm.position)
			if tile != _last_drag_tile:
				_last_drag_tile = tile
				var kind: int = _build_items_flat[_build_index]["kind"]
				if kind >= 100:
					sim.place_road(tile.x, tile.y, kind - 100)
					_update_surface_texture()
					_overlay_dirty = true
					_refresh_visuals()
				elif kind == 22 or kind == 31:
					sim.place_building(tile.x, tile.y, kind, _rotation_step_45)
					_overlay_dirty = true
					_refresh_visuals()
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT and not mb.pressed:
			_is_drag_painting = false
			return
		if not mb.pressed:
			return
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_is_drag_painting = false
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
					_is_drag_painting = true
					_last_drag_tile = tile
				else:
					sim.place_building(tile.x, tile.y, kind, _rotation_step_45)
					if kind == 22 or kind == 31:
						_is_drag_painting = true
						_last_drag_tile = tile
				_overlay_dirty = true
				_refresh_visuals()
			else:
				var hit: Vector3 = _camera_rig.screen_to_ground_pos(mb.position)
				var ent: int = sim.get_selectable_entity_at_world(hit.x, hit.z)
				if ent != 0:
					_selected_entity_raw = ent
					_follow_entity_raw = 0
					var epos: PackedFloat32Array = sim.get_entity_world_pos(ent)
					if epos.size() == 2:
						_selection_ring.position = Vector3(epos[0], 0.2, epos[1])
					_selection_ring.visible = true
				else:
					_clear_selection()


func _clear_selection() -> void:
	_selected_entity_raw = 0
	_follow_entity_raw = 0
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


func _jump_to_first_alert() -> void:
	var tgt: PackedFloat32Array = sim.get_alert_target_tile(0)
	if tgt.size() == 2:
		_camera_rig.position = Vector3(tgt[0], 0.0, tgt[1])


func _trend_arrow(v: float) -> String:
	if v > 0.5:
		return "▲"
	if v < -0.5:
		return "▼"
	return "·"


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "HudLayer"
	add_child(layer)

	_hud_top_style = StyleBoxFlat.new()
	_hud_top_style.bg_color = Color(0.102, 0.122, 0.141, 0.92) # #1A1F24
	_hud_top_style.border_color = Color(0.29, 0.314, 0.337, 1.0)
	_hud_top_style.set_border_width_all(1)
	_hud_top_style.content_margin_left = 10
	_hud_top_style.content_margin_right = 10
	_hud_top_style.content_margin_top = 4
	_hud_top_style.content_margin_bottom = 4

	var bot_bg := _hud_top_style.duplicate() as StyleBoxFlat
	var alert_bg := _hud_top_style.duplicate() as StyleBoxFlat
	alert_bg.border_color = RED

	# Top bar (<6% height)
	_hud_top_panel = PanelContainer.new()
	_hud_top_panel.add_theme_stylebox_override("panel", _hud_top_style)
	_hud_top_panel.anchor_left = 0.0
	_hud_top_panel.anchor_right = 1.0
	_hud_top_panel.offset_left = 8
	_hud_top_panel.offset_top = 6
	_hud_top_panel.offset_right = -8
	_hud_top_panel.offset_bottom = 44
	layer.add_child(_hud_top_panel)

	var top_row := HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 10)
	_hud_top_panel.add_child(top_row)

	_hud_resources = Label.new()
	_hud_resources.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_resources.add_theme_color_override("font_color", SNOW_TEXT)
	top_row.add_child(_hud_resources)

	_hud_pause_badge = Label.new()
	_hud_pause_badge.text = "[PAUSA TÁTICA]"
	_hud_pause_badge.add_theme_color_override("font_color", AMBER)
	_hud_pause_badge.visible = false
	top_row.add_child(_hud_pause_badge)

	_hud_clock = Label.new()
	_hud_clock.add_theme_color_override("font_color", AMBER)
	top_row.add_child(_hud_clock)

	_hud_policy_btn = Button.new()
	_hud_policy_btn.text = "Manual"
	_hud_policy_btn.pressed.connect(func():
		sim.toggle_district_blizzard_policy(0)
		_overlay_dirty = true
	)
	top_row.add_child(_hud_policy_btn)

	var pause_btn := Button.new()
	pause_btn.text = "||"
	pause_btn.pressed.connect(_toggle_pause)
	top_row.add_child(pause_btn)
	_hud_speed_btns[0] = pause_btn

	for spd in [1, 2, 4]:
		var btn := Button.new()
		btn.text = "%dx" % spd
		btn.pressed.connect(func(): _set_speed(spd))
		top_row.add_child(btn)
		_hud_speed_btns[spd] = btn

	# Compact left-edge Weather Forecast + RCT "Vozes da Cidade" strip
	var left_strip := VBoxContainer.new()
	left_strip.anchor_left = 0.0
	left_strip.anchor_right = 0.0
	left_strip.offset_left = 8
	left_strip.offset_top = 50
	left_strip.offset_right = 340
	left_strip.offset_bottom = 110
	left_strip.add_theme_constant_override("separation", 4)
	layer.add_child(left_strip)

	var forecast_panel := PanelContainer.new()
	forecast_panel.add_theme_stylebox_override("panel", _hud_top_style.duplicate())
	left_strip.add_child(forecast_panel)
	_hud_forecast = Label.new()
	_hud_forecast.add_theme_color_override("font_color", CYAN)
	forecast_panel.add_child(_hud_forecast)

	_hud_voices_btn = Button.new()
	_hud_voices_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_hud_voices_btn.add_theme_color_override("font_color", SNOW_TEXT)
	_hud_voices_btn.visible = false
	_hud_voices_btn.pressed.connect(func():
		var cid: int = sim.find_citizen_with_top_thought(0)
		if cid != 0:
			_selected_entity_raw = cid
			_follow_entity_raw = cid
			var pos: PackedFloat32Array = sim.get_entity_world_pos(cid)
			if pos.size() == 2:
				_camera_rig.position = Vector3(pos[0], 0.0, pos[1])
				_selection_ring.position = Vector3(pos[0], 0.2, pos[1])
				_selection_ring.visible = true
	)
	left_strip.add_child(_hud_voices_btn)

	# RCT Individual Citizen Inspector Card (left side, visible only when a Citizen is selected)
	var cit_style := _hud_top_style.duplicate() as StyleBoxFlat
	cit_style.border_color = CYAN
	_hud_citizen_panel = PanelContainer.new()
	_hud_citizen_panel.add_theme_stylebox_override("panel", cit_style)
	_hud_citizen_panel.offset_left = 8
	_hud_citizen_panel.offset_top = 122
	_hud_citizen_panel.offset_right = 385
	_hud_citizen_panel.offset_bottom = 325
	_hud_citizen_panel.visible = false
	layer.add_child(_hud_citizen_panel)

	var cit_vbox := VBoxContainer.new()
	cit_vbox.add_theme_constant_override("separation", 6)
	_hud_citizen_panel.add_child(cit_vbox)

	_hud_citizen_text = Label.new()
	_hud_citizen_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hud_citizen_text.add_theme_color_override("font_color", SNOW_TEXT)
	cit_vbox.add_child(_hud_citizen_text)

	var cit_btns := HBoxContainer.new()
	cit_btns.add_theme_constant_override("separation", 6)
	cit_vbox.add_child(cit_btns)

	_hud_follow_btn = Button.new()
	_hud_follow_btn.text = "Seguir Câmera"
	_hud_follow_btn.pressed.connect(func():
		if _follow_entity_raw == _selected_entity_raw:
			_follow_entity_raw = 0
		else:
			_follow_entity_raw = _selected_entity_raw
	)
	cit_btns.add_child(_hud_follow_btn)

	var close_cit_btn := Button.new()
	close_cit_btn.text = "Fechar"
	close_cit_btn.pressed.connect(_clear_selection)
	cit_btns.add_child(close_cit_btn)

	# Right-edge clickable alert stack (hidden when empty)
	_hud_alerts_panel = PanelContainer.new()
	_hud_alerts_panel.add_theme_stylebox_override("panel", alert_bg)
	_hud_alerts_panel.anchor_left = 1.0
	_hud_alerts_panel.anchor_right = 1.0
	_hud_alerts_panel.offset_left = -255
	_hud_alerts_panel.offset_top = 52
	_hud_alerts_panel.offset_right = -8
	_hud_alerts_panel.offset_bottom = 110
	_hud_alerts_panel.visible = false
	layer.add_child(_hud_alerts_panel)

	_hud_alerts_btn = Button.new()
	_hud_alerts_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_hud_alerts_btn.flat = true
	_hud_alerts_btn.add_theme_color_override("font_color", Color(0.98, 0.80, 0.72))
	_hud_alerts_btn.pressed.connect(_jump_to_first_alert)
	_hud_alerts_panel.add_child(_hud_alerts_btn)

	# Bottom dock (<6% height)
	var bot_bar := PanelContainer.new()
	bot_bar.add_theme_stylebox_override("panel", bot_bg)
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
	bot_root.add_theme_constant_override("separation", 6)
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

	bot_root.add_child(VSeparator.new())

	_hud_build_row = HBoxContainer.new()
	_hud_build_row.add_theme_constant_override("separation", 5)
	_hud_build_row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bot_root.add_child(_hud_build_row)

	_hud_cat_btns.clear()
	for c_idx in range(BUILD_CATEGORIES.size()):
		var cat_btn := Button.new()
		cat_btn.text = BUILD_CATEGORIES[c_idx]["name"]
		var captured_cat := c_idx
		cat_btn.pressed.connect(func():
			_build_cat_index = captured_cat
			_populate_build_category_buttons()
		)
		_hud_build_row.add_child(cat_btn)
		_hud_cat_btns.append(cat_btn)

	_hud_build_row.add_child(VSeparator.new())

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
	_hud_inspector.add_theme_color_override("font_color", SNOW_TEXT)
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

	var purge_btn := Button.new()
	purge_btn.text = "Purgar (Eng)"
	purge_btn.pressed.connect(func():
		sim.trigger_engineer_purge(_selected_entity_raw)
		_overlay_dirty = true
	)
	_hud_inspect_row.add_child(purge_btn)


func _populate_build_category_buttons() -> void:
	if _hud_build_items_row == null:
		return
	for i in range(_hud_cat_btns.size()):
		_hud_cat_btns[i].modulate = AMBER if i == _build_cat_index else Color.WHITE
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
	if eco.size() >= 25:
		_hud_resources.text = "Aço %.0f%s | Petr %.0f | Quím %.0f%s | Dies %.0f/%.0f%s | Com %.0f | Op%d Eng%d Mot%d Sol%d | Mor %.0f%%" % [
			eco[0], _trend_arrow(eco[16]),
			eco[1],
			eco[19], _trend_arrow(eco[20]),
			eco[2], eco[3] + eco[24], _trend_arrow(eco[17]),
			eco[5],
			int(eco[7]), int(eco[8]), int(eco[9]), int(eco[10]),
			eco[6]
		]
	elif eco.size() >= 19:
		_hud_resources.text = "Aço %.0f%s | Petr %.0f | Dies %.0f/%.0f%s | Com %.0f/%.0f%s | Op%d Eng%d Mot%d Sol%d | Mor %.0f%%" % [
			eco[0], _trend_arrow(eco[16]),
			eco[1],
			eco[2], eco[3], _trend_arrow(eco[17]),
			eco[4], eco[5], _trend_arrow(eco[18]),
			int(eco[7]), int(eco[8]), int(eco[9]), int(eco[10]),
			eco[6]
		]
	if _hud_policy_btn != null:
		var auto_pol: bool = sim.get_district_blizzard_policy(0) == 1
		_hud_policy_btn.text = "Auto-Adit." if auto_pol else "Manual"
		_hud_policy_btn.modulate = CYAN if auto_pol else Color.WHITE
	if _hud_forecast != null:
		_hud_forecast.text = sim.get_forecast_string()
	if _hud_voices_btn != null:
		var voices: String = sim.get_city_voices_summary()
		_hud_voices_btn.visible = not voices.is_empty()
		_hud_voices_btn.text = voices
	var spd: int = sim.get_speed()
	_hud_pause_badge.visible = spd == 0
	_hud_top_style.border_color = AMBER if spd == 0 else Color(0.29, 0.314, 0.337, 1.0)
	for code in _hud_speed_btns.keys():
		var b: Button = _hud_speed_btns[code]
		b.modulate = AMBER if code == spd else Color.WHITE

	_hud_clock.text = "%.0f°C | %s | %d FPS" % [
		sim.get_ambient_temp(),
		sim.get_clock_string(),
		Engine.get_frames_per_second()
	]

	var alert_txt: String = sim.get_alert_summary()
	_hud_alerts_panel.visible = not alert_txt.is_empty()
	_hud_alerts_btn.text = alert_txt

	var inspecting := _selected_entity_raw != 0
	var insp_txt := ""
	if inspecting:
		insp_txt = sim.get_selected_inspector_text(_selected_entity_raw)
	var is_citizen := inspecting and insp_txt.contains("Pensamentos:")

	_hud_build_row.visible = not inspecting or is_citizen
	_hud_inspect_row.visible = inspecting and not is_citizen
	_hud_citizen_panel.visible = is_citizen
	if is_citizen:
		_hud_citizen_text.text = insp_txt
		if _hud_follow_btn != null:
			_hud_follow_btn.text = "Seguindo ✓" if _follow_entity_raw == _selected_entity_raw else "Seguir Câmera"
			_hud_follow_btn.modulate = CYAN if _follow_entity_raw == _selected_entity_raw else Color.WHITE
	elif inspecting:
		_hud_inspector.text = insp_txt

	if _hud_f1_btn != null:
		_hud_f1_btn.modulate = AMBER if _overlay_mode == 1 else Color.WHITE
	if _hud_f2_btn != null:
		_hud_f2_btn.modulate = CYAN if _overlay_mode == 2 else Color.WHITE
	if _hud_f3_btn != null:
		_hud_f3_btn.modulate = Color(0.45, 0.85, 0.55) if _overlay_mode == 3 else Color.WHITE
