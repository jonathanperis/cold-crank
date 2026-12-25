#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #33: Medium Tank (`veh_medium_tank`).

Matches docs/concepts/assets/veh_medium_tank_turnaround.jpg 1:1.
Turretless chassis hull — `part_tank_turret` dynamically mounts flush on the widened collar at (0, 0.87, 0), scale=0.82.
Vehicle orientation invariant:
  - +X = Vehicle FRONT (sloped glacis, driver slit left/+Y, headlights, bow shackles)
  - -X = Vehicle REAR (fender mufflers, twin vertical stacks, rear fuel drum, crossed tow cable)
  - -Y = RIGHT flank, +Y = LEFT flank, +Z = UP (grounded strictly at Z=0.000)
Target bounds: ~2.60 × 1.54 × 1.08 m (matches legacy 2.601 × 1.545 × 1.082 m & radius=1.35 m).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_medium_tank.py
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


def _make_mat(name: str, base_color, roughness: float = 0.68, metallic: float = 0.42,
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


def _make_weathered_mat(name: str, base_rgb, roughness: float = 0.68, metallic: float = 0.34, amp: float = 0.14):
    """Procedural weathered slate-steel patina for protected turret race collar & deck hatches."""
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


def _poly_arc_pts(centers_r, n_arc: int = 7):
    pts = []
    for cx, cz, r, a0, a1 in centers_r:
        for i in range(n_arc + 1):
            a = math.radians(a0 + (a1 - a0) * (i / float(n_arc)))
            pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    return pts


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


def _add_angled_cyl(b: HeroSceneBuilder, name: str, p0, p1, radius: float, segs: int, mat, uv_weight: float = 0.14):
    a, c = Vector(p0), Vector(p1)
    d = c - a
    mid = (a + c) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=d.length
    )
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=uv_weight)


