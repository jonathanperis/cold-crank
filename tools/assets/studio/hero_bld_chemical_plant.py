#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #14: Chemical Plant (`bld_chemical_plant`).

Matches docs/concepts/assets/bld_chemical_plant_turnaround.jpg 1:1, grounded at Z=0.000
and strictly inside ±2.15 × ±2.15 m collision bounds:
  - Elevated buttressed concrete bunker plinth (Z=0.00..0.72) flanked by left/right X-braced
    dark-steel scaffold trestle wings (Z=0.09..0.74) w/ catwalk grating & safety handrails
  - Towering monolithic brutalist central concrete reactor tower (Z=0.72..3.42) w/ 3 tall
    recessed front slit windows (bottom 25% warm amber, upper 75% cold dark glass),
    2 armored rooftop exhaust housings, mid-level gallery, 3 sloped front cabinets, pump skid
  - Right wing (+X, hero side & 3/4 HERO): tall riveted cylindrical chemical reactor vat w/
    mid ring walkway & caged ladder, front-right riveted spherical Horton pressure tank on
    4 cradle legs, overhead flanged transfer pipe on X-braced truss bridge, curved sphere pipe
  - Left wing (-X): tall riveted cylindrical distillation vat w/ caged ladder, overhead flanged
    pipe on X-braced truss bridge, lower recirculation loop
  - Back (+Y): 2 dark upper slits, heavy vertical flanged standpipe, rear pump houses & piping
  - Pass-1 sculpted wind-draped Arctic snow drifts on roof ledges, vessel domes & plinth edges

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_chemical_plant.py
"""

import math
import os
import sys
import tempfile
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.45)


def _add_buttress(b: HeroSceneBuilder, name: str, base_center, out_dir, width: float,
                  bot_len: float, top_len: float, height: float, mat_conc, uv_w: float = 0.55):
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
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.006, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=uv_w)


def _add_uv_sphere(b: HeroSceneBuilder, name: str, center, radius: float, segs: int, rings: int,
                   mat, scale_z: float = 1.0, uv_weight: float = 2.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    if abs(scale_z - 1.0) > 1e-4:
        bmesh.ops.scale(bm, vec=(1.0, 1.0, scale_z), verts=bm.verts)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=60.0, uv_weight=uv_weight)


def _add_dome(b: HeroSceneBuilder, name: str, cx: float, cy: float, z_base: float, radius: float,
              height: float, up: bool, segs: int, rings: int, mat, uv_weight: float = 1.2):
    bm = bmesh.new()
    ring_verts = []
    for ri in range(rings + 1):
        phi = (0.5 * math.pi) * (ri / float(rings))
        r = radius * math.cos(phi)
        dz = height * math.sin(phi) * (1.0 if up else -1.0)
        if ri == rings:
            v_apex = bm.verts.new((cx, cy, z_base + dz))
            ring_verts.append([v_apex])
        else:
            rv = []
            for si in range(segs):
                a = 2.0 * math.pi * (si / float(segs))
                rv.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z_base + dz)))
            ring_verts.append(rv)
    for ri in range(rings):
        r0 = ring_verts[ri]
        r1 = ring_verts[ri + 1]
        if len(r1) == 1:
            apex = r1[0]
            for si in range(segs):
                sn = (si + 1) % segs
                bm.faces.new((r0[si], r0[sn], apex) if up else (r0[sn], r0[si], apex))
        else:
            for si in range(segs):
                sn = (si + 1) % segs
                bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]) if up else (r0[sn], r0[si], r1[si], r1[sn]))
    # Cap rim base
    bm.faces.new(list(reversed(ring_verts[0])) if up else ring_verts[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=60.0, uv_weight=uv_weight)


def _add_railing(b: HeroSceneBuilder, name: str, p0, p1, h: float, n_posts: int, mat_iron):
    v0 = Vector(p0)
    v1 = Vector(p1)
    b.add_cyl_between(f"{name}_top", v0 + Vector((0, 0, h)), v1 + Vector((0, 0, h)), 0.011, 0.011, 4, mat_iron, uv_weight=0.04)
    b.add_cyl_between(f"{name}_mid", v0 + Vector((0, 0, h * 0.52)), v1 + Vector((0, 0, h * 0.52)), 0.008, 0.008, 4, mat_iron, uv_weight=0.03)
    for i in range(n_posts):
        t = i / max(1.0, float(n_posts - 1))
        bp = v0.lerp(v1, t)
        b.add_cyl_between(f"{name}_p{i}", bp, bp + Vector((0, 0, h)), 0.011, 0.011, 4, mat_iron, uv_weight=0.02)


def _add_x_scaffold_bay(b: HeroSceneBuilder, name: str, p0, p1, z0: float, z1: float, mat_iron):
    v0 = Vector((p0[0], p0[1], 0.0))
    v1 = Vector((p1[0], p1[1], 0.0))
    b.add_cyl_between(f"{name}_t", (v0.x, v0.y, z1), (v1.x, v1.y, z1), 0.020, 0.020, 4, mat_iron, uv_weight=0.05)
    b.add_cyl_between(f"{name}_da", (v0.x, v0.y, z0), (v1.x, v1.y, z1), 0.014, 0.014, 4, mat_iron, uv_weight=0.04)
    b.add_cyl_between(f"{name}_db", (v0.x, v0.y, z1), (v1.x, v1.y, z0), 0.014, 0.014, 4, mat_iron, uv_weight=0.04)


def _add_pipe_truss_bridge(b: HeroSceneBuilder, name: str, x0: float, x1: float, cy: float,
                           z0: float, z1: float, n_bays: int, mat_iron):
    for tag, dy in (("F", -0.09), ("B", 0.09)):
        y = cy + dy
        b.add_cyl_between(f"{name}_{tag}_bt", (x0, y, z0), (x1, y, z0), 0.014, 0.014, 4, mat_iron, uv_weight=0.04)
        b.add_cyl_between(f"{name}_{tag}_tp", (x0, y, z1), (x1, y, z1), 0.014, 0.014, 4, mat_iron, uv_weight=0.04)
        dx = (x1 - x0) / float(n_bays)
        for bi in range(n_bays + 1):
            bx = x0 + bi * dx
            b.add_cyl_between(f"{name}_{tag}_v{bi}", (bx, y, z0), (bx, y, z1), 0.011, 0.011, 4, mat_iron, uv_weight=0.02)
            if bi < n_bays:
                b.add_cyl_between(f"{name}_{tag}_da{bi}", (bx, y, z0), (bx + dx, y, z1), 0.010, 0.010, 4, mat_iron, uv_weight=0.02)
                b.add_cyl_between(f"{name}_{tag}_db{bi}", (bx, y, z1), (bx + dx, y, z0), 0.010, 0.010, 4, mat_iron, uv_weight=0.02)


def _add_slit_window_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, sy: float,
                       z0: float, z1: float, w: float, mat_iron, mat_bot, mat_top=None, bot_frac: float = 0.25):
    cz = 0.5 * (z0 + z1)
    h = z1 - z0
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.024, z0 - 0.014), (w + 0.036, 0.052, 0.026), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_hd", (cx, wy + sy * 0.020, z1 + 0.014), (w + 0.030, 0.044, 0.024), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.012, wy + sy * 0.018, cz), (0.020, 0.040, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.012, wy + sy * 0.018, cz), (0.020, 0.040, h), mat_iron, bevel=0.0, uv_weight=0.04)
    if mat_top is None:
        b.add_box(f"{name}_pane", (cx, wy + sy * 0.008, cz), (w - 0.004, 0.016, h - 0.004), mat_bot, bevel=0.0, uv_weight=0.35)
    else:
        z_mid = z0 + h * bot_frac
        b.add_box(f"{name}_pbot", (cx, wy + sy * 0.008, 0.5 * (z0 + z_mid)), (w - 0.004, 0.016, z_mid - z0 - 0.004), mat_bot, bevel=0.0, uv_weight=0.36)
        b.add_box(f"{name}_ptop", (cx, wy + sy * 0.008, 0.5 * (z_mid + z1)), (w - 0.004, 0.016, z1 - z_mid - 0.004), mat_top, bevel=0.0, uv_weight=0.42)
        b.add_box(f"{name}_tr", (cx, wy + sy * 0.020, z_mid), (w + 0.008, 0.024, 0.018), mat_iron, bevel=0.0, uv_weight=0.03)
        b.add_box(f"{name}_tr2", (cx, wy + sy * 0.020, z0 + h * 0.62), (w + 0.008, 0.024, 0.016), mat_iron, bevel=0.0, uv_weight=0.02)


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


def _add_saddle_cradle_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_pipe: float,
                         mat_iron, half_t: float = 0.048):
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


def _add_thin_cage_ladder(b: HeroSceneBuilder, name: str, x_pos: float, y_center: float,
                          z0: float, z1: float, out_x: float, mat_iron, width: float = 0.22,
                          hoop_z_start: float = None):
    hw = width * 0.5
    for tag, dy in (("A", -hw), ("B", hw)):
        b.add_cyl_between(f"{name}_s{tag}", (x_pos, y_center + dy, z0), (x_pos, y_center + dy, z1), 0.011, 0.011, 4, mat_iron, uv_weight=0.05)
        b.add_cyl_between(f"{name}_g{tag}", (x_pos, y_center + dy, z1), (x_pos - out_x * 0.14, y_center + dy, z1), 0.010, 0.010, 4, mat_iron, uv_weight=0.02)
    n_rungs = max(4, int((z1 - z0) / 0.18))
    for ri in range(n_rungs):
        rz = z0 + 0.10 + (z1 - z0 - 0.18) * (ri / max(1.0, float(n_rungs - 1)))
        b.add_cyl_between(f"{name}_r{ri}", (x_pos, y_center - hw, rz), (x_pos, y_center + hw, rz), 0.007, 0.007, 4, mat_iron, uv_weight=0.02)
    # Minimal open cage hoops (only on upper span, bevel=0.0, 5 segments)
    z_hoop = hoop_z_start if hoop_z_start is not None else (z0 + 0.68)
    while z_hoop < z1 - 0.08:
        pts = [
            (x_pos, y_center - hw, z_hoop),
            (x_pos + out_x * 0.11, y_center - hw * 1.05, z_hoop),
            (x_pos + out_x * 0.16, y_center, z_hoop),
            (x_pos + out_x * 0.11, y_center + hw * 1.05, z_hoop),
            (x_pos, y_center + hw, z_hoop),
        ]
        for hi in range(len(pts) - 1):
            b.add_cyl_between(f"{name}_h{z_hoop:.2f}_{hi}", pts[hi], pts[hi + 1], 0.006, 0.006, 4, mat_iron, uv_weight=0.01)
        z_hoop += 0.34


def build_hero_chemical_plant():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_chem_v2_")
    mats = create_bunker_materials(tmp_dir)

    win_warm = bpy.data.materials.new("Mat_Chem_Win_Warm")
    win_warm.use_nodes = True
    bsdf_w = next(n for n in win_warm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_w.inputs["Base Color"].default_value = (0.92, 0.58, 0.22, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.30
    bsdf_w.inputs["Metallic"].default_value = 0.0
    bsdf_w.inputs["Emission Color"].default_value = (1.00, 0.56, 0.14, 1.0)
    bsdf_w.inputs["Emission Strength"].default_value = 1.10
    mats["win_warm"] = win_warm

    dark_glass = bpy.data.materials.new("Mat_Chem_Dark_Glass")
    dark_glass.use_nodes = True
    bsdf_dg = next(n for n in dark_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_dg.inputs["Base Color"].default_value = (0.07, 0.09, 0.11, 1.0)
    bsdf_dg.inputs["Roughness"].default_value = 0.32
    bsdf_dg.inputs["Metallic"].default_value = 0.10
    mats["dark_glass"] = dark_glass

    vessel_mat = bpy.data.materials.new("Mat_Chem_Vessel")
    vessel_mat.use_nodes = True
    bsdf_v = next(n for n in vessel_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_v.inputs["Base Color"].default_value = (0.24, 0.26, 0.28, 1.0)
    bsdf_v.inputs["Roughness"].default_value = 0.78
    bsdf_v.inputs["Metallic"].default_value = 0.26
    mats["vessel"] = vessel_mat

    dark_bore = bpy.data.materials.new("Mat_Chem_Dark_Bore")
    dark_bore.use_nodes = True
    bsdf_db = next(n for n in dark_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_db.inputs["Base Color"].default_value = (0.025, 0.027, 0.030, 1.0)
    bsdf_db.inputs["Roughness"].default_value = 0.95
    bsdf_db.inputs["Metallic"].default_value = 0.0
    mats["dark_bore"] = dark_bore

    soot_bore = bpy.data.materials.new("Mat_Chem_Socket_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    mats["iron_match"] = _tint_mat_copy(mats["iron"], "Mat_Chem_Iron_Match", (0.84, 0.78, 0.75))
    mats["man_vessel"] = _tint_mat_copy(mats["pipe"], "Mat_Chem_Manifold_Steel", (0.82, 0.84, 0.88))
    mats["socket_steel"] = _tint_mat_copy(mats["pipe"], "Mat_Chem_Socket_Steel", (1.10, 1.18, 1.25))

    b = HeroSceneBuilder("bld_chemical_plant")

    # 1. Buttressed Concrete Plinth & Outer Steel Trestle Wings (Z=0.00..0.74, inside ±2.15 × ±2.15 m)
    b.add_box("plinth_core", (0.0, 0.0, 0.36), (2.28, 2.52, 0.72), mats["concrete"], bevel=0.010, uv_weight=3.2)
    b.add_box("plinth_lip", (0.0, 0.0, 0.715), (2.36, 2.60, 0.05), mats["concrete"], bevel=0.006, uv_weight=1.6)
    for tag_y, sy in (("F", -1.0), ("B", 1.0)):
        for bx in (-0.98, -0.34, 0.34, 0.98):
            _add_buttress(b, f"pbut_{tag_y}_{bx:+.2f}", (bx, sy * 1.25, 0.0), (0.0, sy, 0.0), 0.16, 0.17, 0.04, 0.70, mats["concrete"], uv_w=0.35)
    for tag_x, sx in (("L", -1.0), ("R", 1.0)):
        for by in (-1.12, 1.12):
            _add_buttress(b, f"pcor_{tag_x}_{by:+.2f}", (sx * 1.13, by, 0.0), (sx, 0.0, 0.0), 0.18, 0.22, 0.04, 0.70, mats["concrete"], uv_w=0.32)

    # Outer ground pads & X-braced steel scaffold trestles (X=±1.14..±2.02)
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        cx_w = sx * 1.58
        b.add_box(f"wing_slab_{tag}", (cx_w, 0.0, 0.045), (0.88, 2.36, 0.09), mats["concrete"], bevel=0.006, uv_weight=1.4)
        # Split armored pipe-bay deck so Z=0.69..0.73 clears the r=0.205 pipe barrel (Z_bot=0.675)
        b.add_box(f"wing_deck_{tag}_F", (sx * 1.57, -0.71, 0.710), (0.90, 0.90, 0.04), mats["iron"], bevel=0.0, uv_weight=0.70)
        b.add_box(f"wing_deck_{tag}_B", (sx * 1.57,  0.71, 0.710), (0.90, 0.90, 0.04), mats["iron"], bevel=0.0, uv_weight=0.70)
        b.add_box(f"wing_deck_{tag}_in", (sx * 1.36, 0.0, 0.710), (0.48, 0.52, 0.04), mats["iron"], bevel=0.0, uv_weight=0.32)
        b.add_box(f"wing_curb_{tag}_F", (sx * 1.80, -0.265, 0.715), (0.44, 0.030, 0.050), mats["iron_match"], bevel=0.0, uv_weight=0.08)
        b.add_box(f"wing_curb_{tag}_B", (sx * 1.80,  0.265, 0.715), (0.44, 0.030, 0.050), mats["iron_match"], bevel=0.0, uv_weight=0.08)
        # Inner trestle legs (3) + outer corner legs (2)
        for ly in (-1.08, 0.0, 1.08):
            b.add_box(f"tleg_{tag}_in_{ly:+.2f}", (sx * 1.22, ly, 0.395), (0.052, 0.052, 0.61), mats["iron"], bevel=0.0, uv_weight=0.10)
        for ly in (-1.08, 1.08):
            b.add_box(f"tleg_{tag}_out_{ly:+.2f}", (sx * 1.96, ly, 0.395), (0.052, 0.052, 0.61), mats["iron"], bevel=0.0, uv_weight=0.10)
        # Twin vertical pipe-pedestal legs flanking Y=0.00 + saddle girder cap
        for ptag, py in (("F", -0.22), ("B", 0.22)):
            b.add_box(f"tleg_ped_{tag}_{ptag}", (sx * 1.96, py, 0.3825), (0.056, 0.056, 0.585), mats["iron_match"], bevel=0.0, uv_weight=0.12)
        b.add_box(f"man_beam_{tag}", (sx * 1.94, 0.0, 0.640), (0.14, 0.52, 0.070), mats["iron_match"], bevel=0.004, uv_weight=0.22)
        _add_x_scaffold_bay(b, f"xb_{tag}_ped", (sx * 1.96, -0.22), (sx * 1.96, 0.22), 0.12, 0.60, mats["iron_match"])
        # X-bracing bays on outer face and front/back ends
        _add_x_scaffold_bay(b, f"xb_{tag}_o0", (sx * 1.96, -1.08), (sx * 1.96, -0.22), 0.10, 0.70, mats["iron"])
        _add_x_scaffold_bay(b, f"xb_{tag}_o1", (sx * 1.96, 0.22), (sx * 1.96, 1.08), 0.10, 0.70, mats["iron"])
        _add_x_scaffold_bay(b, f"xb_{tag}_f", (sx * 1.22, -1.08), (sx * 1.96, -1.08), 0.10, 0.70, mats["iron"])
        _add_x_scaffold_bay(b, f"xb_{tag}_b", (sx * 1.22, 1.08), (sx * 1.96, 1.08), 0.10, 0.70, mats["iron"])
        # Perimeter safety handrails split cleanly around Y=0.00 pipe socket bay (and L lower ladder gate)
        _add_railing(b, f"rl_{tag}_out_F", (sx * 1.99, -1.12, 0.74), (sx * 1.99, -0.34, 0.74), 0.20, 3, mats["iron"])
        if tag == "L":
            _add_railing(b, f"rl_{tag}_out_B", (sx * 1.99, 0.58, 0.74), (sx * 1.99, 1.12, 0.74), 0.20, 2, mats["iron"])
        else:
            _add_railing(b, f"rl_{tag}_out_B", (sx * 1.99, 0.34, 0.74), (sx * 1.99, 1.12, 0.74), 0.20, 3, mats["iron"])
        _add_railing(b, f"rl_{tag}_fr", (sx * 1.16, -1.12, 0.74), (sx * 1.99, -1.12, 0.74), 0.20, 3, mats["iron"])
        _add_railing(b, f"rl_{tag}_bk", (sx * 1.16,  1.12, 0.74), (sx * 1.99,  1.12, 0.74), 0.20, 3, mats["iron"])
        # Standardized Y=0.880m 12-bolt pipe socket (mating face X=±2.100m, bolts X=±2.112m)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", (sx * 1.780, 0.00, 0.880), (sx, 0.0, 0.0), 0.320,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        _add_saddle_cradle_x(b, f"man_saddle_{tag}", sx * 1.970, 0.880, 0.205, mats["iron_match"], half_t=0.048)
        b.add_cylinder(
            f"bore_plug_{tag}", (sx * 2.072, 0.0, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )

    # 2. Towering Monolithic Brutalist Central Reactor Tower (Z=0.72..3.42)
    b.add_box("tower_core", (0.0, 0.0, 2.05), (1.32, 1.76, 2.66), mats["concrete"], bevel=0.010, uv_weight=4.2)
    b.add_box("tower_roof_deck", (0.0, 0.0, 3.35), (1.26, 1.70, 0.04), mats["concrete"], bevel=0.0, uv_weight=1.8)
    b.add_box("tpar_F", (0.0, -0.84, 3.40), (1.38, 0.12, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    b.add_box("tpar_B", (0.0,  0.84, 3.40), (1.38, 0.12, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    b.add_box("tpar_L", (-0.63, 0.0, 3.40), (0.12, 1.56, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    b.add_box("tpar_R", ( 0.63, 0.0, 3.40), (0.12, 1.56, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tag = ("R" if sx > 0 else "L") + ("B" if sy > 0 else "F")
            b.add_box(f"tpier_{tag}", (sx * 0.54, sy * 0.90, 2.10), (0.20, 0.145, 2.76), mats["concrete"], bevel=0.006, uv_weight=0.85)
        b.add_box(f"tfin_{'R' if sx > 0 else 'L'}_F", (sx * 0.68, -0.58, 1.94), (0.08, 0.16, 2.44), mats["concrete"], bevel=0.005, uv_weight=0.45)
        b.add_box(f"tfin_{'R' if sx > 0 else 'L'}_B", (sx * 0.68,  0.58, 1.94), (0.08, 0.16, 2.44), mats["concrete"], bevel=0.005, uv_weight=0.45)

    # Rooftop armored exhaust housings & short stub vents
    b.add_box("rt_box_L", (-0.32, 0.34, 3.46), (0.34, 0.44, 0.18), mats["iron"], bevel=0.0, uv_weight=0.48)
    b.add_box("rt_box_R", ( 0.28, 0.34, 3.47), (0.42, 0.40, 0.20), mats["iron"], bevel=0.0, uv_weight=0.52)
    b.add_cylinder("rt_vent_0", (-0.38, -0.32, 3.45), 0.055, 0.055, 0.18, 10, mats["iron"], bevel=0.0, uv_weight=0.14)
    b.add_cylinder("rt_vent_1", (-0.22, -0.32, 3.43), 0.048, 0.048, 0.14, 10, mats["steel"], bevel=0.0, uv_weight=0.12)

    # Front (-Y): 3 tall narrow slit windows (lower 25% warm lit, upper 75% dark glass)
    for wi, wx in enumerate((-0.24, 0.0, 0.24)):
        _add_slit_window_y(
            b, f"wf_slit_{wi}", wx, -0.88, -1.0, 1.62, 3.06, 0.10,
            mats["iron"], mats["win_warm"], mat_top=mats["dark_glass"], bot_frac=0.25,
        )
    # 3 sloped-top front equipment cabinets + front-left twin pressure bottle skid
    for ci, cx in enumerate((-0.30, 0.0, 0.30)):
        b.add_box(f"fcab_{ci}", (cx, -1.02, 0.89), (0.24, 0.22, 0.34), mats["vessel"], bevel=0.0, uv_weight=0.72)
        b.add_box(f"fcab_top_{ci}", (cx, -1.01, 1.075), (0.25, 0.24, 0.03), mats["iron"], rot=(0.20, 0.0, 0.0), bevel=0.0, uv_weight=0.18)
    for bi, bx in enumerate((-0.90, -0.74)):
        b.add_cylinder(f"fl_bot_{bi}", (bx, -1.02, 0.94), 0.068, 0.068, 0.44, 10, mats["vessel"], bevel=0.0, uv_weight=0.35)
        _add_dome(b, f"fl_bot_d_{bi}", bx, -1.02, 1.16, 0.068, 0.06, True, 10, 4, mats["vessel"], uv_weight=0.14)

    # Mid-level cantilevered concrete gallery + handrail (Z=1.50..1.78)
    b.add_box("mid_gal", (0.18, -1.04, 1.54), (2.24, 0.30, 0.08), mats["concrete"], bevel=0.005, uv_weight=1.4)
    _add_railing(b, "mid_gal_rl", (-0.92, -1.17, 1.58), (1.28, -1.17, 1.58), 0.20, 6, mats["iron"])
    for sx_g in (-0.72, 0.0, 0.72):
        b.add_cyl_between(f"mid_gal_st_{sx_g:+.2f}", (sx_g, -0.89, 1.32), (sx_g, -1.14, 1.50), 0.018, 0.018, 4, mats["iron"], uv_weight=0.06)

    # Upper right landing + tower roof ladder (+X, clear of sph_feed_pipe riser at Y=-0.18)
    b.add_box("u_land", (0.84, -0.54, 2.34), (0.34, 0.36, 0.05), mats["iron"], bevel=0.0, uv_weight=0.32)
    _add_railing(b, "u_land_rl", (1.00, -0.71, 2.365), (1.00, -0.37, 2.365), 0.20, 3, mats["iron"])
    _add_thin_cage_ladder(b, "t_roof_lad", 0.74, -0.78, 1.58, 3.52, 1.0, mats["iron"], width=0.20)

    # Back (+Y): 2 dark upper slits, vertical flanged standpipe (clear of right slit & pier), rear pump house
    for wi, wx in enumerate((-0.24, 0.14)):
        _add_slit_window_y(b, f"wb_slit_{wi}", wx, 0.88, 1.0, 2.36, 3.06, 0.10, mats["iron"], mats["dark_glass"])
    b.add_swept_pipe(
        "b_standpipe",
        [(0.37, 0.88, 0.72), (0.37, 1.00, 0.72), (0.37, 1.00, 2.94), (0.37, 0.88, 2.94)],
        radius=0.058, segs=8, mat=mats["vessel"], flange_mat=mats["iron"], bend_radius=0.07, flanges=True, uv_weight=1.1,
    )
    b.add_box("b_pumphouse", (-0.18, 1.06, 0.94), (0.76, 0.34, 0.44), mats["vessel"], bevel=0.0, uv_weight=1.2)
    b.add_swept_pipe(
        "b_pump_pipe",
        [(-0.56, 1.06, 1.24), (0.28, 1.06, 1.24), (0.34, 1.00, 1.24)],
        radius=0.062, segs=8, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.06, flanges=True, uv_weight=0.45,
    )
    b.add_box("b_aux_box", (0.92, 1.02, 1.00), (0.32, 0.32, 0.56), mats["vessel"], bevel=0.0, uv_weight=0.65)

    # 3. Right Wing (+X): Tall Reactor Vat, Spherical Horton Tank & Overhead Flanged Pipes
    rv_x, rv_y, rv_r = 1.58, 0.34, 0.34
    _add_dome(b, "rvat_bot", rv_x, rv_y, 0.54, rv_r, 0.24, False, 20, 6, mats["vessel"], uv_weight=0.8)
    b.add_cylinder("rvat_body", (rv_x, rv_y, 1.33), rv_r, rv_r, 1.58, 20, mats["vessel"], bevel=0.0, uv_weight=2.8)
    for bz in (0.90, 1.34, 1.78, 2.10):
        b.add_cylinder(f"rvat_bd_{bz:.2f}", (rv_x, rv_y, bz), rv_r + 0.018, rv_r + 0.018, 0.036, 20, mats["iron"], bevel=0.0, uv_weight=0.14)
    _add_dome(b, "rvat_top", rv_x, rv_y, 2.12, rv_r, 0.24, True, 20, 6, mats["vessel"], uv_weight=1.4)
    # Mid walkway ring on rear-right reactor vat + caged ladder (clear of +X Y=0.00 flange)
    b.add_cylinder("rvat_walk", (rv_x, rv_y, 1.54), rv_r + 0.14, rv_r + 0.14, 0.03, 16, mats["iron"], bevel=0.0, uv_weight=0.35)
    _add_thin_cage_ladder(b, "rvat_lad", 1.97, 0.355, 0.10, 2.16, 1.0, mats["iron"], width=0.16, hoop_z_start=1.22)
    # Right wing (+X) Y=0.880m chemical manifold tying rvat_body, horton_sph & tower plinth
    b.add_box("man_box_R", (1.72, 0.00, 0.880), (0.34, 0.42, 0.42), mats["man_vessel"], bevel=0.006, uv_weight=1.4)
    b.add_box("man_plate_R", (1.895, 0.00, 0.880), (0.036, 0.46, 0.46), mats["iron_match"], bevel=0.004, uv_weight=0.95)
    bm_mrb = bmesh.new()
    for by_b, bz_b in ((-0.185, -0.185), (0.0, -0.185), (0.185, -0.185), (-0.185, 0.0), (0.185, 0.0), (-0.185, 0.185), (0.0, 0.185), (0.185, 0.185)):
        bmesh.ops.create_cone(
            bm_mrb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.022, matrix=Matrix.Translation((1.917, by_b, 0.880 + bz_b)) @ rot_y,
        )
    b._finish_bm("man_plate_bolts_R", bm_mrb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    b.add_swept_pipe(
        "man_feed_sph",
        [(1.56, -0.44, 0.90), (1.68, -0.44, 0.88), (1.68, -0.18, 0.88)],
        radius=0.076, segs=10, mat=mats["man_vessel"], flange_mat=mats["iron_match"], bend_radius=0.08, flanges=True, uv_weight=0.55,
    )
    b.add_swept_pipe(
        "man_feed_rvat",
        [(1.58, 0.30, 0.88), (1.68, 0.30, 0.88), (1.68, 0.18, 0.88)],
        radius=0.082, segs=10, mat=mats["man_vessel"], flange_mat=mats["iron_match"], bend_radius=0.07, flanges=True, uv_weight=0.45,
    )
    b.add_swept_pipe(
        "man_core_R",
        [(1.12, 0.0, 0.50), (1.68, 0.0, 0.50), (1.68, 0.0, 0.72)],
        radius=0.092, segs=10, mat=mats["man_vessel"], flange_mat=mats["iron_match"], bend_radius=0.08, flanges=True, uv_weight=0.50,
    )
    # Overhead flanged transfer pipe + X-braced steel truss bridge
    b.add_swept_pipe(
        "r_over_pipe",
        [(rv_x, rv_y, 2.34), (rv_x, rv_y, 2.68), (0.64, rv_y, 2.68)],
        radius=0.072, segs=10, mat=mats["vessel"], flange_mat=mats["iron"], bend_radius=0.12, flanges=True, uv_weight=1.3,
    )
    _add_pipe_truss_bridge(b, "r_truss", 0.68, 1.50, rv_y, 2.40, 2.58, 4, mats["iron"])

    # Front-Right Spherical Horton Pressure Tank on 4 steel legs (cx=+1.56, cy=-0.62, cz=1.08, r=0.34)
    sp_x, sp_y, sp_z, sp_r = 1.56, -0.62, 1.08, 0.34
    _add_uv_sphere(b, "horton_sph", (sp_x, sp_y, sp_z), sp_r, 20, 14, mats["vessel"], uv_weight=2.6)
    b.add_cylinder("horton_band", (sp_x, sp_y, sp_z), sp_r + 0.012, sp_r + 0.012, 0.032, 20, mats["iron"], bevel=0.0, uv_weight=0.14)
    for la in (0.78, 2.36, 3.92, 5.50):
        lx = sp_x + math.cos(la) * 0.28
        ly = sp_y + math.sin(la) * 0.28
        b.add_cyl_between(f"hleg_{la:.2f}", (lx, ly, 0.72), (lx, ly, sp_z - 0.14), 0.024, 0.024, 6, mats["iron"], uv_weight=0.08)
    b.add_swept_pipe(
        "sph_feed_pipe",
        [(sp_x, sp_y, sp_z + sp_r - 0.02), (sp_x, sp_y, 1.62), (0.80, -0.18, 1.62), (0.80, -0.18, 2.64), (0.64, -0.18, 2.64)],
        radius=0.064, segs=10, mat=mats["vessel"], flange_mat=mats["iron"], bend_radius=0.10, flanges=True, uv_weight=1.3,
    )

    # 4. Left Wing (-X): Tall Distillation Vat, Overhead Pipe-Rack & Recirculation Loop
    lv_x, lv_y, lv_r = -1.58, 0.04, 0.35
    _add_dome(b, "lvat_bot", lv_x, lv_y, 0.54, lv_r, 0.24, False, 20, 6, mats["vessel"], uv_weight=0.8)
    b.add_cylinder("lvat_body", (lv_x, lv_y, 1.33), lv_r, lv_r, 1.58, 20, mats["vessel"], bevel=0.0, uv_weight=2.8)
    for bz in (0.90, 1.34, 1.78, 2.10):
        b.add_cylinder(f"lvat_bd_{bz:.2f}", (lv_x, lv_y, bz), lv_r + 0.018, lv_r + 0.018, 0.036, 20, mats["iron"], bevel=0.0, uv_weight=0.14)
    _add_dome(b, "lvat_top", lv_x, lv_y, 2.12, lv_r, 0.24, True, 20, 6, mats["vessel"], uv_weight=1.4)
    b.add_cylinder("lvat_hatch", (lv_x, lv_y - lv_r - 0.01, 1.04), 0.11, 0.11, 0.05, 12, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.0, uv_weight=0.22)
    # Left wing (-X) Y=0.880m discharge nozzle, crossover grating bridge & split ladder
    b.add_box("man_box_L", (-1.82, 0.00, 0.880), (0.26, 0.46, 0.46), mats["man_vessel"], bevel=0.006, uv_weight=1.3)
    b.add_box("man_plate_L", (-1.955, 0.00, 0.880), (0.036, 0.48, 0.48), mats["iron_match"], bevel=0.004, uv_weight=0.95)
    bm_mlb = bmesh.new()
    for by_b, bz_b in ((-0.195, -0.195), (0.0, -0.195), (0.195, -0.195), (-0.195, 0.0), (0.195, 0.0), (-0.195, 0.195), (0.0, 0.195), (0.195, 0.195)):
        bmesh.ops.create_cone(
            bm_mlb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.022, matrix=Matrix.Translation((-1.977, by_b, 0.880 + bz_b)) @ rot_y,
        )
    b._finish_bm("man_plate_bolts_L", bm_mlb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    b.add_swept_pipe(
        "man_core_L",
        [(-1.12, 0.0, 0.50), (-1.58, 0.0, 0.50), (-1.58, 0.0, 0.62)],
        radius=0.092, segs=10, mat=mats["man_vessel"], flange_mat=mats["iron_match"], bend_radius=0.08, flanges=True, uv_weight=0.45,
    )
    b.add_box("man_bridge_L", (-1.93, 0.185, 1.215), (0.24, 0.73, 0.032), mats["iron_match"], bevel=0.0, uv_weight=0.45)
    for btag, by_s in (("F", -0.16), ("B", 0.16)):
        b.add_cyl_between(f"man_bridge_st_{btag}", (-1.86, by_s, 1.06), (-2.03, by_s, 1.20), 0.014, 0.014, 4, mats["iron_match"], uv_weight=0.04)
    _add_railing(b, "man_bridge_rl", (-2.04, -0.16, 1.23), (-2.04, 0.30, 1.23), 0.20, 3, mats["iron_match"])
    _add_thin_cage_ladder(b, "lvat_lad_up", -1.98, 0.04, 1.23, 2.08, -1.0, mats["iron_match"], width=0.20, hoop_z_start=1.34)
    _add_thin_cage_ladder(b, "lvat_lad_lo", -1.98, 0.45, 0.10, 1.23, -1.0, mats["iron_match"], width=0.18, hoop_z_start=99.0)
    b.add_swept_pipe(
        "l_over_pipe",
        [(lv_x, lv_y, 2.34), (lv_x, lv_y, 2.68), (-0.64, lv_y, 2.68)],
        radius=0.072, segs=10, mat=mats["vessel"], flange_mat=mats["iron"], bend_radius=0.12, flanges=True, uv_weight=1.3,
    )
    _add_pipe_truss_bridge(b, "l_truss", -1.50, -0.68, lv_y, 2.40, 2.58, 4, mats["iron"])
    b.add_swept_pipe(
        "l_recirc_pipe",
        [(lv_x + 0.30, -0.22, 1.18), (-0.82, -0.22, 1.18), (-0.82, -0.22, 2.18), (-0.64, -0.22, 2.18)],
        radius=0.058, segs=8, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.08, flanges=True, uv_weight=0.85,
    )

    # 5. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts
    sn = mats["snow"]
    _add_step_snow_drift(b, "snow_pl_F", (-1.04, -1.24, 0.74), (1.04, -1.24, 0.74), (0, 1, 0), 0.14, 0.036, 0.4, sn)
    _add_step_snow_drift(b, "snow_pl_B", (-1.04,  1.24, 0.74), (1.04,  1.24, 0.74), (0, -1, 0), 0.14, 0.036, 1.2, sn)
    _add_step_snow_drift(b, "snow_rt_F", (-0.58, -0.78, 3.37), (0.58, -0.78, 3.37), (0, 1, 0), 0.16, 0.038, 0.7, sn)
    _add_step_snow_drift(b, "snow_rt_B", (-0.58,  0.78, 3.37), (0.58,  0.78, 3.37), (0, -1, 0), 0.16, 0.038, 1.8, sn)
    _add_step_snow_drift(b, "snow_b_F", (-1.06, -1.40, 0.0), (1.06, -1.40, 0.0), (0, -1, 0), 0.10, 0.055, 0.9, sn)
    _add_step_snow_drift(b, "snow_b_B", (-1.06,  1.40, 0.0), (1.06,  1.40, 0.0), (0,  1, 0), 0.10, 0.055, 2.0, sn)

    out_glb = b.finalize_and_bake(
        stem="bld_chemical_plant",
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
    build_hero_chemical_plant()
