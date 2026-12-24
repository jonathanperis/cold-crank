#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #4: Diesel Refinery (`bld_refinery`).

Matches docs/concepts/assets/bld_refinery_turnaround.jpg:
  - Square beveled poured-concrete foundation slab (4.00 x 4.00 m, Z=0.00..0.14)
  - Front-left poured-concrete control shack w/ recessed warm amber gridded multi-pane
    window, steel transformer cabinet & vertical dark feed pipe
  - Rear concrete utility/pump annex w/ proud +X pump bay (recessed door & glowing amber
    gridded window) + rear service hatch & twin low U-pipes
  - Twin front-right horizontal riveted cylindrical storage tanks (rounded dome caps,
    concrete saddle cradles, girth bands, top hatches/handwheel, outer frosted cyan
    sight-glass portholes & oxidized verdigris-teal curved manifold pipes)
  - L-shaped riveted steel catwalk scaffold (Z=1.66..1.74) w/ H-columns, 45° diagonal
    knee braces & continuous tubular double-rail guardrails
  - Three riveted distillation towers of distinct heights w/ hemispherical domes, girth
    flange bands, upper circular crow's-nest walkways/railings, ladder & thick flanged
    overhead U-arch vapor crossover pipes
  - Two rear vertical riveted heat-exchanger drums & subtle perimeter snow aprons

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_refinery.py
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


