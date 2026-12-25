#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #27: Dual Factory (`bld_dual_factory`).

Matches docs/concepts/assets/bld_dual_factory_turnaround.jpg 1:1, strictly grounded at Z=0.000
and cleanly inside ±2.15 × ±2.15 m collision bounds (~3.36 × 2.86 × 4.13 m):
  - Two-tier stepped brutalist concrete plinth + wide 3-riser front loading steps
  - Twin parallel pitched M-roof concrete factory hall with bevel-capped gable parapets
  - Twin long pitched frosted-glass skylight monitors with dark iron mullions & valley vents
  - Six battered counterfort buttresses & five recessed tall dark steel-mullioned windows/flank
  - Front (-Y) twin vehicle bays (left ajar blast doors, right wide-open assembly bay) glowing
    molten amber inside, topped by twin cantilevered rusted iron I-beam gantry crane booms
  - Rear (+Y) twin stepped furnace annexes, riveted service doors, square chimney pedestals,
    connecting steam pipe & twin tall tapered banded hollow smokestacks (crown Z=2.86 m)
  - Contoured Arctic snow blankets along eaves, central valley, annex roofs & plinth ledges

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_dual_factory.py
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


def _add_prism_y(b: HeroSceneBuilder, name: str, pts_xz, y0: float, y1: float, mat,
                 smooth_deg: float = 28.0, uv_weight: float = 1.0):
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


def _add_counterfort(b: HeroSceneBuilder, name: str, side: float, cy: float, mat):
    hw = 0.078
    x_in = side * 1.24
    x_out_b = side * 1.52
    x_out_t = side * 1.335
    if side > 0:
        pts_xz = [(x_in, 0.236), (x_out_b, 0.236), (x_out_t, 1.335), (x_in, 1.335)]
    else:
        pts_xz = [(x_out_b, 0.236), (x_in, 0.236), (x_in, 1.335), (x_out_t, 1.335)]
    _add_prism_y(b, name, pts_xz, cy - hw, cy + hw, mat, smooth_deg=30.0, uv_weight=0.45)


def _add_angled_beam(b: HeroSceneBuilder, name: str, p0, p1, w: float, h: float, mat, uv_weight: float = 0.22):
    a, c = Vector(p0), Vector(p1)
    d = c - a
    length = d.length
    mid = (a + c) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, length, h, 1.0)))
    rot = d.normalized().to_track_quat("Y", "Z").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_weight)


