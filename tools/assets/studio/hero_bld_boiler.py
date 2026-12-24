#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #1: District Diesel Boiler (`bld_boiler`).

Matches docs/assets/bld_boiler/01_concept_alone.jpg and 03_turnaround_angles.jpg:
  - 2-tier stepped brutalist poured-concrete buttresses (lower 0.36m footing wrapping
    front & side + upper 0.96m sloped pylon w/ recessed vertical slot) + contoured snow
    blankets + perimeter snow apron (zero egg puffs!)
  - Wide segmental-arch deep-recessed firebox (0.26m cavity) w/ painted multi-tongue
    FireUV flames, glowing coal-bed floor, 9 crisp wrought-iron vertical grate bars,
    curved snow lip, and 4 overhanging concrete front treads w/ warm hearth spill
  - Massive arched riveted gunmetal drum w/ 5 raised ribs, double-row rivets,
    4 longitudinal riveted lap-seam straps, and curved-top front armored nameplate
  - Sleek sloped-side top clerestory louver hood (7 dark steel slats/flank) + curved
    drum-hugging maintenance ladder + grated rear-right deck w/ delicate railings
  - Twin gunmetal-soot tapered smokestacks on solid louver-vented pedestals, 4 visible
    struts per rain cap, X-cross-bracing, twin full-height ladders
  - Weathered oxidized crimson 5-spoke valve w/ bolted bonnet + secondary lower shutoff
    valve, ribbed mid-right louvered auxiliary housing, twin upright enamel gauges,
    and complete anchored flanged piping on both sides

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_boiler.py
"""

import math
import os
import sys
import tempfile
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_boiler_materials, reset_scene


def build_hero_boiler():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_boiler_v2_")
    mats = create_boiler_materials(tmp_dir)
    soot_bore = bpy.data.materials.new("Mat_Boiler_SootBore")
    soot_bore.use_nodes = True
    _bsdf_b = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    _bsdf_b.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    _bsdf_b.inputs["Roughness"].default_value = 0.96
    _bsdf_b.inputs["Metallic"].default_value = 0.02
    b = HeroSceneBuilder("bld_boiler")

    # ------------------------------------------------------------------
    # 1. Grounded Foundation Plinth & 4 Overhanging-Lip Front Treads
    # ------------------------------------------------------------------
    b.add_box("plinth_main", (0.0, 0.08, 0.07), (3.00, 3.34, 0.14), mats["concrete"], bevel=0.022, uv_weight=0.95)
    for i in range(4):
        sy = -1.56 - i * 0.14
        sz_top = 0.25 - i * 0.06
        m_step = mats["steps_warm"] if i <= 2 else mats["concrete"]
        # Solid riser block + slightly overhanging concrete tread lip!
        b.add_box(f"stair_riser_{i}", (0.0, sy + 0.015, sz_top * 0.5), (1.06, 0.135, sz_top), m_step, bevel=0.008, uv_weight=1.1)
        b.add_box(f"stair_lip_{i}", (0.0, sy - 0.01, sz_top - 0.018), (1.10, 0.165, 0.036), m_step, bevel=0.006, uv_weight=1.2)
    for sx in (-1.0, 1.0):
        b.add_trapezoid(
            f"stair_cheek_{'L' if sx < 0 else 'R'}",
            (sx * 0.60, -1.78, 0.135),
            (0.14, 0.58), (0.12, 0.22), 0.27,
            mats["steps_warm"], shift_top_xy=(0.0, 0.16), bevel=0.014, uv_weight=1.2,
        )

    # ------------------------------------------------------------------
    # 2. Horizontal Arched Riveted Gunmetal Boiler Drum + Seam Straps
    # ------------------------------------------------------------------
    base_z = 0.12
    wall_h = 0.50
    arch_r = 1.16
    drum_w = 2.32
    drum_y_c = 0.02
    drum_len = 2.86  # Y: [-1.41, +1.45]

    b.add_arched_vault("drum_body", drum_y_c, drum_len, base_z, drum_w, wall_h, arch_r, segs=28, mat=mats["steel"], uv_weight=1.35)
    b.add_arched_vault("front_bulkhead", -1.41, 0.06, base_z + 0.02, drum_w - 0.14, wall_h, arch_r - 0.08, segs=28, mat=mats["steel"], uv_weight=1.55)
    b.add_arched_vault("rear_bulkhead", 1.45, 0.06, base_z + 0.02, drum_w - 0.14, wall_h, arch_r - 0.08, segs=28, mat=mats["steel"], uv_weight=1.25)

    # Curved-top riveted armored front nameplate above the firebox arch
    b.add_segmental_arch_vault(
        "front_nameplate", -1.452, 0.048, 0.99, 0.88, 0.22, 0.095, segs=14,
        mat=mats["pipe"], bevel=0.010, uv_weight=2.2,
    )
    for rx in (-0.36, -0.22, -0.07, 0.07, 0.22, 0.36):
        b.add_cylinder(f"np_rb_{rx:.2f}", (rx, -1.478, 1.03), 0.013, 0.013, 0.018, 6, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.20)
        b_top = 1.21 + math.sin(((rx + 0.44) / 0.88) * math.pi) * 0.085
        b.add_cylinder(f"np_rt_{rx:.2f}", (rx, -1.478, b_top), 0.013, 0.013, 0.018, 6, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.20)

    # 5 Raised flanged circumferential arch ribs w/ dense double-row rivets
    for idx, ry in enumerate((-1.38, -0.68, 0.02, 0.72, 1.42)):
        b.add_arch_rib(
            f"arch_rib_{idx}", ry, 0.105, base_z, wall_h,
            r_inner=arch_r - 0.02, r_outer=arch_r + 0.056, segs=26,
            mat=mats["pipe"], add_rivets=True, rivet_mat=mats["iron"], double_row=True,
        )

    # 4 Longitudinal raised riveted steel seam lap-straps along drum flanks
    for side, ang in (("L_low", 150.0), ("L_high", 122.0), ("R_high", 58.0), ("R_low", 30.0)):
        b.add_drum_seam_strap(
            f"seam_strap_{side}", -1.36, 1.40, ang, base_z, wall_h, arch_r,
            width=0.075, thick=0.022, mat=mats["pipe"], rivet_mat=mats["iron"],
        )

    # Thin contoured wind-packed snow blankets hugging drum shoulders
    b.add_contoured_snow_pad("drum_snow_L1", (-0.66, -0.34, 1.54), (0.34, 0.56), 0.030, mats["snow"], seed=11, rot_z=0.14, arch_drop=0.06)
    b.add_contoured_snow_pad("drum_snow_L2", (-0.70, 0.44, 1.50), (0.28, 0.42), 0.026, mats["snow"], seed=13, rot_z=-0.10, arch_drop=0.05)
    b.add_contoured_snow_pad("drum_snow_R1", (0.66, -0.44, 1.52), (0.26, 0.38), 0.024, mats["snow"], seed=17, rot_z=-0.12, arch_drop=0.05)

    # ------------------------------------------------------------------
    # 3. Wide Segmental-Arch Deep-Recessed Firebox + 9 Grate Bars
    # ------------------------------------------------------------------
    # Heavy projecting hollow cast-iron portal hood (real 0.28m recessed cavity!)
    b.add_segmental_arch_vault(
        "firebox_portal", -1.56, 0.28, 0.22, 1.12, 0.48, 0.16, segs=18,
        mat=mats["iron"], bevel=0.016, uv_weight=1.7, hollow_thick=0.11,
    )
    # Recessed dark steel inner lip trim around mouth
    b.add_segmental_arch_vault(
        "firebox_hood_trim", -1.68, 0.06, 0.22, 1.18, 0.50, 0.175, segs=18,
        mat=mats["pipe"], bevel=0.010, uv_weight=1.6, hollow_thick=0.085,
    )
    # Deep back flame wall (FireUV multi-tongue molten diesel flame painting!)
    b.add_firebox_backdrop("firebox_flame_wall", -1.44, 0.25, 0.90, 0.44, 0.135, segs=16, mat=mats["firebox"], uv_weight=3.4)
    # Glowing coal-bed floor + dark iron threshold sill
    b.add_box("firebox_coal_floor", (0.0, -1.54, 0.255), (0.90, 0.22, 0.03), mats["coal_bed"], bevel=0.0, uv_weight=1.8)
    b.add_box("firebox_sill", (0.0, -1.66, 0.245), (1.16, 0.14, 0.052), mats["iron"], bevel=0.010, uv_weight=1.3)
    # 9 Crisp thin dark wrought-iron vertical grate bars proud of the flames
    for i in range(9):
        gx = -0.36 + i * 0.09
        t_arch = max(0.0, min(1.0, (gx + 0.45) / 0.90))
        bar_top = 0.69 + math.sin(t_arch * math.pi) * 0.125
        bar_h = max(0.38, bar_top - 0.255)
        b.add_box(f"grate_bar_{i}", (gx, -1.665, 0.255 + bar_h * 0.5), (0.025, 0.032, bar_h), mats["iron"], bevel=0.003, uv_weight=0.55)
    # Curved thin snow cap hugging firebox arched hood brow
    b.add_contoured_snow_pad("firebox_snow", (0.0, -1.56, 0.90), (0.86, 0.20), 0.030, mats["snow"], seed=23, arch_drop=0.085)

    # Flanking front-lower curved diesel intake pipes anchored into front base & bulkhead
    for sx in (-1.0, 1.0):
        b.add_swept_pipe(
            f"front_intake_{'L' if sx < 0 else 'R'}",
            [(sx * 0.72, -1.60, 0.14), (sx * 0.72, -1.60, 0.50), (sx * 0.60, -1.42, 0.64)],
            radius=0.072, segs=12, mat=mats["pipe"], flange_mat=mats["iron"],
            bend_radius=0.14, flanges=True, flange_every_bend=False, uv_weight=1.2,
        )

    # ------------------------------------------------------------------
    # 4. Front Instrumentation (Upright Analog Gauge + Relief Medallion)
    # ------------------------------------------------------------------
    b.add_pressure_gauge("gauge_front", (-0.64, -1.45, 1.16), 0.118, (0.0, -1.0, 0.0), mats["brass"], mats["gauge_dial"], uv_weight=4.2)
    b.add_cylinder("relief_badge_ring", (0.64, -1.45, 1.16), 0.114, 0.114, 0.056, 18, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.006, uv_weight=1.5)
    b.add_cylinder("relief_badge_core", (0.64, -1.478, 1.16), 0.070, 0.070, 0.030, 14, mats["pipe"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=1.2)
    for a_deg in (0, 120, 240):
        a = math.radians(a_deg)
        b.add_box(f"badge_bar_{a_deg}", (0.64 + math.cos(a) * 0.04, -1.488, 1.16 + math.sin(a) * 0.04), (0.022, 0.020, 0.092), mats["iron"], rot=(0.0, a + math.pi * 0.5, 0.0), bevel=0.003, uv_weight=0.5)

    # ------------------------------------------------------------------
    # 5. 2-Tier Stepped Brutalist Concrete Buttresses + Perimeter Snow
    # ------------------------------------------------------------------
    buttresses = [
        ("butt_FL", -1.24, -1.22, (0.64, 0.86), (0.36, 0.44), 0.96, (0.11, 0.14), -1.0, -1.0),
        ("butt_FR",  1.24, -1.22, (0.64, 0.86), (0.36, 0.44), 0.96, (-0.11, 0.14), 1.0, -1.0),
        ("butt_BL", -1.24,  1.24, (0.64, 0.84), (0.36, 0.46), 0.96, (0.11, -0.14), -1.0, 1.0),
        ("butt_BR",  1.24,  1.24, (0.64, 0.84), (0.36, 0.46), 0.96, (-0.11, -0.14), 1.0, 1.0),
    ]
    for name, bx, by, bot_xy, top_xy, h, shift_xy, sx, sy_dir in buttresses:
        # Upper sloped pylon
        b.add_trapezoid(name, (bx, by, h * 0.5), bot_xy, top_xy, h, mats["concrete"], shift_top_xy=shift_xy, bevel=0.022, uv_weight=1.25)
        # Recessed vertical architectural rib/pilaster strip on front/back face
        b.add_box(f"{name}_rib", (bx + sx * 0.06, by + sy_dir * 0.34, 0.48), (0.14, 0.08, 0.62), mats["concrete"], bevel=0.010, uv_weight=0.9)
        # Tier-1 lower stepped footing wrapping BOTH front and outer side faces (h = 0.36m)
        b.add_trapezoid(
            f"{name}_step_wrap",
            (bx + sx * 0.18, by + sy_dir * 0.16, 0.18),
            (0.62, 0.92), (0.48, 0.72), 0.36,
            mats["concrete"], shift_top_xy=(-sx * 0.06, -sy_dir * 0.06), bevel=0.018, uv_weight=1.1,
        )
        # Contoured snow blankets hugging BOTH flat ledge tiers cleanly!
        b.add_contoured_snow_pad(
            f"{name}_snow_top", (bx + shift_xy[0], by + shift_xy[1], h + 0.005),
            (top_xy[0] * 0.92, top_xy[1] * 0.92), 0.036, mats["snow"], seed=abs(int(bx * 31 + by * 17)),
        )
        b.add_contoured_snow_pad(
            f"{name}_snow_step", (bx + sx * 0.24, by + sy_dir * 0.24, 0.365),
            (0.42, 0.52), 0.030, mats["snow"], seed=abs(int(bx * 53 + by * 11)),
        )
        # Tight feathered elliptical snow drift hugging corner base cleanly (no paper squares!)
        b.add_contoured_snow_pad(
            f"{name}_apron", (bx + sx * 0.26, by + sy_dir * 0.24, 0.01),
            (0.56, 0.48), 0.058, mats["snow"], seed=abs(int(bx * 47 - by * 29)),
            rot_z=0.35 * sx * sy_dir, round_corners=True,
        )

    # Symmetrical concrete pipe-support piers cradling the standardized Y=0.880m flank sockets
    b.add_trapezoid("pier_mid_L", (-1.46, 0.00, 0.34), (0.44, 0.44), (0.34, 0.36), 0.68, mats["concrete"], shift_top_xy=(0.04, 0.0), bevel=0.018, uv_weight=1.15)
    b.add_trapezoid("pier_mid_R", (1.46, 0.00, 0.34), (0.44, 0.44), (0.34, 0.36), 0.68, mats["concrete"], shift_top_xy=(-0.04, 0.0), bevel=0.018, uv_weight=1.15)

    # ------------------------------------------------------------------
    # 6. Sloped-Side Top Clerestory Louver Hood + Curved Drum Ladder
    # ------------------------------------------------------------------
    b.add_sloped_hood("top_louver_hood", (0.0, -0.05, 1.90), (1.06, 1.24), (0.86, 1.06), 0.42, mats["steel"], bevel=0.018, uv_weight=1.55)
    b.add_box("top_louver_cap", (0.0, -0.05, 2.13), (0.90, 1.10, 0.045), mats["steel"], bevel=0.010, uv_weight=1.2)
    b.add_louver_panel("top_louver_R", (0.49, -0.05, 1.90), 0.96, 0.28, 7, (1.0, 0.0, 0.0), mats["iron"], mats["pipe"], uv_weight=2.4)
    b.add_louver_panel("top_louver_L", (-0.49, -0.05, 1.90), 0.96, 0.28, 7, (-1.0, 0.0, 0.0), mats["iron"], mats["pipe"], uv_weight=2.4)

    # Left rear short safety guardrail peeking above drum curve
    for lx in (-0.72, -0.44, -0.18):
        b.add_cyl_between(f"top_rail_post_L_{lx:.2f}", (lx, 0.94, 1.56), (lx, 0.94, 1.96), 0.014, 0.014, 6, mats["iron"], uv_weight=0.35)
    b.add_cyl_between("top_rail_bar_L1", (-0.72, 0.94, 1.95), (-0.18, 0.94, 1.95), 0.015, 0.015, 6, mats["iron"], uv_weight=0.35)
    b.add_cyl_between("top_rail_bar_L2", (-0.72, 0.94, 1.78), (-0.18, 0.94, 1.78), 0.012, 0.012, 6, mats["iron"], uv_weight=0.35)

    # Right rear grated maintenance deck + delicate tubular railings + CURVED flank ladder!
    b.add_box("plat_deck_R", (0.64, 0.94, 1.76), (0.58, 0.56, 0.048), mats["iron"], bevel=0.008, uv_weight=0.9)
    for px, py in ((0.36, 0.68), (0.92, 0.68), (0.36, 1.20), (0.92, 1.20)):
        b.add_cyl_between(f"plat_leg_{px:.2f}_{py:.2f}", (px, py, 1.38), (px, py, 1.76), 0.016, 0.016, 6, mats["iron"], uv_weight=0.35)
        b.add_cyl_between(f"plat_post_{px:.2f}_{py:.2f}", (px, py, 1.76), (px, py, 2.08), 0.013, 0.013, 6, mats["iron"], uv_weight=0.35)
    for hz in (1.92, 2.07):
        b.add_cyl_between(f"plat_rf_{hz:.2f}", (0.36, 0.68, hz), (0.92, 0.68, hz), 0.012, 0.012, 6, mats["iron"], uv_weight=0.35)
        b.add_cyl_between(f"plat_rb_{hz:.2f}", (0.36, 1.20, hz), (0.92, 1.20, hz), 0.012, 0.012, 6, mats["iron"], uv_weight=0.35)
        b.add_cyl_between(f"plat_rr_{hz:.2f}", (0.92, 0.68, hz), (0.92, 1.20, hz), 0.012, 0.012, 6, mats["iron"], uv_weight=0.35)
    b.add_curved_drum_ladder("flank_ladder_R", 0.94, 0.30, base_z, wall_h, arch_r, 8.0, 56.0, 7, mats["iron"], uv_weight=0.45)

    # ------------------------------------------------------------------
    # 7. Twin Gunmetal-Soot Tapered Rear Smokestacks (4 struts/cap!)
    # ------------------------------------------------------------------
    for side, sx in (("L", -0.45), ("R", 0.45)):
        b.add_box(f"stack_ped_{side}", (sx, 1.62, 0.28), (0.58, 0.56, 0.56), mats["concrete"], bevel=0.022, uv_weight=1.15)
        b.add_box(f"stack_ped_cap_{side}", (sx, 1.62, 0.58), (0.64, 0.62, 0.07), mats["iron"], bevel=0.012, uv_weight=0.9)
        b.add_louver_panel(f"stack_ped_vent_{side}", (sx, 1.905, 0.26), 0.34, 0.24, 4, (0.0, 1.0, 0.0), mats["iron"], mats["pipe"], uv_weight=1.8)
        b.add_cylinder(f"stack_shaft_{side}", (sx, 1.62, 1.68), 0.225, 0.145, 2.16, 26, mats["stack"], uv_weight=1.35)
        for fz, fr in ((0.64, 0.245), (1.30, 0.215), (1.98, 0.188), (2.68, 0.168)):
            b.add_cylinder(f"stack_ring_{side}_{fz:.2f}", (sx, 1.62, fz), fr, fr, 0.055, 26, mats["iron"], bevel=0.008, uv_weight=0.6)
        b.add_cylinder(f"stack_lip_{side}", (sx, 1.62, 2.75), 0.150, 0.185, 0.06, 26, mats["iron"], uv_weight=0.6)
        for k in range(4):
            ang = math.radians(45 + k * 90)
            p_bot = (sx + math.cos(ang) * 0.145, 1.62 + math.sin(ang) * 0.145, 2.73)
            p_top = (sx + math.cos(ang) * 0.160, 1.62 + math.sin(ang) * 0.160, 2.91)
            b.add_cyl_between(f"stack_strut_{side}_{k}", p_bot, p_top, 0.017, 0.015, 6, mats["iron"], uv_weight=0.3)
        b.add_cylinder(f"stack_cap_{side}", (sx, 1.62, 2.96), 0.225, 0.085, 0.13, 26, mats["iron"], bevel=0.006, uv_weight=0.9)
        b.add_ladder(f"stack_ladder_{side}", (sx, 1.89, 0.58), 2.10, 0.24, (0.0, 1.0, 0.0), mats["iron"], rung_step=0.20, uv_weight=0.45)

    b.add_cyl_between("stack_brace_bot", (-0.45, 1.62, 1.56), (0.45, 1.62, 1.56), 0.022, 0.022, 8, mats["iron"], uv_weight=0.35)
    b.add_cyl_between("stack_brace_top", (-0.45, 1.62, 2.26), (0.45, 1.62, 2.26), 0.022, 0.022, 8, mats["iron"], uv_weight=0.35)
    b.add_cyl_between("stack_brace_x1", (-0.45, 1.62, 1.56), (0.45, 1.62, 2.26), 0.016, 0.016, 6, mats["iron"], uv_weight=0.3)
    b.add_cyl_between("stack_brace_x2", (0.45, 1.62, 1.56), (-0.45, 1.62, 2.26), 0.016, 0.016, 6, mats["iron"], uv_weight=0.3)

    # ------------------------------------------------------------------
    # 8. Anchored External Flanged Piping + Hero Valve & Auxiliary Box
    # ------------------------------------------------------------------
    # LEFT (-X) twin arched overhead elbows anchored cleanly into collector & buttresses
    b.add_swept_pipe(
        "pipe_L_high_front",
        [(-0.74, -0.78, 1.54), (-0.74, -0.78, 1.98), (-1.28, -0.78, 1.98), (-1.28, -0.78, 0.54), (-1.12, -0.78, 0.54)],
        radius=0.088, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.14, uv_weight=1.0,
    )
    b.add_swept_pipe(
        "pipe_L_high_mid",
        [(-0.84, -0.34, 1.48), (-0.84, -0.34, 1.88), (-1.34, -0.34, 1.88), (-1.34, -0.34, 0.42), (-1.14, -0.34, 0.42)],
        radius=0.080, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.13, uv_weight=1.0,
    )
    b.add_swept_pipe(
        "pipe_L_front_breather",
        [(-0.56, -1.08, 1.60), (-0.56, -1.08, 1.82), (-0.28, -1.08, 1.82), (-0.28, -1.08, 1.68)],
        radius=0.072, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=1.0,
    )
    b.add_swept_pipe(
        "pipe_L_collector",
        [(-1.26, -1.16, 0.54), (-1.36, -0.34, 0.54), (-1.36, 1.22, 0.54), (-1.10, 1.22, 0.54)],
        radius=0.078, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.12, uv_weight=0.95,
    )
    b.add_box("aux_box_L", (-1.42, 0.60, 0.34), (0.48, 0.64, 0.56), mats["steel"], bevel=0.022, uv_weight=1.2)
    b.add_louver_panel("aux_louver_L", (-1.665, 0.60, 0.34), 0.44, 0.36, 5, (-1.0, 0.0, 0.0), mats["iron"], mats["pipe"], uv_weight=2.0)
    # Standardized Cold Crank ground-level 12-bolt pipe socket (-X mating face at X=-1.800, Y=0.000, Z=0.880)
    b.add_standard_pipe_socket("pipe_socket_L", (-1.10, 0.00, 0.880), (-1.0, 0.0, 0.0), 0.700, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)

    # RIGHT (+X) hero feed pipe + weathered oxidized crimson 5-spoke handwheel + secondary shutoff!
    b.add_swept_pipe(
        "pipe_R_valve_drop",
        [(1.34, -0.78, 0.08), (1.34, -0.78, 1.16), (0.98, -0.78, 1.16)],
        radius=0.095, segs=14, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.14, uv_weight=1.2,
    )
    b.add_spoked_handwheel("valve_red_hero", (1.55, -0.78, 0.62), radius=0.19, axis="X", mat_wheel=mats["red_valve"], mat_stem=mats["iron"], spokes=5, uv_weight=3.0)
    # Secondary small lower shutoff/drain valve right below the hero wheel
    b.add_spoked_handwheel("valve_drain_small", (1.49, -0.78, 0.28), radius=0.095, axis="X", mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=4, uv_weight=1.6)
    b.add_pressure_gauge("gauge_side_R", (1.17, -0.44, 1.32), 0.108, (1.0, 0.0, 0.0), mats["brass"], mats["gauge_dial"], uv_weight=4.2)
    b.add_cyl_between("gauge_side_stem", (1.04, -0.44, 1.32), (1.16, -0.44, 1.32), 0.022, 0.022, 8, mats["iron"], uv_weight=0.4)

    # Mid-right ribbed beveled louvered auxiliary junction box w/ bolted skirt flange (cleared back for +X socket!)
    b.add_box("aux_box_R_skirt", (1.42, 0.62, 0.11), (0.62, 0.74, 0.08), mats["iron"], bevel=0.010, uv_weight=0.8)
    b.add_box("aux_box_R", (1.42, 0.62, 0.41), (0.56, 0.68, 0.60), mats["steel"], bevel=0.024, uv_weight=1.35)
    b.add_box("aux_box_R_cap", (1.42, 0.62, 0.74), (0.62, 0.74, 0.055), mats["pipe"], bevel=0.014, uv_weight=1.2)
    for ry in (0.32, 0.92):
        b.add_box(f"aux_rib_R_{ry:.2f}", (1.70, ry, 0.41), (0.045, 0.055, 0.54), mats["pipe"], bevel=0.008, uv_weight=0.8)
    b.add_louver_panel("aux_louver_R", (1.705, 0.62, 0.41), 0.44, 0.40, 6, (1.0, 0.0, 0.0), mats["iron"], mats["pipe"], uv_weight=2.4)
    b.add_contoured_snow_pad("aux_box_R_snow", (1.42, 0.62, 0.772), (0.36, 0.48), 0.024, mats["snow"], seed=83)
    for by in (0.44, 0.76):
        b.add_swept_pipe(
            f"aux_breather_R_{by:.2f}",
            [(1.42, by, 0.74), (1.42, by, 1.02), (1.08, by, 1.02)],
            radius=0.062, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.95,
        )

    # Standardized Cold Crank ground-level 12-bolt pipe socket (+X mating face at X=+1.800, Y=0.000, Z=0.880)
    b.add_standard_pipe_socket("pipe_socket_R", (1.10, 0.00, 0.880), (1.0, 0.0, 0.0), 0.700, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)

    # Main overhead sweeping flanged manifold teeing straight up out of the +X socket barrel
    b.add_swept_pipe(
        "pipe_R_overhead_main",
        [(1.38, 0.00, 1.06), (1.38, 0.00, 1.32), (1.38, 1.46, 1.32), (0.94, 1.46, 1.32)],
        radius=0.092, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.14, uv_weight=1.1,
    )
    b.add_swept_pipe(
        "pipe_R_low_tie",
        [(1.34, -0.78, 0.34), (1.34, 0.24, 0.34)],
        radius=0.072, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], flanges=True, flange_every_bend=False, uv_weight=0.9,
    )
    b.add_swept_pipe(
        "pipe_R_mid_tie",
        [(1.14, 0.34, 0.56), (1.34, 0.34, 0.56), (1.34, 0.54, 0.56)],
        radius=0.070, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.9,
    )

    # Rear lower horizontal cross-manifold linking both smokestacks & outer elbows
    b.add_swept_pipe(
        "pipe_rear_cross",
        [(-1.24, 1.48, 0.82), (1.24, 1.48, 0.82)],
        radius=0.095, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], flanges=True, uv_weight=1.0,
    )
    for side, sx in (("L", -0.45), ("R", 0.45)):
        b.add_cyl_between(f"stack_flue_in_{side}", (sx, 1.38, 0.82), (sx, 1.62, 0.82), 0.14, 0.14, 14, mats["iron"], uv_weight=0.7)

    # Bake 3K Albedo (JPEG Q90), 1K Tangent Normal, 1K ORM, 1K Emission -> crisp & <= 8 MB!
    out_glb = b.finalize_and_bake(
        stem="bld_boiler",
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
    build_hero_boiler()
