#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #44: Halftrack Turret (`part_halftrack_turret`).

Matches docs/concepts/assets/part_halftrack_turret_turnaround.jpg 1:1.
Orientation invariant (SimBridgeNode.cs ARTICULATED_GLB_MAP[2], mounted on veh_halftrack Y=0.88m, offset=-0.34m, scale=0.78):
  - +X = TRUE FRONT (armored mantlet, corrugated recoil sleeve, autocannon barrel, slotted muzzle brake)
  - -X = TRUE BACK (rear bolted ammo/stowage box with raised X-emboss & diagonal gussets)
  - -Y = RIGHT flank (commander circular cupola hatch with pale-cyan vision slits; viewer's LEFT in FRONT)
  - +Y = LEFT flank (front-left beveled periscope optic housing; viewer's RIGHT in FRONT)
  - +Z = UP (toothed race ring grounded strictly at Z=0.000, centered at X=0, Y=0)
Target bounds: X ~ [-0.71, +1.77], Y ~ [-0.53, +0.53], Z ~ [0.000, 0.61] (legacy [-0.690,0,-0.536]..[1.790,0.560,0.534]).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_part_halftrack_turret.py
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


def _add_oct_hull(b: HeroSceneBuilder, name: str, z0: float, z1: float,
                  bot_pts, top_pts, mat, uv_weight: float = 2.6):
    bm = bmesh.new()
    vb = [bm.verts.new((x, y, z0)) for x, y in bot_pts]
    vt = [bm.verts.new((x, y, z1)) for x, y in top_pts]
    n = len(vb)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_weight)


def _add_gear_ring(b: HeroSceneBuilder, name: str, z0: float, z1: float, r_base: float, r_tip: float,
                   n_teeth: int, mat, uv_weight: float = 0.55):
    bm = bmesh.new()
    h = z1 - z0
    zc = (z0 + z1) * 0.5
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=32,
        radius1=r_base, radius2=r_base, depth=h, matrix=Matrix.Translation((0.0, 0.0, zc)),
    )
    tooth_h = r_tip - r_base
    tooth_w = (2.0 * math.pi * r_base / n_teeth) * 0.48
    for i in range(n_teeth):
        ang = (2.0 * math.pi * i) / n_teeth
        m = (
            Matrix.Translation((0.0, 0.0, zc))
            @ Matrix.Rotation(ang, 4, "Z")
            @ Matrix.Translation((r_base + tooth_h * 0.40, 0.0, 0.0))
            @ Matrix.Diagonal((tooth_h * 1.18, tooth_w, h * 0.94, 1.0))
        )
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=24.0, uv_weight=uv_weight)


def _add_rivet_row(b: HeroSceneBuilder, name: str, pts, mat, r: float = 0.011):
    bm = bmesh.new()
    for p in pts:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(Vector(p)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=0.04)


