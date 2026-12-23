#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #7: Isolation Valve (`bld_valve`).

Engineered for 1:1 parity with docs/concepts/assets/bld_valve_turnaround.jpg AND
exact 0.0 mm inline pipe-port mating coherence with `bld_pipe` and `bld_heated_pipe`:
  - Pipe centerline Z = 0.880 m, outer barrel r = 0.205 m, dark soot-black bore r = 0.156 m,
    12-bolt circular end-flanges r_out = 0.268 m at X = ±0.90 (total span 1.908 m)
  - Two-tier stepped chamfered poured-concrete plinth (Z = 0.00..0.28 m, 1.44×1.14 m)
  - Heavy octagonal-chamfered poured-concrete valve vault (Z = 0.28..1.30 m, 1.32×1.00 m)
  - Twin wrap-around riveted dark-iron straps (X = ±0.38) + 4 bolted corner armor plates
  - Bolted circular wall-penetration flange collars flush on X = ±0.66 vault sidewalls
  - Front (-Y) recessed chamfered-octagon dark-iron instrument bay w/ antique-brass backlit
    hero center gauge + 3 smaller dials + lower-center brass regulator knob
  - Rear (+Y) bolted hinged cast-iron maintenance door w/ twin horizontal straps & D-handle
  - Top bolted domed cast-iron bonnet + sleek horizontal 5-spoke cast-iron handwheel

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_valve.py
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


def _oct_ring(hx: float, hy: float, ch: float, z: float):
    """8 vertices CCW in XY for chamfered rectangle centered at (0, 0)."""
    return [
        ( hx, -hy + ch, z),
        ( hx,  hy - ch, z),
        ( hx - ch,  hy, z),
        (-hx + ch,  hy, z),
        (-hx,  hy - ch, z),
        (-hx, -hy + ch, z),
        (-hx + ch, -hy, z),
        ( hx - ch, -hy, z),
    ]


