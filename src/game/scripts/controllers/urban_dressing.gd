extends Node

## Manages streetlamps, sandbag barricades, yard crates/drums, rubble piles,
## pipe valve handwheels/stanchions/risers/elbows, and rail end abutments.
## Reads strictly from WorldRenderer cached buffers (zero duplicate FFI calls).

const OVERLAY_SIZE := 128

var main: Node3D = null
var streetlamp_bulb_positions: Array[Vector3] = []
var streetlamp_mmi: MultiMeshInstance3D = null
var streetlamp_pool_mmi: MultiMeshInstance3D = null
var streetlamp_halo_mmi: MultiMeshInstance3D = null
var streetlamp_pool_mat: StandardMaterial3D = null
var streetlamp_halo_mat: StandardMaterial3D = null
var fort_barricade_mmi: MultiMeshInstance3D = null
var yard_props_mmi: MultiMeshInstance3D = null
var rubble_props_mmi: MultiMeshInstance3D = null
var pipe_wheel_mmi: MultiMeshInstance3D = null
var pipe_stanchion_mmi: MultiMeshInstance3D = null
var pipe_riser_mmi: MultiMeshInstance3D = null
var pipe_node_pier_mmi: MultiMeshInstance3D = null
var pipe_elbow_mmi: MultiMeshInstance3D = null
var viaduct_abutment_mmi: MultiMeshInstance3D = null

var _last_dressing_sig: String = ""
var _last_pipe_sig: int = -1
var _last_lamp_bld_rev: int = -1
var _last_lamp_origin: Vector2i = Vector2i(99999, 99999)


func setup(p_main: Node3D, archetype_rig: Node3D, brutalist_mat: ShaderMaterial) -> void:
	main = p_main
	_setup_streetlamps()
	_setup_urban_dressing(archetype_rig, brutalist_mat)


func reset_caches() -> void:
	_last_dressing_sig = ""
	_last_pipe_sig = -1
	_last_lamp_bld_rev = -1
	_last_lamp_origin = Vector2i(99999, 99999)


func update_streetlamp_glow(day_blend: float, blizzard_factor: float) -> void:
	var glow_gain := lerpf(1.38, 0.34, day_blend) + blizzard_factor * 0.42
	if streetlamp_pool_mat != null:
		streetlamp_pool_mat.albedo_color = Color(1.0, 0.88, 0.72, clampf(0.45 * glow_gain, 0.14, 1.0))
	if streetlamp_halo_mat != null:
		streetlamp_halo_mat.albedo_color = Color(1.0, 0.88, 0.72, clampf(0.50 * glow_gain, 0.16, 1.0))


func road_at_world(wx: float, wz: float, bytes: PackedByteArray, origin_x: int, origin_y: int) -> int:
	if bytes.size() != OVERLAY_SIZE * OVERLAY_SIZE * 4:
		return 0
	var px := int(floor(wx)) - origin_x
	var py := int(floor(wz)) - origin_y
	if px < 0 or py < 0 or px >= OVERLAY_SIZE or py >= OVERLAY_SIZE:
		return 0
	return bytes[(py * OVERLAY_SIZE + px) * 4 + 1]


func append_st_box(st: SurfaceTool, center: Vector3, sz: Vector3, col: Color, ao: float = 0.88, rot_z: float = 0.0) -> void:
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
	var faces := [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [3, 2, 6, 7], [0, 3, 7, 4], [1, 5, 6, 2]]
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


func _make_dressing_mmi(parent: Node3D, node_name: String, mesh: Mesh, use_custom: bool = false, cast_sh: bool = false) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = false
	mm.use_custom_data = use_custom
	mm.mesh = mesh
	var mmi := MultiMeshInstance3D.new()
	mmi.name = node_name
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mmi)
	return mmi


