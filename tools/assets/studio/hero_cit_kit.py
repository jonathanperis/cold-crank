#!/usr/bin/env python3
"""Shared organic humanoid sculpting helpers for Cold Crank Citizens (#38–#42).

Builds smooth, non-boxy stylized miniature-diorama characters strictly matching
the Cold Crank citizen convention:
  - Blender -Y = Front -> Godot +Z = Front (SimBridgeNode.cs:3456)
  - Character RIGHT = -X (screen left in FRONT), Character LEFT = +X (screen right in FRONT)
  - Strictly grounded at Z = 0.000, height ~0.780 m (in-game scale = 0.88f)
"""

import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def make_cit_mat(name: str, base_color, roughness: float = 0.84, metallic: float = 0.02):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def add_loft_rings(b, name: str, rings, mat, cap_bot: bool = True, cap_top: bool = True,
                   smooth_deg: float = 68.0, uv_weight: float = 1.0):
    """Loft a list of equal-length 3D vertex rings into a smooth closed manifold shell."""
    bm = bmesh.new()
    v_rings = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for i in range(len(v_rings) - 1):
        r0, r1 = v_rings[i], v_rings[i + 1]
        for j in range(n):
            jn = (j + 1) % n
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if cap_bot:
        bm.faces.new(list(reversed(v_rings[0])))
    if cap_top:
        bm.faces.new(v_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=smooth_deg, uv_weight=uv_weight)


def make_superellipse_ring(cx: float, cy: float, z: float, rx: float, ry: float, segs: int = 16,
                           power: float = 1.0, front_push: float = 0.0, back_push: float = 0.0,
                           fold_amp: float = 0.0, fold_freq: int = 6, fold_phase: float = 0.0):
    """Build a smooth rounded cross-section ring (power<1 rounder square, >1 sharper)."""
    pts = []
    for i in range(segs):
        a = (2.0 * math.pi * i) / float(segs)
        ca, sa = math.cos(a), math.sin(a)
        px = math.copysign(abs(ca) ** power, ca) * rx
        py = math.copysign(abs(sa) ** power, sa) * ry
        # Note -Y is front in Blender!
        if sa < 0.0:
            py += front_push * sa
        else:
            py += back_push * sa
        if fold_amp > 0.0:
            rip = 1.0 + fold_amp * math.sin(fold_freq * a + fold_phase)
            px *= rip
            py *= rip
        pts.append((cx + px, cy + py, z))
    return pts


def add_tube_path(b, name: str, stations, segs: int, mat, cap_ends: bool = True,
                  smooth_deg: float = 68.0, uv_weight: float = 0.55):
    """Sweep an elliptical cross-section smoothly along stations [(x, y, z, rx, ry), ...]."""
    pts = [Vector((s[0], s[1], s[2])) for s in stations]
    rings = []
    ref_fwd = Vector((0.0, -1.0, 0.0))
    for i, st in enumerate(stations):
        rx, ry = st[3], st[4]
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        side = tan.cross(ref_fwd)
        if side.length < 1e-4:
            side = tan.cross(Vector((1.0, 0.0, 0.0)))
        side.normalize()
        fwd = side.cross(tan).normalized()
        ring = []
        for j in range(segs):
            a = (2.0 * math.pi * j) / float(segs)
            off = side * (math.cos(a) * rx) + fwd * (math.sin(a) * ry)
            p = pts[i] + off
            ring.append((p.x, p.y, p.z))
        rings.append(ring)
    add_loft_rings(b, name, rings, mat, cap_bot=cap_ends, cap_top=cap_ends,
                   smooth_deg=smooth_deg, uv_weight=uv_weight)


