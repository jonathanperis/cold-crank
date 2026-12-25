#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #28: Rival Outpost (`bld_rival_outpost`).

Matches docs/assets/bld_rival_outpost/01_concept_alone.jpg and bld_rival_outpost_turnaround.jpg
cohesively, strictly grounded at Z=0.000 and cleanly inside ±2.15 × ±2.15 m collision bounds
(~3.60 × 3.20 × 3.60 m):
  - Square poured-concrete foundation slab (3.60 × 3.60 × 0.16 m)
  - Chamfered-square brutalist concrete citadel with slight inward batter, 8 bold battered
    counterfort buttresses, recessed roof deck & overhanging beveled octagonal parapet rim
    with bolted iron parapet tie-straps
  - Front (-Y) recessed riveted iron double blast gate + chamfered front louver vent
  - Side (+X / -X) recessed twin-leaf armored blast panels (crimson/charcoal warning chevrons)
  - Twin curved front-corner 3-course burlap sandbag arcs topped with sturdy dark-iron
    concertina razor-wire coils & angled steel stakes
  - Front-left octagonal riveted steel watchtower (crown Z=3.20 m) with flared skirt,
    8 vertical corner ribs, deep crimson-orange glowing 360° visor slit & beveled roof cap
  - Rear (+Y) 3-barrel corrugated steel fuel drum rack, twin utility conduits, vertical hollow
    soot-black stove exhaust flue & rooftop hatch/vent/exhaust housing
  - Contoured Arctic snow drifts banked on parapet edges, roof corners, behind sandbags & plinth

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_rival_outpost.py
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


def _chamfer_sq(half_w: float, ch: float):
    """CCW 8 vertices of a chamfered square (half-size half_w, 45° corner bevel ch)."""
    h = half_w
    a = h - ch
    return [
        (a, -h), (h, -a), (h, a), (a, h),
        (-a, h), (-h, a), (-h, -a), (-a, -h),
    ]


def _add_chamfer_frustum(b: HeroSceneBuilder, name: str, z0: float, z1: float,
                         hw0: float, ch0: float, hw1: float, ch1: float, mat, uv_weight: float = 1.15):
    p0 = _chamfer_sq(hw0, ch0)
    p1 = _chamfer_sq(hw1, ch1)
    bm = bmesh.new()
    v0 = [bm.verts.new((x, y, z0)) for x, y in p0]
    v1 = [bm.verts.new((x, y, z1)) for x, y in p1]
    for i in range(8):
        j = (i + 1) % 8
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_weight)