func _setup_streetlamps() -> void:
	var add_box := func(st_t: SurfaceTool, center: Vector3, sz: Vector3):
		var hx := sz.x * 0.5; var hy := sz.y * 0.5; var hz := sz.z * 0.5
		var p := [
			center + Vector3(-hx, -hy, -hz), center + Vector3(hx, -hy, -hz),
			center + Vector3(hx, hy, -hz), center + Vector3(-hx, hy, -hz),
			center + Vector3(-hx, -hy, hz), center + Vector3(hx, -hy, hz),
			center + Vector3(hx, hy, hz), center + Vector3(-hx, hy, hz),
		]
		for f in [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [3, 2, 6, 7], [0, 3, 7, 4], [1, 5, 6, 2]]:
			st_t.add_vertex(p[f[0]]); st_t.add_vertex(p[f[1]]); st_t.add_vertex(p[f[2]])
			st_t.add_vertex(p[f[0]]); st_t.add_vertex(p[f[2]]); st_t.add_vertex(p[f[3]])

	var st_iron := SurfaceTool.new()
	st_iron.begin(Mesh.PRIMITIVE_TRIANGLES)
	add_box.call(st_iron, Vector3(0.0, 0.08, 0.0), Vector3(0.24, 0.16, 0.24))
	add_box.call(st_iron, Vector3(0.0, 0.24, 0.0), Vector3(0.14, 0.20, 0.14))
	add_box.call(st_iron, Vector3(0.0, 0.96, 0.0), Vector3(0.068, 1.28, 0.068))
	add_box.call(st_iron, Vector3(0.0, 1.62, 0.0), Vector3(0.095, 0.08, 0.095))
	var arc_pts := [Vector3(0.0, 1.66, 0.0), Vector3(0.06, 1.94, 0.0), Vector3(0.18, 2.10, 0.0), Vector3(0.32, 2.12, 0.0), Vector3(0.42, 2.02, 0.0)]
	for ai in range(arc_pts.size() - 1):
		var a0: Vector3 = arc_pts[ai]; var a1: Vector3 = arc_pts[ai + 1]
		var mid := (a0 + a1) * 0.5; var seg_len := a0.distance_to(a1) + 0.03
		var b := Basis(Vector3.BACK, atan2(a1.y - a0.y, a1.x - a0.x))
		var hx := seg_len * 0.5; var hr := 0.025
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
	streetlamp_mmi = MultiMeshInstance3D.new()
	streetlamp_mmi.name = "UrbanStreetlamps"
	streetlamp_mmi.multimesh = lamp_mm
	streetlamp_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	main.add_child(streetlamp_mmi)

	var grad := Gradient.new()
	grad.colors = PackedColorArray([Color(1.0, 0.76, 0.40, 0.26), Color(1.0, 0.62, 0.24, 0.10), Color(0.95, 0.48, 0.16, 0.0)])
	grad.offsets = PackedFloat32Array([0.0, 0.48, 1.0])
	var ptex := GradientTexture2D.new()
	ptex.gradient = grad; ptex.fill = GradientTexture2D.FILL_RADIAL
	ptex.fill_from = Vector2(0.5, 0.5); ptex.fill_to = Vector2(0.5, 0.0)
	ptex.width = 64; ptex.height = 64
	var qm := QuadMesh.new()
	qm.size = Vector2(3.4, 3.4); qm.orientation = PlaneMesh.FACE_Y
	var pmat := StandardMaterial3D.new()
	pmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pmat.albedo_texture = ptex
	pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	pmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	qm.material = pmat
	streetlamp_pool_mat = pmat
	var pool_mm := MultiMesh.new()
	pool_mm.transform_format = MultiMesh.TRANSFORM_3D
	pool_mm.mesh = qm
	streetlamp_pool_mmi = MultiMeshInstance3D.new()
	streetlamp_pool_mmi.name = "UrbanStreetlampPools"
	streetlamp_pool_mmi.multimesh = pool_mm
	streetlamp_pool_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	main.add_child(streetlamp_pool_mmi)

	var h_grad := Gradient.new()
	h_grad.colors = PackedColorArray([Color(1.0, 0.80, 0.46, 0.36), Color(1.0, 0.62, 0.24, 0.12), Color(1.0, 0.50, 0.16, 0.0)])
	h_grad.offsets = PackedFloat32Array([0.0, 0.40, 1.0])
	var htex := GradientTexture2D.new()
	htex.gradient = h_grad; htex.fill = GradientTexture2D.FILL_RADIAL
	htex.fill_from = Vector2(0.5, 0.5); htex.fill_to = Vector2(0.5, 0.0)
	htex.width = 64; htex.height = 64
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
	streetlamp_halo_mat = hmat
	var halo_mm := MultiMesh.new()
	halo_mm.transform_format = MultiMesh.TRANSFORM_3D
	halo_mm.mesh = hqm
	streetlamp_halo_mmi = MultiMeshInstance3D.new()
	streetlamp_halo_mmi.name = "UrbanStreetlampHalos"
	streetlamp_halo_mmi.multimesh = halo_mm
	streetlamp_halo_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	main.add_child(streetlamp_halo_mmi)


