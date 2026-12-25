extends SceneTree

# Reusable Godot 4 Metal 4.0 connected-assembly studio renderer for asset connection review.
# Usage:
#   godot --path src/game --rendering-driver metal --script ../../tools/assets/render_asset_connected.gd -- <spec_json_path> <out_png_path>

var _spec_path: String = ""
var _out_path: String = ""
var _cam: Camera3D = null
var _cameras: Array = []
var _shots: Array[Image] = []
var _frame: int = 0
var _shot_idx: int = 0
var _instance_count: int = 0
var _panel_w: int = 960
var _panel_h: int = 540
var _single_shot: bool = false


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2:
		printerr("ASSET_CONNECTED_FAIL: usage -- <spec_json_path> <out_png_path>")
		quit(1)
		return
	_spec_path = args[0]
	_out_path = args[1]

	var f := FileAccess.open(_spec_path, FileAccess.READ)
	if f == null:
		printerr("ASSET_CONNECTED_FAIL: cannot open spec ", _spec_path)
		quit(1)
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		printerr("ASSET_CONNECTED_FAIL: invalid JSON dict in ", _spec_path)
		quit(1)
		return
	var spec: Dictionary = parsed

	_cameras = spec.get("cameras", [])
	var instances: Array = spec.get("instances", [])
	if _cameras.is_empty() or instances.is_empty():
		printerr("ASSET_CONNECTED_FAIL: spec must contain non-empty 'cameras' and 'instances'")
		quit(1)
		return

	_single_shot = _cameras.size() == 1
	_panel_w = 1920 if _single_shot else 960
	_panel_h = 1080 if _single_shot else 540

	DisplayServer.window_set_size(Vector2i(_panel_w, _panel_h))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	root.size = Vector2i(_panel_w, _panel_h)
	root.msaa_3d = Viewport.MSAA_4X
	root.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	root.use_debanding = true
	root.anisotropic_filtering_level = Viewport.ANISOTROPY_16X

	var scene_root := Node3D.new()
	scene_root.name = "ConnectedRoot"
	root.add_child(scene_root)

	# Neutral matte arctic studio environment matching render_asset_turntable.gd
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

	var key := DirectionalLight3D.new()
	key.light_color = Color(0.98, 0.96, 0.93, 1.0)
	key.light_energy = 0.96
	key.shadow_enabled = true
	key.shadow_opacity = 0.50
	key.shadow_blur = 2.0
	key.directional_shadow_max_distance = 50.0
	key.rotation_degrees = Vector3(-42.0, 34.0, 0.0)
	scene_root.add_child(key)

	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.72, 0.82, 0.95, 1.0)
	fill.light_energy = 0.38
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-28.0, -142.0, 0.0)
	scene_root.add_child(fill)

	# Preload shared 2K PBR textures once
	var shared_tex := {}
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
			shared_tex[p] = t
		else:
			ok_all = false
	var snow_tex: Texture2D = load("res://assets/textures/brutalist_snow_detail.png") if ResourceLoader.exists("res://assets/textures/brutalist_snow_detail.png") else null
	var glass_nrm_tex: Texture2D = load("res://assets/textures/brutalist_glass_normal.png") if ResourceLoader.exists("res://assets/textures/brutalist_glass_normal.png") else null
	var sh_brut := load("res://shaders/brutalist_pbr.gdshader") as Shader
	var sh_cit := load("res://shaders/citizens_animated.gdshader") as Shader

	# Cache mesh per stem & compute combined bounds for studio floor sizing
	var mesh_cache := {}
	var min_pt := Vector3(1e9, 1e9, 1e9)
	var max_pt := Vector3(-1e9, -1e9, -1e9)

	for i in range(instances.size()):
		var entry: Dictionary = instances[i]
		var stem: String = str(entry.get("stem", ""))
		if stem.is_empty():
			printerr("ASSET_CONNECTED_FAIL: missing 'stem' on instance ", i)
			quit(1)
			return
		var am: ArrayMesh = mesh_cache.get(stem, null)
		if am == null:
			var mesh_path := "res://assets/meshes/%s.glb" % stem
			var ps := load(mesh_path) as PackedScene
			if ps == null:
				printerr("ASSET_CONNECTED_FAIL: cannot load ", mesh_path)
				quit(1)
				return
			var glb_inst := ps.instantiate()
			var mis := glb_inst.find_children("*", "MeshInstance3D", true, false)
			if mis.is_empty():
				glb_inst.free()
				printerr("ASSET_CONNECTED_FAIL: no MeshInstance3D in ", mesh_path)
				quit(1)
				return
			var src_mesh := (mis[0] as MeshInstance3D).mesh as ArrayMesh
			if src_mesh == null:
				glb_inst.free()
				printerr("ASSET_CONNECTED_FAIL: invalid ArrayMesh in ", mesh_path)
				quit(1)
				return
			am = src_mesh.duplicate() as ArrayMesh
			glb_inst.free()

			var is_cit := stem.begins_with("cit_")
			var mat := ShaderMaterial.new()
			mat.shader = sh_cit if is_cit else sh_brut
			if not is_cit:
				for p in shared_tex.keys():
					mat.set_shader_parameter(p, shared_tex[p])
				mat.set_shader_parameter("has_pbr_maps", 1.0 if ok_all else 0.0)
				if snow_tex != null:
					mat.set_shader_parameter("snow_detail_tex", snow_tex)
					mat.set_shader_parameter("has_snow_detail", 1.0)
				if glass_nrm_tex != null:
					mat.set_shader_parameter("glass_normal_tex", glass_nrm_tex)
					mat.set_shader_parameter("has_glass_normal", 1.0)
				mat.set_shader_parameter("day_blend", 0.85)
				mat.set_shader_parameter("snow_intensity", 0.72)
				if stem == "bld_greenhouse":
					mat.set_shader_parameter("greenhouse_glow", 1.0)
				if stem == "bld_hospital":
					mat.set_shader_parameter("hospital_roof_fix", 1.0)
			else:
				mat.set_shader_parameter("sim_time", 0.0)
				mat.set_shader_parameter("blizzard_wind", 0.0)
				if stem == "cit_soldier" or stem == "cit_militia":
					mat.set_shader_parameter("arm_swing_scale", 0.0)

			if am.get_surface_count() > 0:
				var sm := am.surface_get_material(0) as StandardMaterial3D
				if sm != null and sm.albedo_texture != null:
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
			mesh_cache[stem] = am

		var pos_arr: Array = entry.get("pos", [0.0, 0.0, 0.0])
		var pos := Vector3(float(pos_arr[0]), float(pos_arr[1]), float(pos_arr[2]))
		var rot_deg := float(entry.get("rot_deg", 0.0))
		var sc_arr: Array = entry.get("scale", [1.0, 1.0, 1.0])
		var sc := Vector3(float(sc_arr[0]), float(sc_arr[1]), float(sc_arr[2]))
		var cust_arr: Array = entry.get("custom", [0.0, 0.0, 0.5, 1.0])
		var custom_col := Color(float(cust_arr[0]), float(cust_arr[1]), float(cust_arr[2]), float(cust_arr[3]))

		var basis := Basis.from_euler(Vector3(0.0, deg_to_rad(rot_deg), 0.0)).scaled(sc)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = false
		mm.use_custom_data = true
		mm.instance_count = 1
		mm.mesh = am
		mm.set_instance_transform(0, Transform3D(basis, pos))
		mm.set_instance_custom_data(0, custom_col)

		var mmi := MultiMeshInstance3D.new()
		mmi.name = "Inst_%d_%s" % [i, stem]
		mmi.multimesh = mm
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		scene_root.add_child(mmi)

		var aabb := am.get_aabb()
		var local_corners := [
			aabb.position,
			aabb.position + Vector3(aabb.size.x, 0, 0),
			aabb.position + Vector3(0, aabb.size.y, 0),
			aabb.position + Vector3(0, 0, aabb.size.z),
			aabb.position + Vector3(aabb.size.x, aabb.size.y, 0),
			aabb.position + Vector3(aabb.size.x, 0, aabb.size.z),
			aabb.position + Vector3(0, aabb.size.y, aabb.size.z),
			aabb.position + aabb.size,
		]
		for c in local_corners:
			var wc: Vector3 = pos + basis * c
			min_pt = Vector3(minf(min_pt.x, wc.x), minf(min_pt.y, wc.y), minf(min_pt.z, wc.z))
			max_pt = Vector3(maxf(max_pt.x, wc.x), maxf(max_pt.y, wc.y), maxf(max_pt.z, wc.z))
		_instance_count += 1

	var center := (min_pt + max_pt) * 0.5
	var scene_radius := maxf(2.0, (max_pt - min_pt).length() * 0.5)

	# Wide matte neutral studio snow floor (#C8D3DC feel) at Y = 0.0
	var floor_mi := MeshInstance3D.new()
	var f_plane := PlaneMesh.new()
	var f_size := maxf(80.0, scene_radius * 12.0)
	f_plane.size = Vector2(f_size, f_size)
	var f_mat := StandardMaterial3D.new()
	f_mat.albedo_color = Color(0.54, 0.60, 0.66, 1.0)
	f_mat.roughness = 0.96
	f_mat.metallic = 0.0
	f_plane.material = f_mat
	floor_mi.mesh = f_plane
	floor_mi.position = Vector3(center.x, 0.0, center.z)
	scene_root.add_child(floor_mi)

	_cam = Camera3D.new()
	_cam.near = 0.05
	_cam.far = maxf(200.0, scene_radius * 30.0)
	_cam.current = true
	scene_root.add_child(_cam)
	_place_camera(0)