def _add_parapet_rim(b: HeroSceneBuilder, z0: float, z1: float, hw_out: float, ch_out: float,
                     hw_in: float, ch_in: float, mat):
    """Closed manifold chamfered-square hollow parapet ring framing the recessed roof deck."""
    po = _chamfer_sq(hw_out, ch_out)
    pi = _chamfer_sq(hw_in, ch_in)
    bm = bmesh.new()
    vo_b = [bm.verts.new((x, y, z0)) for x, y in po]
    vo_t = [bm.verts.new((x, y, z1)) for x, y in po]
    vi_b = [bm.verts.new((x, y, z0)) for x, y in pi]
    vi_t = [bm.verts.new((x, y, z1)) for x, y in pi]
    for i in range(8):
        j = (i + 1) % 8
        bm.faces.new((vo_b[i], vo_b[j], vo_t[j], vo_t[i]))
        bm.faces.new((vi_b[j], vi_b[i], vi_t[i], vi_t[j]))
        bm.faces.new((vo_t[i], vo_t[j], vi_t[j], vi_t[i]))
        bm.faces.new((vi_b[i], vi_b[j], vo_b[j], vo_b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("citadel_parapet", bm, mat, smooth_angle_deg=24.0, uv_weight=1.05)


def _add_battered_buttress(b: HeroSceneBuilder, name: str, base_pos, out_dir, tan_dir,
                           width: float, depth_b: float, depth_t: float, z0: float, z1: float, mat):
    bp = Vector(base_pos)
    od = Vector(out_dir).normalized()
    td = Vector(tan_dir).normalized()
    hw = width * 0.5
    pts_ot = [
        bp - od * 0.06 - td * hw + Vector((0, 0, z0)),
        bp + od * depth_b - td * hw + Vector((0, 0, z0)),
        bp + od * depth_t - td * hw + Vector((0, 0, z1)),
        bp - od * 0.06 - td * hw + Vector((0, 0, z1)),
    ]
    pts_p = [p + td * width for p in pts_ot]
    bm = bmesh.new()
    v0 = [bm.verts.new(p) for p in pts_ot]
    v1 = [bm.verts.new(p) for p in pts_p]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=28.0, uv_weight=0.45)


def _add_tube_along_points(bm: bmesh.types.BMesh, pts, radius: float, sides: int = 6):
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(n - 1, i + 1)]
        tang = (p_next - p_prev).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((1.0, 0.0, 0.0))
        u_ax = tang.cross(up).normalized()
        v_ax = tang.cross(u_ax).normalized()
        rings.append([
            bm.verts.new(p + (u_ax * math.cos(2.0 * math.pi * s / sides)
                              + v_ax * math.sin(2.0 * math.pi * s / sides)) * radius)
            for s in range(sides)
        ])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r1[s], r1[sn], r0[sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _add_curved_sandbags_and_wire(b: HeroSceneBuilder, prefix: str, cx: float, cy: float,
                                  r_arc: float, a0_deg: float, a1_deg: float, burlap, iron, seed: int):
    """Curved 3-course sandbag breastwork + sturdy concertina razor-wire coil wrapping plinth corner."""
    rng = random.Random(seed)
    bm_sb = bmesh.new()
    courses = [
        (0.160, 0.105, 6, r_arc + 0.015),
        (0.258, 0.100, 5, r_arc - 0.005),
        (0.352, 0.095, 5, r_arc - 0.025),
    ]
    for ci, (z0, h, cnt, rad) in enumerate(courses):
        for bi in range(cnt):
            f = (bi + 0.5) / float(cnt)
            ang = math.radians(a0_deg + f * (a1_deg - a0_deg))
            px = cx + math.cos(ang) * rad + rng.uniform(-0.006, 0.006)
            py = cy + math.sin(ang) * rad + rng.uniform(-0.006, 0.006)
            pz = z0 + h * 0.48
            rot = Matrix.Rotation(ang + math.pi * 0.5 + rng.uniform(-0.06, 0.06), 4, "Z")
            tmp = bmesh.new()
            bmesh.ops.create_cube(tmp, size=1.0)
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=0.28, segments=1, affect="EDGES", clamp_overlap=True)
            bmesh.ops.transform(
                tmp,
                matrix=Matrix.Translation((px, py, pz)) @ rot @ Matrix.Diagonal((0.22, 0.19, h, 1.0)),
                verts=tmp.verts,
            )
            me = bpy.data.meshes.new("_ro_sb")
            tmp.to_mesh(me)
            tmp.free()
            bm_sb.from_mesh(me)
            bpy.data.meshes.remove(me)
    bmesh.ops.recalc_face_normals(bm_sb, faces=bm_sb.faces)
    b._finish_bm(f"{prefix}_sandbags", bm_sb, burlap, smooth_angle_deg=55.0, uv_weight=0.58)

    # Sturdy concertina wire coil + 4 steel stakes seated into upper sandbags (wire_r=0.013)
    bm_w = bmesh.new()
    for si in range(4):
        f = 0.08 + 0.84 * (si / 3.0)
        ang = math.radians(a0_deg + f * (a1_deg - a0_deg))
        p0 = Vector((cx + math.cos(ang) * (r_arc - 0.02), cy + math.sin(ang) * (r_arc - 0.02), 0.36))
        p1 = Vector((cx + math.cos(ang) * (r_arc + 0.04), cy + math.sin(ang) * (r_arc + 0.04), 0.64))
        _add_tube_along_points(bm_w, [p0, p1], radius=0.015, sides=6)

    coil_pts = []
    n_seg = 60
    n_loops = 7.0
    coil_r = 0.095
    z_mid = 0.535
    for i in range(n_seg + 1):
        f = i / float(n_seg)
        ang = math.radians(a0_deg + f * (a1_deg - a0_deg))
        th = f * n_loops * 2.0 * math.pi
        rr = (r_arc + 0.01) + math.cos(th) * coil_r
        coil_pts.append(Vector((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr, z_mid + math.sin(th) * coil_r)))
    _add_tube_along_points(bm_w, coil_pts, radius=0.013, sides=6)

    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    b._finish_bm(f"{prefix}_wire", bm_w, iron, smooth_angle_deg=50.0, uv_weight=0.38)