def _add_hollow_muzzle_brake(b: HeroSceneBuilder, x0: float, x1: float, cz: float,
                             r_out: float, r_in: float, mat_ext, mat_bore):
    """Slotted rectangular/cylindrical muzzle brake with solid recessed soot-black inner bore."""
    # Rear collar
    b.add_cyl_between("mz_collar", Vector((x0, 0.0, cz)), Vector((x0 + 0.040, 0.0, cz)),
                      r_out * 0.92, r_out, 14, mat_ext, uv_weight=0.08)
    # Outer annular ring at front & rear leaving side vent recesses dark
    bm = bmesh.new()
    n = 14
    xa, xb = x0 + 0.040, x1
    vo0, vo1, vi0, vi1 = [], [], [], []
    for i in range(n):
        a = (2.0 * math.pi * i) / n
        cy, sz = math.cos(a), math.sin(a)
        vo0.append(bm.verts.new((xa, cy * r_out, cz + sz * r_out)))
        vo1.append(bm.verts.new((xb, cy * r_out, cz + sz * r_out)))
        vi0.append(bm.verts.new((xa, cy * r_in, cz + sz * r_in)))
        vi1.append(bm.verts.new((xb, cy * r_in, cz + sz * r_in)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo0[i], vo1[i], vo1[j], vo0[j]))
        bm.faces.new((vo1[i], vi1[i], vi1[j], vo1[j]))
        bm.faces.new((vo0[j], vi0[j], vi0[i], vo0[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("mz_body", bm, mat_ext, smooth_angle_deg=26.0, uv_weight=0.14)

    # Dark inner bore cylinder (offset -2mm radially from mouth lip to prevent Z-fighting)
    bm_b = bmesh.new()
    bi0, bi1 = [], []
    r_bore = r_in + 0.002
    for i in range(n):
        a = (2.0 * math.pi * i) / n
        bi0.append(bm_b.verts.new((xa - 0.06, math.cos(a) * r_bore, cz + math.sin(a) * r_bore)))
        bi1.append(bm_b.verts.new((xb - 0.003, math.cos(a) * r_bore, cz + math.sin(a) * r_bore)))
    for i in range(n):
        j = (i + 1) % n
        bm_b.faces.new((bi0[j], bi1[j], bi1[i], bi0[i]))
    bm_b.faces.new(bi0)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    b._finish_bm("mz_bore", bm_b, mat_bore, smooth_angle_deg=45.0, uv_weight=0.05)

    # Dark recessed side vent plates on +/-Y flanks for unmistakable slotted brake silhouette
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        for vx in (x0 + 0.082, x0 + 0.140):
            b.add_box(f"mz_slot_{tag}_{vx:.3f}", (vx, side * (r_out - 0.006), cz), (0.042, 0.018, 0.028),
                      mat_bore, bevel=0.001, uv_weight=0.02)


def build_hero_part_halftrack_turret():
    reset_scene()
    tmp_dir = os.path.join(tempfile.gettempdir(), "coldcrank_part_halftrack_turret_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    create_bunker_materials(tmp_dir)

    steel = _make_mat("Mat_HT_Steel", (0.34, 0.37, 0.40), roughness=0.72, metallic=0.42)
    gunmetal = _make_mat("Mat_HT_Gunmetal", (0.24, 0.26, 0.29), roughness=0.74, metallic=0.46)
    dark_iron = _make_mat("Mat_HT_DarkIron", (0.14, 0.15, 0.17), roughness=0.80, metallic=0.36)
    soot_bore = _make_mat("Mat_HT_SootBore", (0.03, 0.03, 0.03), roughness=0.96, metallic=0.05)
    # emit_strength=1.0 prevents RGB channel clamping to white during Cycles bake
    cyan_slit = _make_mat("Mat_HT_CyanSlit", (0.32, 0.86, 0.92), roughness=0.22, metallic=0.05,
                          emit_color=(0.30, 0.86, 0.92), emit_strength=1.0)

    b = HeroSceneBuilder("part_halftrack_turret")

    # 1. Toothed turret race ring (strictly grounded Z=0.000, centered X=0, Y=0)
    b.add_cylinder("ring_base", (0.0, 0.0, 0.016), 0.485, 0.478, 0.032, 28, dark_iron, uv_weight=0.42)
    b.add_cylinder("ring_flange", (0.0, 0.0, 0.036), 0.468, 0.462, 0.014, 28, gunmetal, uv_weight=0.18)
    _add_gear_ring(b, "ring_gear", 0.042, 0.104, 0.440, 0.466, 36, dark_iron, uv_weight=0.58)
    b.add_cylinder("ring_upper", (0.0, 0.0, 0.118), 0.468, 0.458, 0.028, 28, gunmetal, uv_weight=0.30)

    # 2. Sloped octagonal riveted armored hull (Z=0.128..0.488)
    bot_oct = [
        (0.49, -0.24), (0.49, 0.24),
        (0.24, 0.51), (-0.28, 0.51),
        (-0.50, 0.26), (-0.50, -0.26),
        (-0.28, -0.51), (0.24, -0.51),
    ]
    top_oct = [
        (0.36, -0.19), (0.36, 0.19),
        (0.16, 0.38), (-0.20, 0.38),
        (-0.37, 0.20), (-0.37, -0.20),
        (-0.20, -0.38), (0.16, -0.38),
    ]
    _add_oct_hull(b, "turret_hull", 0.128, 0.488, bot_oct, top_oct, steel, uv_weight=3.2)

    # Lower riveted armor skirt band lip
    skirt_top = [(x * 1.01, y * 1.01) for x, y in bot_oct]
    skirt_bot = [(x * 1.02, y * 1.02) for x, y in bot_oct]
    _add_oct_hull(b, "hull_skirt", 0.126, 0.164, skirt_bot, skirt_top, gunmetal, uv_weight=0.45)

    # Corner & lower-lip rivet accents (subtle studs for crisp specular edge catch)
    rivets = []
    for i in range(8):
        bx, by = bot_oct[i]
        tx, ty = top_oct[i]
        for f in (0.16, 0.50, 0.84):
            rivets.append((bx + (tx - bx) * f, by + (ty - by) * f, 0.128 + 0.360 * f))
        # Mid-edge bottom studs
        nbx, nby = bot_oct[(i + 1) % 8]
        for f in (0.28, 0.72):
            rivets.append(((bx + (nbx - bx) * f) * 1.015, (by + (nby - by) * f) * 1.015, 0.152))
    _add_rivet_row(b, "hull_rivets", rivets, dark_iron, r=0.011)

    # 3. Armored front gun mantlet & autocannon assembly (+X to X=1.76)
    gun_z = 0.295
    b.add_box("mantlet_frame", (0.455, 0.0, 0.305), (0.14, 0.43, 0.25), gunmetal, rot=(0.0, -0.28, 0.0),
              bevel=0.010, uv_weight=0.45)
    b.add_box("mantlet_block", (0.515, 0.0, 0.302), (0.18, 0.38, 0.20), steel, bevel=0.016, uv_weight=0.52)
    # Recessed left/right dark vertical sight & coax slots on mantlet face
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        b.add_box(f"mant_slot_{tag}", (0.600, side * 0.135, 0.305), (0.024, 0.036, 0.088),
                  soot_bore, bevel=0.002, uv_weight=0.03)
    # Stepped conical barrel collar
    b.add_cyl_between("barrel_collar", Vector((0.585, 0.0, gun_z)), Vector((0.720, 0.0, gun_z)),
                      0.095, 0.068, 16, gunmetal, uv_weight=0.18)

    # Corrugated recoil sleeve (6 crisp alternating ribs)
    b.add_cyl_between("recoil_core", Vector((0.715, 0.0, gun_z)), Vector((1.035, 0.0, gun_z)),
                      0.052, 0.052, 14, dark_iron, uv_weight=0.16)
    for ri in range(6):
        rx = 0.742 + ri * 0.048
        b.add_cyl_between(f"recoil_rib_{ri}", Vector((rx, 0.0, gun_z)), Vector((rx + 0.024, 0.0, gun_z)),
                          0.072, 0.072, 14, gunmetal, uv_weight=0.06)

    # Under-barrel recoil damper cylinder + clamping brackets
    b.add_cyl_between("damper_tube", Vector((0.63, 0.0, gun_z - 0.085)), Vector((1.09, 0.0, gun_z - 0.085)),
                      0.023, 0.021, 10, dark_iron, uv_weight=0.12)
    for bx in (0.76, 1.03):
        b.add_box(f"damper_clamp_{bx:.2f}", (bx, 0.0, gun_z - 0.045), (0.036, 0.062, 0.098),
                  gunmetal, bevel=0.003, uv_weight=0.04)

    # Main tapered autocannon barrel + slotted muzzle brake
    b.add_cyl_between("barrel_main", Vector((1.030, 0.0, gun_z)), Vector((1.575, 0.0, gun_z)),
                      0.044, 0.036, 14, steel, uv_weight=0.38)
    _add_hollow_muzzle_brake(b, 1.570, 1.768, gun_z, 0.050, 0.025, gunmetal, soot_bore)

    # 4. Roof fixtures (EXACT handedness: cupola on -Y = RIGHT/viewer LEFT in FRONT; periscope on +Y)
    cup_x, cup_y = -0.04, -0.145
    b.add_cylinder("cupola_base", (cup_x, cup_y, 0.515), 0.182, 0.174, 0.056, 20, gunmetal, uv_weight=0.28)
    # 4 recessed pale-cyan armored vision-slit panes wrapping cleanly inside cupola ring
    for i in range(4):
        ang = math.radians((-50.0, -5.0, 42.0, 105.0)[i])
        sx = cup_x + math.cos(ang) * 0.166
        sy = cup_y + math.sin(ang) * 0.166
        b.add_box(f"cup_slit_{i}", (sx, sy, 0.524), (0.020, 0.068, 0.024),
                  cyan_slit, rot=(0.0, 0.0, ang), bevel=0.002, uv_weight=0.05)
    # Upper overhanging cupola rim + bolted domed hatch lid + hinge + lift handle
    b.add_cylinder("cupola_rim", (cup_x, cup_y, 0.552), 0.184, 0.166, 0.026, 20, steel, uv_weight=0.22)
    b.add_cylinder("cupola_lid", (cup_x, cup_y, 0.570), 0.138, 0.128, 0.018, 18, steel, uv_weight=0.18)
    b.add_box("cupola_hinge", (cup_x - 0.145, cup_y, 0.562), (0.055, 0.088, 0.036), dark_iron, bevel=0.003, uv_weight=0.05)
    # Tubular lift handle on rear-left edge of lid
    b.add_cyl_between("cup_hdl_a", Vector((cup_x - 0.04, cup_y - 0.045, 0.578)),
                      Vector((cup_x - 0.04, cup_y - 0.045, 0.598)), 0.009, 0.009, 8, dark_iron, uv_weight=0.02)
    b.add_cyl_between("cup_hdl_b", Vector((cup_x - 0.04, cup_y + 0.045, 0.578)),
                      Vector((cup_x - 0.04, cup_y + 0.045, 0.598)), 0.009, 0.009, 8, dark_iron, uv_weight=0.02)
    b.add_cyl_between("cup_hdl_top", Vector((cup_x - 0.04, cup_y - 0.045, 0.598)),
                      Vector((cup_x - 0.04, cup_y + 0.045, 0.598)), 0.009, 0.009, 8, dark_iron, uv_weight=0.03)

    # Front-left periscope optic housing (+Y flank)
    b.add_box("periscope_body", (0.165, 0.185, 0.528), (0.115, 0.105, 0.084), gunmetal, bevel=0.008, uv_weight=0.14)
    b.add_box("periscope_lens", (0.220, 0.185, 0.532), (0.018, 0.068, 0.042), soot_bore, bevel=0.002, uv_weight=0.03)
    # Small square roof vent cap
    b.add_box("roof_vent", (0.165, -0.045, 0.504), (0.095, 0.095, 0.032), gunmetal, bevel=0.004, uv_weight=0.08)

    # 5. Side tubular steel grab rails (both -Y and +Y flanks, proud of sloped wall)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        ry_in = side * 0.425
        ry_out = side * 0.495
        rz = 0.340
        b.add_cyl_between(f"rail_fwd_{tag}", Vector((0.20, ry_in, rz)), Vector((0.20, ry_out, rz)),
                          0.013, 0.013, 8, dark_iron, uv_weight=0.03)
        b.add_cyl_between(f"rail_aft_{tag}", Vector((-0.24, ry_in, rz)), Vector((-0.24, ry_out, rz)),
                          0.013, 0.013, 8, dark_iron, uv_weight=0.03)
        b.add_cyl_between(f"rail_bar_{tag}", Vector((0.20, ry_out, rz)), Vector((-0.24, ry_out, rz)),
                          0.014, 0.014, 8, gunmetal, uv_weight=0.08)

    # 6. Rear bolted ammo/stowage box seated firmly against sloped hull (-X face) with raised X-emboss
    b.add_box("rear_box", (-0.548, 0.0, 0.295), (0.295, 0.375, 0.255), gunmetal, bevel=0.009, uv_weight=0.52)
    # Lid cap & hinge straps
    b.add_box("rear_lid", (-0.548, 0.0, 0.426), (0.308, 0.388, 0.028), steel, bevel=0.005, uv_weight=0.18)
    for sy in (-0.115, 0.115):
        b.add_box(f"rear_strap_{sy:.2f}", (-0.692, sy, 0.315), (0.026, 0.032, 0.215), dark_iron, bevel=0.002, uv_weight=0.05)
    # Raised X-emboss ribs offset 3mm along -X so crossing never Z-fights
    b.add_cyl_between("rear_x1", Vector((-0.699, -0.140, 0.205)), Vector((-0.699, 0.140, 0.385)),
                      0.013, 0.013, 6, steel, uv_weight=0.04)
    b.add_cyl_between("rear_x2", Vector((-0.703, 0.140, 0.205)), Vector((-0.703, -0.140, 0.385)),
                      0.013, 0.013, 6, steel, uv_weight=0.04)
    # Lower mounting support gussets anchoring underside of box onto hull rear
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        b.add_cyl_between(f"rear_gus_{tag}", Vector((-0.64, side * 0.155, 0.185)),
                          Vector((-0.44, side * 0.155, 0.315)), 0.020, 0.020, 6, dark_iron, uv_weight=0.04)

    out_glb = b.finalize_and_bake(
        stem="part_halftrack_turret",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.38,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_part_halftrack_turret()