def add_winter_boot(b, tag: str, cx: float, side_sign: float, mat_boot, mat_sole, z_top: float = 0.148):
    """Sculpted laced arctic winter boot strictly grounded at Z=0.000 with slight toe-out."""
    yaw = side_sign * math.radians(8.5)
    c_y, s_y = math.cos(yaw), math.sin(yaw)

    def _rot(x, y, z):
        dx = x
        dy = y
        return (cx + dx * c_y - dy * s_y, dx * s_y + dy * c_y, z)

    def _foot_ring(z: float, y_front: float, y_back: float, rx: float, pinch_mid: float = 0.0, segs: int = 16):
        yc = 0.5 * (y_front + y_back)
        ry = 0.5 * (y_back - y_front)
        pts = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            w_mod = 1.0 - pinch_mid * (1.0 - abs(sa))
            lx = math.copysign(abs(ca) ** 0.85, ca) * rx * w_mod
            ly = yc + math.copysign(abs(sa) ** 0.88, sa) * ry
            pts.append(_rot(lx, ly, z))
        return pts

    # Lugged rubber sole (Z = 0.000 .. 0.022)
    sole_rings = [
        _foot_ring(0.000, -0.078, 0.056, 0.036, pinch_mid=0.08),
        _foot_ring(0.020, -0.080, 0.058, 0.037, pinch_mid=0.08),
    ]
    add_loft_rings(b, f"boot_sole_{tag}", sole_rings, mat_sole, smooth_deg=45.0, uv_weight=0.30)

    # Leather vamp, toe box, instep & ankle shaft (Z = 0.018 .. z_top)
    boot_rings = [
        _foot_ring(0.018, -0.076, 0.054, 0.034, pinch_mid=0.06),
        _foot_ring(0.044, -0.072, 0.052, 0.035, pinch_mid=0.04),
        _foot_ring(0.068, -0.042, 0.050, 0.033, pinch_mid=0.00),
        _foot_ring(0.098, -0.028, 0.046, 0.032, pinch_mid=0.00),
        _foot_ring(z_top - 0.012, -0.026, 0.045, 0.034, pinch_mid=0.00),
        _foot_ring(z_top, -0.028, 0.046, 0.036, pinch_mid=0.00),
    ]
    add_loft_rings(b, f"boot_up_{tag}", boot_rings, mat_boot, smooth_deg=65.0, uv_weight=0.55)


def add_gloved_hand(b, tag: str, wrist_pos, side_sign: float, mat_glove):
    """Heavy cuffed arctic leather work glove with sculpted palm, inward thumb & curled fingers."""
    wx, wy, wz = wrist_pos
    # Flared gauntlet cuff wrapping sleeve end
    cuff_rings = [
        make_superellipse_ring(wx - side_sign * 0.005, wy, wz + 0.020, 0.036, 0.034, 14, power=0.92),
        make_superellipse_ring(wx + side_sign * 0.002, wy, wz - 0.002, 0.032, 0.030, 14, power=0.92),
        make_superellipse_ring(wx + side_sign * 0.008, wy, wz - 0.022, 0.026, 0.024, 14, power=0.92),
    ]
    add_loft_rings(b, f"glv_cuf_{tag}", cuff_rings, mat_glove, smooth_deg=62.0, uv_weight=0.28)

    # Sculpted curved mitten/finger palm curving subtly inward
    palm_stations = [
        (wx + side_sign * 0.008, wy, wz - 0.018, 0.021, 0.026),
        (wx + side_sign * 0.014, wy - 0.002, wz - 0.042, 0.018, 0.028),
        (wx + side_sign * 0.010, wy - 0.004, wz - 0.068, 0.015, 0.024),
        (wx + side_sign * 0.002, wy - 0.004, wz - 0.080, 0.011, 0.017),
    ]
    add_tube_path(b, f"glv_plm_{tag}", palm_stations, 12, mat_glove, smooth_deg=68.0, uv_weight=0.28)

    # Articulated sturdy inward thumb pointing forward-down
    thumb_stations = [
        (wx - side_sign * 0.004, wy - 0.018, wz - 0.026, 0.011, 0.011),
        (wx - side_sign * 0.014, wy - 0.028, wz - 0.046, 0.010, 0.010),
        (wx - side_sign * 0.016, wy - 0.028, wz - 0.062, 0.008, 0.008),
    ]
    add_tube_path(b, f"glv_thb_{tag}", thumb_stations, 10, mat_glove, smooth_deg=65.0, uv_weight=0.14)