def _add_watchtower(b: HeroSceneBuilder, cx: float, cy: float, iron, steel, red_glow):
    """Octagonal riveted gunmetal watchtower with 360° crimson-orange glowing visor slit (Z=1.38..3.20)."""
    # Pedestal & ribs
    b.add_octagonal_frustum("wt_ped", (cx, cy), 1.38, 2.18, 0.44, 0.44, iron, bevel=0.010, uv_weight=0.88)
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        rx = cx + math.cos(a) * (0.44 / math.cos(math.pi / 8.0))
        ry = cy + math.sin(a) * (0.44 / math.cos(math.pi / 8.0))
        b.add_box(f"wt_rib_{k}", (rx, ry, 1.78), (0.048, 0.048, 0.78), steel, rot=(0, 0, a), bevel=0.004, uv_weight=0.14)
    # Flared skirt + lower armored cabin collar
    b.add_octagonal_frustum("wt_skirt", (cx, cy), 2.18, 2.38, 0.44, 0.58, steel, bevel=0.010, uv_weight=0.68)
    b.add_octagonal_frustum("wt_lo", (cx, cy), 2.38, 2.58, 0.58, 0.58, iron, bevel=0.010, uv_weight=0.72)
    # Recessed 360° hostile red-orange visor slit + 8 vertical steel mullions
    b.add_octagonal_frustum("wt_visor", (cx, cy), 2.575, 2.745, 0.525, 0.525, red_glow, bevel=0.0, uv_weight=0.65)
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        rm = 0.588 / math.cos(math.pi / 8.0)
        mx = cx + math.cos(a) * rm
        my = cy + math.sin(a) * rm
        b.add_box(f"wt_mul_{k}", (mx, my, 2.66), (0.056, 0.056, 0.19), steel, rot=(0, 0, a), bevel=0.004, uv_weight=0.12)
    # Upper overhanging brow collar + sloped octagonal armored roof cap
    b.add_octagonal_frustum("wt_brow", (cx, cy), 2.74, 2.94, 0.585, 0.615, iron, bevel=0.012, uv_weight=0.78)
    b.add_octagonal_frustum("wt_roof", (cx, cy), 2.94, 3.20, 0.605, 0.365, steel, bevel=0.014, uv_weight=0.82)
    b.add_octagonal_frustum("wt_cap", (cx, cy), 3.19, 3.225, 0.32, 0.30, iron, bevel=0.006, uv_weight=0.35)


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


