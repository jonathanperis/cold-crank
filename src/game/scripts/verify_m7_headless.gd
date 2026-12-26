extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M7_VERIFY_FAIL: " + msg)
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

	# 1. Verify full 7-map 2K PBR texture suite loaded into brutalist & snow shaders
	if _scene._pbr_textures_loaded < 7:
		_fail("Expected >=7 2K PBR textures loaded, got %d" % _scene._pbr_textures_loaded)
		return true
	var gmat := _scene._ground_mesh.material_override as ShaderMaterial
	if gmat == null or float(gmat.get_shader_parameter("has_snow_normal")) < 0.5:
		_fail("Snow ground shader missing normal map binding.")
		return true
	if float(gmat.get_shader_parameter("has_snow_detail")) < 0.5 or float(gmat.get_shader_parameter("has_road_detail")) < 0.5:
		_fail("Snow ground shader missing snow_detail or road_detail binding.")
		return true
	if float(_scene._brutalist_mat.get_shader_parameter("has_pbr_maps")) < 0.5:
		_fail("Brutalist PBR shader missing triplanar texture bindings.")
		return true
	print("PASS m7_pbr_textures loaded=%d" % _scene._pbr_textures_loaded)

	# 2. Verify volumetric fire/smoke shaders, headlight pools & combat VFX queue
	if _scene._smoke_vfx_mat == null or _scene._fire_vfx_mat == null or _scene._headlight_mat == null or _scene._tracer_mmi == null:
		_fail("M7 volumetric VFX / headlight / tracer layers missing.")
		return true
	var sim: Node = _scene.sim
	var hl_buf: PackedFloat32Array = sim.get_articulated_multimesh_buffer(10)
	if hl_buf.size() < 16:
		_fail("Expected vehicle headlight ground pools >= 1, got %d" % (hl_buf.size() / 16))
		return true

	# Spawn close combat raid so gunfire & tracers emit through drain_combat_vfx()
	sim.spawn_nomad_raid()
	sim.set_speed(4)
	var vfx_total := 0
	for _i in range(25):
		sim.step_real_time(0.2)
		var evs: PackedFloat32Array = sim.drain_combat_vfx()
		vfx_total += evs.size() / 6
	print("PASS m7_vfx_layers headlights=%d combat_vfx=%d" % [hl_buf.size() / 16, vfx_total])
	if vfx_total < 1:
		_fail("Expected at least 1 combat tracer/explosion event during live raid.")
		return true

	# 3. 180 frames budget (< 16.6 ms/frame)
	sim.set_speed(1)
	var t0 := Time.get_ticks_usec()
	for _i in range(180):
		_scene._process(1.0 / 60.0)
	var avg_ms := (float(Time.get_ticks_usec() - t0) / 1000.0) / 180.0
	if avg_ms >= 16.6:
		_fail("M7 frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	print("PASS m7_180_frames avg_ms=%.3f tick=%d" % [avg_ms, sim.get_tick()])

	_scene.queue_free()
	print("M7_GODOT_VERIFY_OK")
	quit(0)
	return true