func _setup_urban_dressing(rig: Node3D, brutalist_mat: ShaderMaterial) -> void:
	if rig == null or brutalist_mat == null:
		return
	var st_f := SurfaceTool.new()
	st_f.begin(Mesh.PRIMITIVE_TRIANGLES)
	for row in range(3):
		var bag_col := Color(0.24, 0.21, 0.155, 1.00) if (row % 2 == 0) else Color(0.20, 0.175, 0.13, 1.00)
		append_st_box(st_f, Vector3(0.0, 0.13 + float(row) * 0.19, 0.0), Vector3(2.90, 0.20, 0.40), bag_col, 0.80)
	append_st_box(st_f, Vector3(0.0, 0.28, 0.0), Vector3(2.94, 0.52, 0.32), Color(0.16, 0.14, 0.105, 1.00), 0.72)
	for px in [-1.25, -0.42, 0.42, 1.25]:
		append_st_box(st_f, Vector3(px, 0.72, 0.0), Vector3(0.06, 0.62, 0.06), Color(0.045, 0.055, 0.068, 0.80), 0.76, 0.38)
		append_st_box(st_f, Vector3(px, 0.72, 0.0), Vector3(0.06, 0.62, 0.06), Color(0.045, 0.055, 0.068, 0.80), 0.76, -0.38)
		append_st_box(st_f, Vector3(px, 0.32, 0.24), Vector3(0.09, 0.64, 0.09), Color(0.09, 0.065, 0.042, 1.00), 0.74)
	append_st_box(st_f, Vector3(0.0, 0.86, 0.0), Vector3(2.96, 0.045, 0.11), Color(0.08, 0.095, 0.115, 0.80), 0.88)
	append_st_box(st_f, Vector3(0.0, 0.68, 0.0), Vector3(2.90, 0.04, 0.09), Color(0.08, 0.095, 0.115, 0.84), 0.84)
	append_st_box(st_f, Vector3(0.0, 0.61, 0.0), Vector3(2.92, 0.048, 0.34), Color(0.46, 0.54, 0.62, 0.90), 0.94)
	st_f.generate_normals()
	var f_mesh := st_f.commit(); f_mesh.surface_set_material(0, brutalist_mat)
	fort_barricade_mmi = _make_dressing_mmi(rig, "FortBarricadeMmi", f_mesh, false, false)

	var st_p := SurfaceTool.new()
	st_p.begin(Mesh.PRIMITIVE_TRIANGLES)
	append_st_box(st_p, Vector3(-0.22, 0.22, 0.0), Vector3(0.46, 0.44, 0.42), Color(0.30, 0.25, 0.19, 1.00), 0.78)
	append_st_box(st_p, Vector3(-0.22, 0.22, 0.0), Vector3(0.48, 0.07, 0.44), Color(0.18, 0.16, 0.14, 0.80), 0.76)
	append_st_box(st_p, Vector3(-0.18, 0.56, 0.02), Vector3(0.34, 0.28, 0.32), Color(0.28, 0.27, 0.22, 1.00), 0.86)
	_append_st_cyl(st_p, Vector3(0.28, 0.28, 0.05), 0.155, 0.56, 6, Color(0.38, 0.22, 0.14, 0.80), 0.78)
	_append_st_cyl(st_p, Vector3(0.28, 0.14, 0.05), 0.168, 0.04, 6, Color(0.18, 0.16, 0.15, 0.80), 0.74)
	_append_st_cyl(st_p, Vector3(0.28, 0.42, 0.05), 0.168, 0.04, 6, Color(0.18, 0.16, 0.15, 0.80), 0.74)
	_append_st_cyl(st_p, Vector3(0.58, 0.28, -0.06), 0.155, 0.56, 6, Color(0.20, 0.25, 0.30, 0.80), 0.80)
	_append_st_cyl(st_p, Vector3(0.58, 0.28, -0.06), 0.168, 0.04, 6, Color(0.14, 0.17, 0.20, 0.80), 0.76)
	append_st_box(st_p, Vector3(-0.20, 0.72, 0.02), Vector3(0.30, 0.035, 0.28), Color(0.84, 0.89, 0.94, 0.90), 0.96)
	st_p.generate_normals()
	var p_mesh := st_p.commit(); p_mesh.surface_set_material(0, brutalist_mat)
	yard_props_mmi = _make_dressing_mmi(rig, "YardPropsMmi", p_mesh)

	var st_rb := SurfaceTool.new()
	st_rb.begin(Mesh.PRIMITIVE_TRIANGLES)
	var conc_a := Color(0.22, 0.24, 0.27, 1.00); var conc_b := Color(0.17, 0.19, 0.22, 1.00)
	var rebar_col := Color(0.28, 0.16, 0.10, 0.80); var snow_cap := Color(0.58, 0.64, 0.70, 0.90)
	append_st_box(st_rb, Vector3(-0.22, 0.14, 0.04), Vector3(0.68, 0.24, 0.54), conc_a, 0.72, 0.22)
	append_st_box(st_rb, Vector3(0.28, 0.12, -0.06), Vector3(0.56, 0.20, 0.44), conc_b, 0.70, -0.28)
	append_st_box(st_rb, Vector3(0.02, 0.28, -0.02), Vector3(0.46, 0.16, 0.38), conc_a, 0.78, 0.36)
	append_st_box(st_rb, Vector3(-0.48, 0.08, -0.14), Vector3(0.28, 0.14, 0.26), conc_b, 0.68, -0.45)
	append_st_box(st_rb, Vector3(0.54, 0.07, 0.12), Vector3(0.24, 0.12, 0.24), conc_a, 0.70, 0.50)
	append_st_box(st_rb, Vector3(-0.10, 0.38, 0.10), Vector3(0.032, 0.46, 0.032), rebar_col, 0.88, 0.48)
	append_st_box(st_rb, Vector3(0.16, 0.35, -0.08), Vector3(0.032, 0.42, 0.032), rebar_col, 0.88, -0.56)
	append_st_box(st_rb, Vector3(0.04, 0.22, 0.22), Vector3(0.76, 0.08, 0.10), Color(0.045, 0.055, 0.068, 0.80), 0.82, -0.32)
	append_st_box(st_rb, Vector3(-0.20, 0.27, 0.04), Vector3(0.44, 0.045, 0.36), snow_cap, 0.96, 0.22)
	append_st_box(st_rb, Vector3(0.04, 0.37, -0.02), Vector3(0.32, 0.04, 0.26), snow_cap, 0.96, 0.36)
	st_rb.generate_normals()
	var rb_mesh := st_rb.commit(); rb_mesh.surface_set_material(0, brutalist_mat)
	rubble_props_mmi = _make_dressing_mmi(rig, "RubblePropsMmi", rb_mesh)

	var st_v := SurfaceTool.new()
	st_v.begin(Mesh.PRIMITIVE_TRIANGLES)
	for si in range(6):
		var a := (float(si) / 6.0) * TAU
		append_st_box(st_v, Vector3(cos(a) * 0.165, sin(a) * 0.165, 0.0), Vector3(0.042, 0.18, 0.036), Color(0.18, 0.22, 0.26, 0.80), 0.84, a)
	for spi in range(3):
		append_st_box(st_v, Vector3.ZERO, Vector3(0.313, 0.026, 0.026), Color(0.22, 0.26, 0.31, 0.80), 0.84, (float(spi) / 3.0) * PI)
	append_st_box(st_v, Vector3(0.0, 0.0, 0.015), Vector3(0.085, 0.085, 0.06), Color(0.24, 0.82, 0.92, 0.50), 0.96)
	append_st_box(st_v, Vector3(0.0, 0.0, -0.075), Vector3(0.072, 0.072, 0.16), Color(0.15, 0.18, 0.21, 0.80), 0.82)
	st_v.generate_normals()
	var v_mesh := st_v.commit(); v_mesh.surface_set_material(0, brutalist_mat)
	pipe_wheel_mmi = _make_dressing_mmi(rig, "PipeValveWheelMmi", v_mesh, true, false)

	var st_ps := SurfaceTool.new()
	st_ps.begin(Mesh.PRIMITIVE_TRIANGLES)
	append_st_box(st_ps, Vector3(0.0, 0.14, -0.34), Vector3(0.36, 0.28, 0.28), Color(0.24, 0.27, 0.31, 1.00), 0.76)
	append_st_box(st_ps, Vector3(0.0, 0.14, 0.34), Vector3(0.36, 0.28, 0.28), Color(0.24, 0.27, 0.31, 1.00), 0.76)
	append_st_box(st_ps, Vector3(0.0, 1.09, -0.28), Vector3(0.11, 1.92, 0.11), Color(0.15, 0.18, 0.22, 0.80), 0.78)
	append_st_box(st_ps, Vector3(0.0, 1.09, 0.28), Vector3(0.11, 1.92, 0.11), Color(0.15, 0.18, 0.22, 0.80), 0.78)
	append_st_box(st_ps, Vector3(0.0, 0.82, 0.0), Vector3(0.065, 0.065, 0.56), Color(0.17, 0.20, 0.24, 0.80), 0.80)
	append_st_box(st_ps, Vector3(0.0, 1.48, 0.0), Vector3(0.065, 0.065, 0.56), Color(0.17, 0.20, 0.24, 0.80), 0.80)
	append_st_box(st_ps, Vector3(0.0, 1.15, 0.0), Vector3(0.055, 0.72, 0.055), Color(0.18, 0.21, 0.25, 0.80), 0.80)
	append_st_box(st_ps, Vector3(0.0, 1.99, 0.0), Vector3(0.24, 0.12, 0.66), Color(0.15, 0.18, 0.22, 0.80), 0.86)
	st_ps.generate_normals()
	var ps_mesh := st_ps.commit(); ps_mesh.surface_set_material(0, brutalist_mat)
	pipe_stanchion_mmi = _make_dressing_mmi(rig, "PipeStanchionMmi", ps_mesh, false, true)

	var st_pr := SurfaceTool.new()
	st_pr.begin(Mesh.PRIMITIVE_TRIANGLES)
	append_st_box(st_pr, Vector3(0.0, 2.28, 0.0), Vector3(0.46, 0.52, 0.52), Color(0.13, 0.16, 0.20, 0.80), 0.84)
	_append_st_cyl(st_pr, Vector3(0.0, 1.024, -0.115), 0.128, 2.048, 6, Color(0.19, 0.22, 0.26, 0.80), 0.80)
	_append_st_cyl(st_pr, Vector3(0.0, 1.024, 0.115), 0.104, 2.048, 6, Color(0.16, 0.19, 0.23, 0.80), 0.78)
	append_st_box(st_pr, Vector3(0.0, 1.22, 0.0), Vector3(0.32, 0.06, 0.50), Color(0.13, 0.16, 0.20, 0.80), 0.76)
	append_st_box(st_pr, Vector3(0.0, 0.14, 0.0), Vector3(0.42, 0.28, 0.66), Color(0.24, 0.27, 0.31, 1.00), 0.76)
	st_pr.generate_normals()
	var pr_mesh := st_pr.commit(); pr_mesh.surface_set_material(0, brutalist_mat)
	pipe_riser_mmi = _make_dressing_mmi(rig, "PipeRiserMmi", pr_mesh, false, true)

	var st_np := SurfaceTool.new()
	st_np.begin(Mesh.PRIMITIVE_TRIANGLES)
	append_st_box(st_np, Vector3(0.0, 0.11, 0.0), Vector3(1.12, 0.22, 1.12), Color(0.16, 0.19, 0.23, 1.00), 0.70)
	append_st_box(st_np, Vector3(0.0, 0.72, 0.0), Vector3(0.92, 1.04, 0.92), Color(0.20, 0.23, 0.27, 1.00), 0.80)
	append_st_box(st_np, Vector3(0.0, 1.29, 0.0), Vector3(1.12, 0.12, 1.12), Color(0.12, 0.15, 0.19, 0.82), 0.84)
	append_st_box(st_np, Vector3(0.0, 1.39, 0.0), Vector3(1.12, 0.10, 1.12), Color(0.10, 0.12, 0.16, 0.84), 0.88)
	st_np.generate_normals()
	var np_mesh := st_np.commit(); np_mesh.surface_set_material(0, brutalist_mat)
	pipe_node_pier_mmi = _make_dressing_mmi(rig, "PipeNodePierMmi", np_mesh, false, true)

	var st_pe := SurfaceTool.new()
	st_pe.begin(Mesh.PRIMITIVE_TRIANGLES)
	append_st_box(st_pe, Vector3(0.0, 2.28, 0.0), Vector3(0.54, 0.56, 0.54), Color(0.16, 0.19, 0.23, 0.80), 0.82)
	append_st_box(st_pe, Vector3(0.0, 2.58, 0.0), Vector3(0.60, 0.055, 0.60), Color(0.12, 0.15, 0.19, 0.80), 0.86)
	st_pe.generate_normals()
	var pe_mesh := st_pe.commit(); pe_mesh.surface_set_material(0, brutalist_mat)
	pipe_elbow_mmi = _make_dressing_mmi(rig, "PipeElbowMmi", pe_mesh, false, true)

	var st_va := SurfaceTool.new()
	st_va.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ab_col := Color(0.24, 0.27, 0.31, 1.00); var ab_rust := Color(0.26, 0.14, 0.09, 0.80)
	append_st_box(st_va, Vector3(0.0, 0.41, 0.0), Vector3(0.52, 0.82, 1.62), ab_col, 0.78)
	append_st_box(st_va, Vector3(-0.04, 0.84, 0.0), Vector3(0.60, 0.10, 1.72), Color(0.17, 0.20, 0.24, 1.00), 0.86)
	append_st_box(st_va, Vector3(-0.04, 0.91, 0.0), Vector3(0.56, 0.045, 1.64), Color(0.76, 0.82, 0.88, 0.90), 0.94)
	append_st_box(st_va, Vector3(-0.55, 0.26, 0.0), Vector3(0.56, 0.52, 1.48), ab_col, 0.74)
	append_st_box(st_va, Vector3(0.32, 0.28, -0.76), Vector3(0.46, 0.56, 0.22), ab_col, 0.80)
	append_st_box(st_va, Vector3(0.32, 0.28, 0.76), Vector3(0.46, 0.56, 0.22), ab_col, 0.80)
	append_st_box(st_va, Vector3(0.32, 0.62, 0.0), Vector3(0.18, 0.22, 1.42), ab_rust, 0.86)
	append_st_box(st_va, Vector3(0.46, 0.62, -0.42), Vector3(0.18, 0.18, 0.18), ab_rust, 0.90)
	append_st_box(st_va, Vector3(0.46, 0.62, 0.42), Vector3(0.18, 0.18, 0.18), ab_rust, 0.90)
	st_va.generate_normals()
	var va_mesh := st_va.commit(); va_mesh.surface_set_material(0, brutalist_mat)
	viaduct_abutment_mmi = _make_dressing_mmi(rig, "ViaductAbutmentMmi", va_mesh)


