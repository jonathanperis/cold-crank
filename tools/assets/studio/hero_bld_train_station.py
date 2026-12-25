#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #20: Train Station (`bld_train_station`).

Matches docs/concepts/assets/bld_train_station_turnaround.jpg 1:1, grounded at Z=0.000
and strictly inside SpatialCollisionSystem bounds (±2.75 × ±1.75 m):
  - Crushed-gravel ballast bed, 15 timber sleepers, twin steel I-rails along X-axis (Y=±0.42)
  - Twin raised concrete boarding platforms (Y=±0.84..±1.68, X=-2.56..+2.56, Z=0.00..0.35)
  - Monumental vaulted concrete train shed (X=-1.84..+1.84, Y=-1.20..+1.20) with BOTH end
    portal gables (clock +X, rear -X) built as single unified manifold bmeshes (zero slice stripes!)
  - Grand circular brass-rimmed analog station clock centered above +X arch gable
  - Side colonnades with open outer bays, central waiting/ticket rooms, riveted doors, crates,
    and 4 recessed multi-pane clerestory windows per side (warm amber inner bays, dimmer outer)
  - Unified curved standing-seam dark-steel barrel roof + raised louvered ridge monitor
  - Twin cantilevered sloped standing-seam dark-iron platform canopies on 5 slender columns
    per side with open-truss lattice girders & curved knee brackets
  - Front-left (-X,-Y) stepped concrete boiler/water tower annex with ladder, feed pipe,
    lower firebox housing, grab hoops, and tall banded hollow smokestack (soot-black bore)
  - Sculpted organic Arctic snow drifts (strictly clear of railway tracks!)

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_train_station.py
"""

import math
import os
import random
import sys
import tempfile
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_mat(name: str, base_color, roughness: float = 0.78, metallic: float = 0.05,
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
                    roughness: float = 0.92, metallic: float = 0.02):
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


def _add_ballast_stones(b: HeroSceneBuilder, mat_ballast):
    """Subtle low-poly angular crushed-gravel stones on exposed outer shoulders (matching #21)."""
    rng = random.Random(2021)
    bm = bmesh.new()
    for _ in range(32):
        end_s = -1.0 if rng.random() < 0.5 else 1.0
        sx = end_s * rng.uniform(1.96, 2.62)
        side = -1.0 if rng.random() < 0.5 else 1.0
        sy = side * rng.uniform(0.56, 0.72)
        sz = 0.106
        r = rng.uniform(0.015, 0.026)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        yaw = rng.uniform(0.0, math.tau)
        cy, sya = math.cos(yaw), math.sin(yaw)
        for v in res["verts"]:
            px = v.co.x * rng.uniform(0.8, 1.25)
            py = v.co.y * rng.uniform(0.8, 1.25)
            pz = v.co.z * 0.55
            v.co = Vector((sx + px * cy - py * sya, sy + px * sya + py * cy, sz + pz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("ballast_stones", bm, mat_ballast, smooth_angle_deg=18.0, uv_weight=0.85)


def _add_colonnade_arch_haunch(b: HeroSceneBuilder, name: str, bx_c: float, wy: float,
                               half_span: float, z_spring: float, z_top: float,
                               thickness: float, mat_conc, n_seg: int = 12):
    """Clean concrete arched spandrel haunch filling outer colonnade bay beneath lintel."""
    y0 = wy - thickness * 0.5
    y1 = wy + thickness * 0.5
    bm = bmesh.new()
    vi0, vo0, vi1, vo1 = [], [], [], []
    for i in range(n_seg + 1):
        ang = math.pi * (1.0 - i / float(n_seg))
        px = bx_c + math.cos(ang) * half_span
        pz = z_spring + math.sin(ang) * (z_top - z_spring - 0.03)
        vi0.append(bm.verts.new((px, y0, pz)))
        vo0.append(bm.verts.new((px, y0, z_top)))
        vi1.append(bm.verts.new((px, y1, pz)))
        vo1.append(bm.verts.new((px, y1, z_top)))
    for i in range(n_seg):
        bm.faces.new((vi0[i], vi0[i + 1], vo0[i + 1], vo0[i]))
        bm.faces.new((vi1[i + 1], vi1[i], vo1[i], vo1[i + 1]))
        bm.faces.new((vi0[i + 1], vi0[i], vi1[i], vi1[i + 1]))
        bm.faces.new((vo0[i], vo0[i + 1], vo1[i + 1], vo1[i]))
    bm.faces.new((vi0[0], vo0[0], vo1[0], vi1[0]))
    bm.faces.new((vo0[n_seg], vi0[n_seg], vi1[n_seg], vo1[n_seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=28.0, uv_weight=0.35)


def _add_handwheel_x(b: HeroSceneBuilder, name: str, cx: float, cy: float, cz: float,
                     radius: float, tube_r: float, mat_wheel, mat_iron, segs: int = 12):
    """Spoked cast-iron shutoff handwheel facing +X in the YZ plane."""
    bm = bmesh.new()
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * ((k + 1) % segs) / segs
        p0 = Vector((cx, cy + math.cos(a0) * radius, cz + math.sin(a0) * radius))
        p1 = Vector((cx, cy + math.cos(a1) * radius, cz + math.sin(a1) * radius))
        mid = 0.5 * (p0 + p1)
        seg_len = (p1 - p0).length * 1.08
        tang = (p1 - p0).normalized()
        rot = Vector((0.0, 0.0, 1.0)).rotation_difference(tang).to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=6, radius1=tube_r, radius2=tube_r,
            depth=seg_len, matrix=Matrix.Translation(mid) @ rot,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"{name}_rim", bm, mat_wheel, smooth_angle_deg=45.0, uv_weight=0.14)
    for si in range(4):
        ang = math.pi * 0.25 + si * math.pi * 0.5
        b.add_cyl_between(
            f"{name}_sp_{si}",
            (cx, cy, cz),
            (cx, cy + math.cos(ang) * (radius - tube_r * 0.4), cz + math.sin(ang) * (radius - tube_r * 0.4)),
            0.007, 0.007, 5, mat_wheel, uv_weight=0.03,
        )
    b.add_cylinder(f"{name}_nut", (cx + 0.006, cy, cz), 0.015, 0.015, 0.016, 6, mat_iron,
                   rot=(0.0, math.pi * 0.5, 0.0), bevel=0.002, uv_weight=0.03)


def _tint_mat_copy(src_mat, new_name: str, mul_rgb):
    mat = src_mat.copy()
    mat.name = new_name
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bc_inp = bsdf.inputs["Base Color"]
    if bc_inp.is_linked:
        src_sock = bc_inp.links[0].from_socket
        nt.links.remove(bc_inp.links[0])
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "MULTIPLY"
        vm.inputs[1].default_value = mul_rgb
        nt.links.new(src_sock, vm.inputs[0])
        nt.links.new(vm.outputs["Vector"], bc_inp)
    else:
        r, g, bl, a = bc_inp.default_value
        bc_inp.default_value = (r * mul_rgb[0], g * mul_rgb[1], bl * mul_rgb[2], a)
    return mat


def _add_saddle_cradle(b: HeroSceneBuilder, name: str, center_pos: Vector, out_dir: Vector,
                       r_pipe: float, mat_iron, half_t: float = 0.024):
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


def _add_step_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward_dir, depth: float,
                         peak_h: float, phase: float, mat_snow, n_len: int = 8, n_prof: int = 5):
    v0 = Vector(p0)
    v1 = Vector(p1)
    out = Vector(outward_dir).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.85) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.004 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
        ]
        for j in range(2, n_prof - 1):
            s = (j - 1) / float(n_prof - 2)
            pts.append(
                bp + out * (depth * env * s)
                + up * (peak_h * env * ((1.0 - s) ** 1.15) * (1.0 + 0.14 * math.sin(math.pi * s)))
            )
        pts.append(bp + out * (depth * env) - up * 0.002)
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(n_len - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_prof):
            jn = (j + 1) % n_prof
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.38)


