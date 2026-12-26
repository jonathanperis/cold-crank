extends Node3D

const OVERLAY_MIN_X := -64
const OVERLAY_MIN_Y := -64
const OVERLAY_SIZE := 128

const AMBER := Color(0.949, 0.624, 0.239, 1.0) # #F29F3D
const CYAN := Color(0.247, 0.820, 0.910, 1.0)  # #3FD1E8
const RED := Color(0.851, 0.220, 0.161, 1.0)   # #D93829
const SNOW_TEXT := Color(0.863, 0.902, 0.933, 1.0)

const SQUARE_PLOT_SIZE := 8
const BUILD_CATEGORIES: Array[Dictionary] = [
	{"name": "UI_CAT_THERMAL", "items": [
		{"kind": 21, "label": "UI_BLD_WELL", "cost": 15.0},
		{"kind": 3, "label": "UI_BLD_REFINERY", "cost": 30.0},
		{"kind": 22, "label": "UI_BLD_PIPE", "cost": 2.0},
		{"kind": 23, "label": "UI_BLD_VALVE", "cost": 5.0},
		{"kind": 24, "label": "UI_BLD_TANK", "cost": 20.0},
		{"kind": 1, "label": "UI_BLD_BOILER", "cost": 30.0},
	]},
	{"name": "UI_CAT_BASE", "items": [
		{"kind": 2, "label": "UI_BLD_HOUSING", "cost": 25.0},
		{"kind": 4, "label": "UI_BLD_GREENHOUSE", "cost": 30.0},
		{"kind": 25, "label": "UI_BLD_CANTEEN", "cost": 15.0},
		{"kind": 26, "label": "UI_BLD_FOUNDRY", "cost": 30.0},
		{"kind": 27, "label": "UI_BLD_GARAGE", "cost": 30.0},
	]},
	{"name": "UI_CAT_T2", "items": [
		{"kind": 28, "label": "UI_BLD_CHEM", "cost": 45.0},
		{"kind": 29, "label": "UI_BLD_ADD_REF", "cost": 50.0},
		{"kind": 31, "label": "UI_BLD_HPIPE", "cost": 6.0},
		{"kind": 5, "label": "UI_BLD_HOSPITAL", "cost": 40.0},
		{"kind": 6, "label": "UI_BLD_RADAR", "cost": 30.0},
		{"kind": 32, "label": "UI_BLD_SCHOOL", "cost": 35.0},
		{"kind": 33, "label": "UI_BLD_DRIVING", "cost": 35.0},
	]},
	{"name": "UI_CAT_MILITARY", "items": [
		{"kind": 34, "label": "UI_BLD_BARRACKS", "cost": 40.0},
		{"kind": 35, "label": "UI_BLD_ARMORY", "cost": 30.0},
		{"kind": 36, "label": "UI_BLD_AMMO", "cost": 45.0},
		{"kind": 37, "label": "UI_BLD_DUAL", "cost": 55.0},
		{"kind": 7, "label": "UI_BLD_BUNKER", "cost": 20.0},
		{"kind": 44, "label": "UI_BLD_RAIL", "cost": 8.0},
		{"kind": 43, "label": "UI_BLD_STATION", "cost": 65.0},
	]},
	{"name": "UI_CAT_ROADS", "items": [
		{"kind": 101, "label": "UI_ROAD_COMPACT", "cost": 1.0},
		{"kind": 102, "label": "UI_ROAD_CONCRETE", "cost": 3.0},
		{"kind": 103, "label": "UI_ROAD_HEATED", "cost": 6.0},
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
var _last_sky_day: float = -1.0
var _last_sky_blizz: float = -1.0
var _last_mat_day: float = -1.0
var _last_mat_blizz: float = -1.0
var _follow_entity_raw: int = 0
var _climate_cycle_idx: int = 0

var _snow_particles: CPUParticles3D = null
var _hud_forecast: Label = null
var _hud_zone_label: Label = null
var _hud_title_panel: PanelContainer = null
var _hud_title_overlay: Control = null
var _hud_seed_input: LineEdit = null
var _hud_title_open: bool = false
var _vignette_mat: ShaderMaterial = null
var _hud_res_console: Control = null
var _hud_build_dock: Control = null
var _hud_policy_led: ColorRect = null
var _hud_voices_led: ColorRect = null
var _hud_alert_wrappers: Array[Control] = []
var _hud_alert_pulse_t: float = 0.0
var _hud_cit_bars: Dictionary = {}
var _hud_outcome_panel: PanelContainer = null
var _hud_outcome_title: Label = null
var _hud_outcome_continue_btn: Button = null
var _win_origin_x: int = -64
var _win_origin_y: int = -64
var _last_stream_chunk: Vector2i = Vector2i(99999, 99999)
var _current_seed: int = 0x1337C01DC2A4
var _hud_policy_btn: Button = null
var _hud_voices_btn: Button = null
var _hud_citizen_panel: PanelContainer = null
var _hud_citizen_text: Label = null
var _hud_follow_btn: Button = null

var _overlay_dirty: bool = true
var _overlay_timer: float = 0.0
var _surface_timer: float = 0.0
var _hud_timer: float = 0.0
var _wx_icon_cache: Dictionary = {}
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
var _hud_f4_btn: Button = null
var _hud_f5_btn: Button = null
var _hud_milestones_panel: PanelContainer = null
var _hud_gameplay_root: Control = null
var _hud_res_labels: Dictionary = {}
var _hud_gauge_cluster: Control = null
var _hud_crt_radar: Control = null
var _hud_forecast_icons: Array[TextureRect] = []
var _hud_forecast_labels: Array[Label] = []
var _hud_alert_badges: Array[Button] = []
var _hud_radar_timer: float = 0.0
var _hud_milestones_text: Label = null
var _hud_milestones_btn: Button = null
var _hud_milestones_open: bool = false
var _hud_diplo_panel: PanelContainer = null
var _hud_diplo_text: Label = null
var _hud_diplo_btn: Button = null
var _hud_diplo_open: bool = false
var _hud_system_panel: PanelContainer = null
var _hud_system_open: bool = false
var _hud_menu_btn: Button = null
var _hud_achievements_label: Label = null
var _hud_toast_label: Label = null
var _hud_toast_timer: float = 0.0
var _hud_save_btns: Array[Button] = []
var _hud_load_btns: Array[Button] = []
var _hud_locale_btn: OptionButton = null
var _hud_preset_high_btn: Button = null
var _hud_preset_deck_btn: Button = null
var _current_graphics_preset: String = "High"
var _master_db: float = -14.0
var _ambience_scale: float = 1.0
var _sfx_scale: float = 1.0
var _hud_ruin_btns: Array[Button] = []
var _hud_retool_btn: Button = null
var _hud_valve_btns: Array[Button] = []

var _audio: Node = null
var _fire_lights: Array[OmniLight3D] = []
var _hearth_lights: Array[OmniLight3D] = []
var _streetlamp_lights: Array[OmniLight3D] = []
var _headlight_spots: Array[SpotLight3D] = []
var _rim_light: DirectionalLight3D = null
var _streetlamp_bulb_positions: Array[Vector3] = []
var _gate_lantern_positions: Array[Vector3] = []
var _streetlamp_mmi: MultiMeshInstance3D = null
var _streetlamp_pool_mmi: MultiMeshInstance3D = null
var _streetlamp_halo_mmi: MultiMeshInstance3D = null
var _spindrift_mmi: MultiMeshInstance3D = null
var _spindrift_mat: ShaderMaterial = null
var _yard_walls_mmi: MultiMeshInstance3D = null
var _yard_gate_mmi: MultiMeshInstance3D = null
var _yard_fence_mmi: MultiMeshInstance3D = null
var _fort_barricade_mmi: MultiMeshInstance3D = null
var _yard_props_mmi: MultiMeshInstance3D = null
var _drift_skirt_mmi: MultiMeshInstance3D = null
var _rubble_props_mmi: MultiMeshInstance3D = null
var _pipe_wheel_mmi: MultiMeshInstance3D = null
var _pipe_stanchion_mmi: MultiMeshInstance3D = null
var _pipe_riser_mmi: MultiMeshInstance3D = null
var _pipe_elbow_mmi: MultiMeshInstance3D = null
var _viaduct_pier_mmi: MultiMeshInstance3D = null
var _viaduct_abutment_mmi: MultiMeshInstance3D = null
var _last_dressing_sig: String = ""
var _last_pipe_sig: int = -1
var _last_surface_bytes: PackedByteArray = PackedByteArray()
var _lamp_rebuild_timer: float = 0.0
var _baked_archetype_kinds: Dictionary = {}
var _local_alarm_on: bool = false
var _box_selecting: bool = false
var _box_civil_mode: bool = false
var _box_start: Vector2 = Vector2.ZERO
const ARCHETYPE_GLB_MAP: Dictionary = {
	1: "bld_boiler", 2: "bld_housing", 3: "bld_refinery", 4: "bld_greenhouse",
	5: "bld_hospital", 6: "bld_radar", 7: "bld_bunker",
	10: "cit_worker", 11: "cit_engineer", 12: "cit_driver", 13: "cit_soldier", 14: "cit_militia",
	20: "bld_expedition_core", 21: "bld_oil_well", 22: "bld_pipe", 23: "bld_valve",
	24: "bld_reserve_tank", 25: "bld_canteen", 26: "bld_steel_foundry", 27: "bld_snowplow_garage",
	28: "bld_chemical_plant", 29: "bld_additive_refinery", 30: "veh_snowplow",
	31: "bld_heated_pipe", 32: "bld_tech_school", 33: "bld_driving_center",
	34: "bld_barracks", 35: "bld_militia_armory", 36: "bld_ammo_factory",
	37: "bld_dual_factory", 38: "bld_ruined",
	39: "veh_halftrack", 40: "veh_nomad_raider", 41: "veh_rubble_tractor",
	43: "bld_train_station", 44: "bld_rail_track", 45: "bld_rival_outpost",
	46: "veh_medium_tank", 47: "veh_artillery", 48: "veh_armored_train",
	49: "veh_trench_tank", 50: "veh_consortium_train",
}

const ARTICULATED_GLB_MAP: Dictionary = {
	1: "part_radar_dish",
	2: "part_halftrack_turret",
	3: "part_raider_turret",
	4: "part_pipe_segment",
	7: "part_fire_plume",
	8: "part_smoke_puff",
	9: "part_tank_turret",
}

var _use_glb_rig: bool = true
var _archetype_rig: Node3D = null
var _archetype_mmis: Dictionary = {}
var _articulated_mmis: Dictionary = {}
var _archetype_meshes: Dictionary = {}
var _brutalist_mat: ShaderMaterial = null
var _citizen_mat: ShaderMaterial = null
var _baked_brutalist_mats: Array[ShaderMaterial] = []
var _baked_citizen_mats: Array[ShaderMaterial] = []
var _box_emissive_mat: ShaderMaterial = null
var _smoke_vfx_mat: ShaderMaterial = null
var _fire_vfx_mat: ShaderMaterial = null
var _headlight_mat: ShaderMaterial = null
var _tracer_mmi: MultiMeshInstance3D = null
var _active_tracers: Array[Dictionary] = []
var _pbr_textures_loaded: int = 0
var _citizen_sim_time: float = 0.0
var _ghost_default_mesh: Mesh = null
var _ghost_square_frame: MeshInstance3D = null
var _ghost_frame_mat: StandardMaterial3D = null
var _last_ghost_kind: int = -1

var _box_rect_ui: Panel = null
var _box_style: StyleBoxFlat = null
var _flicker_time: float = 0.0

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
	TranslationServer.set_locale("en")
	_build_items_flat.clear()
	for cat in BUILD_CATEGORIES:
		for item in cat["items"]:
			_build_items_flat.append(item)
	_setup_multimeshes()
	_setup_snow_particles()
	_setup_audio_and_fire_lights()
	_build_hud()
	if not skip_auto_init:
		_create_sim_bridge()
		if OS.get_cmdline_user_args().has("--sandbox"):
			sim.init_sandbox_metropolis(_current_seed)
			_camera_rig.position = Vector3(4.0, 0.0, -3.0)
		else:
			sim.init_m8_infinite_frontier(_current_seed)
			_camera_rig.position = Vector3(3.5, 0.0, -1.5)
		_refresh_sliding_window()
		_refresh_visuals()
		_update_surface_texture()
		_refresh_hud()


func _create_sim_bridge() -> void:
	if sim != null:
		return
	sim = ClassDB.instantiate("ColdCrankSimBridge") as Node
	sim.name = "ColdCrankSimBridge"
	add_child(sim)
	_sync_sim_localization()


func _sync_sim_localization() -> void:
	if sim == null:
		return
	var fa := FileAccess.open("res://localization/strings.csv", FileAccess.READ)
	if fa == null:
		return
	var lines := PackedStringArray()
	while not fa.eof_reached():
		var row := fa.get_line()
		if row.begins_with("SIM_"):
			var comma := row.find(",")
			if comma > 0:
				var key := row.substr(0, comma)
				lines.append(key + "\t" + TranslationServer.translate(key))
	fa.close()
	if lines.size() > 0:
		sim.apply_localization_utf8(("\n".join(lines) + "\n").to_utf8_buffer())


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
	_ghost_default_mesh = _ghost_preview.mesh

	# Glowing 4.2x4.2m square lot boundary frame beneath ghost preview for symmetric square placement!
	_ghost_frame_mat = StandardMaterial3D.new()
	_ghost_frame_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_ghost_frame_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ghost_frame_mat.albedo_color = Color(CYAN.r, CYAN.g, CYAN.b, 0.85)
	var st_gf := SurfaceTool.new()
	st_gf.begin(Mesh.PRIMITIVE_TRIANGLES)
	var gf_h := 2.10
	var gf_t := 0.14
	_append_st_box(st_gf, Vector3(0.0, 0.08, -gf_h), Vector3(gf_h * 2.0 + gf_t, 0.08, gf_t), Color.WHITE)
	_append_st_box(st_gf, Vector3(0.0, 0.08, gf_h), Vector3(gf_h * 2.0 + gf_t, 0.08, gf_t), Color.WHITE)
	_append_st_box(st_gf, Vector3(-gf_h, 0.08, 0.0), Vector3(gf_t, 0.08, gf_h * 2.0), Color.WHITE)
	_append_st_box(st_gf, Vector3(gf_h, 0.08, 0.0), Vector3(gf_t, 0.08, gf_h * 2.0), Color.WHITE)
	st_gf.generate_normals()
	_ghost_square_frame = MeshInstance3D.new()
	_ghost_square_frame.name = "GhostSquareFrame"
	_ghost_square_frame.mesh = st_gf.commit()
	_ghost_square_frame.material_override = _ghost_frame_mat
	_ghost_square_frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ghost_square_frame.visible = false
	add_child(_ghost_square_frame)

	_box_emissive_mat = b_mat
	_setup_archetype_glb_rig()


func _extract_glb_mesh(path: String) -> ArrayMesh:
	var ps := load(path) as PackedScene
	if ps == null:
		return null
	var root_n := ps.instantiate()
	var mis := root_n.find_children("*", "MeshInstance3D", true, false)
	var out_mesh: ArrayMesh = null
	if not mis.is_empty():
		var src_mesh := (mis[0] as MeshInstance3D).mesh as ArrayMesh
		if src_mesh != null:
			out_mesh = src_mesh.duplicate() as ArrayMesh
	root_n.free()
	return out_mesh


func _setup_archetype_glb_rig() -> void:
	if not _use_glb_rig:
		return
	var pbr_sh := load("res://shaders/brutalist_pbr.gdshader") as Shader
	var cit_sh := load("res://shaders/citizens_animated.gdshader") as Shader
	if pbr_sh == null or cit_sh == null:
		_use_glb_rig = false
		return

	_brutalist_mat = ShaderMaterial.new()
	_brutalist_mat.shader = pbr_sh
	_citizen_mat = ShaderMaterial.new()
	_citizen_mat.shader = cit_sh
	_load_m7_pbr_textures()

	_archetype_rig = Node3D.new()
	_archetype_rig.name = "ArchetypeMeshRig"
	add_child(_archetype_rig)

	for kind in ARCHETYPE_GLB_MAP.keys():
		var stem: String = ARCHETYPE_GLB_MAP[kind]
		var am := _extract_glb_mesh("res://assets/meshes/%s.glb" % stem)
		if am == null:
			continue
		var is_cit: bool = kind >= 10 and kind <= 14
		var base_mat: ShaderMaterial = _citizen_mat if is_cit else _brutalist_mat
		var mat: ShaderMaterial = _bind_mesh_material(am, base_mat, is_cit, kind)
		if mat != base_mat:
			_baked_archetype_kinds[kind] = true
		for s in range(am.get_surface_count()):
			am.surface_set_material(s, mat)
		_archetype_meshes[kind] = am

		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = false
		mm.use_custom_data = true
		mm.mesh = am
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "Arch_%d_%s" % [kind, stem]
		mmi.multimesh = mm
		if kind == 44:
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF # Flush ground rails don't need shadow passes
		_archetype_rig.add_child(mmi)
		_archetype_mmis[kind] = mmi

	for pk in ARTICULATED_GLB_MAP.keys():
		if pk == 7 or pk == 8:
			continue # M7 replaces opaque cone/sphere fire & smoke with volumetric billboard quads!
		var stem: String = ARTICULATED_GLB_MAP[pk]
		var am := _extract_glb_mesh("res://assets/meshes/%s.glb" % stem)
		if am == null:
			continue
		var mat: ShaderMaterial = _bind_mesh_material(am, _brutalist_mat, false)
		for s in range(am.get_surface_count()):
			am.surface_set_material(s, mat)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = false
		mm.use_custom_data = true
		mm.mesh = am
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "Part_%d_%s" % [pk, stem]
		mmi.multimesh = mm
		_archetype_rig.add_child(mmi)
		_articulated_mmis[pk] = mmi

	_setup_m7_vfx_layers()
	_setup_streetlamps()
	_setup_urban_dressing()

	for pk in [5, 6]:
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "OverlayPart_%d" % pk
		mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), _box_emissive_mat)
		_archetype_rig.add_child(mmi)
		_articulated_mmis[pk] = mmi

	# Hide legacy greybox cube MultiMeshes when the sculpted .glb rig is active.
	_buildings_mmi.visible = false
	_details_mmi.visible = false
	_citizens_mmi.visible = false
	_vehicles_mmi.visible = false


func _bind_mesh_material(am: Mesh, base_mat: ShaderMaterial, is_cit: bool, kind: int = -1) -> ShaderMaterial:
	if am.get_surface_count() > 0:
		var sm := am.surface_get_material(0) as StandardMaterial3D
		if sm != null and sm.albedo_texture != null:
			var dup := base_mat.duplicate() as ShaderMaterial
			dup.set_shader_parameter("use_baked_pbr", 1.0)
			dup.set_shader_parameter("baked_albedo_tex", sm.albedo_texture)
			if sm.normal_texture != null:
				dup.set_shader_parameter("baked_normal_tex", sm.normal_texture)
				dup.set_shader_parameter("has_baked_normal", 1.0)
			if not is_cit and sm.roughness_texture != null:
				dup.set_shader_parameter("baked_orm_tex", sm.roughness_texture)
				dup.set_shader_parameter("has_baked_orm", 1.0)
			if not is_cit and (sm.resource_name.begins_with("StudioHero_") or sm.emission_texture != null):
				dup.set_shader_parameter("studio_hero_pbr", 1.0)
				if sm.emission_texture != null:
					dup.set_shader_parameter("baked_emission_tex", sm.emission_texture)
					dup.set_shader_parameter("has_baked_emission", 1.0)
			if not is_cit and kind == 4:
				dup.set_shader_parameter("greenhouse_glow", 1.0)
			if not is_cit and kind == 5:
				dup.set_shader_parameter("hospital_roof_fix", 1.0)
			if is_cit:
				if kind == 13 or kind == 14:
					dup.set_shader_parameter("arm_swing_scale", 0.0)
				_baked_citizen_mats.append(dup)
			else:
				_baked_brutalist_mats.append(dup)
			return dup
	return base_mat


func _load_m7_pbr_textures() -> void:
	_pbr_textures_loaded = 0
	var paths := {
		"concrete_detail_tex": "res://assets/textures/brutalist_concrete_detail.png",
		"concrete_normal_tex": "res://assets/textures/brutalist_concrete_normal.png",
		"steel_detail_tex": "res://assets/textures/brutalist_steel_detail.png",
		"steel_normal_tex": "res://assets/textures/brutalist_steel_normal.png",
		"glass_detail_tex": "res://assets/textures/brutalist_glass_detail.png",
	}
	var loaded_all := true
	for param in paths.keys():
		var tex := load(paths[param]) as Texture2D
		if tex != null:
			_brutalist_mat.set_shader_parameter(param, tex)
			_pbr_textures_loaded += 1
		else:
			loaded_all = false
	_brutalist_mat.set_shader_parameter("has_pbr_maps", 1.0 if loaded_all else 0.0)

	if ResourceLoader.exists("res://assets/textures/brutalist_snow_detail.png"):
		var sdet := load("res://assets/textures/brutalist_snow_detail.png") as Texture2D
		if sdet != null:
			_brutalist_mat.set_shader_parameter("snow_detail_tex", sdet)
			_brutalist_mat.set_shader_parameter("has_snow_detail", 1.0)
			_pbr_textures_loaded += 1
	if ResourceLoader.exists("res://assets/textures/brutalist_glass_normal.png"):
		var gnrm := load("res://assets/textures/brutalist_glass_normal.png") as Texture2D
		if gnrm != null:
			_brutalist_mat.set_shader_parameter("glass_normal_tex", gnrm)
			_brutalist_mat.set_shader_parameter("has_glass_normal", 1.0)
			_pbr_textures_loaded += 1

	var snow_n := load("res://assets/textures/brutalist_snow_normal.png") as Texture2D
	var gmat := _ground_mesh.material_override as ShaderMaterial
	if gmat != null:
		if snow_n != null:
			gmat.set_shader_parameter("snow_normal_tex", snow_n)
			gmat.set_shader_parameter("has_snow_normal", 1.0)
			_pbr_textures_loaded += 1
		if ResourceLoader.exists("res://assets/textures/brutalist_snow_detail.png"):
			var gsd := load("res://assets/textures/brutalist_snow_detail.png") as Texture2D
			if gsd != null:
				gmat.set_shader_parameter("snow_detail_tex", gsd)
				gmat.set_shader_parameter("has_snow_detail", 1.0)
		if ResourceLoader.exists("res://assets/textures/brutalist_road_detail.png"):
			var grd := load("res://assets/textures/brutalist_road_detail.png") as Texture2D
			if grd != null:
				gmat.set_shader_parameter("road_detail_tex", grd)
				gmat.set_shader_parameter("has_road_detail", 1.0)
				_pbr_textures_loaded += 1


func _setup_m7_vfx_layers() -> void:
	var smoke_sh := load("res://shaders/vfx_smoke.gdshader") as Shader
	var fire_sh := load("res://shaders/vfx_fire.gdshader") as Shader
	var hl_sh := load("res://shaders/headlight_pool.gdshader") as Shader

	if fire_sh != null:
		_fire_vfx_mat = ShaderMaterial.new()
		_fire_vfx_mat.shader = fire_sh
		var qf := QuadMesh.new()
		qf.size = Vector2(2.8, 2.8)
		qf.material = _fire_vfx_mat
		var mmf := MultiMesh.new()
		mmf.transform_format = MultiMesh.TRANSFORM_3D
		mmf.use_colors = false
		mmf.use_custom_data = true
		mmf.mesh = qf
		var mmif := MultiMeshInstance3D.new()
		mmif.name = "VfxFireBillboards"
		mmif.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmif.multimesh = mmf
		_archetype_rig.add_child(mmif)
		_articulated_mmis[7] = mmif

	if smoke_sh != null:
		_smoke_vfx_mat = ShaderMaterial.new()
		_smoke_vfx_mat.shader = smoke_sh
		var qs := QuadMesh.new()
		qs.size = Vector2(2.8, 2.8)
		qs.material = _smoke_vfx_mat
		var mms := MultiMesh.new()
		mms.transform_format = MultiMesh.TRANSFORM_3D
		mms.use_colors = false
		mms.use_custom_data = true
		mms.mesh = qs
		var mmis := MultiMeshInstance3D.new()
		mmis.name = "VfxSmokeBillboards"
		mmis.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmis.multimesh = mms
		_archetype_rig.add_child(mmis)
		_articulated_mmis[8] = mmis

	if hl_sh != null:
		_headlight_mat = ShaderMaterial.new()
		_headlight_mat.shader = hl_sh
		var qh := QuadMesh.new()
		qh.size = Vector2(1.0, 1.0)
		qh.orientation = PlaneMesh.FACE_Y
		qh.material = _headlight_mat
		var mmh := MultiMesh.new()
		mmh.transform_format = MultiMesh.TRANSFORM_3D
		mmh.use_colors = false
		mmh.use_custom_data = true
		mmh.mesh = qh
		var mmih := MultiMeshInstance3D.new()
		mmih.name = "VfxHeadlightPools"
		mmih.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmih.multimesh = mmh
		_archetype_rig.add_child(mmih)
		_articulated_mmis[10] = mmih

	var tr_mat := StandardMaterial3D.new()
	tr_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tr_mat.vertex_color_use_as_albedo = true
	tr_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	tr_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	var tr_mesh := BoxMesh.new()
	tr_mesh.size = Vector3(1.0, 0.055, 0.055)
	tr_mesh.material = tr_mat
	var tr_mm := MultiMesh.new()
	tr_mm.transform_format = MultiMesh.TRANSFORM_3D
	tr_mm.use_colors = true
	tr_mm.mesh = tr_mesh
	_tracer_mmi = MultiMeshInstance3D.new()
	_tracer_mmi.name = "CombatTracersMmi"
	_tracer_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_tracer_mmi.multimesh = tr_mm
	_archetype_rig.add_child(_tracer_mmi)


func _update_combat_tracers(delta: float) -> void:
	if _tracer_mmi == null or sim == null:
		return
	var evs: PackedFloat32Array = sim.drain_combat_vfx()
	var n := evs.size() / 6
	for i in range(n):
		var o := i * 6
		_active_tracers.append({
			"kind": int(evs[o]),
			"x0": evs[o + 1],
			"z0": evs[o + 2],
			"x1": evs[o + 3],
			"z1": evs[o + 4],
			"scale": evs[o + 5],
			"life": 0.35 if int(evs[o]) >= 3 else 0.18,
			"max_life": 0.35 if int(evs[o]) >= 3 else 0.18,
		})
	var keep: Array[Dictionary] = []
	for tr_ev in _active_tracers:
		tr_ev["life"] = float(tr_ev["life"]) - delta
		if float(tr_ev["life"]) > 0.0:
			keep.append(tr_ev)
	_active_tracers = keep
	var mm := _tracer_mmi.multimesh
	if mm.instance_count != _active_tracers.size():
		mm.instance_count = _active_tracers.size()
	for i in range(_active_tracers.size()):
		var ev: Dictionary = _active_tracers[i]
		var frac := clampf(float(ev["life"]) / maxf(0.01, float(ev["max_life"])), 0.0, 1.0)
		var kind: int = ev["kind"]
		if kind >= 3:
			var r: float = float(ev["scale"]) * (1.8 - frac * 1.1)
			var xf := Transform3D(Basis().scaled(Vector3(r, 0.35 * frac + 0.12, r * 6.0)), Vector3(float(ev["x1"]), 0.6, float(ev["z1"])))
			mm.set_instance_transform(i, xf)
			mm.set_instance_color(i, Color(1.0, 0.48, 0.10, frac * 0.85))
		else:
			var x0: float = ev["x0"]
			var z0: float = ev["z0"]
			var x1: float = ev["x1"]
			var z1: float = ev["z1"]
			var dx := x1 - x0
			var dz := z1 - z0
			var dist := maxf(0.2, sqrt(dx * dx + dz * dz))
			var ang := -atan2(dz, dx)
			var b := Basis(Vector3.UP, ang).scaled(Vector3(dist, 1.0 if kind == 1 else 2.2, 1.0 if kind == 1 else 2.2))
			mm.set_instance_transform(i, Transform3D(b, Vector3((x0 + x1) * 0.5, 1.35, (z0 + z1) * 0.5)))
			var col := Color(1.0, 0.82, 0.35, frac) if kind == 1 else Color(1.0, 0.55, 0.15, frac)
			mm.set_instance_color(i, col)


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
	_refresh_sliding_window()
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
	_update_audio_and_fire_lights(delta)
	_update_combat_tracers(delta)
	var gmat := _ground_mesh.material_override as ShaderMaterial
	if gmat != null:
		gmat.set_shader_parameter("build_grid_alpha", 0.24 if _build_mode else 0.0)
	if _hud_toast_timer > 0.0:
		_hud_toast_timer -= delta
		if _hud_toast_timer <= 0.0 and _hud_toast_label != null:
			_hud_toast_label.visible = false
	_hud_alert_pulse_t += delta
	for ai in range(_hud_alert_wrappers.size()):
		var aw: Control = _hud_alert_wrappers[ai]
		if aw.visible:
			var p := 0.84 + 0.16 * sin(_hud_alert_pulse_t * 5.2 + float(ai) * 1.1)
			aw.modulate = Color(1.0, 0.94 + 0.06 * p, 0.94 + 0.06 * p, p)
	if _hud_voices_led != null and _hud_voices_btn != null and _hud_voices_btn.visible:
		_hud_voices_led.modulate.a = 0.55 + 0.45 * sin(_hud_alert_pulse_t * 4.2)
	_update_ghost_preview()
	_hud_timer += delta
	if _hud_timer >= 0.10:
		_hud_timer = 0.0
		_refresh_hud()


func _setup_audio_and_fire_lights() -> void:
	var audio_script := load("res://scripts/audio_controller.gd") as Script
	if audio_script != null:
		_audio = audio_script.new()
		_audio.name = "AudioController"
		add_child(_audio)
	for i in range(4):
		var fl := OmniLight3D.new()
		fl.name = "FireLight%d" % i
		fl.light_color = Color(1.0, 0.50, 0.14, 1.0)
		fl.omni_range = 24.0
		fl.omni_attenuation = 1.15
		fl.light_energy = 0.0
		fl.light_volumetric_fog_energy = 0.15
		fl.visible = false
		add_child(fl)
		_fire_lights.append(fl)
	for i in range(6):
		var hl := OmniLight3D.new()
		hl.name = "HearthLight%d" % i
		hl.light_color = Color(1.0, 0.56, 0.18, 1.0)
		hl.omni_range = 11.0
		hl.omni_attenuation = 1.35
		hl.light_energy = 0.0
		hl.light_volumetric_fog_energy = 0.06
		hl.shadow_enabled = false
		hl.visible = false
		add_child(hl)
		_hearth_lights.append(hl)
	for i in range(6):
		var sl := OmniLight3D.new()
		sl.name = "StreetlampLight%d" % i
		sl.light_color = Color(1.0, 0.72, 0.34, 1.0)
		sl.omni_range = 9.0
		sl.omni_attenuation = 1.45
		sl.light_energy = 0.0
		sl.light_volumetric_fog_energy = 0.05
		sl.shadow_enabled = false
		sl.visible = false
		add_child(sl)
		_streetlamp_lights.append(sl)
	for i in range(4):
		var sp := SpotLight3D.new()
		sp.name = "VehicleHeadlight%d" % i
		sp.light_color = Color(1.0, 0.80, 0.44, 1.0)
		sp.light_energy = 0.0
		sp.light_volumetric_fog_energy = 0.28
		sp.spot_range = 15.0
		sp.spot_angle = 36.0
		sp.spot_angle_attenuation = 1.35
		sp.shadow_enabled = false
		sp.visible = false
		add_child(sp)
		_headlight_spots.append(sp)
	_rim_light = get_node_or_null("ArcticRimLight") as DirectionalLight3D


func _update_audio_and_fire_lights(delta: float) -> void:
	_flicker_time += delta
	if _audio != null:
		_audio.set_state(sim.get_speed() == 0, sim.get_climate_tier())
		if _camera_rig != null:
			_audio.set_zoom(_camera_rig.zoom_t)
		var evs: PackedFloat32Array = sim.drain_audio_events()
		var n := evs.size() / 4
		for i in range(n):
			_audio.trigger_cue(int(evs[i * 4]))
	var fpos: PackedFloat32Array = sim.get_active_fire_positions()
	var fn := fpos.size() / 3
	for i in range(_fire_lights.size()):
		var fl := _fire_lights[i]
		if i < fn:
			var flicker := 0.85 + 0.25 * sin(_flicker_time * 13.0 + float(i) * 2.1)
			fl.position = Vector3(fpos[i * 3], 3.4, fpos[i * 3 + 1])
			fl.light_energy = 4.5 * fpos[i * 3 + 2] * flicker
			fl.visible = true
		else:
			fl.visible = false

	var hearth_kinds := [1, 26, 20, 2, 3, 4, 5, 25, 37]
	var hi := 0
	for hk in hearth_kinds:
		if hi >= _hearth_lights.size():
			break
		var buf: PackedFloat32Array = sim.get_archetype_multimesh_buffer(hk)
		var count := buf.size() / 16
		for j in range(count):
			if hi >= _hearth_lights.size():
				break
			var o := j * 16
			var state_code := buf[o + 12]
			if state_code > 0.40 and state_code < 0.85:
				continue
			var hl := _hearth_lights[hi]
			# Forward-offset molten hearth lights (further out on Boilers so front concrete baffle never glares at night)
			var bx: float = buf[o + 3]
			var bz: float = buf[o + 11]
			if hk == 1:
				hl.position = Vector3(bx, 1.05, bz + 2.15)
			else:
				hl.position = Vector3(bx, 1.40, bz + 1.55)
			hl.light_color = Color(0.98, 0.84, 0.44, 1.0) if hk == 4 else Color(1.0, 0.56, 0.18, 1.0)
			var hflick := 0.94 + 0.06 * sin(_flicker_time * 5.0 + float(hi) * 1.7)
			hl.light_energy = lerpf(1.55, 0.72, _day_blend) * hflick
			hl.visible = true
			hi += 1
	while hi < _hearth_lights.size():
		_hearth_lights[hi].visible = false
		hi += 1

	# 12 camera-nearest dynamic warm streetlamp & arched-gate lantern OmniLight3Ds
	if _camera_rig != null and _streetlamp_lights.size() > 0:
		var cpos := _camera_rig.position
		var candidates: Array = []
		for bp in _streetlamp_bulb_positions:
			candidates.append([cpos.distance_squared_to(bp), bp])
		for gp in _gate_lantern_positions:
			candidates.append([cpos.distance_squared_to(gp) * 0.65, gp]) # Favor hero compound gate lanterns!
		candidates.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
		for si in range(_streetlamp_lights.size()):
			var sl := _streetlamp_lights[si]
			if si < candidates.size():
				var pos: Vector3 = candidates[si][1]
				sl.position = pos + Vector3(0.0, -0.15, 0.0)
				sl.light_energy = lerpf(1.65, 0.70, _day_blend)
				sl.visible = true
			else:
				sl.visible = false

	# Real dynamic downward-angled SpotLight3Ds on hero vehicles (Snowplow, Trains, Tanks, HalfTracks)
	if _headlight_spots.size() > 0 and sim != null:
		var tier: int = sim.get_climate_tier()
		var blizz := clampf(float(tier - 1) / 3.0, 0.0, 1.0)
		var spot_energy := lerpf(6.2, 2.8, _day_blend) + blizz * 2.2
		var v_cands: Array = []
		var cpos := _camera_rig.position if _camera_rig != null else Vector3.ZERO
		for vk_spec in [[30, 0.0], [48, 0.0], [50, 0.0], [46, 1.0], [39, 1.0], [49, 2.0]]:
			var vk: int = vk_spec[0]
			var prio: float = vk_spec[1]
			var buf: PackedFloat32Array = sim.get_archetype_multimesh_buffer(vk)
			var cnt := buf.size() / 16
			for vi in range(cnt):
				var o := vi * 16
				var st_code := buf[o + 12]
				if st_code > 0.65 and st_code < 0.85:
					continue # Skip gelified vehicles
				var vx := buf[o + 3]
				var vz := buf[o + 11]
				var fwd := Vector3(buf[o], 0.0, buf[o + 8]).normalized()
				if fwd.length_squared() < 0.1:
					fwd = Vector3(1.0, 0.0, 0.0)
				var d2 := cpos.distance_squared_to(Vector3(vx, 0.0, vz))
				var is_train := (vk == 48 or vk == 50)
				var nose_off := 3.4 if is_train else 1.25
				var mount_h := 1.85 if is_train else 1.25
				v_cands.append([prio * 400.0 + d2, Vector3(vx, mount_h, vz) + fwd * nose_off, fwd])
		v_cands.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
		for hi_s in range(_headlight_spots.size()):
			var sp := _headlight_spots[hi_s]
			if hi_s < v_cands.size():
				var pos: Vector3 = v_cands[hi_s][1]
				var fwd: Vector3 = v_cands[hi_s][2]
				sp.position = pos
				var aim := pos + fwd * 8.0 + Vector3(0.0, -1.65, 0.0)
				sp.look_at(aim, Vector3.UP)
				sp.light_energy = spot_energy
				sp.visible = true
			else:
				sp.visible = false


func _setup_snow_particles() -> void:
	_snow_particles = CPUParticles3D.new()
	_snow_particles.name = "BlizzardSnow"
	_snow_particles.amount = 380
	_snow_particles.lifetime = 2.4
	_snow_particles.preprocess = 1.4
	_snow_particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_snow_particles.emission_box_extents = Vector3(34.0, 14.0, 34.0)
	_snow_particles.position = Vector3(0.0, 14.0, 0.0)
	_snow_particles.direction = Vector3(0.55, -1.0, 0.25)
	_snow_particles.spread = 18.0
	_snow_particles.gravity = Vector3(0.75, -2.2, 0.30)
	_snow_particles.initial_velocity_min = 3.2
	_snow_particles.initial_velocity_max = 6.8
	# Single soft wind-streaked radial snowflake (organic drifting flakes, ZERO 9-dot repeating clusters!)
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.0, 0.0, 0.0, 0.0))
	var c_ang := cos(deg_to_rad(28.0))
	var s_ang := sin(deg_to_rad(28.0))
	for y in range(64):
		for x in range(64):
			var rx: float = float(x) - 31.5
			var ry: float = float(y) - 31.5
			var lx: float = (rx * c_ang - ry * s_ang) * 0.58 # Gentle wind motion blur
			var ly: float = (rx * s_ang + ry * c_ang) * 1.18
			var d: float = sqrt(lx * lx + ly * ly)
			if d < 16.0:
				var f: float = 1.0 - d / 16.0
				var a: float = f * f * f * 0.78
				if a > 0.004:
					img.set_pixel(x, y, Color(0.92, 0.96, 1.0, a))
	var gtex := ImageTexture.create_from_image(img)
	var pmesh := QuadMesh.new()
	pmesh.size = Vector2(0.26, 0.26)
	var pmat := StandardMaterial3D.new()
	pmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pmat.albedo_texture = gtex
	pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pmat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	pmat.vertex_color_use_as_albedo = true
	pmesh.material = pmat
	_snow_particles.mesh = pmesh
	_snow_particles.scale_amount_min = 0.55
	_snow_particles.scale_amount_max = 1.65
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, 0.14, 0.80, 1.0])
	ramp.colors = PackedColorArray([
		Color(1.0, 1.0, 1.0, 0.0),
		Color(1.0, 1.0, 1.0, 0.92),
		Color(1.0, 1.0, 1.0, 0.80),
		Color(1.0, 1.0, 1.0, 0.0),
	])
	_snow_particles.color_ramp = ramp
	_camera_rig.add_child(_snow_particles)

	# Low-altitude wind-drifting ground spindrift snow-mist sheets anchored around camera rig
	if ResourceLoader.exists("res://shaders/vfx_spindrift.gdshader"):
		var sd_sh := load("res://shaders/vfx_spindrift.gdshader") as Shader
		var sd_mat := ShaderMaterial.new()
		sd_mat.shader = sd_sh
		_spindrift_mat = sd_mat
		var sd_mesh := QuadMesh.new()
		sd_mesh.size = Vector2(18.0, 3.2)
		sd_mesh.material = sd_mat
		var sd_mm := MultiMesh.new()
		sd_mm.transform_format = MultiMesh.TRANSFORM_3D
		sd_mm.use_colors = false
		sd_mm.use_custom_data = true
		sd_mm.instance_count = 20
		sd_mm.mesh = sd_mesh
		for i in range(20):
			var col_i := i % 5
			var row_i := i / 5
			var gx := -28.0 + float(col_i) * (56.0 / 4.0) + sin(float(i) * 2.1) * 2.6
			var gz := -24.0 + float(row_i) * (48.0 / 3.0) + cos(float(i) * 1.7) * 2.8
			var gy := 0.85 + fmod(float(i) * 0.37, 1.15)
			var sc := 0.88 + float(i % 4) * 0.14
			var alpha_w := 0.52 + float((i * 3) % 5) * 0.09
			sd_mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, -0.38).scaled(Vector3(sc, 1.0, 1.0)), Vector3(gx, gy, gz)))
			sd_mm.set_instance_custom_data(i, Color(0.0, 0.0, float(i) / 20.0, minf(0.90, alpha_w)))
		_spindrift_mmi = MultiMeshInstance3D.new()
		_spindrift_mmi.name = "GroundSpindriftMmi"
		_spindrift_mmi.multimesh = sd_mm
		_spindrift_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_camera_rig.add_child(_spindrift_mmi)


