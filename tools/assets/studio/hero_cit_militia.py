#!/usr/bin/env python3
"""Studio Hero v4 Organic Human Rebuild — Asset #42: Militia (`cit_militia`).

Matches #38 `cit_worker`, #39 `cit_engineer`, #40 `cit_driver`, #41 `cit_soldier` v4 organic standard,
and docs/assets/cit_militia/01_concept_alone.jpg + 03_turnaround_angles.jpg (completes 5/5 Citizens!):
  - Smooth sloping shoulders nested seamlessly into charcoal wool overcoat (hem Z=0.272 m)
  - NO detached shoulder balls, boxy lapels, or icosphere fists; lofted V-lapels + flat epaulettes
  - Anatomical 28x12 clean-shaven human head (+3 deg yaw), 2-wrap knit charcoal scarf & pitched (-3.5 deg)
    3-rib ochre industrial safety hard hat matching #38 `cit_worker`
  - Plain brown leather belt, hollow framed brass buckle & SINGLE right-hip flapped pouch (-X)
  - Steeper diagonal bolt-action rifle (NO sling, NO backpack, muzzle Z >= 0.284 > 0.272) gripped
    solidly by tucked organic bent sleeves, proud crimson left-arm armband (+X) & curved gripping gloves
  - Tall work/combat boots (z_top=0.168) & bloused winter trousers (Z=0.000 grounded)
  - Strictly non-emissive (has_emit=False), matte wool/leather/hard-hat ORM (mat_cls=0.0), <= 9,000 tris.

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_cit_militia.py
"""

import math
import os
import sys
import tempfile
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene
from hero_cit_kit import (
    add_human_boot,
    add_human_head,
    add_loft_rings,
    add_organic_limb_tube,
    make_cit_mat,
    make_superellipse_ring,
)


def _add_coat_ring(cx: float, cy: float, z: float, rx: float, ry: float,
                   segs: int = 22, power: float = 0.88,
                   front_push: float = 0.0, back_push: float = 0.0,
                   chest_flat: float = 0.0, fold_amp: float = 0.0,
                   fold_freq: int = 7, fold_phase: float = 0.0,
                   skew_y: float = 0.0):
    pts = []
    for i in range(segs):
        a = (2.0 * math.pi * i) / float(segs)
        ca, sa = math.cos(a), math.sin(a)
        px = math.copysign(abs(ca) ** power, ca) * rx
        py = math.copysign(abs(sa) ** power, sa) * ry
        if sa < 0.0:
            py += front_push * sa
            if chest_flat > 0.0:
                py += chest_flat * (abs(ca) ** 2) * (-sa)
        else:
            py += back_push * sa
        if fold_amp > 0.0:
            rip = 1.0 + fold_amp * (
                0.70 * math.sin(fold_freq * a + fold_phase)
                + 0.30 * math.sin((fold_freq + 3) * a - fold_phase * 1.4)
            )
            px *= rip
            py *= rip
        pts.append((cx + px, cy + py, z + skew_y * sa))
    return pts


def _add_framed_buckle(b: HeroSceneBuilder, mat_brass):
    by, bz = -0.090, 0.422
    for dz in (-0.014, 0.014):
        b.add_box(f"bkl_h_{dz:.3f}", (0.0, by, bz + dz), (0.036, 0.011, 0.007), mat_brass,
                  bevel=0.0015, uv_weight=0.025)
    for dx in (-0.015, 0.015):
        b.add_box(f"bkl_v_{dx:.3f}", (dx, by, bz), (0.007, 0.011, 0.032), mat_brass,
                  bevel=0.0015, uv_weight=0.025)
    b.add_box("bkl_pin", (0.002, by - 0.004, bz), (0.004, 0.006, 0.026), mat_brass,
              bevel=0.001, uv_weight=0.015)


