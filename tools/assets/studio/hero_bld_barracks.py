#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #24: Barracks (`bld_barracks`).

Matches docs/concepts/assets/bld_barracks_turnaround.jpg 1:1, strictly grounded at Z=0.000
and fitting cleanly inside ±2.15 × ±2.15 m collision bounds (~3.92 × 2.54 × 3.24 m):
  - Low-slung fortified poured-concrete military hall with battered corner buttresses,
    vertical structural pilasters & recessed snow-rimmed parapet roof deck
  - Front-right (+X, -Y) cantilevered octagonal concrete watchtower with riveted olive-drab
    steel armor belt, warm-amber lit observation window band, roof-access hatch & unified
    tubular steel guardrail
  - Front (-Y) chamfered blast portal with bolted olive-drab steel flanges, double-leaf
    blast doors, horizontal warm-amber transom slit & 3 vertical glowing slit windows
  - Flanking 3-course burlap sandbag breastworks topped with helical barbed-wire coils +
    stacked olive-drab military ammo crates
  - Side (+X/-X) & Rear (+Y) armored doors, clerestory windows, louvered vents, conduits &
    unified iron roof-access ladder
  - Rooftop louvered HVAC/generator box with twin curved ducts, armored roof escape hatch,
    comms junction box & tapered steel lattice radio mast topped with a glowing red beacon

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_barracks.py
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


def _add_handwheel_x(b: HeroSceneBuilder, name: str, cx: float, cy: float, cz: float,
                     radius: float, tube_r: float, mat_wheel, mat_iron,
                     dir_x: float = -1.0, segs: int = 12):
    """Spoked cast-iron shutoff handwheel in the YZ plane facing dir_x."""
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
    b.add_cylinder(f"{name}_nut", (cx + dir_x * 0.006, cy, cz), 0.015, 0.015, 0.016, 6, mat_iron,
                   rot=(0.0, math.pi * 0.5, 0.0), bevel=0.002, uv_weight=0.03)


def _add_tube(bm: bmesh.types.BMesh, pts, radius: float, sides: int = 6):
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        pp = pts[max(0, i - 1)]
        pn = pts[min(n - 1, i + 1)]
        tang = (pn - pp).normalized()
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


def _add_battered_corner(b: HeroSceneBuilder, name: str, cx: float, cy: float,
                         sx: float, sy: float, z0: float, z1: float, mat):
    """Heavy brutalist tapered corner buttress flaring outward along sx, sy at base."""
    bm = bmesh.new()
    bx, by = 0.24, 0.24
    tx, ty = 0.08, 0.08
    # Corner quadrant centered at (cx, cy) stepping inward by 0.14
    ix = cx - sx * 0.16
    iy = cy - sy * 0.16
    vb = [
        bm.verts.new((ix, iy, z0)),
        bm.verts.new((cx + sx * bx, iy, z0)),
        bm.verts.new((cx + sx * bx, cy + sy * by, z0)),
        bm.verts.new((ix, cy + sy * by, z0)),
    ]
    vt = [
        bm.verts.new((ix, iy, z1)),
        bm.verts.new((cx + sx * tx, iy, z1)),
        bm.verts.new((cx + sx * tx, cy + sy * ty, z1)),
        bm.verts.new((ix, cy + sy * ty, z1)),
    ]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=30.0, uv_weight=0.72)


def _add_sandbag_wire_barricade(b: HeroSceneBuilder, name: str, x0: float, x1: float,
                                y_mid: float, burlap, iron, seed: int):
    rng = random.Random(seed)
    bm_sb = bmesh.new()
    span = x1 - x0
    courses = [(0.000, 0.130, 4), (0.125, 0.126, 4), (0.246, 0.122, 3)]
    for z0, h, count in courses:
        bw = span / max(1.0, count - 0.15)
        for i in range(count):
            frac = (i + 0.5) / float(count)
            x = x0 + frac * span + rng.uniform(-0.008, 0.008)
            y = y_mid + rng.uniform(-0.012, 0.012)
            z = z0 + h * 0.48
            tmp = bmesh.new()
            bmesh.ops.create_cube(tmp, size=1.0)
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=0.28, segments=1, affect="EDGES", clamp_overlap=True)
            rot = Matrix.Rotation(rng.uniform(-0.06, 0.06), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "X")
            bmesh.ops.transform(tmp, matrix=Matrix.Translation((x, y, z)) @ rot @ Matrix.Diagonal((bw * 0.94, 0.185, h, 1.0)), verts=tmp.verts)
            me_t = bpy.data.meshes.new("_sb_bar")
            tmp.to_mesh(me_t)
            tmp.free()
            bm_sb.from_mesh(me_t)
            bpy.data.meshes.remove(me_t)
    bmesh.ops.recalc_face_normals(bm_sb, faces=bm_sb.faces)
    b._finish_bm(f"sandbag_{name}", bm_sb, burlap, smooth_angle_deg=55.0, uv_weight=0.52)

    # Top concertina barbed-wire coil + 3 pickets unified into 1 manifold bmesh
    bm_w = bmesh.new()
    for tx in (x0 + 0.05, 0.5 * (x0 + x1), x1 - 0.05):
        _add_tube(bm_w, [Vector((tx, y_mid, 0.25)), Vector((tx, y_mid, 0.52))], 0.012, 6)
    pts = []
    n_seg = 44
    coil_r = 0.088
    for i in range(n_seg + 1):
        f = i / float(n_seg)
        xx = (x0 + 0.03) + f * (span - 0.06)
        th = f * 5.0 * 2.0 * math.pi
        pts.append(Vector((xx, y_mid + math.cos(th) * coil_r, 0.435 + math.sin(th) * coil_r)))
    _add_tube(bm_w, pts, 0.008, 5)
    for zw in (0.39, 0.48):
        _add_tube(bm_w, [Vector((x0 + 0.03, y_mid + 0.03, zw)), Vector((x1 - 0.03, y_mid + 0.03, zw))], 0.005, 4)
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    b._finish_bm(f"wire_{name}", bm_w, iron, smooth_angle_deg=48.0, uv_weight=0.32)