def _add_hollow_ring_z(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float, z1: float,
                       r_in: float, r_out: float, segs: int, mat, uv_weight: float = 0.50):
    bm = bmesh.new()
    bo, bi, to, ti = [], [], [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        bo.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z0)))
        bi.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z0)))
        to.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z1)))
        ti.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bo[i], bo[j], to[j], to[i]))
        bm.faces.new((bi[j], bi[i], ti[i], ti[j]))
        bm.faces.new((to[i], to[j], ti[j], ti[i]))
        bm.faces.new((bo[j], bo[i], bi[i], bi[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=35.0, uv_weight=uv_weight)


def _add_tank_track(b: HeroSceneBuilder, tag: str, cy: float, rubber, steel, slate, dark_rec):
    """Wide heavy medium-tank crawler track with 5 spoked road wheels & 4 return rollers."""
    half_w = 0.148
    y0, y1 = cy - half_w, cy + half_w
    p_out = _poly_arc_pts([
        (1.08, 0.365, 0.160, 100.0, -38.0),    # front drive sprocket
        (0.74, 0.175, 0.155, -38.0, -90.0),    # front road wheel
        (-0.74, 0.175, 0.155, -90.0, -142.0),  # rear road wheel
        (-1.08, 0.360, 0.156, -142.0, -260.0), # rear idler
    ], n_arc=6)
    p_in = []
    for x, z in p_out:
        dx, dz = 0.0 - x, 0.30 - z
        dl = max(1e-4, math.hypot(dx, dz))
        p_in.append((x + dx / dl * 0.026, z + dz / dl * 0.026))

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
    b._finish_bm(f"tk_belt_{tag}", bm, rubber, smooth_angle_deg=35.0, uv_weight=0.82)

    # 42 transverse grouser cleats (bottom hits Z=0.000: 0.175 - 0.155 - 0.020 = 0.000!)
    cl = [0.0]
    for i in range(n):
        ax, az = p_out[i]
        bx, bz = p_out[(i + 1) % n]
        cl.append(cl[-1] + math.hypot(bx - ax, bz - az))
    total_len = cl[-1]
    bm_c = bmesh.new()
    n_cleats = 42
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
        if nx * px + nz * (pz - 0.30) < 0:
            nx, nz = -nx, -nz
        ang = math.atan2(nz, nx)
        m = (
            Matrix.Translation((px + nx * 0.010, cy, pz + nz * 0.010))
            @ Matrix.Rotation(-ang, 4, "Y")
            @ Matrix.Diagonal((0.020, half_w * 2.02, 0.026, 1.0))
        )
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    b._finish_bm(f"tk_cleat_{tag}", bm_c, steel, smooth_angle_deg=24.0, uv_weight=0.56)

    # Dark inner backing wall + sprocket + idler + 5 spoked road wheels + 4 return rollers
    sign = 1.0 if cy > 0 else -1.0
    b.add_box(f"tk_back_{tag}", (0.0, cy - sign * 0.02, 0.34), (1.84, half_w * 1.12, 0.30), dark_rec, bevel=0.0, uv_weight=0.40)
    b.add_cylinder(f"tk_spr_{tag}", (1.08, cy, 0.365), 0.138, 0.138, half_w * 1.72, 14, slate,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.28)
    b.add_cylinder(f"tk_idl_{tag}", (-1.08, cy, 0.360), 0.134, 0.134, half_w * 1.72, 14, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.28)
    for wi, wx in enumerate((-0.74, -0.37, 0.0, 0.37, 0.74)):
        b.add_cylinder(f"tk_rw_{tag}_{wi}", (wx, cy, 0.175), 0.134, 0.134, half_w * 1.72, 14, slate,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.20)
        b.add_cylinder(f"tk_hb_{tag}_{wi}", (wx, cy + sign * (half_w * 0.86), 0.175), 0.044, 0.040, 0.036, 10, steel,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.06)
    for ri, rx in enumerate((-0.60, -0.20, 0.20, 0.60)):
        b.add_cylinder(f"tk_rr_{tag}_{ri}", (rx, cy, 0.470), 0.044, 0.044, half_w * 1.66, 8, steel,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)


def _add_crossed_tow_cable(b: HeroSceneBuilder, steel):
    """Figure-8 crossed steel tow cable across rear bulkhead (offset cleanly to avoid Z-fight)."""
    p_a = [Vector((-1.168, -0.39, 0.67)), Vector((-1.174, 0.0, 0.61)), Vector((-1.168, 0.39, 0.55))]
    p_b = [Vector((-1.168, -0.39, 0.55)), Vector((-1.158, 0.0, 0.61)), Vector((-1.168, 0.39, 0.67))]
    for tag, pts in (("a", p_a), ("b", p_b)):
        for i in range(2):
            _add_angled_cyl(b, f"tc_{tag}_{i}", pts[i], pts[i + 1], 0.016, 8, steel, uv_weight=0.06)
    for side, zc in ((-1.0, 0.61), (1.0, 0.61)):
        b.add_cylinder(f"tc_eye_{side:.0f}", (-1.166, side * 0.40, zc), 0.046, 0.046, 0.024, 10, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.06)


def build_hero_veh_medium_tank(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_medium_tank_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    slate = _make_mat("Mat_MT_Slate", (0.145, 0.160, 0.175), roughness=0.66, metallic=0.38)
    steel = _make_mat("Mat_MT_Steel", (0.095, 0.102, 0.110), roughness=0.60, metallic=0.46)
    collar_slate = _make_weathered_mat("Mat_MT_CollarSlate", (0.140, 0.156, 0.172), roughness=0.68, metallic=0.34, amp=0.14)
    collar_steel = _make_weathered_mat("Mat_MT_CollarSteel", (0.098, 0.106, 0.116), roughness=0.66, metallic=0.38, amp=0.14)
    drum_blue = _make_mat("Mat_MT_DrumBlue", (0.105, 0.145, 0.168), roughness=0.72, metallic=0.30)
    rubber = _make_mat("Mat_MT_Rubber", (0.042, 0.044, 0.048), roughness=0.90, metallic=0.04)
    dark_rec = _make_mat("Mat_MT_DarkRecess", (0.028, 0.030, 0.034), roughness=0.92, metallic=0.05)
    warm_light = _make_mat(
        "Mat_MT_WarmLight", (1.0, 0.80, 0.36), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.80, 0.36), emit_strength=1.65,
    )

    b = HeroSceneBuilder("StudioHero_veh_medium_tank")

    # 1. Wide heavy crawler tracks (5 spoked road wheels + 4 return rollers, Z=0.000..0.54)
    _add_tank_track(b, "R", -0.61, rubber, steel, slate, dark_rec)
    _add_tank_track(b, "L", 0.61, rubber, steel, slate, dark_rec)

    # 2. Lower armored tub, overhanging track fenders, mudflaps & sloped upper casemate hull
    _add_prism_y(b, "hull_tub", [
        (-1.14, 0.24), (0.98, 0.24), (1.16, 0.46), (1.04, 0.56), (-1.14, 0.56),
    ], -0.46, 0.46, steel, smooth_deg=26.0, uv_weight=1.10)
    _add_prism_y(b, "hull_upper", [
        (-1.14, 0.54), (1.04, 0.54), (0.58, 0.80), (-1.14, 0.80),
    ], -0.495, 0.495, slate, smooth_deg=26.0, uv_weight=1.45)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"fend_{st}", (0.0, side * 0.615, 0.580), (2.48, 0.30, 0.038), slate, bevel=0.006, uv_weight=0.72)
        b.add_box(f"flap_f_{st}", (1.26, side * 0.615, 0.535), (0.10, 0.30, 0.032), steel,
                  rot=(0.0, 0.65, 0.0), bevel=0.004, uv_weight=0.14)
        b.add_box(f"flap_r_{st}", (-1.26, side * 0.615, 0.535), (0.10, 0.30, 0.032), steel,
                  rot=(0.0, -0.65, 0.0), bevel=0.004, uv_weight=0.14)
        # Long beveled fender stowage pannier box
        b.add_box(f"stow_{st}", (0.04, side * 0.625, 0.680), (0.78, 0.22, 0.168), slate, bevel=0.012, uv_weight=0.52)
        # Side louvered intake grille behind stowage box
        b.add_box(f"sgr_cav_{st}", (-0.52, side * 0.498, 0.715), (0.28, 0.022, 0.12), dark_rec, bevel=0.0, uv_weight=0.12)
        for li in range(4):
            b.add_box(f"sgr_sl_{st}_{li}", (-0.52, side * 0.508, 0.675 + li * 0.026), (0.26, 0.012, 0.010), steel, bevel=0.0, uv_weight=0.04)

    # 3. Front glacis details: driver vision slit housing facing +X (+Y / LEFT), twin hooded headlights, bow shackles
    b.add_box("drv_hood", (0.785, 0.20, 0.682), (0.145, 0.23, 0.076), steel, bevel=0.005, uv_weight=0.14)
    b.add_box("drv_slit", (0.860, 0.20, 0.684), (0.016, 0.17, 0.026), dark_rec, bevel=0.0, uv_weight=0.08)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_cylinder(f"hl_can_{st}", (0.972, side * 0.32, 0.585), 0.054, 0.050, 0.115, 12, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.10)
        b.add_cylinder(f"hl_ln_{st}", (1.028, side * 0.32, 0.585), 0.041, 0.041, 0.018, 12, warm_light,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.09)
        b.add_box(f"shk_f_{st}", (1.12, side * 0.32, 0.355), (0.068, 0.052, 0.088), steel, bevel=0.005, uv_weight=0.09)

    # 4. Roof deck hatches, rear louvered engine vents & widened bolted circular turret race collar
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        # Shifted forward-outboard to clear widened r=0.490 m collar (inner corner r=0.495 m)
        b.add_box(f"hatch_{st}", (0.490, side * 0.365, 0.814), (0.160, 0.175, 0.028), collar_slate, bevel=0.005, uv_weight=0.18)
        b.add_box(f"evnt_{st}", (-0.78, side * 0.28, 0.808), (0.34, 0.24, 0.024), dark_rec, bevel=0.0, uv_weight=0.20)
        for li in range(5):
            b.add_box(f"evnt_s_{st}_{li}", (-0.91 + li * 0.065, side * 0.28, 0.818), (0.020, 0.22, 0.012), steel, bevel=0.0, uv_weight=0.04)

    # Widened bolted turret race collar centered at (0.000, 0.000), top Z=0.870 m
    # Matches SimBridgeNode.cs VehicleMediumTank mount (px, 0.87f, pz, scale=0.82 -> turret ring_base r=0.461 m).
    _add_hollow_ring_z(b, "tur_skirt", 0.0, 0.0, 0.798, 0.836, 0.388, 0.490, 32, collar_slate, uv_weight=0.32)
    _add_hollow_ring_z(b, "tur_collar", 0.0, 0.0, 0.836, 0.870, 0.388, 0.484, 32, collar_steel, uv_weight=0.52)
    # 24 proud hex mounting bolts outside r=0.4608 m turret base ring (r_bolt=0.0085 -> 0.4645..0.4815)
    for bi in range(24):
        ba = (2.0 * math.pi * bi) / 24.0
        bx = math.cos(ba) * 0.473
        by = math.sin(ba) * 0.473
        b.add_cylinder(f"tur_bolt_{bi}", (bx, by, 0.8735), 0.0085, 0.0085, 0.011, 6, collar_steel, uv_weight=0.02)
    b.add_cylinder("tur_well_flr", (0.0, 0.0, 0.625), 0.394, 0.394, 0.036, 24, dark_rec, uv_weight=0.30)
    _add_hollow_ring_z(b, "tur_well_wal", 0.0, 0.0, 0.625, 0.866, 0.380, 0.392, 28, dark_rec, uv_weight=0.30)
    bm_gt = bmesh.new()
    for gi in range(28):
        a = (2.0 * math.pi * gi) / 28.0
        px = math.cos(a) * 0.376
        py = math.sin(a) * 0.376
        m = Matrix.Translation((px, py, 0.834)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.022, 0.024, 0.046, 1.0))
        bmesh.ops.create_cube(bm_gt, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_gt, faces=bm_gt.faces)
    b._finish_bm("tur_teeth", bm_gt, collar_steel, smooth_angle_deg=24.0, uv_weight=0.22)

    # 5. Rear fender mufflers, twin vertical curved exhaust stacks, rear fuel drum & tow cable
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_cylinder(f"muf_{st}", (-0.84, side * 0.625, 0.688), 0.082, 0.082, 0.38, 12, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.24)
        _add_angled_cyl(b, f"ex_elb_{st}", (-1.02, side * 0.625, 0.688), (-1.08, side * 0.46, 0.72), 0.030, 10, steel, uv_weight=0.07)
        b.add_cylinder(f"ex_shd_{st}", (-1.08, side * 0.46, 0.85), 0.044, 0.044, 0.28, 12, steel, uv_weight=0.16)
        b.add_cylinder(f"ex_pip_{st}", (-1.08, side * 0.46, 1.02), 0.028, 0.026, 0.10, 10, steel, uv_weight=0.07)
        _add_angled_cyl(b, f"ex_tip_{st}", (-1.08, side * 0.46, 1.05), (-1.135, side * 0.46, 1.105), 0.027, 10, steel, uv_weight=0.06)
        b.add_cylinder(f"ex_br_{st}", (-1.134, side * 0.46, 1.104), 0.020, 0.020, 0.014, 10, dark_rec,
                       rot=(0.0, -0.78, 0.0), uv_weight=0.04)

    # Transverse external cylindrical fuel drum in twin steel cradles/straps
    b.add_cylinder("rear_drum", (-0.88, 0.0, 0.925), 0.115, 0.115, 0.44, 14, drum_blue,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.38)
    for dy in (-0.14, 0.14):
        b.add_cylinder(f"drum_str_{dy:.2f}", (-0.88, dy, 0.925), 0.122, 0.122, 0.026, 14, steel,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.07)
        b.add_box(f"drum_crd_{dy:.2f}", (-0.88, dy, 0.822), (0.19, 0.040, 0.065), steel, bevel=0.004, uv_weight=0.08)

    # Crossed figure-8 tow cable, rear lower service hatch & twin rear tow shackles
    _add_crossed_tow_cable(b, steel)
    b.add_box("rear_hatch", (-1.152, 0.0, 0.395), (0.030, 0.34, 0.20), slate, bevel=0.004, uv_weight=0.14)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"shk_r_{st}", (-1.168, side * 0.32, 0.355), (0.064, 0.052, 0.088), steel, bevel=0.005, uv_weight=0.09)

    out_glb = b.finalize_and_bake(
        stem="veh_medium_tank",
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
    build_hero_veh_medium_tank()