func _setup_streetlamps() -> void:
	# Vintage 1930s cast-iron lamppost ArrayMesh (surface 0 = dark cast iron, surface 1 = glowing amber bulb)
	var add_box := func(st_t: SurfaceTool, center: Vector3, sz: Vector3):
		var hx := sz.x * 0.5
		var hy := sz.y * 0.5
		var hz := sz.z * 0.5
		var p := [
			center + Vector3(-hx, -hy, -hz), center + Vector3(hx, -hy, -hz),
			center + Vector3(hx, hy, -hz), center + Vector3(-hx, hy, -hz),
			center + Vector3(-hx, -hy, hz), center + Vector3(hx, -hy, hz),
			center + Vector3(hx, hy, hz), center + Vector3(-hx, hy, hz),
		]
		var faces := [
			[0, 1, 2, 3], [4, 7, 6, 5],
			[0, 4, 5, 1], [3, 2, 6, 7],
			[0, 3, 7, 4], [1, 5, 6, 2],
		]
		for f in faces:
			st_t.add_vertex(p[f[0]]); st_t.add_vertex(p[f[1]]); st_t.add_vertex(p[f[2]])
			st_t.add_vertex(p[f[0]]); st_t.add_vertex(p[f[2]]); st_t.add_vertex(p[f[3]])

	var st_iron := SurfaceTool.new()
	st_iron.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Stepped cast-iron octagonal base plinth + tapered post + curved 5-segment swan-neck arm + bell lantern hood!
	add_box.call(st_iron, Vector3(0.0, 0.08, 0.0), Vector3(0.24, 0.16, 0.24))
	add_box.call(st_iron, Vector3(0.0, 0.24, 0.0), Vector3(0.14, 0.20, 0.14))
	add_box.call(st_iron, Vector3(0.0, 0.96, 0.0), Vector3(0.068, 1.28, 0.068))
	add_box.call(st_iron, Vector3(0.0, 1.62, 0.0), Vector3(0.095, 0.08, 0.095))
	var arc_pts := [
		Vector3(0.0, 1.66, 0.0),
		Vector3(0.06, 1.94, 0.0),
		Vector3(0.18, 2.10, 0.0),
		Vector3(0.32, 2.12, 0.0),
		Vector3(0.42, 2.02, 0.0),
	]
	for ai in range(arc_pts.size() - 1):
		var a0: Vector3 = arc_pts[ai]
		var a1: Vector3 = arc_pts[ai + 1]
		var mid := (a0 + a1) * 0.5
		var seg_len := a0.distance_to(a1) + 0.03
		var ang := atan2(a1.y - a0.y, a1.x - a0.x)
		var b := Basis(Vector3.BACK, ang)
		var hx := seg_len * 0.5
		var hr := 0.025
		var vp := [
			mid + b * Vector3(-hx, -hr, -hr), mid + b * Vector3(hx, -hr, -hr),
			mid + b * Vector3(hx, hr, -hr), mid + b * Vector3(-hx, hr, -hr),
			mid + b * Vector3(-hx, -hr, hr), mid + b * Vector3(hx, -hr, hr),
			mid + b * Vector3(hx, hr, hr), mid + b * Vector3(-hx, hr, hr),
		]
		for ff in [[0,1,2,3],[4,7,6,5],[0,4,5,1],[3,2,6,7],[0,3,7,4],[1,5,6,2]]:
			st_iron.add_vertex(vp[ff[0]]); st_iron.add_vertex(vp[ff[1]]); st_iron.add_vertex(vp[ff[2]])
			st_iron.add_vertex(vp[ff[0]]); st_iron.add_vertex(vp[ff[2]]); st_iron.add_vertex(vp[ff[3]])
	add_box.call(st_iron, Vector3(0.42, 1.97, 0.0), Vector3(0.22, 0.06, 0.22))
	add_box.call(st_iron, Vector3(0.42, 2.02, 0.0), Vector3(0.12, 0.05, 0.12))
	st_iron.generate_normals()
	var lamp_mesh := st_iron.commit()
	var iron_mat := StandardMaterial3D.new()
	iron_mat.albedo_color = Color(0.09, 0.11, 0.14, 1.0)
	iron_mat.roughness = 0.44
	iron_mat.metallic = 0.82
	lamp_mesh.surface_set_material(0, iron_mat)

	var st_bulb := SurfaceTool.new()
	st_bulb.begin(Mesh.PRIMITIVE_TRIANGLES)
	add_box.call(st_bulb, Vector3(0.42, 1.88, 0.0), Vector3(0.11, 0.13, 0.11))
	st_bulb.generate_normals()
	st_bulb.commit(lamp_mesh)
	var bulb_mat := StandardMaterial3D.new()
	bulb_mat.albedo_color = Color(1.0, 0.78, 0.42, 1.0)
	bulb_mat.emission_enabled = true
	bulb_mat.emission = Color(1.0, 0.68, 0.28, 1.0)
	bulb_mat.emission_energy_multiplier = 2.6
	bulb_mat.roughness = 0.20
	lamp_mesh.surface_set_material(1, bulb_mat)

	var lamp_mm := MultiMesh.new()
	lamp_mm.transform_format = MultiMesh.TRANSFORM_3D
	lamp_mm.mesh = lamp_mesh
	_streetlamp_mmi = MultiMeshInstance3D.new()
	_streetlamp_mmi.name = "UrbanStreetlamps"
	_streetlamp_mmi.multimesh = lamp_mm
	_streetlamp_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(_streetlamp_mmi)

	# Warm radial golden amber snow pool beneath each streetlamp
	var grad := Gradient.new()
	grad.colors = PackedColorArray([Color(1.0, 0.76, 0.40, 0.26), Color(1.0, 0.62, 0.24, 0.10), Color(0.95, 0.48, 0.16, 0.0)])
	grad.offsets = PackedFloat32Array([0.0, 0.48, 1.0])
	var ptex := GradientTexture2D.new()
	ptex.gradient = grad
	ptex.fill = GradientTexture2D.FILL_RADIAL
	ptex.fill_from = Vector2(0.5, 0.5)
	ptex.fill_to = Vector2(0.5, 0.0)
	ptex.width = 64
	ptex.height = 64
	var qm := QuadMesh.new()
	qm.size = Vector2(3.4, 3.4)
	qm.orientation = PlaneMesh.FACE_Y
	var pmat := StandardMaterial3D.new()
	pmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pmat.albedo_texture = ptex
	pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	pmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	qm.material = pmat
	var pool_mm := MultiMesh.new()
	pool_mm.transform_format = MultiMesh.TRANSFORM_3D
	pool_mm.mesh = qm
	_streetlamp_pool_mmi = MultiMeshInstance3D.new()
	_streetlamp_pool_mmi.name = "UrbanStreetlampPools"
	_streetlamp_pool_mmi.multimesh = pool_mm
	_streetlamp_pool_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_streetlamp_pool_mmi)

	# Additive volumetric fog halo billboards centered on every streetlamp bulb (y=1.86m)
	var h_grad := Gradient.new()
	h_grad.colors = PackedColorArray([Color(1.0, 0.80, 0.46, 0.36), Color(1.0, 0.62, 0.24, 0.12), Color(1.0, 0.50, 0.16, 0.0)])
	h_grad.offsets = PackedFloat32Array([0.0, 0.40, 1.0])
	var htex := GradientTexture2D.new()
	htex.gradient = h_grad
	htex.fill = GradientTexture2D.FILL_RADIAL
	htex.fill_from = Vector2(0.5, 0.5)
	htex.fill_to = Vector2(0.5, 0.0)
	htex.width = 64
	htex.height = 64
	var hqm := QuadMesh.new()
	hqm.size = Vector2(0.88, 0.88)
	var hmat := StandardMaterial3D.new()
	hmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	hmat.albedo_texture = htex
	hmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	hmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	hmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	hmat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	hqm.material = hmat
	var halo_mm := MultiMesh.new()
	halo_mm.transform_format = MultiMesh.TRANSFORM_3D
	halo_mm.mesh = hqm
	_streetlamp_halo_mmi = MultiMeshInstance3D.new()
	_streetlamp_halo_mmi.name = "UrbanStreetlampHalos"
	_streetlamp_halo_mmi.multimesh = halo_mm
	_streetlamp_halo_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_streetlamp_halo_mmi)