def _add_contoured_coat_lapels(b: HeroSceneBuilder, mat_coat):
    """Surface-hugging lofted wide double-breasted wool V-lapels + flat shoulder epaulettes."""
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        stations = [
            (side * 0.012, -0.098, 0.506, 0.016, 0.0065),
            (side * 0.030, -0.098, 0.534, 0.028, 0.0075),
            (side * 0.050, -0.091, 0.560, 0.031, 0.0085),
            (side * 0.064, -0.077, 0.582, 0.026, 0.0080),
            (side * 0.072, -0.054, 0.596, 0.018, 0.0070),
            (side * 0.074, -0.028, 0.602, 0.012, 0.0060),
        ]
        rings = []
        for (px, py, pz, w, thk) in stations:
            ang = math.atan2(py + 0.002, px)
            nx, ny = math.cos(ang), math.sin(ang)
            tx, ty = -ny, nx
            rings.append([
                (px - tx * w * 0.60 - nx * 0.008, py - ty * w * 0.60 - ny * 0.008, pz),
                (px - tx * w * 0.46 + nx * thk,   py - ty * w * 0.46 + ny * thk,   pz + 0.001),
                (px + tx * w * 0.52 + nx * thk,   py + ty * w * 0.52 + ny * thk,   pz + 0.003),
                (px + tx * w * 0.62 - nx * 0.010, py + ty * w * 0.62 - ny * 0.010, pz + 0.001),
            ])
        add_loft_rings(b, f"coat_lap_{st}", rings, mat_coat, smooth_deg=76.0, uv_weight=0.26)
        b.add_box(f"coat_epau_{st}", (side * 0.095, 0.004, 0.602), (0.044, 0.022, 0.008), mat_coat,
                  rot=(0.0, side * 0.56, 0.0), bevel=0.0025, uv_weight=0.05)


def _add_knit_scarf(b: HeroSceneBuilder, mat_scarf):
    """2 cozy intertwined charcoal knit wool scarf wraps (matching #38 cit_worker / #39 cit_engineer)."""
    wrap_specs = (
        ("a", 0.598, 0.066, 0.063,  0.010,  0.002, 0.0),
        ("b", 0.620, 0.064, 0.063, -0.009, -0.004, 1.3),
    )
    for tag, z0, rx, ry, tilt_z, y_off, phase in wrap_specs:
        n_loop, n_sec = 18, 8
        pts = []
        for i in range(n_loop):
            a = (2.0 * math.pi * i) / float(n_loop)
            ca, sa = math.cos(a), math.sin(a)
            px = ca * rx * (1.0 + 0.04 * math.sin(5 * a + phase))
            py = -0.004 + y_off + sa * ry * (1.0 + 0.04 * math.cos(4 * a + phase))
            pz = z0 + tilt_z * ca + 0.005 * sa
            pts.append((px, py, pz))
        bm = bmesh.new()
        v_rings = []
        for i in range(n_loop):
            p_prev = Vector(pts[(i - 1) % n_loop])
            p_curr = Vector(pts[i])
            p_next = Vector(pts[(i + 1) % n_loop])
            tan = (p_next - p_prev).normalized()
            out = tan.cross(Vector((0.0, 0.0, 1.0))).normalized()
            loc_up = out.cross(tan).normalized()
            r_x = 0.0145 + 0.0018 * math.sin(i * 1.1 + phase)
            r_z = 0.0155 + 0.0018 * math.cos(i * 0.9 + phase)
            ring = []
            for j in range(n_sec):
                b_ang = (2.0 * math.pi * j) / float(n_sec)
                p = p_curr + out * (math.cos(b_ang) * r_x) + loc_up * (math.sin(b_ang) * r_z)
                ring.append(bm.verts.new((p.x, p.y, p.z)))
            v_rings.append(ring)
        for i in range(n_loop):
            r0 = v_rings[i]
            r1 = v_rings[(i + 1) % n_loop]
            for j in range(n_sec):
                jn = (j + 1) % n_sec
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._finish_bm(f"scarf_{tag}", bm, mat_scarf, smooth_angle_deg=76.0, uv_weight=0.28)


