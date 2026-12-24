#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #18: Technical School (`bld_tech_school`).

Matches docs/concepts/assets/bld_tech_school_turnaround.jpg 1:1 with tight grounded plinth:
  - Stepped 3-bay brutalist poured-concrete technical academy (Z=0.00..2.29)
    * Central taller workshop/lecture spine (X=-0.92..+0.92, Y=-1.36..+1.36, Z=0.00..2.29)
    * Lower flanking left/right workshop wings (X=±0.92..±1.64, Y=-1.16..+1.16, Z=0.00..1.85)
    * Riveted dark-steel upper fascia bands with corner L-brackets & concrete parapet rims
    * Subtle sloped rear corner concrete buttress cheeks
  - Front (-Y): 4 wide concrete entrance steps w/ side curbs, recessed double-leaf timber/iron
    entry doors, 2 warm amber brass sconces, sloped iron-ribbed glazed entrance canopy awning
    on diagonal brackets, and tall tripartite upper front lecture window triad
  - Side wings (±X): 4 pilasters framing 3 tall multi-pane warm amber workshop windows per flank,
    plus 1 front return window per wing
  - Back (+Y): 3 tall warm workshop windows across central rear spine, 1 on rear-right wing,
    small iron utility/service box + pipe on rear-left wing base
  - Roof: 3 parallel sawtooth glazed clerestory skylight monitors across central spine,
    thick banded riveted iron boiler chimney stack w/ soot-black bore & twin curved side flue
    pipes on rear-left (-X,+Y) lower roof, and slender 4-legged X-braced brass/steel
    meteorological anemometer mast w/ 3 spinning wind-cups on front-right (+X,-Y) roof corner
  - Sculpted organic snow drifts tucked around plinths (clear of front steps), canopy, and roofs

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_tech_school.py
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
                         mat_iron, half_t: float = 0.032):
    """Curved lower semicircular saddle cradle hugging underside of horizontal pipe along X."""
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.40)


def _add_buttress(b: HeroSceneBuilder, name: str, base_center, out_dir, width: float,
                  bot_len: float, top_len: float, height: float, mat_conc, uv_w: float = 0.36):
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