func _rebuild_streetlamps(bytes: PackedByteArray) -> void:
	if _streetlamp_mmi == null or _streetlamp_pool_mmi == null:
		return
	var lamp_xfs: Array[Transform3D] = []
	var pool_xfs: Array[Transform3D] = []
	var halo_xfs: Array[Transform3D] = []
	_streetlamp_bulb_positions.clear()
	var max_lamps := 32
	# Avoid placing lampposts right next to active non-rail vehicles (Snowplow, Half-Track, Tractor, Tanks)
	var veh_positions: Array[Vector2] = []
	if sim != null:
		for vk in [30, 39, 40, 46, 47]:
			var vbuf: PackedFloat32Array = sim.get_archetype_multimesh_buffer(vk)
			var vcnt := vbuf.size() / 16
			for vi in range(vcnt):
				var vo := vi * 16
				veh_positions.append(Vector2(vbuf[vo + 3], vbuf[vo + 11]))
	for py in range(2, OVERLAY_SIZE - 2):
		for px in range(2, OVERLAY_SIZE - 2):
			if lamp_xfs.size() >= max_lamps:
				break
			var wx := _win_origin_x + px
			var wz := _win_origin_y + py
			if ((wx + wz) % 10) != 0:
				continue
			var r_here := bytes[(py * OVERLAY_SIZE + px) * 4 + 1]
			if r_here < 115:
				continue
			# Place lamp on outer shoulder edge facing snow, clear of corners/intersections & vehicles, >= 9.5m apart!
			var dirs := [[0, -1], [0, 1], [-1, 0], [1, 0]]
			var placed := false
			for d in dirs:
				var nx: int = px + d[0]
				var ny: int = py + d[1]
				var r_n := bytes[(ny * OVERLAY_SIZE + nx) * 4 + 1]
				if r_n < 30:
					var tx: int = -d[1]
					var ty: int = d[0]
					# Require continuous straight curb on both along-road neighbors (reject intersection corners)
					var r_t1 := bytes[((py + ty) * OVERLAY_SIZE + (px + tx)) * 4 + 1]
					var r_t2 := bytes[((py - ty) * OVERLAY_SIZE + (px - tx)) * 4 + 1]
					if r_t1 < 30 or r_t2 < 30:
						continue
					var r_nt1 := bytes[((ny + ty) * OVERLAY_SIZE + (nx + tx)) * 4 + 1]
					var r_nt2 := bytes[((ny - ty) * OVERLAY_SIZE + (nx - tx)) * 4 + 1]
					if r_nt1 >= 30 or r_nt2 >= 30:
						continue
					var side_x := float(d[0])
					var side_z := float(d[1])
					var lx := float(wx) + 0.5 + side_x * 0.54
					var lz := float(wz) + 0.5 + side_z * 0.54
					var near_veh := false
					for vp in veh_positions:
						if vp.distance_squared_to(Vector2(lx, lz)) < 5.76:
							near_veh = true
							break
					if near_veh:
						continue
					var too_close := false
					for prev_xf in lamp_xfs:
						if prev_xf.origin.distance_squared_to(Vector3(lx, 0.0, lz)) < 90.0:
							too_close = true
							break
					if too_close:
						continue
					var yaw := atan2(side_z, side_x) + PI # Curved swan-neck arm reaches inward over road!
					var bulb_pos := Vector3(lx - side_x * 0.44, 1.88, lz - side_z * 0.44)
					lamp_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(lx, 0.0, lz)))
					pool_xfs.append(Transform3D(Basis.IDENTITY, Vector3(float(wx) + 0.5, 0.085, float(wz) + 0.5)))
					halo_xfs.append(Transform3D(Basis.IDENTITY, bulb_pos))
					_streetlamp_bulb_positions.append(bulb_pos)
					placed = true
					break
			if placed and lamp_xfs.size() >= max_lamps:
				break
	var lmm := _streetlamp_mmi.multimesh
	var pmm := _streetlamp_pool_mmi.multimesh
	if lmm.instance_count != lamp_xfs.size():
		lmm.instance_count = lamp_xfs.size()
	if pmm.instance_count != pool_xfs.size():
		pmm.instance_count = pool_xfs.size()
	for i in range(lamp_xfs.size()):
		lmm.set_instance_transform(i, lamp_xfs[i])
		pmm.set_instance_transform(i, pool_xfs[i])
	if _streetlamp_halo_mmi != null:
		var hmm := _streetlamp_halo_mmi.multimesh
		if hmm.instance_count != halo_xfs.size():
			hmm.instance_count = halo_xfs.size()
		for i in range(halo_xfs.size()):
			hmm.set_instance_transform(i, halo_xfs[i])


func _append_st_box(st: SurfaceTool, center: Vector3, sz: Vector3, col: Color, ao: float = 0.88, rot_z: float = 0.0) -> void:
	var hx := sz.x * 0.5
	var hy := sz.y * 0.5
	var hz := sz.z * 0.5
	var basis := Basis(Vector3.BACK, rot_z) if absf(rot_z) > 0.001 else Basis.IDENTITY
	var p: Array[Vector3] = [
		center + basis * Vector3(-hx, -hy, -hz), center + basis * Vector3(hx, -hy, -hz),
		center + basis * Vector3(hx, hy, -hz), center + basis * Vector3(-hx, hy, -hz),
		center + basis * Vector3(-hx, -hy, hz), center + basis * Vector3(hx, -hy, hz),
		center + basis * Vector3(hx, hy, hz), center + basis * Vector3(-hx, hy, hz),
	]
	var faces := [
		[0, 1, 2, 3], [4, 7, 6, 5],
		[0, 4, 5, 1], [3, 2, 6, 7],
		[0, 3, 7, 4], [1, 5, 6, 2],
	]
	var uvs := [Vector2(0, 0), Vector2(sz.x * 0.45, 0), Vector2(sz.x * 0.45, sz.y * 0.45), Vector2(0, sz.y * 0.45)]
	st.set_color(col)
	st.set_uv2(Vector2(ao, 0.25))
	for f in faces:
		st.set_uv(uvs[0]); st.add_vertex(p[f[0]])
		st.set_uv(uvs[1]); st.add_vertex(p[f[1]])
		st.set_uv(uvs[2]); st.add_vertex(p[f[2]])
		st.set_uv(uvs[0]); st.add_vertex(p[f[0]])
		st.set_uv(uvs[2]); st.add_vertex(p[f[2]])
		st.set_uv(uvs[3]); st.add_vertex(p[f[3]])


func _append_st_cyl(st: SurfaceTool, center: Vector3, r: float, h: float, segs: int, col: Color, ao: float = 0.85) -> void:
	var hy := h * 0.5
	st.set_color(col)
	st.set_uv2(Vector2(ao, 0.25))
	var top_c := center + Vector3(0.0, hy, 0.0)
	var bot_c := center + Vector3(0.0, -hy, 0.0)
	for i in range(segs):
		var a0 := (float(i) / float(segs)) * TAU
		var a1 := (float(i + 1) / float(segs)) * TAU
		var p0 := Vector3(cos(a0) * r, 0.0, sin(a0) * r)
		var p1 := Vector3(cos(a1) * r, 0.0, sin(a1) * r)
		var u0 := float(i) / float(segs)
		var u1 := float(i + 1) / float(segs)
		st.set_uv(Vector2(u0, 0.0)); st.add_vertex(bot_c + p0)
		st.set_uv(Vector2(u1, 0.0)); st.add_vertex(bot_c + p1)
		st.set_uv(Vector2(u1, 1.0)); st.add_vertex(top_c + p1)
		st.set_uv(Vector2(u0, 0.0)); st.add_vertex(bot_c + p0)
		st.set_uv(Vector2(u1, 1.0)); st.add_vertex(top_c + p1)
		st.set_uv(Vector2(u0, 1.0)); st.add_vertex(top_c + p0)
		st.set_uv(Vector2(0.5, 0.5)); st.add_vertex(top_c)
		st.set_uv(Vector2(u0, 0.0)); st.add_vertex(top_c + p0)
		st.set_uv(Vector2(u1, 0.0)); st.add_vertex(top_c + p1)
		st.set_uv(Vector2(0.5, 0.5)); st.add_vertex(bot_c)
		st.set_uv(Vector2(u1, 0.0)); st.add_vertex(bot_c + p1)
		st.set_uv(Vector2(u0, 0.0)); st.add_vertex(bot_c + p0)


func _make_dressing_mmi(node_name: String, mesh: Mesh, use_custom: bool = false, cast_sh: bool = true) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = false
	mm.use_custom_data = use_custom
	mm.mesh = mesh
	var mmi := MultiMeshInstance3D.new()
	mmi.name = node_name
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_archetype_rig.add_child(mmi)
	return mmi


func _setup_urban_dressing() -> void:
	if _archetype_rig == null or _brutalist_mat == null:
		return
	# 1. Continuous 3.6m x 1.18m dark brutalist buttressed concrete compound wall (true linear slate colors!)
	var st_w := SurfaceTool.new()
	st_w.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_w, Vector3(0.0, 0.54, 0.0), Vector3(3.40, 1.08, 0.24), Color(0.055, 0.068, 0.085, 1.00), 0.78)
	for px in [-1.68, -0.56, 0.56, 1.68]:
		_append_st_box(st_w, Vector3(px, 0.59, 0.0), Vector3(0.32, 1.18, 0.38), Color(0.038, 0.048, 0.062, 1.00), 0.70)
	_append_st_box(st_w, Vector3(0.0, 0.20, 0.14), Vector3(3.52, 0.14, 0.10), Color(0.032, 0.040, 0.052, 0.80), 0.70)
	_append_st_box(st_w, Vector3(0.0, 1.13, 0.0), Vector3(3.64, 0.065, 0.32), Color(0.46, 0.54, 0.62, 0.90), 0.94)
	_append_st_box(st_w, Vector3(-1.68, 0.90, 0.22), Vector3(0.11, 0.15, 0.08), Color(1.0, 0.68, 0.24, 0.15), 1.00)
	_append_st_box(st_w, Vector3(1.68, 0.90, 0.22), Vector3(0.11, 0.15, 0.08), Color(1.0, 0.68, 0.24, 0.15), 1.00)
	st_w.generate_normals()
	var w_mesh := st_w.commit()
	w_mesh.surface_set_material(0, _brutalist_mat)
	_yard_walls_mmi = _make_dressing_mmi("YardWallsMmi", w_mesh)

	# 1b. Hero 3.4m wide x 1.85m tall dark brutalist arched compound gateway w/ vertical barred iron gate grilles & twin lanterns
	var st_g := SurfaceTool.new()
	st_g.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_g, Vector3(-1.35, 0.88, 0.0), Vector3(0.66, 1.76, 0.46), Color(0.055, 0.068, 0.085, 1.00), 0.76)
	_append_st_box(st_g, Vector3(1.35, 0.88, 0.0), Vector3(0.66, 1.76, 0.46), Color(0.055, 0.068, 0.085, 1.00), 0.76)
	_append_st_box(st_g, Vector3(0.0, 1.62, 0.0), Vector3(3.40, 0.34, 0.42), Color(0.042, 0.052, 0.066, 1.00), 0.80)
	_append_st_box(st_g, Vector3(0.0, 1.38, 0.0), Vector3(2.22, 0.12, 0.28), Color(0.030, 0.038, 0.050, 0.80), 0.72)
	# Recessed barred iron gate grilles framing the archway
	for gx in [-0.90, -0.70, 0.70, 0.90]:
		_append_st_box(st_g, Vector3(gx, 0.68, 0.06), Vector3(0.05, 1.32, 0.05), Color(0.035, 0.042, 0.055, 0.80), 0.72)
	_append_st_box(st_g, Vector3(-0.80, 0.36, 0.06), Vector3(0.32, 0.05, 0.06), Color(0.040, 0.048, 0.060, 0.80), 0.74)
	_append_st_box(st_g, Vector3(0.80, 0.36, 0.06), Vector3(0.32, 0.05, 0.06), Color(0.040, 0.048, 0.060, 0.80), 0.74)
	_append_st_box(st_g, Vector3(0.0, 1.82, 0.0), Vector3(3.46, 0.065, 0.46), Color(0.46, 0.54, 0.62, 0.90), 0.94)
	# Twin glowing amber gate lanterns
	_append_st_box(st_g, Vector3(-1.12, 1.24, 0.28), Vector3(0.16, 0.22, 0.14), Color(1.0, 0.72, 0.28, 0.15), 1.00)
	_append_st_box(st_g, Vector3(1.12, 1.24, 0.28), Vector3(0.16, 0.22, 0.14), Color(1.0, 0.72, 0.28, 0.15), 1.00)
	st_g.generate_normals()
	var g_mesh := st_g.commit()
	g_mesh.surface_set_material(0, _brutalist_mat)
	_yard_gate_mmi = _make_dressing_mmi("YardGateMmi", g_mesh)

	# 1c. Industrial 2.6m x 1.05m iron picket yard fence (07-hud-mockup.jpg around Boilers & Refineries)
	var st_fn := SurfaceTool.new()
	st_fn.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_fn, Vector3(0.0, 0.14, 0.0), Vector3(2.60, 0.28, 0.20), Color(0.062, 0.076, 0.094, 1.00), 0.78)
	_append_st_box(st_fn, Vector3(0.0, 0.98, 0.0), Vector3(2.60, 0.06, 0.07), Color(0.045, 0.055, 0.070, 0.80), 0.82)
	_append_st_box(st_fn, Vector3(0.0, 0.42, 0.0), Vector3(2.60, 0.05, 0.06), Color(0.045, 0.055, 0.070, 0.80), 0.78)
	for px in [-1.25, 0.0, 1.25]:
		_append_st_box(st_fn, Vector3(px, 0.56, 0.0), Vector3(0.12, 1.12, 0.12), Color(0.036, 0.045, 0.058, 0.80), 0.76)
	for bi in range(11):
		var bx := -1.10 + float(bi) * 0.22
		_append_st_box(st_fn, Vector3(bx, 0.68, 0.0), Vector3(0.04, 0.72, 0.04), Color(0.042, 0.052, 0.065, 0.80), 0.80)
	_append_st_box(st_fn, Vector3(0.0, 0.30, 0.0), Vector3(2.58, 0.045, 0.18), Color(0.46, 0.54, 0.62, 0.90), 0.94)
	st_fn.generate_normals()
	var fn_mesh := st_fn.commit()
	fn_mesh.surface_set_material(0, _brutalist_mat)
	_yard_fence_mmi = _make_dressing_mmi("YardFenceMmi", fn_mesh)

	# 2. Fortified 3.0m seamless interlocking sandbag parapet + timber stakes + steel X-posts & wire rail
	var st_f := SurfaceTool.new()
	st_f.begin(Mesh.PRIMITIVE_TRIANGLES)
	for row in range(3):
		for bi in range(6):
			var bx := -1.20 + float(bi) * 0.48 + (0.18 if row == 1 else 0.0)
			if bx > 1.32:
				bx -= 2.88
			var bag_col := Color(0.24, 0.21, 0.155, 1.00) if ((bi + row) % 2 == 0) else Color(0.20, 0.175, 0.13, 1.00)
			_append_st_box(st_f, Vector3(bx, 0.13 + float(row) * 0.19, 0.0), Vector3(0.51, 0.20, 0.40), bag_col, 0.80)
	_append_st_box(st_f, Vector3(0.0, 0.28, 0.0), Vector3(2.94, 0.52, 0.32), Color(0.16, 0.14, 0.105, 1.00), 0.72)
	for px in [-1.25, -0.42, 0.42, 1.25]:
		_append_st_box(st_f, Vector3(px, 0.72, 0.0), Vector3(0.06, 0.62, 0.06), Color(0.045, 0.055, 0.068, 0.80), 0.76, 0.38)
		_append_st_box(st_f, Vector3(px, 0.72, 0.0), Vector3(0.06, 0.62, 0.06), Color(0.045, 0.055, 0.068, 0.80), 0.76, -0.38)
		_append_st_box(st_f, Vector3(px, 0.32, 0.24), Vector3(0.09, 0.64, 0.09), Color(0.09, 0.065, 0.042, 1.00), 0.74)
	_append_st_box(st_f, Vector3(0.0, 0.86, 0.0), Vector3(2.96, 0.045, 0.11), Color(0.08, 0.095, 0.115, 0.80), 0.88)
	_append_st_box(st_f, Vector3(0.0, 0.68, 0.0), Vector3(2.90, 0.04, 0.09), Color(0.08, 0.095, 0.115, 0.84), 0.84)
	_append_st_box(st_f, Vector3(0.0, 0.61, 0.0), Vector3(2.92, 0.048, 0.34), Color(0.46, 0.54, 0.62, 0.90), 0.94)
	st_f.generate_normals()
	var f_mesh := st_f.commit()
	f_mesh.surface_set_material(0, _brutalist_mat)
	_fort_barricade_mmi = _make_dressing_mmi("FortBarricadeMmi", f_mesh)

	# 3. Industrial yard crates & cylindrical ribbed diesel oil drums cluster
	var st_p := SurfaceTool.new()
	st_p.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_p, Vector3(-0.22, 0.22, 0.0), Vector3(0.46, 0.44, 0.42), Color(0.30, 0.25, 0.19, 1.00), 0.78)
	_append_st_box(st_p, Vector3(-0.22, 0.22, 0.0), Vector3(0.48, 0.07, 0.44), Color(0.18, 0.16, 0.14, 0.80), 0.76)
	_append_st_box(st_p, Vector3(-0.18, 0.56, 0.02), Vector3(0.34, 0.28, 0.32), Color(0.28, 0.27, 0.22, 1.00), 0.86)
	_append_st_cyl(st_p, Vector3(0.28, 0.28, 0.05), 0.155, 0.56, 10, Color(0.38, 0.22, 0.14, 0.80), 0.78)
	_append_st_cyl(st_p, Vector3(0.28, 0.14, 0.05), 0.168, 0.04, 10, Color(0.18, 0.16, 0.15, 0.80), 0.74)
	_append_st_cyl(st_p, Vector3(0.28, 0.42, 0.05), 0.168, 0.04, 10, Color(0.18, 0.16, 0.15, 0.80), 0.74)
	_append_st_cyl(st_p, Vector3(0.58, 0.28, -0.06), 0.155, 0.56, 10, Color(0.20, 0.25, 0.30, 0.80), 0.80)
	_append_st_cyl(st_p, Vector3(0.58, 0.28, -0.06), 0.168, 0.04, 10, Color(0.14, 0.17, 0.20, 0.80), 0.76)
	_append_st_box(st_p, Vector3(-0.20, 0.72, 0.02), Vector3(0.30, 0.035, 0.28), Color(0.84, 0.89, 0.94, 0.90), 0.96)
	st_p.generate_normals()
	var p_mesh := st_p.commit()
	p_mesh.surface_set_material(0, _brutalist_mat)
	_yard_props_mmi = _make_dressing_mmi("YardPropsMmi", p_mesh, false, false)

	# 4. Sculpted 5-segment curved leeward sastrugi snowdrift berm (2.8m wide, arched 0.28m crest tapering to 0.06m)
	var st_d := SurfaceTool.new()
	st_d.begin(Mesh.PRIMITIVE_TRIANGLES)
	st_d.set_color(Color(0.90, 0.94, 0.98, 0.90))
	st_d.set_uv2(Vector2(0.96, 0.08))
	var d_segs := 5
	var d_half_w := 1.40
	var d_bot_y := -0.04
	var d_back_z := 0.30
	var d_front_z := -0.58
	for si in range(d_segs):
		var t0 := float(si) / float(d_segs)
		var t1 := float(si + 1) / float(d_segs)
		var x0 := lerpf(-d_half_w, d_half_w, t0)
		var x1 := lerpf(-d_half_w, d_half_w, t1)
		var u0 := sin(t0 * PI)
		var u1 := sin(t1 * PI)
		var h0 := lerpf(0.06, 0.28, u0 * u0)
		var h1 := lerpf(0.06, 0.28, u1 * u1)
		var fz0 := lerpf(-0.30, d_front_z, u0)
		var fz1 := lerpf(-0.30, d_front_z, u1)
		var p_bl := Vector3(x0, d_bot_y, fz0)
		var p_br := Vector3(x1, d_bot_y, fz1)
		var p_tl := Vector3(x0, h0, d_back_z * 0.55)
		var p_tr := Vector3(x1, h1, d_back_z * 0.55)
		var p_bkl := Vector3(x0, d_bot_y, d_back_z)
		var p_bkr := Vector3(x1, d_bot_y, d_back_z)
		st_d.set_uv(Vector2(t0, 0.0)); st_d.add_vertex(p_bl)
		st_d.set_uv(Vector2(t1, 0.0)); st_d.add_vertex(p_br)
		st_d.set_uv(Vector2(t1, 1.0)); st_d.add_vertex(p_tr)
		st_d.set_uv(Vector2(t0, 0.0)); st_d.add_vertex(p_bl)
		st_d.set_uv(Vector2(t1, 1.0)); st_d.add_vertex(p_tr)
		st_d.set_uv(Vector2(t0, 1.0)); st_d.add_vertex(p_tl)
		st_d.set_uv(Vector2(t0, 1.0)); st_d.add_vertex(p_tl)
		st_d.set_uv(Vector2(t1, 1.0)); st_d.add_vertex(p_tr)
		st_d.set_uv(Vector2(t1, 0.0)); st_d.add_vertex(p_bkr)
		st_d.set_uv(Vector2(t0, 1.0)); st_d.add_vertex(p_tl)
		st_d.set_uv(Vector2(t1, 0.0)); st_d.add_vertex(p_bkr)
		st_d.set_uv(Vector2(t0, 0.0)); st_d.add_vertex(p_bkl)
	st_d.generate_normals()
	var d_mesh := st_d.commit()
	d_mesh.surface_set_material(0, _brutalist_mat)
	_drift_skirt_mmi = _make_dressing_mmi("DriftSkirtMmi", d_mesh, false, false)

	# 4b. Authored hero rubble, shattered concrete slabs, rebar rods & bent steel beam debris pile
	var st_rb := SurfaceTool.new()
	st_rb.begin(Mesh.PRIMITIVE_TRIANGLES)
	var conc_a := Color(0.068, 0.080, 0.095, 1.00)
	var conc_b := Color(0.044, 0.052, 0.064, 1.00)
	var rebar_col := Color(0.14, 0.07, 0.04, 0.80)
	var beam_col := Color(0.045, 0.055, 0.068, 0.80)
	var snow_cap := Color(0.84, 0.89, 0.94, 0.90)
	_append_st_box(st_rb, Vector3(-0.22, 0.14, 0.04), Vector3(0.68, 0.24, 0.54), conc_a, 0.72, 0.22)
	_append_st_box(st_rb, Vector3(0.28, 0.12, -0.06), Vector3(0.56, 0.20, 0.44), conc_b, 0.70, -0.28)
	_append_st_box(st_rb, Vector3(0.02, 0.28, -0.02), Vector3(0.46, 0.16, 0.38), conc_a, 0.78, 0.36)
	_append_st_box(st_rb, Vector3(-0.48, 0.08, -0.14), Vector3(0.28, 0.14, 0.26), conc_b, 0.68, -0.45)
	_append_st_box(st_rb, Vector3(0.54, 0.07, 0.12), Vector3(0.24, 0.12, 0.24), conc_a, 0.70, 0.50)
	# Protruding rusted rebar rods & bent steel I-beam fragment
	_append_st_box(st_rb, Vector3(-0.10, 0.38, 0.10), Vector3(0.032, 0.46, 0.032), rebar_col, 0.88, 0.48)
	_append_st_box(st_rb, Vector3(0.16, 0.35, -0.08), Vector3(0.032, 0.42, 0.032), rebar_col, 0.88, -0.56)
	_append_st_box(st_rb, Vector3(0.04, 0.22, 0.22), Vector3(0.76, 0.08, 0.10), beam_col, 0.82, -0.32)
	# Snow-mantled cap accents
	_append_st_box(st_rb, Vector3(-0.20, 0.27, 0.04), Vector3(0.44, 0.045, 0.36), snow_cap, 0.96, 0.22)
	_append_st_box(st_rb, Vector3(0.04, 0.37, -0.02), Vector3(0.32, 0.04, 0.26), snow_cap, 0.96, 0.36)
	st_rb.generate_normals()
	var rb_mesh := st_rb.commit()
	rb_mesh.surface_set_material(0, _brutalist_mat)
	_rubble_props_mmi = _make_dressing_mmi("RubblePropsMmi", rb_mesh, false, false)

	# 5. Sculpted 3D cast-iron valve bonnet + 6-spoke handwheel with glowing cyan/amber hub core
	var st_v := SurfaceTool.new()
	st_v.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 12
	var r_wh := 0.165
	for si in range(segs):
		var a := (float(si) / float(segs)) * TAU
		var px := cos(a) * r_wh
		var py := sin(a) * r_wh
		_append_st_box(st_v, Vector3(px, py, 0.0), Vector3(0.036, 0.092, 0.036), Color(0.18, 0.22, 0.26, 0.80), 0.84, a)
	for spi in range(3):
		var sa := (float(spi) / 3.0) * PI
		_append_st_box(st_v, Vector3(0.0, 0.0, 0.0), Vector3(r_wh * 1.9, 0.026, 0.026), Color(0.22, 0.26, 0.31, 0.80), 0.84, sa)
	_append_st_box(st_v, Vector3(0.0, 0.0, 0.015), Vector3(0.085, 0.085, 0.06), Color(0.24, 0.82, 0.92, 0.50), 0.96)
	_append_st_box(st_v, Vector3(0.0, 0.0, -0.075), Vector3(0.072, 0.072, 0.16), Color(0.15, 0.18, 0.21, 0.80), 0.82)
	st_v.generate_normals()
	var v_mesh := st_v.commit()
	v_mesh.surface_set_material(0, _brutalist_mat)
	_pipe_wheel_mmi = _make_dressing_mmi("PipeValveWheelMmi", v_mesh, true, false)

	# 6. Grounded 2.05m cross-braced industrial steel portal gantry tower (weathered arctic concrete & steel)
	var st_ps := SurfaceTool.new()
	st_ps.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_ps, Vector3(0.0, 0.14, -0.34), Vector3(0.36, 0.28, 0.28), Color(0.24, 0.27, 0.31, 1.00), 0.76)
	_append_st_box(st_ps, Vector3(0.0, 0.14, 0.34), Vector3(0.36, 0.28, 0.28), Color(0.24, 0.27, 0.31, 1.00), 0.76)
	_append_st_box(st_ps, Vector3(0.0, 1.09, -0.28), Vector3(0.11, 1.92, 0.11), Color(0.15, 0.18, 0.22, 0.80), 0.78)
	_append_st_box(st_ps, Vector3(0.0, 1.09, 0.28), Vector3(0.11, 1.92, 0.11), Color(0.15, 0.18, 0.22, 0.80), 0.78)
	_append_st_box(st_ps, Vector3(0.0, 0.82, 0.0), Vector3(0.065, 0.065, 0.56), Color(0.17, 0.20, 0.24, 0.80), 0.80)
	_append_st_box(st_ps, Vector3(0.0, 1.48, 0.0), Vector3(0.065, 0.065, 0.56), Color(0.17, 0.20, 0.24, 0.80), 0.80)
	_append_st_box(st_ps, Vector3(0.0, 1.15, 0.0), Vector3(0.055, 0.72, 0.055), Color(0.18, 0.21, 0.25, 0.80), 0.80, 0.0)
	_append_st_box(st_ps, Vector3(0.0, 1.99, 0.0), Vector3(0.24, 0.12, 0.66), Color(0.15, 0.18, 0.22, 0.80), 0.86)
	st_ps.generate_normals()
	var ps_mesh := st_ps.commit()
	ps_mesh.surface_set_material(0, _brutalist_mat)
	_pipe_stanchion_mmi = _make_dressing_mmi("PipeStanchionMmi", ps_mesh)

	# 7. Grounded vertical flanged steel twin-pipe drop-riser manifold flush with Y=2.048m gantry
	var st_pr := SurfaceTool.new()
	st_pr.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_pr, Vector3(0.0, 2.048, 0.0), Vector3(0.42, 0.26, 0.44), Color(0.13, 0.16, 0.20, 0.80), 0.82)
	_append_st_cyl(st_pr, Vector3(0.0, 1.024, -0.145), 0.128, 2.048, 12, Color(0.19, 0.22, 0.26, 0.80), 0.80)
	_append_st_cyl(st_pr, Vector3(0.0, 1.024, 0.145), 0.104, 2.048, 10, Color(0.16, 0.19, 0.23, 0.80), 0.78)
	for fy in [0.58, 1.22, 1.78]:
		_append_st_cyl(st_pr, Vector3(0.0, fy, -0.145), 0.162, 0.052, 12, Color(0.13, 0.16, 0.20, 0.80), 0.76)
		_append_st_cyl(st_pr, Vector3(0.0, fy, 0.145), 0.138, 0.048, 10, Color(0.13, 0.16, 0.20, 0.80), 0.76)
	_append_st_box(st_pr, Vector3(0.0, 0.14, 0.0), Vector3(0.42, 0.28, 0.66), Color(0.24, 0.27, 0.31, 1.00), 0.76)
	st_pr.generate_normals()
	var pr_mesh := st_pr.commit()
	pr_mesh.surface_set_material(0, _brutalist_mat)
	_pipe_riser_mmi = _make_dressing_mmi("PipeRiserMmi", pr_mesh)

	# 8. Sleek bolted 90-degree elbow junction collar housing sealing corner pipe turns at Y=2.048m
	var st_pe := SurfaceTool.new()
	st_pe.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_pe, Vector3(0.0, 2.048, 0.0), Vector3(0.48, 0.32, 0.48), Color(0.16, 0.19, 0.23, 0.80), 0.82)
	_append_st_box(st_pe, Vector3(0.0, 2.22, 0.0), Vector3(0.54, 0.045, 0.54), Color(0.12, 0.15, 0.19, 0.80), 0.86)
	st_pe.generate_normals()
	var pe_mesh := st_pe.commit()
	pe_mesh.surface_set_material(0, _brutalist_mat)
	_pipe_elbow_mmi = _make_dressing_mmi("PipeElbowMmi", pe_mesh, false, false)

	# 9. Grounded brutalist concrete viaduct pier buttress anchored flush into snow (y=-0.04, h=0.36m)
	var st_vp := SurfaceTool.new()
	st_vp.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_st_box(st_vp, Vector3(0.0, 0.14, -1.04), Vector3(0.96, 0.36, 0.46), Color(0.24, 0.27, 0.31, 1.00), 0.72)
	_append_st_box(st_vp, Vector3(0.0, 0.14, 1.04), Vector3(0.96, 0.36, 0.46), Color(0.24, 0.27, 0.31, 1.00), 0.72)
	_append_st_box(st_vp, Vector3(0.0, 0.34, -0.92), Vector3(0.80, 0.16, 0.28), Color(0.26, 0.29, 0.33, 1.00), 0.82)
	_append_st_box(st_vp, Vector3(0.0, 0.34, 0.92), Vector3(0.80, 0.16, 0.28), Color(0.26, 0.29, 0.33, 1.00), 0.82)
	st_vp.generate_normals()
	var vp_mesh := st_vp.commit()
	vp_mesh.surface_set_material(0, _brutalist_mat)
	_viaduct_pier_mmi = _make_dressing_mmi("ViaductPierMmi", vp_mesh, false, false)

	# 10. Slim weathered arctic concrete rail end abutment & rusted steel buffer-stop
	var st_va := SurfaceTool.new()
	st_va.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ab_col := Color(0.24, 0.27, 0.31, 1.00)
	var ab_dark := Color(0.17, 0.20, 0.24, 1.00)
	var ab_rust := Color(0.26, 0.14, 0.09, 0.80)
	var ab_snow := Color(0.76, 0.82, 0.88, 0.90)
	# Slim ground-level concrete headwall + coping cap + snow mantle
	_append_st_box(st_va, Vector3(0.0, 0.41, 0.0), Vector3(0.52, 0.82, 1.62), ab_col, 0.78)
	_append_st_box(st_va, Vector3(-0.04, 0.84, 0.0), Vector3(0.60, 0.10, 1.72), ab_dark, 0.86)
	_append_st_box(st_va, Vector3(-0.04, 0.91, 0.0), Vector3(0.56, 0.045, 1.64), ab_snow, 0.94)
	# Compact sloped embankment tail behind headwall (-X)
	_append_st_box(st_va, Vector3(-0.55, 0.26, 0.0), Vector3(0.56, 0.52, 1.48), ab_col, 0.74)
	# Wing walls framing the rail bed toward track (+X)
	_append_st_box(st_va, Vector3(0.32, 0.28, -0.76), Vector3(0.46, 0.56, 0.22), ab_col, 0.80)
	_append_st_box(st_va, Vector3(0.32, 0.28, 0.76), Vector3(0.46, 0.56, 0.22), ab_col, 0.80)
	# Rusted steel bumper beam + twin spring-buffers facing track (+X)
	_append_st_box(st_va, Vector3(0.32, 0.62, 0.0), Vector3(0.18, 0.22, 1.42), ab_rust, 0.86)
	_append_st_box(st_va, Vector3(0.46, 0.62, -0.42), Vector3(0.18, 0.18, 0.18), ab_rust, 0.90)
	_append_st_box(st_va, Vector3(0.46, 0.62, 0.42), Vector3(0.18, 0.18, 0.18), ab_rust, 0.90)
	st_va.generate_normals()
	var va_mesh := st_va.commit()
	va_mesh.surface_set_material(0, _brutalist_mat)
	_viaduct_abutment_mmi = _make_dressing_mmi("ViaductAbutmentMmi", va_mesh)