def _add_horizontal_capsule_tank_y(b: HeroSceneBuilder, name: str, cx: float, y0: float, y1: float,
                                   cz: float, radius: float, dome_len: float, mat_body, mat_band,
                                   segs: int = 20, dome_rings: int = 5):
    """Horizontal cylindrical pressure tank aligned along Y with smooth dome end-caps."""
    bm = bmesh.new()
    profile = []
    # Front -Y dome (from pole to tangent)
    for k in range(dome_rings + 1):
        t = (k / float(dome_rings)) * (math.pi * 0.5)
        yy = y0 - dome_len * math.cos(t)
        rr = max(0.014, radius * math.sin(t))
        profile.append((yy, rr))
    # Rear +Y dome (from tangent to pole)
    for k in range(dome_rings + 1):
        t = (k / float(dome_rings)) * (math.pi * 0.5)
        yy = y1 + dome_len * math.sin(t)
        rr = max(0.014, radius * math.cos(t))
        profile.append((yy, rr))

    rings = []
    for yy, rr in profile:
        rings.append([
            bm.verts.new((cx + math.cos(2.0 * math.pi * s / segs) * rr,
                          yy,
                          cz + math.sin(2.0 * math.pi * s / segs) * rr))
            for s in range(segs)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r1[s], r1[sn], r0[sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    b._finish_bm(f"{name}_shell", bm, mat_body, smooth_angle_deg=52.0, uv_weight=2.1)

    # 3 raised riveted girth bands along cylindrical barrel
    for frac in (0.14, 0.50, 0.86):
        by = y0 + (y1 - y0) * frac
        b.add_cylinder(
            f"{name}_band_{frac:.2f}", (cx, by, cz),
            radius + 0.022, radius + 0.022, 0.048, segs, mat_band,
            rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.005, uv_weight=0.55,
        )


def _add_distillation_tower(b: HeroSceneBuilder, name: str, cx: float, cy: float,
                            z_base: float, z_cyl_top: float, radius: float, dome_h: float,
                            mat_steel, mat_iron, mat_pipe, segs: int = 20,
                            walkway_z=None, walkway_r_out=None, band_zs=()):
    """Vertical riveted distillation column with smooth hemispherical dome & flange rings."""
    bm = bmesh.new()
    profile = [(z_base, radius), (z_cyl_top, radius)]
    dome_rings = 5
    for k in range(1, dome_rings + 1):
        t = (k / float(dome_rings)) * (math.pi * 0.5)
        zz = z_cyl_top + dome_h * math.sin(t)
        rr = max(0.02, radius * math.cos(t))
        profile.append((zz, rr))

    rings = []
    for zz, rr in profile:
        rings.append([
            bm.verts.new((cx + math.cos(2.0 * math.pi * s / segs) * rr,
                          cy + math.sin(2.0 * math.pi * s / segs) * rr,
                          zz))
            for s in range(segs)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    b._finish_bm(f"{name}_body", bm, mat_steel, smooth_angle_deg=50.0, uv_weight=2.4)

    # Flange base skirt + horizontal girth stiffening bands
    b.add_cylinder(f"{name}_base", (cx, cy, z_base + 0.04), radius + 0.045, radius + 0.028, 0.08, segs, mat_iron, bevel=0.008, uv_weight=0.7)
    for bz in band_zs:
        b.add_cylinder(f"{name}_band_{bz:.2f}", (cx, cy, bz), radius + 0.028, radius + 0.028, 0.052, segs, mat_iron, bevel=0.006, uv_weight=0.55)
    # Top crown pipe nozzle collar
    b.add_cylinder(f"{name}_nozzle", (cx, cy, z_cyl_top + dome_h + 0.02), radius * 0.34, radius * 0.30, 0.12, 14, mat_pipe, bevel=0.006, uv_weight=0.55)

    # Optional circular upper crow's-nest walkway ring + tubular double guardrail
    if walkway_z is not None and walkway_r_out is not None:
        r_in = radius + 0.015
        r_out = walkway_r_out
        dt = 0.042
        w_segs = 24
        bm_w = bmesh.new()
        v_ib, v_ob, v_it, v_ot = [], [], [], []
        for s in range(w_segs):
            a = 2.0 * math.pi * (s / float(w_segs))
            ca, sa = math.cos(a), math.sin(a)
            v_ib.append(bm_w.verts.new((cx + ca * r_in, cy + sa * r_in, walkway_z - dt)))
            v_ob.append(bm_w.verts.new((cx + ca * r_out, cy + sa * r_out, walkway_z - dt)))
            v_it.append(bm_w.verts.new((cx + ca * r_in, cy + sa * r_in, walkway_z)))
            v_ot.append(bm_w.verts.new((cx + ca * r_out, cy + sa * r_out, walkway_z)))
        for s in range(w_segs):
            ns = (s + 1) % w_segs
            bm_w.faces.new((v_it[s], v_ot[s], v_ot[ns], v_it[ns]))
            bm_w.faces.new((v_ob[s], v_ib[s], v_ib[ns], v_ob[ns]))
            bm_w.faces.new((v_ot[s], v_ob[s], v_ob[ns], v_ot[ns]))
            bm_w.faces.new((v_ib[s], v_it[s], v_it[ns], v_ib[ns]))
        b._finish_bm(f"{name}_crowsnest", bm_w, mat_iron, smooth_angle_deg=35.0, uv_weight=1.15)

        # Support brackets underneath ring
        for k in range(6):
            a = 2.0 * math.pi * (k / 6.0)
            ca, sa = math.cos(a), math.sin(a)
            b.add_cyl_between(
                f"{name}_cn_br_{k}",
                (cx + ca * (radius - 0.01), cy + sa * (radius - 0.01), walkway_z - 0.24),
                (cx + ca * (r_out - 0.04), cy + sa * (r_out - 0.04), walkway_z - 0.02),
                0.016, 0.014, 6, mat_iron, uv_weight=0.18,
            )

        # Tubular posts + dual circular rails
        n_posts = 12
        rail_r = r_out - 0.022
        rail_h = 0.26
        pts_mid = []
        pts_top = []
        for k in range(n_posts):
            a = 2.0 * math.pi * (k / float(n_posts))
            px = cx + math.cos(a) * rail_r
            py = cy + math.sin(a) * rail_r
            b.add_cyl_between(
                f"{name}_cnp_{k}", (px, py, walkway_z), (px, py, walkway_z + rail_h),
                0.012, 0.012, 6, mat_iron, uv_weight=0.18,
            )
            pts_mid.append((px, py, walkway_z + rail_h * 0.50))
            pts_top.append((px, py, walkway_z + rail_h * 0.96))
        for k in range(n_posts):
            nk = (k + 1) % n_posts
            b.add_cyl_between(f"{name}_cnm_{k}", pts_mid[k], pts_mid[nk], 0.010, 0.010, 6, mat_iron, uv_weight=0.14)
            b.add_cyl_between(f"{name}_cnt_{k}", pts_top[k], pts_top[nk], 0.011, 0.011, 6, mat_iron, uv_weight=0.14)


def _add_gridded_window(b: HeroSceneBuilder, name: str, center, width: float, height: float,
                        axis: str, mat_frame, mat_glow):
    """Recessed warm industrial multi-pane window with crisp frame & mullion bars."""
    cx, cy, cz = center
    if axis == "-Y":
        b.add_box(f"{name}_frame", (cx, cy - 0.01, cz), (width + 0.08, 0.07, height + 0.08), mat_frame, bevel=0.008, uv_weight=0.9)
        b.add_box(f"{name}_pane", (cx, cy - 0.028, cz), (width, 0.032, height), mat_glow, bevel=0.002, uv_weight=1.6)
        for ix in (-0.28, 0.0, 0.28):
            b.add_box(f"{name}_mv_{ix:.2f}", (cx + ix * width, cy - 0.044, cz), (0.020, 0.018, height + 0.02), mat_frame, bevel=0.002, uv_weight=0.2)
        for iz in (-0.18, 0.18):
            b.add_box(f"{name}_mh_{iz:.2f}", (cx, cy - 0.044, cz + iz * height), (width + 0.02, 0.018, 0.020), mat_frame, bevel=0.002, uv_weight=0.2)
    else:  # +X
        b.add_box(f"{name}_frame", (cx + 0.01, cy, cz), (0.07, width + 0.08, height + 0.08), mat_frame, bevel=0.008, uv_weight=0.9)
        b.add_box(f"{name}_pane", (cx + 0.028, cy, cz), (0.032, width, height), mat_glow, bevel=0.002, uv_weight=1.6)
        for iy in (-0.25, 0.0, 0.25):
            b.add_box(f"{name}_mv_{iy:.2f}", (cx + 0.044, cy + iy * width, cz), (0.018, 0.020, height + 0.02), mat_frame, bevel=0.002, uv_weight=0.2)
        for iz in (-0.12,):
            b.add_box(f"{name}_mh_{iz:.2f}", (cx + 0.044, cy, cz + iz * height), (0.018, width + 0.02, 0.020), mat_frame, bevel=0.002, uv_weight=0.2)


def _add_rail_run(b: HeroSceneBuilder, name: str, p0, p1, z_base: float, height: float, mat, step: float = 0.44):
    """Straight tubular double-rail catwalk guardrail segment."""
    a = Vector((p0[0], p0[1], z_base))
    c = Vector((p1[0], p1[1], z_base))
    length = (c - a).length
    if length < 0.08:
        return
    n_posts = max(2, int(round(length / step)) + 1)
    for k in range(n_posts):
        pt = a.lerp(c, k / float(n_posts - 1))
        b.add_cyl_between(f"{name}_p{k}", pt, pt + Vector((0, 0, height)), 0.013, 0.013, 6, mat, uv_weight=0.18)
    for tag, hz in (("m", height * 0.50), ("t", height * 0.96)):
        b.add_cyl_between(f"{name}_{tag}", a + Vector((0, 0, hz)), c + Vector((0, 0, hz)), 0.012, 0.012, 6, mat, uv_weight=0.20)


def _add_sight_porthole(b: HeroSceneBuilder, name: str, center, radius: float, rot, mat_bezel, mat_cyan):
    """Bolted circular tank sight-glass porthole with cyan-teal frosted glazing."""
    b.add_cylinder(f"{name}_collar", center, radius + 0.036, radius + 0.028, 0.075, 16, mat_bezel, rot=rot, bevel=0.006, uv_weight=0.9)
    b.add_cylinder(f"{name}_glass", center, radius, radius, 0.095, 16, mat_cyan, rot=rot, bevel=0.003, uv_weight=1.8)


def build_hero_refinery():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_refinery_v2_")
    mats = create_bunker_materials(tmp_dir)

    # Oxidized industrial verdigris-teal pipes matching bld_refinery_turnaround.jpg
    teal_mat = mats["pipe"].copy()
    teal_mat.name = "Mat_Refinery_Teal_Pipe"
    bsdf_tp = next(n for n in teal_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_tp.inputs["Base Color"].default_value = (0.28, 0.44, 0.44, 1.0)
    bsdf_tp.inputs["Roughness"].default_value = 0.56
    bsdf_tp.inputs["Metallic"].default_value = 0.45
    mats["teal_pipe"] = teal_mat

    # Deep warm tungsten control-room window (avoids ACES cream blowout)
    win_mat = mats["lintel_light"].copy()
    win_mat.name = "Mat_Refinery_Amber_Window"
    bsdf_aw = next(n for n in win_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_aw.inputs["Base Color"].default_value = (0.88, 0.42, 0.08, 1.0)
    bsdf_aw.inputs["Emission Color"].default_value = (0.94, 0.44, 0.08, 1.0)
    bsdf_aw.inputs["Emission Strength"].default_value = 0.85
    mats["amber_win"] = win_mat

    # Frosted cool cyan-teal sight glass on horizontal tank porthole
    cyan_mat = mats["lintel_light"].copy()
    cyan_mat.name = "Mat_Refinery_Cyan_Sight"
    bsdf_cs = next(n for n in cyan_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_cs.inputs["Base Color"].default_value = (0.16, 0.56, 0.62, 1.0)
    bsdf_cs.inputs["Emission Color"].default_value = (0.20, 0.72, 0.78, 1.0)
    bsdf_cs.inputs["Emission Strength"].default_value = 0.70
    bsdf_cs.inputs["Roughness"].default_value = 0.24
    bsdf_cs.inputs["Metallic"].default_value = 0.22
    mats["cyan_sight"] = cyan_mat
    soot_bore = bpy.data.materials.new("Mat_Refinery_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02

    b = HeroSceneBuilder("bld_refinery")

    # ------------------------------------------------------------------
    # 1. Square Poured-Concrete Foundation Slab (Z = 0.00..0.14)
    # ------------------------------------------------------------------
    b.add_box("plinth_slab", (0.0, 0.0, 0.07), (4.00, 4.00, 0.14), mats["concrete"], bevel=0.024, uv_weight=2.4)

    # ------------------------------------------------------------------
    # 2. Front-Left Concrete Control Shack + Transformer Box
    # ------------------------------------------------------------------
    b.add_box("ctrl_shack_body", (-1.08, -1.20, 0.64), (1.08, 1.12, 1.00), mats["concrete"], bevel=0.020, uv_weight=1.8)
    b.add_box("ctrl_shack_cap", (-1.08, -1.20, 1.16), (1.16, 1.20, 0.08), mats["concrete"], bevel=0.014, uv_weight=1.3)
    _add_gridded_window(b, "ctrl_win", (-1.02, -1.73, 0.86), 0.54, 0.32, "-Y", mats["iron"], mats["amber_win"])
    # Front riveted steel pump/electrical unit below window (keeps window fully clear)
    b.add_box("ctrl_elec_box", (-1.08, -1.80, 0.33), (0.64, 0.26, 0.38), mats["steel"], bevel=0.012, uv_weight=1.1)
    b.add_box("ctrl_elec_cap", (-1.08, -1.80, 0.54), (0.68, 0.30, 0.040), mats["iron"], bevel=0.008, uv_weight=0.6)
    b.add_box("ctrl_elec_panel", (-1.08, -1.935, 0.33), (0.44, 0.03, 0.24), mats["pipe"], bevel=0.005, uv_weight=0.8)

    # ------------------------------------------------------------------
    # 3. Rear Concrete Utility / Pump Annex (+X proud pump bay & rear hatch)
    # ------------------------------------------------------------------
    b.add_box("rear_annex_body", (0.01, 1.22, 0.59), (3.30, 1.16, 0.90), mats["concrete"], bevel=0.020, uv_weight=2.1)
    b.add_box("rear_annex_cap", (0.01, 1.22, 1.06), (3.38, 1.24, 0.08), mats["concrete"], bevel=0.014, uv_weight=1.5)
    # Proud +X pump-house annex face (SIDE view: door + warm gridded window)
    b.add_box("east_pump_body", (1.22, 1.08, 0.58), (0.98, 1.16, 0.88), mats["concrete"], bevel=0.018, uv_weight=1.45)
    b.add_box("east_pump_cap", (1.22, 1.08, 1.04), (1.06, 1.24, 0.08), mats["concrete"], bevel=0.014, uv_weight=1.1)
    b.add_box("east_door_frame", (1.715, 0.80, 0.50), (0.06, 0.44, 0.72), mats["iron"], bevel=0.008, uv_weight=0.85)
    b.add_box("east_door_leaf", (1.732, 0.80, 0.50), (0.035, 0.34, 0.62), mats["steel"], bevel=0.006, uv_weight=0.95)
    _add_gridded_window(b, "east_win", (1.68, 1.25, 0.66), 0.38, 0.28, "+X", mats["iron"], mats["amber_win"])

    # Rear +Y recessed maintenance hatch & twin low steel U-pipes (BACK view)
    b.add_box("rear_hatch_frame", (0.36, 1.805, 0.46), (0.42, 0.05, 0.54), mats["iron"], bevel=0.008, uv_weight=0.8)
    b.add_box("rear_hatch_leaf", (0.36, 1.825, 0.46), (0.32, 0.03, 0.44), mats["pipe"], bevel=0.005, uv_weight=0.85)
    for k, px in enumerate((0.92, 1.18)):
        b.add_swept_pipe(
            f"rear_u_pipe_{k}",
            [(px, 1.82, 0.14), (px, 1.92, 0.28), (px, 1.92, 0.76), (px, 1.78, 0.76)],
            radius=0.048, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
            bend_radius=0.08, flanges=True, flange_every_bend=False, uv_weight=0.55,
        )

    # ------------------------------------------------------------------
    # 4. Twin Horizontal Riveted Fuel Storage Tanks + Teal Pipes + Sight Glass
    # ------------------------------------------------------------------
    tank_xs = (0.08, 1.16)
    tank_y0, tank_y1, tank_cz, tank_r, tank_dome = -1.26, 0.32, 0.64, 0.41, 0.30
    for idx, tx in enumerate(tank_xs):
        tag = "L" if idx == 0 else "R"
        _add_horizontal_capsule_tank_y(b, f"tank_{tag}", tx, tank_y0, tank_y1, tank_cz, tank_r, tank_dome, mats["steel"], mats["iron"])
        # Concrete saddle cradles supporting each tank
        for sy in (-0.98, 0.04):
            b.add_box(f"tank_{tag}_sad_{sy:.2f}", (tx, sy, 0.30), (0.76, 0.18, 0.32), mats["concrete"], bevel=0.012, uv_weight=0.85)
        # Top bolted manhole dome
        b.add_cylinder(f"tank_{tag}_dome", (tx, -0.46, tank_cz + tank_r + 0.05), 0.13, 0.11, 0.12, 14, mats["iron"], bevel=0.006, uv_weight=0.6)
        # Front oxidized verdigris-teal feed pipe dropping cleanly from front dome nose into concrete slab
        b.add_swept_pipe(
            f"tank_{tag}_teal_front",
            [(tx, tank_y0 - tank_dome + 0.04, tank_cz - 0.06), (tx, -1.78, tank_cz - 0.06), (tx, -1.78, 0.12)],
            radius=0.064, segs=12, mat=mats["teal_pipe"], flange_mat=mats["iron"],
            bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.85,
        )
        # Top teal crossover manifold arching rearward into the steel catwalk manifold
        b.add_swept_pipe(
            f"tank_{tag}_teal_top",
            [(tx, -0.06, tank_cz + tank_r - 0.02), (tx, -0.06, 1.38), (tx - 0.28, 0.36, 1.38), (tx - 0.28, 0.56, 1.68)],
            radius=0.056, segs=10, mat=mats["teal_pipe"], flange_mat=mats["iron"],
            bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.75,
        )

    # Top spoked valve handwheel on right tank + frosted cyan sight-glass portholes
    b.add_spoked_handwheel("tank_R_top_valve", (1.16, -0.46, tank_cz + tank_r + 0.24), radius=0.095, axis="Z",
                           mat_wheel=mats["iron"], mat_stem=mats["teal_pipe"], spokes=5, uv_weight=1.8)
    _add_sight_porthole(b, "tank_R_sight_side", (1.16 + tank_r - 0.01, -0.46, tank_cz), 0.135, (0.0, math.pi * 0.5, 0.0),
                        mats["teal_pipe"], mats["cyan_sight"])
    # Small horizontal transfer pump drum tucked beside rear-right tank base
    b.add_cylinder("aux_pump_drum", (1.54, 0.34, 0.28), 0.14, 0.14, 0.30, 14, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.008, uv_weight=0.75)

    # ------------------------------------------------------------------
    # 5. L-Shaped Elevated Steel Catwalk Scaffold (Z = 1.66..1.74)
    # ------------------------------------------------------------------
    cat_z = 1.70
    b.add_box("catwalk_rear_deck", (-0.02, 1.00, cat_z), (3.68, 1.64, 0.08), mats["iron"], bevel=0.010, uv_weight=2.2)
    b.add_box("catwalk_west_deck", (-1.15, -0.80, cat_z), (1.42, 1.96, 0.08), mats["iron"], bevel=0.010, uv_weight=1.8)
    # Perimeter steel edge fascia beams
    b.add_box("cat_beam_S_rear", (0.68, 0.22, cat_z - 0.09), (2.28, 0.09, 0.14), mats["steel"], bevel=0.006, uv_weight=0.9)
    b.add_box("cat_beam_S_west", (-1.15, -1.78, cat_z - 0.09), (1.42, 0.09, 0.14), mats["steel"], bevel=0.006, uv_weight=0.9)

    # Vertical steel support columns & diagonal 45° knee braces
    col_specs = [
        (-1.80, -1.76, 0.14), (-0.50, -1.76, 0.14),
        (-1.80, -0.60, 0.14), (-0.50, -0.60, 0.14),
        (-1.80,  0.36, 0.14), (-0.50,  0.22, 0.14),
        ( 0.56,  0.22, 0.14), ( 1.76,  0.36, 0.14),
        (-1.80,  1.76, 0.14), (-0.50,  1.76, 1.04),
        ( 0.56,  1.76, 1.04), ( 1.76,  1.76, 0.14),
    ]
    for ci, (cx, cy, z0) in enumerate(col_specs):
        b.add_box(f"cat_col_{ci}", (cx, cy, 0.5 * (z0 + cat_z - 0.04)), (0.105, 0.105, cat_z - 0.04 - z0), mats["iron"], bevel=0.008, uv_weight=0.65)
    # Prominent knee braces along visible front/side/back bays
    brace_specs = [
        ((-1.80, -1.76, 1.24), (-1.42, -1.76, 1.66)),
        ((-0.50, -1.76, 1.24), (-0.88, -1.76, 1.66)),
        ((-0.50,  0.22, 1.22), (-0.12,  0.22, 1.66)),
        (( 0.56,  0.22, 1.22), ( 0.94,  0.22, 1.66)),
        (( 1.76,  0.36, 1.22), ( 1.38,  0.36, 1.66)),
        ((-1.80, -1.76, 1.24), (-1.80, -1.38, 1.66)),
        ((-1.80,  1.76, 1.24), (-1.80,  1.38, 1.66)),
        (( 1.76,  0.36, 1.24), ( 1.76,  0.72, 1.66)),
        (( 1.76,  1.76, 1.24), ( 1.76,  1.38, 1.66)),
        ((-1.80,  1.76, 1.24), (-1.42,  1.76, 1.66)),
        (( 1.76,  1.76, 1.24), ( 1.38,  1.76, 1.66)),
    ]
    for bi, (p0, p1) in enumerate(brace_specs):
        b.add_cyl_between(f"cat_brace_{bi}", p0, p1, 0.028, 0.028, 6, mats["iron"], uv_weight=0.22)

    # Symmetrical standardized Cold Crank Y=0.880m 12-bolt pipe sockets (-X Crude Intake / +X Diesel Export)
    # -X Crude Intake Manifold + Riser + Saddle Pier + 12-bolt Socket (outer face X=-2.080m)
    b.add_box("manifold_L_box", (-1.44, 0.00, 0.72), (0.48, 0.50, 1.16), mats["steel"], bevel=0.016, uv_weight=1.15)
    b.add_swept_pipe(
        "riser_socket_L",
        [(-1.42, 0.00, 1.28), (-1.42, 0.00, 1.68)],
        radius=0.120, segs=12, mat=mats["pipe"], flange_mat=mats["iron"],
        flanges=True, flange_every_bend=False, uv_weight=0.65,
    )
    b.add_swept_pipe(
        "manifold_L_feed",
        [(-1.22, 0.00, 0.64), (-0.30, 0.00, 0.64)],
        radius=0.115, segs=12, mat=mats["pipe"], flange_mat=mats["iron"],
        flanges=True, flange_every_bend=False, uv_weight=0.70,
    )
    b.add_trapezoid("pier_socket_L", (-1.86, 0.00, 0.41), (0.28, 0.32), (0.22, 0.26), 0.54, mats["iron"], shift_top_xy=(0.02, 0.0), bevel=0.014, uv_weight=0.85)
    b.add_standard_pipe_socket("pipe_socket_L", (-1.660, 0.00, 0.880), (-1.0, 0.0, 0.0), 0.420, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)

    # +X Diesel Export Manifold + Riser + Saddle Pier + 12-bolt Socket (outer face X=+2.080m)
    b.add_box("manifold_R_box", (1.50, 0.00, 0.88), (0.36, 0.46, 0.56), mats["steel"], bevel=0.016, uv_weight=0.95)
    b.add_swept_pipe(
        "riser_socket_R",
        [(1.48, 0.00, 1.14), (1.48, 0.00, 1.68)],
        radius=0.105, segs=12, mat=mats["pipe"], flange_mat=mats["iron"],
        flanges=True, flange_every_bend=False, uv_weight=0.55,
    )
    b.add_trapezoid("pier_socket_R", (1.86, 0.00, 0.41), (0.28, 0.32), (0.22, 0.26), 0.54, mats["iron"], shift_top_xy=(-0.02, 0.0), bevel=0.014, uv_weight=0.85)
    b.add_standard_pipe_socket("pipe_socket_R", (1.660, 0.00, 0.880), (1.0, 0.0, 0.0), 0.420, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)

    # Continuous tubular double-rail guardrails around entire L-shaped catwalk perimeter
    rz = cat_z + 0.04
    _add_rail_run(b, "cr_S_west", (-1.82, -1.78), (-0.48, -1.78), rz, 0.30, mats["iron"])
    _add_rail_run(b, "cr_E_wing", (-0.48, -1.78), (-0.48, 0.22), rz, 0.30, mats["iron"])
    _add_rail_run(b, "cr_S_rear", (-0.48, 0.22), (1.78, 0.22), rz, 0.30, mats["iron"])
    _add_rail_run(b, "cr_E_rear", (1.78, 0.22), (1.78, 1.78), rz, 0.30, mats["iron"])
    _add_rail_run(b, "cr_N_rear", (1.78, 1.78), (-1.82, 1.78), rz, 0.30, mats["iron"])
    _add_rail_run(b, "cr_W_all", (-1.82, 1.78), (-1.82, -1.78), rz, 0.30, mats["iron"])

    # ------------------------------------------------------------------
    # 6. Three Iconic Riveted Distillation Towers + Ladders + U-Arch Pipes
    # ------------------------------------------------------------------
    # Tower 1: Tall Central Primary Distillation Column
    t1_x, t1_y = -0.34, 0.72
    _add_distillation_tower(
        b, "tower_main", t1_x, t1_y, 0.14, 3.84, 0.43, 0.34,
        mats["steel"], mats["iron"], mats["pipe"],
        walkway_z=3.54, walkway_r_out=0.63,
        band_zs=(2.18, 2.74, 3.24, 3.74),
    )
    b.add_cage_ladder("tower_main_ladder", (t1_x + 0.44, t1_y - 0.24, 1.74), 1.84, 0.18, (0.88, -0.48, 0.0), mats["iron"], rung_step=0.22, cage_start_h=0.46, uv_weight=0.35)
    # Thick overhead U-arch vapor pipe from Tower 1 crown arching left into Tower 2 side
    b.add_swept_pipe(
        "pipe_t1_arch",
        [(t1_x, t1_y, 4.20), (t1_x, t1_y, 4.54), (-1.04, 0.72, 4.54), (-1.04, 0.72, 1.70)],
        radius=0.095, segs=12, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.18, flanges=True, flange_every_bend=True, uv_weight=1.3,
    )

    # Tower 2: Medium Front-Left Distillation Column
    t2_x, t2_y = -1.24, -0.58
    _add_distillation_tower(
        b, "tower_left", t2_x, t2_y, 1.74, 3.28, 0.34, 0.27,
        mats["steel"], mats["iron"], mats["pipe"],
        walkway_z=3.08, walkway_r_out=0.50,
        band_zs=(2.20, 2.66, 3.18),
    )
    b.add_swept_pipe(
        "pipe_t2_arch",
        [(t2_x, t2_y, 3.57), (t2_x, t2_y, 3.92), (-1.78, -0.58, 3.92), (-1.78, -0.58, 1.70)],
        radius=0.078, segs=12, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.16, flanges=True, flange_every_bend=True, uv_weight=1.05,
    )
    # Outer-left feed pipe dropping from catwalk corner cleanly to slab
    b.add_swept_pipe(
        "pipe_west_drop",
        [(-1.72, -1.52, 1.70), (-1.94, -1.52, 1.70), (-1.94, -1.52, 0.12)],
        radius=0.072, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.11, flanges=True, flange_every_bend=False, uv_weight=0.75,
    )
    # Horizontal crossover pipe linking Tower 2 <-> Tower 1
    b.add_swept_pipe(
        "pipe_t2_to_t1",
        [(t2_x + 0.32, t2_y + 0.18, 2.44), (-0.72, 0.38, 2.44), (t1_x - 0.38, t1_y - 0.12, 2.44)],
        radius=0.068, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.12, flanges=True, flange_every_bend=False, uv_weight=0.75,
    )

    # Tower 3: Shorter Rear-Right Condenser Column w/ Front Hatch + Handwheel
    t3_x, t3_y = 0.96, 0.62
    _add_distillation_tower(
        b, "tower_right", t3_x, t3_y, 1.74, 2.86, 0.38, 0.29,
        mats["steel"], mats["iron"], mats["pipe"],
        band_zs=(2.18, 2.66),
    )
    b.add_cylinder("t3_front_hatch", (t3_x, t3_y - 0.38, 2.38), 0.14, 0.13, 0.08, 14, mats["iron"],
                   rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.006, uv_weight=0.6)
    b.add_spoked_handwheel("t3_front_valve", (t3_x, t3_y - 0.45, 2.38), radius=0.085, axis="-Y",
                           mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=5, uv_weight=1.6)
    # Twin thick overhead U-arch crossover pipes on Tower 3
    b.add_swept_pipe(
        "pipe_t3_left_arch",
        [(t3_x - 0.12, t3_y + 0.24, 3.12), (t3_x - 0.12, t3_y + 0.24, 3.48), (0.34, 0.88, 3.48), (0.34, 0.88, 2.68), (t1_x + 0.40, t1_y + 0.16, 2.68)],
        radius=0.072, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.14, flanges=True, flange_every_bend=False, uv_weight=0.95,
    )
    b.add_swept_pipe(
        "pipe_t3_right_arch",
        [(t3_x + 0.12, t3_y + 0.04, 3.12), (t3_x + 0.12, t3_y + 0.04, 3.44), (1.68, 0.66, 3.44), (1.68, 0.66, 1.70)],
        radius=0.074, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.14, flanges=True, flange_every_bend=False, uv_weight=0.95,
    )

    # ------------------------------------------------------------------
    # 7. Two Rear Vertical Heat-Exchanger Drums (+Y Face, BACK View)
    # ------------------------------------------------------------------
    for di, dx in enumerate((-0.24, -1.04)):
        _add_distillation_tower(
            b, f"rear_drum_{di}", dx, 1.66, 0.14, 1.62, 0.21, 0.16,
            mats["steel"], mats["iron"], mats["pipe"], segs=16,
            band_zs=(0.68, 1.24),
        )
        b.add_swept_pipe(
            f"rear_drum_pipe_{di}",
            [(dx, 1.66, 1.80), (dx, 1.66, 2.18), (dx, 1.12, 2.18), (dx, 1.12, 1.74)],
            radius=0.056, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
            bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.65,
        )
    # Far rear-right vertical vapor drop pipe outside annex (+X, +Y rear corner — clears east_win!)
    b.add_swept_pipe(
        "pipe_east_rear_drop",
        [(1.76, 1.72, 1.70), (1.92, 1.72, 1.70), (1.92, 1.72, 0.12)],
        radius=0.068, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.7,
    )

    # ------------------------------------------------------------------
    # 8. Subtle Ground-Hugging Perimeter Snow Aprons
    # ------------------------------------------------------------------
    for k, (sx, sy, sz_xy) in enumerate([
        (-1.62, -1.86, (0.64, 0.24)),
        ( 1.56, -1.86, (0.68, 0.24)),
        ( 1.86, -0.56, (0.24, 0.88)),
        (-1.86,  0.34, (0.24, 0.84)),
        (-1.42,  1.86, (0.76, 0.24)),
        ( 1.44,  1.86, (0.72, 0.24)),
    ]):
        b.add_contoured_snow_pad(f"base_apron_{k}", (sx, sy, 0.008), sz_xy, 0.032, mats["snow"],
                                 seed=310 + k * 19, uv_weight=0.45, round_corners=True)

    out_glb = b.finalize_and_bake(
        stem="bld_refinery",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.72,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_refinery()
