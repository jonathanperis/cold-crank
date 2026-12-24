#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #15: Additive Refinery (`bld_additive_refinery`).

Matches docs/concepts/assets/bld_additive_refinery_turnaround.jpg 1:1, grounded at Z=0.000
and strictly inside ±2.15 × ±2.15 m collision bounds:
  - Two-tier stepped concrete plinth (Z=0.00..0.28) w/ 4-step front vault stair
  - Left wing (-X): monolithic brutalist concrete blending bunker (Z=0.28..2.26) w/ circular
    spin-wheel blast vault door, amber doorway lamp, selective glowing clerestory ribbon,
    rooftop parapet railing, vent cabinet, exterior ladder, rear electrical cabinet & pipe
  - Right wing (+X): elevated X-braced steel pipe-rack platform (Z=1.24) + twin tall riveted
    dark-steel fractionating/additive distillation columns (Z=0.28..4.06) w/ 360° illuminated
    pale-cream/chemical sight-glass lantern bands behind 12 vertical iron mullions, lower & upper
    circular steel walkway galleries, curved 180° gooseneck return standpipes down their backs
  - Overhead flanged main transfer pipe w/ spoked valve handwheel arching from bunker roof
    into both tall columns + parallel secondary feed pipe
  - Pass-1 sculpted wind-draped Arctic snow drifts on bunker roof ledges, plinth edges & curbs

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_additive_refinery.py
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


def _add_dome(b: HeroSceneBuilder, name: str, cx: float, cy: float, z_base: float, radius: float,
              height: float, up: bool, segs: int, rings: int, mat, uv_weight: float = 1.2):
    bm = bmesh.new()
    ring_verts = []
    for ri in range(rings + 1):
        phi = (0.5 * math.pi) * (ri / float(rings))
        r = radius * math.cos(phi)
        dz = height * math.sin(phi) * (1.0 if up else -1.0)
        if ri == rings:
            ring_verts.append([bm.verts.new((cx, cy, z_base + dz))])
        else:
            rv = []
            for si in range(segs):
                a = 2.0 * math.pi * (si / float(segs))
                rv.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z_base + dz)))
            ring_verts.append(rv)
    for ri in range(rings):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        if len(r1) == 1:
            apex = r1[0]
            for si in range(segs):
                sn = (si + 1) % segs
                bm.faces.new((r0[si], r0[sn], apex) if up else (r0[sn], r0[si], apex))
        else:
            for si in range(segs):
                sn = (si + 1) % segs
                bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]) if up else (r0[sn], r0[si], r1[si], r1[sn]))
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