def _add_pitched_hard_hat(b: HeroSceneBuilder, mat_hat, yaw_deg: float = 3.0, pitch_deg: float = -3.5):
    """3-rib ochre-yellow industrial hard hat pitched slightly forward over brow (matching #38 cit_worker)."""
    pivot = Vector((0.0, -0.006, 0.728))
    xform = (
        Matrix.Translation(pivot)
        @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(pitch_deg), 4, "X")
        @ Matrix.Translation(-pivot)
    )

    def _xf(rings):
        return [[tuple(xform @ Vector(p)) for p in r] for r in rings]

    cx, cy = 0.0, -0.006
    brim_rings = [
        make_superellipse_ring(cx, cy, 0.710, 0.068, 0.080, 24, power=0.98, front_push=0.015, back_push=0.007),
        make_superellipse_ring(cx, cy, 0.716, 0.070, 0.082, 24, power=0.98, front_push=0.016, back_push=0.008),
        make_superellipse_ring(cx, cy, 0.721, 0.061, 0.073, 24, power=0.98, front_push=0.003, back_push=0.001),
    ]
    add_loft_rings(b, "hat_brim", _xf(brim_rings), mat_hat, smooth_deg=72.0, uv_weight=0.38)

    crown_rings = []
    for zf, sc, ys in (
        (0.714, 1.00, 0.002),
        (0.726, 0.99, 0.002),
        (0.740, 0.96, 0.002),
        (0.754, 0.90, 0.002),
        (0.766, 0.79, 0.001),
        (0.776, 0.61, 0.001),
        (0.782, 0.34, 0.000),
    ):
        crown_rings.append(make_superellipse_ring(cx, cy + ys, zf, 0.059 * sc, 0.069 * sc, 24, power=0.98))
    add_loft_rings(b, "hat_crown", _xf(crown_rings), mat_hat, smooth_deg=76.0, uv_weight=0.56)

    for rx, r_h, r_w, y_span in (
        ( 0.000, 0.0072, 0.0105, 0.061),
        (-0.025, 0.0044, 0.0062, 0.047),
        ( 0.025, 0.0044, 0.0062, 0.047),
    ):
        rib_rings = []
        n_arc = 11
        for ai in range(n_arc):
            t = (ai / float(n_arc - 1)) * 2.0 - 1.0
            py = cy + 0.002 + t * y_span
            dome_z = 0.778 - 0.036 * (t * t)
            prof_h = r_h * max(0.10, math.sqrt(max(0.0, 1.0 - t * t * 0.94)))
            rib_rings.append([
                (rx - r_w, py, dome_z - 0.006),
                (rx - r_w * 0.72, py, dome_z + prof_h * 0.75),
                (rx, py, dome_z + prof_h),
                (rx + r_w * 0.72, py, dome_z + prof_h * 0.75),
                (rx + r_w, py, dome_z - 0.006),
            ])
        add_loft_rings(b, f"hat_rib_{rx:.3f}", _xf(rib_rings), mat_hat, smooth_deg=70.0, uv_weight=0.12)


def _add_oriented_box(b: HeroSceneBuilder, name: str, center: Vector, size_xyz, basis_mat: Matrix,
                      mat, bevel: float = 0.0, uv_weight: float = 0.08):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size_xyz, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    xform = Matrix.Translation(center) @ basis_mat.to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=48.0, uv_weight=uv_weight)


def _add_oriented_cyl(b: HeroSceneBuilder, name: str, center: Vector, r1: float, r2: float, length: float,
                      segs: int, basis_mat: Matrix, mat, uv_weight: float = 0.06):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=length)
    rot_x = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    xform = Matrix.Translation(center) @ basis_mat.to_4x4() @ rot_x
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=68.0, uv_weight=uv_weight)


