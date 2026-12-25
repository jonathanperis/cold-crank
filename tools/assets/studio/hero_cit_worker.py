#!/usr/bin/env python3
"""Studio Hero v3 Organic Human Rebuild — Asset #38: Worker (`cit_worker`).

Natural human-proportioned miniature-diorama worker matching
docs/assets/cit_worker/01_concept_alone.jpg & 03_turnaround_angles.jpg:
  - Smooth sloping trapezius/shoulders (NO detached shoulder balls)
  - Subtle S-curve spine, draped double-breasted wool peacoat (coat hem Z=0.272 m)
  - Continuous upturned storm collar & flush contoured V-notched lapels (NO boxy tiles)
  - 3 intertwined diagonal knit wool scarf wraps hugging neck/chin
  - Relaxed arms with natural elbow bend & cupped gloved hands (|x| ~ 0.188 m, NOT stiff A-pose)
  - Grounded bloused winter trousers blending naturally into chunky laced boots (Z=0.000)
  - Anatomical 28x12 human head (yaw=+3 deg) + pitched (-3.5 deg) 3-rib hard hat
  - Strictly non-emissive (has_emit=False), matte wool/leather/skin ORM (mat_cls=0.0).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_cit_worker.py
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
                   segs: int = 28, power: float = 0.88,
                   front_push: float = 0.0, back_push: float = 0.0,
                   chest_flat: float = 0.0, fold_amp: float = 0.0,
                   fold_freq: int = 7, fold_phase: float = 0.0,
                   skew_y: float = 0.0):
    """Build organic coat cross-section with gentle chest/back flattening and asymmetric cloth drape."""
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
        # Slight rear skirt flare or forward shoulder slope via subtle skew_y
        pz = z + skew_y * sa
        pts.append((cx + px, cy + py, pz))
    return pts


def _add_pitched_hard_hat(b: HeroSceneBuilder, mat_hat, yaw_deg: float = 3.0, pitch_deg: float = -3.5):
    """Ribbed ochre-yellow industrial hard hat pitched slightly forward over brow (Z=0.708..0.788)."""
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
    # Curved rain-gutter brim flared gently forward over eyes
    brim_rings = [
        make_superellipse_ring(cx, cy, 0.710, 0.068, 0.080, 28, power=0.98, front_push=0.015, back_push=0.007),
        make_superellipse_ring(cx, cy, 0.716, 0.070, 0.082, 28, power=0.98, front_push=0.016, back_push=0.008),
        make_superellipse_ring(cx, cy, 0.721, 0.061, 0.073, 28, power=0.98, front_push=0.003, back_push=0.001),
    ]
    add_loft_rings(b, "hat_brim", _xf(brim_rings), mat_hat, smooth_deg=72.0, uv_weight=0.38)

    # Smooth domed industrial shell (Z = 0.714 .. 0.782)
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
        crown_rings.append(make_superellipse_ring(cx, cy + ys, zf, 0.059 * sc, 0.069 * sc, 28, power=0.98))
    add_loft_rings(b, "hat_crown", _xf(crown_rings), mat_hat, smooth_deg=76.0, uv_weight=0.56)

    # 3 smooth sculpted longitudinal crown ribs seamlessly merging into dome (YZ-arc loft)
    for rx, r_h, r_w, y_span in (
        (0.0, 0.0072, 0.0105, 0.061),
        (-0.025, 0.0044, 0.0062, 0.047),
        (0.025, 0.0044, 0.0062, 0.047),
    ):
        rib_rings = []
        n_arc = 13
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


def _add_contoured_lapels(b: HeroSceneBuilder, mat_coat):
    """Draped V-notched wool peacoat lapels conforming tightly from chest center up to storm collar."""
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        # Sample exact curved chest/collar surface so lapels wrap seamlessly with zero floating notches!
        stations = [
            (side * 0.010, -0.098, 0.514, 0.014, 0.006),
            (side * 0.026, -0.098, 0.538, 0.024, 0.007),
            (side * 0.044, -0.091, 0.562, 0.026, 0.008),
            (side * 0.058, -0.078, 0.582, 0.022, 0.008),
            (side * 0.068, -0.058, 0.596, 0.016, 0.007),
            (side * 0.072, -0.032, 0.602, 0.011, 0.006),
        ]
        rings = []
        for (px, py, pz, w, thk) in stations:
            ang = math.atan2(py + 0.002, px)
            nx, ny = math.cos(ang), math.sin(ang)
            tx, ty = -ny, nx
            ring = [
                (px - tx * w * 0.60 - nx * 0.006, py - ty * w * 0.60 - ny * 0.006, pz),
                (px - tx * w * 0.48 + nx * thk,   py - ty * w * 0.48 + ny * thk,   pz + 0.001),
                (px + tx * w * 0.52 + nx * thk,   py + ty * w * 0.52 + ny * thk,   pz + 0.003),
                (px + tx * w * 0.62 - nx * 0.008, py + ty * w * 0.62 - ny * 0.008, pz + 0.001),
            ]
            rings.append(ring)
        add_loft_rings(b, f"coat_lap_{st}", rings, mat_coat, smooth_deg=76.0, uv_weight=0.24)

    # Flush contoured lower-hip flap pockets (tucked cleanly into curved coat skirt!)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"coat_pkt_{st}", (side * 0.056, -0.076, 0.344), (0.044, 0.012, 0.054), mat_coat,
                  rot=(0.06, 0.0, -side * 0.28), bevel=0.004, uv_weight=0.10)
        b.add_box(f"coat_pkf_{st}", (side * 0.057, -0.080, 0.369), (0.047, 0.013, 0.015), mat_coat,
                  rot=(0.09, 0.0, -side * 0.28), bevel=0.003, uv_weight=0.05)


def _add_knit_scarf(b: HeroSceneBuilder, mat_scarf):
    """3 intertwined overlapping diagonal ribbed knit wool scarf wraps hugging neck & chin."""
    wrap_specs = (
        ("a", 0.594, 0.058, 0.057, 0.012, 0.004, 0.0),
        ("b", 0.612, 0.057, 0.058, -0.010, -0.006, 1.1),
        ("c", 0.628, 0.052, 0.053, 0.007, -0.004, 2.3),
    )
    for tag, z0, rx, ry, tilt_z, y_off, phase in wrap_specs:
        pts = []
        n_loop = 20
        for i in range(n_loop):
            a = (2.0 * math.pi * i) / float(n_loop)
            ca, sa = math.cos(a), math.sin(a)
            # Thick soft diagonal wrap slightly tucked at throat front (-Y)
            px = ca * rx * (1.0 + 0.05 * math.sin(5 * a + phase))
            py = -0.004 + y_off + sa * ry * (1.0 + 0.04 * math.cos(4 * a + phase))
            pz = z0 + tilt_z * ca + 0.005 * sa
            pts.append((px, py, pz))
        # Loft thick rounded tube loop (closed ring)
        bm = bmesh.new()
        n_sec = 8
        v_rings = []
        for i in range(n_loop):
            p_prev = Vector(pts[(i - 1) % n_loop])
            p_curr = Vector(pts[i])
            p_next = Vector(pts[(i + 1) % n_loop])
            tan = (p_next - p_prev).normalized()
            up = Vector((0.0, 0.0, 1.0))
            out = tan.cross(up).normalized()
            loc_up = out.cross(tan).normalized()
            r_x = 0.013 + 0.002 * math.sin(i * 1.1 + phase)
            r_z = 0.014 + 0.002 * math.cos(i * 0.9 + phase)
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
        b._finish_bm(f"scarf_{tag}", bm, mat_scarf, smooth_angle_deg=76.0, uv_weight=0.26)


def _add_framed_buckle(b: HeroSceneBuilder, mat_brass):
    """Sculpted hollow rectangular brass belt buckle frame + center tongue bar."""
    by, bz = -0.089, 0.422
    # Top/bottom bars
    for dz in (-0.014, 0.014):
        b.add_box(f"bkl_h_{dz:.3f}", (0.0, by, bz + dz), (0.036, 0.011, 0.007), mat_brass, bevel=0.002, uv_weight=0.025)
    # Left/right bars
    for dx in (-0.015, 0.015):
        b.add_box(f"bkl_v_{dx:.3f}", (dx, by, bz), (0.007, 0.011, 0.032), mat_brass, bevel=0.002, uv_weight=0.025)
    # Center pin prong
    b.add_box("bkl_pin", (0.002, by - 0.004, bz), (0.004, 0.006, 0.026), mat_brass, bevel=0.001, uv_weight=0.015)


def _add_hanging_wrench(b: HeroSceneBuilder, mat_steel, mat_leather):
    """Dangling dark forged steel open-end wrench on left-front belt loop (+X, strictly Z >= 0.296)."""
    wx, wy = 0.064, -0.086
    b.add_box("wr_loop", (wx, wy + 0.007, 0.402), (0.015, 0.014, 0.028), mat_leather, bevel=0.002, uv_weight=0.04)
    b.add_box("wr_shnk", (wx, wy, 0.354), (0.012, 0.009, 0.072), mat_steel, bevel=0.002, uv_weight=0.06)
    b.add_cylinder("wr_top", (wx, wy, 0.391), 0.012, 0.012, 0.009, 12, mat_steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.04)
    b.add_box("wr_head", (wx, wy, 0.312), (0.024, 0.010, 0.018), mat_steel, bevel=0.002, uv_weight=0.05)
    for jx in (-0.0085, 0.0085):
        b.add_box(f"wr_jaw_{jx:.4f}", (wx + jx, wy, 0.300), (0.0065, 0.010, 0.014), mat_steel, bevel=0.0015, uv_weight=0.03)


def build_hero_cit_worker(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_cit_worker_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    mat_coat = make_cit_mat("Mat_CW_Coat", (0.125, 0.132, 0.140), roughness=0.88, metallic=0.02)
    mat_pants = make_cit_mat("Mat_CW_Pants", (0.100, 0.105, 0.110), roughness=0.90, metallic=0.01)
    mat_leather = make_cit_mat("Mat_CW_Leather", (0.145, 0.088, 0.052), roughness=0.78, metallic=0.04)
    mat_sole = make_cit_mat("Mat_CW_Sole", (0.045, 0.042, 0.040), roughness=0.92, metallic=0.02)
    mat_scarf = make_cit_mat("Mat_CW_Scarf", (0.285, 0.240, 0.175), roughness=0.94, metallic=0.00)
    mat_hat = make_cit_mat("Mat_CW_HardHat", (0.480, 0.360, 0.095), roughness=0.68, metallic=0.06)
    mat_skin = make_cit_mat("Mat_CW_Skin", (0.360, 0.245, 0.195), roughness=0.76, metallic=0.00)
    mat_beard = make_cit_mat("Mat_CW_Beard", (0.140, 0.120, 0.105), roughness=0.92, metallic=0.00)
    mat_brass = make_cit_mat("Mat_CW_Brass", (0.380, 0.285, 0.120), roughness=0.45, metallic=0.55)
    mat_steel = make_cit_mat("Mat_CW_Steel", (0.155, 0.160, 0.168), roughness=0.56, metallic=0.58)

    b = HeroSceneBuilder("StudioHero_cit_worker")

    # 1. Chunky grounded laced boots (Z=0.000..0.152) & heavy contoured winter trousers (Z=0.138..0.310)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        add_human_boot(b, st, side * 0.064, side, mat_leather, mat_sole, z_top=0.152)
        # Natural thigh -> forward knee curve -> bloused calf smoothly meeting wide boot collar (zero ankle pinch!)
        leg_stations = [
            (side * 0.063,  0.006, 0.138, 0.044, 0.047),  # tucked cleanly into wide boot collar
            (side * 0.063,  0.005, 0.172, 0.049, 0.052),  # bloused lower calf cuff
            (side * 0.062, -0.008, 0.212, 0.052, 0.055),  # natural slightly forward knee
            (side * 0.060, -0.002, 0.262, 0.055, 0.058),  # upper knee / lower thigh
            (side * 0.058,  0.003, 0.310, 0.058, 0.061),  # thigh hidden comfortably inside coat skirt
        ]
        add_organic_limb_tube(
            b, f"leg_{st}", leg_stations, 20, mat_pants,
            fold_amp=0.028, fold_freq=6, fold_phase=0.4 if side > 0 else 1.7,
            crease_stations={1: 1.06, 2: 1.03}, smooth_deg=74.0, uv_weight=0.78,
        )

    # 2. Draped wool double-breasted peacoat with S-curve spine & smooth sloping shoulders (Z=0.272..0.625)
    coat_rings = [
        _add_coat_ring(0.0,  0.012, 0.272, 0.120, 0.094, 24, power=0.86, back_push=0.010, fold_amp=0.030, fold_freq=7, fold_phase=0.3),
        _add_coat_ring(0.0,  0.009, 0.318, 0.116, 0.090, 24, power=0.86, back_push=0.007, fold_amp=0.026, fold_freq=7, fold_phase=0.6),
        _add_coat_ring(0.0,  0.006, 0.366, 0.111, 0.086, 24, power=0.86, fold_amp=0.022, fold_freq=8, fold_phase=1.1),
        _add_coat_ring(0.0,  0.002, 0.402, 0.104, 0.082, 24, power=0.87, fold_amp=0.020, fold_freq=8, fold_phase=1.5),
        _add_coat_ring(0.0,  0.000, 0.422, 0.098, 0.079, 24, power=0.88, fold_amp=0.012, fold_freq=9, fold_phase=0.8),  # belted waist
        _add_coat_ring(0.0, -0.004, 0.448, 0.105, 0.084, 24, power=0.87, fold_amp=0.018, fold_freq=7, fold_phase=2.0),
        _add_coat_ring(0.0, -0.010, 0.486, 0.114, 0.089, 24, power=0.87, front_push=0.005, back_push=0.004, chest_flat=0.005),
        _add_coat_ring(0.0, -0.012, 0.520, 0.125, 0.092, 24, power=0.86, front_push=0.006, back_push=0.005, chest_flat=0.006),
        _add_coat_ring(0.0, -0.007, 0.556, 0.132, 0.089, 24, power=0.86, front_push=0.005, back_push=0.004),
        _add_coat_ring(0.0,  0.000, 0.586, 0.126, 0.080, 24, power=0.88, skew_y=0.004),  # smooth wide sloping shoulders!
        _add_coat_ring(0.0,  0.004, 0.608, 0.094, 0.068, 24, power=0.92, skew_y=0.003),  # trapezius taper
        _add_coat_ring(0.0,  0.006, 0.625, 0.064, 0.056, 24, power=0.95),
    ]
    add_loft_rings(b, "coat_body", coat_rings, mat_coat, smooth_deg=76.0, uv_weight=2.85)

    # Subtle lower coat placket crease below belt (chest overlap painted seamlessly in Option A!)
    b.add_box("coat_plk_lo", (-0.004, -0.079, 0.340), (0.032, 0.006, 0.116), mat_coat,
              rot=(0.06, 0.0, 0.0), bevel=0.003, uv_weight=0.10)

    # Continuous upturned storm collar hugging neck/shoulders + sweeping contoured V-lapels + flap pockets
    collar_rings = [
        _add_coat_ring(0.0, 0.005, 0.586, 0.084, 0.072, 24, power=0.92, front_push=0.004),
        _add_coat_ring(0.0, 0.005, 0.608, 0.078, 0.069, 24, power=0.92, front_push=0.003, back_push=0.005),
        _add_coat_ring(0.0, 0.004, 0.626, 0.068, 0.061, 24, power=0.95),
    ]
    add_loft_rings(b, "coat_collar", collar_rings, mat_coat, smooth_deg=74.0, uv_weight=0.52)
    _add_contoured_lapels(b, mat_coat)

    # 4 flush low-profile double-breasted buttons (2x2 nestled cleanly into wool chest!)
    for bx in (-0.025, 0.025):
        for bz, by in ((0.468, -0.096), (0.506, -0.103)):
            b.add_cylinder(f"coat_btn_{bx:.3f}_{bz:.3f}", (bx, by, bz), 0.0068, 0.0068, 0.0065, 10, mat_sole,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.02)

    # 3. Contoured utility leather belt, 3 keepers, hollow brass buckle, right pouch (|x|<=0.135) & wrench
    belt_rings = [
        make_superellipse_ring(0.0, 0.000, 0.405, 0.104, 0.086, 28, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.422, 0.103, 0.086, 28, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.440, 0.104, 0.086, 28, power=0.88),
    ]
    add_loft_rings(b, "belt_strap", belt_rings, mat_leather, smooth_deg=60.0, uv_weight=0.52)
    _add_framed_buckle(b, mat_brass)
    for kx, ky, rotz in ((-0.048, -0.084, 0.35), (0.048, -0.084, -0.35), (0.0, 0.088, 0.0)):
        b.add_box(f"belt_kp_{kx:.3f}", (kx, ky, 0.422), (0.011, 0.012, 0.040), mat_leather,
                  rot=(0.0, 0.0, rotz), bevel=0.002, uv_weight=0.025)
    # Right-hip leather tool pouch strictly inside arm-swing threshold (|x| <= 0.135 < 0.138!)
    b.add_box("pouch_body", (-0.114, -0.012, 0.378), (0.036, 0.068, 0.068), mat_leather, bevel=0.007, uv_weight=0.22)
    b.add_box("pouch_flap", (-0.117, -0.012, 0.404), (0.036, 0.072, 0.026), mat_leather,
              rot=(0.0, 0.10, 0.0), bevel=0.005, uv_weight=0.10)
    _add_hanging_wrench(b, mat_steel, mat_leather)

    # 4. Natural relaxed bent sleeves tucked seamlessly inside sloping shoulders (NO pointy rim!)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        f_phase = 0.25 if side > 0 else 1.45
        arm_stations = [
            (side * 0.078,  0.002, 0.562, 0.026, 0.032),  # deep inside torso — zero protruding rim!
            (side * 0.106,  0.003, 0.556, 0.042, 0.048),  # smooth sloped shoulder transition
            (side * 0.128,  0.005, 0.536, 0.046, 0.050),  # natural wool shoulder drape
            (side * 0.146,  0.010, 0.502, 0.043, 0.045),  # upper arm angling gently back
            (side * 0.156,  0.015, 0.466, 0.041, 0.043),  # relaxed slight elbow bend rearward
            (side * 0.166, -0.002, 0.428, 0.039, 0.040),  # forearm swinging gently forward
            (side * 0.172, -0.018, 0.394, 0.038, 0.038),  # wrist cuff overlapping gauntlet smoothly
        ]
        add_organic_limb_tube(
            b, f"sleeve_{st}", arm_stations, 20, mat_coat,
            fold_amp=0.026, fold_freq=5, fold_phase=f_phase,
            crease_stations={4: 1.06, 5: 0.98}, smooth_deg=76.0, uv_weight=0.96,
        )
        add_human_hand_glove(b, st, (side * 0.172, -0.018, 0.390), side, mat_glove=mat_leather, fwd_angle=0.16)

    # 5. Intertwined ribbed knit scarf, anatomical human head (+3 deg yaw) & pitched 3-rib hard hat (-3.5 deg)
    _add_knit_scarf(b, mat_scarf)
    add_human_head(b, "head", z_neck=0.620, z_crown=0.742, mat_skin=mat_skin, mat_hair=mat_beard,
                   bearded=True, cy=-0.008, yaw_deg=3.0)
    _add_pitched_hard_hat(b, mat_hat, yaw_deg=3.0, pitch_deg=-3.5)

    out_glb = b.finalize_and_bake(
        stem="cit_worker",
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
    build_hero_cit_worker()
