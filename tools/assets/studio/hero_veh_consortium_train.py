#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #37: Consortium Train (`veh_consortium_train`).

Matches docs/concepts/assets/veh_consortium_train_turnaround.jpg 1:1.
Rail Consortium incendiary rear-cab diesel locomotive (twin exhaust stacks,
slotted V-cowcatcher, flank pressurized orange chemical tanks, nose/sill hazard
chevrons) coupled to a stepped-wedge armored gun-car (NO railway tracks in mesh).

Gauge & grounding invariants:
  - 16 flanged wheel treads spaced at exact rail gauge Y = ±0.420 (matches bld_rail_track).
  - Outer wheel flange r = 0.180 centered at Z = 0.180 -> strictly grounded at Z = 0.000.
  - +X = Locomotive V-cowcatcher nose FORWARD, -X = Gun-car & cannon REAR.
  - -Y = RIGHT flank, +Y = LEFT flank, +Z = UP.
Target bounds: ~6.38 × 1.68 × 2.36 m (matches legacy 6.406 × 1.694 × 2.430 m).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_consortium_train.py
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


def _make_mat(name: str, base_color, roughness: float = 0.70, metallic: float = 0.36,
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
                 smooth_deg: float = 24.0, uv_weight: float = 1.0):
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


def _add_beveled_hex_turret(b: HeroSceneBuilder, name: str, cx: float, z0: float, z1: float,
                            hx_b: float, hy_b: float, hx_t: float, hy_t: float, ch: float, mat):
    def _oct(hx, hy, c, z):
        return [
            (cx - hx + c, -hy, z), (cx + hx - c, -hy, z),
            (cx + hx, -hy + c, z), (cx + hx, hy - c, z),
            (cx + hx - c, hy, z), (cx - hx + c, hy, z),
            (cx - hx, hy - c, z), (cx - hx, -hy + c, z),
        ]
    pb = _oct(hx_b, hy_b, ch, z0)
    pt = _oct(hx_t, hy_t, ch * 0.80, z1)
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
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=0.95)