def _add_circ_railing(b: HeroSceneBuilder, name: str, cx: float, cy: float, z_base: float,
                      radius: float, h: float, segs: int, mat_iron):
    pts_b = [(cx + math.cos(2 * math.pi * i / segs) * radius, cy + math.sin(2 * math.pi * i / segs) * radius, z_base) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        p0, p1 = Vector(pts_b[i]), Vector(pts_b[j])
        b.add_cyl_between(f"{name}_t{i}", p0 + Vector((0, 0, h)), p1 + Vector((0, 0, h)), 0.010, 0.010, 4, mat_iron, uv_weight=0.02)
        b.add_cyl_between(f"{name}_m{i}", p0 + Vector((0, 0, h * 0.52)), p1 + Vector((0, 0, h * 0.52)), 0.007, 0.007, 4, mat_iron, uv_weight=0.01)
        if i % 2 == 0:
            b.add_cyl_between(f"{name}_p{i}", p0, p0 + Vector((0, 0, h)), 0.010, 0.010, 4, mat_iron, uv_weight=0.01)


def _add_x_scaffold_bay(b: HeroSceneBuilder, name: str, p0, p1, z0: float, z1: float, mat_iron):
    v0 = Vector((p0[0], p0[1], 0.0))
    v1 = Vector((p1[0], p1[1], 0.0))
    b.add_cyl_between(f"{name}_da", (v0.x, v0.y, z0), (v1.x, v1.y, z1), 0.014, 0.014, 4, mat_iron, uv_weight=0.04)
    b.add_cyl_between(f"{name}_db", (v0.x, v0.y, z1), (v1.x, v1.y, z0), 0.014, 0.014, 4, mat_iron, uv_weight=0.04)


def _add_simple_ladder(b: HeroSceneBuilder, name: str, base_pos, z1: float, width: float, axis: str, mat_iron):
    bx, by, z0 = base_pos
    hw = width * 0.5
    if axis == "X":
        pA, pB = (bx, by - hw), (bx, by + hw)
    else:
        pA, pB = (bx - hw, by), (bx + hw, by)
    b.add_cyl_between(f"{name}_sA", (pA[0], pA[1], z0), (pA[0], pA[1], z1), 0.011, 0.011, 4, mat_iron, uv_weight=0.04)
    b.add_cyl_between(f"{name}_sB", (pB[0], pB[1], z0), (pB[0], pB[1], z1), 0.011, 0.011, 4, mat_iron, uv_weight=0.04)
    n_rungs = max(4, int((z1 - z0) / 0.18))
    for ri in range(n_rungs):
        rz = z0 + 0.10 + (z1 - z0 - 0.16) * (ri / max(1.0, float(n_rungs - 1)))
        b.add_cyl_between(f"{name}_r{ri}", (pA[0], pA[1], rz), (pB[0], pB[1], rz), 0.007, 0.007, 4, mat_iron, uv_weight=0.01)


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


def _add_clerestory_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, sy: float,
                      w: float, z0: float, z1: float, mat_iron, mat_pane):
    cz = 0.5 * (z0 + z1)
    h = z1 - z0
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.020, z0 - 0.011), (w + 0.036, 0.044, 0.022), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.012, wy + sy * 0.018, cz), (0.020, 0.038, h), mat_iron, bevel=0.0, uv_weight=0.03)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.012, wy + sy * 0.018, cz), (0.020, 0.038, h), mat_iron, bevel=0.0, uv_weight=0.03)
    b.add_box(f"{name}_pane", (cx, wy + sy * 0.008, cz), (w - 0.004, 0.016, h - 0.004), mat_pane, bevel=0.0, uv_weight=0.45)


