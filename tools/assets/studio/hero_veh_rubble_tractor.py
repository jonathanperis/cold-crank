#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #31: Rubble Tractor (`veh_rubble_tractor`).

Matches docs/concepts/assets/veh_rubble_tractor_turnaround.jpg 1:1.
Vehicle orientation invariant (all Cold Crank vehicles):
  - +X = Vehicle FRONT (serrated bulldozer blade, louvered radiator grille, headlights)
  - -X = Vehicle REAR (saddle tanks, sloped fuel deck, twin-shank hydraulic ripper)
  - -Y = RIGHT flank, +Y = LEFT flank, +Z = UP (grounded strictly at Z=0.000)
Target bounds: ~2.66 × 1.54 × 1.38 m (matches legacy 2.663 × 1.594 × 1.376 m & radius=1.20 m).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_rubble_tractor.py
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


def _make_mat(name: str, base_color, roughness: float = 0.72, metallic: float = 0.36,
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
    pts = []
    for i in range(n_arc + 1):
        a = -math.pi * 0.5 + math.pi * (i / float(n_arc))
        pts.append((x1 + math.cos(a) * r, zc + math.sin(a) * r))
    for i in range(n_arc + 1):
        a = math.pi * 0.5 + math.pi * (i / float(n_arc))
        pts.append((x0 + math.cos(a) * r, zc + math.sin(a) * r))
    return pts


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
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=d.length
    )
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=uv_weight)


def _add_crawler_track(b: HeroSceneBuilder, tag: str, cy: float, iron, steel, dark_rec):
    x0, x1 = -0.62, 0.44
    zc = 0.215
    r_in, r_out = 0.165, 0.198
    half_w = 0.140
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
    b._finish_bm(f"trk_belt_{tag}", bm, iron, smooth_angle_deg=35.0, uv_weight=0.78)

    # 2. 32 protruding transverse grouser cleats (bottom cleat strictly hits Z=0.000!)
    bm_c = bmesh.new()
    cl = [0.0]
    for i in range(n):
        ax, az = p_out[i]
        bx, bz = p_out[(i + 1) % n]
        cl.append(cl[-1] + math.hypot(bx - ax, bz - az))
    total_len = cl[-1]
    n_cleats = 32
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
        cx_ref = min(max(px, x0), x1)
        if nx * (px - cx_ref) + nz * (pz - zc) < 0:
            nx, nz = -nx, -nz
        ang = math.atan2(nz, nx)
        # First diagonal axis maps to radial outward (nx, nz): 0.017 rad -> half 0.0085 + offset 0.0085 = 0.017 = zc - r_out!
        m = (
            Matrix.Translation((px + nx * 0.0085, cy, pz + nz * 0.0085))
            @ Matrix.Rotation(-ang, 4, "Y")
            @ Matrix.Diagonal((0.017, half_w * 2.02, 0.026, 1.0))
        )
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    b._finish_bm(f"trk_cleat_{tag}", bm_c, steel, smooth_angle_deg=24.0, uv_weight=0.56)

    # 3. Suspension backing plate, rear drive sprocket, front idler, 6 lower bogies, 2 carrier rollers
    b.add_box(f"trk_back_{tag}", ((x0 + x1) * 0.5, cy, zc), (x1 - x0 + 0.08, half_w * 1.32, 0.24), dark_rec, bevel=0.0, uv_weight=0.38)
    b.add_cylinder(f"trk_sprok_{tag}", (x0, cy, zc), 0.156, 0.156, half_w * 1.76, 14, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.30)
    b.add_cylinder(f"trk_idler_{tag}", (x1, cy, zc), 0.152, 0.152, half_w * 1.74, 14, steel, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.30)
    sign = 1.0 if cy > 0 else -1.0
    # Final drive outer sprocket hub cap
    b.add_cylinder(f"trk_hub_{tag}", (x0, cy + sign * (half_w * 0.90), zc), 0.072, 0.068, 0.055, 12, steel, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.14)
    for bi in range(6):
        bx = -0.45 + bi * 0.145
        b.add_cylinder(f"trk_bog_{tag}_{bi}", (bx, cy, 0.098), 0.062, 0.062, half_w * 1.68, 10, steel, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.11)
    for ri, rx in enumerate((-0.34, 0.16)):
        b.add_cylinder(f"trk_ret_{tag}_{ri}", (rx, cy, 0.335), 0.044, 0.044, half_w * 1.62, 8, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)

    # Stepped heavy outer roller-frame guard beam + push-arm trunnion pivot hub
    b.add_box(f"trk_guard_{tag}", (-0.06, cy + sign * (half_w * 0.88), 0.215), (0.96, 0.058, 0.12), steel, bevel=0.008, uv_weight=0.36)
    b.add_box(f"trk_guard_top_{tag}", (-0.02, cy + sign * (half_w * 0.92), 0.275), (0.72, 0.040, 0.045), iron, bevel=0.004, uv_weight=0.16)
    b.add_cylinder(f"trk_trun_{tag}", (-0.35, cy + sign * (half_w + 0.025), 0.210), 0.062, 0.062, 0.072, 10, iron, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.12)