func rebuild_streetlamps(bytes: PackedByteArray, _surf_rev: int, origin_x: int, origin_y: int) -> void:
	if streetlamp_mmi == null or streetlamp_pool_mmi == null:
		return
	var cur_origin := Vector2i(origin_x, origin_y)
	var bld_rev: int = main.world_renderer.last_bld_rev
	if bld_rev == _last_lamp_bld_rev and cur_origin == _last_lamp_origin:
		return
	_last_lamp_bld_rev = bld_rev
	_last_lamp_origin = cur_origin
	var lamp_xfs: Array[Transform3D] = []
	var pool_xfs: Array[Transform3D] = []
	var halo_xfs: Array[Transform3D] = []
	streetlamp_bulb_positions.clear()
	var max_lamps := 32
	for py in range(2, OVERLAY_SIZE - 2):
		for px in range(2, OVERLAY_SIZE - 2):
			if lamp_xfs.size() >= max_lamps:
				break
			var wx := origin_x + px
			var wz := origin_y + py
			if ((wx + wz) % 10) != 0:
				continue
			if bytes[(py * OVERLAY_SIZE + px) * 4 + 1] < 115:
				continue
			for d in [[0, -1], [0, 1], [-1, 0], [1, 0]]:
				var nx: int = px + d[0]; var ny: int = py + d[1]
				if bytes[(ny * OVERLAY_SIZE + nx) * 4 + 1] >= 30:
					continue
				var tx: int = -d[1]; var ty: int = d[0]
				if bytes[((py + ty) * OVERLAY_SIZE + (px + tx)) * 4 + 1] < 30 or bytes[((py - ty) * OVERLAY_SIZE + (px - tx)) * 4 + 1] < 30:
					continue
				if bytes[((ny + ty) * OVERLAY_SIZE + (nx + tx)) * 4 + 1] >= 30 or bytes[((ny - ty) * OVERLAY_SIZE + (nx - tx)) * 4 + 1] >= 30:
					continue
				var sx := float(d[0]); var sz := float(d[1])
				var lx := float(wx) + 0.5 + sx * 0.54
				var lz := float(wz) + 0.5 + sz * 0.54
				var too_close := false
				for prev_xf in lamp_xfs:
					if prev_xf.origin.distance_squared_to(Vector3(lx, 0.0, lz)) < 90.0:
						too_close = true
						break
				if too_close:
					continue
				var bulb_pos := Vector3(lx - sx * 0.44, 1.88, lz - sz * 0.44)
				lamp_xfs.append(Transform3D(Basis(Vector3.UP, atan2(sz, sx) + PI), Vector3(lx, 0.0, lz)))
				pool_xfs.append(Transform3D(Basis.IDENTITY, Vector3(float(wx) + 0.5, 0.165, float(wz) + 0.5)))
				halo_xfs.append(Transform3D(Basis.IDENTITY, bulb_pos))
				streetlamp_bulb_positions.append(bulb_pos)
				break
	var lmm := streetlamp_mmi.multimesh; var pmm := streetlamp_pool_mmi.multimesh
	if lmm.instance_count != lamp_xfs.size(): lmm.instance_count = lamp_xfs.size()
	if pmm.instance_count != pool_xfs.size(): pmm.instance_count = pool_xfs.size()
	for i in range(lamp_xfs.size()):
		lmm.set_instance_transform(i, lamp_xfs[i])
		pmm.set_instance_transform(i, pool_xfs[i])
	if streetlamp_halo_mmi != null:
		var hmm := streetlamp_halo_mmi.multimesh
		if hmm.instance_count != halo_xfs.size(): hmm.instance_count = halo_xfs.size()
		for i in range(halo_xfs.size()):
			hmm.set_instance_transform(i, halo_xfs[i])