def _add_hollow_cyl(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float, z1: float,
                    r_out: float, r_in: float, segs: int, mat_out, mat_in, uv_out: float = 0.42, uv_in: float = 0.12):
    bm = bmesh.new()
    ob, ot, ib, it = [], [], [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        ob.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z0)))
        ot.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z1)))
        ib.append(bm.verts.new((cx + ca * (r_in + 0.004), cy + sa * (r_in + 0.004), z0)))
        it.append(bm.verts.new((cx + ca * (r_in + 0.004), cy + sa * (r_in + 0.004), z1)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
        bm.faces.new((ot[k], ot[kn], it[kn], it[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_out, smooth_angle_deg=48.0, uv_weight=uv_out)

    b_in = bmesh.new()
    vb, vt = [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        vb.append(b_in.verts.new((cx + ca * r_in, cy + sa * r_in, z0 + 0.04)))
        vt.append(b_in.verts.new((cx + ca * r_in, cy + sa * r_in, z1 - 0.008)))
    for k in range(segs):
        kn = (k + 1) % segs
        b_in.faces.new((vt[k], vt[kn], vb[kn], vb[k]))
    b_in.faces.new(vb)
    bmesh.ops.recalc_face_normals(b_in, faces=b_in.faces)
    b._finish_bm(f"{name}_bore", b_in, mat_in, smooth_angle_deg=48.0, uv_weight=uv_in)


def _add_portal_gable_x(b: HeroSceneBuilder, prefix: str, cx: float, thickness: float,
                        mat_conc, mat_trim, n_arch: int = 16):
    """Single unified manifold concrete portal gable w/ elliptical train-clearance arch (zero slice stripes!)."""
    x0 = cx - thickness * 0.5
    x1 = cx + thickness * 0.5
    Ry = 0.90
    Rz = 0.61
    z_bot = 0.34
    z_spring = 1.60
    inner = [(-Ry, z_bot)]
    for i in range(n_arch + 1):
        ang = math.pi * (1.0 - i / float(n_arch))
        inner.append((math.cos(ang) * Ry, z_spring + math.sin(ang) * Rz))
    inner.append((Ry, z_bot))

    # Matching outer gable silhouette (same vertex count = n_arch + 3 = 19)
    # 0: (-1.20, 0.34), 1: (-1.20, 1.30), 2..16: smooth stepped gable across top, 17: (+1.20, 1.30), 18: (+1.20, 0.34)
    def gable_z(y: float) -> float:
        ay = abs(y)
        if ay <= 0.28:
            return 2.74
        if ay <= 0.56:
            return 2.74 - (ay - 0.28) * (0.10 / 0.28)
        if ay <= 0.94:
            return 2.64 - (ay - 0.56) * (0.34 / 0.38)
        return 2.30 - (ay - 0.94) * (0.04 / 0.26)

    outer = [(-1.20, z_bot), (-1.20, z_spring)]
    for i in range(1, n_arch):
        t = i / float(n_arch)
        y_o = -1.20 + 2.40 * t
        outer.append((y_o, gable_z(y_o)))
    outer.append((1.20, z_spring))
    outer.append((1.20, z_bot))
    assert len(inner) == len(outer)

    bm = bmesh.new()
    m = len(inner)
    v0i = [bm.verts.new((x0, py, pz)) for py, pz in inner]
    v0o = [bm.verts.new((x0, py, pz)) for py, pz in outer]
    v1i = [bm.verts.new((x1, py, pz)) for py, pz in inner]
    v1o = [bm.verts.new((x1, py, pz)) for py, pz in outer]
    for i in range(m - 1):
        bm.faces.new((v0i[i], v0i[i + 1], v0o[i + 1], v0o[i]))
        bm.faces.new((v1i[i + 1], v1i[i], v1o[i], v1o[i + 1]))
        bm.faces.new((v0i[i + 1], v0i[i], v1i[i], v1i[i + 1]))
        bm.faces.new((v0o[i], v0o[i + 1], v1o[i + 1], v1o[i]))
    # Bottom left & right pier feet
    bm.faces.new((v0i[0], v0o[0], v1o[0], v1i[0]))
    bm.faces.new((v0o[m - 1], v0i[m - 1], v1i[m - 1], v1o[m - 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"{prefix}_wall", bm, mat_conc, smooth_angle_deg=24.0, uv_weight=1.45)

    # Riveted dark-iron unified inner elliptical arch trim ring (crown_in=2.190m, 0 clip vs veh_armored_train)
    bm_tr = bmesh.new()
    tx0, tx1 = x0 - 0.022, x1 + 0.022
    r_in_y, r_in_z = Ry - 0.020, Rz - 0.020
    r_out_y, r_out_z = Ry + 0.022, Rz + 0.022
    ti0, to0, ti1, to1 = [], [], [], []
    for i in range(n_arch + 1):
        ang = math.pi * (1.0 - i / float(n_arch))
        cy, cz = math.cos(ang), math.sin(ang)
        ti0.append(bm_tr.verts.new((tx0, cy * r_in_y, z_spring + cz * r_in_z)))
        to0.append(bm_tr.verts.new((tx0, cy * r_out_y, z_spring + cz * r_out_z)))
        ti1.append(bm_tr.verts.new((tx1, cy * r_in_y, z_spring + cz * r_in_z)))
        to1.append(bm_tr.verts.new((tx1, cy * r_out_y, z_spring + cz * r_out_z)))
    for i in range(n_arch):
        bm_tr.faces.new((ti0[i], ti0[i + 1], to0[i + 1], to0[i]))
        bm_tr.faces.new((ti1[i + 1], ti1[i], to1[i], to1[i + 1]))
        bm_tr.faces.new((ti0[i + 1], ti0[i], ti1[i], ti1[i + 1]))
        bm_tr.faces.new((to0[i], to0[i + 1], to1[i + 1], to1[i]))
    bm_tr.faces.new((ti0[0], to0[0], to1[0], ti1[0]))
    bm_tr.faces.new((to0[n_arch], ti0[n_arch], ti1[n_arch], to1[n_arch]))
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    b._finish_bm(f"{prefix}_arch_trim", bm_tr, mat_trim, smooth_angle_deg=26.0, uv_weight=0.22)

    # Gable coping rim bars along upper stepped profile only (skip vertical outer edges!)
    pts_top = outer[2:-2]
    for i in range(len(pts_top) - 1):
        y_a, z_a = pts_top[i]
        y_b, z_b = pts_top[i + 1]
        b.add_cyl_between(
            f"{prefix}_cope_{i}",
            (cx, y_a, z_a + 0.025), (cx, y_b, z_b + 0.025),
            0.052, 0.052, 6, mat_conc, uv_weight=0.03,
        )
    # Proud stepped corner piers
    sign_x = 1.0 if cx > 0 else -1.0
    for tag, sy in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"{prefix}_pier_{tag}", (cx + sign_x * 0.05, sy * 1.13, 1.35), (0.28, 0.24, 2.02), mat_conc, bevel=0.008, uv_weight=0.45)
        b.add_box(f"{prefix}_pcap_{tag}", (cx + sign_x * 0.05, sy * 1.13, 2.38), (0.31, 0.27, 0.06), mat_conc, bevel=0.005, uv_weight=0.10)


def _add_clerestory_win_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, cz: float, sy: float,
                          w: float, h: float, mat_iron, mat_pane):
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.024, cz - h * 0.5 - 0.015), (w + 0.05, 0.052, 0.028), mat_iron, bevel=0.0, uv_weight=0.06)
    b.add_box(f"{name}_hd", (cx, wy + sy * 0.020, cz + h * 0.5 + 0.014), (w + 0.044, 0.046, 0.024), mat_iron, bevel=0.0, uv_weight=0.05)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.012, wy + sy * 0.020, cz), (0.024, 0.046, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.012, wy + sy * 0.020, cz), (0.024, 0.046, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_pane", (cx, wy + sy * 0.008, cz), (w - 0.004, 0.016, h - 0.004), mat_pane, bevel=0.0, uv_weight=0.38)
    for vi in range(1, 4):
        mx = cx - w * 0.5 + w * (vi / 4.0)
        b.add_box(f"{name}_mv{vi}", (mx, wy + sy * 0.022, cz), (0.013, 0.018, h - 0.004), mat_iron, bevel=0.0, uv_weight=0.02)
    b.add_box(f"{name}_mh", (cx, wy + sy * 0.022, cz), (w - 0.004, 0.018, 0.013), mat_iron, bevel=0.0, uv_weight=0.02)


def _add_barrel_roof(b: HeroSceneBuilder, x_half: float, y_half: float, z_eave: float, z_ridge: float,
                     mat_steel, mat_iron, n_seg: int = 16):
    """Single unified curved standing-seam barrel vault + proud steel ribs."""
    bm = bmesh.new()
    thick = 0.075
    prof = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        y = -y_half + 2.0 * y_half * t
        s = (y / y_half)
        z = z_eave + (z_ridge - z_eave) * (1.0 - s * s * 0.92)
        prof.append((y, z))
    vlt = [bm.verts.new((-x_half, y, z + thick)) for y, z in prof]
    vlb = [bm.verts.new((-x_half, y, z)) for y, z in prof]
    vrt = [bm.verts.new((x_half, y, z + thick)) for y, z in prof]
    vrb = [bm.verts.new((x_half, y, z)) for y, z in prof]
    for i in range(n_seg):
        bm.faces.new((vlt[i], vlt[i + 1], vrt[i + 1], vrt[i]))
        bm.faces.new((vlb[i + 1], vlb[i], vrb[i], vrb[i + 1]))
    bm.faces.new((vlb[0], vlt[0], vrt[0], vrb[0]))
    bm.faces.new((vlt[n_seg], vlb[n_seg], vrb[n_seg], vrt[n_seg]))
    for i in range(n_seg):
        bm.faces.new((vlb[i], vlb[i + 1], vlt[i + 1], vlt[i]))
        bm.faces.new((vrt[i], vrt[i + 1], vrb[i + 1], vrb[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("barrel_roof", bm, mat_steel, smooth_angle_deg=35.0, uv_weight=2.8)

    # 9 standing-seam rib bars curving over the vault
    for ri in range(9):
        rx = -x_half + 0.14 + (2.0 * x_half - 0.28) * (ri / 8.0)
        for i in range(n_seg):
            y0, z0 = prof[i]
            y1, z1 = prof[i + 1]
            b.add_cyl_between(f"br_rib_{ri}_{i}", (rx, y0, z0 + thick + 0.012), (rx, y1, z1 + thick + 0.012),
                              0.014, 0.014, 5, mat_iron, uv_weight=0.01)


def _add_platform_canopy(b: HeroSceneBuilder, tag: str, sy: float, mat_steel, mat_iron):
    """Cantilevered sloped standing-seam steel canopy w/ 5 fluted columns, lattice truss & knee brackets."""
    y_in = sy * 1.18
    y_out = sy * 1.70
    y_mid = 0.5 * (y_in + y_out)
    z_in, z_out = 1.46, 1.26
    ang_x = math.atan2(z_out - z_in, y_out - y_in)
    slab_w = math.hypot(y_out - y_in, z_out - z_in)
    # Canopy roof slab
    b.add_box(f"can_{tag}_roof", (0.0, y_mid, 0.5 * (z_in + z_out) + 0.025), (3.70, slab_w + 0.04, 0.044),
              mat_steel, rot=(ang_x, 0.0, 0.0), bevel=0.004, uv_weight=1.35)
    b.add_box(f"can_{tag}_fascia", (0.0, y_out + sy * 0.012, z_out - 0.01), (3.72, 0.036, 0.090),
              mat_iron, bevel=0.0, uv_weight=0.22)
    for ri in range(9):
        rx = -1.70 + 3.40 * (ri / 8.0)
        b.add_cyl_between(f"can_{tag}_seam_{ri}", (rx, y_in, z_in + 0.056), (rx, y_out, z_out + 0.056),
                          0.012, 0.012, 5, mat_iron, uv_weight=0.01)
    # 5 slender columns + longitudinal truss girder + diagonal lattice struts + knee brackets
    col_xs = (-1.78, -0.90, 0.0, 0.90, 1.78)
    y_col = sy * 1.62
    for ci, cx in enumerate(col_xs):
        if abs(cx) < 0.01:
            continue
        b.add_box(f"can_{tag}_base_{ci}", (cx, y_col, 0.385), (0.11, 0.11, 0.070), mat_iron, bevel=0.004, uv_weight=0.03)
        b.add_cylinder(f"can_{tag}_col_{ci}", (cx, y_col, 0.82), 0.038, 0.032, 0.84, 8, mat_iron, bevel=0.0, uv_weight=0.06)
        b.add_box(f"can_{tag}_cap_{ci}", (cx, y_col, 1.24), (0.09, 0.09, 0.04), mat_iron, bevel=0.0, uv_weight=0.02)
        b.add_cyl_between(f"can_{tag}_kn_{ci}", (cx, y_col, 1.00), (cx, sy * 1.22, 1.38), 0.018, 0.016, 6, mat_iron, uv_weight=0.03)
    # Longitudinal top/bottom chord girders split cleanly around center concrete fuel pier (X=±0.220)
    for side_tag, cx_s in (("L", -1.000), ("R", 1.000)):
        b.add_box(f"can_{tag}_gt_{side_tag}", (cx_s, y_col, 1.21), (1.560, 0.036, 0.032), mat_iron, bevel=0.0, uv_weight=0.07)
        b.add_box(f"can_{tag}_gb_{side_tag}", (cx_s, y_col, 1.09), (1.560, 0.032, 0.028), mat_iron, bevel=0.0, uv_weight=0.06)
    bay_spans = ((-1.78, -0.90, 4), (-0.90, -0.22, 3), (0.22, 0.90, 3), (0.90, 1.78, 4))
    for bi, (xa, xb, n_diag) in enumerate(bay_spans):
        for si in range(n_diag):
            u0 = xa + (xb - xa) * (si / float(n_diag))
            u1 = xa + (xb - xa) * ((si + 1) / float(n_diag))
            if si % 2 == 0:
                b.add_cyl_between(f"can_{tag}_tr_{bi}_{si}", (u0, y_col, 1.09), (u1, y_col, 1.21), 0.009, 0.009, 4, mat_iron, uv_weight=0.01)
            else:
                b.add_cyl_between(f"can_{tag}_tr_{bi}_{si}", (u0, y_col, 1.21), (u1, y_col, 1.09), 0.009, 0.009, 4, mat_iron, uv_weight=0.01)


def _add_clock(b: HeroSceneBuilder, x_face: float, cy: float, cz: float, mat_conc, mat_iron, mat_dial, mat_brass):
    """Grand circular brass-rimmed analog station clock facing +X."""
    b.add_cylinder("clk_stone", (x_face, cy, cz), 0.208, 0.200, 0.055, 20, mat_conc, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.006, uv_weight=0.16)
    b.add_cylinder("clk_bezel", (x_face + 0.024, cy, cz), 0.194, 0.186, 0.044, 20, mat_brass, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.004, uv_weight=0.14)
    b.add_cylinder("clk_dial", (x_face + 0.040, cy, cz), 0.172, 0.172, 0.020, 20, mat_dial, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.28)
    for ti in range(12):
        ang = 2.0 * math.pi * ti / 12.0
        ty = cy + math.cos(ang) * 0.142
        tz = cz + math.sin(ang) * 0.142
        b.add_box(f"clk_tk_{ti}", (x_face + 0.052, ty, tz), (0.010, 0.012, 0.028), mat_iron,
                  rot=(ang + math.pi * 0.5, 0.0, 0.0), bevel=0.0, uv_weight=0.01)
    # 10:10 clock hands + center boss
    b.add_cylinder("clk_boss", (x_face + 0.055, cy, cz), 0.020, 0.016, 0.016, 10, mat_iron, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.01)
    b.add_cyl_between("clk_hr", (x_face + 0.056, cy, cz), (x_face + 0.056, cy - 0.082, cz + 0.048), 0.010, 0.006, 5, mat_iron, uv_weight=0.01)
    b.add_cyl_between("clk_mn", (x_face + 0.058, cy, cz), (x_face + 0.058, cy + 0.105, cz + 0.068), 0.008, 0.004, 5, mat_iron, uv_weight=0.01)


def build_hero_train_station():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_train_station_v2_")
    mats = create_bunker_materials(tmp_dir)

    mats["win_warm"] = _make_mat(
        "Mat_Station_Win_Warm", (0.98, 0.66, 0.24), roughness=0.34, metallic=0.0,
        emit_color=(1.0, 0.56, 0.14), emit_strength=2.2,
    )
    mats["win_dim"] = _make_mat(
        "Mat_Station_Win_Dim", (0.56, 0.50, 0.40), roughness=0.44, metallic=0.10,
        emit_color=(0.90, 0.55, 0.18), emit_strength=0.48,
    )
    mats["clock_dial"] = _make_mat("Mat_Station_Clock_Dial", (0.86, 0.80, 0.66), roughness=0.62, metallic=0.02)
    mats["brass"] = _make_mat("Mat_Station_Brass", (0.58, 0.44, 0.20), roughness=0.56, metallic=0.34)
    mats["valve_red"] = _make_mat("Mat_Station_Valve_Red", (0.36, 0.09, 0.07), roughness=0.72, metallic=0.14)
    mats["timber"] = _make_noisy_mat("Mat_Station_Timber", (0.175, 0.145, 0.115), 0.12, 22.0, roughness=0.90, metallic=0.02)
    mats["conc_tie"] = _make_noisy_mat("Mat_Station_Conc_Tie", (0.285, 0.280, 0.268), 0.10, 18.0, roughness=0.90, metallic=0.02)
    mats["ballast"] = _make_noisy_mat("Mat_Station_Ballast", (0.192, 0.198, 0.212), 0.18, 48.0, roughness=0.96, metallic=0.02)
    mats["rail_steel"] = _make_mat("Mat_Station_Rail_Steel", (0.215, 0.242, 0.280), roughness=0.48, metallic=0.60)
    mats["dark_bore"] = _make_mat("Mat_Station_Dark_Bore", (0.03, 0.035, 0.04), roughness=0.95, metallic=0.02)
    soot_bore = _make_mat("Mat_Station_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)

    b = HeroSceneBuilder("bld_train_station")
    conc = mats["concrete"]
    steel = mats["steel"]
    iron = mats["iron"]
    pipe = mats["pipe"]
    snow = mats["snow"]
    mats["conc_match"] = _tint_mat_copy(conc, "Mat_Station_Conc_Match", (3.45, 3.28, 2.80))
    mats["conc_base_match"] = _tint_mat_copy(conc, "Mat_Station_ConcBase_Match", (2.96, 2.80, 2.38))
    mats["iron_match"] = _tint_mat_copy(iron, "Mat_Station_Iron_Match", (1.02, 1.02, 1.00))
    mats["rail_iron"] = _tint_mat_copy(iron, "Mat_Station_Rail_Iron", (0.76, 0.76, 0.76))
    mats["socket_steel"] = _tint_mat_copy(pipe, "Mat_Station_Socket_Steel", (1.10, 1.18, 1.25))

    # =====================================================================
    # 1. CRUSHED BALLAST BED, 16 SLEEPERS (#21 PARITY) & TWIN STEEL I-RAILS (X=-2.68..+2.68)
    # =====================================================================
    bm_bal = bmesh.new()
    prof_b = [(-0.88, 0.0), (0.88, 0.0), (0.72, 0.11), (-0.72, 0.11)]
    vl = [bm_bal.verts.new((-2.68, py, pz)) for py, pz in prof_b]
    vr = [bm_bal.verts.new((2.68, py, pz)) for py, pz in prof_b]
    for i in range(4):
        inext = (i + 1) % 4
        bm_bal.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm_bal.faces.new(list(reversed(vl)))
    bm_bal.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm_bal, faces=bm_bal.faces)
    b._finish_bm("rail_ballast", bm_bal, mats["ballast"], smooth_angle_deg=24.0, uv_weight=2.4)
    _add_ballast_stones(b, mats["ballast"])

    for si in range(16):
        sx = -2.500 + si * (5.000 / 15.0)
        if si in (1, 4, 7, 11, 14):
            b.add_box(f"sleeper_c_{si}", (sx, 0.0, 0.131), (0.156, 1.34, 0.058), mats["conc_tie"], bevel=0.008, uv_weight=0.09)
        else:
            b.add_box(f"sleeper_w_{si}", (sx, 0.0, 0.132), (0.148, 1.32, 0.056), mats["timber"], bevel=0.005, uv_weight=0.08)
        for ry_tag, ry in (("L", -0.420), ("R", 0.420)):
            b.add_box(f"tp_{si}_{ry_tag}", (sx, ry, 0.161), (0.180, 0.180, 0.014), mats["rail_iron"], bevel=0.0, uv_weight=0.03)
            for c_tag, sy_c in (("in", -1.0), ("out", 1.0)):
                b.add_box(f"clip_{si}_{ry_tag}_{c_tag}", (sx, ry + sy_c * 0.068, 0.178), (0.048, 0.032, 0.022), mats["rail_iron"], bevel=0.0, uv_weight=0.01)
                for bx_s in (-1.0, 1.0):
                    b.add_box(f"spk_{si}_{ry_tag}_{c_tag}_{int(bx_s)}", (sx + bx_s * 0.064, ry + sy_c * 0.072, 0.176),
                              (0.022, 0.022, 0.016), mats["rail_iron"], bevel=0.0, uv_weight=0.005)
    for tag, ry in (("L", -0.420), ("R", 0.420)):
        b.add_box(f"rail_ft_{tag}", (0.0, ry, 0.169), (5.36, 0.112, 0.018), mats["rail_iron"], bevel=0.0, uv_weight=0.22)
        b.add_box(f"rail_wb_{tag}", (0.0, ry, 0.197), (5.36, 0.034, 0.038), mats["rail_iron"], bevel=0.0, uv_weight=0.14)
        b.add_box(f"rail_hd_{tag}", (0.0, ry, 0.228), (5.36, 0.072, 0.024), mats["rail_steel"], bevel=0.003, uv_weight=0.26)
        for fi, fx in enumerate((-2.333, -2.000, 2.000, 2.333)):
            for s_tag, sy_s in (("in", -1.0), ("out", 1.0)):
                b.add_box(f"fp_{tag}_{fi}_{s_tag}", (fx, ry + sy_s * 0.025, 0.197), (0.110, 0.016, 0.030), mats["rail_iron"], bevel=0.0, uv_weight=0.015)
                for b_off in (-0.032, 0.032):
                    b.add_box(f"fpb_{tag}_{fi}_{s_tag}_{b_off:+.2f}", (fx + b_off, ry + sy_s * 0.036, 0.197),
                              (0.014, 0.010, 0.014), mats["rail_iron"], bevel=0.0, uv_weight=0.005)

    # =====================================================================
    # 2. TWIN RAISED CONCRETE BOARDING PLATFORMS (Y=±0.84..±1.68, Z=0.00..0.35)
    # =====================================================================
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_box(f"plat_base_{tag}", (0.0, sy * 1.26, 0.155), (5.12, 0.80, 0.310), conc, bevel=0.006, uv_weight=2.6)
        b.add_box(f"plat_cope_{tag}", (0.0, sy * 1.26, 0.330), (5.16, 0.84, 0.040), conc, bevel=0.005, uv_weight=1.9)

    # =====================================================================
    # 3. MONUMENTAL ARCHED PORTAL GABLES (+X CLOCK, -X REAR) & CLOCK
    # =====================================================================
    _add_portal_gable_x(b, "portal_E", 1.84, 0.24, conc, mats["iron_match"], n_arch=16)
    _add_portal_gable_x(b, "portal_W", -1.84, 0.24, conc, mats["iron_match"], n_arch=16)
    _add_clock(b, 1.986, 0.0, 2.40, conc, iron, mats["clock_dial"], mats["brass"])

    # =====================================================================
    # 4. TWIN SIDE COLONNADES, WAITING ROOMS & UPPER CLERESTORY WINDOWS
    # =====================================================================
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        wy = sy * 1.14
        # 3 interior concrete side piers (outer corners already carried by portal_E/W_pier — zero Z-fighting!)
        for pi, px in enumerate((-0.90, 0.0, 0.90)):
            b.add_box(f"scol_{tag}_{pi}", (px, wy, 1.32), (0.18, 0.22, 1.96), conc, bevel=0.006, uv_weight=0.38)
        # Central 2 bays enclosed (X=-0.84..+0.84, Z=0.34..1.46); outer bays vaulted OPEN arches!
        b.add_box(f"wait_{tag}", (0.0, sy * 1.09, 0.90), (1.72, 0.14, 1.12), conc, bevel=0.0, uv_weight=0.95)
        b.add_box(f"lintel_{tag}", (0.0, wy, 1.40), (3.60, 0.20, 0.12), conc, bevel=0.004, uv_weight=0.58)
        for bi, bx_c in enumerate((-1.37, 1.37)):
            _add_colonnade_arch_haunch(b, f"col_arch_{tag}_{bi}", bx_c, wy, 0.38, 0.98, 1.39, 0.20, conc, n_seg=12)
        # Riveted dark-steel double door in bay (+0.45) & wooden crates in bay (-0.45)
        b.add_box(f"wdoor_fr_{tag}", (0.45, sy * 1.168, 0.69), (0.50, 0.04, 0.70), iron, bevel=0.0, uv_weight=0.12)
        b.add_box(f"wdoor_lf_{tag}", (0.45, sy * 1.186, 0.68), (0.42, 0.022, 0.64), steel, bevel=0.003, uv_weight=0.18)
        b.add_box(f"wdoor_sm_{tag}", (0.45, sy * 1.198, 0.68), (0.018, 0.014, 0.64), iron, bevel=0.0, uv_weight=0.02)
        b.add_box(f"crate_{tag}_a", (-0.54, sy * 1.30, 0.46), (0.28, 0.22, 0.24), mats["timber"], bevel=0.003, uv_weight=0.08)
        b.add_box(f"crate_{tag}_b", (-0.28, sy * 1.29, 0.42), (0.22, 0.20, 0.16), mats["timber"], bevel=0.003, uv_weight=0.06)
        b.add_box(f"crate_{tag}_c", (-0.48, sy * 1.30, 0.64), (0.20, 0.18, 0.14), mats["timber"], bevel=0.003, uv_weight=0.05)

        # Upper clerestory wall sill/spandrel & 4 recessed mullioned windows
        b.add_box(f"cl_sill_{tag}", (0.0, wy, 1.54), (3.62, 0.20, 0.16), conc, bevel=0.004, uv_weight=0.55)
        b.add_box(f"cl_top_{tag}", (0.0, wy, 2.21), (3.62, 0.20, 0.14), conc, bevel=0.004, uv_weight=0.50)
        for wi, wx in enumerate((-1.34, -0.45, 0.45, 1.34)):
            pane_mat = mats["win_warm"] if wi in (1, 2) else mats["win_dim"]
            _add_clerestory_win_y(b, f"clw_{tag}_{wi}", wx, sy * 1.15, 1.88, sy, 0.68, 0.52, iron, pane_mat)

    # =====================================================================
    # 5. CURVED BARREL ROOF, LOUVERED RIDGE MONITOR & PLATFORM CANOPIES
    # =====================================================================
    # Curved barrel roof tucked cleanly beneath gable coping (zero poking ears!)
    _add_barrel_roof(b, 1.73, 1.18, 2.18, 2.58, steel, iron, n_seg=16)
    # Central raised louvered monitor skylight seated cleanly on barrel vault crown
    b.add_box("mon_core", (0.0, 0.0, 2.74), (3.36, 0.68, 0.26), steel, bevel=0.005, uv_weight=1.15)
    b.add_box("mon_cap", (0.0, 0.0, 2.89), (3.44, 0.78, 0.052), iron, bevel=0.004, uv_weight=0.95)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_box(f"mon_lv_{tag}", (0.0, sy * 0.348, 2.75), (3.18, 0.022, 0.12), mats["dark_bore"], bevel=0.0, uv_weight=0.18)
        for li in range(13):
            lx = -1.52 + li * 0.253
            b.add_box(f"mon_m_{tag}_{li}", (lx, sy * 0.358, 2.75), (0.018, 0.022, 0.13), iron, bevel=0.0, uv_weight=0.01)

    # 4 hanging industrial enamel-dome amber tunnel lanterns inside vaulted shed (matching 02_concept_integrated.jpg)
    li = 0
    for lx in (-1.30, 1.30):
        for ly in (-0.44, 0.44):
            b.add_cyl_between(f"lamp_rod_{li}", (lx, ly, 2.53), (lx, ly, 2.15), 0.008, 0.008, 6, mats["iron_match"], uv_weight=0.02)
            b.add_cylinder(f"lamp_sh_{li}", (lx, ly, 2.125), 0.092, 0.024, 0.070, 12, mats["iron_match"], bevel=0.0, uv_weight=0.08)
            bm_lg = bmesh.new()
            bmesh.ops.create_icosphere(bm_lg, subdivisions=2, radius=0.048, matrix=Matrix.Translation((lx, ly, 2.085)))
            bmesh.ops.recalc_face_normals(bm_lg, faces=bm_lg.faces)
            b._finish_bm(f"lamp_globe_{li}", bm_lg, mats["win_warm"], smooth_angle_deg=65.0, uv_weight=0.14)
            li += 1

    _add_platform_canopy(b, "F", -1.0, steel, iron)
    _add_platform_canopy(b, "B", 1.0, steel, iron)

    # Symmetric Front (-Y / Godot +Z) & Back (+Y / Godot -Z) brutalist canopy-bearing fueling stanchion piers,
    # unobstructed passenger walkways (sub-deck drop riser), side gauge + red handwheel, and standard
    # Y=0.880m 12-bolt pipe sockets at Y_mating = ±1.800m (bolts ±1.812m).
    bolt_rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")
    bolt_rot_z = Matrix.Rotation(0.0, 4, "Z")
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        # Monolithic stepped plinth & coping matching plat_base/plat_cope
        b.add_box(f"man_plinth_{tag}", (0.0, sy * 1.600, 0.155), (0.520, 0.280, 0.310), mats["conc_base_match"], bevel=0.006, uv_weight=1.10)
        b.add_box(f"man_cope_{tag}", (0.0, sy * 1.600, 0.330), (0.560, 0.320, 0.040), mats["conc_base_match"], bevel=0.005, uv_weight=0.65)
        # Tapered monolithic concrete pier shaft (Z=0.350..1.190)
        b.add_box(f"man_shaft_{tag}", (0.0, sy * 1.595, 0.770), (0.440, 0.230, 0.840), mats["conc_match"], bevel=0.008, uv_weight=1.60)
        # 4 vertical corner iron armor angles & 2 horizontal riveted steel tie-bands
        for sx in (-1.0, 1.0):
            for dy in (-1.0, 1.0):
                b.add_box(f"man_ang_{tag}_{int(sx)}_{int(dy)}", (sx * 0.214, sy * (1.595 + dy * 0.109), 0.770),
                          (0.026, 0.026, 0.840), mats["iron_match"], bevel=0.0, uv_weight=0.10)
            b.add_box(f"man_gus_{tag}_{int(sx)}", (sx * 0.230, sy * 1.610, 1.150),
                      (0.024, 0.110, 0.170), mats["iron_match"], bevel=0.002, uv_weight=0.08)
        for bi, bz in enumerate((0.560, 1.150)):
            b.add_box(f"man_band_{tag}_{bi}", (0.0, sy * 1.595, bz), (0.468, 0.256, 0.034), mats["iron_match"], bevel=0.002, uv_weight=0.18)
        # Load-bearing steel canopy capital seated cleanly under canopy roof/girders
        b.add_box(f"man_cap_{tag}", (0.0, sy * 1.590, 1.215), (0.500, 0.220, 0.056), mats["iron_match"], bevel=0.004, uv_weight=0.22)
        for ki, kx in enumerate((-0.16, 0.16)):
            b.add_cyl_between(f"man_kn_{tag}_{ki}", (kx, sy * 1.54, 1.00), (kx, sy * 1.22, 1.38),
                              0.018, 0.016, 6, mats["iron_match"], uv_weight=0.03)
        # Compact vertical sub-platform fuel drop manifold (leaves passenger walkway & waiting doors 100% open!)
        b.add_swept_pipe(
            f"man_drop_{tag}",
            [(0.0, sy * 1.500, 0.880), (0.0, sy * 1.400, 0.880), (0.0, sy * 1.400, 0.350)],
            radius=0.095, segs=12, mat=mats["socket_steel"], flange_mat=mats["iron_match"],
            bend_radius=0.07, flanges=True, uv_weight=0.55,
        )
        b.add_cylinder(f"man_culv_{tag}", (0.0, sy * 1.400, 0.370), 0.142, 0.148, 0.040, 16, mats["iron_match"], bevel=0.003, uv_weight=0.16)
        bm_cb = bmesh.new()
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0
            bmesh.ops.create_cone(
                bm_cb, cap_ends=True, segments=6, radius1=0.010, radius2=0.010, depth=0.018,
                matrix=Matrix.Translation((math.cos(ang) * 0.122, sy * 1.400 + math.sin(ang) * 0.122, 0.394)) @ bolt_rot_z,
            )
        b._finish_bm(f"man_culv_bolts_{tag}", bm_cb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.06)
        # +X side manifold boss, pressure gauge & crimson spoked shutoff handwheel
        b.add_box(f"man_sboss_{tag}", (0.235, sy * 1.595, 0.860), (0.042, 0.140, 0.260), mats["iron_match"], bevel=0.003, uv_weight=0.10)
        b.add_cylinder(f"man_gbez_{tag}", (0.262, sy * 1.595, 0.960), 0.046, 0.044, 0.028, 16, mats["brass"],
                       rot=(0.0, math.pi * 0.5, 0.0), bevel=0.002, uv_weight=0.06)
        b.add_cylinder(f"man_gdial_{tag}", (0.272, sy * 1.595, 0.960), 0.036, 0.036, 0.012, 16, mats["clock_dial"],
                       rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.18)
        b.add_box(f"man_gndl_{tag}", (0.281, sy * 1.599, 0.966), (0.009, 0.008, 0.032), mats["iron_match"],
                  rot=(0.62, 0.0, 0.0), bevel=0.0, uv_weight=0.03)
        b.add_cyl_between(f"man_vstem_{tag}", (0.245, sy * 1.595, 0.780), (0.292, sy * 1.595, 0.780),
                          0.014, 0.014, 8, mats["socket_steel"], uv_weight=0.03)
        _add_handwheel_x(b, f"man_vwh_{tag}", 0.292, sy * 1.595, 0.780, 0.068, 0.010, mats["valve_red"], mats["iron_match"], segs=12)
        # Outer bolted faceplate, grounded saddle cradle w/ angled steel gusset struts & Y=0.880m socket
        b.add_box(f"man_plate_{tag}", (0.0, sy * 1.718, 0.880), (0.420, 0.026, 0.420), mats["iron_match"], bevel=0.004, uv_weight=0.75)
        bm_mb = bmesh.new()
        for bx, bz in ((-0.162, -0.162), (0.0, -0.162), (0.162, -0.162), (-0.162, 0.0), (0.162, 0.0), (-0.162, 0.162), (0.0, 0.162), (0.162, 0.162)):
            bmesh.ops.create_cone(
                bm_mb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                depth=0.020, matrix=Matrix.Translation((bx, sy * 1.734, 0.880 + bz)) @ bolt_rot_x,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.20)
        _add_saddle_cradle(b, f"man_saddle_{tag}", Vector((0.0, sy * 1.740, 0.880)), Vector((0.0, sy, 0.0)), 0.205, mats["iron_match"], half_t=0.018)
        b.add_box(f"man_splate_{tag}", (0.0, sy * 1.740, 0.658), (0.340, 0.056, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.34)
        for gi, gx in enumerate((-0.11, 0.11)):
            b.add_cyl_between(f"man_sgus_{tag}_{gi}", (gx, sy * 1.660, 0.555), (gx, sy * 1.740, 0.654),
                              0.020, 0.016, 6, mats["iron_match"], uv_weight=0.04)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", Vector((0.0, sy * 1.530, 0.880)), Vector((0.0, sy, 0.0)), 0.270,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", (0.0, sy * 1.772, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
            rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.45,
        )

    # =====================================================================
    # 6. FRONT-LEFT (-X,-Y) BOILER/WATER TOWER ANNEX & SMOKESTACK
    # =====================================================================
    tx, ty = -2.16, -1.24
    b.add_box("tw_base", (tx, ty, 0.90), (0.58, 0.58, 1.12), conc, bevel=0.006, uv_weight=0.85)
    b.add_box("tw_ledge", (tx, ty, 1.49), (0.64, 0.64, 0.06), conc, bevel=0.005, uv_weight=0.22)
    b.add_box("tw_tank", (tx, ty, 1.90), (0.52, 0.52, 0.76), conc, bevel=0.006, uv_weight=0.72)
    b.add_box("tw_rim", (tx, ty, 2.30), (0.56, 0.56, 0.056), iron, bevel=0.0, uv_weight=0.22)
    # 4 corner concrete ribs
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_box(f"tw_rib_{int(sx)}_{int(sy)}", (tx + sx * 0.26, ty + sy * 0.26, 1.32), (0.075, 0.075, 1.94), conc, bevel=0.004, uv_weight=0.14)
    # Lower iron firebox/service housing on -X face
    b.add_box("tw_fbox", (tx - 0.34, ty, 0.72), (0.20, 0.42, 0.76), steel, bevel=0.004, uv_weight=0.30)
    b.add_box("tw_fcap", (tx - 0.34, ty, 1.115), (0.24, 0.46, 0.032), iron, bevel=0.0, uv_weight=0.08)
    # Roof grab hoops (2 U-hoops)
    for dy in (-0.14, 0.14):
        b.add_cyl_between(f"tw_gr1_{dy:.2f}", (tx - 0.12, ty + dy, 2.32), (tx - 0.12, ty + dy, 2.48), 0.011, 0.011, 5, iron, uv_weight=0.01)
        b.add_cyl_between(f"tw_gr2_{dy:.2f}", (tx + 0.12, ty + dy, 2.32), (tx + 0.12, ty + dy, 2.48), 0.011, 0.011, 5, iron, uv_weight=0.01)
        b.add_cyl_between(f"tw_gr3_{dy:.2f}", (tx - 0.12, ty + dy, 2.48), (tx + 0.12, ty + dy, 2.48), 0.011, 0.011, 5, iron, uv_weight=0.01)
    # Vertical steel ladder & insulated feed pipe on -Y face
    for dx in (-0.09, 0.09):
        b.add_cyl_between(f"tw_lr_{dx:.2f}", (tx + 0.10 + dx, ty - 0.32, 0.35), (tx + 0.10 + dx, ty - 0.32, 2.42), 0.012, 0.012, 5, iron, uv_weight=0.03)
    for ri in range(11):
        rz = 0.48 + ri * 0.18
        b.add_cyl_between(f"tw_lg_{ri}", (tx + 0.01, ty - 0.32, rz), (tx + 0.19, ty - 0.32, rz), 0.008, 0.008, 4, iron, uv_weight=0.01)
    b.add_swept_pipe(
        "tw_pipe",
        [(tx - 0.16, ty - 0.33, 0.35), (tx - 0.16, ty - 0.33, 1.98), (tx - 0.16, ty - 0.25, 1.98)],
        radius=0.030, segs=8, mat=pipe, flange_mat=iron, bend_radius=0.05, flanges=True, uv_weight=0.14,
    )
    # Tall banded dark-iron cylindrical smokestack w/ hollow soot-black bore
    sx_s, sy_s = tx + 0.02, ty + 0.15
    _add_hollow_cyl(b, "tw_stack", sx_s, sy_s, 2.30, 3.16, 0.104, 0.076, 14, iron, mats["dark_bore"], uv_out=0.45, uv_in=0.10)
    for bz in (2.60, 2.92):
        b.add_cylinder(f"tw_sband_{bz:.2f}", (sx_s, sy_s, bz), 0.114, 0.114, 0.030, 14, steel, bevel=0.0, uv_weight=0.05)
    _add_hollow_cyl(b, "tw_scrown", sx_s, sy_s, 3.12, 3.19, 0.122, 0.078, 14, steel, mats["dark_bore"], uv_out=0.10, uv_in=0.03)

    # =====================================================================
    # 7. SCULPTED ORGANIC SNOW DRIFTS (strictly clear of X-axis rail tracks!)
    # =====================================================================
    _add_step_snow_drift(b, "snow_pf_F1", (-2.50, -1.682, 0.002), (-0.30, -1.682, 0.002), (0, -1, 0), 0.14, 0.054, 0.4, snow, 8, 5)
    _add_step_snow_drift(b, "snow_pf_F2", (0.30, -1.682, 0.002), (2.50, -1.682, 0.002), (0, -1, 0), 0.14, 0.052, 1.5, snow, 8, 5)
    _add_step_snow_drift(b, "snow_pf_B1", (-2.50, 1.682, 0.002), (-0.30, 1.682, 0.002), (0, 1, 0), 0.14, 0.054, 0.9, snow, 8, 5)
    _add_step_snow_drift(b, "snow_pf_B2", (0.30, 1.682, 0.002), (2.50, 1.682, 0.002), (0, 1, 0), 0.14, 0.052, 2.2, snow, 8, 5)
    # Outer ballast snow shoulder kisses bridging #21 bld_rail_track drifts into platform corners
    _add_step_snow_drift(b, "snow_bk_FL", (-2.67, -0.785, 0.002), (-2.54, -0.785, 0.002), (0, -1, 0), 0.16, 0.070, 0.3, snow, 5, 5)
    _add_step_snow_drift(b, "snow_bk_FR", (2.54, -0.785, 0.002), (2.67, -0.785, 0.002), (0, -1, 0), 0.16, 0.070, 1.2, snow, 5, 5)
    _add_step_snow_drift(b, "snow_bk_BL", (-2.67, 0.785, 0.002), (-2.54, 0.785, 0.002), (0, 1, 0), 0.16, 0.070, 1.8, snow, 5, 5)
    _add_step_snow_drift(b, "snow_bk_BR", (2.54, 0.785, 0.002), (2.67, 0.785, 0.002), (0, 1, 0), 0.16, 0.070, 2.6, snow, 5, 5)
    # Platform end corner drifts (stay outside Y=±0.86 clear of rails!)
    _add_step_snow_drift(b, "snow_pe_FL", (-2.562, -1.62, 0.352), (-2.562, -0.96, 0.352), (1, 0, 0), 0.22, 0.036, 0.6, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pe_FR", (2.562, -1.62, 0.352), (2.562, -0.96, 0.352), (-1, 0, 0), 0.22, 0.036, 1.7, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pe_BL", (-2.562, 0.96, 0.352), (-2.562, 1.62, 0.352), (1, 0, 0), 0.22, 0.036, 2.3, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pe_BR", (2.562, 0.96, 0.352), (2.562, 1.62, 0.352), (-1, 0, 0), 0.22, 0.036, 1.1, snow, 5, 5)
    # Barrel roof shoulder drifts & canopy crease drifts (re-seated onto 2.18..2.58 vault!)
    _add_step_snow_drift(b, "snow_br_F", (-1.62, -1.02, 2.34), (1.62, -1.02, 2.34), (0, 1, 0), 0.26, 0.056, 0.5, snow, 10, 5)
    _add_step_snow_drift(b, "snow_br_B", (-1.62, 1.02, 2.34), (1.62, 1.02, 2.34), (0, -1, 0), 0.26, 0.056, 1.9, snow, 10, 5)
    _add_step_snow_drift(b, "snow_can_F", (-1.70, -1.22, 1.50), (1.70, -1.22, 1.50), (0, -1, 0), 0.24, 0.042, 0.8, snow, 9, 5)
    _add_step_snow_drift(b, "snow_can_B", (-1.70, 1.22, 1.50), (1.70, 1.22, 1.50), (0, 1, 0), 0.24, 0.042, 2.1, snow, 9, 5)
    # Water tower top rim snow drift
    _add_step_snow_drift(b, "snow_tw", (tx - 0.22, ty - 0.22, 2.330), (tx + 0.22, ty - 0.22, 2.330), (0, 1, 0), 0.16, 0.032, 1.3, snow, 5, 5)

    out_glb = b.finalize_and_bake(
        stem="bld_train_station",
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
    build_hero_train_station()
