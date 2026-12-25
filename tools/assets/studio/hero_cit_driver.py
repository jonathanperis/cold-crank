#!/usr/bin/env python3
"""Studio Hero v4 Organic Human Rebuild — Asset #40: Driver (`cit_driver`).

Matches #38 `cit_worker`, #39 `cit_engineer` v4 organic human standard, and
docs/assets/cit_driver/01_concept_alone.jpg + 03_turnaround_angles.jpg:
  - Smooth sloping shoulders nested seamlessly into dark-brown leather bomber jacket (hem Z=0.272 m)
  - Relaxed bent elbows & tall flared leather gauntlets (NO detached shoulder balls or stiff A-pose)
  - Plush rolled off-white shearling collar & surface-hugging lofted V-lapels + olive knit turtleneck
  - Anatomical 28x12 clean-shaven human head (+3 deg yaw) + pitched (-3.5 deg) quilted shlemofon
    tanker helmet (3 smooth padded YZ-arc ribs, earflaps, intercom cups, chinstrap & brass goggles)
  - Contoured Sam Browne + vertical chest harness straps w/ brass adjusters, X-back straps (no Z-fight),
    hollow framed brass belt buckle, and 5 flapped leather pouches (4 front/side |x|<=0.134 + rear-right -X)
  - Bloused trousers blending into plush shearling wool boot cuffs & chunky laced boots (Z=0.000)
  - Strictly non-emissive (has_emit=False), matte leather/shearling/cloth ORM (mat_cls=0.0), <= 9,000 tris.

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_cit_driver.py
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


def _add_contour_ribbon(b: HeroSceneBuilder, name: str, pts_hw_ht, mat,
                        use_normal_y: bool = True, smooth_deg: float = 55.0,
                        uv_weight: float = 0.12):
    """Loft a flat leather strap along [(x, y, z, hw, ht), ...] without tube-tangent twist."""
    rings = []
    for x, y, z, hw, ht in pts_hw_ht:
        if use_normal_y:
            rings.append([
                (x - hw, y + ht, z), (x + hw, y + ht, z),
                (x + hw, y - ht, z), (x - hw, y - ht, z),
            ])
        else:
            rings.append([
                (x - hw, y, z - ht), (x + hw, y, z - ht),
                (x + hw, y, z + ht), (x - hw, y, z + ht),
            ])
    add_loft_rings(b, name, rings, mat, smooth_deg=smooth_deg, uv_weight=uv_weight)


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


def _add_flapped_pouch(b: HeroSceneBuilder, tag: str, pos, size, yaw: float, mat_leather, mat_brass):
    """Beveled leather belt pouch with overhanging top flap facing strictly outward."""
    px, py, pz = pos
    w, d, h = size
    b.add_box(f"pouch_{tag}", (px, py, pz), (w, d, h), mat_leather,
              rot=(0.0, 0.0, yaw), bevel=0.0045, uv_weight=0.11)
    # Local -Y rotated around +Z by yaw points to (sin(yaw), -cos(yaw))
    ox = math.sin(yaw) * 0.0022
    oy = -math.cos(yaw) * 0.0022
    b.add_box(f"pflap_{tag}", (px + ox, py + oy, pz + h * 0.30), (w + 0.004, d + 0.004, h * 0.36),
              mat_leather, rot=(0.0, 0.0, yaw), bevel=0.003, uv_weight=0.06)


def _add_shearling_collar_and_lapels(b: HeroSceneBuilder, mat_shear):
    """Plush rolled shearling collar dipping at front V-neck + surface-hugging lofted V-lapels."""
    # Continuous plush storm collar hugging jacket neck (front dips slightly to expose olive knit turtleneck)
    def _collar_ring(z_base: float, rx: float, ry: float, v_dip: float, fold_amp: float, phase: float):
        pts = []
        segs = 22
        for i in range(segs):
            a = (2.0 * math.pi * i) / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            rip = 1.0 + fold_amp * math.sin(9 * a + phase)
            px = math.copysign(abs(ca) ** 0.90, ca) * rx * rip
            py = 0.004 + math.copysign(abs(sa) ** 0.92, sa) * ry * rip
            # Front is sa < 0 (-Y): dip gently toward V-opening around sternum
            dip = v_dip * (max(0.0, -sa) ** 2.0) * math.exp(-((ca) / 0.55) ** 2)
            pts.append((px, py, z_base - dip))
        return pts

    collar_rings = [
        _collar_ring(0.580, 0.088, 0.074, 0.022, 0.028, 0.0),
        _collar_ring(0.606, 0.084, 0.074, 0.018, 0.030, 0.6),
        _collar_ring(0.626, 0.075, 0.069, 0.014, 0.024, 1.1),
        _collar_ring(0.634, 0.062, 0.061, 0.010, 0.012, 1.5),
    ]
    add_loft_rings(b, "shear_collar", collar_rings, mat_shear, smooth_deg=76.0, uv_weight=0.62)

    # Surface-hugging lofted plush shearling V-lapels (NO boxy tiles or floating corners!)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        stations = [
            (side * 0.011, -0.098, 0.510, 0.014, 0.008),
            (side * 0.028, -0.099, 0.536, 0.026, 0.011),
            (side * 0.048, -0.093, 0.562, 0.030, 0.012),
            (side * 0.064, -0.079, 0.584, 0.026, 0.012),
            (side * 0.074, -0.056, 0.598, 0.020, 0.011),
            (side * 0.075, -0.028, 0.604, 0.013, 0.009),
        ]
        rings = []
        for idx, (px, py, pz, w, thk) in enumerate(stations):
            ang = math.atan2(py + 0.002, px)
            nx, ny = math.cos(ang), math.sin(ang)
            tx, ty = -ny, nx
            puff = 1.0 + 0.08 * math.sin(idx * 1.4)
            ring = [
                (px - tx * w * 0.60 - nx * 0.009, py - ty * w * 0.60 - ny * 0.009, pz),
                (px - tx * w * 0.45 + nx * thk * puff, py - ty * w * 0.45 + ny * thk * puff, pz + 0.002),
                (px + tx * w * 0.50 + nx * thk * puff, py + ty * w * 0.50 + ny * thk * puff, pz + 0.004),
                (px + tx * w * 0.62 - nx * 0.011, py + ty * w * 0.62 - ny * 0.011, pz + 0.001),
            ]
            rings.append(ring)
        add_loft_rings(b, f"shear_lap_{st}", rings, mat_shear, smooth_deg=78.0, uv_weight=0.28)


def _add_pitched_tanker_helmet(b: HeroSceneBuilder, mat_leather, mat_brass, mat_lens, mat_strap,
                               yaw_deg: float = 3.0, pitch_deg: float = -3.5):
    """Pitched quilted leather shlemofon tanker helmet w/ 3 padded ribs, ear cups, chinstrap & goggles."""
    pivot = Vector((0.0, -0.006, 0.722))
    xform = (
        Matrix.Translation(pivot)
        @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(pitch_deg), 4, "X")
        @ Matrix.Translation(-pivot)
    )

    def _xf(rings):
        return [[tuple(xform @ Vector(p)) for p in r] for r in rings]

    def _add_hlm_cyl(name, pos, r, h_len, segs, mat, local_rot, uv_w):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h_len)
        m = (xform @ Matrix.Translation(pos)
             @ Matrix.Rotation(local_rot[2], 4, "Z")
             @ Matrix.Rotation(local_rot[1], 4, "Y")
             @ Matrix.Rotation(local_rot[0], 4, "X"))
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._finish_bm(name, bm, mat, smooth_angle_deg=68.0, uv_weight=uv_w)

    cx, cy = 0.0, -0.006
    # Snug quilted leather skull rim framing forehead/temples/nape
    rim_rings = [
        make_superellipse_ring(cx, cy + 0.002, 0.696, 0.058, 0.066, 20, power=0.96, front_push=0.004),
        make_superellipse_ring(cx, cy + 0.002, 0.712, 0.060, 0.069, 20, power=0.96),
    ]
    add_loft_rings(b, "shl_rim", _xf(rim_rings), mat_leather, smooth_deg=72.0, uv_weight=0.28)

    # Smooth domed leather helmet crown (Z = 0.708 .. 0.774)
    crown_rings = []
    for zf, sc in ((0.708, 1.00), (0.724, 0.99), (0.739, 0.94), (0.753, 0.84), (0.765, 0.65), (0.774, 0.35)):
        crown_rings.append(make_superellipse_ring(cx, cy + 0.002, zf, 0.0595 * sc, 0.0685 * sc, 20, power=0.98))
    add_loft_rings(b, "shl_crown", _xf(crown_rings), mat_leather, smooth_deg=76.0, uv_weight=0.48)

    # 3 smooth padded YZ-arc quilted shlemofon crown ribs (5-point rounded profile — zero boxy ridge!)
    for rx, r_h, r_w, y_span, z_top in (
        ( 0.000, 0.0095, 0.0110, 0.060, 0.772),
        (-0.026, 0.0082, 0.0090, 0.051, 0.764),
        ( 0.026, 0.0082, 0.0090, 0.051, 0.764),
    ):
        rib_rings = []
        n_arc = 11
        for ai in range(n_arc):
            t = (ai / float(n_arc - 1)) * 2.0 - 1.0
            py = cy + 0.002 + t * y_span
            dome_z = z_top - 0.036 * (t * t)
            prof_h = r_h * max(0.16, math.sqrt(max(0.0, 1.0 - t * t * 0.92)))
            rib_rings.append([
                (rx - r_w, py, dome_z - 0.006),
                (rx - r_w * 0.72, py, dome_z + prof_h * 0.72),
                (rx, py, dome_z + prof_h),
                (rx + r_w * 0.72, py, dome_z + prof_h * 0.72),
                (rx + r_w, py, dome_z - 0.006),
            ])
        add_loft_rings(b, f"shl_rib_{rx:.3f}", _xf(rib_rings), mat_leather, smooth_deg=72.0, uv_weight=0.11)

    # Contoured rounded leather earflaps + round intercom ear-cup housings
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        bm_ef = bmesh.new()
        bmesh.ops.create_icosphere(bm_ef, subdivisions=2, radius=1.0)
        bmesh.ops.scale(bm_ef, vec=(0.013, 0.027, 0.037), verts=bm_ef.verts)
        bmesh.ops.transform(bm_ef, matrix=xform @ Matrix.Translation((side * 0.054, cy + 0.007, 0.680)), verts=bm_ef.verts)
        bmesh.ops.recalc_face_normals(bm_ef, faces=bm_ef.faces)
        b._finish_bm(f"shl_ear_{st}", bm_ef, mat_leather, smooth_angle_deg=76.0, uv_weight=0.14)
        _add_hlm_cyl(f"shl_cup_{st}", (side * 0.064, cy + 0.007, 0.681), 0.0155, 0.009, 14,
                     mat_strap, (0.0, math.pi * 0.5, 0.0), 0.05)

    # Thin leather chinstrap hugging under jawline cleanly from left earflap to right earflap
    chin_pts = []
    for i in range(9):
        t = (i / 8.0) * 2.0 - 1.0
        px = t * 0.053
        py = cy - 0.012 - 0.036 * (1.0 - t * t)
        pz = 0.654 - 0.024 * (1.0 - t * t)
        chin_pts.append((px, py, pz, 0.0052, 0.0052))
    chin_xf = [(*tuple(xform @ Vector((p[0], p[1], p[2]))), p[3], p[4]) for p in chin_pts]
    add_organic_limb_tube(b, "shl_chin", chin_xf, 8, mat_strap, fold_amp=0.0, smooth_deg=65.0, uv_weight=0.06)

    # Rear nape leather flap wrapping back of skull cleanly
    nape_rings = [
        make_superellipse_ring(cx, cy + 0.020, 0.648, 0.050, 0.045, 16, power=0.92),
        make_superellipse_ring(cx, cy + 0.015, 0.698, 0.056, 0.055, 16, power=0.94),
    ]
    add_loft_rings(b, "shl_nape", _xf(nape_rings), mat_leather, smooth_deg=70.0, uv_weight=0.20)

    # Wrap-around leather goggle strap + twin brass-rimmed aviator brow goggles (gz = 0.726)
    strap_rings = [
        make_superellipse_ring(cx, cy + 0.002, 0.718, 0.0615, 0.0705, 18, power=0.98),
        make_superellipse_ring(cx, cy + 0.002, 0.732, 0.0605, 0.0695, 18, power=0.98),
    ]
    add_loft_rings(b, "gog_strap", _xf(strap_rings), mat_strap, smooth_deg=62.0, uv_weight=0.18)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        yaw = side * math.radians(15.0)
        gx, gy, gz = side * 0.024, cy - 0.067, 0.726
        _add_hlm_cyl(f"gog_bz_{st}", (gx, gy, gz), 0.0195, 0.020, 14, mat_brass,
                     (math.pi * 0.5 - 0.14, 0.0, yaw), 0.09)
        _add_hlm_cyl(f"gog_ln_{st}", (gx, gy - 0.007, gz + 0.001), 0.0145, 0.008, 14, mat_lens,
                     (math.pi * 0.5 - 0.14, 0.0, yaw), 0.06)
    bm_br = bmesh.new()
    bmesh.ops.create_cube(bm_br, size=1.0)
    bmesh.ops.scale(bm_br, vec=(0.018, 0.011, 0.009), verts=bm_br.verts)
    bmesh.ops.transform(bm_br, matrix=xform @ Matrix.Translation((0.0, cy - 0.073, 0.726)), verts=bm_br.verts)
    bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
    b._finish_bm("gog_brg", bm_br, mat_brass, smooth_angle_deg=55.0, uv_weight=0.03)


def build_hero_cit_driver(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_cit_driver_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    mat_jacket = make_cit_mat("Mat_CD_Jacket", (0.145, 0.096, 0.068), roughness=0.80, metallic=0.03)
    mat_leather = make_cit_mat("Mat_CD_Leather", (0.125, 0.078, 0.050), roughness=0.78, metallic=0.04)
    mat_pants = make_cit_mat("Mat_CD_Pants", (0.105, 0.108, 0.098), roughness=0.90, metallic=0.01)
    mat_sole = make_cit_mat("Mat_CD_Sole", (0.045, 0.042, 0.040), roughness=0.92, metallic=0.02)
    mat_shear = make_cit_mat("Mat_CD_Shearling", (0.460, 0.425, 0.365), roughness=0.96, metallic=0.00)
    mat_knit = make_cit_mat("Mat_CD_Knit", (0.130, 0.130, 0.112), roughness=0.94, metallic=0.00)
    mat_skin = make_cit_mat("Mat_CD_Skin", (0.365, 0.252, 0.200), roughness=0.76, metallic=0.00)
    mat_brass = make_cit_mat("Mat_CD_Brass", (0.390, 0.295, 0.130), roughness=0.45, metallic=0.52)
    mat_lens = make_cit_mat("Mat_CD_Lens", (0.115, 0.132, 0.142), roughness=0.35, metallic=0.18)

    b = HeroSceneBuilder("StudioHero_cit_driver")

    # 1. Grounded chunky boots (Z=0.000..0.150), plush shearling cuffs & bloused trousers (Z=0.148..0.310)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        add_human_boot(b, st, side * 0.065, side, mat_leather, mat_sole, z_top=0.150)
        cuff_rings = [
            make_superellipse_ring(side * 0.064, 0.007, 0.130, 0.042, 0.046, 18, power=0.92, fold_amp=0.028, fold_freq=7),
            make_superellipse_ring(side * 0.063, 0.007, 0.150, 0.047, 0.051, 18, power=0.92, fold_amp=0.036, fold_freq=8, fold_phase=0.5),
            make_superellipse_ring(side * 0.063, 0.006, 0.166, 0.044, 0.048, 18, power=0.94, fold_amp=0.022, fold_freq=7),
        ]
        add_loft_rings(b, f"boot_cuf_{st}", cuff_rings, mat_shear, smooth_deg=74.0, uv_weight=0.24)
        leg_stations = [
            (side * 0.063,  0.006, 0.148, 0.044, 0.047),
            (side * 0.063,  0.004, 0.178, 0.052, 0.055),
            (side * 0.062, -0.008, 0.214, 0.054, 0.057),
            (side * 0.060, -0.002, 0.264, 0.056, 0.059),
            (side * 0.058,  0.003, 0.310, 0.058, 0.061),
        ]
        add_organic_limb_tube(
            b, f"leg_{st}", leg_stations, 16, mat_pants,
            fold_amp=0.026, fold_freq=6, fold_phase=0.4 if side > 0 else 1.7,
            crease_stations={1: 1.08, 2: 1.05}, smooth_deg=74.0, uv_weight=0.78,
        )

    # 2. Draped dark-brown leather bomber jacket (hem strictly Z=0.272 m > 0.268 shader split!)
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
        _add_coat_ring(0.0,  0.006, 0.624, 0.064, 0.056, 22, power=0.95),
    ]
    add_loft_rings(b, "coat_body", coat_rings, mat_jacket, smooth_deg=76.0, uv_weight=2.85)

    # Flush lower front placket crease below belt + olive knit turtleneck peeking at front V-opening
    b.add_box("coat_plk_lo", (-0.004, -0.079, 0.340), (0.032, 0.006, 0.116), mat_jacket,
              rot=(0.06, 0.0, 0.0), bevel=0.002, uv_weight=0.10)
    neck_rings = [
        make_superellipse_ring(0.0, -0.006, 0.562, 0.048, 0.048, 18, power=0.96),
        make_superellipse_ring(0.0, -0.006, 0.600, 0.045, 0.045, 18, power=0.96),
        make_superellipse_ring(0.0, -0.006, 0.628, 0.042, 0.042, 18, power=0.96),
    ]
    add_loft_rings(b, "knit_neck", neck_rings, mat_knit, smooth_deg=68.0, uv_weight=0.22)
    _add_shearling_collar_and_lapels(b, mat_shear)

    # 3. Utility leather belt, hollow brass buckle, 5 flapped pouches (|x|<=0.134) & contoured harness straps
    belt_rings = [
        make_superellipse_ring(0.0, 0.000, 0.405, 0.104, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.422, 0.103, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.440, 0.104, 0.086, 22, power=0.88),
    ]
    add_loft_rings(b, "belt_strap", belt_rings, mat_leather, smooth_deg=60.0, uv_weight=0.52)
    _add_framed_buckle(b, mat_brass)

    # 4 front/side pouches (strictly |x| <= 0.134 < 0.138 arm-swing threshold) + 1 rear-right (-X) pouch
    # Note: yaw = atan2(out_x, -out_y) so local -Y faces strictly outward around the belt oval.
    for tag, pos, size, yaw in (
        ("fR", (-0.050, -0.089, 0.418), (0.036, 0.028, 0.052), -0.18),
        ("fL", ( 0.050, -0.089, 0.418), (0.036, 0.028, 0.052),  0.18),
        ("sR", (-0.095, -0.052, 0.418), (0.036, 0.028, 0.052), -0.92),
        ("sL", ( 0.095, -0.052, 0.418), (0.036, 0.028, 0.052),  0.92),
        ("bR", (-0.078,  0.076, 0.418), (0.038, 0.030, 0.054), -2.55),
    ):
        _add_flapped_pouch(b, tag, pos, size, yaw, mat_leather, mat_brass)

    # Front vertical harness straps w/ small brass adjuster buckles + over-shoulder connectors
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_contour_ribbon(b, f"hrn_vf_{st}", [
            (side * 0.070, -0.072, 0.436, 0.011, 0.006),
            (side * 0.074, -0.084, 0.478, 0.011, 0.006),
            (side * 0.076, -0.091, 0.520, 0.011, 0.006),
            (side * 0.074, -0.082, 0.562, 0.011, 0.006),
            (side * 0.069, -0.052, 0.594, 0.011, 0.006),
        ], mat_leather, use_normal_y=True, uv_weight=0.10)
        b.add_box(f"hrn_bkl_{st}", (side * 0.076, -0.094, 0.515), (0.026, 0.010, 0.018), mat_brass,
                  bevel=0.002, uv_weight=0.03)
        _add_contour_ribbon(b, f"hrn_top_{st}", [
            (side * 0.069, -0.050, 0.596, 0.011, 0.006),
            (side * 0.068,  0.004, 0.604, 0.011, 0.006),
            (side * 0.066,  0.058, 0.586, 0.011, 0.006),
        ], mat_leather, use_normal_y=False, uv_weight=0.07)

    # Front diagonal Sam Browne cross-chest strap (-X shoulder -> +X waist, hugging jacket tightly)
    _add_contour_ribbon(b, "hrn_diag", [
        (-0.060, -0.088, 0.570, 0.010, 0.0055),
        (-0.030, -0.099, 0.534, 0.010, 0.0055),
        ( 0.004, -0.100, 0.496, 0.010, 0.0055),
        ( 0.038, -0.096, 0.462, 0.010, 0.0055),
        ( 0.068, -0.084, 0.436, 0.010, 0.0055),
    ], mat_leather, use_normal_y=True, uv_weight=0.10)
    b.add_box("hrn_diag_bkl", (0.016, -0.103, 0.483), (0.022, 0.009, 0.016), mat_brass,
              rot=(0.0, 0.72, 0.0), bevel=0.0015, uv_weight=0.02)

    # Back X-crossed straps hugging curved jacket back tightly (+0.005 m offset — ZERO bridge or Z-fight!)
    for tag, sx, y_off in (("A", -1.0, 0.0), ("B", 1.0, 0.005)):
        _add_contour_ribbon(b, f"hrn_xb_{tag}", [
            ( sx * 0.066, 0.066 + y_off, 0.586, 0.0105, 0.0048),
            ( sx * 0.033, 0.078 + y_off, 0.550, 0.0105, 0.0048),
            ( 0.000,      0.080 + y_off, 0.512, 0.0105, 0.0048),
            (-sx * 0.032, 0.076 + y_off, 0.474, 0.0105, 0.0048),
            (-sx * 0.062, 0.073 + y_off, 0.436, 0.0105, 0.0048),
        ], mat_leather, use_normal_y=True, uv_weight=0.10)

    # 4. Relaxed bent organic sleeves tapering snugly into tall flared leather gauntlets (no undercut notch!)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        f_phase = 0.25 if side > 0 else 1.45
        arm_stations = [
            (side * 0.072,  0.002, 0.562, 0.026, 0.032),
            (side * 0.100,  0.003, 0.556, 0.041, 0.047),
            (side * 0.122,  0.005, 0.536, 0.045, 0.049),
            (side * 0.140,  0.010, 0.502, 0.042, 0.044),
            (side * 0.150,  0.015, 0.468, 0.040, 0.042),
            (side * 0.160, -0.001, 0.438, 0.036, 0.037),
            (side * 0.165, -0.014, 0.410, 0.029, 0.029),
        ]
        add_organic_limb_tube(
            b, f"sleeve_{st}", arm_stations, 16, mat_jacket,
            fold_amp=0.024, fold_freq=5, fold_phase=f_phase,
            crease_stations={4: 1.06, 5: 0.98}, smooth_deg=76.0, uv_weight=0.96,
        )
        add_human_hand_glove(b, st, (side * 0.166, -0.016, 0.402), side, mat_glove=mat_leather, fwd_angle=0.16)

    # 5. Clean-shaven anatomical head (+3 deg yaw) & pitched (-3.5 deg) quilted shlemofon + brow goggles
    add_human_head(b, "head", z_neck=0.620, z_crown=0.742, mat_skin=mat_skin, mat_hair=mat_leather,
                   bearded=False, cy=-0.008, yaw_deg=3.0)
    _add_pitched_tanker_helmet(b, mat_leather, mat_brass, mat_lens, mat_sole, yaw_deg=3.0, pitch_deg=-3.5)

    out_glb = b.finalize_and_bake(
        stem="cit_driver",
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
    build_hero_cit_driver()
