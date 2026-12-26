#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #46: Tank Turret (`part_tank_turret`).

Matches docs/concepts/assets/part_tank_turret_turnaround.jpg 1:1.
Orientation invariant (SimBridgeNode.cs ARTICULATED_GLB_MAP[9], mounted on veh_medium_tank & veh_trench_tank at Y=0.95m, scale=0.82):
  - +X = TRUE FRONT (mantlet, heavy tapered cannon + double-baffle muzzle brake, coax MG on -Y, sight slot on +Y)
  - -X = TRUE BACK (rear beveled stowage bin with clasp straps + flanking canted X-embossed jerrycans)
  - +Y = LEFT flank (raised commander cupola hatch w/ vision slits, forward periscope, tall whip radio antenna)
  - -Y = RIGHT flank (lower loader hatch, small round vent cap; viewer's LEFT in FRONT)
  - +Z = UP (toothed circular race ring grounded strictly at Z=0.000, centered at X=0, Y=0)
Target bounds: X ~ [-1.01, +2.32], Y ~ [-0.61, +0.61], Z ~ [0.000, 1.49] (legacy [-1.010,0,-0.608]..[2.330,1.500,0.605]).
Strictly non-emissive (has_emit=False).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_part_tank_turret.py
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


def _make_mat(name: str, base_color, roughness: float = 0.74, metallic: float = 0.40):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _add_prism_hull(b: HeroSceneBuilder, name: str, z0: float, z1: float,
                    bot_pts, top_pts, mat, uv_weight: float = 3.2):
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
                   n_teeth: int, mat, uv_weight: float = 0.60):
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


def _add_rivet_batch(b: HeroSceneBuilder, name: str, pts, mat, r: float = 0.012):
    bm = bmesh.new()
    for p in pts:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(Vector(p)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=0.04)


def _add_double_baffle_brake(b: HeroSceneBuilder, x0: float, x1: float, cz: float, mat_ext, mat_bore):
    """Chunky rectangular/beveled double-baffle tank muzzle brake with soot-black hollow bore."""
    b.add_box("mz_body", ((x0 + x1) * 0.5, 0.0, cz), (x1 - x0, 0.142, 0.132), mat_ext, bevel=0.018, uv_weight=0.22)
    # Recessed dark baffle vent openings on both +/-Y flanks (2 per side)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        for bx in (x0 + 0.082, x0 + 0.176):
            b.add_box(f"mz_baffle_{tag}_{bx:.3f}", (bx, side * 0.068, cz), (0.064, 0.022, 0.072),
                      mat_bore, bevel=0.002, uv_weight=0.03)
    # Annular front muzzle ring + dark hollow bore cylinder (offset -2mm to prevent Z-fighting)
    r_out, r_in = 0.056, 0.036
    bm_m = bmesh.new()
    n = 14
    vo, vi = [], []
    for i in range(n):
        a = (2.0 * math.pi * i) / n
        vo.append(bm_m.verts.new((x1 + 0.008, math.cos(a) * r_out, cz + math.sin(a) * r_out)))
        vi.append(bm_m.verts.new((x1 + 0.008, math.cos(a) * r_in, cz + math.sin(a) * r_in)))
    for i in range(n):
        j = (i + 1) % n
        bm_m.faces.new((vo[i], vi[i], vi[j], vo[j]))
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    b._finish_bm("mz_lip", bm_m, mat_ext, smooth_angle_deg=26.0, uv_weight=0.05)

    bm_b = bmesh.new()
    bi0, bi1 = [], []
    for i in range(n):
        a = (2.0 * math.pi * i) / n
        bi0.append(bm_b.verts.new((x0, math.cos(a) * (r_in + 0.002), cz + math.sin(a) * (r_in + 0.002))))
        bi1.append(bm_b.verts.new((x1 + 0.006, math.cos(a) * (r_in + 0.002), cz + math.sin(a) * (r_in + 0.002))))
    for i in range(n):
        j = (i + 1) % n
        bm_b.faces.new((bi0[j], bi1[j], bi1[i], bi0[i]))
    bm_b.faces.new(bi0)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    b._finish_bm("mz_bore", bm_b, mat_bore, smooth_angle_deg=45.0, uv_weight=0.05)


