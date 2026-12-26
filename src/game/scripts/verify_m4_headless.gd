extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0

const EXPECTED_GLBS := [
	"bld_boiler", "bld_expedition_core", "bld_oil_well", "bld_refinery",
	"bld_pipe", "bld_heated_pipe", "bld_valve", "bld_reserve_tank",
	"bld_housing", "bld_greenhouse", "bld_canteen", "bld_steel_foundry",
	"bld_snowplow_garage", "bld_chemical_plant", "bld_additive_refinery",
	"bld_hospital", "bld_radar", "bld_tech_school", "bld_driving_center",
	"bld_bunker", "bld_barracks", "bld_militia_armory", "bld_ammo_factory",
	"bld_dual_factory", "bld_ruined",
	"veh_snowplow", "veh_halftrack", "veh_rubble_tractor", "veh_nomad_raider",
	"part_radar_dish", "part_halftrack_turret", "part_raider_turret",
	"part_pipe_segment",
	"cit_worker", "cit_engineer", "cit_driver", "cit_soldier", "cit_militia",
	"bld_train_station", "bld_rail_track", "bld_rival_outpost",
	"veh_medium_tank", "veh_trench_tank", "part_tank_turret",
	"veh_artillery", "veh_armored_train", "veh_consortium_train",
]


func _fail(msg: String) -> void:
	_failed = true
	printerr("M4_VERIFY_FAIL: " + msg)
	quit(1)


func _init() -> void:
	if not ClassDB.class_exists("ColdCrankSimBridge"):
		_fail("ColdCrankSimBridge missing from ClassDB.")
		return

	var packed := load("res://scenes/main.tscn") as PackedScene
	if packed == null:
		_fail("Could not load res://scenes/main.tscn.")
		return
	_scene = packed.instantiate()
	_scene.skip_auto_init = false
	root.add_child(_scene)


func _process(_delta: float) -> bool:
	if _failed or _scene == null:
		return true
	if _frame_step == 0:
		_frame_step = 1
		return false

	# 1. Automated Asset Gate: all 47 runtime .glb files exist, load, have ARRAY_COLOR, obey tri & pivot budgets
	var total_tris := 0
	for stem in EXPECTED_GLBS:
		var path := "res://assets/meshes/%s.glb" % stem
		var ps := load(path) as PackedScene
		if ps == null:
			_fail("Missing/unloadable GLB: " + path)
			return true
		var inst := ps.instantiate()
		var mis := inst.find_children("*", "MeshInstance3D", true, false)
		if mis.is_empty():
			inst.free()
			_fail("No MeshInstance3D inside " + path)
			return true
		var am := (mis[0] as MeshInstance3D).mesh as ArrayMesh
		if am == null or am.get_surface_count() == 0:
			inst.free()
			_fail("Invalid ArrayMesh in " + path)
			return true
		var fmt := am.surface_get_format(0)
		if (fmt & Mesh.ARRAY_FORMAT_COLOR) == 0:
			inst.free()
			_fail("GLB missing ARRAY_FORMAT_COLOR: " + path)
			return true
		if (fmt & Mesh.ARRAY_FORMAT_TEX_UV) == 0:
			inst.free()
			_fail("GLB missing ARRAY_FORMAT_TEX_UV (UV0): " + path)
			return true
		if (fmt & Mesh.ARRAY_FORMAT_TEX_UV2) == 0:
			inst.free()
			_fail("GLB missing ARRAY_FORMAT_TEX_UV2 (UV2): " + path)
			return true
		var mat0 := am.surface_get_material(0) as StandardMaterial3D
		if mat0 == null or mat0.albedo_texture == null:
			inst.free()
			_fail("GLB missing embedded albedo_texture: " + path)
			return true
		var tris := am.get_faces().size() / 3
		total_tris += tris
		var max_tris := 28000 if stem.begins_with("bld_") else (22000 if stem.begins_with("veh_") else (9000 if stem.begins_with("cit_") else 8000))
		if tris <= 0 or tris > max_tris:
			inst.free()
			_fail("GLB tri budget violated for %s: tris=%d max=%d" % [stem, tris, max_tris])
			return true
		if not stem.begins_with("part_"):
			var aabb := am.get_aabb()
			if aabb.position.y < -0.25 or aabb.position.y > 0.35:
				inst.free()
				_fail("GLB pivot not grounded for %s: aabb.position.y=%.3f" % [stem, aabb.position.y])
				return true
		inst.free()
	print("PASS m4_asset_gate glbs=%d total_tris=%d channels=COLOR+UV+UV2" % [EXPECTED_GLBS.size(), total_tris])

	# 2. Verify ArchetypeMeshRig active instances & articulated parts (Radar dish rotation, Pipes, Half-Track Turret)
	var sim: Node = _scene.sim
	if sim == null or _scene._archetype_mmis.size() < 34:
		_fail("ArchetypeMeshRig missing expected MultiMeshInstance3Ds (got %d)." % _scene._archetype_mmis.size())
		return true
	var pipe_buf: PackedFloat32Array = sim.get_articulated_multimesh_buffer(4)
	var dish_buf_0: PackedFloat32Array = sim.get_articulated_multimesh_buffer(1)
	var turret_buf: PackedFloat32Array = sim.get_articulated_multimesh_buffer(2)
	if pipe_buf.size() < 16 * 5 or dish_buf_0.size() < 16 or turret_buf.size() < 16:
		_fail("Expected active articulated buffers: pipes=%d dish=%d turret=%d" % [pipe_buf.size()/16, dish_buf_0.size()/16, turret_buf.size()/16])
		return true

	# Confirm GPU citizen sim_time freezes on Pause 0x and advances on 1x
	sim.set_speed(0)
	var t_p0: float = _scene._citizen_sim_time
	_scene._process(0.1)
	var t_p1: float = _scene._citizen_sim_time
	if absf(t_p1 - t_p0) > 0.0001:
		_fail("Citizen GPU sim_time advanced while paused: %.4f -> %.4f" % [t_p0, t_p1])
		return true

	sim.set_speed(2)
	for _i in range(6):
		sim.step_real_time(0.2)
	_scene._process(0.1)
	var t_run: float = _scene._citizen_sim_time
	var dish_buf_1: PackedFloat32Array = sim.get_articulated_multimesh_buffer(1)
	if t_run <= t_p1:
		_fail("Citizen GPU sim_time did not advance when unpaused.")
		return true
	if dish_buf_0[0] == dish_buf_1[0] and dish_buf_0[2] == dish_buf_1[2]:
		_fail("Radar dish did not rotate across active simulation ticks.")
		return true
	print("PASS m4_rig_and_articulation archetypes=%d pipes=%d dish_rot=ok sim_time=%.3f" % [
		_scene._archetype_mmis.size(), pipe_buf.size() / 16, t_run
	])

	# 3. 180 continuous frames budget (< 16.6 ms/frame)
	sim.set_speed(1)
	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms := (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M4 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m4_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M4_GODOT_VERIFY_OK")
	quit(0)
	return true
