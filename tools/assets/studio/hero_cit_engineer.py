#!/usr/bin/env python3
"""Studio Hero v3 Organic Human Rebuild — Asset #39: Engineer (`cit_engineer`).

Organic human-proportioned specialist matching #38 `cit_worker` v3 proportions and
docs/assets/cit_engineer/01_concept_alone.jpg + 03_turnaround_angles.jpg:
  - Smooth sloping shoulders nested seamlessly into draped slate-teal overcoat (hem Z=0.272 m)
  - Relaxed bent elbows & cupped gloved hands (NO detached shoulder balls or stiff A-pose)
  - 2 intertwined charcoal knit scarf wraps + softly draped left-chest tail (+X)
  - Anatomical 28x12 human head (+3 deg yaw) + pitched (-3.5 deg) gunmetal helmet & twin brass goggles
  - Contoured shoulder harness straps, hollow brass belt buckle, tucked hip pouches (|x| <= 0.135)
  - Right-front brass/iron pipe wrench (-X), left-front analog pressure gauge (+X)
  - Compact brushed-steel pressurized backpack tank with cyan sight-glass band, copper pipes & brass valve
  - Strictly non-emissive (has_emit=False), matte cloth/leather/skin/steel ORM (mat_cls=0.0), <= 9,000 tris.

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_cit_engineer.py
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
    add_human_hand_glove,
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


def _add_pitched_engineer_helmet(b: HeroSceneBuilder, mat_steel, mat_brass, mat_lens, mat_strap,
                                 yaw_deg: float = 3.0, pitch_deg: float = -3.5):
    """Flared arctic steel helmet w/ swept ear/nape skirt, rib, strap & twin brass goggles."""
    pivot = Vector((0.0, -0.006, 0.722))
    xform = (
        Matrix.Translation(pivot)
        @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(pitch_deg), 4, "X")
        @ Matrix.Translation(-pivot)
    )

    def _xf(rings):
        return [[tuple(xform @ Vector(p)) for p in r] for r in rings]

    def _skirt_ring(z_front: float, drop_side: float, drop_back: float, rx: float, ry: float,
                    front_push: float = 0.0, back_push: float = 0.0, segs: int = 20):
        pts = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            px = math.copysign(abs(ca) ** 0.98, ca) * rx
            py = cy + math.copysign(abs(sa) ** 0.98, sa) * ry
            if sa < 0.0:
                py += front_push * sa
                pz = z_front
            else:
                py += back_push * sa
                # Swept flared protective skirt curving smoothly down behind ears & nape
                pz = z_front - drop_side * (1.0 - sa) - drop_back * (sa ** 1.15)
            pts.append((px, py, pz))
        return pts

    cx, cy = 0.0, -0.006
    # Swept protective flared arctic steel helmet skirt (z=0.688..0.706 rear/sides, framing brow at front!)
    brim_rings = [
        _skirt_ring(0.704, 0.008, 0.016, 0.070, 0.080, front_push=0.009, back_push=0.010),
        _skirt_ring(0.710, 0.006, 0.012, 0.068, 0.078, front_push=0.008, back_push=0.008),
        _skirt_ring(0.718, 0.002, 0.004, 0.062, 0.071, front_push=0.002, back_push=0.002),
    ]
    add_loft_rings(b, "hlm_brim", _xf(brim_rings), mat_steel, smooth_deg=72.0, uv_weight=0.36)

    crown_rings = []
    for zf, sc in ((0.712, 1.00), (0.726, 0.99), (0.741, 0.94), (0.755, 0.84), (0.768, 0.65), (0.776, 0.35)):
        crown_rings.append(make_superellipse_ring(cx, cy + 0.002, zf, 0.060 * sc, 0.069 * sc, 20, power=0.98))
    add_loft_rings(b, "hlm_crown", _xf(crown_rings), mat_steel, smooth_deg=76.0, uv_weight=0.52)

    # Central raised molded steel rib (YZ-arc loft)
    rib_rings = []
    n_arc = 9
    for ai in range(n_arc):
        t = (ai / float(n_arc - 1)) * 2.0 - 1.0
        py = cy + 0.002 + t * 0.058
        dome_z = 0.775 - 0.036 * (t * t)
        prof_h = 0.0085 * max(0.18, math.sqrt(max(0.0, 1.0 - t * t * 0.90)))
        rib_rings.append([
            (-0.010, py, dome_z - 0.006),
            (-0.005, py, dome_z + prof_h),
            (0.005, py, dome_z + prof_h),
            (0.010, py, dome_z - 0.006),
        ])
    add_loft_rings(b, "hlm_rib", _xf(rib_rings), mat_steel, smooth_deg=62.0, uv_weight=0.10)

    # Wrap-around leather goggle strap nestled snugly over flared brim
    strap_rings = [
        make_superellipse_ring(cx, cy + 0.002, 0.718, 0.0625, 0.0715, 18, power=0.98),
        make_superellipse_ring(cx, cy + 0.002, 0.731, 0.0615, 0.0705, 18, power=0.98),
    ]
    add_loft_rings(b, "gog_strap", _xf(strap_rings), mat_strap, smooth_deg=60.0, uv_weight=0.18)

    # Twin brass-rimmed brow goggles nestled snug over brow (gz = 0.725)
    def _add_hlm_cyl(name, pos, r, h_len, segs, mat, local_rot, uv_w):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h_len)
        m = xform @ Matrix.Translation(pos) @ Matrix.Rotation(local_rot[2], 4, "Z") @ Matrix.Rotation(local_rot[0], 4, "X")
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._finish_bm(name, bm, mat, smooth_angle_deg=62.0, uv_weight=uv_w)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        yaw = side * math.radians(15.0)
        gx, gy, gz = side * 0.024, cy - 0.068, 0.725
        _add_hlm_cyl(f"gog_bz_{st}", (gx, gy, gz), 0.0195, 0.020, 14, mat_brass, (math.pi * 0.5 - 0.14, 0.0, yaw), 0.09)
        _add_hlm_cyl(f"gog_ln_{st}", (gx, gy - 0.007, gz + 0.001), 0.0145, 0.008, 14, mat_lens, (math.pi * 0.5 - 0.14, 0.0, yaw), 0.06)
    bm_br = bmesh.new()
    bmesh.ops.create_cube(bm_br, size=1.0)
    bmesh.ops.scale(bm_br, vec=(0.018, 0.011, 0.009), verts=bm_br.verts)
    bmesh.ops.transform(bm_br, matrix=xform @ Matrix.Translation((0.0, cy - 0.074, 0.725)), verts=bm_br.verts)
    bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
    b._finish_bm("gog_brg", bm_br, mat_brass, smooth_angle_deg=55.0, uv_weight=0.03)


def _add_knit_scarf_and_tail(b: HeroSceneBuilder, mat_scarf):
    """2 full cozy intertwined scarf wraps (Z=0.594..0.634) + broader soft left-chest tail (+X)."""
    wrap_specs = (
        ("a", 0.598, 0.066, 0.063,  0.010,  0.002, 0.0),
        ("b", 0.620, 0.064, 0.063, -0.009, -0.004, 1.3),
    )
    for tag, z0, rx, ry, tilt_z, y_off, phase in wrap_specs:
        n_loop, n_sec = 16, 7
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

    # Broader soft draped left-chest scarf tail (+X = 0.036, cleanly inside harness strap at +0.072)
    tail_rings = [
        make_superellipse_ring(0.035, -0.068, 0.594, 0.021, 0.009, 10, power=0.80),
        make_superellipse_ring(0.036, -0.087, 0.568, 0.021, 0.009, 10, power=0.80),
        make_superellipse_ring(0.037, -0.096, 0.534, 0.020, 0.008, 10, power=0.80),
        make_superellipse_ring(0.037, -0.096, 0.498, 0.019, 0.007, 10, power=0.82),
        make_superellipse_ring(0.037, -0.093, 0.478, 0.018, 0.005, 10, power=0.85),
    ]
    add_loft_rings(b, "scarf_tail", tail_rings, mat_scarf, smooth_deg=72.0, uv_weight=0.14)


def _add_framed_buckle(b: HeroSceneBuilder, mat_brass):
    by, bz = -0.090, 0.422
    for dz in (-0.014, 0.014):
        b.add_box(f"bkl_h_{dz:.3f}", (0.0, by, bz + dz), (0.036, 0.011, 0.007), mat_brass, bevel=0.0015, uv_weight=0.025)
    for dx in (-0.015, 0.015):
        b.add_box(f"bkl_v_{dx:.3f}", (dx, by, bz), (0.007, 0.011, 0.032), mat_brass, bevel=0.0015, uv_weight=0.025)
    b.add_box("bkl_pin", (0.002, by - 0.004, bz), (0.004, 0.006, 0.026), mat_brass, bevel=0.001, uv_weight=0.015)


def _add_pipe_wrench(b: HeroSceneBuilder, mat_brass, mat_steel, mat_leather):
    """Chunky right-front brass/iron pipe wrench (-X, strictly Z >= 0.296)."""
    wx, wy = -0.068, -0.090
    b.add_box("pw_loop", (wx, wy + 0.008, 0.410), (0.018, 0.016, 0.034), mat_leather, bevel=0.002, uv_weight=0.04)
    b.add_box("pw_shnk", (wx, wy, 0.346), (0.016, 0.011, 0.098), mat_brass, bevel=0.002, uv_weight=0.07)
    b.add_box("pw_col", (wx, wy - 0.001, 0.398), (0.025, 0.017, 0.021), mat_steel, bevel=0.002, uv_weight=0.05)
    b.add_box("pw_jaw_b", (wx - 0.007, wy, 0.418), (0.025, 0.013, 0.017), mat_steel, bevel=0.002, uv_weight=0.04)
    b.add_box("pw_jaw_t", (wx - 0.009, wy, 0.435), (0.029, 0.013, 0.015), mat_steel, bevel=0.002, uv_weight=0.04)
    b.add_cylinder("pw_nut", (wx + 0.006, wy, 0.422), 0.0085, 0.0085, 0.015, 8, mat_brass,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.03)


def _add_pressure_gauge(b: HeroSceneBuilder, mat_brass, mat_dial, mat_leather):
    """Crisp belt-mounted left-front analog pressure gauge (+X, strictly Z >= 0.352)."""
    gx, gy, gz = 0.064, -0.095, 0.402
    b.add_box("pg_loop", (gx, gy + 0.009, 0.422), (0.017, 0.014, 0.028), mat_leather, bevel=0.002, uv_weight=0.03)
    b.add_cylinder("pg_bezel", (gx, gy, gz), 0.026, 0.026, 0.019, 16, mat_brass,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.11)
    b.add_cylinder("pg_face", (gx, gy - 0.0075, gz), 0.0205, 0.0205, 0.006, 16, mat_dial,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)
    b.add_cylinder("pg_stem", (gx, gy, gz - 0.032), 0.006, 0.006, 0.022, 8, mat_brass, uv_weight=0.03)
    b.add_box("pg_cock", (gx, gy, gz - 0.044), (0.018, 0.009, 0.007), mat_brass, bevel=0.001, uv_weight=0.02)


def _add_pressurized_tank_pack(b: HeroSceneBuilder, mat_tank, mat_cyan, mat_brass, mat_copper, mat_strap):
    """Snugger, higher brushed-steel backpack pressure tank (Z=0.406..0.668, wheel Z=0.726)."""
    cy = 0.124
    b.add_box("tnk_yoke", (0.0, 0.086, 0.528), (0.080, 0.056, 0.170), mat_strap, bevel=0.006, uv_weight=0.35)
    for sz in (0.452, 0.600):
        b.add_cylinder(f"tnk_bnd_{sz:.3f}", (0.0, cy, sz), 0.062, 0.062, 0.016, 16, mat_strap, uv_weight=0.14)

    tank_rings = [
        make_superellipse_ring(0.0, cy, 0.406, 0.018, 0.018, 16, power=1.0),
        make_superellipse_ring(0.0, cy, 0.418, 0.044, 0.044, 16, power=1.0),
        make_superellipse_ring(0.0, cy, 0.434, 0.057, 0.057, 16, power=1.0),
        make_superellipse_ring(0.0, cy, 0.628, 0.057, 0.057, 16, power=1.0),
        make_superellipse_ring(0.0, cy, 0.642, 0.053, 0.053, 16, power=1.0),
        make_superellipse_ring(0.0, cy, 0.658, 0.039, 0.039, 16, power=1.0),
        make_superellipse_ring(0.0, cy, 0.668, 0.018, 0.018, 16, power=1.0),
    ]
    add_loft_rings(b, "tnk_body", tank_rings, mat_tank, smooth_deg=74.0, uv_weight=0.95)

    b.add_cylinder("tnk_gl_bot", (0.0, cy, 0.476), 0.0605, 0.0605, 0.010, 16, mat_tank, uv_weight=0.10)
    b.add_cylinder("tnk_glass", (0.0, cy, 0.497), 0.059, 0.059, 0.036, 16, mat_cyan, uv_weight=0.22)
    b.add_cylinder("tnk_gl_top", (0.0, cy, 0.518), 0.0605, 0.0605, 0.010, 16, mat_tank, uv_weight=0.10)

    b.add_cylinder("tnk_neck", (0.0, cy, 0.678), 0.021, 0.017, 0.024, 12, mat_brass, uv_weight=0.08)
    b.add_cylinder("tnk_nut", (0.0, cy, 0.693), 0.023, 0.023, 0.011, 6, mat_brass, uv_weight=0.06)
    b.add_cylinder("tnk_stem", (0.0, cy, 0.712), 0.008, 0.008, 0.030, 8, mat_brass, uv_weight=0.05)
    b.add_cylinder("tnk_wh_hub", (0.0, cy, 0.726), 0.011, 0.011, 0.011, 10, mat_brass, uv_weight=0.03)
    for ang in (0.0, math.pi * 0.5):
        b.add_box(f"tnk_wh_sp_{ang:.2f}", (0.0, cy, 0.726), (0.060, 0.008, 0.008), mat_brass,
                  rot=(0.0, 0.0, ang), bevel=0.0015, uv_weight=0.04)
    # 12x6 torus wheel rim at Z=0.726 (peeks prominently beside shoulder/helmet!)
    bm_r = bmesh.new()
    n_seg, n_tube, r_maj, r_min = 12, 6, 0.029, 0.0055
    verts_grid = []
    for i in range(n_seg):
        a = (2.0 * math.pi * i) / float(n_seg)
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(n_tube):
            b_ang = (2.0 * math.pi * j) / float(n_tube)
            rr = r_maj + math.cos(b_ang) * r_min
            zz = 0.726 + math.sin(b_ang) * r_min
            ring.append(bm_r.verts.new((ca * rr, cy + sa * rr, zz)))
        verts_grid.append(ring)
    for i in range(n_seg):
        r0, r1 = verts_grid[i], verts_grid[(i + 1) % n_seg]
        for j in range(n_tube):
            jn = (j + 1) % n_tube
            bm_r.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    b._finish_bm("tnk_wh_rim", bm_r, mat_brass, smooth_angle_deg=65.0, uv_weight=0.10)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        stations = [
            (side * 0.048, cy, 0.614, 0.0085, 0.0085),
            (side * 0.072, cy, 0.604, 0.0085, 0.0085),
            (side * 0.076, cy, 0.578, 0.0085, 0.0085),
            (side * 0.076, cy, 0.442, 0.0085, 0.0085),
            (side * 0.068, cy - 0.010, 0.398, 0.0085, 0.0085),
            (side * 0.048, 0.086, 0.388, 0.0085, 0.0085),
        ]
        add_organic_limb_tube(b, f"tnk_pipe_{st}", stations, 8, mat_copper, fold_amp=0.0, smooth_deg=68.0, uv_weight=0.14)
    b.add_cylinder("tnk_bot_man", (0.0, cy, 0.388), 0.009, 0.009, 0.130, 8, mat_copper,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.06)
    b.add_cylinder("tnk_bot_spud", (0.0, cy, 0.402), 0.012, 0.012, 0.026, 8, mat_brass, uv_weight=0.04)


def build_hero_cit_engineer(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_cit_engineer_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    mat_coat = make_cit_mat("Mat_CE_Coat", (0.145, 0.185, 0.195), roughness=0.88, metallic=0.02)
    mat_pants = make_cit_mat("Mat_CE_Pants", (0.105, 0.108, 0.102), roughness=0.90, metallic=0.01)
    mat_leather = make_cit_mat("Mat_CE_Leather", (0.145, 0.088, 0.052), roughness=0.78, metallic=0.04)
    mat_sole = make_cit_mat("Mat_CE_Sole", (0.045, 0.042, 0.040), roughness=0.92, metallic=0.02)
    mat_scarf = make_cit_mat("Mat_CE_Scarf", (0.115, 0.120, 0.125), roughness=0.94, metallic=0.00)
    mat_steel = make_cit_mat("Mat_CE_HelmetSteel", (0.175, 0.188, 0.198), roughness=0.62, metallic=0.45)
    mat_tank = make_cit_mat("Mat_CE_TankSteel", (0.205, 0.215, 0.222), roughness=0.60, metallic=0.48)
    mat_cyan = make_cit_mat("Mat_CE_SightCyan", (0.310, 0.450, 0.460), roughness=0.48, metallic=0.05)
    mat_skin = make_cit_mat("Mat_CE_Skin", (0.360, 0.245, 0.195), roughness=0.76, metallic=0.00)
    mat_beard = make_cit_mat("Mat_CE_Beard", (0.130, 0.110, 0.095), roughness=0.92, metallic=0.00)
    mat_brass = make_cit_mat("Mat_CE_Brass", (0.390, 0.295, 0.130), roughness=0.45, metallic=0.52)
    mat_copper = make_cit_mat("Mat_CE_Copper", (0.245, 0.155, 0.115), roughness=0.55, metallic=0.42)
    mat_lens = make_cit_mat("Mat_CE_Lens", (0.120, 0.145, 0.155), roughness=0.35, metallic=0.18)
    mat_dial = make_cit_mat("Mat_CE_Dial", (0.580, 0.540, 0.440), roughness=0.62, metallic=0.02)

    b = HeroSceneBuilder("StudioHero_cit_engineer")

    # 1. Chunky grounded laced boots (Z=0.000..0.152) & heavy contoured trousers (Z=0.138..0.310)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        add_human_boot(b, st, side * 0.064, side, mat_leather, mat_sole, z_top=0.152)
        leg_stations = [
            (side * 0.063,  0.006, 0.138, 0.044, 0.047),
            (side * 0.063,  0.005, 0.172, 0.049, 0.052),
            (side * 0.062, -0.008, 0.212, 0.052, 0.055),
            (side * 0.060, -0.002, 0.262, 0.055, 0.058),
            (side * 0.058,  0.003, 0.310, 0.058, 0.061),
        ]
        add_organic_limb_tube(
            b, f"leg_{st}", leg_stations, 16, mat_pants,
            fold_amp=0.026, fold_freq=6, fold_phase=0.4 if side > 0 else 1.7,
            crease_stations={1: 1.06, 2: 1.03}, smooth_deg=74.0, uv_weight=0.78,
        )

    # 2. Draped slate-teal wool overcoat with S-curve spine & smooth sloping shoulders (hem Z=0.272 m!)
    coat_rings = [
        _add_coat_ring(0.0,  0.012, 0.272, 0.120, 0.094, 22, power=0.86, back_push=0.010, fold_amp=0.028, fold_freq=7, fold_phase=0.3),
        _add_coat_ring(0.0,  0.009, 0.318, 0.116, 0.090, 22, power=0.86, back_push=0.007, fold_amp=0.024, fold_freq=7, fold_phase=0.6),
        _add_coat_ring(0.0,  0.006, 0.366, 0.111, 0.086, 22, power=0.86, fold_amp=0.020, fold_freq=8, fold_phase=1.1),
        _add_coat_ring(0.0,  0.002, 0.402, 0.104, 0.082, 22, power=0.87, fold_amp=0.018, fold_freq=8, fold_phase=1.5),
        _add_coat_ring(0.0,  0.000, 0.422, 0.098, 0.079, 22, power=0.88, fold_amp=0.012, fold_freq=9, fold_phase=0.8),
        _add_coat_ring(0.0, -0.004, 0.448, 0.105, 0.084, 22, power=0.87, fold_amp=0.016, fold_freq=7, fold_phase=2.0),
        _add_coat_ring(0.0, -0.010, 0.486, 0.112, 0.088, 22, power=0.87, front_push=0.005, back_push=0.004, chest_flat=0.005),
        _add_coat_ring(0.0, -0.012, 0.520, 0.119, 0.090, 22, power=0.86, front_push=0.006, back_push=0.005, chest_flat=0.006),
        _add_coat_ring(0.0, -0.007, 0.556, 0.124, 0.087, 22, power=0.86, front_push=0.005, back_push=0.004),
        _add_coat_ring(0.0,  0.000, 0.586, 0.118, 0.079, 22, power=0.88, skew_y=0.004),
        _add_coat_ring(0.0,  0.004, 0.608, 0.092, 0.068, 22, power=0.92, skew_y=0.003),
        _add_coat_ring(0.0,  0.006, 0.625, 0.064, 0.056, 22, power=0.95),
    ]
    add_loft_rings(b, "coat_body", coat_rings, mat_coat, smooth_deg=76.0, uv_weight=2.85)

    # Flush lower coat placket crease below belt + subtle hip flap pockets + 6 double-breasted buttons (2x3)
    b.add_box("coat_plk_lo", (-0.004, -0.079, 0.340), (0.032, 0.006, 0.116), mat_coat,
              rot=(0.06, 0.0, 0.0), bevel=0.002, uv_weight=0.10)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"coat_pkf_{st}", (side * 0.056, -0.080, 0.368), (0.045, 0.012, 0.015), mat_coat,
                  rot=(0.08, 0.0, -side * 0.28), bevel=0.002, uv_weight=0.05)
    for bx in (-0.025, 0.025):
        for bz, by in ((0.460, -0.094), (0.495, -0.101), (0.530, -0.103)):
            b.add_cylinder(f"coat_btn_{bx:.3f}_{bz:.3f}", (bx, by, bz), 0.0062, 0.0062, 0.006, 8, mat_sole,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.02)

    # 3. Leather belt, hollow brass buckle, contoured harness straps, tucked hip pouches (|x|<=0.132), wrench & gauge
    belt_rings = [
        make_superellipse_ring(0.0, 0.000, 0.405, 0.104, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.422, 0.103, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.440, 0.104, 0.086, 22, power=0.88),
    ]
    add_loft_rings(b, "belt_strap", belt_rings, mat_leather, smooth_deg=60.0, uv_weight=0.52)
    _add_framed_buckle(b, mat_brass)

    # Contoured leather backpack harness straps hugging S-curve chest/shoulders cleanly
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        strap_prof = [
            (side * 0.070, -0.078, 0.436, 0.011, 0.006),
            (side * 0.074, -0.090, 0.478, 0.011, 0.006),
            (side * 0.078, -0.096, 0.522, 0.011, 0.006),
            (side * 0.076, -0.088, 0.564, 0.011, 0.006),
            (side * 0.070, -0.056, 0.598, 0.011, 0.006),
            (side * 0.068,  0.004, 0.608, 0.011, 0.006),
            (side * 0.066,  0.064, 0.590, 0.011, 0.006),
        ]
        s_rings = []
        for idx, (sx, sy, sz, hw, ht) in enumerate(strap_prof):
            if idx < 4:
                s_rings.append([(sx - hw, sy + ht, sz), (sx + hw, sy + ht, sz), (sx + hw, sy - ht, sz), (sx - hw, sy - ht, sz)])
            else:
                s_rings.append([(sx - hw, sy, sz - ht), (sx + hw, sy, sz - ht), (sx + hw, sy, sz + ht), (sx - hw, sy, sz + ht)])
        add_loft_rings(b, f"hrn_{st}", s_rings, mat_leather, smooth_deg=55.0, uv_weight=0.14)
        # Side hip leather pouches tucked strictly inside arm-swing threshold (|x| <= 0.132 < 0.138!)
        b.add_box(f"pouch_{st}", (side * 0.114, 0.000, 0.378), (0.036, 0.066, 0.066), mat_leather,
                  bevel=0.005, uv_weight=0.18)

    _add_pipe_wrench(b, mat_brass, mat_steel, mat_leather)
    _add_pressure_gauge(b, mat_brass, mat_dial, mat_leather)

    # 4. Relaxed bent sleeves (leaner -6 mm) ending at Z=0.412 for tall flared leather gauntlets
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        f_phase = 0.25 if side > 0 else 1.45
        arm_stations = [
            (side * 0.072,  0.002, 0.562, 0.026, 0.032),
            (side * 0.100,  0.003, 0.556, 0.041, 0.047),
            (side * 0.122,  0.005, 0.536, 0.045, 0.049),
            (side * 0.140,  0.010, 0.502, 0.042, 0.044),
            (side * 0.150,  0.015, 0.468, 0.040, 0.042),
            (side * 0.160, -0.001, 0.438, 0.038, 0.039),
            (side * 0.166, -0.015, 0.412, 0.036, 0.036),
        ]
        add_organic_limb_tube(
            b, f"sleeve_{st}", arm_stations, 16, mat_coat,
            fold_amp=0.024, fold_freq=5, fold_phase=f_phase,
            crease_stations={4: 1.06, 5: 0.98}, smooth_deg=76.0, uv_weight=0.96,
        )
        # Flush upper-arm pocket patch conforming to leaner sleeve slope
        b.add_box(f"arm_pch_{st}", (side * 0.161, 0.006, 0.508), (0.007, 0.034, 0.036), mat_coat,
                  rot=(0.0, -side * 0.42, 0.0), bevel=0.002, uv_weight=0.05)
        add_human_hand_glove(b, st, (side * 0.166, -0.016, 0.402), side, mat_glove=mat_leather, fwd_angle=0.16)

    # 5. Charcoal knit scarf + tail, anatomical human head (+3 deg yaw) & pitched helmet w/ goggles (-3.5 deg)
    _add_knit_scarf_and_tail(b, mat_scarf)
    add_human_head(b, "head", z_neck=0.620, z_crown=0.742, mat_skin=mat_skin, mat_hair=mat_beard,
                   bearded=True, cy=-0.008, yaw_deg=3.0)
    _add_pitched_engineer_helmet(b, mat_steel, mat_brass, mat_lens, mat_leather, yaw_deg=3.0, pitch_deg=-3.5)

    # 6. Rear pressurized brushed-steel tank backpack
    _add_pressurized_tank_pack(b, mat_tank, mat_cyan, mat_brass, mat_copper, mat_leather)

    out_glb = b.finalize_and_bake(
        stem="cit_engineer",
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
    build_hero_cit_engineer()
