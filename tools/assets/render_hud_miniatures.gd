extends SceneTree

# Renders all 25 buildable Cold Crank GLBs into crisp 128x128 transparent RGBA studio miniatures
# for the bottom build dock sockets (res://assets/ui/ico_bld_<kind>.png).
# Usage:
#   godot --path src/game --rendering-driver metal --script ../../tools/assets/render_hud_miniatures.gd

const TARGET_SIZE := 128
const VP_SIZE := 256
const OUT_DIR := "res://assets/ui/"

const ASSETS := [
	[1, "bld_boiler", 38.0, 28.0],
	[2, "bld_housing", 38.0, 26.0],
	[3, "bld_refinery", 38.0, 28.0],
	[4, "bld_greenhouse", 38.0, 28.0],
	[5, "bld_hospital", 38.0, 28.0],
	[6, "bld_radar", 38.0, 24.0],
	[7, "bld_bunker", 38.0, 28.0],
	[21, "bld_oil_well", 38.0, 24.0],
	[22, "bld_pipe", 30.0, 32.0],
	[23, "bld_valve", 38.0, 28.0],
	[24, "bld_reserve_tank", 38.0, 28.0],
	[25, "bld_canteen", 38.0, 28.0],
	[26, "bld_steel_foundry", 38.0, 28.0],
	[27, "bld_snowplow_garage", 38.0, 28.0],
	[28, "bld_chemical_plant", 38.0, 26.0],
	[29, "bld_additive_refinery", 38.0, 26.0],
	[31, "bld_heated_pipe", 30.0, 32.0],
	[32, "bld_tech_school", 38.0, 28.0],
	[33, "bld_driving_center", 38.0, 28.0],
	[34, "bld_barracks", 38.0, 28.0],
	[35, "bld_militia_armory", 38.0, 28.0],
	[36, "bld_ammo_factory", 38.0, 28.0],
	[37, "bld_dual_factory", 38.0, 26.0],
	[43, "bld_train_station", 38.0, 26.0],
	[44, "bld_rail_track", 30.0, 32.0],
]

var _svp: SubViewport = null
var _stage: Node3D = null
var _cam: Camera3D = null
var _current_node: Node3D = null
var _idx: int = 0
var _started: bool = false
var _wait_frames: int = 0
var _saved: int = 0


func _init() -> void:
	DisplayServer.window_set_size(Vector2i(VP_SIZE, VP_SIZE))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)

	_svp = SubViewport.new()
	_svp.size = Vector2i(VP_SIZE, VP_SIZE)
	_svp.transparent_bg = true
	_svp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_svp.render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS
	_svp.own_world_3d = true
	_svp.msaa_3d = Viewport.MSAA_4X
	_svp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	_svp.use_debanding = true
	_svp.anisotropic_filtering_level = Viewport.ANISOTROPY_16X
	root.add_child(_svp)

	_stage = Node3D.new()
	_stage.name = "MiniStage"
	_svp.add_child(_stage)

	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.68, 0.76, 0.86, 1.0)
	env.ambient_light_energy = 0.42
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.08
	env.ssao_enabled = false
	env.ssil_enabled = false
	env.glow_enabled = false
	env.fog_enabled = false
	var we := WorldEnvironment.new()
	we.environment = env
	_stage.add_child(we)

	# Warm front key + crisp icy rim back-light + soft cool top fill
	var key := DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.94, 0.86, 1.0)
	key.light_energy = 1.25
	key.shadow_enabled = true
	key.shadow_opacity = 0.45
	key.rotation_degrees = Vector3(-40.0, 32.0, 0.0)
	_stage.add_child(key)

	var rim := DirectionalLight3D.new()
	rim.light_color = Color(0.55, 0.86, 1.0, 1.0)
	rim.light_energy = 0.85
	rim.shadow_enabled = false
	rim.rotation_degrees = Vector3(-24.0, -148.0, 0.0)
	_stage.add_child(rim)

	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.75, 0.84, 0.96, 1.0)
	fill.light_energy = 0.38
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-55.0, -60.0, 0.0)
	_stage.add_child(fill)

	_cam = Camera3D.new()
	_cam.fov = 26.0
	_cam.near = 0.05
	_cam.far = 200.0
	_cam.current = true
	_stage.add_child(_cam)


