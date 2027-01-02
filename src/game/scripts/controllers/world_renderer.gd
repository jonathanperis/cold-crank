extends Node

## Manages 3D archetype MultiMeshes, Meshoptimizer multi-LOD extraction,
## frustum-culled LOD bucketing, citizen contact shadows, VFX layers, tracers,
## sliding 128x128 surface/overlay textures, ghost preview, and revision-gated FFI uploads.

const OVERLAY_SIZE := 128
const DYN_ARCH_KINDS := [10, 11, 12, 13, 14, 30, 39, 40, 41, 46, 47, 48, 49, 50]
const CIT_KINDS := [10, 11, 12, 13, 14]
const PIPE_ARCH_KINDS := [22, 23, 31]
const NO_SHADOW_ARCH_KINDS := [10, 11, 12, 13, 14, 22, 23, 31, 44]
const NO_SHADOW_ART_PARTS := [2, 3, 4, 9]

var main: Node3D = null
var use_glb_rig: bool = true
var archetype_rig: Node3D = null
var archetype_mmis: Dictionary = {}
var archetype_lod_mmis: Dictionary = {} # kind -> Array[MultiMeshInstance3D]
var archetype_shadow_mmis: Dictionary = {} # kind -> MultiMeshInstance3D (compact LOD2 shadow proxy)
var articulated_mmis: Dictionary = {}
var articulated_lod_mmis: Dictionary = {} # pk -> Array[MultiMeshInstance3D]
var archetype_meshes: Dictionary = {}
var citizen_shadows_mmi: MultiMeshInstance3D = null
var _pipe_lod1_mat: ShaderMaterial = null
var _pipe_shadow_proxy_mmi: MultiMeshInstance3D = null
var _shadow_proxy_mat: StandardMaterial3D = null

var brutalist_mat: ShaderMaterial = null
var citizen_mat: ShaderMaterial = null
var baked_brutalist_mats: Array[ShaderMaterial] = []
var baked_citizen_mats: Array[ShaderMaterial] = []
var box_emissive_mat: ShaderMaterial = null
var smoke_vfx_mat: ShaderMaterial = null
var fire_vfx_mat: ShaderMaterial = null
var headlight_mat: ShaderMaterial = null
var tracer_mmi: MultiMeshInstance3D = null
var unit_status_bars_mmi: MultiMeshInstance3D = null
var active_tracers: Array[Dictionary] = []
var pbr_textures_loaded: int = 0

var ghost_mat: StandardMaterial3D = null
var ghost_default_mesh: Mesh = null
var ghost_square_frame: MeshInstance3D = null
var ghost_frame_mat: StandardMaterial3D = null
var last_ghost_kind: int = -1
var _last_ghost_tile: Vector2i = Vector2i(999999, 999999)
var _last_ghost_valid_kind: int = -1
var _last_ghost_bld_rev: int = -1
var _last_ghost_tick: int = -1
var _last_ghost_valid: bool = false
var _last_ghost_ms: int = -1000

var win_origin_x: int = -64
var win_origin_y: int = -64
var last_stream_chunk: Vector2i = Vector2i(99999, 99999)
var overlay_dirty: bool = true
var overlay_timer: float = 0.0
var surface_timer: float = 0.0

var overlay_image: Image = null
var overlay_texture: ImageTexture = null
var surface_image: Image = null
var surface_texture: ImageTexture = null
var last_surface_bytes: PackedByteArray = PackedByteArray()

var cached_arch_bufs: Dictionary = {}
var cached_art_bufs: Dictionary = {}
var last_bld_rev: int = -1
var last_pipe_rev: int = -1
var last_surf_rev: int = -1
var last_sim_tick: int = -1
var selection_dirty: bool = true
var debug_ffi_uploads: int = 0

var _last_cull_cam_pos: Vector3 = Vector3(99999.0, 99999.0, 99999.0)
var _last_cull_cam_fwd: Vector3 = Vector3.ZERO
var _last_cull_vp_size: Vector2 = Vector2.ZERO
var _last_cull_fov: float = -1.0
var _is_headless: bool = false


func setup(p_main: Node3D) -> void:
	main = p_main
	_is_headless = (DisplayServer.get_name() == "headless")
	_setup_multimeshes()


func _make_box_multimesh_mat(box_size: Vector3, mat: Material) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var mesh := BoxMesh.new()
	mesh.size = box_size
	mesh.material = mat
	mm.mesh = mesh
	return mm


func _setup_multimeshes() -> void:
	var brutalist_shader := load("res://shaders/building_greybox.gdshader") as Shader
	var b_mat := ShaderMaterial.new()
	b_mat.shader = brutalist_shader
	main._buildings_mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), b_mat)
	main._details_mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), b_mat)
	main._vehicles_mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), b_mat)

	var c_mat := StandardMaterial3D.new()
	c_mat.vertex_color_use_as_albedo = true
	c_mat.roughness = 0.65
	main._citizens_mmi.multimesh = _make_box_multimesh_mat(Vector3(0.45, 0.9, 0.45), c_mat)

	ghost_mat = StandardMaterial3D.new()
	ghost_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ghost_mat.albedo_color = Color(main.CYAN.r, main.CYAN.g, main.CYAN.b, 0.45)
	main._ghost_preview.material_override = ghost_mat
	ghost_default_mesh = main._ghost_preview.mesh

	ghost_frame_mat = StandardMaterial3D.new()
	ghost_frame_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ghost_frame_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ghost_frame_mat.albedo_color = Color(main.CYAN.r, main.CYAN.g, main.CYAN.b, 0.85)
	var st_gf := SurfaceTool.new()
	st_gf.begin(Mesh.PRIMITIVE_TRIANGLES)
	var gf_h := 2.10
	var gf_t := 0.14
	main.urban_dressing.append_st_box(st_gf, Vector3(0.0, 0.08, -gf_h), Vector3(gf_h * 2.0 + gf_t, 0.08, gf_t), Color.WHITE)
	main.urban_dressing.append_st_box(st_gf, Vector3(0.0, 0.08, gf_h), Vector3(gf_h * 2.0 + gf_t, 0.08, gf_t), Color.WHITE)
	main.urban_dressing.append_st_box(st_gf, Vector3(-gf_h, 0.08, 0.0), Vector3(gf_t, 0.08, gf_h * 2.0), Color.WHITE)
	main.urban_dressing.append_st_box(st_gf, Vector3(gf_h, 0.08, 0.0), Vector3(gf_t, 0.08, gf_h * 2.0), Color.WHITE)
	st_gf.generate_normals()
	ghost_square_frame = MeshInstance3D.new()
	ghost_square_frame.name = "GhostSquareFrame"
	ghost_square_frame.mesh = st_gf.commit()
	ghost_square_frame.material_override = ghost_frame_mat
	ghost_square_frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ghost_square_frame.visible = false
	main.add_child(ghost_square_frame)

	box_emissive_mat = b_mat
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


