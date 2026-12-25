#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #26: Ammo Factory (`bld_ammo_factory`).

Matches docs/concepts/assets/bld_ammo_factory_turnaround.jpg 1:1, strictly grounded at Z=0.000
and cleanly inside ±2.15 × ±2.15 m collision bounds (~3.04 × 3.16 × 4.00 m):
  - Cruciform stepped poured-concrete foundation plinth + 3-riser front loading steps
  - Brutalist concrete munitions hall braced by 4 dramatic sloped counterfort buttresses per side
  - Snow-blanketed sloped side aisle roofs, raised clerestory monitor (amber front/mid bays, dark
    rear bay) & louvered ridge ventilator monitor
  - Front (-Y) overhead steel sliding-door track, twin heavy riveted doors slightly ajar over
    warm-lit factory interior, centered hooded amber bulkhead lamp & 5 stacked munitions crates
  - Rear (+Y) dark riveted cast-iron furnace annex with bolted corner flanges & hatches topped by
    a tall tapered banded cylindrical smokestack with hollow soot-black flared crown rim
  - Sculpted Arctic snow cushions along roofs, between buttresses & along plinth flanks

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_ammo_factory.py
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


def _make_mat(name: str, base_color, roughness: float = 0.85, metallic: float = 0.02,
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


def _make_noisy_mat(name: str, base_color, amp: float, scale: float,
                    roughness: float = 0.88, metallic: float = 0.02):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (
        base_color[0] * (1.0 - amp),
        base_color[1] * (1.0 - amp),
        base_color[2] * (1.0 - amp),
        1.0,
    )
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (
        min(1.0, base_color[0] * (1.0 + amp)),
        min(1.0, base_color[1] * (1.0 + amp)),
        min(1.0, base_color[2] * (1.0 + amp)),
        1.0,
    )
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _add_saddle_cradle(b: HeroSceneBuilder, name: str, center_pos: Vector, out_dir: Vector,
                       r_pipe: float, mat_iron, half_t: float = 0.016):
    """Oriented semicircular lower saddle cradle hugging underside of horizontal pipe along out_dir."""
    fwd = out_dir.normalized()
    up_v = Vector((0.0, 0.0, 1.0))
    side = Vector((-fwd.y, fwd.x, 0.0)).normalized()
    segs = 12
    a0, a1 = math.radians(205.0), math.radians(335.0)
    r_in = r_pipe - 0.005
    r_out = r_pipe + 0.048
    bm = bmesh.new()
    i0, i1, o0, o1 = [], [], [], []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        radial_in = side * (ca * r_in) + up_v * (sa * r_in)
        radial_out = side * (ca * r_out) + up_v * (sa * r_out)
        i0.append(bm.verts.new(center_pos - fwd * half_t + radial_in))
        i1.append(bm.verts.new(center_pos + fwd * half_t + radial_in))
        o0.append(bm.verts.new(center_pos - fwd * half_t + radial_out))
        o1.append(bm.verts.new(center_pos + fwd * half_t + radial_out))
    for k in range(segs):
        bm.faces.new((o0[k], o1[k], o1[k + 1], o0[k + 1]))
        bm.faces.new((i0[k + 1], i1[k + 1], i1[k], i0[k]))
        bm.faces.new((o0[k + 1], i0[k + 1], i0[k], o0[k]))
        bm.faces.new((o1[k], i1[k], i1[k + 1], o1[k + 1]))
    bm.faces.new((i0[0], o0[0], o1[0], i1[0]))
    bm.faces.new((o0[-1], i0[-1], i1[-1], o1[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.005, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_iron, smooth_angle_deg=42.0, uv_weight=0.75)


def _add_handwheel_z(b: HeroSceneBuilder, name: str, cx: float, cy: float, cz: float,
                     radius: float, tube_r: float, mat_wheel, mat_iron, segs: int = 12):
    """Horizontal spoked cast-iron shutoff handwheel in the XY plane facing +Z."""
    bm = bmesh.new()
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * ((k + 1) % segs) / segs
        p0 = Vector((cx + math.cos(a0) * radius, cy + math.sin(a0) * radius, cz))
        p1 = Vector((cx + math.cos(a1) * radius, cy + math.sin(a1) * radius, cz))
        mid = 0.5 * (p0 + p1)
        seg_len = (p1 - p0).length * 1.08
        tang = (p1 - p0).normalized()
        rot = Vector((0.0, 0.0, 1.0)).rotation_difference(tang).to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=6, radius1=tube_r, radius2=tube_r,
            depth=seg_len, matrix=Matrix.Translation(mid) @ rot,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"{name}_rim", bm, mat_wheel, smooth_angle_deg=45.0, uv_weight=0.18)
    for si in range(4):
        ang = math.pi * 0.25 + si * math.pi * 0.5
        b.add_cyl_between(
            f"{name}_sp_{si}",
            (cx, cy, cz),
            (cx + math.cos(ang) * (radius - tube_r * 0.4), cy + math.sin(ang) * (radius - tube_r * 0.4), cz),
            0.008, 0.008, 5, mat_wheel, uv_weight=0.04,
        )
    b.add_cylinder(f"{name}_nut", (cx, cy, cz + 0.008), 0.019, 0.019, 0.018, 6, mat_iron,
                   bevel=0.002, uv_weight=0.04)


def _add_sloped_roof(b: HeroSceneBuilder, name: str, side: float, mat):
    """Manifold sloped side aisle roof wedge (|X|=0.66 Z=1.52 -> |X|=1.19 Z=1.24)."""
    bm = bmesh.new()
    xi, xo = side * 0.65, side * 1.19
    if side < 0:
        pts_xz = [(xo, 1.18), (xi, 1.18), (xi, 1.52), (xo, 1.24)]
    else:
        pts_xz = [(xi, 1.18), (xo, 1.18), (xo, 1.24), (xi, 1.52)]
    v0 = [bm.verts.new((x, -1.088, z)) for x, z in pts_xz]
    v1 = [bm.verts.new((x, 1.048, z)) for x, z in pts_xz]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=32.0, uv_weight=0.92)


def _add_counterfort(b: HeroSceneBuilder, name: str, side: float, cy: float, mat):
    """Manifold sloped concrete counterfort buttress bracing side wall."""
    bm = bmesh.new()
    hw = 0.095
    x_in = side * 1.10
    x_out_b = side * 1.48
    x_out_t = side * 1.19
    if side > 0:
        pts_xz = [(x_in, 0.218), (x_out_b, 0.218), (x_out_t, 1.26), (x_in, 1.26)]
    else:
        pts_xz = [(x_out_b, 0.218), (x_in, 0.218), (x_in, 1.26), (x_out_t, 1.26)]
    v0 = [bm.verts.new((x, cy - hw, z)) for x, z in pts_xz]
    v1 = [bm.verts.new((x, cy + hw, z)) for x, z in pts_xz]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=30.0, uv_weight=0.52)


