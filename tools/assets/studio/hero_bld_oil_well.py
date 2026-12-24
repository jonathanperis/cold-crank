#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #3: Oil Well (`bld_oil_well`).

Matches docs/concepts/assets/bld_oil_well_turnaround.jpg & 01_concept_alone.jpg:
  - Battered poured-concrete pedestal plinth (Y=-1.86..+0.72, Z=0.00..1.00) w/ recessed
    front access steps, 8 sloped concrete buttresses, beveled deck cap & tubular handrails
  - Front flanged wellhead stuffing box, stub valve, polished rod, bridle & carrier bar
  - Open-lattice riveted steel Samson-post A-frame tower (3 tiers + X-bracing) w/ upper
    railed crow's-nest deck and side safety-cage ladder
  - Tilted riveted I-beam walking beam, warm amber center beacon, sculpted arched horsehead
  - Rear gearbox housing, twin spoked cast-iron bull gears, counterweight fan sectors,
    secondary drive pulley & twin angled pitman arms up to equalizer yoke
  - Rear armored diesel motor house w/ chamfered roof lid, recessed rear maintenance door,
    right-side warm amber viewing slit, upright brass enamel pressure gauge, flanged crude
    collector manifold + twin oxidized crimson spoked shutoff valves, and rear-right
    tapered smokestack w/ 4-strut conical rain cap

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_oil_well.py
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