func _road_at_world(wx: float, wz: float, bytes: PackedByteArray) -> int:
	if bytes.size() != OVERLAY_SIZE * OVERLAY_SIZE * 4:
		return 0
	var px := int(floor(wx)) - _win_origin_x
	var py := int(floor(wz)) - _win_origin_y
	if px < 0 or py < 0 or px >= OVERLAY_SIZE or py >= OVERLAY_SIZE:
		return 0
	return bytes[(py * OVERLAY_SIZE + px) * 4 + 1]


func _rebuild_urban_dressing(bytes: PackedByteArray) -> void:
	if _yard_walls_mmi == null or sim == null:
		return
	var ind_kinds := [1, 3, 20, 21, 24, 26, 28, 29, 36, 37]
	var mil_kinds := [7, 34, 35, 45]
	var all_bld_kinds := [1, 2, 3, 4, 5, 6, 7, 20, 21, 24, 25, 26, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 43, 45]

	var b_positions: Array[Vector2] = []
	var b_records: Array[Vector3] = [] # x, z, kind
	for k in all_bld_kinds:
		var buf: PackedFloat32Array = sim.get_archetype_multimesh_buffer(k)
		var cnt := buf.size() / 16
		for i in range(cnt):
			var o := i * 16
			var bx: float = buf[o + 3]
			var bz: float = buf[o + 11]
			b_positions.append(Vector2(bx, bz))
			b_records.append(Vector3(bx, bz, float(k)))

	var sig := "%d_%d_%d" % [b_records.size(), _win_origin_x, _win_origin_y]
	if sig == _last_dressing_sig:
		return
	_last_dressing_sig = sig

	var wall_xfs: Array[Transform3D] = []
	var gate_xfs: Array[Transform3D] = []
	var fence_xfs: Array[Transform3D] = []
	var fort_xfs: Array[Transform3D] = []
	var prop_xfs: Array[Transform3D] = []
	var drift_xfs: Array[Transform3D] = []
	var rubble_xfs: Array[Transform3D] = []
	var heavy_ind_kinds := [1, 3, 20, 26, 28, 36, 37]
	_gate_lantern_positions.clear()
	var sides := [
		[Vector2(0.0, -1.0), 0.0],
		[Vector2(0.0, 1.0), PI],
		[Vector2(-1.0, 0.0), PI * 0.5],
		[Vector2(1.0, 0.0), -PI * 0.5],
	]
	for rec in b_records:
		var cx: float = rec.x
		var cz: float = rec.y
		var k := int(rec.z)
		if absf(cx - (_win_origin_x + 64.0)) > 58.0 or absf(cz - (_win_origin_y + 64.0)) > 58.0:
			continue
		var placed_w := 0
		var placed_g := 0
		var placed_f := 0
		var placed_p := 0
		var placed_d := 0
		var placed_r := 0
		var is_ind := ind_kinds.has(k)
		var is_mil := mil_kinds.has(k)
		var is_ruin := (k == 38)
		var is_heavy_ind := heavy_ind_kinds.has(k)
		for s in sides:
			var nrm: Vector2 = s[0]
			if k == 1 and nrm.y > 0.5:
				continue # Keep Boiler front firebox & stairs completely open to the courtyard plaza!
			var tan := Vector2(-nrm.y, nrm.x)
			var yaw: float = s[1]
			var wx := cx + nrm.x * 2.25
			var wz := cz + nrm.y * 2.25
			# Verify center AND both tangential ends (-1.45, +1.45) clear roads so no wall/barricade enters streets!
			if _road_at_world(wx, wz, bytes) >= 35 or _road_at_world(wx + tan.x * 1.45, wz + tan.y * 1.45, bytes) >= 35 or _road_at_world(wx - tan.x * 1.45, wz - tan.y * 1.45, bytes) >= 35:
				continue
			var faces_road := _road_at_world(cx + nrm.x * 3.15, cz + nrm.y * 3.15, bytes) >= 35 or _road_at_world(cx + nrm.x * 4.0, cz + nrm.y * 4.0, bytes) >= 35
			var clear := true
			for op in b_positions:
				if absf(op.x - cx) < 0.1 and absf(op.y - cz) < 0.1:
					continue
				if op.distance_to(Vector2(wx, wz)) < 3.45 or op.distance_to(Vector2(wx + tan.x * 1.45, wz + tan.y * 1.45)) < 2.35 or op.distance_to(Vector2(wx - tan.x * 1.45, wz - tan.y * 1.45)) < 2.35:
					clear = false
					break
			if not clear:
				continue
			var used_side := false
			if is_mil and placed_w < 3 and fort_xfs.size() < 48:
				fort_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, 0.0, wz)))
				placed_w += 1
				used_side = true
			elif placed_p < 1 and prop_xfs.size() < 80:
				var px := cx + nrm.x * 1.98 + nrm.y * 0.55
				var pz := cz + nrm.y * 1.98 - nrm.x * 0.55
				if _road_at_world(px, pz, bytes) < 35:
					prop_xfs.append(Transform3D(Basis(Vector3.UP, yaw + 0.25), Vector3(px, 0.0, pz)))
					placed_p += 1
					used_side = true
			# Authored rubble/rebar spoil piles on ruins (2 sides) & free flanks of military/heavy industry (1 side)
			if rubble_xfs.size() < 56 and ((is_ruin and placed_r < 2) or ((is_mil or is_heavy_ind) and not used_side and placed_r < 1)):
				var rx := cx + nrm.x * 2.18 + tan.x * 0.35
				var rz := cz + nrm.y * 2.18 + tan.y * 0.35
				if _road_at_world(rx, rz, bytes) < 35 and _road_at_world(rx + tan.x * 0.65, rz + tan.y * 0.65, bytes) < 35 and _road_at_world(rx - tan.x * 0.65, rz - tan.y * 0.65, bytes) < 35:
					var rhash := fmod(absf(sin(rx * 12.9898 + rz * 78.233) * 43758.5453), 1.0)
					var rsc := lerpf(1.05, 1.38, rhash)
					rubble_xfs.append(Transform3D(Basis(Vector3.UP, yaw + (rhash - 0.5) * 0.7).scaled(Vector3(rsc, lerpf(1.00, 1.32, rhash), rsc)), Vector3(rx, 0.0, rz)))
					placed_r += 1

	for pair in [
		[_yard_walls_mmi, wall_xfs],
		[_yard_gate_mmi, gate_xfs],
		[_yard_fence_mmi, fence_xfs],
		[_fort_barricade_mmi, fort_xfs],
		[_yard_props_mmi, prop_xfs],
		[_drift_skirt_mmi, drift_xfs],
		[_rubble_props_mmi, rubble_xfs],
	]:
		var mmi: MultiMeshInstance3D = pair[0]
		if mmi == null:
			continue
		var arr: Array[Transform3D] = pair[1]
		if mmi.multimesh.instance_count != arr.size():
			mmi.multimesh.instance_count = arr.size()
		for i in range(arr.size()):
			mmi.multimesh.set_instance_transform(i, arr[i])

	# Concrete viaduct embankment piers flanking every 4th rail track tile + end abutments on termini
	if _viaduct_pier_mmi != null:
		var rbuf: PackedFloat32Array = sim.get_archetype_multimesh_buffer(44)
		var rcnt := rbuf.size() / 16
		var pier_xfs: Array[Transform3D] = []
		var rail_tiles: Dictionary = {}
		for ri in range(rcnt):
			var ro := ri * 16
			var rx := rbuf[ro + 3]
			var rz := rbuf[ro + 11]
			rail_tiles[Vector2i(int(roundf(rx - 0.5)), int(roundf(rz - 0.5)))] = true
		var vmm := _viaduct_pier_mmi.multimesh
		if vmm.instance_count != pier_xfs.size():
			vmm.instance_count = pier_xfs.size()
		for pi in range(pier_xfs.size()):
			vmm.set_instance_transform(pi, pier_xfs[pi])
		if _viaduct_abutment_mmi != null:
			var abut_xfs: Array[Transform3D] = []
			for rk in rail_tiles.keys():
				var gpos: Vector2i = rk
				var wx := float(gpos.x) + 0.5
				var wz := float(gpos.y) + 0.5
				if not rail_tiles.has(gpos + Vector2i(-1, 0)):
					abut_xfs.append(Transform3D(Basis(Vector3.UP, 0.0), Vector3(wx - 0.65, 0.0, wz)))
				if not rail_tiles.has(gpos + Vector2i(1, 0)):
					abut_xfs.append(Transform3D(Basis(Vector3.UP, PI), Vector3(wx + 0.65, 0.0, wz)))
			var amm := _viaduct_abutment_mmi.multimesh
			if amm.instance_count != abut_xfs.size():
				amm.instance_count = abut_xfs.size()
			for ai in range(abut_xfs.size()):
				amm.set_instance_transform(ai, abut_xfs[ai])


func _rebuild_pipe_valve_wheels() -> void:
	if _pipe_wheel_mmi == null or sim == null:
		return
	var pbuf: PackedFloat32Array = sim.get_articulated_multimesh_buffer(4)
	var cnt := pbuf.size() / 16
	var sig := cnt
	for i in range(0, mini(cnt, 24)):
		sig = sig * 31 + int(roundf(pbuf[i * 16 + 12] * 4.0))
	if sig == _last_pipe_sig:
		return
	_last_pipe_sig = sig
	var wheel_xfs: Array[Transform3D] = []
	var wheel_cs: Array[Color] = []
	var stanch_xfs: Array[Transform3D] = []
	var riser_xfs: Array[Transform3D] = []
	var elbow_xfs: Array[Transform3D] = []

	# Spatial lookup of all span centers so open endpoints receive grounded vertical drop-risers!
	var span_keys: Dictionary = {}
	for i in range(cnt):
		var o := i * 16
		var kx := int(roundf(pbuf[o + 3] * 2.0))
		var kz := int(roundf(pbuf[o + 11] * 2.0))
		span_keys[Vector2i(kx, kz)] = true

	for i in range(cnt):
		var o := i * 16
		var wx: float = pbuf[o + 3]
		var wy: float = pbuf[o + 7] + 0.232
		var wz: float = pbuf[o + 11]
		var along_x := absf(pbuf[o]) > 0.5
		var yaw := 0.0 if along_x else PI * 0.5
		var step := Vector2i(2, 0) if along_x else Vector2i(0, 2)
		var ck := Vector2i(int(roundf(wx * 2.0)), int(roundf(wz * 2.0)))
		var has_prev := span_keys.has(ck - step)
		var has_next := span_keys.has(ck + step)
		var has_perp := span_keys.has(ck + Vector2i(1, 1)) or span_keys.has(ck + Vector2i(-1, 1)) or span_keys.has(ck + Vector2i(1, -1)) or span_keys.has(ck + Vector2i(-1, -1))
		var is_elbow := false
		if i > 0 and absf(absf(pbuf[(i - 1) * 16]) - absf(pbuf[o])) > 0.5:
			is_elbow = true

		# Seal open run endpoints cleanly with vertical flanged drop-riser manifolds!
		if _pipe_riser_mmi != null and not has_perp:
			if not has_prev and riser_xfs.size() < 96:
				var off_p := Vector3(-0.46, 0.0, 0.0) if along_x else Vector3(0.0, 0.0, -0.46)
				riser_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, 0.0, wz) + off_p))
			if not has_next and riser_xfs.size() < 96:
				var off_n := Vector3(0.46, 0.0, 0.0) if along_x else Vector3(0.0, 0.0, 0.46)
				riser_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, 0.0, wz) + off_n))

		if _pipe_elbow_mmi != null and (is_elbow or has_perp) and elbow_xfs.size() < 48:
			elbow_xfs.append(Transform3D(Basis.IDENTITY, Vector3(wx, 0.0, wz)))

		if (is_elbow or (i % 14) == 6) and wheel_xfs.size() < 20:
			var off := Vector3(0.0, 0.0, 0.30) if along_x else Vector3(0.30, 0.0, 0.0)
			wheel_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, wy, wz) + off))
			wheel_cs.append(Color(pbuf[o + 12], 0.0, 0.5, 1.0))

		# Grounded steel portal gantry stanchion ONLY on non-road tiles
		if _pipe_stanchion_mmi != null and stanch_xfs.size() < 120:
			var on_road := _road_at_world(wx, wz, _last_surface_bytes) >= 35
			if not on_road:
				var prev_r := _road_at_world(wx - (1.0 if along_x else 0.0), wz - (0.0 if along_x else 1.0), _last_surface_bytes) >= 35
				var next_r := _road_at_world(wx + (1.0 if along_x else 0.0), wz + (0.0 if along_x else 1.0), _last_surface_bytes) >= 35
				if is_elbow or prev_r or next_r or (i % 4) == 0:
					stanch_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, 0.0, wz)))

	# Connect standalone ground pipe manifold tiles (bld_pipe=22, bld_heated_pipe=31) vertically into y=2.28m overhead gantry!
	if _pipe_riser_mmi != null:
		for pk_node in [22, 31]:
			var nbuf: PackedFloat32Array = sim.get_archetype_multimesh_buffer(pk_node)
			var ncnt := nbuf.size() / 16
			for ni in range(ncnt):
				if riser_xfs.size() >= 128:
					break
				var no := ni * 16
				var nx: float = nbuf[no + 3]
				var nz: float = nbuf[no + 11]
				var nyaw := 0.0 if absf(nbuf[no]) > 0.5 else PI * 0.5
				riser_xfs.append(Transform3D(Basis(Vector3.UP, nyaw), Vector3(nx, 0.0, nz)))

	var mm := _pipe_wheel_mmi.multimesh
	if mm.instance_count != wheel_xfs.size():
		mm.instance_count = wheel_xfs.size()
	for i in range(wheel_xfs.size()):
		mm.set_instance_transform(i, wheel_xfs[i])
		mm.set_instance_custom_data(i, wheel_cs[i])
	if _pipe_stanchion_mmi != null:
		var smm := _pipe_stanchion_mmi.multimesh
		if smm.instance_count != stanch_xfs.size():
			smm.instance_count = stanch_xfs.size()
		for i in range(stanch_xfs.size()):
			smm.set_instance_transform(i, stanch_xfs[i])
	if _pipe_riser_mmi != null:
		var rmm := _pipe_riser_mmi.multimesh
		if rmm.instance_count != riser_xfs.size():
			rmm.instance_count = riser_xfs.size()
		for i in range(riser_xfs.size()):
			rmm.set_instance_transform(i, riser_xfs[i])
	if _pipe_elbow_mmi != null:
		var emm := _pipe_elbow_mmi.multimesh
		if emm.instance_count != elbow_xfs.size():
			emm.instance_count = elbow_xfs.size()
		for i in range(elbow_xfs.size()):
			emm.set_instance_transform(i, elbow_xfs[i])