def _add_militia_rifle(b: HeroSceneBuilder, mat_wood, mat_steel):
    """Steeper tucked diagonal bolt-action rifle (NO sling, muzzle Z>=0.284 > 0.272)."""
    p_butt = Vector((-0.162, -0.098, 0.486))
    p_muz = Vector((0.256, -0.174, 0.284))
    delta = p_muz - p_butt
    total_l = delta.length
    u_fwd = delta.normalized()
    world_up = Vector((0.0, 0.0, 1.0))
    u_side = world_up.cross(u_fwd).normalized()
    u_up = u_fwd.cross(u_side).normalized()
    basis = Matrix((
        (u_fwd.x, u_side.x, u_up.x),
        (u_fwd.y, u_side.y, u_up.y),
        (u_fwd.z, u_side.z, u_up.z),
    ))

    def _rpt(t: float, s_off: float = 0.0, u_off: float = 0.0) -> Vector:
        return p_butt + delta * t + u_side * s_off + u_up * u_off

    _add_oriented_box(b, "rfl_butt", _rpt(0.11, 0.0, -0.008), (0.118, 0.024, 0.048), basis, mat_wood, bevel=0.005, uv_weight=0.14)
    _add_oriented_box(b, "rfl_bplt", _rpt(0.00, 0.0, -0.010), (0.012, 0.026, 0.052), basis, mat_steel, bevel=0.002, uv_weight=0.03)
    _add_oriented_box(b, "rfl_wrst", _rpt(0.28, 0.0, -0.006), (0.084, 0.021, 0.028), basis, mat_wood, bevel=0.005, uv_weight=0.08)
    _add_oriented_box(b, "rfl_fore", _rpt(0.57, 0.0, -0.004), (0.215, 0.023, 0.029), basis, mat_wood, bevel=0.0045, uv_weight=0.18)
    _add_oriented_box(b, "rfl_hgrd", _rpt(0.56, 0.0, 0.012), (0.145, 0.020, 0.014), basis, mat_wood, bevel=0.003, uv_weight=0.09)
    for bt in (0.61, 0.77):
        _add_oriented_box(b, f"rfl_bnd_{bt:.2f}", _rpt(bt, 0.0, 0.002), (0.016, 0.027, 0.034), basis, mat_steel, bevel=0.002, uv_weight=0.03)
    _add_oriented_box(b, "rfl_recv", _rpt(0.39, 0.0, 0.010), (0.082, 0.022, 0.024), basis, mat_steel, bevel=0.003, uv_weight=0.07)
    _add_oriented_box(b, "rfl_rsgt", _rpt(0.49, 0.0, 0.021), (0.024, 0.013, 0.011), basis, mat_steel, bevel=0.0015, uv_weight=0.02)
    _add_oriented_box(b, "rfl_trig", _rpt(0.35, 0.0, -0.022), (0.042, 0.010, 0.018), basis, mat_steel, bevel=0.002, uv_weight=0.02)
    _add_oriented_cyl(b, "rfl_bolt", _rpt(0.37, 0.016, 0.008), 0.0052, 0.0052, 0.026, 8,
                      basis @ Matrix.Rotation(math.pi * 0.5, 3, "Z"), mat_steel, uv_weight=0.02)
    _add_oriented_cyl(b, "rfl_brl", _rpt(0.73, 0.0, 0.012), 0.0090, 0.0072, total_l * 0.54, 12, basis, mat_steel, uv_weight=0.14)
    _add_oriented_box(b, "rfl_fsgt", _rpt(0.96, 0.0, 0.024), (0.010, 0.008, 0.016), basis, mat_steel, bevel=0.001, uv_weight=0.01)
    _add_oriented_cyl(b, "rfl_rod", _rpt(0.86, 0.0, -0.001), 0.0038, 0.0038, total_l * 0.21, 8, basis, mat_steel, uv_weight=0.04)
    return _rpt(0.28, 0.0, -0.006), _rpt(0.62, 0.0, -0.010)


def _add_gripping_glove(b: HeroSceneBuilder, tag: str, wrist: Vector, grip: Vector, side_sign: float, mat_glove):
    dir_wg = grip - wrist
    u_fw = dir_wg.normalized()
    u_up = Vector((0.0, 0.0, 1.0))
    u_rt = u_fw.cross(u_up).normalized()
    u_up = u_rt.cross(u_fw).normalized()

    p_c0 = wrist - u_fw * 0.016
    p_c1 = wrist + u_fw * 0.006
    p_c2 = wrist + u_fw * 0.022
    add_organic_limb_tube(b, f"glv_cuf_{tag}", [
        (p_c0.x, p_c0.y, p_c0.z, 0.032, 0.033),
        (p_c1.x, p_c1.y, p_c1.z, 0.031, 0.031),
        (p_c2.x, p_c2.y, p_c2.z, 0.024, 0.025),
    ], 14, mat_glove, fold_amp=0.02, fold_freq=4, smooth_deg=72.0, uv_weight=0.22)

    g0 = grip - u_fw * 0.016 + u_up * 0.005
    g1 = grip + u_up * 0.002 - u_rt * (side_sign * 0.004)
    g2 = grip + u_fw * 0.016 - u_up * 0.009
    g3 = grip + u_fw * 0.008 - u_up * 0.015 + u_rt * (side_sign * 0.010)
    add_organic_limb_tube(b, f"glv_plm_{tag}", [
        (g0.x, g0.y, g0.z, 0.018, 0.022),
        (g1.x, g1.y, g1.z, 0.019, 0.024),
        (g2.x, g2.y, g2.z, 0.016, 0.021),
        (g3.x, g3.y, g3.z, 0.011, 0.015),
    ], 12, mat_glove, fold_amp=0.02, fold_freq=4, smooth_deg=72.0, uv_weight=0.20)

    t0 = g0 + u_rt * (side_sign * 0.012) + u_up * 0.008
    t1 = grip + u_rt * (side_sign * 0.014) + u_up * 0.016
    t2 = grip + u_fw * 0.018 + u_rt * (side_sign * 0.010) + u_up * 0.014
    add_organic_limb_tube(b, f"glv_thb_{tag}", [
        (t0.x, t0.y, t0.z, 0.010, 0.010),
        (t1.x, t1.y, t1.z, 0.009, 0.009),
        (t2.x, t2.y, t2.z, 0.007, 0.007),
    ], 10, mat_glove, fold_amp=0.0, smooth_deg=70.0, uv_weight=0.08)