def add_sculpted_head(b, name: str, z_neck: float, z_crown: float, mat_skin, mat_hair,
                      bearded: bool = True, cy: float = -0.004):
    """Organic human head with sculpted nose bridge, brow, chin, jaw/beard & ears (faces -Y!)."""
    h = z_crown - z_neck
    rings = [
        make_superellipse_ring(0.0, cy + 0.008, z_neck + 0.00 * h, 0.036, 0.036, 18, power=0.95),
        make_superellipse_ring(0.0, cy + 0.002, z_neck + 0.14 * h, 0.042, 0.046, 18, power=0.92, front_push=0.010),
        make_superellipse_ring(0.0, cy - 0.001, z_neck + 0.30 * h, 0.049, 0.055, 18, power=0.92, front_push=0.010 if bearded else 0.006),
        make_superellipse_ring(0.0, cy + 0.000, z_neck + 0.50 * h, 0.053, 0.059, 18, power=0.95, front_push=0.006),
        make_superellipse_ring(0.0, cy + 0.003, z_neck + 0.72 * h, 0.055, 0.063, 18, power=0.96, front_push=0.005),
        make_superellipse_ring(0.0, cy + 0.006, z_neck + 0.88 * h, 0.049, 0.057, 18, power=0.96),
        make_superellipse_ring(0.0, cy + 0.008, z_neck + 1.00 * h, 0.024, 0.028, 18, power=0.98),
    ]
    add_loft_rings(b, f"{name}_crn", rings, mat_skin, smooth_deg=72.0, uv_weight=0.72)

    # Sculpted human nose bridge (smooth tapered ridge from brow to tip, natural human profile!)
    nose_z = z_neck + 0.48 * h
    nose_rings = [
        [(0.0, cy - 0.068, nose_z - 0.012), (0.008, cy - 0.058, nose_z - 0.012),
         (0.006, cy - 0.048, nose_z - 0.012), (-0.006, cy - 0.048, nose_z - 0.012),
         (-0.008, cy - 0.058, nose_z - 0.012)],
        [(0.0, cy - 0.066, nose_z - 0.002), (0.007, cy - 0.058, nose_z - 0.002),
         (0.005, cy - 0.048, nose_z - 0.002), (-0.005, cy - 0.048, nose_z - 0.002),
         (-0.007, cy - 0.058, nose_z - 0.002)],
        [(0.0, cy - 0.061, nose_z + 0.014), (0.006, cy - 0.055, nose_z + 0.014),
         (0.005, cy - 0.048, nose_z + 0.014), (-0.005, cy - 0.048, nose_z + 0.014),
         (-0.006, cy - 0.055, nose_z + 0.014)],
    ]
    add_loft_rings(b, f"{name}_nose", nose_rings, mat_skin, smooth_deg=72.0, uv_weight=0.10)

    # Subtle side ears
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        bm_e = bmesh.new()
        bmesh.ops.create_icosphere(bm_e, subdivisions=1, radius=1.0)
        bmesh.ops.scale(bm_e, vec=(0.008, 0.012, 0.016), verts=bm_e.verts)
        bmesh.ops.transform(bm_e, matrix=Matrix.Translation((side * 0.053, cy + 0.006, z_neck + 0.49 * h)), verts=bm_e.verts)
        bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces)
        b._finish_bm(f"{name}_ear_{st}", bm_e, mat_skin, smooth_angle_deg=70.0, uv_weight=0.06)

    # Subtle lower beard/jaw fullness so side/front read as rugged middle-aged worker
    if bearded:
        b_rings = [
            make_superellipse_ring(0.0, cy - 0.012, z_neck + 0.08 * h, 0.036, 0.044, 16, power=0.92, front_push=0.011),
            make_superellipse_ring(0.0, cy - 0.008, z_neck + 0.24 * h, 0.048, 0.055, 16, power=0.92, front_push=0.010),
            make_superellipse_ring(0.0, cy - 0.003, z_neck + 0.36 * h, 0.049, 0.054, 16, power=0.94, front_push=0.004),
        ]
        add_loft_rings(b, f"{name}_brd", b_rings, mat_hair, smooth_deg=70.0, uv_weight=0.22)