func _update_lighting_and_atmosphere(delta: float) -> void:
	var target_day := 1.0 if sim.get_shift_phase() == 0 else 0.0
	_day_blend = lerpf(_day_blend, target_day, minf(1.0, delta * 2.5))
	var tier: int = sim.get_climate_tier()
	var blizzard_factor := clampf(float(tier - 1) / 3.0, 0.0, 1.0)
	if _sun_light != null:
		# Distinct Daylight Overcast (-15°C) -> Driving Blizzard (-30°C) -> Severe Blizzard / Night (-45°C)
		var base_energy := lerpf(0.32, 0.96, _day_blend)
		_sun_light.light_energy = lerpf(base_energy, base_energy * 0.58, blizzard_factor)
		var base_col := Color(0.34, 0.46, 0.64).lerp(Color(0.88, 0.93, 0.98), _day_blend)
		_sun_light.light_color = base_col.lerp(Color(0.54, 0.66, 0.78), blizzard_factor * 0.62)
	if _rim_light != null:
		_rim_light.light_energy = lerpf(0.22, 0.30, _day_blend) + blizzard_factor * 0.08
	if _boiler_light != null:
		_boiler_light.light_energy = lerpf(3.4, 1.75, _day_blend) + blizzard_factor * 0.90
	if _world_env != null and _world_env.environment != null:
		var env := _world_env.environment
		env.ambient_light_energy = lerpf(0.20, 0.42, _day_blend)
		if env.sky != null and env.sky.sky_material is ProceduralSkyMaterial and (absf(_day_blend - _last_sky_day) > 0.015 or absf(blizzard_factor - _last_sky_blizz) > 0.015):
			_last_sky_day = _day_blend
			_last_sky_blizz = blizzard_factor
			var sm := env.sky.sky_material as ProceduralSkyMaterial
			var top_base := Color(0.06, 0.10, 0.17).lerp(Color(0.26, 0.36, 0.46), _day_blend)
			var hor_base := Color(0.16, 0.24, 0.34).lerp(Color(0.62, 0.72, 0.80), _day_blend)
			var gbot_base := Color(0.05, 0.08, 0.13).lerp(Color(0.22, 0.29, 0.36), _day_blend)
			var ghor_base := Color(0.14, 0.20, 0.28).lerp(Color(0.50, 0.60, 0.68), _day_blend)
			var storm_haze := Color(0.30, 0.38, 0.46)
			sm.sky_top_color = top_base.lerp(storm_haze * 0.68, blizzard_factor * 0.70)
			sm.sky_horizon_color = hor_base.lerp(storm_haze * 1.12, blizzard_factor * 0.75)
			sm.ground_bottom_color = gbot_base.lerp(storm_haze * 0.55, blizzard_factor * 0.60)
			sm.ground_horizon_color = ghor_base.lerp(storm_haze * 0.92, blizzard_factor * 0.70)
		var fog_base := Color(0.16, 0.24, 0.36).lerp(Color(0.56, 0.66, 0.74), _day_blend)
		env.fog_light_color = fog_base.lerp(Color(0.34, 0.43, 0.52), blizzard_factor * 0.70)
		env.fog_depth_begin = lerpf(24.0, 15.0, blizzard_factor)
		env.fog_depth_end = lerpf(118.0, 76.0, blizzard_factor)
		env.ssil_intensity = lerpf(1.30, 0.88, _day_blend) + blizzard_factor * 0.26
	if _headlight_mat != null:
		_headlight_mat.set_shader_parameter("day_blend", _day_blend)
	if _spindrift_mat != null:
		_spindrift_mat.set_shader_parameter("day_blend", _day_blend)
		_spindrift_mat.set_shader_parameter("blizzard_factor", blizzard_factor)
	if _vignette_mat != null:
		var amb_t: float = sim.get_ambient_temp()
		var frost := clampf((-amb_t - 24.0) / 30.0, 0.0, 0.90)
		_vignette_mat.set_shader_parameter("frost_intensity", frost)
		_vignette_mat.set_shader_parameter("time_sec", _hud_alert_pulse_t)
	if _snow_particles != null:
		_snow_particles.speed_scale = lerpf(0.75, 2.45, blizzard_factor)
		_snow_particles.direction = Vector3(lerpf(0.2, 2.4, blizzard_factor), -1.0, lerpf(0.1, 0.6, blizzard_factor)).normalized()
		_snow_particles.gravity = Vector3(lerpf(0.5, 16.0, blizzard_factor), -3.0, lerpf(0.2, 4.0, blizzard_factor))
		_snow_particles.initial_velocity_min = lerpf(4.0, 14.0, blizzard_factor)
		_snow_particles.initial_velocity_max = lerpf(7.0, 22.0, blizzard_factor)

	var snow_int := lerpf(0.68, 1.0, blizzard_factor)
	if absf(_day_blend - _last_mat_day) > 0.005 or absf(blizzard_factor - _last_mat_blizz) > 0.005:
		_last_mat_day = _day_blend
		_last_mat_blizz = blizzard_factor
		if _brutalist_mat != null:
			_brutalist_mat.set_shader_parameter("day_blend", _day_blend)
			_brutalist_mat.set_shader_parameter("snow_intensity", snow_int)
		for m in _baked_brutalist_mats:
			m.set_shader_parameter("day_blend", _day_blend)
			m.set_shader_parameter("snow_intensity", snow_int)
	if _citizen_mat != null:
		var spd: int = sim.get_speed()
		if spd > 0:
			_citizen_sim_time += delta * float(spd)
		_citizen_mat.set_shader_parameter("sim_time", _citizen_sim_time)
		_citizen_mat.set_shader_parameter("blizzard_wind", blizzard_factor)
	for m in _baked_citizen_mats:
		m.set_shader_parameter("sim_time", _citizen_sim_time)
		m.set_shader_parameter("blizzard_wind", blizzard_factor)

	# Follow-camera & live selection ring tracking for moving citizens/vehicles.
	if _camera_rig != null:
		_camera_rig.input_blocked = _hud_title_open or _hud_system_open or (_hud_outcome_panel != null and _hud_outcome_panel.visible)
	if _selected_entity_raw != 0:
		var pos: PackedFloat32Array = sim.get_entity_world_pos(_selected_entity_raw)
		if pos.size() == 2:
			var kind_sel: int = sim.get_entity_kind(_selected_entity_raw)
			var is_cit := kind_sel >= 10 and kind_sel <= 14
			_selection_ring.scale = Vector3(0.55, 1.0, 0.55) if is_cit else Vector3(1.0, 1.0, 1.0)
			_selection_ring.visible = true
			_selection_ring.position = Vector3(pos[0], 0.14, pos[1])
			if _follow_entity_raw == _selected_entity_raw:
				_camera_rig.position = _camera_rig.position.lerp(Vector3(pos[0], 0.0, pos[1]), minf(1.0, delta * 6.0))
		else:
			_clear_selection()


func _refresh_visuals() -> void:
	if _use_glb_rig and _archetype_rig != null:
		for kind in _archetype_mmis.keys():
			var mmi: MultiMeshInstance3D = _archetype_mmis[kind]
			_apply_mm(mmi.multimesh, sim.get_archetype_multimesh_buffer(kind))
		for pk in _articulated_mmis.keys():
			var pmmi: MultiMeshInstance3D = _articulated_mmis[pk]
			_apply_mm(pmmi.multimesh, sim.get_articulated_multimesh_buffer(pk))
		_rebuild_pipe_valve_wheels()
		return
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


func _refresh_sliding_window() -> void:
	if sim == null or _camera_rig == null:
		return
	var cx_tile := int(floor(_camera_rig.position.x))
	var cz_tile := int(floor(_camera_rig.position.z))
	# Stream infinite procedural frontier chunks whenever camera enters a new 64x64 chunk.
	var chunk_key := Vector2i(cx_tile >> 6, cz_tile >> 6)
	if chunk_key != _last_stream_chunk:
		_last_stream_chunk = chunk_key
		sim.stream_frontier_around(cx_tile, cz_tile)
		_overlay_dirty = true

	# Snap 128x128 surface/overlay window to 16-tile steps centered on camera.
	var want_ox := int(floor((_camera_rig.position.x - 64.0) / 16.0)) * 16
	var want_oy := int(floor((_camera_rig.position.z - 64.0) / 16.0)) * 16
	if want_ox != _win_origin_x or want_oy != _win_origin_y:
		_win_origin_x = want_ox
		_win_origin_y = want_oy
		var center_x := float(_win_origin_x) + 64.0
		var center_z := float(_win_origin_y) + 64.0
		_ground_mesh.position = Vector3(center_x, 0.0, center_z)
		_overlay_mesh.position = Vector3(center_x, 0.08, center_z)
		var gmat := _ground_mesh.material_override as ShaderMaterial
		if gmat != null:
			gmat.set_shader_parameter("surface_origin", Vector2(float(_win_origin_x), float(_win_origin_y)))
		_overlay_dirty = true
		_update_surface_texture()


func _update_surface_texture() -> void:
	var bytes: PackedByteArray = sim.get_surface_rgba8(_win_origin_x, _win_origin_y, OVERLAY_SIZE, OVERLAY_SIZE)
	if bytes.size() != OVERLAY_SIZE * OVERLAY_SIZE * 4:
		return
	var mat := _ground_mesh.material_override as ShaderMaterial
	if mat == null:
		return
	mat.set_shader_parameter("surface_origin", Vector2(float(_win_origin_x), float(_win_origin_y)))
	if _surface_image == null:
		_surface_image = Image.create_from_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		_surface_texture = ImageTexture.create_from_image(_surface_image)
		mat.set_shader_parameter("surface_tex", _surface_texture)
		mat.set_shader_parameter("has_surface_tex", 1.0)
	else:
		_surface_image.set_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		_surface_texture.update(_surface_image)
	_last_surface_bytes = bytes
	_rebuild_streetlamps(bytes)
	_rebuild_urban_dressing(bytes)


func _update_overlay_texture() -> void:
	if _overlay_mode == 0:
		_overlay_mesh.visible = false
		return
	var bytes: PackedByteArray = sim.get_overlay_rgba8(_overlay_mode, _win_origin_x, _win_origin_y, OVERLAY_SIZE, OVERLAY_SIZE)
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


func _snap_build_tile(raw_tile: Vector2i, kind: int) -> Vector2i:
	if Input.is_key_pressed(KEY_SHIFT) or kind >= 100:
		return raw_tile
	if kind in [22, 23, 31, 44]:
		# Linear infrastructure snaps to 4-tile half-grid (aligned to 8x8 lot centers & street centerlines)
		return Vector2i(int(roundf(float(raw_tile.x) / 4.0)) * 4, int(roundf(float(raw_tile.y) / 4.0)) * 4)
	# Full buildings snap symmetrically to 8x8 modular square city lots
	return Vector2i(int(roundf(float(raw_tile.x) / float(SQUARE_PLOT_SIZE))) * SQUARE_PLOT_SIZE, int(roundf(float(raw_tile.y) / float(SQUARE_PLOT_SIZE))) * SQUARE_PLOT_SIZE)


func _update_ghost_preview() -> void:
	_ghost_preview.visible = _build_mode
	if _ghost_square_frame != null:
		_ghost_square_frame.visible = false
	if not _build_mode:
		return
	var mouse_pos := get_viewport().get_mouse_position()
	var item: Dictionary = _build_items_flat[_build_index]
	var kind: int = item["kind"]
	var tile: Vector2i = _snap_build_tile(_camera_rig.screen_to_ground_tile(mouse_pos), kind)
	if kind != _last_ghost_kind:
		_last_ghost_kind = kind
		if kind < 100 and _archetype_meshes.has(kind):
			_ghost_preview.mesh = _archetype_meshes[kind]
		else:
			_ghost_preview.mesh = _ghost_default_mesh
	_ghost_preview.position = Vector3(float(tile.x) + 0.5, 0.0 if (kind < 100 and _archetype_meshes.has(kind)) else 1.5, float(tile.y) + 0.5)
	_ghost_preview.rotation = Vector3(0.0, -float(_rotation_step_45) * (PI / 4.0), 0.0)
	var is_full_bld: bool = kind < 100 and not (kind in [22, 23, 31, 44])
	var valid := false
	if kind >= 100:
		var eco: PackedFloat32Array = sim.get_economy_snapshot()
		valid = eco.size() >= 1 and eco[0] >= float(item["cost"])
	else:
		var on_road := is_full_bld and _road_at_world(float(tile.x) + 0.5, float(tile.y) + 0.5, _last_surface_bytes) >= 35
		valid = (not on_road) and sim.can_place_building(tile.x, tile.y, kind)
	var c := CYAN if valid else RED
	if _ghost_mat != null:
		_ghost_mat.albedo_color = Color(c.r, c.g, c.b, 0.48)
	if _ghost_square_frame != null and is_full_bld:
		_ghost_square_frame.visible = true
		_ghost_square_frame.position = Vector3(float(tile.x) + 0.5, 0.05, float(tile.y) + 0.5)
		if _ghost_frame_mat != null:
			_ghost_frame_mat.albedo_color = Color(c.r, c.g, c.b, 0.88)


func _unhandled_input(event: InputEvent) -> void:
	if sim == null:
		return
	if event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo:
			return
		var focus := get_viewport().gui_get_focus_owner()
		if focus is LineEdit or focus is TextEdit:
			return
		if _hud_title_open:
			return
		if _hud_system_open and k.keycode != KEY_ESCAPE and k.keycode != KEY_F10:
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
			KEY_F4: _toggle_overlay(4)
			KEY_F5: _toggle_overlay(5)
			KEY_F9:
				if OS.is_debug_build():
					sim.spawn_nomad_raid()
					_overlay_dirty = true
			KEY_TAB:
				_hud_milestones_open = not _hud_milestones_open
			KEY_Y:
				_hud_diplo_open = not _hud_diplo_open
			KEY_F10:
				_toggle_system_menu()
			KEY_S:
				if k.ctrl_pressed or k.meta_pressed:
					save_slot(1)
			KEY_L:
				if k.ctrl_pressed or k.meta_pressed:
					load_slot(1)
			KEY_G:
				_local_alarm_on = not _local_alarm_on
				sim.toggle_district_alarm(0, _local_alarm_on)
				_overlay_dirty = true
			KEY_M:
				sim.toggle_militia_mobilization()
				_overlay_dirty = true
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9:
				var g_idx := int(k.keycode - KEY_1) + 1
				if k.ctrl_pressed or k.meta_pressed:
					sim.save_control_group(g_idx)
				else:
					var cnt: int = sim.recall_control_group(g_idx)
					if cnt > 0:
						_clear_selection()
			KEY_B:
				if not _build_mode:
					_build_mode = true
				else:
					_build_index = (_build_index + 1) % _build_items_flat.size()
			KEY_R:
				if _build_mode:
					_rotation_step_45 = (_rotation_step_45 + 2) % 8 # Strict 90-degree orthogonal symmetry!
			KEY_ESCAPE:
				if _hud_system_open:
					_toggle_system_menu()
				elif _hud_milestones_open:
					_hud_milestones_open = false
				elif _hud_diplo_open:
					_hud_diplo_open = false
				elif _build_mode:
					_build_mode = false
				elif _selected_entity_raw != 0:
					_clear_selection()
				else:
					_toggle_system_menu()
			KEY_V:
				if OS.is_debug_build():
					_additive_diesel = not _additive_diesel
					sim.toggle_additive_diesel(_additive_diesel)
					_overlay_dirty = true
			KEY_K:
				if OS.is_debug_build():
					var temps := [-15.0, -30.0, -45.0, -62.0]
					_climate_cycle_idx = (_climate_cycle_idx + 1) % temps.size()
					sim.set_ambient_temp(temps[_climate_cycle_idx])
					_overlay_dirty = true
			KEY_P:
				sim.trigger_engineer_purge(_selected_entity_raw)
				_overlay_dirty = true
	elif event is InputEventMouseMotion:
		if _hud_title_open or _hud_system_open:
			return
		var mm := event as InputEventMouseMotion
		if _box_selecting and not _build_mode:
			_update_box_select_ui(mm.position)
			return
		if _is_drag_painting and _build_mode:
			var kind: int = _build_items_flat[_build_index]["kind"]
			var tile: Vector2i = _snap_build_tile(_camera_rig.screen_to_ground_tile(mm.position), kind)
			if tile != _last_drag_tile:
				_last_drag_tile = tile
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
		if _hud_title_open or _hud_system_open:
			return
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT and not mb.pressed:
			_is_drag_painting = false
			if _box_selecting:
				_finish_box_select(mb.position)
			return
		if not mb.pressed:
			return
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_is_drag_painting = false
			if _build_mode:
				_build_mode = false
			elif sim.get_selected_combat_count() > 0:
				var order_pos: Vector3 = _camera_rig.screen_to_ground_pos(mb.position)
				sim.issue_rts_order(order_pos.x, order_pos.z)
			else:
				_clear_selection()
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			if _build_mode:
				var kind: int = _build_items_flat[_build_index]["kind"]
				var tile: Vector2i = _snap_build_tile(_camera_rig.screen_to_ground_tile(mb.position), kind)
				if kind >= 100:
					sim.place_road(tile.x, tile.y, kind - 100)
					_update_surface_texture()
					_is_drag_painting = true
					_last_drag_tile = tile
				else:
					var is_full_bld: bool = not (kind in [22, 23, 31, 44])
					var on_road := is_full_bld and _road_at_world(float(tile.x) + 0.5, float(tile.y) + 0.5, _last_surface_bytes) >= 35
					if on_road or not sim.can_place_building(tile.x, tile.y, kind):
						_show_toast("Blocked: overlaps road, vehicle, or building footprint.")
					else:
						sim.place_building(tile.x, tile.y, kind, _rotation_step_45)
					if kind == 22 or kind == 31:
						_is_drag_painting = true
						_last_drag_tile = tile
				_overlay_dirty = true
				_refresh_visuals()
			else:
				_box_selecting = true
				_box_civil_mode = mb.alt_pressed
				_box_start = mb.position
				_update_box_select_ui(mb.position)


func _clear_selection() -> void:
	_selected_entity_raw = 0
	_follow_entity_raw = 0
	_selection_ring.visible = false


func _update_box_select_ui(cur: Vector2) -> void:
	if _box_rect_ui == null:
		return
	var dist := cur.distance_to(_box_start)
	if dist < 10.0:
		_box_rect_ui.visible = false
		return
	var tl := Vector2(minf(_box_start.x, cur.x), minf(_box_start.y, cur.y))
	var sz := Vector2(absf(cur.x - _box_start.x), absf(cur.y - _box_start.y))
	_box_rect_ui.position = tl
	_box_rect_ui.size = sz
	var c := AMBER if _box_civil_mode else CYAN
	if _box_style != null:
		_box_style.border_color = c
		_box_style.bg_color = Color(c.r, c.g, c.b, 0.12)
	_box_rect_ui.visible = true


func _finish_box_select(end_pos: Vector2) -> void:
	_box_selecting = false
	if _box_rect_ui != null:
		_box_rect_ui.visible = false
	if end_pos.distance_to(_box_start) >= 10.0:
		var p0: Vector3 = _camera_rig.screen_to_ground_pos(_box_start)
		var p1: Vector3 = _camera_rig.screen_to_ground_pos(end_pos)
		var count: int = sim.box_select_units(p0.x, p0.z, p1.x, p1.z, _box_civil_mode)
		if count > 0:
			_clear_selection()
		return
	var hit: Vector3 = _camera_rig.screen_to_ground_pos(end_pos)
	var ent: int = sim.get_selectable_entity_at_world(hit.x, hit.z)
	if ent != 0:
		_selected_entity_raw = ent
		_follow_entity_raw = 0
		var epos: PackedFloat32Array = sim.get_entity_world_pos(ent)
		if epos.size() == 2:
			var ekind: int = sim.get_entity_kind(ent)
			var eis_cit := ekind >= 10 and ekind <= 14
			_selection_ring.scale = Vector3(0.55, 1.0, 0.55) if eis_cit else Vector3(1.0, 1.0, 1.0)
			_selection_ring.position = Vector3(epos[0], 0.14, epos[1])
		_selection_ring.visible = true
	else:
		_clear_selection()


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
	return ""


func _make_metal_stylebox(tex_path: String, margin: int = 10, pad_x: int = 10, pad_y: int = 6) -> StyleBox:
	var tex := load(tex_path) as Texture2D
	if tex != null:
		var st := StyleBoxTexture.new()
		st.texture = tex
		st.texture_margin_left = margin
		st.texture_margin_right = margin
		st.texture_margin_top = margin
		st.texture_margin_bottom = margin
		st.content_margin_left = pad_x
		st.content_margin_right = pad_x
		st.content_margin_top = pad_y
		st.content_margin_bottom = pad_y
		return st
	var fb := StyleBoxFlat.new()
	fb.bg_color = Color(0.10, 0.12, 0.14, 0.94)
	fb.border_color = Color(0.36, 0.40, 0.46, 1.0)
	fb.set_border_width_all(1)
	fb.content_margin_left = pad_x
	fb.content_margin_right = pad_x
	fb.content_margin_top = pad_y
	fb.content_margin_bottom = pad_y
	return fb


func _apply_metal_btn(btn: Button) -> void:
	btn.add_theme_stylebox_override("normal", _make_metal_stylebox("res://assets/ui/btn_metal_normal.png", 10, 10, 5))
	btn.add_theme_stylebox_override("hover", _make_metal_stylebox("res://assets/ui/btn_metal_hover.png", 10, 10, 5))
	btn.add_theme_stylebox_override("pressed", _make_metal_stylebox("res://assets/ui/btn_metal_active.png", 10, 10, 5))
	btn.add_theme_color_override("font_color", SNOW_TEXT)
	btn.focus_mode = Control.FOCUS_NONE


func _apply_accent_btn(btn: Button, accent: Color, bg_mult: float = 0.24, pad_x: int = 10, pad_y: int = 5) -> void:
	var n := StyleBoxFlat.new()
	n.bg_color = accent * Color(bg_mult, bg_mult, bg_mult, 0.96)
	n.bg_color.a = 0.96
	n.border_color = accent * Color(0.85, 0.85, 0.85, 1.0)
	n.set_border_width_all(1)
	n.border_width_top = 2
	n.set_corner_radius_all(2)
	n.content_margin_left = pad_x
	n.content_margin_right = pad_x
	n.content_margin_top = pad_y
	n.content_margin_bottom = pad_y
	var h := n.duplicate() as StyleBoxFlat
	h.bg_color = accent * Color(bg_mult + 0.14, bg_mult + 0.14, bg_mult + 0.14, 0.98)
	h.bg_color.a = 0.98
	h.border_color = accent.lightened(0.32)
	var p := n.duplicate() as StyleBoxFlat
	p.bg_color = accent * Color(bg_mult + 0.22, bg_mult + 0.22, bg_mult + 0.22, 1.0)
	p.bg_color.a = 1.0
	btn.add_theme_stylebox_override("normal", n)
	btn.add_theme_stylebox_override("hover", h)
	btn.add_theme_stylebox_override("pressed", p)
	btn.add_theme_color_override("font_color", accent.lightened(0.45))
	btn.focus_mode = Control.FOCUS_NONE


