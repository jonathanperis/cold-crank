#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #9: Brutalist Housing Block (`bld_housing`).

Matches docs/concepts/assets/bld_housing_turnaround.jpg 1:1 with pass-1 sculpted snow drifts:
  - Precast concrete base plinth (X=±2.04, Y=±1.18, Z=0.00..0.14), grounded at Z=0.000
  - 5-story brutalist Khrushchyovka concrete shell (X=±1.90, Y=±0.86, Z=0.14..3.18)
  - 7 alternating bays across X:
      * 4 balcony bays: x = -1.52, -0.51, +0.51, +1.52
      * 3 stairwell bays: x = -1.01, 0.00, +1.01
  - Cantilevered precast balcony boxes on Floors 2..5 (Front -Y and Back +Y)
  - Front (-Y): 3 recessed entrance vestibules with flat projecting concrete canopies & steps
  - Back (+Y): 2 outer entrance vestibules + center utility door, cabinets & heating manifold pipe
  - Real 3D recessed window bays (~35% warm tungsten-amber lit / ~65% dark cold glass),
    with >= 3 mm staggered frame/mullion/pane offsets (zero coplanar Z-fighting!)
  - Side (+/-X): full-height steel fire-escape ladders w/ gooseneck parapet returns;
    right (+X) exterior steel heat-conduit riser pipe w/ junction box
  - Roof: recessed tar/gravel slab, perimeter parapet coping (non-overlapping corner joints),
    right-rear mechanical bulkhead + louver box + antenna mast, left twin exhaust stacks,
    central ventilation curb, and sculpted organic Arctic snow drifts