def _add_hollow_stack(b: HeroSceneBuilder, cx: float, cy: float, iron, dark_soot):
    """Tall tapered hollow cast-iron smokestack with thick flared crown rim & dark soot bore."""
    segs = 18
    # Outer/inner profile (z, r_out) -> top turns inward into bore down to z=2.84
    outer = [
        (1.55, 0.330),
        (1.68, 0.310),
        (1.73, 0.252),
        (3.04, 0.205),
        (3.11, 0.244),
        (3.16, 0.244),
    ]
    inner = [
        (3.16, 0.165),
        (2.86, 0.165),
    ]
    bm = bmesh.new()
    rings = []
    for z, r in outer + inner:
        rings.append([
            bm.verts.new((cx + math.cos(2.0 * math.pi * k / segs) * r,
                          cy + math.sin(2.0 * math.pi * k / segs) * r, z))
            for k in range(segs)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("smokestack_body", bm, iron, smooth_angle_deg=48.0, uv_weight=1.15)

    # Recessed soot-black inner bore floor cap (offset below lip -> zero Z-fighting!)
    b.add_cylinder("smokestack_bore", (cx, cy, 2.865), 0.162, 0.162, 0.03, segs, dark_soot, uv_weight=0.25)

    # 3 riveted reinforcement flange rings
    for zr, rr in ((2.08, 0.254), (2.52, 0.238), (2.94, 0.224)):
        b.add_cylinder(f"stk_ring_{zr:.2f}", (cx, cy, zr), rr, rr, 0.052, segs, iron, uv_weight=0.24)


def _add_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward, depth: float,
                    peak_h: float, phase: float, snow, n_len: int = 8):
    v0, v1 = Vector(p0), Vector(p1)
    out = Vector(outward).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.78) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.008 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
            bp + out * (depth * env * 0.45) + up * (peak_h * env * 0.72),
            bp + out * (depth * env * 0.80) + up * (peak_h * env * 0.30),
            bp + out * (depth * env) - up * 0.002,
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(n_len - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(5):
            jn = (j + 1) % 5
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, snow, smooth_angle_deg=65.0, uv_weight=0.35)


