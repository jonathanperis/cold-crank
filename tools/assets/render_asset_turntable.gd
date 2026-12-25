extends SceneTree

# Reusable Godot 4 Metal 4.0 4-angle studio turntable renderer for per-asset review.
# Usage:
#   godot --path src/game --rendering-driver metal --script ../../tools/assets/render_asset_turntable.gd -- <stem> <out_png_path> [yaw_deg]

var _stem: String = "bld_boiler"
var _out_path: String = "../../docs/assets/bld_boiler/current_real_3d.png"
var _base_yaw_deg: float = 0.0

var _cam: Camera3D = null
var _center: Vector3 = Vector3.ZERO
var _half_size: Vector3 = Vector3.ONE
var _radius: float = 2.5
var _shots: Array[Image] = []
var _frame: int = 0
var _shot_idx: int = 0
var _tris: int = 0
var _aabb_str: String = ""
var _baked_pbr: bool = false
var _mesh_inst: MeshInstance3D = null

const PANEL_W := 960
const PANEL_H := 540
const ANGLES := [
	# [label, yaw_offset_deg, elev_deg, dist_mult]
	["FRONT", 0.0, 10.0, 2.70],
	["SIDE", 90.0, 10.0, 2.70],
	["BACK", 180.0, 10.0, 2.70],
	["3/4 HERO", 38.0, 30.0, 3.42],
]


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() >= 1:
		_stem = args[0]
	if args.size() >= 2:
		_out_path = args[1]
	if args.size() >= 3:
		_base_yaw_deg = float(args[2])

	DisplayServer.window_set_size(Vector2i(PANEL_W, PANEL_H))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	root.size = Vector2i(PANEL_W, PANEL_H)
	root.msaa_3d = Viewport.MSAA_4X
	root.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	root.use_debanding = true
	root.anisotropic_filtering_level = Viewport.ANISOTROPY_16X

	var scene_root := Node3D.new()
	scene_root.name = "TurntableRoot"
	root.add_child(scene_root)

	# Neutral matte light-slate studio environment matching concept turnaround lighting
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.76, 0.82, 0.88, 1.0)
	sky_mat.sky_horizon_color = Color(0.84, 0.88, 0.92, 1.0)
	sky_mat.ground_bottom_color = Color(0.68, 0.74, 0.80, 1.0)
	sky_mat.ground_horizon_color = Color(0.80, 0.85, 0.89, 1.0)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.process_mode = Sky.PROCESS_MODE_REALTIME
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.46, 0.53, 0.60, 1.0)
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.85
	env.ambient_light_energy = 0.36
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.90
	env.ssao_enabled = false
	env.ssil_enabled = false
	env.glow_enabled = false
	env.fog_enabled = false
	var we := WorldEnvironment.new()
	we.environment = env
	scene_root.add_child(we)

	# Balanced key + cool rim fill
	var key := DirectionalLight3D.new()
	key.light_color = Color(0.98, 0.96, 0.93, 1.0)
	key.light_energy = 0.96
	key.shadow_enabled = true
	key.shadow_opacity = 0.50
	key.shadow_blur = 2.0
	key.rotation_degrees = Vector3(-42.0, 34.0, 0.0)
	scene_root.add_child(key)

	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.72, 0.82, 0.95, 1.0)
	fill.light_energy = 0.38
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-28.0, -142.0, 0.0)
	scene_root.add_child(fill)

	# Load real GLB asset (either archetype stem in res://assets/meshes/ or direct absolute .glb path)
	var glb_inst: Node = null
	var mesh_path := ""
	if _stem.is_absolute_path() and _stem.ends_with(".glb"):
		mesh_path = _stem
		var gltf_doc := GLTFDocument.new()
		var gltf_state := GLTFState.new()
		var err_g := gltf_doc.append_from_file(mesh_path, gltf_state)
		if err_g != OK:
			printerr("ASSET_TURNTABLE_FAIL: GLTFDocument err=", err_g, " path=", mesh_path)
			quit(1)
			return
		glb_inst = gltf_doc.generate_scene(gltf_state)
		_stem = _stem.get_file().get_basename()
	else:
		mesh_path = "res://assets/meshes/%s.glb" % _stem
		var ps := load(mesh_path) as PackedScene
		if ps == null:
			printerr("ASSET_TURNTABLE_FAIL: cannot load ", mesh_path)
			quit(1)
			return
		glb_inst = ps.instantiate()
	var mis := glb_inst.find_children("*", "MeshInstance3D", true, false)
	if mis.is_empty():
		glb_inst.free()
		printerr("ASSET_TURNTABLE_FAIL: no MeshInstance3D in ", mesh_path)
		quit(1)
		return
	var src_mesh := (mis[0] as MeshInstance3D).mesh as ArrayMesh
	if src_mesh == null:
		glb_inst.free()
		printerr("ASSET_TURNTABLE_FAIL: invalid ArrayMesh in ", mesh_path)
		quit(1)
		return
	var am := src_mesh.duplicate() as ArrayMesh
	glb_inst.free()

	_tris = am.get_faces().size() / 3
	var aabb := am.get_aabb()
	_center = aabb.position + aabb.size * 0.5
	_half_size = aabb.size * 0.5
	_radius = maxf(0.4, aabb.size.length() * 0.5)
	_aabb_str = "pos=(%.3f,%.3f,%.3f) size=(%.3f,%.3f,%.3f)" % [
		aabb.position.x, aabb.position.y, aabb.position.z,
		aabb.size.x, aabb.size.y, aabb.size.z,
	]

	# Bind EXACT live runtime shader & 9 shared 2K PBR maps + baked PBR maps
	var is_cit := _stem.begins_with("cit_")
	var sh_path := "res://shaders/citizens_animated.gdshader" if is_cit else "res://shaders/brutalist_pbr.gdshader"
	var sh := load(sh_path) as Shader
	var mat := ShaderMaterial.new()
	mat.shader = sh
	if not is_cit:
		var tex_map := {
			"concrete_detail_tex": "res://assets/textures/brutalist_concrete_detail.png",
			"concrete_normal_tex": "res://assets/textures/brutalist_concrete_normal.png",
			"steel_detail_tex": "res://assets/textures/brutalist_steel_detail.png",
			"steel_normal_tex": "res://assets/textures/brutalist_steel_normal.png",
			"glass_detail_tex": "res://assets/textures/brutalist_glass_detail.png",
		}
		var ok_all := true
		for p in tex_map.keys():
			var t := load(tex_map[p]) as Texture2D
			if t != null:
				mat.set_shader_parameter(p, t)
			else:
				ok_all = false
		mat.set_shader_parameter("has_pbr_maps", 1.0 if ok_all else 0.0)
		if ResourceLoader.exists("res://assets/textures/brutalist_snow_detail.png"):
			mat.set_shader_parameter("snow_detail_tex", load("res://assets/textures/brutalist_snow_detail.png"))
			mat.set_shader_parameter("has_snow_detail", 1.0)
		if ResourceLoader.exists("res://assets/textures/brutalist_glass_normal.png"):
			mat.set_shader_parameter("glass_normal_tex", load("res://assets/textures/brutalist_glass_normal.png"))
			mat.set_shader_parameter("has_glass_normal", 1.0)
		mat.set_shader_parameter("day_blend", 0.85)
		mat.set_shader_parameter("snow_intensity", 0.72)
		if _stem == "bld_greenhouse":
			mat.set_shader_parameter("greenhouse_glow", 1.0)
		if _stem == "bld_hospital":
			mat.set_shader_parameter("hospital_roof_fix", 1.0)
	else:
		mat.set_shader_parameter("sim_time", 0.0)
		mat.set_shader_parameter("blizzard_wind", 0.0)

	if am.get_surface_count() > 0:
		var sm := am.surface_get_material(0) as StandardMaterial3D
		if sm != null and sm.albedo_texture != null:
			_baked_pbr = true
			mat.set_shader_parameter("use_baked_pbr", 1.0)
			mat.set_shader_parameter("baked_albedo_tex", sm.albedo_texture)
			if sm.normal_texture != null:
				mat.set_shader_parameter("baked_normal_tex", sm.normal_texture)
				mat.set_shader_parameter("has_baked_normal", 1.0)
			if not is_cit and sm.roughness_texture != null:
				mat.set_shader_parameter("baked_orm_tex", sm.roughness_texture)
				mat.set_shader_parameter("has_baked_orm", 1.0)
			if not is_cit and (sm.resource_name.begins_with("StudioHero_") or sm.emission_texture != null):
				mat.set_shader_parameter("studio_hero_pbr", 1.0)
				if sm.emission_texture != null:
					mat.set_shader_parameter("baked_emission_tex", sm.emission_texture)
					mat.set_shader_parameter("has_baked_emission", 1.0)

	for s in range(am.get_surface_count()):
		am.surface_set_material(s, mat)

	_mesh_inst = MeshInstance3D.new()
	_mesh_inst.mesh = am
	scene_root.add_child(_mesh_inst)

	# Wrap in single-instance MultiMesh so INSTANCE_CUSTOM behaves identically to live game!
	_mesh_inst.visible = false
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = false
	mm.use_custom_data = true
	mm.instance_count = 1
	mm.mesh = am
	mm.set_instance_transform(0, Transform3D(Basis.IDENTITY, Vector3.ZERO))
	mm.set_instance_custom_data(0, Color(0.0, 0.0, 0.5, 1.0))
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "AssetMultiMesh"
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	scene_root.add_child(mmi)

	# Clean matte neutral studio snow floor (#C8D3DC)
	var floor_mi := MeshInstance3D.new()
	var f_plane := PlaneMesh.new()
	var f_size := maxf(16.0, _radius * 12.0)
	f_plane.size = Vector2(f_size, f_size)
	var f_mat := StandardMaterial3D.new()
	f_mat.albedo_color = Color(0.54, 0.60, 0.66, 1.0)
	f_mat.roughness = 0.96
	f_mat.metallic = 0.0
	f_plane.material = f_mat
	floor_mi.mesh = f_plane
	floor_mi.position = Vector3(_center.x, aabb.position.y, _center.z)
	scene_root.add_child(floor_mi)

	_cam = Camera3D.new()
	_cam.fov = 34.0
	_cam.near = 0.05
	_cam.far = maxf(120.0, _radius * 30.0)
	_cam.current = true
	scene_root.add_child(_cam)
	_place_camera(0)