func _place_camera(idx: int) -> void:
	var c: Dictionary = _cameras[idx]
	var p: Array = c.get("pos", [0.0, 5.0, 10.0])
	var t: Array = c.get("target", [0.0, 1.0, 0.0])
	_cam.fov = float(c.get("fov", 34.0))
	_cam.look_at_from_position(
		Vector3(float(p[0]), float(p[1]), float(p[2])),
		Vector3(float(t[0]), float(t[1]), float(t[2])),
		Vector3.UP
	)


func _draw_divider(img: Image) -> void:
	var div_col := Color(0.416, 0.478, 0.533, 1.0) # #6A7A88
	var w := img.get_width()
	var h := img.get_height()
	for x in range(w):
		img.set_pixel(x, _panel_h - 1, div_col)
		img.set_pixel(x, _panel_h, div_col)
	for y in range(h):
		img.set_pixel(_panel_w - 1, y, div_col)
		img.set_pixel(_panel_w, y, div_col)


func _process(_delta: float) -> bool:
	_frame += 1
	var settle := 8 if _shot_idx == 0 else 5
	if _frame >= settle:
		var shot := root.get_texture().get_image()
		if shot.get_width() != _panel_w or shot.get_height() != _panel_h:
			shot.resize(_panel_w, _panel_h, Image.INTERPOLATE_BILINEAR)
		if shot.get_format() != Image.FORMAT_RGBA8:
			shot.convert(Image.FORMAT_RGBA8)
		_shots.append(shot)
		_shot_idx += 1
		_frame = 0
		if _shot_idx < _cameras.size() and not _single_shot:
			_place_camera(_shot_idx)
		else:
			var out_img: Image
			if _single_shot:
				out_img = _shots[0]
			else:
				out_img = Image.create(_panel_w * 2, _panel_h * 2, false, Image.FORMAT_RGBA8)
				out_img.blit_rect(_shots[0], Rect2i(0, 0, _panel_w, _panel_h), Vector2i(0, 0))
				if _shots.size() > 1:
					out_img.blit_rect(_shots[1], Rect2i(0, 0, _panel_w, _panel_h), Vector2i(_panel_w, 0))
				if _shots.size() > 2:
					out_img.blit_rect(_shots[2], Rect2i(0, 0, _panel_w, _panel_h), Vector2i(0, _panel_h))
				if _shots.size() > 3:
					out_img.blit_rect(_shots[3], Rect2i(0, 0, _panel_w, _panel_h), Vector2i(_panel_w, _panel_h))
				_draw_divider(out_img)
			var abs_out := ProjectSettings.globalize_path("res://").path_join(_out_path).simplify_path() if not _out_path.is_absolute_path() else _out_path
			DirAccess.make_dir_recursive_absolute(abs_out.get_base_dir())
			var err := out_img.save_png(abs_out)
			if err != OK:
				printerr("ASSET_CONNECTED_FAIL: save_png err=", err, " path=", abs_out)
				quit(1)
				return true
			print("ASSET_CONNECTED_OK count=%d out=%s" % [_instance_count, abs_out])
			quit(0)
			return true
	return false
