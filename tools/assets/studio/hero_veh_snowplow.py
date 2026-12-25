#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #29: Heavy Tracked Snowplow (`veh_snowplow`).

Matches docs/concepts/assets/veh_snowplow_turnaround.jpg 1:1.
Vehicle orientation invariant (all Cold Crank vehicles):
  - +X = Vehicle FRONT (V-plow prow, radiator grille, headlights)
  - -X = Vehicle REAR (fuel drum, cable winch, twin-tooth ice ripper)
  - -Y = RIGHT flank, +Y = LEFT flank, +Z = UP (grounded strictly at Z=0.000)
Bounds: ~2.42 × 1.44 × 1.15 m (matches legacy 2.35 × 1.42 × 1.06 m & VehicleRadius=1.20 m).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_snowplow.py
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


def _make_mat(name: str, base_color, roughness: float = 0.72, metallic: float = 0.42,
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


def _stadium_pts(x0: float, x1: float, zc: float, r: float, n_arc: int = 10):
    """CCW loop of (x, z) points along a stadium track outline."""
    pts = []
    # Front semicircle (+X)
    for i in range(n_arc + 1):
        a = -math.pi * 0.5 + math.pi * (i / float(n_arc))
        pts.append((x1 + math.cos(a) * r, zc + math.sin(a) * r))
    # Rear semicircle (-X)
    for i in range(n_arc + 1):
        a = math.pi * 0.5 + math.pi * (i / float(n_arc))
        pts.append((x0 + math.cos(a) * r, zc + math.sin(a) * r))
    return pts


def _add_crawler_track(b: HeroSceneBuilder, tag: str, cy: float, iron, steel, dark_rec):
    x0, x1 = -0.58, 0.34
    zc = 0.195
    r_in, r_out = 0.148, 0.179
    half_w = 0.115
    y0, y1 = cy - half_w, cy + half_w

    # 1. Closed stadium track belt band
    p_out = _stadium_pts(x0, x1, zc, r_out, n_arc=10)
    p_in = _stadium_pts(x0, x1, zc, r_in, n_arc=10)
    n = len(p_out)
    bm = bmesh.new()
    vo0 = [bm.verts.new((x, y0, z)) for x, z in p_out]
    vo1 = [bm.verts.new((x, y1, z)) for x, z in p_out]
    vi0 = [bm.verts.new((x, y0, z)) for x, z in p_in]
    vi1 = [bm.verts.new((x, y1, z)) for x, z in p_in]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo0[i], vo0[j], vo1[j], vo1[i]))
        bm.faces.new((vi1[i], vi1[j], vi0[j], vi0[i]))
        bm.faces.new((vo0[j], vo0[i], vi0[i], vi0[j]))
        bm.faces.new((vo1[i], vo1[j], vi1[j], vi1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"trk_belt_{tag}", bm, iron, smooth_angle_deg=35.0, uv_weight=0.72)

    # 2. 28 protruding transverse grouser cleats wrapping perimeter (cleat tip hits Z=0.000!)
    bm_c = bmesh.new()
    # Compute cumulative arc length
    cl = [0.0]
    for i in range(n):
        ax, az = p_out[i]
        bx, bz = p_out[(i + 1) % n]
        cl.append(cl[-1] + math.hypot(bx - ax, bz - az))
    total_len = cl[-1]
    n_cleats = 28
    for ci in range(n_cleats):
        s_t = (ci / float(n_cleats)) * total_len
        idx = 0
        while idx < n - 1 and cl[idx + 1] < s_t:
            idx += 1
        j = (idx + 1) % n
        seg_l = max(1e-5, cl[idx + 1] - cl[idx])
        f = (s_t - cl[idx]) / seg_l
        px = p_out[idx][0] + (p_out[j][0] - p_out[idx][0]) * f
        pz = p_out[idx][1] + (p_out[j][1] - p_out[idx][1]) * f
        tx, tz = p_out[j][0] - p_out[idx][0], p_out[j][1] - p_out[idx][1]
        tl = max(1e-5, math.hypot(tx, tz))
        nx, nz = tz / tl, -tx / tl
        # Check outward direction relative to stadium center
        cx_ref = min(max(px, x0), x1)
        if nx * (px - cx_ref) + nz * (pz - zc) < 0:
            nx, nz = -nx, -nz
        ang = math.atan2(nz, nx)
        m = (
            Matrix.Translation((px + nx * 0.008, cy, pz + nz * 0.008))
            @ Matrix.Rotation(-ang, 4, "Y")
            @ Matrix.Diagonal((0.016, half_w * 2.02, 0.024, 1.0))
        )
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    b._finish_bm(f"trk_cleat_{tag}", bm_c, steel, smooth_angle_deg=24.0, uv_weight=0.52)

    # 3. Inner suspension backing plate, idler, drive sprocket, 5 lower bogies, 2 return rollers & guard beam
    b.add_box(f"trk_back_{tag}", ((x0 + x1) * 0.5, cy, zc), (x1 - x0 + 0.08, half_w * 1.35, 0.22), dark_rec, bevel=0.0, uv_weight=0.35)
    b.add_cylinder(f"trk_idler_{tag}", (x1, cy, zc), 0.138, 0.138, half_w * 1.72, 14, steel, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.28)
    b.add_cylinder(f"trk_sprok_{tag}", (x0, cy, zc), 0.142, 0.142, half_w * 1.72, 14, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.28)
    for bi in range(5):
        bx = -0.42 + bi * 0.15
        b.add_cylinder(f"trk_bog_{tag}_{bi}", (bx, cy, 0.090), 0.060, 0.060, half_w * 1.66, 10, steel, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.12)
    for ri, rx in enumerate((-0.30, 0.08)):
        b.add_cylinder(f"trk_ret_{tag}_{ri}", (rx, cy, 0.306), 0.042, 0.042, half_w * 1.60, 8, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)
    # Heavy outer track roller-frame guard beam + push-arm pivot hub
    sign = 1.0 if cy > 0 else -1.0
    b.add_box(f"trk_guard_{tag}", (-0.12, cy + sign * (half_w * 0.90), 0.185), (0.88, 0.056, 0.11), steel, bevel=0.008, uv_weight=0.32)
    b.add_cylinder(f"trk_trun_{tag}", (-0.28, cy + sign * (half_w + 0.02), 0.185), 0.056, 0.056, 0.06, 10, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.10)


def _add_angled_beam(b: HeroSceneBuilder, name: str, p0, p1, w: float, h: float, mat, uv_weight: float = 0.22):
    a, c = Vector(p0), Vector(p1)
    d = c - a
    mid = (a + c) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, d.length, h, 1.0)))
    rot = d.normalized().to_track_quat("Y", "Z").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_weight)