def _add_distillation_column(b: HeroSceneBuilder, tag: str, cx: float, cy: float, mats):
    r_col = 0.295
    # Base plinth collar + lower riveted steel column (Z=0.28..2.12)
    b.add_cylinder(f"{tag}_base", (cx, cy, 0.34), r_col + 0.05, r_col + 0.02, 0.12, 18, mats["iron"], bevel=0.0, uv_weight=0.35)
    b.add_cylinder(f"{tag}_lo", (cx, cy, 1.20), r_col, r_col, 1.84, 20, mats["column"], bevel=0.0, uv_weight=2.6)
    for bz in (0.82, 1.56, 2.08):
        b.add_cylinder(f"{tag}_bd_{bz:.2f}", (cx, cy, bz), r_col + 0.018, r_col + 0.018, 0.036, 20, mats["iron"], bevel=0.0, uv_weight=0.14)

    # 360° Illuminated Segmented Sight-Glass Lantern Band (Z=2.12..2.52) + 12 dark-iron mullions
    b.add_cylinder(f"{tag}_sg_bot", (cx, cy, 2.13), r_col + 0.024, r_col + 0.024, 0.044, 20, mats["iron"], bevel=0.0, uv_weight=0.18)
    b.add_cylinder(f"{tag}_sg_glow", (cx, cy, 2.32), r_col - 0.005, r_col - 0.005, 0.38, 20, mats["sight_glow"], bevel=0.0, uv_weight=2.2)
    b.add_cylinder(f"{tag}_sg_top", (cx, cy, 2.51), r_col + 0.024, r_col + 0.024, 0.044, 20, mats["iron"], bevel=0.0, uv_weight=0.18)
    for mi in range(12):
        ang = 2.0 * math.pi * (mi / 12.0)
        mx = cx + math.cos(ang) * (r_col + 0.010)
        my = cy + math.sin(ang) * (r_col + 0.010)
        b.add_cyl_between(f"{tag}_m{mi}", (mx, my, 2.13), (mx, my, 2.51), 0.011, 0.011, 4, mats["iron"], uv_weight=0.02)

    # Upper riveted steel column (Z=2.52..3.56) + flange bands + hemispherical dome cap (Z=3.56..3.80)
    b.add_cylinder(f"{tag}_hi", (cx, cy, 3.04), r_col - 0.010, r_col - 0.010, 1.04, 20, mats["column"], bevel=0.0, uv_weight=2.2)
    for bz in (2.88, 3.24, 3.54):
        b.add_cylinder(f"{tag}_hb_{bz:.2f}", (cx, cy, bz), r_col + 0.010, r_col + 0.010, 0.032, 20, mats["iron"], bevel=0.0, uv_weight=0.12)
    _add_dome(b, f"{tag}_dome", cx, cy, 3.56, r_col - 0.010, 0.24, True, 20, 6, mats["column"], uv_weight=1.3)

    # Lower & upper circular steel walkway galleries (r=0.395 so adjacent towers leave crisp 1 cm gap)
    b.add_cylinder(f"{tag}_walk_lo", (cx, cy, 2.07), 0.395, 0.395, 0.032, 16, mats["iron"], bevel=0.0, uv_weight=0.45)
    _add_circ_railing(b, f"{tag}_rl_lo", cx, cy, 2.086, 0.390, 0.18, 12, mats["iron"])
    b.add_cylinder(f"{tag}_walk_hi", (cx, cy, 3.21), 0.395, 0.395, 0.032, 16, mats["iron"], bevel=0.0, uv_weight=0.45)
    _add_circ_railing(b, f"{tag}_rl_hi", cx, cy, 3.226, 0.390, 0.18, 12, mats["iron"])

    # Curved 180° flanged gooseneck return standpipe looping from dome apex down the rear (+Y)
    b.add_swept_pipe(
        f"{tag}_goose",
        [(cx, cy, 3.76), (cx, cy, 4.04), (cx, 0.44, 4.04), (cx, 0.44, 0.28)],
        radius=0.062, segs=8, mat=mats["column"], flange_mat=mats["iron"], bend_radius=0.14, flanges=True, uv_weight=1.2,
    )


