#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #23: Defensive Bunker (`bld_bunker`).

Matches docs/concepts/assets/bld_bunker_turnaround.jpg 1:1, strictly grounded at Z=0.000
and inside ±2.35 × ±2.35 m collision bounds (~3.60 × 1.95 × 3.60 m):
  - Two-tier stepped octagonal poured-concrete plinth (apothem 1.80 -> 1.59) + 2 rear steps
  - Octagonal brutalist poured-concrete casemate with battered walls (apothem 1.28 -> 1.20),
    real 3D recessed firing slits on -Y, +X, -X (pitch-dark interiors), and recessed rear
    blast doorway on +Y
  - Heavy chamfered octagonal roof-shoulder crown (Z=1.40..1.74, apothem 1.20 -> 0.86)
  - Flush-proud riveted dark-gunmetal steel embrasure collars & wrap-around bolted corner
    tie-straps on -Y, +X, -X
  - Rear (+Y) tapered concrete blast-wing buttresses, slightly ajar riveted iron blast door,
    hinges/latch/braces & narrow 3.5 cm vertical warm-amber interior light crack
  - 3-course staggered plump burlap sandbag breastworks (1 unified manifold bmesh per firing wall)
  - 4 diagonal 45° helical concertina barbed-wire coils + iron fence pickets + guide strands
    (1 unified manifold bmesh per diagonal terrace)
  - Thick sculpted undulating Arctic snow blanket crowning the roof + tight plinth-ledge drifts

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_bunker.py
"""

import math
import os
import random
import sys
import tempfile
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_mat(name: str, base_color, roughness: float = 0.85, metallic: float = 0.02,
              emit_color=None, emit_strength: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emit_color is not None and emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def _oct_corners(apothem: float):
    r = apothem / math.cos(math.pi / 8.0)
    return [
        (math.cos(math.radians(22.5 + k * 45.0)) * r,
         math.sin(math.radians(22.5 + k * 45.0)) * r)
        for k in range(8)
    ]


def _wall_frame(k: int):
    """Returns (normal_xy, tangent_xy) pointing outward & right-along-face for octagon side k."""
    ang = math.radians(45.0 * (k + 1))  # k=0 -> 45 deg, k=1 -> 90 deg (+Y), k=5 -> 270 deg (-Y)
    n = Vector((math.cos(ang), math.sin(ang), 0.0))
    t = Vector((-math.sin(ang), math.cos(ang), 0.0))
    return n, t


def _add_prism_quad_loop(bm: bmesh.types.BMesh, outer_pts, inner_pts):
    """Connects two CCW loops of equal length into solid manifold frame faces."""
    n = len(outer_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((outer_pts[i], outer_pts[j], inner_pts[j], inner_pts[i]))


def _build_casemate_walls(b: HeroSceneBuilder, conc, dark_recess, z_bot: float = 0.268,
                          z_top: float = 1.400, ap_bot: float = 1.280, ap_top: float = 1.200,
                          wall_t: float = 0.240):
    """8-panel battered octagonal casemate with true recessed firing slits & rear doorway."""
    ob = _oct_corners(ap_bot)
    ot = _oct_corners(ap_top)
    ib = _oct_corners(ap_bot - wall_t)
    it = _oct_corners(ap_top - wall_t)

    def _lerp_ap(z):
        f = (z - z_bot) / (z_top - z_bot)
        return ap_bot + (ap_top - ap_bot) * f

    for k in range(8):
        nk = (k + 1) % 8
        n_vec, t_vec = _wall_frame(k)

        def _pt(u: float, z: float, inward: float = 0.0):
            ap = _lerp_ap(z) - inward
            return n_vec * ap + t_vec * u + Vector((0.0, 0.0, z))

        def _half_w(z: float):
            return _lerp_ap(z) * math.tan(math.pi / 8.0)

        if k in (3, 5, 7):
            # Cardinal firing faces: -X (3), -Y (5), +X (7)
            slit_hw = 0.36
            slit_z0, slit_z1 = 0.855, 1.035
            throat_d = 0.22
            # Cleaner exact single-panel manifold mesh with 4 surround quads + inner throat
            def _make_slit_block(name_s, outer_4, inner_4, mat_s, uv_w=0.95):
                bm_s = bmesh.new()
                vo = [bm_s.verts.new(p) for p in outer_4]
                vi = [bm_s.verts.new(p) for p in inner_4]
                bm_s.faces.new(vo)
                bm_s.faces.new(list(reversed(vi)))
                _add_prism_quad_loop(bm_s, vo, vi)
                bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
                b._finish_bm(name_s, bm_s, mat_s, smooth_angle_deg=26.0, uv_weight=uv_w)

            # Use outer corner X/Y from ob/ot for exact watertight diagonal seams
            p_bl_o, p_br_o = Vector((*ob[k], z_bot)), Vector((*ob[nk], z_bot))
            p_tl_o, p_tr_o = Vector((*ot[k], z_top)), Vector((*ot[nk], z_top))
            p_bl_i, p_br_i = Vector((*ib[k], z_bot)), Vector((*ib[nk], z_bot))
            p_tl_i, p_tr_i = Vector((*it[k], z_top)), Vector((*it[nk], z_top))

            # Build full-panel bottom/top/left/right using interpolated edges (exact coplanar joins)
            f0 = (slit_z0 - z_bot) / (z_top - z_bot)
            f1 = (slit_z1 - z_bot) / (z_top - z_bot)
            s_l0_o = p_bl_o.lerp(p_tl_o, f0)
            s_r0_o = p_br_o.lerp(p_tr_o, f0)
            s_l1_o = p_bl_o.lerp(p_tl_o, f1)
            s_r1_o = p_br_o.lerp(p_tr_o, f1)
            s_l0_i = p_bl_i.lerp(p_tl_i, f0)
            s_r0_i = p_br_i.lerp(p_tr_i, f0)
            s_l1_i = p_bl_i.lerp(p_tl_i, f1)
            s_r1_i = p_br_i.lerp(p_tr_i, f1)

            # Note: order k -> nk runs CCW (+tangent dir), so s_r -> s_l follows -t
            _make_slit_block(f"wall_{k}_bot", [p_bl_o, p_br_o, s_r0_o, s_l0_o], [p_bl_i, p_br_i, s_r0_i, s_l0_i], conc, 0.90)
            _make_slit_block(f"wall_{k}_top", [s_l1_o, s_r1_o, p_tr_o, p_tl_o], [s_l1_i, s_r1_i, p_tr_i, p_tl_i], conc, 0.90)
            h_l0_o, h_r0_o = _pt(-slit_hw, slit_z0, 0.0), _pt(slit_hw, slit_z0, 0.0)
            h_l1_o, h_r1_o = _pt(-slit_hw, slit_z1, 0.0), _pt(slit_hw, slit_z1, 0.0)
            h_l0_i, h_r0_i = _pt(-slit_hw, slit_z0, throat_d), _pt(slit_hw, slit_z0, throat_d)
            h_l1_i, h_r1_i = _pt(-slit_hw, slit_z1, throat_d), _pt(slit_hw, slit_z1, throat_d)
            # Determine which of s_l / s_r is at -t vs +t
            if (s_l0_o - s_r0_o).dot(t_vec) < 0:
                _make_slit_block(f"wall_{k}_L", [s_l0_o, h_l0_o, h_l1_o, s_l1_o], [s_l0_i, h_l0_i, h_l1_i, s_l1_i], conc, 0.55)
                _make_slit_block(f"wall_{k}_R", [h_r0_o, s_r0_o, s_r1_o, h_r1_o], [h_r0_i, s_r0_i, s_r1_i, h_r1_i], conc, 0.55)
            else:
                _make_slit_block(f"wall_{k}_R", [s_r0_o, h_l0_o, h_l1_o, s_r1_o], [s_r0_i, h_l0_i, h_l1_i, s_r1_i], conc, 0.55)
                _make_slit_block(f"wall_{k}_L", [h_r0_o, s_l0_o, s_l1_o, h_r1_o], [h_r0_i, s_l0_i, s_l1_i, h_r1_i], conc, 0.55)

            # Dark shadow recess backing inside firing slit (zero glow)
            b.add_box(
                f"slit_back_{k}",
                tuple(_pt(0.0, 0.945, throat_d - 0.01)),
                (slit_hw * 2.08 if abs(n_vec.y) > 0.5 else 0.05,
                 0.05 if abs(n_vec.y) > 0.5 else slit_hw * 2.08,
                 0.22),
                dark_recess,
                bevel=0.0,
                uv_weight=0.25,
            )

        elif k == 1:
            # Rear (+Y) blast doorway opening (x in -0.33..+0.33, z in 0.268..1.255)
            dw = 0.33
            dz1 = 1.255
            p_bl_o, p_br_o = Vector((*ob[k], z_bot)), Vector((*ob[nk], z_bot))
            p_tl_o, p_tr_o = Vector((*ot[k], z_top)), Vector((*ot[nk], z_top))
            p_bl_i, p_br_i = Vector((*ib[k], z_bot)), Vector((*ib[nk], z_bot))
            p_tl_i, p_tr_i = Vector((*it[k], z_top)), Vector((*it[nk], z_top))
            f1 = (dz1 - z_bot) / (z_top - z_bot)
            d_l_o = p_bl_o.lerp(p_tl_o, f1)
            d_r_o = p_br_o.lerp(p_tr_o, f1)
            d_l_i = p_bl_i.lerp(p_tl_i, f1)
            d_r_i = p_br_i.lerp(p_tr_i, f1)

            def _make_blk(name_d, outer_4, inner_4, uv_w=0.90):
                bm_d = bmesh.new()
                vo = [bm_d.verts.new(p) for p in outer_4]
                vi = [bm_d.verts.new(p) for p in inner_4]
                bm_d.faces.new(vo)
                bm_d.faces.new(list(reversed(vi)))
                _add_prism_quad_loop(bm_d, vo, vi)
                bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
                b._finish_bm(name_d, bm_d, conc, smooth_angle_deg=26.0, uv_weight=uv_w)

            # On k=1 (+Y face): ob[1] has +X (right in +Y view), ob[2] has -X (left in +Y view)
            dl_b_o, dr_b_o = Vector((dw, _lerp_ap(z_bot), z_bot)), Vector((-dw, _lerp_ap(z_bot), z_bot))
            dl_t_o, dr_t_o = Vector((dw, _lerp_ap(dz1), dz1)), Vector((-dw, _lerp_ap(dz1), dz1))
            dl_b_i, dr_b_i = Vector((dw, _lerp_ap(z_bot) - wall_t, z_bot)), Vector((-dw, _lerp_ap(z_bot) - wall_t, z_bot))
            dl_t_i, dr_t_i = Vector((dw, _lerp_ap(dz1) - wall_t, dz1)), Vector((-dw, _lerp_ap(dz1) - wall_t, dz1))

            _make_blk("wall_1_top", [d_l_o, d_r_o, p_tr_o, p_tl_o], [d_l_i, d_r_i, p_tr_i, p_tl_i], 0.85)
            _make_blk("wall_1_R", [p_bl_o, dl_b_o, dl_t_o, d_l_o], [p_bl_i, dl_b_i, dl_t_i, d_l_i], 0.72)
            _make_blk("wall_1_L", [dr_b_o, p_br_o, d_r_o, dr_t_o], [dr_b_i, p_br_i, d_r_i, dr_t_i], 0.72)
            # Dark interior vestibule behind doorway
            b.add_box("door_vestibule", (0.0, 0.90, 0.76), (0.86, 0.06, 1.04), dark_recess, bevel=0.0, uv_weight=0.25)

        else:
            # Diagonal solid 45-degree chamfer walls (k = 0, 2, 4, 6)
            bm = bmesh.new()
            vo = [
                bm.verts.new((*ob[k], z_bot)),
                bm.verts.new((*ob[nk], z_bot)),
                bm.verts.new((*ot[nk], z_top)),
                bm.verts.new((*ot[k], z_top)),
            ]
            vi = [
                bm.verts.new((*ib[k], z_bot)),
                bm.verts.new((*ib[nk], z_bot)),
                bm.verts.new((*it[nk], z_top)),
                bm.verts.new((*it[k], z_top)),
            ]
            bm.faces.new(vo)
            bm.faces.new(list(reversed(vi)))
            _add_prism_quad_loop(bm, vo, vi)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            b._finish_bm(f"wall_{k}", bm, conc, smooth_angle_deg=26.0, uv_weight=0.95)


def _add_embrasure_armor(b: HeroSceneBuilder, k: int, steel, z_bot: float = 0.268,
                         z_top: float = 1.400, ap_bot: float = 1.280, ap_top: float = 1.200):
    """Riveted dark-gunmetal steel embrasure collar + bolted wrap-around corner straps."""
    n_vec, t_vec = _wall_frame(k)
    z_mid = 0.945
    f_mid = (z_mid - z_bot) / (z_top - z_bot)
    ap_mid = ap_bot + (ap_top - ap_bot) * f_mid
    slope = math.atan2(ap_bot - ap_top, z_top - z_bot)  # ~4 deg inward batter
    yaw = math.atan2(n_vec.y, n_vec.x) - math.pi * 0.5  # maps local -Y -> face outward normal? Check:

    def _rot_mat(yaw_a: float, pitch_a: float):
        return Matrix.Rotation(yaw_a, 4, "Z") @ Matrix.Rotation(pitch_a, 4, "X")

    # Local +X = right along face (t_vec), local +Y = outward normal (n_vec), local +Z = up
    yaw_a = math.atan2(n_vec.y, n_vec.x) - math.pi * 0.5
    base_pos = n_vec * (ap_mid + 0.014) + Vector((0.0, 0.0, z_mid))
    m_base = Matrix.Translation(base_pos) @ _rot_mat(yaw_a, -slope)

    bm = bmesh.new()

    def _local_box(loc, sz):
        m = m_base @ Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((*sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # 4-piece steel collar encircling 0.72 x 0.18 slit
    _local_box((0.0, 0.0, 0.105), (0.86, 0.048, 0.044))
    _local_box((0.0, 0.0, -0.105), (0.86, 0.048, 0.044))
    _local_box((-0.40, 0.0, 0.0), (0.068, 0.048, 0.180))
    _local_box((0.40, 0.0, 0.0), (0.068, 0.048, 0.180))

    # Wide corner reinforcement tie-straps reaching onto adjacent 45 deg diagonal faces
    hw = ap_mid * math.tan(math.pi / 8.0)
    for side in (-1.0, 1.0):
        # Straight section across concrete cheek
        strap_w = max(0.08, hw - 0.36)
        _local_box((side * (0.36 + strap_w * 0.5), -0.004, 0.0), (strap_w + 0.018, 0.036, 0.176))
        # Wrap flange turned 45 deg onto diagonal chamfer face
        corner_pt = n_vec * (ap_mid + 0.008) + t_vec * (side * (hw + 0.008)) + Vector((0.0, 0.0, z_mid))
        wrap_dir = (t_vec * side - n_vec * 1.0).normalized()
        wrap_n = (n_vec + t_vec * side).normalized()
        wrap_yaw = math.atan2(wrap_n.y, wrap_n.x) - math.pi * 0.5
        mw = (Matrix.Translation(corner_pt + wrap_dir * 0.13)
              @ _rot_mat(wrap_yaw, -slope)
              @ Matrix.Diagonal((0.27, 0.036, 0.176, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=mw)
        # Raised corner rivets (2 on cardinal cheek + 2 on wrap tab)
        for rz in (-0.056, 0.056):
            mr1 = (m_base @ Matrix.Translation((side * (hw - 0.045), 0.018, rz))
                   @ Matrix.Diagonal((0.022, 0.020, 0.022, 1.0)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mr1)
            mr2 = (Matrix.Translation(corner_pt + wrap_dir * 0.21 + wrap_n * 0.020 + Vector((0.0, 0.0, rz)))
                   @ _rot_mat(wrap_yaw, -slope)
                   @ Matrix.Diagonal((0.022, 0.020, 0.022, 1.0)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mr2)

    # Collar top/bottom rivets
    for rx in (-0.36, -0.18, 0.0, 0.18, 0.36):
        for rz in (-0.105, 0.105):
            mr = (m_base @ Matrix.Translation((rx, 0.028, rz))
                  @ Matrix.Diagonal((0.020, 0.016, 0.020, 1.0)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mr)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"embrasure_armor_{k}", bm, steel, smooth_angle_deg=32.0, uv_weight=0.72)


def _add_sandbag_breastwork(b: HeroSceneBuilder, k: int, burlap, seed: int = 1):
    """3 staggered courses of plump pillowy burlap sandbags unified in 1 manifold bmesh."""
    rng = random.Random(seed)
    n_vec, t_vec = _wall_frame(k)
    yaw_a = math.atan2(n_vec.y, n_vec.x) - math.pi * 0.5
    courses = [
        (0.270, 0.132, 5, 1.40, 0.215, 0.220),
        (0.398, 0.128, 4, 1.38, 0.220, 0.215),
        (0.520, 0.126, 4, 1.355, 0.210, 0.205),
    ]
    bm_all = bmesh.new()
    for ci, (z0, h, count, r_mid, bw, bd) in enumerate(courses):
        span = (count - 1) * (bw * 0.97)
        for bi in range(count):
            u = -span * 0.5 + bi * (bw * 0.97) + rng.uniform(-0.008, 0.008)
            r = r_mid + rng.uniform(-0.012, 0.012)
            z = z0 + h * 0.46 + rng.uniform(-0.004, 0.004)
            pos = n_vec * r + t_vec * u + Vector((0.0, 0.0, z))
            rot = (
                Matrix.Rotation(yaw_a + rng.uniform(-0.06, 0.06), 4, "Z")
                @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "X")
                @ Matrix.Rotation(rng.uniform(-0.03, 0.03), 4, "Y")
            )
            tmp = bmesh.new()
            bmesh.ops.create_cube(tmp, size=1.0)
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=0.28, segments=1, affect="EDGES", clamp_overlap=True)
            bmesh.ops.transform(
                tmp,
                matrix=Matrix.Translation(pos) @ rot @ Matrix.Diagonal((bw * rng.uniform(0.95, 1.05), bd, h, 1.0)),
                verts=tmp.verts,
            )
            me_tmp = bpy.data.meshes.new("_sb_tmp")
            tmp.to_mesh(me_tmp)
            tmp.free()
            bm_all.from_mesh(me_tmp)
            bpy.data.meshes.remove(me_tmp)

    bmesh.ops.recalc_face_normals(bm_all, faces=bm_all.faces)
    b._finish_bm(f"sandbag_wall_{k}", bm_all, burlap, smooth_angle_deg=55.0, uv_weight=0.62)


def _add_tube_along_points(bm: bmesh.types.BMesh, pts, radius: float, sides: int = 6):
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(n - 1, i + 1)]
        tang = (p_next - p_prev).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((1.0, 0.0, 0.0))
        u_ax = tang.cross(up).normalized()
        v_ax = tang.cross(u_ax).normalized()
        ring = []
        for s in range(sides):
            a = (2.0 * math.pi * s) / sides
            ring.append(bm.verts.new(p + (u_ax * math.cos(a) + v_ax * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r1[s], r1[sn], r0[sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _add_concertina_wire(b: HeroSceneBuilder, k: int, iron, r_center: float = 1.435,
                         half_span: float = 0.42):
    """Unified manifold helical barbed-wire coil + 3 pickets + 2 guide wires on diagonal k."""
    n_vec, t_vec = _wall_frame(k)
    bm = bmesh.new()
    # 3 dark iron fence pickets seated into upper plinth (Z=0.268..0.600)
    for tu in (-half_span * 0.88, 0.0, half_span * 0.88):
        p0 = n_vec * (r_center + 0.04) + t_vec * tu + Vector((0.0, 0.0, 0.266))
        p1 = n_vec * (r_center + 0.04) + t_vec * tu + Vector((0.0, 0.0, 0.605))
        _add_tube_along_points(bm, [p0, p1], radius=0.017, sides=6)

    # 6-loop helical concertina coil spanning -half_span..+half_span
    coil_pts = []
    n_loops = 6.0
    n_seg = 56
    coil_r = 0.120
    z_mid = 0.418
    for i in range(n_seg + 1):
        frac = i / float(n_seg)
        u = -half_span + frac * (2.0 * half_span)
        th = frac * n_loops * 2.0 * math.pi
        p = n_vec * (r_center + math.cos(th) * coil_r) + t_vec * u + Vector((0.0, 0.0, z_mid + math.sin(th) * coil_r))
        coil_pts.append(p)
    _add_tube_along_points(bm, coil_pts, radius=0.010, sides=5)

    # 2 taut longitudinal support wire strands
    for z_w in (0.37, 0.51):
        pa = n_vec * (r_center + 0.05) + t_vec * (-half_span) + Vector((0.0, 0.0, z_w))
        pb = n_vec * (r_center + 0.05) + t_vec * half_span + Vector((0.0, 0.0, z_w))
        _add_tube_along_points(bm, [pa, pb], radius=0.006, sides=4)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"wire_diag_{k}", bm, iron, smooth_angle_deg=50.0, uv_weight=0.38)


def _add_roof_snow_blanket(b: HeroSceneBuilder, snow, z_base: float = 1.734, peak_h: float = 0.125):
    """Broad flat-topped lumpy Arctic snow blanket capping the octagonal bunker roof."""
    bm = bmesh.new()
    n_rings = 5
    n_ang = 24
    c_top = bm.verts.new((0.0, 0.0, z_base + peak_h * 0.90))
    c_bot = bm.verts.new((0.0, 0.0, z_base))
    rings_top = []
    rings_bot = []
    for ri in range(1, n_rings + 1):
        f = ri / float(n_rings)
        r_top_row = []
        r_bot_row = []
        for ai in range(n_ang):
            a = (2.0 * math.pi * ai) / n_ang
            wob = 0.855 + 0.055 * math.sin(3.0 * a + 0.4) + 0.042 * math.cos(5.0 * a - 0.8) + 0.028 * math.sin(7.0 * a + 1.1)
            rad = wob * f
            h_profile = (1.0 - (f ** 3.6)) ** 0.52
            drift = 0.92 + 0.14 * math.sin(2.0 * a + 0.7) * f + 0.11 * math.cos(4.0 * a - 0.3) * (1.0 - 0.3 * f)
            zt = z_base + max(0.016, peak_h * h_profile * drift) if ri < n_rings else z_base + 0.014
            r_top_row.append(bm.verts.new((math.cos(a) * rad, math.sin(a) * rad, zt)))
            r_bot_row.append(bm.verts.new((math.cos(a) * rad * 0.985, math.sin(a) * rad * 0.985, z_base)))
        rings_top.append(r_top_row)
        rings_bot.append(r_bot_row)

    for ai in range(n_ang):
        an = (ai + 1) % n_ang
        bm.faces.new((c_top, rings_top[0][ai], rings_top[0][an]))
        bm.faces.new((c_bot, rings_bot[0][an], rings_bot[0][ai]))
    for ri in range(n_rings - 1):
        for ai in range(n_ang):
            an = (ai + 1) % n_ang
            bm.faces.new((rings_top[ri][ai], rings_top[ri + 1][ai], rings_top[ri + 1][an], rings_top[ri][an]))
            bm.faces.new((rings_bot[ri][an], rings_bot[ri + 1][an], rings_bot[ri + 1][ai], rings_bot[ri][ai]))
    for ai in range(n_ang):
        an = (ai + 1) % n_ang
        bm.faces.new((rings_top[-1][ai], rings_bot[-1][ai], rings_bot[-1][an], rings_top[-1][an]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("roof_snow_cap", bm, snow, smooth_angle_deg=68.0, uv_weight=0.80)


def _add_ledge_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward_dir,
                          depth: float, peak_h: float, phase: float, snow, n_len: int = 8):
    v0, v1 = Vector(p0), Vector(p1)
    out = Vector(outward_dir).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.78) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.008 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
            bp + out * (depth * env * 0.45) + up * (peak_h * env * 0.72),
            bp + out * (depth * env * 0.80) + up * (peak_h * env * 0.30),
            bp + out * (depth * env) - up * 0.002,
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(n_len - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(5):
            jn = (j + 1) % 5
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, snow, smooth_angle_deg=65.0, uv_weight=0.38)


def build_hero_bunker(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_bunker_")
    os.makedirs(tmp_dir, exist_ok=True)

    mats = create_bunker_materials(tmp_dir)
    conc = _make_mat("Mat_Bunker_Concrete", (0.25, 0.26, 0.27), roughness=0.88, metallic=0.02)
    dark_rec = _make_mat("Mat_Bunker_DarkRecess", (0.045, 0.048, 0.055), roughness=0.92, metallic=0.02)
    steel = _make_mat("Mat_Bunker_Steel", (0.068, 0.072, 0.078), roughness=0.58, metallic=0.45)
    iron = _make_mat("Mat_Bunker_IronWire", (0.050, 0.048, 0.046), roughness=0.72, metallic=0.38)
    burlap = _make_mat("Mat_Bunker_Sandbag", (0.30, 0.27, 0.18), roughness=0.94, metallic=0.0)
    snow = _make_mat("Mat_Bunker_Snow", (0.68, 0.73, 0.78), roughness=0.92, metallic=0.0)
    door_glow = _make_mat(
        "Mat_Bunker_DoorGlow",
        (0.95, 0.56, 0.18),
        roughness=0.25,
        metallic=0.0,
        emit_color=(0.95, 0.56, 0.18),
        emit_strength=3.2,
    )

    b = HeroSceneBuilder("StudioHero_bld_bunker")

    # 1. Two-tier stepped octagonal plinth (Z=0.000..0.270, ground strictly at Y=0.000)
    b.add_octagonal_frustum("plinth_lo", (0.0, 0.0), 0.000, 0.136, 1.80, 1.80, conc, bevel=0.014, uv_weight=0.95)
    b.add_octagonal_frustum("plinth_hi", (0.0, 0.0), 0.136, 0.270, 1.59, 1.59, conc, bevel=0.014, uv_weight=0.90)

    # Rear (+Y) entry steps (offset 2 mm below plinth heights -> zero Z-fighting!)
    b.add_box("step_lo", (0.0, 1.78, 0.067), (0.94, 0.30, 0.134), conc, bevel=0.009, uv_weight=0.52)
    b.add_box("step_hi", (0.0, 1.56, 0.200), (0.90, 0.30, 0.134), conc, bevel=0.009, uv_weight=0.52)

    # 2. Octagonal battered casemate walls with true 3D recessed slits & rear blast doorway
    _build_casemate_walls(b, conc, dark_rec)

    # 3. Heavy chamfered octagonal roof-shoulder crown (Z=1.400..1.740)
    b.add_octagonal_frustum("roof_crown", (0.0, 0.0), 1.400, 1.740, 1.202, 0.860, conc, bevel=0.020, uv_weight=1.05)

    # 4. Riveted steel embrasure collars & wrap-around bolted corner straps (-X, -Y, +X)
    for k in (3, 5, 7):
        _add_embrasure_armor(b, k, steel)

    # 5. Rear (+Y) tapered concrete blast-wing buttresses + recessed ajar iron blast door
    for side in (-1.0, 1.0):
        bx = side * 0.44
        bm_w = bmesh.new()
        w_h = 0.115
        v0 = [
            bm_w.verts.new((bx - w_h, 1.18, 0.268)),
            bm_w.verts.new((bx - w_h, 1.56, 0.268)),
            bm_w.verts.new((bx - w_h, 1.50, 0.44)),
            bm_w.verts.new((bx - w_h, 1.25, 1.38)),
            bm_w.verts.new((bx - w_h, 1.14, 1.38)),
        ]
        v1 = [bm_w.verts.new((bx + w_h, p.co.y, p.co.z)) for p in v0]
        n = len(v0)
        for i in range(n):
            inext = (i + 1) % n
            bm_w.faces.new((v0[i], v0[inext], v1[inext], v1[i]))
        bm_w.faces.new(list(reversed(v0)))
        bm_w.faces.new(v1)
        bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
        b._finish_bm(f"rear_wing_{'R' if side > 0 else 'L'}", bm_w, conc, smooth_angle_deg=28.0, uv_weight=0.62)

    # Steel doorway frame lintel & jambs inside rear entrance
    b.add_box("door_frame_top", (0.0, 1.13, 1.240), (0.68, 0.09, 0.055), steel, bevel=0.005, uv_weight=0.35)
    b.add_box("door_frame_L", (-0.315, 1.13, 0.76), (0.052, 0.09, 0.96), steel, bevel=0.005, uv_weight=0.35)
    b.add_box("door_frame_R", (0.315, 1.13, 0.76), (0.052, 0.09, 0.96), steel, bevel=0.005, uv_weight=0.35)

    # Heavy riveted iron blast door hinged at X=-0.29, swung slightly inward (~4 deg) to reveal glow crack
    b.add_box("blast_door", (-0.016, 1.075, 0.745), (0.56, 0.058, 0.94), steel, rot=(0.0, 0.0, -0.068), bevel=0.007, uv_weight=0.72)
    for hz in (0.44, 0.76, 1.06):
        b.add_box(f"door_strap_{hz:.2f}", (-0.018, 1.106, hz), (0.52, 0.022, 0.055), iron, rot=(0.0, 0.0, -0.068), bevel=0.003, uv_weight=0.22)
    b.add_box("door_handle", (0.19, 1.116, 0.72), (0.045, 0.036, 0.14), iron, bevel=0.003, uv_weight=0.18)
    for hz in (0.48, 1.02):
        b.add_cylinder(f"door_hinge_{hz:.2f}", (-0.285, 1.108, hz), 0.022, 0.022, 0.09, 8, iron, uv_weight=0.16)

    # Crisp 3.5 cm vertical warm-amber interior light sliver in the ajar door gap (X=+0.275)
    b.add_box("door_glow_slit", (0.276, 1.032, 0.745), (0.036, 0.030, 0.91), door_glow, bevel=0.0, uv_weight=0.30)

    # 6. 3-course staggered plump burlap sandbag breastworks (-X, -Y, +X)
    _add_sandbag_breastwork(b, 5, burlap, seed=31)  # Front -Y
    _add_sandbag_breastwork(b, 7, burlap, seed=47)  # Right +X
    _add_sandbag_breastwork(b, 3, burlap, seed=63)  # Left -X

    # 7. Helical concertina barbed-wire coils + iron fence pickets (all 4 diagonal 45 deg corners)
    for k in (0, 2, 4, 6):
        _add_concertina_wire(b, k, iron, r_center=1.435, half_span=0.40)

    # 8. Thick sculpted broad flat-topped roof snow blanket + tight plinth-ledge snow drifts
    _add_roof_snow_blanket(b, snow, z_base=1.734, peak_h=0.125)

    # Lower plinth-edge snow drifts tucked cleanly around perimeter (leaving rear step faces crisp)
    for k in (3, 4, 5, 6, 7, 0, 2):
        n_vec, t_vec = _wall_frame(k)
        hw = 1.78 * math.tan(math.pi / 8.0) * 0.72
        p0 = n_vec * 1.60 + t_vec * (-hw) + Vector((0.0, 0.0, 0.136))
        p1 = n_vec * 1.60 + t_vec * hw + Vector((0.0, 0.0, 0.136))
        _add_ledge_snow_drift(b, f"snow_up_{k}", p0, p1, n_vec, depth=0.18, peak_h=0.052, phase=k * 0.85, snow=snow, n_len=7)

    for k in (3, 4, 5, 6, 7):
        n_vec, t_vec = _wall_frame(k)
        hw = 1.80 * math.tan(math.pi / 8.0) * 0.78
        p0 = n_vec * 1.795 + t_vec * (-hw) + Vector((0.0, 0.0, 0.002))
        p1 = n_vec * 1.795 + t_vec * hw + Vector((0.0, 0.0, 0.002))
        _add_ledge_snow_drift(b, f"snow_lo_{k}", p0, p1, n_vec, depth=0.18, peak_h=0.060, phase=k * 1.15, snow=snow, n_len=7)

    # Tight flank drifts tucked beside rear entry steps (no outward horns!)
    _add_ledge_snow_drift(b, "snow_step_L", (-0.48, 1.77, 0.002), (-0.80, 1.72, 0.002), (0.0, 1.0, 0.0), 0.13, 0.050, 0.6, snow, 6)
    _add_ledge_snow_drift(b, "snow_step_R", (0.48, 1.77, 0.002), (0.80, 1.72, 0.002), (0.0, 1.0, 0.0), 0.13, 0.050, 1.9, snow, 6)

    out_glb = b.finalize_and_bake(
        stem="bld_bunker",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.58,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_bunker()
