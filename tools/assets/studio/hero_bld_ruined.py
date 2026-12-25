#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #22: Ruined Building (`bld_ruined`).

Matches docs/concepts/assets/bld_ruined_turnaround.jpg 1:1 on a tight cracked concrete
foundation and cascading rubble/snow skirt (NO oversized flat square diorama board!),
strictly grounded at Z=0.000 and inside ±2.15 × ±2.15 m collision bounds:
  - 2-story shell-blasted brutalist poured-concrete industrial building (X,Y=-1.30..+1.30, Z=0.00..2.26)
  - Jagged diagonal/stepped blasted wall profiles & standalone corner stub pier (no boxy cuts!)
  - Real open broken industrial multi-pane dark-iron window frames (missing/bent muntin bars,
    zero glowing lights, zero overlap with rear breach!)
  - Exposed crossing rusted steel roof I-beam truss grid + snapped purlins & 3 jagged polygonal
    surviving concrete roof corner slabs tucked cleanly inside outer walls
  - Jagged partial 2nd-floor slab + large broken concrete floor slab tilted diagonally into rubble
  - ~22 bent rusted rebar rods jutting from stub pier, jagged break crests & hanging slabs
  - 2 contiguous sculpted faceted concrete rubble mounds + 20 angular shattered slab blocks &
    2 snapped steel girders (tight UV packing >= 68%!)
  - Sculpted organic Arctic snow drifts around foundation, rubble apron & surviving roof corners
  - Strictly non-emissive (has_emit=False)

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_ruined.py
"""

import math
import os
import random
import sys
import tempfile
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_mat(name: str, base_color, roughness: float = 0.85, metallic: float = 0.05):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _add_poly_slab(b: HeroSceneBuilder, name: str, pts_xy, z0: float, z1: float, mat, uv_w: float = 0.65):
    """Extruded manifold polygonal concrete slab (jagged broken roof/floor corner)."""
    bm = bmesh.new()
    vb = [bm.verts.new((px, py, z0)) for px, py in pts_xy]
    vt = [bm.verts.new((px, py, z1)) for px, py in pts_xy]
    n = len(pts_xy)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=24.0, uv_weight=uv_w)


def _add_jagged_wall_profile(b: HeroSceneBuilder, name: str, axis: str, fixed_coord: float,
                             thick: float, pts_uv, mat, uv_w: float = 0.55):
    """Manifold extruded jagged blasted wall profile (axis='Y' -> pts=(x,z); axis='X' -> pts=(y,z))."""
    bm = bmesh.new()
    h = thick * 0.5
    if axis == "Y":
        v0 = [bm.verts.new((u, fixed_coord - h, z)) for u, z in pts_uv]
        v1 = [bm.verts.new((u, fixed_coord + h, z)) for u, z in pts_uv]
    else:
        v0 = [bm.verts.new((fixed_coord - h, u, z)) for u, z in pts_uv]
        v1 = [bm.verts.new((fixed_coord + h, u, z)) for u, z in pts_uv]
    n = len(pts_uv)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((v0[i], v0[inext], v1[inext], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=24.0, uv_weight=uv_w)


def _add_step_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward_dir, depth: float,
                         peak_h: float, phase: float, mat_snow, n_len: int = 8, n_prof: int = 5):
    v0 = Vector(p0)
    v1 = Vector(p1)
    out = Vector(outward_dir).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.80) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.008 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
        ]
        for j in range(2, n_prof - 1):
            s = (j - 1) / float(n_prof - 2)
            pts.append(
                bp + out * (depth * env * s)
                + up * (peak_h * env * ((1.0 - s) ** 1.15) * (1.0 + 0.14 * math.sin(math.pi * s)))
            )
        pts.append(bp + out * (depth * env) - up * 0.002)
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(n_len - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_prof):
            jn = (j + 1) % n_prof
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.38)


def _add_rubble_mound_mesh(b: HeroSceneBuilder, name: str, cx: float, cy: float,
                           rx: float, ry: float, peak_h: float, seed: int, mat, uv_w: float = 0.95):
    """Contiguous sculpted faceted rubble mound (1 single UV island instead of hundreds!)."""
    rng = random.Random(seed)
    nx, ny = 8, 8
    bm = bmesh.new()
    grid = []
    for iy in range(ny + 1):
        row = []
        v = -1.0 + 2.0 * (iy / float(ny))
        for ix in range(nx + 1):
            u = -1.0 + 2.0 * (ix / float(nx))
            d2 = u * u + v * v
            edge = ix in (0, nx) or iy in (0, ny)
            if edge or d2 >= 1.0:
                z = 0.0
            else:
                falloff = (1.0 - d2) ** 1.08
                bump = 0.72 + 0.56 * rng.random()
                z = max(0.02, peak_h * falloff * bump)
            px = max(-1.62, min(1.62, cx + u * rx))
            py = max(-1.62, min(1.62, cy + v * ry))
            row.append(bm.verts.new((px, py, z)))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=18.0, uv_weight=uv_w)


def _add_broken_window(b: HeroSceneBuilder, name: str, axis: str, pos, w: float, h: float,
                       mat_iron, seed: int):
    """Recessed dark-iron industrial window frame w/ intentionally missing/bent muntin bars."""
    rng = random.Random(seed)
    cx, cy, cz = pos
    if axis == "Y":
        b.add_box(f"{name}_sill", (cx, cy, cz - h * 0.5 - 0.014), (w + 0.04, 0.21, 0.028), mat_iron, bevel=0.0, uv_weight=0.05)
        b.add_box(f"{name}_hd", (cx, cy, cz + h * 0.5 + 0.012), (w + 0.03, 0.20, 0.024), mat_iron, bevel=0.0, uv_weight=0.04)
        b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.012, cy, cz), (0.024, 0.20, h), mat_iron, bevel=0.0, uv_weight=0.04)
        b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.012, cy, cz), (0.024, 0.20, h), mat_iron, bevel=0.0, uv_weight=0.04)
        for vi in range(1, 4):
            if rng.random() < 0.25:
                continue
            mx = cx - w * 0.5 + w * (vi / 4.0)
            tilt = rng.uniform(-0.10, 0.10) if rng.random() < 0.4 else 0.0
            b.add_box(f"{name}_mv{vi}", (mx, cy, cz), (0.016, 0.028, h - 0.01), mat_iron,
                      rot=(0.0, tilt, 0.0), bevel=0.0, uv_weight=0.015)
        for hi in range(1, 3):
            if rng.random() < 0.25:
                continue
            mz = cz - h * 0.5 + h * (hi / 3.0)
            b.add_box(f"{name}_mh{hi}", (cx, cy, mz), (w - 0.01, 0.026, 0.015), mat_iron, bevel=0.0, uv_weight=0.015)
    else:
        b.add_box(f"{name}_sill", (cx, cy, cz - h * 0.5 - 0.014), (0.21, w + 0.04, 0.028), mat_iron, bevel=0.0, uv_weight=0.05)
        b.add_box(f"{name}_hd", (cx, cy, cz + h * 0.5 + 0.012), (0.20, w + 0.03, 0.024), mat_iron, bevel=0.0, uv_weight=0.04)
        b.add_box(f"{name}_jL", (cx, cy - w * 0.5 - 0.012, cz), (0.20, 0.024, h), mat_iron, bevel=0.0, uv_weight=0.04)
        b.add_box(f"{name}_jR", (cx, cy + w * 0.5 + 0.012, cz), (0.20, 0.024, h), mat_iron, bevel=0.0, uv_weight=0.04)
        for vi in range(1, 4):
            if rng.random() < 0.25:
                continue
            my = cy - w * 0.5 + w * (vi / 4.0)
            tilt = rng.uniform(-0.10, 0.10) if rng.random() < 0.4 else 0.0
            b.add_box(f"{name}_mv{vi}", (cx, my, cz), (0.028, 0.016, h - 0.01), mat_iron,
                      rot=(tilt, 0.0, 0.0), bevel=0.0, uv_weight=0.015)
        for hi in range(1, 3):
            if rng.random() < 0.25:
                continue
            mz = cz - h * 0.5 + h * (hi / 3.0)
            b.add_box(f"{name}_mh{hi}", (cx, cy, mz), (0.026, w - 0.01, 0.015), mat_iron, bevel=0.0, uv_weight=0.015)


def _add_rebar(b: HeroSceneBuilder, name: str, p0, p1, p2, mat_rust, r: float = 0.012):
    b.add_cyl_between(f"{name}_a", p0, p1, r, r * 0.92, 5, mat_rust, uv_weight=0.012)
    b.add_cyl_between(f"{name}_b", p1, p2, r * 0.92, r * 0.80, 5, mat_rust, uv_weight=0.010)


def _add_ibeam(b: HeroSceneBuilder, name: str, p0, p1, mat_rust, h: float = 0.12, w: float = 0.08):
    v0 = Vector(p0)
    v1 = Vector(p1)
    mid = 0.5 * (v0 + v1)
    d = v1 - v0
    length = d.length
    dir_u = d.normalized()
    rot_q = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_u)
    e = rot_q.to_euler()
    b.add_box(f"{name}_web", tuple(mid), (length, 0.024, h), mat_rust, rot=(e.x, e.y, e.z), bevel=0.0, uv_weight=0.14)
    up_v = rot_q @ Vector((0.0, 0.0, h * 0.5))
    b.add_box(f"{name}_ft", tuple(mid + up_v), (length, w, 0.020), mat_rust, rot=(e.x, e.y, e.z), bevel=0.0, uv_weight=0.10)
    b.add_box(f"{name}_fb", tuple(mid - up_v), (length, w, 0.020), mat_rust, rot=(e.x, e.y, e.z), bevel=0.0, uv_weight=0.10)


def _add_rubble_mounds_and_slabs(b: HeroSceneBuilder, mat_conc, mat_rubble, mat_rust):
    """2 contiguous faceted mounds + 20 angular shattered concrete slabs + 2 snapped steel girders."""
    _add_rubble_mound_mesh(b, "rub_mound_FR", 0.44, -0.50, 1.02, 0.94, 0.54, 2209, mat_rubble, uv_w=1.25)
    _add_rubble_mound_mesh(b, "rub_mound_B", -0.06, 0.96, 0.66, 0.52, 0.40, 2219, mat_rubble, uv_w=0.68)

    slabs = [
        ("rub_sl_1", (0.58, -0.76, 0.24), (0.56, 0.42, 0.12), (0.34, -0.22, 0.45), mat_conc, 0.24),
        ("rub_sl_2", (0.98, -0.58, 0.18), (0.48, 0.36, 0.11), (-0.24, 0.32, -0.35), mat_conc, 0.22),
        ("rub_sl_3", (0.64, -1.24, 0.12), (0.44, 0.30, 0.10), (0.18, 0.26, 0.60), mat_conc, 0.19),
        ("rub_sl_4", (-0.12, 1.18, 0.20), (0.50, 0.34, 0.11), (-0.36, 0.14, 0.20), mat_conc, 0.22),
        ("rub_sl_5", (0.18, 0.56, 0.24), (0.46, 0.38, 0.10), (0.42, -0.18, -0.50), mat_conc, 0.22),
        ("rub_sl_6", (0.28, -0.88, 0.22), (0.34, 0.24, 0.10), (-0.18, 0.22, 0.85), mat_conc, 0.15),
        ("rub_sl_7", (0.86, -0.14, 0.14), (0.32, 0.24, 0.11), (0.24, 0.18, -0.25), mat_conc, 0.15),
        ("rub_sl_8", (1.36, -0.78, 0.08), (0.30, 0.22, 0.10), (0.12, -0.28, 0.40), mat_conc, 0.14),
        ("rub_sl_9", (1.16, -1.42, 0.07), (0.28, 0.20, 0.09), (-0.16, 0.14, -0.60), mat_rubble, 0.14),
        ("rub_sl_10", (0.38, -1.38, 0.07), (0.28, 0.18, 0.10), (0.10, -0.16, 0.28), mat_conc, 0.14),
        ("rub_sl_11", (-0.42, 1.38, 0.08), (0.32, 0.22, 0.10), (0.20, 0.18, -0.45), mat_conc, 0.14),
        ("rub_sl_12", (0.24, 1.38, 0.08), (0.28, 0.20, 0.09), (-0.14, 0.26, 0.55), mat_rubble, 0.14),
        ("rub_sl_13", (-1.42, 0.52, 0.09), (0.30, 0.22, 0.11), (0.22, -0.14, 0.72), mat_conc, 0.14),
        ("rub_sl_14", (-1.44, 0.88, 0.07), (0.24, 0.18, 0.09), (-0.12, 0.24, -0.35), mat_rubble, 0.12),
        ("rub_sl_15", (1.42, -0.32, 0.08), (0.28, 0.22, 0.10), (0.16, 0.22, 0.15), mat_conc, 0.14),
        ("rub_sl_16", (0.04, -0.46, 0.30), (0.34, 0.26, 0.10), (0.30, -0.28, 0.90), mat_conc, 0.15),
        ("rub_sl_17", (0.48, -0.36, 0.28), (0.28, 0.24, 0.10), (-0.28, 0.16, 0.40), mat_rubble, 0.14),
        ("rub_sl_18", (-0.34, 0.94, 0.22), (0.30, 0.22, 0.10), (0.14, -0.32, -0.70), mat_conc, 0.14),
    ]
    for sname, spos, ssize, srot, smat, suw in slabs:
        b.add_box(sname, spos, ssize, smat, rot=srot, bevel=0.008, uv_weight=suw)

    _add_ibeam(b, "rub_girder_1", (0.18, -0.32, 0.88), (0.92, -1.04, 0.12), mat_rust, h=0.09, w=0.065)
    _add_ibeam(b, "rub_girder_2", (-0.42, 0.32, 0.72), (0.28, 1.24, 0.14), mat_rust, h=0.085, w=0.060)


def build_hero_ruined():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_ruined_v2_")
    mats = create_bunker_materials(tmp_dir)

    mats["rubble_dark"] = _make_mat("Mat_Ruin_Rubble_Dark", (0.30, 0.29, 0.28), roughness=0.95, metallic=0.02)
    mats["rust_beam"] = _make_mat("Mat_Ruin_Rust_Beam", (0.30, 0.18, 0.12), roughness=0.84, metallic=0.32)

    b = HeroSceneBuilder("bld_ruined")
    conc = mats["concrete"]
    iron = mats["iron"]
    snow = mats["snow"]
    rust = mats["rust_beam"]

    # =====================================================================
    # 1. TIGHT CRACKED CONCRETE FOUNDATION PLINTH (no oversized diorama board!)
    # =====================================================================
    b.add_box("plinth_L", (-0.45, 0.0, 0.055), (1.90, 2.80, 0.110), conc, bevel=0.008, uv_weight=1.45)
    b.add_box("plinth_BR", (0.95, 0.45, 0.055), (0.90, 1.90, 0.110), conc, bevel=0.008, uv_weight=0.90)
    b.add_box("plinth_FR_br", (0.93, -0.93, 0.032), (0.86, 0.86, 0.064), mats["rubble_dark"], bevel=0.006, uv_weight=0.60)

    # =====================================================================
    # 2. SHELL-BLASTED 2-STORY BRUTALIST WALLS (jagged profiles, zero overlaps!)
    # =====================================================================
    # --- FRONT WALL (-Y, Y=-1.21) ---
    b.add_box("wf_pL", (-1.12, -1.21, 1.175), (0.36, 0.18, 2.13), conc, bevel=0.008, uv_weight=0.95)
    b.add_box("wf_pM", (-0.20, -1.21, 1.175), (0.36, 0.18, 2.13), conc, bevel=0.008, uv_weight=0.95)
    b.add_box("wf_sill", (-0.66, -1.21, 0.225), (0.56, 0.18, 0.23), conc, bevel=0.0, uv_weight=0.22)
    b.add_box("wf_span", (-0.66, -1.21, 1.150), (0.56, 0.18, 0.38), conc, bevel=0.0, uv_weight=0.30)
    b.add_box("wf_hdr", (-0.66, -1.21, 2.090), (0.56, 0.18, 0.30), conc, bevel=0.006, uv_weight=0.24)
    b.add_box("wf_pil_L", (-1.24, -1.32, 1.17), (0.14, 0.07, 2.12), conc, bevel=0.005, uv_weight=0.20)
    b.add_box("wf_pil_M", (-0.08, -1.32, 1.17), (0.14, 0.07, 2.12), conc, bevel=0.005, uv_weight=0.20)
    _add_broken_window(b, "win_FL_lo", "Y", (-0.66, -1.21, 0.65), 0.56, 0.62, iron, 221)
    _add_broken_window(b, "win_FL_hi", "Y", (-0.66, -1.21, 1.64), 0.56, 0.60, iron, 222)
    # Jagged diagonal blasted front breach descending toward stub pier
    _add_jagged_wall_profile(
        b, "wf_jag_prof", "Y", -1.21, 0.174,
        [(-0.02, 0.08), (1.06, 0.08), (1.06, 0.22), (0.78, 0.26), (0.56, 0.42),
         (0.38, 0.72), (0.28, 1.18), (0.16, 1.62), (0.04, 1.98), (-0.02, 2.14)],
        conc, uv_w=0.65,
    )
    # Jagged standalone front-right corner stub pier
    _add_jagged_wall_profile(
        b, "fr_stub", "Y", -1.18, 0.26,
        [(1.06, 0.06), (1.30, 0.06), (1.31, 0.74), (1.24, 0.94), (1.14, 0.80), (1.07, 0.88)],
        conc, uv_w=0.38,
    )

    # --- LEFT WALL (-X, X=-1.21, Y=-1.12..+1.12) ---
    b.add_box("wl_pF", (-1.21, -0.98, 1.175), (0.18, 0.28, 2.13), conc, bevel=0.008, uv_weight=0.80)
    b.add_box("wl_pM", (-1.21, -0.14, 1.175), (0.18, 0.28, 2.13), conc, bevel=0.008, uv_weight=0.80)
    b.add_box("wl_sillF", (-1.21, -0.56, 0.225), (0.18, 0.56, 0.23), conc, bevel=0.0, uv_weight=0.22)
    b.add_box("wl_spanF", (-1.21, -0.56, 1.150), (0.18, 0.56, 0.38), conc, bevel=0.0, uv_weight=0.30)
    b.add_box("wl_hdrF", (-1.21, -0.56, 2.090), (0.18, 0.56, 0.30), conc, bevel=0.006, uv_weight=0.24)
    b.add_box("wl_pil_M", (-1.32, -0.04, 1.17), (0.07, 0.14, 2.12), conc, bevel=0.005, uv_weight=0.20)
    _add_broken_window(b, "win_LF_lo", "X", (-1.21, -0.56, 0.65), 0.56, 0.62, iron, 223)
    _add_broken_window(b, "win_LF_hi", "X", (-1.21, -0.56, 1.64), 0.56, 0.60, iron, 224)
    # Rear-left bay: upper story survives w/ window, ground floor blasted jagged open
    b.add_box("wl_pB", (-1.21, 0.98, 1.14), (0.18, 0.28, 2.06), conc, bevel=0.008, uv_weight=0.72)
    b.add_box("wl_spanB", (-1.21, 0.42, 1.19), (0.18, 0.84, 0.28), conc, bevel=0.0, uv_weight=0.28)
    _add_jagged_wall_profile(
        b, "wl_hdrB_jag", "X", -1.21, 0.178,
        [(0.00, 1.94), (0.86, 1.94), (0.86, 2.14), (0.64, 2.04), (0.40, 2.18), (0.18, 2.10), (0.00, 2.22)],
        conc, uv_w=0.24,
    )
    _add_jagged_wall_profile(
        b, "wl_sillB_jag", "X", -1.21, 0.172,
        [(0.00, 0.11), (0.86, 0.11), (0.86, 0.22), (0.64, 0.16), (0.42, 0.26), (0.18, 0.20), (0.00, 0.36)],
        mats["rubble_dark"], uv_w=0.18,
    )
    _add_broken_window(b, "win_LB_hi", "X", (-1.21, 0.56, 1.64), 0.56, 0.60, iron, 225)

    # --- RIGHT WALL (+X, X=+1.21, Y=-1.12..+1.12) ---
    _add_jagged_wall_profile(
        b, "wr_jag_prof", "X", 1.21, 0.174,
        [(-1.05, 0.08), (-0.04, 0.08), (-0.04, 1.98), (-0.14, 1.46), (-0.28, 1.02),
         (-0.46, 0.56), (-0.68, 0.30), (-0.90, 0.22), (-1.05, 0.18)],
        conc, uv_w=0.62,
    )
    b.add_box("wr_pM", (1.21, 0.11, 1.165), (0.18, 0.30, 2.11), conc, bevel=0.008, uv_weight=0.80)
    b.add_box("wr_pB", (1.21, 0.97, 1.165), (0.18, 0.30, 2.11), conc, bevel=0.008, uv_weight=0.80)
    b.add_box("wr_sillB", (1.21, 0.54, 0.225), (0.18, 0.56, 0.23), conc, bevel=0.0, uv_weight=0.22)
    b.add_box("wr_spanB", (1.21, 0.54, 1.150), (0.18, 0.56, 0.38), conc, bevel=0.0, uv_weight=0.30)
    b.add_box("wr_hdrB", (1.21, 0.54, 2.080), (0.18, 0.56, 0.28), conc, bevel=0.006, uv_weight=0.24)
    b.add_box("wr_pil_M", (1.32, 0.04, 1.16), (0.07, 0.14, 2.10), conc, bevel=0.005, uv_weight=0.20)
    _add_broken_window(b, "win_RB_lo", "X", (1.21, 0.54, 0.65), 0.56, 0.62, iron, 226)
    _add_broken_window(b, "win_RB_hi", "X", (1.21, 0.54, 1.64), 0.56, 0.60, iron, 227)

    # --- REAR WALL (+Y, Y=+1.21, X=-1.30..+1.30) — ZERO window overlap! ---
    b.add_box("wb_pL", (-1.15, 1.21, 1.135), (0.30, 0.18, 2.05), conc, bevel=0.008, uv_weight=0.82)
    b.add_box("wb_L_lo", (-0.82, 1.21, 0.72), (0.36, 0.18, 1.22), conc, bevel=0.0, uv_weight=0.42)
    b.add_box("wb_L_hi", (-0.82, 1.21, 2.04), (0.36, 0.18, 0.28), conc, bevel=0.005, uv_weight=0.18)
    b.add_box("wb_L_jamb", (-0.59, 1.21, 1.135), (0.10, 0.18, 2.05), conc, bevel=0.005, uv_weight=0.28)
    b.add_box("wb_pil_L", (-1.24, 1.32, 1.13), (0.14, 0.07, 2.04), conc, bevel=0.005, uv_weight=0.20)
    _add_broken_window(b, "win_BL_hi", "Y", (-0.82, 1.21, 1.62), 0.36, 0.56, iron, 228)
    # Jagged diagonal V-shaped central rear blast breach (starts cleanly at X=-0.54!)
    _add_jagged_wall_profile(
        b, "wb_br_prof", "Y", 1.21, 0.174,
        [(-0.54, 0.11), (0.43, 0.11), (0.43, 1.68), (0.32, 1.18), (0.18, 0.74),
         (0.02, 0.44), (-0.18, 0.52), (-0.34, 0.88), (-0.46, 1.40), (-0.54, 1.88)],
        conc, uv_w=0.58,
    )
    # Intact right corner
    b.add_box("wb_pM", (0.52, 1.21, 1.165), (0.18, 0.18, 2.11), conc, bevel=0.006, uv_weight=0.62)
    b.add_box("wb_pR", (1.20, 1.21, 1.165), (0.20, 0.18, 2.11), conc, bevel=0.008, uv_weight=0.65)
    b.add_box("wb_sillR", (0.86, 1.21, 0.225), (0.50, 0.18, 0.23), conc, bevel=0.0, uv_weight=0.18)
    b.add_box("wb_spanR", (0.86, 1.21, 1.150), (0.50, 0.18, 0.38), conc, bevel=0.0, uv_weight=0.28)
    b.add_box("wb_hdrR", (0.86, 1.21, 2.080), (0.50, 0.18, 0.28), conc, bevel=0.006, uv_weight=0.22)
    b.add_box("wb_pil_R", (1.24, 1.32, 1.16), (0.14, 0.07, 2.10), conc, bevel=0.005, uv_weight=0.20)
    _add_broken_window(b, "win_BR_lo", "Y", (0.86, 1.21, 0.65), 0.50, 0.62, iron, 229)
    _add_broken_window(b, "win_BR_hi", "Y", (0.86, 1.21, 1.64), 0.50, 0.60, iron, 230)

    # =====================================================================
    # 3. EXPOSED RUSTED ROOF I-BEAM GRID & JAGGED SURVIVING ROOF SLABS
    # =====================================================================
    _add_ibeam(b, "rf_bm_X", (-1.18, 0.0, 2.06), (1.18, 0.0, 2.04), rust, h=0.12, w=0.085)
    _add_ibeam(b, "rf_bm_Y", (0.0, -1.14, 2.06), (0.0, 1.14, 2.02), rust, h=0.12, w=0.085)
    _add_ibeam(b, "rf_pur_1", (-1.16, -0.58, 2.08), (0.02, -0.58, 2.06), rust, h=0.08, w=0.055)
    _add_ibeam(b, "rf_pur_2", (-1.16, 0.58, 2.08), (1.16, 0.58, 2.06), rust, h=0.08, w=0.055)
    _add_ibeam(b, "rf_pur_bk1", (0.0, -0.58, 2.06), (0.64, -0.58, 1.56), rust, h=0.075, w=0.055)
    _add_ibeam(b, "rf_pur_bk2", (0.58, 0.0, 2.05), (0.58, -0.70, 1.48), rust, h=0.075, w=0.055)

    # 3 jagged polygonal surviving roof slabs tucked strictly inside outer walls (|X|,|Y| <= 1.20!)
    _add_poly_slab(b, "rf_slab_FL", [(-1.18, -1.18), (-0.42, -1.18), (-0.54, -0.82), (-0.78, -0.68), (-1.18, -0.44)], 2.11, 2.21, conc, uv_w=0.62)
    _add_poly_slab(b, "rf_slab_BL", [(-1.18, 1.18), (-1.18, 0.44), (-0.82, 0.58), (-0.56, 0.86), (-0.50, 1.18)], 2.09, 2.19, conc, uv_w=0.62)
    _add_poly_slab(b, "rf_slab_BR", [(1.18, 1.18), (0.48, 1.18), (0.62, 0.84), (0.86, 0.58), (1.18, 0.44)], 2.11, 2.21, conc, uv_w=0.62)

    # =====================================================================
    # 4. JAGGED 2ND-FLOOR SHELVES & DIAGONAL FALLEN SLAB
    # =====================================================================
    _add_poly_slab(b, "fl2_BL", [(-1.14, 1.14), (-1.14, 0.06), (-0.56, 0.22), (-0.28, 0.58), (-0.36, 1.14)], 1.08, 1.19, conc, uv_w=0.68)
    _add_poly_slab(b, "fl2_BR", [(1.14, 1.14), (0.34, 1.14), (0.44, 0.58), (0.84, 0.34), (1.14, 0.26)], 1.08, 1.19, conc, uv_w=0.62)
    _add_poly_slab(b, "fl2_FL", [(-1.14, -1.14), (-0.32, -1.14), (-0.42, -0.58), (-0.80, -0.26), (-1.14, -0.18)], 1.08, 1.19, conc, uv_w=0.62)
    b.add_box("fl2_fallen", (-0.06, -0.08, 0.62), (0.96, 0.88, 0.13), conc, rot=(0.48, -0.26, 0.22), bevel=0.008, uv_weight=0.78)

    # =====================================================================
    # 5. PROTRUDING TWISTED STEEL REBAR RODS (~22 rods)
    # =====================================================================
    rebar_specs = [
        ((1.12, -1.14, 0.86), (1.10, -1.16, 1.18), (1.00, -1.24, 1.32)),
        ((1.22, -1.12, 0.86), (1.26, -1.10, 1.22), (1.18, -1.00, 1.34)),
        ((1.16, -1.24, 0.86), (1.14, -1.28, 1.14), (1.04, -1.34, 1.24)),
        ((1.26, -1.22, 0.84), (1.32, -1.24, 1.08), (1.26, -1.16, 1.22)),
        ((0.08, -1.20, 1.62), (0.28, -1.20, 1.68), (0.44, -1.14, 1.56)),
        ((0.22, -1.18, 1.36), (0.42, -1.22, 1.32), (0.58, -1.12, 1.18)),
        ((0.40, -1.20, 0.64), (0.56, -1.18, 0.72), (0.72, -1.12, 0.62)),
        ((1.20, -0.20, 0.96), (1.22, -0.38, 1.02), (1.12, -0.52, 0.90)),
        ((1.18, -0.08, 1.68), (1.16, -0.32, 1.72), (1.04, -0.46, 1.56)),
        ((1.22, -0.06, 1.96), (1.20, -0.34, 2.00), (1.08, -0.52, 1.86)),
        ((-0.48, 1.20, 1.48), (-0.28, 1.20, 1.54), (-0.14, 1.10, 1.40)),
        ((-0.46, 1.18, 1.84), (-0.22, 1.20, 1.80), (-0.10, 1.06, 1.66)),
        ((0.36, 1.20, 1.34), (0.18, 1.22, 1.42), (0.04, 1.10, 1.26)),
        ((0.42, 1.18, 1.68), (0.22, 1.16, 1.66), (0.10, 1.04, 1.52)),
        ((-0.56, -0.78, 2.16), (-0.34, -0.62, 2.14), (-0.22, -0.46, 2.00)),
        ((-0.62, 0.80, 2.14), (-0.38, 0.64, 2.10), (-0.24, 0.48, 1.96)),
        ((0.64, 0.80, 2.16), (0.40, 0.64, 2.12), (0.26, 0.46, 1.98)),
        ((-0.24, 0.08, 1.14), (-0.04, -0.08, 1.12), (0.12, -0.18, 0.96)),
        ((0.20, 0.28, 1.14), (0.34, 0.10, 1.10), (0.44, -0.08, 0.92)),
        ((-0.34, -0.22, 1.14), (-0.16, -0.34, 1.10), (0.02, -0.40, 0.94)),
        ((-1.20, 0.14, 2.16), (-1.18, 0.34, 2.20), (-1.08, 0.48, 2.06)),
        ((-1.22, 0.86, 2.12), (-1.20, 0.68, 2.16), (-1.10, 0.54, 2.02)),
    ]
    for ri, (p0, p1, p2) in enumerate(rebar_specs):
        _add_rebar(b, f"reb_{ri}", p0, p1, p2, rust, r=0.012 if ri % 2 == 0 else 0.010)

    # =====================================================================
    # 6. 2 CONTIGUOUS RUBBLE MOUNDS + 18 ANGULAR SLABS + 2 SNAPPED GIRDERS
    # =====================================================================
    _add_rubble_mounds_and_slabs(b, conc, mats["rubble_dark"], rust)

    # =====================================================================
    # 7. SCULPTED ORGANIC ARCTIC SNOW DRIFTS (foundation, rubble & roofs)
    # =====================================================================
    _add_step_snow_drift(b, "snow_pl_FL", (-1.38, -1.402, 0.002), (0.44, -1.402, 0.002), (0, -1, 0), 0.16, 0.056, 0.4, snow, 8, 5)
    _add_step_snow_drift(b, "snow_pl_L", (-1.402, -1.36, 0.002), (-1.402, 1.36, 0.002), (-1, 0, 0), 0.18, 0.062, 1.5, snow, 9, 5)
    _add_step_snow_drift(b, "snow_pl_B", (-1.36, 1.402, 0.002), (1.36, 1.402, 0.002), (0, 1, 0), 0.18, 0.060, 2.2, snow, 9, 5)
    _add_step_snow_drift(b, "snow_pl_R", (1.402, -0.44, 0.002), (1.402, 1.36, 0.002), (1, 0, 0), 0.17, 0.058, 0.9, snow, 8, 5)
    _add_step_snow_drift(b, "snow_rf_FL", (-1.16, -1.16, 2.212), (-0.54, -1.16, 2.212), (0, 1, 0), 0.28, 0.042, 0.6, snow, 6, 5)
    _add_step_snow_drift(b, "snow_rf_BL", (-1.16, 1.16, 2.192), (-0.56, 1.16, 2.192), (0, -1, 0), 0.28, 0.042, 1.8, snow, 6, 5)
    _add_step_snow_drift(b, "snow_rf_BR", (0.56, 1.16, 2.212), (1.16, 1.16, 2.212), (0, -1, 0), 0.28, 0.042, 2.5, snow, 6, 5)
    _add_step_snow_drift(b, "snow_in_1", (-0.98, 0.42, 0.112), (-0.28, 0.92, 0.112), (1, -1, 0), 0.24, 0.058, 1.1, snow, 6, 5)

    out_glb = b.finalize_and_bake(
        stem="bld_ruined",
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
    build_hero_ruined()
