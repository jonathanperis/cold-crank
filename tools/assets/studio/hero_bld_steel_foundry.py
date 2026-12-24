#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #12: Steel Foundry (`bld_steel_foundry`).

Matches docs/concepts/assets/bld_steel_foundry_turnaround.jpg 1:1 (orientation matched to
render_asset_turntable.gd: FRONT=-Y, SIDE=+X, BACK=+Y, 3/4 HERO=+38 deg sees FRONT + RIGHT):
  - Monolithic brutalist concrete smelting hall grounded at Z=0.000, inside ±2.15 × ±2.15 m
      * Ground base plinth slab (X=-1.86..+2.10, Y=-1.30..+1.22, Z=0.00..0.09)
      * Main poured-concrete hall core (hall_cx=-0.10, w=2.84, d=1.92, Z=0.09..1.92)
  - Front (-Y):
      * 2 monumental vertical concrete pylons (x=hall_cx±0.68, Z=0.09..2.12) w/ stepped snow caps
      * Sloped 4-bay molten blast-furnace hearth behind cast-iron grate bars (bevel=0.0) &
        riveted dark-steel angled hood
      * Upper riveted dark-steel X-braced truss fascia band (center + outer wing bays) & louver strip
      * 3 tall narrow deeply recessed slit windows per wing (warm lower glow, dark frosted upper)
  - Back (+Y):
      * Same 2 towering pylons + 2 inner concrete piers, 2 upper square iron exhaust louvers,
        X-braced steel upper fascia, 3 tall dark slit windows per wing, 2 ground steel service doors
  - Right (+X, hero gantry crane & ingot casting dock — visible in FRONT, BACK, SIDE, 3/4 HERO):
      * Recessed dark soot-black ingot casting portal over projecting concrete casting dock w/ 3 pilasters
      * Cantilevered riveted steel I-beam overhead monorail crane boom w/ diagonal brace strut,
        wheeled trolley & hanging iron J-hook
      * Battered flank buttresses & cantilevered upper concrete crane bay hood
  - Left (-X, matches turnaround SIDE — verified in verify_neg_x.png):
      * Heavy cantilevered concrete upper awning supported by 3 stout concrete corbel brackets
      * 2 narrow tall recessed dark slit windows & twin corrugated roll-up steel cargo doors
      * Battered outer corner buttresses
  - Roof (Z=1.92..2.78):
      * Stepped concrete penthouse w/ dark clerestory louver strip
      * Twin thick tapered riveted cylindrical exhaust smokestacks w/ soot-black inner bores
      * Pass-1 sculpted wind-draped Arctic snow drifts along roof ledges, hood, awning, dock & plinth

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_steel_foundry.py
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


def _add_step_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward_dir, depth: float,
                         peak_h: float, phase: float, mat_snow, n_len: int = 9, n_prof: int = 5):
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
            pts.append(bp + out * (depth * env * s) + up * (peak_h * env * ((1.0 - s) ** 1.15) * (1.0 + 0.14 * math.sin(math.pi * s))))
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.52)