func _decode_lod_indices(idx_bytes: PackedByteArray, vertex_count: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	if vertex_count <= 65535:
		var count := idx_bytes.size() / 2
		if count <= 0 or (count % 3) != 0:
			return out
		out.resize(count)
		for i in range(count):
			out[i] = idx_bytes.decode_u16(i * 2)
	else:
		var count := idx_bytes.size() / 4
		if count <= 0 or (count % 3) != 0:
			return out
		out.resize(count)
		for i in range(count):
			out[i] = idx_bytes.decode_u32(i * 4)
	return out


func _make_lod_array_mesh(base_am: ArrayMesh, base_arrays: Array, idx_arr: PackedInt32Array, mat: Material) -> ArrayMesh:
	var v_src: PackedVector3Array = base_arrays[Mesh.ARRAY_VERTEX]
	var vcnt := v_src.size()
	if vcnt == 0 or idx_arr.is_empty():
		return base_am
	var remap := PackedInt32Array()
	remap.resize(vcnt)
	remap.fill(-1)
	var order := PackedInt32Array()
	var new_idx := PackedInt32Array()
	new_idx.resize(idx_arr.size())
	var used := 0
	for i in range(idx_arr.size()):
		var old_v := idx_arr[i]
		if old_v < 0 or old_v >= vcnt:
			return base_am
		var nv := remap[old_v]
		if nv == -1:
			nv = used
			remap[old_v] = nv
			order.append(old_v)
			used += 1
		new_idx[i] = nv

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var v_dst := PackedVector3Array()
	v_dst.resize(used)
	for ni in range(used):
		v_dst[ni] = v_src[order[ni]]
	arrays[Mesh.ARRAY_VERTEX] = v_dst

	if base_arrays[Mesh.ARRAY_NORMAL] is PackedVector3Array and (base_arrays[Mesh.ARRAY_NORMAL] as PackedVector3Array).size() == vcnt:
		var n_src: PackedVector3Array = base_arrays[Mesh.ARRAY_NORMAL]
		var n_dst := PackedVector3Array()
		n_dst.resize(used)
		for ni in range(used):
			n_dst[ni] = n_src[order[ni]]
		arrays[Mesh.ARRAY_NORMAL] = n_dst

	if base_arrays[Mesh.ARRAY_TANGENT] is PackedFloat32Array and (base_arrays[Mesh.ARRAY_TANGENT] as PackedFloat32Array).size() == vcnt * 4:
		var t_src: PackedFloat32Array = base_arrays[Mesh.ARRAY_TANGENT]
		var t_dst := PackedFloat32Array()
		t_dst.resize(used * 4)
		for ni in range(used):
			var oi4 := order[ni] * 4
			var ni4 := ni * 4
			t_dst[ni4] = t_src[oi4]
			t_dst[ni4 + 1] = t_src[oi4 + 1]
			t_dst[ni4 + 2] = t_src[oi4 + 2]
			t_dst[ni4 + 3] = t_src[oi4 + 3]
		arrays[Mesh.ARRAY_TANGENT] = t_dst

	if base_arrays[Mesh.ARRAY_COLOR] is PackedColorArray and (base_arrays[Mesh.ARRAY_COLOR] as PackedColorArray).size() == vcnt:
		var c_src: PackedColorArray = base_arrays[Mesh.ARRAY_COLOR]
		var c_dst := PackedColorArray()
		c_dst.resize(used)
		for ni in range(used):
			c_dst[ni] = c_src[order[ni]]
		arrays[Mesh.ARRAY_COLOR] = c_dst

	if base_arrays[Mesh.ARRAY_TEX_UV] is PackedVector2Array and (base_arrays[Mesh.ARRAY_TEX_UV] as PackedVector2Array).size() == vcnt:
		var u_src: PackedVector2Array = base_arrays[Mesh.ARRAY_TEX_UV]
		var u_dst := PackedVector2Array()
		u_dst.resize(used)
		for ni in range(used):
			u_dst[ni] = u_src[order[ni]]
		arrays[Mesh.ARRAY_TEX_UV] = u_dst

	if base_arrays[Mesh.ARRAY_TEX_UV2] is PackedVector2Array and (base_arrays[Mesh.ARRAY_TEX_UV2] as PackedVector2Array).size() == vcnt:
		var u2_src: PackedVector2Array = base_arrays[Mesh.ARRAY_TEX_UV2]
		var u2_dst := PackedVector2Array()
		u2_dst.resize(used)
		for ni in range(used):
			u2_dst[ni] = u2_src[order[ni]]
		arrays[Mesh.ARRAY_TEX_UV2] = u2_dst

	arrays[Mesh.ARRAY_INDEX] = new_idx
	var lod_am := ArrayMesh.new()
	lod_am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	lod_am.surface_set_material(0, mat)
	lod_am.custom_aabb = base_am.get_aabb()
	return lod_am


func _append_cyl_x(st: SurfaceTool, center: Vector3, r: float, length: float, segs: int, col: Color, ao: float = 0.84) -> void:
	var hx := length * 0.5
	var left_c := center + Vector3(-hx, 0.0, 0.0)
	var right_c := center + Vector3(hx, 0.0, 0.0)
	st.set_color(col)
	st.set_uv2(Vector2(ao, 0.25))
	for i in range(segs):
		var a0 := (float(i) / float(segs)) * TAU
		var a1 := (float(i + 1) / float(segs)) * TAU
		var p0 := Vector3(0.0, cos(a0) * r, sin(a0) * r)
		var p1 := Vector3(0.0, cos(a1) * r, sin(a1) * r)
		var u0 := float(i) / float(segs)
		var u1 := float(i + 1) / float(segs)
		st.set_uv(Vector2(0.0, u0)); st.add_vertex(left_c + p0)
		st.set_uv(Vector2(1.0, u0)); st.add_vertex(right_c + p0)
		st.set_uv(Vector2(1.0, u1)); st.add_vertex(right_c + p1)
		st.set_uv(Vector2(0.0, u0)); st.add_vertex(left_c + p0)
		st.set_uv(Vector2(1.0, u1)); st.add_vertex(right_c + p1)
		st.set_uv(Vector2(0.0, u1)); st.add_vertex(left_c + p1)


func _build_pipe_lod1_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_cyl_x(st, Vector3(0.0, 0.23, -0.115), 0.105, 1.0, 6, Color(0.22, 0.26, 0.30, 0.80), 0.86)
	_append_cyl_x(st, Vector3(0.0, 0.23, 0.115), 0.092, 1.0, 6, Color(0.18, 0.22, 0.26, 0.80), 0.82)
	main.urban_dressing.append_st_box(st, Vector3(0.0, 0.23, 0.0), Vector3(0.14, 0.26, 0.44), Color(0.14, 0.17, 0.21, 0.82), 0.84)
	st.generate_normals()
	var pm := st.commit()
	if _pipe_lod1_mat == null and brutalist_mat != null:
		_pipe_lod1_mat = brutalist_mat.duplicate() as ShaderMaterial
		_pipe_lod1_mat.set_shader_parameter("is_pipe_asset", 1.0)
		baked_brutalist_mats.append(_pipe_lod1_mat)
	if _pipe_lod1_mat != null:
		pm.surface_set_material(0, _pipe_lod1_mat)
	pm.custom_aabb = AABB(Vector3(-0.5, 0.0, -0.228), Vector3(1.0, 0.46, 0.456))
	return pm


func _build_rail_lod1_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	main.urban_dressing.append_st_box(st, Vector3(0.0, 0.06, 0.0), Vector3(1.0, 0.12, 1.78), Color(0.14, 0.15, 0.17, 1.0), 0.78)
	main.urban_dressing.append_st_box(st, Vector3(0.0, 0.17, -0.58), Vector3(1.0, 0.11, 0.12), Color(0.28, 0.32, 0.37, 0.80), 0.88)
	main.urban_dressing.append_st_box(st, Vector3(0.0, 0.17, 0.58), Vector3(1.0, 0.11, 0.12), Color(0.28, 0.32, 0.37, 0.80), 0.88)
	st.generate_normals()
	var rm := st.commit()
	if brutalist_mat != null:
		rm.surface_set_material(0, brutalist_mat)
	rm.custom_aabb = AABB(Vector3(-0.505, 0.0, -0.965), Vector3(1.01, 0.24, 1.899))
	return rm


func _pick_lod_tris(cands: Array, max_tris: int, min_tris: int = 0) -> Dictionary:
	var best_under: Dictionary = {}
	var best_under_t := -1
	var smallest: Dictionary = {}
	var smallest_t := 99999999
	for c in cands:
		var t: int = c["tris"]
		if t < smallest_t and t >= min_tris:
			smallest_t = t
			smallest = c
		if t <= max_tris and t >= min_tris and t > best_under_t:
			best_under_t = t
			best_under = c
	if not best_under.is_empty():
		return best_under
	return smallest


func _build_lod_meshes(am: ArrayMesh, mat: Material, is_cit: bool, is_pipe: bool, kind_or_pk: int = -1, is_part: bool = false) -> Array[ArrayMesh]:
	var out: Array[ArrayMesh] = []
	if am.get_surface_count() == 0:
		out.append(am)
		return out
	var surf := RenderingServer.mesh_get_surface(am.get_rid(), 0)
	var vcnt := int(surf.get("vertex_count", 0))
	var idx_sz := 2 if vcnt <= 65535 else 4
	var base_ib: PackedByteArray = surf.get("index_data", PackedByteArray())
	var base_tris := (base_ib.size() / idx_sz) / 3
	var lods: Array = surf.get("lods", [])
	if lods.is_empty() or vcnt <= 0:
		out.append(am)
		return out
	var base_arrays := am.surface_get_arrays(0)
	if base_arrays.is_empty():
		out.append(am)
		return out
	var cands: Array = []
	for ld in lods:
		var ib: PackedByteArray = ld["index_data"]
		var tris := (ib.size() / idx_sz) / 3
		if tris > 0 and ((ib.size() / idx_sz) % 3) == 0:
			cands.append({"tris": tris, "bytes": ib})
	if cands.is_empty():
		out.append(am)
		return out

	if is_cit:
		var p0 := _pick_lod_tris(cands, 1200, 400)
		var p1 := _pick_lod_tris(cands, 480, 100)
		var p2 := _pick_lod_tris(cands, 180, 12)
		for p in [p0, p1, p2]:
			if not p.is_empty():
				var ia := _decode_lod_indices(p["bytes"], vcnt)
				out.append(_make_lod_array_mesh(am, base_arrays, ia, mat) if ia.size() > 0 else am)
			else:
				out.append(am)
	elif is_part and kind_or_pk == 4:
		var pp0 := _pick_lod_tris(cands, 900, 200)
		if not pp0.is_empty():
			var ia0 := _decode_lod_indices(pp0["bytes"], vcnt)
			out.append(_make_lod_array_mesh(am, base_arrays, ia0, mat) if ia0.size() > 0 else am)
		else:
			out.append(am)
		out.append(_build_pipe_lod1_mesh())
	elif not is_part and kind_or_pk == 44:
		var rl0 := _pick_lod_tris(cands, 700, 120)
		if not rl0.is_empty():
			var ia_r := _decode_lod_indices(rl0["bytes"], vcnt)
			out.append(_make_lod_array_mesh(am, base_arrays, ia_r, mat) if ia_r.size() > 0 else am)
		else:
			out.append(am)
		out.append(_build_rail_lod1_mesh())
	elif is_pipe:
		var pp0 := _pick_lod_tris(cands, 1200, 100)
		var pp1 := _pick_lod_tris(cands, 700, 12)
		for p in [pp0, pp1]:
			if not p.is_empty():
				var ia := _decode_lod_indices(p["bytes"], vcnt)
				out.append(_make_lod_array_mesh(am, base_arrays, ia, mat) if ia.size() > 0 else am)
			else:
				out.append(am)
	else:
		if base_tris > 7500:
			var b0 := _pick_lod_tris(cands, 6500, 1200)
			if not b0.is_empty():
				var ia0 := _decode_lod_indices(b0["bytes"], vcnt)
				out.append(_make_lod_array_mesh(am, base_arrays, ia0, mat) if ia0.size() > 0 else am)
			else:
				out.append(am)
		else:
			out.append(am)
		var b1 := _pick_lod_tris(cands, 2200, 150)
		var b2 := _pick_lod_tris(cands, 950, 12)
		for p in [b1, b2]:
			if not p.is_empty():
				var ia := _decode_lod_indices(p["bytes"], vcnt)
				out.append(_make_lod_array_mesh(am, base_arrays, ia, mat) if ia.size() > 0 else am)
			else:
				out.append(am)
	return out


func _setup_archetype_glb_rig() -> void:
	if not use_glb_rig:
		return
	var pbr_sh := load("res://shaders/brutalist_pbr.gdshader") as Shader
	var cit_sh := load("res://shaders/citizens_animated.gdshader") as Shader
	if pbr_sh == null or cit_sh == null:
		use_glb_rig = false
		return

	brutalist_mat = ShaderMaterial.new()
	brutalist_mat.shader = pbr_sh
	citizen_mat = ShaderMaterial.new()
	citizen_mat.shader = cit_sh
	_load_m7_pbr_textures()

	archetype_rig = Node3D.new()
	archetype_rig.name = "ArchetypeMeshRig"
	main.add_child(archetype_rig)
	_shadow_proxy_mat = StandardMaterial3D.new()
	_shadow_proxy_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_shadow_proxy_mat.albedo_color = Color(0.0, 0.0, 0.0, 1.0)

	for kind in main.ARCHETYPE_GLB_MAP.keys():
		var stem: String = main.ARCHETYPE_GLB_MAP[kind]
		var am := _extract_glb_mesh("res://assets/meshes/%s.glb" % stem)
		if am == null:
			continue
		var is_cit: bool = kind in CIT_KINDS
		var is_pipe: bool = (kind in PIPE_ARCH_KINDS) or kind == 44
		var base_mat: ShaderMaterial = citizen_mat if is_cit else brutalist_mat
		var pmode: float = 2.0 if (kind in PIPE_ARCH_KINDS) else 0.0
		var mat: ShaderMaterial = _bind_mesh_material(am, base_mat, is_cit, kind, pmode)
		for s in range(am.get_surface_count()):
			am.surface_set_material(s, mat)
		archetype_meshes[kind] = am

		var lod_meshes := _build_lod_meshes(am, mat, is_cit, is_pipe, kind, false)
		var mmi_list: Array[MultiMeshInstance3D] = []
		var base_no_shadow: bool = kind in NO_SHADOW_ARCH_KINDS
		for li in range(lod_meshes.size()):
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = false
			mm.use_custom_data = true
			mm.mesh = lod_meshes[li]
			var mmi := MultiMeshInstance3D.new()
			mmi.name = "Arch_%d_%s%s" % [kind, stem, "" if li == 0 else ("_L%d" % li)]
			mmi.multimesh = mm
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			archetype_rig.add_child(mmi)
			mmi_list.append(mmi)
		archetype_mmis[kind] = mmi_list[0]
		archetype_lod_mmis[kind] = mmi_list
		if not base_no_shadow and not lod_meshes.is_empty():
			var smm := MultiMesh.new()
			smm.transform_format = MultiMesh.TRANSFORM_3D
			smm.use_colors = false
			smm.use_custom_data = true
			smm.mesh = lod_meshes[lod_meshes.size() - 1]
			var smmi := MultiMeshInstance3D.new()
			smmi.name = "Arch_%d_%s_Shadow" % [kind, stem]
			smmi.multimesh = smm
			smmi.material_override = _shadow_proxy_mat
			smmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			archetype_rig.add_child(smmi)
			archetype_shadow_mmis[kind] = smmi

	for pk in main.ARTICULATED_GLB_MAP.keys():
		if pk == 7 or pk == 8:
			continue
		var stem: String = main.ARTICULATED_GLB_MAP[pk]
		var am := _extract_glb_mesh("res://assets/meshes/%s.glb" % stem)
		if am == null:
			continue
		var is_pipe: bool = (pk == 4)
		var mat: ShaderMaterial = _bind_mesh_material(am, brutalist_mat, false, -1, 1.0 if is_pipe else 0.0)
		for s in range(am.get_surface_count()):
			am.surface_set_material(s, mat)
		var lod_meshes := _build_lod_meshes(am, mat, false, is_pipe, pk, true)
		var p_list: Array[MultiMeshInstance3D] = []
		var p_no_shadow: bool = pk in NO_SHADOW_ART_PARTS
		for li in range(lod_meshes.size()):
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = false
			mm.use_custom_data = true
			mm.mesh = lod_meshes[li]
			var mmi := MultiMeshInstance3D.new()
			mmi.name = "Part_%d_%s%s" % [pk, stem, "" if li == 0 else ("_L%d" % li)]
			mmi.multimesh = mm
			if p_no_shadow or li >= 2:
				mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			archetype_rig.add_child(mmi)
			p_list.append(mmi)
		articulated_mmis[pk] = p_list[0]
		articulated_lod_mmis[pk] = p_list
		if pk == 4 and p_list.size() >= 2:
			var psm := MultiMesh.new()
			psm.transform_format = MultiMesh.TRANSFORM_3D
			psm.use_colors = false
			psm.use_custom_data = true
			psm.mesh = p_list[p_list.size() - 1].multimesh.mesh
			_pipe_shadow_proxy_mmi = MultiMeshInstance3D.new()
			_pipe_shadow_proxy_mmi.name = "Part_4_pipe_Shadow"
			_pipe_shadow_proxy_mmi.multimesh = psm
			_pipe_shadow_proxy_mmi.material_override = _shadow_proxy_mat
			_pipe_shadow_proxy_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			archetype_rig.add_child(_pipe_shadow_proxy_mmi)

	_setup_citizen_contact_shadows()
	_setup_m7_vfx_layers()
	main.urban_dressing.setup(main, archetype_rig, brutalist_mat)

	for pk in [5, 6]:
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "OverlayPart_%d" % pk
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmi.multimesh = _make_box_multimesh_mat(Vector3(1.0, 1.0, 1.0), box_emissive_mat)
		archetype_rig.add_child(mmi)
		articulated_mmis[pk] = mmi

	main._buildings_mmi.visible = false
	main._details_mmi.visible = false
	main._citizens_mmi.visible = false
	main._vehicles_mmi.visible = false


func _setup_citizen_contact_shadows() -> void:
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
	grad.colors = PackedColorArray([
		Color(0.02, 0.03, 0.05, 0.52),
		Color(0.02, 0.03, 0.05, 0.22),
		Color(0.02, 0.03, 0.05, 0.0),
	])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(0.5, 0.0)
	tex.width = 32
	tex.height = 32

	var qm := QuadMesh.new()
	qm.size = Vector2(0.62, 0.62)
	qm.orientation = PlaneMesh.FACE_Y
	var smat := StandardMaterial3D.new()
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.albedo_texture = tex
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	qm.material = smat

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = qm
	citizen_shadows_mmi = MultiMeshInstance3D.new()
	citizen_shadows_mmi.name = "CitizenShadowsMmi"
	citizen_shadows_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	citizen_shadows_mmi.multimesh = mm
	archetype_rig.add_child(citizen_shadows_mmi)


func _bind_mesh_material(am: Mesh, base_mat: ShaderMaterial, is_cit: bool, kind: int = -1, pipe_mode: float = 0.0) -> ShaderMaterial:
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
			if not is_cit and sm.emission_texture != null:
				dup.set_shader_parameter("baked_emission_tex", sm.emission_texture)
				dup.set_shader_parameter("has_baked_emission", 1.0)
			if not is_cit and kind == 21:
				dup.set_shader_parameter("pumpjack_anim", 1.0)
			if not is_cit and pipe_mode > 0.5:
				dup.set_shader_parameter("is_pipe_asset", pipe_mode)
			if not is_cit and surface_texture != null:
				dup.set_shader_parameter("surface_tex", surface_texture)
				dup.set_shader_parameter("has_surface_tex", 1.0)
				dup.set_shader_parameter("surface_origin", Vector2(float(win_origin_x), float(win_origin_y)))
				dup.set_shader_parameter("surface_span", float(OVERLAY_SIZE))
			if is_cit:
				if kind == 13 or kind == 14:
					dup.set_shader_parameter("arm_swing_scale", 0.0)
				baked_citizen_mats.append(dup)
			else:
				baked_brutalist_mats.append(dup)
			return dup
	return base_mat


func _load_m7_pbr_textures() -> void:
	pbr_textures_loaded = 0
	var paths := {
		"concrete_detail_tex": "res://assets/textures/brutalist_concrete_detail.png",
		"concrete_normal_tex": "res://assets/textures/brutalist_concrete_normal.png",
		"steel_detail_tex": "res://assets/textures/brutalist_steel_detail.png",
		"steel_normal_tex": "res://assets/textures/brutalist_steel_normal.png",
	}
	var loaded_all := true
	for param in paths.keys():
		var tex := load(paths[param]) as Texture2D
		if tex != null:
			brutalist_mat.set_shader_parameter(param, tex)
			pbr_textures_loaded += 1
		else:
			loaded_all = false
	brutalist_mat.set_shader_parameter("has_pbr_maps", 1.0 if loaded_all else 0.0)

	if ResourceLoader.exists("res://assets/textures/brutalist_snow_detail.png"):
		var sdet := load("res://assets/textures/brutalist_snow_detail.png") as Texture2D
		if sdet != null:
			brutalist_mat.set_shader_parameter("snow_detail_tex", sdet)
			brutalist_mat.set_shader_parameter("has_snow_detail", 1.0)
			pbr_textures_loaded += 1

	var snow_n := load("res://assets/textures/brutalist_snow_normal.png") as Texture2D
	var gmat := main._ground_mesh.material_override as ShaderMaterial
	if gmat != null:
		if snow_n != null:
			gmat.set_shader_parameter("snow_normal_tex", snow_n)
			gmat.set_shader_parameter("has_snow_normal", 1.0)
			pbr_textures_loaded += 1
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
				pbr_textures_loaded += 1


func _setup_m7_vfx_layers() -> void:
	var smoke_sh := load("res://shaders/vfx_smoke.gdshader") as Shader
	var fire_sh := load("res://shaders/vfx_fire.gdshader") as Shader
	var hl_sh := load("res://shaders/headlight_pool.gdshader") as Shader

	if fire_sh != null:
		fire_vfx_mat = ShaderMaterial.new()
		fire_vfx_mat.shader = fire_sh
		var qf := QuadMesh.new()
		qf.size = Vector2(2.8, 2.8)
		qf.material = fire_vfx_mat
		var mmf := MultiMesh.new()
		mmf.transform_format = MultiMesh.TRANSFORM_3D
		mmf.use_colors = false
		mmf.use_custom_data = true
		mmf.mesh = qf
		var mmif := MultiMeshInstance3D.new()
		mmif.name = "VfxFireBillboards"
		mmif.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmif.multimesh = mmf
		archetype_rig.add_child(mmif)
		articulated_mmis[7] = mmif

	if smoke_sh != null:
		smoke_vfx_mat = ShaderMaterial.new()
		smoke_vfx_mat.shader = smoke_sh
		var qs := QuadMesh.new()
		qs.size = Vector2(2.8, 2.8)
		qs.material = smoke_vfx_mat
		var mms := MultiMesh.new()
		mms.transform_format = MultiMesh.TRANSFORM_3D
		mms.use_colors = false
		mms.use_custom_data = true
		mms.mesh = qs
		var mmis := MultiMeshInstance3D.new()
		mmis.name = "VfxSmokeBillboards"
		mmis.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmis.multimesh = mms
		archetype_rig.add_child(mmis)
		articulated_mmis[8] = mmis

	if hl_sh != null:
		headlight_mat = ShaderMaterial.new()
		headlight_mat.shader = hl_sh
		var qh := QuadMesh.new()
		qh.size = Vector2(1.0, 1.0)
		qh.orientation = PlaneMesh.FACE_Y
		qh.material = headlight_mat
		var mmh := MultiMesh.new()
		mmh.transform_format = MultiMesh.TRANSFORM_3D
		mmh.use_colors = false
		mmh.use_custom_data = true
		mmh.mesh = qh
		var mmih := MultiMeshInstance3D.new()
		mmih.name = "VfxHeadlightPools"
		mmih.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmih.multimesh = mmh
		archetype_rig.add_child(mmih)
		articulated_mmis[10] = mmih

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
	tracer_mmi = MultiMeshInstance3D.new()
	tracer_mmi.name = "CombatTracersMmi"
	tracer_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tracer_mmi.multimesh = tr_mm
	archetype_rig.add_child(tracer_mmi)

	if ResourceLoader.exists("res://shaders/unit_status_bar.gdshader"):
		var bar_sh := load("res://shaders/unit_status_bar.gdshader") as Shader
		if bar_sh != null:
			var bar_mat := ShaderMaterial.new()
			bar_mat.shader = bar_sh
			var qbar := QuadMesh.new()
			qbar.size = Vector2(1.42, 0.28)
			qbar.material = bar_mat
			var mmbar := MultiMesh.new()
			mmbar.transform_format = MultiMesh.TRANSFORM_3D
			mmbar.use_colors = false
			mmbar.use_custom_data = true
			mmbar.mesh = qbar
			unit_status_bars_mmi = MultiMeshInstance3D.new()
			unit_status_bars_mmi.name = "UnitStatusBarsMmi"
			unit_status_bars_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			unit_status_bars_mmi.multimesh = mmbar
			unit_status_bars_mmi.visible = false
			archetype_rig.add_child(unit_status_bars_mmi)


func update_unit_status_bars() -> void:
	if unit_status_bars_mmi == null or main.sim == null:
		return
	var packed: PackedFloat32Array = main.sim.get_unit_status_bars_packed()
	var n := packed.size() / 7
	var mm := unit_status_bars_mmi.multimesh
	if n == 0 and mm.instance_count == 0:
		return
	if mm.instance_count != n:
		mm.instance_count = n
	unit_status_bars_mmi.visible = n > 0
	if n == 0:
		return
	var buf := PackedFloat32Array()
	buf.resize(n * 16)
	for i in range(n):
		var o := i * 7
		var d := i * 16
		buf[d] = 1.0; buf[d + 1] = 0.0; buf[d + 2] = 0.0; buf[d + 3] = packed[o]
		buf[d + 4] = 0.0; buf[d + 5] = 1.0; buf[d + 6] = 0.0; buf[d + 7] = packed[o + 1]
		buf[d + 8] = 0.0; buf[d + 9] = 0.0; buf[d + 10] = 1.0; buf[d + 11] = packed[o + 2]
		buf[d + 12] = packed[o + 3]; buf[d + 13] = packed[o + 4]; buf[d + 14] = packed[o + 5]; buf[d + 15] = packed[o + 6]
	mm.buffer = buf


func update_combat_tracers(delta: float) -> void:
	if tracer_mmi == null or main.sim == null:
		return
	var evs: PackedFloat32Array = main.sim.drain_combat_vfx()
	var n := evs.size() / 6
	const MAX_ACTIVE_TRACERS := 192
	for i in range(n):
		if active_tracers.size() >= MAX_ACTIVE_TRACERS:
			break
		var o := i * 6
		var ev_k := int(evs[o])
		var dur := 0.75 if ev_k == 5 else (0.35 if ev_k >= 3 else 0.18)
		active_tracers.append({
			"kind": ev_k, "x0": evs[o + 1], "z0": evs[o + 2],
			"x1": evs[o + 3], "z1": evs[o + 4], "scale": evs[o + 5],
			"life": dur, "max_life": dur,
		})
	if active_tracers.is_empty():
		var mm_empty := tracer_mmi.multimesh
		if mm_empty.instance_count != 0:
			mm_empty.instance_count = 0
		return
	var keep: Array[Dictionary] = []
	for tr_ev in active_tracers:
		tr_ev["life"] = float(tr_ev["life"]) - delta
		if float(tr_ev["life"]) > 0.0:
			keep.append(tr_ev)
	active_tracers = keep
	var mm := tracer_mmi.multimesh
	if mm.instance_count != active_tracers.size():
		mm.instance_count = active_tracers.size()
	for i in range(active_tracers.size()):
		var ev: Dictionary = active_tracers[i]
		var frac := clampf(float(ev["life"]) / maxf(0.01, float(ev["max_life"])), 0.0, 1.0)
		var kind: int = ev["kind"]
		if kind == 5:
			var r_d: float = float(ev["scale"]) * (2.2 - frac * 1.35)
			var xf_d := Transform3D(Basis().scaled(Vector3(r_d, 1.2 * (1.15 - frac * 0.65), r_d * 5.0)), Vector3(float(ev["x1"]), 0.9 + (1.0 - frac) * 1.4, float(ev["z1"])))
			mm.set_instance_transform(i, xf_d)
			mm.set_instance_color(i, Color(0.76, 0.79, 0.83, frac * 0.65))
		elif kind >= 3:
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


func invalidate_render_caches() -> void:
	cached_arch_bufs.clear()
	cached_art_bufs.clear()
	last_bld_rev = -1
	last_pipe_rev = -1
	last_surf_rev = -1
	last_sim_tick = -1
	selection_dirty = true
	_last_cull_cam_pos = Vector3(99999.0, 99999.0, 99999.0)
	main.urban_dressing.reset_caches()


func _apply_mm(mm: MultiMesh, buf: PackedFloat32Array) -> void:
	var count := buf.size() / 16
	if count == 0 and mm.instance_count == 0:
		return
	debug_ffi_uploads += 1
	if mm.instance_count != count:
		mm.instance_count = count
	if count > 0 and buf.size() == count * 16:
		mm.buffer = buf


func _in_frustum(planes: Array[Plane], pos: Vector3, radius: float) -> bool:
	for pl in planes:
		if pl.distance_to(pos) > radius:
			return false
	return true


func _upload_lod_bucketed(
	mmi_list: Array[MultiMeshInstance3D],
	buf: PackedFloat32Array,
	cam_pos: Vector3,
	planes: Array[Plane],
	d1_sq: float,
	d2_sq: float,
	max_d_sq: float,
	cull_radius: float,
	shadow_out: Array[Vector3],
	collect_shadows: bool,
	shadow_proxy_mmi: MultiMeshInstance3D = null
) -> void:
	var n_lods := mmi_list.size()
	if _is_headless or n_lods <= 1 or planes.is_empty():
		_apply_mm(mmi_list[0].multimesh, buf)
		for li in range(1, n_lods):
			if mmi_list[li].multimesh.instance_count != 0:
				mmi_list[li].multimesh.instance_count = 0
		if shadow_proxy_mmi != null and shadow_proxy_mmi.multimesh.instance_count != 0:
			shadow_proxy_mmi.multimesh.instance_count = 0
		return

	var cnt := buf.size() / 16
	# Use distinct local PackedFloat32Array variables (refcount == 1) to eliminate Godot 4 O(N^2) CoW deep-copy churn!
	var b0 := PackedFloat32Array()
	var b1 := PackedFloat32Array()
	var b2 := PackedFloat32Array()
	var c0 := 0
	var c1 := 0
	var c2 := 0
	if cnt > 0:
		b0.resize(cnt * 16)
		if n_lods >= 2: b1.resize(cnt * 16)
		if n_lods >= 3: b2.resize(cnt * 16)
	var sh_bucket := PackedFloat32Array()
	if shadow_proxy_mmi != null and cnt > 0:
		sh_bucket.resize(cnt * 16)
	var sh_cursor := 0
	var focus_pos: Vector3 = main._camera_rig.global_position if main._camera_rig != null else cam_pos
	var sh_max_dsq: float = (2500.0 if shadow_proxy_mmi == _pipe_shadow_proxy_mmi else (9216.0 if (main.atmosphere != null and main.atmosphere.current_graphics_preset != "Steam Deck") else 5184.0))
	for i in range(cnt):
		var o := i * 16
		var px := buf[o + 3]
		var py := buf[o + 7]
		var pz := buf[o + 11]
		var pos := Vector3(px, py + 1.0, pz)
		var dsq := cam_pos.distance_squared_to(pos)
		var f_dsq := focus_pos.distance_squared_to(pos)
		if shadow_proxy_mmi != null and f_dsq <= sh_max_dsq:
			var ss := sh_cursor * 16
			sh_cursor += 1
			for k in range(16):
				sh_bucket[ss + k] = buf[o + k]
		if collect_shadows and f_dsq <= sh_max_dsq:
			shadow_out.append(Vector3(px, 0.165, pz))
		if dsq > max_d_sq:
			continue
		if not _in_frustum(planes, pos, cull_radius):
			continue
		var li := 0
		if n_lods >= 3:
			if dsq > d2_sq:
				li = 2
			elif dsq > d1_sq:
				li = 1
		elif n_lods == 2:
			if dsq > d1_sq:
				li = 1
		if li == 0:
			var s0 := c0 * 16
			c0 += 1
			for k in range(16):
				b0[s0 + k] = buf[o + k]
		elif li == 1:
			var s1 := c1 * 16
			c1 += 1
			for k in range(16):
				b1[s1 + k] = buf[o + k]
		else:
			var s2 := c2 * 16
			c2 += 1
			for k in range(16):
				b2[s2 + k] = buf[o + k]

	b0.resize(c0 * 16)
	_apply_mm(mmi_list[0].multimesh, b0)
	if n_lods >= 2:
		b1.resize(c1 * 16)
		_apply_mm(mmi_list[1].multimesh, b1)
	if n_lods >= 3:
		b2.resize(c2 * 16)
		_apply_mm(mmi_list[2].multimesh, b2)
	if shadow_proxy_mmi != null:
		sh_bucket.resize(sh_cursor * 16)
		_apply_mm(shadow_proxy_mmi.multimesh, sh_bucket)


func refresh_visuals() -> void:
	if main.sim == null:
		return
	if use_glb_rig and archetype_rig != null:
		var rev: PackedFloat32Array = main.sim.get_render_revisions()
		var bld_rev := int(rev[0]) if rev.size() >= 5 else -1
		var pipe_rev := int(rev[1]) if rev.size() >= 5 else -1
		var tick := int(rev[3]) if rev.size() >= 5 else -1
		var spd := int(rev[4]) if rev.size() >= 5 else 1
		# Never defeat bld_rev/pipe_rev gating with tick != last_sim_tick; static buildings & pipes only rebuild on rev changes!
		var force_all := cached_arch_bufs.is_empty()
		var bld_dirty := force_all or bld_rev != last_bld_rev
		var pipe_dirty := bld_dirty or pipe_rev != last_pipe_rev or not cached_art_bufs.has(4)
		var dyn_dirty := bld_dirty or tick != last_sim_tick or spd > 0 or selection_dirty or not cached_art_bufs.has(6)

		var cam: Camera3D = null
		var cam_pos := Vector3.ZERO
		var planes: Array[Plane] = []
		var cam_moved := false
		if not _is_headless and main._camera_rig != null:
			cam = main._camera_rig.get_node_or_null("Camera3D") as Camera3D
			if cam != null:
				cam_pos = cam.global_position
				var fwd := -cam.global_transform.basis.z
				var vp_sz := main.get_viewport().get_visible_rect().size if main.get_viewport() != null else Vector2.ZERO
				if cam_pos.distance_squared_to(_last_cull_cam_pos) > 2.25 or fwd.dot(_last_cull_cam_fwd) < 0.998 or vp_sz != _last_cull_vp_size or absf(cam.fov - _last_cull_fov) > 0.01:
					cam_moved = true
					_last_cull_cam_pos = cam_pos
					_last_cull_cam_fwd = fwd
					_last_cull_vp_size = vp_sz
					_last_cull_fov = cam.fov
				if cam_moved or bld_dirty or pipe_dirty or dyn_dirty:
					planes = cam.get_frustum()

		if not cam_moved and not bld_dirty and not pipe_dirty and not dyn_dirty:
			return

		var cit_shadow_pts: Array[Vector3] = []
		var need_shadow_upload := false

		var pre_fetched_pipe := false
		if articulated_mmis.has(4) and (pipe_dirty or not cached_art_bufs.has(4)):
			cached_art_bufs[4] = main.sim.get_articulated_multimesh_buffer(4)
			pre_fetched_pipe = true
		var pipe_span_keys: Dictionary = {}
		if pipe_dirty or bld_dirty:
			var pbuf_pre: PackedFloat32Array = cached_art_bufs.get(4, PackedFloat32Array())
			for pi in range(pbuf_pre.size() / 16):
				var po := pi * 16
				pipe_span_keys[Vector2i(int(roundf(pbuf_pre[po + 3] * 2.0)), int(roundf(pbuf_pre[po + 11] * 2.0)))] = true

		for kind in archetype_lod_mmis.keys():
			var is_dyn: bool = kind in DYN_ARCH_KINDS
			var is_cit: bool = kind in CIT_KINDS
			var is_pipe_node: bool = kind in PIPE_ARCH_KINDS
			var is_pipe: bool = is_pipe_node or kind == 44
			var fetch_needed := (is_dyn and dyn_dirty) or (is_pipe_node and (pipe_dirty or bld_dirty)) or (not is_dyn and bld_dirty) or not cached_arch_bufs.has(kind)
			if fetch_needed:
				var abuf: PackedFloat32Array = main.sim.get_archetype_multimesh_buffer(kind)
				if is_pipe_node:
					var n_cnt := abuf.size() / 16
					for ni in range(n_cnt):
						var no := ni * 16
						abuf[no + 7] = 1.40
						var ck := Vector2i(int(roundf(abuf[no + 3] * 2.0)), int(roundf(abuf[no + 11] * 2.0)))
						var span_x := pipe_span_keys.has(ck + Vector2i(1, 0)) or pipe_span_keys.has(ck + Vector2i(-1, 0))
						var span_z := pipe_span_keys.has(ck + Vector2i(0, 1)) or pipe_span_keys.has(ck + Vector2i(0, -1))
						if span_z and not span_x:
							abuf[no] = 0.0
							abuf[no + 2] = 1.0
							abuf[no + 8] = -1.0
							abuf[no + 10] = 0.0
				cached_arch_bufs[kind] = abuf
			if fetch_needed or cam_moved:
				var buf: PackedFloat32Array = cached_arch_bufs[kind]
				if is_cit:
					need_shadow_upload = true
					_upload_lod_bucketed(archetype_lod_mmis[kind], buf, cam_pos, planes, 484.0, 2500.0, 22500.0, 2.5, cit_shadow_pts, true, null)
				elif kind == 44:
					_upload_lod_bucketed(archetype_lod_mmis[kind], buf, cam_pos, planes, 484.0, 36100.0, 36100.0, 2.5, cit_shadow_pts, false, null)
				elif is_pipe:
					_upload_lod_bucketed(archetype_lod_mmis[kind], buf, cam_pos, planes, 2025.0, 3600.0, 36100.0, 2.5, cit_shadow_pts, false, null)
				else:
					var sp_mmi: MultiMeshInstance3D = archetype_shadow_mmis.get(kind, null)
					_upload_lod_bucketed(archetype_lod_mmis[kind], buf, cam_pos, planes, 1225.0, 1936.0, 36100.0, 12.0, cit_shadow_pts, false, sp_mmi)

		if need_shadow_upload and citizen_shadows_mmi != null and not _is_headless:
			var smm := citizen_shadows_mmi.multimesh
			var scnt := cit_shadow_pts.size()
			if smm.instance_count != scnt:
				smm.instance_count = scnt
			if scnt > 0:
				var sbuf := PackedFloat32Array()
				sbuf.resize(scnt * 12)
				for si in range(scnt):
					var p: Vector3 = cit_shadow_pts[si]
					var so := si * 12
					sbuf[so] = 1.0; sbuf[so + 1] = 0.0; sbuf[so + 2] = 0.0; sbuf[so + 3] = p.x
					sbuf[so + 4] = 0.0; sbuf[so + 5] = 1.0; sbuf[so + 6] = 0.0; sbuf[so + 7] = p.y
					sbuf[so + 8] = 0.0; sbuf[so + 9] = 0.0; sbuf[so + 10] = 1.0; sbuf[so + 11] = p.z
				smm.buffer = sbuf

		for pk in articulated_mmis.keys():
			var need_fetch := false
			if pk == 4:
				need_fetch = pipe_dirty
			elif pk == 5:
				need_fetch = bld_dirty
			else:
				need_fetch = dyn_dirty
			if pk == 4 and pre_fetched_pipe:
				pass
			elif need_fetch or not cached_art_bufs.has(pk):
				cached_art_bufs[pk] = main.sim.get_articulated_multimesh_buffer(pk)
			if articulated_lod_mmis.has(pk):
				if need_fetch or (pk == 4 and pre_fetched_pipe) or cam_moved:
					var rad := 2.5 if pk in [2, 3, 4, 9] else 5.0
					var p_d1 := 2025.0 if pk == 4 else 900.0
					var p_d2 := 36100.0 if pk == 4 else 3600.0
					var p_max := 36100.0 if pk == 4 else 22500.0
					var art_sh: MultiMeshInstance3D = _pipe_shadow_proxy_mmi if pk == 4 else null
					_upload_lod_bucketed(articulated_lod_mmis[pk], cached_art_bufs[pk], cam_pos, planes, p_d1, p_d2, p_max, rad, cit_shadow_pts, false, art_sh)
			elif need_fetch:
				_apply_mm((articulated_mmis[pk] as MultiMeshInstance3D).multimesh, cached_art_bufs[pk])

		last_bld_rev = bld_rev
		last_pipe_rev = pipe_rev
		last_sim_tick = tick
		if bld_dirty and not last_surface_bytes.is_empty():
			main.urban_dressing.rebuild_urban_dressing(last_surface_bytes, cached_arch_bufs, bld_rev, win_origin_x, win_origin_y)
		if pipe_dirty or bld_dirty:
			main.urban_dressing.rebuild_pipe_valve_wheels(cached_art_bufs, cached_arch_bufs, last_surface_bytes)
		if dyn_dirty or selection_dirty:
			update_unit_status_bars()
		selection_dirty = false
		return

	_apply_mm(main._buildings_mmi.multimesh, main.sim.get_building_multimesh_buffer())
	_apply_mm(main._details_mmi.multimesh, main.sim.get_detail_multimesh_buffer())
	_apply_mm(main._citizens_mmi.multimesh, main.sim.get_citizen_multimesh_buffer())
	_apply_mm(main._vehicles_mmi.multimesh, main.sim.get_vehicle_multimesh_buffer())


func refresh_sliding_window() -> void:
	if main.sim == null or main._camera_rig == null:
		return
	var cx_tile := int(floor(main._camera_rig.position.x))
	var cz_tile := int(floor(main._camera_rig.position.z))
	var chunk_key := Vector2i(cx_tile >> 6, cz_tile >> 6)
	if chunk_key != last_stream_chunk:
		last_stream_chunk = chunk_key
		main.sim.stream_frontier_around(cx_tile, cz_tile)
		overlay_dirty = true

	var want_ox := int(floor((main._camera_rig.position.x - 64.0) / 16.0)) * 16
	var want_oy := int(floor((main._camera_rig.position.z - 64.0) / 16.0)) * 16
	if want_ox != win_origin_x or want_oy != win_origin_y:
		win_origin_x = want_ox
		win_origin_y = want_oy
		var center_x := float(win_origin_x) + 64.0
		var center_z := float(win_origin_y) + 64.0
		main._ground_mesh.position = Vector3(center_x, 0.0, center_z)
		main._overlay_mesh.position = Vector3(center_x, 0.16, center_z)
		var origin_v := Vector2(float(win_origin_x), float(win_origin_y))
		var gmat := main._ground_mesh.material_override as ShaderMaterial
		if gmat != null:
			gmat.set_shader_parameter("surface_origin", origin_v)
		if brutalist_mat != null:
			brutalist_mat.set_shader_parameter("surface_origin", origin_v)
		for bm in baked_brutalist_mats:
			bm.set_shader_parameter("surface_origin", origin_v)
		overlay_dirty = true
		update_surface_texture(true)


func update_surface_texture(force: bool = false) -> void:
	if main.sim == null:
		return
	var rev: PackedFloat32Array = main.sim.get_render_revisions()
	var surf_rev := int(rev[2]) if rev.size() >= 5 else -1
	if not force and surface_image != null and surf_rev >= 0 and surf_rev == last_surf_rev:
		return
	var bytes: PackedByteArray = main.sim.get_surface_rgba8(win_origin_x, win_origin_y, OVERLAY_SIZE, OVERLAY_SIZE)
	if bytes.size() != OVERLAY_SIZE * OVERLAY_SIZE * 4:
		return
	last_surf_rev = surf_rev
	var mat := main._ground_mesh.material_override as ShaderMaterial
	if mat == null:
		return
	var origin_v := Vector2(float(win_origin_x), float(win_origin_y))
	mat.set_shader_parameter("surface_origin", origin_v)
	if surface_image == null:
		surface_image = Image.create_from_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		surface_texture = ImageTexture.create_from_image(surface_image)
		mat.set_shader_parameter("surface_tex", surface_texture)
		mat.set_shader_parameter("has_surface_tex", 1.0)
		if brutalist_mat != null:
			brutalist_mat.set_shader_parameter("surface_tex", surface_texture)
			brutalist_mat.set_shader_parameter("has_surface_tex", 1.0)
			brutalist_mat.set_shader_parameter("surface_origin", origin_v)
			brutalist_mat.set_shader_parameter("surface_span", float(OVERLAY_SIZE))
		for bm in baked_brutalist_mats:
			bm.set_shader_parameter("surface_tex", surface_texture)
			bm.set_shader_parameter("has_surface_tex", 1.0)
			bm.set_shader_parameter("surface_origin", origin_v)
			bm.set_shader_parameter("surface_span", float(OVERLAY_SIZE))
	else:
		surface_image.set_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		surface_texture.update(surface_image)
	last_surface_bytes = bytes
	main.urban_dressing.rebuild_streetlamps(bytes, surf_rev, win_origin_x, win_origin_y)
	main.urban_dressing.rebuild_urban_dressing(bytes, cached_arch_bufs, last_bld_rev, win_origin_x, win_origin_y)
	main.urban_dressing.rebuild_pipe_valve_wheels(cached_art_bufs, cached_arch_bufs, bytes)


func update_overlay_texture(overlay_mode: int) -> void:
	if overlay_mode == 0:
		main._overlay_mesh.visible = false
		return
	var bytes: PackedByteArray = main.sim.get_overlay_rgba8(overlay_mode, win_origin_x, win_origin_y, OVERLAY_SIZE, OVERLAY_SIZE)
	if bytes.size() != OVERLAY_SIZE * OVERLAY_SIZE * 4:
		return
	if overlay_image == null:
		overlay_image = Image.create_from_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		overlay_texture = ImageTexture.create_from_image(overlay_image)
		var mat := main._overlay_mesh.material_override as ShaderMaterial
		if mat != null:
			mat.set_shader_parameter("overlay_tex", overlay_texture)
	else:
		overlay_image.set_data(OVERLAY_SIZE, OVERLAY_SIZE, false, Image.FORMAT_RGBA8, bytes)
		overlay_texture.update(overlay_image)
	main._overlay_mesh.visible = true


func update_ghost_preview() -> void:
	var build_mode: bool = main.input_ctrl.build_mode
	main._ghost_preview.visible = build_mode
	if ghost_square_frame != null:
		ghost_square_frame.visible = false
	if not build_mode:
		return
	var mouse_pos := main.get_viewport().get_mouse_position()
	var item: Dictionary = main.input_ctrl.get_active_build_item()
	var kind: int = item["kind"]
	var tile: Vector2i = main.input_ctrl.snap_build_tile(main._camera_rig.screen_to_ground_tile(mouse_pos), kind)
	if kind != last_ghost_kind:
		last_ghost_kind = kind
		if kind < 100 and archetype_meshes.has(kind):
			main._ghost_preview.mesh = archetype_meshes[kind]
		else:
			main._ghost_preview.mesh = ghost_default_mesh
	var gy: float = 1.40 if (kind in PIPE_ARCH_KINDS) else (0.0 if (kind < 100 and archetype_meshes.has(kind)) else 1.5)
	main._ghost_preview.position = Vector3(float(tile.x) + 0.5, gy, float(tile.y) + 0.5)
	main._ghost_preview.rotation = Vector3(0.0, -float(main.input_ctrl.rotation_step_45) * (PI / 4.0), 0.0)
	var is_full_bld: bool = kind < 100 and not (kind in [22, 23, 31, 44])
	var valid := _last_ghost_valid
	var now_ms := Time.get_ticks_msec()
	if tile != _last_ghost_tile or kind != _last_ghost_valid_kind or last_bld_rev != _last_ghost_bld_rev or last_sim_tick != _last_ghost_tick or (now_ms - _last_ghost_ms) >= 100:
		_last_ghost_tile = tile
		_last_ghost_valid_kind = kind
		_last_ghost_bld_rev = last_bld_rev
		_last_ghost_tick = last_sim_tick
		_last_ghost_ms = now_ms
		if kind >= 100:
			var eco: PackedFloat32Array = main.sim.get_economy_snapshot()
			valid = eco.size() >= 1 and eco[0] >= float(item["cost"])
		else:
			var on_road: bool = is_full_bld and main.urban_dressing.road_at_world(float(tile.x) + 0.5, float(tile.y) + 0.5, last_surface_bytes, win_origin_x, win_origin_y) >= 35
			valid = (not on_road) and main.sim.can_place_building(tile.x, tile.y, kind)
		_last_ghost_valid = valid
	var c: Color = main.CYAN if valid else main.RED
	if ghost_mat != null:
		ghost_mat.albedo_color = Color(c.r, c.g, c.b, 0.48)
	if ghost_square_frame != null and is_full_bld:
		ghost_square_frame.visible = true
		ghost_square_frame.position = Vector3(float(tile.x) + 0.5, 0.05, float(tile.y) + 0.5)
		if ghost_frame_mat != null:
			ghost_frame_mat.albedo_color = Color(c.r, c.g, c.b, 0.88)
