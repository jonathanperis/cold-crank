#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #30: Armored Half-Track (`veh_halftrack`).

Matches docs/concepts/assets/veh_halftrack_turnaround.jpg 1:1.
Vehicle orientation invariant:
  - +X = Vehicle FRONT (bumper, slatted radiator grille, fender headlights, steering tires)
  - -X = Vehicle REAR (half-track crawler bogies, armored cargo bed, bed-centered turret ring pedestal at X=-0.580 Z=0.880 m, corner stowage, tailgate)
  - -Y = RIGHT flank, +Y = LEFT flank (symmetric corner ammo crates & fuel drums clearing turret traverse)
  - +Z = UP (grounded strictly at Z=0.000)
Bounds: ~2.45 × 1.14 × 1.00 m (matches legacy 2.45 × 1.14 × 0.99 m & VehicleRadius=1.20 m; turret ring mounts part_halftrack_turret at X=-0.580, Z=0.880 m, scale=0.78).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_halftrack.py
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


def _make_weathered_mat(name: str, base_rgb, roughness: float = 0.64, metallic: float = 0.34, amp: float = 0.14):
    """Procedural brushed industrial patina for protected interior geometry."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[1].position = 0.78
    lo = tuple(max(0.0, c * (1.0 - amp)) for c in base_rgb)
    hi = tuple(min(1.0, c * (1.0 + amp)) for c in base_rgb)
    ramp.color_ramp.elements[0].color = (*lo, 1.0)
    ramp.color_ramp.elements[1].color = (*hi, 1.0)
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _add_annular_ring(b: HeroSceneBuilder, name: str, cx: float, cy: float,
                      z0: float, z1: float, r_in: float, r_out: float,
                      segs: int, mat, smooth_deg: float = 35.0, uv_weight: float = 0.35):
    """Closed manifold hollow cylinder ring with zero coplanar caps."""
    bm = bmesh.new()
    ob, ot, ib, it = [], [], [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        ob.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z0)))
        ot.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z1)))
        ib.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z0)))
        it.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))  # outer wall
        bm.faces.new((ib[j], ib[i], it[i], it[j]))  # inner wall
        bm.faces.new((ot[i], ot[j], it[j], it[i]))  # top annulus
        bm.faces.new((ib[i], ib[j], ob[j], ob[i]))  # bottom annulus
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=smooth_deg, uv_weight=uv_weight)


def _poly_arc_pts(centers_r, n_arc: int = 8):
    """Build smooth CCW outer loop wrapping convex hull of circles [(cx, cz, r, a0_deg, a1_deg)]."""
    pts = []
    for cx, cz, r, a0, a1 in centers_r:
        for i in range(n_arc + 1):
            a = math.radians(a0 + (a1 - a0) * (i / float(n_arc)))
            pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    return pts


def _add_front_wheel(b: HeroSceneBuilder, tag: str, cy: float, rubber, steel, iron):
    cx, cz = 0.84, 0.255
    r_tire = 0.240
    half_w = 0.088
    # Main rubber tire cylinder (cleat lug tips add +0.015 -> outer Z=0.000!)
    b.add_cylinder(f"fwh_tire_{tag}", (cx, cy, cz), r_tire, r_tire, half_w * 2.0, 20, rubber,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.52)
    # 20 sculpted chunky cross-lug tread blocks
    bm = bmesh.new()
    n_lugs = 20
    for i in range(n_lugs):
        a = (2.0 * math.pi * i) / n_lugs
        px = cx + math.cos(a) * (r_tire + 0.007)
        pz = cz + math.sin(a) * (r_tire + 0.007)
        m = (
            Matrix.Translation((px, cy, pz))
            @ Matrix.Rotation(-a, 4, "Y")
            @ Matrix.Diagonal((0.016, half_w * 1.98, 0.032, 1.0))
        )
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"fwh_lugs_{tag}", bm, rubber, smooth_angle_deg=24.0, uv_weight=0.38)
    # Dished steel rim & outer hub cap
    sign = 1.0 if cy > 0 else -1.0
    b.add_cylinder(f"fwh_rim_{tag}", (cx, cy + sign * 0.018, cz), 0.132, 0.132, half_w * 1.72, 14, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.26)
    b.add_cylinder(f"fwh_hub_{tag}", (cx, cy + sign * 0.072, cz), 0.056, 0.048, 0.065, 10, iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.10)


def _add_halftrack_belt(b: HeroSceneBuilder, tag: str, cy: float, rubber, steel, iron, dark_rec):
    """Classic WWII trapezoidal half-track crawler belt wrapping high front sprocket, rear idler & 4 bogies."""
    half_w = 0.098
    y0, y1 = cy - half_w, cy + half_w
    # Outer loop (front high sprocket (-0.12, 0.24, r=0.145), rear high idler (-1.02, 0.23, r=0.135),
    # low ground run (-0.82, 0.108, r=0.094) -> (-0.30, 0.108, r=0.094))
    p_out = _poly_arc_pts([
        (-0.12, 0.235, 0.142, 95.0, -38.0),    # front sprocket upper-to-front
        (-0.30, 0.108, 0.094, -38.0, -90.0),   # front lower bogie drop
        (-0.82, 0.108, 0.094, -90.0, -142.0),  # rear lower bogie drop
        (-1.02, 0.228, 0.134, -142.0, -265.0), # rear idler curve up
    ], n_arc=6)
    # Build inner loop offset cleanly inward toward track center (-0.56, 0.20)
    p_in = []
    for x, z in p_out:
        dx, dz = -0.56 - x, 0.21 - z
        dl = max(1e-4, math.hypot(dx, dz))
        p_in.append((x + dx / dl * 0.024, z + dz / dl * 0.024))

    n = len(p_out)
    bm = bmesh.new()
    vo0 = [bm.verts.new((x, y0, z)) for x, z in p_out]
    vo1 = [bm.verts.new((x, y1, z)) for x, z in p_out]
    vi0 = [bm.verts.new((x, y0, z)) for x, z in p_in]
    vi1 = [bm.verts.new((x, y1, z)) for x, z in p_in]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo0[i], vo0[j], vo1[j], vo1[i]))
        bm.faces.new((vi1[i], vi1[j], vi0[j], vi0[i]))
        bm.faces.new((vo0[j], vo0[i], vi0[i], vi0[j]))
        bm.faces.new((vo1[i], vo1[j], vi1[j], vi1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"ht_belt_{tag}", bm, rubber, smooth_angle_deg=35.0, uv_weight=0.68)

    # 26 transverse grouser cleats wrapping outer belt (bottom tip strictly hits Z=0.000!)
    cl = [0.0]
    for i in range(n):
        ax, az = p_out[i]
        bx, bz = p_out[(i + 1) % n]
        cl.append(cl[-1] + math.hypot(bx - ax, bz - az))
    total_len = cl[-1]
    bm_c = bmesh.new()
    n_cleats = 26
    for ci in range(n_cleats):
        s_t = (ci / float(n_cleats)) * total_len
        idx = 0
        while idx < n - 1 and cl[idx + 1] < s_t:
            idx += 1
        j = (idx + 1) % n
        f = (s_t - cl[idx]) / max(1e-5, cl[idx + 1] - cl[idx])
        px = p_out[idx][0] + (p_out[j][0] - p_out[idx][0]) * f
        pz = p_out[idx][1] + (p_out[j][1] - p_out[idx][1]) * f
        tx, tz = p_out[j][0] - p_out[idx][0], p_out[j][1] - p_out[idx][1]
        tl = max(1e-5, math.hypot(tx, tz))
        nx, nz = tz / tl, -tx / tl
        if nx * (px + 0.56) + nz * (pz - 0.21) < 0:
            nx, nz = -nx, -nz
        ang = math.atan2(nz, nx)
        m = (
            Matrix.Translation((px + nx * 0.007, cy, pz + nz * 0.007))
            @ Matrix.Rotation(-ang, 4, "Y")
            @ Matrix.Diagonal((0.014, half_w * 2.02, 0.022, 1.0))
        )
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    b._finish_bm(f"ht_cleat_{tag}", bm_c, iron, smooth_angle_deg=24.0, uv_weight=0.45)

    # Inner dark suspension plate, front sprocket, rear idler, 4 bogie wheels & return roller
    b.add_box(f"ht_back_{tag}", (-0.56, cy, 0.205), (0.86, half_w * 1.15, 0.16), dark_rec, bevel=0.0, uv_weight=0.28)
    b.add_cylinder(f"ht_spr_{tag}", (-0.12, cy, 0.235), 0.118, 0.118, half_w * 1.72, 14, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.26)
    b.add_cylinder(f"ht_idl_{tag}", (-1.02, cy, 0.228), 0.110, 0.110, half_w * 1.72, 14, iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.24)
    for bi, bx in enumerate((-0.82, -0.646, -0.473, -0.30)):
        b.add_cylinder(f"ht_bog_{tag}_{bi}", (bx, cy, 0.108), 0.072, 0.072, half_w * 1.66, 12, steel,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.12)
    b.add_cylinder(f"ht_ret_{tag}", (-0.56, cy, 0.308), 0.044, 0.044, half_w * 1.60, 8, iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)
    # Suspension horizontal bogie frame bar
    sign = 1.0 if cy > 0 else -1.0
    b.add_box(f"ht_bar_{tag}", (-0.56, cy + sign * (half_w * 0.72), 0.185), (0.64, 0.044, 0.056), steel, bevel=0.005, uv_weight=0.20)


def _add_prism_y(b: HeroSceneBuilder, name: str, pts_xz, y0: float, y1: float, mat,
                 smooth_deg: float = 28.0, uv_weight: float = 0.85):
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


def _add_i_beam(b: HeroSceneBuilder, tag: str, cy: float, cz: float, steel, iron):
    """Long heavy steel I-beam girder strapped atop right bed side (X=-1.16..-0.02)."""
    b.add_box(f"ibm_w_{tag}", (-0.59, cy, cz), (1.14, 0.024, 0.105), iron, bevel=0.002, uv_weight=0.24)
    b.add_box(f"ibm_t_{tag}", (-0.59, cy, cz + 0.058), (1.14, 0.095, 0.022), steel, bevel=0.002, uv_weight=0.26)
    b.add_box(f"ibm_b_{tag}", (-0.59, cy, cz - 0.058), (1.14, 0.095, 0.022), steel, bevel=0.002, uv_weight=0.26)


def build_hero_veh_halftrack(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_halftrack_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    iron = _make_mat("Mat_HT_Iron", (0.068, 0.072, 0.078), roughness=0.58, metallic=0.48)
    steel = _make_mat("Mat_HT_Steel", (0.095, 0.102, 0.110), roughness=0.54, metallic=0.50)
    rubber = _make_mat("Mat_HT_Rubber", (0.042, 0.044, 0.048), roughness=0.90, metallic=0.04)
    crate_mat = _make_weathered_mat("Mat_HT_Crate", (0.145, 0.150, 0.106), roughness=0.86, metallic=0.06, amp=0.12)
    drum_mat = _make_weathered_mat("Mat_HT_Drum", (0.102, 0.106, 0.110), roughness=0.70, metallic=0.28, amp=0.14)
    ped_steel = _make_weathered_mat("Mat_HT_PedSteel", (0.095, 0.101, 0.112), roughness=0.62, metallic=0.34, amp=0.16)
    ped_iron = _make_weathered_mat("Mat_HT_PedIron", (0.068, 0.072, 0.080), roughness=0.66, metallic=0.34, amp=0.14)
    gun_well = _make_mat("Mat_HT_GunWell", (0.016, 0.017, 0.020), roughness=0.94, metallic=0.05)
    dark_rec = _make_mat("Mat_HT_DarkRecess", (0.032, 0.035, 0.040), roughness=0.92, metallic=0.05)
    warm_light = _make_mat(
        "Mat_HT_WarmLight", (1.0, 0.80, 0.36), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.80, 0.36), emit_strength=1.65,
    )

    b = HeroSceneBuilder("StudioHero_veh_halftrack")

    # 1. Front steering axle, differential & chunky lugged off-road tires (Z=0.000..0.510)
    b.add_cylinder("axle_front", (0.84, 0.0, 0.255), 0.034, 0.034, 0.86, 10, iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.18)
    bm_df = bmesh.new()
    bmesh.ops.create_uvsphere(bm_df, u_segments=10, v_segments=8, radius=0.088,
                              matrix=Matrix.Translation((0.84, 0.0, 0.255)))
    b._finish_bm("diff_front", bm_df, iron, smooth_angle_deg=55.0, uv_weight=0.14)
    _add_front_wheel(b, "R", -0.44, rubber, steel, iron)
    _add_front_wheel(b, "L", 0.44, rubber, steel, iron)

    # 2. Rear trapezoidal half-track crawler belts & rear axle differential
    _add_halftrack_belt(b, "R", -0.43, rubber, steel, iron, dark_rec)
    _add_halftrack_belt(b, "L", 0.43, rubber, steel, iron, dark_rec)
    b.add_cylinder("axle_rear", (-0.56, 0.0, 0.225), 0.042, 0.042, 0.72, 10, iron,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.16)
    bm_dr = bmesh.new()
    bmesh.ops.create_uvsphere(bm_dr, u_segments=10, v_segments=8, radius=0.105,
                              matrix=Matrix.Translation((-0.56, 0.0, 0.225)))
    b._finish_bm("diff_rear", bm_dr, iron, smooth_angle_deg=55.0, uv_weight=0.16)

    # 3. Steel chassis rails, front bumper with shackles, hood, slatted radiator & fenders
    for side in (-1.0, 1.0):
        b.add_box(f"rail_{side:.0f}", (0.0, side * 0.24, 0.34), (2.28, 0.068, 0.11), iron, bevel=0.005, uv_weight=0.45)
    b.add_box("bumper_f", (1.165, 0.0, 0.34), (0.085, 1.06, 0.095), steel, bevel=0.008, uv_weight=0.42)
    for side in (-1.0, 1.0):
        b.add_box(f"shackle_f_{side:.0f}", (1.215, side * 0.26, 0.335), (0.048, 0.052, 0.072), iron, bevel=0.004, uv_weight=0.08)

    # Sloped beveled armored engine hood & vertical slatted radiator grille
    _add_prism_y(b, "hood_body", [
        (0.54, 0.38), (1.12, 0.38), (1.12, 0.61), (0.54, 0.69),
    ], -0.31, 0.31, steel, smooth_deg=26.0, uv_weight=0.72)
    b.add_box("rad_frame", (1.122, 0.0, 0.505), (0.046, 0.44, 0.24), iron, bevel=0.005, uv_weight=0.28)
    b.add_box("rad_back", (1.126, 0.0, 0.505), (0.022, 0.36, 0.19), dark_rec, bevel=0.0, uv_weight=0.22)
    for bi in range(7):
        by = -0.15 + bi * 0.050
        b.add_box(f"rad_bar_{bi}", (1.142, by, 0.505), (0.014, 0.018, 0.20), steel, bevel=0.0, uv_weight=0.05)

    # Flared armored front wheel fenders, side running boards & round halogen headlights
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_prism_y(b, f"fend_{st}", [
            (0.53, 0.46), (0.64, 0.55), (1.03, 0.55), (1.12, 0.45),
            (1.06, 0.43), (1.00, 0.50), (0.66, 0.50), (0.58, 0.42),
        ], side * 0.31 - 0.10 if side < 0 else side * 0.31,
           side * 0.31 if side < 0 else side * 0.31 + 0.10,
           steel, smooth_deg=28.0, uv_weight=0.38)
        b.add_box(f"rboard_{st}", (0.30, side * 0.46, 0.36), (0.48, 0.14, 0.036), iron, bevel=0.004, uv_weight=0.18)
        # Round armored fender headlights
        b.add_cylinder(f"hl_can_{st}", (1.075, side * 0.41, 0.545), 0.056, 0.050, 0.09, 12, iron,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.12)
        b.add_cylinder(f"hl_ln_{st}", (1.122, side * 0.41, 0.545), 0.042, 0.042, 0.018, 12, warm_light,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.10)

    # 4. Sloped riveted armored cab + armored vision-slit visors + round commander roof hatch
    _add_prism_y(b, "cab_hull", [
        (0.02, 0.37), (0.56, 0.37), (0.56, 0.67), (0.41, 0.94), (0.02, 0.94),
    ], -0.44, 0.44, steel, smooth_deg=26.0, uv_weight=1.05)
    # Recessed dark front vision slits + armored brow frames
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"vis_fr_{st}", (0.495, side * 0.18, 0.805), (0.042, 0.24, 0.095), iron, rot=(0.0, -0.50, 0.0), bevel=0.004, uv_weight=0.12)
        b.add_box(f"vis_sl_{st}", (0.512, side * 0.18, 0.805), (0.020, 0.19, 0.036), dark_rec, rot=(0.0, -0.50, 0.0), bevel=0.0, uv_weight=0.08)
        # Side door panel & horizontal side vision slit
        b.add_box(f"door_f_{st}", (0.28, side * 0.446, 0.65), (0.38, 0.018, 0.48), iron, bevel=0.003, uv_weight=0.22)
        b.add_box(f"dvis_{st}", (0.29, side * 0.456, 0.805), (0.18, 0.016, 0.052), dark_rec, bevel=0.0, uv_weight=0.08)
    # Slightly raised cab roof plate + round bolted commander hatch (left roof side)
    b.add_box("cab_roof", (0.22, 0.0, 0.952), (0.38, 0.80, 0.028), iron, bevel=0.006, uv_weight=0.45)
    b.add_cylinder("cab_hatch", (0.23, 0.18, 0.972), 0.115, 0.105, 0.030, 14, steel, uv_weight=0.18)

    # 5. Rear ribbed armored cargo bed + olive ammo crates + 4 fuel drums + 2 strapped I-beams
    b.add_box("bed_floor", (-0.60, 0.0, 0.46), (1.16, 1.08, 0.08), iron, bevel=0.006, uv_weight=0.78)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"bed_w_{st}", (-0.60, side * 0.515, 0.66), (1.16, 0.052, 0.34), steel, bevel=0.006, uv_weight=0.68)
        for ri in range(5):
            rx = -1.08 + ri * 0.24
            b.add_box(f"bed_rb_{st}_{ri}", (rx, side * 0.548, 0.66), (0.036, 0.022, 0.32), iron, bevel=0.002, uv_weight=0.08)
    # Rear tailgate + front headboard + tailgate vertical ribs (sealed corners, 2mm Z offset avoids coplanar top Z-fighting)
    b.add_box("bed_tail", (-1.16, 0.0, 0.659), (0.056, 1.084, 0.338), steel, bevel=0.006, uv_weight=0.52)
    b.add_box("bed_head", (-0.04, 0.0, 0.659), (0.056, 1.084, 0.338), steel, bevel=0.006, uv_weight=0.45)
    for ry in (-0.32, 0.0, 0.32):
        b.add_box(f"tail_rb_{ry:.2f}", (-1.192, ry, 0.66), (0.022, 0.036, 0.32), iron, bevel=0.002, uv_weight=0.08)

    # 5b. Integrated bed-centered armored bolted turret ring pedestal (X=-0.580, Y=0.000, top Z=0.880 m)
    # Matches SimBridgeNode.cs partKind=2 mount (ox=-0.58, ty=0.88, scale=0.78 -> turret ring_base r=0.378 m).
    px, py = -0.580, 0.0
    _add_annular_ring(b, "ped_skirt", px, py, 0.500, 0.548, 0.348, 0.366, 20, ped_iron, uv_weight=0.22)
    _add_annular_ring(b, "ped_drum", px, py, 0.500, 0.835, 0.340, 0.352, 24, ped_steel, uv_weight=0.68)
    # 4 bolted structural cross-beams anchoring pedestal cleanly to bed floor & walls (strictly below well_floor Z=0.755)
    b.add_box("ped_beam_y", (px, py, 0.6225), (0.108, 0.974, 0.245), ped_iron, bevel=0.005, uv_weight=0.36)
    b.add_box("ped_beam_x", (px, py, 0.6225), (1.040, 0.108, 0.245), ped_iron, bevel=0.005, uv_weight=0.36)
    for gi, ang_deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        gx, gy = px + ca * 0.395, py + sa * 0.395
        b.add_box(f"ped_gus_{gi}", (gx, gy, 0.630), (0.125, 0.036, 0.265), ped_iron,
                  rot=(0.0, 0.0, ang), bevel=0.003, uv_weight=0.10)
    # Stepped bolted circular azimuth bearing flange (top seat strictly Z=0.880 m)
    _add_annular_ring(b, "ped_flange_lo", px, py, 0.835, 0.858, 0.340, 0.412, 32, ped_iron, uv_weight=0.32)
    _add_annular_ring(b, "ped_flange_hi", px, py, 0.858, 0.880, 0.340, 0.402, 32, ped_steel, uv_weight=0.34)
    # 16 proud hex mounting bolts outside r=0.378 m turret base ring (r_bolt=0.0095 -> inner 0.381, outer 0.400)
    for bi in range(16):
        ba = (2.0 * math.pi * bi) / 16.0
        bx = px + math.cos(ba) * 0.3905
        by = py + math.sin(ba) * 0.3905
        b.add_cylinder(f"ped_bolt_{bi}", (bx, by, 0.8835), 0.0095, 0.0095, 0.011, 6, ped_iron, uv_weight=0.02)
    # Recessed soot-dark circular gun well inside pedestal (visible when turret unmounted)
    _add_annular_ring(b, "well_liner", px, py, 0.765, 0.879, 0.328, 0.340, 24, ped_iron, uv_weight=0.28)
    b.add_cylinder("well_floor", (px, py, 0.765), 0.330, 0.330, 0.020, 24, gun_well, uv_weight=0.24)

    # Low-profile zero-clipping field stowage in 4 bed corners (Z <= 0.820 m, strictly outside r=0.415 m)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        cy_c = side * 0.355
        b.add_box(f"crate_f_{tag}", (-0.155, cy_c, 0.645), (0.170, 0.220, 0.290), crate_mat, bevel=0.006, uv_weight=0.28)
        b.add_box(f"crate_lid_{tag}", (-0.155, cy_c, 0.788), (0.178, 0.228, 0.024), crate_mat, bevel=0.003, uv_weight=0.10)
        b.add_box(f"crate_clasp_{tag}", (-0.243, cy_c, 0.765), (0.012, 0.044, 0.048), ped_iron, bevel=0.001, uv_weight=0.03)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        dy_d = side * 0.365
        b.add_cylinder(f"drum_r_{tag}", (-1.035, dy_d, 0.655), 0.095, 0.095, 0.310, 14, drum_mat, uv_weight=0.26)
        for rz in (0.595, 0.715):
            b.add_cylinder(f"drb_r_{tag}_{rz:.3f}", (-1.035, dy_d, rz), 0.099, 0.099, 0.018, 14, ped_iron, uv_weight=0.05)
        b.add_cylinder(f"dbung_r_{tag}", (-1.015, dy_d - side * 0.032, 0.814), 0.022, 0.022, 0.012, 8, ped_iron, uv_weight=0.02)

    out_glb = b.finalize_and_bake(
        stem="veh_halftrack",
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
    build_hero_veh_halftrack()