func _place_camera(idx: int) -> void:
	var spec: Array = ANGLES[idx]
	var yaw := deg_to_rad(_base_yaw_deg + float(spec[1]))
	var elev := deg_to_rad(float(spec[2]))
	var dist := _radius * float(spec[3])
	var view_depth := absf(sin(yaw)) * _half_size.x + absf(cos(yaw)) * _half_size.z
	if float(spec[2]) < 25.0:
		dist = maxf(dist, view_depth + _radius * 2.75)
	if _half_size.y > maxf(_half_size.x, _half_size.z):
		var v_need := _half_size.y / tan(deg_to_rad(_cam.fov * 0.5)) * (1.28 if float(spec[2]) < 25.0 else 1.38) + view_depth
		dist = maxf(dist, v_need)
	var horiz := cos(elev) * dist
	var target := _center
	if float(spec[2]) >= 25.0:
		target.y -= _radius * 0.065
	var pos := target + Vector3(sin(yaw) * horiz, sin(elev) * dist, cos(yaw) * horiz)
	_cam.look_at_from_position(pos, target, Vector3.UP)


func _draw_divider(img: Image) -> void:
	var div_col := Color(0.416, 0.478, 0.533, 1.0) # #6A7A88
	var w := img.get_width()
	var h := img.get_height()
	for x in range(w):
		img.set_pixel(x, PANEL_H - 1, div_col)
		img.set_pixel(x, PANEL_H, div_col)
	for y in range(h):
		img.set_pixel(PANEL_W - 1, y, div_col)
		img.set_pixel(PANEL_W, y, div_col)