def _add_buttress(b: HeroSceneBuilder, name: str, base_center, out_dir, width: float,
                  bot_len: float, top_len: float, height: float, mat_conc, uv_w: float = 0.65):
    c = Vector(base_center)
    o = Vector(out_dir).normalized()
    side = Vector((-o.y, o.x, 0.0)).normalized()
    hw = width * 0.5
    pts_2d = [(0.0, 0.0), (bot_len, 0.0), (top_len, height), (0.0, height)]
    bm = bmesh.new()
    vl = [bm.verts.new(c - side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    vr = [bm.verts.new(c + side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=uv_w)


def _add_corbel_awning_x(b: HeroSceneBuilder, name: str, wx: float, sx: float, y_half: float,
                         out_len: float, z_bot_wall: float, z_bot_out: float, z_top: float,
                         mat_conc, uv_w: float = 1.4):
    """Cantilevered concrete upper eave/awning with sloped underside bevel along +-X."""
    bm = bmesh.new()
    pts_2d = [
        (0.0, z_bot_wall),
        (out_len * 0.62, z_bot_out),
        (out_len, z_bot_out + 0.06),
        (out_len, z_top),
        (0.0, z_top),
    ]
    vl = [bm.verts.new((wx + sx * d, -y_half, z)) for d, z in pts_2d]
    vr = [bm.verts.new((wx + sx * d,  y_half, z)) for d, z in pts_2d]
    n = len(pts_2d)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.006, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=uv_w)


def _add_quad_panel(b: HeroSceneBuilder, name: str, p00, p10, p11, p01, thick_dir, thick: float, mat, uv_w: float = 1.0):
    t = Vector(thick_dir).normalized() * thick
    bm = bmesh.new()
    f = [bm.verts.new(Vector(p)) for p in (p00, p10, p11, p01)]
    r = [bm.verts.new(Vector(p) + t) for p in (p00, p10, p11, p01)]
    bm.faces.new(f)
    bm.faces.new(list(reversed(r)))
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((f[i], r[i], r[inext], f[inext]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=32.0, uv_weight=uv_w)


def _add_x_truss_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, sy: float,
                   w: float, z0: float, z1: float, n_bays: int, mat_iron, mat_steel):
    """Riveted dark-steel upper fascia girder with crisp X-bracing (bevel=0.0)."""
    zc = 0.5 * (z0 + z1)
    h = z1 - z0
    # Dark steel backing plate slightly behind truss chords
    b.add_box(f"{name}_bk", (cx, wy + sy * 0.012, zc), (w, 0.026, h), mat_steel, bevel=0.0, uv_weight=0.45)
    # Top and bottom chords
    b.add_box(f"{name}_top", (cx, wy + sy * 0.036, z1 - 0.022), (w + 0.02, 0.048, 0.044), mat_iron, bevel=0.0, uv_weight=0.14)
    b.add_box(f"{name}_bot", (cx, wy + sy * 0.036, z0 + 0.022), (w + 0.02, 0.048, 0.044), mat_iron, bevel=0.0, uv_weight=0.14)
    bay_w = w / float(n_bays)
    for bi in range(n_bays + 1):
        px = cx - w * 0.5 + bi * bay_w
        b.add_box(f"{name}_v{bi}", (px, wy + sy * 0.038, zc), (0.032, 0.048, h - 0.02), mat_iron, bevel=0.0, uv_weight=0.06)
        if bi < n_bays:
            x0 = px + 0.02
            x1 = px + bay_w - 0.02
            y_d = wy + sy * 0.038
            b.add_cyl_between(f"{name}_da{bi}", (x0, y_d, z0 + 0.036), (x1, y_d, z1 - 0.036), 0.016, 0.016, 4, mat_iron, uv_weight=0.05)
            b.add_cyl_between(f"{name}_db{bi}", (x0, y_d, z1 - 0.036), (x1, y_d, z0 + 0.036), 0.016, 0.016, 4, mat_iron, uv_weight=0.05)


def _add_slit_window_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, sy: float,
                       z0: float, z1: float, w: float, mat_iron, mat_bot, mat_top=None, uv_w: float = 0.42):
    cz = 0.5 * (z0 + z1)
    h = z1 - z0
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.026, z0 - 0.016), (w + 0.032, 0.056, 0.028), mat_iron, bevel=0.0, uv_weight=0.05)
    b.add_box(f"{name}_hd", (cx, wy + sy * 0.022, z1 + 0.014), (w + 0.028, 0.046, 0.024), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.012, wy + sy * 0.020, cz), (0.020, 0.042, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.012, wy + sy * 0.020, cz), (0.020, 0.042, h), mat_iron, bevel=0.0, uv_weight=0.04)
    if mat_top is None:
        b.add_box(f"{name}_pane", (cx, wy + sy * 0.008, cz), (w - 0.004, 0.016, h - 0.004), mat_bot, bevel=0.0, uv_weight=uv_w)
    else:
        z_mid = z0 + h * 0.40
        b.add_box(f"{name}_pbot", (cx, wy + sy * 0.008, 0.5 * (z0 + z_mid)), (w - 0.004, 0.016, z_mid - z0 - 0.004), mat_bot, bevel=0.0, uv_weight=uv_w * 0.65)
        b.add_box(f"{name}_ptop", (cx, wy + sy * 0.008, 0.5 * (z_mid + z1)), (w - 0.004, 0.016, z1 - z_mid - 0.004), mat_top, bevel=0.0, uv_weight=uv_w * 0.55)
        b.add_box(f"{name}_tr", (cx, wy + sy * 0.022, z_mid), (w + 0.008, 0.024, 0.018), mat_iron, bevel=0.0, uv_weight=0.03)