Exact Deterministic Lit Window Map (recorded for Phase 4 painters):
  FRONT (-Y), upper floors F2..F5 (balcony bays B0..B3, stairwell bays S0..S2):
    * B0 (x=-1.52): F5=LIT, F4=LIT, F3=DARK, F2=DARK, F1=DARK
    * S0 (x=-1.01): F5=DARK, F4=LIT, F3=DARK, F2=DARK, entrance_transom=DARK
    * B1 (x=-0.51): F5=DARK, F4=DARK, F3=DARK, F2=DARK, F1=DARK
    * S1 (x= 0.00): F5=DARK, F4=DARK, F3=LIT, F2=DARK, entrance_transom=LIT
    * B2 (x=+0.51): F5=LIT, F4=DARK, F3=DARK, F2=DARK, F1=DARK
    * S2 (x=+1.01): F5=DARK, F4=LIT, F3=DARK, F2=LIT, entrance_transom=DARK
    * B3 (x=+1.52): F5=LIT, F4=DARK, F3=LIT, F2=LIT, F1=DARK
    (10/28 upper lit = 35.7%, plus center F1 entrance transom lit)
  BACK (+Y), world X order B3..B0 (left-to-right when viewed from +Y):
    * B3 (x=+1.52): F5=LIT, F4=LIT, F3=DARK, F2=DARK, F1=DARK
    * S2 (x=+1.01): F5=DARK, F4=LIT, F3=DARK, F2=DARK, entrance_transom=LIT
    * B2 (x=+0.51): F5=DARK, F4=LIT, F3=DARK, F2=LIT, F1=DARK
    * S1 (x= 0.00): F5=DARK, F4=DARK, F3=DARK, F2=DARK, utility_door=DARK
    * B1 (x=-0.51): F5=DARK, F4=DARK, F3=LIT, F2=LIT, F1=DARK
    * S0 (x=-1.01): F5=DARK, F4=DARK, F3=DARK, F2=DARK, entrance_transom=LIT
    * B0 (x=-1.52): F5=DARK, F4=DARK, F3=LIT, F2=DARK, F1=DARK
    (9/28 upper lit = 32.1%, plus 2 outer F1 entrance transoms lit)
  RIGHT (+X) end wall (y=-0.44, +0.44; F2..F5):
    * (y=+0.44, F4)=LIT, (y=+0.44, F2)=LIT (2/8 = 25%)
  LEFT (-X) end wall (y=-0.44, +0.44; F2..F5):
    * (y=-0.44, F5)=LIT, (y=+0.44, F3)=LIT (2/8 = 25%)

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_housing.py
"""

import math
import os
import sys
import tempfile
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _add_step_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward_dir, depth: float,
                         peak_h: float, phase: float, mat_snow, n_len: int = 10, n_prof: int = 6):
    v0 = Vector(p0)
    v1 = Vector(p1)
    out = Vector(outward_dir).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.85) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.004 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
        ]
        for j in range(2, n_prof - 1):
            s = (j - 1) / float(n_prof - 2)
            pts.append(bp + out * (depth * env * s) + up * (peak_h * env * ((1.0 - s) ** 1.15) * (1.0 + 0.14 * math.sin(math.pi * s))))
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.65)


def _add_window_y(b: HeroSceneBuilder, name: str, cx: float, wall_y: float, cz: float,
                  sy: float, w: float, h: float, mat_frame, mat_pane, is_double: bool = True, uv_w: float = 0.35):
    """Recessed window facing sy (-1 = Front -Y, +1 = Back +Y) with staggered depth offsets (bevel=0.0 stays <=20k tris)."""
    b.add_box(f"{name}_sill", (cx, wall_y + sy * 0.022, cz - h * 0.5 - 0.016), (w + 0.06, 0.048, 0.028), mat_frame, bevel=0.0, uv_weight=0.14)
    b.add_box(f"{name}_hd", (cx, wall_y + sy * 0.018, cz + h * 0.5 + 0.014), (w + 0.05, 0.040, 0.024), mat_frame, bevel=0.0, uv_weight=0.12)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.014, wall_y + sy * 0.018, cz), (0.026, 0.040, h), mat_frame, bevel=0.0, uv_weight=0.10)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.014, wall_y + sy * 0.018, cz), (0.026, 0.040, h), mat_frame, bevel=0.0, uv_weight=0.10)
    b.add_box(f"{name}_pane", (cx, wall_y + sy * 0.007, cz), (w - 0.004, 0.014, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    if is_double:
        b.add_box(f"{name}_mul", (cx, wall_y + sy * 0.020, cz), (0.022, 0.018, h - 0.006), mat_frame, bevel=0.0, uv_weight=0.08)


def _add_window_x(b: HeroSceneBuilder, name: str, wall_x: float, cy: float, cz: float,
                  sx: float, w: float, h: float, mat_frame, mat_pane, uv_w: float = 0.30):
    """Recessed window facing sx (-1 = Left -X, +1 = Right +X) with staggered depth offsets."""
    b.add_box(f"{name}_sill", (wall_x + sx * 0.022, cy, cz - h * 0.5 - 0.016), (0.048, w + 0.05, 0.028), mat_frame, bevel=0.0, uv_weight=0.12)
    b.add_box(f"{name}_hd", (wall_x + sx * 0.018, cy, cz + h * 0.5 + 0.014), (0.040, w + 0.04, 0.024), mat_frame, bevel=0.0, uv_weight=0.10)
    b.add_box(f"{name}_jL", (wall_x + sx * 0.018, cy - w * 0.5 - 0.014, cz), (0.040, 0.024, h), mat_frame, bevel=0.0, uv_weight=0.09)
    b.add_box(f"{name}_jR", (wall_x + sx * 0.018, cy + w * 0.5 + 0.014, cz), (0.040, 0.024, h), mat_frame, bevel=0.0, uv_weight=0.09)
    b.add_box(f"{name}_pane", (wall_x + sx * 0.007, cy, cz), (0.014, w - 0.004, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    b.add_box(f"{name}_mul", (wall_x + sx * 0.020, cy, cz), (0.018, 0.020, h - 0.006), mat_frame, bevel=0.0, uv_weight=0.07)


def _add_balcony_y(b: HeroSceneBuilder, name: str, cx: float, wall_y: float, z_floor: float,
                   sy: float, mat_conc, mat_iron):
    """Cantilevered precast concrete balcony box staggered cleanly from wall face."""
    bw = 0.64
    bd = 0.22
    b.add_box(f"{name}_flr", (cx, wall_y + sy * (bd * 0.5 - 0.01), z_floor + 0.028), (bw, bd + 0.02, 0.056), mat_conc, bevel=0.0, uv_weight=0.45)
    b.add_box(f"{name}_par", (cx, wall_y + sy * (bd - 0.024), z_floor + 0.175), (bw, 0.048, 0.242), mat_conc, bevel=0.006, uv_weight=0.55)
    cheek_y = wall_y + sy * ((bd - 0.048) * 0.5)
    cheek_d = bd - 0.048
    for tag, dx in (("L", -bw * 0.5 + 0.022), ("R", bw * 0.5 - 0.022)):
        b.add_box(f"{name}_ck_{tag}", (cx + dx, cheek_y, z_floor + 0.172), (0.044, cheek_d, 0.236), mat_conc, bevel=0.0, uv_weight=0.22)
    b.add_box(f"{name}_rl", (cx, wall_y + sy * (bd - 0.024), z_floor + 0.305), (bw + 0.012, 0.058, 0.020), mat_iron, bevel=0.0, uv_weight=0.14)


def _add_entrance_vestibule(b: HeroSceneBuilder, name: str, cx: float, wall_y: float, sy: float,
                            mat_conc, mat_iron, mat_pane, mat_snow):
    """Recessed entrance canopy vestibule with side cheek walls, 2 entry steps, steel double doors & transom."""
    vw = 0.56
    cd = 0.30
    # 2 stepped concrete entry pads sitting squarely on plinth Z=0.14
    b.add_box(f"{name}_st1", (cx, wall_y + sy * 0.17, 0.165), (vw + 0.04, 0.32, 0.050), mat_conc, bevel=0.005, uv_weight=0.25)
    b.add_box(f"{name}_st2", (cx, wall_y + sy * 0.10, 0.205), (vw - 0.02, 0.18, 0.036), mat_conc, bevel=0.004, uv_weight=0.18)
    # Side cheek walls
    for tag, dx in (("L", -vw * 0.5 + 0.028), ("R", vw * 0.5 - 0.028)):
        b.add_box(f"{name}_ck_{tag}", (cx + dx, wall_y + sy * 0.135, 0.425), (0.056, 0.25, 0.47), mat_conc, bevel=0.006, uv_weight=0.35)
    # Projecting flat concrete canopy slab (Z=0.66..0.72)
    b.add_box(f"{name}_can", (cx, wall_y + sy * (cd * 0.5), 0.685), (vw + 0.08, cd, 0.062), mat_conc, bevel=0.007, uv_weight=0.55)
    b.add_box(f"{name}_trim", (cx, wall_y + sy * (cd - 0.006), 0.692), (vw + 0.092, 0.022, 0.048), mat_iron, bevel=0.003, uv_weight=0.15)
    # Dark steel double doors & central frame
    b.add_box(f"{name}_dr", (cx, wall_y + sy * 0.012, 0.39), (0.34, 0.024, 0.34), mat_iron, bevel=0.003, uv_weight=0.30)
    b.add_box(f"{name}_dm", (cx, wall_y + sy * 0.026, 0.39), (0.020, 0.014, 0.33), mat_conc, uv_weight=0.06)
    # Transom glass window above double doors
    b.add_box(f"{name}_tr", (cx, wall_y + sy * 0.014, 0.605), (0.34, 0.020, 0.088), mat_pane, uv_weight=0.22)
    # Crisp wind-draped snow fillet atop canopy roof
    _add_step_snow_drift(
        b, f"{name}_snow",
        (cx - vw * 0.44, wall_y + sy * 0.05, 0.716),
        (cx + vw * 0.44, wall_y + sy * 0.05, 0.716),
        (0.0, sy, 0.0), 0.21, 0.044, 0.4 + cx, mat_snow, n_len=8, n_prof=5,
    )


def _add_side_ladder(b: HeroSceneBuilder, name: str, wall_x: float, sx: float, mat_iron):
    """Full-height vertical steel fire-escape ladder w/ curved parapet gooseneck return rails."""
    lx = wall_x + sx * 0.095
    y0, y1 = -0.10, 0.10
    z0, z1 = 0.62, 3.26
    for tag, ly in (("L", y0), ("R", y1)):
        b.add_cyl_between(f"{name}_st_{tag}", (lx, ly, z0), (lx, ly, 3.39), 0.014, 0.014, 6, mat_iron, uv_weight=0.32)
        b.add_cyl_between(f"{name}_gn_top_{tag}", (lx, ly, 3.39), (wall_x - sx * 0.09, ly, 3.39), 0.013, 0.013, 6, mat_iron, uv_weight=0.12)
        b.add_cyl_between(f"{name}_gn_dn_{tag}", (wall_x - sx * 0.09, ly, 3.39), (wall_x - sx * 0.09, ly, 3.22), 0.013, 0.013, 6, mat_iron, uv_weight=0.10)
        for tz in (0.76, 1.32, 1.92, 2.52, 3.12):
            b.add_cyl_between(f"{name}_br_{tag}_{tz:.2f}", (wall_x, ly, tz), (lx, ly, tz), 0.011, 0.011, 6, mat_iron, uv_weight=0.06)
    for ri in range(16):
        rz = 0.72 + ri * 0.165
        b.add_cyl_between(f"{name}_rg_{ri}", (lx, y0, rz), (lx, y1, rz), 0.010, 0.010, 6, mat_iron, uv_weight=0.07)


def build_hero_housing():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_housing_v2_")
    mats = create_bunker_materials(tmp_dir)

    # Warm tungsten-amber apartment window material (~35% of windows)
    win_lit = bpy.data.materials.new("Mat_Housing_Window_Lit")
    win_lit.use_nodes = True
    bsdf_l = next(n for n in win_lit.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_l.inputs["Base Color"].default_value = (0.96, 0.68, 0.28, 1.0)
    bsdf_l.inputs["Roughness"].default_value = 0.26
    bsdf_l.inputs["Metallic"].default_value = 0.0
    bsdf_l.inputs["Emission Color"].default_value = (1.0, 0.62, 0.20, 1.0)
    bsdf_l.inputs["Emission Strength"].default_value = 1.40
    mats["win_lit"] = win_lit

    # Cold dark reflective slate apartment window glass (~65% of windows)
    win_dark = bpy.data.materials.new("Mat_Housing_Window_Dark")
    win_dark.use_nodes = True
    bsdf_d = next(n for n in win_dark.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_d.inputs["Base Color"].default_value = (0.09, 0.12, 0.16, 1.0)
    bsdf_d.inputs["Roughness"].default_value = 0.28
    bsdf_d.inputs["Metallic"].default_value = 0.15
    mats["win_dark"] = win_dark

    b = HeroSceneBuilder("bld_housing")

    # 1. Precast Concrete Base Plinth (Z=0.00..0.14) & Main 5-Story Shell (Z=0.14..3.18)
    b.add_box("plinth", (0.0, 0.0, 0.07), (4.08, 2.36, 0.14), mats["concrete"], bevel=0.015, uv_weight=4.2)
    b.add_box("shell_main", (0.0, 0.0, 1.66), (3.80, 1.72, 3.04), mats["concrete"], bevel=0.014, uv_weight=14.0)
    # Recessed lower water-table band (slightly wider along shell base for architectural plinth step)
    b.add_box("base_band", (0.0, 0.0, 0.175), (3.86, 1.78, 0.075), mats["concrete"], bevel=0.008, uv_weight=2.4)

    # Subtle vertical precast panel pilasters between bays (staggered 12 mm proud, zero Z-fighting)
    for px in (-1.90, -1.265, -0.76, -0.255, 0.255, 0.76, 1.265, 1.90):
        px_c = px * 0.992 if abs(px) > 1.8 else px
        pw = 0.046 if abs(px) < 1.8 else 0.068
        for sy in (-1.0, 1.0):
            b.add_box(f"pil_{px:+.2f}_{sy:+.0f}", (px_c, sy * 0.866, 1.66), (pw, 0.024, 3.00), mats["concrete"], bevel=0.003, uv_weight=0.55)

    # Subtle horizontal cornice drip band just below parapet
    b.add_box("cornice_band", (0.0, 0.0, 3.105), (3.88, 1.80, 0.068), mats["concrete"], bevel=0.008, uv_weight=2.6)

    # 2. Balconies, Recessed Windows & Entrances (Front -Y and Back +Y)
    bal_xs = [-1.52, -0.51, 0.51, 1.52]
    st_xs = [-1.01, 0.00, 1.01]
    fl_zs = [0.72, 1.32, 1.92, 2.52]  # Floors 2..5 floor slab levels

    front_lit_bal = {(-1.52, 2), (-1.52, 3), (0.51, 3), (1.52, 0), (1.52, 1), (1.52, 3)}
    front_lit_st = {(-1.01, 2), (0.00, 1), (1.01, 0), (1.01, 2)}
    back_lit_bal = {(1.52, 3), (1.52, 2), (0.51, 2), (0.51, 0), (-0.51, 1), (-0.51, 0), (-1.52, 1)}
    back_lit_st = {(1.01, 2)}

    # Front (-Y)
    for bx in bal_xs:
        _add_window_y(b, f"wf_g_{bx:+.2f}", bx, -0.86, 0.44, -1.0, 0.34, 0.24, mats["iron"], mats["win_dark"], is_double=True, uv_w=0.22)
        for fi, fz in enumerate(fl_zs):
            _add_balcony_y(b, f"bf_{bx:+.2f}_f{fi+2}", bx, -0.86, fz, -1.0, mats["concrete"], mats["iron"])
            wmat = mats["win_lit"] if (bx, fi) in front_lit_bal else mats["win_dark"]
            _add_window_y(b, f"wf_{bx:+.2f}_f{fi+2}", bx, -0.86, fz + 0.33, -1.0, 0.44, 0.29, mats["iron"], wmat, is_double=True, uv_w=0.35)
    for sx_pos in st_xs:
        ent_mat = mats["win_lit"] if sx_pos == 0.00 else mats["win_dark"]
        _add_entrance_vestibule(b, f"ent_f_{sx_pos:+.2f}", sx_pos, -0.86, -1.0, mats["concrete"], mats["iron"], ent_mat, mats["snow"])
        for fi, fz in enumerate(fl_zs):
            wmat = mats["win_lit"] if (sx_pos, fi) in front_lit_st else mats["win_dark"]
            _add_window_y(b, f"wsf_{sx_pos:+.2f}_f{fi+2}", sx_pos, -0.86, fz + 0.31, -1.0, 0.26, 0.32, mats["iron"], wmat, is_double=True, uv_w=0.25)

    # Back (+Y)
    for bx in bal_xs:
        _add_window_y(b, f"wb_g_{bx:+.2f}", bx, 0.86, 0.44, 1.0, 0.34, 0.24, mats["iron"], mats["win_dark"], is_double=True, uv_w=0.22)
        for fi, fz in enumerate(fl_zs):
            _add_balcony_y(b, f"bb_{bx:+.2f}_f{fi+2}", bx, 0.86, fz, 1.0, mats["concrete"], mats["iron"])
            wmat = mats["win_lit"] if (bx, fi) in back_lit_bal else mats["win_dark"]
            _add_window_y(b, f"wb_{bx:+.2f}_f{fi+2}", bx, 0.86, fz + 0.33, 1.0, 0.44, 0.29, mats["iron"], wmat, is_double=True, uv_w=0.35)
    for sx_pos in st_xs:
        if sx_pos != 0.00:
            _add_entrance_vestibule(b, f"ent_b_{sx_pos:+.2f}", sx_pos, 0.86, 1.0, mats["concrete"], mats["iron"], mats["win_lit"], mats["snow"])
        else:
            # Center rear utility service door + symmetric cabinets + elevated heating manifold pipe (clear of windows!)
            b.add_box("util_door", (0.0, 0.872, 0.39), (0.30, 0.024, 0.44), mats["iron"], bevel=0.003, uv_weight=0.28)
            b.add_box("util_cab_L", (-0.235, 0.900, 0.28), (0.125, 0.08, 0.24), mats["iron"], bevel=0.0, uv_weight=0.16)
            b.add_box("util_cab_R", ( 0.235, 0.896, 0.26), (0.120, 0.07, 0.20), mats["iron"], bevel=0.0, uv_weight=0.14)
            b.add_swept_pipe(
                "rear_heat_pipe",
                [(-0.74, 0.92, 0.635), (0.74, 0.92, 0.635), (0.74, 0.92, 0.18)],
                radius=0.026, segs=8, mat=mats["pipe"], flange_mat=mats["iron"],
                bend_radius=0.050, flanges=True, uv_weight=0.35,
            )
        for fi, fz in enumerate(fl_zs):
            wmat = mats["win_lit"] if (sx_pos, fi) in back_lit_st else mats["win_dark"]
            _add_window_y(b, f"wsb_{sx_pos:+.2f}_f{fi+2}", sx_pos, 0.86, fz + 0.31, 1.0, 0.26, 0.32, mats["iron"], wmat, is_double=True, uv_w=0.25)

    # Downspout pipes along Front & Back stairwell junctions
    for sy in (-1.0, 1.0):
        for dx in (-1.265, -0.76, 0.76, 1.265):
            b.add_cyl_between(f"dsp_{dx:+.2f}_{sy:+.0f}", (dx, sy * 0.902, 0.16), (dx, sy * 0.902, 3.08), 0.017, 0.017, 6, mats["pipe"], uv_weight=0.25)

    # 3. End Walls (+/-X): Recessed Windows (wy=±0.44 leaves clean channel for ladder & riser), Side Ladders & Riser
    side_lit_r = {(0.44, 0), (0.44, 2)}
    side_lit_l = {(-0.44, 3), (0.44, 1)}
    for side_tag, sx, lit_set in (("R", 1.0, side_lit_r), ("L", -1.0, side_lit_l)):
        for wy in (-0.44, 0.44):
            for fi, fz in enumerate(fl_zs):
                wmat = mats["win_lit"] if (wy, fi) in lit_set else mats["win_dark"]
                _add_window_x(b, f"wside_{side_tag}_{wy:+.2f}_f{fi+2}", sx * 1.90, wy, fz + 0.32, sx, 0.28, 0.30, mats["iron"], wmat, uv_w=0.26)
        _add_side_ladder(b, f"lad_{side_tag}", sx * 1.90, sx, mats["iron"])

    # Right (+X) exterior steel heat-conduit riser pipe cleanly between ladder (+0.114) and window frame (+0.273)
    b.add_swept_pipe(
        "side_r_riser",
        [(1.94, 0.19, 0.14), (1.94, 0.19, 2.28), (1.94, 0.04, 2.28), (1.94, 0.04, 2.66)],
        radius=0.023, segs=8, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.046, flanges=True, uv_weight=0.35,
    )
    b.add_box("side_r_jbox", (1.935, 0.19, 0.92), (0.068, 0.10, 0.18), mats["iron"], bevel=0.0, uv_weight=0.14)
    # Left (-X) subtle vertical drain conduit pipe matching side elevation symmetry
    b.add_cyl_between("side_l_pipe", (-1.935, -0.58, 0.14), (-1.935, -0.58, 3.08), 0.020, 0.020, 6, mats["pipe"], uv_weight=0.28)

    # 4. Rooftop Parapet Coping (non-overlapping corners), Bulkhead, Twin Stacks & Vent Curb
    # Front/Back parapet full width X=±1.90; Left/Right end parapets tuck strictly inside Y=±0.72!
    b.add_box("par_F", (0.0, -0.79, 3.22), (3.80, 0.14, 0.14), mats["concrete"], bevel=0.008, uv_weight=1.4)
    b.add_box("par_B", (0.0,  0.79, 3.22), (3.80, 0.14, 0.14), mats["concrete"], bevel=0.008, uv_weight=1.4)
    b.add_box("par_L", (-1.83, 0.0, 3.22), (0.14, 1.44, 0.14), mats["concrete"], bevel=0.008, uv_weight=0.75)
    b.add_box("par_R", ( 1.83, 0.0, 3.22), (0.14, 1.44, 0.14), mats["concrete"], bevel=0.008, uv_weight=0.75)

    # Right-rear mechanical stairwell/elevator bulkhead
    b.add_box("roof_bulk", (0.99, 0.12, 3.41), (0.70, 0.64, 0.50), mats["concrete"], bevel=0.012, uv_weight=2.1)
    b.add_box("roof_bulk_cap", (0.99, 0.12, 3.67), (0.76, 0.70, 0.044), mats["concrete"], bevel=0.006, uv_weight=0.85)
    b.add_box("roof_bulk_door", (0.632, 0.12, 3.36), (0.022, 0.24, 0.36), mats["iron"], bevel=0.003, uv_weight=0.18)
    b.add_box("roof_bulk_louver", (0.99, -0.208, 3.46), (0.28, 0.022, 0.16), mats["iron"], bevel=0.003, uv_weight=0.14)
    b.add_cyl_between("roof_mast", (1.22, 0.32, 3.68), (1.22, 0.32, 4.04), 0.016, 0.010, 6, mats["iron"], uv_weight=0.14)

    # Left twin cylindrical iron exhaust smokestacks
    for tag, sx in (("A", -1.58), ("B", -1.42)):
        b.add_cylinder(f"rstack_fl_{tag}", (sx, 0.18, 3.20), 0.068, 0.068, 0.044, 12, mats["iron"], bevel=0.003, uv_weight=0.16)
        b.add_cylinder(f"rstack_{tag}", (sx, 0.18, 3.42), 0.044, 0.042, 0.42, 12, mats["pipe"], bevel=0.003, uv_weight=0.35)
        b.add_cylinder(f"rstack_rim_{tag}", (sx, 0.18, 3.63), 0.054, 0.054, 0.024, 12, mats["iron"], bevel=0.002, uv_weight=0.10)

    # Central low concrete ventilation curb
    b.add_box("roof_vent", (-0.54, 0.14, 3.24), (0.34, 0.26, 0.18), mats["concrete"], bevel=0.006, uv_weight=0.45)
    b.add_box("roof_vent_cap", (-0.54, 0.14, 3.34), (0.38, 0.30, 0.032), mats["iron"], bevel=0.004, uv_weight=0.28)

    # 5. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts (roof corners, bulkhead lip & plinth edges)
    sn = mats["snow"]
    # Roof interior parapet snow fillets (Z=3.18 sits flush on main slab)
    _add_step_snow_drift(b, "snow_rf_F1", (-1.70, -0.71, 3.18), (-0.25, -0.71, 3.18), (0, 1, 0), 0.28, 0.068, 0.2, sn)
    _add_step_snow_drift(b, "snow_rf_F2", ( 0.05, -0.71, 3.18), ( 1.70, -0.71, 3.18), (0, 1, 0), 0.24, 0.062, 1.4, sn)
    _add_step_snow_drift(b, "snow_rf_B1", (-1.28,  0.71, 3.18), ( 0.45,  0.71, 3.18), (0, -1, 0), 0.26, 0.064, 0.8, sn)
    _add_step_snow_drift(b, "snow_rf_L",  (-1.75, -0.64, 3.18), (-1.75,  0.64, 3.18), (1, 0, 0), 0.24, 0.060, 2.0, sn)
    _add_step_snow_drift(b, "snow_rf_R",  ( 1.75, -0.64, 3.18), ( 1.75,  0.64, 3.18), (-1, 0, 0), 0.22, 0.056, 2.6, sn)
    # Bulkhead roof cap snow drift
    _add_step_snow_drift(b, "snow_bulk", (0.64, 0.40, 3.692), (1.32, 0.40, 3.692), (0, -1, 0), 0.24, 0.048, 0.7, sn, n_len=8, n_prof=5)
    # Plinth edge snow banks (Z=0.14 outer step)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        _add_step_snow_drift(b, f"snow_pl_{tag}1", (-1.98, sy * 1.16, 0.14), (-0.42, sy * 1.16, 0.14), (0, -sy, 0), 0.22, 0.052, 0.5 + sy * 0.4, sn)
        _add_step_snow_drift(b, f"snow_pl_{tag}2", ( 0.42, sy * 1.16, 0.14), ( 1.98, sy * 1.16, 0.14), (0, -sy, 0), 0.22, 0.048, 1.8 - sy * 0.3, sn)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        _add_step_snow_drift(b, f"snow_pl_{tag}", (sx * 2.02, -0.92, 0.14), (sx * 2.02, 0.92, 0.14), (-sx, 0, 0), 0.20, 0.048, 1.1 + sx * 0.4, sn)

    out_glb = b.finalize_and_bake(
        stem="bld_housing",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.62,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_housing()