def _add_chamfered_vault(b: HeroSceneBuilder, name: str, mat_conc):
    """Heavy octagonal-chamfered brutalist concrete valve vault (Z=0.28..1.30)."""
    r_bot = _oct_ring(0.66, 0.50, 0.13, 0.28)
    r_mid = _oct_ring(0.66, 0.50, 0.13, 1.18)
    r_top = _oct_ring(0.54, 0.38, 0.10, 1.30)
    bm = bmesh.new()
    vb = [bm.verts.new(p) for p in r_bot]
    vm = [bm.verts.new(p) for p in r_mid]
    vt = [bm.verts.new(p) for p in r_top]
    for i in range(8):
        inext = (i + 1) % 8
        bm.faces.new((vb[i], vb[inext], vm[inext], vm[i]))
        bm.faces.new((vm[i], vm[inext], vt[inext], vt[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=26.0, uv_weight=3.2)


def _add_wrap_strap_x(b: HeroSceneBuilder, name: str, cx: float, width_x: float, mat_iron, mat_bolt):
    """Continuous riveted steel strap wrapping front wall, 45° chamfers, roof & back wall."""
    # Inner profile follows exact vault surface; outer profile offset outward by 0.026 m
    n45 = 0.026 / math.sqrt(2.0)
    inner_pts = [
        (-0.498, 0.28),
        (-0.498, 1.18),
        (-0.38,  1.298),
        ( 0.38,  1.298),
        ( 0.498, 1.18),
        ( 0.498, 0.28),
    ]
    outer_pts = [
        (-0.526, 0.28),
        (-0.526, 1.18 + n45 * 0.42),
        (-0.38 - n45 * 0.42, 1.326),
        ( 0.38 + n45 * 0.42, 1.326),
        ( 0.526, 1.18 + n45 * 0.42),
        ( 0.526, 0.28),
    ]
    bm = bmesh.new()
    hx = width_x * 0.5
    vi_l = [bm.verts.new((cx - hx, y, z)) for y, z in inner_pts]
    vi_r = [bm.verts.new((cx + hx, y, z)) for y, z in inner_pts]
    vo_l = [bm.verts.new((cx - hx, y, z)) for y, z in outer_pts]
    vo_r = [bm.verts.new((cx + hx, y, z)) for y, z in outer_pts]
    for i in range(len(inner_pts) - 1):
        bm.faces.new((vo_l[i], vo_r[i], vo_r[i + 1], vo_l[i + 1]))
        bm.faces.new((vi_r[i], vi_l[i], vi_l[i + 1], vi_r[i + 1]))
        bm.faces.new((vi_l[i], vo_l[i], vo_l[i + 1], vi_l[i + 1]))
        bm.faces.new((vo_r[i], vi_r[i], vi_r[i + 1], vo_r[i + 1]))
    bm.faces.new((vi_l[0], vi_r[0], vo_r[0], vo_l[0]))
    bm.faces.new((vo_l[-1], vo_r[-1], vi_r[-1], vi_l[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_iron, smooth_angle_deg=35.0, uv_weight=1.15)

    # Wider lower base strap shoes on front (-Y) and back (+Y)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_box(f"{name}_shoe_{tag}", (cx, sy * 0.514, 0.37), (0.18, 0.044, 0.18), mat_iron, bevel=0.005, uv_weight=0.55)

    # Hex rivets along front, back, chamfers & roof
    bm_bl = bmesh.new()
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for sy in (-1.0, 1.0):
        for rz in (0.32, 0.42, 0.58, 0.78, 0.98, 1.13):
            dx_off = 0.062 if rz < 0.46 else 0.042
            y_pos = sy * (0.538 if rz < 0.46 else 0.529)
            for dx in (-dx_off, dx_off):
                bmesh.ops.create_cone(
                    bm_bl, cap_ends=True, segments=6, radius1=0.011, radius2=0.011,
                    depth=0.014, matrix=Matrix.Translation((cx + dx, y_pos, rz)) @ rot_y,
                )
        # Bevel rivets
        rot_45 = Matrix.Rotation(sy * math.pi * 0.25, 4, "X")
        for dx in (-0.042, 0.042):
            bmesh.ops.create_cone(
                bm_bl, cap_ends=True, segments=6, radius1=0.010, radius2=0.010,
                depth=0.014, matrix=Matrix.Translation((cx + dx, sy * 0.462, 1.262)) @ rot_45,
            )
    # Roof rivets
    for ry in (-0.28, 0.0, 0.28):
        for dx in (-0.042, 0.042):
            bmesh.ops.create_cone(
                bm_bl, cap_ends=True, segments=6, radius1=0.010, radius2=0.010,
                depth=0.014, matrix=Matrix.Translation((cx + dx, ry, 1.329)),
            )
    b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.25)


def _add_corner_armor_plate(b: HeroSceneBuilder, name: str, sx: float, sy: float, mat_iron, mat_bolt):
    """L-shaped bolted steel corner armor wrapping each 45° chamfered lower vault corner."""
    pts_in = [
        (sx * 0.658, sy * 0.27),
        (sx * 0.658, sy * 0.37),
        (sx * 0.53,  sy * 0.498),
        (sx * 0.43,  sy * 0.498),
    ]
    n45 = 0.026 / math.sqrt(2.0)
    pts_out = [
        (sx * 0.684, sy * 0.27),
        (sx * 0.684, sy * (0.37 + n45 * 0.42)),
        (sx * (0.53 + n45 * 0.42), sy * 0.524),
        (sx * 0.43,  sy * 0.524),
    ]
    if sx * sy < 0:
        pts_in = list(reversed(pts_in))
        pts_out = list(reversed(pts_out))
    z0, z1 = 0.28, 0.46
    bm = bmesh.new()
    vi_b = [bm.verts.new((x, y, z0)) for x, y in pts_in]
    vi_t = [bm.verts.new((x, y, z1)) for x, y in pts_in]
    vo_b = [bm.verts.new((x, y, z0)) for x, y in pts_out]
    vo_t = [bm.verts.new((x, y, z1)) for x, y in pts_out]
    for i in range(3):
        bm.faces.new((vo_b[i], vo_b[i + 1], vo_t[i + 1], vo_t[i]))
        bm.faces.new((vi_b[i + 1], vi_b[i], vi_t[i], vi_t[i + 1]))
        bm.faces.new((vo_t[i], vo_t[i + 1], vi_t[i + 1], vi_t[i]))
        bm.faces.new((vi_b[i], vi_b[i + 1], vo_b[i + 1], vo_b[i]))
    bm.faces.new((vi_b[0], vo_b[0], vo_t[0], vi_t[0]))
    bm.faces.new((vo_b[-1], vi_b[-1], vi_t[-1], vo_t[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_iron, smooth_angle_deg=35.0, uv_weight=0.55)

    bm_bl = bmesh.new()
    rot_x = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for rz in (0.325, 0.415):
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=0.011, radius2=0.011,
            depth=0.014, matrix=Matrix.Translation((sx * 0.688, sy * 0.315, rz)) @ rot_x,
        )
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=0.011, radius2=0.011,
            depth=0.014, matrix=Matrix.Translation((sx * 0.480, sy * 0.528, rz)) @ rot_y,
        )
    b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.18)


def _add_hollow_pipe_x(b: HeroSceneBuilder, name: str, x0: float, x1: float, cz: float,
                       r_out: float, r_in: float, bore_depth: float, mat_outer, mat_bore,
                       segs: int = 24, open_side: str = "both"):
    """Horizontal pipe stub along X with recessed soot-black circular bore(s)."""
    bm_out = bmesh.new()
    rings_o = [
        [bm_out.verts.new((xx, math.cos(2.0 * math.pi * s / segs) * r_out, cz + math.sin(2.0 * math.pi * s / segs) * r_out)) for s in range(segs)]
        for xx in (x0, x1)
    ]
    for s in range(segs):
        sn = (s + 1) % segs
        bm_out.faces.new((rings_o[0][s], rings_o[1][s], rings_o[1][sn], rings_o[0][sn]))

    if open_side in ("both", "L"):
        lip_l = [bm_out.verts.new((x0, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in)) for s in range(segs)]
        for s in range(segs):
            sn = (s + 1) % segs
            bm_out.faces.new((rings_o[0][sn], lip_l[sn], lip_l[s], rings_o[0][s]))
    else:
        bm_out.faces.new(list(reversed(rings_o[0])))

    if open_side in ("both", "R"):
        lip_r = [bm_out.verts.new((x1, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in)) for s in range(segs)]
        for s in range(segs):
            sn = (s + 1) % segs
            bm_out.faces.new((rings_o[1][s], lip_r[s], lip_r[sn], rings_o[1][sn]))
    else:
        bm_out.faces.new(rings_o[1])

    b._finish_bm(f"{name}_shell", bm_out, mat_outer, smooth_angle_deg=52.0, uv_weight=1.45)

    specs = []
    if open_side in ("both", "L"):
        specs.append(("L", x0, x0 + bore_depth, x0 + bore_depth, -1.0))
    if open_side in ("both", "R"):
        specs.append(("R", x1 - bore_depth, x1, x1 - bore_depth, 1.0))

    for tag, xa, xb, cap_x, want_nx in specs:
        bm_w = bmesh.new()
        r0 = [bm_w.verts.new((xa, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in)) for s in range(segs)]
        r1 = [bm_w.verts.new((xb, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in)) for s in range(segs)]
        for s in range(segs):
            sn = (s + 1) % segs
            bm_w.faces.new((r0[sn], r1[sn], r1[s], r0[s]))
        obj_w = b._finish_bm(f"{name}_bore_{tag}", bm_w, mat_bore, smooth_angle_deg=45.0, uv_weight=0.65)
        bm_fix = bmesh.new()
        bm_fix.from_mesh(obj_w.data)
        to_flip = [f for f in bm_fix.faces if f.normal.dot(Vector((0.0, -f.calc_center_median().y, cz - f.calc_center_median().z))) < 0.0]
        if to_flip:
            bmesh.ops.reverse_faces(bm_fix, faces=to_flip)
            bm_fix.to_mesh(obj_w.data)
            obj_w.data.update()
        bm_fix.free()

        bm_c = bmesh.new()
        rc = [bm_c.verts.new((cap_x, math.cos(2.0 * math.pi * s / segs) * (r_in + 0.004), cz + math.sin(2.0 * math.pi * s / segs) * (r_in + 0.004))) for s in range(segs)]
        bm_c.faces.new(rc if want_nx > 0.0 else list(reversed(rc)))
        obj_c = b._finish_bm(f"{name}_baffle_{tag}", bm_c, mat_bore, smooth_angle_deg=35.0, uv_weight=0.40)
        bm_cfix = bmesh.new()
        bm_cfix.from_mesh(obj_c.data)
        c_flip = [f for f in bm_cfix.faces if f.normal.x * want_nx < 0.0]
        if c_flip:
            bmesh.ops.reverse_faces(bm_cfix, faces=c_flip)
            bm_cfix.to_mesh(obj_c.data)
            obj_c.data.update()
        bm_cfix.free()


def _add_annular_flange_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_in: float,
                          r_out: float, width: float, n_bolts: int, mat_flange, mat_bolt,
                          segs: int = 24, bolt_rad: float = 0.016, mat_bore=None):
    """Hollow circular bolted end-flange ring aligned along X with offset dark bore."""
    x0, x1 = cx - width * 0.5, cx + width * 0.5
    bm = bmesh.new()
    o0, o1, i0, i1 = [], [], [], []
    for s in range(segs):
        a = 2.0 * math.pi * (s / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        o0.append(bm.verts.new((x0, ca * r_out, cz + sa * r_out)))
        o1.append(bm.verts.new((x1, ca * r_out, cz + sa * r_out)))
        i0.append(bm.verts.new((x0, ca * r_in, cz + sa * r_in)))
        i1.append(bm.verts.new((x1, ca * r_in, cz + sa * r_in)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((o0[s], o1[s], o1[sn], o0[sn]))
        if mat_bore is None:
            bm.faces.new((i0[sn], i1[sn], i1[s], i0[s]))
        bm.faces.new((o0[sn], i0[sn], i0[s], o0[s]))
        bm.faces.new((o1[s], i1[s], i1[sn], o1[sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_flange, smooth_angle_deg=42.0, uv_weight=1.10)

    if mat_bore is not None:
        bm_in = bmesh.new()
        w0 = [bm_in.verts.new((x0, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in)) for s in range(segs)]
        w1 = [bm_in.verts.new((x1, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in)) for s in range(segs)]
        for s in range(segs):
            sn = (s + 1) % segs
            bm_in.faces.new((w0[sn], w1[sn], w1[s], w0[s]))
        obj_in = b._finish_bm(f"{name}_bore", bm_in, mat_bore, smooth_angle_deg=45.0, uv_weight=0.45)
        bm_fx = bmesh.new()
        bm_fx.from_mesh(obj_in.data)
        to_flip = [f for f in bm_fx.faces if f.normal.dot(Vector((0.0, -f.calc_center_median().y, cz - f.calc_center_median().z))) < 0.0]
        if to_flip:
            bmesh.ops.reverse_faces(bm_fx, faces=to_flip)
            bm_fx.to_mesh(obj_in.data)
            obj_in.data.update()
        bm_fx.free()

    bm_bl = bmesh.new()
    rb = 0.5 * (r_in + r_out) + bolt_rad * 0.65
    rot_m = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for k in range(n_bolts):
        a = 2.0 * math.pi * (k / float(n_bolts))
        by = math.cos(a) * rb
        bz = cz + math.sin(a) * rb
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=bolt_rad, radius2=bolt_rad,
            depth=width + 0.040, matrix=Matrix.Translation((cx, by, bz)) @ rot_m,
        )
    b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.40)


def _add_annular_ring_y(b: HeroSceneBuilder, name: str, cx: float, y0: float, y1: float, cz: float,
                        r_in: float, r_out: float, mat_ring, segs: int = 24, uv_weight: float = 1.2):
    bm = bmesh.new()
    o0, o1, i0, i1 = [], [], [], []
    for s in range(segs):
        a = 2.0 * math.pi * (s / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        o0.append(bm.verts.new((cx + ca * r_out, y0, cz + sa * r_out)))
        o1.append(bm.verts.new((cx + ca * r_out, y1, cz + sa * r_out)))
        i0.append(bm.verts.new((cx + ca * r_in, y0, cz + sa * r_in)))
        i1.append(bm.verts.new((cx + ca * r_in, y1, cz + sa * r_in)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((o0[s], o0[sn], o1[sn], o1[s]))
        bm.faces.new((i0[sn], i0[s], i1[s], i1[sn]))
        bm.faces.new((o0[s], i0[s], i0[sn], o0[sn]))
        bm.faces.new((o1[sn], i1[sn], i1[s], o1[s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_ring, smooth_angle_deg=42.0, uv_weight=uv_weight)


def _oct_xz(hx: float, hz: float, ch: float, y: float, cz: float):
    return [
        ( hx, y, cz - hz + ch),
        ( hx, y, cz + hz - ch),
        ( hx - ch, y, cz + hz),
        (-hx + ch, y, cz + hz),
        (-hx, y, cz + hz - ch),
        (-hx, y, cz - hz + ch),
        (-hx + ch, y, cz - hz),
        ( hx - ch, y, cz - hz),
    ]


def _add_oct_frame_y(b: HeroSceneBuilder, name: str, y_back: float, y_front: float, cz: float,
                     hx_out: float, hz_out: float, ch_out: float,
                     hx_in: float, hz_in: float, ch_in: float, mat_frame, mat_bolt):
    """Chamfered octagonal bezel frame on -Y wall with recessed opening."""
    ob = _oct_xz(hx_out, hz_out, ch_out, y_back, cz)
    of = _oct_xz(hx_out, hz_out, ch_out, y_front, cz)
    ib = _oct_xz(hx_in, hz_in, ch_in, y_back, cz)
    iff = _oct_xz(hx_in, hz_in, ch_in, y_front, cz)
    bm = bmesh.new()
    vob = [bm.verts.new(p) for p in ob]
    vof = [bm.verts.new(p) for p in of]
    vib = [bm.verts.new(p) for p in ib]
    vif = [bm.verts.new(p) for p in iff]
    for i in range(8):
        inext = (i + 1) % 8
        bm.faces.new((vob[i], vob[inext], vof[inext], vof[i]))
        bm.faces.new((vif[i], vif[inext], vib[inext], vib[i]))
        bm.faces.new((vof[i], vof[inext], vif[inext], vif[i]))
        bm.faces.new((vib[i], vib[inext], vob[inext], vob[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_frame, smooth_angle_deg=35.0, uv_weight=1.45)

    bm_bl = bmesh.new()
    rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for p_o, p_i in zip(of, iff):
        mx = 0.5 * (p_o[0] + p_i[0])
        mz = 0.5 * (p_o[2] + p_i[2])
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=0.009, radius2=0.009,
            depth=0.014, matrix=Matrix.Translation((mx, y_front - 0.004, mz)) @ rot_x,
        )
    b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.22)


def _add_bonnet_dome(b: HeroSceneBuilder, name: str, z_base: float, mat_iron, mat_bolt):
    """Bolted cast-iron domed valve bonnet bell + packing gland + hex nut + threaded stem."""
    b.add_cylinder(f"{name}_flange", (0.0, 0.0, z_base + 0.026), 0.255, 0.248, 0.052, 24, mat_iron, bevel=0.005, uv_weight=1.10)
    bm_bl = bmesh.new()
    for k in range(10):
        a = 2.0 * math.pi * (k / 10.0)
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
            depth=0.022, matrix=Matrix.Translation((math.cos(a) * 0.224, math.sin(a) * 0.224, z_base + 0.056)),
        )
    b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.25)

    # Smooth 4-ring lathe dome
    profile = [
        (0.205, z_base + 0.050),
        (0.198, z_base + 0.112),
        (0.162, z_base + 0.172),
        (0.105, z_base + 0.214),
        (0.088, z_base + 0.226),
    ]
    segs = 24
    bm = bmesh.new()
    rings = [
        [bm.verts.new((math.cos(2.0 * math.pi * s / segs) * r, math.sin(2.0 * math.pi * s / segs) * r, z)) for s in range(segs)]
        for r, z in profile
    ]
    for ri in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[ri][s], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][s]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"{name}_bell", bm, mat_iron, smooth_angle_deg=55.0, uv_weight=1.35)

    b.add_cylinder(f"{name}_collar", (0.0, 0.0, z_base + 0.245), 0.088, 0.082, 0.052, 20, mat_bolt, bevel=0.004, uv_weight=0.45)
    b.add_cylinder(f"{name}_packnut", (0.0, 0.0, z_base + 0.292), 0.068, 0.068, 0.048, 6, mat_iron, bevel=0.004, uv_weight=0.35)
    b.add_cylinder(f"{name}_spindle", (0.0, 0.0, z_base + 0.40), 0.028, 0.028, 0.24, 14, mat_bolt, bevel=0.003, uv_weight=0.50)
    # Subtle rising thread ribs
    for tz in (z_base + 0.46, z_base + 0.48, z_base + 0.50):
        b.add_cylinder(f"{name}_thr_{tz:.2f}", (0.0, 0.0, tz), 0.032, 0.032, 0.011, 14, mat_iron, uv_weight=0.14)


def _add_valve_handwheel_z(b: HeroSceneBuilder, name: str, cz: float, radius: float, tube_r: float,
                          mat_wheel, mat_hub, spokes: int = 5):
    """Sleek horizontal 5-spoke cast-iron wheel centered around Z axis."""
    major_s, minor_s = 32, 12
    bm = bmesh.new()
    rings = []
    for i in range(major_s):
        th = 2.0 * math.pi * (i / float(major_s))
        ct, st = math.cos(th), math.sin(th)
        rings.append([
            bm.verts.new((
                ct * (radius + math.cos(2.0 * math.pi * j / minor_s) * tube_r),
                st * (radius + math.cos(2.0 * math.pi * j / minor_s) * tube_r),
                cz + math.sin(2.0 * math.pi * j / minor_s) * tube_r,
            ))
            for j in range(minor_s)
        ])
    for i in range(major_s):
        r0, r1 = rings[i], rings[(i + 1) % major_s]
        for j in range(minor_s):
            jn = (j + 1) % minor_s
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    for s in range(spokes):
        a = 2.0 * math.pi * (s / float(spokes))
        v1 = Vector((math.cos(a) * radius * 0.96, math.sin(a) * radius * 0.96, 0.0))
        q = Vector((0, 0, 1)).rotation_difference(v1.normalized())
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=8, radius1=0.022, radius2=0.017,
            depth=v1.length, matrix=Matrix.Translation(Vector((0.0, 0.0, cz)) + v1 * 0.5) @ q.to_matrix().to_4x4(),
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"{name}_wheel", bm, mat_wheel, smooth_angle_deg=55.0, uv_weight=3.2)
    b.add_cylinder(f"{name}_hub", (0.0, 0.0, cz), 0.068, 0.062, 0.058, 16, mat_hub, bevel=0.004, uv_weight=0.55)


def _add_step_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward_dir, depth: float,
                         peak_h: float, phase: float, mat_snow, n_len: int = 14, n_prof: int = 6):
    """Organic wind-draped triangular/convex snow fillet seated cleanly into a riser/ledge corner."""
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
            d_out = depth * env * s
            h_up = peak_h * env * ((1.0 - s) ** 1.15) * (1.0 + 0.18 * math.sin(math.pi * s))
            pts.append(bp + out * d_out + up * h_up)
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.85)


def build_hero_valve():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_valve_v2_")
    mats = create_bunker_materials(tmp_dir)

    bore_mat = bpy.data.materials.new("Mat_Valve_Dark_Bore")
    bore_mat.use_nodes = True
    bsdf_br = next(n for n in bore_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_br.inputs["Base Color"].default_value = (0.012, 0.015, 0.018, 1.0)
    bsdf_br.inputs["Roughness"].default_value = 0.96
    bsdf_br.inputs["Metallic"].default_value = 0.02
    mats["dark_bore"] = bore_mat

    dial_mat = bpy.data.materials.new("Mat_Valve_Dial_Glow")
    dial_mat.use_nodes = True
    bsdf_em = next(n for n in dial_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_em.inputs["Base Color"].default_value = (0.85, 0.80, 0.68, 1.0)
    bsdf_em.inputs["Roughness"].default_value = 0.32
    bsdf_em.inputs["Metallic"].default_value = 0.0
    bsdf_em.inputs["Emission Color"].default_value = (1.0, 0.82, 0.52, 1.0)
    bsdf_em.inputs["Emission Strength"].default_value = 0.85
    mats["dial_glow"] = dial_mat

    b = HeroSceneBuilder("bld_valve")

    # 1. Two-tier stepped chamfered poured-concrete plinth (Z = 0.00..0.28, inside ±0.78×±0.65m collision)
    b.add_box("plinth_t1", (0.0, 0.0, 0.07), (1.54, 1.24, 0.14), mats["concrete"], bevel=0.014, uv_weight=2.1)
    b.add_box("plinth_t2", (0.0, 0.0, 0.21), (1.42, 1.12, 0.14), mats["concrete"], bevel=0.014, uv_weight=1.9)

    # 2. Octagonal-chamfered poured-concrete valve vault (Z = 0.28..1.30)
    _add_chamfered_vault(b, "vault_body", mats["concrete"])

    # 3. Twin wrap-around riveted steel straps (X = ±0.38) & 4 corner armor plates
    _add_wrap_strap_x(b, "strap_L", -0.38, 0.14, mats["iron"], mats["pipe"])
    _add_wrap_strap_x(b, "strap_R",  0.38, 0.14, mats["iron"], mats["pipe"])
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tag = ("R" if sx > 0 else "L") + ("B" if sy > 0 else "F")
            _add_corner_armor_plate(b, f"corner_{tag}", sx, sy, mats["iron"], mats["pipe"])

    # 4. Coherent inline hollow-bore pipe stubs & 12-bolt flanges (exact Z=0.880 m mate!)
    pipe_z = 0.88
    _add_hollow_pipe_x(b, "stub_L", -0.92, -0.60, pipe_z, 0.205, 0.156, 0.24, mats["steel"], mats["dark_bore"], segs=24, open_side="L")
    _add_hollow_pipe_x(b, "stub_R",  0.60,  0.92, pipe_z, 0.205, 0.156, 0.24, mats["steel"], mats["dark_bore"], segs=24, open_side="R")
    _add_annular_flange_x(b, "flange_L", -0.90, pipe_z, 0.162, 0.268, 0.068, 12, mats["pipe"], mats["iron"], segs=24, bolt_rad=0.016, mat_bore=mats["dark_bore"])
    _add_annular_flange_x(b, "flange_R",  0.90, pipe_z, 0.162, 0.268, 0.068, 12, mats["pipe"], mats["iron"], segs=24, bolt_rad=0.016, mat_bore=mats["dark_bore"])
    # Flush bolted wall-penetration collars on X = ±0.66 vault sidewalls
    _add_annular_flange_x(b, "wall_col_L", -0.665, pipe_z, 0.202, 0.258, 0.044, 12, mats["iron"], mats["pipe"], segs=24, bolt_rad=0.011)
    _add_annular_flange_x(b, "wall_col_R",  0.665, pipe_z, 0.202, 0.258, 0.044, 12, mats["iron"], mats["pipe"], segs=24, bolt_rad=0.011)

    # 5. Front (-Y) recessed chamfered-octagon instrument bay & 4 pressure gauges
    bay_z = 0.80
    b.add_box("inst_backing", (0.0, -0.508, bay_z), (0.48, 0.022, 0.38), mats["iron"], bevel=0.005, uv_weight=1.35)
    _add_oct_frame_y(b, "inst_frame", -0.495, -0.542, bay_z, 0.27, 0.22, 0.075, 0.21, 0.165, 0.052, mats["pipe"], mats["iron"])
    # Hero center pressure gauge (antique brass bezel + restrained backlit glowing dial)
    _add_annular_ring_y(b, "dial_hero_ring", 0.0, -0.546, -0.512, 0.86, 0.088, 0.108, mats["brass"], segs=24, uv_weight=1.2)
    b.add_cylinder("dial_hero_face", (0.0, -0.530, 0.86), 0.090, 0.090, 0.012, 24, mats["dial_glow"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=5.8)
    # 3 smaller gauges
    for gname, gx, gz, r_in, r_out, bmat, uw in (
        ("dial_ul", -0.168, 0.88, 0.040, 0.052, mats["iron"],  2.4),
        ("dial_ur",  0.168, 0.88, 0.040, 0.052, mats["iron"],  2.4),
        ("dial_lr",  0.138, 0.72, 0.054, 0.068, mats["brass"], 3.0),
    ):
        _add_annular_ring_y(b, f"{gname}_ring", gx, -0.540, -0.512, gz, r_in, r_out, bmat, segs=18, uv_weight=0.7)
        b.add_cylinder(f"{gname}_face", (gx, -0.526, gz), r_in + 0.002, r_in + 0.002, 0.010, 18, mats["pipe"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=uw)
    # Lower-center brass regulator knob & lower-left small junction box
    b.add_cylinder("reg_knob_base", (-0.015, -0.526, 0.70), 0.042, 0.036, 0.026, 12, mats["iron"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.45)
    b.add_cylinder("reg_knob_cap", (-0.015, -0.544, 0.70), 0.026, 0.024, 0.022, 8, mats["brass"], rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.55)
    b.add_box("inst_jbox", (-0.140, -0.524, 0.72), (0.068, 0.024, 0.064), mats["pipe"], bevel=0.004, uv_weight=0.35)

    # 6. Rear (+Y) bolted hinged cast-iron maintenance door (Z = 0.78)
    door_z = 0.78
    b.add_box("rear_door_frame", (0.0, 0.505, door_z), (0.54, 0.044, 0.48), mats["iron"], bevel=0.012, uv_weight=1.45)
    b.add_box("rear_door_leaf", (0.0, 0.522, door_z), (0.42, 0.036, 0.36), mats["steel"], bevel=0.008, uv_weight=2.1)
    for hz in (0.88, 0.68):
        b.add_box(f"rear_hinge_strap_{hz:.2f}", (0.01, 0.542, hz), (0.36, 0.018, 0.036), mats["iron"], bevel=0.004, uv_weight=0.45)
        b.add_cylinder(f"rear_hinge_knuck_{hz:.2f}", (0.205, 0.545, hz), 0.020, 0.020, 0.068, 10, mats["iron"], uv_weight=0.22)
    b.add_cyl_between("rear_pull_bar", (-0.145, 0.558, door_z - 0.055), (-0.145, 0.558, door_z + 0.055), 0.012, 0.012, 8, mats["iron"], uv_weight=0.18)
    for pz in (door_z - 0.055, door_z + 0.055):
        b.add_cyl_between(f"rear_pull_pin_{pz:.2f}", (-0.145, 0.535, pz), (-0.145, 0.558, pz), 0.011, 0.011, 6, mats["iron"], uv_weight=0.12)
    bm_db = bmesh.new()
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for bx in (-0.23, -0.115, 0.0, 0.115, 0.23):
        for bz in (door_z + 0.205, door_z - 0.205):
            bmesh.ops.create_cone(
                bm_db, cap_ends=True, segments=6, radius1=0.010, radius2=0.010,
                depth=0.016, matrix=Matrix.Translation((bx, 0.530, bz)) @ rot_y,
            )
    for bz in (door_z - 0.08, door_z + 0.08):
        for bx in (-0.23, 0.23):
            bmesh.ops.create_cone(
                bm_db, cap_ends=True, segments=6, radius1=0.010, radius2=0.010,
                depth=0.016, matrix=Matrix.Translation((bx, 0.530, bz)) @ rot_y,
            )
    b._finish_bm("rear_door_bolts", bm_db, mats["pipe"], smooth_angle_deg=35.0, uv_weight=0.25)

    # 7. Top domed cast-iron bonnet + sleek horizontal 5-spoke cast-iron handwheel
    _add_bonnet_dome(b, "bonnet", 1.30, mats["iron"], mats["pipe"])
    _add_valve_handwheel_z(b, "top_wheel", 1.71, 0.34, 0.026, mats["iron"], mats["pipe"], spokes=5)

    # 8. Sculpted wind-draped snow drifts tucked into concrete plinth steps & roof pockets
    #    (strictly above Z=0.14 so footing stays grounded at Z=0.000 and outer bounds unchanged)
    sn = mats["snow"]
    # Lower plinth step (Z=0.14, riser at ±0.71×±0.56, outer rim ±0.77×±0.62)
    _add_step_snow_drift(b, "snow_t1_FL", (-0.66, -0.56, 0.14), (-0.08, -0.56, 0.14), ( 0, -1, 0), 0.052, 0.046, 0.3, sn)
    _add_step_snow_drift(b, "snow_t1_FR", ( 0.10, -0.56, 0.14), ( 0.66, -0.56, 0.14), ( 0, -1, 0), 0.050, 0.040, 1.4, sn)
    _add_step_snow_drift(b, "snow_t1_BL", (-0.66,  0.56, 0.14), (-0.10,  0.56, 0.14), ( 0,  1, 0), 0.050, 0.042, 0.9, sn)
    _add_step_snow_drift(b, "snow_t1_BR", ( 0.12,  0.56, 0.14), ( 0.66,  0.56, 0.14), ( 0,  1, 0), 0.052, 0.044, 2.0, sn)
    for tag, sx in (("R", 1.0), ("L", -1.0)):
        _add_step_snow_drift(b, f"snow_t1_{tag}1", (sx * 0.71, -0.49, 0.14), (sx * 0.71, 0.06, 0.14), (sx, 0, 0), 0.052, 0.042, 0.6 + sx * 0.4, sn)
        _add_step_snow_drift(b, f"snow_t1_{tag}2", (sx * 0.71,  0.14, 0.14), (sx * 0.71, 0.49, 0.14), (sx, 0, 0), 0.048, 0.036, 1.8 - sx * 0.3, sn)
    # Upper plinth step (Z=0.28, riser at ±0.66×±0.50, outer rim ±0.71×±0.56)
    _add_step_snow_drift(b, "snow_t2_FC", (-0.295, -0.50, 0.28), (0.295, -0.50, 0.28), ( 0, -1, 0), 0.052, 0.044, 0.5, sn)
    _add_step_snow_drift(b, "snow_t2_BC", (-0.295,  0.50, 0.28), (0.295,  0.50, 0.28), ( 0,  1, 0), 0.050, 0.042, 1.2, sn)
    _add_step_snow_drift(b, "snow_t2_RC", ( 0.66,  -0.26, 0.28), (0.66,   0.26, 0.28), ( 1,  0, 0), 0.044, 0.038, 0.8, sn)
    _add_step_snow_drift(b, "snow_t2_LC", (-0.66,  -0.26, 0.28), (-0.66,  0.26, 0.28), (-1,  0, 0), 0.044, 0.038, 1.6, sn)
    # Vault roof pockets (Z=1.30, tucked against inner strap faces & outer strap edges)
    _add_step_snow_drift(b, "snow_roof_F", (-0.31, -0.372, 1.30), ( 0.31, -0.372, 1.30), ( 0,  1, 0), 0.105, 0.036, 0.4, sn)
    _add_step_snow_drift(b, "snow_roof_B", (-0.31,  0.372, 1.30), ( 0.31,  0.372, 1.30), ( 0, -1, 0), 0.105, 0.034, 1.3, sn)
    _add_step_snow_drift(b, "snow_roof_L", (-0.45, -0.22,  1.30), (-0.45,  0.22,  1.30), (-1,  0, 0), 0.070, 0.030, 0.7, sn)
    _add_step_snow_drift(b, "snow_roof_R", ( 0.45, -0.22,  1.30), ( 0.45,  0.22,  1.30), ( 1,  0, 0), 0.070, 0.030, 1.9, sn)

    out_glb = b.finalize_and_bake(
        stem="bld_valve",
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
    build_hero_valve()