def _add_organic_bent_arm(b: HeroSceneBuilder, tag: str, shoulder_root, deltoid, elbow, wrist, grip,
                          side_sign: float, mat_coat, mat_glove, fold_phase: float,
                          add_crimson_band: bool = False, mat_band=None):
    s0 = Vector(shoulder_root[0])
    s1 = Vector(shoulder_root[1])
    d = Vector(deltoid)
    e = Vector(elbow)
    w = Vector(wrist)
    p1 = d.lerp(e, 0.48)
    p2 = e.lerp(w, 0.30)
    p3 = e.lerp(w, 0.72)
    stations = [
        (s0.x, s0.y, s0.z, 0.026, 0.032),
        (s1.x, s1.y, s1.z, 0.041, 0.047),
        (d.x,  d.y,  d.z,  0.044, 0.048),
        (p1.x, p1.y, p1.z, 0.043, 0.046),
        (e.x,  e.y,  e.z,  0.041, 0.043),
        (p2.x, p2.y, p2.z, 0.039, 0.041),
        (p3.x, p3.y, p3.z, 0.036, 0.037),
        (w.x,  w.y,  w.z,  0.029, 0.030),
    ]
    add_organic_limb_tube(
        b, f"sleeve_{tag}", stations, 16, mat_coat,
        fold_amp=0.022, fold_freq=5, fold_phase=fold_phase,
        crease_stations={4: 1.04, 5: 0.99}, smooth_deg=78.0, uv_weight=0.92,
    )

    # Proud crimson cloth armband hugging exact left upper-arm centerline (+5.5 mm proud, zero Z-fight!)
    if add_crimson_band and mat_band is not None:
        b0 = d.lerp(e, 0.14)
        bm = d.lerp(e, 0.42)
        b1 = d.lerp(e, 0.70)
        band_st = [
            (b0.x, b0.y, b0.z, 0.0490, 0.0530),
            (bm.x, bm.y, bm.z, 0.0495, 0.0535),
            (b1.x, b1.y, b1.z, 0.0480, 0.0518),
        ]
        add_organic_limb_tube(b, f"armband_{tag}", band_st, 16, mat_band,
                              fold_amp=0.025, fold_freq=5, fold_phase=fold_phase,
                              smooth_deg=76.0, uv_weight=0.28)

    _add_gripping_glove(b, tag, w, grip, side_sign, mat_glove)