# ---------------------------------------------------------------------------
# Organic Human-Proportioned Sculpting Helpers (v2 — zero robotic seams)
# ---------------------------------------------------------------------------

def _rot_pt_z(p, cx: float, cy: float, yaw_rad: float):
    if abs(yaw_rad) < 1e-6:
        return p
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    dx, dy = p[0] - cx, p[1] - cy
    return (cx + dx * c - dy * s, cy + dx * s + dy * c, p[2])


def add_organic_limb_tube(b, name: str, stations, segs: int, mat,
                          fold_amp: float = 0.025, fold_freq: int = 5, fold_phase: float = 0.0,
                          crease_stations=None, cap_ends: bool = True,
                          smooth_deg: float = 72.0, uv_weight: float = 0.75):
    """Sweep an elliptical cloth-folded cross-section using parallel transport (zero twist).

    stations: [(x, y, z, rx, ry), ...]
    crease_stations: optional dict {station_idx: radial_mult} for elbow/knee cloth bunching.
    """
    pts = [Vector((s[0], s[1], s[2])) for s in stations]
    n_st = len(pts)
    tans = []
    for i in range(n_st):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n_st - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i - 1])
        tans.append(t.normalized())

    # Initialize parallel-transport frame aligned cleanly with world -Y (front)
    ref = Vector((0.0, -1.0, 0.0))
    side = tans[0].cross(ref)
    if side.length < 1e-4:
        side = tans[0].cross(Vector((1.0, 0.0, 0.0)))
    side.normalize()
    fwd = side.cross(tans[0]).normalized()

    rings = []
    for i, st in enumerate(stations):
        if i > 0:
            rot_q = tans[i - 1].rotation_difference(tans[i])
            side = (rot_q @ side).normalized()
            fwd = side.cross(tans[i]).normalized()
            side = tans[i].cross(fwd).normalized()
        rx, ry = st[3], st[4]
        u = i / float(max(1, n_st - 1))
        # Subtle axial cloth wave + optional crease ring fullness
        axial = 1.0 + 0.018 * math.sin(u * math.pi * 4.0 + fold_phase)
        if crease_stations and i in crease_stations:
            axial *= crease_stations[i]
        ring = []
        for j in range(segs):
            a = (2.0 * math.pi * j) / float(segs)
            ripple = axial * (1.0 + fold_amp * math.sin(fold_freq * a + fold_phase + u * 2.1))
            off = side * (math.cos(a) * rx * ripple) + fwd * (math.sin(a) * ry * ripple)
            p = pts[i] + off
            ring.append((p.x, p.y, p.z))
        rings.append(ring)
    add_loft_rings(b, name, rings, mat, cap_bot=cap_ends, cap_top=cap_ends,
                   smooth_deg=smooth_deg, uv_weight=uv_weight)


