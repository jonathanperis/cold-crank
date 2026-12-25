#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #36: Armored Train (`veh_armored_train`).

Matches docs/concepts/assets/veh_armored_train_turnaround.jpg 1:1.
Self-contained armored diesel locomotive + knuckle-coupled sloped gun-car with
rearward-pointing tank cannon (NO railway tracks/ballast in mesh — bld_rail_track
renders underneath in-world).

Gauge & grounding invariants:
  - 16 flanged wheel treads spaced at exact rail gauge Y = ±0.420 (matches bld_rail_track).
  - Outer wheel flange r = 0.180 centered at Z = 0.180 -> strictly grounded at Z = 0.000.
  - +X = Locomotive V-plow nose FORWARD, -X = Gun-car & cannon REAR.
  - -Y = RIGHT flank, +Y = LEFT flank, +Z = UP.
Target bounds: ~6.42 × 1.56 × 1.94 m (matches legacy 6.422 × 1.563 × 1.952 m).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_armored_train.py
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


def _make_mat(name: str, base_color, roughness: float = 0.68, metallic: float = 0.38,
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


def _add_angled_cyl(b: HeroSceneBuilder, name: str, p0, p1, r0: float, r1: float, segs: int, mat,
                    uv_weight: float = 0.10):
    a, c = Vector(p0), Vector(p1)
    d = c - a
    mid = (a + c) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=d.length
    )
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=42.0, uv_weight=uv_weight)


def _add_prism_y(b: HeroSceneBuilder, name: str, pts_xz, y0: float, y1: float, mat,
                 smooth_deg: float = 26.0, uv_weight: float = 1.0):
    bm = bmesh.new()
    v0 = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    v1 = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=smooth_deg, uv_weight=uv_weight)


def _add_frustum_box(b: HeroSceneBuilder, name: str, x0_b, x1_b, y0_b, y1_b, z_b,
                     x0_t, x1_t, y0_t, y1_t, z_t, mat, uv_weight: float = 1.8):
    bm = bmesh.new()
    vb = [
        bm.verts.new((x0_b, y0_b, z_b)),
        bm.verts.new((x1_b, y0_b, z_b)),
        bm.verts.new((x1_b, y1_b, z_b)),
        bm.verts.new((x0_b, y1_b, z_b)),
    ]
    vt = [
        bm.verts.new((x0_t, y0_t, z_t)),
        bm.verts.new((x1_t, y0_t, z_t)),
        bm.verts.new((x1_t, y1_t, z_t)),
        bm.verts.new((x0_t, y1_t, z_t)),
    ]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=24.0, uv_weight=uv_weight)


def _add_beveled_hex_turret(b: HeroSceneBuilder, name: str, cx: float, z0: float, z1: float,
                            hx_b: float, hy_b: float, hx_t: float, hy_t: float, ch: float, mat):
    """Single welded 8-sided chamfered sloped armored turret housing."""
    def _oct(hx, hy, c, z):
        return [
            (cx - hx + c, -hy, z), (cx + hx - c, -hy, z),
            (cx + hx, -hy + c, z), (cx + hx, hy - c, z),
            (cx + hx - c, hy, z), (cx - hx + c, hy, z),
            (cx - hx, hy - c, z), (cx - hx, -hy + c, z),
        ]
    pb = _oct(hx_b, hy_b, ch, z0)
    pt = _oct(hx_t, hy_t, ch * 0.82, z1)
    bm = bmesh.new()
    vb = [bm.verts.new(p) for p in pb]
    vt = [bm.verts.new(p) for p in pt]
    n = len(vb)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=1.05)


