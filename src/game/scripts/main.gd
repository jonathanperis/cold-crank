extends Node3D

## Thin coordinator facade wiring Cold Crank's 6 focused controllers while preserving
## every public/internal property & method contract verified by headless gates.

const OVERLAY_MIN_X := -64
const OVERLAY_MIN_Y := -64
const OVERLAY_SIZE := 128

const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const RED := Color(0.851, 0.220, 0.161, 1.0)
const SNOW_TEXT := Color(0.863, 0.902, 0.933, 1.0)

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
		{"kind": 34, "label": "UI_BLD_BARRACKS", "cost": 35.0},
		{"kind": 35, "label": "UI_BLD_ARMORY", "cost": 20.0},
		{"kind": 36, "label": "UI_BLD_AMMO", "cost": 45.0},
		{"kind": 37, "label": "UI_BLD_DUAL", "cost": 50.0},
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
	9: "part_tank_turret",
}

var skip_auto_init: bool = false
var sim: Node = null

var world_renderer: Node = null
var urban_dressing: Node = null
var atmosphere: Node = null
var input_ctrl: Node = null
var hud_coord: Node = null
var session_ctrl: Node = null

var _last_grid_mode: int = -1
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

# Compatibility forwarding properties for headless verification gates & probe scripts.
var _pending_use_glb_rig: bool = true
var _use_glb_rig: bool:
	get: return world_renderer.use_glb_rig if world_renderer != null else _pending_use_glb_rig
	set(v):
		_pending_use_glb_rig = v
		if world_renderer != null: world_renderer.use_glb_rig = v
var _archetype_mmis: Dictionary:
	get: return world_renderer.archetype_mmis if world_renderer != null else {}
var _brutalist_mat: ShaderMaterial:
	get: return world_renderer.brutalist_mat if world_renderer != null else null
var _smoke_vfx_mat: ShaderMaterial:
	get: return world_renderer.smoke_vfx_mat if world_renderer != null else null
var _fire_vfx_mat: ShaderMaterial:
	get: return world_renderer.fire_vfx_mat if world_renderer != null else null
var _headlight_mat: ShaderMaterial:
	get: return world_renderer.headlight_mat if world_renderer != null else null
var _tracer_mmi: MultiMeshInstance3D:
	get: return world_renderer.tracer_mmi if world_renderer != null else null
var _pbr_textures_loaded: int:
	get: return world_renderer.pbr_textures_loaded if world_renderer != null else 0
var _win_origin_x: int:
	get: return world_renderer.win_origin_x if world_renderer != null else -64
var _win_origin_y: int:
	get: return world_renderer.win_origin_y if world_renderer != null else -64
var _debug_ffi_uploads: int:
	get: return world_renderer.debug_ffi_uploads if world_renderer != null else 0
	set(v):
		if world_renderer != null: world_renderer.debug_ffi_uploads = v
var _audio: Node:
	get: return atmosphere.audio if atmosphere != null else null
var _citizen_sim_time: float:
	get: return atmosphere.citizen_sim_time if atmosphere != null else 0.0
var _snow_particles: CPUParticles3D:
	get: return atmosphere.snow_particles if atmosphere != null else null
var _day_blend: float:
	get: return atmosphere.day_blend if atmosphere != null else 1.0
	set(v):
		if atmosphere != null:
			atmosphere.day_blend = v
			atmosphere.force_material_refresh()
var _hud_system_open: bool:
	get: return hud_coord.system_open if hud_coord != null else false
var _hud_title_open: bool:
	get: return hud_coord.title_open if hud_coord != null else false
var _hud_gameplay_root: Control:
	get: return hud_coord.gameplay_root if hud_coord != null else null


func _ready() -> void:
	TranslationServer.set_locale("en")
	urban_dressing = load("res://scripts/controllers/urban_dressing.gd").new()
	urban_dressing.name = "UrbanDressing"; add_child(urban_dressing)
	world_renderer = load("res://scripts/controllers/world_renderer.gd").new()
	world_renderer.name = "WorldRenderer"; add_child(world_renderer)
	atmosphere = load("res://scripts/controllers/atmosphere_director.gd").new()
	atmosphere.name = "AtmosphereDirector"; add_child(atmosphere)
	input_ctrl = load("res://scripts/controllers/input_controller.gd").new()
	input_ctrl.name = "InputController"; add_child(input_ctrl)
	hud_coord = load("res://scripts/controllers/hud_coordinator.gd").new()
	hud_coord.name = "HudCoordinator"; add_child(hud_coord)
	session_ctrl = load("res://scripts/controllers/session_persistence.gd").new()
	session_ctrl.name = "SessionPersistence"; add_child(session_ctrl)

	session_ctrl.setup(self)
	input_ctrl.setup(self, BUILD_CATEGORIES)
	world_renderer.use_glb_rig = _pending_use_glb_rig
	world_renderer.setup(self)
	atmosphere.setup(self)
	hud_coord.setup(self)

	if not skip_auto_init:
		if not session_ctrl.create_sim_bridge():
			return
		if DisplayServer.get_name() != "headless":
			session_ctrl.load_settings()
		var uargs := OS.get_cmdline_user_args()
		if uargs.has("--sandbox"):
			sim.init_sandbox_metropolis(session_ctrl.current_seed)
			_camera_rig.position = Vector3(4.0, 0.0, -3.0)
		else:
			sim.init_m8_infinite_frontier(session_ctrl.current_seed)
			_camera_rig.position = Vector3(3.5, 0.0, -1.5)
			if DisplayServer.get_name() != "headless" and not uargs.has("--direct"):
				session_ctrl.open_title_screen()
		world_renderer.refresh_sliding_window()
		world_renderer.refresh_visuals()
		world_renderer.update_surface_texture(true)
		hud_coord.refresh_hud()


