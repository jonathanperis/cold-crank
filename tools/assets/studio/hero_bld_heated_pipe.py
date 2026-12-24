#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #6: Heated Diesel Pipe (`bld_heated_pipe`).

Matches docs/concepts/assets/bld_heated_pipe_turnaround.jpg:
  - Tall battered chamfered poured-concrete central support pier (Z=0.00..0.64)
    with tie-rod dimples and steel coping saddle cap (Z=0.64..0.668)
  - Upper hollow-bore riveted gunmetal main diesel pipe (Z=0.88, X=-0.92..+0.92,
    r_out=0.205, r_in=0.156) w/ 12-bolt circular end-flanges (mating height w/ bld_pipe)
  - Heavy central riveted manifold drum (X=-0.24..+0.24, r=0.230) flanked by twin
    double-bolted clamp collars (X=±0.235, ±0.165), top bolted vent cap, and curved feet
  - Lower parallel steam-trace return loop (Z=0.42 -> 90° flanged elbows at X=±0.56
    curving cleanly back into the main Z=0.88 barrel underside, zero dangling end-flanges)
    with bolted pier penetration collars (X=±0.275), pre-elbow collars (X=±0.415),
    and upper T-junction collars (X=±0.56, Z=0.648)
  - Front (-Y) circular brass/iron bezel framing a glowing warm molten-amber thermal
    sight-glass lens (emissive Mat_HeatedPipe_Amber_Gauge, uv_weight=6.0)
  - Rear (+Y) bolted hinged rectangular inspection hatch + compact 5-spoke brass
    shutoff handwheel peeking past the right flange edge in SIDE (+X)
  - Fresh unlinked soot-black inner bores (inward wall normals + outward baffles)

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_heated_pipe.py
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


def _add_hollow_pipe_x(b: HeroSceneBuilder, name: str, x0: float, x1: float, cz: float,
                       r_out: float, r_in: float, bore_depth: float, mat_outer, mat_bore,
                       segs: int = 24):
    """Horizontal pipe along X with true recessed circular inner bores & dark baffles."""
    bm_out = bmesh.new()
    rings_o = []
    for xx in (x0, x1):
        rings_o.append([
            bm_out.verts.new((xx, math.cos(2.0 * math.pi * s / segs) * r_out, cz + math.sin(2.0 * math.pi * s / segs) * r_out))
            for s in range(segs)
        ])
    for s in range(segs):
        sn = (s + 1) % segs
        bm_out.faces.new((rings_o[0][s], rings_o[1][s], rings_o[1][sn], rings_o[0][sn]))
    rings_lip_l = [
        bm_out.verts.new((x0, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in))
        for s in range(segs)
    ]
    rings_lip_r = [
        bm_out.verts.new((x1, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in))
        for s in range(segs)
    ]
    for s in range(segs):
        sn = (s + 1) % segs
        bm_out.faces.new((rings_o[0][sn], rings_lip_l[sn], rings_lip_l[s], rings_o[0][s]))
        bm_out.faces.new((rings_o[1][s], rings_lip_r[s], rings_lip_r[sn], rings_o[1][sn]))
    b._finish_bm(f"{name}_shell", bm_out, mat_outer, smooth_angle_deg=52.0, uv_weight=2.8)

    for tag, xa, xb, cap_x, want_nx in (
        ("L", x0, x0 + bore_depth, x0 + bore_depth, -1.0),
        ("R", x1 - bore_depth, x1, x1 - bore_depth, 1.0),
    ):
        bm_w = bmesh.new()
        r0 = [
            bm_w.verts.new((xa, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in))
            for s in range(segs)
        ]
        r1 = [
            bm_w.verts.new((xb, math.cos(2.0 * math.pi * s / segs) * r_in, cz + math.sin(2.0 * math.pi * s / segs) * r_in))
            for s in range(segs)
        ]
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
        rc = [
            bm_c.verts.new((cap_x, math.cos(2.0 * math.pi * s / segs) * (r_in + 0.004), cz + math.sin(2.0 * math.pi * s / segs) * (r_in + 0.004)))
            for s in range(segs)
        ]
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
                          segs: int = 24, bolt_rad: float = 0.015, mat_bore=None):
    """Hollow circular bolted end-flange ring aligned along X with perimeter hex bolts."""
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
        want_out_dir = 1.0 if cx > 0.0 else -1.0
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
        _ = want_out_dir

    bm_bl = bmesh.new()
    rb = 0.5 * (r_in + r_out) + bolt_rad * 0.65
    for k in range(n_bolts):
        a = 2.0 * math.pi * (k / float(n_bolts))
        by = math.cos(a) * rb
        bz = cz + math.sin(a) * rb
        rot_m = Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=bolt_rad, radius2=bolt_rad,
            depth=width + 0.040, matrix=Matrix.Translation((cx, by, bz)) @ rot_m,
        )
    b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.40)