def _add_horsehead(b: HeroSceneBuilder, mat_steel, mat_iron, mat_pipe, pivot_y: float = -0.34, pivot_z: float = 2.86, tilt_rad: float = 0.09):
    """Sculpted heavy curved riveted pumpjack horsehead arc attached to front of walking beam."""
    # Horsehead center roughly at front beam tip
    y_back = -1.16
    y_nose_top = -1.32
    y_nose_mid = -1.46
    y_nose_bot = -1.28
    z_top = 3.36
    z_mid = 2.86
    z_bot = 2.34

    # Curved front profile sampled cleanly across 10 segments
    segs = 10
    bm = bmesh.new()
    half_w = 0.145
    front_pts = []
    back_pts = []
    for i in range(segs + 1):
        t = i / float(segs)
        # Quadratic Bezier front face bowing forward strongly around mid-height
        mt = 1.0 - t
        fy = mt * mt * y_nose_top + 2.0 * mt * t * (y_nose_mid - 0.10) + t * t * y_nose_bot
        fz = mt * mt * z_top + 2.0 * mt * t * z_mid + t * t * z_bot
        # Inner trailing spine curves neatly back toward beam tip near top
        by = y_back + (0.04 if t < 0.25 else 0.14 * (t - 0.25))
        bz = z_top - 0.06 - (z_top - z_bot - 0.12) * t
        front_pts.append((fy, fz))
        back_pts.append((by, bz))

    # Build thick side-closed curved shell
    v_fl, v_fr, v_bl, v_br = [], [], [], []
    for (fy, fz), (by, bz) in zip(front_pts, back_pts):
        v_fl.append(bm.verts.new((-half_w, fy, fz)))
        v_fr.append(bm.verts.new((half_w, fy, fz)))
        v_bl.append(bm.verts.new((-half_w * 0.88, by, bz)))
        v_br.append(bm.verts.new((half_w * 0.88, by, bz)))
    for i in range(segs):
        bm.faces.new((v_fl[i], v_fr[i], v_fr[i + 1], v_fl[i + 1]))
        bm.faces.new((v_br[i], v_bl[i], v_bl[i + 1], v_br[i + 1]))
        bm.faces.new((v_bl[i], v_fl[i], v_fl[i + 1], v_bl[i + 1]))
        bm.faces.new((v_fr[i], v_br[i], v_br[i + 1], v_fr[i + 1]))
    bm.faces.new((v_bl[0], v_br[0], v_fr[0], v_fl[0]))
    bm.faces.new((v_fl[-1], v_fr[-1], v_br[-1], v_bl[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.012, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm("horsehead_body", bm, mat_steel, smooth_angle_deg=38.0, uv_weight=1.7)

    # Raised side cheek flange rims & rivet bosses
    for sx in (-1.0, 1.0):
        for i in (1, 3, 5, 7, 9):
            fy, fz = front_pts[i]
            by, bz = back_pts[i]
            b.add_cylinder(
                f"hh_riv_{'L' if sx < 0 else 'R'}_{i}",
                (sx * (half_w + 0.008), 0.55 * fy + 0.45 * by, 0.55 * fz + 0.45 * bz),
                0.015, 0.015, 0.020, 6, mat_iron, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.18,
            )
    # Cross-brace ribs connecting rear spine to beam tip
    for rz in (2.68, 3.06):
        b.add_box(f"hh_rib_{rz:.2f}", (0.0, -1.10, rz), (0.28, 0.14, 0.065), mat_iron, bevel=0.008, uv_weight=0.7)
    # Top nose flange strip
    b.add_box("hh_front_lip", (0.0, -1.36, 3.30), (0.32, 0.09, 0.05), mat_pipe, bevel=0.008, uv_weight=0.6)


def _add_bull_gear(b: HeroSceneBuilder, name: str, cx: float, cy: float, cz: float, radius: float, mat_rim, mat_hub):
    """True continuous closed-ring spoked cast-iron bull-gear wheel with counterweight fan sector."""
    segs = 24
    bm = bmesh.new()
    ht = 0.032
    r_in = radius * 0.76
    r_out = radius
    v_il, v_ir, v_ol, v_or = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * (i / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        v_il.append(bm.verts.new((cx - ht, cy + ca * r_in, cz + sa * r_in)))
        v_ir.append(bm.verts.new((cx + ht, cy + ca * r_in, cz + sa * r_in)))
        v_ol.append(bm.verts.new((cx - ht, cy + ca * r_out, cz + sa * r_out)))
        v_or.append(bm.verts.new((cx + ht, cy + ca * r_out, cz + sa * r_out)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((v_il[i], v_ol[i], v_ol[ni], v_il[ni]))
        bm.faces.new((v_or[i], v_ir[i], v_ir[ni], v_or[ni]))
        bm.faces.new((v_ol[i], v_or[i], v_or[ni], v_ol[ni]))
        bm.faces.new((v_ir[i], v_il[i], v_il[ni], v_ir[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    # 6 spokes
    for k in range(6):
        a = math.radians(k * 60.0)
        p0 = Vector((cx, cy, cz))
        p1 = Vector((cx, cy + math.cos(a) * r_in * 1.04, cz + math.sin(a) * r_in * 1.04))
        d = p1 - p0
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.018, radius2=0.018, depth=d.length,
                              matrix=Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4())
    b._finish_bm(f"{name}_rim", bm, mat_rim, smooth_angle_deg=42.0, uv_weight=0.9)
    b.add_cylinder(f"{name}_hub", (cx, cy, cz), radius * 0.24, radius * 0.24, ht * 2.0 + 0.04, 14, mat_hub, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.6)

    # Heavy riveted fan counterweight slab mounted to lower-rear quadrant of crank
    bm_cw = bmesh.new()
    cw_r0 = radius * 0.30
    cw_r1 = radius * 1.24
    cw_t = 0.082
    a_start, a_end = math.radians(190.0), math.radians(268.0)
    cw_segs = 6
    v_in_l, v_in_r, v_out_l, v_out_r = [], [], [], []
    for i in range(cw_segs + 1):
        a = a_start + (a_end - a_start) * (i / float(cw_segs))
        ca, sa = math.cos(a), math.sin(a)
        v_in_l.append(bm_cw.verts.new((cx - cw_t * 0.5, cy + ca * cw_r0, cz + sa * cw_r0)))
        v_in_r.append(bm_cw.verts.new((cx + cw_t * 0.5, cy + ca * cw_r0, cz + sa * cw_r0)))
        v_out_l.append(bm_cw.verts.new((cx - cw_t * 0.5, cy + ca * cw_r1, cz + sa * cw_r1)))
        v_out_r.append(bm_cw.verts.new((cx + cw_t * 0.5, cy + ca * cw_r1, cz + sa * cw_r1)))
    for i in range(cw_segs):
        bm_cw.faces.new((v_in_l[i], v_out_l[i], v_out_l[i + 1], v_in_l[i + 1]))
        bm_cw.faces.new((v_out_r[i], v_in_r[i], v_in_r[i + 1], v_out_r[i + 1]))
        bm_cw.faces.new((v_out_l[i], v_out_r[i], v_out_r[i + 1], v_out_l[i + 1]))
        bm_cw.faces.new((v_in_r[i], v_in_l[i], v_in_l[i + 1], v_in_r[i + 1]))
    bm_cw.faces.new((v_in_l[0], v_in_r[0], v_out_r[0], v_out_l[0]))
    bm_cw.faces.new((v_out_l[-1], v_out_r[-1], v_in_r[-1], v_in_l[-1]))
    bmesh.ops.recalc_face_normals(bm_cw, faces=bm_cw.faces)
    bmesh.ops.bevel(bm_cw, geom=list(bm_cw.edges), offset=0.010, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(f"{name}_cw", bm_cw, mat_hub, smooth_angle_deg=35.0, uv_weight=1.1)


def build_hero_oil_well():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_oil_well_v2_")
    mats = create_bunker_materials(tmp_dir)
    # Deeper molten amber slit/beacon (prevents pale cream ACES blowout)
    slit_mat = mats["lintel_light"].copy()
    slit_mat.name = "Mat_OilWell_Amber_Slit"
    bsdf_sl = next(n for n in slit_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sl.inputs["Base Color"].default_value = (0.90, 0.42, 0.08, 1.0)
    bsdf_sl.inputs["Emission Color"].default_value = (0.95, 0.44, 0.08, 1.0)
    bsdf_sl.inputs["Emission Strength"].default_value = 0.85
    mats["amber_slit"] = slit_mat
    soot_bore = bpy.data.materials.new("Mat_OilWell_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    b = HeroSceneBuilder("bld_oil_well")

    # ------------------------------------------------------------------
    # 1. Battered Poured-Concrete Pedestal Plinth + Stairs + 8 Buttresses
    # ------------------------------------------------------------------
    b.add_trapezoid("plinth_body", (0.0, -0.58, 0.46), (2.10, 2.58), (1.88, 2.36), 0.92, mats["concrete"], bevel=0.022, uv_weight=1.5)
    b.add_box("plinth_cap", (0.0, -0.58, 0.96), (1.92, 2.40, 0.08), mats["concrete"], bevel=0.016, uv_weight=1.4)

    # Proud front access steps (-Y face, clearly stepped outside battered pedestal face!)
    for i in range(4):
        sy = -1.94 + i * 0.095
        sz = 0.14 + i * 0.23
        b.add_box(f"ped_step_{i}", (0.0, sy, sz * 0.5), (0.50, 0.16, sz), mats["concrete"], bevel=0.010, uv_weight=0.85)

    # 8 Sloped concrete buttresses framing the pedestal (2 front stair flanks, 2 front corners, 2 mid, 2 rear flanks)
    butt_specs = [
        ("butt_FL_in", -0.36, -1.76, (0.18, 0.34), (0.13, 0.18), (0.0, 0.07)),
        ("butt_FR_in",  0.36, -1.76, (0.18, 0.34), (0.13, 0.18), (0.0, 0.07)),
        ("butt_FL_out", -0.94, -1.70, (0.28, 0.38), (0.18, 0.22), (0.08, 0.08)),
        ("butt_FR_out",  0.94, -1.70, (0.28, 0.38), (0.18, 0.22), (-0.08, 0.08)),
        ("butt_ML", -1.04, -0.78, (0.34, 0.28), (0.19, 0.20), (0.08, 0.0)),
        ("butt_MR",  1.04, -0.78, (0.34, 0.28), (0.19, 0.20), (-0.08, 0.0)),
        ("butt_RL", -1.04,  0.39, (0.30, 0.22), (0.18, 0.16), (0.06, 0.0)),
        ("butt_RR",  1.04,  0.39, (0.30, 0.22), (0.18, 0.16), (-0.06, 0.0)),
    ]
    for bname, bx, by, bot_xy, top_xy, sh_xy in butt_specs:
        b.add_trapezoid(bname, (bx, by, 0.49), bot_xy, top_xy, 0.98, mats["concrete"], shift_top_xy=sh_xy, bevel=0.018, uv_weight=1.15)

    # Symmetrical standardized Cold Crank Y=0.880m 12-bolt pipe sockets on -X / +X pedestal bays
    b.add_trapezoid("pier_socket_L", (-1.09, 0.00, 0.34), (0.30, 0.40), (0.24, 0.34), 0.68, mats["concrete"], shift_top_xy=(0.02, 0.0), bevel=0.016, uv_weight=1.0)
    b.add_trapezoid("pier_socket_R", ( 1.09, 0.00, 0.34), (0.30, 0.40), (0.24, 0.34), 0.68, mats["concrete"], shift_top_xy=(-0.02, 0.0), bevel=0.016, uv_weight=1.0)
    b.add_standard_pipe_socket("pipe_socket_L", (-0.900, 0.00, 0.880), (-1.0, 0.0, 0.0), 0.380, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)
    b.add_standard_pipe_socket("pipe_socket_R", ( 0.900, 0.00, 0.880), ( 1.0, 0.0, 0.0), 0.380, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)

    # Slender tubular steel perimeter handrails on pedestal deck (open at front stair gap & rear motor house)
    rail_segments = [
        ((-0.88, -1.68), (-0.28, -1.68)),
        ((0.28, -1.68), (0.88, -1.68)),
        ((-0.88, -1.68), (-0.88, 0.56)),
        ((0.88, -1.68), (0.88, 0.56)),
    ]
    for idx, ((x0, y0), (x1, y1)) in enumerate(rail_segments):
        p0, p1 = Vector((x0, y0, 1.00)), Vector((x1, y1, 1.00))
        seg_len = (p1 - p0).length
        n_posts = max(2, int(seg_len / 0.52) + 1)
        for pi in range(n_posts):
            t = pi / float(n_posts - 1)
            pp = p0.lerp(p1, t)
            b.add_cyl_between(f"pr_post_{idx}_{pi}", pp, pp + Vector((0, 0, 0.20)), 0.012, 0.012, 6, mats["iron"], uv_weight=0.22)
        for hz in (0.10, 0.19):
            b.add_cyl_between(f"pr_bar_{idx}_{hz:.2f}", p0 + Vector((0, 0, hz)), p1 + Vector((0, 0, hz)), 0.011, 0.011, 6, mats["iron"], uv_weight=0.22)

    # ------------------------------------------------------------------
    # 2. Front Wellhead Stuffing Box & Bridle Rod (X=0, Y=-1.30)
    # ------------------------------------------------------------------
    b.add_box("wellhead_plate", (0.0, -1.30, 1.03), (0.48, 0.48, 0.06), mats["iron"], bevel=0.008, uv_weight=0.9)
    b.add_cylinder("wellhead_flange_b", (0.0, -1.30, 1.12), 0.14, 0.14, 0.12, 16, mats["pipe"], bevel=0.006, uv_weight=0.75)
    b.add_cylinder("wellhead_spool", (0.0, -1.30, 1.28), 0.09, 0.085, 0.22, 14, mats["iron"], uv_weight=0.7)
    b.add_cylinder("wellhead_collar", (0.0, -1.30, 1.38), 0.125, 0.115, 0.055, 16, mats["pipe"], bevel=0.005, uv_weight=0.6)
    b.add_cyl_between("wellhead_stub", (0.0, -1.30, 1.16), (0.24, -1.30, 1.16), 0.042, 0.042, 10, mats["pipe"], uv_weight=0.45)
    b.add_cyl_between("bridle_rod", (0.0, -1.30, 1.38), (0.0, -1.30, 2.38), 0.022, 0.022, 8, mats["iron"], uv_weight=0.38)
    b.add_box("bridle_bar", (0.0, -1.30, 1.94), (0.14, 0.09, 0.05), mats["pipe"], bevel=0.006, uv_weight=0.45)
    for sx in (-0.05, 0.05):
        b.add_cyl_between(f"bridle_cable_{sx:.2f}", (sx, -1.30, 1.94), (sx, -1.30, 2.48), 0.008, 0.008, 6, mats["iron"], uv_weight=0.18)

    # ------------------------------------------------------------------
    # 3. Open-Lattice Riveted Steel Samson-Post A-Frame Tower
    # ------------------------------------------------------------------
    tx, ty = 0.0, -0.34
    z_levels = [1.04, 1.56, 2.08, 2.58]
    hx_list = [0.46, 0.39, 0.32, 0.25]
    hy_list = [0.42, 0.36, 0.29, 0.23]

    # Heavy steel base sill frame anchored onto concrete pedestal
    b.add_box("tower_sill", (tx, ty, 1.04), (1.02, 0.94, 0.08), mats["iron"], bevel=0.010, uv_weight=1.15)
    corners_lvl = []
    for z, hx, hy in zip(z_levels, hx_list, hy_list):
        corners_lvl.append([
            Vector((tx - hx, ty - hy, z)),
            Vector((tx + hx, ty - hy, z)),
            Vector((tx + hx, ty + hy, z)),
            Vector((tx - hx, ty + hy, z)),
        ])
    # 4 tapered main corner legs
    for c_idx in range(4):
        b.add_cyl_between(f"tw_leg_{c_idx}", corners_lvl[0][c_idx], corners_lvl[-1][c_idx], 0.046, 0.036, 8, mats["iron"], uv_weight=0.7)
    # 3 tiers of horizontal girts + crisp X-cross-bracing on all 4 faces
    for tier in range(len(z_levels) - 1):
        c0 = corners_lvl[tier]
        c1 = corners_lvl[tier + 1]
        for face in range(4):
            nf = (face + 1) % 4
            b.add_cyl_between(f"tw_girt_{tier}_{face}", c1[face], c1[nf], 0.028, 0.028, 6, mats["pipe"], uv_weight=0.35)
            b.add_cyl_between(f"tw_xb1_{tier}_{face}", c0[face], c1[nf], 0.020, 0.020, 6, mats["steel"], uv_weight=0.28)
            b.add_cyl_between(f"tw_xb2_{tier}_{face}", c0[nf], c1[face], 0.020, 0.020, 6, mats["steel"], uv_weight=0.28)

    # Upper crow's-nest maintenance deck & railings
    b.add_box("tower_top_deck", (tx, ty, 2.58), (0.68, 0.62, 0.055), mats["iron"], bevel=0.008, uv_weight=0.95)
    for px in (-0.32, 0.32):
        for py in (-0.29, 0.29):
            b.add_cyl_between(f"cd_post_{px:.2f}_{py:.2f}", (tx + px, ty + py, 2.60), (tx + px, ty + py, 2.78), 0.012, 0.012, 6, mats["iron"], uv_weight=0.22)
    b.add_cyl_between("cd_rail_L", (tx - 0.32, ty - 0.29, 2.77), (tx - 0.32, ty + 0.29, 2.77), 0.011, 0.011, 6, mats["iron"], uv_weight=0.2)
    b.add_cyl_between("cd_rail_R", (tx + 0.32, ty - 0.29, 2.77), (tx + 0.32, ty + 0.29, 2.77), 0.011, 0.011, 6, mats["iron"], uv_weight=0.2)

    # Side safety-cage ladder flush on -X face of Samson-post tower w/ solid hoops & tie brackets
    b.add_ladder("tower_ladder", (tx - 0.44, ty + 0.06, 1.02), 1.62, 0.22, (-1.0, 0.0, 0.0), mats["iron"], rung_step=0.20, uv_weight=0.40)
    for hz in (1.48, 1.88, 2.28, 2.60):
        # Solid semicircular safety hoop wrapping cleanly back into ladder rails
        pts = [Vector((tx - 0.44 - math.cos(math.radians(a)) * 0.17, ty + 0.06 + math.sin(math.radians(a)) * 0.16, hz)) for a in range(-88, 92, 30)]
        for j in range(len(pts) - 1):
            b.add_cyl_between(f"tw_hoop_{hz:.2f}_{j}", pts[j], pts[j + 1], 0.013, 0.013, 6, mats["iron"], uv_weight=0.18)
    for ang_deg in (-48, 0, 48):
        ang = math.radians(ang_deg)
        sx = tx - 0.44 - math.cos(ang) * 0.17
        sy = ty + 0.06 + math.sin(ang) * 0.16
        b.add_cyl_between(f"tw_spine_{ang_deg}", (sx, sy, 1.48), (sx, sy, 2.60), 0.012, 0.012, 6, mats["iron"], uv_weight=0.20)
    for tz, hx_t in ((1.04, 0.46), (1.56, 0.39), (2.08, 0.32), (2.58, 0.25)):
        for dy in (-0.05, 0.17):
            b.add_cyl_between(f"tw_lad_br_{tz:.2f}_{dy:.2f}", (tx - 0.44, ty + dy, tz), (tx - hx_t, ty + dy, tz), 0.015, 0.015, 6, mats["iron"], uv_weight=0.2)

    # ------------------------------------------------------------------
    # 4. Walking Beam, Arched Horsehead & Center Amber Beacon
    # ------------------------------------------------------------------
    b.add_box("saddle_block", (tx, ty, 2.72), (0.38, 0.32, 0.24), mats["iron"], bevel=0.014, uv_weight=0.9)
    b.add_cylinder("saddle_pin", (tx, ty, 2.86), 0.075, 0.075, 0.44, 14, mats["pipe"], rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.6)

    # Heavy riveted I-beam walking beam (gentle nose-up pump tilt matching concept!)
    tilt = math.radians(-5.0)  # tilts -Y nose slightly up, +Y tail slightly down
    b.add_box("beam_web", (tx, -0.22, 2.94), (0.14, 2.04, 0.20), mats["steel"], rot=(tilt, 0.0, 0.0), bevel=0.008, uv_weight=1.35)
    b.add_box("beam_fl_top", (tx, -0.22, 3.05), (0.28, 2.08, 0.048), mats["pipe"], rot=(tilt, 0.0, 0.0), bevel=0.008, uv_weight=1.15)
    b.add_box("beam_fl_bot", (tx, -0.22, 2.83), (0.28, 2.08, 0.048), mats["pipe"], rot=(tilt, 0.0, 0.0), bevel=0.008, uv_weight=1.15)
    # Center warning beacon atop walking-beam pivot inside miniature cage
    b.add_cylinder("beacon_base", (tx, ty, 3.08), 0.055, 0.048, 0.06, 12, mats["iron"], uv_weight=0.4)
    b.add_cylinder("beacon_bulb", (tx, ty, 3.16), 0.036, 0.032, 0.11, 12, mats["amber_slit"], uv_weight=0.9)
    b.add_cylinder("beacon_cap", (tx, ty, 3.23), 0.052, 0.025, 0.03, 12, mats["iron"], uv_weight=0.35)

    # Heavy arched riveted horsehead on front beam nose
    _add_horsehead(b, mats["steel"], mats["iron"], mats["pipe"])

    # ------------------------------------------------------------------
    # 5. Rear Crank Counterweights, Bull Gears & Pitman Arms
    # ------------------------------------------------------------------
    b.add_box("gearbox_housing", (0.0, 0.56, 1.24), (0.48, 0.58, 0.44), mats["iron"], bevel=0.014, uv_weight=1.1)
    for sx in (-1.0, 1.0):
        tag = "L" if sx < 0 else "R"
        _add_bull_gear(b, f"bull_gear_{tag}", sx * 0.25, 0.58, 1.56, 0.26, mats["pipe"], mats["steel"])
        # Pitman arm connecting wrist pin cleanly up to rear walking-beam equalizer yoke
        b.add_cyl_between(f"pitman_arm_{tag}", (sx * 0.27, 0.68, 1.58), (sx * 0.18, 0.72, 2.74), 0.034, 0.028, 8, mats["iron"], uv_weight=0.55)
    b.add_cylinder("equalizer_pin", (0.0, 0.72, 2.74), 0.048, 0.048, 0.46, 12, mats["pipe"], rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45)
    b.add_cylinder("drive_pulley", (0.0, 0.96, 1.44), 0.15, 0.15, 0.26, 16, mats["steel"], rot=(0.0, math.pi * 0.5, 0.0), bevel=0.008, uv_weight=0.8)

    # ------------------------------------------------------------------
    # 6. Rear Armored Diesel Motor House, Viewing Slit, Gauge, Valves & Stack
    # ------------------------------------------------------------------
    b.add_box("motor_skirt", (0.0, 1.18, 0.07), (1.56, 1.20, 0.14), mats["concrete"], bevel=0.016, uv_weight=1.2)
    b.add_box("motor_body", (0.0, 1.18, 0.64), (1.46, 1.12, 1.04), mats["steel"], bevel=0.024, uv_weight=1.8)
    b.add_sloped_hood("motor_roof", (0.0, 1.18, 1.22), (1.44, 1.08), (1.16, 0.84), 0.18, mats["pipe"], bevel=0.016, uv_weight=1.45)
    # Corner stiffening ribs
    for sx in (-0.70, 0.70):
        for sy in (0.64, 1.72):
            b.add_box(f"mh_rib_{sx:.2f}_{sy:.2f}", (sx, sy, 0.64), (0.08, 0.08, 1.02), mats["iron"], bevel=0.008, uv_weight=0.6)

    # Recessed bolted rear maintenance door (+Y face) with X-relief brace
    b.add_box("rear_door_frame", (0.0, 1.745, 0.58), (0.62, 0.06, 0.76), mats["iron"], bevel=0.010, uv_weight=1.15)
    b.add_box("rear_door_leaf", (0.0, 1.765, 0.58), (0.50, 0.04, 0.64), mats["pipe"], bevel=0.008, uv_weight=1.35)
    b.add_box("rear_door_x1", (0.0, 1.786, 0.58), (0.04, 0.022, 0.56), mats["steel"], rot=(0.0, 0.68, 0.0), uv_weight=0.35)
    b.add_box("rear_door_x2", (0.0, 1.786, 0.58), (0.04, 0.022, 0.56), mats["steel"], rot=(0.0, -0.68, 0.0), uv_weight=0.35)

    # Right flank (+X): warm amber viewing slit & unobstructed upright antique brass enamel gauge
    b.add_box("mh_slit_frame", (0.735, 1.12, 0.86), (0.06, 0.64, 0.22), mats["iron"], bevel=0.008, uv_weight=1.1)
    b.add_box("mh_slit_glow", (0.752, 1.12, 0.86), (0.035, 0.54, 0.12), mats["amber_slit"], bevel=0.004, uv_weight=1.9)
    b.add_pressure_gauge("motor_gauge", (0.76, 1.24, 0.56), 0.088, (1.0, 0.0, 0.0), mats["brass"], mats["gauge_dial"], uv_weight=4.2)

    # Rear-right capped exhaust smokestack (+X, +Y corner)
    st_x, st_y = 0.58, 1.62
    b.add_box("mh_stack_ped", (st_x, st_y, 0.22), (0.34, 0.34, 0.44), mats["iron"], bevel=0.014, uv_weight=0.8)
    b.add_cylinder("mh_stack_shaft", (st_x, st_y, 1.24), 0.145, 0.105, 1.64, 20, mats["stack"], uv_weight=1.35)
    for fz, fr in ((0.52, 0.158), (1.06, 0.140), (1.58, 0.126), (2.02, 0.118)):
        b.add_cylinder(f"mh_stack_ring_{fz:.2f}", (st_x, st_y, fz), fr, fr, 0.042, 20, mats["iron"], bevel=0.006, uv_weight=0.45)
    for k in range(4):
        ang = math.radians(45 + k * 90)
        p_bot = (st_x + math.cos(ang) * 0.102, st_y + math.sin(ang) * 0.102, 2.04)
        p_top = (st_x + math.cos(ang) * 0.115, st_y + math.sin(ang) * 0.115, 2.18)
        b.add_cyl_between(f"mh_stack_strut_{k}", p_bot, p_top, 0.014, 0.012, 6, mats["iron"], uv_weight=0.25)
    b.add_cylinder("mh_stack_cap", (st_x, st_y, 2.22), 0.175, 0.055, 0.10, 20, mats["iron"], bevel=0.005, uv_weight=0.8)
    b.add_swept_pipe(
        "mh_stack_elbow",
        [(st_x + 0.14, st_y - 0.02, 0.62), (st_x + 0.24, st_y - 0.02, 0.62), (st_x + 0.24, st_y, 0.62), (st_x, st_y, 0.62)],
        radius=0.070, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.09, flanges=True, flange_every_bend=False, uv_weight=0.85,
    )

    # Flanged crude-oil collector pipe & twin oxidized crimson spoked shutoff valves
    b.add_swept_pipe(
        "pipe_crude_side",
        [(0.86, 0.56, 0.24), (0.86, 1.84, 0.24), (1.16, 1.84, 0.24)],
        radius=0.078, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.11, uv_weight=1.1,
    )
    b.add_swept_pipe(
        "pipe_crude_rear_drop",
        [(0.86, 1.84, 0.56), (0.86, 1.84, 0.24)],
        radius=0.068, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], flanges=True, flange_every_bend=False, uv_weight=0.8,
    )
    b.add_swept_pipe(
        "pipe_rear_left_tie",
        [(-0.76, 1.48, 0.24), (-0.76, 1.72, 0.24), (-0.42, 1.72, 0.24)],
        radius=0.065, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.09, flanges=True, flange_every_bend=False, uv_weight=0.8,
    )
    b.add_spoked_handwheel("valve_red_side", (0.99, 1.16, 0.34), radius=0.135, axis="X", mat_wheel=mats["red_valve"], mat_stem=mats["iron"], spokes=5, uv_weight=2.8)
    b.add_spoked_handwheel("valve_red_rear", (1.20, 1.84, 0.24), radius=0.105, axis="X", mat_wheel=mats["red_valve"], mat_stem=mats["iron"], spokes=5, uv_weight=2.4)

    # ------------------------------------------------------------------
    # 7. Tight Ground-Hugging Perimeter Snow Aprons (zero oval bulges!)
    # ------------------------------------------------------------------
    for k, (sx, sy, sz_xy, rz) in enumerate([
        (-0.98, -1.26, (0.20, 0.62), 0.0),
        ( 0.98, -1.26, (0.20, 0.62), 0.0),
        (-0.98, -0.44, (0.20, 0.34), 0.0),
        ( 0.98, -0.44, (0.20, 0.34), 0.0),
        (-0.68, -1.78, (0.40, 0.20), 0.0),
        ( 0.68, -1.78, (0.40, 0.20), 0.0),
    ]):
        b.add_contoured_snow_pad(f"base_apron_{k}", (sx, sy, 0.008), sz_xy, 0.036, mats["snow"], seed=200 + k * 17, rot_z=rz, uv_weight=0.45, round_corners=True)

    out_glb = b.finalize_and_bake(
        stem="bld_oil_well",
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
    build_hero_oil_well()