def _add_slit_window_x(b: HeroSceneBuilder, name: str, wx: float, sx: float, cy: float,
                       z0: float, z1: float, w: float, mat_iron, mat_glass, uv_w: float = 0.36):
    cz = 0.5 * (z0 + z1)
    h = z1 - z0
    b.add_box(f"{name}_sill", (wx + sx * 0.026, cy, z0 - 0.016), (0.056, w + 0.034, 0.028), mat_iron, bevel=0.0, uv_weight=0.05)
    b.add_box(f"{name}_hd", (wx + sx * 0.022, cy, z1 + 0.014), (0.046, w + 0.030, 0.024), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jL", (wx + sx * 0.020, cy - w * 0.5 - 0.012, cz), (0.042, 0.020, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jR", (wx + sx * 0.020, cy + w * 0.5 + 0.012, cz), (0.042, 0.020, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_pane", (wx + sx * 0.008, cy, cz), (0.016, w - 0.004, h - 0.004), mat_glass, bevel=0.0, uv_weight=uv_w)
    b.add_box(f"{name}_tr", (wx + sx * 0.022, cy, z0 + h * 0.45), (0.024, w + 0.008, 0.018), mat_iron, bevel=0.0, uv_weight=0.03)


def _add_louver_box_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, sy: float, cz: float,
                      w: float, h: float, n_slats: int, mat_iron, mat_bore):
    b.add_box(f"{name}_fr", (cx, wy + sy * 0.022, cz), (w + 0.04, 0.044, h + 0.04), mat_iron, bevel=0.0, uv_weight=0.22)
    b.add_box(f"{name}_bk", (cx, wy + sy * 0.016, cz), (w - 0.01, 0.024, h - 0.01), mat_bore, bevel=0.0, uv_weight=0.14)
    for si in range(n_slats):
        sz = cz - h * 0.36 + (h * 0.72) * (si / max(1.0, float(n_slats - 1)))
        b.add_box(f"{name}_sl{si}", (cx, wy + sy * 0.038, sz), (w - 0.016, 0.024, 0.018), mat_iron, rot=(sy * 0.35, 0.0, 0.0), bevel=0.0, uv_weight=0.04)


def _add_foundry_stack(b: HeroSceneBuilder, tag: str, cx: float, cy: float, z0: float,
                       mat_iron, mat_steel, mat_conc, mat_bore):
    # Square plinth sits cleanly on penthouse roof Z=2.10
    b.add_box(f"st_{tag}_pl", (cx, cy, z0 + 0.04), (0.48, 0.48, 0.08), mat_conc, bevel=0.006, uv_weight=0.45)
    # Flared cast-iron skirt collar
    b.add_cylinder(f"st_{tag}_base", (cx, cy, z0 + 0.14), 0.235, 0.195, 0.12, 20, mat_iron, bevel=0.003, uv_weight=0.38)
    # Tapered riveted cylindrical shaft (Z=2.20..2.71)
    b.add_cylinder(f"st_{tag}_sh", (cx, cy, z0 + 0.40), 0.195, 0.165, 0.42, 22, mat_steel, bevel=0.003, uv_weight=1.9)
    # Mid-shaft riveted ring bands
    b.add_cylinder(f"st_{tag}_bd0", (cx, cy, z0 + 0.31), 0.194, 0.191, 0.032, 20, mat_iron, bevel=0.0, uv_weight=0.16)
    b.add_cylinder(f"st_{tag}_bd1", (cx, cy, z0 + 0.48), 0.184, 0.181, 0.028, 20, mat_iron, bevel=0.0, uv_weight=0.14)
    # Crown rim collar (hollow upper ring built via solid collar + recessed dark bore)
    b.add_cylinder(f"st_{tag}_cr", (cx, cy, z0 + 0.645), 0.188, 0.192, 0.072, 20, mat_iron, bevel=0.004, uv_weight=0.42)
    b.add_cylinder(f"st_{tag}_bore", (cx, cy, z0 + 0.668), 0.130, 0.130, 0.034, 18, mat_bore, bevel=0.0, uv_weight=0.22)


def _add_j_hook(b: HeroSceneBuilder, name: str, hx: float, hy: float, z_top: float, mat_iron):
    pts = [
        (hx, hy, z_top),
        (hx, hy, z_top - 0.055),
        (hx + 0.024, hy, z_top - 0.088),
        (hx + 0.012, hy, z_top - 0.125),
        (hx - 0.024, hy, z_top - 0.122),
        (hx - 0.038, hy, z_top - 0.092),
    ]
    for i in range(len(pts) - 1):
        r0 = 0.013 if i < 4 else 0.010
        r1 = 0.012 if i < 4 else 0.006
        b.add_cyl_between(f"{name}_{i}", pts[i], pts[i + 1], r0, r1, 6, mat_iron, uv_weight=0.04)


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


def _add_corbel(b: HeroSceneBuilder, name: str, wall_center, out_dir, width: float,
                bot_len: float, top_len: float, z_bot: float, z_top: float, mat_conc):
    """Inverted sloped concrete wall corbel bracket (narrow at z_bot, protruding ledge at z_top)."""
    c = Vector(wall_center)
    o = Vector(out_dir).normalized()
    side = Vector((-o.y, o.x, 0.0)).normalized()
    hw = width * 0.5
    pts_2d = [(0.0, z_bot), (bot_len, z_bot), (top_len, z_top), (0.0, z_top)]
    bm = bmesh.new()
    vl = [bm.verts.new(c - side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    vr = [bm.verts.new(c + side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=0.80)


def _add_saddle_cradle_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_pipe: float,
                         mat_iron, half_t: float = 0.095):
    """Curved lower semicircular saddle cradle hugging underside of X-axis horizontal pipe."""
    segs = 12
    a0, a1 = math.radians(205.0), math.radians(335.0)
    r_in = r_pipe - 0.005
    r_out = r_pipe + 0.048
    bm = bmesh.new()
    i0, i1, o0, o1 = [], [], [], []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        i0.append(bm.verts.new((cx - half_t, ca * r_in, cz + sa * r_in)))
        i1.append(bm.verts.new((cx + half_t, ca * r_in, cz + sa * r_in)))
        o0.append(bm.verts.new((cx - half_t, ca * r_out, cz + sa * r_out)))
        o1.append(bm.verts.new((cx + half_t, ca * r_out, cz + sa * r_out)))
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


def _add_saddle_cradle_y(b: HeroSceneBuilder, name: str, cx: float, cy: float, cz: float,
                         r_pipe: float, mat_iron, half_t: float = 0.050):
    """Curved lower semicircular saddle cradle hugging underside of Y-axis horizontal pipe."""
    segs = 12
    a0, a1 = math.radians(205.0), math.radians(335.0)
    r_in = r_pipe - 0.005
    r_out = r_pipe + 0.048
    bm = bmesh.new()
    i0, i1, o0, o1 = [], [], [], []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        i0.append(bm.verts.new((cx + ca * r_in, cy - half_t, cz + sa * r_in)))
        i1.append(bm.verts.new((cx + ca * r_in, cy + half_t, cz + sa * r_in)))
        o0.append(bm.verts.new((cx + ca * r_out, cy - half_t, cz + sa * r_out)))
        o1.append(bm.verts.new((cx + ca * r_out, cy + half_t, cz + sa * r_out)))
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


def build_hero_steel_foundry():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_foundry_v2_")
    mats = create_bunker_materials(tmp_dir)

    # Fresh unlinked asset-specific materials
    molten = bpy.data.materials.new("Mat_Foundry_Molten_Furnace")
    molten.use_nodes = True
    bsdf_m = next(n for n in molten.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_m.inputs["Base Color"].default_value = (0.98, 0.42, 0.06, 1.0)
    bsdf_m.inputs["Roughness"].default_value = 0.35
    bsdf_m.inputs["Metallic"].default_value = 0.0
    bsdf_m.inputs["Emission Color"].default_value = (1.00, 0.38, 0.04, 1.0)
    bsdf_m.inputs["Emission Strength"].default_value = 1.65
    mats["molten"] = molten

    slit_glow = bpy.data.materials.new("Mat_Foundry_Slit_Glow")
    slit_glow.use_nodes = True
    bsdf_sg = next(n for n in slit_glow.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sg.inputs["Base Color"].default_value = (0.88, 0.44, 0.12, 1.0)
    bsdf_sg.inputs["Roughness"].default_value = 0.28
    bsdf_sg.inputs["Metallic"].default_value = 0.0
    bsdf_sg.inputs["Emission Color"].default_value = (1.00, 0.48, 0.10, 1.0)
    bsdf_sg.inputs["Emission Strength"].default_value = 0.90
    mats["slit_glow"] = slit_glow

    dark_glass = bpy.data.materials.new("Mat_Foundry_Dark_Glass")
    dark_glass.use_nodes = True
    bsdf_dg = next(n for n in dark_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_dg.inputs["Base Color"].default_value = (0.07, 0.09, 0.11, 1.0)
    bsdf_dg.inputs["Roughness"].default_value = 0.32
    bsdf_dg.inputs["Metallic"].default_value = 0.10
    mats["dark_glass"] = dark_glass

    dark_bore = bpy.data.materials.new("Mat_Foundry_Dark_Bore")
    dark_bore.use_nodes = True
    bsdf_db = next(n for n in dark_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_db.inputs["Base Color"].default_value = (0.025, 0.027, 0.030, 1.0)
    bsdf_db.inputs["Roughness"].default_value = 0.95
    bsdf_db.inputs["Metallic"].default_value = 0.0
    mats["dark_bore"] = dark_bore

    door_iron = bpy.data.materials.new("Mat_Foundry_Door")
    door_iron.use_nodes = True
    bsdf_dr = next(n for n in door_iron.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_dr.inputs["Base Color"].default_value = (0.14, 0.15, 0.16, 1.0)
    bsdf_dr.inputs["Roughness"].default_value = 0.78
    bsdf_dr.inputs["Metallic"].default_value = 0.22
    mats["door"] = door_iron

    soot_bore = bpy.data.materials.new("Mat_Foundry_Socket_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    mats["conc_L_match"] = _tint_mat_copy(mats["concrete"], "Mat_Foundry_ConcL_Match", (3.39, 3.20, 2.59))
    mats["conc_B_match"] = _tint_mat_copy(mats["concrete"], "Mat_Foundry_ConcB_Match", (3.11, 2.59, 2.12))
    mats["iron_match"] = _tint_mat_copy(mats["iron"], "Mat_Foundry_Iron_Match", (1.03, 0.95, 0.86))
    mats["socket_steel"] = _tint_mat_copy(mats["pipe"], "Mat_Foundry_SocketSteel_Match", (1.17, 1.27, 1.36))

    b = HeroSceneBuilder("bld_steel_foundry")

    hall_cx = -0.10
    x_left = -1.52
    x_right = 1.32
    y_front = -0.96
    y_back = 0.96

    # 1. Grounded Base Plinth Slab & Monolithic Concrete Hall Core (strictly inside ±2.15 × ±2.15 m)
    b.add_box("base_plinth", (0.12, -0.04, 0.045), (3.96, 2.52, 0.09), mats["concrete"], bevel=0.010, uv_weight=2.0)
    b.add_box("hall_core", (hall_cx, 0.0, 1.005), (2.84, 1.92, 1.83), mats["concrete"], bevel=0.012, uv_weight=4.0)

    # Outer corner vertical trim shoulders & horizontal cornice strip
    b.add_box("hall_roof_lip", (hall_cx, 0.0, 1.90), (2.94, 2.02, 0.06), mats["concrete"], bevel=0.008, uv_weight=1.4)

    # 2. Front Facade (-Y): Twin Monumental Pylons, Sloped 4-Bay Molten Furnace, X-Truss & Slits
    for tag, px in (("L", hall_cx - 0.68), ("R", hall_cx + 0.68)):
        b.add_box(f"pylon_F_{tag}", (px, -1.07, 1.055), (0.20, 0.22, 1.93), mats["concrete"], bevel=0.008, uv_weight=1.2)
        b.add_box(f"pylon_F_{tag}_cap", (px, -1.06, 2.07), (0.18, 0.20, 0.10), mats["concrete"], bevel=0.006, uv_weight=0.35)
        b.add_box(f"pylon_F_{tag}_base", (px, -1.10, 0.21), (0.24, 0.28, 0.24), mats["concrete"], bevel=0.006, uv_weight=0.38)
    b.add_box("front_mid_pier", (hall_cx, -1.01, 1.44), (0.10, 0.11, 0.90), mats["concrete"], bevel=0.005, uv_weight=0.40)

    # Sloped 4-bay molten blast-furnace hearth (x = hall_cx ± 0.58, Z=0.09..0.92)
    f_x0 = hall_cx - 0.58
    f_x1 = hall_cx + 0.58
    for tag, sx in (("L", f_x0 - 0.03), ("R", f_x1 + 0.03)):
        _add_buttress(b, f"furn_cheek_{tag}", (sx, y_front, 0.09), (0.0, -1.0, 0.0), 0.06, 0.28, 0.06, 0.86, mats["iron"], uv_w=0.35)
    # Molten glowing hearth slab (angled outward at base from Y=-0.99 @ Z=0.88 to Y=-1.21 @ Z=0.12)
    _add_quad_panel(
        b, "molten_hearth",
        (f_x0, -1.21, 0.12), (f_x1, -1.21, 0.12),
        (f_x1, -0.99, 0.88), (f_x0, -0.99, 0.88),
        (0.0, 1.0, 0.0), 0.04, mats["molten"], uv_w=4.2,
    )
    # Lower iron sill curb & top cross-rail (+18 mm outward in -Y from molten surface — zero Z-fighting)
    b.add_box("furn_sill", (hall_cx, -1.225, 0.12), (1.24, 0.08, 0.06), mats["iron"], bevel=0.0, uv_weight=0.32)
    b.add_box("furn_head", (hall_cx, -1.015, 0.885), (1.24, 0.09, 0.065), mats["iron"], bevel=0.0, uv_weight=0.32)
    # 5 heavy sloped riveted iron bay dividers + 4 sloped cast-iron grate bars per bay
    for bi in range(5):
        bx = f_x0 + (f_x1 - f_x0) * (bi / 4.0)
        b.add_cyl_between(f"furn_post_{bi}", (bx, -1.228, 0.12), (bx, -1.008, 0.885), 0.026, 0.026, 4, mats["iron"], uv_weight=0.10)
        if bi < 4:
            bw = (f_x1 - f_x0) / 4.0
            for gi in range(1, 5):
                gx = bx + bw * (gi / 5.0)
                b.add_cyl_between(f"furn_grate_{bi}_{gi}", (gx, -1.224, 0.13), (gx, -1.005, 0.875), 0.011, 0.011, 4, mats["iron"], uv_weight=0.04)
    # Sloped dark riveted steel furnace hood (Z=0.89..1.05) + 5 seam ribs
    _add_quad_panel(
        b, "furn_hood",
        (f_x0 - 0.04, -1.18, 0.90), (f_x1 + 0.04, -1.18, 0.90),
        (f_x1 + 0.04, -0.96, 1.04), (f_x0 - 0.04, -0.96, 1.04),
        (0.0, 0.55, 0.83), 0.036, mats["steel"], uv_w=1.8,
    )
    for ri in range(5):
        rx = f_x0 + (f_x1 - f_x0) * (ri / 4.0)
        b.add_cyl_between(f"furn_hrib_{ri}", (rx, -1.182, 0.918), (rx, -0.965, 1.058), 0.014, 0.014, 4, mats["iron"], uv_weight=0.05)

    # Front X-braced upper riveted steel truss fascia (center 2 sub-bays + outer wing bays)
    _add_x_truss_y(b, "f_truss_cL", hall_cx - 0.30, y_front, -1.0, 0.52, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    _add_x_truss_y(b, "f_truss_cR", hall_cx + 0.30, y_front, -1.0, 0.52, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    _add_x_truss_y(b, "f_truss_wL", hall_cx - 1.08, y_front, -1.0, 0.62, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    _add_x_truss_y(b, "f_truss_wR", hall_cx + 1.08, y_front, -1.0, 0.62, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    # Dark clerestory strip above central front truss
    b.add_box("f_upper_strip", (hall_cx, -0.975, 1.83), (1.16, 0.04, 0.09), mats["dark_bore"], bevel=0.0, uv_weight=0.35)

    # 3 tall narrow recessed slit windows per front outer wing (warm lower glow, dark upper glass)
    for side_tag, sgn in (("L", -1.0), ("R", 1.0)):
        for wi, dx in enumerate((0.90, 1.07, 1.24)):
            _add_slit_window_y(
                b, f"wf_slit_{side_tag}_{wi}", hall_cx + sgn * dx, y_front, -1.0,
                0.34, 1.38, 0.078, mats["iron"], mats["slit_glow"], mat_top=mats["dark_glass"], uv_w=0.52,
            )

    # 3. Back Facade (+Y): Twin Pylons, Inner Piers, Exhaust Louvers, X-Truss, Dark Slits & Service Doors
    for tag, px in (("L", hall_cx - 0.68), ("R", hall_cx + 0.68)):
        b.add_box(f"pylon_B_{tag}", (px, 1.06, 1.055), (0.20, 0.20, 1.93), mats["concrete"], bevel=0.008, uv_weight=1.2)
        b.add_box(f"pylon_B_{tag}_cap", (px, 1.05, 2.07), (0.18, 0.18, 0.10), mats["concrete"], bevel=0.006, uv_weight=0.35)
        b.add_box(f"pylon_B_{tag}_base", (px, 1.09, 0.21), (0.24, 0.26, 0.24), mats["concrete"], bevel=0.006, uv_weight=0.38)
    for tag, px in (("L", hall_cx - 0.30), ("R", hall_cx + 0.30)):
        b.add_box(f"pier_B_{tag}", (px, 1.03, 0.96), (0.14, 0.14, 1.74), mats["concrete"], bevel=0.006, uv_weight=0.72)
        b.add_box(f"pier_B_{tag}_base", (px, 1.06, 0.19), (0.18, 0.20, 0.20), mats["concrete"], bevel=0.005, uv_weight=0.28)
    for tag, px in (("L", hall_cx - 0.49), ("R", hall_cx + 0.49)):
        _add_louver_box_y(b, f"b_louver_{tag}", px, y_back, 1.0, 1.24, 0.18, 0.22, 5, mats["iron"], mats["dark_bore"])

    # Back X-truss split into 3 clean non-overlapping bays between pylons & inner piers
    _add_x_truss_y(b, "b_truss_mid", hall_cx, y_back, 1.0, 0.44, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    _add_x_truss_y(b, "b_truss_iL", hall_cx - 0.49, y_back, 1.0, 0.22, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    _add_x_truss_y(b, "b_truss_iR", hall_cx + 0.49, y_back, 1.0, 0.22, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    _add_x_truss_y(b, "b_truss_wL", hall_cx - 1.08, y_back, 1.0, 0.62, 1.46, 1.76, 1, mats["iron"], mats["steel"])
    _add_x_truss_y(b, "b_truss_wR", hall_cx + 1.08, y_back, 1.0, 0.62, 1.46, 1.76, 1, mats["iron"], mats["steel"])

    for side_tag, sgn in (("L", -1.0), ("R", 1.0)):
        for wi, dx in enumerate((0.90, 1.07, 1.24)):
            _add_slit_window_y(
                b, f"wb_slit_{side_tag}_{wi}", hall_cx + sgn * dx, y_back, 1.0,
                0.63, 1.38, 0.078, mats["iron"], mats["dark_glass"], mat_top=None, uv_w=0.36,
            )
        # Ground recessed steel service door centered under wing slits (clear concrete band below slits)
        dx_d = hall_cx + sgn * 1.07
        b.add_box(f"b_door_fr_{side_tag}", (dx_d, y_back + 0.022, 0.285), (0.34, 0.044, 0.39), mats["iron"], bevel=0.0, uv_weight=0.55)
        b.add_box(f"b_door_{side_tag}", (dx_d, y_back + 0.032, 0.275), (0.28, 0.026, 0.35), mats["door"], bevel=0.0, uv_weight=2.4)

    # 4. Right Flank (+X): Hero Gantry Crane Boom, Hook, Casting Portal & Projecting Ingot Casting Dock
    for tag, py in (("F", -0.66), ("B", 0.66)):
        _add_buttress(b, f"but_R_{tag}", (x_right, py, 0.09), (1.0, 0.0, 0.0), 0.20, 0.26, 0.06, 0.96, mats["concrete"], uv_w=0.72)
    # Flared upper concrete crane hood/eave (matches FRONT & BACK outer wing flare)
    _add_corbel_awning_x(b, "r_crane_hood", x_right, 1.0, 0.92, 0.26, 1.26, 1.46, 1.78, mats["concrete"], uv_w=1.4)
    # Recessed ingot casting portal surround (non-overlapping lintel — zero coplanar Z-fighting)
    b.add_box("cast_port_L", (x_right + 0.06, -0.44, 0.38), (0.14, 0.12, 0.58), mats["concrete"], bevel=0.005, uv_weight=0.45)
    b.add_box("cast_port_R", (x_right + 0.06,  0.44, 0.38), (0.14, 0.12, 0.58), mats["concrete"], bevel=0.005, uv_weight=0.45)
    b.add_box("cast_port_hd", (x_right + 0.065, 0.0, 0.72), (0.15, 1.00, 0.10), mats["concrete"], bevel=0.005, uv_weight=0.55)
    b.add_box("cast_port_bore", (x_right - 0.02, 0.0, 0.38), (0.08, 0.74, 0.58), mats["dark_bore"], bevel=0.0, uv_weight=1.4)
    # Projecting concrete ingot casting dock / casting bed (X=+1.32..+2.08, Z=0.09..0.34)
    b.add_box("casting_dock_base", (1.70, 0.0, 0.20), (0.76, 0.84, 0.22), mats["concrete"], bevel=0.006, uv_weight=2.4)
    b.add_box("casting_dock_top", (1.70, 0.0, 0.325), (0.80, 0.90, 0.05), mats["concrete"], bevel=0.005, uv_weight=1.8)
    for px_c in (1.50, 1.76, 2.02):
        for sy_c in (-1.0, 1.0):
            b.add_box(f"dock_pil_{px_c:.2f}_{sy_c:+.0f}", (px_c, sy_c * 0.435, 0.205), (0.075, 0.055, 0.23), mats["concrete"], bevel=0.0, uv_weight=0.14)

    # Dark crane slot in upper right wall
    b.add_box("crane_slot", (x_right + 0.245, 0.0, 1.54), (0.06, 0.28, 0.20), mats["dark_bore"], bevel=0.0, uv_weight=0.22)
    # Cantilevered riveted dark-steel I-beam overhead monorail crane boom (X=+1.28..+2.10, Z=1.52)
    b.add_box("crane_top_fl", (1.69, 0.0, 1.565), (0.82, 0.12, 0.028), mats["iron"], bevel=0.0, uv_weight=1.1)
    b.add_box("crane_bot_fl", (1.69, 0.0, 1.465), (0.82, 0.12, 0.028), mats["iron"], bevel=0.0, uv_weight=1.1)
    b.add_box("crane_web", (1.69, 0.0, 1.515), (0.80, 0.044, 0.088), mats["steel"], bevel=0.0, uv_weight=2.4)
    b.add_box("crane_end", (2.095, 0.0, 1.515), (0.026, 0.13, 0.13), mats["iron"], bevel=0.0, uv_weight=0.18)
    # Diagonal underside steel support brace strut
    b.add_cyl_between("crane_brace", (1.36, 0.0, 1.14), (1.76, 0.0, 1.465), 0.026, 0.026, 4, mats["iron"], uv_weight=0.24)
    b.add_box("crane_brace_pad", (1.34, 0.0, 1.13), (0.06, 0.14, 0.10), mats["iron"], bevel=0.0, uv_weight=0.10)
    # Wheeled trolley carriage + hanging cable + sculpted J-hook centered over casting dock
    b.add_box("crane_trolley", (1.94, 0.0, 1.48), (0.14, 0.16, 0.11), mats["iron"], bevel=0.0, uv_weight=0.35)
    b.add_cyl_between("crane_cable", (1.94, 0.0, 1.425), (1.94, 0.0, 1.29), 0.010, 0.010, 6, mats["iron"], uv_weight=0.05)
    _add_j_hook(b, "crane_hook", 1.94, 0.0, 1.29, mats["iron"])

    # 5. Left Flank (-X, matches turnaround SIDE): Heavy Corbelled Awning, 2 Slits & Twin Cargo Doors
    for tag, py in (("F", -0.78), ("B", 0.78)):
        _add_buttress(b, f"but_L_{tag}", (x_left, py, 0.09), (-1.0, 0.0, 0.0), 0.22, 0.30, 0.06, 0.94, mats["concrete"], uv_w=0.72)
    _add_corbel_awning_x(b, "l_awning", x_left, -1.0, 0.92, 0.34, 1.28, 1.48, 1.78, mats["concrete"], uv_w=1.8)
    for tag, cy in (("F", -0.50), ("C", 0.0), ("B", 0.50)):
        b.add_box(f"l_corbel_{tag}", (x_left - 0.12, cy, 1.33), (0.24, 0.11, 0.24), mats["concrete"], bevel=0.005, uv_weight=0.35)
    # Concrete mullions framing twin recessed roll-up cargo doors (center slits replaced by -X bulkhead)
    for tag, cy in (("F", -0.56), ("C", 0.0), ("B", 0.56)):
        b.add_box(f"l_dpil_{tag}", (x_left - 0.04, cy, 0.34), (0.10, 0.10, 0.50), mats["concrete"], bevel=0.005, uv_weight=0.36)
    b.add_box("l_dlintel", (x_left - 0.04, 0.0, 0.62), (0.10, 1.22, 0.09), mats["concrete"], bevel=0.005, uv_weight=0.45)
    for tag, cy in (("L", -0.28), ("R", 0.28)):
        b.add_box(f"l_door_{tag}", (x_left - 0.025, cy, 0.335), (0.04, 0.44, 0.49), mats["door"], bevel=0.0, uv_weight=2.4)
        for si in range(6):
            sz = 0.135 + si * 0.074
            b.add_box(f"l_door_{tag}_s{si}", (x_left - 0.046, cy, sz), (0.012, 0.42, 0.012), mats["iron"], bevel=0.0, uv_weight=0.03)

    # 5b. Dual L-Configured Standardized Y=0.880m 12-Bolt Fuel Pipe Sockets (-X Primary + +Y Rear Branch)
    #     Keeps +X gantry crane boom & ingot casting dock 100% open.
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")
    # A. Left Flank (-X, X=-2.060m mating face, bolts to -2.072m, cantilevered above cargo doors)
    b.add_box("man_housing_L", (-1.64, 0.0, 0.94), (0.28, 0.72, 0.60), mats["conc_L_match"], bevel=0.009, uv_weight=2.2)
    b.add_box("man_cap_L", (-1.655, 0.0, 1.2475), (0.31, 0.76, 0.045), mats["conc_L_match"], bevel=0.006, uv_weight=0.75)
    _add_corbel(b, "man_corbel_L", (-1.56, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.52, 0.05, 0.36, 0.58, 0.670, mats["conc_L_match"])
    b.add_box("man_plate_L", (-1.80, 0.0, 0.880), (0.040, 0.56, 0.56), mats["iron_match"], bevel=0.005, uv_weight=1.05)
    bm_mbl = bmesh.new()
    for by_b, bz_b in ((-0.22, -0.22), (0.0, -0.22), (0.22, -0.22), (-0.22, 0.0), (0.22, 0.0), (-0.22, 0.22), (0.0, 0.22), (0.22, 0.22)):
        bmesh.ops.create_cone(
            bm_mbl, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
            depth=0.024, matrix=Matrix.Translation((-1.824, by_b, 0.880 + bz_b)) @ rot_y,
        )
    b._finish_bm("man_plate_bolts_L", bm_mbl, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    _add_saddle_cradle_x(b, "man_saddle_L", -1.875, 0.880, 0.205, mats["iron_match"], half_t=0.055)
    b.add_box("man_splate_L", (-1.875, 0.0, 0.678), (0.12, 0.34, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.45)
    b.add_standard_pipe_socket(
        "pipe_socket_L", (-1.780, 0.00, 0.880), (-1.0, 0.0, 0.0), 0.280,
        mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
    )
    b.add_cylinder(
        "bore_plug_L", (-1.832, 0.0, 0.880), 0.154, 0.154, 0.014, 20, soot_bore,
        rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
    )

    # B. Rear Facade (+Y_blender = -Z_godot, X=hall_cx=-0.100m, Y=+1.340m mating face, bolts to +1.352m)
    b.add_box("man_housing_B", (hall_cx, 1.035, 0.665), (0.62, 0.19, 1.15), mats["conc_B_match"], bevel=0.009, uv_weight=2.2)
    b.add_box("man_cap_B", (hall_cx, 1.05, 1.2525), (0.66, 0.22, 0.045), mats["conc_B_match"], bevel=0.006, uv_weight=0.70)
    _add_buttress(b, "man_base_B", (hall_cx, 1.12, 0.09), (0.0, 1.0, 0.0), 0.40, 0.12, 0.09, 0.580, mats["conc_B_match"], uv_w=0.80)
    b.add_box("man_plate_B", (hall_cx, 1.14, 0.880), (0.56, 0.040, 0.56), mats["iron_match"], bevel=0.005, uv_weight=1.05)
    bm_mbb = bmesh.new()
    for bx_b, bz_b in ((-0.22, -0.22), (0.0, -0.22), (0.22, -0.22), (-0.22, 0.0), (0.22, 0.0), (-0.22, 0.22), (0.0, 0.22), (0.22, 0.22)):
        bmesh.ops.create_cone(
            bm_mbb, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
            depth=0.024, matrix=Matrix.Translation((hall_cx + bx_b, 1.164, 0.880 + bz_b)) @ rot_x,
        )
    b._finish_bm("man_plate_bolts_B", bm_mbb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    _add_saddle_cradle_y(b, "man_saddle_B", hall_cx, 1.205, 0.880, 0.205, mats["iron_match"], half_t=0.050)
    b.add_box("man_splate_B", (hall_cx, 1.205, 0.678), (0.34, 0.10, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.45)
    b.add_standard_pipe_socket(
        "pipe_socket_B", (hall_cx, 1.080, 0.880), (0.0, 1.0, 0.0), 0.260,
        mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
    )
    b.add_cylinder(
        "bore_plug_B", (hall_cx, 1.172, 0.880), 0.154, 0.154, 0.014, 20, soot_bore,
        rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.45,
    )

    # 6. Rooftop Penthouse, Clerestory Louvers & Twin Thick Tapered Smokestacks (Z=1.92..2.78)
    b.add_box("penthouse", (hall_cx, 0.04, 2.01), (2.06, 1.22, 0.18), mats["concrete"], bevel=0.008, uv_weight=3.2)
    b.add_box("pent_cap", (hall_cx, 0.04, 2.105), (2.12, 1.28, 0.035), mats["concrete"], bevel=0.005, uv_weight=1.4)
    # Recessed dark clerestory louver strips along front/back/left of penthouse
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_box(f"pent_cl_{tag}", (hall_cx, 0.04 + sy * 0.612, 2.01), (1.02, 0.024, 0.095), mats["dark_bore"], bevel=0.0, uv_weight=0.45)
        for bi in range(4):
            bx = hall_cx - 0.36 + bi * 0.24
            b.add_box(f"pent_clm_{tag}_{bi}", (bx, 0.04 + sy * 0.622, 2.01), (0.024, 0.022, 0.10), mats["concrete"], bevel=0.0, uv_weight=0.03)
    b.add_box("pent_cl_L", (hall_cx - 1.032, 0.04, 2.01), (0.024, 0.68, 0.095), mats["dark_bore"], bevel=0.0, uv_weight=0.28)
    for bi in range(3):
        by = 0.04 - 0.18 + bi * 0.18
        b.add_box(f"pent_clm_L_{bi}", (hall_cx - 1.042, by, 2.01), (0.022, 0.024, 0.10), mats["concrete"], bevel=0.0, uv_weight=0.03)
    # Twin riveted cylindrical blast-furnace exhaust stacks (cx = -0.44, +0.24, cy = +0.10, Z=2.12..2.80)
    _add_foundry_stack(b, "L", hall_cx - 0.34, 0.10, 2.12, mats["iron"], mats["steel"], mats["concrete"], mats["dark_bore"])
    _add_foundry_stack(b, "R", hall_cx + 0.34, 0.10, 2.12, mats["iron"], mats["steel"], mats["concrete"], mats["dark_bore"])

    # 7. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts
    sn = mats["snow"]
    # Roof ledges & penthouse shoulders
    _add_step_snow_drift(b, "snow_roof_F", (hall_cx - 1.38, -0.84, 1.93), (hall_cx + 1.38, -0.84, 1.93), (0, -1, 0), 0.14, 0.044, 0.4, sn)
    _add_step_snow_drift(b, "snow_roof_B", (hall_cx - 1.38,  0.84, 1.93), (hall_cx + 1.38,  0.84, 1.93), (0,  1, 0), 0.14, 0.044, 1.2, sn)
    _add_step_snow_drift(b, "snow_pent_F", (hall_cx - 0.96, -0.44, 2.122), (hall_cx + 0.96, -0.44, 2.122), (0, -1, 0), 0.16, 0.038, 0.8, sn, n_len=8, n_prof=5)
    _add_step_snow_drift(b, "snow_pent_B", (hall_cx - 0.96,  0.52, 2.122), (hall_cx + 0.96,  0.52, 2.122), (0,  1, 0), 0.16, 0.038, 1.7, sn, n_len=8, n_prof=5)
    # Furnace hood snow cap & left awning snow lip
    _add_step_snow_drift(b, "snow_fhood", (f_x0 + 0.04, -1.03, 1.055), (f_x1 - 0.04, -1.03, 1.055), (0, -1, 0), 0.12, 0.034, 0.5, sn, n_len=7, n_prof=5)
    _add_step_snow_drift(b, "snow_lawn", (x_left - 0.24, -0.82, 1.78), (x_left - 0.24, 0.82, 1.78), (-1, 0, 0), 0.10, 0.034, 1.1, sn, n_len=7, n_prof=5)
    # Base plinth drifts around outer edges (keep furnace grate & dock lip clear)
    _add_step_snow_drift(b, "snow_pl_FL", (-1.78, -1.24, 0.09), (f_x0 - 0.14, -1.24, 0.09), (0, 1, 0), 0.14, 0.040, 0.3, sn, n_len=7, n_prof=5)
    _add_step_snow_drift(b, "snow_pl_FR", (f_x1 + 0.14, -1.24, 0.09), (1.96, -1.24, 0.09), (0, 1, 0), 0.16, 0.042, 1.5, sn, n_len=8, n_prof=5)
    _add_step_snow_drift(b, "snow_pl_BR", (f_x1 + 0.14,  1.16, 0.09), (1.96,  1.16, 0.09), (0, -1, 0), 0.15, 0.040, 0.9, sn, n_len=8, n_prof=5)
    _add_step_snow_drift(b, "snow_pl_BL", (-1.78,  1.16, 0.09), (f_x0 - 0.14,  1.16, 0.09), (0, -1, 0), 0.14, 0.040, 2.0, sn, n_len=7, n_prof=5)
    _add_step_snow_drift(b, "snow_dock_F", (1.42, -0.38, 0.35), (2.02, -0.38, 0.35), (0, -1, 0), 0.08, 0.026, 0.7, sn, n_len=6, n_prof=5)

    out_glb = b.finalize_and_bake(
        stem="bld_steel_foundry",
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
    build_hero_steel_foundry()