def _add_annular_ring_y(b: HeroSceneBuilder, name: str, cx: float, y0: float, y1: float, cz: float,
                        r_in: float, r_out: float, mat_ring, mat_bolt, n_bolts: int = 8, segs: int = 24):
    """Hollow circular bezel ring aligned along Y with optional front perimeter bolts."""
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
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_ring, smooth_angle_deg=42.0, uv_weight=1.45)

    if n_bolts > 0:
        bm_bl = bmesh.new()
        rb = 0.5 * (r_in + r_out)
        rot_m = Matrix.Rotation(math.pi * 0.5, 4, "X")
        for k in range(n_bolts):
            a = 2.0 * math.pi * (k / float(n_bolts)) + math.pi / float(n_bolts)
            bx = cx + math.cos(a) * rb
            bz = cz + math.sin(a) * rb
            bmesh.ops.create_cone(
                bm_bl, cap_ends=True, segments=6, radius1=0.009, radius2=0.009,
                depth=0.016, matrix=Matrix.Translation((bx, min(y0, y1) - 0.004, bz)) @ rot_m,
            )
        b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.25)


def _add_girth_band_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_band: float,
                      width: float, mat_band, mat_bolt, n_bolts: int = 12, segs: int = 24,
                      riv_rad: float = 0.010):
    b.add_cylinder(
        name, (cx, 0.0, cz), r_band, r_band, width, segs, mat_band,
        rot=(0.0, math.pi * 0.5, 0.0), bevel=0.004, uv_weight=0.70,
    )
    if n_bolts > 0:
        bm_bl = bmesh.new()
        for k in range(n_bolts):
            a = 2.0 * math.pi * (k / float(n_bolts))
            by = math.cos(a) * (r_band + riv_rad * 0.65)
            bz = cz + math.sin(a) * (r_band + riv_rad * 0.65)
            bmesh.ops.create_icosphere(bm_bl, subdivisions=1, radius=riv_rad, matrix=Matrix.Translation((cx, by, bz)))
        b._finish_bm(f"{name}_rivs", bm_bl, mat_bolt, smooth_angle_deg=55.0, uv_weight=0.22)


def _add_girth_band_z(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_band: float,
                      height: float, mat_band, mat_bolt, n_bolts: int = 8, segs: int = 20,
                      riv_rad: float = 0.009):
    b.add_cylinder(
        name, (cx, 0.0, cz), r_band, r_band, height, segs, mat_band,
        bevel=0.004, uv_weight=0.60,
    )
    if n_bolts > 0:
        bm_bl = bmesh.new()
        for k in range(n_bolts):
            a = 2.0 * math.pi * (k / float(n_bolts))
            bx = cx + math.cos(a) * (r_band + riv_rad * 0.65)
            by = math.sin(a) * (r_band + riv_rad * 0.65)
            bmesh.ops.create_icosphere(bm_bl, subdivisions=1, radius=riv_rad, matrix=Matrix.Translation((bx, by, cz)))
        b._finish_bm(f"{name}_rivs", bm_bl, mat_bolt, smooth_angle_deg=55.0, uv_weight=0.20)