func _process(_delta: float) -> bool:
	_frame += 1
	# Wait 6 frames per angle for Metal shader compilation / shadow map warm-up
	var settle := 8 if _shot_idx == 0 else 5
	if _frame >= settle:
		var shot := root.get_texture().get_image()
		if shot.get_width() != PANEL_W or shot.get_height() != PANEL_H:
			shot.resize(PANEL_W, PANEL_H, Image.INTERPOLATE_BILINEAR)
		if shot.get_format() != Image.FORMAT_RGBA8:
			shot.convert(Image.FORMAT_RGBA8)
		_shots.append(shot)
		_shot_idx += 1
		_frame = 0
		if _shot_idx < ANGLES.size():
			_place_camera(_shot_idx)
		else:
			var sheet := Image.create(PANEL_W * 2, PANEL_H * 2, false, Image.FORMAT_RGBA8)
			sheet.blit_rect(_shots[0], Rect2i(0, 0, PANEL_W, PANEL_H), Vector2i(0, 0))
			sheet.blit_rect(_shots[1], Rect2i(0, 0, PANEL_W, PANEL_H), Vector2i(PANEL_W, 0))
			sheet.blit_rect(_shots[2], Rect2i(0, 0, PANEL_W, PANEL_H), Vector2i(0, PANEL_H))
			sheet.blit_rect(_shots[3], Rect2i(0, 0, PANEL_W, PANEL_H), Vector2i(PANEL_W, PANEL_H))
			_draw_divider(sheet)
			var abs_out := ProjectSettings.globalize_path("res://").path_join(_out_path).simplify_path() if not _out_path.is_absolute_path() else _out_path
			DirAccess.make_dir_recursive_absolute(abs_out.get_base_dir())
			var err := sheet.save_png(abs_out)
			if err != OK:
				printerr("ASSET_TURNTABLE_FAIL: save_png err=", err, " path=", abs_out)
				quit(1)
				return true
			print("ASSET_TURNTABLE_OK stem=%s tris=%d baked_pbr=%s aabb=[%s] out=%s" % [_stem, _tris, str(_baked_pbr), _aabb_str, abs_out])
			quit(0)
			return true
	return false
