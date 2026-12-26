#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #45: Raider Turret (`part_raider_turret`).

Matches docs/concepts/assets/part_raider_turret_turnaround.jpg 1:1.
Orientation invariant (SimBridgeNode.cs ARTICULATED_GLB_MAP[3], mounted on veh_nomad_raider Y=0.90m, offset=0.0m, scale=0.78):
  - +X = TRUE FRONT (mantlet offset -Y=-0.05, perforated cooling-jacket autocannon barrel, notched flash hider, vision slit on +Y)
  - -X = TRUE BACK (rear hinged riveted access door with strap hinges & latch bar)
  - +Y = LEFT flank (external ammo drum magazine in U-cradle + curved brass cartridge belt feeding into hull slot)
  - -Y = RIGHT flank (welded scrap patch plates; viewer's LEFT in FRONT)
  - +Z = UP (bolted circular turret ring grounded strictly at Z=0.000, centered at X=0, Y=0; open hatch rises to ~0.95m)
Target bounds: X ~ [-0.48, +1.41], Y ~ [-0.48, +0.54], Z ~ [0.000, 0.95] (legacy [-0.448,0,-0.530]..[1.420,0.960,0.460]).
Strictly non-emissive (has_emit=False).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_part_raider_turret.py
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


def _make_mat(name: str, base_color, roughness: float = 0.78, metallic: float = 0.34):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _add_prism_hull(b: HeroSceneBuilder, name: str, z0: float, z1: float,
                    bot_pts, top_pts, mat, uv_weight: float = 3.0):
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


def _add_rivet_batch(b: HeroSceneBuilder, name: str, pts, mat, r: float = 0.012):
    bm = bmesh.new()
    for p in pts:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(Vector(p)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=0.04)


def _add_perforated_barrel(b: HeroSceneBuilder, x_start: float, x_end: float, cy: float, cz: float,
                           r_jacket: float, mat_barrel, mat_bore):
    """Heavy cylindrical cooling jacket with recessed dark cooling port dimples & flared notched flash hider."""
    b.add_cyl_between("barrel_jacket", Vector((x_start, cy, cz)), Vector((x_end, cy, cz)),
                      r_jacket, r_jacket * 0.94, 16, mat_barrel, uv_weight=0.45)
    # Recessed dark soot cooling port studs wrapping 6 rings x 8 angles (unmistakably perforated jacket)
    bm = bmesh.new()
    for ri in range(6):
        rx = x_start + 0.058 + ri * 0.082
        rr = r_jacket * (1.0 - 0.055 * (ri / 5.0)) - 0.002
        for ai in range(8):
            ang = (2.0 * math.pi * ai) / 8.0 + (0.39 if ri % 2 else 0.0)
            py = cy + math.cos(ang) * rr
            pz = cz + math.sin(ang) * rr
            m = (
                Matrix.Translation((rx, py, pz))
                @ Matrix.Rotation(ang, 4, "X")
                @ Matrix.Diagonal((0.026, 0.006, 0.022, 1.0))
            )
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("barrel_ports", bm, mat_bore, smooth_angle_deg=20.0, uv_weight=0.08)

    # Flared notched flash hider (X = x_end .. x_end+0.21) with hollow dark soot inner bore
    fx0, fx1 = x_end - 0.01, x_end + 0.21
    r_f0, r_f1, r_in = 0.068, 0.082, 0.044
    n = 14
    bm_f = bmesh.new()
    vo0, vo1, vi1 = [], [], []
    for i in range(n):
        a = (2.0 * math.pi * i) / n
        cy_a, sz_a = math.cos(a), math.sin(a)
        # Side flash notches cut cleanly back slightly on +/-Y flanks
        x_tip = fx1 - (0.048 if abs(cy_a) > 0.88 and abs(sz_a) < 0.42 else 0.0)
        vo0.append(bm_f.verts.new((fx0, cy + cy_a * r_f0, cz + sz_a * r_f0)))
        vo1.append(bm_f.verts.new((x_tip, cy + cy_a * r_f1, cz + sz_a * r_f1)))
        vi1.append(bm_f.verts.new((x_tip, cy + cy_a * r_in, cz + sz_a * r_in)))
    for i in range(n):
        j = (i + 1) % n
        bm_f.faces.new((vo0[i], vo1[i], vo1[j], vo0[j]))
        bm_f.faces.new((vo1[i], vi1[i], vi1[j], vo1[j]))
    bm_f.faces.new(list(reversed(vo0)))
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    b._finish_bm("flash_hider", bm_f, mat_barrel, smooth_angle_deg=26.0, uv_weight=0.14)

    # Dark inner bore cylinder offset -2mm radially to prevent Z-fighting
    bm_b = bmesh.new()
    r_b = r_in + 0.002
    bi0, bi1 = [], []
    for i in range(n):
        a = (2.0 * math.pi * i) / n
        bi0.append(bm_b.verts.new((fx0 - 0.04, cy + math.cos(a) * r_b, cz + math.sin(a) * r_b)))
        bi1.append(bm_b.verts.new((fx1 - 0.050, cy + math.cos(a) * r_b, cz + math.sin(a) * r_b)))
    for i in range(n):
        j = (i + 1) % n
        bm_b.faces.new((bi0[j], bi1[j], bi1[i], bi0[i]))
    bm_b.faces.new(bi0)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    b._finish_bm("muzzle_bore", bm_b, mat_bore, smooth_angle_deg=45.0, uv_weight=0.05)


def build_hero_part_raider_turret():
    reset_scene()
    tmp_dir = os.path.join(tempfile.gettempdir(), "coldcrank_part_raider_turret_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    create_bunker_materials(tmp_dir)

    rust_armor = _make_mat("Mat_Raider_RustArmor", (0.31, 0.25, 0.21), roughness=0.82, metallic=0.30)
    scrap_iron = _make_mat("Mat_Raider_ScrapIron", (0.21, 0.18, 0.16), roughness=0.84, metallic=0.36)
    dark_steel = _make_mat("Mat_Raider_DarkSteel", (0.14, 0.14, 0.15), roughness=0.80, metallic=0.40)
    brass_ammo = _make_mat("Mat_Raider_Brass", (0.64, 0.48, 0.19), roughness=0.48, metallic=0.68)
    soot_bore = _make_mat("Mat_Raider_SootBore", (0.03, 0.03, 0.03), roughness=0.96, metallic=0.04)

    b = HeroSceneBuilder("part_raider_turret")

    # 1. Bolted circular turret race ring (strictly grounded Z=0.000, centered X=0, Y=0)
    b.add_cylinder("ring_base", (0.0, 0.0, 0.022), 0.468, 0.452, 0.044, 24, scrap_iron, uv_weight=0.42)
    b.add_cylinder("ring_groove", (0.0, 0.0, 0.058), 0.415, 0.415, 0.032, 24, dark_steel, uv_weight=0.28)
    b.add_cylinder("ring_upper", (0.0, 0.0, 0.092), 0.448, 0.438, 0.040, 24, rust_armor, uv_weight=0.34)
    # 12 chunky hex mounting bolts around base flange
    bm_blt = bmesh.new()
    for i in range(12):
        ang = (2.0 * math.pi * i) / 12.0
        m = Matrix.Translation((math.cos(ang) * 0.442, math.sin(ang) * 0.442, 0.044))
        bmesh.ops.create_cone(bm_blt, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.015, radius2=0.015, depth=0.018, matrix=m)
    bmesh.ops.recalc_face_normals(bm_blt, faces=bm_blt.faces)
    b._finish_bm("ring_bolts", bm_blt, dark_steel, smooth_angle_deg=20.0, uv_weight=0.05)

    # 2. Scavenged sloped trapezoidal riveted armor body (Z=0.110..0.635)
    bot_poly = [
        (0.42, -0.34), (0.42, 0.34),
        (0.28, 0.42), (-0.42, 0.38),
        (-0.46, 0.24), (-0.46, -0.24),
        (-0.42, -0.38), (0.28, -0.42),
    ]
    top_poly = [
        (0.28, -0.24), (0.28, 0.24),
        (0.18, 0.28), (-0.31, 0.26),
        (-0.35, 0.17), (-0.35, -0.17),
        (-0.31, -0.26), (0.18, -0.28),
    ]
    _add_prism_hull(b, "turret_hull", 0.110, 0.635, bot_poly, top_poly, rust_armor, uv_weight=3.2)

    # Proud bolted scrap-iron weld patch plates seated dead-flush along sloped hull walls
    # Exact wall line: y(z) = ±(0.405 - 0.130 * (z - 0.110) / 0.525); slope angle = ±0.243 rad
    b.add_box("patch_R_fwd", (0.12, -0.368, 0.31), (0.20, 0.022, 0.16), scrap_iron, rot=(-0.243, 0.0, 0.0),
              bevel=0.003, uv_weight=0.12)
    b.add_box("patch_R_aft", (-0.21, -0.358, 0.34), (0.19, 0.022, 0.19), scrap_iron, rot=(-0.243, 0.0, 0.0),
              bevel=0.003, uv_weight=0.12)
    b.add_box("patch_L_fwd", (0.15, 0.370, 0.30), (0.18, 0.022, 0.15), scrap_iron, rot=(0.243, 0.0, 0.0),
              bevel=0.003, uv_weight=0.12)
    b.add_box("patch_L_aft", (-0.28, 0.352, 0.36), (0.16, 0.022, 0.16), scrap_iron, rot=(0.243, 0.0, 0.0),
              bevel=0.003, uv_weight=0.12)

    # Corner hull rivets
    rivets = []
    for i in range(8):
        bx, by = bot_poly[i]
        tx, ty = top_poly[i]
        for f in (0.16, 0.45, 0.74, 0.92):
            rivets.append((bx + (tx - bx) * f, by + (ty - by) * f, 0.110 + 0.525 * f))
    _add_rivet_batch(b, "hull_rivets", rivets, dark_steel, r=0.012)

    # Front-left horizontal gunner's vision slit (+Y side of glacis, deeply dark recessed)
    b.add_box("vis_frame", (0.330, 0.155, 0.445), (0.048, 0.175, 0.074), scrap_iron, rot=(0.0, -0.26, 0.0),
              bevel=0.004, uv_weight=0.06)
    b.add_box("vis_slit", (0.358, 0.155, 0.445), (0.024, 0.132, 0.036), soot_bore, rot=(0.0, -0.26, 0.0),
              bevel=0.001, uv_weight=0.03)

    # 3. Boxy gun mantlet (slightly -Y offset at y=-0.05) + perforated autocannon barrel + notched flash hider
    gun_y, gun_z = -0.05, 0.340
    b.add_box("mantlet_frame", (0.365, gun_y, 0.350), (0.14, 0.33, 0.30), scrap_iron, rot=(0.0, -0.24, 0.0),
              bevel=0.008, uv_weight=0.38)
    b.add_box("mantlet_box", (0.425, gun_y, 0.348), (0.16, 0.28, 0.24), rust_armor, bevel=0.012, uv_weight=0.38)
    b.add_cyl_between("barrel_collar", Vector((0.49, gun_y, gun_z)), Vector((0.635, gun_y, gun_z)),
                      0.095, 0.074, 14, dark_steel, uv_weight=0.14)
    _add_perforated_barrel(b, 0.630, 1.200, gun_y, gun_z, 0.068, dark_steel, soot_bore)

    # Under-barrel gas cylinder rod & front bracket
    b.add_cyl_between("gas_rod", Vector((0.50, gun_y, gun_z - 0.088)), Vector((0.86, gun_y, gun_z - 0.088)),
                      0.022, 0.020, 8, scrap_iron, uv_weight=0.08)
    b.add_box("gas_bracket", (0.76, gun_y, gun_z - 0.045), (0.040, 0.056, 0.092), dark_steel, bevel=0.003, uv_weight=0.03)

    # 4. External cylindrical drum ammo magazine & curved brass cartridge feed belt on +Y (LEFT flank!)
    drum_x, drum_y, drum_z = -0.05, 0.455, 0.295
    # Heavy welded U-cradle mount bracket bolted onto sloped +Y flank
    b.add_box("drum_mount", (drum_x, 0.365, drum_z), (0.20, 0.14, 0.18), scrap_iron, bevel=0.005, uv_weight=0.14)
    b.add_cylinder("ammo_drum", (drum_x, drum_y, drum_z), 0.125, 0.125, 0.135, 18, scrap_iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.38)
    b.add_cylinder("drum_hub", (drum_x, drum_y + 0.068, drum_z), 0.058, 0.048, 0.026, 12, dark_steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.06)
    # Outer retaining U-strap clamping drum face
    b.add_box("drum_strap", (drum_x, drum_y + 0.066, drum_z), (0.040, 0.020, 0.268), dark_steel, bevel=0.002, uv_weight=0.05)

    # Armored belt feed chute slot on +Y flank wall
    b.add_box("feed_slot_frame", (drum_x, 0.312, 0.495), (0.165, 0.052, 0.072), dark_steel, rot=(0.24, 0.0, 0.0),
              bevel=0.003, uv_weight=0.05)
    b.add_box("feed_slot_dark", (drum_x, 0.330, 0.495), (0.128, 0.020, 0.044), soot_bore, rot=(0.24, 0.0, 0.0),
              bevel=0.001, uv_weight=0.02)

    # Curved exposed belt of 12 sculpted brass cartridges arching cleanly from drum top into hull slot
    bm_belt = bmesh.new()
    bm_lnk = bmesh.new()
    for ci in range(12):
        t = ci / 11.0
        # Bezier curve from top outer drum (y=0.455, z=0.415) up & in to slot (y=0.320, z=0.495)
        cy_b = (1.0 - t) ** 2 * 0.455 + 2.0 * (1.0 - t) * t * 0.440 + t ** 2 * 0.318
        cz_b = (1.0 - t) ** 2 * 0.410 + 2.0 * (1.0 - t) * t * 0.515 + t ** 2 * 0.492
        cx_b = drum_x
        m_c = (
            Matrix.Translation((cx_b, cy_b, cz_b))
            @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        )
        bmesh.ops.create_cone(bm_belt, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.011, radius2=0.009, depth=0.118, matrix=m_c)
        # Alternating dark steel belt link collar
        for lx in (-0.028, 0.028):
            m_l = Matrix.Translation((cx_b + lx, cy_b, cz_b)) @ Matrix.Diagonal((0.014, 0.026, 0.024, 1.0))
            bmesh.ops.create_cube(bm_lnk, size=1.0, matrix=m_l)
    bmesh.ops.recalc_face_normals(bm_belt, faces=bm_belt.faces)
    b._finish_bm("ammo_belt_brass", bm_belt, brass_ammo, smooth_angle_deg=35.0, uv_weight=0.14)
    bmesh.ops.recalc_face_normals(bm_lnk, faces=bm_lnk.faces)
    b._finish_bm("ammo_belt_links", bm_lnk, dark_steel, smooth_angle_deg=20.0, uv_weight=0.08)

    # 5. Recessed dark soot turret interior opening + propped-open hinged square roof hatch (Z -> 0.945)
    hx, hy = -0.04, 0.0
    b.add_box("hatch_coam_f", (hx + 0.145, hy, 0.650), (0.032, 0.31, 0.036), scrap_iron, bevel=0.003, uv_weight=0.05)
    b.add_box("hatch_coam_b", (hx - 0.145, hy, 0.650), (0.032, 0.31, 0.036), scrap_iron, bevel=0.003, uv_weight=0.05)
    b.add_box("hatch_coam_l", (hx, hy + 0.145, 0.650), (0.28, 0.032, 0.036), scrap_iron, bevel=0.003, uv_weight=0.05)
    b.add_box("hatch_coam_r", (hx, hy - 0.145, 0.650), (0.28, 0.032, 0.036), scrap_iron, bevel=0.003, uv_weight=0.05)
    # Dark interior well sitting cleanly flush inside coaming (zero Z-fighting with roof!)
    b.add_box("hatch_well", (hx, hy, 0.638), (0.26, 0.26, 0.012), soot_bore, bevel=0.0, uv_weight=0.06)

    # Hinged armored hatch lid propped open 46 deg upward-forward/backward (matches FRONT/SIDE/BACK/3-4!)
    # Hinge sits along rear edge (x = hx - 0.145, z = 0.668); lid tilts upward ~132 deg? No: opens backward/upward
    # Check turnaround SIDE: barrel points LEFT, hatch hinges on its RIGHT/REAR side and tilts UP-LEFT (~46 deg above horizontal!)
    hinge_x, hinge_z = hx - 0.145, 0.668
    tilt = math.radians(-46.0)  # tilted up toward +X (matching SIDE, FRONT, BACK, 3/4 HERO!)
    lid_len = 0.285
    lid_cx = hinge_x + math.cos(-tilt) * (lid_len * 0.5)
    lid_cz = hinge_z + math.sin(-tilt) * (lid_len * 0.5)
    b.add_box("hatch_lid", (lid_cx, hy, lid_cz), (lid_len, 0.285, 0.032), rust_armor,
              rot=(0.0, tilt, 0.0), bevel=0.005, uv_weight=0.34)
    # Twin rear hinge knuckles
    for hy_k in (-0.088, 0.088):
        b.add_cylinder(f"hatch_hinge_{hy_k:.2f}", (hinge_x, hy_k, hinge_z), 0.022, 0.022, 0.048, 8,
                       dark_steel, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.03)
    # Tubular grab handle mounted on top outer face near front tip of open lid (reaches Z~0.945!)
    dir_lid = Vector((math.cos(-tilt), 0.0, math.sin(-tilt)))
    n_lid = Vector((-math.sin(-tilt), 0.0, math.cos(-tilt)))
    tip_pt = Vector((hinge_x, hy, hinge_z)) + dir_lid * (lid_len - 0.045) + n_lid * 0.016
    h_top_a = tip_pt + Vector((0.0, -0.072, 0.0)) + n_lid * 0.046
    h_top_b = tip_pt + Vector((0.0, 0.072, 0.0)) + n_lid * 0.046
    b.add_cyl_between("lid_hdl_a", tip_pt + Vector((0.0, -0.072, 0.0)), h_top_a, 0.011, 0.011, 6, dark_steel, uv_weight=0.02)
    b.add_cyl_between("lid_hdl_b", tip_pt + Vector((0.0, 0.072, 0.0)), h_top_b, 0.011, 0.011, 6, dark_steel, uv_weight=0.02)
    b.add_cyl_between("lid_hdl_bar", h_top_a, h_top_b, 0.012, 0.012, 6, dark_steel, uv_weight=0.03)

    # Small round armored ventilator cap on front-right roof (-Y)
    b.add_cylinder("roof_vent", (0.165, -0.175, 0.658), 0.056, 0.050, 0.048, 12, scrap_iron, uv_weight=0.08)

    # 6. Rear hinged riveted access door (-X face) seated flush along sloped rear wall
    door_tilt = math.radians(12.0)
    b.add_box("rear_door", (-0.415, 0.0, 0.355), (0.044, 0.315, 0.285), scrap_iron,
              rot=(0.0, door_tilt, 0.0), bevel=0.006, uv_weight=0.34)
    for dz_off in (-0.072, 0.072):
        hx_d = -0.438 + math.sin(door_tilt) * dz_off
        hz_d = 0.355 + math.cos(door_tilt) * dz_off
        b.add_box(f"door_hinge_{dz_off:.2f}", (hx_d, -0.108, hz_d), (0.018, 0.115, 0.028), dark_steel,
                  rot=(0.0, door_tilt, 0.0), bevel=0.002, uv_weight=0.03)
    b.add_box("door_latch", (-0.438, 0.122, 0.355), (0.024, 0.026, 0.105), dark_steel,
              rot=(0.0, door_tilt, 0.0), bevel=0.002, uv_weight=0.02)

    out_glb = b.finalize_and_bake(
        stem="part_raider_turret",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.40,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_part_raider_turret()
