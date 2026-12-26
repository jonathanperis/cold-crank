extends SceneTree

var _scene: Node = null
var _failed: bool = false
var _frame_step: int = 0


func _fail(msg: String) -> void:
	_failed = true
	printerr("M0B_VERIFY_FAIL: " + msg)
	quit(1)


func _init() -> void:
	if not ClassDB.class_exists("ColdCrankSimBridge"):
		_fail("ColdCrankSimBridge is not registered in ClassDB (GDExtension failed to load).")
		return

	var sim: Node = ClassDB.instantiate("ColdCrankSimBridge") as Node
	if sim == null:
		_fail("Could not instantiate ColdCrankSimBridge.")
		return
	root.add_child(sim)

	# 1. Exact M0a parity check executed through GDExtension C-ABI!
	sim.init_m0a_parity_scenario()
	var hash_hex: String = sim.get_state_hash_hex()
	if hash_hex != "0x529A3AFFA20167F6":
		_fail("Parity hash mismatch: expected 0x529A3AFFA20167F6, got " + hash_hex)
		return
	if sim.get_building_count() != 20 or sim.get_citizen_count() != 1000 or sim.get_active_chunk_count() != 9:
		_fail("Unexpected entity/chunk counts: b=%d c=%d ch=%d" % [sim.get_building_count(), sim.get_citizen_count(), sim.get_active_chunk_count()])
		return
	print("PASS gdext_m0a_parity hash=%s entities=%d chunks=%d platform=%s" % [hash_hex, sim.get_alive_entities(), sim.get_active_chunk_count(), sim.get_platform_name()])

	# 1b. Typed ColdCrankSimBridge PtrCall path verification + ABI fuzz/safety checks
	var typed_sim: ColdCrankSimBridge = sim
	if typed_sim == null:
		_fail("Could not bind ColdCrankSimBridge statically for PtrCall check.")
		return
	if typed_sim.get_tick() != 600 or typed_sim.get_building_count() != 20 or typed_sim.get_state_hash_hex() != "0x529A3AFFA20167F6":
		_fail("Typed PtrCall returned unexpected state: tick=%d b=%d h=%s" % [typed_sim.get_tick(), typed_sim.get_building_count(), typed_sim.get_state_hash_hex()])
		return
	var surf_ok: PackedByteArray = typed_sim.get_surface_rgba8(-16, -16, 32, 32)
	if surf_ok.size() != 32 * 32 * 4:
		_fail("Typed PtrCall get_surface_rgba8 returned wrong size: %d" % surf_ok.size())
		return
	var huge_surf: PackedByteArray = typed_sim.get_surface_rgba8(0, 0, 50000, 50000)
	var huge_ov: PackedByteArray = typed_sim.get_overlay_rgba8(1, 0, 0, 50000, 50000)
	if huge_surf.size() != 0 or huge_ov.size() != 0:
		_fail("Oversized texture request was not clamped to empty array: surf=%d ov=%d" % [huge_surf.size(), huge_ov.size()])
		return
	if typed_sim.load_portable_bytes(PackedByteArray([1, 2, 3, 4])):
		_fail("Truncated portable save was accepted.")
		return
	typed_sim.set_ambient_temp(NAN)
	if not is_finite(typed_sim.get_ambient_temp()):
		_fail("Ambient temp became non-finite after NAN.")
		return
	typed_sim.set_ambient_temp(INF)
	if not is_finite(typed_sim.get_ambient_temp()):
		_fail("Ambient temp became non-finite after INF.")
		return
	if typed_sim.can_place_building(0, 0, 9999):
		_fail("Invalid building defId 9999 was accepted.")
		return
	# Restore clean parity state for subsequent checks
	sim.init_m0a_parity_scenario()
	print("PASS gdext_typed_ptrcall_and_abi_fuzz")

	# 2. MultiMesh buffer exact sizes & finiteness
	var b_buf: PackedFloat32Array = sim.get_building_multimesh_buffer()
	var c_buf: PackedFloat32Array = sim.get_citizen_multimesh_buffer()
	if b_buf.size() != 20 * 16 or c_buf.size() != 1000 * 16:
		_fail("Unexpected MultiMesh buffer lengths: b=%d c=%d" % [b_buf.size(), c_buf.size()])
		return
	for v in b_buf:
		if not is_finite(v):
			_fail("Non-finite float in building MultiMesh buffer.")
			return
	for v in c_buf:
		if not is_finite(v):
			_fail("Non-finite float in citizen MultiMesh buffer.")
			return
	print("PASS multimesh_buffers b_floats=%d c_floats=%d" % [b_buf.size(), c_buf.size()])

	# 3. Tactical Pause 0x placement on 45-degree grid + F1 thermal heatmap update
	sim.set_speed(0)
	var tick_before: int = sim.get_tick()
	sim.place_building(12, -8, 1, 3) # Boiler rotated 135° (step 3)
	sim.step_real_time(2.0)
	if sim.get_tick() != tick_before:
		_fail("Tick advanced during Tactical Pause 0x: %d -> %d" % [tick_before, sim.get_tick()])
		return
	if sim.get_building_count() != 21:
		_fail("Expected 21 buildings after Pause placement, got %d" % sim.get_building_count())
		return
	var f1_bytes: PackedByteArray = sim.get_overlay_rgba8(1, -64, -64, 128, 128)
	if f1_bytes.size() != 128 * 128 * 4:
		_fail("Unexpected F1 overlay size: %d" % f1_bytes.size())
		return
	var boiler_idx := ((-8 - (-64)) * 128 + (12 - (-64))) * 4
	var far_idx := ((0 - (-64)) * 128 + (-60 - (-64))) * 4
	if f1_bytes[boiler_idx] <= f1_bytes[far_idx]:
		_fail("F1 heatmap did not warm around newly placed boiler during Pause (R=%d vs far R=%d)." % [f1_bytes[boiler_idx], f1_bytes[far_idx]])
		return
	print("PASS pause_placement_and_f1 boiler_r=%d far_r=%d" % [f1_bytes[boiler_idx], f1_bytes[far_idx]])

	# 4. Speeds 1x/2x/4x + F2 diesel/gelification vs additive cyan delta at -42°C
	sim.set_speed(4)
	sim.step_real_time(0.5)
	if sim.get_tick() <= tick_before:
		_fail("Tick did not advance at 4x speed.")
		return
	sim.set_ambient_temp(-42.0)
	sim.toggle_additive_diesel(false)
	var f2_common: PackedByteArray = sim.get_overlay_rgba8(2, -64, -64, 128, 128)
	sim.toggle_additive_diesel(true)
	var f2_additive: PackedByteArray = sim.get_overlay_rgba8(2, -64, -64, 128, 128)
	var diff_pixels := 0
	for p in range(0, f2_common.size(), 4):
		if f2_common[p] != f2_additive[p] or f2_common[p + 1] != f2_additive[p + 1] or f2_common[p + 2] != f2_additive[p + 2]:
			diff_pixels += 1
	if diff_pixels == 0:
		_fail("F2 overlay showed zero pixel difference between Common (gelified) and Additive Diesel at -42°C.")
		return
	print("PASS speeds_and_f2_diesel tick=%d diff_pixels=%d" % [sim.get_tick(), diff_pixels])

	sim.queue_free()

	# 5. Scene instantiation (real SceneTree lifecycle -> _ready() runs before _process() checks)
	var packed := load("res://scenes/main.tscn") as PackedScene
	if packed == null:
		_fail("Could not load res://scenes/main.tscn.")
		return
	_scene = packed.instantiate()
	_scene.skip_auto_init = true
	_scene._use_glb_rig = false
	root.add_child(_scene)