def build_hero_additive_refinery():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_addref_v2_")
    mats = create_bunker_materials(tmp_dir)

    win_warm = bpy.data.materials.new("Mat_Add_Win_Warm")
    win_warm.use_nodes = True
    bsdf_w = next(n for n in win_warm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_w.inputs["Base Color"].default_value = (0.92, 0.60, 0.22, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.30
    bsdf_w.inputs["Metallic"].default_value = 0.0
    bsdf_w.inputs["Emission Color"].default_value = (1.00, 0.58, 0.14, 1.0)
    bsdf_w.inputs["Emission Strength"].default_value = 1.05
    mats["win_warm"] = win_warm

    sight_glow = bpy.data.materials.new("Mat_Add_Sight_Glow")
    sight_glow.use_nodes = True
    bsdf_sg = next(n for n in sight_glow.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sg.inputs["Base Color"].default_value = (0.80, 0.86, 0.72, 1.0)
    bsdf_sg.inputs["Roughness"].default_value = 0.26
    bsdf_sg.inputs["Metallic"].default_value = 0.0
    bsdf_sg.inputs["Emission Color"].default_value = (0.86, 0.90, 0.66, 1.0)
    bsdf_sg.inputs["Emission Strength"].default_value = 0.95
    mats["sight_glow"] = sight_glow

    dark_glass = bpy.data.materials.new("Mat_Add_Dark_Glass")
    dark_glass.use_nodes = True
    bsdf_dg = next(n for n in dark_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_dg.inputs["Base Color"].default_value = (0.07, 0.09, 0.11, 1.0)
    bsdf_dg.inputs["Roughness"].default_value = 0.32
    bsdf_dg.inputs["Metallic"].default_value = 0.10
    mats["dark_glass"] = dark_glass

    col_mat = bpy.data.materials.new("Mat_Add_Column")
    col_mat.use_nodes = True
    bsdf_c = next(n for n in col_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_c.inputs["Base Color"].default_value = (0.24, 0.26, 0.28, 1.0)
    bsdf_c.inputs["Roughness"].default_value = 0.78
    bsdf_c.inputs["Metallic"].default_value = 0.24
    mats["column"] = col_mat

    door_mat = bpy.data.materials.new("Mat_Add_Door")
    door_mat.use_nodes = True
    bsdf_dr = next(n for n in door_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_dr.inputs["Base Color"].default_value = (0.15, 0.16, 0.18, 1.0)
    bsdf_dr.inputs["Roughness"].default_value = 0.78
    bsdf_dr.inputs["Metallic"].default_value = 0.22
    mats["door"] = door_mat

    soot_bore = bpy.data.materials.new("Mat_Add_Socket_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    mats["conc_L_match"] = _tint_mat_copy(mats["concrete"], "Mat_Add_ConcL_Match", (3.35, 3.05, 2.73))
    mats["iron_match"] = _tint_mat_copy(mats["iron"], "Mat_Add_Iron_Match", (0.67, 0.61, 0.57))
    mats["man_vessel"] = _tint_mat_copy(mats["pipe"], "Mat_Add_Manifold_Steel", (0.76, 0.78, 0.82))
    mats["socket_steel"] = _tint_mat_copy(mats["pipe"], "Mat_Add_Socket_Steel", (1.10, 1.18, 1.25))

    b = HeroSceneBuilder("bld_additive_refinery")

    # 1. Two-Tier Stepped Plinth & Front Vault Stair (Z=0.00..0.28, inside ±2.15 × ±2.15 m)
    b.add_box("plinth_lo", (0.0, 0.0, 0.06), (4.04, 3.24, 0.12), mats["concrete"], bevel=0.008, uv_weight=2.4)
    b.add_box("plinth_hi", (0.0, 0.0, 0.20), (3.76, 2.96, 0.16), mats["concrete"], bevel=0.008, uv_weight=2.8)
    for si in range(4):
        sh = 0.07 * (4 - si)
        sy_pos = -1.48 - 0.04 * (si + 0.5)
        b.add_box(f"f_step_{si}", (-0.78, sy_pos, sh * 0.5), (0.60, 0.044, sh), mats["concrete"], bevel=0.0, uv_weight=0.14)
    for tag, sx in (("L", -1.11), ("R", -0.45)):
        _add_buttress(b, f"f_scurb_{tag}", (sx, -1.48, 0.0), (0.0, -1.0, 0.0), 0.07, 0.16, 0.02, 0.28, mats["concrete"], uv_w=0.08)

    # 2. Left Wing: Brutalist Concrete Blending Bunker (X=-1.60..+0.02, Y=-1.16..+1.16, Z=0.28..2.26)
    b.add_box("bunker_core", (-0.79, 0.0, 1.24), (1.62, 2.32, 1.92), mats["concrete"], bevel=0.010, uv_weight=4.2)
    b.add_box("bunker_roof", (-0.79, 0.0, 2.16), (1.52, 2.22, 0.04), mats["concrete"], bevel=0.0, uv_weight=2.2)
    b.add_box("bpar_F", (-0.79, -1.11, 2.22), (1.64, 0.12, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    b.add_box("bpar_B", (-0.79,  1.11, 2.22), (1.64, 0.12, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    b.add_box("bpar_L", (-1.55, 0.0, 2.22), (0.12, 2.10, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    b.add_box("bpar_R", (-0.03, 0.0, 2.22), (0.12, 2.10, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.45)
    for tag, sy in (("F", -0.96), ("B", 0.96)):
        _add_buttress(b, f"bbut_L_{tag}", (-1.59, sy, 0.28), (-1.0, 0.0, 0.0), 0.22, 0.22, 0.04, 1.44, mats["concrete"], uv_w=0.42)
    # Rooftop safety handrail + armored vent cabinet + left roof ladder
    _add_railing(b, "bk_rl_F", (-1.54, -1.11, 2.26), (-0.06, -1.11, 2.26), 0.18, 4, mats["iron"])
    _add_railing(b, "bk_rl_B", (-1.54,  1.11, 2.26), (-0.06,  1.11, 2.26), 0.18, 4, mats["iron"])
    _add_railing(b, "bk_rl_L", (-1.54, -1.11, 2.26), (-1.54,  1.11, 2.26), 0.18, 5, mats["iron"])
    b.add_box("bk_vent", (-1.30, 0.42, 2.30), (0.34, 0.36, 0.24), mats["iron"], bevel=0.0, uv_weight=0.45)
    _add_simple_ladder(b, "bk_lad_L", (-1.66, 0.62, 0.28), 2.44, 0.20, "X", mats["iron"])

    # Bunker Front (-Y): blast vault door w/ spin-wheel latch, amber lamp, 4 clerestory bays
    b.add_box("vdoor_fr", (-0.78, -1.175, 0.66), (0.68, 0.05, 0.78), mats["iron"], bevel=0.0, uv_weight=0.65)
    b.add_box("vdoor_leaf", (-0.78, -1.190, 0.65), (0.58, 0.032, 0.72), mats["door"], bevel=0.0, uv_weight=2.8)
    b.add_spoked_handwheel("vdoor_wheel", (-0.78, -1.216, 0.65), radius=0.115, axis="Y", mat_wheel=mats["iron"], mat_stem=mats["column"], spokes=6, uv_weight=0.22)
    b.add_box("vdoor_lamp", (-0.78, -1.195, 1.09), (0.18, 0.032, 0.052), mats["win_warm"], bevel=0.0, uv_weight=0.14)
    for wi, wx in enumerate((-1.34, -0.97, -0.60, -0.23)):
        mat_f = mats["win_warm"] if wi in (0, 1) else mats["dark_glass"]
        _add_clerestory_y(b, f"wf_cl_{wi}", wx, -1.16, -1.0, 0.31, 1.74, 1.92, mats["iron"], mat_f)
        mat_b = mats["win_warm"] if wi == 1 else mats["dark_glass"]
        _add_clerestory_y(b, f"wb_cl_{wi}", wx,  1.16,  1.0, 0.31, 1.74, 1.92, mats["iron"], mat_b)
    # Left (-X) narrow recessed clerestory slot w/ crisp non-overlapping frame bars
    b.add_box("wl_cl_sill", (-1.612, -0.56, 1.730), (0.044, 0.70, 0.022), mats["iron"], bevel=0.0, uv_weight=0.04)
    b.add_box("wl_cl_hd", (-1.612, -0.56, 1.930), (0.044, 0.70, 0.022), mats["iron"], bevel=0.0, uv_weight=0.04)
    b.add_box("wl_cl_jL", (-1.612, -0.895, 1.83), (0.040, 0.026, 0.18), mats["iron"], bevel=0.0, uv_weight=0.03)
    b.add_box("wl_cl_jR", (-1.612, -0.225, 1.83), (0.040, 0.026, 0.18), mats["iron"], bevel=0.0, uv_weight=0.03)
    b.add_box("wl_cl_mid", (-1.612, -0.56, 1.83), (0.040, 0.024, 0.18), mats["iron"], bevel=0.0, uv_weight=0.03)
    b.add_box("wl_cl_w", (-1.602, -0.725, 1.83), (0.016, 0.31, 0.175), mats["win_warm"], bevel=0.0, uv_weight=0.24)
    b.add_box("wl_cl_d", (-1.602, -0.395, 1.83), (0.016, 0.31, 0.175), mats["dark_glass"], bevel=0.0, uv_weight=0.24)
    # Back (+Y) electrical cabinet & L-shaped exterior feed pipe
    b.add_box("bk_ecab", (-1.30, 1.24, 0.58), (0.34, 0.18, 0.60), mats["column"], bevel=0.0, uv_weight=0.72)
    b.add_swept_pipe(
        "bk_wall_pipe",
        [(-1.12, 1.22, 0.78), (-0.42, 1.22, 0.78), (-0.42, 1.22, 1.22), (-0.42, 1.14, 1.22)],
        radius=0.042, segs=8, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.06, flanges=True, uv_weight=0.35,
    )

    # 2b. Left Wing (-X) Integrated Y=0.880m Concrete Bulkhead & 12-Bolt Pipe Socket (X=-2.060m)
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    b.add_box("man_housing_L", (-1.72, 0.0, 0.935), (0.28, 0.56, 0.58), mats["conc_L_match"], bevel=0.009, uv_weight=2.1)
    b.add_box("man_cap_L", (-1.735, 0.0, 1.2375), (0.31, 0.60, 0.045), mats["conc_L_match"], bevel=0.006, uv_weight=0.70)
    _add_buttress(b, "man_base_L", (-1.60, 0.0, 0.28), (-1.0, 0.0, 0.0), 0.36, 0.28, 0.36, 0.370, mats["conc_L_match"], uv_w=0.90)
    b.add_box("man_plate_L", (-1.875, 0.0, 0.880), (0.036, 0.50, 0.50), mats["iron_match"], bevel=0.005, uv_weight=0.95)
    bm_mlb = bmesh.new()
    for by_b, bz_b in ((-0.195, -0.195), (0.0, -0.195), (0.195, -0.195), (-0.195, 0.0), (0.195, 0.0), (-0.195, 0.195), (0.0, 0.195), (0.195, 0.195)):
        bmesh.ops.create_cone(
            bm_mlb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.022, matrix=Matrix.Translation((-1.897, by_b, 0.880 + bz_b)) @ rot_y,
        )
    b._finish_bm("man_plate_bolts_L", bm_mlb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    _add_saddle_cradle_x(b, "man_saddle_L", -1.925, 0.880, 0.205, mats["iron_match"], half_t=0.048)
    b.add_box("man_splate_L", (-1.925, 0.0, 0.662), (0.11, 0.34, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.45)
    b.add_standard_pipe_socket(
        "pipe_socket_L", (-1.780, 0.00, 0.880), (-1.0, 0.0, 0.0), 0.280,
        mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
    )
    b.add_cylinder(
        "bore_plug_L", (-2.032, 0.0, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
        rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
    )

    # 3. Right Wing: Elevated Steel Pipe-Rack Platform & Twin Distillation Columns (Z=0.28..4.08)
    b.add_box("plat_deck", (0.90, 0.0, 1.24), (1.76, 1.92, 0.04), mats["iron"], bevel=0.0, uv_weight=1.8)
    for lx in (0.08, 0.88, 1.66):
        for ly in (-0.88, 0.88):
            b.add_box(f"pleg_{lx:.2f}_{ly:+.2f}", (lx, ly, 0.75), (0.056, 0.056, 0.94), mats["iron"], bevel=0.0, uv_weight=0.10)
    # Split outer right pipe bay so Y=0.00 pipe socket clears X-bracing & col_lad_R
    for ptag, py in (("F", -0.215), ("B", 0.215)):
        b.add_box(f"tleg_ped_R_{ptag}", (1.66, py, 0.75), (0.048, 0.048, 0.94), mats["iron_match"], bevel=0.0, uv_weight=0.12)
        b.add_box(f"tleg_ped_R_o{ptag}", (1.82, py, 0.46), (0.048, 0.048, 0.36), mats["iron_match"], bevel=0.0, uv_weight=0.08)
    b.add_box("man_beam_R", (1.79, 0.0, 0.640), (0.20, 0.48, 0.070), mats["iron_match"], bevel=0.004, uv_weight=0.24)
    _add_x_scaffold_bay(b, "pxb_R_ped", (1.82, -0.215), (1.82, 0.215), 0.30, 0.60, mats["iron_match"])
    _add_x_scaffold_bay(b, "pxb_R0_F", (1.66, -0.88), (1.66, -0.215), 0.30, 1.22, mats["iron"])
    _add_x_scaffold_bay(b, "pxb_R0_B", (1.66,  0.215), (1.66,  0.88), 0.30, 1.22, mats["iron"])
    _add_x_scaffold_bay(b, "pxb_F0", (0.08, -0.88), (0.88, -0.88), 0.30, 1.22, mats["iron"])
    _add_x_scaffold_bay(b, "pxb_F1", (0.88, -0.88), (1.66, -0.88), 0.30, 1.22, mats["iron"])
    _add_x_scaffold_bay(b, "pxb_B0", (0.08,  0.88), (0.88,  0.88), 0.30, 1.22, mats["iron"])
    _add_x_scaffold_bay(b, "pxb_B1", (0.88,  0.88), (1.66,  0.88), 0.30, 1.22, mats["iron"])
    _add_railing(b, "prl_F", (0.04, -0.94, 1.26), (1.76, -0.94, 1.26), 0.20, 5, mats["iron"])
    _add_railing(b, "prl_B", (0.04,  0.94, 1.26), (1.76,  0.94, 1.26), 0.20, 5, mats["iron"])
    _add_railing(b, "prl_R", (1.76, -0.94, 1.26), (1.76,  0.94, 1.26), 0.20, 5, mats["iron"])

    _add_distillation_column(b, "col_L", 0.48, 0.0, mats)
    _add_distillation_column(b, "col_R", 1.28, 0.0, mats)
    # Catwalk connector plates dropped 4 mm below circular walkway rings (zero coplanar Z-fighting!)
    b.add_box("cat_lo", (0.88, 0.0, 2.064), (0.28, 0.34, 0.026), mats["iron"], bevel=0.0, uv_weight=0.14)
    b.add_box("cat_hi", (0.88, 0.0, 3.204), (0.28, 0.34, 0.026), mats["iron"], bevel=0.0, uv_weight=0.14)
    _add_simple_ladder(b, "col_lad_R", (1.70, -0.34, 0.28), 2.12, 0.17, "X", mats["iron"])
    _add_simple_ladder(b, "col_lad_hi", (1.70, 0.34, 2.10), 3.26, 0.20, "X", mats["iron"])

    # Right Wing (+X) Lower Blending Header & Standardized Y=0.880m Discharge Socket (X=+2.060m)
    b.add_swept_pipe(
        "col_header_pipe",
        [(0.00, 0.0, 0.880), (0.48, 0.0, 0.880), (1.28, 0.0, 0.880)],
        radius=0.105, segs=12, mat=mats["man_vessel"], flange_mat=mats["iron_match"], bend_radius=0.05, flanges=True, uv_weight=0.85,
    )
    b.add_box("man_box_R", (1.58, 0.0, 0.880), (0.26, 0.42, 0.42), mats["man_vessel"], bevel=0.006, uv_weight=1.3)
    b.add_box("man_plate_R", (1.715, 0.0, 0.880), (0.036, 0.44, 0.44), mats["iron_match"], bevel=0.004, uv_weight=0.95)
    bm_mrb = bmesh.new()
    for by_b, bz_b in ((-0.175, -0.175), (0.0, -0.175), (0.175, -0.175), (-0.175, 0.0), (0.175, 0.0), (-0.175, 0.175), (0.0, 0.175), (0.175, 0.175)):
        bmesh.ops.create_cone(
            bm_mrb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.022, matrix=Matrix.Translation((1.737, by_b, 0.880 + bz_b)) @ rot_y,
        )
    b._finish_bm("man_plate_bolts_R", bm_mrb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    _add_saddle_cradle_x(b, "man_saddle_R", 1.840, 0.880, 0.205, mats["iron_match"], half_t=0.048)
    b.add_standard_pipe_socket(
        "pipe_socket_R", (1.710, 0.00, 0.880), (1.0, 0.0, 0.0), 0.350,
        mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
    )
    b.add_cylinder(
        "bore_plug_R", (2.032, 0.0, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
        rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
    )

    # Lower intake/outlet flanged pipes from columns to platform/bunker
    for tag, cx in (("L", 0.48), ("R", 1.28)):
        b.add_swept_pipe(
            f"{tag}_lo_pipe",
            [(cx, -0.28, 0.62), (cx, -0.58, 0.62), (cx, -0.58, 1.24)],
            radius=0.056, segs=8, mat=mats["column"], flange_mat=mats["iron"], bend_radius=0.08, flanges=True, uv_weight=0.45,
        )

    # Thick Overhead Flanged Main Transfer Pipe + valve handwheel + secondary feed pipe
    b.add_swept_pipe(
        "main_xfer_pipe",
        [(-0.92, 0.0, 2.16), (-0.92, 0.0, 2.84), (0.48, 0.0, 2.84), (1.28, 0.0, 2.84)],
        radius=0.082, segs=10, mat=mats["column"], flange_mat=mats["iron"], bend_radius=0.12, flanges=True, uv_weight=1.4,
    )
    b.add_spoked_handwheel("xfer_wh", (-0.36, 0.0, 2.98), radius=0.085, axis="Z", mat_wheel=mats["iron"], mat_stem=mats["column"], spokes=5, uv_weight=0.16)
    b.add_cyl_between("xfer_stem", (-0.36, 0.0, 2.92), (-0.36, 0.0, 2.98), 0.016, 0.016, 6, mats["iron"], uv_weight=0.04)
    b.add_swept_pipe(
        "sec_feed_pipe",
        [(-0.56, -0.24, 2.16), (-0.56, -0.24, 2.60), (0.28, -0.24, 2.60)],
        radius=0.044, segs=8, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.07, flanges=True, uv_weight=0.42,
    )

    # 4. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts
    sn = mats["snow"]
    _add_step_snow_drift(b, "snow_bk_F", (-1.48, -1.04, 2.18), (-0.12, -1.04, 2.18), (0, 1, 0), 0.16, 0.038, 0.4, sn)
    _add_step_snow_drift(b, "snow_bk_B", (-1.48,  1.04, 2.18), (-0.12,  1.04, 2.18), (0, -1, 0), 0.16, 0.038, 1.3, sn)
    _add_step_snow_drift(b, "snow_pl_FR", (0.10, -1.38, 0.28), (1.76, -1.38, 0.28), (0, 1, 0), 0.16, 0.038, 0.8, sn)
    _add_step_snow_drift(b, "snow_pl_B", (-1.68, 1.38, 0.28), (1.76, 1.38, 0.28), (0, -1, 0), 0.16, 0.038, 1.7, sn)
    _add_step_snow_drift(b, "snow_pl_FL", (-1.78, -1.38, 0.28), (-1.18, -1.38, 0.28), (0, 1, 0), 0.12, 0.036, 2.2, sn, n_len=6, n_prof=5)

    out_glb = b.finalize_and_bake(
        stem="bld_additive_refinery",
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
    build_hero_additive_refinery()
