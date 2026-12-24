#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #10: Frosted Greenhouse (`bld_greenhouse`).

Matches docs/concepts/assets/bld_greenhouse_turnaround.jpg 1:1 with pass-1 sculpted snow drifts:
  - Heavy buttressed poured-concrete lower bunker base (Z=0.00..0.85), grounded at Z=0.000
      * Base curb (3.46 × 3.86 × 0.14), bunker shell (3.32 × 3.72 × 0.68), coping sill (Z=0.79..0.85)
      * 12 sloped triangular exterior buttresses (4/side along ±X, 2 front -Y, 2 back +Y)
      * Side ground louver grilles (3/side), bay-1 maintenance hatches, bay-2 twin conduits
  - Front (-Y) projecting concrete airlock portal (Z=0.00..1.04) w/ rounded-top steel bulkhead door,
    circular porthole, hinges, lever handle, bulkhead lamp, flanking gauges & control boxes
  - Back (+Y) heavy flanged steel heating manifold, 2 risers, 2 grounded legs, shutoff handwheel,
    control box, sump curb & rear-right curved intake pipe (strictly inside ±2.15 m collision)
  - Semicircular frosted-glass ribbed Quonset barrel vault (r=1.54, Y=-1.78..+1.78, Z=0.82..2.38):
      * 4 heavy riveted semicircular dark-iron I-beam arches (Y=-1.78, -0.59, +0.59, +1.78)
      * Intermediate curved glazing ribs, 7 longitudinal purlins, front/back gable muntin grids
      * Warm creamy-amber-green frosted glazing (`Mat_Greenhouse_Frosted_Glass`, emit active)
  - Pass-1 sculpted wind-draped snow drifts along sill coping, airlock header, and base curb

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_greenhouse.py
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
                         peak_h: float, phase: float, mat_snow, n_len: int = 10, n_prof: int = 5):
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.62)


def _add_buttress(b: HeroSceneBuilder, name: str, base_center, out_dir, width: float,
                  bot_len: float, top_len: float, height: float, mat_conc):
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
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=0.80)


def _add_arch_band(b: HeroSceneBuilder, name: str, cy: float, z0: float, r_in: float, r_out: float,
                   width: float, mat, segs: int = 24, uv_weight: float = 1.6, studs: bool = False, mat_stud=None):
    """Semicircular arch band lying in X-Z plane centered at (0, cy, z0)."""
    hy = width * 0.5
    bm = bmesh.new()
    rings = []
    for i in range(segs + 1):
        a = math.pi * (i / float(segs))
        cx_u, cz_u = math.cos(a), math.sin(a)
        rings.append([
            bm.verts.new((cx_u * r_in,  cy - hy, z0 + cz_u * r_in)),
            bm.verts.new((cx_u * r_out, cy - hy, z0 + cz_u * r_out)),
            bm.verts.new((cx_u * r_out, cy + hy, z0 + cz_u * r_out)),
            bm.verts.new((cx_u * r_in,  cy + hy, z0 + cz_u * r_in)),
        ])
    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=42.0, uv_weight=uv_weight)

    if studs and mat_stud is not None:
        bm_s = bmesh.new()
        for i in range(1, segs, 2):
            a = math.pi * (i / float(segs))
            px, pz = math.cos(a) * (r_out + 0.008), z0 + math.sin(a) * (r_out + 0.008)
            bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.011, matrix=Matrix.Translation((px, cy, pz)))
        b._finish_bm(f"{name}_studs", bm_s, mat_stud, smooth_angle_deg=55.0, uv_weight=0.22)