def build_hero_cit_militia(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_cit_militia_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    mat_coat = make_cit_mat("Mat_CM_Coat", (0.125, 0.132, 0.140), roughness=0.90, metallic=0.01)
    mat_pants = make_cit_mat("Mat_CM_Pants", (0.105, 0.110, 0.112), roughness=0.90, metallic=0.01)
    mat_leather = make_cit_mat("Mat_CM_Leather", (0.145, 0.088, 0.052), roughness=0.78, metallic=0.04)
    mat_boot = make_cit_mat("Mat_CM_Boot", (0.095, 0.084, 0.074), roughness=0.82, metallic=0.03)
    mat_sole = make_cit_mat("Mat_CM_Sole", (0.042, 0.040, 0.038), roughness=0.92, metallic=0.02)
    mat_scarf = make_cit_mat("Mat_CM_Scarf", (0.135, 0.138, 0.142), roughness=0.94, metallic=0.00)
    mat_hat = make_cit_mat("Mat_CM_HardHat", (0.480, 0.360, 0.095), roughness=0.68, metallic=0.06)
    mat_band = make_cit_mat("Mat_CM_Armband", (0.480, 0.120, 0.100), roughness=0.92, metallic=0.00)
    mat_steel = make_cit_mat("Mat_CM_Steel", (0.135, 0.145, 0.152), roughness=0.62, metallic=0.45)
    mat_wood = make_cit_mat("Mat_CM_Wood", (0.185, 0.095, 0.052), roughness=0.74, metallic=0.02)
    mat_glove = make_cit_mat("Mat_CM_Glove", (0.125, 0.118, 0.102), roughness=0.90, metallic=0.01)
    mat_skin = make_cit_mat("Mat_CM_Skin", (0.360, 0.248, 0.198), roughness=0.76, metallic=0.00)
    mat_brass = make_cit_mat("Mat_CM_Brass", (0.380, 0.285, 0.125), roughness=0.46, metallic=0.50)

    b = HeroSceneBuilder("StudioHero_cit_militia")

    # 1. Grounded tall work/combat boots (z_top=0.168) & bloused winter trousers (Z=0.154..0.310)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        add_human_boot(b, st, side * 0.065, side, mat_boot, mat_sole, z_top=0.168)
        leg_stations = [
            (side * 0.063,  0.006, 0.154, 0.041, 0.045),
            (side * 0.063,  0.004, 0.184, 0.050, 0.054),
            (side * 0.062, -0.007, 0.218, 0.053, 0.057),
            (side * 0.060, -0.002, 0.264, 0.055, 0.059),
            (side * 0.058,  0.003, 0.310, 0.058, 0.061),
        ]
        add_organic_limb_tube(
            b, f"leg_{st}", leg_stations, 16, mat_pants,
            fold_amp=0.024, fold_freq=6, fold_phase=0.4 if side > 0 else 1.7,
            crease_stations={1: 1.06, 2: 1.03}, smooth_deg=74.0, uv_weight=0.74,
        )

    # 2. Draped frost-dusted charcoal industrial wool overcoat (hem strictly Z=0.272 m > 0.268 split!)
    coat_rings = [
        _add_coat_ring(0.0,  0.012, 0.272, 0.125, 0.098, 22, power=0.86, back_push=0.012, fold_amp=0.030, fold_freq=7, fold_phase=0.3),
        _add_coat_ring(0.0,  0.009, 0.318, 0.118, 0.092, 22, power=0.86, back_push=0.008, fold_amp=0.024, fold_freq=7, fold_phase=0.6),
        _add_coat_ring(0.0,  0.006, 0.366, 0.112, 0.087, 22, power=0.86, fold_amp=0.020, fold_freq=8, fold_phase=1.1),
        _add_coat_ring(0.0,  0.002, 0.402, 0.104, 0.082, 22, power=0.87, fold_amp=0.018, fold_freq=8, fold_phase=1.5),
        _add_coat_ring(0.0,  0.000, 0.422, 0.098, 0.079, 22, power=0.88, fold_amp=0.012, fold_freq=9, fold_phase=0.8),
        _add_coat_ring(0.0, -0.004, 0.448, 0.105, 0.084, 22, power=0.87, fold_amp=0.016, fold_freq=7, fold_phase=2.0),
        _add_coat_ring(0.0, -0.010, 0.486, 0.112, 0.088, 22, power=0.87, front_push=0.005, back_push=0.004, chest_flat=0.005),
        _add_coat_ring(0.0, -0.012, 0.520, 0.119, 0.090, 22, power=0.86, front_push=0.006, back_push=0.005, chest_flat=0.006),
        _add_coat_ring(0.0, -0.007, 0.556, 0.124, 0.087, 22, power=0.86, front_push=0.005, back_push=0.004),
        _add_coat_ring(0.0,  0.000, 0.586, 0.118, 0.079, 22, power=0.88, skew_y=0.004),
        _add_coat_ring(0.0,  0.004, 0.608, 0.092, 0.068, 22, power=0.92, skew_y=0.003),
        _add_coat_ring(0.0,  0.006, 0.624, 0.064, 0.056, 22, power=0.95),
    ]
    add_loft_rings(b, "coat_body", coat_rings, mat_coat, smooth_deg=76.0, uv_weight=2.85)

    b.add_box("coat_plk_lo", (-0.004, -0.080, 0.340), (0.032, 0.006, 0.116), mat_coat,
              rot=(0.06, 0.0, 0.0), bevel=0.002, uv_weight=0.10)
    collar_rings = [
        make_superellipse_ring(0.0, 0.004, 0.578, 0.082, 0.072, 22, power=0.92),
        make_superellipse_ring(0.0, 0.004, 0.608, 0.080, 0.070, 22, power=0.92),
        make_superellipse_ring(0.0, 0.004, 0.628, 0.066, 0.060, 22, power=0.95),
    ]
    add_loft_rings(b, "coat_collar", collar_rings, mat_coat, smooth_deg=74.0, uv_weight=0.50)
    _add_contoured_coat_lapels(b, mat_coat)
    for bx in (-0.026, 0.026):
        for bz, by in ((0.460, -0.094), (0.495, -0.101), (0.530, -0.103)):
            b.add_cylinder(f"coat_btn_{bx:.3f}_{bz:.3f}", (bx, by, bz), 0.0062, 0.0062, 0.006, 8, mat_sole,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.02)

    # 3. Plain brown leather belt, hollow framed brass buckle & SINGLE right-hip flap pouch (-X)
    belt_rings = [
        make_superellipse_ring(0.0, 0.000, 0.405, 0.104, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.422, 0.103, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.440, 0.104, 0.086, 22, power=0.88),
    ]
    add_loft_rings(b, "belt_strap", belt_rings, mat_leather, smooth_deg=60.0, uv_weight=0.52)
    _add_framed_buckle(b, mat_brass)
    b.add_box("pouch_body", (-0.114, -0.004, 0.378), (0.036, 0.064, 0.068), mat_leather, bevel=0.005, uv_weight=0.20)
    b.add_box("pouch_flap", (-0.117, -0.004, 0.404), (0.036, 0.068, 0.028), mat_leather,
              rot=(0.0, 0.08, 0.0), bevel=0.004, uv_weight=0.10)

    # 4. Steeper bolt-action rifle (NO sling, NO backpack) & tucked bent arms + crimson armband (+X)
    grip_r, grip_l = _add_militia_rifle(b, mat_wood, mat_steel)
    _add_organic_bent_arm(
        b, "R",
        shoulder_root=((-0.072, 0.002, 0.562), (-0.100, 0.003, 0.556)),
        deltoid=(-0.124, 0.004, 0.532),
        elbow=(-0.146, 0.006, 0.480),
        wrist=(-0.070, -0.100, 0.436),
        grip=grip_r, side_sign=-1.0, mat_coat=mat_coat, mat_glove=mat_glove,
        fold_phase=1.35, add_crimson_band=False,
    )
    _add_organic_bent_arm(
        b, "L",
        shoulder_root=((0.072, 0.002, 0.562), (0.100, 0.003, 0.556)),
        deltoid=(0.124, 0.004, 0.532),
        elbow=(0.146, -0.004, 0.474),
        wrist=(0.108, -0.118, 0.378),
        grip=grip_l, side_sign=1.0, mat_coat=mat_coat, mat_glove=mat_glove,
        fold_phase=0.35, add_crimson_band=True, mat_band=mat_band,
    )

    # 5. Clean-shaven anatomical head (+3 deg yaw), 2-wrap knit charcoal scarf & pitched ochre hard hat
    _add_knit_scarf(b, mat_scarf)
    add_human_head(b, "head", z_neck=0.620, z_crown=0.742, mat_skin=mat_skin, mat_hair=mat_leather,
                   bearded=False, cy=-0.008, yaw_deg=3.0)
    _add_pitched_hard_hat(b, mat_hat, yaw_deg=3.0, pitch_deg=-3.5)

    out_glb = b.finalize_and_bake(
        stem="cit_militia",
        out_dir=OUT_DIR,
        albedo_res=2048,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.14,
        mat_cls=0.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_cit_militia()
