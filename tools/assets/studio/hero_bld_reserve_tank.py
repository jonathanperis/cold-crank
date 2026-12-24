#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #8: Fuel Reserve Tank (`bld_reserve_tank`).

Matches docs/concepts/assets/bld_reserve_tank_turnaround.jpg 1:1 with pass-1 sculpted snow drifts:
  - Rectangular poured-concrete spill-containment bund basin (Z=0.00..0.68) with sloped
    cutaway front/back walls, 8 triangular exterior buttresses, and 3 concrete saddle cradles
  - Horizontal riveted gunmetal-steel cylindrical diesel tank (Z_center=1.06, r=0.68,
    barrel X=-1.22..+1.22, ellipsoidal dished end-domes X=±1.22..±1.50, bolted end manways)
  - 4 heavy riveted girth seam bands + rear upper bolted inspection port
  - Front (-Y) glowing vertical molten-amber fuel-level sight-glass w/ iron bezel
  - Right-end (+X) flanged swept discharge elbow pipe + crimson-red 5-spoke shutoff handwheel
    + left-side underside drain elbow pipe
  - Top grated steel catwalk, tubular safety railings, front-right vertical access ladder,
    left-top pressure-relief vent stack w/ rain cap, and right-top bolted fill hatch w/ wheel
  - Sculpted organic snow drifts on upper tank shoulders, bund wall tops, and inner trough corners

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_reserve_tank.py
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
                         peak_h: float, phase: float, mat_snow, n_len: int = 12, n_prof: int = 6):
    v0 = Vector(p0)
    v1 = Vector(p1)
    out = Vector(outward_dir).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.85) * (0.78 + 0.22 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.004 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
        ]
        for j in range(2, n_prof - 1):
            s = (j - 1) / float(n_prof - 2)
            pts.append(bp + out * (depth * env * s) + up * (peak_h * env * ((1.0 - s) ** 1.15) * (1.0 + 0.16 * math.sin(math.pi * s))))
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.75)