def _add_watchtower(b: HeroSceneBuilder, cx: float, cy: float, conc, olive, steel, iron,
                    win_warm, win_dark, snow):
    """Front-right cantilevered octagonal concrete watchtower with amber slit & guardrail."""
    b.add_octagonal_frustum("wt_plinth", (cx, cy), 0.000, 0.145, 0.55, 0.55, conc, bevel=0.012, uv_weight=0.65)
    b.add_octagonal_frustum("wt_shaft", (cx, cy), 0.145, 1.240, 0.49, 0.39, conc, bevel=0.012, uv_weight=0.95)
    # Riveted olive-drab steel armor belt wrapping lower shaft
    b.add_octagonal_frustum("wt_armor", (cx, cy), 0.240, 0.620, 0.506, 0.478, olive, bevel=0.008, uv_weight=0.70)
    # Bolt beads around armor belt top/bottom
    bm_rv = bmesh.new()
    for k in range(8):
        ang = math.radians(45.0 * (k + 1))
        n = Vector((math.cos(ang), math.sin(ang), 0.0))
        t = Vector((-math.sin(ang), math.cos(ang), 0.0))
        for zb, ap in ((0.28, 0.507), (0.58, 0.483)):
            for u in (-0.12, 0.0, 0.12):
                p = Vector((cx, cy, zb)) + n * ap + t * u
                bmesh.ops.create_cube(bm_rv, size=0.018, matrix=Matrix.Translation(p))
    b._finish_bm("wt_armor_bolts", bm_rv, steel, smooth_angle_deg=30.0, uv_weight=0.22)

    # Corbeled overhang flare + lower cabin wall
    b.add_octagonal_frustum("wt_corbel", (cx, cy), 1.240, 1.400, 0.39, 0.54, conc, bevel=0.012, uv_weight=0.75)
    b.add_octagonal_frustum("wt_cabin_lo", (cx, cy), 1.400, 1.610, 0.54, 0.54, conc, bevel=0.010, uv_weight=0.80)

    # Observation window band (Z=1.610..1.750): lit amber front/right facets, dark rear facets
    for k in range(8):
        ang = math.radians(45.0 * (k + 1))
        n = Vector((math.cos(ang), math.sin(ang), 0.0))
        yaw = math.atan2(n.y, n.x) - math.pi * 0.5
        is_lit = k in (4, 5, 6, 7)  # FL, Front (-Y), FR, Right (+X)
        w_mat = win_warm if is_lit else win_dark
        pos = Vector((cx, cy, 1.680)) + n * 0.485
        b.add_box(f"wt_glz_{k}", tuple(pos), (0.39, 0.055, 0.145), w_mat, rot=(0.0, 0.0, yaw), bevel=0.0, uv_weight=0.45)

    # 8 concrete corner mullions framing observation band
    r_m = 0.535 / math.cos(math.pi / 8.0)
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        mx = cx + math.cos(a) * r_m * 0.94
        my = cy + math.sin(a) * r_m * 0.94
        b.add_box(f"wt_mul_{k}", (mx, my, 1.680), (0.095, 0.095, 0.150), conc, rot=(0.0, 0.0, a), bevel=0.004, uv_weight=0.22)

    # Roof cap + subtle snow rim
    b.add_octagonal_frustum("wt_roof", (cx, cy), 1.750, 1.910, 0.565, 0.525, conc, bevel=0.016, uv_weight=0.88)
    b.add_octagonal_frustum("wt_snow", (cx, cy), 1.908, 1.936, 0.495, 0.440, snow, bevel=0.014, uv_weight=0.45)

    # Rear-left access door on tower cabin facing main roof deck
    b.add_box("wt_roof_door", (cx - 0.34, cy + 0.34, 1.66), (0.28, 0.05, 0.38), steel, rot=(0.0, 0.0, math.radians(45.0)), bevel=0.004, uv_weight=0.28)

    # Unified manifold octagonal tubular guardrail atop watchtower roof (Z=1.910..2.130)
    r_rail = 0.485 / math.cos(math.pi / 8.0)
    corners = [Vector((cx + math.cos(math.radians(22.5 + k * 45.0)) * r_rail,
                       cy + math.sin(math.radians(22.5 + k * 45.0)) * r_rail, 1.910)) for k in range(8)]
    bm_g = bmesh.new()
    for k in range(8):
        p0, p1 = corners[k], corners[(k + 1) % 8]
        _add_tube(bm_g, [p0, p0 + Vector((0, 0, 0.22))], 0.011, 6)
        _add_tube(bm_g, [p0 + Vector((0, 0, 0.11)), p1 + Vector((0, 0, 0.11))], 0.009, 6)
        _add_tube(bm_g, [p0 + Vector((0, 0, 0.22)), p1 + Vector((0, 0, 0.22))], 0.011, 6)
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    b._finish_bm("wt_guardrail", bm_g, iron, smooth_angle_deg=48.0, uv_weight=0.42)