def _add_tall_window_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, cz: float, sy: float,
                       w: float, h: float, mat_iron, mat_pane, n_v: int = 2, n_h: int = 3, uv_w: float = 0.42):
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.026, cz - h * 0.5 - 0.016), (w + 0.056, 0.056, 0.028), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_hd", (cx, wy + sy * 0.022, cz + h * 0.5 + 0.014), (w + 0.048, 0.048, 0.024), mat_iron, bevel=0.0, uv_weight=0.07)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.013, wy + sy * 0.022, cz), (0.024, 0.048, h), mat_iron, bevel=0.0, uv_weight=0.06)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.013, wy + sy * 0.022, cz), (0.024, 0.048, h), mat_iron, bevel=0.0, uv_weight=0.06)
    b.add_box(f"{name}_pane", (cx, wy + sy * 0.008, cz), (w - 0.004, 0.016, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    for vi in range(1, n_v + 1):
        mx = cx - w * 0.5 + w * (vi / float(n_v + 1))
        b.add_box(f"{name}_mv{vi}", (mx, wy + sy * 0.022, cz), (0.014, 0.018, h - 0.004), mat_iron, bevel=0.0, uv_weight=0.025)
    for hi in range(1, n_h + 1):
        mz = cz - h * 0.5 + h * (hi / float(n_h + 1))
        b.add_box(f"{name}_mh{hi}", (cx, wy + sy * 0.022, mz), (w - 0.004, 0.018, 0.014), mat_iron, bevel=0.0, uv_weight=0.025)


def _add_tall_window_x(b: HeroSceneBuilder, name: str, wx: float, cy: float, cz: float, sx: float,
                       w: float, h: float, mat_iron, mat_pane, n_v: int = 2, n_h: int = 3, uv_w: float = 0.42):
    b.add_box(f"{name}_sill", (wx + sx * 0.026, cy, cz - h * 0.5 - 0.016), (0.056, w + 0.056, 0.028), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_hd", (wx + sx * 0.022, cy, cz + h * 0.5 + 0.014), (0.048, w + 0.048, 0.024), mat_iron, bevel=0.0, uv_weight=0.07)
    b.add_box(f"{name}_jL", (wx + sx * 0.022, cy - w * 0.5 - 0.013, cz), (0.048, 0.024, h), mat_iron, bevel=0.0, uv_weight=0.06)
    b.add_box(f"{name}_jR", (wx + sx * 0.022, cy + w * 0.5 + 0.013, cz), (0.048, 0.024, h), mat_iron, bevel=0.0, uv_weight=0.06)
    b.add_box(f"{name}_pane", (wx + sx * 0.008, cy, cz), (0.016, w - 0.004, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    for vi in range(1, n_v + 1):
        my = cy - w * 0.5 + w * (vi / float(n_v + 1))
        b.add_box(f"{name}_mv{vi}", (wx + sx * 0.022, my, cz), (0.018, 0.014, h - 0.004), mat_iron, bevel=0.0, uv_weight=0.025)
    for hi in range(1, n_h + 1):
        mz = cz - h * 0.5 + h * (hi / float(n_h + 1))
        b.add_box(f"{name}_mh{hi}", (wx + sx * 0.022, cy, mz), (0.018, w - 0.004, 0.014), mat_iron, bevel=0.0, uv_weight=0.025)


def _add_sawtooth_monitor(b: HeroSceneBuilder, name: str, cy: float, z0: float,
                          width: float, depth: float, height: float, mat_conc, mat_steel, mat_iron, mat_glass):
    """Sawtooth clerestory monitor: steep front (-Y) glazed face, sloped rear (+Y) steel roof, triangular gables."""
    hw = width * 0.5
    hd = depth * 0.5
    y_ridge = cy - hd + 0.10
    p_front = (cy - hd, z0)
    p_ridge = (y_ridge, z0 + height)
    p_back = (cy + hd, z0)
    bm = bmesh.new()
    vl = [bm.verts.new((-hw, py, pz)) for py, pz in (p_front, p_ridge, p_back)]
    vr = [bm.verts.new((hw, py, pz)) for py, pz in (p_front, p_ridge, p_back)]
    bm.faces.new((vl[1], vl[2], vr[2], vr[1]))
    bm.faces.new((vl[2], vl[0], vr[0], vr[2]))
    bm.faces.new((vl[0], vl[1], vr[1], vr[0]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_steel, smooth_angle_deg=24.0, uv_weight=1.15)

    # Ridge cap
    b.add_box(f"{name}_rcap", (0.0, y_ridge, z0 + height + 0.012), (width + 0.04, 0.068, 0.024), mat_iron, bevel=0.0, uv_weight=0.14)
    # Triangular end gable concrete cheeks (match triangular prism exactly — zero rectangular box ears!)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        bm_g = bmesh.new()
        x0 = sx * hw
        x1 = sx * (hw + 0.036)
        gl = [bm_g.verts.new((x0, py, pz)) for py, pz in (p_front, p_ridge, p_back)]
        gr = [bm_g.verts.new((x1, py, pz)) for py, pz in (p_front, p_ridge, p_back)]
        bm_g.faces.new((gl[0], gl[1], gr[1], gr[0]))
        bm_g.faces.new((gl[1], gl[2], gr[2], gr[1]))
        bm_g.faces.new((gl[2], gl[0], gr[0], gr[2]))
        bm_g.faces.new(list(reversed(gl)))
        bm_g.faces.new(gr)
        bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
        b._finish_bm(f"{name}_gb_{tag}", bm_g, mat_conc, smooth_angle_deg=24.0, uv_weight=0.16)

    # Steep glazed front face (-Y): tilt -atan2(dy, dz) around X so normal points (-Y, +Z)!
    v_ang = -math.atan2(0.10, height)
    face_len = math.hypot(0.10, height)
    yc_g = cy - hd + 0.05 - 0.012
    zc_g = z0 + height * 0.5
    b.add_box(f"{name}_pane", (0.0, yc_g, zc_g), (width - 0.04, 0.016, face_len - 0.02), mat_glass, rot=(v_ang, 0.0, 0.0), bevel=0.0, uv_weight=0.52)
    for mi in range(7):
        mx = -hw + 0.03 + (width - 0.06) * (mi / 6.0)
        b.add_box(f"{name}_mul_{mi}", (mx, yc_g - 0.010, zc_g), (0.018, 0.022, face_len - 0.01), mat_iron, rot=(v_ang, 0.0, 0.0), bevel=0.0, uv_weight=0.03)


def _add_hollow_cyl(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float, z1: float,
                    r_out: float, r_in: float, segs: int, mat_out, mat_in, uv_out: float = 0.58, uv_in: float = 0.16):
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


def _add_anemometer_mast(b: HeroSceneBuilder, cx: float, cy: float, z0: float, mat_iron, mat_brass):
    """4-legged X-braced lattice meteorological anemometer mast with 3 spinning wind-cups."""
    b.add_box("anem_base", (cx, cy, z0 + 0.015), (0.28, 0.28, 0.030), mat_iron, bevel=0.0, uv_weight=0.08)
    tiers_z = [z0 + 0.03, z0 + 0.27, z0 + 0.51, z0 + 0.74]
    tiers_w = [0.105, 0.080, 0.056, 0.032]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for ci, (sx, sy) in enumerate(corners):
        p_bot = (cx + sx * tiers_w[0], cy + sy * tiers_w[0], tiers_z[0])
        p_top = (cx + sx * tiers_w[-1], cy + sy * tiers_w[-1], tiers_z[-1])
        b.add_cyl_between(f"anem_leg_{ci}", p_bot, p_top, 0.013, 0.010, 5, mat_brass, uv_weight=0.04)
    for ti in range(len(tiers_z) - 1):
        z_a, z_b = tiers_z[ti], tiers_z[ti + 1]
        w_a, w_b = tiers_w[ti], tiers_w[ti + 1]
        for ci in range(4):
            sx0, sy0 = corners[ci]
            sx1, sy1 = corners[(ci + 1) % 4]
            pa0 = (cx + sx0 * w_a, cy + sy0 * w_a, z_a)
            pa1 = (cx + sx1 * w_a, cy + sy1 * w_a, z_a)
            pb0 = (cx + sx0 * w_b, cy + sy0 * w_b, z_b)
            pb1 = (cx + sx1 * w_b, cy + sy1 * w_b, z_b)
            b.add_cyl_between(f"anem_h_{ti}_{ci}", pb0, pb1, 0.008, 0.008, 5, mat_iron, uv_weight=0.02)
            b.add_cyl_between(f"anem_x1_{ti}_{ci}", pa0, pb1, 0.007, 0.007, 5, mat_brass, uv_weight=0.02)
            b.add_cyl_between(f"anem_x2_{ti}_{ci}", pa1, pb0, 0.007, 0.007, 5, mat_brass, uv_weight=0.02)
    # Central spindle + top hub + 3 spoked arms + wind-cups
    z_hub = z0 + 1.00
    b.add_cyl_between("anem_spindle", (cx, cy, z0 + 0.72), (cx, cy, z_hub + 0.04), 0.016, 0.014, 8, mat_iron, uv_weight=0.04)
    b.add_cylinder("anem_hub", (cx, cy, z_hub), 0.030, 0.030, 0.044, 8, mat_brass, bevel=0.0, uv_weight=0.03)
    for k in range(3):
        ang = math.radians(30.0 + k * 120.0)
        ex, ey = cx + math.cos(ang) * 0.17, cy + math.sin(ang) * 0.17
        b.add_cyl_between(f"anem_arm_{k}", (cx, cy, z_hub), (ex, ey, z_hub), 0.009, 0.009, 5, mat_iron, uv_weight=0.02)
        # Hemisphere cup modeled as thick beveled disc oriented tangentially
        tx, ty = -math.sin(ang), math.cos(ang)
        b.add_cylinder(
            f"anem_cup_{k}", (ex, ey, z_hub), 0.044, 0.028, 0.040, 10, mat_brass,
            rot=(math.pi * 0.5, 0.0, math.atan2(ty, tx)), bevel=0.0, uv_weight=0.03,
        )


def build_hero_tech_school():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_tech_school_v2_")
    mats = create_bunker_materials(tmp_dir)

    mats["win_warm"] = _make_mat(
        "Mat_Tech_Win_Warm", (0.96, 0.66, 0.26), roughness=0.34, metallic=0.0,
        emit_color=(1.0, 0.56, 0.14), emit_strength=2.0,
    )
    mats["sky_glass"] = _make_mat(
        "Mat_Tech_Sky_Glass", (0.58, 0.54, 0.44), roughness=0.46, metallic=0.10,
        emit_color=(0.85, 0.55, 0.22), emit_strength=0.48,
    )
    mats["lamp_warm"] = _make_mat(
        "Mat_Tech_Lamp_Warm", (1.0, 0.72, 0.30), roughness=0.25, metallic=0.0,
        emit_color=(1.0, 0.58, 0.16), emit_strength=2.8,
    )
    mats["brass"] = _make_mat("Mat_Tech_Brass", (0.56, 0.42, 0.20), roughness=0.58, metallic=0.32)
    mats["door_wood"] = _make_mat("Mat_Tech_Door_Wood", (0.22, 0.17, 0.12), roughness=0.78, metallic=0.15)
    mats["dark_bore"] = _make_mat("Mat_Tech_Dark_Bore", (0.03, 0.035, 0.04), roughness=0.95, metallic=0.02)
    soot_bore = _make_mat("Mat_Tech_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)

    b = HeroSceneBuilder("bld_tech_school")
    conc = mats["concrete"]
    steel = mats["steel"]
    iron = mats["iron"]
    pipe = mats["pipe"]
    snow = mats["snow"]
    ww = mats["win_warm"]
    mats["conc_match"] = _tint_mat_copy(conc, "Mat_Tech_Conc_Match", (2.87, 2.59, 2.22))
    mats["conc_base_match"] = _tint_mat_copy(conc, "Mat_Tech_ConcBase_Match", (3.15, 2.80, 2.40))
    mats["iron_match"] = _tint_mat_copy(iron, "Mat_Tech_Iron_Match", (1.02, 1.02, 1.00))
    mats["socket_steel"] = _tint_mat_copy(pipe, "Mat_Tech_Socket_Steel", (1.10, 1.18, 1.25))

    # =====================================================================
    # 1. TIGHT STEPPED CONCRETE FOUNDATION PLINTH (staggered -20mm in Z)
    # =====================================================================
    b.add_box("plinth_c", (0.0, 0.0, 0.080), (1.96, 2.86, 0.160), conc, bevel=0.008, uv_weight=2.1)
    b.add_box("plinth_w", (0.0, 0.0, 0.070), (3.44, 2.46, 0.140), conc, bevel=0.008, uv_weight=2.4)

    # =====================================================================
    # 2. CENTRAL TALLER WORKSHOP SPINE (X=-0.92..+0.92, Y=-1.36..+1.36, Z=0..2.29)
    # =====================================================================
    b.add_box("spine_core", (0.0, 0.0, 1.010), (1.84, 2.72, 2.020), conc, bevel=0.010, uv_weight=3.9)
    b.add_box("spine_fascia", (0.0, 0.0, 2.110), (1.90, 2.78, 0.180), steel, bevel=0.006, uv_weight=2.8)
    # Parapet rim + staggered recessed deck (Z=2.222)
    b.add_box("spine_rdeck", (0.0, 0.0, 2.212), (1.72, 2.58, 0.020), conc, bevel=0.0, uv_weight=1.9)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_box(f"sp_par_{tag}", (0.0, sy * 1.33, 2.255), (1.88, 0.10, 0.090), conc, bevel=0.005, uv_weight=0.65)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"sp_par_{tag}", (sx * 0.89, 0.0, 2.252), (0.10, 2.56, 0.084), conc, bevel=0.005, uv_weight=0.75)
        for sy_tag, sy in (("F", -1.0), ("B", 1.0)):
            b.add_box(f"sp_brk_{tag}_{sy_tag}", (sx * 0.94, sy * 1.38, 2.11), (0.08, 0.08, 0.21), iron, bevel=0.0, uv_weight=0.06)

    # =====================================================================
    # 3. FLANKING LOWER WORKSHOP WINGS (X=±0.92..±1.64, Y=-1.16..+1.16, Z=0..1.85)
    # =====================================================================
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        cx = sx * 1.28
        b.add_box(f"wing_core_{tag}", (cx, 0.0, 0.830), (0.72, 2.32, 1.660), conc, bevel=0.010, uv_weight=2.8)
        b.add_box(f"wing_fascia_{tag}", (cx, 0.0, 1.720), (0.76, 2.36, 0.120), steel, bevel=0.005, uv_weight=1.4)
        b.add_box(f"wing_rdeck_{tag}", (cx, 0.0, 1.786), (0.60, 2.18, 0.016), conc, bevel=0.0, uv_weight=1.1)
        b.add_box(f"wg_par_O_{tag}", (sx * 1.61, 0.0, 1.822), (0.08, 2.32, 0.072), conc, bevel=0.004, uv_weight=0.45)
        for sy_tag, sy in (("F", -1.0), ("B", 1.0)):
            b.add_box(f"wg_par_{sy_tag}_{tag}", (cx, sy * 1.12, 1.818), (0.64, 0.08, 0.064), conc, bevel=0.004, uv_weight=0.28)
            b.add_box(f"wg_brk_{tag}_{sy_tag}", (sx * 1.64, sy * 1.17, 1.72), (0.07, 0.07, 0.14), iron, bevel=0.0, uv_weight=0.05)
        # Subtle sloped rear corner concrete buttress cheek
        _add_buttress(b, f"wg_but_{tag}", (sx * 1.56, 1.15, 0.0), (0.0, 1.0, 0.0), 0.14, 0.16, 0.02, 1.62, conc, uv_w=0.22)

        # Outer flank pilasters (4 pilasters framing 3 tall warm multi-pane workshop windows)
        for py in (-1.08, -0.36, 0.36, 1.08):
            b.add_box(f"pil_{tag}_{py:+.2f}", (sx * 1.66, py, 0.89), (0.085, 0.11, 1.50), conc, bevel=0.005, uv_weight=0.28)
        for wy in (-0.72, 0.72):
            _add_tall_window_x(b, f"ws_{tag}_{wy:+.2f}", sx * 1.642, wy, 0.88, sx, 0.44, 1.04, iron, ww, n_v=2, n_h=3)

        # Symmetric center-bay cast-concrete bulkhead & Y=0.880m pipe socket
        # (X_mating = ±1.870m, bolts ±1.882m, strictly inside original bbox)
        b.add_box(f"man_housing_{tag}", (sx * 1.635, 0.0, 1.040), (0.150, 0.560, 0.800), mats["conc_match"], bevel=0.007, uv_weight=1.9)
        b.add_box(f"man_cap_{tag}", (sx * 1.645, 0.0, 1.460), (0.175, 0.600, 0.044), mats["conc_match"], bevel=0.005, uv_weight=0.65)
        b.add_box(f"man_vent_fr_{tag}", (sx * 1.714, 0.0, 1.280), (0.024, 0.420, 0.190), mats["iron_match"], bevel=0.0, uv_weight=0.14)
        b.add_box(f"man_vent_bg_{tag}", (sx * 1.710, 0.0, 1.280), (0.014, 0.370, 0.145), soot_bore, bevel=0.0, uv_weight=0.06)
        for li in range(3):
            lz = 1.235 + li * 0.045
            b.add_box(f"man_vent_sl_{tag}_{li}", (sx * 1.724, 0.0, lz), (0.016, 0.370, 0.014), mats["socket_steel"], bevel=0.0, uv_weight=0.04)
        b.add_box(f"man_base_{tag}", (sx * 1.685, 0.0, 0.3275), (0.240, 0.480, 0.655), mats["conc_base_match"], bevel=0.006, uv_weight=1.2)
        b.add_box(f"man_plate_{tag}", (sx * 1.720, 0.0, 0.880), (0.032, 0.480, 0.480), mats["iron_match"], bevel=0.004, uv_weight=0.90)
        bm_mb = bmesh.new()
        bolt_rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
        for by, bz in ((-0.185, -0.185), (0.0, -0.185), (0.185, -0.185), (-0.185, 0.0), (0.185, 0.0), (-0.185, 0.185), (0.0, 0.185), (0.185, 0.185)):
            bmesh.ops.create_cone(
                bm_mb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                depth=0.020, matrix=Matrix.Translation((sx * 1.738, by, 0.880 + bz)) @ bolt_rot,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
        _add_saddle_cradle_x(b, f"man_saddle_{tag}", sx * 1.766, 0.880, 0.205, mats["iron_match"], half_t=0.032)
        b.add_box(f"man_splate_{tag}", (sx * 1.766, 0.0, 0.660), (0.072, 0.340, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.38)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", Vector((sx * 1.600, 0.0, 0.880)), Vector((sx, 0.0, 0.0)), 0.270,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", (sx * 1.842, 0.0, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )

        # Front return window on wing
        _add_tall_window_y(b, f"wf_wg_{tag}", cx, -1.162, 0.88, -1.0, 0.38, 1.04, iron, ww, n_v=2, n_h=3)

    # Back (+Y) windows & utility box
    for px in (-0.86, -0.28, 0.28, 0.86):
        b.add_box(f"pil_B_{px:+.2f}", (px, 1.38, 0.99), (0.11, 0.085, 1.80), conc, bevel=0.005, uv_weight=0.30)
    for wx in (-0.57, 0.0, 0.57):
        _add_tall_window_y(b, f"wb_sp_{wx:+.2f}", wx, 1.362, 0.88, 1.0, 0.39, 1.04, iron, ww, n_v=2, n_h=3)
    # Rear-right wing window (+X,+Y)
    _add_tall_window_y(b, "wb_wg_R", 1.28, 1.162, 0.88, 1.0, 0.38, 1.04, iron, ww, n_v=2, n_h=3)
    # Rear-left wing utility/service box + vertical conduit (-X,+Y)
    b.add_box("b_util_fr", (-1.28, 1.18, 0.48), (0.34, 0.055, 0.62), iron, bevel=0.0, uv_weight=0.14)
    b.add_box("b_util_door", (-1.28, 1.202, 0.48), (0.26, 0.024, 0.54), steel, bevel=0.003, uv_weight=0.18)
    b.add_swept_pipe(
        "b_util_pipe",
        [(-1.49, 1.19, 0.14), (-1.49, 1.19, 1.56), (-1.36, 1.19, 1.56)],
        radius=0.028, segs=8, mat=pipe, flange_mat=iron, bend_radius=0.05, flanges=True, uv_weight=0.14,
    )

    # =====================================================================
    # 4. FRONT (-Y) GRAND ENTRANCE, SLOPED CANOPY & UPPER WINDOW TRIAD
    # =====================================================================
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"fr_pier_{tag}", (sx * 0.84, -1.39, 1.01), (0.18, 0.12, 2.02), conc, bevel=0.007, uv_weight=0.58)
        b.add_box(f"fr_curb_{tag}", (sx * 0.60, -1.52, 0.12), (0.08, 0.36, 0.24), conc, bevel=0.004, uv_weight=0.14)
    # 4 wide concrete entrance steps (Y=-1.68..-1.36, Z=0.00..0.22, bevel=0.0)
    for si in range(4):
        sh = 0.055 * (4 - si)
        sy = -1.36 - 0.080 * (si + 0.5)
        b.add_box(f"fr_step_{si}", (0.0, sy, sh * 0.5), (1.12, 0.084, sh), conc, bevel=0.0, uv_weight=0.22)
    # Recessed double-leaf dark timber/iron entry doors + warm amber brass sconces
    b.add_box("fr_door_rec", (0.0, -1.362, 0.58), (0.86, 0.04, 0.78), iron, bevel=0.0, uv_weight=0.32)
    b.add_box("fr_door_L", (-0.175, -1.376, 0.55), (0.32, 0.024, 0.66), mats["door_wood"], bevel=0.0, uv_weight=0.22)
    b.add_box("fr_door_R", (0.175, -1.376, 0.55), (0.32, 0.024, 0.66), mats["door_wood"], bevel=0.0, uv_weight=0.22)
    b.add_box("fr_door_tr", (0.0, -1.376, 0.92), (0.68, 0.022, 0.09), ww, bevel=0.0, uv_weight=0.09)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"fr_sc_fr_{tag}", (sx * 0.48, -1.39, 0.70), (0.048, 0.048, 0.090), mats["brass"], bevel=0.0, uv_weight=0.03)
        b.add_box(f"fr_sc_gl_{tag}", (sx * 0.48, -1.412, 0.70), (0.032, 0.028, 0.064), mats["lamp_warm"], bevel=0.0, uv_weight=0.03)

    # Sloped iron-ribbed glazed entrance canopy awning tilted DOWN toward -Y (+0.22 rad around X!)
    b.add_box("canopy_slab", (0.0, -1.55, 1.055), (1.18, 0.40, 0.034), iron, rot=(0.22, 0.0, 0.0), bevel=0.0, uv_weight=0.68)
    b.add_box("canopy_gl", (0.0, -1.55, 1.076), (1.06, 0.32, 0.016), mats["sky_glass"], rot=(0.22, 0.0, 0.0), bevel=0.0, uv_weight=0.45)
    for ri in range(5):
        rx = -0.50 + ri * 0.25
        b.add_box(f"canopy_rib_{ri}", (rx, -1.55, 1.084), (0.022, 0.38, 0.026), iron, rot=(0.22, 0.0, 0.0), bevel=0.0, uv_weight=0.04)
    b.add_box("canopy_lip", (0.0, -1.745, 1.012), (1.20, 0.028, 0.046), mats["brass"], bevel=0.0, uv_weight=0.10)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_cyl_between(f"can_br_{tag}", (sx * 0.54, -1.36, 0.80), (sx * 0.54, -1.70, 1.01), 0.018, 0.016, 6, iron, uv_weight=0.05)

    # Upper Front Tripartite Lecture Window Triad (Z=1.28..1.90)
    _add_tall_window_y(b, "fr_tri_C", 0.0, -1.362, 1.58, -1.0, 0.48, 0.58, iron, ww, n_v=2, n_h=2)
    _add_tall_window_y(b, "fr_tri_L", -0.48, -1.362, 1.58, -1.0, 0.22, 0.58, iron, ww, n_v=0, n_h=2)
    _add_tall_window_y(b, "fr_tri_R", 0.48, -1.362, 1.58, -1.0, 0.22, 0.58, iron, ww, n_v=0, n_h=2)

    # =====================================================================
    # 5. ROOF: 3 SAWTOOTH SKYLIGHTS, REAR-LEFT CHIMNEY & ANEMOMETER MAST
    # =====================================================================
    for si, sy_m in enumerate((-0.64, 0.02, 0.68)):
        _add_sawtooth_monitor(b, f"saw_{si}", sy_m, 2.222, 1.54, 0.56, 0.42, conc, steel, iron, mats["sky_glass"])

    # Rear-left (-X,+Y) banded riveted iron boiler chimney stack + twin curved flue pipes
    cx_s, cy_s = -1.28, 0.56
    b.add_box("chim_plinth", (cx_s, cy_s, 1.90), (0.44, 0.44, 0.24), steel, bevel=0.006, uv_weight=0.45)
    b.add_box("chim_pcap", (cx_s, cy_s, 2.03), (0.48, 0.48, 0.036), iron, bevel=0.0, uv_weight=0.22)
    _add_hollow_cyl(b, "chim_tube", cx_s, cy_s, 2.048, 3.040, 0.145, 0.112, 16, iron, mats["dark_bore"], uv_out=0.68, uv_in=0.16)
    for bz in (2.34, 2.72):
        b.add_cylinder(f"chim_band_{bz:.2f}", (cx_s, cy_s, bz), 0.156, 0.156, 0.036, 16, steel, bevel=0.0, uv_weight=0.09)
    _add_hollow_cyl(b, "chim_crown", cx_s, cy_s, 2.980, 3.070, 0.168, 0.114, 16, steel, mats["dark_bore"], uv_out=0.16, uv_in=0.04)

    for pi, py_f in enumerate((0.08, 0.28)):
        b.add_swept_pipe(
            f"flue_pipe_{pi}",
            [(-0.90, py_f, 2.02), (-1.16, py_f, 2.02), (-1.16, py_f, 1.78)],
            radius=0.046, segs=10, mat=pipe, flange_mat=iron, bend_radius=0.075, flanges=True, uv_weight=0.22,
        )

    # Front-right (+X,-Y) slender 4-legged X-braced brass/steel anemometer mast w/ 3 wind cups
    _add_anemometer_mast(b, 0.56, -1.04, 2.222, iron, mats["brass"])

    # =====================================================================
    # 6. SCULPTED ORGANIC SNOW DRIFTS (clear of front steps!)
    # =====================================================================
    _add_step_snow_drift(b, "snow_pl_wFL", (-1.66, -1.24, 0.002), (-1.00, -1.24, 0.002), (0, -1, 0), 0.16, 0.056, 0.4, snow, 6, 5)
    _add_step_snow_drift(b, "snow_pl_wFR", (1.00, -1.24, 0.002), (1.66, -1.24, 0.002), (0, -1, 0), 0.16, 0.056, 1.2, snow, 6, 5)
    _add_step_snow_drift(b, "snow_pl_LF", (-1.73, -1.16, 0.002), (-1.73, -0.30, 0.002), (-1, 0, 0), 0.16, 0.058, 1.9, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_LB", (-1.73,  0.30, 0.002), (-1.73,  1.16, 0.002), (-1, 0, 0), 0.16, 0.058, 2.3, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_RF", ( 1.73, -1.16, 0.002), ( 1.73, -0.30, 0.002), ( 1, 0, 0), 0.16, 0.058, 2.5, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_RB", ( 1.73,  0.30, 0.002), ( 1.73,  1.16, 0.002), ( 1, 0, 0), 0.16, 0.058, 2.9, snow, 5, 5)
    # Rear snow drift tucked tightly flush to plinth_c back face (Y=+1.430, zero floating gap!)
    _add_step_snow_drift(b, "snow_pl_B", (-0.96, 1.430, 0.002), (0.96, 1.430, 0.002), (0, 1, 0), 0.16, 0.056, 0.8, snow, 8, 5)
    _add_step_snow_drift(b, "snow_pl_wBL", (-1.66, 1.230, 0.002), (-1.00, 1.230, 0.002), (0, 1, 0), 0.14, 0.052, 1.4, snow, 6, 5)
    _add_step_snow_drift(b, "snow_pl_wBR", (1.00, 1.230, 0.002), (1.66, 1.230, 0.002), (0, 1, 0), 0.14, 0.052, 2.0, snow, 6, 5)
    # Wing & spine roof parapet corner drifts
    _add_step_snow_drift(b, "snow_wg_L", (-1.56, -1.04, 1.795), (-1.00, -1.04, 1.795), (0, 1, 0), 0.16, 0.036, 0.6, snow, 6, 5)
    _add_step_snow_drift(b, "snow_wg_R", (1.00, -1.04, 1.795), (1.56, -1.04, 1.795), (0, 1, 0), 0.16, 0.036, 1.5, snow, 6, 5)
    _add_step_snow_drift(b, "snow_sp_F", (-0.80, -1.27, 2.224), (0.34, -1.27, 2.224), (0, 1, 0), 0.16, 0.038, 1.1, snow, 7, 5)
    _add_step_snow_drift(b, "snow_sp_B", (-0.80, 1.27, 2.224), (0.80, 1.27, 2.224), (0, -1, 0), 0.16, 0.038, 2.3, snow, 7, 5)

    out_glb = b.finalize_and_bake(
        stem="bld_tech_school",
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
    build_hero_tech_school()
