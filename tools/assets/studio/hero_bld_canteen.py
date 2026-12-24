#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #11: District Canteen (`bld_canteen`).

Matches docs/concepts/assets/bld_canteen_turnaround.jpg 1:1 with pass-1 sculpted snow drifts:
  - Battered brutalist concrete mess hall (Z=0.00..1.94), grounded at Z=0.000
      * Ground base curb (3.52 × 3.20 × 0.12), core hall (3.36 × 3.04 × 1.54)
      * Riveted dark-steel upper fascia band (Z=1.66..1.88) + cornice rim (Z=1.88..1.94)
      * 4 sweeping sloped battered outer corner buttresses + rhythmic pilasters (5 F/B bays, 3 side bays)
  - Front (-Y): 4 entry steps w/ curbs & handrails, riveted double doors, overhead lamp, cantilevered
    canopy w/ 2 diagonal braces, 5 warm clerestory ribbon windows & 4 large lower dining windows
  - Right (+X): 2 front/mid clerestory windows, wall-mounted steel coal/ash hopper w/ shed roof,
    pyramidal chute & coal pile, exterior flanged steam pipes w/ 2 handwheels, 3 crates, 2 barrels & ladder
  - Left (-X): 2 front/mid clerestory windows, recessed iron service panel & twin vertical conduits
  - Back (+Y): loading dock platform w/ right steps, 2 steel service doors (double + shutter),
    exterior flanged steam pipes w/ 2 handwheels, barrel & crate
  - Roof (Z=1.88..2.74): central sloped glazed skylight monitor w/ dark iron hip grid, thick tapered
    riveted kitchen chimney stack w/ soot-black inner bore, 3 small louver roof vents & snow drifts

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_canteen.py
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.58)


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
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=0.72)


def _add_window_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, cz: float, sy: float,
                  w: float, h: float, mat_iron, mat_pane, n_mull: int = 3, uv_w: float = 0.45):
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.022, cz - h * 0.5 - 0.015), (w + 0.05, 0.048, 0.026), mat_iron, bevel=0.0, uv_weight=0.14)
    b.add_box(f"{name}_hd", (cx, wy + sy * 0.018, cz + h * 0.5 + 0.013), (w + 0.04, 0.040, 0.022), mat_iron, bevel=0.0, uv_weight=0.12)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.012, wy + sy * 0.018, cz), (0.022, 0.040, h), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.012, wy + sy * 0.018, cz), (0.022, 0.040, h), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_pane", (cx, wy + sy * 0.007, cz), (w - 0.004, 0.014, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    for mi in range(1, n_mull + 1):
        mx = cx - w * 0.5 + w * (mi / float(n_mull + 1))
        b.add_box(f"{name}_m{mi}", (mx, wy + sy * 0.020, cz), (0.016, 0.018, h - 0.004), mat_iron, bevel=0.0, uv_weight=0.05)