def _add_v_plow(b: HeroSceneBuilder, steel, dark_steel, iron):
    """Curved concave swept heavy steel snow V-plow at locomotive bow (X = +2.68 .. +3.20)."""
    # Parametric swept V-blade built from 5 vertical height rings x 9 lateral stations
    z_levels = [0.060, 0.210, 0.400, 0.610, 0.790]
    x_curve = [3.200, 3.090, 3.015, 3.035, 3.120]   # concave scoop curling forward at top lip
    sweep_back = [0.320, 0.300, 0.285, 0.275, 0.265]
    y_half = [0.745, 0.745, 0.745, 0.740, 0.735]
    n_y = 8  # even so center ridge y=0 is crisp

    bm = bmesh.new()
    front_grid, back_grid = [], []
    thick = 0.046
    for zi, z in enumerate(z_levels):
        fr, bk = [], []
        for yi in range(n_y + 1):
            t = (yi / float(n_y)) * 2.0 - 1.0  # -1..+1
            at = abs(t)
            y = t * y_half[zi]
            x = x_curve[zi] - sweep_back[zi] * at
            fr.append(bm.verts.new((x, y, z)))
            bk.append(bm.verts.new((x - thick, y * 0.96, z)))
        front_grid.append(fr)
        back_grid.append(bk)

    nz = len(z_levels)
    for zi in range(nz - 1):
        for yi in range(n_y):
            bm.faces.new((front_grid[zi][yi], front_grid[zi][yi + 1], front_grid[zi + 1][yi + 1], front_grid[zi + 1][yi]))
            bm.faces.new((back_grid[zi][yi + 1], back_grid[zi][yi], back_grid[zi + 1][yi], back_grid[zi + 1][yi + 1]))
    for yi in range(n_y):
        bm.faces.new((front_grid[-1][yi], front_grid[-1][yi + 1], back_grid[-1][yi + 1], back_grid[-1][yi]))
        bm.faces.new((back_grid[0][yi], back_grid[0][yi + 1], front_grid[0][yi + 1], front_grid[0][yi]))
    for zi in range(nz - 1):
        bm.faces.new((back_grid[zi][0], front_grid[zi][0], front_grid[zi + 1][0], back_grid[zi + 1][0]))
        bm.faces.new((front_grid[zi][-1], back_grid[zi][-1], back_grid[zi + 1][-1], front_grid[zi + 1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("loco_vplow", bm, steel, smooth_angle_deg=28.0, uv_weight=1.35)

    # Solid rear backing frame & vertical V-rib gussets tucked STRICTLY behind plow back face!
    b.add_box("plow_beam", (2.60, 0.0, 0.43), (0.16, 1.38, 0.28), dark_steel, bevel=0.008, uv_weight=0.35)
    for sy, x_c, x_len in ((-0.40, 2.71, 0.14), (0.0, 2.83, 0.24), (0.40, 2.71, 0.14)):
        b.add_box(f"plow_rib_{sy:.2f}", (x_c, sy, 0.36), (x_len, 0.055, 0.32), iron,
                  bevel=0.004, uv_weight=0.12)
    # Center blade wear strip
    _add_angled_cyl(b, "plow_spine", (3.165, 0.0, 0.065), (3.095, 0.0, 0.785), 0.022, 0.022, 8, iron, uv_weight=0.08)


def _add_bogie(b: HeroSceneBuilder, tag: str, cx: float, dark_steel, iron, dark_rec):
    """Twin-axle rail bogie with treads at gauge Y=±0.420 and flanges grounded strictly at Z=0.000."""
    # Wheel dimensions: outer flange r=0.180 at Z=0.180 -> strictly touches Z=0.000!
    for ai, ax_off in enumerate((-0.34, 0.34)):
        ax = cx + ax_off
        # Solid steel axle
        b.add_cylinder(f"bg_ax_{tag}_{ai}", (ax, 0.0, 0.180), 0.044, 0.044, 1.18, 10, iron,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.10)
        for side in (-1.0, 1.0):
            st = "L" if side > 0 else "R"
            # Tread centered at exact gauge Y=±0.420 (r=0.166)
            b.add_cylinder(f"bg_wt_{tag}_{ai}_{st}", (ax, side * 0.420, 0.180), 0.166, 0.166, 0.072, 16, iron,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.14)
            # Inner rail flange (r=0.180, strictly touching Z=0.000!)
            b.add_cylinder(f"bg_wf_{tag}_{ai}_{st}", (ax, side * 0.376, 0.180), 0.180, 0.180, 0.022, 16, iron,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.09)
            # Recessed dished face & outer hub axle cap
            b.add_cylinder(f"bg_wh_{tag}_{ai}_{st}", (ax, side * 0.438, 0.180), 0.118, 0.118, 0.042, 14, dark_steel,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)

    # Heavy cast sideframes, central bolster beam, journal boxes & twin coil-spring packs
    b.add_box(f"bg_bol_{tag}", (cx, 0.0, 0.335), (0.30, 1.10, 0.16), dark_steel, bevel=0.008, uv_weight=0.22)
    b.add_box(f"bg_brk_{tag}", (cx, 0.0, 0.175), (0.48, 0.90, 0.065), dark_rec, bevel=0.0, uv_weight=0.12)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        sy = side * 0.560
        b.add_box(f"bg_sf_{tag}_{st}", (cx, sy, 0.275), (1.06, 0.075, 0.165), dark_steel, bevel=0.008, uv_weight=0.24)
        b.add_box(f"bg_sl_{tag}_{st}", (cx, sy, 0.155), (0.62, 0.065, 0.060), iron, bevel=0.004, uv_weight=0.08)
        for ax_off in (-0.34, 0.34):
            b.add_box(f"bg_jb_{tag}_{st}_{ax_off:.2f}", (cx + ax_off, sy + side * 0.025, 0.185),
                      (0.145, 0.095, 0.135), iron, bevel=0.006, uv_weight=0.07)
        for sp_off in (-0.09, 0.09):
            b.add_cylinder(f"bg_sp_{tag}_{st}_{sp_off:.2f}", (cx + sp_off, sy + side * 0.012, 0.215),
                           0.044, 0.044, 0.125, 8, iron, uv_weight=0.04)


def _add_handrail(b: HeroSceneBuilder, tag: str, x0: float, x1: float, y: float, z_bot: float, z_top: float,
                  stanchions_x, iron):
    _add_angled_cyl(b, f"hr_top_{tag}", (x0, y, z_top), (x1, y, z_top), 0.013, 0.013, 8, iron, uv_weight=0.06)
    for si, sx in enumerate(stanchions_x):
        _add_angled_cyl(b, f"hr_st_{tag}_{si}", (sx, y, z_bot), (sx, y, z_top), 0.011, 0.011, 6, iron, uv_weight=0.03)


def _add_coupler_pair(b: HeroSceneBuilder, tag: str, x_pos: float, face_sign: float, iron, dark_steel):
    """Heavy railway knuckle drawbar + twin circular side buffers."""
    b.add_box(f"cpl_sh_{tag}", (x_pos, 0.0, 0.445), (0.20, 0.13, 0.11), iron, bevel=0.005, uv_weight=0.07)
    b.add_box(f"cpl_hd_{tag}", (x_pos + face_sign * 0.11, 0.0, 0.445), (0.095, 0.165, 0.135), dark_steel,
              bevel=0.006, uv_weight=0.07)
    for sy in (-0.36, 0.36):
        b.add_cylinder(f"buf_s_{tag}_{sy:.2f}", (x_pos + face_sign * 0.04, sy, 0.475), 0.045, 0.045, 0.12, 10, iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)
        b.add_cylinder(f"buf_d_{tag}_{sy:.2f}", (x_pos + face_sign * 0.105, sy, 0.475), 0.082, 0.082, 0.028, 12,
                       dark_steel, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.05)


def build_hero_veh_armored_train(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_armored_train_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    steel = _make_mat("Mat_Train_Steel", (0.145, 0.156, 0.172), roughness=0.68, metallic=0.36)
    dark_steel = _make_mat("Mat_Train_DarkSteel", (0.078, 0.084, 0.094), roughness=0.66, metallic=0.42)
    iron = _make_mat("Mat_Train_Iron", (0.056, 0.060, 0.066), roughness=0.62, metallic=0.48)
    dark_rec = _make_mat("Mat_Train_DarkRecess", (0.022, 0.024, 0.028), roughness=0.94, metallic=0.05)
    warm_light = _make_mat(
        "Mat_Train_WarmLight", (1.0, 0.82, 0.42), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.82, 0.42), emit_strength=1.55,
    )

    b = HeroSceneBuilder("StudioHero_veh_armored_train")

    # =========================================================================
    # 1. LOCOMOTIVE (X = -0.32 .. +3.20)
    # =========================================================================
    _add_v_plow(b, steel, dark_steel, iron)

    # Full-length heavy underframe sill deck & front/rear corner boarding steps
    b.add_box("loco_sill", (1.18, 0.0, 0.485), (3.00, 1.48, 0.125), dark_steel, bevel=0.008, uv_weight=1.40)
    b.add_box("loco_skt", (1.18, 0.0, 0.555), (2.96, 1.51, 0.036), iron, bevel=0.003, uv_weight=0.52)
    for sx in (2.39, -0.20):
        for side in (-1.0, 1.0):
            st = "L" if side > 0 else "R"
            for sz_i, sz in enumerate((0.20, 0.34)):
                b.add_box(f"loco_stp_{sx:.2f}_{st}_{sz_i}", (sx, side * 0.72, sz), (0.20, 0.08, 0.026), iron,
                          bevel=0.0, uv_weight=0.04)
            for bx in (sx - 0.10, sx + 0.10):
                b.add_box(f"loco_stpb_{sx:.2f}_{st}_{bx:.2f}", (bx, side * 0.72, 0.30), (0.024, 0.05, 0.28), iron,
                          bevel=0.0, uv_weight=0.04)

    # 2 Locomotive twin-axle bogies + underframe diesel fuel cylinder & twin air reservoirs
    _add_bogie(b, "LF", 1.84, dark_steel, iron, dark_rec)
    _add_bogie(b, "LR", 0.24, dark_steel, iron, dark_rec)
    b.add_cylinder("loco_fuel", (1.04, 0.0, 0.275), 0.175, 0.175, 0.78, 14, dark_steel,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45)
    for sy in (-0.42, 0.42):
        b.add_cylinder(f"loco_air_{sy:.2f}", (1.04, sy, 0.355), 0.088, 0.088, 0.68, 12, iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.18)

    # Tubular side walkway safety handrails flanking front nose & engine hood
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_handrail(b, f"loco_r_{st}", -0.26, 1.50, side * 0.715, 0.56, 0.99,
                      [-0.22, 0.18, 0.58, 0.98, 1.38], iron)
        _add_handrail(b, f"loco_f_{st}", 2.20, 2.66, side * 0.715, 0.56, 1.00,
                      [2.24, 2.45, 2.64], iron)

    # Short sloped front nose (X = +2.16 .. +2.70) + twin lower warm halogen headlights
    _add_prism_y(b, "loco_nose", [
        (2.14, 0.54), (2.70, 0.54), (2.70, 1.11), (2.14, 1.24),
    ], -0.64, 0.64, steel, smooth_deg=26.0, uv_weight=1.15)
    b.add_box("nose_hatch", (2.705, 0.0, 0.85), (0.025, 0.46, 0.42), dark_steel, bevel=0.004, uv_weight=0.16)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_cylinder(f"hl_lo_c_{st}", (2.685, side * 0.44, 0.875), 0.068, 0.062, 0.095, 14, iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.10)
        b.add_cylinder(f"hl_lo_l_{st}", (2.730, side * 0.44, 0.875), 0.048, 0.048, 0.018, 14, warm_light,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.08)

    # Elevated armored locomotive cab (X = +1.48 .. +2.18, sloped dual-slit windshield)
    _add_prism_y(b, "loco_cab", [
        (1.48, 0.54), (2.16, 0.54), (2.16, 1.24), (2.02, 1.66), (1.92, 1.72), (1.48, 1.72),
    ], -0.68, 0.68, steel, smooth_deg=24.0, uv_weight=1.55)
    # Dual dark recessed armored windshield slits + center mullion + slim sloped visor brow
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"cab_ws_{st}", (2.084, side * 0.255, 1.445), (0.024, 0.36, 0.20), dark_rec,
                  rot=(0.0, -0.32, 0.0), bevel=0.0, uv_weight=0.14)
        b.add_box(f"cab_wb_{st}", (2.070, side * 0.255, 1.560), (0.055, 0.39, 0.024), dark_steel,
                  rot=(0.0, -0.22, 0.0), bevel=0.002, uv_weight=0.06)
        # Side armored crew door + small viewport slit
        b.add_box(f"cab_dr_{st}", (1.76, side * 0.684, 1.08), (0.36, 0.028, 0.88), dark_steel,
                  bevel=0.003, uv_weight=0.22)
        b.add_box(f"cab_dw_{st}", (1.76, side * 0.696, 1.42), (0.18, 0.016, 0.16), dark_rec, bevel=0.0, uv_weight=0.05)
        b.add_box(f"cab_sw_{st}", (2.00, side * 0.686, 1.42), (0.14, 0.016, 0.16), dark_rec, bevel=0.0, uv_weight=0.05)

    # Centered upper roof-brow circular spotlight headlight (3rd locomotive headlight!)
    b.add_box("hl_hi_hs", (2.00, 0.0, 1.665), (0.17, 0.21, 0.155), dark_steel, bevel=0.008, uv_weight=0.10)
    b.add_cylinder("hl_hi_c", (2.085, 0.0, 1.665), 0.068, 0.062, 0.075, 14, iron,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.08)
    b.add_cylinder("hl_hi_l", (2.120, 0.0, 1.665), 0.050, 0.050, 0.018, 14, warm_light,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.08)

    # Heavy flanged circular diesel exhaust smokestack (Z=1.70..1.94, hollow dark bore)
    b.add_cylinder("loco_stk_b", (1.76, 0.0, 1.755), 0.125, 0.115, 0.09, 16, dark_steel, uv_weight=0.12)
    b.add_cylinder("loco_stk", (1.76, 0.0, 1.845), 0.100, 0.100, 0.15, 16, iron, uv_weight=0.18)
    b.add_cylinder("loco_stk_r", (1.76, 0.0, 1.925), 0.126, 0.122, 0.032, 16, dark_steel, uv_weight=0.10)
    b.add_cylinder("loco_stk_br", (1.76, 0.0, 1.936), 0.082, 0.082, 0.016, 14, dark_rec, uv_weight=0.06)

    # Long riveted engine hood (X=+0.42..+1.50) & taller rear radiator casing (X=-0.26..+0.44)
    b.add_box("loco_hood", (0.96, 0.0, 1.090), (1.08, 1.24, 1.10), steel, bevel=0.016, uv_weight=1.95)
    b.add_box("loco_rad", (0.09, 0.0, 1.115), (0.70, 1.32, 1.15), steel, bevel=0.018, uv_weight=1.45)
    b.add_cylinder("hood_hatch", (0.86, 0.0, 1.655), 0.165, 0.165, 0.036, 14, dark_steel, uv_weight=0.16)
    for px in (1.30, 1.04, 0.78, 0.52):
        for side in (-1.0, 1.0):
            st = "L" if side > 0 else "R"
            b.add_box(f"hd_rb_{px:.2f}_{st}", (px, side * 0.625, 1.08), (0.026, 0.016, 0.96), dark_steel,
                      bevel=0.0, uv_weight=0.04)
    # Recessed intake louvers + rear radiator flank grilles
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"hd_lv_{st}", (1.34, side * 0.622, 1.37), (0.24, 0.020, 0.22), dark_rec, bevel=0.0, uv_weight=0.08)
        b.add_box(f"rd_gr_{st}", (0.09, side * 0.662, 1.36), (0.56, 0.024, 0.30), dark_rec, bevel=0.0, uv_weight=0.22)
        for sz in (1.26, 1.32, 1.38, 1.44):
            b.add_box(f"rd_sl_{st}_{sz:.2f}", (0.09, side * 0.672, sz), (0.54, 0.014, 0.018), iron,
                      bevel=0.0, uv_weight=0.04)
    # Twin circular recessed roof radiator fan shrouds (clear separation — zero overlap!)
    for fx in (-0.09, 0.27):
        b.add_cylinder(f"rad_fn_o_{fx:.2f}", (fx, 0.0, 1.702), 0.145, 0.145, 0.036, 16, dark_steel, uv_weight=0.14)
        b.add_cylinder(f"rad_fn_i_{fx:.2f}", (fx, 0.0, 1.716), 0.110, 0.110, 0.018, 14, dark_rec, uv_weight=0.10)

    # =========================================================================
    # 2. MID-TRAIN COUPLER & HOSES (X = -0.60 .. -0.28)
    # =========================================================================
    # Single welded drawbar + center knuckle collar (eliminates coplanar Z-fighting!)
    b.add_box("cpl_mid_bar", (-0.46, 0.0, 0.445), (0.34, 0.125, 0.105), iron, bevel=0.005, uv_weight=0.12)
    b.add_box("cpl_mid_knk", (-0.46, 0.0, 0.452), (0.10, 0.165, 0.135), dark_steel, bevel=0.006, uv_weight=0.08)
    for cx_b in (-0.36, -0.56):
        for sy in (-0.36, 0.36):
            b.add_cylinder(f"buf_s_M_{cx_b:.2f}_{sy:.2f}", (cx_b, sy, 0.475), 0.044, 0.044, 0.09, 10, iron,
                           rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)
            b.add_cylinder(f"buf_d_M_{cx_b:.2f}_{sy:.2f}", (cx_b + (-0.045 if cx_b > -0.46 else 0.045), sy, 0.475),
                           0.078, 0.078, 0.024, 12, dark_steel, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)
    for hy in (-0.18, 0.18):
        _add_angled_cyl(b, f"hose_a_{hy:.2f}", (-0.32, hy, 0.40), (-0.46, hy, 0.27), 0.018, 0.018, 8, iron, uv_weight=0.04)
        _add_angled_cyl(b, f"hose_b_{hy:.2f}", (-0.46, hy, 0.27), (-0.60, hy, 0.40), 0.018, 0.018, 8, iron, uv_weight=0.04)

    # =========================================================================
    # 3. SLOPED-HULL ARMORED RAIL GUN-CAR (X = -3.16 .. -0.58)
    # =========================================================================
    b.add_box("gc_sill", (-1.87, 0.0, 0.475), (2.56, 1.48, 0.125), dark_steel, bevel=0.008, uv_weight=1.20)
    _add_bogie(b, "GF", -1.16, dark_steel, iron, dark_rec)
    _add_bogie(b, "GR", -2.56, dark_steel, iron, dark_rec)
    _add_coupler_pair(b, "REAR", -3.12, -1.0, iron, dark_steel)

    # Single welded sloped trapezoidal casemate body (zero corner seams!)
    _add_frustum_box(
        b, "gc_hull",
        x0_b=-3.10, x1_b=-0.62, y0_b=-0.74, y1_b=0.74, z_b=0.52,
        x0_t=-2.88, x1_t=-0.82, y0_t=-0.52, y1_t=0.52, z_t=1.32,
        mat=steel, uv_weight=2.45,
    )
    # Side vertical armored rib strips & recessed crew doors on gun-car flanks
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"gc_dr_{st}", (-1.86, side * 0.625, 0.94), (0.38, 0.032, 0.56), dark_steel,
                  rot=(side * 0.268, 0.0, 0.0), bevel=0.003, uv_weight=0.18)
        b.add_box(f"gc_ds_{st}", (-1.86, side * 0.640, 1.05), (0.14, 0.014, 0.08), dark_rec,
                  rot=(side * 0.268, 0.0, 0.0), bevel=0.0, uv_weight=0.04)
        for rx in (-1.18, -2.54):
            b.add_box(f"gc_rb_{st}_{rx:.2f}", (rx, side * 0.630, 0.92), (0.032, 0.024, 0.72), dark_steel,
                      rot=(side * 0.268, 0.0, 0.0), bevel=0.0, uv_weight=0.06)

    # Rear armored crew hatch door on sloped aft glacis of gun-car
    b.add_box("gc_rdr", (-2.995, 0.0, 0.92), (0.032, 0.42, 0.56), dark_steel,
              rot=(0.0, 0.268, 0.0), bevel=0.003, uv_weight=0.18)
    b.add_box("gc_rds", (-3.012, 0.0, 1.03), (0.014, 0.18, 0.05), dark_rec,
              rot=(0.0, 0.268, 0.0), bevel=0.0, uv_weight=0.04)

    # Centered sloped hexagonal gun turret + cupola + rearward-pointing tank cannon
    b.add_cylinder("gc_ring", (-1.86, 0.0, 1.335), 0.50, 0.50, 0.05, 22, dark_steel, uv_weight=0.35)
    _add_beveled_hex_turret(b, "gc_tur", -1.86, 1.35, 1.74, 0.49, 0.46, 0.36, 0.34, 0.13, steel)
    b.add_cylinder("gc_cup", (-1.86, 0.0, 1.775), 0.145, 0.135, 0.075, 14, dark_steel, uv_weight=0.14)
    # Rear-facing armored mantlet & stepped horizontal 100mm tank cannon pointing to X = -3.22
    b.add_box("gc_mnt", (-2.33, 0.0, 1.545), (0.14, 0.34, 0.21), dark_steel, bevel=0.010, uv_weight=0.16)
    b.add_cylinder("gc_br1", (-2.56, 0.0, 1.545), 0.068, 0.060, 0.38, 14, steel,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.20)
    b.add_cylinder("gc_cl1", (-2.76, 0.0, 1.545), 0.072, 0.072, 0.06, 14, iron,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.05)
    b.add_cylinder("gc_br2", (-3.00, 0.0, 1.545), 0.048, 0.044, 0.44, 14, steel,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.22)
    b.add_cylinder("gc_br_tip", (-3.22, 0.0, 1.545), 0.032, 0.032, 0.016, 12, dark_rec,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)

    out_glb = b.finalize_and_bake(
        stem="veh_armored_train",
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
    build_hero_veh_armored_train()