def _add_angled_cyl(b: HeroSceneBuilder, name: str, p0, p1, radius: float, segs: int, mat, uv_weight: float = 0.16):
    a, c = Vector(p0), Vector(p1)
    d = c - a
    mid = (a + c) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=d.length)
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=uv_weight)


def _add_v_plow_blade(b: HeroSceneBuilder, blade_mat, iron, steel):
    """Solid thick curved V-plow moldboard (prow X=+1.24, wings X=+0.86, Y=±0.72, Z=0.014..0.620)."""
    n_u = 15  # across wings (-1..+1)
    n_v = 8   # bottom..top (0..1)
    thick = 0.044
    bm = bmesh.new()
    front_grid, back_grid = [], []
    for iv in range(n_v):
        t = iv / float(n_v - 1)
        z = 0.014 + t * 0.606
        # Concave vertical snow-scoop curve (sweeps back at mid-height, curls forward at upper lip)
        curve_back = 0.125 * math.sin(math.pi * (t ** 0.85)) - 0.045 * (t ** 2.4)
        fr, bk = [], []
        for iu in range(n_u):
            s = -1.0 + 2.0 * (iu / float(n_u - 1))
            y = s * 0.72
            x_front = 1.24 - 0.36 * abs(s) - curve_back
            # Subtle wing flare widening near top
            y_out = y * (1.0 + 0.025 * t)
            fr.append(bm.verts.new((x_front, y_out, z)))
            bk.append(bm.verts.new((x_front - thick, y_out * 0.992, z)))
        front_grid.append(fr)
        back_grid.append(bk)

    for iv in range(n_v - 1):
        for iu in range(n_u - 1):
            bm.faces.new((front_grid[iv][iu], front_grid[iv][iu + 1], front_grid[iv + 1][iu + 1], front_grid[iv + 1][iu]))
            bm.faces.new((back_grid[iv][iu + 1], back_grid[iv][iu], back_grid[iv + 1][iu], back_grid[iv + 1][iu + 1]))
    # Top/bottom edges
    for iu in range(n_u - 1):
        bm.faces.new((front_grid[-1][iu], front_grid[-1][iu + 1], back_grid[-1][iu + 1], back_grid[-1][iu]))
        bm.faces.new((back_grid[0][iu], back_grid[0][iu + 1], front_grid[0][iu + 1], front_grid[0][iu]))
    # Left/right wing end caps
    for iv in range(n_v - 1):
        bm.faces.new((back_grid[iv][0], front_grid[iv][0], front_grid[iv + 1][0], back_grid[iv + 1][0]))
        bm.faces.new((front_grid[iv][-1], back_grid[iv][-1], back_grid[iv + 1][-1], front_grid[iv + 1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("v_plow_blade", bm, blade_mat, smooth_angle_deg=42.0, uv_weight=1.35)

    # Vertical rear stiffening gusset ribs + lower cross-beam cleanly behind concave moldboard
    for s in (-0.76, -0.38, 0.0, 0.38, 0.76):
        xb = 1.24 - 0.36 * abs(s) - 0.165
        yb = s * 0.69
        b.add_box(f"plow_rib_{s:.2f}", (xb - 0.048, yb, 0.305), (0.075, 0.034, 0.44), iron, bevel=0.004, uv_weight=0.14)
    b.add_box("plow_xbeam", (0.76, 0.0, 0.18), (0.09, 1.08, 0.085), steel, bevel=0.006, uv_weight=0.32)

    # Heavy outer horizontal steel push-beams & angled hydraulic lift rams (clear behind front face!)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_angled_beam(b, f"push_arm_{st}", (-0.28, side * 0.55, 0.185), (0.74, side * 0.56, 0.175), 0.068, 0.095, steel, uv_weight=0.38)
        # Diagonal brace tying inner push-arm to center plow spine
        _add_angled_beam(b, f"push_in_{st}", (0.38, side * 0.52, 0.185), (0.77, side * 0.22, 0.185), 0.052, 0.065, iron, uv_weight=0.22)
        # Hydraulic lift ram (heavy outer barrel + chrome inner rod)
        _add_angled_cyl(b, f"hyd_cyl_{st}", (0.48, side * 0.34, 0.73), (0.68, side * 0.34, 0.50), 0.038, 10, iron, uv_weight=0.18)
        _add_angled_cyl(b, f"hyd_rod_{st}", (0.64, side * 0.34, 0.54), (0.81, side * 0.34, 0.32), 0.022, 10, blade_mat, uv_weight=0.12)
        # Nose trunnion bracket + rear plow mount bracket
        b.add_box(f"hyd_mnt_{st}", (0.48, side * 0.34, 0.71), (0.09, 0.09, 0.14), steel, bevel=0.006, uv_weight=0.12)


def _add_ripper_tooth(b: HeroSceneBuilder, tag: str, cy: float, steel):
    """Forged curved rear ice-ripper shank & chisel tooth seated solidly into rip_bar."""
    pts_xz = [
        (-0.86, 0.50), (-0.98, 0.48), (-1.11, 0.30), (-1.16, 0.14),
        (-1.08, 0.16), (-1.00, 0.29), (-0.90, 0.39), (-0.82, 0.39),
    ]
    bm = bmesh.new()
    hw = 0.034
    v0 = [bm.verts.new((x, cy - hw, z)) for x, z in pts_xz]
    v1 = [bm.verts.new((x, cy + hw, z)) for x, z in pts_xz]
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"ripper_{tag}", bm, steel, smooth_angle_deg=26.0, uv_weight=0.22)


def build_hero_veh_snowplow(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_snowplow_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    iron = _make_mat("Mat_Plow_Iron", (0.068, 0.072, 0.078), roughness=0.58, metallic=0.48)
    steel = _make_mat("Mat_Plow_Steel", (0.095, 0.102, 0.110), roughness=0.54, metallic=0.52)
    blade_mat = _make_mat("Mat_Plow_Blade", (0.145, 0.155, 0.165), roughness=0.48, metallic=0.58)
    dark_rec = _make_mat("Mat_Plow_DarkRecess", (0.032, 0.035, 0.040), roughness=0.92, metallic=0.05)
    cold_glass = _make_mat("Mat_Plow_ColdGlass", (0.15, 0.20, 0.25), roughness=0.24, metallic=0.28)
    warm_light = _make_mat(
        "Mat_Plow_WarmLight", (1.0, 0.78, 0.34), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.78, 0.34), emit_strength=1.65,
    )

    b = HeroSceneBuilder("StudioHero_veh_snowplow")

    # 1. Twin heavy crawler tracks with 28 grouser cleats, idlers, sprockets & bogies (Z=0.000..0.38)
    _add_crawler_track(b, "R", -0.40, iron, steel, dark_rec)
    _add_crawler_track(b, "L", 0.40, iron, steel, dark_rec)

    # 2. Central chassis hull, side fenders, toolboxes, exposed diesel engine bay & radiator nose
    b.add_box("chassis_pan", (-0.12, 0.0, 0.34), (1.04, 0.56, 0.28), iron, bevel=0.010, uv_weight=0.72)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"fender_{st}", (-0.14, side * 0.42, 0.445), (0.98, 0.25, 0.048), steel, bevel=0.006, uv_weight=0.42)
        b.add_box(f"tbox_{st}", (-0.34, side * 0.42, 0.555), (0.28, 0.19, 0.17), iron, bevel=0.008, uv_weight=0.24)

    # Exposed engine bay under armored hood plate (X=-0.02..+0.44)
    b.add_box("eng_block", (0.22, 0.0, 0.57), (0.42, 0.32, 0.22), dark_rec, bevel=0.008, uv_weight=0.38)
    for ci in range(4):
        b.add_box(f"eng_cyl_{ci}", (0.08 + ci * 0.09, 0.0, 0.67), (0.072, 0.24, 0.09), steel, bevel=0.004, uv_weight=0.10)
    for side in (-1.0, 1.0):
        b.add_cylinder(f"eng_man_{side:.0f}", (0.22, side * 0.20, 0.61), 0.028, 0.028, 0.36, 8, iron, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.10)
        b.add_box(f"hood_rail_{side:.0f}", (0.22, side * 0.24, 0.48), (0.48, 0.048, 0.06), steel, bevel=0.004, uv_weight=0.16)
    b.add_box("hood_top", (0.24, 0.0, 0.745), (0.56, 0.52, 0.075), steel, bevel=0.012, uv_weight=0.62)

    # Front louvered radiator nose + recessed dark grille + twin nose halogen headlights
    b.add_box("rad_nose", (0.49, 0.0, 0.57), (0.14, 0.54, 0.40), steel, bevel=0.012, uv_weight=0.48)
    b.add_box("rad_grill", (0.556, 0.0, 0.535), (0.026, 0.34, 0.26), dark_rec, bevel=0.0, uv_weight=0.26)
    for li in range(5):
        b.add_box(f"rad_slat_{li}", (0.568, 0.0, 0.44 + li * 0.048), (0.014, 0.32, 0.016), iron, bevel=0.0, uv_weight=0.06)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"hl_hs_{st}", (0.550, side * 0.20, 0.705), (0.048, 0.088, 0.072), iron, bevel=0.005, uv_weight=0.10)
        b.add_box(f"hl_ln_{st}", (0.574, side * 0.20, 0.705), (0.018, 0.066, 0.050), warm_light, bevel=0.0, uv_weight=0.10)

    # Right-side vertical curved exhaust pipe (soot-black hollow bore) & air-cleaner mushroom cap
    segs = 12
    ex_x, ex_y = 0.26, -0.17
    b.add_cylinder("exh_base", (ex_x, ex_y, 0.80), 0.044, 0.044, 0.08, segs, iron, uv_weight=0.10)
    b.add_cylinder("exh_pipe", (ex_x, ex_y, 0.94), 0.030, 0.028, 0.24, segs, iron, uv_weight=0.18)
    _add_angled_cyl(b, "exh_tip", (ex_x, ex_y, 1.045), (ex_x - 0.035, ex_y, 1.088), 0.029, segs, iron, uv_weight=0.08)
    b.add_cylinder("exh_bore", (ex_x - 0.034, ex_y, 1.085), 0.020, 0.020, 0.016, segs, dark_rec, rot=(0.0, -0.68, 0.0), uv_weight=0.06)
    b.add_cylinder("air_stem", (0.14, 0.12, 0.805), 0.026, 0.026, 0.06, 10, iron, uv_weight=0.08)
    b.add_cylinder("air_cap", (0.14, 0.12, 0.848), 0.062, 0.056, 0.038, 12, steel, uv_weight=0.14)

    # 3. Armored riveted operator cab + frosted windows + 4 cab roof halogen floodlamps
    b.add_box("cab_lo", (-0.25, 0.0, 0.62), (0.54, 0.72, 0.30), steel, bevel=0.010, uv_weight=0.68)
    b.add_box("cab_up", (-0.25, 0.0, 0.90), (0.52, 0.68, 0.28), steel, bevel=0.010, uv_weight=0.68)
    b.add_box("cab_roof", (-0.25, 0.0, 1.058), (0.57, 0.74, 0.048), iron, bevel=0.010, uv_weight=0.58)
    # Recessed twin front windshields
    for side in (-1.0, 1.0):
        b.add_box(f"win_f_{side:.0f}", (0.012, side * 0.155, 0.905), (0.026, 0.23, 0.17), cold_glass, bevel=0.0, uv_weight=0.18)
        # Side door frame + 2 side windows per flank
        for wi, wx in enumerate((-0.14, -0.36)):
            b.add_box(f"win_s_{side:.0f}_{wi}", (wx, side * 0.342, 0.905), (0.16, 0.024, 0.16), cold_glass, bevel=0.0, uv_weight=0.14)
    # Wide rear cab window
    b.add_box("win_b", (-0.512, 0.0, 0.915), (0.024, 0.34, 0.13), cold_glass, bevel=0.0, uv_weight=0.18)
    # 4 cab roof floodlamps (2 front + 2 rear)
    for fx, fdir, tag in ((0.005, 1.0, "F"), (-0.495, -1.0, "B")):
        for side in (-1.0, 1.0):
            st = "L" if side > 0 else "R"
            b.add_box(f"rlmp_hs_{tag}_{st}", (fx, side * 0.24, 1.112), (0.068, 0.105, 0.068), iron, bevel=0.006, uv_weight=0.12)
            b.add_box(f"rlmp_ln_{tag}_{st}", (fx + fdir * 0.036, side * 0.24, 1.112), (0.018, 0.080, 0.048), warm_light, bevel=0.0, uv_weight=0.10)

    # 4. Massive curved V-plow blade, push-beams & twin hydraulic lift rams
    _add_v_plow_blade(b, blade_mat, iron, steel)

    # 5. Rear cylindrical diesel fuel tank (seated solidly in steel cradles!), cable winch & ripper
    b.add_cylinder("rear_tank", (-0.64, 0.0, 0.625), 0.135, 0.135, 0.62, 16, steel, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.52)
    for sy in (-0.22, 0.22):
        b.add_cylinder(f"tank_str_{sy:.2f}", (-0.64, sy, 0.625), 0.142, 0.142, 0.030, 16, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)
        b.add_box(f"tank_crd_{sy:.2f}", (-0.64, sy, 0.495), (0.20, 0.044, 0.14), steel, bevel=0.004, uv_weight=0.10)
    # Lower cable winch drum + twin side cheek plates + tow shackles
    b.add_cylinder("winch_drum", (-0.75, 0.0, 0.43), 0.102, 0.102, 0.34, 14, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.32)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"winch_chk_{st}", (-0.75, side * 0.20, 0.43), (0.24, 0.048, 0.26), steel, bevel=0.006, uv_weight=0.22)
        b.add_box(f"shackle_{st}", (-0.86, side * 0.22, 0.27), (0.08, 0.048, 0.09), iron, bevel=0.005, uv_weight=0.10)
    # Articulated rear ripper swing-frame + 2 curved forged frost-ripper teeth
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_angled_beam(b, f"rip_arm_{st}", (-0.76, side * 0.20, 0.49), (-0.98, side * 0.20, 0.45), 0.056, 0.068, steel, uv_weight=0.18)
    b.add_box("rip_bar", (-0.92, 0.0, 0.44), (0.11, 0.48, 0.10), steel, bevel=0.008, uv_weight=0.24)
    _add_ripper_tooth(b, "L", 0.16, blade_mat)
    _add_ripper_tooth(b, "R", -0.16, blade_mat)

    out_glb = b.finalize_and_bake(
        stem="veh_snowplow",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.42,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_veh_snowplow()