func _compute_world_aabb(node: Node) -> AABB:
	var result := AABB()
	var has_any := false
	var stack: Array[Node] = [node]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			if mi.mesh != null:
				var local_aabb := mi.mesh.get_aabb()
				var xf: Transform3D = mi.global_transform
				var corners := [
					Vector3(local_aabb.position.x, local_aabb.position.y, local_aabb.position.z),
					Vector3(local_aabb.end.x, local_aabb.position.y, local_aabb.position.z),
					Vector3(local_aabb.position.x, local_aabb.end.y, local_aabb.position.z),
					Vector3(local_aabb.end.x, local_aabb.end.y, local_aabb.position.z),
					Vector3(local_aabb.position.x, local_aabb.position.y, local_aabb.end.z),
					Vector3(local_aabb.end.x, local_aabb.position.y, local_aabb.end.z),
					Vector3(local_aabb.position.x, local_aabb.end.y, local_aabb.end.z),
					Vector3(local_aabb.end.x, local_aabb.end.y, local_aabb.end.z),
				]
				for c: Vector3 in corners:
					var wp: Vector3 = xf * c
					if not has_any:
						result = AABB(wp, Vector3.ZERO)
						has_any = true
					else:
						result = result.expand(wp)
		for ch in cur.get_children():
			stack.append(ch)
	return result


func _spawn_next() -> void:
	if _current_node != null:
		_stage.remove_child(_current_node)
		_current_node.queue_free()
		_current_node = null

	if _idx >= ASSETS.size():
		print("HUD_MINIATURES_DONE saved=%d total=%d" % [_saved, ASSETS.size()])
		quit(0)
		return

	var entry: Array = ASSETS[_idx]
	var kind: int = entry[0]
	var stem: String = entry[1]
	var yaw_deg: float = entry[2]
	var elev_deg: float = entry[3]

	var mesh_path := "res://assets/meshes/%s.glb" % stem
	var ps := load(mesh_path) as PackedScene
	if ps == null:
		printerr("HUD_MINIATURE_SKIP missing ", mesh_path)
		_idx += 1
		_spawn_next()
		return

	var holder := Node3D.new()
	var inst := ps.instantiate() as Node3D
	holder.add_child(inst)

	# Mount rotating radar dish cleanly on bld_radar az_base (SimBridgeNode.cs:3630)
	if kind == 6:
		var dish_ps := load("res://assets/meshes/part_radar_dish.glb") as PackedScene
		if dish_ps != null:
			var dish := dish_ps.instantiate() as Node3D
			dish.position = Vector3(0.0, 3.218, 0.0)
			dish.rotation_degrees = Vector3(0.0, 25.0, 0.0)
			holder.add_child(dish)

	_stage.add_child(holder)
	_current_node = holder

	var aabb := _compute_world_aabb(holder)
	var center := aabb.get_center()
	var size := aabb.size
	var radius := maxf(size.length() * 0.5, 0.5)

	var fov_rad := deg_to_rad(_cam.fov)
	var dist := (radius / sin(fov_rad * 0.5)) * 0.90
	var yaw := deg_to_rad(yaw_deg)
	var elev := deg_to_rad(elev_deg)
	var cam_dir := Vector3(sin(yaw) * cos(elev), sin(elev), cos(yaw) * cos(elev))
	_cam.global_position = center + cam_dir * dist
	_cam.look_at(center, Vector3.UP)

	_wait_frames = 4


func _save_tight_square(img: Image, out_path: String) -> bool:
	img.convert(Image.FORMAT_RGBA8)
	var w := img.get_width()
	var h := img.get_height()
	var min_x := w
	var min_y := h
	var max_x := -1
	var max_y := -1

	for y in range(h):
		for x in range(w):
			var a := img.get_pixel(x, y).a8
			if a > 8:
				if x < min_x: min_x = x
				if y < min_y: min_y = y
				if x > max_x: max_x = x
				if y > max_y: max_y = y

	if max_x < min_x or max_y < min_y:
		return false

	var bw := max_x - min_x + 1
	var bh := max_y - min_y + 1
	var side := maxi(bw, bh)
	var margin := maxi(2, int(roundf(float(side) * 0.07)))
	var sq := side + margin * 2

	var canvas := Image.create(sq, sq, false, Image.FORMAT_RGBA8)
	canvas.fill(Color(0.0, 0.0, 0.0, 0.0))
	var dst_x := (sq - bw) / 2
	var dst_y := (sq - bh) / 2
	canvas.blit_rect(img, Rect2i(min_x, min_y, bw, bh), Vector2i(dst_x, dst_y))
	canvas.resize(TARGET_SIZE, TARGET_SIZE, Image.INTERPOLATE_LANCZOS)

	var abs_out := ProjectSettings.globalize_path(out_path)
	var err := canvas.save_png(abs_out)
	return err == OK


func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_spawn_next()
		return false
	if _idx >= ASSETS.size():
		return true
	if _wait_frames > 0:
		_wait_frames -= 1
		return false

	var img := _svp.get_texture().get_image()
	var entry: Array = ASSETS[_idx]
	var kind: int = entry[0]
	var stem: String = entry[1]
	var out_path := OUT_DIR + "ico_bld_%d.png" % kind
	if img != null and _save_tight_square(img, out_path):
		_saved += 1
		print("MINI_OK kind=%d stem=%s -> %s" % [kind, stem, out_path])
	else:
		printerr("MINI_FAIL kind=%d stem=%s" % [kind, stem])

	_idx += 1
	_spawn_next()
	return false