def _add_sloped_roof_snow(b: HeroSceneBuilder, name: str, side: float, snow):
    """Contoured Arctic snow blanket hugging the sloped side aisle roof cleanly."""
    bm = bmesh.new()
    n_y = 9
    n_x = 5
    grid_top = []
    grid_bot = []
    for iy in range(n_y):
        fy = iy / float(n_y - 1)
        y = -1.00 + fy * 1.96
        ey = max(0.18, math.sin(math.pi * fy) ** 0.55)
        row_t, row_b = [], []
        for ix in range(n_x):
            fx = ix / float(n_x - 1)
            x_mag = 0.70 + fx * 0.44
            z_roof = 1.50 - (x_mag - 0.66) * (0.28 / 0.53)
            ex = max(0.18, math.sin(math.pi * fx) ** 0.52)
            thick = 0.012 + 0.058 * ex * ey * (0.85 + 0.15 * math.sin(fy * 9.0 + side))
            row_t.append(bm.verts.new((side * x_mag, y, z_roof + thick)))
            row_b.append(bm.verts.new((side * x_mag, y, z_roof - 0.004)))
        grid_top.append(row_t)
        grid_bot.append(row_b)
    for iy in range(n_y - 1):
        for ix in range(n_x - 1):
            bm.faces.new((grid_top[iy][ix], grid_top[iy + 1][ix], grid_top[iy + 1][ix + 1], grid_top[iy][ix + 1]))
            bm.faces.new((grid_bot[iy][ix + 1], grid_bot[iy + 1][ix + 1], grid_bot[iy + 1][ix], grid_bot[iy][ix]))
    for iy in range(n_y - 1):
        bm.faces.new((grid_top[iy][0], grid_bot[iy][0], grid_bot[iy + 1][0], grid_top[iy + 1][0]))
        bm.faces.new((grid_top[iy + 1][-1], grid_bot[iy + 1][-1], grid_bot[iy][-1], grid_top[iy][-1]))
    for ix in range(n_x - 1):
        bm.faces.new((grid_top[0][ix + 1], grid_bot[0][ix + 1], grid_bot[0][ix], grid_top[0][ix]))
        bm.faces.new((grid_top[-1][ix], grid_bot[-1][ix], grid_bot[-1][ix + 1], grid_top[-1][ix + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, snow, smooth_angle_deg=65.0, uv_weight=0.68)


def build_hero_ammo_factory(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_ammo_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    conc = _make_mat("Mat_Ammo_Concrete", (0.25, 0.26, 0.27), roughness=0.88, metallic=0.02)
    dark_soot = _make_mat("Mat_Ammo_DarkSoot", (0.035, 0.038, 0.042), roughness=0.94, metallic=0.02)
    iron = _make_mat("Mat_Ammo_Iron", (0.062, 0.064, 0.068), roughness=0.58, metallic=0.48)
    steel = _make_mat("Mat_Ammo_Steel", (0.050, 0.052, 0.056), roughness=0.62, metallic=0.42)
    crate_wood = _make_mat("Mat_Ammo_Crate", (0.22, 0.185, 0.135), roughness=0.82, metallic=0.08)
    snow = _make_mat("Mat_Ammo_Snow", (0.68, 0.73, 0.78), roughness=0.92, metallic=0.0)
    win_dark = _make_mat("Mat_Ammo_WindowDark", (0.042, 0.056, 0.074), roughness=0.22, metallic=0.36)
    warm_glow = _make_mat(
        "Mat_Ammo_WarmGlow", (0.95, 0.56, 0.16), roughness=0.24, metallic=0.0,
        emit_color=(0.95, 0.56, 0.16), emit_strength=2.0,
    )
    iron_match = _make_noisy_mat("Mat_Ammo_Iron_Match", (0.068, 0.070, 0.078), 0.12, 16.0, roughness=0.62, metallic=0.40)
    socket_steel = _make_noisy_mat("Mat_Ammo_Socket_Steel", (0.140, 0.155, 0.175), 0.10, 14.0, roughness=0.56, metallic=0.45)
    soot_bore = _make_mat("Mat_Ammo_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)
    brass = _make_mat("Mat_Ammo_Brass", (0.58, 0.44, 0.20), roughness=0.56, metallic=0.34)
    dial_cream = _make_mat("Mat_Ammo_Dial", (0.86, 0.80, 0.66), roughness=0.62, metallic=0.02)
    valve_red = _make_mat("Mat_Ammo_Valve_Red", (0.36, 0.09, 0.07), roughness=0.72, metallic=0.14)

    b = HeroSceneBuilder("StudioHero_bld_ammo_factory")

    # 1. Cruciform stepped concrete foundation & 3-riser front loading steps (Z=0.000..0.220)
    b.add_box("plinth_main", (0.0, 0.01, 0.110), (3.04, 2.16, 0.220), conc, bevel=0.012, uv_weight=1.05)
    b.add_box("plinth_front", (0.0, -1.44, 0.109), (2.28, 0.80, 0.218), conc, bevel=0.012, uv_weight=0.88)
    b.add_box("step_mid", (0.0, -1.88, 0.073), (2.32, 0.085, 0.146), conc, bevel=0.008, uv_weight=0.42)
    b.add_box("step_lo", (0.0, -1.96, 0.037), (2.36, 0.085, 0.074), conc, bevel=0.008, uv_weight=0.42)
    b.add_box("plinth_rear", (0.0, 1.53, 0.109), (2.24, 0.94, 0.218), conc, bevel=0.012, uv_weight=0.85)

    # 2. Main brutalist concrete hall + sloped side roofs + 8 counterfort buttresses
    b.add_box("hall_core", (0.0, -0.02, 0.830), (2.28, 2.12, 1.220), conc, bevel=0.012, uv_weight=1.30)
    _add_sloped_roof(b, "roof_L", -1.0, conc)
    _add_sloped_roof(b, "roof_R", 1.0, conc)
    for by in (-0.84, -0.30, 0.24, 0.78):
        _add_counterfort(b, f"but_L_{by:.2f}", -1.0, by, conc)
        _add_counterfort(b, f"but_R_{by:.2f}", 1.0, by, conc)

    # Raised central clerestory monitor + front/rear stepped gables + clerestory window bays
    b.add_box("clere_core", (0.0, -0.02, 1.680), (1.36, 2.08, 0.480), conc, bevel=0.012, uv_weight=1.15)
    b.add_box("gable_F_cap", (0.0, -1.05, 1.945), (1.42, 0.12, 0.075), conc, bevel=0.010, uv_weight=0.40)
    b.add_box("gable_B_cap", (0.0, 1.01, 1.945), (1.42, 0.12, 0.075), conc, bevel=0.010, uv_weight=0.40)
    for side in (-1.0, 1.0):
        wx = side * 0.688
        for bi, wy in enumerate((-0.68, -0.02, 0.64)):
            wmat = warm_glow if bi < 2 else win_dark
            b.add_box(f"clw_fr_{side:.0f}_{bi}", (wx, wy, 1.675), (0.048, 0.56, 0.24), steel, bevel=0.004, uv_weight=0.28)
            b.add_box(f"clw_gl_{side:.0f}_{bi}", (wx + side * 0.012, wy, 1.675), (0.032, 0.48, 0.18), wmat, bevel=0.0, uv_weight=0.24)
            # Fine center vertical mullion bar
            b.add_box(f"clw_ml_{side:.0f}_{bi}", (wx + side * 0.026, wy, 1.675), (0.018, 0.024, 0.19), steel, bevel=0.0, uv_weight=0.08)

    # Upper ridge louver ventilator monitor
    b.add_box("ridge_core", (0.0, -0.01, 2.020), (0.56, 1.74, 0.200), conc, bevel=0.008, uv_weight=0.72)
    b.add_box("ridge_cap", (0.0, -0.01, 2.135), (0.64, 1.82, 0.056), conc, bevel=0.010, uv_weight=0.58)
    for side in (-1.0, 1.0):
        b.add_box(f"rg_back_{side:.0f}", (side * 0.285, -0.01, 2.018), (0.030, 1.56, 0.125), dark_soot, bevel=0.0, uv_weight=0.22)
        for li in range(3):
            b.add_box(f"rg_lv_{side:.0f}_{li}", (side * 0.302, -0.01, 1.982 + li * 0.036), (0.020, 1.54, 0.016), steel, bevel=0.0, uv_weight=0.12)

    # 3. Front (-Y=-1.08) sliding bay doors, rail, ajar glow, bulkhead lamp & crates
    for sx in (-0.62, 0.62):
        b.add_box(f"f_pil_{sx:.2f}", (sx, -1.135, 0.690), (0.16, 0.13, 0.94), conc, bevel=0.010, uv_weight=0.38)
    b.add_box("door_rail", (0.0, -1.165, 1.135), (1.88, 0.075, 0.072), steel, bevel=0.006, uv_weight=0.32)
    # Warm-lit interior factory glow behind ajar central sliding-door gap
    b.add_box("door_glow_in", (0.0, -1.045, 0.650), (0.64, 0.04, 0.86), warm_glow, bevel=0.0, uv_weight=0.34)
    # Twin heavy riveted dark-steel sliding door leaves slightly ajar (22 cm center gap!)
    for side in (-1.0, 1.0):
        dx = side * 0.35
        b.add_box(f"sdoor_{'R' if side > 0 else 'L'}", (dx, -1.125, 0.650), (0.48, 0.048, 0.86), iron, bevel=0.006, uv_weight=0.52)
        b.add_box(f"sdoor_mid_{'R' if side > 0 else 'L'}", (dx, -1.152, 0.650), (0.44, 0.018, 0.052), steel, bevel=0.002, uv_weight=0.16)
        for hx in (-0.16, 0.16):
            b.add_box(f"hanger_{side:.0f}_{hx:.2f}", (dx + hx, -1.162, 1.105), (0.048, 0.048, 0.088), steel, bevel=0.003, uv_weight=0.12)
    # Centered hooded amber bulkhead lamp (protected_sphere=[0.0, -1.195, 1.245])
    b.add_box("lamp_hood", (0.0, -1.150, 1.285), (0.13, 0.12, 0.048), steel, bevel=0.005, uv_weight=0.16)
    bm_lg = bmesh.new()
    bmesh.ops.create_uvsphere(bm_lg, u_segments=10, v_segments=8, radius=0.046,
                              matrix=Matrix.Translation((0.0, -1.195, 1.245)))
    b._finish_bm("front_lamp_bulb", bm_lg, warm_glow, smooth_angle_deg=65.0, uv_weight=0.30)

    # 5 stacked wooden/olive munitions crates on front loading apron
    b.add_box("crate_L1", (-0.88, -1.42, 0.308), (0.28, 0.22, 0.176), crate_wood, rot=(0, 0, 0.08), bevel=0.008, uv_weight=0.32)
    b.add_box("crate_L2", (-0.61, -1.48, 0.308), (0.25, 0.21, 0.176), crate_wood, rot=(0, 0, -0.06), bevel=0.008, uv_weight=0.32)
    b.add_box("crate_L3", (-0.75, -1.44, 0.478), (0.24, 0.20, 0.168), crate_wood, rot=(0, 0, 0.14), bevel=0.008, uv_weight=0.30)
    b.add_box("crate_R1", (0.74, -1.45, 0.308), (0.27, 0.22, 0.176), crate_wood, rot=(0, 0, -0.18), bevel=0.008, uv_weight=0.32)
    b.add_box("crate_R2", (0.77, -1.42, 0.476), (0.24, 0.19, 0.164), crate_wood, rot=(0, 0, 0.09), bevel=0.008, uv_weight=0.30)

    # 4. Rear (+Y) dark riveted iron furnace annex & tall banded hollow smokestack
    b.add_box("furnace_box", (0.0, 1.44, 0.860), (1.32, 0.84, 1.280), iron, bevel=0.014, uv_weight=1.10)
    b.add_box("furnace_belt", (0.0, 1.44, 0.840), (1.36, 0.88, 0.075), steel, bevel=0.006, uv_weight=0.36)
    b.add_box("furnace_cap", (0.0, 1.44, 1.520), (1.40, 0.90, 0.080), iron, bevel=0.012, uv_weight=0.68)
    for sx in (-0.66, 0.66):
        b.add_box(f"furn_ang_{sx:.2f}", (sx, 1.86, 0.860), (0.085, 0.085, 1.280), steel, bevel=0.005, uv_weight=0.28)
    # Recessed rear/side furnace access hatches
    for hx in (-0.32, 0.32):
        b.add_box(f"furn_htB_{hx:.2f}", (hx, 1.872, 0.560), (0.34, 0.042, 0.34), steel, bevel=0.005, uv_weight=0.26)
    for side in (-1.0, 1.0):
        b.add_box(f"furn_htS_{side:.0f}", (side * 0.672, 1.46, 0.435), (0.042, 0.36, 0.25), steel, bevel=0.005, uv_weight=0.26)

    # Dual symmetrical cast-iron furnace fuel manifolds (Y_godot=0.880m, X_mating=±1.360m, Z_godot=-1.460m)
    bolt_rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for side in (-1.0, 1.0):
        tag = "L" if side < 0 else "R"
        b.add_box(f"man_plate_{tag}", (side * 0.678, 1.460, 0.880), (0.036, 0.460, 0.460), iron_match, bevel=0.005, uv_weight=0.72)
        bm_pb = bmesh.new()
        for by, bz in ((-0.180, -0.180), (0.0, -0.180), (0.180, -0.180), (-0.180, 0.0), (0.180, 0.0), (-0.180, 0.180), (0.0, 0.180), (0.180, 0.180)):
            bmesh.ops.create_cone(
                bm_pb, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
                depth=0.022, matrix=Matrix.Translation((side * 0.698, 1.460 + by, 0.880 + bz)) @ bolt_rot_y,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_pb, socket_steel, smooth_angle_deg=35.0, uv_weight=0.18)

        # Grounded steel saddle pier seated flush on plinth_rear (Z=0.218)
        b.add_box(f"man_base_{tag}", (side * 0.990, 1.460, 0.233), (0.240, 0.440, 0.030), iron_match, bevel=0.004, uv_weight=0.38)
        bm_ab = bmesh.new()
        for ax in (-0.088, 0.088):
            for ay in (-0.180, 0.180):
                bmesh.ops.create_cone(
                    bm_ab, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
                    depth=0.020, matrix=Matrix.Translation((side * 0.990 + ax, 1.460 + ay, 0.254)),
                )
        b._finish_bm(f"man_anchor_bolts_{tag}", bm_ab, socket_steel, smooth_angle_deg=35.0, uv_weight=0.12)
        for pi, py in enumerate((-0.145, 0.145)):
            b.add_box(f"man_post_{tag}_{pi}", (side * 0.990, 1.460 + py, 0.448), (0.072, 0.068, 0.415), iron_match, bevel=0.004, uv_weight=0.36)
        b.add_box(f"man_web_{tag}", (side * 0.990, 1.460, 0.448), (0.044, 0.240, 0.400), iron_match, bevel=0.003, uv_weight=0.34)
        b.add_box(f"man_splate_{tag}", (side * 0.990, 1.460, 0.658), (0.140, 0.370, 0.026), iron_match, bevel=0.004, uv_weight=0.30)
        for gi, gy in enumerate((-0.115, 0.115)):
            b.add_cyl_between(
                f"man_gus_{tag}_{gi}",
                (side * 0.682, 1.460 + gy, 0.465),
                (side * 0.990, 1.460 + gy, 0.652),
                0.020, 0.016, 6, iron_match, uv_weight=0.06,
            )
        _add_saddle_cradle(
            b, f"man_saddle_{tag}", Vector((side * 0.990, 1.460, 0.880)),
            Vector((side, 0.0, 0.0)), 0.205, iron_match, half_t=0.022,
        )

        # Universal 12-bolt pipe socket (outer face at X_mating=±1.360m; bolts protrude 12mm to ±1.372m)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", Vector((side * 0.660, 1.460, 0.880)), Vector((side, 0.0, 0.0)), 0.700,
            socket_steel, iron_match, socket_steel, soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", (side * 1.332, 1.460, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )

        # Top-mounted valve bonnet, stem & horizontal crimson spoked shutoff handwheel
        b.add_cylinder(f"man_bonnet_{tag}", (side * 0.990, 1.460, 1.120), 0.052, 0.048, 0.085, 12, iron_match, bevel=0.004, uv_weight=0.16)
        b.add_cyl_between(f"man_vstem_{tag}", (side * 0.990, 1.460, 1.155), (side * 0.990, 1.460, 1.245), 0.016, 0.016, 8, socket_steel, uv_weight=0.05)
        _add_handwheel_z(b, f"man_vwh_{tag}", side * 0.990, 1.460, 1.245, 0.095, 0.013, valve_red, iron_match, segs=12)

        # Brass pressure gauge riser (+X faces -Y for 3/4 HERO; -X faces +Y for BACK / yaw=180)
        gy_dir = -1.0 if side > 0 else 1.0
        b.add_cyl_between(f"man_grise_{tag}", (side * 0.840, 1.460, 1.075), (side * 0.840, 1.460, 1.160), 0.014, 0.014, 8, socket_steel, uv_weight=0.04)
        b.add_cylinder(f"man_gbez_{tag}", (side * 0.840, 1.460 + gy_dir * 0.006, 1.196), 0.048, 0.046, 0.030, 16, brass, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.002, uv_weight=0.08)
        b.add_cylinder(f"man_gdial_{tag}", (side * 0.840, 1.460 + gy_dir * 0.026, 1.196), 0.038, 0.038, 0.012, 16, dial_cream, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.0, uv_weight=0.18)
        b.add_box(f"man_gndl_{tag}", (side * 0.845, 1.460 + gy_dir * 0.035, 1.202), (0.008, 0.008, 0.032), iron_match, rot=(0.0, 0.62 if side > 0 else -0.62, 0.0), bevel=0.0, uv_weight=0.03)

    _add_hollow_stack(b, 0.0, 1.42, iron, dark_soot)

    # 5. Sculpted Arctic snow blankets (sloped roofs, ridge cap, furnace edges & buttresses)
    _add_sloped_roof_snow(b, "sn_roof_L", -1.0, snow)
    _add_sloped_roof_snow(b, "sn_roof_R", 1.0, snow)
    _add_snow_drift(b, "sn_ridge", (-0.01, -0.82, 2.162), (-0.01, 0.82, 2.162), (1, 0, 0), 0.25, 0.046, 0.7, snow, 8)
    _add_snow_drift(b, "sn_ridge_L", (0.01, -0.82, 2.162), (0.01, 0.82, 2.162), (-1, 0, 0), 0.25, 0.046, 1.9, snow, 8)
    # Side & rear base snow drifts hugging buttresses & furnace annex
    _add_snow_drift(b, "sn_side_L", (-1.16, -0.96, 0.220), (-1.16, 0.96, 0.220), (-1, 0, 0), 0.28, 0.095, 0.6, snow, 9)
    _add_snow_drift(b, "sn_side_R", (1.16, -0.96, 0.220), (1.16, 0.96, 0.220), (1, 0, 0), 0.28, 0.095, 1.8, snow, 9)
    _add_snow_drift(b, "sn_rear_L", (-1.08, 1.74, 0.220), (-1.08, 1.98, 0.220), (1, 0, 0), 0.18, 0.068, 0.9, snow, 5)
    _add_snow_drift(b, "sn_rear_R", (1.08, 1.74, 0.220), (1.08, 1.98, 0.220), (-1, 0, 0), 0.18, 0.068, 2.2, snow, 5)
    _add_snow_drift(b, "sn_pl_L", (-1.52, -0.98, 0.002), (-1.52, 0.98, 0.002), (-1, 0, 0), 0.16, 0.056, 1.3, snow, 8)
    _add_snow_drift(b, "sn_pl_R", (1.52, -0.98, 0.002), (1.52, 0.98, 0.002), (1, 0, 0), 0.16, 0.056, 2.6, snow, 8)
    _add_snow_drift(b, "sn_pl_B", (-1.08, 2.00, 0.002), (1.08, 2.00, 0.002), (0, 1, 0), 0.16, 0.056, 0.4, snow, 7)

    out_glb = b.finalize_and_bake(
        stem="bld_ammo_factory",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.58,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_ammo_factory()