def _add_frosted_vault(b: HeroSceneBuilder, name: str, z0: float, r: float, y0: float, y1: float,
                       mat_glass, segs: int = 24):
    """Curved solid frosted-glass Quonset shell + inset front/back semicircular gable glass."""
    bm = bmesh.new()
    th = 0.022
    rings_f, rings_b = [], []
    for i in range(segs + 1):
        a = math.pi * (i / float(segs))
        cx_u, cz_u = math.cos(a), math.sin(a)
        rings_f.append((bm.verts.new((cx_u * r, y0, z0 + cz_u * r)), bm.verts.new((cx_u * (r - th), y0, z0 + cz_u * (r - th)))))
        rings_b.append((bm.verts.new((cx_u * r, y1, z0 + cz_u * r)), bm.verts.new((cx_u * (r - th), y1, z0 + cz_u * (r - th)))))
    for i in range(segs):
        bm.faces.new((rings_f[i][0], rings_f[i + 1][0], rings_b[i + 1][0], rings_b[i][0]))
        bm.faces.new((rings_f[i][1], rings_b[i][1], rings_b[i + 1][1], rings_f[i + 1][1]))
    # End rims
    bm.faces.new((rings_f[0][0], rings_b[0][0], rings_b[0][1], rings_f[0][1]))
    bm.faces.new((rings_f[-1][1], rings_b[-1][1], rings_b[-1][0], rings_f[-1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_glass, smooth_angle_deg=52.0, uv_weight=14.0)

    # Front & Back semicircular gable glazing walls (inset 20 mm cleanly inside outer arches)
    for tag, gy in (("F", y0 + 0.020), ("B", y1 - 0.020)):
        bm_g = bmesh.new()
        vf = [bm_g.verts.new((math.cos(math.pi * i / segs) * (r - 0.015), gy - 0.010, z0 + math.sin(math.pi * i / segs) * (r - 0.015))) for i in range(segs + 1)]
        vb = [bm_g.verts.new((math.cos(math.pi * i / segs) * (r - 0.015), gy + 0.010, z0 + math.sin(math.pi * i / segs) * (r - 0.015))) for i in range(segs + 1)]
        bm_g.faces.new(vf)
        bm_g.faces.new(list(reversed(vb)))
        for i in range(segs + 1):
            inext = (i + 1) % (segs + 1)
            bm_g.faces.new((vf[i], vb[i], vb[inext], vf[inext]))
        bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
        b._finish_bm(f"{name}_gable_{tag}", bm_g, mat_glass, smooth_angle_deg=35.0, uv_weight=5.0)


def _add_gable_muntins(b: HeroSceneBuilder, name: str, gy: float, sy: float, z0: float, r: float, mat_iron):
    """Vertical and horizontal steel muntin grid proud (+10 mm) of semicircular gable glass."""
    ym = gy + sy * 0.016
    for vx in (-1.04, -0.52, 0.0, 0.52, 1.04):
        h_top = math.sqrt(max(0.0, (r - 0.03) ** 2 - vx * vx))
        if h_top > 0.12:
            b.add_box(f"{name}_v_{vx:+.2f}", (vx, ym, z0 + h_top * 0.5), (0.026, 0.022, h_top), mat_iron, bevel=0.0, uv_weight=0.14)
    for hz_rel in (0.42, 0.84, 1.24):
        half_w = math.sqrt(max(0.0, (r - 0.03) ** 2 - hz_rel * hz_rel))
        if half_w > 0.12:
            b.add_box(f"{name}_h_{hz_rel:.2f}", (0.0, ym + sy * 0.004, z0 + hz_rel), (half_w * 2.0, 0.020, 0.024), mat_iron, bevel=0.0, uv_weight=0.18)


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
                         mat_iron, half_t: float = 0.095):
    """Curved lower semicircular saddle cradle hugging underside of horizontal pipe."""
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


def _add_louver_grille(b: HeroSceneBuilder, name: str, wx: float, cy: float, cz: float, sx: float, mat_iron):
    b.add_box(f"{name}_bg", (wx + sx * 0.008, cy, cz), (0.018, 0.50, 0.13), mat_iron, bevel=0.0, uv_weight=0.18)
    for dz in (-0.036, 0.0, 0.036):
        b.add_box(f"{name}_sl_{dz:+.2f}", (wx + sx * 0.022, cy, cz + dz), (0.018, 0.46, 0.016), mat_iron, bevel=0.0, uv_weight=0.07)


def build_hero_greenhouse():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_greenhouse_v2_")
    mats = create_bunker_materials(tmp_dir)

    # Warm frosted wired glass over sunlit amber-ivory-green hydroponic interior
    glass_mat = bpy.data.materials.new("Mat_Greenhouse_Frosted_Glass")
    glass_mat.use_nodes = True
    bsdf_g = next(n for n in glass_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_g.inputs["Base Color"].default_value = (0.76, 0.72, 0.56, 1.0)
    bsdf_g.inputs["Roughness"].default_value = 0.42
    bsdf_g.inputs["Metallic"].default_value = 0.05
    bsdf_g.inputs["Emission Color"].default_value = (0.96, 0.78, 0.42, 1.0)
    bsdf_g.inputs["Emission Strength"].default_value = 0.80
    mats["frosted_glass"] = glass_mat

    soot_bore = bpy.data.materials.new("Mat_Greenhouse_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    mats["conc_match"] = _tint_mat_copy(mats["concrete"], "Mat_Greenhouse_Conc_Match", (2.39, 2.17, 2.02))
    mats["iron_match"] = _tint_mat_copy(mats["iron"], "Mat_Greenhouse_Iron_Match", (1.49, 1.53, 1.51))
    mats["socket_steel"] = _tint_mat_copy(mats["pipe"], "Mat_Greenhouse_SocketSteel_Match", (1.17, 1.27, 1.36))
    mats["snow_match"] = _tint_mat_copy(mats["snow"], "Mat_Greenhouse_Snow_Match", (2.11, 2.16, 2.18))

    b = HeroSceneBuilder("bld_greenhouse")

    # 1. Heavy Buttressed Poured-Concrete Lower Bunker Base (Z=0.00..0.85)
    b.add_box("base_curb", (0.0, 0.0, 0.07), (3.46, 3.86, 0.14), mats["concrete"], bevel=0.012, uv_weight=3.8)
    b.add_box("bunker_wall", (0.0, 0.0, 0.48), (3.32, 3.72, 0.68), mats["concrete"], bevel=0.012, uv_weight=9.5)
    b.add_box("mid_molding", (0.0, 0.0, 0.30), (3.36, 3.76, 0.044), mats["concrete"], bevel=0.0, uv_weight=1.4)
    b.add_box("wall_coping", (0.0, 0.0, 0.82), (3.40, 3.80, 0.062), mats["concrete"], bevel=0.008, uv_weight=3.4)

    # 12 sloped exterior triangular concrete buttresses (strictly inside ±2.15 m collision)
    for sx in (-1.0, 1.0):
        tag_s = "R" if sx > 0 else "L"
        for by in (-1.66, -0.55, 0.55, 1.66):
            _add_buttress(b, f"but_{tag_s}_{by:+.2f}", (sx * 1.65, by, 0.0), (sx, 0, 0), 0.22, 0.32, 0.08, 0.78, mats["concrete"])
        # Side ground louver grilles in bays 1 and 3 (center bay houses the thermal pipe bulkhead)
        for ly in (-1.10, 1.10):
            _add_louver_grille(b, f"lv_{tag_s}_{ly:+.2f}", sx * 1.66, ly, 0.212, sx, mats["iron"])
        # Bay-1 recessed steel maintenance hatch + bay-3 twin exterior conduit pipes (clear of louver grilles!)
        b.add_box(f"hatch_{tag_s}", (sx * 1.672, -1.10, 0.52), (0.032, 0.34, 0.28), mats["iron"], bevel=0.004, uv_weight=0.25)
        for cy_p in (0.74, 0.84):
            b.add_cyl_between(f"scon_{tag_s}_{cy_p:.2f}", (sx * 1.69, cy_p, 0.14), (sx * 1.69, cy_p, 0.80), 0.018, 0.018, 6, mats["pipe"], uv_weight=0.14)

    for sy in (-1.0, 1.0):
        tag_e = "B" if sy > 0 else "F"
        for bx in (-1.26, 1.26):
            _add_buttress(b, f"but_{tag_e}_{bx:+.2f}", (bx, sy * 1.85, 0.0), (0, sy, 0), 0.22, 0.24, 0.06, 0.78, mats["concrete"])

    # 2. Front (-Y) Projecting Concrete Airlock Portal, Bulkhead Door & Flanking Gauges
    b.add_box("airlock_blk", (0.0, -1.91, 0.52), (1.06, 0.18, 1.04), mats["concrete"], bevel=0.012, uv_weight=2.4)
    b.add_box("airlock_cap", (0.0, -1.91, 1.045), (1.10, 0.21, 0.036), mats["concrete"], bevel=0.005, uv_weight=0.55)
    b.add_box("airlock_frame", (0.0, -2.005, 0.45), (0.64, 0.028, 0.78), mats["iron"], bevel=0.004, uv_weight=0.55)
    b.add_box("airlock_door", (0.0, -2.020, 0.44), (0.54, 0.024, 0.72), mats["steel"], bevel=0.005, uv_weight=0.90)
    b.add_cylinder("door_porthole", (0.0, -2.036, 0.62), 0.072, 0.072, 0.022, 16, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.002, uv_weight=0.14)
    b.add_box("door_handle", (0.20, -2.040, 0.44), (0.028, 0.026, 0.14), mats["pipe"], bevel=0.0, uv_weight=0.06)
    b.add_box("door_lamp", (0.0, -2.012, 0.91), (0.16, 0.032, 0.056), mats["frosted_glass"], bevel=0.0, uv_weight=0.12)
    # Flanking front gauges, boxes & twin conduit risers
    for gz in (0.48, 0.62):
        b.add_cylinder(f"f_gauge_{gz:.2f}", (-0.42, -2.012, gz), 0.048, 0.048, 0.026, 12, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.0, uv_weight=0.08)
    b.add_box("f_thermo", (0.42, -2.014, 0.44), (0.095, 0.038, 0.14), mats["iron"], bevel=0.0, uv_weight=0.10)
    b.add_box("f_jbox_L", (-0.82, -1.88, 0.40), (0.18, 0.065, 0.22), mats["iron"], bevel=0.0, uv_weight=0.16)
    for cx_p in (-0.85, -0.78):
        b.add_cyl_between(f"fcon_L_{cx_p:.2f}", (cx_p, -1.88, 0.02), (cx_p, -1.88, 0.80), 0.015, 0.015, 6, mats["pipe"], uv_weight=0.08)
    b.add_box("f_panel_R", (0.82, -1.872, 0.40), (0.19, 0.030, 0.26), mats["iron"], bevel=0.0, uv_weight=0.16)

    # 3. Back (+Y) Heavy Flanged Heating Manifold, Risers, Control Box & Rear-Right Intake Pipe
    b.add_cyl_between("bh_header", (-1.04, 1.98, 0.34), (-0.22, 1.98, 0.34), 0.070, 0.070, 12, mats["pipe"], uv_weight=0.45)
    for fx in (-1.02, -0.70, -0.24):
        b.add_cylinder(f"bh_fl_{fx:+.2f}", (fx, 1.98, 0.34), 0.098, 0.098, 0.034, 12, mats["iron"], rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.12)
    for rx in (-0.82, -0.58):
        b.add_swept_pipe(
            f"bh_riser_{rx:+.2f}",
            [(rx, 1.98, 0.34), (rx, 1.98, 1.06), (rx, 1.76, 1.06)],
            radius=0.044, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
            bend_radius=0.065, flanges=True, uv_weight=0.35,
        )
    for lx in (-0.82, -0.24):
        b.add_cyl_between(f"bh_leg_{lx:+.2f}", (lx, 1.98, 0.0), (lx, 1.98, 0.34), 0.048, 0.048, 10, mats["pipe"], uv_weight=0.22)
    b.add_spoked_handwheel("bh_valve", (-0.42, 1.98, 0.48), radius=0.092, axis="Z", mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=4, uv_weight=0.28)
    b.add_box("b_cbox", (0.74, 1.90, 0.44), (0.20, 0.068, 0.24), mats["iron"], bevel=0.0, uv_weight=0.18)
    for cx_p in (0.70, 0.78):
        b.add_cyl_between(f"bcon_{cx_p:.2f}", (cx_p, 1.89, 0.02), (cx_p, 1.89, 0.80), 0.015, 0.015, 6, mats["pipe"], uv_weight=0.08)
    b.add_spoked_handwheel("b_valve_R", (0.96, 1.92, 0.42), radius=0.068, axis="Y", mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=4, uv_weight=0.16)
    b.add_box("b_sump", (0.36, 1.94, 0.08), (0.42, 0.18, 0.16), mats["concrete"], bevel=0.008, uv_weight=0.28)

    # Rear-right curved intake pipe cleanly inside Bay 3 (y=+1.42, clear of louver <=1.35 and buttress >=1.55)
    b.add_swept_pipe(
        "intake_pipe_R",
        [(1.50, 1.42, 1.06), (1.84, 1.42, 1.06), (1.84, 1.42, 0.56), (1.98, 1.42, 0.42), (1.98, 1.42, 0.00)],
        radius=0.056, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.08, flanges=True, uv_weight=0.55,
    )

    # 3b. Integrated Standardized Y=0.880m 12-Bolt Thermal Pipe Sockets (-X / +X, X=±2.060m)
    #     Cast-in-place reinforced concrete center-bay bulkheads replace lower center-bay glass skirt.
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"man_housing_{tag}", (sx * 1.65, 0.0, 0.69), (0.34, 0.68, 1.10), mats["conc_match"], bevel=0.010, uv_weight=2.4)
        b.add_box(f"man_cap_{tag}", (sx * 1.665, 0.0, 1.258), (0.37, 0.72, 0.055), mats["conc_match"], bevel=0.006, uv_weight=0.75)
        _add_buttress(b, f"man_base_{tag}", (sx * 1.81, 0.0, 0.0), (sx, 0, 0), 0.42, 0.16, 0.09, 0.670, mats["conc_match"])
        b.add_box(f"man_plate_{tag}", (sx * 1.83, 0.0, 0.880), (0.040, 0.58, 0.58), mats["iron_match"], bevel=0.005, uv_weight=1.10)
        bm_mb = bmesh.new()
        for by_b, bz_b in ((-0.23, -0.23), (0.0, -0.23), (0.23, -0.23), (-0.23, 0.0), (0.23, 0.0), (-0.23, 0.23), (0.0, 0.23), (0.23, 0.23)):
            bmesh.ops.create_cone(
                bm_mb, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
                depth=0.024, matrix=Matrix.Translation((sx * 1.854, by_b, 0.880 + bz_b)) @ rot_y,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
        _add_saddle_cradle_x(b, f"man_saddle_{tag}", sx * 1.875, 0.880, 0.205, mats["iron_match"], half_t=0.065)
        b.add_box(f"man_splate_{tag}", (sx * 1.875, 0.0, 0.678), (0.14, 0.34, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.45)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", (sx * 1.780, 0.00, 0.880), (sx, 0.0, 0.0), 0.280,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        # Recessed soot-black bore plug 5 mm proud of man_plate (1.850) so open mouths read dark soot, not grey steel
        b.add_cylinder(
            f"bore_plug_{tag}", (sx * 1.862, 0.0, 0.880), 0.154, 0.154, 0.014, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )
        _add_step_snow_drift(
            b, f"snow_man_cap_{tag}",
            (sx * 1.81, -0.28, 1.286), (sx * 1.81, 0.28, 1.286),
            (-sx, 0, 0), 0.14, 0.036, 0.9 + sx * 0.4, mats["snow_match"], n_len=7, n_prof=5,
        )

    # 4. Semicircular Frosted-Glass Ribbed Quonset Barrel Vault (Z=0.82..2.38, r=1.54)
    vault_z = 0.82
    vault_r = 1.54
    _add_frosted_vault(b, "vault_glass", vault_z, vault_r, -1.78, 1.78, mats["frosted_glass"], segs=24)

    # 4 heavy riveted semicircular dark-iron I-beam arches
    for ai, ay in enumerate((-1.78, -0.59, 0.59, 1.78)):
        _add_arch_band(b, f"arch_main_{ai}", ay, vault_z, 1.50, 1.615, 0.105, mats["iron"], segs=24, uv_weight=1.6, studs=True, mat_stud=mats["pipe"])

    # 6 intermediate thin curved glazing ribs (+6 mm proud of glass, zero Z-fighting)
    for ri, ry in enumerate((-1.39, -0.99, -0.20, 0.20, 0.99, 1.39)):
        _add_arch_band(b, f"rib_{ri}", ry, vault_z, 1.546, 1.572, 0.028, mats["iron"], segs=20, uv_weight=0.42)

    # 7 longitudinal purlin bars spanning entire vault length (+7 mm proud)
    for deg in (18.0, 42.0, 66.0, 90.0, 114.0, 138.0, 162.0):
        a = math.radians(deg)
        px = math.cos(a) * (vault_r + 0.016)
        pz = vault_z + math.sin(a) * (vault_r + 0.016)
        b.add_box(f"purlin_{int(deg)}", (px, 0.0, pz), (0.026, 3.60, 0.026), mats["iron"], rot=(0.0, -(math.pi * 0.5 - a), 0.0), bevel=0.0, uv_weight=0.35)

    # Front & Back semicircular gable glazing muntin grids
    _add_gable_muntins(b, "munt_F", -1.76, -1.0, vault_z, vault_r, mats["iron"])
    _add_gable_muntins(b, "munt_B",  1.76,  1.0, vault_z, vault_r, mats["iron"])

    # 5. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts (sill coping, airlock header & bay-segmented base curb)
    sn = mats["snow"]
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        _add_step_snow_drift(b, f"snow_sill_{tag}_F", (sx * 1.66, -1.52, 0.851), (sx * 1.66, -0.38, 0.851), (-sx, 0, 0), 0.13, 0.042, 0.5 + sx * 0.4, sn)
        _add_step_snow_drift(b, f"snow_sill_{tag}_B", (sx * 1.66,  0.38, 0.851), (sx * 1.66,  1.52, 0.851), (-sx, 0, 0), 0.13, 0.042, 1.4 + sx * 0.4, sn)
        for bi, (y0, y1) in enumerate(((-1.46, -0.72), (0.72, 1.46))):
            if tag == "R" and bi == 1:
                y1 = 1.28  # stop cleanly before intake_pipe_R at y=1.42
            _add_step_snow_drift(b, f"snow_curb_{tag}_{bi}", (sx * 1.68, y0, 0.14), (sx * 1.68, y1, 0.14), (sx, 0, 0), 0.10, 0.036, 0.8 + bi * 0.9, sn, n_len=7, n_prof=5)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        _add_step_snow_drift(b, f"snow_endL_{tag}", (-1.56, sy * 1.88, 0.851), (-0.64, sy * 1.88, 0.851), (0, -sy, 0), 0.14, 0.042, 0.4, sn)
        _add_step_snow_drift(b, f"snow_endR_{tag}", ( 0.64, sy * 1.88, 0.851), ( 1.56, sy * 1.88, 0.851), (0, -sy, 0), 0.14, 0.042, 1.6, sn)
    _add_step_snow_drift(b, "snow_airlock", (-0.46, -1.86, 1.063), (0.46, -1.86, 1.063), (0, -1, 0), 0.14, 0.040, 0.8, sn, n_len=8, n_prof=5)

    out_glb = b.finalize_and_bake(
        stem="bld_greenhouse",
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
    build_hero_greenhouse()