def add_human_boot(b, tag: str, cx: float, side_sign: float, mat_boot, mat_sole, z_top: float = 0.152):
    """Chunky grounded arctic laced work boot (Z=0.000..z_top, 10.5 deg toe-out, zero ankle pinch)."""
    yaw = side_sign * math.radians(10.5)
    c_y, s_y = math.cos(yaw), math.sin(yaw)

    def _rot(x, y, z):
        return (cx + x * c_y - y * s_y, x * s_y + y * c_y, z)

    def _boot_ring(z: float, y_front: float, y_back: float, rx: float,
                   pinch_mid: float = 0.0, toe_bulge: float = 0.0, segs: int = 20):
        yc = 0.5 * (y_front + y_back)
        ry = 0.5 * (y_back - y_front)
        pts = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            w_mod = 1.0 - pinch_mid * (1.0 - abs(sa))
            if sa < 0.0 and toe_bulge > 0.0:
                w_mod *= (1.0 + toe_bulge * (-sa) * (1.0 - abs(sa)))
            lx = math.copysign(abs(ca) ** 0.86, ca) * rx * w_mod
            ly = yc + math.copysign(abs(sa) ** 0.88, sa) * ry
            pts.append(_rot(lx, ly, z))
        return pts

    # Thick treaded rubber lug sole (Z = 0.000 .. 0.024) with subtle welt overhang
    sole_rings = [
        _boot_ring(0.000, -0.078, 0.056, 0.036, pinch_mid=0.09),
        _boot_ring(0.012, -0.080, 0.058, 0.038, pinch_mid=0.08),
        _boot_ring(0.024, -0.079, 0.057, 0.037, pinch_mid=0.07),
    ]
    add_loft_rings(b, f"boot_sole_{tag}", sole_rings, mat_sole, smooth_deg=48.0, uv_weight=0.32)

    # Full contoured leather vamp, reinforced toe box, heel counter & wide ankle shaft (no soda-can pinch!)
    boot_rings = [
        _boot_ring(0.022, -0.076, 0.054, 0.035, pinch_mid=0.06, toe_bulge=0.05),
        _boot_ring(0.044, -0.074, 0.053, 0.036, pinch_mid=0.04, toe_bulge=0.06),
        _boot_ring(0.064, -0.056, 0.052, 0.035, pinch_mid=0.02),
        _boot_ring(0.086, -0.038, 0.050, 0.035, pinch_mid=0.00),
        _boot_ring(0.114, -0.034, 0.048, 0.037, pinch_mid=0.00),
        _boot_ring(0.138, -0.036, 0.050, 0.040, pinch_mid=0.00),
        _boot_ring(z_top, -0.038, 0.052, 0.042, pinch_mid=0.00),
    ]
    add_loft_rings(b, f"boot_up_{tag}", boot_rings, mat_boot, smooth_deg=70.0, uv_weight=0.62)

    # Subtle stitched padded ankle collar rim
    collar_rings = [
        _boot_ring(z_top - 0.016, -0.039, 0.053, 0.042),
        _boot_ring(z_top - 0.006, -0.041, 0.055, 0.044),
        _boot_ring(z_top + 0.002, -0.038, 0.052, 0.041),
    ]
    add_loft_rings(b, f"boot_col_{tag}", collar_rings, mat_boot, smooth_deg=72.0, uv_weight=0.18)

    # Reinforced rounded leather toe cap dome & heel counter
    bm_tc = bmesh.new()
    bmesh.ops.create_icosphere(bm_tc, subdivisions=2, radius=1.0)
    bmesh.ops.scale(bm_tc, vec=(0.032, 0.028, 0.021), verts=bm_tc.verts)
    for v in bm_tc.verts:
        if v.co.z < -0.004:
            v.co.z = -0.004
    bmesh.ops.transform(bm_tc, matrix=Matrix.Translation(_rot(0.0, -0.050, 0.038)) @ Matrix.Rotation(yaw, 4, "Z"), verts=bm_tc.verts)
    bmesh.ops.recalc_face_normals(bm_tc, faces=bm_tc.faces)
    b._finish_bm(f"boot_toe_{tag}", bm_tc, mat_boot, smooth_angle_deg=72.0, uv_weight=0.14)

    # Overlapping front gusset tongue + 4 subtle recessed horizontal lace-cross bars
    for li in range(4):
        frac = li / 3.0
        lz = 0.068 + frac * 0.056
        ly = -0.044 + frac * 0.013
        lw = 0.022 + frac * 0.004
        b.add_box(f"boot_lc_{tag}_{li}", _rot(0.0, ly, lz), (lw, 0.008, 0.0045), mat_sole,
                  rot=(math.radians(26.0 - frac * 12.0), 0.0, yaw), bevel=0.0015, uv_weight=0.02)