def _add_saddle_cradle_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_pipe: float,
                         mat_iron, half_t: float = 0.044):
    """Curved lower semicircular saddle cradle hugging underside of horizontal pipe."""
    segs = 12
    a0, a1 = math.radians(205.0), math.radians(335.0)
    r_in = r_pipe - 0.005
    r_out = r_pipe + 0.052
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


def build_hero_heated_pipe():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_heated_pipe_v2_")
    mats = create_bunker_materials(tmp_dir)

    # Fresh unlinked deep matte soot-black inner bore lining
    bore_mat = bpy.data.materials.new("Mat_HeatedPipe_Dark_Bore")
    bore_mat.use_nodes = True
    bsdf_br = next(n for n in bore_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_br.inputs["Base Color"].default_value = (0.012, 0.015, 0.018, 1.0)
    bsdf_br.inputs["Roughness"].default_value = 0.96
    bsdf_br.inputs["Metallic"].default_value = 0.02
    mats["dark_bore"] = bore_mat

    # Warm molten amber emissive sight-glass lens (drives crisp bld_heated_pipe_emit.png mask)
    gauge_mat = bpy.data.materials.new("Mat_HeatedPipe_Amber_Gauge")
    gauge_mat.use_nodes = True
    bsdf_em = next(n for n in gauge_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_em.inputs["Base Color"].default_value = (0.95, 0.56, 0.14, 1.0)
    bsdf_em.inputs["Roughness"].default_value = 0.30
    bsdf_em.inputs["Metallic"].default_value = 0.0
    bsdf_em.inputs["Emission Color"].default_value = (1.0, 0.58, 0.14, 1.0)
    bsdf_em.inputs["Emission Strength"].default_value = 1.4
    mats["amber_gauge"] = gauge_mat

    b = HeroSceneBuilder("bld_heated_pipe")

    # ------------------------------------------------------------------
    # 1. Tall Battered Poured-Concrete Central Support Pier (Z = 0.00..0.64)
    # ------------------------------------------------------------------
    pier_h = 0.64
    b.add_trapezoid(
        "pier_body", (0.0, 0.0, pier_h * 0.5), (0.64, 0.56), (0.48, 0.44), pier_h,
        mats["concrete"], bevel=0.018, uv_weight=2.4,
    )
    b.add_box("pier_cap", (0.0, 0.0, 0.652), (0.50, 0.44, 0.032), mats["iron"], bevel=0.006, uv_weight=0.95)

    # Subtle formwork tie-rod plugs flush on sloped pier faces
    bm_ties = bmesh.new()
    for tz in (0.18, 0.48):
        frac = tz / pier_h
        hx = 0.32 - frac * (0.32 - 0.24)
        hy = 0.28 - frac * (0.28 - 0.22)
        rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")
        for sx in (-0.14, 0.14):
            for sy in (-1.0, 1.0):
                bmesh.ops.create_cone(
                    bm_ties, cap_ends=True, segments=8, radius1=0.013, radius2=0.011,
                    depth=0.014, matrix=Matrix.Translation((sx, sy * hy, tz)) @ rot_x,
                )
        if tz < 0.30:
            rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
            for sy in (-0.11, 0.11):
                for sx in (-1.0, 1.0):
                    bmesh.ops.create_cone(
                        bm_ties, cap_ends=True, segments=8, radius1=0.013, radius2=0.011,
                        depth=0.014, matrix=Matrix.Translation((sx * hx, sy, tz)) @ rot_y,
                    )
    b._finish_bm("pier_ties", bm_ties, mats["iron"], smooth_angle_deg=35.0, uv_weight=0.22)

    # ------------------------------------------------------------------
    # 2. Upper Main Hollow-Bore Diesel Pipe (Z = 0.88, mates w/ bld_pipe)
    # ------------------------------------------------------------------
    up_z = 0.88
    up_r = 0.205
    _add_hollow_pipe_x(b, "pipe_upper", -0.92, 0.92, up_z, up_r, 0.156, 0.22, mats["steel"], mats["dark_bore"], segs=24)
    _add_annular_flange_x(b, "flange_uL", -0.90, up_z, 0.162, 0.268, 0.068, 12, mats["pipe"], mats["iron"], segs=24, bolt_rad=0.016, mat_bore=mats["dark_bore"])
    _add_annular_flange_x(b, "flange_uR",  0.90, up_z, 0.162, 0.268, 0.068, 12, mats["pipe"], mats["iron"], segs=24, bolt_rad=0.016, mat_bore=mats["dark_bore"])

    # Heavy central riveted manifold drum + paired double-bolted clamp collars
    b.add_cylinder(
        "central_drum", (0.0, 0.0, up_z), 0.230, 0.230, 0.48, 24, mats["steel"],
        rot=(0.0, math.pi * 0.5, 0.0), bevel=0.006, uv_weight=2.1,
    )
    for cx_col in (-0.235, -0.165, 0.165, 0.235):
        _add_girth_band_x(
            b, f"drum_collar_{cx_col:+.3f}", cx_col, up_z, 0.258, 0.036,
            mats["iron"], mats["pipe"], n_bolts=12, segs=24, riv_rad=0.010,
        )

    # Curved steel mounting saddle feet bridging manifold underside solidly into pier_cap
    for sx in (-0.185, 0.185):
        _add_saddle_cradle_x(b, f"drum_saddle_{sx:+.2f}", sx, up_z, 0.228, mats["iron"], half_t=0.048)
        b.add_box(f"drum_foot_{sx:+.2f}", (sx, 0.0, 0.676), (0.092, 0.34, 0.048), mats["iron"], bevel=0.006, uv_weight=0.55)

    # Top bolted circular inspection/vent cap on manifold crown
    b.add_cylinder("top_cap_neck", (0.0, 0.0, 1.095), 0.118, 0.114, 0.045, 20, mats["iron"], bevel=0.004, uv_weight=0.55)
    b.add_cylinder("top_cap_lid", (0.0, 0.0, 1.125), 0.102, 0.100, 0.044, 20, mats["pipe"], bevel=0.005, uv_weight=0.85)
    bm_tb = bmesh.new()
    for k in range(8):
        a = 2.0 * math.pi * (k / 8.0)
        bmesh.ops.create_cone(
            bm_tb, cap_ends=True, segments=6, radius1=0.010, radius2=0.010,
            depth=0.016, matrix=Matrix.Translation((math.cos(a) * 0.080, math.sin(a) * 0.080, 1.149)),
        )
    b._finish_bm("top_cap_bolts", bm_tb, mats["iron"], smooth_angle_deg=35.0, uv_weight=0.22)

    # Outer hanger clamp collars on upper pipe
    for sx in (-0.56, 0.56):
        _add_girth_band_x(b, f"up_hanger_col_{sx:+.2f}", sx, up_z, 0.235, 0.064, mats["iron"], mats["pipe"], n_bolts=12, segs=24, riv_rad=0.010)

    # ------------------------------------------------------------------
    # 3. Closed-Loop Steam-Trace Return Pipe (Z = 0.42 -> 90° Elbows into Z = 0.88)
    #    Eliminates dangling lower end-flanges so bld_heated_pipe mates cleanly
    #    with every single-port Y = 0.880 m building, valve, and unheated pipe.
    # ------------------------------------------------------------------
    lo_z = 0.42
    lo_r = 0.086
    b.add_swept_pipe(
        "trace_loop_L",
        [(-0.24, 0.0, lo_z), (-0.56, 0.0, lo_z), (-0.56, 0.0, 0.78)],
        radius=lo_r, segs=20, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.135, flanges=False, uv_weight=1.45,
    )
    b.add_swept_pipe(
        "trace_loop_R",
        [( 0.24, 0.0, lo_z), ( 0.56, 0.0, lo_z), ( 0.56, 0.0, 0.78)],
        radius=lo_r, segs=20, mat=mats["pipe"], flange_mat=mats["iron"],
        bend_radius=0.135, flanges=False, uv_weight=1.45,
    )

    # Pier penetration bolted collar rings seating flush into concrete flanks at Z=0.42 (x_pier=±0.268)
    for sx in (-0.275, 0.275):
        _add_girth_band_x(b, f"lo_pier_col_{sx:+.3f}", sx, lo_z, 0.118, 0.046, mats["iron"], mats["pipe"], n_bolts=8, segs=20, riv_rad=0.009)

    # Pre-elbow horizontal bolted collars (X = ±0.415, Z = 0.42) & upper T-junction collars (X = ±0.56, Z = 0.648)
    for sx in (-0.415, 0.415):
        _add_girth_band_x(b, f"lo_elbow_h_{sx:+.3f}", sx, lo_z, 0.110, 0.044, mats["iron"], mats["pipe"], n_bolts=8, segs=20, riv_rad=0.009)
    for sx in (-0.56, 0.56):
        _add_girth_band_z(b, f"lo_elbow_v_{sx:+.2f}", sx, 0.648, 0.114, 0.046, mats["iron"], mats["pipe"], n_bolts=8, segs=20, riv_rad=0.009)

    # ------------------------------------------------------------------
    # 5. Front (-Y) Glowing Warm Amber Thermal Sight-Glass Gauge
    # ------------------------------------------------------------------
    b.add_cylinder(
        "front_gauge_housing", (0.0, -0.270, up_z), 0.116, 0.116, 0.164, 24, mats["iron"],
        rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.005, uv_weight=1.15,
    )
    b.add_cylinder(
        "front_gauge_midring", (0.0, -0.278, up_z), 0.125, 0.125, 0.026, 24, mats["pipe"],
        rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.004, uv_weight=0.55,
    )
    _add_annular_ring_y(
        b, "front_gauge_bezel", 0.0, -0.376, -0.346, up_z, 0.092, 0.122,
        mats["brass"], mats["iron"], n_bolts=8, segs=24,
    )
    # Flat recessed emissive lens disc w/ high uv_weight so painted grid bars stay ultra-crisp
    b.add_cylinder(
        "front_amber_lens", (0.0, -0.354, up_z), 0.094, 0.094, 0.012, 24, mats["amber_gauge"],
        rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=6.0,
    )

    # ------------------------------------------------------------------
    # 6. Rear (+Y) Bolted Hinged Inspection Hatch + 5-Spoke Brass Handwheel
    # ------------------------------------------------------------------
    b.add_box("rear_hatch", (-0.015, 0.238, up_z), (0.21, 0.036, 0.21), mats["pipe"], bevel=0.010, uv_weight=1.35)
    for hz in (0.94, 0.82):
        b.add_box(f"rear_hinge_{hz:.2f}", (-0.124, 0.244, hz), (0.028, 0.032, 0.044), mats["iron"], bevel=0.004, uv_weight=0.22)
    bm_hb = bmesh.new()
    rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for hx in (-0.090, 0.060):
        for hz in (0.96, 0.88, 0.80):
            bmesh.ops.create_cone(
                bm_hb, cap_ends=True, segments=6, radius1=0.009, radius2=0.009,
                depth=0.014, matrix=Matrix.Translation((hx, 0.260, hz)) @ rot_x,
            )
    b._finish_bm("rear_hatch_bolts", bm_hb, mats["iron"], smooth_angle_deg=35.0, uv_weight=0.22)

    # Solid valve stem + compact 5-spoke brass handwheel visible on RIGHT of SIDE (+X)
    b.add_cyl_between("rear_valve_stem", (0.055, 0.245, up_z), (0.055, 0.340, up_z), 0.020, 0.020, 10, mats["iron"], uv_weight=0.30)
    b.add_spoked_handwheel(
        "rear_valve", (0.055, 0.348, up_z), radius=0.072, axis="Y",
        mat_wheel=mats["brass"], mat_stem=mats["iron"], spokes=5, uv_weight=2.2,
    )

    out_glb = b.finalize_and_bake(
        stem="bld_heated_pipe",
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
    build_hero_heated_pipe()