def _add_dozer_blade(b: HeroSceneBuilder, blade_mat, iron, steel, ochre):
    """Wide concave bulldozer blade with 9 cutting teeth, spill-guard bar rack & push beams."""
    n_u = 11
    n_v = 8
    thick = 0.048
    half_y = 0.76

    bm = bmesh.new()
    front_grid, back_grid = [], []
    for iv in range(n_v):
        t = iv / float(n_v - 1)
        z = 0.032 + t * 0.460
        # Concave C-curve: bottom lip juts forward (+1.24), recedes mid-height (+1.07), curls slightly top (+1.14)
        x_front = 1.24 - 0.175 * math.sin(math.pi * (t ** 0.78)) - 0.10 * t
        fr, bk = [], []
        for iu in range(n_u):
            s = -1.0 + 2.0 * (iu / float(n_u - 1))
            y = s * half_y
            # Very slight wrap-forward at outer blade cheeks
            x_wrap = 0.024 * (s * s)
            fr.append(bm.verts.new((x_front + x_wrap, y, z)))
            bk.append(bm.verts.new((x_front + x_wrap - thick, y * 0.996, z)))
        front_grid.append(fr)
        back_grid.append(bk)

    for iv in range(n_v - 1):
        for iu in range(n_u - 1):
            bm.faces.new((front_grid[iv][iu], front_grid[iv][iu + 1], front_grid[iv + 1][iu + 1], front_grid[iv + 1][iu]))
            bm.faces.new((back_grid[iv][iu + 1], back_grid[iv][iu], back_grid[iv + 1][iu], back_grid[iv + 1][iu + 1]))
    for iu in range(n_u - 1):
        bm.faces.new((front_grid[-1][iu], front_grid[-1][iu + 1], back_grid[-1][iu + 1], back_grid[-1][iu]))
        bm.faces.new((back_grid[0][iu], back_grid[0][iu + 1], front_grid[0][iu + 1], front_grid[0][iu]))
    for iv in range(n_v - 1):
        bm.faces.new((back_grid[iv][0], front_grid[iv][0], front_grid[iv + 1][0], back_grid[iv + 1][0]))
        bm.faces.new((front_grid[iv][-1], back_grid[iv][-1], back_grid[iv + 1][-1], front_grid[iv + 1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("dozer_moldboard", bm, blade_mat, smooth_angle_deg=42.0, uv_weight=1.45)

    # Lower cutting lip plate resting right above ground teeth
    b.add_box("dozer_lip", (1.205, 0.0, 0.044), (0.095, half_y * 2.01, 0.036), iron, bevel=0.004, uv_weight=0.35)

    # 9 forged cutting teeth along bottom edge (tips kiss Z=0.000, reach X=+1.34!)
    for ti in range(9):
        ty = -0.66 + ti * (1.32 / 8.0)
        pts_xz = [
            (1.16, 0.056), (1.27, 0.050), (1.34, 0.012), (1.34, 0.000), (1.16, 0.000),
        ]
        bm_t = bmesh.new()
        hw = 0.025
        v0 = [bm_t.verts.new((x, ty - hw, z)) for x, z in pts_xz]
        v1 = [bm_t.verts.new((x, ty + hw, z)) for x, z in pts_xz]
        nn = len(pts_xz)
        for i in range(nn):
            j = (i + 1) % nn
            bm_t.faces.new((v0[i], v0[j], v1[j], v1[i]))
        bm_t.faces.new(list(reversed(v0)))
        bm_t.faces.new(v1)
        bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
        b._finish_bm(f"dozer_tooth_{ti}", bm_t, steel, smooth_angle_deg=24.0, uv_weight=0.07)

    # Outer wrap-back cheek side plates (match curved blade ends cleanly)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        pts_xz = [
            (0.95, 0.028), (1.24, 0.028), (1.165, 0.492), (0.97, 0.492), (0.93, 0.24),
        ]
        bm_ck = bmesh.new()
        cy_out = side * half_y
        cy_in = side * (half_y - 0.036)
        v0 = [bm_ck.verts.new((x, cy_in, z)) for x, z in pts_xz]
        v1 = [bm_ck.verts.new((x, cy_out, z)) for x, z in pts_xz]
        nn = len(pts_xz)
        for i in range(nn):
            j = (i + 1) % nn
            bm_ck.faces.new((v0[i], v0[j], v1[j], v1[i]))
        bm_ck.faces.new(list(reversed(v0)))
        bm_ck.faces.new(v1)
        bmesh.ops.recalc_face_normals(bm_ck, faces=bm_ck.faces)
        b._finish_bm(f"dozer_cheek_{st}", bm_ck, iron, smooth_angle_deg=24.0, uv_weight=0.30)

    # Upper spill-guard rack (Z=0.49..0.625, welded dead-center on curved moldboard rim!)
    b.add_box("spill_top", (1.125, 0.0, 0.618), (0.042, half_y * 2.00, 0.030), iron, bevel=0.004, uv_weight=0.22)
    b.add_box("spill_bot", (1.125, 0.0, 0.496), (0.048, half_y * 2.00, 0.028), iron, bevel=0.003, uv_weight=0.18)
    for bi in range(15):
        by = -0.73 + bi * (1.46 / 14.0)
        bw = 0.034 if bi in (0, 14) else 0.022
        b.add_box(f"spill_bar_{bi}", (1.125, by, 0.556), (0.026, bw, 0.115), steel, bevel=0.0, uv_weight=0.04)

    # Rear stiffening ribs & cross-box strictly behind concave blade back (x_back >= 0.967!)
    for ry in (-0.54, -0.22, 0.22, 0.54):
        b.add_box(f"blade_rib_{ry:.2f}", (0.925, ry, 0.285), (0.072, 0.040, 0.37), iron, bevel=0.004, uv_weight=0.12)
    b.add_box("blade_xbeam", (0.895, 0.0, 0.175), (0.095, 1.24, 0.095), steel, bevel=0.006, uv_weight=0.28)

    # Heavy outer push-arm beams, pitch struts & front hydraulic lift rams
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_angled_beam(b, f"push_arm_{st}", (-0.35, side * 0.615, 0.210), (0.92, side * 0.610, 0.155), 0.068, 0.098, iron, uv_weight=0.40)
        _add_angled_beam(b, f"pitch_str_{st}", (0.44, side * 0.575, 0.255), (0.91, side * 0.560, 0.355), 0.046, 0.056, steel, uv_weight=0.18)
        # Blade ear mount bracket (strictly behind concave back wall!)
        b.add_box(f"blade_ear_{st}", (0.935, side * 0.46, 0.34), (0.085, 0.075, 0.14), iron, bevel=0.005, uv_weight=0.10)
        # Nose / ROPS hydraulic lift ram trunnion + cylinder + steel piston rod
        b.add_box(f"hyd_mnt_{st}", (0.56, side * 0.40, 0.78), (0.11, 0.10, 0.18), ochre, bevel=0.006, uv_weight=0.14)
        _add_angled_cyl(b, f"hyd_cyl_{st}", (0.56, side * 0.42, 0.79), (0.78, side * 0.44, 0.54), 0.042, 10, iron, uv_weight=0.18)
        _add_angled_cyl(b, f"hyd_rod_{st}", (0.75, side * 0.44, 0.57), (0.935, side * 0.46, 0.34), 0.024, 10, blade_mat, uv_weight=0.12)


def _add_ripper_shank(b: HeroSceneBuilder, tag: str, cy: float, steel):
    """Forged curved rear ripper claw hooking forward toward tracks, hovering above Z=0.000."""
    pts_xz = [
        (-1.08, 0.53), (-1.20, 0.52), (-1.27, 0.36), (-1.22, 0.19),
        (-1.11, 0.15), (-1.15, 0.25), (-1.19, 0.36), (-1.12, 0.42), (-1.04, 0.42),
    ]
    bm = bmesh.new()
    hw = 0.032
    v0 = [bm.verts.new((x, cy - hw, z)) for x, z in pts_xz]
    v1 = [bm.verts.new((x, cy + hw, z)) for x, z in pts_xz]
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"rip_shank_{tag}", bm, steel, smooth_angle_deg=26.0, uv_weight=0.22)


def build_hero_veh_rubble_tractor(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_rubble_tractor_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    ochre = _make_mat("Mat_Trac_Ochre", (0.285, 0.215, 0.095), roughness=0.72, metallic=0.22)
    iron = _make_mat("Mat_Trac_Iron", (0.072, 0.075, 0.080), roughness=0.62, metallic=0.45)
    steel = _make_mat("Mat_Trac_Steel", (0.105, 0.110, 0.118), roughness=0.56, metallic=0.48)
    blade_mat = _make_mat("Mat_Trac_Blade", (0.155, 0.162, 0.172), roughness=0.50, metallic=0.55)
    dark_rec = _make_mat("Mat_Trac_DarkRecess", (0.032, 0.034, 0.038), roughness=0.92, metallic=0.05)
    headlight = _make_mat(
        "Mat_Trac_Headlight", (1.0, 0.86, 0.56), roughness=0.16, metallic=0.0,
        emit_color=(1.0, 0.86, 0.56), emit_strength=1.70,
    )
    beacon_mat = _make_mat(
        "Mat_Trac_Beacon", (1.0, 0.52, 0.08), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.52, 0.08), emit_strength=1.85,
    )

    b = HeroSceneBuilder("StudioHero_veh_rubble_tractor")

    # 1. Twin heavy crawler tracks (32 grouser cleats, grounded Z=0.000..0.415)
    _add_crawler_track(b, "R", -0.43, iron, steel, dark_rec)
    _add_crawler_track(b, "L", 0.43, iron, steel, dark_rec)

    # 2. Central chassis hull & running-board fenders
    b.add_box("chassis_pan", (-0.14, 0.0, 0.36), (1.36, 0.58, 0.30), iron, bevel=0.010, uv_weight=0.72)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"fender_{st}", (-0.22, side * 0.43, 0.465), (1.12, 0.26, 0.052), iron, bevel=0.006, uv_weight=0.40)

    # 3. Armored ochre radiator nose, horizontal louvered grille & twin circular headlights
    b.add_box("rad_nose", (0.56, 0.0, 0.64), (0.22, 0.62, 0.46), ochre, bevel=0.018, uv_weight=0.58)
    b.add_box("rad_cav", (0.665, 0.0, 0.585), (0.032, 0.36, 0.30), dark_rec, bevel=0.0, uv_weight=0.22)
    for li in range(9):
        b.add_box(f"rad_lvr_{li}", (0.678, 0.0, 0.455 + li * 0.032), (0.016, 0.34, 0.012), iron, bevel=0.0, uv_weight=0.04)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_cylinder(f"hl_bez_{st}", (0.668, side * 0.225, 0.805), 0.044, 0.044, 0.038, 12, iron, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.07)
        b.add_cylinder(f"hl_ln_{st}", (0.686, side * 0.225, 0.805), 0.031, 0.031, 0.016, 12, headlight, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.06)

    # Hood roof cap, sloped shoulders & open-sided diesel engine bay
    b.add_box("hood_top", (0.28, 0.0, 0.862), (0.66, 0.58, 0.064), ochre, bevel=0.014, uv_weight=0.58)
    # Recessed dark engine bay block & sculpted diesel mechanicals
    b.add_box("eng_core", (0.22, 0.0, 0.64), (0.50, 0.40, 0.34), dark_rec, bevel=0.008, uv_weight=0.40)
    b.add_box("eng_head", (0.22, 0.0, 0.77), (0.44, 0.28, 0.09), steel, bevel=0.006, uv_weight=0.18)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"eng_rail_{st}", (0.22, side * 0.28, 0.50), (0.56, 0.056, 0.075), ochre, bevel=0.005, uv_weight=0.16)
        b.add_cylinder(f"eng_man_{st}", (0.22, side * 0.22, 0.66), 0.034, 0.034, 0.38, 10, iron, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.10)
        b.add_cylinder(f"eng_flt_{st}", (0.08, side * 0.23, 0.60), 0.036, 0.036, 0.14, 10, steel, uv_weight=0.08)
        # Forward engine cowling frame post
        b.add_box(f"eng_post_{st}", (0.46, side * 0.28, 0.68), (0.055, 0.058, 0.34), ochre, bevel=0.005, uv_weight=0.12)
        b.add_box(f"eng_back_{st}", (-0.02, side * 0.28, 0.68), (0.055, 0.068, 0.36), ochre, bevel=0.005, uv_weight=0.14)

    # Top mushroom air cleaner & curved-tip vertical exhaust stack (vehicle RIGHT / -Y side!)
    b.add_cylinder("air_stem", (0.16, 0.0, 0.905), 0.030, 0.030, 0.065, 10, iron, uv_weight=0.07)
    b.add_cylinder("air_cap", (0.16, 0.0, 0.955), 0.068, 0.062, 0.044, 12, steel, uv_weight=0.12)
    ex_x, ex_y = 0.34, -0.17
    b.add_cylinder("exh_base", (ex_x, ex_y, 0.90), 0.046, 0.046, 0.08, 12, iron, uv_weight=0.08)
    b.add_cylinder("exh_pipe", (ex_x, ex_y, 1.055), 0.030, 0.028, 0.26, 12, iron, uv_weight=0.16)
    _add_angled_cyl(b, "exh_tip", (ex_x, ex_y, 1.175), (ex_x - 0.040, ex_y, 1.225), 0.029, 12, iron, uv_weight=0.08)
    b.add_cylinder("exh_bore", (ex_x - 0.039, ex_y, 1.222), 0.021, 0.021, 0.016, 12, dark_rec, rot=(0.0, -0.68, 0.0), uv_weight=0.05)

    # 4. Open cab interior, saddle tanks, sloped rear fuel deck & 4-post tubular ROPS cage
    b.add_box("cab_floor", (-0.34, 0.0, 0.505), (0.68, 0.74, 0.058), iron, bevel=0.005, uv_weight=0.38)
    b.add_box("cab_dash", (-0.06, 0.0, 0.70), (0.16, 0.56, 0.34), iron, bevel=0.008, uv_weight=0.26)
    # Seat & levers
    b.add_box("seat_base", (-0.42, 0.0, 0.62), (0.24, 0.26, 0.14), dark_rec, bevel=0.006, uv_weight=0.14)
    b.add_box("seat_back", (-0.52, 0.0, 0.78), (0.065, 0.24, 0.24), dark_rec, bevel=0.006, uv_weight=0.12)
    for ly in (-0.08, 0.08):
        _add_angled_cyl(b, f"lever_{ly:.2f}", (-0.12, ly, 0.68), (-0.18, ly, 0.90), 0.012, 8, iron, uv_weight=0.05)

    # Low cab side sill walls + rear bulkhead + sloped ochre fuel deck
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"cab_sill_{st}", (-0.34, side * 0.35, 0.64), (0.60, 0.06, 0.24), iron, bevel=0.005, uv_weight=0.20)
        # Outboard ochre saddle fuel/hydraulic tank
        b.add_box(f"saddle_{st}", (-0.51, side * 0.43, 0.655), (0.36, 0.21, 0.29), ochre, bevel=0.018, uv_weight=0.36)
        b.add_box(f"sad_strap_{st}", (-0.51, side * 0.43, 0.655), (0.036, 0.222, 0.302), iron, bevel=0.0, uv_weight=0.08)

    b.add_box("rear_deck", (-0.70, 0.0, 0.66), (0.28, 0.68, 0.32), ochre, bevel=0.018, uv_weight=0.44)
    b.add_cylinder("fuel_filler", (-0.69, 0.18, 0.845), 0.044, 0.044, 0.06, 10, iron, uv_weight=0.07)

    # Heavy 4-post tubular steel ROPS roll cage + forward sweeper bars + roof canopy
    r_rops = 0.032
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        ys = side * 0.355
        # Front angled sweeper bar (fender/nose bracket -> front roof corner)
        _add_angled_cyl(b, f"rops_swp_{st}", (0.56, side * 0.34, 0.84), (0.02, ys, 1.225), r_rops, 10, steel, uv_weight=0.18)
        # Vertical mid pillar + rear corner post
        _add_angled_cyl(b, f"rops_mid_{st}", (0.00, ys, 0.50), (0.00, ys, 1.225), r_rops, 10, steel, uv_weight=0.16)
        _add_angled_cyl(b, f"rops_rr_{st}", (-0.62, ys, 0.50), (-0.62, ys, 1.225), r_rops, 10, steel, uv_weight=0.16)
        # Angled rear buttress strut
        _add_angled_cyl(b, f"rops_bt_{st}", (-0.62, ys, 1.22), (-0.78, side * 0.37, 0.56), r_rops, 10, steel, uv_weight=0.16)
        # Top longitudinal roof rail
        _add_angled_cyl(b, f"rops_tr_{st}", (-0.63, ys, 1.225), (0.03, ys, 1.225), r_rops, 10, steel, uv_weight=0.14)
        # Side protective vertical window grille bars (rear half of side window!)
        b.add_box(f"grd_sf_{st}", (-0.45, ys, 0.855), (0.34, 0.028, 0.024), iron, bevel=0.0, uv_weight=0.05)
        for gi in range(4):
            gx = -0.56 + gi * 0.072
            b.add_cylinder(f"grd_s_{st}_{gi}", (gx, ys, 1.035), 0.012, 0.012, 0.36, 8, iron, uv_weight=0.04)

    # Front & rear top ROPS header crossbars + rear window grille bars
    _add_angled_cyl(b, "rops_hf", (0.02, -0.355, 1.225), (0.02, 0.355, 1.225), r_rops, 10, steel, uv_weight=0.14)
    _add_angled_cyl(b, "rops_hr", (-0.62, -0.355, 1.225), (-0.62, 0.355, 1.225), r_rops, 10, steel, uv_weight=0.14)
    b.add_box("grd_rb", (-0.62, 0.0, 0.855), (0.028, 0.70, 0.026), iron, bevel=0.0, uv_weight=0.06)
    for gi in range(7):
        gy = -0.27 + gi * 0.090
        b.add_cylinder(f"grd_r_{gi}", (-0.62, gy, 1.035), 0.012, 0.012, 0.36, 8, iron, uv_weight=0.04)

    # Solid weathered steel ROPS canopy lid
    b.add_box("cab_roof", (-0.30, 0.0, 1.244), (0.74, 0.78, 0.048), steel, bevel=0.010, uv_weight=0.62)

    # Glowing amber rotary warning beacon centered near rear roof
    b.add_cylinder("bcn_base", (-0.42, 0.0, 1.280), 0.046, 0.040, 0.032, 12, iron, uv_weight=0.07)
    b.add_cylinder("bcn_dome", (-0.42, 0.0, 1.326), 0.034, 0.028, 0.072, 12, beacon_mat, uv_weight=0.09)
    b.add_cylinder("bcn_cap", (-0.42, 0.0, 1.368), 0.028, 0.014, 0.018, 12, beacon_mat, uv_weight=0.05)

    # 5. Wide concave bulldozer blade + 9 teeth + spill-guard rack + push arms + lift rams
    _add_dozer_blade(b, blade_mat, iron, steel, ochre)

    # 6. Rear twin-shank hydraulic ripper assembly (hovering cleanly above ground Z=0.18..0.72)
    b.add_box("rip_plate", (-0.80, 0.0, 0.44), (0.12, 0.62, 0.42), iron, bevel=0.008, uv_weight=0.28)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_angled_beam(b, f"rip_lo_{st}", (-0.82, side * 0.24, 0.34), (-1.13, side * 0.24, 0.44), 0.056, 0.068, steel, uv_weight=0.16)
        _add_angled_beam(b, f"rip_hi_{st}", (-0.82, side * 0.24, 0.54), (-1.13, side * 0.24, 0.52), 0.048, 0.058, iron, uv_weight=0.14)
        _add_angled_cyl(b, f"rip_cyl_{st}", (-0.80, side * 0.22, 0.68), (-1.02, side * 0.22, 0.58), 0.034, 10, iron, uv_weight=0.10)
        _add_angled_cyl(b, f"rip_rod_{st}", (-0.98, side * 0.22, 0.60), (-1.13, side * 0.22, 0.52), 0.020, 10, blade_mat, uv_weight=0.08)
    b.add_box("rip_beam", (-1.13, 0.0, 0.48), (0.13, 0.72, 0.13), steel, bevel=0.008, uv_weight=0.26)
    _add_ripper_shank(b, "L", 0.22, blade_mat)
    _add_ripper_shank(b, "R", -0.22, blade_mat)

    out_glb = b.finalize_and_bake(
        stem="veh_rubble_tractor",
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
    build_hero_veh_rubble_tractor()