def add_human_hand_glove(b, tag: str, wrist_pos, side_sign: float, mat_glove, fwd_angle: float = 0.14):
    """Relaxed anatomically cupped leather winter work glove with zero robot-claw gap."""
    wx, wy, wz = wrist_pos
    # Flared gauntlet leather cuff overlapping sleeve end cleanly (tucked snugly inside sleeve rim!)
    cuff_rings = [
        make_superellipse_ring(wx - side_sign * 0.006, wy + 0.006, wz + 0.036, 0.033, 0.033, 18, power=0.92),
        make_superellipse_ring(wx - side_sign * 0.003, wy + 0.003, wz + 0.018, 0.035, 0.034, 18, power=0.90),
        make_superellipse_ring(wx + side_sign * 0.001, wy - 0.001, wz + 0.000, 0.032, 0.030, 18, power=0.92),
        make_superellipse_ring(wx + side_sign * 0.003, wy - 0.004, wz - 0.016, 0.025, 0.024, 18, power=0.94),
    ]
    add_loft_rings(b, f"glv_cuf_{tag}", cuff_rings, mat_glove, smooth_deg=70.0, uv_weight=0.32)

    # Naturally relaxed, gently cupped gloved palm & curled 4-finger mass curving INWARD toward thigh
    s_fwd = math.sin(fwd_angle)
    palm_stations = [
        (wx + side_sign * 0.003, wy - 0.004, wz - 0.014, 0.019, 0.024),
        (wx + side_sign * 0.005, wy - 0.009 - 0.012 * s_fwd, wz - 0.034, 0.018, 0.026),
        (wx - side_sign * 0.001, wy - 0.013 - 0.022 * s_fwd, wz - 0.056, 0.016, 0.024),
        (wx - side_sign * 0.009, wy - 0.015 - 0.026 * s_fwd, wz - 0.072, 0.013, 0.019),
        (wx - side_sign * 0.013, wy - 0.013 - 0.024 * s_fwd, wz - 0.080, 0.009, 0.013),
    ]
    add_organic_limb_tube(b, f"glv_plm_{tag}", palm_stations, 16, mat_glove,
                          fold_amp=0.022, fold_freq=4, smooth_deg=72.0, uv_weight=0.30)

    # Naturally tucked opposable thumb hugging the forward-inner side of palm (no splayed pincer!)
    thumb_stations = [
        (wx - side_sign * 0.004, wy - 0.018, wz - 0.024, 0.011, 0.011),
        (wx - side_sign * 0.010, wy - 0.028, wz - 0.041, 0.010, 0.010),
        (wx - side_sign * 0.013, wy - 0.031, wz - 0.055, 0.0085, 0.0085),
        (wx - side_sign * 0.013, wy - 0.028, wz - 0.064, 0.0065, 0.0065),
    ]
    add_organic_limb_tube(b, f"glv_thb_{tag}", thumb_stations, 12, mat_glove,
                          fold_amp=0.01, fold_freq=3, smooth_deg=70.0, uv_weight=0.14)


