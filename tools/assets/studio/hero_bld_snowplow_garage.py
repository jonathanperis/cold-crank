#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #13: Snowplow Garage (`bld_snowplow_garage`).

Matches docs/concepts/assets/bld_snowplow_garage_turnaround.jpg 1:1, grounded at Z=0.000
and strictly inside ±2.15 × ±2.15 m collision bounds:
  - Two-tier stepped brutalist concrete plinth (Z=0.00..0.24) w/ broad front apron steps
    and compact right side entry steps
  - Monolithic board-formed concrete dual-bay garage hall (Z=0.24..1.86) w/ overhanging
    roof fascia (Z=1.86..2.04), recessed roof deck & perimeter parapet coping rims (Z=2.04..2.11)
  - 4 sweeping battered outer corner buttresses + rhythmic battered pilasters (3 R/L/B)
  - Front (-Y): twin massive riveted dark-steel sectional garage bay doors, central concrete pier,
    flanking corner hazard-stripe panels, cantilevered concrete awning on 3 angled corbel brackets
  - Clerestory ribbon (4 wide recessed bays per side, Z=1.63..1.83): mixed warm workshop amber
    (front-left 2, right front-most 1, back far-left 1) & dark cold frosted glass
  - Right (+X, hero side view & 3/4 HERO): steel personnel door w/ viewport & conduit, upper
    exhaust louver grille, 2 ribbed diesel barrels + flanged refueling manifold & hand pump
  - Left (-X): 3 battered pilasters, 4 dark clerestory bays, upper louver, conduit & junction box
  - Back (+Y): heavy vertical flanged curved steel exhaust duct, 2 louver grilles, wooden tool crate
  - Roof (Z=2.04..2.50): 2 pairs of short thick riveted cylindrical exhaust stacks w/ soot-black
    inner bores, 2 armored chamfered vent hoods & pass-1 sculpted organic Arctic snow drifts

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_snowplow_garage.py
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
                  bot_len: float, top_len: float, height: float, mat_conc, uv_w: float = 0.62):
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
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.007, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=uv_w)


def _add_corbel_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, width: float,
                  out_len: float, z_bot: float, z_top: float, mat_conc):
    """Angled concrete awning corbel bracket projecting in -Y."""
    hw = width * 0.5
    pts_2d = [(0.0, z_bot), (out_len * 0.30, z_bot + (z_top - z_bot) * 0.45), (out_len, z_top), (0.0, z_top)]
    bm = bmesh.new()
    vl = [bm.verts.new((cx - hw, wy - d, z)) for d, z in pts_2d]
    vr = [bm.verts.new((cx + hw, wy - d, z)) for d, z in pts_2d]
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.005, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=0.35)