func _build_hud_theme(font_semi: Font, font_bold: Font) -> Theme:
	var t := Theme.new()
	if font_semi != null:
		t.default_font = font_semi
	# Recessed LineEdit styling
	var le_n := StyleBoxFlat.new()
	le_n.bg_color = Color(0.04, 0.05, 0.068, 0.98)
	le_n.border_color = Color(0.34, 0.40, 0.48, 1.0)
	le_n.set_border_width_all(1)
	le_n.border_width_top = 2
	le_n.set_corner_radius_all(2)
	le_n.content_margin_left = 8
	le_n.content_margin_right = 8
	le_n.content_margin_top = 5
	le_n.content_margin_bottom = 5
	var le_f := le_n.duplicate() as StyleBoxFlat
	le_f.border_color = AMBER
	t.set_stylebox("normal", "LineEdit", le_n)
	t.set_stylebox("focus", "LineEdit", le_f)
	t.set_color("font_color", "LineEdit", SNOW_TEXT)
	t.set_color("caret_color", "LineEdit", AMBER)
	# Brushed steel & amber HSlider styling
	var sl_bg := StyleBoxFlat.new()
	sl_bg.bg_color = Color(0.05, 0.06, 0.08, 0.98)
	sl_bg.border_color = Color(0.30, 0.35, 0.42, 0.9)
	sl_bg.set_border_width_all(1)
	sl_bg.set_corner_radius_all(2)
	sl_bg.content_margin_top = 3
	sl_bg.content_margin_bottom = 3
	var sl_fill := StyleBoxFlat.new()
	sl_fill.bg_color = AMBER
	sl_fill.set_corner_radius_all(2)
	var sl_hi := StyleBoxFlat.new()
	sl_hi.bg_color = AMBER.lightened(0.25)
	sl_hi.set_corner_radius_all(2)
	t.set_stylebox("slider", "HSlider", sl_bg)
	t.set_stylebox("grabber_area", "HSlider", sl_fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", sl_hi)
	# OptionButton & PopupMenu styling
	var ob_n := _make_metal_stylebox("res://assets/ui/btn_metal_normal.png", 8, 10, 4)
	var ob_h := _make_metal_stylebox("res://assets/ui/btn_metal_hover.png", 8, 10, 4)
	var ob_p := _make_metal_stylebox("res://assets/ui/btn_metal_active.png", 8, 10, 4)
	t.set_stylebox("normal", "OptionButton", ob_n)
	t.set_stylebox("hover", "OptionButton", ob_h)
	t.set_stylebox("pressed", "OptionButton", ob_p)
	t.set_color("font_color", "OptionButton", SNOW_TEXT)
	var pm_bg := StyleBoxFlat.new()
	pm_bg.bg_color = Color(0.06, 0.075, 0.095, 0.98)
	pm_bg.border_color = Color(0.55, 0.48, 0.30, 1.0)
	pm_bg.set_border_width_all(1)
	pm_bg.content_margin_left = 6
	pm_bg.content_margin_right = 6
	pm_bg.content_margin_top = 6
	pm_bg.content_margin_bottom = 6
	t.set_stylebox("panel", "PopupMenu", pm_bg)
	t.set_color("font_color", "PopupMenu", SNOW_TEXT)
	# Riveted brass Tooltip styling
	var tt_bg := StyleBoxFlat.new()
	tt_bg.bg_color = Color(0.05, 0.065, 0.085, 0.97)
	tt_bg.border_color = Color(0.76, 0.59, 0.29, 0.95)
	tt_bg.set_border_width_all(1)
	tt_bg.border_width_top = 2
	tt_bg.set_corner_radius_all(2)
	tt_bg.content_margin_left = 9
	tt_bg.content_margin_right = 9
	tt_bg.content_margin_top = 6
	tt_bg.content_margin_bottom = 6
	t.set_stylebox("panel", "TooltipPanel", tt_bg)
	t.set_color("font_color", "TooltipLabel", SNOW_TEXT)
	if font_bold != null:
		t.set_font("font", "Button", font_bold)
	return t


func _make_modal_header(title_txt: String, title_col: Color, on_close: Callable, font_bold: Font) -> VBoxContainer:
	var wrap := VBoxContainer.new()
	wrap.add_theme_constant_override("separation", 4)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	wrap.add_child(row)
	var lbl := Label.new()
	lbl.text = title_txt
	lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if font_bold != null:
		lbl.add_theme_font_override("font", font_bold)
	lbl.add_theme_font_size_override("font_size", 15)
	lbl.add_theme_color_override("font_color", title_col)
	row.add_child(lbl)
	var xbtn := Button.new()
	xbtn.text = "×"
	xbtn.custom_minimum_size = Vector2(26, 24)
	_apply_metal_btn(xbtn)
	xbtn.pressed.connect(on_close)
	row.add_child(xbtn)
	var rule := ColorRect.new()
	rule.color = Color(0.76, 0.59, 0.29, 0.65)
	rule.custom_minimum_size = Vector2(0, 1)
	wrap.add_child(rule)
	return wrap


func _build_hud() -> void:
	# Dynamic cold dark-slate / blizzard crystalline frost vignette layer BEHIND gameplay HUD
	var vig_layer := CanvasLayer.new()
	vig_layer.name = "VignetteLayer"
	vig_layer.layer = 0
	add_child(vig_layer)
	if ResourceLoader.exists("res://shaders/cold_vignette.gdshader"):
		var vig_sh := load("res://shaders/cold_vignette.gdshader") as Shader
		_vignette_mat = ShaderMaterial.new()
		_vignette_mat.shader = vig_sh
		var vig_rect := ColorRect.new()
		vig_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
		vig_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		vig_rect.material = _vignette_mat
		vig_layer.add_child(vig_rect)

	var layer := CanvasLayer.new()
	layer.name = "HudLayer"
	layer.layer = 1
	add_child(layer)

	var font_semi: Font = load("res://assets/fonts/BarlowCondensed-SemiBold.ttf") as Font if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-SemiBold.ttf") else null
	var font_bold: Font = load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf") else null
	var hud_theme := _build_hud_theme(font_semi, font_bold)

	_hud_gameplay_root = Control.new()
	_hud_gameplay_root.name = "GameplayHudRoot"
	_hud_gameplay_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hud_gameplay_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_gameplay_root.theme = hud_theme
	layer.add_child(_hud_gameplay_root)

	_box_style = StyleBoxFlat.new()
	_box_style.bg_color = Color(CYAN.r, CYAN.g, CYAN.b, 0.12)
	_box_style.border_color = CYAN
	_box_style.set_border_width_all(2)
	_box_rect_ui = Panel.new()
	_box_rect_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_box_rect_ui.add_theme_stylebox_override("panel", _box_style)
	_box_rect_ui.visible = false
	_hud_gameplay_root.add_child(_box_rect_ui)

	_hud_top_style = StyleBoxFlat.new()
	_hud_top_style.bg_color = Color(0.09, 0.11, 0.135, 0.94)
	_hud_top_style.border_color = Color(0.38, 0.43, 0.49, 1.0)
	_hud_top_style.set_border_width_all(1)
	var metal_panel_sb := _make_metal_stylebox("res://assets/ui/panel_metal_9slice.png", 26, 22, 16)
	var metal_amber_sb := _make_metal_stylebox("res://assets/ui/panel_metal_amber.png", 26, 22, 16)

	# ── TOP-LEFT: Unified L-Shaped Battleship Steel Resource, Workforce & Morale Console ──
	var res_console_script := load("res://scripts/ui/hud_resource_console.gd") as Script
	if res_console_script != null:
		_hud_res_console = res_console_script.new()
		_hud_res_console.position = Vector2(8, 4)
		_hud_gameplay_root.add_child(_hud_res_console)

	# Legacy hidden labels retained for diagnostics/script compatibility
	_hud_res_labels.clear()
	for lk in ["dsl", "add", "stl", "chm", "fd", "am", "w", "e", "d", "s", "mor"]:
		var hl := Label.new()
		hl.visible = false
		_hud_gameplay_root.add_child(hl)
		_hud_res_labels[lk] = hl
	_hud_zone_label = Label.new()
	_hud_zone_label.visible = false
	_hud_gameplay_root.add_child(_hud_zone_label)
	_hud_resources = Label.new()
	_hud_resources.visible = false
	_hud_gameplay_root.add_child(_hud_resources)
	_hud_clock = Label.new()
	_hud_clock.visible = false
	_hud_gameplay_root.add_child(_hud_clock)
	_hud_pause_badge = Label.new()
	_hud_pause_badge.text = tr("UI_PAUSED")
	_hud_pause_badge.modulate.a = 0.0
	_hud_pause_badge.visible = false
	_hud_gameplay_root.add_child(_hud_pause_badge)
	_hud_forecast = Label.new()
	_hud_forecast.visible = false
	_hud_gameplay_root.add_child(_hud_forecast)
	_hud_forecast_icons.clear()
	_hud_forecast_labels.clear()

	# Sleek Citizen Voices warning ticker ribbon cleanly docked beneath stepped workforce bar
	_hud_voices_btn = Button.new()
	_hud_voices_btn.offset_left = 10
	_hud_voices_btn.offset_top = 106
	_hud_voices_btn.offset_right = 330
	_hud_voices_btn.offset_bottom = 132
	_hud_voices_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_hud_voices_btn.clip_text = true
	_hud_voices_btn.add_theme_font_size_override("font_size", 12)
	var v_sb := StyleBoxFlat.new()
	v_sb.bg_color = Color(0.06, 0.075, 0.095, 0.94)
	v_sb.border_color = Color(0.82, 0.50, 0.20, 0.92)
	v_sb.set_border_width_all(1)
	v_sb.border_width_left = 3
	v_sb.set_corner_radius_all(2)
	v_sb.content_margin_left = 20
	v_sb.content_margin_right = 10
	v_sb.content_margin_top = 3
	v_sb.content_margin_bottom = 3
	_hud_voices_btn.add_theme_stylebox_override("normal", v_sb)
	_hud_voices_btn.add_theme_stylebox_override("hover", v_sb)
	_hud_voices_btn.add_theme_stylebox_override("pressed", v_sb)
	_hud_voices_btn.add_theme_color_override("font_color", Color(0.98, 0.88, 0.68))
	_hud_voices_btn.visible = false
	_hud_voices_led = ColorRect.new()
	_hud_voices_led.color = AMBER
	_hud_voices_led.position = Vector2(8, 10)
	_hud_voices_led.size = Vector2(6, 6)
	_hud_voices_led.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_voices_btn.add_child(_hud_voices_led)
	_hud_voices_btn.pressed.connect(func():
		var cid: int = sim.find_citizen_with_top_thought(0)
		if cid != 0:
			_selected_entity_raw = cid
			_follow_entity_raw = cid
			var pos: PackedFloat32Array = sim.get_entity_world_pos(cid)
			if pos.size() == 2:
				_camera_rig.position = Vector3(pos[0], 0.0, pos[1])
				_selection_ring.scale = Vector3(0.55, 1.0, 0.55)
				_selection_ring.position = Vector3(pos[0], 0.14, pos[1])
				_selection_ring.visible = true
	)
	_hud_gameplay_root.add_child(_hud_voices_btn)

	# ── TOP-CENTER: Unified Climate Instrument Pod + Brass Medallion + Speed Bay + 48h Weather Tray ──
	var gauge_script := load("res://scripts/ui/climate_gauge_cluster.gd") as Script
	if gauge_script != null:
		_hud_gauge_cluster = gauge_script.new()
		_hud_gauge_cluster.anchor_left = 0.5
		_hud_gauge_cluster.anchor_right = 0.5
		_hud_gauge_cluster.offset_left = -240
		_hud_gauge_cluster.offset_right = 240
		_hud_gauge_cluster.offset_top = 4
		_hud_gauge_cluster.offset_bottom = 132
		_hud_gauge_cluster.play_pressed.connect(func(): _set_speed(_last_active_speed))
		_hud_gauge_cluster.pause_toggled.connect(_toggle_pause)
		_hud_gauge_cluster.speed_selected.connect(func(spd: int): _set_speed(spd))
		_hud_gameplay_root.add_child(_hud_gauge_cluster)
		_hud_speed_btns = _hud_gauge_cluster.get_speed_buttons()

	# ── TOP-RIGHT: Riveted Battleship Steel Utility Command Bar ──
	var tr_panel := PanelContainer.new()
	tr_panel.add_theme_stylebox_override("panel", _make_metal_stylebox("res://assets/ui/panel_metal_9slice.png", 16, 10, 6))
	tr_panel.anchor_left = 1.0
	tr_panel.anchor_right = 1.0
	tr_panel.offset_left = -366
	tr_panel.offset_right = -8
	tr_panel.offset_top = 6
	tr_panel.offset_bottom = 44
	_hud_gameplay_root.add_child(tr_panel)

	var tr_row := HBoxContainer.new()
	tr_row.add_theme_constant_override("separation", 4)
	tr_row.alignment = BoxContainer.ALIGNMENT_CENTER
	tr_panel.add_child(tr_row)

	_hud_policy_btn = Button.new()
	_hud_policy_btn.add_theme_font_size_override("font_size", 12)
	_hud_policy_btn.custom_minimum_size = Vector2(104, 26)
	_hud_policy_btn.text = tr("UI_POLICY_MANUAL")
	_apply_metal_btn(_hud_policy_btn)
	_hud_policy_led = ColorRect.new()
	_hud_policy_led.color = CYAN
	_hud_policy_led.position = Vector2(7, 10)
	_hud_policy_led.size = Vector2(5, 5)
	_hud_policy_led.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_policy_btn.add_child(_hud_policy_led)
	_hud_policy_btn.pressed.connect(func():
		sim.toggle_district_blizzard_policy(0)
		_overlay_dirty = true
	)
	tr_row.add_child(_hud_policy_btn)

	_hud_diplo_btn = Button.new()
	_hud_diplo_btn.add_theme_font_size_override("font_size", 12)
	_hud_diplo_btn.custom_minimum_size = Vector2(78, 26)
	_hud_diplo_btn.text = tr("UI_DIPLO_BTN")
	_apply_metal_btn(_hud_diplo_btn)
	_hud_diplo_btn.pressed.connect(func(): _hud_diplo_open = not _hud_diplo_open)
	tr_row.add_child(_hud_diplo_btn)

	_hud_milestones_btn = Button.new()
	_hud_milestones_btn.add_theme_font_size_override("font_size", 12)
	_hud_milestones_btn.custom_minimum_size = Vector2(78, 26)
	_hud_milestones_btn.text = tr("UI_MILESTONES_BTN")
	_apply_metal_btn(_hud_milestones_btn)
	_hud_milestones_btn.pressed.connect(func(): _hud_milestones_open = not _hud_milestones_open)
	tr_row.add_child(_hud_milestones_btn)

	_hud_menu_btn = Button.new()
	_hud_menu_btn.add_theme_font_size_override("font_size", 12)
	_hud_menu_btn.custom_minimum_size = Vector2(58, 26)
	_hud_menu_btn.text = tr("UI_MENU_BTN")
	_apply_metal_btn(_hud_menu_btn)
	_hud_menu_btn.pressed.connect(_toggle_system_menu)
	tr_row.add_child(_hud_menu_btn)

	# ── CITIZEN INSPECTOR CARD (Structured header + 4 color-coded vital bars) ──
	_hud_citizen_panel = PanelContainer.new()
	_hud_citizen_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	_hud_citizen_panel.offset_left = 10
	_hud_citizen_panel.offset_top = 148
	_hud_citizen_panel.offset_right = 374
	_hud_citizen_panel.offset_bottom = 412
	_hud_citizen_panel.visible = false
	_hud_gameplay_root.add_child(_hud_citizen_panel)

	var cit_vbox := VBoxContainer.new()
	cit_vbox.add_theme_constant_override("separation", 6)
	_hud_citizen_panel.add_child(cit_vbox)
	cit_vbox.add_child(_make_modal_header("CITIZEN DOSSIER", AMBER, _clear_selection, font_bold))

	var bars_grid := GridContainer.new()
	bars_grid.columns = 2
	bars_grid.add_theme_constant_override("h_separation", 10)
	bars_grid.add_theme_constant_override("v_separation", 4)
	cit_vbox.add_child(bars_grid)
	_hud_cit_bars.clear()
	for bspec in [
		["temp", "TEMP", CYAN],
		["health", "HEALTH", Color(0.36, 0.88, 0.62)],
		["hunger", "HUNGER", AMBER],
		["morale", "MORALE", Color(0.95, 0.78, 0.34)],
	]:
		var bv := VBoxContainer.new()
		bv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bv.add_theme_constant_override("separation", 2)
		var bh := HBoxContainer.new()
		var bl := Label.new()
		bl.text = bspec[1]
		bl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bl.add_theme_font_size_override("font_size", 10)
		bl.add_theme_color_override("font_color", Color(0.72, 0.80, 0.88))
		bh.add_child(bl)
		var bval := Label.new()
		bval.text = "--"
		bval.add_theme_font_size_override("font_size", 10)
		bval.add_theme_color_override("font_color", SNOW_TEXT)
		bh.add_child(bval)
		bv.add_child(bh)
		var pb := ProgressBar.new()
		pb.min_value = 0.0
		pb.max_value = 100.0
		pb.value = 75.0
		pb.show_percentage = false
		pb.custom_minimum_size = Vector2(0, 7)
		var pbg := StyleBoxFlat.new()
		pbg.bg_color = Color(0.04, 0.05, 0.07, 1.0)
		pbg.border_color = Color(0.24, 0.29, 0.35, 0.9)
		pbg.set_border_width_all(1)
		var pfg := StyleBoxFlat.new()
		pfg.bg_color = bspec[2]
		pb.add_theme_stylebox_override("background", pbg)
		pb.add_theme_stylebox_override("fill", pfg)
		bv.add_child(pb)
		bars_grid.add_child(bv)
		_hud_cit_bars[bspec[0]] = [pb, bval]

	_hud_citizen_text = Label.new()
	_hud_citizen_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hud_citizen_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_hud_citizen_text.add_theme_font_size_override("font_size", 12)
	_hud_citizen_text.add_theme_color_override("font_color", SNOW_TEXT)
	cit_vbox.add_child(_hud_citizen_text)

	var cit_btns := HBoxContainer.new()
	cit_btns.add_theme_constant_override("separation", 6)
	cit_vbox.add_child(cit_btns)
	_hud_follow_btn = Button.new()
	_hud_follow_btn.text = tr("UI_FOLLOW_CAM")
	_hud_follow_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_apply_accent_btn(_hud_follow_btn, CYAN, 0.20)
	_hud_follow_btn.pressed.connect(func():
		_follow_entity_raw = 0 if _follow_entity_raw == _selected_entity_raw else _selected_entity_raw
	)
	cit_btns.add_child(_hud_follow_btn)
	var close_cit_btn := Button.new()
	close_cit_btn.text = tr("UI_CLOSE")
	_apply_metal_btn(close_cit_btn)
	close_cit_btn.pressed.connect(_clear_selection)
	cit_btns.add_child(close_cit_btn)

	# ── RIGHT EDGE: Pulsing Backlit Octagonal Alert Badges + Dark Tag Strips ──
	var alert_col := VBoxContainer.new()
	alert_col.anchor_left = 1.0
	alert_col.anchor_right = 1.0
	alert_col.offset_left = -74
	alert_col.offset_right = -8
	alert_col.offset_top = 56
	alert_col.offset_bottom = 320
	alert_col.add_theme_constant_override("separation", 10)
	_hud_gameplay_root.add_child(alert_col)

	_hud_alert_badges.clear()
	_hud_alert_wrappers.clear()
	for aspec in [
		["alert_badge_red.png", "ico_alert_coldcrank.png", tr("UI_ALERT_TAG_CRANK"), RED],
		["alert_badge_red.png", "ico_alert_raid.png", tr("UI_ALERT_TAG_RAID"), RED],
		["alert_badge_amber.png", "ico_alert_fuel.png", tr("UI_ALERT_TAG_FUEL"), AMBER],
	]:
		var aw := VBoxContainer.new()
		aw.add_theme_constant_override("separation", 2)
		aw.alignment = BoxContainer.ALIGNMENT_CENTER
		aw.visible = false
		var ab := Button.new()
		ab.custom_minimum_size = Vector2(62, 62)
		ab.focus_mode = Control.FOCUS_NONE
		var bg_sb := StyleBoxTexture.new()
		bg_sb.texture = load("res://assets/ui/" + aspec[0]) as Texture2D
		ab.add_theme_stylebox_override("normal", bg_sb)
		ab.add_theme_stylebox_override("hover", bg_sb)
		ab.add_theme_stylebox_override("pressed", bg_sb)
		ab.icon = load("res://assets/ui/" + aspec[1]) as Texture2D
		ab.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		ab.expand_icon = true
		ab.pressed.connect(_jump_to_first_alert)
		aw.add_child(ab)

		var tag_p := PanelContainer.new()
		var tsb := StyleBoxFlat.new()
		tsb.bg_color = Color(0.05, 0.06, 0.08, 0.94)
		tsb.border_color = aspec[3]
		tsb.set_border_width_all(1)
		tsb.set_corner_radius_all(2)
		tsb.content_margin_left = 2
		tsb.content_margin_right = 2
		tsb.content_margin_top = 1
		tsb.content_margin_bottom = 1
		tag_p.add_theme_stylebox_override("panel", tsb)
		var tag_l := Label.new()
		tag_l.text = aspec[2]
		tag_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		if font_bold != null:
			tag_l.add_theme_font_override("font", font_bold)
		tag_l.add_theme_font_size_override("font_size", 9)
		tag_l.add_theme_color_override("font_color", (aspec[3] as Color).lightened(0.35))
		tag_p.add_child(tag_l)
		aw.add_child(tag_p)

		alert_col.add_child(aw)
		_hud_alert_badges.append(ab)
		_hud_alert_wrappers.append(aw)

	_hud_alerts_panel = PanelContainer.new()
	_hud_alerts_panel.visible = false
	_hud_gameplay_root.add_child(_hud_alerts_panel)
	_hud_alerts_btn = Button.new()
	_hud_alerts_panel.add_child(_hud_alerts_btn)

	# Milestones Drawer (clean clearance left of right-edge alert stack!)
	_hud_milestones_panel = PanelContainer.new()
	_hud_milestones_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	_hud_milestones_panel.anchor_left = 1.0
	_hud_milestones_panel.anchor_right = 1.0
	_hud_milestones_panel.offset_left = -386
	_hud_milestones_panel.offset_top = 56
	_hud_milestones_panel.offset_right = -86
	_hud_milestones_panel.offset_bottom = 236
	_hud_milestones_panel.visible = false
	_hud_gameplay_root.add_child(_hud_milestones_panel)

	var ms_vbox := VBoxContainer.new()
	ms_vbox.add_theme_constant_override("separation", 6)
	_hud_milestones_panel.add_child(ms_vbox)
	ms_vbox.add_child(_make_modal_header(tr("SIM_MS_TITLE"), AMBER, func(): _hud_milestones_open = false, font_bold))
	_hud_milestones_text = Label.new()
	_hud_milestones_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hud_milestones_text.add_theme_font_size_override("font_size", 12)
	_hud_milestones_text.add_theme_color_override("font_color", SNOW_TEXT)
	ms_vbox.add_child(_hud_milestones_text)

	# Pragmatic Diplomacy Drawer
	_hud_diplo_panel = PanelContainer.new()
	_hud_diplo_panel.add_theme_stylebox_override("panel", metal_panel_sb)
	_hud_diplo_panel.anchor_left = 1.0
	_hud_diplo_panel.anchor_right = 1.0
	_hud_diplo_panel.offset_left = -386
	_hud_diplo_panel.offset_top = 244
	_hud_diplo_panel.offset_right = -86
	_hud_diplo_panel.offset_bottom = 478
	_hud_diplo_panel.visible = false
	_hud_gameplay_root.add_child(_hud_diplo_panel)

	var dip_vbox := VBoxContainer.new()
	dip_vbox.add_theme_constant_override("separation", 6)
	_hud_diplo_panel.add_child(dip_vbox)
	dip_vbox.add_child(_make_modal_header(tr("UI_DIPLO_TITLE"), CYAN, func(): _hud_diplo_open = false, font_bold))

	_hud_diplo_text = Label.new()
	_hud_diplo_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hud_diplo_text.add_theme_font_size_override("font_size", 12)
	_hud_diplo_text.add_theme_color_override("font_color", SNOW_TEXT)
	dip_vbox.add_child(_hud_diplo_text)

	for ds in [["UI_DIP_NOMAD_TRIBUTE", 1, 1, AMBER], ["UI_DIP_TRENCH_TRUCE", 2, 2, CYAN], ["UI_DIP_RAIL_TRADE", 3, 3, Color(0.36, 0.88, 0.62)]]:
		var db := Button.new()
		db.text = tr(ds[0])
		db.add_theme_font_size_override("font_size", 12)
		_apply_accent_btn(db, ds[3], 0.18, 10, 5)
		var fid: int = ds[1]
		var akind: int = ds[2]
		db.pressed.connect(func():
			var ok: bool = sim.issue_diplomacy_action(fid, akind)
			_show_toast("Convoy dispatched." if ok else "Insufficient resources.")
		)
		dip_vbox.add_child(db)

	# ── BOTTOM-LEFT: Unified Armored Phosphor CRT Radar Cabinet + Fused F1–F5 Deck ──
	var radar_script := load("res://scripts/ui/crt_radar_minimap.gd") as Script
	if radar_script != null:
		_hud_crt_radar = radar_script.new()
		_hud_crt_radar.anchor_top = 1.0
		_hud_crt_radar.anchor_bottom = 1.0
		_hud_crt_radar.offset_left = 8
		_hud_crt_radar.offset_right = 220
		_hud_crt_radar.offset_top = -252
		_hud_crt_radar.offset_bottom = -8
		_hud_crt_radar.pan_requested.connect(func(wpos: Vector2):
			_camera_rig.position = Vector3(wpos.x, 0.0, wpos.y)
		)
		_hud_crt_radar.overlay_requested.connect(func(mode: int): _toggle_overlay(mode))
		_hud_gameplay_root.add_child(_hud_crt_radar)
		var fbtns: Dictionary = _hud_crt_radar.get_overlay_buttons()
		_hud_f1_btn = fbtns.get(1, null)
		_hud_f2_btn = fbtns.get(2, null)
		_hud_f3_btn = fbtns.get(3, null)
		_hud_f4_btn = fbtns.get(4, null)
		_hud_f5_btn = fbtns.get(5, null)

	# ── SYSTEM / PAUSE MODAL ──
	var sys_style := _make_metal_stylebox("res://assets/ui/panel_metal_amber.png", 26, 20, 16)
	_hud_system_panel = PanelContainer.new()
	_hud_system_panel.theme = hud_theme
	_hud_system_panel.add_theme_stylebox_override("panel", sys_style)
	_hud_system_panel.anchor_left = 0.5
	_hud_system_panel.anchor_right = 0.5
	_hud_system_panel.anchor_top = 0.5
	_hud_system_panel.anchor_bottom = 0.5
	_hud_system_panel.offset_left = -275
	_hud_system_panel.offset_right = 275
	_hud_system_panel.offset_top = -286
	_hud_system_panel.offset_bottom = 204
	_hud_system_panel.visible = false
	layer.add_child(_hud_system_panel)

	var sys_vbox := VBoxContainer.new()
	sys_vbox.add_theme_constant_override("separation", 8)
	_hud_system_panel.add_child(sys_vbox)

	var sys_hdr := HBoxContainer.new()
	sys_hdr.add_theme_constant_override("separation", 6)
	sys_vbox.add_child(sys_hdr)
	var sys_title := Label.new()
	sys_title.text = tr("UI_SYS_TITLE")
	sys_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if font_bold != null:
		sys_title.add_theme_font_override("font", font_bold)
	sys_title.add_theme_font_size_override("font_size", 19)
	sys_title.add_theme_color_override("font_color", AMBER)
	sys_hdr.add_child(sys_title)
	var resume_btn := Button.new()
	resume_btn.text = tr("UI_SYS_RESUME")
	_apply_accent_btn(resume_btn, AMBER, 0.22)
	resume_btn.pressed.connect(_toggle_system_menu)
	sys_hdr.add_child(resume_btn)
	var sandbox_sys_btn := Button.new()
	sandbox_sys_btn.text = tr("UI_BTN_SANDBOX")
	_apply_accent_btn(sandbox_sys_btn, CYAN, 0.20)
	sandbox_sys_btn.pressed.connect(func():
		_hud_system_open = false
		if _hud_system_panel != null:
			_hud_system_panel.visible = false
		start_sandbox_metropolis(_current_seed)
	)
	sys_hdr.add_child(sandbox_sys_btn)
	var new_seed_btn := Button.new()
	new_seed_btn.text = tr("UI_BTN_NEW_SEED")
	_apply_metal_btn(new_seed_btn)
	new_seed_btn.pressed.connect(func():
		_hud_system_open = false
		open_title_screen()
	)
	sys_hdr.add_child(new_seed_btn)

	var sys_rule := ColorRect.new()
	sys_rule.color = Color(0.76, 0.59, 0.29, 0.65)
	sys_rule.custom_minimum_size = Vector2(0, 1)
	sys_vbox.add_child(sys_rule)

	var saves_lbl := Label.new()
	saves_lbl.text = tr("UI_SYS_SAVES")
	saves_lbl.add_theme_font_size_override("font_size", 12)
	saves_lbl.add_theme_color_override("font_color", CYAN)
	sys_vbox.add_child(saves_lbl)

	_hud_save_btns.clear()
	_hud_load_btns.clear()
	for slot in [1, 2, 3]:
		var srow := HBoxContainer.new()
		srow.add_theme_constant_override("separation", 8)
		sys_vbox.add_child(srow)
		var slbl := Label.new()
		slbl.text = "Slot %d (slot_%d.ccsv)" % [slot, slot]
		slbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slbl.add_theme_font_size_override("font_size", 12)
		slbl.add_theme_color_override("font_color", SNOW_TEXT)
		srow.add_child(slbl)
		var sb := Button.new()
		sb.text = "%s %d" % [tr("UI_SYS_SAVE_SLOT"), slot]
		_apply_metal_btn(sb)
		var cs: int = slot
		sb.pressed.connect(func(): save_slot(cs))
		srow.add_child(sb)
		_hud_save_btns.append(sb)
		var lb := Button.new()
		lb.text = "%s %d" % [tr("UI_SYS_LOAD_SLOT"), slot]
		_apply_accent_btn(lb, CYAN, 0.16)
		lb.pressed.connect(func(): load_slot(cs))
		srow.add_child(lb)
		_hud_load_btns.append(lb)

	var aud_lbl := Label.new()
	aud_lbl.text = tr("UI_SYS_AUDIO")
	aud_lbl.add_theme_font_size_override("font_size", 12)
	aud_lbl.add_theme_color_override("font_color", CYAN)
	sys_vbox.add_child(aud_lbl)

	for spec in [[tr("UI_SYS_MASTER"), -48.0, 0.0, _master_db, 0], [tr("UI_SYS_WIND"), 0.0, 1.5, _ambience_scale, 1], [tr("UI_SYS_SFX"), 0.0, 1.5, _sfx_scale, 2]]:
		var arow := HBoxContainer.new()
		arow.add_theme_constant_override("separation", 8)
		sys_vbox.add_child(arow)
		var al := Label.new()
		al.text = spec[0]
		al.custom_minimum_size = Vector2(72, 0)
		al.add_theme_font_size_override("font_size", 12)
		arow.add_child(al)
		var sl := HSlider.new()
		sl.min_value = spec[1]
		sl.max_value = spec[2]
		sl.step = 0.05 if spec[4] > 0 else 1.0
		sl.value = spec[3]
		sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var ch: int = spec[4]
		sl.value_changed.connect(func(v: float):
			if ch == 0: _master_db = v
			elif ch == 1: _ambience_scale = v
			else: _sfx_scale = v
			if _audio != null:
				_audio.set_volumes(_master_db, _ambience_scale, _sfx_scale)
		)
		arow.add_child(sl)

	var gfx_row := HBoxContainer.new()
	gfx_row.add_theme_constant_override("separation", 8)
	sys_vbox.add_child(gfx_row)
	var gfx_lbl := Label.new()
	gfx_lbl.text = tr("UI_SYS_GRAPHICS")
	gfx_lbl.add_theme_font_size_override("font_size", 12)
	gfx_lbl.add_theme_color_override("font_color", CYAN)
	gfx_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gfx_row.add_child(gfx_lbl)
	_hud_preset_high_btn = Button.new()
	_hud_preset_high_btn.text = tr("UI_SYS_PRESET_HIGH")
	_apply_metal_btn(_hud_preset_high_btn)
	_hud_preset_high_btn.pressed.connect(func(): apply_graphics_preset("High"))
	gfx_row.add_child(_hud_preset_high_btn)
	_hud_preset_deck_btn = Button.new()
	_hud_preset_deck_btn.text = tr("UI_SYS_PRESET_DECK")
	_apply_metal_btn(_hud_preset_deck_btn)
	_hud_preset_deck_btn.pressed.connect(func(): apply_graphics_preset("Steam Deck"))
	gfx_row.add_child(_hud_preset_deck_btn)

	var lang_row := HBoxContainer.new()
	lang_row.add_theme_constant_override("separation", 8)
	sys_vbox.add_child(lang_row)
	var lang_lbl := Label.new()
	lang_lbl.text = tr("UI_SYS_LANGUAGE")
	lang_lbl.add_theme_font_size_override("font_size", 12)
	lang_lbl.add_theme_color_override("font_color", CYAN)
	lang_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lang_row.add_child(lang_lbl)
	_hud_locale_btn = OptionButton.new()
	var locales := TranslationServer.get_loaded_locales()
	if locales.is_empty():
		locales = PackedStringArray(["en"])
	for li in range(locales.size()):
		var loc: String = locales[li]
		var disp := "English (EN)" if loc == "en" else loc.to_upper()
		_hud_locale_btn.add_item(disp)
		_hud_locale_btn.set_item_metadata(li, loc)
	_hud_locale_btn.item_selected.connect(func(idx: int):
		var meta = _hud_locale_btn.get_item_metadata(idx)
		apply_locale(String(meta) if meta != null else _hud_locale_btn.get_item_text(idx))
	)
	lang_row.add_child(_hud_locale_btn)

	var ach_hdr := Label.new()
	ach_hdr.text = tr("UI_SYS_ACHIEVEMENTS")
	ach_hdr.add_theme_font_size_override("font_size", 12)
	ach_hdr.add_theme_color_override("font_color", AMBER)
	sys_vbox.add_child(ach_hdr)
	_hud_achievements_label = Label.new()
	_hud_achievements_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hud_achievements_label.add_theme_font_size_override("font_size", 12)
	_hud_achievements_label.add_theme_color_override("font_color", SNOW_TEXT)
	sys_vbox.add_child(_hud_achievements_label)

	# Transient status toast (cleanly below 128px climate instrument pod)
	_hud_toast_label = Label.new()
	_hud_toast_label.anchor_left = 0.5
	_hud_toast_label.anchor_right = 0.5
	_hud_toast_label.offset_left = -220
	_hud_toast_label.offset_right = 220
	_hud_toast_label.offset_top = 142
	_hud_toast_label.offset_bottom = 170
	_hud_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if font_bold != null:
		_hud_toast_label.add_theme_font_override("font", font_bold)
	_hud_toast_label.add_theme_font_size_override("font_size", 16)
	_hud_toast_label.add_theme_color_override("font_color", AMBER)
	_hud_toast_label.add_theme_color_override("font_outline_color", Color(0.02, 0.03, 0.05, 0.94))
	_hud_toast_label.add_theme_constant_override("outline_size", 4)
	_hud_toast_label.visible = false
	layer.add_child(_hud_toast_label)

	# ── ASYMMETRIC CINEMATIC 1940s TITLE SCREEN (leaves 65% of live 3D city open on right!) ──
	_hud_title_overlay = Control.new()
	_hud_title_overlay.name = "TitleScreenOverlay"
	_hud_title_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hud_title_overlay.theme = hud_theme
	_hud_title_overlay.visible = false
	layer.add_child(_hud_title_overlay)

	# Soft dark left-to-right gradient scrim
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.36, 0.68, 1.0])
	grad.colors = PackedColorArray([
		Color(0.02, 0.03, 0.05, 0.88),
		Color(0.02, 0.035, 0.055, 0.58),
		Color(0.02, 0.035, 0.055, 0.14),
		Color(0.02, 0.035, 0.055, 0.0),
	])
	var gtex := GradientTexture2D.new()
	gtex.gradient = grad
	gtex.width = 512
	gtex.height = 16
	gtex.fill = GradientTexture2D.FILL_LINEAR
	gtex.fill_from = Vector2(0.0, 0.5)
	gtex.fill_to = Vector2(1.0, 0.5)
	var scrim := TextureRect.new()
	scrim.texture = gtex
	scrim.set_anchors_preset(Control.PRESET_FULL_RECT)
	scrim.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	scrim.stretch_mode = TextureRect.STRETCH_SCALE
	scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_title_overlay.add_child(scrim)

	var title_style := _make_metal_stylebox("res://assets/ui/panel_metal_amber.png", 26, 28, 24)
	_hud_title_panel = PanelContainer.new()
	_hud_title_panel.add_theme_stylebox_override("panel", title_style)
	_hud_title_panel.anchor_left = 0.0
	_hud_title_panel.anchor_right = 0.0
	_hud_title_panel.anchor_top = 0.5
	_hud_title_panel.anchor_bottom = 0.5
	_hud_title_panel.offset_left = 48
	_hud_title_panel.offset_right = 456
	_hud_title_panel.offset_top = -200
	_hud_title_panel.offset_bottom = 200
	_hud_title_overlay.add_child(_hud_title_panel)

	var tv := VBoxContainer.new()
	tv.add_theme_constant_override("separation", 12)
	tv.alignment = BoxContainer.ALIGNMENT_CENTER
	_hud_title_panel.add_child(tv)

	var t_name := Label.new()
	t_name.text = "COLD CRANK"
	t_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	if font_bold != null:
		t_name.add_theme_font_override("font", font_bold)
	t_name.add_theme_font_size_override("font_size", 52)
	t_name.add_theme_color_override("font_color", AMBER)
	tv.add_child(t_name)

	var t_rule := ColorRect.new()
	t_rule.color = Color(0.82, 0.64, 0.30, 0.85)
	t_rule.custom_minimum_size = Vector2(0, 2)
	tv.add_child(t_rule)

	var t_sub := Label.new()
	t_sub.text = tr("UI_TITLE_SUBTITLE")
	t_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	if font_bold != null:
		t_sub.add_theme_font_override("font", font_bold)
	t_sub.add_theme_font_size_override("font_size", 13)
	t_sub.add_theme_color_override("font_color", CYAN)
	tv.add_child(t_sub)

	var seed_lbl := Label.new()
	seed_lbl.text = tr("UI_TITLE_SEED").to_upper()
	seed_lbl.add_theme_font_size_override("font_size", 11)
	seed_lbl.add_theme_color_override("font_color", Color(0.68, 0.76, 0.84))
	tv.add_child(seed_lbl)

	var seed_row := HBoxContainer.new()
	seed_row.add_theme_constant_override("separation", 6)
	tv.add_child(seed_row)
	_hud_seed_input = LineEdit.new()
	_hud_seed_input.text = str(_current_seed)
	_hud_seed_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	seed_row.add_child(_hud_seed_input)
	var rng_btn := Button.new()
	rng_btn.text = tr("UI_TITLE_RNG")
	rng_btn.custom_minimum_size = Vector2(54, 0)
	_apply_metal_btn(rng_btn)
	rng_btn.pressed.connect(func():
		var rseed: int = absi(randi() * 48271 + 1337)
		_hud_seed_input.text = str(rseed)
	)
	seed_row.add_child(rng_btn)

	var start_btn := Button.new()
	start_btn.text = tr("UI_TITLE_START").to_upper()
	start_btn.custom_minimum_size = Vector2(0, 44)
	if font_bold != null:
		start_btn.add_theme_font_override("font", font_bold)
	start_btn.add_theme_font_size_override("font_size", 17)
	_apply_accent_btn(start_btn, AMBER, 0.28, 12, 8)
	start_btn.pressed.connect(func():
		var s := _hud_seed_input.text.strip_edges()
		var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		start_new_expedition(parsed if parsed != 0 else 0x1337C01DC2A4)
	)
	tv.add_child(start_btn)

	var sandbox_btn := Button.new()
	sandbox_btn.text = tr("UI_TITLE_SANDBOX")
	sandbox_btn.custom_minimum_size = Vector2(0, 40)
	if font_bold != null:
		sandbox_btn.add_theme_font_override("font", font_bold)
	sandbox_btn.add_theme_font_size_override("font_size", 15)
	_apply_accent_btn(sandbox_btn, CYAN, 0.22, 12, 7)
	sandbox_btn.pressed.connect(func():
		var s := _hud_seed_input.text.strip_edges()
		var parsed: int = s.to_int() if s.is_valid_int() else abs(s.hash())
		start_sandbox_metropolis(parsed if parsed != 0 else 0xC01DC2A45A4DB07)
	)
	tv.add_child(sandbox_btn)

	var foot_lbl := Label.new()
	foot_lbl.text = tr("UI_TITLE_FOOTER")
	foot_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	foot_lbl.add_theme_font_size_override("font_size", 10)
	foot_lbl.add_theme_color_override("font_color", Color(0.56, 0.64, 0.72))
	tv.add_child(foot_lbl)

	# M8 Victory / Defeat Outcome Banner
	_hud_outcome_panel = PanelContainer.new()
	_hud_outcome_panel.theme = hud_theme
	_hud_outcome_panel.add_theme_stylebox_override("panel", metal_amber_sb)
	_hud_outcome_panel.anchor_left = 0.5
	_hud_outcome_panel.anchor_right = 0.5
	_hud_outcome_panel.anchor_top = 0.5
	_hud_outcome_panel.anchor_bottom = 0.5
	_hud_outcome_panel.offset_left = -220
	_hud_outcome_panel.offset_right = 220
	_hud_outcome_panel.offset_top = -88
	_hud_outcome_panel.offset_bottom = 88
	_hud_outcome_panel.visible = false
	layer.add_child(_hud_outcome_panel)

	var ov := VBoxContainer.new()
	ov.add_theme_constant_override("separation", 10)
	ov.alignment = BoxContainer.ALIGNMENT_CENTER
	_hud_outcome_panel.add_child(ov)
	_hud_outcome_title = Label.new()
	_hud_outcome_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if font_bold != null:
		_hud_outcome_title.add_theme_font_override("font", font_bold)
	_hud_outcome_title.add_theme_font_size_override("font_size", 24)
	_hud_outcome_title.add_theme_color_override("font_color", AMBER)
	ov.add_child(_hud_outcome_title)
	var obtn_row := HBoxContainer.new()
	obtn_row.alignment = BoxContainer.ALIGNMENT_CENTER
	obtn_row.add_theme_constant_override("separation", 12)
	ov.add_child(obtn_row)
	_hud_outcome_continue_btn = Button.new()
	_hud_outcome_continue_btn.text = tr("UI_BTN_CONTINUE_ENDLESS")
	_apply_accent_btn(_hud_outcome_continue_btn, CYAN, 0.22)
	_hud_outcome_continue_btn.pressed.connect(func():
		sim.accept_endless_continue()
		_hud_outcome_panel.visible = false
	)
	obtn_row.add_child(_hud_outcome_continue_btn)
	var restart_btn := Button.new()
	restart_btn.text = tr("UI_BTN_RESTART")
	_apply_accent_btn(restart_btn, AMBER, 0.22)
	restart_btn.pressed.connect(func():
		_hud_outcome_panel.visible = false
		open_title_screen()
	)
	obtn_row.add_child(restart_btn)

	# ── BOTTOM-CENTER: Custom-Drawn Trapezoidal Build Dock w/ 3D Miniature Sockets + Hover Spec Card ──
	var dock_script := load("res://scripts/ui/hud_build_dock.gd") as Script
	if dock_script != null:
		_hud_build_dock = dock_script.new()
		_hud_build_dock.anchor_left = 0.5
		_hud_build_dock.anchor_right = 0.5
		_hud_build_dock.anchor_top = 1.0
		_hud_build_dock.anchor_bottom = 1.0
		_hud_build_dock.offset_left = -332
		_hud_build_dock.offset_right = 436
		_hud_build_dock.offset_top = -104
		_hud_build_dock.offset_bottom = -8
		_hud_gameplay_root.add_child(_hud_build_dock)
		_hud_build_dock.configure_categories(BUILD_CATEGORIES)
		_hud_build_dock.category_selected.connect(func(c_idx: int):
			_build_cat_index = c_idx
			_hud_build_dock.populate_items(c_idx)
		)
		_hud_build_dock.build_item_selected.connect(func(target_kind: int):
			_clear_selection()
			for fi in range(_build_items_flat.size()):
				if int(_build_items_flat[fi]["kind"]) == target_kind:
					_build_index = fi
					break
			_build_mode = true
		)
		_hud_build_row = _hud_build_dock.build_row
		_hud_inspect_row = _hud_build_dock.inspect_row
	else:
		_hud_build_row = HBoxContainer.new()
		_hud_inspect_row = HBoxContainer.new()
		_hud_gameplay_root.add_child(_hud_build_row)
		_hud_gameplay_root.add_child(_hud_inspect_row)

	# Styled Contextual Inspector Row inside the exact same trapezoidal dock!
	_hud_inspector = Label.new()
	_hud_inspector.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hud_inspector.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hud_inspector.add_theme_font_size_override("font_size", 12)
	_hud_inspector.add_theme_color_override("font_color", SNOW_TEXT)
	_hud_inspect_row.add_child(_hud_inspector)

	_hud_valve_btns.clear()
	var valve_btn := Button.new()
	valve_btn.text = tr("UI_BTN_OPEN_CLOSE")
	_apply_accent_btn(valve_btn, CYAN, 0.20, 8, 5)
	valve_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.toggle_valve_open(_selected_entity_raw)
			_overlay_dirty = true
	)
	_hud_inspect_row.add_child(valve_btn)
	_hud_valve_btns.append(valve_btn)

	var prio_btn := Button.new()
	prio_btn.text = tr("UI_BTN_PRIORITY")
	_apply_metal_btn(prio_btn)
	prio_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.cycle_valve_priority(_selected_entity_raw)
	)
	_hud_inspect_row.add_child(prio_btn)
	_hud_valve_btns.append(prio_btn)

	var fluid_btn := Button.new()
	fluid_btn.text = tr("UI_BTN_FLUID")
	_apply_accent_btn(fluid_btn, CYAN, 0.20, 8, 5)
	fluid_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.cycle_valve_fluid(_selected_entity_raw)
			_overlay_dirty = true
	)
	_hud_inspect_row.add_child(fluid_btn)
	_hud_valve_btns.append(fluid_btn)

	var shift_btn := Button.new()
	shift_btn.text = tr("UI_BTN_SHIFT")
	_apply_accent_btn(shift_btn, AMBER, 0.20, 8, 5)
	shift_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.cycle_building_shift_mode(_selected_entity_raw)
	)
	_hud_inspect_row.add_child(shift_btn)
	_hud_valve_btns.append(shift_btn)

	var purge_btn := Button.new()
	purge_btn.text = tr("UI_BTN_PURGE")
	_apply_accent_btn(purge_btn, CYAN, 0.22, 8, 5)
	purge_btn.pressed.connect(func():
		sim.trigger_engineer_purge(_selected_entity_raw)
		_overlay_dirty = true
	)
	_hud_inspect_row.add_child(purge_btn)
	_hud_valve_btns.append(purge_btn)

	_hud_ruin_btns.clear()
	var r_specs := [
		[tr("UI_BTN_RECONSTRUCT"), 0, CYAN],
		[tr("UI_BTN_CANNIBALIZE"), 1, RED],
		[tr("UI_BTN_FORTIFY"), 2, Color(0.36, 0.88, 0.56)],
	]
	for rs in r_specs:
		var rb := Button.new()
		rb.text = rs[0]
		_apply_accent_btn(rb, rs[2], 0.20, 8, 5)
		var rd_code: int = rs[1]
		rb.pressed.connect(func():
			if _selected_entity_raw != 0:
				sim.set_ruin_destiny(_selected_entity_raw, rd_code)
				_overlay_dirty = true
		)
		rb.visible = false
		_hud_inspect_row.add_child(rb)
		_hud_ruin_btns.append(rb)

	_hud_retool_btn = Button.new()
	_hud_retool_btn.text = tr("UI_BTN_RETOOL")
	_apply_accent_btn(_hud_retool_btn, AMBER, 0.22, 8, 5)
	_hud_retool_btn.visible = false
	_hud_retool_btn.pressed.connect(func():
		if _selected_entity_raw != 0:
			sim.toggle_dual_factory_retool(_selected_entity_raw)
	)
	_hud_inspect_row.add_child(_hud_retool_btn)

	var insp_close_btn := Button.new()
	insp_close_btn.text = "×"
	insp_close_btn.custom_minimum_size = Vector2(32, 32)
	insp_close_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_apply_metal_btn(insp_close_btn)
	insp_close_btn.pressed.connect(_clear_selection)
	_hud_inspect_row.add_child(insp_close_btn)


