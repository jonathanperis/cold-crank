#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #35: Self-Propelled Artillery (`veh_artillery`).

Matches docs/assets/veh_artillery/01_concept_alone.jpg and
docs/concepts/assets/veh_artillery_turnaround.jpg 1:1.
Self-contained low-slung tracked 155mm SPG with full-depth bolted side armor skirts,
sleek sloped open-topped rear gun casemate (Z=0.745..1.245 m), heavy elevated 155mm
howitzer (22.8 deg) with twin-baffle slotted muzzle brake & recoil cylinders,
rear ammo bustle box, and swept concave rear hydraulic earth-spade stabilizers.

Vehicle orientation invariant:
  - +X = Vehicle FRONT (sloped glacis, dual visors, beveled headlights, bow shackles, barrel forward)
  - -X = Vehicle REAR (open casemate back, snug ammo bustle, deployed earth spades)
  - -Y = RIGHT flank, +Y = LEFT flank, +Z = UP (grounded strictly at Z=0.000)
Target bounds: ~3.27 × 1.66 × 1.72 m (matches legacy 3.316 × 1.606 × 1.618 m & radius=1.35 m).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_artillery.py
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


def _make_mat(name: str, base_color, roughness: float = 0.72, metallic: float = 0.30,
              emit_color=None, emit_strength: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emit_color is not None and emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def _poly_arc_pts(centers_r, n_arc: int = 6):
    pts = []
    for cx, cz, r, a0, a1 in centers_r:
        for i in range(n_arc + 1):
            a = math.radians(a0 + (a1 - a0) * (i / float(n_arc)))
            pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    return pts


def _add_prism_y(b: HeroSceneBuilder, name: str, pts_xz, y0: float, y1: float, mat,
                 smooth_deg: float = 28.0, uv_weight: float = 0.85):
    bm = bmesh.new()
    v0 = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    v1 = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=smooth_deg, uv_weight=uv_weight)


def _add_sloped_wall(b: HeroSceneBuilder, name: str, pts_xz, y_bot_out: float, y_top_out: float,
                     thickness: float, z_bot: float, z_top: float, mat, sign: float, uv_weight: float = 1.25):
    """Build a thick casemate side wall that tilts inward along +Z."""
    bm = bmesh.new()

    def _y_out(z: float) -> float:
        t = (z - z_bot) / max(1e-4, z_top - z_bot)
        return y_bot_out + (y_top_out - y_bot_out) * max(0.0, min(1.0, t))

    v_out = [bm.verts.new((x, _y_out(z), z)) for x, z in pts_xz]
    v_in = [bm.verts.new((x, _y_out(z) - sign * thickness, z)) for x, z in pts_xz]
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_out[i], v_out[j], v_in[j], v_in[i]))
    bm.faces.new(v_out if sign > 0 else list(reversed(v_out)))
    bm.faces.new(list(reversed(v_in)) if sign > 0 else v_in)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=24.0, uv_weight=uv_weight)


def _add_angled_cyl(b: HeroSceneBuilder, name: str, p0, p1, r0: float, r1: float, segs: int, mat,
                    uv_weight: float = 0.16, cap_ends: bool = True):
    a, c = Vector(p0), Vector(p1)
    d = c - a
    mid = (a + c) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=d.length
    )
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=42.0, uv_weight=uv_weight)


def _add_oriented_box(b: HeroSceneBuilder, name: str, center, size_xyz, rot_y_rad: float, mat,
                      bevel: float = 0.0, uv_weight: float = 0.18):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size_xyz, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot_y_rad, 4, "Y")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_weight)