func _process(_delta: float) -> bool:
	if _failed or _scene == null:
		return true
	if _frame_step == 0:
		_frame_step = 1
		_scene._create_sim_bridge()
		_scene.sim.init_demo_world(0x1337C01DC2A4, 1000)
		_scene._refresh_visuals()
		return false

	if _scene.sim == null or _scene.sim.get_citizen_count() != 1000 or _scene.sim.get_building_count() != 20:
		_fail("Main scene failed to initialize ColdCrankSimBridge demo world.")
		return true

	var cam := _scene.get_node("TacticalCameraRig")
	cam.set_zoom_t(0.0)
	var pitch_min: float = cam.get_pitch_deg()
	cam.set_zoom_t(1.0)
	var pitch_max: float = cam.get_pitch_deg()
	cam.set_yaw_rad(deg_to_rad(275.0))
	var yaw_check: float = cam.get_yaw_deg()
	if absf(pitch_min - 26.0) > 0.1 or absf(pitch_max - 80.0) > 0.1 or absf(yaw_check - 275.0) > 0.5:
		_fail("Camera rig bounds invalid: min=%.2f max=%.2f yaw=%.2f" % [pitch_min, pitch_max, yaw_check])
		return true
	print("PASS camera_rig pitch_min=%.1f pitch_max=%.1f yaw=%.1f" % [pitch_min, pitch_max, yaw_check])

	var tick_start: int = _scene.sim.get_tick()
	var t0 := Time.get_ticks_usec()
	for _i in range(100):
		_scene._process(1.0 / 60.0)
	var elapsed_ms := float(Time.get_ticks_usec() - t0) / 1000.0
	var avg_ms := elapsed_ms / 100.0
	var tick_end: int = _scene.sim.get_tick()
	if tick_end <= tick_start:
		_fail("Scene 100-frame benchmark did not advance simulation ticks (%d -> %d)." % [tick_start, tick_end])
		return true
	if avg_ms >= 16.6:
		_fail("Frame budget exceeded 16.6ms/frame: avg=%.3fms" % avg_ms)
		return true
	var b_mmi := _scene.get_node("BuildingsMultiMesh") as MultiMeshInstance3D
	var c_mmi := _scene.get_node("CitizensMultiMesh") as MultiMeshInstance3D
	if b_mmi.multimesh.instance_count != 20 or c_mmi.multimesh.instance_count != 1000:
		_fail("MultiMesh instance counts mismatch: b=%d c=%d" % [b_mmi.multimesh.instance_count, c_mmi.multimesh.instance_count])
		return true
	print("PASS scene_100_frames ticks=%d->%d b=%d c=%d avg_ms=%.3f total_ms=%.1f" % [tick_start, tick_end, b_mmi.multimesh.instance_count, c_mmi.multimesh.instance_count, avg_ms, elapsed_ms])

	_scene.queue_free()
	print("M0B_GODOT_VERIFY_OK")
	quit(0)
	return true
