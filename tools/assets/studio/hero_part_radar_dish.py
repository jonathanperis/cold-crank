#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #43: Radar Dish (`part_radar_dish`).

Matches docs/concepts/assets/part_radar_dish_turnaround.jpg 1:1.
Orientation invariant (SimBridgeNode.cs ARTICULATED_GLB_MAP[1], mounted on bld_radar at Y=6.85m, scale=1.0):
  - +X = TRUE FRONT (concave parabolic dish face, 3-strut feed horn, glowing icy-cyan emitter tip)
  - -X = TRUE BACK (X-braced rear truss girder, yoke arms, curved elevation sector gear)
  - +Y = LEFT flank (side azimuth/elevation drive gear visible on viewer's RIGHT in FRONT, LEFT in BACK)
  - -Y = RIGHT flank
  - +Z = UP (grounded strictly at Z=0.000, azimuth pedestal centered at X=0, Y=0)
Target bounds: X ~ [-0.44, +1.48], Y ~ [-1.37, +1.37], Z ~ [0.000, 1.72] (legacy [-0.403,0,-1.376]..[1.487,1.710,1.376]).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_part_radar_dish.py
"""

import math
import os
import sys
import tempfile
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_mat(name: str, base_color, roughness: float = 0.72, metallic: float = 0.45,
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


def _dish_half_height(u: float) -> float:
    """Oval-clipped rectangular dish profile matching turnaround silhouette."""
    au = min(1.0, abs(u))
    # Full height 0.57m at center tapering smoothly to 0.34m at clipped vertical ends
    return 0.34 + 0.23 * math.sqrt(max(0.0, 1.0 - (au * 0.96) ** 2))


def _dish_surface_pt(u: float, v: float, cx: float, cz: float, pitch: float, offset_n: float = 0.0) -> Vector:
    """Evaluate 3D point on curved tilted parabolic reflector dish.
    u in [-1, 1] maps Y in [-1.37, +1.37]; v in [-1, 1] maps local vertical span.
    """
    half_y = 1.37
    y = u * half_y
    hh = _dish_half_height(u)
    lv = v * hh
    # Parabolic dish concavity curving forward (+local_n) toward outer Y and top/bottom edges
    depth_local = 0.26 * (u * u) + 0.09 * (v * v) + offset_n
    ca, sa = math.cos(pitch), math.sin(pitch)
    # local_n = (ca, 0, sa), local_up = (-sa, 0, ca)
    x = cx + ca * depth_local - sa * lv
    z = cz + sa * depth_local + ca * lv
    return Vector((x, y, z))


def _add_gear_ring(b: HeroSceneBuilder, name: str, center, axis: str, r_base: float, r_tip: float,
                   thickness: float, n_teeth: int, mat, uv_weight: float = 0.24):
    """Build a crisp cylindrical spur/slew gear ring with radial rectangular teeth."""
    bm = bmesh.new()
    if axis == "Z":
        rot_m = Matrix.Identity(4)
    elif axis == "Y":
        rot_m = Matrix.Rotation(math.pi * 0.5, 4, "X")
    else:
        rot_m = Matrix.Rotation(math.pi * 0.5, 4, "Y")

    trans = Matrix.Translation(Vector(center)) @ rot_m
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=max(18, n_teeth),
        radius1=r_base, radius2=r_base, depth=thickness, matrix=trans,
    )
    tooth_h = max(0.012, r_tip - r_base)
    tooth_w = (2.0 * math.pi * r_base / n_teeth) * 0.46
    for i in range(n_teeth):
        ang = (2.0 * math.pi * i) / n_teeth
        r_mid = r_base + tooth_h * 0.42
        local = (
            Matrix.Rotation(ang, 4, "Z")
            @ Matrix.Translation((r_mid, 0.0, 0.0))
            @ Matrix.Diagonal((tooth_h * 1.16, tooth_w, thickness * 0.94, 1.0))
        )
        bmesh.ops.create_cube(bm, size=1.0, matrix=trans @ local)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_weight)


def _add_hex_bolts(b: HeroSceneBuilder, name: str, center, r_ring: float, count: int,
                   bolt_r: float, bolt_h: float, mat, axis: str = "Z"):
    bm = bmesh.new()
    cx, cy, cz = center
    for i in range(count):
        ang = (2.0 * math.pi * i) / count
        if axis == "Z":
            m = Matrix.Translation((cx + math.cos(ang) * r_ring, cy + math.sin(ang) * r_ring, cz))
        elif axis == "Y":
            m = (
                Matrix.Translation((cx + math.cos(ang) * r_ring, cy, cz + math.sin(ang) * r_ring))
                @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )
        else:
            m = (
                Matrix.Translation((cx, cy + math.cos(ang) * r_ring, cz + math.sin(ang) * r_ring))
                @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            )
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6,
            radius1=bolt_r, radius2=bolt_r, depth=bolt_h, matrix=m,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=20.0, uv_weight=0.06)


def _add_strut(b: HeroSceneBuilder, name: str, p0: Vector, p1: Vector, half_w: float, half_t: float,
               mat, uv_weight: float = 0.08):
    """Rectangular bar/truss strut spanning p0 -> p1 with stable cross-section."""
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return
    d = vec / length
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    side = d.cross(ref).normalized()
    up = side.cross(d).normalized()
    rot = Matrix((
        (side.x, up.x, d.x, 0.0),
        (side.y, up.y, d.y, 0.0),
        (side.z, up.z, d.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    mid = (p0 + p1) * 0.5
    bm = bmesh.new()
    m = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((half_w * 2.0, half_t * 2.0, length, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=22.0, uv_weight=uv_weight)


def _add_dish_strip(b: HeroSceneBuilder, name: str, pts, half_w: float, off_lo: float, off_hi: float,
                    dish_cx: float, dish_cz: float, dish_pitch: float, dir_mode: str, mat, uv_weight: float = 0.06):
    """Build a continuous mitered curved rib strip riding flush on the dish surface (zero stair-step notches)."""
    bm = bmesh.new()
    dn = Vector((math.cos(dish_pitch), 0.0, math.sin(dish_pitch)))
    rings = []
    for u, v in pts:
        p_base = _dish_surface_pt(u, v, dish_cx, dish_cz, dish_pitch, 0.0)
        if dir_mode == "u":
            t_vec = (_dish_surface_pt(min(1.0, u + 0.02), v, dish_cx, dish_cz, dish_pitch, 0.0)
                     - _dish_surface_pt(max(-1.0, u - 0.02), v, dish_cx, dish_cz, dish_pitch, 0.0)).normalized()
        else:
            t_vec = (_dish_surface_pt(u, min(1.0, v + 0.04), dish_cx, dish_cz, dish_pitch, 0.0)
                     - _dish_surface_pt(u, max(-1.0, v - 0.04), dish_cx, dish_cz, dish_pitch, 0.0)).normalized()
        side = t_vec.cross(dn).normalized()
        p_lo_a = p_base + dn * off_lo - side * half_w
        p_lo_b = p_base + dn * off_lo + side * half_w
        p_hi_a = p_base + dn * off_hi - side * half_w
        p_hi_b = p_base + dn * off_hi + side * half_w
        rings.append((bm.verts.new(p_lo_a), bm.verts.new(p_lo_b), bm.verts.new(p_hi_b), bm.verts.new(p_hi_a)))
    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        bm.faces.new((a0, b0, b1, a1))
        bm.faces.new((a2, a3, b3, b2))
        bm.faces.new((a0, a3, b3, b0))
        bm.faces.new((a1, b1, b2, a2))
    bm.faces.new((rings[0][0], rings[0][1], rings[0][2], rings[0][3]))
    bm.faces.new((rings[-1][0], rings[-1][3], rings[-1][2], rings[-1][1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=28.0, uv_weight=uv_weight)


def build_hero_part_radar_dish():
    reset_scene()
    tmp_dir = os.path.join(tempfile.gettempdir(), "coldcrank_part_radar_dish_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    mats = create_bunker_materials(tmp_dir)

    gunmetal = _make_mat("Mat_Radar_Gunmetal", (0.28, 0.30, 0.32), roughness=0.72, metallic=0.45)
    dark_iron = _make_mat("Mat_Radar_Iron", (0.16, 0.17, 0.19), roughness=0.78, metallic=0.38)
    steel_panel = _make_mat("Mat_Radar_Panel", (0.36, 0.38, 0.40), roughness=0.68, metallic=0.48)
    brass_wear = _make_mat("Mat_Radar_RustAccent", (0.35, 0.25, 0.19), roughness=0.80, metallic=0.25)
    cyan_glow = _make_mat("Mat_Radar_CyanGlow", (0.20, 0.88, 0.98), roughness=0.25, metallic=0.05,
                          emit_color=(0.20, 0.88, 0.98), emit_strength=1.0)

    b = HeroSceneBuilder("part_radar_dish")

    # 1. Grounded azimuth pedestal & toothed slew ring (strictly Z=0.000, centered X=0, Y=0)
    b.add_cylinder("ped_flange", (0.0, 0.0, 0.024), 0.365, 0.335, 0.048, 20, dark_iron, uv_weight=0.38)
    _add_hex_bolts(b, "ped_bolts", (0.0, 0.0, 0.050), 0.328, 12, 0.017, 0.022, gunmetal)
    b.add_cylinder("ped_base_drum", (0.0, 0.0, 0.098), 0.258, 0.252, 0.115, 18, steel_panel, uv_weight=0.30)

    # 8 radial triangular gusset ribs anchoring flange to lower drum
    for i in range(8):
        ang = (2.0 * math.pi * i) / 8.0
        p0 = Vector((math.cos(ang) * 0.295, math.sin(ang) * 0.295, 0.040))
        p1 = Vector((math.cos(ang) * 0.242, math.sin(ang) * 0.242, 0.145))
        _add_strut(b, f"ped_gusset_{i}", p0, p1, 0.016, 0.028, gunmetal, uv_weight=0.05)

    # Toothed azimuth slew ring & upper bearing race
    _add_gear_ring(b, "ped_slew_gear", (0.0, 0.0, 0.192), "Z", 0.278, 0.312, 0.088, 28, dark_iron, uv_weight=0.45)
    b.add_cylinder("ped_collar", (0.0, 0.0, 0.262), 0.268, 0.255, 0.054, 18, gunmetal, uv_weight=0.25)
    _add_hex_bolts(b, "ped_collar_bolts", (0.0, 0.0, 0.290), 0.238, 10, 0.013, 0.016, dark_iron)
    b.add_cylinder("ped_upper_drum", (0.0, 0.0, 0.365), 0.226, 0.218, 0.155, 18, steel_panel, uv_weight=0.30)
    b.add_cylinder("ped_top_cap", (0.0, 0.0, 0.448), 0.246, 0.240, 0.032, 18, dark_iron, uv_weight=0.22)

    # Side drive gear assembly on +Y flank (viewer's RIGHT in FRONT, LEFT in BACK, foreground in LEFT SIDE)
    b.add_cylinder("drv_housing", (0.01, 0.215, 0.355), 0.095, 0.088, 0.115, 12, dark_iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.14)
    _add_gear_ring(b, "drv_gear", (0.01, 0.285, 0.355), "Y", 0.112, 0.136, 0.048, 16, gunmetal, uv_weight=0.24)
    b.add_cylinder("drv_axle", (0.01, 0.318, 0.355), 0.046, 0.038, 0.058, 12, brass_wear,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)

    # 2. Yoke A-frames, elevation trunnion & geared elevation sector arc
    tr_x, tr_z = -0.02, 0.875
    b.add_cylinder("trunnion_shaft", (tr_x, 0.0, tr_z), 0.112, 0.112, 0.48, 14, dark_iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.24)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        yc = side * 0.168
        # Twin angled outer legs of yoke A-frame
        _add_strut(b, f"yoke_fwd_{tag}", Vector((0.125, yc, 0.445)), Vector((tr_x + 0.04, yc, tr_z - 0.03)),
                   0.026, 0.032, steel_panel, uv_weight=0.16)
        _add_strut(b, f"yoke_aft_{tag}", Vector((-0.145, yc, 0.445)), Vector((tr_x - 0.04, yc, tr_z - 0.03)),
                   0.026, 0.032, steel_panel, uv_weight=0.16)
        # Mid horizontal & diagonal truss braces inside yoke frame
        _add_strut(b, f"yoke_mid_{tag}", Vector((0.06, yc, 0.65)), Vector((-0.09, yc, 0.65)),
                   0.020, 0.022, gunmetal, uv_weight=0.06)
        _add_strut(b, f"yoke_x1_{tag}", Vector((-0.12, yc, 0.48)), Vector((0.05, yc, 0.64)),
                   0.015, 0.018, gunmetal, uv_weight=0.05)
        _add_strut(b, f"yoke_x2_{tag}", Vector((0.09, yc, 0.48)), Vector((-0.08, yc, 0.64)),
                   0.015, 0.018, gunmetal, uv_weight=0.05)
        # Circular bearing boss & bolted end cap on trunnion
        b.add_cylinder(f"trun_boss_{tag}", (tr_x, side * 0.215, tr_z), 0.132, 0.125, 0.070, 14, gunmetal,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.12)
        _add_hex_bolts(b, f"trun_bolts_{tag}", (tr_x, side * 0.252, tr_z), 0.094, 6, 0.010, 0.014, dark_iron, axis="Y")

    # Central vertical worm-drive rack column between yoke arms (visible in BACK view)
    b.add_box("worm_col", (tr_x - 0.04, 0.0, 0.64), (0.090, 0.072, 0.42), dark_iron, bevel=0.005, uv_weight=0.18)
    for ri in range(10):
        rz = 0.47 + ri * 0.038
        b.add_box(f"worm_tooth_{ri}", (tr_x - 0.092, 0.0, rz), (0.024, 0.064, 0.016), gunmetal, bevel=0.002, uv_weight=0.02)

    # Curved toothed elevation sector gear arc projecting aft (-X)
    arc_r_in, arc_r_out = 0.315, 0.372
    arc_hw = 0.036
    arc_segs = 11
    a_start, a_end = math.radians(172.0), math.radians(252.0)  # aft-downward sweep (-X, -Z)
    bm_arc = bmesh.new()
    verts_ring = []
    for i in range(arc_segs + 1):
        a = a_start + (a_end - a_start) * (i / float(arc_segs))
        ca, sa = math.cos(a), math.sin(a)
        vi0 = bm_arc.verts.new((tr_x + ca * arc_r_in, -arc_hw, tr_z + sa * arc_r_in))
        vi1 = bm_arc.verts.new((tr_x + ca * arc_r_in, arc_hw, tr_z + sa * arc_r_in))
        vo0 = bm_arc.verts.new((tr_x + ca * arc_r_out, -arc_hw, tr_z + sa * arc_r_out))
        vo1 = bm_arc.verts.new((tr_x + ca * arc_r_out, arc_hw, tr_z + sa * arc_r_out))
        verts_ring.append((vi0, vi1, vo0, vo1))
    for i in range(arc_segs):
        a0, a1, a2, a3 = verts_ring[i]
        b0, b1, b2, b3 = verts_ring[i + 1]
        bm_arc.faces.new((a0, b0, b1, a1))
        bm_arc.faces.new((a2, a3, b3, b2))
        bm_arc.faces.new((a0, a2, b2, b0))
        bm_arc.faces.new((a1, b1, b3, a3))
    bm_arc.faces.new((verts_ring[0][0], verts_ring[0][1], verts_ring[0][3], verts_ring[0][2]))
    bm_arc.faces.new((verts_ring[-1][0], verts_ring[-1][2], verts_ring[-1][3], verts_ring[-1][1]))
    # Outer teeth along sector gear
    for i in range(arc_segs + 1):
        a = a_start + (a_end - a_start) * (i / float(arc_segs))
        ca, sa = math.cos(a), math.sin(a)
        px = tr_x + ca * (arc_r_out + 0.015)
        pz = tr_z + sa * (arc_r_out + 0.015)
        m = (
            Matrix.Translation((px, 0.0, pz))
            @ Matrix.Rotation(-a, 4, "Y")
            @ Matrix.Diagonal((0.036, arc_hw * 1.92, 0.022, 1.0))
        )
        bmesh.ops.create_cube(bm_arc, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_arc, faces=bm_arc.faces)
    b._finish_bm("elev_sector_arc", bm_arc, dark_iron, smooth_angle_deg=24.0, uv_weight=0.32)

    # Sector gear radial spokes linking arc solidly to trunnion
    for frac in (0.04, 0.34, 0.66, 0.96):
        a = a_start + (a_end - a_start) * frac
        p_end = Vector((tr_x + math.cos(a) * (arc_r_in + 0.015), 0.0, tr_z + math.sin(a) * (arc_r_in + 0.015)))
        _add_strut(b, f"arc_spoke_{frac:.2f}", Vector((tr_x, 0.0, tr_z)), p_end, 0.020, 0.024, gunmetal, uv_weight=0.06)

    # 3. Curved faceted-parabolic reflector dish (pitched 18 deg upward toward +X,+Z)
    dish_cx, dish_cz = 0.255, 1.125
    dish_pitch = math.radians(18.0)
    dish_thick = 0.056
    nu, nv = 16, 6
    bm_d = bmesh.new()
    f_grid = []
    b_grid = []
    for iu in range(nu + 1):
        u = -1.0 + 2.0 * (iu / float(nu))
        fc, bc = [], []
        for iv in range(nv + 1):
            v = -1.0 + 2.0 * (iv / float(nv))
            fc.append(bm_d.verts.new(_dish_surface_pt(u, v, dish_cx, dish_cz, dish_pitch, 0.0)))
            bc.append(bm_d.verts.new(_dish_surface_pt(u, v, dish_cx, dish_cz, dish_pitch, -dish_thick)))
        f_grid.append(fc)
        b_grid.append(bc)
    for iu in range(nu):
        for iv in range(nv):
            bm_d.faces.new((f_grid[iu][iv], f_grid[iu + 1][iv], f_grid[iu + 1][iv + 1], f_grid[iu][iv + 1]))
            bm_d.faces.new((b_grid[iu][iv + 1], b_grid[iu + 1][iv + 1], b_grid[iu + 1][iv], b_grid[iu][iv]))
    # Closed outer perimeter rim
    for iu in range(nu):
        bm_d.faces.new((f_grid[iu][0], b_grid[iu][0], b_grid[iu + 1][0], f_grid[iu + 1][0]))
        bm_d.faces.new((f_grid[iu + 1][nv], b_grid[iu + 1][nv], b_grid[iu][nv], f_grid[iu][nv]))
    for iv in range(nv):
        bm_d.faces.new((f_grid[0][iv + 1], b_grid[0][iv + 1], b_grid[0][iv], f_grid[0][iv]))
        bm_d.faces.new((f_grid[nu][iv], b_grid[nu][iv], b_grid[nu][iv + 1], f_grid[nu][iv + 1]))
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    b._finish_bm("dish_shell", bm_d, steel_panel, smooth_angle_deg=32.0, uv_weight=2.8)

    # Continuous mitered front & rear panel ribs + outer rim frame (zero stair-step notches)
    u_ribs = [-1.0, -0.68, -0.34, 0.0, 0.34, 0.68, 1.0]
    v_ribs = [-1.0, -0.35, 0.35, 1.0]
    v_samples = [-1.0 + 2.0 * i / 6.0 for i in range(7)]
    u_samples = [-1.0 + 2.0 * i / 12.0 for i in range(13)]
    for iu, u in enumerate(u_ribs):
        is_edge = abs(u) > 0.99
        pts = [(u, v) for v in v_samples]
        _add_dish_strip(b, f"f_vrib_{iu}", pts, 0.032 if is_edge else 0.019, -0.008, 0.030 if is_edge else 0.022,
                        dish_cx, dish_cz, dish_pitch, "v", dark_iron if is_edge else gunmetal, uv_weight=0.08)
        _add_dish_strip(b, f"b_vrib_{iu}", pts, 0.034 if is_edge else 0.024, -dish_thick - 0.072, -dish_thick + 0.008,
                        dish_cx, dish_cz, dish_pitch, "v", dark_iron, uv_weight=0.09)

    for iv_idx, v in enumerate(v_ribs):
        is_edge = abs(v) > 0.99
        pts = [(u, v) for u in u_samples]
        _add_dish_strip(b, f"f_hrib_{iv_idx}", pts, 0.030 if is_edge else 0.018, -0.008, 0.030 if is_edge else 0.022,
                        dish_cx, dish_cz, dish_pitch, "u", dark_iron if is_edge else gunmetal, uv_weight=0.10)
        _add_dish_strip(b, f"b_hrib_{iv_idx}", pts, 0.034 if is_edge else 0.022, -dish_thick - 0.072, -dish_thick + 0.008,
                        dish_cx, dish_cz, dish_pitch, "u", dark_iron, uv_weight=0.12)

    # Outer front horizontal louvered slat detail on left & right wing bays (|u| in [0.68, 1.0])
    for side_idx, (u0, u1) in enumerate(((-0.98, -0.70), (0.70, 0.98))):
        pts_u = [u0 + (u1 - u0) * i / 3.0 for i in range(4)]
        for li in range(5):
            vv = -0.26 + li * 0.13
            _add_dish_strip(b, f"louver_{side_idx}_{li}", [(u, vv) for u in pts_u], 0.009, -0.004, 0.018,
                            dish_cx, dish_cz, dish_pitch, "u", dark_iron, uv_weight=0.03)

    # Rear X-braced diagonal truss struts across every bay
    for bu in range(len(u_ribs) - 1):
        ua, ub = u_ribs[bu], u_ribs[bu + 1]
        for bv in range(len(v_ribs) - 1):
            va, vb = v_ribs[bv], v_ribs[bv + 1]
            off = -dish_thick - 0.040
            p00 = _dish_surface_pt(ua, va, dish_cx, dish_cz, dish_pitch, off)
            p11 = _dish_surface_pt(ub, vb, dish_cx, dish_cz, dish_pitch, off)
            p10 = _dish_surface_pt(ub, va, dish_cx, dish_cz, dish_pitch, off)
            p01 = _dish_surface_pt(ua, vb, dish_cx, dish_cz, dish_pitch, off)
            _add_strut(b, f"bx1_{bu}_{bv}", p00, p11, 0.016, 0.022, gunmetal, uv_weight=0.03)
            _add_strut(b, f"bx2_{bu}_{bv}", p10, p01, 0.016, 0.022, gunmetal, uv_weight=0.03)

    # Heavy twin rear pivot brackets connecting dish rear truss solidly onto elevation trunnion
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        yc = side * 0.168
        u_b = side * (0.168 / 1.37)
        p_dish_hi = _dish_surface_pt(u_b, 0.34, dish_cx, dish_cz, dish_pitch, -dish_thick - 0.045)
        p_dish_lo = _dish_surface_pt(u_b, -0.34, dish_cx, dish_cz, dish_pitch, -dish_thick - 0.045)
        p_trun = Vector((tr_x, yc, tr_z))
        _add_strut(b, f"mount_hi_{tag}", p_dish_hi, p_trun, 0.036, 0.042, steel_panel, uv_weight=0.10)
        _add_strut(b, f"mount_lo_{tag}", p_dish_lo, p_trun, 0.036, 0.042, steel_panel, uv_weight=0.10)
        p_mid = _dish_surface_pt(u_b, 0.0, dish_cx, dish_cz, dish_pitch, -dish_thick - 0.045)
        _add_strut(b, f"mount_mid_{tag}", p_mid, p_trun, 0.042, 0.048, dark_iron, uv_weight=0.10)

    # Central horizontal cross-bar anchoring elevation sector arc into dish center spine
    _add_strut(b, "arc_link", Vector((tr_x - 0.30, 0.0, tr_z - 0.06)),
               _dish_surface_pt(0.0, -0.45, dish_cx, dish_cz, dish_pitch, -dish_thick - 0.055),
               0.030, 0.036, gunmetal, uv_weight=0.08)

    # 4. Feed horn tripod & glowing icy-cyan emitter tip (+X projecting to ~1.47m)
    dish_n = Vector((math.cos(dish_pitch), 0.0, math.sin(dish_pitch)))
    dish_u_v = Vector((-math.sin(dish_pitch), 0.0, math.cos(dish_pitch)))
    hub_pos = Vector((dish_cx, 0.0, dish_cz))
    horn_len = 1.02
    horn_nose = hub_pos + dish_n * horn_len

    # Central bolted dish hub pad
    hub_rot = (0.0, math.pi * 0.5 - dish_pitch, 0.0)
    b.add_cylinder("dish_hub", tuple(hub_pos + dish_n * 0.025), 0.225, 0.205, 0.065, 16, dark_iron,
                   rot=hub_rot, uv_weight=0.22)
    b.add_cylinder("dish_hub_collar", tuple(hub_pos + dish_n * 0.072), 0.165, 0.155, 0.048, 14, gunmetal,
                   rot=hub_rot, uv_weight=0.14)

    # Tapered conical feed-horn waveguide boom
    b.add_cyl_between("feed_cone", hub_pos + dish_n * 0.075, horn_nose - dish_n * 0.04, 0.145, 0.058, 14,
                      steel_panel, uv_weight=0.45)
    # Clamping collar rings near nose
    b.add_cyl_between("feed_clamp", horn_nose - dish_n * 0.12, horn_nose - dish_n * 0.03, 0.086, 0.076, 12,
                      dark_iron, uv_weight=0.14)
    b.add_cyl_between("feed_nozzle", horn_nose - dish_n * 0.03, horn_nose + dish_n * 0.06, 0.068, 0.046, 12,
                      gunmetal, uv_weight=0.12)

    # Glowing icy-cyan emitter rod projecting cleanly from nozzle ring (matches 01_concept_alone)
    emit_p0 = horn_nose + dish_n * 0.055
    emit_p1 = horn_nose + dish_n * 0.180
    b.add_cyl_between("feed_cyan_base", emit_p0, emit_p0 + dish_n * 0.045, 0.044, 0.036, 10,
                      dark_iron, uv_weight=0.08)
    b.add_cyl_between("feed_cyan_tip", emit_p0 + dish_n * 0.040, emit_p1, 0.024, 0.020, 10,
                      cyan_glow, uv_weight=0.10)

    # 3 sturdy cylindrical support struts (1 top-center, 2 lower-left/right matching FRONT & 3/4 HERO)
    strut_anchors = [
        (0.0, 0.90),        # top center
        (-0.34, -0.82),     # lower right (-Y)
        (0.34, -0.82),      # lower left (+Y)
    ]
    clamp_pt = horn_nose - dish_n * 0.075
    for idx, (au, av) in enumerate(strut_anchors):
        p_dish = _dish_surface_pt(au, av, dish_cx, dish_cz, dish_pitch, 0.014)
        # Offset slight mount ring on clamp collar so struts meet cleanly around barrel
        d_rad = (p_dish - hub_pos)
        d_rad = d_rad - dish_n * d_rad.dot(dish_n)
        if d_rad.length > 1e-4:
            d_rad.normalize()
        p_tip = clamp_pt + d_rad * 0.062
        b.add_cyl_between(f"tripod_strut_{idx}", p_dish, p_tip, 0.024, 0.020, 8, dark_iron, uv_weight=0.14)
        # Small bolted anchor pad on dish face
        b.add_cyl_between(f"tripod_pad_{idx}", p_dish - dish_n * 0.015, p_dish + dish_n * 0.026,
                          0.046, 0.038, 8, gunmetal, uv_weight=0.05)

    out_glb = b.finalize_and_bake(
        stem="part_radar_dish",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.45,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_part_radar_dish()
