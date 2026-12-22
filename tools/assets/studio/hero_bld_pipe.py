#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #5: Unheated Diesel Pipe (`bld_pipe`).

Matches docs/concepts/assets/bld_pipe_turnaround.jpg:
  - Battered chamfered poured-concrete footing pier (Z=0.00..0.24) w/ anchor plate
  - 4-sided riveted steel A-frame X-braced trestle saddle cradle (Z=0.26..0.82)
  - Hollow-bore horizontal riveted gunmetal steel pipe (X=-0.92..+0.92, Z=0.88,
    outer r=0.205, inner dark bore r=0.158) w/ deep recessed end-baffles
  - Thick annular 12-bolt circular end-flanges at X=±0.90
  - 4 intermediate riveted girth flange bands w/ bolt studs
  - Oxidized verdigris-teal insulated expansion collar near center (X=+0.16)
  - Front (-Y) upright antique brass enamel pressure gauge + curved brass siphon tube
  - Rear (+Y) bolted circular inspection hatch & 5-spoke cast-iron handwheel valve
  - Tight ground-hugging perimeter snow aprons (zero oval bulges)

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_pipe.py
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
    # End annular faces closing outer rim to inner bore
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

    # Recessed dark iron inner bore walls (strictly inward normals) & outward-facing baffle caps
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
        obj_w = b._finish_bm(f"{name}_bore_{tag}", bm_w, mat_bore, smooth_angle_deg=45.0, uv_weight=0.75)
        # Ensure bore cylinder wall normals strictly point INWARD toward pipe centerline (0, cz)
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
        obj_c = b._finish_bm(f"{name}_baffle_{tag}", bm_c, mat_bore, smooth_angle_deg=35.0, uv_weight=0.45)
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
                          segs: int = 24):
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
        bm.faces.new((i0[sn], i1[sn], i1[s], i0[s]))
        bm.faces.new((o0[sn], i0[sn], i0[s], o0[s]))
        bm.faces.new((o1[s], i1[s], i1[sn], o1[sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.005, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_flange, smooth_angle_deg=42.0, uv_weight=1.15)

    # Perimeter hex bolts protruding cleanly from both faces
    bm_bl = bmesh.new()
    rb = 0.5 * (r_in + r_out) + 0.012
    for k in range(n_bolts):
        a = 2.0 * math.pi * (k / float(n_bolts))
        by = math.cos(a) * rb
        bz = cz + math.sin(a) * rb
        rot_m = Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(
            bm_bl, cap_ends=True, segments=6, radius1=0.016, radius2=0.016,
            depth=width + 0.044, matrix=Matrix.Translation((cx, by, bz)) @ rot_m,
        )
    b._finish_bm(f"{name}_bolts", bm_bl, mat_bolt, smooth_angle_deg=35.0, uv_weight=0.45)


def _add_girth_band_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_band: float,
                      width: float, mat_band, mat_bolt, n_bolts: int = 12, segs: int = 24):
    b.add_cylinder(
        name, (cx, 0.0, cz), r_band, r_band, width, segs, mat_band,
        rot=(0.0, math.pi * 0.5, 0.0), bevel=0.005, uv_weight=0.65,
    )
    if n_bolts > 0:
        bm_bl = bmesh.new()
        for k in range(n_bolts):
            a = 2.0 * math.pi * (k / float(n_bolts))
            by = math.cos(a) * (r_band + 0.008)
            bz = cz + math.sin(a) * (r_band + 0.008)
            bmesh.ops.create_icosphere(bm_bl, subdivisions=1, radius=0.011, matrix=Matrix.Translation((cx, by, bz)))
        b._finish_bm(f"{name}_rivs", bm_bl, mat_bolt, smooth_angle_deg=55.0, uv_weight=0.22)


def _add_saddle_cradle_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_pipe: float, mat_iron):
    """Curved lower semicircular saddle cradle hugging underside of horizontal pipe."""
    segs = 12
    a0, a1 = math.radians(205.0), math.radians(335.0)
    r_in = r_pipe - 0.005
    r_out = r_pipe + 0.052
    ht = 0.045
    bm = bmesh.new()
    i0, i1, o0, o1 = [], [], [], []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        i0.append(bm.verts.new((cx - ht, ca * r_in, cz + sa * r_in)))
        i1.append(bm.verts.new((cx + ht, ca * r_in, cz + sa * r_in)))
        o0.append(bm.verts.new((cx - ht, ca * r_out, cz + sa * r_out)))
        o1.append(bm.verts.new((cx + ht, ca * r_out, cz + sa * r_out)))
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