def build_hero_rival_outpost(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_outpost_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    conc = _make_mat("Mat_Outpost_Concrete", (0.25, 0.26, 0.27), roughness=0.88, metallic=0.02)
    dark_soot = _make_mat("Mat_Outpost_DarkSoot", (0.035, 0.038, 0.042), roughness=0.94, metallic=0.02)
    iron = _make_mat("Mat_Outpost_Iron", (0.062, 0.064, 0.068), roughness=0.58, metallic=0.48)
    steel = _make_mat("Mat_Outpost_Steel", (0.050, 0.052, 0.056), roughness=0.62, metallic=0.42)
    drum = _make_mat("Mat_Outpost_Drum", (0.14, 0.088, 0.066), roughness=0.68, metallic=0.34)
    chevron = _make_mat("Mat_Outpost_Chevron", (0.24, 0.10, 0.08), roughness=0.72, metallic=0.22)
    burlap = _make_mat("Mat_Outpost_Sandbag", (0.30, 0.26, 0.18), roughness=0.94, metallic=0.0)
    snow = _make_mat("Mat_Outpost_Snow", (0.68, 0.73, 0.78), roughness=0.92, metallic=0.0)
    red_glow = _make_mat(
        "Mat_Outpost_RedGlow", (0.95, 0.24, 0.08), roughness=0.22, metallic=0.0,
        emit_color=(0.95, 0.24, 0.08), emit_strength=1.65,
    )
    conc_match = _make_noisy_mat("Mat_Outpost_Conc_Match", (0.210, 0.228, 0.216), 0.14, 10.0, roughness=0.88, metallic=0.02)
    iron_match = _make_noisy_mat("Mat_Outpost_Iron_Match", (0.072, 0.075, 0.084), 0.14, 16.0, roughness=0.62, metallic=0.40)
    socket_steel = _make_noisy_mat("Mat_Outpost_Socket_Steel", (0.140, 0.155, 0.175), 0.10, 14.0, roughness=0.56, metallic=0.45)
    soot_bore = _make_mat("Mat_Outpost_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)
    drum_match = _make_noisy_mat("Mat_Outpost_Drum_Match", (0.145, 0.088, 0.064), 0.22, 16.0, roughness=0.68, metallic=0.34)
    chevron_match = _make_noisy_mat("Mat_Outpost_Chev_Match", (0.24, 0.095, 0.075), 0.14, 14.0, roughness=0.72, metallic=0.20)
    brass = _make_mat("Mat_Outpost_Brass", (0.58, 0.44, 0.20), roughness=0.56, metallic=0.34)
    dial_cream = _make_mat("Mat_Outpost_Dial", (0.86, 0.80, 0.66), roughness=0.62, metallic=0.02)
    valve_red = _make_mat("Mat_Outpost_Valve_Red", (0.36, 0.09, 0.07), roughness=0.72, metallic=0.14)

    b = HeroSceneBuilder("StudioHero_bld_rival_outpost")

    # 1. Square poured-concrete foundation slab (3.60 × 3.60 × 0.16 m, strictly grounded at Z=0.000)
    b.add_box("plinth_slab", (0.0, 0.0, 0.080), (3.60, 3.60, 0.160), conc, bevel=0.014, uv_weight=1.35)

    # 2. Chamfered-square concrete citadel (Z=0.160..1.400) + overhanging hollow parapet rim (1.400..1.580)
    _add_chamfer_frustum(b, "citadel_body", 0.160, 1.400, 1.24, 0.42, 1.19, 0.40, conc, uv_weight=1.45)
    _add_parapet_rim(b, 1.396, 1.580, 1.235, 0.415, 1.045, 0.365, conc)
    # Bolted iron parapet tie-straps hugging the 4 cardinal parapet mid-edges
    for name_t, pos, sz in (
        ("pstrap_F", (0.0, -1.242, 1.495), (0.14, 0.04, 0.19)),
        ("pstrap_B", (0.0, 1.242, 1.495), (0.14, 0.04, 0.19)),
        ("pstrap_R", (1.242, 0.0, 1.495), (0.04, 0.14, 0.19)),
        ("pstrap_L", (-1.242, 0.0, 1.495), (0.04, 0.14, 0.19)),
        ("pstrap_FL", (-0.56, -1.242, 1.495), (0.12, 0.04, 0.19)),
        ("pstrap_FR", (0.56, -1.242, 1.495), (0.12, 0.04, 0.19)),
    ):
        b.add_box(name_t, pos, sz, iron, bevel=0.004, uv_weight=0.12)

    # 3. Eight battered concrete counterfort buttresses (2 flanking each cardinal wall)
    for offs in (-0.58, 0.58):
        _add_battered_buttress(b, f"but_F_{offs:.2f}", (offs, -1.22, 0.0), (0, -1, 0), (1, 0, 0), 0.19, 0.24, 0.06, 0.158, 1.40, conc)
        _add_battered_buttress(b, f"but_B_{offs:.2f}", (offs, 1.22, 0.0), (0, 1, 0), (1, 0, 0), 0.19, 0.24, 0.06, 0.158, 1.40, conc)
        _add_battered_buttress(b, f"but_R_{offs:.2f}", (1.22, offs, 0.0), (1, 0, 0), (0, 1, 0), 0.19, 0.24, 0.06, 0.158, 1.40, conc)
        _add_battered_buttress(b, f"but_L_{offs:.2f}", (-1.22, offs, 0.0), (-1, 0, 0), (0, 1, 0), 0.19, 0.24, 0.06, 0.158, 1.40, conc)

    # 4. Front (-Y) recessed riveted iron double blast gate + front chamfered louver vents
    b.add_box("gate_fr", (0.0, -1.235, 0.650), (0.98, 0.075, 0.98), steel, bevel=0.006, uv_weight=0.52)
    for sub, gx in (("L", -0.22), ("R", 0.22)):
        b.add_box(f"gate_lf_{sub}", (gx, -1.258, 0.625), (0.41, 0.044, 0.90), iron, bevel=0.005, uv_weight=0.45)
        b.add_box(f"gate_bar_{sub}", (gx, -1.284, 0.625), (0.37, 0.016, 0.048), steel, bevel=0.002, uv_weight=0.14)
    # Front-right & front-left 45° chamfer louver vents
    for tag, vx, vy, yaw in (("FR", 1.02, -1.02, -math.pi * 0.25), ("FL", -1.02, -1.02, math.pi * 0.25)):
        b.add_box(f"vent_{tag}", (vx, vy, 0.72), (0.20, 0.055, 0.28), steel, rot=(0, 0, yaw), bevel=0.004, uv_weight=0.18)

    # 5. Side (+X / -X) twin-leaf armored blast panels (crimson/charcoal warning chevrons)
    for side in (-1.0, 1.0):
        st = "R" if side > 0 else "L"
        b.add_box(f"chev_fr_{st}", (side * 1.232, 0.0, 0.625), (0.068, 0.98, 0.86), steel, bevel=0.006, uv_weight=0.42)
        b.add_box(f"chev_pl_{st}", (side * 1.256, 0.0, 0.625), (0.044, 0.88, 0.76), chevron, bevel=0.004, uv_weight=0.72)
        b.add_box(f"chev_sm_{st}", (side * 1.282, 0.0, 0.625), (0.018, 0.026, 0.76), iron, bevel=0.0, uv_weight=0.08)

    # 6. Twin curved front-corner 3-course sandbag breastworks & sturdy concertina wire coils
    _add_curved_sandbags_and_wire(b, "c_FL", -1.02, -1.02, 0.64, 185.0, 260.0, burlap, iron, seed=17)
    _add_curved_sandbags_and_wire(b, "c_FR", 1.02, -1.02, 0.64, 280.0, 355.0, burlap, iron, seed=29)

    # 7. Front-left octagonal riveted steel watchtower (crown Z=3.225 m, matching legacy 3.219 m)
    _add_watchtower(b, -0.66, -0.44, iron, steel, red_glow)

    # 8. Rear (+Y) 3-barrel fuel drum rack, exhaust flue & rooftop hardware
    # Fuel drum rack relocated cleanly to rear-left plinth apron (X=-1.16, Y=+1.50)
    b.add_box("rack_base", (-1.16, 1.50, 0.190), (0.76, 0.30, 0.060), iron_match, bevel=0.004, uv_weight=0.22)
    for rx in (-1.52, -0.80):
        b.add_box(f"rack_post_{rx:.2f}", (rx, 1.62, 0.465), (0.040, 0.040, 0.54), iron_match, bevel=0.003, uv_weight=0.10)
    b.add_box("rack_rail", (-1.16, 1.63, 0.62), (0.76, 0.036, 0.040), iron_match, bevel=0.003, uv_weight=0.14)
    for di, dx in enumerate((-1.38, -1.16, -0.94)):
        b.add_cylinder(f"drum_{di}", (dx, 1.50, 0.49), 0.100, 0.100, 0.54, 12, drum_match, uv_weight=0.34)
        for rz in (0.37, 0.61):
            b.add_cylinder(f"dr_rb_{di}_{rz:.2f}", (dx, 1.50, rz), 0.106, 0.106, 0.026, 12, iron_match, uv_weight=0.10)

    # Fortified full-bay rear (-Z Godot / +Y Blender) fuel intake bulkhead (Y_godot=0.880m, Z_mating=-1.850m)
    bolt_rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")
    b.add_box("man_housing_B", (0.0, 1.350, 0.730), (0.940, 0.300, 1.140), conc_match, bevel=0.010, uv_weight=1.45)
    b.add_box("man_cap_B", (0.0, 1.355, 1.322), (0.970, 0.330, 0.044), iron_match, bevel=0.006, uv_weight=0.45)
    for si, sx in enumerate((-0.452, 0.452)):
        b.add_box(f"man_strap_B_{si}", (sx, 1.496, 0.740), (0.042, 0.032, 1.140), iron_match, bevel=0.003, uv_weight=0.22)
    for ui, ux in enumerate((-0.340, 0.340)):
        b.add_box(f"man_upan_B_{ui}", (ux, 1.506, 0.860), (0.145, 0.022, 0.380), iron_match, bevel=0.003, uv_weight=0.24)
    b.add_box("man_lplate_B", (0.0, 1.508, 0.390), (0.420, 0.024, 0.240), chevron_match, bevel=0.003, uv_weight=0.34)
    for li, lz in enumerate((0.33, 0.39, 0.45)):
        b.add_box(f"man_lv_B_{li}", (0.0, 1.522, lz), (0.370, 0.016, 0.020), iron_match, bevel=0.0, uv_weight=0.06)
    b.add_box("man_plate_B", (0.0, 1.510, 0.880), (0.440, 0.028, 0.440), iron_match, bevel=0.005, uv_weight=0.68)
    bm_bb = bmesh.new()
    for bx, bz in ((-0.172, -0.172), (0.0, -0.172), (0.172, -0.172), (-0.172, 0.0), (0.172, 0.0), (-0.172, 0.172), (0.0, 0.172), (0.172, 0.172)):
        bmesh.ops.create_cone(
            bm_bb, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
            depth=0.022, matrix=Matrix.Translation((bx, 1.526, 0.880 + bz)) @ bolt_rot_x,
        )
    b._finish_bm("man_plate_bolts_B", bm_bb, socket_steel, smooth_angle_deg=35.0, uv_weight=0.18)

    # Grounded steel saddle pier seated flush on plinth_slab (Z=0.160, Y=1.640)
    b.add_box("man_base_B", (0.0, 1.640, 0.175), (0.400, 0.160, 0.030), iron_match, bevel=0.004, uv_weight=0.34)
    bm_ab = bmesh.new()
    for ax in (-0.160, 0.160):
        for ay in (-0.052, 0.052):
            bmesh.ops.create_cone(
                bm_ab, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                depth=0.018, matrix=Matrix.Translation((ax, 1.640 + ay, 0.195)),
            )
    b._finish_bm("man_anchor_bolts_B", bm_ab, socket_steel, smooth_angle_deg=35.0, uv_weight=0.10)
    for pi, px in enumerate((-0.130, 0.130)):
        b.add_box(f"man_post_B_{pi}", (px, 1.640, 0.418), (0.064, 0.066, 0.470), iron_match, bevel=0.004, uv_weight=0.34)
    b.add_box("man_web_B", (0.0, 1.640, 0.418), (0.210, 0.042, 0.455), iron_match, bevel=0.003, uv_weight=0.30)
    b.add_box("man_splate_B", (0.0, 1.640, 0.658), (0.350, 0.120, 0.026), iron_match, bevel=0.004, uv_weight=0.28)
    for gi, gx in enumerate((-0.105, 0.105)):
        b.add_cyl_between(f"man_gus_B_{gi}", (gx, 1.502, 0.480), (gx, 1.640, 0.652), 0.018, 0.015, 6, iron_match, uv_weight=0.06)
    _add_saddle_cradle(b, "man_saddle_B", Vector((0.0, 1.640, 0.880)), Vector((0.0, 1.0, 0.0)), 0.205, iron_match, half_t=0.020)

    # Universal 12-bolt pipe socket (outer face at Y_blender=+1.850m / Z_mating=-1.850m; bolts to -1.862m)
    b.add_standard_pipe_socket(
        "pipe_socket_B", Vector((0.0, 1.220, 0.880)), Vector((0.0, 1.0, 0.0)), 0.630,
        socket_steel, iron_match, socket_steel, soot_bore,
    )
    b.add_cylinder("bore_plug_B", (0.0, 1.822, 0.880), 0.154, 0.154, 0.012, 20, soot_bore, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.45)

    # Top-mounted valve bonnet, stem & horizontal crimson spoked shutoff handwheel
    b.add_cylinder("man_bonnet_B", (0.0, 1.380, 1.375), 0.052, 0.048, 0.065, 12, iron_match, bevel=0.004, uv_weight=0.14)
    b.add_cyl_between("man_vstem_B", (0.0, 1.380, 1.400), (0.0, 1.380, 1.475), 0.016, 0.016, 8, socket_steel, uv_weight=0.04)
    _add_handwheel_z(b, "man_vwh_B", 0.0, 1.380, 1.475, 0.095, 0.013, valve_red, iron_match, segs=12)

    # Brass pressure gauge facing +X on pipe riser
    b.add_cyl_between("man_grise_B", (0.140, 1.640, 1.075), (0.140, 1.640, 1.165), 0.014, 0.014, 8, socket_steel, uv_weight=0.04)
    b.add_cylinder("man_gbez_B", (0.146, 1.640, 1.200), 0.048, 0.046, 0.030, 16, brass, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.002, uv_weight=0.08)
    b.add_cylinder("man_gdial_B", (0.166, 1.640, 1.200), 0.038, 0.038, 0.012, 16, dial_cream, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.18)
    b.add_box("man_gndl_B", (0.175, 1.645, 1.206), (0.008, 0.008, 0.032), iron_match, rot=(0.62, 0.0, 0.0), bevel=0.0, uv_weight=0.03)

    # Vertical soot-black hollow stove exhaust flue seated cleanly onto plinth behind rear-right buttress
    segs = 14
    fx, fy = 0.64, 1.52
    b.add_box("flue_base", (fx, fy, 0.370), (0.24, 0.24, 0.420), steel, bevel=0.010, uv_weight=0.22)
    b.add_box("flue_collar", (fx, fy, 0.595), (0.27, 0.27, 0.042), iron, bevel=0.006, uv_weight=0.14)
    bm_f = bmesh.new()
    prof = [(0.59, 0.092), (1.96, 0.084), (2.06, 0.098), (2.08, 0.098), (2.08, 0.062), (1.84, 0.062)]
    rings = [
        [bm_f.verts.new((fx + math.cos(2.0 * math.pi * k / segs) * r,
                         fy + math.sin(2.0 * math.pi * k / segs) * r, z)) for k in range(segs)]
        for z, r in prof
    ]
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm_f.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bm_f.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    b._finish_bm("exhaust_flue", bm_f, iron, smooth_angle_deg=45.0, uv_weight=0.36)
    b.add_cylinder("flue_bore", (fx, fy, 1.845), 0.060, 0.060, 0.025, segs, dark_soot, uv_weight=0.10)
    # Elbow duct connecting flue to rooftop exhaust box
    b.add_box("flue_duct", (0.64, 1.06, 1.46), (0.12, 0.90, 0.12), steel, bevel=0.008, uv_weight=0.22)
    b.add_box("rf_exh_box", (0.58, 0.56, 1.48), (0.42, 0.42, 0.18), iron, bevel=0.010, uv_weight=0.38)
    # Rooftop square bolted access hatch & louvered vent grille
    b.add_box("rf_hatch", (-0.34, 0.54, 1.432), (0.42, 0.42, 0.072), steel, bevel=0.008, uv_weight=0.34)
    b.add_box("rf_louver", (0.46, -0.50, 1.428), (0.40, 0.36, 0.064), iron, bevel=0.006, uv_weight=0.32)

    # 9. Contoured low-profile Arctic snow drifts (parapet lips, flanks & rounded rear drifts)
    _add_snow_drift(b, "sn_par_F", (0.04, -1.14, 1.580), (0.86, -1.14, 1.580), (0, -1, 0), 0.15, 0.040, 0.7, snow, 8)
    _add_snow_drift(b, "sn_par_R", (1.14, -0.82, 1.580), (1.14, 0.82, 1.580), (1, 0, 0), 0.15, 0.040, 1.9, snow, 8)
    _add_snow_drift(b, "sn_par_B", (-0.82, 1.14, 1.580), (0.42, 1.14, 1.580), (0, 1, 0), 0.15, 0.038, 1.1, snow, 8)
    _add_snow_drift(b, "sn_side_R", (1.28, -0.82, 0.160), (1.28, 0.82, 0.160), (1, 0, 0), 0.30, 0.076, 0.5, snow, 9)
    _add_snow_drift(b, "sn_side_L", (-1.28, -0.82, 0.160), (-1.28, 0.82, 0.160), (-1, 0, 0), 0.30, 0.076, 2.2, snow, 9)
    _add_snow_drift(b, "sn_rear_L", (-1.68, 1.68, 0.160), (-1.38, 1.68, 0.160), (0, 1, 0), 0.11, 0.040, 1.4, snow, 6)
    _add_snow_drift(b, "sn_rear_R", (0.86, 1.32, 0.160), (1.18, 1.32, 0.160), (0, 1, 0), 0.20, 0.054, 2.8, snow, 7)
    _add_snow_drift(b, "sn_sb_FL", (-1.26, -1.56, 0.160), (-0.78, -1.36, 0.160), (0, -1, 0), 0.12, 0.038, 0.9, snow, 7)
    _add_snow_drift(b, "sn_sb_FR", (0.78, -1.36, 0.160), (1.26, -1.56, 0.160), (0, -1, 0), 0.12, 0.038, 2.1, snow, 7)

    out_glb = b.finalize_and_bake(
        stem="bld_rival_outpost",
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
    build_hero_rival_outpost()