def _add_window_x(b: HeroSceneBuilder, name: str, wx: float, cy: float, cz: float, sx: float,
                  w: float, h: float, mat_iron, mat_pane, n_mull: int = 3, uv_w: float = 0.42):
    b.add_box(f"{name}_sill", (wx + sx * 0.022, cy, cz - h * 0.5 - 0.015), (0.048, w + 0.05, 0.026), mat_iron, bevel=0.0, uv_weight=0.14)
    b.add_box(f"{name}_hd", (wx + sx * 0.018, cy, cz + h * 0.5 + 0.013), (0.040, w + 0.04, 0.022), mat_iron, bevel=0.0, uv_weight=0.12)
    b.add_box(f"{name}_jL", (wx + sx * 0.018, cy - w * 0.5 - 0.012, cz), (0.040, 0.022, h), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_jR", (wx + sx * 0.018, cy + w * 0.5 + 0.012, cz), (0.040, 0.022, h), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_pane", (wx + sx * 0.007, cy, cz), (0.014, w - 0.004, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    for mi in range(1, n_mull + 1):
        my = cy - w * 0.5 + w * (mi / float(n_mull + 1))
        b.add_box(f"{name}_m{mi}", (wx + sx * 0.020, my, cz), (0.018, 0.016, h - 0.004), mat_iron, bevel=0.0, uv_weight=0.05)


def _add_skylight_monitor(b: HeroSceneBuilder, name: str, z0: float, mat_glass, mat_iron, mats_top_glass=None):
    if mats_top_glass is None:
        mats_top_glass = mat_glass
    """Central sloped hip-roof glazed skylight monitor w/ dark iron ribs & mullions."""
    # Base curb
    b.add_box(f"{name}_curb", (0.0, 0.0, z0 + 0.03), (1.72, 1.40, 0.06), mat_iron, bevel=0.0, uv_weight=1.1)
    # Sloped glass frustum
    b.add_trapezoid(f"{name}_glass", (0.0, 0.0, z0 + 0.21), (1.64, 1.32), (1.28, 0.96), 0.30, mat_glass, bevel=0.0, uv_weight=4.6)
    # Corner hip struts (+10 mm proud)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_cyl_between(
                f"{name}_hip_{sx:+.0f}_{sy:+.0f}",
                (sx * 0.83, sy * 0.67, z0 + 0.05),
                (sx * 0.65, sy * 0.49, z0 + 0.37),
                0.024, 0.022, 6, mat_iron, uv_weight=0.14,
            )
    # Intermediate slanted muntin ribs along front/back and left/right slopes
    for mx in (-0.42, 0.0, 0.42):
        tx = mx * (1.28 / 1.64)
        for sy in (-1.0, 1.0):
            b.add_cyl_between(f"{name}_mf_{mx:+.2f}_{sy:+.0f}", (mx, sy * 0.67, z0 + 0.06), (tx, sy * 0.49, z0 + 0.36), 0.015, 0.015, 5, mat_iron, uv_weight=0.08)
    for my in (-0.34, 0.0, 0.34):
        ty = my * (0.96 / 1.32)
        for sx in (-1.0, 1.0):
            b.add_cyl_between(f"{name}_ms_{my:+.2f}_{sx:+.0f}", (sx * 0.83, my, z0 + 0.06), (sx * 0.65, ty, z0 + 0.36), 0.015, 0.015, 5, mat_iron, uv_weight=0.08)
    # Flat ribbed dark-iron top skylight rim & inner crossbars (muted skylight top glass — no white blowout!)
    b.add_box(f"{name}_cap", (0.0, 0.0, z0 + 0.375), (1.32, 1.00, 0.032), mat_iron, bevel=0.005, uv_weight=1.4)
    b.add_box(f"{name}_top_glass", (0.0, 0.0, z0 + 0.394), (1.16, 0.84, 0.012), mats_top_glass, bevel=0.0, uv_weight=2.4)
    for mx in (-0.38, 0.0, 0.38):
        b.add_box(f"{name}_tcx_{mx:+.2f}", (mx, 0.0, z0 + 0.402), (0.024, 0.86, 0.018), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_tcy", (0.0, 0.0, z0 + 0.404), (1.18, 0.024, 0.018), mat_iron, bevel=0.0, uv_weight=0.08)


def _add_kitchen_chimney(b: HeroSceneBuilder, cx: float, cy: float, z0: float, mat_iron, mat_steel, mat_conc, mat_bore):
    b.add_box("chim_plinth", (cx, cy, z0 + 0.05), (0.50, 0.50, 0.10), mat_conc, bevel=0.008, uv_weight=0.45)
    b.add_cylinder("chim_collar_b", (cx, cy, z0 + 0.12), 0.245, 0.24, 0.05, 18, mat_iron, bevel=0.003, uv_weight=0.28)
    b.add_cylinder("chim_shaft", (cx, cy, z0 + 0.48), 0.22, 0.17, 0.72, 20, mat_steel, bevel=0.004, uv_weight=1.6)
    b.add_cylinder("chim_band", (cx, cy, z0 + 0.42), 0.208, 0.202, 0.036, 18, mat_iron, bevel=0.0, uv_weight=0.22)
    b.add_cylinder("chim_crown", (cx, cy, z0 + 0.84), 0.195, 0.195, 0.052, 18, mat_iron, bevel=0.004, uv_weight=0.32)
    b.add_cylinder("chim_bore", (cx, cy, z0 + 0.858), 0.135, 0.135, 0.028, 16, mat_bore, bevel=0.0, uv_weight=0.18)


def _add_coal_mound(b: HeroSceneBuilder, name: str, cx: float, cy: float, rx: float, ry: float, h: float, mat_coal):
    bm = bmesh.new()
    segs = 14
    rings = []
    for rz_frac, r_sc in ((0.0, 1.0), (0.55, 0.62), (1.0, 0.08)):
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * (s / float(segs))
            wob = 0.84 + 0.16 * math.sin(3.0 * a + 0.7) + 0.08 * math.cos(5.0 * a)
            ring.append(bm.verts.new((cx + math.cos(a) * rx * r_sc * wob, cy + math.sin(a) * ry * r_sc * wob, h * rz_frac * (0.9 + 0.1 * math.cos(2.0 * a)))))
        rings.append(ring)
    for ri in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[ri][s], rings[ri + 1][s], rings[ri + 1][sn], rings[ri][sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_coal, smooth_angle_deg=52.0, uv_weight=0.45)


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


def build_hero_canteen():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_canteen_v2_")
    mats = create_bunker_materials(tmp_dir)

    win_lit = bpy.data.materials.new("Mat_Canteen_Window_Lit")
    win_lit.use_nodes = True
    bsdf_l = next(n for n in win_lit.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_l.inputs["Base Color"].default_value = (0.96, 0.70, 0.30, 1.0)
    bsdf_l.inputs["Roughness"].default_value = 0.30
    bsdf_l.inputs["Metallic"].default_value = 0.0
    bsdf_l.inputs["Emission Color"].default_value = (1.0, 0.64, 0.20, 1.0)
    bsdf_l.inputs["Emission Strength"].default_value = 1.25
    mats["win_lit"] = win_lit

    dark_bore = bpy.data.materials.new("Mat_Canteen_Dark_Bore")
    dark_bore.use_nodes = True
    bsdf_b = next(n for n in dark_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_b.inputs["Base Color"].default_value = (0.04, 0.042, 0.048, 1.0)
    bsdf_b.inputs["Roughness"].default_value = 0.94
    bsdf_b.inputs["Metallic"].default_value = 0.02
    mats["dark_bore"] = dark_bore

    crate_mat = bpy.data.materials.new("Mat_Canteen_Wood_Crate")
    crate_mat.use_nodes = True
    bsdf_c = next(n for n in crate_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_c.inputs["Base Color"].default_value = (0.34, 0.24, 0.14, 1.0)
    bsdf_c.inputs["Roughness"].default_value = 0.88
    bsdf_c.inputs["Metallic"].default_value = 0.0
    mats["wood"] = crate_mat

    # Muted cool-amber frosted glass for flat skylight monitor top (matches 01_concept_alone.jpg without white blowout!)
    sky_top_mat = bpy.data.materials.new("Mat_Canteen_Skylight_Top")
    sky_top_mat.use_nodes = True
    bsdf_st = next(n for n in sky_top_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_st.inputs["Base Color"].default_value = (0.42, 0.45, 0.48, 1.0)
    bsdf_st.inputs["Roughness"].default_value = 0.62
    bsdf_st.inputs["Metallic"].default_value = 0.12
    bsdf_st.inputs["Emission Color"].default_value = (0.62, 0.44, 0.22, 1.0)
    bsdf_st.inputs["Emission Strength"].default_value = 0.12
    mats["sky_top"] = sky_top_mat

    soot_bore = bpy.data.materials.new("Mat_Canteen_Socket_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    mats["conc_match"] = _tint_mat_copy(mats["concrete"], "Mat_Canteen_Conc_Match", (1.69, 1.66, 1.46))
    mats["iron_match"] = _tint_mat_copy(mats["iron"], "Mat_Canteen_Iron_Match", (1.14, 1.05, 0.93))
    mats["socket_steel"] = _tint_mat_copy(mats["pipe"], "Mat_Canteen_SocketSteel_Match", (1.17, 1.27, 1.36))

    b = HeroSceneBuilder("bld_canteen")

    # 1. Battered Brutalist Concrete Mess Hall + Riveted Dark-Steel Fascia (Z=0.00..1.94)
    b.add_box("base_curb", (0.0, 0.0, 0.06), (3.52, 3.20, 0.12), mats["concrete"], bevel=0.012, uv_weight=1.8)
    b.add_box("hall_core", (0.0, 0.0, 0.89), (3.36, 3.04, 1.54), mats["concrete"], bevel=0.012, uv_weight=4.2)
    b.add_box("fascia_band", (0.0, 0.0, 1.77), (3.42, 3.10, 0.22), mats["steel"], bevel=0.008, uv_weight=3.8)
    b.add_box("cornice_rim", (0.0, 0.0, 1.91), (3.48, 3.16, 0.06), mats["iron"], bevel=0.006, uv_weight=2.4)

    # 4 sweeping outer battered corner buttresses (±X outer foot = 2.00 m, inside ±2.15 m)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tag = ("R" if sx > 0 else "L") + ("B" if sy > 0 else "F")
            _add_buttress(b, f"but_{tag}", (sx * 1.67, sy * 1.38, 0.0), (sx, 0, 0), 0.22, 0.30, 0.06, 1.66, mats["concrete"])

    # Rhythmic concrete pilasters (5 Front/Back bays, 3 Side bays)
    for sy in (-1.0, 1.0):
        t_y = "B" if sy > 0 else "F"
        for px in (-1.58, -0.96, -0.36, 0.36, 0.96, 1.58):
            b.add_box(f"pil_{t_y}_{px:+.2f}", (px, sy * 1.55, 0.89), (0.14, 0.09, 1.54), mats["concrete"], bevel=0.006, uv_weight=0.55)
            # Riveted steel strap rib above pilaster on fascia
            b.add_box(f"fstrap_{t_y}_{px:+.2f}", (px, sy * 1.56, 1.77), (0.06, 0.028, 0.22), mats["iron"], bevel=0.0, uv_weight=0.10)
    for sx in (-1.0, 1.0):
        t_x = "R" if sx > 0 else "L"
        for py in (-0.52, 0.52):
            b.add_box(f"pil_{t_x}_{py:+.2f}", (sx * 1.71, py, 0.89), (0.09, 0.14, 1.54), mats["concrete"], bevel=0.006, uv_weight=0.55)
            b.add_box(f"fstrap_{t_x}_{py:+.2f}", (sx * 1.72, py, 1.77), (0.028, 0.06, 0.22), mats["iron"], bevel=0.0, uv_weight=0.10)

    # 2. Front (-Y) Stepped Entrance, Canopy, 5 Clerestory Ribbons & 4 Dining Windows
    # 4 concrete entry steps (y=-1.52..-1.96, Z=0.00..0.24)
    for si in range(4):
        sh = 0.06 * (4 - si)
        sy_pos = -1.52 - 0.11 * (si + 0.5)
        b.add_box(f"f_step_{si}", (0.0, sy_pos, sh * 0.5), (0.64, 0.115, sh), mats["concrete"], bevel=0.0, uv_weight=0.18)
    for sx_c in (-0.355, 0.355):
        b.add_box(f"f_scurb_{sx_c:+.2f}", (sx_c, -1.74, 0.16), (0.075, 0.46, 0.32), mats["concrete"], bevel=0.005, uv_weight=0.22)
        b.add_cyl_between(f"f_srail_{sx_c:+.2f}", (sx_c, -1.94, 0.38), (sx_c, -1.54, 0.62), 0.014, 0.014, 6, mats["iron"], uv_weight=0.08)
        b.add_cyl_between(f"f_srpost_{sx_c:+.2f}", (sx_c, -1.94, 0.30), (sx_c, -1.94, 0.38), 0.014, 0.014, 6, mats["iron"], uv_weight=0.04)
    # Recessed double doors, warm vestibule glow, lamp & cantilevered canopy w/ diagonal braces
    b.add_box("f_door_fr", (0.0, -1.53, 0.60), (0.58, 0.032, 0.72), mats["iron"], bevel=0.004, uv_weight=1.2)
    b.add_box("f_door_L", (-0.13, -1.542, 0.58), (0.24, 0.022, 0.66), mats["steel"], bevel=0.003, uv_weight=1.8)
    b.add_box("f_door_R", ( 0.13, -1.542, 0.58), (0.24, 0.022, 0.66), mats["steel"], bevel=0.003, uv_weight=1.8)
    b.add_box("f_door_lamp", (0.0, -1.55, 0.99), (0.18, 0.034, 0.056), mats["win_lit"], bevel=0.0, uv_weight=0.14)
    b.add_box("f_canopy", (0.0, -1.75, 1.12), (0.86, 0.46, 0.072), mats["concrete"], bevel=0.007, uv_weight=0.65)
    b.add_box("f_canopy_trim", (0.0, -1.98, 1.12), (0.88, 0.028, 0.082), mats["iron"], bevel=0.0, uv_weight=0.18)
    for sx_b in (-0.34, 0.34):
        b.add_cyl_between(f"f_brace_{sx_b:+.2f}", (sx_b, -1.53, 0.84), (sx_b, -1.90, 1.10), 0.018, 0.018, 6, mats["iron"], uv_weight=0.08)

    for wx in (-1.27, -0.66, 0.0, 0.66, 1.27):
        _add_window_y(b, f"wf_cl_{wx:+.2f}", wx, -1.52, 1.39, -1.0, 0.44, 0.22, mats["iron"], mats["win_lit"], n_mull=3, uv_w=0.45)
    for wx in (-1.27, -0.66, 0.66, 1.27):
        _add_window_y(b, f"wf_lo_{wx:+.2f}", wx, -1.52, 0.66, -1.0, 0.44, 0.40, mats["iron"], mats["win_lit"], n_mull=1, uv_w=0.58)

    # 3. Right Side (+X): Clerestory, Coal/Ash Hopper, Coal Mound, Pipes, Crates, Barrels & Ladder
    for wy in (-0.96, 0.0):
        _add_window_x(b, f"wr_cl_{wy:+.2f}", 1.68, wy, 1.39, 1.0, 0.60, 0.22, mats["iron"], mats["win_lit"], n_mull=3, uv_w=0.48)
    # Wall-mounted steel coal/ash hopper in rear bay (y=+0.60..+1.26, X=+1.68..+2.00; sloped roof clears bin top!)
    b.add_box("hopper_bin", (1.84, 0.93, 0.88), (0.34, 0.66, 0.56), mats["steel"], bevel=0.008, uv_weight=2.4)
    b.add_box("hopper_roof", (1.86, 0.93, 1.24), (0.42, 0.72, 0.056), mats["iron"], rot=(0.0, 0.22, 0.0), bevel=0.005, uv_weight=0.72)
    b.add_trapezoid("hopper_chute", (1.84, 0.93, 0.43), (0.14, 0.22), (0.33, 0.64), 0.34, mats["iron"], bevel=0.0, uv_weight=0.55)
    for hy in (0.63, 1.23):
        b.add_cyl_between(f"hop_leg_{hy:.2f}", (1.97, hy, 0.0), (1.97, hy, 0.62), 0.022, 0.022, 6, mats["iron"], uv_weight=0.12)
    _add_coal_mound(b, "coal_pile", 1.86, 0.93, 0.16, 0.26, 0.17, mats["dark_bore"])

    # Exterior flanged steam pipes w/ 2 valve handwheels (front/mid bays)
    for pi, pz in enumerate((0.88, 0.64)):
        b.add_swept_pipe(
            f"side_r_pipe_{pi}",
            [(1.73, -0.88 + pi * 0.12, 0.02), (1.73, -0.88 + pi * 0.12, pz), (1.73, 0.32 - pi * 0.16, pz), (1.73, 0.32 - pi * 0.16, 1.12 - pi * 0.22)],
            radius=0.036, segs=8, mat=mats["pipe"], flange_mat=mats["iron"],
            bend_radius=0.06, flanges=True, uv_weight=0.35,
        )
        b.add_cyl_between(f"side_r_stem_{pi}", (1.73, -0.58 + pi * 0.22, pz * 0.56), (1.79, -0.58 + pi * 0.22, pz * 0.56), 0.016, 0.016, 6, mats["pipe"], uv_weight=0.06)
        b.add_spoked_handwheel(f"side_r_wh_{pi}", (1.80, -0.58 + pi * 0.22, pz * 0.56), radius=0.068, axis="X", mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=4, uv_weight=0.14)
    # 3 wooden ration crates & 2 steel oil barrels shifted cleanly forward of ladder (y=0.34..0.50)
    b.add_box("crate_1", (1.86, -0.36, 0.11), (0.22, 0.22, 0.22), mats["wood"], bevel=0.0, uv_weight=0.72)
    b.add_box("crate_2", (1.87, -0.30, 0.29), (0.16, 0.16, 0.15), mats["wood"], bevel=0.0, uv_weight=0.58)
    b.add_box("crate_3", (1.85, -0.14, 0.095), (0.20, 0.19, 0.19), mats["wood"], bevel=0.0, uv_weight=0.65)
    for bi, by in enumerate((0.06, 0.21)):
        b.add_cylinder(f"barrel_r_{bi}", (1.86, by, 0.13), 0.068, 0.068, 0.26, 10, mats["iron"], bevel=0.0, uv_weight=0.62)

    # Vertical steel roof-access ladder (+X rear edge, y=+1.34..+1.52, wait clear of but_RB at +1.38!)
    lx = 1.77
    for ly in (1.16, 1.32):
        # Put ladder cleanly between hopper back (+1.26) and rear wall, actually on X=+1.76 at y=+1.08? No, shift hopper slightly forward:
        pass
    # Actually place roof ladder on rear bay corner X=+1.78, Y=+0.48 (right between mid pilaster +0.52? Wait +0.34..+0.48 clear of hopper!)
    for tag, ly in (("A", 0.34), ("B", 0.50)):
        b.add_cyl_between(f"lad_st_{tag}", (2.02, ly, 0.02), (2.02, ly, 2.08), 0.013, 0.013, 6, mats["iron"], uv_weight=0.14)
        b.add_cyl_between(f"lad_gn_{tag}", (2.02, ly, 2.08), (1.72, ly, 2.08), 0.012, 0.012, 6, mats["iron"], uv_weight=0.06)
        for tz in (0.48, 1.00, 1.52, 1.92):
            b.add_cyl_between(f"lad_br_{tag}_{tz:.2f}", (1.69, ly, tz), (2.02, ly, tz), 0.010, 0.010, 5, mats["iron"], uv_weight=0.05)
    for ri in range(11):
        rz = 0.20 + ri * 0.165
        b.add_cyl_between(f"lad_rg_{ri}", (2.02, 0.34, rz), (2.02, 0.50, rz), 0.009, 0.009, 5, mats["pipe"], uv_weight=0.05)

    # 4. Left Side (-X): Clerestory Windows & Twin Vertical Conduits (center panel replaced by bulkhead)
    for wy in (-0.96, 0.0):
        _add_window_x(b, f"wl_cl_{wy:+.2f}", -1.68, wy, 1.39, -1.0, 0.60, 0.22, mats["iron"], mats["win_lit"], n_mull=3, uv_w=0.48)
    for cy_p in (0.86, 0.98):
        b.add_cyl_between(f"wl_con_{cy_p:.2f}", (-1.72, cy_p, 0.02), (-1.72, cy_p, 1.64), 0.022, 0.022, 6, mats["pipe"], uv_weight=0.16)

    # 4b. Integrated Standardized Y=0.880m 12-Bolt Thermal Pipe Sockets (-X / +X, X=±2.060m)
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"man_housing_{tag}", (sx * 1.74, 0.0, 0.87), (0.20, 0.62, 0.66), mats["conc_match"], bevel=0.009, uv_weight=2.1)
        b.add_box(f"man_cap_{tag}", (sx * 1.755, 0.0, 1.2075), (0.23, 0.66, 0.045), mats["conc_match"], bevel=0.006, uv_weight=0.70)
        _add_corbel(b, f"man_corbel_{tag}", (sx * 1.67, 0.0, 0.0), (sx, 0, 0), 0.52, 0.05, 0.25, 0.37, 0.670, mats["conc_match"])
        b.add_box(f"man_plate_{tag}", (sx * 1.85, 0.0, 0.880), (0.040, 0.56, 0.56), mats["iron_match"], bevel=0.005, uv_weight=1.05)
        bm_mb = bmesh.new()
        for by_b, bz_b in ((-0.22, -0.22), (0.0, -0.22), (0.22, -0.22), (-0.22, 0.0), (0.22, 0.0), (-0.22, 0.22), (0.0, 0.22), (0.22, 0.22)):
            bmesh.ops.create_cone(
                bm_mb, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
                depth=0.024, matrix=Matrix.Translation((sx * 1.874, by_b, 0.880 + bz_b)) @ rot_y,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
        _add_saddle_cradle_x(b, f"man_saddle_{tag}", sx * 1.895, 0.880, 0.205, mats["iron_match"], half_t=0.055)
        b.add_box(f"man_splate_{tag}", (sx * 1.895, 0.0, 0.678), (0.12, 0.34, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.45)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", (sx * 1.780, 0.00, 0.880), (sx, 0.0, 0.0), 0.280,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", (sx * 1.882, 0.0, 0.880), 0.154, 0.154, 0.014, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )

    # 5. Back (+Y): Loading Dock, Seamless Right Steps, 2 Service Doors, Clear Steam Pipes & Props
    b.add_box("b_dock", (0.0, 1.65, 0.12), (2.24, 0.28, 0.24), mats["concrete"], bevel=0.008, uv_weight=2.2)
    for si in range(3):
        sh = 0.08 * (3 - si)
        b.add_box(f"b_step_{si}", (1.175 + si * 0.11, 1.65, sh * 0.5), (0.115, 0.26, sh), mats["concrete"], bevel=0.0, uv_weight=0.28)
    b.add_box("b_door_L", (-0.66, 1.53, 0.56), (0.44, 0.032, 0.64), mats["steel"], bevel=0.004, uv_weight=2.6)
    b.add_box("b_door_R", ( 0.66, 1.53, 0.56), (0.44, 0.032, 0.64), mats["iron"], bevel=0.004, uv_weight=2.6)
    b.add_swept_pipe(
        "back_pipe_L",
        [(-1.26, 1.57, 0.24), (-1.26, 1.57, 0.98), (-0.92, 1.57, 0.98)],
        radius=0.034, segs=8, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.055, flanges=True, uv_weight=0.35,
    )
    b.add_swept_pipe(
        "back_pipe_R",
        [(1.28, 1.57, 0.24), (1.28, 1.57, 0.88), (0.94, 1.57, 0.88)],
        radius=0.034, segs=8, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.055, flanges=True, uv_weight=0.28,
    )
    b.add_cylinder("b_barrel", (-0.16, 1.65, 0.37), 0.072, 0.072, 0.26, 10, mats["iron"], bevel=0.0, uv_weight=0.62)
    b.add_box("b_crate", (0.14, 1.65, 0.34), (0.20, 0.20, 0.20), mats["wood"], bevel=0.0, uv_weight=0.65)

    # 6. Rooftop: Recessed Deck, Parapet, Skylight Monitor, Chimney Stack & 3 Louver Vents
    b.add_box("roof_slab", (0.0, 0.0, 1.88), (3.34, 3.02, 0.04), mats["concrete"], bevel=0.0, uv_weight=4.0)
    b.add_box("par_F", (0.0, -1.50, 1.94), (3.44, 0.14, 0.08), mats["concrete"], bevel=0.0, uv_weight=1.1)
    b.add_box("par_B", (0.0,  1.50, 1.94), (3.44, 0.14, 0.08), mats["concrete"], bevel=0.0, uv_weight=1.1)
    b.add_box("par_L", (-1.65, 0.0, 1.94), (0.14, 2.86, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.95)
    b.add_box("par_R", ( 1.65, 0.0, 1.94), (0.14, 2.86, 0.08), mats["concrete"], bevel=0.0, uv_weight=0.95)

    _add_skylight_monitor(b, "skylight", 1.90, mats["win_lit"], mats["iron"], mats_top_glass=mats["sky_top"])
    _add_kitchen_chimney(b, 1.18, 0.86, 1.90, mats["iron"], mats["steel"], mats["concrete"], mats["dark_bore"])

    for vi, (vx, vy) in enumerate(((-1.26, -0.78), (-1.26, 0.78), (1.26, -0.78))):
        b.add_box(f"rv_box_{vi}", (vx, vy, 2.00), (0.34, 0.30, 0.22), mats["iron"], bevel=0.005, uv_weight=0.45)
        b.add_box(f"rv_cap_{vi}", (vx, vy, 2.12), (0.38, 0.34, 0.032), mats["steel"], bevel=0.004, uv_weight=0.28)

    # 7. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts
    sn = mats["snow"]
    _add_step_snow_drift(b, "snow_rf_F", (-1.52, -1.42, 1.90), (0.98, -1.42, 1.90), (0, 1, 0), 0.24, 0.056, 0.4, sn)
    _add_step_snow_drift(b, "snow_rf_B", (-1.42,  1.42, 1.90), (0.76,  1.42, 1.90), (0, -1, 0), 0.24, 0.056, 1.3, sn)
    _add_step_snow_drift(b, "snow_rf_L", (-1.57, -1.16, 1.90), (-1.57, 1.16, 1.90), (1, 0, 0), 0.22, 0.052, 2.1, sn)
    _add_step_snow_drift(b, "snow_canopy", (-0.38, -1.58, 1.158), (0.38, -1.58, 1.158), (0, -1, 0), 0.32, 0.044, 0.6, sn, n_len=8, n_prof=5)
    _add_step_snow_drift(b, "snow_hopper", (1.76, 0.60, 1.295), (1.76, 1.26, 1.295), (1, 0, 0), 0.16, 0.038, 1.0, sn, n_len=7, n_prof=5)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        _add_step_snow_drift(b, f"snow_pl_{tag}", (sx * 1.72, -1.08, 0.12), (sx * 1.72, -0.58, 0.12), (sx, 0, 0), 0.10, 0.034, 0.5 + sx * 0.3, sn, n_len=6, n_prof=5)

    out_glb = b.finalize_and_bake(
        stem="bld_canteen",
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
    build_hero_canteen()