func _populate_build_category_buttons() -> void:
	if _hud_build_dock != null:
		_hud_build_dock.populate_items(_build_cat_index)


func _extract_stat_float(text: String, key: String, fallback: float) -> float:
	var idx := text.find(key)
	if idx < 0:
		return fallback
	var slice := text.substr(idx + key.length(), 14)
	var re := RegEx.new()
	re.compile("[-+]?\\d+(?:\\.\\d+)?")
	var m := re.search(slice)
	if m != null:
		return m.get_string().to_float()
	return fallback


func _update_citizen_bars(insp_txt: String) -> void:
	if _hud_cit_bars.is_empty():
		return
	var temp_v := _extract_stat_float(insp_txt, tr("SIM_LBL_TEMP"), 36.5)
	var hp_v := _extract_stat_float(insp_txt, tr("SIM_LBL_HEALTH"), 100.0)
	var hun_v := _extract_stat_float(insp_txt, tr("SIM_LBL_HUNGER"), 15.0)
	var mor_v := _extract_stat_float(insp_txt, tr("SIM_LBL_MORALE"), 75.0)
	if _hud_cit_bars.has("temp"):
		var pair: Array = _hud_cit_bars["temp"]
		(pair[0] as ProgressBar).value = clampf((temp_v - 28.0) / 9.0 * 100.0, 0.0, 100.0)
		(pair[1] as Label).text = "%.1f°C" % temp_v
	if _hud_cit_bars.has("health"):
		var pair: Array = _hud_cit_bars["health"]
		(pair[0] as ProgressBar).value = clampf(hp_v, 0.0, 100.0)
		(pair[1] as Label).text = "%.0f%%" % hp_v
	if _hud_cit_bars.has("hunger"):
		var pair: Array = _hud_cit_bars["hunger"]
		(pair[0] as ProgressBar).value = clampf(hun_v, 0.0, 100.0)
		(pair[1] as Label).text = "%.0f%%" % hun_v
	if _hud_cit_bars.has("morale"):
		var pair: Array = _hud_cit_bars["morale"]
		(pair[0] as ProgressBar).value = clampf(mor_v, 0.0, 100.0)
		(pair[1] as Label).text = "%.0f%%" % mor_v