def _add_clerestory_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, sy: float,
                      w: float, z0: float, z1: float, mat_iron, mat_pane):
    cz = 0.5 * (z0 + z1)
    h = z1 - z0
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.022, z0 - 0.012), (w + 0.04, 0.048, 0.024), mat_iron, bevel=0.0, uv_weight=0.06)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.014, wy + sy * 0.020, cz), (0.024, 0.042, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.014, wy + sy * 0.020, cz), (0.024, 0.042, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_pane", (cx, wy + sy * 0.008, cz), (w - 0.004, 0.016, h - 0.004), mat_pane, bevel=0.0, uv_weight=0.58)


def _add_clerestory_x(b: HeroSceneBuilder, name: str, wx: float, sx: float, cy: float,
                      w: float, z0: float, z1: float, mat_iron, mat_pane):
    cz = 0.5 * (z0 + z1)
    h = z1 - z0
    b.add_box(f"{name}_sill", (wx + sx * 0.022, cy, z0 - 0.012), (0.048, w + 0.04, 0.024), mat_iron, bevel=0.0, uv_weight=0.06)
    b.add_box(f"{name}_jL", (wx + sx * 0.020, cy - w * 0.5 - 0.014, cz), (0.042, 0.024, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_jR", (wx + sx * 0.020, cy + w * 0.5 + 0.014, cz), (0.042, 0.024, h), mat_iron, bevel=0.0, uv_weight=0.04)
    b.add_box(f"{name}_pane", (wx + sx * 0.008, cy, cz), (0.016, w - 0.004, h - 0.004), mat_pane, bevel=0.0, uv_weight=0.58)


def _add_louver_box(b: HeroSceneBuilder, name: str, center, axis: str, sgn: float,
                    w: float, h: float, n_slats: int, mat_iron, mat_bore):
    cx, cy, cz = center
    if axis == "Y":
        b.add_box(f"{name}_fr", (cx, cy + sgn * 0.020, cz), (w + 0.04, 0.040, h + 0.04), mat_iron, bevel=0.0, uv_weight=0.18)
        b.add_box(f"{name}_bk", (cx, cy + sgn * 0.014, cz), (w - 0.01, 0.020, h - 0.01), mat_bore, bevel=0.0, uv_weight=0.12)
        for si in range(n_slats):
            sz = cz - h * 0.34 + (h * 0.68) * (si / max(1.0, float(n_slats - 1)))
            b.add_box(f"{name}_s{si}", (cx, cy + sgn * 0.034, sz), (w - 0.016, 0.022, 0.016), mat_iron, rot=(sgn * 0.35, 0.0, 0.0), bevel=0.0, uv_weight=0.03)
    else:
        b.add_box(f"{name}_fr", (cx + sgn * 0.020, cy, cz), (0.040, w + 0.04, h + 0.04), mat_iron, bevel=0.0, uv_weight=0.18)
        b.add_box(f"{name}_bk", (cx + sgn * 0.014, cy, cz), (0.020, w - 0.01, h - 0.01), mat_bore, bevel=0.0, uv_weight=0.12)
        for si in range(n_slats):
            sz = cz - h * 0.34 + (h * 0.68) * (si / max(1.0, float(n_slats - 1)))
            b.add_box(f"{name}_s{si}", (cx + sgn * 0.034, cy, sz), (0.022, w - 0.016, 0.016), mat_iron, rot=(0.0, -sgn * 0.35, 0.0), bevel=0.0, uv_weight=0.03)


def _add_short_stack(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float,
                     h: float, r_base: float, mat_iron, mat_steel, mat_bore):
    b.add_cylinder(f"{name}_fl", (cx, cy, z0 + 0.025), r_base + 0.026, r_base + 0.012, 0.05, 16, mat_iron, bevel=0.0, uv_weight=0.16)
    b.add_cylinder(f"{name}_sh", (cx, cy, z0 + 0.05 + h * 0.44), r_base, r_base * 0.86, h * 0.88, 16, mat_steel, bevel=0.0, uv_weight=0.45)
    b.add_cylinder(f"{name}_cr", (cx, cy, z0 + 0.05 + h * 0.90), r_base * 0.98, r_base * 0.98, 0.044, 16, mat_iron, bevel=0.0, uv_weight=0.22)
    b.add_cylinder(f"{name}_bore", (cx, cy, z0 + 0.05 + h * 0.93), r_base * 0.64, r_base * 0.64, 0.026, 14, mat_bore, bevel=0.0, uv_weight=0.14)


def _add_barrel(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float, mat_steel, mat_iron):
    h = 0.40
    r = 0.115
    b.add_cylinder(f"{name}_body", (cx, cy, z0 + h * 0.5), r, r, h, 14, mat_steel, bevel=0.0, uv_weight=0.82)
    for rz in (0.018, h * 0.34, h * 0.66, h - 0.018):
        b.add_cylinder(f"{name}_rb_{rz:.2f}", (cx, cy, z0 + rz), r + 0.009, r + 0.009, 0.022, 14, mat_iron, bevel=0.0, uv_weight=0.08)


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
                         mat_iron, half_t: float = 0.052):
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


def build_hero_snowplow_garage():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_garage_v2_")
    mats = create_bunker_materials(tmp_dir)

    win_warm = bpy.data.materials.new("Mat_Garage_Win_Warm")
    win_warm.use_nodes = True
    bsdf_w = next(n for n in win_warm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_w.inputs["Base Color"].default_value = (0.90, 0.58, 0.22, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.30
    bsdf_w.inputs["Metallic"].default_value = 0.0
    bsdf_w.inputs["Emission Color"].default_value = (1.00, 0.58, 0.16, 1.0)
    bsdf_w.inputs["Emission Strength"].default_value = 1.05
    mats["win_warm"] = win_warm

    dark_glass = bpy.data.materials.new("Mat_Garage_Dark_Glass")
    dark_glass.use_nodes = True
    bsdf_dg = next(n for n in dark_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_dg.inputs["Base Color"].default_value = (0.08, 0.10, 0.12, 1.0)
    bsdf_dg.inputs["Roughness"].default_value = 0.32
    bsdf_dg.inputs["Metallic"].default_value = 0.10
    mats["dark_glass"] = dark_glass

    door_mat = bpy.data.materials.new("Mat_Garage_Door")
    door_mat.use_nodes = True
    bsdf_dr = next(n for n in door_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_dr.inputs["Base Color"].default_value = (0.15, 0.16, 0.18, 1.0)
    bsdf_dr.inputs["Roughness"].default_value = 0.78
    bsdf_dr.inputs["Metallic"].default_value = 0.22
    mats["door"] = door_mat

    hazard_mat = bpy.data.materials.new("Mat_Garage_Hazard")
    hazard_mat.use_nodes = True
    bsdf_hz = next(n for n in hazard_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_hz.inputs["Base Color"].default_value = (0.64, 0.48, 0.14, 1.0)
    bsdf_hz.inputs["Roughness"].default_value = 0.86
    bsdf_hz.inputs["Metallic"].default_value = 0.0
    mats["hazard"] = hazard_mat

    dark_bore = bpy.data.materials.new("Mat_Garage_Dark_Bore")
    dark_bore.use_nodes = True
    bsdf_db = next(n for n in dark_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_db.inputs["Base Color"].default_value = (0.025, 0.027, 0.030, 1.0)
    bsdf_db.inputs["Roughness"].default_value = 0.95
    bsdf_db.inputs["Metallic"].default_value = 0.0
    mats["dark_bore"] = dark_bore

    wood_mat = bpy.data.materials.new("Mat_Garage_Wood")
    wood_mat.use_nodes = True
    bsdf_wd = next(n for n in wood_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_wd.inputs["Base Color"].default_value = (0.32, 0.23, 0.14, 1.0)
    bsdf_wd.inputs["Roughness"].default_value = 0.88
    bsdf_wd.inputs["Metallic"].default_value = 0.0
    mats["wood"] = wood_mat

    soot_bore = bpy.data.materials.new("Mat_Garage_Socket_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    mats["conc_R_match"] = _tint_mat_copy(mats["concrete"], "Mat_Garage_ConcR_Match", (2.32, 2.05, 1.71))
    mats["conc_L_match"] = _tint_mat_copy(mats["concrete"], "Mat_Garage_ConcL_Match", (3.54, 3.15, 2.60))
    mats["iron_match"] = _tint_mat_copy(mats["iron"], "Mat_Garage_Iron_Match", (1.10, 1.05, 0.98))
    mats["socket_steel"] = _tint_mat_copy(mats["pipe"], "Mat_Garage_SocketSteel_Match", (1.17, 1.27, 1.36))

    b = HeroSceneBuilder("bld_snowplow_garage")

    # 1. Two-Tier Stepped Brutalist Plinth & Apron Steps (Z=0.00..0.24, inside ±2.15 × ±2.15 m)
    b.add_box("plinth_lo", (0.0, -0.05, 0.045), (4.04, 3.78, 0.09), mats["concrete"], bevel=0.008, uv_weight=2.2)
    b.add_box("plinth_hi", (0.0, -0.03, 0.165), (3.60, 3.50, 0.15), mats["concrete"], bevel=0.008, uv_weight=2.8)

    # Front (-Y) broad entry steps (X=-1.32..+1.32, Y=-1.78..-1.96) + sloped side curbs
    for si in range(3):
        sh = 0.08 * (3 - si)
        sy_pos = -1.78 - 0.06 * (si + 0.5)
        b.add_box(f"f_step_{si}", (0.0, sy_pos, sh * 0.5), (2.64, 0.064, sh), mats["concrete"], bevel=0.0, uv_weight=0.22)
    for tag, sx in (("L", -1.36), ("R", 1.36)):
        _add_buttress(b, f"f_scurb_{tag}", (sx, -1.78, 0.0), (0.0, -1.0, 0.0), 0.10, 0.20, 0.02, 0.24, mats["concrete"], uv_w=0.14)

    # Right (+X) compact entry steps aligned to personnel door (Y=-0.56, X=+1.80..+2.01)
    for si in range(3):
        sh = 0.08 * (3 - si)
        sx_pos = 1.80 + 0.07 * (si + 0.5)
        b.add_box(f"r_step_{si}", (sx_pos, -0.56, sh * 0.5), (0.074, 0.48, sh), mats["concrete"], bevel=0.0, uv_weight=0.16)
    for tag, sy in (("F", -0.83), ("B", -0.29)):
        _add_buttress(b, f"r_scurb_{tag}", (1.80, sy, 0.0), (1.0, 0.0, 0.0), 0.07, 0.21, 0.02, 0.24, mats["concrete"], uv_w=0.08)

    # 2. Main Concrete Garage Hall, Recessed Clerestory & Overhanging Roof Fascia (Z=0.24..2.11)
    b.add_box("hall_core", (0.0, 0.0, 0.93), (3.04, 2.84, 1.38), mats["concrete"], bevel=0.012, uv_weight=4.0)
    b.add_box("clere_core", (0.0, 0.0, 1.74), (2.96, 2.76, 0.24), mats["concrete"], bevel=0.008, uv_weight=1.6)
    b.add_box("roof_fascia", (0.0, 0.0, 1.95), (3.20, 3.00, 0.18), mats["concrete"], bevel=0.010, uv_weight=3.2)
    b.add_box("roof_deck", (0.0, 0.0, 2.04), (2.96, 2.76, 0.03), mats["concrete"], bevel=0.0, uv_weight=3.6)
    b.add_box("par_F", (0.0, -1.43, 2.075), (3.20, 0.14, 0.07), mats["concrete"], bevel=0.0, uv_weight=0.85)
    b.add_box("par_B", (0.0,  1.43, 2.075), (3.20, 0.14, 0.07), mats["concrete"], bevel=0.0, uv_weight=0.85)
    b.add_box("par_L", (-1.53, 0.0, 2.075), (0.14, 2.72, 0.07), mats["concrete"], bevel=0.0, uv_weight=0.75)
    b.add_box("par_R", ( 1.53, 0.0, 2.075), (0.14, 2.72, 0.07), mats["concrete"], bevel=0.0, uv_weight=0.75)

    # 4 sweeping outer battered corner buttresses (±1.52 -> ±1.78 at Z=0.24)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tag = ("R" if sx > 0 else "L") + ("B" if sy > 0 else "F")
            _add_buttress(b, f"but_{tag}", (sx * 1.51, sy * 1.24, 0.24), (sx, 0.0, 0.0), 0.22, 0.27, 0.04, 1.32, mats["concrete"], uv_w=0.65)

    # Rhythmic battered pilasters (3 R/L/B)
    for py in (-1.04, 0.0, 1.04):
        for tag, sx in (("R", 1.0), ("L", -1.0)):
            if abs(py) > 0.5 and tag in ("R", "L"):
                _add_buttress(b, f"pil_{tag}_{py:+.2f}", (sx * 1.51, py, 0.24), (sx, 0.0, 0.0), 0.16, 0.18, 0.08, 1.36, mats["concrete"], uv_w=0.45)
            else:
                _add_buttress(b, f"pil_{tag}_{py:+.2f}", (sx * 1.51, py, 0.24), (sx, 0.0, 0.0), 0.16, 0.18, 0.08, 1.36, mats["concrete"], uv_w=0.45)
    for px in (-1.08, 0.0, 1.08):
        _add_buttress(b, f"pil_B_{px:+.2f}", (px, 1.41, 0.24), (0.0, 1.0, 0.0), 0.18, 0.20, 0.08, 1.36, mats["concrete"], uv_w=0.48)

    # 3. Front Facade (-Y): Twin Sectional Bay Doors, Hazard Piers, Cantilevered Awning & 3 Corbels
    b.add_box("f_mid_pier", (0.0, -1.49, 0.88), (0.22, 0.16, 1.28), mats["concrete"], bevel=0.006, uv_weight=0.58)
    for tag, px in (("L", -1.34), ("R", 1.34)):
        b.add_box(f"f_cor_pier_{tag}", (px, -1.49, 0.88), (0.34, 0.16, 1.28), mats["concrete"], bevel=0.006, uv_weight=0.62)
        b.add_box(f"hazard_{tag}", (px, -1.576, 0.59), (0.30, 0.020, 0.58), mats["hazard"], bevel=0.0, uv_weight=2.0)

    for tag, dx in (("L", -0.64), ("R", 0.64)):
        # Frame jambs & lintel (strictly non-overlapping, bevel=0.0)
        b.add_box(f"door_{tag}_jL", (dx - 0.535, -1.445, 0.77), (0.055, 0.08, 1.06), mats["iron"], bevel=0.0, uv_weight=0.14)
        b.add_box(f"door_{tag}_jR", (dx + 0.535, -1.445, 0.77), (0.055, 0.08, 1.06), mats["iron"], bevel=0.0, uv_weight=0.14)
        b.add_box(f"door_{tag}_hd", (dx, -1.445, 1.325), (1.125, 0.08, 0.055), mats["iron"], bevel=0.0, uv_weight=0.22)
        # Main recessed riveted steel sectional door leaf (high UV weight for crisp panel detail!)
        b.add_box(f"door_{tag}_leaf", (dx, -1.430, 0.77), (1.015, 0.028, 1.05), mats["door"], bevel=0.0, uv_weight=3.6)
        for ri in range(1, 5):
            rz = 0.24 + 1.05 * (ri / 5.0)
            b.add_box(f"door_{tag}_rb{ri}", (dx, -1.448, rz), (1.005, 0.016, 0.022), mats["iron"], bevel=0.0, uv_weight=0.06)

    # Cantilevered concrete bay awning + 3 angled corbel brackets seated cleanly beneath Z=1.44
    b.add_box("f_awning", (0.0, -1.66, 1.50), (3.12, 0.48, 0.12), mats["concrete"], bevel=0.008, uv_weight=2.2)
    b.add_box("f_awning_lip", (0.0, -1.90, 1.50), (3.14, 0.024, 0.125), mats["iron"], bevel=0.0, uv_weight=0.20)
    for tag, cx in (("L", -1.34), ("C", 0.0), ("R", 1.34)):
        _add_corbel_y(b, f"f_corb_{tag}", cx, -1.56, 0.14, 0.30, 1.16, 1.44, mats["concrete"])

    # 4. Clerestory Ribbon Windows (4 wide recessed bays per side, Z=1.63..1.83)
    for wi, wx in enumerate((-1.08, -0.36, 0.36, 1.08)):
        mat_f = mats["win_warm"] if wi in (0, 1) else mats["dark_glass"]
        _add_clerestory_y(b, f"wf_cl_{wi}", wx, -1.38, -1.0, 0.58, 1.63, 1.83, mats["iron"], mat_f)
        mat_b = mats["win_warm"] if wi == 0 else mats["dark_glass"]
        _add_clerestory_y(b, f"wb_cl_{wi}", wx,  1.38,  1.0, 0.58, 1.63, 1.83, mats["iron"], mat_b)
    for wi, wy in enumerate((-1.02, -0.34, 0.34, 1.02)):
        mat_r = mats["win_warm"] if wi == 0 else mats["dark_glass"]
        _add_clerestory_x(b, f"wr_cl_{wi}",  1.48,  1.0, wy, 0.54, 1.63, 1.83, mats["iron"], mat_r)
        _add_clerestory_x(b, f"wl_cl_{wi}", -1.48, -1.0, wy, 0.54, 1.63, 1.83, mats["iron"], mats["dark_glass"])

    # 5. Right Flank (+X): Personnel Door, Louver, 2 Diesel Barrels & Refueling Manifold
    b.add_box("r_pdoor_jL", (1.54, -0.78, 0.60), (0.06, 0.045, 0.72), mats["concrete"], bevel=0.0, uv_weight=0.12)
    b.add_box("r_pdoor_jR", (1.54, -0.34, 0.60), (0.06, 0.045, 0.72), mats["concrete"], bevel=0.0, uv_weight=0.12)
    b.add_box("r_pdoor_hd", (1.54, -0.56, 0.985), (0.06, 0.485, 0.055), mats["concrete"], bevel=0.0, uv_weight=0.14)
    b.add_box("r_pdoor_leaf", (1.530, -0.56, 0.60), (0.026, 0.39, 0.71), mats["door"], bevel=0.0, uv_weight=2.6)
    b.add_box("r_pdoor_win", (1.545, -0.56, 0.76), (0.014, 0.14, 0.12), mats["dark_glass"], bevel=0.0, uv_weight=0.14)
    b.add_swept_pipe(
        "r_conduit",
        [(1.54, -0.27, 1.06), (1.54, -0.72, 1.06)],
        radius=0.016, segs=6, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.04, flanges=False, uv_weight=0.12,
    )
    _add_louver_box(b, "r_louver", (1.52, 0.64, 1.32), "X", 1.0, 0.22, 0.22, 5, mats["iron"], mats["dark_bore"])

    # Exterior refueling station cleanly between pil_R_+0.00 and pil_R_+1.04
    _add_barrel(b, "barrel_r0", 1.69, 0.34, 0.24, mats["steel"], mats["iron"])
    _add_barrel(b, "barrel_r1", 1.69, 0.76, 0.24, mats["steel"], mats["iron"])
    b.add_swept_pipe(
        "r_fuel_pipe",
        [(1.69, 0.34, 0.64), (1.69, 0.34, 0.90), (1.69, 0.80, 0.90), (1.53, 0.80, 0.90)],
        radius=0.024, segs=8, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.05, flanges=True, uv_weight=0.28,
    )
    b.add_cyl_between("r_fuel_tap", (1.69, 0.34, 0.90), (1.69, 0.26, 0.90), 0.026, 0.026, 8, mats["pipe"], uv_weight=0.08)
    b.add_cyl_between("r_pump_drop", (1.69, 0.76, 0.64), (1.69, 0.76, 0.90), 0.018, 0.018, 6, mats["pipe"], uv_weight=0.08)
    b.add_cyl_between("r_pump_lever", (1.69, 0.34, 0.70), (1.69, 0.50, 0.82), 0.012, 0.010, 5, mats["iron"], uv_weight=0.05)
    b.add_spoked_handwheel("r_fuel_wh0", (1.74, 0.50, 0.90), radius=0.060, axis="X", mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=4, uv_weight=0.10)
    b.add_spoked_handwheel("r_fuel_wh1", (1.74, 0.66, 0.90), radius=0.056, axis="X", mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=4, uv_weight=0.10)

    # 6. Left Flank (-X): Upper Louver, Exterior Conduit & Inspection Box
    _add_louver_box(b, "l_louver", (-1.52, 0.64, 1.32), "X", -1.0, 0.22, 0.22, 5, mats["iron"], mats["dark_bore"])
    b.add_box("l_jbox", (-1.545, -0.54, 0.68), (0.05, 0.16, 0.20), mats["iron"], bevel=0.0, uv_weight=0.18)
    b.add_cyl_between("l_cond_p", (-1.545, -0.54, 0.24), (-1.545, -0.54, 1.56), 0.018, 0.018, 6, mats["pipe"], uv_weight=0.12)

    # 6b. Integrated Standardized Y=0.880m 12-Bolt Fuel Pipe Sockets (-X / +X, X=±2.060m)
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for tag, sx, mat_c in (("L", -1.0, mats["conc_L_match"]), ("R", 1.0, mats["conc_R_match"])):
        b.add_box(f"man_housing_{tag}", (sx * 1.66, 0.0, 0.935), (0.32, 0.56, 0.58), mat_c, bevel=0.009, uv_weight=2.1)
        b.add_box(f"man_cap_{tag}", (sx * 1.675, 0.0, 1.2375), (0.35, 0.60, 0.045), mat_c, bevel=0.006, uv_weight=0.70)
        _add_buttress(b, f"man_base_{tag}", (sx * 1.52, 0.0, 0.24), (sx, 0.0, 0.0), 0.36, 0.28, 0.38, 0.430, mat_c, uv_w=0.90)
        b.add_box(f"man_plate_{tag}", (sx * 1.835, 0.0, 0.880), (0.040, 0.52, 0.52), mats["iron_match"], bevel=0.005, uv_weight=1.05)
        bm_mb = bmesh.new()
        for by_b, bz_b in ((-0.205, -0.205), (0.0, -0.205), (0.205, -0.205), (-0.205, 0.0), (0.205, 0.0), (-0.205, 0.205), (0.0, 0.205), (0.205, 0.205)):
            bmesh.ops.create_cone(
                bm_mb, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
                depth=0.024, matrix=Matrix.Translation((sx * 1.859, by_b, 0.880 + bz_b)) @ rot_y,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
        _add_saddle_cradle_x(b, f"man_saddle_{tag}", sx * 1.890, 0.880, 0.205, mats["iron_match"], half_t=0.052)
        b.add_box(f"man_splate_{tag}", (sx * 1.890, 0.0, 0.678), (0.11, 0.32, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.45)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", (sx * 1.780, 0.00, 0.880), (sx, 0.0, 0.0), 0.280,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", (sx * 1.868, 0.0, 0.880), 0.154, 0.154, 0.014, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )

    # 7. Back Facade (+Y): Heavy Vertical Flanged Exhaust Duct, 2 Louvers & Tool Crate
    b.add_swept_pipe(
        "b_exhaust_duct",
        [(-0.46, 1.40, 1.62), (-0.46, 1.62, 1.62), (-0.46, 1.62, 0.88), (-0.46, 1.40, 0.88)],
        radius=0.088, segs=12, mat=mats["steel"], flange_mat=mats["iron"],
        bend_radius=0.10, flanges=True, uv_weight=1.4,
    )
    _add_louver_box(b, "b_louver_L", (-0.82, 1.42, 1.32), "Y", 1.0, 0.20, 0.20, 5, mats["iron"], mats["dark_bore"])
    _add_louver_box(b, "b_louver_R", ( 0.68, 1.42, 1.32), "Y", 1.0, 0.20, 0.20, 5, mats["iron"], mats["dark_bore"])
    b.add_box("b_crate", (-0.64, 1.54, 0.33), (0.26, 0.20, 0.18), mats["wood"], bevel=0.0, uv_weight=0.45)

    # 8. Rooftop Paired Exhaust Stacks & Armored Vent Hoods (Z=2.05..2.50)
    _add_short_stack(b, "st_FL", -1.08, 0.92, 2.05, 0.40, 0.072, mats["iron"], mats["steel"], mats["dark_bore"])
    _add_short_stack(b, "st_FLs", -0.82, 0.92, 2.05, 0.28, 0.068, mats["iron"], mats["steel"], mats["dark_bore"])
    _add_short_stack(b, "st_FR",  1.08, 0.92, 2.05, 0.40, 0.072, mats["iron"], mats["steel"], mats["dark_bore"])
    _add_short_stack(b, "st_FRs",  0.82, 0.92, 2.05, 0.28, 0.068, mats["iron"], mats["steel"], mats["dark_bore"])

    for tag, vx, vy in (("L", -0.88, -0.44), ("R", 0.44, 0.92)):
        b.add_trapezoid(f"rv_hood_{tag}", (vx, vy, 2.13), (0.34, 0.30), (0.24, 0.20), 0.16, mats["iron"], bevel=0.0, uv_weight=0.48)

    # 9. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts
    sn = mats["snow"]
    _add_step_snow_drift(b, "snow_rf_F", (-1.42, -1.32, 2.055), (1.42, -1.32, 2.055), (0, 1, 0), 0.20, 0.048, 0.3, sn)
    _add_step_snow_drift(b, "snow_rf_B", (-1.42,  1.32, 2.055), (1.42,  1.32, 2.055), (0, -1, 0), 0.18, 0.046, 1.4, sn)
    _add_step_snow_drift(b, "snow_rf_L", (-1.42, -1.16, 2.055), (-1.42, 1.16, 2.055), (1, 0, 0), 0.16, 0.042, 2.1, sn)
    _add_step_snow_drift(b, "snow_rf_R", ( 1.42, -1.16, 2.055), ( 1.42, 1.16, 2.055), (-1, 0, 0), 0.16, 0.042, 0.9, sn)
    _add_step_snow_drift(b, "snow_awn", (-1.48, -1.50, 1.562), (1.48, -1.50, 1.562), (0, -1, 0), 0.30, 0.042, 0.6, sn)
    _add_step_snow_drift(b, "snow_pl_B", (-1.68, 1.66, 0.24), (1.68, 1.66, 0.24), (0, -1, 0), 0.14, 0.036, 1.1, sn, n_len=8, n_prof=5)
    _add_step_snow_drift(b, "snow_pl_L_F", (-1.70, -1.12, 0.24), (-1.70, -0.24, 0.24), (1, 0, 0), 0.12, 0.034, 1.8, sn, n_len=6, n_prof=5)
    _add_step_snow_drift(b, "snow_pl_L_B", (-1.70,  0.24, 0.24), (-1.70,  1.12, 0.24), (1, 0, 0), 0.12, 0.034, 0.7, sn, n_len=6, n_prof=5)

    out_glb = b.finalize_and_bake(
        stem="bld_snowplow_garage",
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
    build_hero_snowplow_garage()