def build_hero_part_tank_turret():
    reset_scene()
    tmp_dir = os.path.join(tempfile.gettempdir(), "coldcrank_part_tank_turret_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    create_bunker_materials(tmp_dir)

    steel = _make_mat("Mat_Tank_Steel", (0.33, 0.36, 0.39), roughness=0.74, metallic=0.40)
    gunmetal = _make_mat("Mat_Tank_Gunmetal", (0.22, 0.24, 0.27), roughness=0.76, metallic=0.44)
    dark_iron = _make_mat("Mat_Tank_DarkIron", (0.14, 0.15, 0.17), roughness=0.80, metallic=0.38)
    soot_bore = _make_mat("Mat_Tank_SootBore", (0.03, 0.03, 0.03), roughness=0.96, metallic=0.04)

    b = HeroSceneBuilder("part_tank_turret")

    # 1. Toothed circular turret race ring (strictly grounded Z=0.000, centered X=0, Y=0)
    b.add_cylinder("ring_base", (0.0, 0.0, 0.018), 0.562, 0.550, 0.036, 28, dark_iron, uv_weight=0.45)
    _add_gear_ring(b, "ring_gear", 0.036, 0.106, 0.518, 0.548, 36, dark_iron, uv_weight=0.62)
    b.add_cylinder("ring_upper", (0.0, 0.0, 0.124), 0.555, 0.545, 0.036, 28, gunmetal, uv_weight=0.34)

    # 2. Elongated sloped riveted polygonal tank turret hull (Z=0.140..0.640)
    bot_poly = [
        (0.60, -0.34), (0.60, 0.34),
        (0.32, 0.60), (-0.42, 0.59),
        (-0.80, 0.42), (-0.80, -0.42),
        (-0.42, -0.59), (0.32, -0.60),
    ]
    top_poly = [
        (0.45, -0.26), (0.45, 0.26),
        (0.22, 0.45), (-0.34, 0.44),
        (-0.65, 0.34), (-0.65, -0.34),
        (-0.34, -0.44), (0.22, -0.45),
    ]
    _add_prism_hull(b, "turret_hull", 0.140, 0.640, bot_poly, top_poly, steel, uv_weight=3.4)
    # Lower armored skirt overhang lip
    _add_prism_hull(b, "hull_skirt", 0.138, 0.180,
                    [(x * 1.02, y * 1.02) for x, y in bot_poly],
                    [(x * 1.008, y * 1.008) for x, y in bot_poly], gunmetal, uv_weight=0.48)

    # Corner & lower-lip rivets
    rivets = []
    for i in range(8):
        bx, by = bot_poly[i]
        tx, ty = top_poly[i]
        for f in (0.18, 0.48, 0.80):
            rivets.append((bx + (tx - bx) * f, by + (ty - by) * f, 0.140 + 0.500 * f))
        nbx, nby = bot_poly[(i + 1) % 8]
        for f in (0.30, 0.70):
            rivets.append(((bx + (nbx - bx) * f) * 1.018, (by + (nby - by) * f) * 1.018, 0.160))
    _add_rivet_batch(b, "hull_rivets", rivets, dark_iron, r=0.012)

    # 3. Heavy cast-steel front mantlet, coax MG stub, sight slot, tapered barrel & double-baffle brake
    gun_z = 0.375
    b.add_box("mantlet_frame", (0.545, 0.0, 0.382), (0.16, 0.58, 0.31), gunmetal, rot=(0.0, -0.26, 0.0),
              bevel=0.014, uv_weight=0.52)
    b.add_box("mantlet_shield", (0.625, 0.0, 0.378), (0.18, 0.54, 0.24), steel, bevel=0.022, uv_weight=0.55)
    # Coaxial ribbed MG barrel stub on -Y (viewer's LEFT in FRONT)
    b.add_cyl_between("coax_mount", Vector((0.68, -0.185, gun_z)), Vector((0.77, -0.185, gun_z)),
                      0.042, 0.036, 10, gunmetal, uv_weight=0.06)
    b.add_cyl_between("coax_barrel", Vector((0.76, -0.185, gun_z)), Vector((0.91, -0.185, gun_z)),
                      0.017, 0.015, 8, dark_iron, uv_weight=0.06)
    # Gunner recessed vertical sight slot on +Y (viewer's RIGHT in FRONT)
    b.add_box("sight_slot", (0.712, 0.185, gun_z), (0.022, 0.034, 0.096), soot_bore, bevel=0.002, uv_weight=0.03)

    # Stepped conical recoil collar + tapered main cannon barrel + chunky double-baffle muzzle brake
    b.add_cyl_between("gun_collar", Vector((0.68, 0.0, gun_z)), Vector((1.04, 0.0, gun_z)),
                      0.118, 0.078, 16, gunmetal, uv_weight=0.28)
    b.add_cyl_between("gun_collar_ring", Vector((1.02, 0.0, gun_z)), Vector((1.08, 0.0, gun_z)),
                      0.088, 0.082, 16, dark_iron, uv_weight=0.08)
    b.add_cyl_between("gun_barrel", Vector((1.07, 0.0, gun_z)), Vector((2.06, 0.0, gun_z)),
                      0.066, 0.056, 16, steel, uv_weight=0.52)
    _add_double_baffle_brake(b, 2.055, 2.315, gun_z, gunmetal, soot_bore)

    # 4. Roof fixtures (exact turnaround handedness: cupola + antenna + periscope on +Y; loader hatch + vent on -Y)
    cup_x, cup_y = -0.18, 0.21
    b.add_cylinder("cupola_base", (cup_x, cup_y, 0.685), 0.195, 0.188, 0.095, 20, gunmetal, uv_weight=0.34)
    # Recessed dark vision slits around commander cupola ring (non-emissive)
    for i in range(6):
        ang = math.radians(-25.0 + i * 52.0)
        sx = cup_x + math.cos(ang) * 0.180
        sy = cup_y + math.sin(ang) * 0.180
        b.add_box(f"cup_slit_{i}", (sx, sy, 0.695), (0.022, 0.068, 0.026),
                  soot_bore, rot=(0.0, 0.0, ang), bevel=0.002, uv_weight=0.02)
    b.add_cylinder("cupola_rim", (cup_x, cup_y, 0.742), 0.198, 0.175, 0.028, 20, steel, uv_weight=0.22)
    b.add_cylinder("cupola_lid", (cup_x, cup_y, 0.762), 0.155, 0.145, 0.020, 16, steel, uv_weight=0.18)
    b.add_box("cupola_hinge", (cup_x - 0.16, cup_y, 0.752), (0.052, 0.088, 0.032), dark_iron, bevel=0.003, uv_weight=0.04)

    # Forward beveled periscope sight box on +Y roof
    b.add_box("periscope_box", (0.255, 0.225, 0.686), (0.118, 0.112, 0.092), gunmetal, bevel=0.008, uv_weight=0.14)
    b.add_box("periscope_lens", (0.312, 0.225, 0.690), (0.018, 0.072, 0.044), soot_bore, bevel=0.002, uv_weight=0.02)

    # Sturdy vertical whip radio antenna on +Y rear roof (r=0.013 -> 0.009 avoids sub-pixel aliasing)
    b.add_cylinder("ant_base", (-0.54, 0.29, 0.668), 0.034, 0.026, 0.058, 10, dark_iron, uv_weight=0.05)
    b.add_cylinder("ant_spring", (-0.54, 0.29, 0.715), 0.019, 0.015, 0.048, 8, gunmetal, uv_weight=0.03)
    b.add_cyl_between("ant_whip", Vector((-0.54, 0.29, 0.735)), Vector((-0.54, 0.29, 1.485)),
                      0.012, 0.008, 8, dark_iron, uv_weight=0.12)

    # Lower circular loader's hatch & small round vent cap on -Y roof (viewer's LEFT in FRONT)
    b.add_cylinder("loader_hatch", (-0.12, -0.20, 0.668), 0.175, 0.165, 0.056, 18, steel, uv_weight=0.28)
    b.add_box("loader_hinge", (-0.28, -0.20, 0.678), (0.048, 0.076, 0.032), dark_iron, bevel=0.003, uv_weight=0.04)
    b.add_cylinder("roof_vent", (0.225, -0.205, 0.660), 0.058, 0.052, 0.042, 12, gunmetal, uv_weight=0.08)

    # 5. Bent tubular side grab rails on both -Y and +Y flanks (proud of sloped wall)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        ry_in = side * 0.495
        ry_out = side * 0.568
        rz = 0.415
        b.add_cyl_between(f"rail_fwd_{tag}", Vector((0.12, ry_in, rz)), Vector((0.12, ry_out, rz)),
                          0.013, 0.013, 8, dark_iron, uv_weight=0.03)
        b.add_cyl_between(f"rail_aft_{tag}", Vector((-0.44, ry_in, rz)), Vector((-0.44, ry_out, rz)),
                          0.013, 0.013, 8, dark_iron, uv_weight=0.03)
        b.add_cyl_between(f"rail_bar_{tag}", Vector((0.12, ry_out, rz)), Vector((-0.44, ry_out, rz)),
                          0.014, 0.014, 8, gunmetal, uv_weight=0.09)

    # 6. Rear beveled stowage bin & flanking canted X-embossed armored fuel/smoke jerrycans (-X face)
    b.add_box("rear_bin", (-0.825, 0.0, 0.410), (0.315, 0.545, 0.340), gunmetal, bevel=0.014, uv_weight=0.68)
    b.add_box("rear_lid", (-0.825, 0.0, 0.588), (0.328, 0.558, 0.032), steel, bevel=0.008, uv_weight=0.22)
    for sy in (-0.175, 0.175):
        b.add_box(f"rear_strap_{sy:.2f}", (-0.985, sy, 0.415), (0.024, 0.036, 0.285), dark_iron, bevel=0.002, uv_weight=0.05)

    # Flanking canted X-embossed jerrycans on BOTH rear cheeks (seated flush, X-bars offset 3mm)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        cy = side * 0.382
        rot_c = (side * 0.12, math.radians(-16.0), side * 0.38)
        b.add_box(f"jcan_{tag}", (-0.755, cy, 0.395), (0.135, 0.215, 0.275), steel, rot=rot_c, bevel=0.012, uv_weight=0.28)
        # Retaining strap around middle of jerrycan
        b.add_box(f"jcan_strap_{tag}", (-0.768, cy, 0.395), (0.145, 0.226, 0.030), dark_iron, rot=rot_c, bevel=0.002, uv_weight=0.04)

    out_glb = b.finalize_and_bake(
        stem="part_tank_turret",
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
    build_hero_part_tank_turret()