def build_hero_pipe():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_pipe_v2_")
    mats = create_bunker_materials(tmp_dir)

    # Oxidized verdigris-teal expansion collar matching bld_pipe_turnaround.jpg
    teal_mat = mats["pipe"].copy()
    teal_mat.name = "Mat_Pipe_Teal_Collar"
    bsdf_tc = next(n for n in teal_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_tc.inputs["Base Color"].default_value = (0.26, 0.44, 0.43, 1.0)
    bsdf_tc.inputs["Roughness"].default_value = 0.62
    bsdf_tc.inputs["Metallic"].default_value = 0.35
    mats["teal_collar"] = teal_mat

    # Fresh unlinked deep matte soot-black inner bore lining
    bore_mat = bpy.data.materials.new("Mat_Pipe_Dark_Bore")
    bore_mat.use_nodes = True
    bsdf_br = next(n for n in bore_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_br.inputs["Base Color"].default_value = (0.012, 0.015, 0.018, 1.0)
    bsdf_br.inputs["Roughness"].default_value = 0.96
    bsdf_br.inputs["Metallic"].default_value = 0.02
    mats["dark_bore"] = bore_mat

    b = HeroSceneBuilder("bld_pipe")

    # ------------------------------------------------------------------
    # 1. Battered Chamfered Poured-Concrete Footing Pier (Z = 0.00..0.24)
    # ------------------------------------------------------------------
    b.add_trapezoid(
        "pier_body", (0.0, 0.0, 0.12), (0.90, 0.72), (0.80, 0.62), 0.24,
        mats["concrete"], bevel=0.018, uv_weight=1.7,
    )
    b.add_box("pier_plate", (0.0, 0.0, 0.255), (0.70, 0.54, 0.032), mats["iron"], bevel=0.006, uv_weight=1.0)

    # ------------------------------------------------------------------
    # 2. Riveted Steel A-Frame X-Braced Trestle Saddle Cradle (Z = 0.26..0.82)
    # ------------------------------------------------------------------
    leg_specs = [
        ((-0.30, -0.23, 0.26), (-0.30, -0.15, 0.74)),
        (( 0.30, -0.23, 0.26), ( 0.30, -0.15, 0.74)),
        ((-0.30,  0.23, 0.26), (-0.30,  0.15, 0.74)),
        (( 0.30,  0.23, 0.26), ( 0.30,  0.15, 0.74)),
    ]
    for li, (p0, p1) in enumerate(leg_specs):
        b.add_cyl_between(f"tr_leg_{li}", p0, p1, 0.040, 0.036, 8, mats["iron"], uv_weight=0.55)
        # Foot flange gusset plate on anchor baseplate
        b.add_box(f"tr_foot_{li}", (p0[0], p0[1], 0.285), (0.11, 0.11, 0.032), mats["pipe"], bevel=0.004, uv_weight=0.25)

    # Horizontal upper & lower frame rails on all 4 sides
    for hz, hy in ((0.30, 0.22), (0.68, 0.16)):
        b.add_cyl_between(f"tr_hF_{hz:.2f}", (-0.30, -hy, hz), (0.30, -hy, hz), 0.028, 0.028, 8, mats["pipe"], uv_weight=0.45)
        b.add_cyl_between(f"tr_hB_{hz:.2f}", (-0.30,  hy, hz), (0.30,  hy, hz), 0.028, 0.028, 8, mats["pipe"], uv_weight=0.45)
        b.add_cyl_between(f"tr_hL_{hz:.2f}", (-0.30, -hy, hz), (-0.30, hy, hz), 0.028, 0.028, 8, mats["pipe"], uv_weight=0.45)
        b.add_cyl_between(f"tr_hR_{hz:.2f}", ( 0.30, -hy, hz), ( 0.30, hy, hz), 0.028, 0.028, 8, mats["pipe"], uv_weight=0.45)

    # Crisp X-diagonal cross-bracing on Front/Back (±Y) AND Left/Right (±X) bays
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_cyl_between(f"tr_x1_{tag}", (-0.30, sy * 0.22, 0.30), (0.30, sy * 0.16, 0.68), 0.024, 0.024, 6, mats["steel"], uv_weight=0.35)
        b.add_cyl_between(f"tr_x2_{tag}", ( 0.30, sy * 0.22, 0.30), (-0.30, sy * 0.16, 0.68), 0.024, 0.024, 6, mats["steel"], uv_weight=0.35)
        # Central riveted gusset plate at X crossing
        b.add_box(f"tr_gus_{tag}", (0.0, sy * 0.19, 0.49), (0.10, 0.036, 0.10), mats["iron"], bevel=0.004, uv_weight=0.25)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_cyl_between(f"tr_sx1_{tag}", (sx * 0.30, -0.22, 0.30), (sx * 0.30,  0.16, 0.68), 0.022, 0.022, 6, mats["steel"], uv_weight=0.32)
        b.add_cyl_between(f"tr_sx2_{tag}", (sx * 0.30,  0.22, 0.30), (sx * 0.30, -0.16, 0.68), 0.022, 0.022, 6, mats["steel"], uv_weight=0.32)
        b.add_box(f"tr_sgus_{tag}", (sx * 0.30, 0.0, 0.49), (0.062, 0.11, 0.11), mats["iron"], bevel=0.005, uv_weight=0.22)

    # Twin curved saddle cradle collars hugging pipe underside
    pipe_z = 0.88
    pipe_r = 0.205
    _add_saddle_cradle_x(b, "saddle_L", -0.30, pipe_z, pipe_r, mats["iron"])
    _add_saddle_cradle_x(b, "saddle_R",  0.30, pipe_z, pipe_r, mats["iron"])

    # ------------------------------------------------------------------
    # 3. Hollow-Bore Horizontal Riveted Pipe, 12-Bolt Flanges & Collar
    # ------------------------------------------------------------------
    _add_hollow_pipe_x(b, "pipe_main", -0.92, 0.92, pipe_z, pipe_r, 0.156, 0.22, mats["steel"], mats["dark_bore"], segs=24)
    _add_annular_flange_x(b, "flange_L", -0.90, pipe_z, 0.156, 0.270, 0.068, 12, mats["pipe"], mats["iron"], segs=24)
    _add_annular_flange_x(b, "flange_R",  0.90, pipe_z, 0.156, 0.270, 0.068, 12, mats["pipe"], mats["iron"], segs=24)

    # 4 intermediate riveted girth flange bands
    for bx in (-0.60, -0.30, 0.30, 0.60):
        _add_girth_band_x(b, f"band_{bx:.2f}", bx, pipe_z, 0.232, 0.048, mats["iron"], mats["pipe"], n_bolts=12, segs=24)

    # Oxidized verdigris-teal insulated expansion collar near center (X=+0.16)
    b.add_cylinder(
        "teal_expansion_collar", (0.16, 0.0, pipe_z), 0.242, 0.242, 0.095, 24, mats["teal_collar"],
        rot=(0.0, math.pi * 0.5, 0.0), bevel=0.005, uv_weight=1.35,
    )
    for cx_ring in (0.105, 0.215):
        _add_girth_band_x(b, f"collar_ring_{cx_ring:.3f}", cx_ring, pipe_z, 0.254, 0.028, mats["iron"], mats["brass"], n_bolts=10, segs=24)

    # ------------------------------------------------------------------
    # 4. Front (-Y) Brass Pressure Gauge + Stem + Siphon Tube
    # ------------------------------------------------------------------
    b.add_cyl_between("gauge_stem", (0.00, -0.19, pipe_z), (0.00, -0.345, pipe_z), 0.032, 0.028, 10, mats["iron"], uv_weight=0.30)
    b.add_pressure_gauge(
        "pipe_gauge", (0.00, -0.355, pipe_z), 0.095, (0.0, -1.0, 0.0),
        mats["brass"], mats["gauge_dial"], uv_weight=4.8,
    )
    b.add_swept_pipe(
        "gauge_siphon",
        [(0.00, -0.355, pipe_z - 0.095), (0.00, -0.355, 0.72), (0.00, -0.145, 0.72)],
        radius=0.017, segs=8, mat=mats["brass"], flange_mat=mats["iron"],
        bend_radius=0.035, flanges=False, uv_weight=0.35,
    )

    # ------------------------------------------------------------------
    # 5. Rear (+Y) Circular Inspection Hatch & 5-Spoke Handwheel Valve
    # ------------------------------------------------------------------
    b.add_cylinder(
        "rear_hatch_ring", (-0.02, 0.205, pipe_z), 0.112, 0.108, 0.042, 18, mats["iron"],
        rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.005, uv_weight=0.85,
    )
    b.add_cylinder(
        "rear_hatch_cap", (-0.02, 0.228, pipe_z), 0.088, 0.086, 0.028, 18, mats["pipe"],
        rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.004, uv_weight=0.85,
    )
    b.add_box("rear_hatch_hinge", (-0.118, 0.224, pipe_z), (0.028, 0.036, 0.075), mats["iron"], bevel=0.004, uv_weight=0.25)

    # Cast-iron 5-spoke handwheel sticking clearly past rear face (visible right on SIDE & BACK!)
    b.add_cyl_between("rear_valve_neck", (-0.42, 0.18, pipe_z), (-0.42, 0.30, pipe_z), 0.036, 0.036, 10, mats["iron"], uv_weight=0.35)
    b.add_spoked_handwheel(
        "rear_valve", (-0.42, 0.385, pipe_z), radius=0.105, axis="Y",
        mat_wheel=mats["iron"], mat_stem=mats["pipe"], spokes=5, uv_weight=2.4,
    )

    # Clean grounded pier (no artificial oval snow pads)
    out_glb = b.finalize_and_bake(
        stem="bld_pipe",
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
    build_hero_pipe()