def _add_lattice_mast(b: HeroSceneBuilder, cx: float, cy: float, z0: float, z_top: float,
                      iron, beacon_red):
    """Unified manifold tapered 4-leg steel lattice radio mast + whip + glowing red beacon."""
    bm = bmesh.new()
    n_tiers = 4
    r_bot = 0.135
    r_top = 0.036

    def _corner(frac: float, sx: float, sy: float):
        r = r_bot + (r_top - r_bot) * frac
        return Vector((cx + sx * r, cy + sy * r, z0 + (z_top - z0) * frac))

    signs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    # 4 tapered main corner legs
    for sx, sy in signs:
        _add_tube(bm, [_corner(0.0, sx, sy), _corner(1.0, sx, sy)], 0.011, 6)
    # 4 tiers of horizontal ring braces + X-diagonal lattice struts
    for ti in range(n_tiers):
        f0 = ti / float(n_tiers)
        f1 = (ti + 1) / float(n_tiers)
        for s_i in range(4):
            sa = signs[s_i]
            sb = signs[(s_i + 1) % 4]
            pa0, pb0 = _corner(f0, *sa), _corner(f0, *sb)
            pa1, pb1 = _corner(f1, *sa), _corner(f1, *sb)
            _add_tube(bm, [pa1, pb1], 0.008, 5)
            _add_tube(bm, [pa0, pb1], 0.007, 4)
            _add_tube(bm, [pb0, pa1], 0.007, 4)
    # Top whip antenna rod
    _add_tube(bm, [Vector((cx, cy, z_top - 0.01)), Vector((cx, cy, z_top + 0.25))], 0.008, 6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("radio_mast", bm, iron, smooth_angle_deg=48.0, uv_weight=0.45)

    # Aviation red beacon sphere at mast tip
    bm_b = bmesh.new()
    bmesh.ops.create_uvsphere(bm_b, u_segments=10, v_segments=8, radius=0.028,
                              matrix=Matrix.Translation((cx, cy, z_top + 0.275)))
    b._finish_bm("mast_red_beacon", bm_b, beacon_red, smooth_angle_deg=65.0, uv_weight=0.35)


def _add_roof_ladder(b: HeroSceneBuilder, cx: float, y_wall: float, z0: float, z1: float, iron):
    bm = bmesh.new()
    hw = 0.105
    y_l = y_wall + 0.115
    for sx in (-1.0, 1.0):
        _add_tube(bm, [Vector((cx + sx * hw, y_l, z0)), Vector((cx + sx * hw, y_l, z1))], 0.011, 6)
        # Stand-off wall brackets
        for zb in (z0 + 0.06, 0.5 * (z0 + z1), z1 - 0.10):
            _add_tube(bm, [Vector((cx + sx * hw, y_wall, zb)), Vector((cx + sx * hw, y_l, zb))], 0.008, 5)
    n_rungs = 6
    for i in range(n_rungs):
        zr = z0 + 0.08 + i * ((z1 - z0 - 0.18) / (n_rungs - 1))
        _add_tube(bm, [Vector((cx - hw, y_l, zr)), Vector((cx + hw, y_l, zr))], 0.008, 5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("rear_roof_ladder", bm, iron, smooth_angle_deg=48.0, uv_weight=0.32)


def _add_curved_duct(b: HeroSceneBuilder, name: str, p_box, p_roof, mat):
    """Curved square/round HVAC roof duct curving cleanly from unit side into roof deck."""
    bm = bmesh.new()
    pb, pr = Vector(p_box), Vector(p_roof)
    pts = []
    for i in range(8):
        t = i / 7.0
        # Quarter-ellipse sweep outward then down
        ang = t * math.pi * 0.5
        xx = pb.x + (pr.x - pb.x) * math.sin(ang)
        yy = pb.y + (pr.y - pb.y) * t
        zz = pr.z + (pb.z - pr.z) * math.cos(ang)
        pts.append(Vector((xx, yy, zz)))
    _add_tube(bm, pts, 0.056, 8)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=0.32)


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


def build_hero_barracks(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_barracks_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    conc = _make_mat("Mat_Barracks_Concrete", (0.25, 0.26, 0.27), roughness=0.88, metallic=0.02)
    dark_rec = _make_mat("Mat_Barracks_DarkRecess", (0.045, 0.048, 0.055), roughness=0.92, metallic=0.02)
    steel = _make_mat("Mat_Barracks_Steel", (0.068, 0.072, 0.078), roughness=0.56, metallic=0.45)
    iron = _make_mat("Mat_Barracks_Iron", (0.048, 0.048, 0.050), roughness=0.68, metallic=0.40)
    olive = _make_mat("Mat_Barracks_OliveArmor", (0.145, 0.168, 0.122), roughness=0.64, metallic=0.30)
    burlap = _make_mat("Mat_Barracks_Sandbag", (0.30, 0.27, 0.18), roughness=0.94, metallic=0.0)
    snow = _make_mat("Mat_Barracks_Snow", (0.68, 0.73, 0.78), roughness=0.92, metallic=0.0)
    win_dark = _make_mat("Mat_Barracks_WindowDark", (0.042, 0.056, 0.074), roughness=0.22, metallic=0.36)
    win_warm = _make_mat(
        "Mat_Barracks_WindowWarm", (0.96, 0.44, 0.08), roughness=0.25, metallic=0.05,
        emit_color=(0.96, 0.44, 0.08), emit_strength=0.95,
    )
    beacon_red = _make_mat(
        "Mat_Barracks_RedBeacon", (0.98, 0.14, 0.07), roughness=0.22, metallic=0.05,
        emit_color=(0.98, 0.14, 0.07), emit_strength=1.0,
    )
    conc_match = _make_noisy_mat("Mat_Barracks_Conc_Match", (0.255, 0.262, 0.275), 0.14, 10.0, roughness=0.88, metallic=0.02)
    socket_steel = _make_noisy_mat("Mat_Barracks_Socket_Steel", (0.140, 0.155, 0.175), 0.10, 14.0, roughness=0.56, metallic=0.45)
    iron_match = _make_noisy_mat("Mat_Barracks_Iron_Match", (0.095, 0.098, 0.102), 0.10, 16.0, roughness=0.68, metallic=0.38)
    soot_bore = _make_mat("Mat_Barracks_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)
    brass = _make_mat("Mat_Barracks_Brass", (0.58, 0.44, 0.20), roughness=0.56, metallic=0.34)
    dial_cream = _make_mat("Mat_Barracks_Dial", (0.86, 0.80, 0.66), roughness=0.62, metallic=0.02)
    valve_red = _make_mat("Mat_Barracks_Valve_Red", (0.36, 0.09, 0.07), roughness=0.72, metallic=0.14)

    b = HeroSceneBuilder("StudioHero_bld_barracks")

    # 1. Main brutalist fortified hall (X=-1.61..+1.51, Y=-1.08..+1.08, Z=0.00..1.50)
    b.add_box("hall_plinth", (-0.05, 0.0, 0.065), (3.20, 2.24, 0.130), conc, bevel=0.012, uv_weight=0.95)
    b.add_box("hall_core", (-0.05, 0.0, 0.765), (3.12, 2.16, 1.270), conc, bevel=0.012, uv_weight=1.35)

    # Perimeter roof parapet walls (Z=1.40..1.50, clean non-overlapping bars)
    b.add_box("par_F", (-0.05, -1.03, 1.45), (3.14, 0.12, 0.105), conc, bevel=0.009, uv_weight=0.60)
    b.add_box("par_B", (-0.05, 1.03, 1.45), (3.14, 0.12, 0.105), conc, bevel=0.009, uv_weight=0.60)
    b.add_box("par_L", (-1.56, 0.0, 1.45), (0.12, 1.94, 0.105), conc, bevel=0.009, uv_weight=0.55)
    b.add_box("par_R", (1.46, 0.0, 1.45), (0.12, 1.94, 0.105), conc, bevel=0.009, uv_weight=0.55)

    # Heavy battered corner buttresses (FL, BL, BR — FR holds cantilevered watchtower)
    _add_battered_corner(b, "but_FL", -1.61, -1.08, -1.0, -1.0, 0.000, 1.460, conc)
    _add_battered_corner(b, "but_BL", -1.61, 1.08, -1.0, 1.0, 0.000, 1.460, conc)
    _add_battered_corner(b, "but_BR", 1.51, 1.08, 1.0, 1.0, 0.000, 1.460, conc)

    # Vertical structural pilasters (Front, Back, Sides)
    for px in (-1.36, -0.72, 0.28, 0.68):
        b.add_box(f"pil_F_{px:.2f}", (px, -1.125, 0.748), (0.16, 0.11, 1.496), conc, bevel=0.008, uv_weight=0.55)
    for px in (-1.24, -0.46, 0.32, 1.10):
        b.add_box(f"pil_B_{px:.2f}", (px, 1.125, 0.748), (0.16, 0.11, 1.496), conc, bevel=0.008, uv_weight=0.55)
    for py in (-0.34, 0.34):
        b.add_box(f"pil_L_{py:.2f}", (-1.655, py, 0.748), (0.11, 0.16, 1.496), conc, bevel=0.008, uv_weight=0.50)
    for py in (0.16, 0.76):
        b.add_box(f"pil_R_{py:.2f}", (1.555, py, 0.748), (0.11, 0.16, 1.496), conc, bevel=0.008, uv_weight=0.50)

    # 2. Front-right cantilevered octagonal watchtower
    _add_watchtower(b, 1.28, -0.90, conc, olive, steel, iron, win_warm, win_dark, snow)

    # 3. Front (-Y=-1.08) blast portal, transom, vertical slits, sandbags, wire & crates
    # Chamfered portal surround + dark recess + olive-drab bolted pilaster armor flanges (zero coplanar overlap!)
    b.add_box("portal_hdr", (-0.22, -1.140, 0.86), (0.96, 0.156, 0.16), conc, bevel=0.012, uv_weight=0.45)
    b.add_box("portal_jL", (-0.61, -1.132, 0.395), (0.15, 0.136, 0.79), conc, bevel=0.010, uv_weight=0.35)
    b.add_box("portal_jR", (0.17, -1.132, 0.395), (0.15, 0.136, 0.79), conc, bevel=0.010, uv_weight=0.35)
    b.add_box("portal_back", (-0.22, -1.072, 0.395), (0.70, 0.04, 0.79), dark_rec, bevel=0.0, uv_weight=0.22)
    # Bolted olive-drab steel plates on front central pilasters
    for fx in (-0.72, 0.28):
        b.add_box(f"pil_armor_{fx:.2f}", (fx, -1.186, 0.62), (0.17, 0.028, 0.40), olive, bevel=0.004, uv_weight=0.25)
    # Double-leaf heavy olive-drab steel blast doors
    for side in (-1.0, 1.0):
        dx = -0.22 + side * 0.176
        b.add_box(f"bdoor_{'R' if side > 0 else 'L'}", (dx, -1.105, 0.405), (0.335, 0.042, 0.78), olive, bevel=0.006, uv_weight=0.48)
        b.add_box(f"bdoor_band_{'R' if side > 0 else 'L'}", (dx, -1.130, 0.40), (0.30, 0.016, 0.06), iron, bevel=0.002, uv_weight=0.16)
        b.add_box(f"bdoor_hdl_{'R' if side > 0 else 'L'}", (-0.22 + side * 0.065, -1.136, 0.40), (0.032, 0.024, 0.11), iron, bevel=0.002, uv_weight=0.12)

    # Horizontal transom window above front portal (center lit warm amber, sides dark)
    b.add_box("f_trans_frame", (-0.22, -1.11, 1.08), (0.94, 0.075, 0.15), steel, bevel=0.005, uv_weight=0.32)
    b.add_box("f_trans_C", (-0.22, -1.125, 1.08), (0.40, 0.04, 0.105), win_warm, bevel=0.0, uv_weight=0.28)
    b.add_box("f_trans_L", (-0.54, -1.125, 1.08), (0.20, 0.04, 0.105), win_dark, bevel=0.0, uv_weight=0.18)
    b.add_box("f_trans_R", (0.10, -1.125, 1.08), (0.20, 0.04, 0.105), win_dark, bevel=0.0, uv_weight=0.18)

    # 3 narrow vertical glowing amber slit windows (twin left + single right)
    for vx in (-1.16, -0.94, 0.50):
        b.add_box(f"f_slit_fr_{vx:.2f}", (vx, -1.105, 0.80), (0.135, 0.065, 0.64), steel, bevel=0.004, uv_weight=0.26)
        b.add_box(f"f_slit_gl_{vx:.2f}", (vx, -1.118, 0.80), (0.082, 0.040, 0.58), win_warm, bevel=0.0, uv_weight=0.24)

    # Flanking 3-course burlap sandbag barricades + top barbed wire coils
    _add_sandbag_wire_barricade(b, "FL", -1.26, -0.54, -1.46, burlap, iron, seed=101)
    _add_sandbag_wire_barricade(b, "FR", 0.10, 0.76, -1.46, burlap, iron, seed=203)

    # Olive-drab military ammo crates
    b.add_box("crate_FL", (-1.38, -1.52, 0.088), (0.26, 0.19, 0.175), olive, rot=(0, 0, 0.12), bevel=0.008, uv_weight=0.28)
    b.add_box("crate_FR_1", (0.88, -1.52, 0.088), (0.26, 0.19, 0.175), olive, rot=(0, 0, -0.08), bevel=0.008, uv_weight=0.28)
    b.add_box("crate_FR_2", (1.16, -1.49, 0.088), (0.25, 0.18, 0.175), olive, rot=(0, 0, 0.16), bevel=0.008, uv_weight=0.28)
    b.add_box("crate_FR_3", (0.98, -1.50, 0.255), (0.23, 0.17, 0.160), olive, rot=(0, 0, -0.22), bevel=0.008, uv_weight=0.25)

    # 4. Rear (+Y=+1.08) & Side (±X) industrial military details + Dual L-Socket fuel bulkheads
    # Back outer clerestory windows (center bay holds fortified rear fuel bulkhead!)
    for bx, bw in ((-0.85, 0.48), (0.64, 0.38)):
        b.add_box(f"b_win_fr_{bx:.2f}", (bx, 1.105, 1.10), (bw, 0.065, 0.155), steel, bevel=0.004, uv_weight=0.28)
        b.add_box(f"b_win_gl_{bx:.2f}", (bx, 1.118, 1.10), (bw - 0.07, 0.04, 0.105), win_dark, bevel=0.0, uv_weight=0.22)
    # Rear left & right armored bulkhead doors (clear of pilasters & ladder/conduits!)
    b.add_box("b_door_fr_-0.85", (-0.85, 1.105, 0.36), (0.44, 0.06, 0.72), steel, bevel=0.006, uv_weight=0.35)
    b.add_box("b_door_-0.85", (-0.85, 1.125, 0.35), (0.35, 0.036, 0.65), olive, bevel=0.005, uv_weight=0.38)
    b.add_box("b_door_fr_0.64", (0.64, 1.105, 0.36), (0.36, 0.06, 0.72), steel, bevel=0.006, uv_weight=0.35)
    b.add_box("b_door_0.64", (0.64, 1.125, 0.35), (0.28, 0.036, 0.65), olive, bevel=0.005, uv_weight=0.38)
    # Electrical box/conduit nudged cleanly left of rear bulkhead & side valve
    b.add_box("b_elec", (-0.34, 1.12, 0.62), (0.12, 0.065, 0.22), steel, bevel=0.004, uv_weight=0.20)
    for px_c in (-0.365, -0.315):
        b.add_cylinder(f"b_cond_{px_c:.3f}", (px_c, 1.115, 0.36), 0.013, 0.013, 0.72, 6, iron, uv_weight=0.14)
    # Rear roof-access ladder cleanly between right door/window (0.83) and pilaster 1.10 (1.02)
    _add_roof_ladder(b, 0.94, 1.09, 0.06, 1.54, iron)

    # Side +X armored personnel door & 2 upper clerestory windows (clear of pil_R 0.16, 0.76)
    b.add_box("r_door_fr", (1.535, 0.46, 0.36), (0.06, 0.40, 0.72), steel, bevel=0.006, uv_weight=0.32)
    b.add_box("r_door", (1.555, 0.46, 0.35), (0.036, 0.32, 0.65), olive, bevel=0.005, uv_weight=0.35)
    for ry in (-0.14, 0.46):
        b.add_box(f"r_win_fr_{ry:.2f}", (1.535, ry, 1.10), (0.065, 0.38, 0.155), steel, bevel=0.004, uv_weight=0.26)
        b.add_box(f"r_win_gl_{ry:.2f}", (1.548, ry, 1.10), (0.04, 0.31, 0.105), win_dark, bevel=0.0, uv_weight=0.20)

    # Side -X rear clerestory window & conduit (center bay holds fortified -X fuel bulkhead!)
    b.add_box("l_win_fr_0.64", (-1.635, 0.64, 1.10), (0.065, 0.40, 0.155), steel, bevel=0.004, uv_weight=0.26)
    b.add_box("l_win_gl_0.64", (-1.648, 0.64, 1.10), (0.04, 0.33, 0.105), win_dark, bevel=0.0, uv_weight=0.20)
    b.add_cylinder("l_pipe", (-1.645, 0.64, 0.48), 0.018, 0.018, 0.94, 6, iron, uv_weight=0.16)

    # Dual L-Socket Military Fuel Bulkheads (universal Y_godot=0.880m, r_out=0.270m 12-bolt flanges)
    bolt_rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bolt_rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")

    # Left (-X) bulkhead: X_mating = -1.850m (bolts -1.862m)
    b.add_box("man_plinth_L", (-1.695, 0.0, 0.065), (0.210, 0.540, 0.130), conc_match, bevel=0.008, uv_weight=0.55)
    b.add_box("man_housing_L", (-1.680, 0.0, 0.700), (0.180, 0.500, 1.140), conc_match, bevel=0.008, uv_weight=1.45)
    b.add_box("man_cap_L", (-1.685, 0.0, 1.290), (0.200, 0.520, 0.044), conc_match, bevel=0.006, uv_weight=0.35)
    b.add_box("man_lplate_L", (-1.778, 0.0, 0.360), (0.022, 0.380, 0.240), olive, bevel=0.003, uv_weight=0.32)
    for li, lz in enumerate((0.30, 0.36, 0.42)):
        b.add_box(f"man_lv_L_{li}", (-1.792, 0.0, lz), (0.016, 0.330, 0.020), iron_match, bevel=0.0, uv_weight=0.06)
    b.add_box("man_plate_L", (-1.778, 0.0, 0.880), (0.024, 0.420, 0.420), iron_match, bevel=0.004, uv_weight=0.68)
    bm_bl = bmesh.new()
    for by, bz in ((-0.162, -0.162), (0.0, -0.162), (0.162, -0.162), (-0.162, 0.0), (0.162, 0.0), (-0.162, 0.162), (0.0, 0.162), (0.162, 0.162)):
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.020, matrix=Matrix.Translation((-1.792, by, 0.880 + bz)) @ bolt_rot_y,
        )
    b._finish_bm("man_plate_bolts_L", bm_bl, socket_steel, smooth_angle_deg=35.0, uv_weight=0.18)
    _add_saddle_cradle(b, "man_saddle_L", Vector((-1.795, 0.0, 0.880)), Vector((-1.0, 0.0, 0.0)), 0.205, iron_match, half_t=0.016)
    b.add_box("man_splate_L", (-1.795, 0.0, 0.658), (0.056, 0.340, 0.024), iron_match, bevel=0.004, uv_weight=0.28)
    for gi, gy in enumerate((-0.11, 0.11)):
        b.add_cyl_between(f"man_sgus_L_{gi}", (-1.740, gy, 0.555), (-1.795, gy, 0.654), 0.020, 0.016, 6, iron_match, uv_weight=0.04)
    b.add_standard_pipe_socket(
        "pipe_socket_L", Vector((-1.580, 0.0, 0.880)), Vector((-1.0, 0.0, 0.0)), 0.270,
        socket_steel, iron_match, socket_steel, soot_bore,
    )
    b.add_cylinder("bore_plug_L", (-1.822, 0.0, 0.880), 0.154, 0.154, 0.012, 20, soot_bore, rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45)

    # Rear (+Y Blender / -Z Godot) bulkhead: Y_mating = +1.390m (bolts +1.402m)
    b.add_box("man_plinth_B", (0.0, 1.215, 0.065), (0.520, 0.250, 0.130), conc_match, bevel=0.008, uv_weight=0.55)
    b.add_box("man_housing_B", (0.0, 1.200, 0.700), (0.480, 0.220, 1.140), conc_match, bevel=0.008, uv_weight=1.45)
    b.add_box("man_cap_B", (0.0, 1.205, 1.290), (0.500, 0.240, 0.044), conc_match, bevel=0.006, uv_weight=0.35)
    b.add_box("man_lplate_B", (0.0, 1.318, 0.360), (0.380, 0.022, 0.240), olive, bevel=0.003, uv_weight=0.32)
    for li, lz in enumerate((0.30, 0.36, 0.42)):
        b.add_box(f"man_lv_B_{li}", (0.0, 1.332, lz), (0.330, 0.016, 0.020), iron_match, bevel=0.0, uv_weight=0.06)
    # -X side manifold boss, pressure gauge w/ readable dark needle, and crimson spoked shutoff handwheel
    b.add_box("man_sboss_B", (-0.246, 1.220, 0.860), (0.036, 0.140, 0.260), iron_match, bevel=0.003, uv_weight=0.10)
    b.add_cylinder("man_gbez_B", (-0.268, 1.220, 0.960), 0.044, 0.042, 0.026, 16, brass, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.002, uv_weight=0.06)
    b.add_cylinder("man_gdial_B", (-0.278, 1.220, 0.960), 0.035, 0.035, 0.012, 16, dial_cream, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.18)
    b.add_box("man_gndl_B", (-0.286, 1.224, 0.966), (0.008, 0.007, 0.030), iron_match, rot=(0.62, 0.0, 0.0), bevel=0.0, uv_weight=0.03)
    b.add_cyl_between("man_vstem_B", (-0.252, 1.220, 0.780), (-0.292, 1.220, 0.780), 0.014, 0.014, 8, socket_steel, uv_weight=0.03)
    _add_handwheel_x(b, "man_vwh_B", -0.292, 1.220, 0.780, 0.064, 0.010, valve_red, iron_match, dir_x=-1.0, segs=12)
    b.add_box("man_plate_B", (0.0, 1.318, 0.880), (0.420, 0.024, 0.420), iron_match, bevel=0.004, uv_weight=0.68)
    bm_bb = bmesh.new()
    for bx, bz in ((-0.162, -0.162), (0.0, -0.162), (0.162, -0.162), (-0.162, 0.0), (0.162, 0.0), (-0.162, 0.162), (0.0, 0.162), (0.162, 0.162)):
        bmesh.ops.create_cone(
            bm_bb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.020, matrix=Matrix.Translation((bx, 1.332, 0.880 + bz)) @ bolt_rot_x,
        )
    b._finish_bm("man_plate_bolts_B", bm_bb, socket_steel, smooth_angle_deg=35.0, uv_weight=0.18)
    _add_saddle_cradle(b, "man_saddle_B", Vector((0.0, 1.335, 0.880)), Vector((0.0, 1.0, 0.0)), 0.205, iron_match, half_t=0.016)
    b.add_box("man_splate_B", (0.0, 1.335, 0.658), (0.340, 0.056, 0.024), iron_match, bevel=0.004, uv_weight=0.28)
    for gi, gx in enumerate((-0.11, 0.11)):
        b.add_cyl_between(f"man_sgus_B_{gi}", (gx, 1.275, 0.555), (gx, 1.335, 0.654), 0.020, 0.016, 6, iron_match, uv_weight=0.04)
    b.add_standard_pipe_socket(
        "pipe_socket_B", Vector((0.0, 1.120, 0.880)), Vector((0.0, 1.0, 0.0)), 0.270,
        socket_steel, iron_match, socket_steel, soot_bore,
    )
    b.add_cylinder("bore_plug_B", (0.0, 1.362, 0.880), 0.154, 0.154, 0.012, 20, soot_bore, rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.45)

    # 5. Rooftop equipment (Z=1.40..2.54)
    # Ribbed dark-gunmetal HVAC / diesel generator box + twin curved tubular ducts
    b.add_box("hvac_body", (-0.88, 0.42, 1.595), (0.90, 0.58, 0.39), steel, bevel=0.014, uv_weight=0.88)
    for li in range(5):
        zl = 1.48 + li * 0.058
        b.add_box(f"hvac_lvF_{li}", (-0.88, 0.122, zl), (0.78, 0.020, 0.024), iron, bevel=0.0, uv_weight=0.12)
        b.add_box(f"hvac_lvB_{li}", (-0.88, 0.718, zl), (0.78, 0.020, 0.024), iron, bevel=0.0, uv_weight=0.12)
    _add_curved_duct(b, "hvac_duct_L", (-1.33, 0.42, 1.62), (-1.49, 0.42, 1.40), steel)
    _add_curved_duct(b, "hvac_duct_R", (-0.43, 0.42, 1.62), (-0.27, 0.42, 1.40), steel)

    # Armored roof escape hatch
    b.add_box("roof_hatch_curb", (-0.96, -0.44, 1.455), (0.68, 0.58, 0.115), conc, bevel=0.010, uv_weight=0.52)
    b.add_box("roof_hatch_lid", (-0.96, -0.44, 1.535), (0.60, 0.50, 0.055), steel, bevel=0.008, uv_weight=0.55)

    # Compact roof comms junction box
    b.add_box("comms_box", (0.00, 0.60, 1.52), (0.36, 0.32, 0.24), steel, bevel=0.010, uv_weight=0.40)

    # Tapered steel lattice radio mast + red aviation beacon (silhouetted cleanly left of watchtower!)
    _add_lattice_mast(b, 0.40, 0.58, 1.40, 2.24, iron, beacon_red)

    # 6. Sculpted Arctic snow drifts (tight foundation skirts + subtle parapet snow beads)
    _add_snow_drift(b, "sn_F_L", (-1.66, -1.50, 0.002), (-0.64, -1.50, 0.002), (0, -1, 0), 0.16, 0.058, 0.5, snow, 7)
    _add_snow_drift(b, "sn_F_R", (0.18, -1.50, 0.002), (1.30, -1.46, 0.002), (0, -1, 0), 0.16, 0.056, 1.7, snow, 7)
    _add_snow_drift(b, "sn_L1", (-1.68, -1.16, 0.002), (-1.68, -0.30, 0.002), (-1, 0, 0), 0.18, 0.062, 1.2, snow, 6)
    _add_snow_drift(b, "sn_L2", (-1.68, 0.30, 0.002), (-1.68, 1.16, 0.002), (-1, 0, 0), 0.18, 0.062, 1.6, snow, 6)
    _add_snow_drift(b, "sn_R", (1.60, -0.30, 0.002), (1.60, 1.16, 0.002), (1, 0, 0), 0.17, 0.060, 2.4, snow, 7)
    _add_snow_drift(b, "sn_B1", (-1.60, 1.18, 0.002), (-0.30, 1.18, 0.002), (0, 1, 0), 0.19, 0.062, 0.8, snow, 6)
    _add_snow_drift(b, "sn_B2", (0.30, 1.18, 0.002), (1.50, 1.18, 0.002), (0, 1, 0), 0.19, 0.062, 1.9, snow, 6)
    # Subtle parapet rim snow cushions
    _add_snow_drift(b, "sn_par_F", (-1.54, -1.03, 1.502), (0.62, -1.03, 1.502), (0, 1, 0), 0.12, 0.036, 0.4, snow, 8)
    _add_snow_drift(b, "sn_par_B", (-1.50, 1.03, 1.502), (1.42, 1.03, 1.502), (0, -1, 0), 0.12, 0.036, 1.9, snow, 8)
    _add_snow_drift(b, "sn_par_L", (-1.56, -0.96, 1.502), (-1.56, 0.96, 1.502), (1, 0, 0), 0.12, 0.036, 2.7, snow, 7)

    out_glb = b.finalize_and_bake(
        stem="bld_barracks",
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
    build_hero_barracks()