def _add_slotted_cowcatcher(b: HeroSceneBuilder, charcoal, dark_iron, dark_rec):
    """Swept curved slotted V-cowcatcher sitting strictly in front of loco_sill (X = +2.70 .. +3.20)."""
    z_levels = [0.060, 0.210, 0.400, 0.560]
    x_curve = [3.200, 3.095, 3.025, 3.030]
    sweep_back = [0.290, 0.275, 0.265, 0.255]  # outer wing X_back >= 2.71 > sill X=2.68!
    y_half = [0.720, 0.720, 0.715, 0.710]
    n_y = 8

    bm = bmesh.new()
    fg, bg = [], []
    thick = 0.044
    for zi, z in enumerate(z_levels):
        fr, bk = [], []
        for yi in range(n_y + 1):
            t = (yi / float(n_y)) * 2.0 - 1.0
            at = abs(t)
            y = t * y_half[zi]
            x = x_curve[zi] - sweep_back[zi] * at
            fr.append(bm.verts.new((x, y, z)))
            bk.append(bm.verts.new((x - thick, y * 0.96, z)))
        fg.append(fr)
        bg.append(bk)

    nz = len(z_levels)
    for zi in range(nz - 1):
        for yi in range(n_y):
            bm.faces.new((fg[zi][yi], fg[zi][yi + 1], fg[zi + 1][yi + 1], fg[zi + 1][yi]))
            bm.faces.new((bg[zi][yi + 1], bg[zi][yi], bg[zi + 1][yi], bg[zi + 1][yi + 1]))
    for yi in range(n_y):
        bm.faces.new((fg[-1][yi], fg[-1][yi + 1], bg[-1][yi + 1], bg[-1][yi]))
        bm.faces.new((bg[0][yi], bg[0][yi + 1], fg[0][yi + 1], fg[0][yi]))
    for zi in range(nz - 1):
        bm.faces.new((bg[zi][0], fg[zi][0], fg[zi + 1][0], bg[zi + 1][0]))
        bm.faces.new((fg[zi][-1], bg[zi][-1], bg[zi + 1][-1], fg[zi + 1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("cons_plow", bm, charcoal, smooth_angle_deg=26.0, uv_weight=1.15)

    # Center spine bar & 3 recessed vertical dark relief slots per angled V-wing
    _add_angled_cyl(b, "plow_spine", (3.17, 0.0, 0.065), (3.035, 0.0, 0.555), 0.020, 0.020, 8, dark_iron, uv_weight=0.06)
    ang_v = math.atan2(0.268, 0.715)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        for si, sy_abs in enumerate((0.18, 0.34, 0.50)):
            at = sy_abs / 0.715
            sx = 3.062 - 0.268 * at
            b.add_box(f"plow_sl_{st}_{si}", (sx, side * sy_abs, 0.295), (0.018, 0.048, 0.245), dark_rec,
                      rot=(0.0, 0.0, -side * ang_v), bevel=0.0, uv_weight=0.04)

    # Backing box tucked safely behind V-plow apex (width 0.80 stays well behind wings!)
    b.add_box("plow_bak", (2.74, 0.0, 0.33), (0.16, 0.76, 0.34), dark_iron, bevel=0.006, uv_weight=0.22)


def _add_bogie(b: HeroSceneBuilder, tag: str, cx: float, dark_iron, charcoal, dark_rec):
    """Twin-axle rail bogie: gauge Y=±0.420, outer flange r=0.180 grounded strictly at Z=0.000."""
    for ai, ax_off in enumerate((-0.30, 0.30)):
        ax = cx + ax_off
        b.add_cylinder(f"bg_ax_{tag}_{ai}", (ax, 0.0, 0.180), 0.044, 0.044, 1.14, 10, dark_iron,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.09)
        for side in (-1.0, 1.0):
            st = "L" if side > 0 else "R"
            b.add_cylinder(f"bg_wt_{tag}_{ai}_{st}", (ax, side * 0.420, 0.180), 0.166, 0.166, 0.072, 16, dark_iron,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.13)
            b.add_cylinder(f"bg_wf_{tag}_{ai}_{st}", (ax, side * 0.376, 0.180), 0.180, 0.180, 0.022, 16, dark_iron,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.09)
            b.add_cylinder(f"bg_wh_{tag}_{ai}_{st}", (ax, side * 0.438, 0.180), 0.116, 0.116, 0.040, 14, charcoal,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.07)

    b.add_box(f"bg_bol_{tag}", (cx, 0.0, 0.335), (0.28, 1.06, 0.15), dark_iron, bevel=0.006, uv_weight=0.20)
    b.add_box(f"bg_brk_{tag}", (cx, 0.0, 0.175), (0.42, 0.88, 0.060), dark_rec, bevel=0.0, uv_weight=0.11)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        sy = side * 0.545
        b.add_box(f"bg_sf_{tag}_{st}", (cx, sy, 0.275), (0.98, 0.072, 0.160), dark_iron, bevel=0.007, uv_weight=0.22)
        for ax_off in (-0.30, 0.30):
            b.add_box(f"bg_jb_{tag}_{st}_{ax_off:.2f}", (cx + ax_off, sy + side * 0.024, 0.185),
                      (0.140, 0.090, 0.130), charcoal, bevel=0.005, uv_weight=0.06)
        for sp_off in (-0.08, 0.08):
            b.add_cylinder(f"bg_sp_{tag}_{st}_{sp_off:.2f}", (cx + sp_off, sy + side * 0.010, 0.215),
                           0.042, 0.042, 0.120, 8, charcoal, uv_weight=0.04)


def _add_handrail(b: HeroSceneBuilder, tag: str, x0: float, x1: float, y: float, z_bot: float, z_top: float,
                  stanchions_x, dark_iron):
    _add_angled_cyl(b, f"hr_top_{tag}", (x0, y, z_top), (x1, y, z_top), 0.013, 0.013, 8, dark_iron, uv_weight=0.06)
    for si, sx in enumerate(stanchions_x):
        _add_angled_cyl(b, f"hr_st_{tag}_{si}", (sx, y, z_bot), (sx, y, z_top), 0.011, 0.011, 6, dark_iron, uv_weight=0.03)


def _add_pressurized_tank(b: HeroSceneBuilder, tag: str, x0: float, x1: float, y: float, z: float, r: float,
                          straps_x, tank_mat, dark_iron):
    xc = 0.5 * (x0 + x1)
    ln = x1 - x0
    b.add_cylinder(f"tk_{tag}", (xc, y, z), r, r, ln, 14, tank_mat, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.28)
    for end_x, sgn in ((x0, -1.0), (x1, 1.0)):
        b.add_cylinder(f"tk_d_{tag}_{end_x:.2f}", (end_x + sgn * 0.028, y, z),
                       r * (1.0 if sgn > 0 else 0.70), r * (0.70 if sgn > 0 else 1.0), 0.056, 14, tank_mat,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.06)
    for si, sx in enumerate(straps_x):
        b.add_cylinder(f"tk_s_{tag}_{si}", (sx, y, z), r + 0.008, r + 0.008, 0.026, 14, dark_iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.05)


def build_hero_veh_consortium_train(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_consortium_train_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    charcoal = _make_mat("Mat_Cons_Charcoal", (0.095, 0.100, 0.104), roughness=0.70, metallic=0.34)
    dark_iron = _make_mat("Mat_Cons_DarkIron", (0.052, 0.056, 0.060), roughness=0.62, metallic=0.48)
    hazard = _make_mat("Mat_Cons_Hazard", (0.34, 0.24, 0.075), roughness=0.78, metallic=0.10)
    tank_org = _make_mat("Mat_Cons_TankOrange", (0.28, 0.105, 0.058), roughness=0.68, metallic=0.26)
    dark_rec = _make_mat("Mat_Cons_DarkRecess", (0.020, 0.022, 0.026), roughness=0.94, metallic=0.05)
    warm_light = _make_mat(
        "Mat_Cons_WarmLight", (1.0, 0.80, 0.38), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.80, 0.38), emit_strength=1.55,
    )

    b = HeroSceneBuilder("StudioHero_veh_consortium_train")

    # =========================================================================
    # 1. REAR-CAB LONG-HOOD-FORWARD LOCOMOTIVE (X = -0.34 .. +3.20)
    # =========================================================================
    _add_slotted_cowcatcher(b, charcoal, dark_iron, dark_rec)

    # Heavy underframe sill deck (stops X=+2.68 cleanly behind cowcatcher wings!)
    b.add_box("loco_sill", (1.18, 0.0, 0.615), (3.00, 1.44, 0.130), dark_iron, bevel=0.008, uv_weight=1.35)
    # Bold horizontal side hazard sill strip
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"loco_hz_{st}", (1.18, side * 0.726, 0.615), (2.94, 0.014, 0.088), hazard, bevel=0.0, uv_weight=0.28)

    # Front buffer deck plate (sits above cowcatcher Z=0.56..0.72), twin front buffers & coupler
    b.add_box("fr_deck", (2.78, 0.0, 0.615), (0.24, 1.44, 0.125), dark_iron, bevel=0.006, uv_weight=0.35)
    b.add_box("fr_cpl", (2.96, 0.0, 0.610), (0.18, 0.14, 0.12), charcoal, bevel=0.005, uv_weight=0.08)
    for sy in (-0.46, 0.46):
        b.add_cylinder(f"fr_buf_s_{sy:.2f}", (2.93, sy, 0.630), 0.046, 0.046, 0.12, 10, dark_iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)
        b.add_cylinder(f"fr_buf_d_{sy:.2f}", (2.995, sy, 0.630), 0.086, 0.086, 0.028, 12, charcoal,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.05)

    # 2 Locomotive twin-axle bogies + underframe fuel cylinder
    _add_bogie(b, "LF", 1.76, dark_iron, charcoal, dark_rec)
    _add_bogie(b, "LR", 0.42, dark_iron, charcoal, dark_rec)
    b.add_cylinder("loco_fuel", (1.09, 0.0, 0.255), 0.165, 0.165, 0.68, 14, charcoal,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.38)

    # Signature underslung terracotta-orange pressurized incendiary chemical tanks (outer Y=±0.835!)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_pressurized_tank(b, f"F_{st}", 2.26, 2.66, side * 0.705, 0.465, 0.120, [2.36, 2.56], tank_org, dark_iron)
        _add_pressurized_tank(b, f"R_{st}", -0.02, 1.08, side * 0.705, 0.495, 0.118, [0.18, 0.53, 0.88], tank_org, dark_iron)

    # Tubular side walkway safety handrails + front corner guardrails
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_handrail(b, f"loco_h_{st}", 0.58, 2.66, side * 0.710, 0.68, 1.16,
                      [0.62, 1.04, 1.46, 1.88, 2.30, 2.64], dark_iron)
        _add_handrail(b, f"loco_fc_{st}", 2.66, 2.86, side * 0.680, 0.68, 1.16, [2.86], dark_iron)

    # Long forward armored engine hood (X=+0.58..+2.68, chamfered nose brow)
    _add_prism_y(b, "loco_hood", [
        (0.58, 0.68), (2.68, 0.68), (2.68, 1.66), (2.48, 1.88), (0.58, 1.88),
    ], -0.60, 0.60, charcoal, smooth_deg=24.0, uv_weight=2.15)
    # Front hazard chevron nose plate slightly proud for crisp painting
    b.add_box("nose_hz", (2.686, 0.0, 1.24), (0.016, 1.14, 0.82), hazard, bevel=0.0, uv_weight=0.50)

    # 3 Locomotive warm-amber headlights (2 lower deck corners + 1 upper center brow)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_cylinder(f"hl_lo_c_{st}", (2.690, side * 0.44, 0.885), 0.068, 0.062, 0.092, 14, dark_iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.09)
        b.add_cylinder(f"hl_lo_l_{st}", (2.734, side * 0.44, 0.885), 0.048, 0.048, 0.018, 14, warm_light,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.08)
    b.add_box("hl_hi_hs", (2.57, 0.0, 1.760), (0.16, 0.21, 0.16), dark_iron, bevel=0.008, uv_weight=0.10)
    b.add_cylinder("hl_hi_c", (2.64, 0.0, 1.760), 0.068, 0.062, 0.075, 14, dark_iron,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.08)
    b.add_cylinder("hl_hi_l", (2.675, 0.0, 1.760), 0.050, 0.050, 0.018, 14, warm_light,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.08)

    # Side horizontal slatted radiator louvers & riveted panel frames on long hood
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"hd_gr_{st}", (1.82, side * 0.606, 1.38), (0.64, 0.022, 0.36), dark_rec, bevel=0.0, uv_weight=0.22)
        for sz in (1.26, 1.34, 1.42, 1.50):
            b.add_box(f"hd_sl_{st}_{sz:.2f}", (1.82, side * 0.616, sz), (0.62, 0.014, 0.018), dark_iron, bevel=0.0, uv_weight=0.04)
        for px in (2.22, 1.44, 1.06, 0.72):
            b.add_box(f"hd_rb_{st}_{px:.2f}", (px, side * 0.606, 1.26), (0.028, 0.016, 1.12), dark_iron, bevel=0.0, uv_weight=0.05)

    # Twin tall flanged vertical diesel exhaust smokestacks (Z=1.86..2.36 -> baseY=2.30f in SimBridgeNode!)
    for sx in (1.96, 1.60):
        b.add_cylinder(f"stk_b_{sx:.2f}", (sx, 0.0, 1.94), 0.114, 0.104, 0.12, 16, dark_iron, uv_weight=0.10)
        b.add_cylinder(f"stk_t_{sx:.2f}", (sx, 0.0, 2.15), 0.088, 0.088, 0.36, 16, charcoal, uv_weight=0.20)
        b.add_cylinder(f"stk_r_{sx:.2f}", (sx, 0.0, 2.345), 0.116, 0.112, 0.036, 16, dark_iron, uv_weight=0.09)
        b.add_cylinder(f"stk_br_{sx:.2f}", (sx, 0.0, 2.358), 0.072, 0.072, 0.016, 14, dark_rec, uv_weight=0.05)
    b.add_cylinder("turbo_cap", (1.06, 0.0, 1.93), 0.185, 0.175, 0.10, 16, dark_iron, uv_weight=0.18)

    # Elevated overhanging REAR armored cab (X = -0.32 .. +0.58)
    b.add_box("cab_body", (0.13, 0.0, 1.460), (0.90, 1.38, 1.56), charcoal, bevel=0.016, uv_weight=1.75)
    b.add_box("cab_roof", (0.12, 0.0, 2.265), (0.98, 1.46, 0.068), dark_iron, bevel=0.012, uv_weight=0.60)
    # Recessed forward dual windshields + twin side cab windows + rear side door
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"cab_fw_{st}", (0.584, side * 0.27, 2.04), (0.020, 0.34, 0.18), dark_rec, bevel=0.0, uv_weight=0.08)
        b.add_box(f"cab_sw_{st}", (0.24, side * 0.695, 1.94), (0.40, 0.020, 0.24), dark_rec, bevel=0.0, uv_weight=0.12)
        b.add_box(f"cab_dr_{st}", (-0.12, side * 0.696, 1.38), (0.30, 0.026, 1.10), dark_iron, bevel=0.003, uv_weight=0.20)
        b.add_box(f"cab_dw_{st}", (-0.12, side * 0.708, 1.72), (0.16, 0.014, 0.18), dark_rec, bevel=0.0, uv_weight=0.05)

    # =========================================================================
    # 2. MID-TRAIN SINGLE-WELDED COUPLER & HOSES (X = -0.62 .. -0.32)
    # =========================================================================
    b.add_box("cpl_mid_bar", (-0.47, 0.0, 0.455), (0.36, 0.130, 0.110), dark_iron, bevel=0.005, uv_weight=0.12)
    b.add_box("cpl_mid_knk", (-0.47, 0.0, 0.462), (0.10, 0.165, 0.135), charcoal, bevel=0.006, uv_weight=0.08)
    for hy in (-0.18, 0.18):
        _add_angled_cyl(b, f"hose_a_{hy:.2f}", (-0.32, hy, 0.42), (-0.47, hy, 0.28), 0.018, 0.018, 8, dark_iron, uv_weight=0.04)
        _add_angled_cyl(b, f"hose_b_{hy:.2f}", (-0.47, hy, 0.28), (-0.62, hy, 0.42), 0.018, 0.018, 8, dark_iron, uv_weight=0.04)

    # =========================================================================
    # 3. STEPPED-WEDGE ARMORED RAIL GUN-CAR (X = -3.14 .. -0.60)
    # =========================================================================
    b.add_box("gc_sill", (-1.86, 0.0, 0.535), (2.52, 1.44, 0.120), dark_iron, bevel=0.008, uv_weight=1.18)
    _add_bogie(b, "GF", -1.16, dark_iron, charcoal, dark_rec)
    _add_bogie(b, "GR", -2.54, dark_iron, charcoal, dark_rec)
    # Rear coupler & twin circular buffers
    b.add_box("rr_cpl", (-3.14, 0.0, 0.520), (0.16, 0.135, 0.115), dark_iron, bevel=0.005, uv_weight=0.06)
    for sy in (-0.42, 0.42):
        b.add_cylinder(f"rr_buf_s_{sy:.2f}", (-3.13, sy, 0.540), 0.044, 0.044, 0.10, 10, dark_iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)
        b.add_cylinder(f"rr_buf_d_{sy:.2f}", (-3.185, sy, 0.540), 0.082, 0.082, 0.026, 12, charcoal,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)

    # Single welded stepped-wedge armored hull (matches SIDE profile 1:1!)
    wedge_pts = [
        (-3.04, 0.58), (-0.64, 0.58), (-0.64, 1.40), (-0.78, 1.62), (-1.78, 1.62), (-3.04, 1.18),
    ]
    _add_prism_y(b, "gc_hull", wedge_pts, -0.69, 0.69, charcoal, smooth_deg=24.0, uv_weight=2.45)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"gc_dr_{st}", (-1.24, side * 0.698, 1.04), (0.40, 0.028, 0.62), dark_iron, bevel=0.003, uv_weight=0.18)
        b.add_box(f"gc_ds_{st}", (-1.24, side * 0.710, 1.18), (0.14, 0.014, 0.07), dark_rec, bevel=0.0, uv_weight=0.04)
        for rx in (-0.82, -1.68, -2.38):
            b.add_box(f"gc_rb_{st}_{rx:.2f}", (rx, side * 0.698, 0.90), (0.030, 0.020, 0.60), dark_iron, bevel=0.0, uv_weight=0.05)

    # Rear vertical wall crew door + left-side 5-rung vertical boarding ladder
    b.add_box("gc_rdr", (-3.048, 0.0, 0.89), (0.028, 0.42, 0.52), dark_iron, bevel=0.003, uv_weight=0.18)
    b.add_box("gc_rds", (-3.060, 0.0, 0.99), (0.014, 0.22, 0.14), dark_rec, bevel=0.0, uv_weight=0.05)
    for ly in (0.36, 0.54):
        b.add_box(f"gc_lst_{ly:.2f}", (-3.062, ly, 0.88), (0.022, 0.020, 0.56), dark_iron, bevel=0.0, uv_weight=0.04)
    for rz in (0.64, 0.76, 0.88, 1.00, 1.12):
        b.add_box(f"gc_lrn_{rz:.2f}", (-3.070, 0.45, rz), (0.018, 0.20, 0.016), dark_iron, bevel=0.0, uv_weight=0.03)

    # Forward-centered compact octagonal armored gun turret + slender rearward cannon
    b.add_cylinder("gc_ring", (-1.24, 0.0, 1.635), 0.41, 0.41, 0.048, 20, dark_iron, uv_weight=0.28)
    _add_beveled_hex_turret(b, "gc_tur", -1.24, 1.65, 1.98, 0.39, 0.39, 0.29, 0.29, 0.11, charcoal)
    b.add_cylinder("gc_cup", (-1.24, 0.0, 2.01), 0.125, 0.115, 0.064, 14, dark_iron, uv_weight=0.12)
    b.add_box("gc_mnt", (-1.62, 0.0, 1.815), (0.12, 0.26, 0.17), dark_iron, bevel=0.008, uv_weight=0.12)
    b.add_cylinder("gc_br1", (-1.82, 0.0, 1.815), 0.052, 0.046, 0.34, 14, charcoal,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.14)
    b.add_cylinder("gc_br2", (-2.18, 0.0, 1.815), 0.036, 0.032, 0.44, 14, dark_iron,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.16)
    b.add_cylinder("gc_br_tip", (-2.40, 0.0, 1.815), 0.024, 0.024, 0.016, 12, dark_rec,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.04)

    out_glb = b.finalize_and_bake(
        stem="veh_consortium_train",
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
    build_hero_veh_consortium_train()