def _add_contoured_bund_wall_y(b: HeroSceneBuilder, name: str, y0: float, y1: float, mat_conc):
    """Sloped cutaway front/back concrete bund wall matching bld_reserve_tank_turnaround.jpg."""
    prof = [
        (-1.84, 0.175),
        (-1.84, 0.68),
        (-1.18, 0.68),
        (-0.88, 0.30),
        ( 0.88, 0.30),
        ( 1.18, 0.68),
        ( 1.84, 0.68),
        ( 1.84, 0.175),
    ]
    bm = bmesh.new()
    v0 = [bm.verts.new((x, y0, z)) for x, z in prof]
    v1 = [bm.verts.new((x, y1, z)) for x, z in prof]
    n = len(prof)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((v0[i], v0[inext], v1[inext], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.012, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=2.8)


def _add_buttress(b: HeroSceneBuilder, name: str, base_center, out_dir, width: float,
                  bot_len: float, top_len: float, height: float, mat_conc):
    """Grounded sloped triangular concrete exterior buttress (Z=0.00..height)."""
    c = Vector(base_center)
    o = Vector(out_dir).normalized()
    side = Vector((-o.y, o.x, 0.0)).normalized()
    hw = width * 0.5
    pts_2d = [
        (0.0, 0.0),
        (bot_len, 0.0),
        (top_len, height),
        (0.0, height),
    ]
    bm = bmesh.new()
    vl = [bm.verts.new(c - side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    vr = [bm.verts.new(c + side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.010, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=0.95)


def _add_saddle_cradle(b: HeroSceneBuilder, name: str, cx: float, tank_z: float, tank_r: float, mat_conc):
    """Concrete saddle cradle with proud front/back sloped pilasters hugging tank underside."""
    # Central concave saddle under tank (Y = -0.68..+0.68)
    ys = [-0.66 + 1.32 * (i / 14.0) for i in range(15)]
    top_pts = [(y, max(0.24, min(0.76, tank_z - math.sqrt(max(0.0, (tank_r - 0.01) ** 2 - y * y))))) for y in ys]
    # Add outer sloped pilasters reaching front/back bund faces (Y = ±1.18)
    prof = [(-1.18, 0.175), (-1.18, 0.30), (-1.04, 0.72), (-0.72, 0.74)] + top_pts + [(0.72, 0.74), (1.04, 0.72), (1.18, 0.30), (1.18, 0.175)]
    hx = 0.135
    bm = bmesh.new()
    vl = [bm.verts.new((cx - hx, y, z)) for y, z in prof]
    vr = [bm.verts.new((cx + hx, y, z)) for y, z in prof]
    n = len(prof)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.010, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=32.0, uv_weight=1.45)


def _add_dished_tank(b: HeroSceneBuilder, name: str, half_len: float, dome_len: float,
                     cz: float, r: float, mat_tank, mat_iron, mat_bolt, segs: int = 32):
    """Horizontal cylindrical tank with smooth ellipsoidal end-domes and bolted manway covers."""
    xs_rs = []
    # Left dome
    for k in range(6):
        ang = (math.pi * 0.5) * (k / 5.0)
        xs_rs.append((-half_len - math.cos(ang) * dome_len, max(0.06, math.sin(ang) * r)))
    # Barrel end rings
    xs_rs.append((-half_len, r))
    xs_rs.append(( half_len, r))
    # Right dome
    for k in range(1, 6):
        ang = (math.pi * 0.5) * (1.0 - k / 5.0)
        xs_rs.append((half_len + math.cos(ang) * dome_len, max(0.06, math.sin(ang) * r)))

    bm = bmesh.new()
    rings = [
        [bm.verts.new((xx, math.cos(2.0 * math.pi * s / segs) * rr, cz + math.sin(2.0 * math.pi * s / segs) * rr)) for s in range(segs)]
        for xx, rr in xs_rs
    ]
    for ri in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[ri][s], rings[ri + 1][s], rings[ri + 1][sn], rings[ri][sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_tank, smooth_angle_deg=55.0, uv_weight=4.8)

    # End-dome bolted circular manway covers
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        cx = sx * (half_len + dome_len - 0.01)
        b.add_cylinder(f"{name}_manway_{tag}", (cx, 0.0, cz), 0.24, 0.23, 0.056, 20, mat_iron, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.006, uv_weight=0.95)
        bm_bl = bmesh.new()
        rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
        for k in range(12):
            a = 2.0 * math.pi * (k / 12.0)
            bmesh.ops.create_cone(
                bm_bl, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                depth=0.022, matrix=Matrix.Translation((cx + sx * 0.024, math.cos(a) * 0.195, cz + math.sin(a) * 0.195)) @ rot_y,
            )
        b._finish_bm(f"{name}_mw_bolts_{tag}", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.25)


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


def _add_tank_girth_band(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_band: float,
                         width: float, mat_band, mat_bolt, n_rivs: int = 24):
    b.add_cylinder(name, (cx, 0.0, cz), r_band, r_band, width, 32, mat_band, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.005, uv_weight=0.95)
    bm_rv = bmesh.new()
    for k in range(n_rivs):
        a = 2.0 * math.pi * (k / float(n_rivs))
        bmesh.ops.create_icosphere(
            bm_rv, subdivisions=1, radius=0.012,
            matrix=Matrix.Translation((cx, math.cos(a) * (r_band + 0.006), cz + math.sin(a) * (r_band + 0.006))),
        )
    b._finish_bm(f"{name}_rivs", bm_rv, mat_bolt, smooth_angle_deg=55.0, uv_weight=0.25)


def _add_barrel_shoulder_snow(b: HeroSceneBuilder, name: str, x0: float, x1: float, sy: float,
                              tank_z: float, tank_r: float, mat_snow, phase: float):
    """Organic wind-draped snow cap hugging upper tank shoulder between girth bands."""
    n_x, n_a = 10, 6
    a_lo, a_hi = math.radians(46.0), math.radians(74.0)
    bm = bmesh.new()
    grid_o = []
    grid_i = []
    for i in range(n_x):
        t = 0.03 + 0.94 * (i / float(n_x - 1))
        xx = x0 + (x1 - x0) * t
        env_x = max(0.10, (math.sin(math.pi * t) ** 0.78) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        ro, ri = [], []
        for j in range(n_a):
            u = j / float(n_a - 1)
            ang = a_lo + (a_hi - a_lo) * u
            env_a = math.sin(math.pi * u) ** 0.7
            th = 0.044 * env_x * env_a
            ny = sy * math.cos(ang)
            nz = math.sin(ang)
            ri.append(bm.verts.new((xx, ny * (tank_r - 0.006), tank_z + nz * (tank_r - 0.006))))
            ro.append(bm.verts.new((xx, ny * (tank_r + th), tank_z + nz * (tank_r + th))))
        grid_i.append(ri)
        grid_o.append(ro)
    for i in range(n_x - 1):
        for j in range(n_a - 1):
            bm.faces.new((grid_o[i][j], grid_o[i + 1][j], grid_o[i + 1][j + 1], grid_o[i][j + 1]))
            bm.faces.new((grid_i[i][j + 1], grid_i[i + 1][j + 1], grid_i[i + 1][j], grid_i[i][j]))
        bm.faces.new((grid_i[i][0], grid_i[i + 1][0], grid_o[i + 1][0], grid_o[i][0]))
        bm.faces.new((grid_o[i][-1], grid_o[i + 1][-1], grid_i[i + 1][-1], grid_i[i][-1]))
    for j in range(n_a - 1):
        bm.faces.new((grid_i[0][j], grid_o[0][j], grid_o[0][j + 1], grid_i[0][j + 1]))
        bm.faces.new((grid_o[-1][j], grid_i[-1][j], grid_i[-1][j + 1], grid_o[-1][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.80)


def build_hero_reserve_tank():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_reserve_tank_v2_")
    mats = create_bunker_materials(tmp_dir)

    # Fresh warm molten amber emissive sight-glass
    sight_mat = bpy.data.materials.new("Mat_ReserveTank_Amber_Sight")
    sight_mat.use_nodes = True
    bsdf_em = next(n for n in sight_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_em.inputs["Base Color"].default_value = (0.95, 0.56, 0.12, 1.0)
    bsdf_em.inputs["Roughness"].default_value = 0.28
    bsdf_em.inputs["Metallic"].default_value = 0.0
    bsdf_em.inputs["Emission Color"].default_value = (1.0, 0.58, 0.12, 1.0)
    bsdf_em.inputs["Emission Strength"].default_value = 1.35
    mats["amber_sight"] = sight_mat

    # Crimson-red industrial enamel shutoff valve accent
    red_mat = bpy.data.materials.new("Mat_ReserveTank_Red_Valve")
    red_mat.use_nodes = True
    bsdf_rv = next(n for n in red_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_rv.inputs["Base Color"].default_value = (0.54, 0.075, 0.060, 1.0)
    bsdf_rv.inputs["Roughness"].default_value = 0.52
    bsdf_rv.inputs["Metallic"].default_value = 0.25
    mats["red_valve"] = red_mat
    soot_bore = bpy.data.materials.new("Mat_ReserveTank_Dark_Bore")
    soot_bore.use_nodes = True
    bsdf_sb = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_sb.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    bsdf_sb.inputs["Roughness"].default_value = 0.96
    bsdf_sb.inputs["Metallic"].default_value = 0.02
    mats["bund_conc"] = _tint_mat_copy(mats["concrete"], "Mat_ReserveTank_BundConc_Match", (3.35, 3.18, 2.85))
    mats["socket_steel"] = _tint_mat_copy(mats["pipe"], "Mat_ReserveTank_SocketSteel_Match", (1.17, 1.27, 1.36))

    b = HeroSceneBuilder("bld_reserve_tank")

    # 1. Concrete Spill-Containment Bund Basin, 8 Buttresses & 3 Saddle Cradles (Z=0.00..0.68)
    b.add_box("bund_floor", (0.0, 0.0, 0.09), (3.68, 2.48, 0.18), mats["concrete"], bevel=0.015, uv_weight=2.8)
    # Shorten end-wall Y span to 2.08 so ends tuck cleanly inside front/back walls (zero corner Z-fighting!)
    b.add_box("bund_end_L", (-1.73, 0.0, 0.428), (0.22, 2.08, 0.496), mats["concrete"], bevel=0.014, uv_weight=1.8)
    b.add_box("bund_end_R", ( 1.73, 0.0, 0.428), (0.22, 2.08, 0.496), mats["bund_conc"], bevel=0.014, uv_weight=1.8)
    _add_contoured_bund_wall_y(b, "bund_wall_F", -1.24, -1.02, mats["concrete"])
    _add_contoured_bund_wall_y(b, "bund_wall_B",  1.02,  1.24, mats["concrete"])

    # 8 sloped triangular exterior buttresses (strictly inside ±2.15m collision)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tag = ("R" if sx > 0 else "L") + ("B" if sy > 0 else "F")
            _add_buttress(b, f"but_Y_{tag}", (sx * 1.56, sy * 1.23, 0.0), (0, sy, 0), 0.16, 0.24, 0.06, 0.66, mats["concrete"])
            _add_buttress(b, f"but_X_{tag}", (sx * 1.83, sy * 0.96, 0.0), (sx, 0, 0), 0.16, 0.22, 0.05, 0.66, mats["concrete"])

    tank_z = 1.06
    tank_r = 0.68
    for cx in (-0.92, 0.0, 0.92):
        _add_saddle_cradle(b, f"cradle_{cx:+.2f}", cx, tank_z, tank_r, mats["concrete"])

    # 2. Horizontal Riveted Gunmetal Cylindrical Tank + End-Domes + 4 Girth Bands
    _add_dished_tank(b, "tank_main", 1.22, 0.28, tank_z, tank_r, mats["steel"], mats["iron"], mats["pipe"], segs=32)
    for gx in (-1.20, -0.44, 0.44, 1.20):
        _add_tank_girth_band(b, f"girth_{gx:+.2f}", gx, tank_z, 0.706, 0.056, mats["iron"], mats["pipe"], n_rivs=24)

    # Rear (+Y) upper circular bolted inspection port
    a_port = math.radians(32.0)
    py_p = tank_r * math.cos(a_port)
    pz_p = tank_z + tank_r * math.sin(a_port)
    b.add_cylinder(
        "rear_insp_port", (0.76, py_p, pz_p), 0.135, 0.128, 0.068, 18, mats["iron"],
        rot=(-(math.pi * 0.5 - a_port), 0.0, 0.0), bevel=0.005, uv_weight=0.95,
    )
    b.add_cylinder(
        "rear_insp_cap", (0.76, py_p + 0.032, pz_p + 0.020), 0.105, 0.100, 0.024, 18, mats["pipe"],
        rot=(-(math.pi * 0.5 - a_port), 0.0, 0.0), bevel=0.004, uv_weight=0.75,
    )

    # 3. Front (-Y) Vertical Glowing Molten-Amber Fuel-Level Sight-Glass (staggered depths, zero Z-fighting!)
    sg_x = -0.64
    b.add_box("sight_bezel_box", (sg_x, -0.686, tank_z), (0.165, 0.072, 0.39), mats["iron"], bevel=0.012, uv_weight=1.15)
    for sz in (tank_z - 0.195, tank_z + 0.195):
        b.add_cylinder(f"sight_cap_{sz:.2f}", (sg_x, -0.686, sz), 0.082, 0.082, 0.068, 16, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.006, uv_weight=0.45)
    b.add_box("sight_glass_mid", (sg_x, -0.7305, tank_z), (0.092, 0.023, 0.35), mats["amber_sight"], bevel=0.003, uv_weight=5.0)
    for sz in (tank_z - 0.175, tank_z + 0.175):
        b.add_cylinder(f"sight_glass_end_{sz:.2f}", (sg_x, -0.7285, sz), 0.046, 0.046, 0.021, 16, mats["amber_sight"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=2.2)

    # 4. Integrated Standardized Y=0.880m 12-Bolt Pipe Sockets (-X Intake / +X Export, X=±2.060m)
    #    Sloped concrete cradle buttresses + welded dome nozzle skirts + bund clamp bands + steel saddles.
    _add_buttress(b, "but_pipe_L", (-1.83, 0.00, 0.0), (-1, 0, 0), 0.34, 0.22, 0.11, 0.675, mats["bund_conc"])
    _add_buttress(b, "but_pipe_R", ( 1.83, 0.00, 0.0), ( 1, 0, 0), 0.34, 0.22, 0.11, 0.675, mats["bund_conc"])
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        # Conical welded dome reinforcement collar skirt seating flush into dished tank end-dome
        r1, r2 = (0.228, 0.285) if sx < 0 else (0.285, 0.228)
        b.add_cylinder(
            f"dome_skirt_{tag}", (sx * 1.505, 0.0, 0.880), r1, r2, 0.11, 20, mats["iron"],
            rot=(0.0, math.pi * 0.5, 0.0), bevel=0.005, uv_weight=0.75,
        )
        bm_db = bmesh.new()
        rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
        for k in range(12):
            a = 2.0 * math.pi * (k / 12.0)
            bmesh.ops.create_cone(
                bm_db, cap_ends=True, segments=6, radius1=0.011, radius2=0.011,
                depth=0.032, matrix=Matrix.Translation((sx * 1.505, math.cos(a) * 0.258, 0.880 + math.sin(a) * 0.258)) @ rot_y,
            )
        b._finish_bm(f"dome_skirt_bolts_{tag}", bm_db, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.25)
        # Riveted girth clamp band over concrete bund wall + curved steel saddle cradle + baseplate
        _add_tank_girth_band(b, f"bund_clamp_{tag}", sx * 1.73, 0.880, 0.232, 0.056, mats["iron"], mats["socket_steel"], n_rivs=12)
        _add_saddle_cradle_x(b, f"pipe_saddle_{tag}", sx * 1.82, 0.880, 0.205, mats["iron"], half_t=0.095)
        b.add_box(f"pipe_saddle_plate_{tag}", (sx * 1.82, 0.0, 0.684), (0.22, 0.34, 0.032), mats["iron"], bevel=0.005, uv_weight=0.55)
    b.add_standard_pipe_socket("pipe_socket_L", (-1.480, 0.00, 0.880), (-1.0, 0.0, 0.0), 0.580, mats["socket_steel"], mats["iron"], mats["socket_steel"], soot_bore)
    b.add_standard_pipe_socket("pipe_socket_R", ( 1.480, 0.00, 0.880), ( 1.0, 0.0, 0.0), 0.580, mats["socket_steel"], mats["iron"], mats["socket_steel"], soot_bore)

    # Hero inline crimson-red 5-spoke shutoff valve (front-facing on +X export manifold, 100% unobstructed)
    b.add_cylinder("red_valve_bonnet", (1.73, -0.235, 0.880), 0.074, 0.058, 0.11, 14, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.005, uv_weight=0.55)
    b.add_cyl_between("red_valve_stem", (1.73, -0.28, 0.880), (1.73, -0.355, 0.880), 0.024, 0.024, 10, mats["socket_steel"], uv_weight=0.25)
    b.add_spoked_handwheel(
        "red_shutoff_valve", (1.73, -0.368, 0.880), radius=0.145, axis="Y",
        mat_wheel=mats["red_valve"], mat_stem=mats["iron"], spokes=5, uv_weight=2.8,
    )
    # Left underside drain elbow tucked cleanly inside bund
    b.add_swept_pipe(
        "drain_elbow",
        [(-0.74, -0.18, 0.44), (-0.74, -0.18, 0.26), (-0.48, -0.18, 0.26)],
        radius=0.052, segs=10, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.075, flanges=True, uv_weight=0.65,
    )

    # 5. Top Grating Catwalk, Tubular Railings, Front-Right Ladder, Vent Stack & Fill Hatch
    cw_z = 1.78
    cw_x0, cw_x1 = -1.20, 1.14
    cw_y0, cw_y1 = -0.34, 0.34
    b.add_box("catwalk_deck", (0.5 * (cw_x0 + cw_x1), 0.0, cw_z), (cw_x1 - cw_x0, cw_y1 - cw_y0, 0.044), mats["iron"], bevel=0.005, uv_weight=2.4)
    # 8 stanchion support legs rooted solidly into upper tank barrel
    for sx in (-1.08, -0.36, 0.36, 1.04):
        for sy in (-0.30, 0.30):
            b.add_cyl_between(f"cw_leg_{sx:+.2f}_{sy:+.2f}", (sx, sy, 1.56), (sx, sy, cw_z), 0.020, 0.020, 6, mats["iron"], uv_weight=0.22)

    # Tubular safety railings (open entry gap on front -Y at X=+0.34..+0.70 for ladder)
    r_mid, r_top = cw_z + 0.17, cw_z + 0.34
    rail_posts_back = [(-1.20, cw_y1), (-0.60, cw_y1), (0.0, cw_y1), (0.60, cw_y1), (1.14, cw_y1)]
    rail_posts_front = [(-1.20, cw_y0), (-0.60, cw_y0), (0.0, cw_y0), (0.34, cw_y0), (0.70, cw_y0), (1.14, cw_y0)]
    for tag, plist in (("B", rail_posts_back), ("F", rail_posts_front)):
        for pi, (px, py) in enumerate(plist):
            b.add_cyl_between(f"rl_p{tag}_{pi}", (px, py, cw_z + 0.02), (px, py, r_top), 0.015, 0.015, 6, mats["iron"], uv_weight=0.18)
    for hz in (r_mid, r_top):
        b.add_cyl_between(f"rl_B_{hz:.2f}", (cw_x0, cw_y1, hz), (cw_x1, cw_y1, hz), 0.014, 0.014, 6, mats["iron"], uv_weight=0.35)
        b.add_cyl_between(f"rl_FL_{hz:.2f}", (cw_x0, cw_y0, hz), (0.34, cw_y0, hz), 0.014, 0.014, 6, mats["iron"], uv_weight=0.25)
        b.add_cyl_between(f"rl_FR_{hz:.2f}", (0.70, cw_y0, hz), (cw_x1, cw_y0, hz), 0.014, 0.014, 6, mats["iron"], uv_weight=0.16)
        b.add_cyl_between(f"rl_L_{hz:.2f}", (cw_x0, cw_y0, hz), (cw_x0, cw_y1, hz), 0.014, 0.014, 6, mats["iron"], uv_weight=0.18)
        b.add_cyl_between(f"rl_R_{hz:.2f}", (cw_x1, cw_y0, hz), (cw_x1, cw_y1, hz), 0.014, 0.014, 6, mats["iron"], uv_weight=0.18)

    # Front-right vertical access ladder (X=+0.52, Y=-0.78, Z=0.18..2.12)
    lx0, lx1, ly = 0.36, 0.68, -0.78
    for ltag, lx in (("L", lx0), ("R", lx1)):
        b.add_cyl_between(f"lad_st_{ltag}", (lx, ly, 0.18), (lx, ly, r_top), 0.018, 0.018, 8, mats["iron"], uv_weight=0.30)
        b.add_cyl_between(f"lad_top_{ltag}", (lx, ly, r_top), (lx, cw_y0, r_top), 0.016, 0.016, 6, mats["iron"], uv_weight=0.16)
        for tz in (0.48, 0.96, 1.44, cw_z):
            ty_tank = -max(0.32, math.sqrt(max(0.0, tank_r ** 2 - (tz - tank_z) ** 2))) if abs(tz - tank_z) < tank_r else cw_y0
            b.add_cyl_between(f"lad_br_{ltag}_{tz:.2f}", (lx, ly, tz), (lx, ty_tank, tz), 0.014, 0.014, 6, mats["iron"], uv_weight=0.12)
    for ri in range(11):
        rz = 0.32 + ri * 0.165
        b.add_cyl_between(f"lad_rg_{ri}", (lx0, ly, rz), (lx1, ly, rz), 0.012, 0.012, 6, mats["pipe"], uv_weight=0.12)

    # Left-top bolted pressure-relief vent stack w/ rain cap (X=-0.88)
    vx = -0.88
    b.add_cylinder("vent_flange", (vx, 0.0, cw_z + 0.04), 0.175, 0.168, 0.044, 18, mats["iron"], bevel=0.004, uv_weight=0.65)
    b.add_cylinder("vent_riser", (vx, 0.0, cw_z + 0.27), 0.090, 0.088, 0.44, 18, mats["pipe"], bevel=0.004, uv_weight=0.95)
    b.add_cylinder("vent_rim", (vx, 0.0, cw_z + 0.49), 0.108, 0.108, 0.028, 18, mats["iron"], bevel=0.003, uv_weight=0.35)
    for k in range(4):
        a = k * (math.pi * 0.5) + math.pi * 0.25
        b.add_cyl_between(f"vent_st_{k}", (vx + math.cos(a) * 0.082, math.sin(a) * 0.082, cw_z + 0.47), (vx + math.cos(a) * 0.105, math.sin(a) * 0.105, cw_z + 0.55), 0.013, 0.013, 6, mats["iron"], uv_weight=0.10)
    b.add_cylinder("vent_cap", (vx, 0.0, cw_z + 0.56), 0.148, 0.055, 0.056, 18, mats["iron"], bevel=0.005, uv_weight=0.65)

    # Right-top bolted fill hatch + locking wheel (X=+0.84)
    hx = 0.84
    b.add_cylinder("hatch_collar", (hx, 0.0, cw_z + 0.06), 0.205, 0.198, 0.082, 20, mats["iron"], bevel=0.005, uv_weight=0.75)
    b.add_cylinder("hatch_lid", (hx, 0.0, cw_z + 0.12), 0.220, 0.192, 0.048, 20, mats["pipe"], bevel=0.005, uv_weight=0.80)
    b.add_spoked_handwheel("hatch_wheel", (hx, 0.0, cw_z + 0.21), radius=0.112, axis="Z", mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=4, uv_weight=0.95)

    # 6. Pass-1 Sculpted Wind-Draped Arctic Snow Drifts (tank shoulders, bund rims & trough corners)
    sn = mats["snow"]
    for sx0, sx1, ph in ((-1.14, -0.48, 0.2), (-0.38, 0.34, 1.1), (0.48, 1.14, 2.0)):
        _add_barrel_shoulder_snow(b, f"snow_shF_{sx0:+.2f}", sx0, sx1, -1.0, tank_z, tank_r, sn, ph)
        _add_barrel_shoulder_snow(b, f"snow_shB_{sx0:+.2f}", sx0, sx1,  1.0, tank_z, tank_r, sn, ph + 0.7)
    # Bund end-wall & cutaway top-rim snow fillets
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        _add_step_snow_drift(b, f"snow_bund_end_{tag}F", (sx * 1.82, -0.82, 0.68), (sx * 1.82, -0.25, 0.68), (-sx, 0, 0), 0.14, 0.042, 0.5 + sx * 0.3, sn)
        _add_step_snow_drift(b, f"snow_bund_end_{tag}B", (sx * 1.82,  0.25, 0.68), (sx * 1.82,  0.82, 0.68), (-sx, 0, 0), 0.14, 0.042, 1.3 + sx * 0.3, sn)
        _add_step_snow_drift(b, f"snow_bund_in_{tag}F", (sx * 1.62, -0.98, 0.18), (sx * 1.62, -0.32, 0.18), (-sx, 0, 0), 0.18, 0.046, 0.9, sn)
        _add_step_snow_drift(b, f"snow_bund_in_{tag}B", (sx * 1.62,  0.32, 0.18), (sx * 1.62,  0.98, 0.18), (-sx, 0, 0), 0.18, 0.042, 1.7, sn)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        _add_step_snow_drift(b, f"snow_curb_{tag}", (-0.76, sy * 1.22, 0.30), (0.76, sy * 1.22, 0.30), (0, -sy, 0), 0.12, 0.036, 0.8 + sy * 0.3, sn)

    out_glb = b.finalize_and_bake(
        stem="bld_reserve_tank",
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
    build_hero_reserve_tank()