def add_human_head(b, name: str, z_neck: float, z_crown: float, mat_skin, mat_hair,
                   bearded: bool = True, cy: float = -0.006, yaw_deg: float = 0.0):
    """High-res anatomical human head (28x12) with brow/orbit/cheek/jaw, 3D nose, beard & C-ears."""
    h = z_crown - z_neck
    yaw_rad = math.radians(yaw_deg)

    def _head_ring(zf: float, rx: float, ry: float, y_shift: float,
                   brow: float = 0.0, orbit: float = 0.0, cheek: float = 0.0,
                   chin: float = 0.0, occiput: float = 0.0, segs: int = 28):
        pts = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            px = math.copysign(abs(ca) ** 0.96, ca) * rx
            py = math.copysign(abs(sa) ** 0.96, sa) * ry + y_shift
            # Front is sa < 0 (-Y in Blender)
            if sa < 0.0:
                f = -sa
                # Cheekbone fullness at ±45° front angles
                ck = math.exp(-((abs(ca) - 0.62) / 0.28) ** 2) * f
                # Brow ridge + gentle orbital recess around eyes (±32°)
                eye = math.exp(-((abs(ca) - 0.44) / 0.22) ** 2) * f
                # Chin taper centered at front
                ch = math.exp(-((ca) / 0.45) ** 2) * f
                py -= brow * (f ** 1.3)
                py += orbit * eye
                py -= cheek * ck
                py -= chin * ch
                # Taper cheeks smoothly at jaw/chin height
                if chin > 0.0:
                    px *= (1.0 - 0.06 * f)
            else:
                py += occiput * (sa ** 1.2)
            pts.append(_rot_pt_z((px, cy + py, z_neck + zf * h), 0.0, cy, yaw_rad))
        return pts

    # 12 vertical anatomical stations: neck -> sub-chin -> jaw -> mouth -> cheeks -> nose -> orbit -> brow -> forehead -> crown
    head_specs = [
        (0.00, 0.036, 0.036,  0.010, 0.000, 0.000, 0.000, 0.000, 0.000),
        (0.08, 0.038, 0.039,  0.008, 0.000, 0.000, 0.000, 0.004, 0.002),
        (0.16, 0.041, 0.047,  0.002, 0.000, 0.000, 0.000, 0.010, 0.002),
        (0.25, 0.045, 0.052,  0.000, 0.000, 0.000, 0.002, 0.009, 0.003),
        (0.36, 0.049, 0.055,  0.000, 0.000, 0.000, 0.004, 0.005, 0.005),
        (0.47, 0.052, 0.057,  0.001, 0.000, 0.000, 0.006, 0.001, 0.006),
        (0.56, 0.053, 0.058,  0.002, 0.000, 0.004, 0.003, 0.000, 0.007),
        (0.65, 0.054, 0.060,  0.002, 0.005, 0.002, 0.000, 0.000, 0.008),
        (0.76, 0.055, 0.062,  0.004, 0.004, 0.000, 0.000, 0.000, 0.007),
        (0.87, 0.051, 0.058,  0.006, 0.000, 0.000, 0.000, 0.000, 0.004),
        (0.95, 0.039, 0.046,  0.007, 0.000, 0.000, 0.000, 0.000, 0.001),
        (1.00, 0.020, 0.024,  0.008, 0.000, 0.000, 0.000, 0.000, 0.000),
    ]
    rings = [_head_ring(*sp) for sp in head_specs]
    add_loft_rings(b, f"{name}_crn", rings, mat_skin, smooth_deg=76.0, uv_weight=0.88)

    # Smooth sculpted 3D human nose (bridge -> rounded tip -> subtle nostril wings, zero knife ridge!)
    nz = z_neck + 0.49 * h
    nose_specs = [
        (nz - 0.011, 0.0085, 0.0075, -0.057, 0.002),
        (nz - 0.006, 0.0095, 0.0095, -0.062, 0.004),
        (nz + 0.001, 0.0080, 0.0080, -0.060, 0.003),
        (nz + 0.011, 0.0065, 0.0065, -0.056, 0.002),
        (nz + 0.019, 0.0060, 0.0055, -0.053, 0.000),
    ]
    nose_rings = []
    for pz, rx, ry, py, wing in nose_specs:
        ring = []
        for j in range(12):
            a = (2.0 * math.pi * j) / 12.0
            ca, sa = math.cos(a), math.sin(a)
            # Soft rounded anterior tip, wider nostril wings lower down
            wx = rx * (1.0 + 0.35 * (wing / 0.004) * max(0.0, -sa))
            px = ca * wx
            lpy = py + sa * ry * (1.0 if sa < 0 else 0.7)
            ring.append(_rot_pt_z((px, cy + lpy, pz), 0.0, cy, yaw_rad))
        nose_rings.append(ring)
    add_loft_rings(b, f"{name}_nose", nose_rings, mat_skin, smooth_deg=78.0, uv_weight=0.14)

    # Soft alar nostril cheeks tucked snugly at nose base
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        bm_n = bmesh.new()
        bmesh.ops.create_icosphere(bm_n, subdivisions=1, radius=1.0)
        bmesh.ops.scale(bm_n, vec=(0.0045, 0.005, 0.004), verts=bm_n.verts)
        p_wing = _rot_pt_z((side * 0.0075, cy - 0.058, nz - 0.007), 0.0, cy, yaw_rad)
        bmesh.ops.transform(bm_n, matrix=Matrix.Translation(p_wing), verts=bm_n.verts)
        bmesh.ops.recalc_face_normals(bm_n, faces=bm_n.faces)
        b._finish_bm(f"{name}_nst_{st}", bm_n, mat_skin, smooth_angle_deg=75.0, uv_weight=0.03)

    # Contoured C-shaped human ears tucked closely against the skull sides
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        ep = _rot_pt_z((side * 0.052, cy + 0.008, z_neck + 0.50 * h), 0.0, cy, yaw_rad)
        ear_rings = []
        for k, (dz, rx, ry, x_out) in enumerate((
            (-0.014, 0.005, 0.009, 0.000),
            (-0.006, 0.007, 0.012, 0.002),
            ( 0.004, 0.007, 0.012, 0.003),
            ( 0.013, 0.005, 0.009, 0.001),
        )):
            ear_rings.append([
                _rot_pt_z((side * (0.050 + x_out) + math.cos(a) * rx,
                           cy + 0.008 + math.sin(a) * ry,
                           z_neck + 0.50 * h + dz), 0.0, cy, yaw_rad)
                for a in [2.0 * math.pi * q / 10.0 for q in range(10)]
            ])
        add_loft_rings(b, f"{name}_ear_{st}", ear_rings, mat_skin, smooth_deg=75.0, uv_weight=0.08)

    # Subtle organic trimmed beard hugging jawline cleanly (zero protruding sausage roll!)
    if bearded:
        brd_specs = [
            (0.08, 0.037, 0.041,  0.004, 0.004),
            (0.16, 0.042, 0.049,  0.001, 0.006),
            (0.25, 0.047, 0.053, -0.001, 0.005),
            (0.35, 0.050, 0.056, -0.001, 0.003),
            (0.45, 0.051, 0.056,  0.001, 0.000),
        ]
        b_rings = []
        for zf, rx, ry, ys, chin_f in brd_specs:
            ring = []
            for j in range(24):
                a = (2.0 * math.pi * j) / 24.0
                ca, sa = math.cos(a), math.sin(a)
                px = math.copysign(abs(ca) ** 0.95, ca) * rx
                if sa > 0.15:
                    py = ys + sa * (ry * 0.72)
                else:
                    py = ys + sa * ry - chin_f * (max(0.0, -sa) ** 1.5)
                ring.append(_rot_pt_z((px, cy + py, z_neck + zf * h), 0.0, cy, yaw_rad))
            b_rings.append(ring)
        add_loft_rings(b, f"{name}_brd", b_rings, mat_hair, smooth_deg=78.0, uv_weight=0.28)
        # Subtle sculpted mustache hugging upper lip
        mst_stations = [
            (*_rot_pt_z((-0.020, cy - 0.050, z_neck + 0.35 * h), 0.0, cy, yaw_rad), 0.004, 0.0045),
            (*_rot_pt_z((-0.009, cy - 0.057, z_neck + 0.39 * h), 0.0, cy, yaw_rad), 0.0048, 0.0052),
            (*_rot_pt_z(( 0.000, cy - 0.059, z_neck + 0.40 * h), 0.0, cy, yaw_rad), 0.0045, 0.005),
            (*_rot_pt_z(( 0.009, cy - 0.057, z_neck + 0.39 * h), 0.0, cy, yaw_rad), 0.0048, 0.0052),
            (*_rot_pt_z(( 0.020, cy - 0.050, z_neck + 0.35 * h), 0.0, cy, yaw_rad), 0.004, 0.0045),
        ]
        add_organic_limb_tube(b, f"{name}_mst", mst_stations, 10, mat_hair,
                              fold_amp=0.0, smooth_deg=78.0, uv_weight=0.06)