func rebuild_urban_dressing(bytes: PackedByteArray, cached_arch_bufs: Dictionary, bld_rev: int, origin_x: int, origin_y: int) -> void:
	if fort_barricade_mmi == null:
		return
	var all_bld_kinds := [1, 2, 3, 4, 5, 6, 7, 20, 21, 24, 25, 26, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 43, 45]
	var total_blds := 0
	for k in all_bld_kinds:
		var buf_sz: PackedFloat32Array = cached_arch_bufs.get(k, PackedFloat32Array())
		total_blds += buf_sz.size() / 16
	# Check signature BEFORE allocating arrays or scanning building positions!
	var sig := "%d_%d_%d_%d" % [total_blds, bld_rev, origin_x, origin_y]
	if sig == _last_dressing_sig:
		return
	_last_dressing_sig = sig

	var mil_kinds := [7, 34, 35, 45]
	var heavy_ind_kinds := [3, 26, 28, 36, 37]
	var b_records: Array[Vector3] = []
	var b_fwds: Array[Vector2] = []
	# 8x8m spatial hash eliminates O(N^2) building-vs-building distance checks on 16m pan crossings!
	var b_grid: Dictionary = {}
	for k in all_bld_kinds:
		var buf: PackedFloat32Array = cached_arch_bufs.get(k, PackedFloat32Array())
		var cnt := buf.size() / 16
		for i in range(cnt):
			var o := i * 16
			var bx := buf[o + 3]
			var bz := buf[o + 11]
			var pos2 := Vector2(bx, bz)
			var gk := Vector2i(int(floorf(bx * 0.125)), int(floorf(bz * 0.125)))
			if b_grid.has(gk):
				(b_grid[gk] as Array).append(pos2)
			else:
				b_grid[gk] = [pos2]
			if absf(bx - (origin_x + 64.0)) <= 58.0 and absf(bz - (origin_y + 64.0)) <= 58.0:
				b_records.append(Vector3(bx, bz, float(k)))
				var fvec := Vector2(buf[o + 2], buf[o + 10])
				b_fwds.append(fvec.normalized() if fvec.length_squared() > 0.01 else Vector2(0.0, 1.0))

	var fort_xfs: Array[Transform3D] = []
	var prop_xfs: Array[Transform3D] = []
	var rubble_xfs: Array[Transform3D] = []
	var sides := [[Vector2(0.0, -1.0), 0.0], [Vector2(0.0, 1.0), PI], [Vector2(-1.0, 0.0), PI * 0.5], [Vector2(1.0, 0.0), -PI * 0.5]]
	const CLEAR_C_SQ := 3.45 * 3.45
	const CLEAR_T_SQ := 2.35 * 2.35
	for rec_i in range(b_records.size()):
		var rec := b_records[rec_i]
		var cx: float = rec.x; var cz: float = rec.y; var k := int(rec.z)
		var bfwd := b_fwds[rec_i]
		var placed_w := 0; var placed_p := 0; var placed_r := 0
		var is_mil := mil_kinds.has(k); var is_ruin := (k == 38); var is_heavy_ind := heavy_ind_kinds.has(k)
		var gcx := int(floorf(cx * 0.125))
		var gcz := int(floorf(cz * 0.125))
		for s in sides:
			var nrm: Vector2 = s[0]
			if k == 1 and nrm.dot(bfwd) > 0.7:
				continue
			var tan := Vector2(-nrm.y, nrm.x); var yaw: float = s[1]
			var wx := cx + nrm.x * 2.25; var wz := cz + nrm.y * 2.25
			if road_at_world(wx, wz, bytes, origin_x, origin_y) >= 35 or road_at_world(wx + tan.x * 1.45, wz + tan.y * 1.45, bytes, origin_x, origin_y) >= 35 or road_at_world(wx - tan.x * 1.45, wz - tan.y * 1.45, bytes, origin_x, origin_y) >= 35:
				continue
			var p_c := Vector2(wx, wz)
			var p_p := Vector2(wx + tan.x * 1.45, wz + tan.y * 1.45)
			var p_m := Vector2(wx - tan.x * 1.45, wz - tan.y * 1.45)
			var clear := true
			for goz in range(-1, 2):
				if not clear: break
				for gox in range(-1, 2):
					var cell_list = b_grid.get(Vector2i(gcx + gox, gcz + goz), null)
					if cell_list == null: continue
					for op in cell_list:
						if absf(op.x - cx) < 0.1 and absf(op.y - cz) < 0.1:
							continue
						if op.distance_squared_to(p_c) < CLEAR_C_SQ or op.distance_squared_to(p_p) < CLEAR_T_SQ or op.distance_squared_to(p_m) < CLEAR_T_SQ:
							clear = false
							break
					if not clear: break
			if not clear:
				continue
			var used_side := false
			if is_mil and placed_w < 3 and fort_xfs.size() < 48:
				fort_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, 0.0, wz)))
				placed_w += 1; used_side = true
			elif placed_p < 1 and prop_xfs.size() < 80:
				var px := cx + nrm.x * 1.98 + nrm.y * 0.55; var pz := cz + nrm.y * 1.98 - nrm.x * 0.55
				if road_at_world(px, pz, bytes, origin_x, origin_y) < 35:
					prop_xfs.append(Transform3D(Basis(Vector3.UP, yaw + 0.25), Vector3(px, 0.0, pz)))
					placed_p += 1; used_side = true
			if rubble_xfs.size() < 56 and ((is_ruin and placed_r < 2) or ((is_mil or is_heavy_ind) and not used_side and placed_r < 1)):
				var rx := cx + nrm.x * 2.18 + tan.x * 0.35; var rz := cz + nrm.y * 2.18 + tan.y * 0.35
				if road_at_world(rx, rz, bytes, origin_x, origin_y) < 35 and road_at_world(rx + tan.x * 0.65, rz + tan.y * 0.65, bytes, origin_x, origin_y) < 35 and road_at_world(rx - tan.x * 0.65, rz - tan.y * 0.65, bytes, origin_x, origin_y) < 35:
					var rhash := fmod(absf(sin(rx * 12.9898 + rz * 78.233) * 43758.5453), 1.0)
					var rsc := lerpf(0.72, 0.95, rhash)
					rubble_xfs.append(Transform3D(Basis(Vector3.UP, yaw + (rhash - 0.5) * 0.7).scaled(Vector3(rsc, lerpf(0.70, 0.92, rhash), rsc)), Vector3(rx, 0.0, rz)))
					placed_r += 1

	for pair in [[fort_barricade_mmi, fort_xfs], [yard_props_mmi, prop_xfs], [rubble_props_mmi, rubble_xfs]]:
		var mmi: MultiMeshInstance3D = pair[0]
		if mmi == null: continue
		var arr: Array[Transform3D] = pair[1]
		if mmi.multimesh.instance_count != arr.size(): mmi.multimesh.instance_count = arr.size()
		for i in range(arr.size()):
			mmi.multimesh.set_instance_transform(i, arr[i])

	if viaduct_abutment_mmi != null:
		var rbuf: PackedFloat32Array = cached_arch_bufs.get(44, PackedFloat32Array())
		var rcnt := rbuf.size() / 16
		var rail_tiles: Dictionary = {}
		for ri in range(rcnt):
			var ro := ri * 16
			rail_tiles[Vector2i(int(roundf(rbuf[ro + 3] - 0.5)), int(roundf(rbuf[ro + 11] - 0.5)))] = true
		var abut_xfs: Array[Transform3D] = []
		for rk in rail_tiles.keys():
			var gpos: Vector2i = rk
			var wx := float(gpos.x) + 0.5; var wz := float(gpos.y) + 0.5
			if not rail_tiles.has(gpos + Vector2i(-1, 0)):
				abut_xfs.append(Transform3D(Basis(Vector3.UP, 0.0), Vector3(wx - 0.65, 0.0, wz)))
			if not rail_tiles.has(gpos + Vector2i(1, 0)):
				abut_xfs.append(Transform3D(Basis(Vector3.UP, PI), Vector3(wx + 0.65, 0.0, wz)))
		var amm := viaduct_abutment_mmi.multimesh
		if amm.instance_count != abut_xfs.size(): amm.instance_count = abut_xfs.size()
		for ai in range(abut_xfs.size()):
			amm.set_instance_transform(ai, abut_xfs[ai])