var _fault_poll_timer: float = 0.0
var _fault_shown: bool = false

func _process(delta: float) -> void:
	if sim == null:
		return
	if _fault_shown or (session_ctrl != null and session_ctrl.faulted):
		return
	_fault_poll_timer += delta
	if _fault_poll_timer >= 1.0:
		_fault_poll_timer = 0.0
		if sim.has_method("is_faulted") and sim.is_faulted():
			_fault_shown = true
			if session_ctrl != null:
				session_ctrl.faulted = true
			if input_ctrl != null:
				input_ctrl.cancel_drag_and_box()
			if hud_coord != null:
				hud_coord.request_confirm(tr("UI_ERR_NATIVE_FAULT"), func(): get_tree().reload_current_scene(), false)
			return
	sim.step_real_time(delta)
	world_renderer.refresh_sliding_window()
	world_renderer.refresh_visuals()

	world_renderer.surface_timer += delta
	if world_renderer.surface_timer >= 0.35:
		world_renderer.surface_timer = 0.0
		world_renderer.update_surface_texture()

	if input_ctrl.overlay_mode != 0:
		if sim.get_speed() > 0 or world_renderer.overlay_dirty:
			world_renderer.overlay_timer += delta
			if world_renderer.overlay_dirty or world_renderer.overlay_timer >= 0.25:
				world_renderer.overlay_timer = 0.0
				world_renderer.overlay_dirty = false
				world_renderer.update_overlay_texture(input_ctrl.overlay_mode)

	atmosphere.update_lighting_and_atmosphere(delta, hud_coord.alert_pulse_t)
	atmosphere.update_audio_and_fire_lights(delta)
	if sim.get_speed() > 0:
		world_renderer.update_combat_tracers(delta)
	input_ctrl.update_selection_ring_and_follow(delta)
	var gmat := _ground_mesh.material_override as ShaderMaterial
	if gmat != null:
		var want_grid: int = 1 if input_ctrl.build_mode else 0
		if want_grid != _last_grid_mode:
			_last_grid_mode = want_grid
			gmat.set_shader_parameter("build_grid_alpha", 0.24 if want_grid == 1 else 0.0)
	world_renderer.update_ghost_preview()
	hud_coord.tick_hud(delta)
	session_ctrl.tick_autosave(delta)
	sim.tick_platform_callbacks()


func _exit_tree() -> void:
	UiFonts.clear_cache()
	HudAtlas.clear_cache()


func _input(event: InputEvent) -> void:
	if input_ctrl != null:
		input_ctrl.handle_input(event)


func _unhandled_input(event: InputEvent) -> void:
	if input_ctrl != null:
		input_ctrl.handle_unhandled_input(event)


# Forwarding API for headless verification gates & external callers.
func _create_sim_bridge() -> void: session_ctrl.create_sim_bridge()
func _refresh_visuals() -> void: world_renderer.refresh_visuals()
func _refresh_sliding_window() -> void: world_renderer.refresh_sliding_window()
func _update_surface_texture(force: bool = false) -> void: world_renderer.update_surface_texture(force)
func _refresh_hud() -> void: hud_coord.refresh_hud()
func _toggle_system_menu() -> void: session_ctrl.toggle_system_menu()
func save_slot(slot_idx: int) -> bool: return session_ctrl.save_slot(slot_idx)
func load_slot(slot_idx: int) -> bool: return session_ctrl.load_slot(slot_idx)
func apply_graphics_preset(preset: String) -> void: atmosphere.apply_graphics_preset(preset)
func apply_locale(locale_code: String) -> void: hud_coord.apply_locale(locale_code)
func open_title_screen() -> void: session_ctrl.open_title_screen()
func start_expedition_first_whiteout(seed_val: int, difficulty: int = 0) -> void: session_ctrl.start_expedition_first_whiteout(seed_val, difficulty)
func start_new_expedition(seed_val: int) -> void: session_ctrl.start_new_expedition(seed_val)
func start_sandbox_metropolis(seed_val: int) -> void: session_ctrl.start_sandbox_metropolis(seed_val)