func _format_achievements_display(raw: String) -> String:
	var out := raw
	out = out.replace("ACH_FIRST_BLIZZARD", "First Blizzard")
	out = out.replace("ACH_RAID_REPELLED", "Raid Repelled")
	out = out.replace("ACH_BLUEPRINT_REBUILT", "Blueprint Rebuilt")
	out = out.replace("ACH_RAIL_SABOTAGE", "Rail Sabotage")
	out = out.replace("ACH_DIPLOMACY_CONVOY", "Diplomacy Convoy")
	out = out.replace("ACH_OUTPOST_INTERDICTED", "Outpost Interdicted")
	return out


func _refresh_hud() -> void:
	if _hud_resources == null or sim == null:
		return
	var eco: PackedFloat32Array = sim.get_economy_snapshot()
	if eco.size() >= 31:
		var badges := ""
		if int(eco[27]) > 0: badges += " %s:%d" % [tr("UI_HUD_FIRE"), int(eco[27])]
		if int(eco[29]) > 0: badges += " %s:%d" % [tr("UI_HUD_RAID"), int(eco[29])]
		if int(eco[30]) > 0: badges += " %s:%d" % [tr("UI_HUD_MIL"), int(eco[30])]
		_hud_resources.text = "%s %.0f%s %s%.0f%s %s%.0f/%.0f%s %s%.0f %s%.0f%s | %s%d %s%d %s%d %s%d | %s%.0f%%%s" % [
			tr("UI_HUD_STL"), eco[0], _trend_arrow(eco[16]),
			tr("UI_HUD_CHM"), eco[19], _trend_arrow(eco[20]),
			tr("UI_HUD_DSL"), eco[2], eco[3] + eco[24], _trend_arrow(eco[17]),
			tr("UI_HUD_FD"), eco[5],
			tr("UI_HUD_AM"), eco[25], _trend_arrow(eco[26]),
			tr("UI_HUD_W"), int(eco[7]), tr("UI_HUD_E"), int(eco[8]), tr("UI_HUD_D"), int(eco[9]), tr("UI_HUD_S"), int(eco[10]),
			tr("UI_HUD_MOR"), eco[6],
			badges
		]
	elif eco.size() >= 25:
		_hud_resources.text = "%s %.0f%s | %s %.0f | %s %.0f%s | %s %.0f/%.0f%s | %s %.0f | %s%d %s%d %s%d %s%d | %s %.0f%%" % [
			tr("UI_HUD_STL"), eco[0], _trend_arrow(eco[16]),
			tr("UI_HUD_OIL"), eco[1],
			tr("UI_HUD_CHM"), eco[19], _trend_arrow(eco[20]),
			tr("UI_HUD_DSL"), eco[2], eco[3] + eco[24], _trend_arrow(eco[17]),
			tr("UI_HUD_FD"), eco[5],
			tr("UI_HUD_W"), int(eco[7]), tr("UI_HUD_E"), int(eco[8]), tr("UI_HUD_D"), int(eco[9]), tr("UI_HUD_S"), int(eco[10]),
			tr("UI_HUD_MOR"), eco[6]
		]
	elif eco.size() >= 19:
		_hud_resources.text = "%s %.0f%s | %s %.0f | %s %.0f/%.0f%s | %s %.0f/%.0f%s | %s%d %s%d %s%d %s%d | %s %.0f%%" % [
			tr("UI_HUD_STL"), eco[0], _trend_arrow(eco[16]),
			tr("UI_HUD_OIL"), eco[1],
			tr("UI_HUD_DSL"), eco[2], eco[3], _trend_arrow(eco[17]),
			tr("UI_HUD_FD"), eco[4], eco[5], _trend_arrow(eco[18]),
			tr("UI_HUD_W"), int(eco[7]), tr("UI_HUD_E"), int(eco[8]), tr("UI_HUD_D"), int(eco[9]), tr("UI_HUD_S"), int(eco[10]),
			tr("UI_HUD_MOR"), eco[6]
		]
	var tx_z := int(floor(_camera_rig.position.x))
	var tz_z := int(floor(_camera_rig.position.z))
	var z_txt_cur: String = sim.get_active_deposits_summary(tx_z, tz_z)
	if _hud_res_console != null and eco.size() >= 19:
		_hud_res_console.update_telemetry(eco, "%s  |  Morale: %.0f%%" % [z_txt_cur, eco[6]])
	if _hud_res_labels.has("dsl") and eco.size() >= 19:
		(_hud_res_labels["dsl"] as Label).text = "%.0f%s" % [eco[2], _trend_arrow(eco[17])]
		(_hud_res_labels["add"] as Label).text = "%.0f" % (eco[3] + (eco[24] if eco.size() >= 25 else 0.0))
		(_hud_res_labels["stl"] as Label).text = "%.0f%s" % [eco[0], _trend_arrow(eco[16])]
		(_hud_res_labels["chm"] as Label).text = ("%.0f%s" % [eco[19], _trend_arrow(eco[20])]) if eco.size() >= 25 else "0"
		(_hud_res_labels["fd"] as Label).text = "%.0f" % eco[5]
		(_hud_res_labels["am"] as Label).text = ("%.0f%s" % [eco[25], _trend_arrow(eco[26])]) if eco.size() >= 31 else "0"
		(_hud_res_labels["w"] as Label).text = "%d" % int(eco[7])
		(_hud_res_labels["e"] as Label).text = "%d" % int(eco[8])
		(_hud_res_labels["d"] as Label).text = "%d" % int(eco[9])
		(_hud_res_labels["s"] as Label).text = "%d" % int(eco[10])
		(_hud_res_labels["mor"] as Label).text = "MOR %.0f%%" % eco[6]

	var spd: int = sim.get_speed()
	var fc_str: String = sim.get_forecast_string()
	var fc_nums := PackedFloat32Array()
	for tok in fc_str.split(" "):
		var clean := tok.replace("°", "").replace("C", "")
		if clean.is_valid_int() or clean.is_valid_float():
			fc_nums.append(clean.to_float())

	if _hud_gauge_cluster != null:
		var clk: String = sim.get_clock_string()
		var is_day: bool = sim.get_shift_phase() == 0
		var prog := 0.25 if is_day else 0.75
		var colon := clk.find(":")
		if colon >= 2:
			var hr := clk.substr(colon - 2, 2).to_float()
			var mn := clk.substr(colon + 1, 2).to_float()
			prog = fmod((hr + mn / 60.0) / 24.0, 1.0)
		_hud_gauge_cluster.set_active_speed(spd)
		_hud_gauge_cluster.update_state(sim.get_ambient_temp(), is_day, prog, sim.get_climate_tier(), spd == 0, fc_nums, clk)

	if _hud_crt_radar != null:
		var blips := PackedVector3Array()
		for bkind in [1, 2, 3, 4, 5, 20, 21, 26, 43, 45]:
			if _archetype_mmis.has(bkind):
				var mm: MultiMesh = (_archetype_mmis[bkind] as MultiMeshInstance3D).multimesh
				var cnt := mini(mm.instance_count, 30)
				for i in range(cnt):
					var o := mm.get_instance_transform(i).origin
					blips.append(Vector3(o.x, o.z, 1.0 if bkind == 45 else 0.0))
		for hkind in [40, 49, 50]:
			if _archetype_mmis.has(hkind):
				var hmm: MultiMesh = (_archetype_mmis[hkind] as MultiMeshInstance3D).multimesh
				for i in range(mini(hmm.instance_count, 24)):
					var ho := hmm.get_instance_transform(i).origin
					blips.append(Vector3(ho.x, ho.z, 1.0))
		for tkind in [48]:
			if _archetype_mmis.has(tkind):
				var tmm: MultiMesh = (_archetype_mmis[tkind] as MultiMeshInstance3D).multimesh
				for i in range(mini(tmm.instance_count, 8)):
					var to := tmm.get_instance_transform(i).origin
					blips.append(Vector3(to.x, to.z, 3.0))
		var fpos: PackedFloat32Array = sim.get_active_fire_positions()
		for fi in range(fpos.size() / 3):
			blips.append(Vector3(fpos[fi * 3], fpos[fi * 3 + 1], 2.0))
		_hud_crt_radar.update_radar(Vector2(_camera_rig.position.x, _camera_rig.position.z), blips, _overlay_mode)

	if _hud_policy_btn != null:
		var auto_pol: bool = sim.get_district_blizzard_policy(0) == 1
		_hud_policy_btn.text = tr("UI_POLICY_AUTO") if auto_pol else tr("UI_POLICY_MANUAL")
		if auto_pol:
			_apply_accent_btn(_hud_policy_btn, CYAN, 0.22, 16, 4)
		else:
			_apply_metal_btn(_hud_policy_btn)
		if _hud_policy_led != null:
			_hud_policy_led.visible = auto_pol
	if _hud_forecast != null:
		_hud_forecast.text = fc_str
	if _hud_zone_label != null:
		_hud_zone_label.text = z_txt_cur
	if _hud_outcome_panel != null:
		var ms_arr: PackedFloat32Array = sim.get_match_status()
		if ms_arr.size() >= 5:
			var outcome := int(ms_arr[0])
			_hud_outcome_panel.visible = outcome != 0 and not _hud_title_open
			if outcome == 1:
				_hud_outcome_title.text = tr("UI_VICTORY_TITLE")
				_hud_outcome_continue_btn.visible = true
			elif outcome == 2:
				_hud_outcome_title.text = tr("UI_DEFEAT_TITLE")
				_hud_outcome_continue_btn.visible = false
	if _hud_voices_btn != null:
		var voices: String = sim.get_city_voices_summary()
		var v_low := voices.to_lower()
		var is_warn := v_low.contains("cold") or v_low.contains("freez") or v_low.contains("hungr") or v_low.contains("starv") or v_low.contains("sick") or v_low.contains("refus") or v_low.contains("strike") or v_low.contains("fear") or v_low.contains("raid") or v_low.contains("fire")
		_hud_voices_btn.visible = not voices.is_empty() and is_warn
		_hud_voices_btn.text = voices
	_hud_pause_badge.visible = spd == 0
	_hud_clock.text = sim.get_clock_string()

	var alert_txt: String = sim.get_alert_summary()
	_hud_alerts_btn.text = alert_txt
	if _hud_alert_badges.size() >= 3 and _hud_alert_wrappers.size() >= 3:
		var show_crank := alert_txt.contains("Cold") or alert_txt.contains("gel") or alert_txt.contains("Boiler") or alert_txt.contains("Additive")
		var show_raid := alert_txt.contains("RAID") or alert_txt.contains("Radar") or alert_txt.contains("Trench") or alert_txt.contains("Fire")
		var show_fuel := alert_txt.contains("diesel") or alert_txt.contains("Fuel") or alert_txt.contains("reserve")
		_hud_alert_wrappers[0].visible = show_crank
		_hud_alert_badges[0].tooltip_text = alert_txt
		_hud_alert_wrappers[1].visible = show_raid
		_hud_alert_badges[1].tooltip_text = alert_txt
		_hud_alert_wrappers[2].visible = show_fuel or (not alert_txt.is_empty() and not show_crank and not show_raid)
		_hud_alert_badges[2].tooltip_text = alert_txt

	var inspecting := _selected_entity_raw != 0
	var ekind := 0
	var insp_txt := ""
	if inspecting:
		ekind = sim.get_entity_kind(_selected_entity_raw)
		insp_txt = sim.get_selected_inspector_text(_selected_entity_raw)
	var is_citizen := inspecting and ekind == 1
	var is_ruin := inspecting and ekind == 3
	var is_dual := inspecting and ekind == 4
	var is_valve := inspecting and ekind == 5

	var active_b_kind := -1
	if _build_mode and _build_index >= 0 and _build_index < _build_items_flat.size():
		active_b_kind = int(_build_items_flat[_build_index]["kind"])
	if _hud_build_dock != null:
		_hud_build_dock.update_runtime_state(eco[0] if eco.size() > 0 else 0.0, active_b_kind, inspecting and not is_citizen)
	else:
		_hud_build_row.visible = not inspecting or is_citizen
		_hud_inspect_row.visible = inspecting and not is_citizen

	_hud_citizen_panel.visible = is_citizen
	if is_citizen:
		_update_citizen_bars(insp_txt)
		_hud_citizen_text.text = insp_txt
		if _hud_follow_btn != null:
			_hud_follow_btn.text = tr("UI_FOLLOWING") if _follow_entity_raw == _selected_entity_raw else tr("UI_FOLLOW_CAM")
	elif inspecting:
		_hud_inspector.text = insp_txt
		for vi in range(_hud_valve_btns.size()):
			if vi < 3:
				_hud_valve_btns[vi].visible = is_valve
			else:
				_hud_valve_btns[vi].visible = not is_ruin
		for rb in _hud_ruin_btns:
			rb.visible = is_ruin
		if _hud_retool_btn != null:
			_hud_retool_btn.visible = is_dual

	if _hud_milestones_panel != null:
		_hud_milestones_panel.visible = _hud_milestones_open
		if _hud_milestones_open:
			var ms_txt: String = sim.get_milestones_summary()
			var ms_hdr := tr("SIM_MS_TITLE") + "\n"
			if ms_txt.begins_with(ms_hdr):
				ms_txt = ms_txt.substr(ms_hdr.length())
			_hud_milestones_text.text = ms_txt
	if _hud_milestones_btn != null:
		if _hud_milestones_open:
			_apply_accent_btn(_hud_milestones_btn, AMBER, 0.24, 10, 4)
		else:
			_apply_metal_btn(_hud_milestones_btn)

	if _hud_diplo_panel != null:
		_hud_diplo_panel.visible = _hud_diplo_open
		if _hud_diplo_open:
			_hud_diplo_text.text = sim.get_diplomacy_summary()
	if _hud_diplo_btn != null:
		if _hud_diplo_open:
			_apply_accent_btn(_hud_diplo_btn, CYAN, 0.22, 10, 4)
		else:
			_apply_metal_btn(_hud_diplo_btn)

	if _hud_system_panel != null:
		_hud_system_panel.visible = _hud_system_open
		if _hud_system_open and _hud_achievements_label != null:
			_hud_achievements_label.text = _format_achievements_display(sim.get_achievements_unlocked())
	if _hud_menu_btn != null:
		if _hud_system_open:
			_apply_accent_btn(_hud_menu_btn, AMBER, 0.24, 10, 4)
		else:
			_apply_metal_btn(_hud_menu_btn)
	if _hud_preset_high_btn != null:
		if _current_graphics_preset == "High":
			_apply_accent_btn(_hud_preset_high_btn, CYAN, 0.22)
		else:
			_apply_metal_btn(_hud_preset_high_btn)
	if _hud_preset_deck_btn != null:
		if _current_graphics_preset == "Steam Deck":
			_apply_accent_btn(_hud_preset_deck_btn, AMBER, 0.22)
		else:
			_apply_metal_btn(_hud_preset_deck_btn)


func _toggle_system_menu() -> void:
	_hud_system_open = not _hud_system_open
	if sim == null:
		return
	if _hud_system_open:
		if sim.get_speed() > 0:
			_last_active_speed = sim.get_speed()
		sim.set_speed(0)
	else:
		sim.set_speed(_last_active_speed)


func _show_toast(msg: String) -> void:
	if _hud_toast_label == null:
		return
	_hud_toast_label.text = msg
	_hud_toast_label.visible = true
	_hud_toast_timer = 2.6


func save_slot(slot_idx: int) -> bool:
	if sim == null or slot_idx < 1 or slot_idx > 3:
		return false
	DirAccess.make_dir_recursive_absolute("user://saves")
	var bytes: PackedByteArray = sim.save_portable_bytes()
	if bytes.size() < 64:
		_show_toast("Save failed.")
		return false
	var path := "user://saves/slot_%d.ccsv" % slot_idx
	var fa := FileAccess.open(path, FileAccess.WRITE)
	if fa == null:
		_show_toast("Save write error.")
		return false
	fa.store_buffer(bytes)
	fa.close()
	_show_toast("Saved Slot %d (%d KB)" % [slot_idx, bytes.size() / 1024])
	return true


func load_slot(slot_idx: int) -> bool:
	if sim == null or slot_idx < 1 or slot_idx > 3:
		return false
	var path := "user://saves/slot_%d.ccsv" % slot_idx
	if not FileAccess.file_exists(path):
		_show_toast("Slot %d empty." % slot_idx)
		return false
	var fa := FileAccess.open(path, FileAccess.READ)
	if fa == null:
		return false
	var bytes := fa.get_buffer(fa.get_length())
	fa.close()
	var ok: bool = sim.load_portable_bytes(bytes)
	if ok:
		_overlay_dirty = true
		_refresh_visuals()
		_update_surface_texture()
		_refresh_hud()
		_show_toast("Loaded Slot %d." % slot_idx)
	else:
		_show_toast("Invalid save file.")
	return ok


func apply_graphics_preset(preset: String) -> void:
	_current_graphics_preset = preset
	var is_deck := preset == "Steam Deck"
	if _world_env != null and _world_env.environment != null:
		_world_env.environment.ssao_enabled = not is_deck
		_world_env.environment.ssil_enabled = false
		_world_env.environment.glow_enabled = not is_deck
	if _snow_particles != null:
		_snow_particles.amount = 140 if is_deck else 380
	_show_toast("Preset: %s" % preset)


func apply_locale(locale_code: String) -> void:
	TranslationServer.set_locale(locale_code)
	_sync_sim_localization()
	if _hud_f1_btn != null: _hud_f1_btn.tooltip_text = tr("UI_OVERLAY_HEAT")
	if _hud_f2_btn != null: _hud_f2_btn.tooltip_text = tr("UI_OVERLAY_DIESEL")
	if _hud_f3_btn != null: _hud_f3_btn.tooltip_text = tr("UI_OVERLAY_SNOW")
	if _hud_f4_btn != null: _hud_f4_btn.tooltip_text = tr("UI_OVERLAY_RADAR")
	if _hud_f5_btn != null: _hud_f5_btn.tooltip_text = tr("UI_OVERLAY_DIST")
	if _hud_diplo_btn != null: _hud_diplo_btn.text = tr("UI_DIPLO_BTN")
	if _hud_milestones_btn != null: _hud_milestones_btn.text = tr("UI_MILESTONES_BTN")
	if _hud_menu_btn != null: _hud_menu_btn.text = tr("UI_MENU_BTN")
	if _hud_pause_badge != null: _hud_pause_badge.text = tr("UI_PAUSED")
	_populate_build_category_buttons()
	_refresh_hud()


func open_title_screen() -> void:
	_hud_title_open = true
	if _hud_gameplay_root != null:
		_hud_gameplay_root.visible = false
	if _hud_title_overlay != null:
		_hud_title_overlay.visible = true
	if _hud_title_panel != null:
		_hud_title_panel.visible = true
	if sim != null:
		if sim.get_speed() > 0:
			_last_active_speed = sim.get_speed()
		sim.set_speed(0)


func start_new_expedition(seed_val: int) -> void:
	_current_seed = seed_val
	_hud_title_open = false
	_hud_system_open = false
	_hud_diplo_open = false
	if _hud_gameplay_root != null:
		_hud_gameplay_root.visible = true
	if _hud_title_overlay != null:
		_hud_title_overlay.visible = false
	if _hud_title_panel != null:
		_hud_title_panel.visible = false
	if _hud_outcome_panel != null:
		_hud_outcome_panel.visible = false
	_clear_selection()
	_last_stream_chunk = Vector2i(99999, 99999)
	if sim != null:
		sim.init_m8_infinite_frontier(seed_val)
		sim.set_speed(1)
	_camera_rig.position = Vector3(3.5, 0.0, -1.5)
	_refresh_sliding_window()
	_refresh_visuals()
	_update_surface_texture()
	_refresh_hud()
	_show_toast("Expedition started (Seed %d)" % seed_val)


func start_sandbox_metropolis(seed_val: int) -> void:
	_current_seed = seed_val
	_hud_title_open = false
	_hud_system_open = false
	_hud_diplo_open = false
	if _hud_gameplay_root != null:
		_hud_gameplay_root.visible = true
	if _hud_title_overlay != null:
		_hud_title_overlay.visible = false
	if _hud_title_panel != null:
		_hud_title_panel.visible = false
	if _hud_system_panel != null:
		_hud_system_panel.visible = false
	if _hud_outcome_panel != null:
		_hud_outcome_panel.visible = false
	_clear_selection()
	_last_stream_chunk = Vector2i(99999, 99999)
	if sim != null:
		sim.init_sandbox_metropolis(seed_val)
		sim.set_speed(1)
	_camera_rig.position = Vector3(4.0, 0.0, -3.0)
	_refresh_sliding_window()
	_refresh_visuals()
	_update_surface_texture()
	_refresh_hud()
	_show_toast(tr("UI_TOAST_SANDBOX"))