def _add_hollow_stack(b: HeroSceneBuilder, prefix: str, cx: float, cy: float, iron, dark_soot):
    """Tapered hollow cast-iron smokestack (Z=1.44..2.86) with 3 bolted flange rings & soot bore."""
    segs = 18
    outer = [
        (1.44, 0.225),
        (1.56, 0.212),
        (1.62, 0.178),
        (2.74, 0.148),
        (2.81, 0.184),
        (2.86, 0.184),
    ]
    inner = [
        (2.86, 0.126),
        (2.58, 0.126),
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
    b._finish_bm(f"{prefix}_body", bm, iron, smooth_angle_deg=48.0, uv_weight=0.95)

    b.add_cylinder(f"{prefix}_bore", (cx, cy, 2.585), 0.123, 0.123, 0.03, segs, dark_soot, uv_weight=0.22)
    for zr, rr in ((1.90, 0.184), (2.26, 0.173), (2.62, 0.163)):
        b.add_cylinder(f"{prefix}_ring_{zr:.2f}", (cx, cy, zr), rr, rr, 0.044, segs, iron, uv_weight=0.20)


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
    b._finish_bm(name, bm, snow, smooth_angle_deg=65.0, uv_weight=0.32)


def _add_roof_snow_band(b: HeroSceneBuilder, name: str, x_a: float, z_a: float,
                        x_b: float, z_b: float, y0: float, y1: float,
                        thick_peak: float, phase: float, snow, n_y: int = 10, n_x: int = 5):
    bm = bmesh.new()
    grid_t, grid_b = [], []
    for iy in range(n_y):
        fy = iy / float(n_y - 1)
        y = y0 + fy * (y1 - y0)
        ey = max(0.16, math.sin(math.pi * fy) ** 0.55)
        rt, rb = [], []
        for ix in range(n_x):
            fx = ix / float(n_x - 1)
            x = x_a + fx * (x_b - x_a)
            z = z_a + fx * (z_b - z_a)
            ex = max(0.18, math.sin(math.pi * fx) ** 0.52)
            th = 0.010 + thick_peak * ex * ey * (0.85 + 0.15 * math.sin(fy * 10.0 + phase))
            rt.append(bm.verts.new((x, y, z + th)))
            rb.append(bm.verts.new((x, y, z - 0.004)))
        grid_t.append(rt)
        grid_b.append(rb)
    for iy in range(n_y - 1):
        for ix in range(n_x - 1):
            bm.faces.new((grid_t[iy][ix], grid_t[iy + 1][ix], grid_t[iy + 1][ix + 1], grid_t[iy][ix + 1]))
            bm.faces.new((grid_b[iy][ix + 1], grid_b[iy + 1][ix + 1], grid_b[iy + 1][ix], grid_b[iy][ix]))
    for iy in range(n_y - 1):
        bm.faces.new((grid_t[iy][0], grid_b[iy][0], grid_b[iy + 1][0], grid_t[iy + 1][0]))
        bm.faces.new((grid_t[iy + 1][-1], grid_b[iy + 1][-1], grid_b[iy][-1], grid_t[iy][-1]))
    for ix in range(n_x - 1):
        bm.faces.new((grid_t[0][ix + 1], grid_b[0][ix + 1], grid_b[0][ix], grid_t[0][ix]))
        bm.faces.new((grid_t[-1][ix], grid_b[-1][ix], grid_b[-1][ix + 1], grid_t[-1][ix + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, snow, smooth_angle_deg=65.0, uv_weight=0.58)


def build_hero_dual_factory(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_dual_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    conc = _make_mat("Mat_Dual_Concrete", (0.25, 0.26, 0.27), roughness=0.88, metallic=0.02)
    dark_soot = _make_mat("Mat_Dual_DarkSoot", (0.035, 0.038, 0.042), roughness=0.94, metallic=0.02)
    iron = _make_mat("Mat_Dual_Iron", (0.062, 0.064, 0.068), roughness=0.58, metallic=0.48)
    steel = _make_mat("Mat_Dual_Steel", (0.050, 0.052, 0.056), roughness=0.62, metallic=0.42)
    snow = _make_mat("Mat_Dual_Snow", (0.68, 0.73, 0.78), roughness=0.92, metallic=0.0)
    win_dark = _make_mat("Mat_Dual_WindowDark", (0.045, 0.060, 0.078), roughness=0.26, metallic=0.34)
    cold_glass = _make_mat("Mat_Dual_ColdGlass", (0.14, 0.19, 0.23), roughness=0.28, metallic=0.22)
    warm_glow = _make_mat(
        "Mat_Dual_WarmGlow", (0.95, 0.56, 0.16), roughness=0.24, metallic=0.0,
        emit_color=(0.95, 0.56, 0.16), emit_strength=1.55,
    )
    iron_match = _make_noisy_mat("Mat_Dual_Iron_Match", (0.095, 0.104, 0.122), 0.22, 14.0, roughness=0.62, metallic=0.40)
    socket_steel = _make_noisy_mat("Mat_Dual_Socket_Steel", (0.140, 0.155, 0.175), 0.10, 14.0, roughness=0.56, metallic=0.45)
    soot_bore = _make_mat("Mat_Dual_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)
    brass = _make_mat("Mat_Dual_Brass", (0.58, 0.44, 0.20), roughness=0.56, metallic=0.34)
    dial_cream = _make_mat("Mat_Dual_Dial", (0.86, 0.80, 0.66), roughness=0.62, metallic=0.02)
    valve_red = _make_mat("Mat_Dual_Valve_Red", (0.36, 0.09, 0.07), roughness=0.72, metallic=0.14)

    b = HeroSceneBuilder("StudioHero_bld_dual_factory")

    # 1. Two-tier stepped brutalist concrete plinth + wide 3-riser front loading steps (Z=0.000..0.240)
    b.add_box("plinth_outer", (0.0, 0.24, 0.060), (3.34, 3.60, 0.120), conc, bevel=0.010, uv_weight=1.15)
    b.add_box("plinth_inner", (0.0, 0.24, 0.180), (3.14, 3.40, 0.120), conc, bevel=0.010, uv_weight=1.10)
    b.add_box("step_landing", (0.0, -1.66, 0.119), (2.56, 0.44, 0.238), conc, bevel=0.008, uv_weight=0.72)
    b.add_box("step_mid", (0.0, -1.91, 0.076), (2.62, 0.11, 0.152), conc, bevel=0.007, uv_weight=0.38)
    b.add_box("step_lo", (0.0, -2.01, 0.039), (2.68, 0.11, 0.078), conc, bevel=0.007, uv_weight=0.38)

    # 2. Twin parallel pitched M-roof concrete factory hall
    b.add_box("hall_core", (0.0, -0.07, 0.808), (2.56, 2.70, 1.144), conc, bevel=0.010, uv_weight=1.45)
    # Gable prisms extruded +6mm beyond hall_core front/back to avoid coplanar walls
    _add_prism_y(b, "gable_L", [(-1.305, 1.375), (-0.005, 1.375), (-0.64, 1.720)], -1.426, 1.286, conc, smooth_deg=26.0, uv_weight=0.95)
    _add_prism_y(b, "gable_R", [(0.005, 1.375), (1.305, 1.375), (0.64, 1.720)], -1.426, 1.286, conc, smooth_deg=26.0, uv_weight=0.95)
    # Front/rear beveled gable parapet copings (offset proud of gable faces!)
    for tag, gy in (("F", -1.415), ("B", 1.275)):
        _add_prism_y(b, f"cope_L_{tag}", [(-1.345, 1.385), (-1.29, 1.445), (-0.64, 1.770), (0.005, 1.440), (-0.04, 1.385)],
                     gy - 0.055, gy + 0.055, conc, smooth_deg=26.0, uv_weight=0.45)
        _add_prism_y(b, f"cope_R_{tag}", [(0.04, 1.385), (-0.005, 1.440), (0.64, 1.770), (1.29, 1.445), (1.345, 1.385)],
                     gy - 0.055, gy + 0.055, conc, smooth_deg=26.0, uv_weight=0.45)
    # Side horizontal eave cornice belts
    for side in (-1.0, 1.0):
        b.add_box(f"eave_{side:.0f}", (side * 1.308, -0.07, 1.375), (0.10, 2.77, 0.072), conc, bevel=0.008, uv_weight=0.55)

    # 3. Twin parallel pitched skylight monitors + central valley exhaust vents
    for tag, cx in (("L", -0.64), ("R", 0.64)):
        b.add_box(f"sky_curb_{tag}", (cx, -0.06, 1.665), (0.48, 2.22, 0.14), steel, bevel=0.005, uv_weight=0.58)
        _add_prism_y(b, f"sky_gl_{tag}", [(cx - 0.255, 1.725), (cx + 0.255, 1.725), (cx, 1.905)],
                     -1.155, 1.035, cold_glass, smooth_deg=24.0, uv_weight=0.72)
        b.add_box(f"sky_rdg_{tag}", (cx, -0.06, 1.912), (0.042, 2.22, 0.032), iron, bevel=0.003, uv_weight=0.22)
        for mi in range(8):
            my = -1.08 + mi * (2.04 / 7.0)
            _add_prism_y(b, f"sky_ml_{tag}_{mi}", [(cx - 0.265, 1.720), (cx + 0.265, 1.720), (cx, 1.916)],
                         my - 0.013, my + 0.013, iron, smooth_deg=20.0, uv_weight=0.08)
    # Valley louvered exhaust boxes & twin short vent pipes
    for vi, vy in enumerate((-0.18, 0.28)):
        b.add_box(f"val_vent_{vi}", (0.0, vy, 1.445), (0.28, 0.26, 0.14), steel, bevel=0.005, uv_weight=0.22)
        b.add_box(f"val_vtop_{vi}", (0.0, vy, 1.522), (0.31, 0.29, 0.026), iron, bevel=0.004, uv_weight=0.14)
    for sx in (-0.11, 0.11):
        b.add_cylinder(f"val_pipe_{sx:.2f}", (sx, 0.78, 1.48), 0.042, 0.042, 0.22, 10, iron, uv_weight=0.10)
    # Small outer slope roof hatches matching top-down turnaround
    for hx, hy in ((-0.98, 0.42), (0.98, 0.42), (0.98, -0.58)):
        b.add_box(f"rf_ht_{hx:.2f}_{hy:.2f}", (hx, hy, 1.56), (0.16, 0.18, 0.085), steel, bevel=0.004, uv_weight=0.14)

    # 4. Flanks: 6 counterfort buttresses + 5 recessed dark tall vertical windows + junction cabinet
    but_ys = (-1.30, -0.80, -0.30, 0.20, 0.70, 1.20)
    win_ys = (-1.05, -0.55, -0.05, 0.45, 0.95)
    for side in (-1.0, 1.0):
        st = "R" if side > 0 else "L"
        for bi, by in enumerate(but_ys):
            _add_counterfort(b, f"but_{st}_{bi}", side, by, conc)
        for wi, wy in enumerate(win_ys):
            b.add_box(f"win_fr_{st}_{wi}", (side * 1.302, wy, 0.875), (0.056, 0.30, 0.58), steel, bevel=0.004, uv_weight=0.22)
            b.add_box(f"win_gl_{st}_{wi}", (side * 1.298, wy, 0.875), (0.040, 0.23, 0.50), win_dark, bevel=0.0, uv_weight=0.20)
            b.add_box(f"win_mv_{st}_{wi}", (side * 1.320, wy, 0.875), (0.018, 0.020, 0.52), iron, bevel=0.0, uv_weight=0.06)
            for hz in (0.74, 1.00):
                b.add_box(f"win_mh_{st}_{wi}_{hz:.2f}", (side * 1.320, wy, hz), (0.018, 0.24, 0.018), iron, bevel=0.0, uv_weight=0.06)
        # Small corner electrical/hydraulic junction cabinet near front bay (clear below window sill Z=0.585)
        b.add_box(f"cab_{st}", (side * 1.385, -1.04, 0.372), (0.20, 0.22, 0.272), steel, bevel=0.006, uv_weight=0.24)
        b.add_box(f"cab_cap_{st}", (side * 1.390, -1.04, 0.520), (0.23, 0.25, 0.028), iron, bevel=0.004, uv_weight=0.14)

    # 5. Front (-Y=-1.42) twin heavy vehicle assembly bays + cantilevered I-beam gantry cranes
    for tag, px, pw in (("L", -1.16, 0.26), ("C", 0.0, 0.28), ("R", 1.16, 0.26)):
        b.add_box(f"fpier_{tag}", (px, -1.455, 0.785), (pw, 0.095, 1.098), conc, bevel=0.008, uv_weight=0.45)
    for tag, cx in (("L", -0.60), ("R", 0.60)):
        b.add_box(f"flint_{tag}", (cx, -1.455, 1.265), (0.94, 0.090, 0.092), conc, bevel=0.006, uv_weight=0.34)
        b.add_box(f"fhead_{tag}", (cx, -1.452, 1.195), (0.90, 0.068, 0.056), steel, bevel=0.004, uv_weight=0.24)

    # Left bay (ajar cross-braced double blast doors exposing molten amber forge glow)
    b.add_box("bayL_glow", (-0.60, -1.335, 0.695), (0.68, 0.04, 0.88), warm_glow, bevel=0.0, uv_weight=0.34)
    for sub, dx in (("a", -0.86), ("b", -0.34)):
        b.add_box(f"bayL_dr_{sub}", (dx, -1.418, 0.700), (0.35, 0.046, 0.91), iron, bevel=0.005, uv_weight=0.42)
        b.add_box(f"bayL_bar_{sub}", (dx, -1.445, 0.700), (0.32, 0.016, 0.048), steel, bevel=0.002, uv_weight=0.14)

    # Right bay (wide-open assembly bay mouth revealing interior forge glow)
    b.add_box("bayR_glow", (0.60, -1.305, 0.695), (0.76, 0.04, 0.88), warm_glow, bevel=0.0, uv_weight=0.38)
    for sub, dx in (("a", 0.23), ("b", 0.97)):
        b.add_box(f"bayR_dr_{sub}", (dx, -1.418, 0.700), (0.16, 0.048, 0.91), iron, bevel=0.005, uv_weight=0.26)

    # Twin cantilevered iron I-beam gantry crane booms & chunky hook blocks
    for tag, cx in (("L", -0.60), ("R", 0.60)):
        b.add_box(f"crn_plt_{tag}", (cx, -1.448, 1.475), (0.24, 0.075, 0.26), steel, bevel=0.005, uv_weight=0.22)
        b.add_box(f"crn_web_{tag}", (cx, -1.740, 1.460), (0.056, 0.66, 0.108), iron, bevel=0.003, uv_weight=0.34)
        b.add_box(f"crn_top_{tag}", (cx, -1.740, 1.522), (0.118, 0.68, 0.028), steel, bevel=0.003, uv_weight=0.26)
        b.add_box(f"crn_bot_{tag}", (cx, -1.740, 1.398), (0.118, 0.68, 0.028), steel, bevel=0.003, uv_weight=0.26)
        # Diagonal tension brace tying outer beam tip to upper gable mount plate
        b.add_box(f"crn_up_{tag}", (cx, -1.442, 1.665), (0.16, 0.068, 0.095), steel, bevel=0.004, uv_weight=0.14)
        _add_angled_beam(b, f"crn_st_{tag}", (cx, -1.45, 1.665), (cx, -1.94, 1.522), 0.040, 0.040, iron, uv_weight=0.18)
        # Solid wheeled trolley + chunky pulley hook block
        b.add_box(f"crn_tr_{tag}", (cx, -1.86, 1.368), (0.145, 0.145, 0.088), steel, bevel=0.004, uv_weight=0.18)
        b.add_cylinder(f"crn_rod_{tag}", (cx, -1.86, 1.285), 0.024, 0.024, 0.12, 8, iron, uv_weight=0.08)
        b.add_box(f"crn_hk_{tag}", (cx, -1.86, 1.198), (0.098, 0.080, 0.092), iron, bevel=0.005, uv_weight=0.16)

    # 6. Rear (+Y=+1.28) twin stepped furnace annexes & twin tall banded hollow smokestacks
    for tag, cx, side in (("L", -0.64, -1.0), ("R", 0.64, 1.0)):
        b.add_box(f"anx_{tag}", (cx, 1.58, 0.560), (0.94, 0.64, 0.648), conc, bevel=0.010, uv_weight=0.82)
        # Sloped lean-to annex roof wedge (iron/concrete)
        _add_prism_y(b, f"anx_rf_{tag}", [(cx - 0.49, 0.875), (cx + 0.49, 0.875), (cx + 0.49, 0.960), (cx - 0.49, 0.960)],
                     1.255, 1.915, steel, smooth_deg=24.0, uv_weight=0.45)
        # Double riveted rear service door + outer side service door
        b.add_box(f"anx_drB_{tag}", (cx, 1.906, 0.525), (0.54, 0.044, 0.56), iron, bevel=0.005, uv_weight=0.38)
        b.add_box(f"anx_drBf_{tag}", (cx, 1.922, 0.525), (0.024, 0.020, 0.54), steel, bevel=0.0, uv_weight=0.08)
        # Square chimney pedestal box rising off annex roof
        b.add_box(f"ch_ped_{tag}", (cx, 1.50, 1.195), (0.58, 0.48, 0.52), iron, bevel=0.010, uv_weight=0.58)
        b.add_box(f"ch_cap_{tag}", (cx, 1.50, 1.462), (0.63, 0.53, 0.052), steel, bevel=0.006, uv_weight=0.30)
        _add_hollow_stack(b, f"stk_{tag}", cx, 1.50, iron, dark_soot)

    # Connecting horizontal iron steam pipe between rear furnace annexes
    b.add_cylinder("rear_pipe", (0.0, 1.48, 0.62), 0.056, 0.056, 0.42, 10, iron,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.18)

    # Dual symmetrical cast-iron rear furnace fuel manifolds (Y_godot=0.880m, X_mating=±1.720m, Z_godot=-1.600m)
    bolt_rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for tag, side in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"man_hdr_{tag}", (side * 1.240, 1.600, 0.720), (0.280, 0.520, 0.960), iron_match, bevel=0.008, uv_weight=1.10)
        b.add_box(f"man_cap_{tag}", (side * 1.240, 1.600, 1.222), (0.310, 0.550, 0.044), iron_match, bevel=0.006, uv_weight=0.38)
        b.add_box(f"man_belt_{tag}", (side * 1.240, 1.600, 0.610), (0.300, 0.540, 0.048), socket_steel, bevel=0.004, uv_weight=0.28)
        for ai, (ax, ay) in enumerate(((-0.132, -0.252), (0.132, -0.252), (-0.132, 0.252), (0.132, 0.252))):
            b.add_box(f"man_ang_{tag}_{ai}", (side * (1.240 + ax), 1.600 + ay, 0.720), (0.036, 0.036, 0.955), socket_steel, bevel=0.003, uv_weight=0.14)
        b.add_box(f"man_tie_{tag}", (side * 1.015, 1.580, 1.090), (0.210, 0.280, 0.200), iron_match, bevel=0.006, uv_weight=0.36)
        b.add_box(f"man_lplate_{tag}", (side * 1.385, 1.600, 0.420), (0.024, 0.360, 0.240), socket_steel, bevel=0.003, uv_weight=0.30)
        for li, lz in enumerate((0.36, 0.42, 0.48)):
            b.add_box(f"man_lv_{tag}_{li}", (side * 1.400, 1.600, lz), (0.016, 0.310, 0.020), iron_match, bevel=0.0, uv_weight=0.06)
        b.add_box(f"man_plate_{tag}", (side * 1.388, 1.600, 0.880), (0.028, 0.440, 0.440), iron_match, bevel=0.005, uv_weight=0.68)
        bm_pb = bmesh.new()
        for by, bz in ((-0.172, -0.172), (0.0, -0.172), (0.172, -0.172), (-0.172, 0.0), (0.172, 0.0), (-0.172, 0.172), (0.0, 0.172), (0.172, 0.172)):
            bmesh.ops.create_cone(
                bm_pb, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
                depth=0.022, matrix=Matrix.Translation((side * 1.404, 1.600 + by, 0.880 + bz)) @ bolt_rot_y,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_pb, socket_steel, smooth_angle_deg=35.0, uv_weight=0.18)

        # Grounded compact saddle pier seated flush on plinth_inner (Z=0.240, |X|=1.495)
        b.add_box(f"man_base_{tag}", (side * 1.495, 1.600, 0.255), (0.145, 0.380, 0.030), iron_match, bevel=0.004, uv_weight=0.34)
        bm_ab = bmesh.new()
        for ax in (-0.048, 0.048):
            for ay in (-0.155, 0.155):
                bmesh.ops.create_cone(
                    bm_ab, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                    depth=0.018, matrix=Matrix.Translation((side * 1.495 + ax, 1.600 + ay, 0.275)),
                )
        b._finish_bm(f"man_anchor_bolts_{tag}", bm_ab, socket_steel, smooth_angle_deg=35.0, uv_weight=0.10)
        for pi, py in enumerate((-0.125, 0.125)):
            b.add_box(f"man_post_{tag}_{pi}", (side * 1.495, 1.600 + py, 0.458), (0.064, 0.062, 0.395), iron_match, bevel=0.004, uv_weight=0.34)
        b.add_box(f"man_web_{tag}", (side * 1.495, 1.600, 0.458), (0.040, 0.200, 0.380), iron_match, bevel=0.003, uv_weight=0.30)
        b.add_box(f"man_splate_{tag}", (side * 1.495, 1.600, 0.658), (0.120, 0.350, 0.026), iron_match, bevel=0.004, uv_weight=0.28)
        for gi, gy in enumerate((-0.105, 0.105)):
            b.add_cyl_between(
                f"man_gus_{tag}_{gi}",
                (side * 1.382, 1.600 + gy, 0.495),
                (side * 1.495, 1.600 + gy, 0.652),
                0.018, 0.015, 6, iron_match, uv_weight=0.06,
            )
        _add_saddle_cradle(
            b, f"man_saddle_{tag}", Vector((side * 1.495, 1.600, 0.880)),
            Vector((side, 0.0, 0.0)), 0.205, iron_match, half_t=0.020,
        )

        # Universal 12-bolt pipe socket (outer face at X_mating=±1.720m; bolts protrude 12mm to ±1.732m)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", Vector((side * 1.100, 1.600, 0.880)), Vector((side, 0.0, 0.0)), 0.620,
            socket_steel, iron_match, socket_steel, soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", (side * 1.692, 1.600, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )

        # Top-mounted valve bonnet, stem & horizontal crimson spoked shutoff handwheel
        b.add_cylinder(f"man_bonnet_{tag}", (side * 1.240, 1.600, 1.270), 0.052, 0.048, 0.065, 12, iron_match, bevel=0.004, uv_weight=0.14)
        b.add_cyl_between(f"man_vstem_{tag}", (side * 1.240, 1.600, 1.295), (side * 1.240, 1.600, 1.365), 0.016, 0.016, 8, socket_steel, uv_weight=0.04)
        _add_handwheel_z(b, f"man_vwh_{tag}", side * 1.240, 1.600, 1.365, 0.095, 0.013, valve_red, iron_match, segs=12)

        # Brass pressure gauge riser (+X faces -Y for 3/4 HERO; -X faces +Y for BACK / yaw=180)
        gy_dir = -1.0 if side > 0 else 1.0
        b.add_cyl_between(f"man_grise_{tag}", (side * 1.500, 1.600, 1.075), (side * 1.500, 1.600, 1.160), 0.014, 0.014, 8, socket_steel, uv_weight=0.04)
        b.add_cylinder(f"man_gbez_{tag}", (side * 1.500, 1.600 + gy_dir * 0.006, 1.196), 0.048, 0.046, 0.030, 16, brass, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.002, uv_weight=0.08)
        b.add_cylinder(f"man_gdial_{tag}", (side * 1.500, 1.600 + gy_dir * 0.026, 1.196), 0.038, 0.038, 0.012, 16, dial_cream, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.0, uv_weight=0.18)
        b.add_box(f"man_gndl_{tag}", (side * 1.505, 1.600 + gy_dir * 0.035, 1.202), (0.008, 0.008, 0.032), iron_match, rot=(0.0, 0.62 if side > 0 else -0.62, 0.0), bevel=0.0, uv_weight=0.03)

    # 7. Contoured Arctic snow blankets (lower eaves, valley trough, rear roofs & plinth drifts)
    _add_roof_snow_band(b, "sn_eave_L", -1.26, 1.40, -0.89, 1.59, -1.28, 1.16, 0.048, 0.6, snow)
    _add_roof_snow_band(b, "sn_eave_R", 0.89, 1.59, 1.26, 1.40, -1.28, 1.16, 0.048, 1.8, snow)
    _add_roof_snow_band(b, "sn_val_L", -0.39, 1.59, -0.02, 1.38, -1.26, 1.12, 0.050, 1.1, snow)
    _add_roof_snow_band(b, "sn_val_R", 0.02, 1.38, 0.39, 1.59, -1.26, 1.12, 0.050, 2.5, snow)
    # Rear annex roof snow cushions
    _add_snow_drift(b, "sn_anx_L", (-1.04, 1.80, 0.962), (-0.24, 1.80, 0.962), (0, -1, 0), 0.28, 0.052, 0.8, snow, 6)
    _add_snow_drift(b, "sn_anx_R", (0.24, 1.80, 0.962), (1.04, 1.80, 0.962), (0, -1, 0), 0.28, 0.052, 2.1, snow, 6)
    # Side plinth & outer ledge drifts hugging counterfort buttresses
    _add_snow_drift(b, "sn_pl_L", (-1.34, -1.26, 0.240), (-1.34, 1.20, 0.240), (-1, 0, 0), 0.22, 0.072, 0.4, snow, 10)
    _add_snow_drift(b, "sn_pl_R", (1.34, -1.26, 0.240), (1.34, 1.20, 0.240), (1, 0, 0), 0.22, 0.072, 1.7, snow, 10)
    _add_snow_drift(b, "sn_base_L", (-1.66, -1.36, 0.120), (-1.66, 1.28, 0.120), (1, 0, 0), 0.18, 0.055, 1.2, snow, 10)
    _add_snow_drift(b, "sn_base_R", (1.66, -1.36, 0.120), (1.66, 1.28, 0.120), (-1, 0, 0), 0.18, 0.055, 2.8, snow, 10)

    out_glb = b.finalize_and_bake(
        stem="bld_dual_factory",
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
    build_hero_dual_factory()