def _add_track_and_wheels(b: HeroSceneBuilder, tag: str, cy: float, rubber, olive, steel, dark_rec):
    half_w = 0.148
    y0, y1 = cy - half_w, cy + half_w
    sign = 1.0 if cy > 0 else -1.0
    p_out = _poly_arc_pts([
        (0.92, 0.340, 0.148, 100.0, -38.0),    # front idler
        (0.70, 0.175, 0.155, -38.0, -90.0),    # front road wheel
        (-0.70, 0.175, 0.155, -90.0, -142.0),  # rear road wheel
        (-0.98, 0.335, 0.146, -142.0, -260.0), # rear drive sprocket
    ], n_arc=6)
    p_in = []
    for x, z in p_out:
        dx, dz = 0.0 - x, 0.30 - z
        dl = max(1e-4, math.hypot(dx, dz))
        p_in.append((x + dx / dl * 0.036, z + dz / dl * 0.036))

    n = len(p_out)
    bm = bmesh.new()
    vo0 = [bm.verts.new((x, y0, z)) for x, z in p_out]
    vo1 = [bm.verts.new((x, y1, z)) for x, z in p_out]
    vi0 = [bm.verts.new((x, y0, z)) for x, z in p_in]
    vi1 = [bm.verts.new((x, y1, z)) for x, z in p_in]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo0[i], vo0[j], vo1[j], vo1[i]))
        bm.faces.new((vi1[i], vi1[j], vi0[j], vi0[i]))
        bm.faces.new((vo0[j], vo0[i], vi0[i], vi0[j]))
        bm.faces.new((vo1[i], vo1[j], vi1[j], vi1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"art_belt_{tag}", bm, rubber, smooth_angle_deg=35.0, uv_weight=0.80)

    # 44 transverse steel grouser cleats (bottom hits Z=0.000 strictly!)
    cl = [0.0]
    for i in range(n):
        ax, az = p_out[i]
        bx, bz = p_out[(i + 1) % n]
        cl.append(cl[-1] + math.hypot(bx - ax, bz - az))
    total_len = cl[-1]
    bm_c = bmesh.new()
    n_cleats = 44
    for ci in range(n_cleats):
        s_t = (ci / float(n_cleats)) * total_len
        idx = 0
        while idx < n - 1 and cl[idx + 1] < s_t:
            idx += 1
        j = (idx + 1) % n
        f = (s_t - cl[idx]) / max(1e-5, cl[idx + 1] - cl[idx])
        px = p_out[idx][0] + (p_out[j][0] - p_out[idx][0]) * f
        pz = p_out[idx][1] + (p_out[j][1] - p_out[idx][1]) * f
        tx, tz = p_out[j][0] - p_out[idx][0], p_out[j][1] - p_out[idx][1]
        tl = max(1e-5, math.hypot(tx, tz))
        nx, nz = tz / tl, -tx / tl
        if nx * px + nz * (pz - 0.30) < 0:
            nx, nz = -nx, -nz
        ang = math.atan2(nz, nx)
        m = (
            Matrix.Translation((px + nx * 0.010, cy, pz + nz * 0.010))
            @ Matrix.Rotation(-ang, 4, "Y")
            @ Matrix.Diagonal((0.020, half_w * 2.02, 0.026, 1.0))
        )
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    b._finish_bm(f"art_cleat_{tag}", bm_c, steel, smooth_angle_deg=24.0, uv_weight=0.56)

    # Dark inner backing wall behind wheels
    b.add_box(f"art_back_{tag}", (-0.03, cy - sign * 0.02, 0.325), (1.76, half_w * 1.15, 0.25), dark_rec, bevel=0.0, uv_weight=0.38)

    # Front idler + rear sprocket + 5 dished olive road wheels with rubber tires & hubs
    b.add_cylinder(f"art_idl_{tag}", (0.92, cy, 0.340), 0.125, 0.125, half_w * 1.68, 14, olive,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.24)
    b.add_cylinder(f"art_idl_h_{tag}", (0.92, cy + sign * 0.115, 0.340), 0.048, 0.042, 0.045, 10, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.07)
    b.add_cylinder(f"art_spr_{tag}", (-0.98, cy, 0.335), 0.126, 0.126, half_w * 1.72, 14, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.24)
    b.add_cylinder(f"art_spr_h_{tag}", (-0.98, cy + sign * 0.118, 0.335), 0.052, 0.045, 0.048, 10, olive,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.07)
    for wi, wx in enumerate((-0.70, -0.35, 0.0, 0.35, 0.70)):
        b.add_cylinder(f"art_rwt_{tag}_{wi}", (wx, cy, 0.175), 0.136, 0.136, half_w * 1.74, 16, rubber,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.18)
        b.add_cylinder(f"art_rwd_{tag}_{wi}", (wx, cy + sign * 0.015, 0.175), 0.105, 0.105, half_w * 1.76, 14, olive,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.14)
        b.add_cylinder(f"art_rwh_{tag}_{wi}", (wx, cy + sign * 0.125, 0.175), 0.042, 0.036, 0.042, 10, steel,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.06)

    # Full-depth heavy bolted side armor skirt (Schuerzen-style, Z=0.255..0.555 m over road wheels!)
    ys = sign * 0.792
    b.add_box(f"art_sk_{tag}", (-0.02, ys, 0.405), (2.00, 0.042, 0.300), olive, bevel=0.007, uv_weight=1.18)
    # Tapered front & rear skirt end bevel caps
    for sx_end, tag_e in ((0.985, "f"), (-1.025, "r")):
        b.add_box(f"art_skc_{tag}_{tag_e}", (sx_end, ys, 0.460), (0.042, 0.040, 0.195), steel, bevel=0.004, uv_weight=0.12)
    # 4 vertical riveted panel divider ribs
    for rx in (-0.62, -0.22, 0.20, 0.62):
        b.add_box(f"art_srb_{tag}_{rx:.2f}", (rx, sign * 0.814, 0.405), (0.026, 0.016, 0.290), steel, bevel=0.002, uv_weight=0.06)
    # 3 integrated horizontal climbing grab rungs protruding directly from skirt panel
    for rz in (0.330, 0.420, 0.510):
        b.add_box(f"art_grb_{tag}_{rz:.2f}", (-0.01, sign * 0.822, rz), (0.21, 0.018, 0.016), steel, bevel=0.002, uv_weight=0.04)
        for ex in (-0.11, 0.09):
            b.add_box(f"art_gp_{tag}_{rz:.2f}_{ex:.2f}", (ex, sign * 0.814, rz), (0.018, 0.022, 0.018), steel, bevel=0.0, uv_weight=0.02)


def _add_bow_shackle(b: HeroSceneBuilder, tag: str, cy: float, steel):
    """Hanging U-shaped bow tow shackle bolted onto lower glacis."""
    b.add_box(f"shk_lug_{tag}", (1.045, cy, 0.340), (0.064, 0.068, 0.056), steel, bevel=0.004, uv_weight=0.06)
    pts = [
        (1.080, cy - 0.026, 0.335),
        (1.090, cy - 0.026, 0.262),
        (1.090, cy + 0.026, 0.262),
        (1.080, cy + 0.026, 0.335),
    ]
    for i in range(3):
        _add_angled_cyl(b, f"shk_u_{tag}_{i}", pts[i], pts[i + 1], 0.012, 0.012, 8, steel, uv_weight=0.04)


def _add_rear_spade(b: HeroSceneBuilder, tag: str, cy: float, olive, steel, dark_rec):
    """Swept concave hydraulic rear recoil earth-spade stabilizer grounded strictly at Z=0.000."""
    # Heavy clevis hinge mount bracket on rear hull bulkhead
    b.add_box(f"sp_mnt_{tag}", (-1.140, cy, 0.460), (0.095, 0.120, 0.125), steel, bevel=0.006, uv_weight=0.11)
    # Robust twin-sleeve hydraulic ram + piston rod
    p_top = Vector((-1.145, cy, 0.460))
    p_mid = Vector((-1.335, cy, 0.310))
    p_bot = Vector((-1.485, cy, 0.175))
    _add_angled_cyl(b, f"sp_cyl_{tag}", p_top, p_mid, 0.048, 0.048, 10, olive, uv_weight=0.13)
    _add_angled_cyl(b, f"sp_rod_{tag}", p_mid, p_bot, 0.027, 0.027, 10, steel, uv_weight=0.08)
    # Lower horizontal stabilizer tie-bar from lower rear hull to spade neck
    _add_angled_cyl(b, f"sp_tie_{tag}", (-1.135, cy, 0.250), (-1.460, cy, 0.155), 0.026, 0.026, 8, steel, uv_weight=0.08)
    # Spade knuckle block
    b.add_box(f"sp_knk_{tag}", (-1.480, cy, 0.170), (0.092, 0.125, 0.105), steel, bevel=0.005, uv_weight=0.10)
    # Wide swept concave curved plow earth-spade blade grounded strictly at Z=0.000!
    blade_pts = [
        (-1.410, 0.000),  # front cutting toe on ground
        (-1.635, 0.000),  # rear sole on ground
        (-1.645, 0.055),  # rear flared ski lip
        (-1.565, 0.120),  # swept rear belly
        (-1.515, 0.210),  # curved rising back
        (-1.490, 0.285),  # tall crest top rear
        (-1.448, 0.285),  # crest top front
        (-1.455, 0.165),  # concave scoop mid
        (-1.430, 0.068),  # concave scoop lower
    ]
    _add_prism_y(b, f"sp_bld_{tag}", blade_pts, cy - 0.210, cy + 0.210, olive, smooth_deg=30.0, uv_weight=0.52)
    # Twin thick triangular gusset stiffener ribs on blade back
    gus_pts = [(-1.565, 0.015), (-1.625, 0.045), (-1.500, 0.250), (-1.475, 0.250), (-1.475, 0.015)]
    for ry in (-0.145, 0.145):
        _add_prism_y(b, f"sp_gus_{tag}_{ry:.3f}", gus_pts, cy + ry - 0.014, cy + ry + 0.014, steel, smooth_deg=24.0, uv_weight=0.07)
    # Dark mud-stained ground edge strip
    b.add_box(f"sp_edg_{tag}", (-1.522, cy, 0.012), (0.210, 0.405, 0.024), dark_rec, bevel=0.0, uv_weight=0.08)


def build_hero_veh_artillery(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_artillery_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    olive = _make_mat("Mat_Art_Olive", (0.100, 0.114, 0.094), roughness=0.72, metallic=0.26)
    olive_dark = _make_mat("Mat_Art_OliveDark", (0.066, 0.076, 0.062), roughness=0.76, metallic=0.28)
    steel = _make_mat("Mat_Art_Steel", (0.064, 0.069, 0.072), roughness=0.64, metallic=0.42)
    rubber = _make_mat("Mat_Art_Rubber", (0.036, 0.038, 0.042), roughness=0.90, metallic=0.04)
    dark_rec = _make_mat("Mat_Art_DarkRecess", (0.020, 0.022, 0.024), roughness=0.94, metallic=0.05)
    ochre_band = _make_mat("Mat_Art_OchreBand", (0.34, 0.25, 0.09), roughness=0.80, metallic=0.08)
    warm_light = _make_mat(
        "Mat_Art_WarmLight", (1.0, 0.86, 0.52), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.86, 0.52), emit_strength=1.85,
    )

    b = HeroSceneBuilder("StudioHero_veh_artillery")

    # 1. Tracked chassis running gear + full-depth bolted side armor skirts (Z=0.000..0.555)
    _add_track_and_wheels(b, "R", -0.62, rubber, olive, steel, dark_rec)
    _add_track_and_wheels(b, "L", 0.62, rubber, olive, steel, dark_rec)

    # 2. Low-slung broad hull tub, sloped upper deck, fenders, mudflaps, panniers & mufflers
    _add_prism_y(b, "hull_tub", [
        (-1.132, 0.240), (0.940, 0.240), (1.120, 0.430), (1.030, 0.525), (-1.132, 0.525),
    ], -0.475, 0.475, olive_dark, smooth_deg=26.0, uv_weight=1.12)
    # Rear face proud at -1.140 to eliminate coplanar seam with hull_tub
    _add_prism_y(b, "hull_upper", [
        (-1.140, 0.520), (1.030, 0.520), (0.540, 0.720), (-1.140, 0.720),
    ], -0.540, 0.540, olive, smooth_deg=26.0, uv_weight=1.45)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"fend_{st}", (-0.02, side * 0.630, 0.565), (2.22, 0.370, 0.040), olive, bevel=0.006, uv_weight=0.74)
        b.add_box(f"flap_f_{st}", (1.125, side * 0.630, 0.515), (0.115, 0.365, 0.032), olive_dark,
                  rot=(0.0, 0.62, 0.0), bevel=0.004, uv_weight=0.14)
        b.add_box(f"flap_r_{st}", (-1.170, side * 0.630, 0.515), (0.115, 0.365, 0.032), olive_dark,
                  rot=(0.0, -0.62, 0.0), bevel=0.004, uv_weight=0.14)
        # Chunky beveled mid-fender stowage pannier box
        b.add_box(f"stow_{st}", (-0.02, side * 0.635, 0.655), (0.64, 0.250, 0.165), olive, bevel=0.010, uv_weight=0.44)
        b.add_box(f"stow_lid_{st}", (-0.02, side * 0.635, 0.742), (0.66, 0.260, 0.022), steel, bevel=0.004, uv_weight=0.18)
        for sx in (-0.21, 0.17):
            b.add_box(f"stow_rb_{st}_{sx:.2f}", (sx, side * 0.764, 0.655), (0.026, 0.016, 0.155), steel, bevel=0.0, uv_weight=0.04)
        # Beefier rear fender cylindrical exhaust muffler + manifold header
        b.add_cylinder(f"muf_{st}", (-0.80, side * 0.640, 0.665), 0.082, 0.082, 0.44, 14, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.24)
        b.add_cylinder(f"muf_cf_{st}", (-0.58, side * 0.640, 0.665), 0.089, 0.089, 0.028, 14, olive_dark,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.06)
        b.add_cylinder(f"muf_cr_{st}", (-1.02, side * 0.640, 0.665), 0.089, 0.089, 0.028, 14, olive_dark,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.06)
        _add_angled_cyl(b, f"muf_hd_{st}", (-0.58, side * 0.640, 0.665), (-0.48, side * 0.52, 0.648),
                        0.036, 0.036, 8, steel, uv_weight=0.08)
        _add_angled_cyl(b, f"muf_tl_{st}", (-1.02, side * 0.640, 0.665), (-1.10, side * 0.640, 0.635),
                        0.032, 0.032, 8, steel, uv_weight=0.05)

    # 3. Dual flush front glacis visors, bold beveled glacis headlights, shackles & deck hatch/vent
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"vis_h_{st}", (0.735, side * 0.235, 0.620), (0.160, 0.230, 0.088), olive_dark, bevel=0.005, uv_weight=0.14)
        b.add_box(f"vis_s_{st}", (0.817, side * 0.235, 0.630), (0.016, 0.168, 0.024), dark_rec, bevel=0.0, uv_weight=0.06)
        # Bold flush beveled glacis headlight with bright warm cream-amber lens
        b.add_cylinder(f"hl_can_{st}", (0.955, side * 0.305, 0.548), 0.056, 0.054, 0.104, 14, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.10)
        b.add_box(f"hl_eyb_{st}", (0.992, side * 0.305, 0.604), (0.044, 0.100, 0.014), olive_dark, bevel=0.002, uv_weight=0.05)
        b.add_cylinder(f"hl_ln_{st}", (1.008, side * 0.305, 0.548), 0.045, 0.045, 0.020, 14, warm_light,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.09)
        _add_bow_shackle(b, st, side * 0.260, steel)

    # Forward left circular bolted deck hatch + right louvered engine intake grille
    b.add_cylinder("deck_hatch", (0.40, 0.25, 0.735), 0.145, 0.145, 0.036, 16, olive_dark, uv_weight=0.18)
    b.add_cylinder("deck_hatch_lip", (0.40, 0.25, 0.755), 0.112, 0.112, 0.014, 14, steel, uv_weight=0.10)
    b.add_box("deck_vent", (0.40, -0.25, 0.732), (0.25, 0.23, 0.024), dark_rec, bevel=0.0, uv_weight=0.14)
    for li in range(4):
        b.add_box(f"deck_vs_{li}", (0.31 + li * 0.06, -0.25, 0.744), (0.020, 0.21, 0.014), steel, bevel=0.0, uv_weight=0.04)

    # 4. Sleek Low-Slung Open-Topped Sloped Gun Casemate (Z=0.745..1.245 m, 0.745 H ratio!)
    b.add_cylinder("cas_ring", (-0.34, 0.0, 0.742), 0.61, 0.61, 0.052, 24, olive_dark, uv_weight=0.52)
    b.add_box("cas_flr", (-0.42, 0.0, 0.765), (1.08, 0.98, 0.042), dark_rec, bevel=0.0, uv_weight=0.45)

    side_pts = [
        (0.200, 0.745),
        (0.055, 1.245),
        (-0.34, 1.245),
        (-0.94, 1.095),
        (-1.00, 0.745),
    ]
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        _add_sloped_wall(
            b, f"cas_w_{st}", side_pts,
            y_bot_out=side * 0.645, y_top_out=side * 0.495,
            thickness=0.066, z_bot=0.745, z_top=1.245,
            mat=olive, sign=side, uv_weight=1.38,
        )
        # External vertical riveted panel flange strips matching 16.7 deg tumblehome (0.291 rad)
        for px in (-0.18, -0.58):
            b.add_box(f"cas_rb_{st}_{px:.2f}", (px, side * 0.578, 0.995), (0.030, 0.022, 0.460), steel,
                      rot=(side * 0.291, 0.0, 0.0), bevel=0.002, uv_weight=0.08)

        # Welded trapezoidal front gun-shield cheeks matching outer wall tumblehome identically
        def _yf_out(z: float) -> float:
            t = (z - 0.745) / (1.245 - 0.745)
            return side * (0.645 + (0.495 - 0.645) * t)

        y_in = side * 0.160
        bm_f = bmesh.new()
        f_bot_o_f = bm_f.verts.new((0.285, _yf_out(0.745), 0.745))
        f_bot_i_f = bm_f.verts.new((0.285, y_in, 0.745))
        f_bot_i_b = bm_f.verts.new((0.200, y_in, 0.745))
        f_bot_o_b = bm_f.verts.new((0.200, _yf_out(0.745), 0.745))
        f_top_o_f = bm_f.verts.new((0.140, _yf_out(1.245), 1.245))
        f_top_i_f = bm_f.verts.new((0.140, y_in, 1.245))
        f_top_i_b = bm_f.verts.new((0.055, y_in, 1.245))
        f_top_o_b = bm_f.verts.new((0.055, _yf_out(1.245), 1.245))
        bm_f.faces.new((f_bot_o_f, f_bot_i_f, f_top_i_f, f_top_o_f))
        bm_f.faces.new((f_bot_i_b, f_bot_o_b, f_top_o_b, f_top_i_b))
        bm_f.faces.new((f_bot_o_b, f_bot_o_f, f_top_o_f, f_top_o_b))
        bm_f.faces.new((f_bot_i_f, f_bot_i_b, f_top_i_b, f_top_i_f))
        bm_f.faces.new((f_top_o_f, f_top_i_f, f_top_i_b, f_top_o_b))
        bm_f.faces.new((f_bot_o_b, f_bot_i_b, f_bot_i_f, f_bot_o_f))
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        b._finish_bm(f"cas_f_{st}", bm_f, olive, smooth_angle_deg=24.0, uv_weight=0.62)

        _add_oriented_box(b, f"cas_fm_{st}", (0.175, side * 0.178, 0.995), (0.088, 0.036, 0.490),
                          rot_y_rad=-0.282, mat=steel, bevel=0.003, uv_weight=0.12)
        b.add_box(f"cas_rk_{st}", (-0.70, side * 0.460, 0.915), (0.42, 0.085, 0.20), olive_dark, bevel=0.004, uv_weight=0.16)

    # Lower armored front sill plate sealing beneath gun mantlet (zero empty slot under barrel!)
    _add_prism_y(b, "cas_sill", [
        (0.185, 0.742), (0.285, 0.742), (0.253, 0.855), (0.170, 0.855),
    ], -0.165, 0.165, olive_dark, smooth_deg=24.0, uv_weight=0.18)

    # Low rear transom wall sealing lower rear casemate behind ammo bustle
    b.add_box("cas_tr", (-0.985, 0.0, 0.850), (0.068, 1.00, 0.22), olive_dark, bevel=0.004, uv_weight=0.32)

    # Interior dark gun cradle pedestal + twin elevation cheeks + handwheels
    b.add_box("gun_ped", (-0.10, 0.0, 0.870), (0.36, 0.34, 0.20), steel, bevel=0.008, uv_weight=0.22)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"gun_chk_{st}", (-0.14, side * 0.165, 0.980), (0.42, 0.042, 0.22), olive_dark, bevel=0.004, uv_weight=0.16)
        b.add_cylinder(f"gun_hw_{st}", (-0.30, side * 0.215, 0.965), 0.062, 0.062, 0.022, 12, steel,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.06)

    # 5. Snug Lower Rear Riveted Ammo Bustle Box (X=-1.00..-1.34, Z=0.730..1.032 m)
    b.add_box("bus_box", (-1.170, 0.0, 0.865), (0.34, 0.80, 0.27), olive, bevel=0.008, uv_weight=0.68)
    b.add_box("bus_lid", (-1.170, 0.0, 1.015), (0.365, 0.83, 0.034), olive_dark, bevel=0.005, uv_weight=0.28)
    # Blank faded ochre ID stripe band wrapping rear & corners (ZERO text or numbers!)
    b.add_box("bus_bnd", (-1.343, 0.0, 0.870), (0.012, 0.78, 0.062), ochre_band, bevel=0.0, uv_weight=0.18)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"bus_bs_{st}", (-1.170, side * 0.402, 0.870), (0.342, 0.010, 0.062), ochre_band, bevel=0.0, uv_weight=0.10)
    for ly in (-0.25, 0.25):
        b.add_box(f"bus_lt_{ly:.2f}", (-1.346, ly, 0.985), (0.020, 0.032, 0.080), steel, bevel=0.0, uv_weight=0.04)
        b.add_box(f"bus_st_{ly:.2f}", (-1.170, ly * 1.48, 0.865), (0.355, 0.024, 0.265), steel, bevel=0.0, uv_weight=0.06)
    for sy in (-0.30, 0.30):
        _add_angled_cyl(b, f"bus_br_{sy:.2f}", (-1.12, sy, 0.63), (-1.28, sy, 0.74), 0.024, 0.024, 8, steel, uv_weight=0.05)

    # 6. Heavy 155mm Howitzer Barrel (22.8 deg), Twin Recoil Cylinders & Massive Slotted Muzzle Brake
    pivot = Vector((-0.04, 0.0, 0.955))
    elev = math.radians(22.8)
    f_dir = Vector((math.cos(elev), 0.0, math.sin(elev)))
    u_dir = Vector((-math.sin(elev), 0.0, math.cos(elev)))

    # Heavy trunnion mantlet collar & open-casemate breech block
    _add_angled_cyl(b, "gun_mnt", pivot - f_dir * 0.16, pivot + f_dir * 0.20, 0.165, 0.155, 16, olive_dark, uv_weight=0.30)
    _add_oriented_box(b, "gun_brh", pivot - f_dir * 0.38, (0.46, 0.24, 0.24), -elev, steel, bevel=0.010, uv_weight=0.25)
    _add_angled_cyl(b, "gun_brc", pivot - f_dir * 0.63, pivot - f_dir * 0.54, 0.102, 0.102, 12, olive_dark, uv_weight=0.11)

    # Heavy stepped tapering 155mm main barrel
    _add_angled_cyl(b, "gun_jkt", pivot + f_dir * 0.18, pivot + f_dir * 0.58, 0.098, 0.088, 16, olive, uv_weight=0.36)
    _add_angled_cyl(b, "gun_cl1", pivot + f_dir * 0.58, pivot + f_dir * 0.67, 0.106, 0.106, 16, steel, uv_weight=0.10)
    _add_angled_cyl(b, "gun_mid", pivot + f_dir * 0.67, pivot + f_dir * 1.14, 0.076, 0.068, 16, olive, uv_weight=0.34)
    _add_angled_cyl(b, "gun_cl2", pivot + f_dir * 1.14, pivot + f_dir * 1.21, 0.084, 0.084, 16, steel, uv_weight=0.09)
    _add_angled_cyl(b, "gun_fwd", pivot + f_dir * 1.21, pivot + f_dir * 1.52, 0.062, 0.056, 16, olive, uv_weight=0.28)

    # Massive twin-baffle slotted box muzzle brake (open side blast ports + deep hollow soot bore!)
    mb_c = pivot + f_dir * 1.65
    _add_angled_cyl(b, "mb_rear", pivot + f_dir * 1.50, pivot + f_dir * 1.56, 0.086, 0.086, 14, steel, uv_weight=0.09)
    _add_oriented_box(b, "mb_top", mb_c + u_dir * 0.066, (0.30, 0.152, 0.028), -elev, steel, bevel=0.004, uv_weight=0.14)
    _add_oriented_box(b, "mb_bot", mb_c - u_dir * 0.066, (0.30, 0.152, 0.028), -elev, steel, bevel=0.004, uv_weight=0.14)
    _add_oriented_box(b, "mb_mid", mb_c - f_dir * 0.006, (0.036, 0.154, 0.148), -elev, olive_dark, bevel=0.003, uv_weight=0.09)
    _add_oriented_box(b, "mb_tip", mb_c + f_dir * 0.132, (0.048, 0.156, 0.154), -elev, steel, bevel=0.004, uv_weight=0.10)
    _add_angled_cyl(b, "mb_bore", mb_c + f_dir * 0.120, mb_c + f_dir * 0.159, 0.044, 0.044, 14, dark_rec, uv_weight=0.06)

    # Heavy upper recuperator cylinder + bridge clamp
    up_off = u_dir * 0.165
    _add_angled_cyl(b, "rec_up", pivot + up_off - f_dir * 0.06, pivot + up_off + f_dir * 0.72,
                    0.064, 0.064, 14, olive, uv_weight=0.30)
    _add_angled_cyl(b, "rec_uc", pivot + up_off + f_dir * 0.72, pivot + up_off + f_dir * 0.77,
                    0.070, 0.070, 12, steel, uv_weight=0.07)
    _add_oriented_box(b, "rec_ubr", pivot + u_dir * 0.105 + f_dir * 0.60, (0.062, 0.158, 0.162), -elev, steel,
                      bevel=0.003, uv_weight=0.09)

    # Twin parallel lower recoil cylinders beneath barrel cradle
    dn_off = -u_dir * 0.118
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        y_off = Vector((0.0, side * 0.066, 0.0))
        _add_angled_cyl(b, f"rec_dn_{st}", pivot + dn_off + y_off + f_dir * 0.02, pivot + dn_off + y_off + f_dir * 0.60,
                        0.048, 0.048, 12, olive, uv_weight=0.20)
        _add_angled_cyl(b, f"rec_dc_{st}", pivot + dn_off + y_off + f_dir * 0.60, pivot + dn_off + y_off + f_dir * 0.64,
                        0.054, 0.054, 10, steel, uv_weight=0.06)

    # 7. Swept Curved Flared Rear Hydraulic Earth-Spade Stabilizers (Z=0.000 grounded)
    _add_rear_spade(b, "R", -0.35, olive, steel, dark_rec)
    _add_rear_spade(b, "L", 0.35, olive, steel, dark_rec)

    out_glb = b.finalize_and_bake(
        stem="veh_artillery",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.45,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_veh_artillery()