func rebuild_pipe_valve_wheels(cached_art_bufs: Dictionary, cached_arch_bufs: Dictionary, surface_bytes: PackedByteArray) -> void:
	if pipe_wheel_mmi == null:
		return
	var pbuf: PackedFloat32Array = cached_art_bufs.get(4, PackedFloat32Array())
	var cnt := pbuf.size() / 16
	var origin_x: int = main.world_renderer.win_origin_x
	var origin_y: int = main.world_renderer.win_origin_y
	var pipe_rev: int = main.world_renderer.last_pipe_rev
	var n22: int = (cached_arch_bufs.get(22, PackedFloat32Array()) as PackedFloat32Array).size() / 16
	var n23: int = (cached_arch_bufs.get(23, PackedFloat32Array()) as PackedFloat32Array).size() / 16
	var n31: int = (cached_arch_bufs.get(31, PackedFloat32Array()) as PackedFloat32Array).size() / 16
	var sig := (cnt * 73856093) ^ (origin_x * 19349663) ^ (origin_y * 83492791) ^ (pipe_rev * 16777619) ^ (n22 * 4099) ^ (n31 * 8191) ^ (n23 * 16381)
	for i in range(0, mini(cnt, 24)):
		sig = sig * 31 + int(roundf(pbuf[i * 16 + 12] * 4.0))
	if sig == _last_pipe_sig:
		return
	_last_pipe_sig = sig
	var wheel_xfs: Array[Transform3D] = []
	var wheel_cs: Array[Color] = []
	var stanch_xfs: Array[Transform3D] = []
	var riser_map: Dictionary = {}
	var elbow_xfs: Array[Transform3D] = []
	var span_keys: Dictionary = {}
	for i in range(cnt):
		var o := i * 16
		span_keys[Vector2i(int(roundf(pbuf[o + 3] * 2.0)), int(roundf(pbuf[o + 11] * 2.0)))] = true

	for i in range(cnt):
		var o := i * 16
		var wx: float = pbuf[o + 3]; var wy: float = pbuf[o + 7] + 0.232; var wz: float = pbuf[o + 11]
		var along_x := absf(pbuf[o]) > 0.5
		var yaw := 0.0 if along_x else PI * 0.5
		var step := Vector2i(2, 0) if along_x else Vector2i(0, 2)
		var back := Vector2i(-1, 0) if along_x else Vector2i(0, -1)
		var perp := Vector2i(0, 1) if along_x else Vector2i(1, 0)
		var ck := Vector2i(int(roundf(wx * 2.0)), int(roundf(wz * 2.0)))
		var has_prev := span_keys.has(ck - step)
		var has_next := span_keys.has(ck + step)
		var has_perp_prev := span_keys.has(ck + back + perp) or span_keys.has(ck + back - perp)
		var has_perp_next := span_keys.has(ck - back + perp) or span_keys.has(ck - back - perp)
		var is_elbow := (has_perp_prev or has_perp_next)
		if pipe_riser_mmi != null:
			if not has_prev and not has_perp_prev and riser_map.size() < 256:
				var rp0 := Vector3(wx, 0.0, wz) + (Vector3(-0.46, 0.0, 0.0) if along_x else Vector3(0.0, 0.0, -0.46))
				var rk0 := Vector2i(int(roundf(rp0.x * 2.0)), int(roundf(rp0.z * 2.0)))
				if not riser_map.has(rk0):
					riser_map[rk0] = Transform3D(Basis(Vector3.UP, yaw), rp0)
			if not has_next and not has_perp_next and riser_map.size() < 256:
				var rp1 := Vector3(wx, 0.0, wz) + (Vector3(0.46, 0.0, 0.0) if along_x else Vector3(0.0, 0.0, 0.46))
				var rk1 := Vector2i(int(roundf(rp1.x * 2.0)), int(roundf(rp1.z * 2.0)))
				if not riser_map.has(rk1):
					riser_map[rk1] = Transform3D(Basis(Vector3.UP, yaw), rp1)
		if pipe_elbow_mmi != null and (is_elbow or has_perp_prev or has_perp_next) and elbow_xfs.size() < 96:
			elbow_xfs.append(Transform3D(Basis.IDENTITY, Vector3(wx, 0.0, wz)))
		if (is_elbow or (i % 14) == 6) and wheel_xfs.size() < 24:
			wheel_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, wy, wz) + (Vector3(0.0, 0.0, 0.30) if along_x else Vector3(0.30, 0.0, 0.0))))
			wheel_cs.append(Color(pbuf[o + 12], 0.0, 0.5, 0.0))
		if pipe_stanchion_mmi != null and stanch_xfs.size() < 256 and (has_prev or has_next):
			if road_at_world(wx, wz, surface_bytes, origin_x, origin_y) < 35:
				var prev_r := road_at_world(wx - (1.0 if along_x else 0.0), wz - (0.0 if along_x else 1.0), surface_bytes, origin_x, origin_y) >= 35
				var next_r := road_at_world(wx + (1.0 if along_x else 0.0), wz + (0.0 if along_x else 1.0), surface_bytes, origin_x, origin_y) >= 35
				if is_elbow or prev_r or next_r or (i % 4) == 0:
					stanch_xfs.append(Transform3D(Basis(Vector3.UP, yaw), Vector3(wx, 0.0, wz)))

	var riser_xfs: Array[Transform3D] = []
	for rv in riser_map.values():
		riser_xfs.append(rv)

	var pier_xfs: Array[Transform3D] = []
	if pipe_node_pier_mmi != null:
		var pier_scales := {
			22: Vector3(0.92, 1.0, 0.74),
			31: Vector3(0.68, 1.0, 0.58),
			23: Vector3(1.56, 1.0, 1.26),
		}
		for pk_node in [22, 31, 23]:
			var nbuf: PackedFloat32Array = cached_arch_bufs.get(pk_node, PackedFloat32Array())
			var psc: Vector3 = pier_scales[pk_node]
			for ni in range(nbuf.size() / 16):
				if pier_xfs.size() >= 256: break
				var no := ni * 16
				var pyaw := 0.0 if absf(nbuf[no]) > 0.5 else PI * 0.5
				pier_xfs.append(Transform3D(Basis(Vector3.UP, pyaw).scaled(psc), Vector3(nbuf[no + 3], 0.0, nbuf[no + 11])))

	var mm := pipe_wheel_mmi.multimesh
	if mm.instance_count != wheel_xfs.size(): mm.instance_count = wheel_xfs.size()
	for i in range(wheel_xfs.size()):
		mm.set_instance_transform(i, wheel_xfs[i])
		mm.set_instance_custom_data(i, wheel_cs[i])
	if pipe_stanchion_mmi != null:
		var smm := pipe_stanchion_mmi.multimesh
		if smm.instance_count != stanch_xfs.size(): smm.instance_count = stanch_xfs.size()
		for i in range(stanch_xfs.size()): smm.set_instance_transform(i, stanch_xfs[i])
	if pipe_riser_mmi != null:
		var rmm := pipe_riser_mmi.multimesh
		if rmm.instance_count != riser_xfs.size(): rmm.instance_count = riser_xfs.size()
		for i in range(riser_xfs.size()): rmm.set_instance_transform(i, riser_xfs[i])
	if pipe_node_pier_mmi != null:
		var pmm_n := pipe_node_pier_mmi.multimesh
		if pmm_n.instance_count != pier_xfs.size(): pmm_n.instance_count = pier_xfs.size()
		for i in range(pier_xfs.size()): pmm_n.set_instance_transform(i, pier_xfs[i])
	if pipe_elbow_mmi != null:
		var emm := pipe_elbow_mmi.multimesh
		if emm.instance_count != elbow_xfs.size(): emm.instance_count = elbow_xfs.size()
		for i in range(elbow_xfs.size()): emm.set_instance_transform(i, elbow_xfs[i])
