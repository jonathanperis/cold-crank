#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #34: Trench Tank (`veh_trench_tank`).

Matches docs/concepts/assets/veh_trench_tank_turnaround.jpg 1:1.
Rival Trench State turretless battle tank hull with heavy bolted side armor skirts.
`part_tank_turret` dynamically mounts flush on the widened collar at (0, 0.84, 0), scale=0.82 (SimBridgeNode.cs:3926-3946).
Vehicle orientation invariant:
  - +X = Vehicle FRONT (dual-slit sloped glacis, brush-guarded fender headlights, shackles)
  - -X = Vehicle REAR (slung bulkhead fuel drum, short curved stacks, crossed cable)
  - -Y = RIGHT flank, +Y = LEFT flank, +Z = UP (grounded strictly at Z=0.000)
Target bounds: ~2.62 × 1.66 × 1.04 m (matches legacy 2.605 × 1.660 × 1.029 m & radius=1.35 m).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_trench_tank.py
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


def _make_mat(name: str, base_color, roughness: float = 0.72, metallic: float = 0.36,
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


def _make_weathered_mat(name: str, base_rgb, roughness: float = 0.70, metallic: float = 0.30, amp: float = 0.24):
    """Procedural weathered charcoal-steel patina for protected turret race collar."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 22.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.68
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[1].position = 0.78
    lo = tuple(max(0.0, c * (1.0 - amp)) for c in base_rgb)
    hi = tuple(min(1.0, c * (1.0 + amp)) for c in base_rgb)
    ramp.color_ramp.elements[0].color = (*lo, 1.0)
    ramp.color_ramp.elements[1].color = (*hi, 1.0)
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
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


def _add_angled_cyl(b: HeroSceneBuilder, name: str, p0, p1, radius: float, segs: int, mat, uv_weight: float = 0.14):
    a, c = Vector(p0), Vector(p1)
    d = c - a
    mid = (a + c) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=d.length
    )
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=uv_weight)


def _add_hollow_ring_z(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float, z1: float,
                       r_in: float, r_out: float, segs: int, mat, uv_weight: float = 0.50):
    bm = bmesh.new()
    bo, bi, to, ti = [], [], [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        bo.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z0)))
        bi.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z0)))
        to.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z1)))
        ti.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bo[i], bo[j], to[j], to[i]))
        bm.faces.new((bi[j], bi[i], ti[i], ti[j]))
        bm.faces.new((to[i], to[j], ti[j], ti[i]))
        bm.faces.new((bo[j], bo[i], bi[i], bi[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=35.0, uv_weight=uv_weight)


def _add_trench_track_and_skirt(b: HeroSceneBuilder, tag: str, cy: float, rubber, steel, charcoal, dark_rec):
    half_w = 0.155
    y0, y1 = cy - half_w, cy + half_w
    p_out = _poly_arc_pts([
        (1.06, 0.340, 0.155, 100.0, -38.0),    # front idler
        (0.72, 0.175, 0.155, -38.0, -90.0),    # front road wheel
        (-0.72, 0.175, 0.155, -90.0, -142.0),  # rear road wheel
        (-1.08, 0.330, 0.152, -142.0, -260.0), # rear drive sprocket
    ], n_arc=6)
    p_in = []
    for x, z in p_out:
        dx, dz = 0.0 - x, 0.30 - z
        dl = max(1e-4, math.hypot(dx, dz))
        p_in.append((x + dx / dl * 0.026, z + dz / dl * 0.026))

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
    b._finish_bm(f"tt_belt_{tag}", bm, rubber, smooth_angle_deg=35.0, uv_weight=0.82)

    # 42 transverse grouser cleats (bottom strictly hits Z=0.000: 0.175 - 0.155 - 0.020 = 0.000!)
    cl = [0.0]
    for i in range(n):
        ax, az = p_out[i]
        bx, bz = p_out[(i + 1) % n]
        cl.append(cl[-1] + math.hypot(bx - ax, bz - az))
    total_len = cl[-1]
    bm_c = bmesh.new()
    n_cleats = 42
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
    b._finish_bm(f"tt_cleat_{tag}", bm_c, steel, smooth_angle_deg=24.0, uv_weight=0.56)

    sign = 1.0 if cy > 0 else -1.0
    b.add_box(f"tt_back_{tag}", (0.0, cy - sign * 0.02, 0.33), (1.84, half_w * 1.12, 0.28), dark_rec, bevel=0.0, uv_weight=0.38)
    b.add_cylinder(f"tt_idl_{tag}", (1.06, cy, 0.340), 0.132, 0.132, half_w * 1.72, 14, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.26)
    b.add_cylinder(f"tt_spr_{tag}", (-1.08, cy, 0.330), 0.130, 0.130, half_w * 1.72, 14, charcoal,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.26)
    for wi, wx in enumerate((-0.72, -0.36, 0.0, 0.36, 0.72)):
        b.add_cylinder(f"tt_rw_{tag}_{wi}", (wx, cy, 0.175), 0.132, 0.132, half_w * 1.70, 14, charcoal,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.18)

    # Heavy bolted side armor skirt (Schürzen) overhanging upper half of road wheels!
    ys = side_y = sign * 0.805
    b.add_box(f"sk_main_{tag}", (0.02, ys, 0.390), (1.80, 0.044, 0.355), charcoal, bevel=0.008, uv_weight=1.18)
    # Angled tapered front & rear skirt end bevels
    for sx_end, tag_e in ((0.92, "f"), (-0.88, "r")):
        b.add_box(f"sk_cap_{tag}_{tag_e}", (sx_end, side_y, 0.440), (0.040, 0.046, 0.255), steel, bevel=0.004, uv_weight=0.12)
    # Vertical panel divider seam strips + side access pocket + 2 boarding grab rungs
    for px in (-0.44, -0.02, 0.44):
        b.add_box(f"sk_rib_{tag}_{px:.2f}", (px, ys + sign * 0.024, 0.390), (0.032, 0.016, 0.345), steel, bevel=0.002, uv_weight=0.07)
    b.add_box(f"sk_slit_{tag}", (0.20, ys + sign * 0.024, 0.445), (0.19, 0.018, 0.056), steel, bevel=0.002, uv_weight=0.08)
    b.add_box(f"sk_sl_in_{tag}", (0.20, ys + sign * 0.032, 0.445), (0.13, 0.010, 0.020), dark_rec, bevel=0.0, uv_weight=0.04)
    for rz in (0.35, 0.45):
        b.add_box(f"sk_grb_{tag}_{rz:.2f}", (-0.23, ys + sign * 0.032, rz), (0.17, 0.020, 0.018), steel, bevel=0.0, uv_weight=0.04)


def _add_brush_guard(b: HeroSceneBuilder, tag: str, cy: float, steel):
    """Sturdy arched tubular steel brush-guard hoop around fender headlight."""
    pts = [
        (1.01, cy - 0.072, 0.595), (1.01, cy - 0.072, 0.705),
        (1.01, cy + 0.072, 0.705), (1.01, cy + 0.072, 0.595),
    ]
    for i in range(3):
        _add_angled_cyl(b, f"bg_{tag}_{i}", pts[i], pts[i + 1], 0.014, 8, steel, uv_weight=0.04)


def _add_rear_u_cable(b: HeroSceneBuilder, steel):
    """Taut crossed figure-8 rear tow cable slung beneath fuel drum (zero Z-fighting)."""
    p_a = [Vector((-1.168, -0.40, 0.44)), Vector((-1.176, 0.0, 0.40)), Vector((-1.168, 0.40, 0.365))]
    p_b = [Vector((-1.168, -0.40, 0.365)), Vector((-1.158, 0.0, 0.40)), Vector((-1.168, 0.40, 0.44))]
    for tag, pts in (("a", p_a), ("b", p_b)):
        for i in range(2):
            _add_angled_cyl(b, f"tc_{tag}_{i}", pts[i], pts[i + 1], 0.016, 8, steel, uv_weight=0.06)


def build_hero_veh_trench_tank(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_trench_tank_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    charcoal = _make_mat("Mat_TT_Charcoal", (0.085, 0.092, 0.100), roughness=0.68, metallic=0.36)
    steel = _make_mat("Mat_TT_Steel", (0.065, 0.070, 0.076), roughness=0.64, metallic=0.44)
    collar_charcoal = _make_weathered_mat("Mat_TT_CollarCharcoal", (0.096, 0.100, 0.110), roughness=0.72, metallic=0.28, amp=0.24)
    collar_steel = _make_weathered_mat("Mat_TT_CollarSteel", (0.102, 0.108, 0.118), roughness=0.68, metallic=0.34, amp=0.24)
    rubber = _make_mat("Mat_TT_Rubber", (0.038, 0.040, 0.044), roughness=0.90, metallic=0.04)
    dark_rec = _make_mat("Mat_TT_DarkRecess", (0.025, 0.027, 0.030), roughness=0.92, metallic=0.05)
    warm_light = _make_mat(
        "Mat_TT_WarmLight", (1.0, 0.84, 0.50), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.84, 0.50), emit_strength=1.45,
    )

    b = HeroSceneBuilder("StudioHero_veh_trench_tank")

    # 1. Wide heavy crawler tracks + bolted armored side skirts (Z=0.000..0.568)
    _add_trench_track_and_skirt(b, "R", -0.64, rubber, steel, charcoal, dark_rec)
    _add_trench_track_and_skirt(b, "L", 0.64, rubber, steel, charcoal, dark_rec)

    # 2. Lower armored tub, overhanging fenders, mudflaps & low riveted casemate hull
    _add_prism_y(b, "hull_tub", [
        (-1.14, 0.24), (0.98, 0.24), (1.14, 0.44), (1.02, 0.56), (-1.14, 0.56),
    ], -0.48, 0.48, steel, smooth_deg=26.0, uv_weight=1.10)
    # Rear face slightly proud (-1.148) to eliminate coplanar seam line at Z=0.54..0.56!
    _add_prism_y(b, "hull_upper", [
        (-1.148, 0.54), (1.02, 0.54), (0.56, 0.77), (-1.148, 0.77),
    ], -0.52, 0.52, charcoal, smooth_deg=26.0, uv_weight=1.45)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"fend_{st}", (0.0, side * 0.655, 0.578), (2.34, 0.34, 0.042), charcoal, bevel=0.006, uv_weight=0.72)
        b.add_box(f"flap_f_{st}", (1.20, side * 0.655, 0.530), (0.11, 0.34, 0.032), steel,
                  rot=(0.0, 0.62, 0.0), bevel=0.004, uv_weight=0.14)
        b.add_box(f"flap_r_{st}", (-1.20, side * 0.655, 0.530), (0.11, 0.34, 0.032), steel,
                  rot=(0.0, -0.62, 0.0), bevel=0.004, uv_weight=0.14)
        # Low beveled side storage box
        b.add_box(f"stow_{st}", (0.04, side * 0.595, 0.660), (0.76, 0.19, 0.140), charcoal, bevel=0.010, uv_weight=0.44)
        # Angled rear fender cylindrical muffler
        b.add_cylinder(f"muf_{st}", (-0.74, side * 0.635, 0.680), 0.072, 0.072, 0.40, 12, steel,
                       rot=(0.0, math.pi * 0.5 - 0.16, 0.0), uv_weight=0.22)

    # 3. Dual symmetrical front glacis vision slit visors, brush-guarded headlights & shackles
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        # Embedded upright visor box (z_bot=0.615 < glacis z=0.635 at front x=0.83 -> zero gap!)
        b.add_box(f"vis_h_{st}", (0.755, side * 0.255, 0.650), (0.150, 0.22, 0.070), steel, bevel=0.005, uv_weight=0.14)
        b.add_box(f"vis_s_{st}", (0.832, side * 0.255, 0.654), (0.016, 0.16, 0.024), dark_rec, bevel=0.0, uv_weight=0.07)
        # Fender-mounted headlight inside arched brush-guard hoop
        b.add_cylinder(f"hl_can_{st}", (0.975, side * 0.635, 0.648), 0.050, 0.046, 0.085, 12, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.09)
        b.add_cylinder(f"hl_ln_{st}", (1.018, side * 0.635, 0.648), 0.036, 0.036, 0.016, 12, warm_light,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.08)
        _add_brush_guard(b, st, side * 0.635, steel)
        # Twin front bow tow shackles
        b.add_box(f"shk_f_{st}", (1.10, side * 0.36, 0.340), (0.068, 0.052, 0.088), steel, bevel=0.005, uv_weight=0.09)

    # 4. Widened bolted circular turret race collar (centered X=0.0, top Z=0.840 m) & rear louvered engine deck vents
    # Matches SimBridgeNode.cs VehicleTrenchTank mount (px, 0.84f, pz, scale=0.82 -> turret ring_base r=0.461 m).
    _add_hollow_ring_z(b, "tur_skirt", 0.0, 0.0, 0.764, 0.804, 0.388, 0.490, 32, collar_charcoal, uv_weight=0.32)
    _add_hollow_ring_z(b, "tur_collar", 0.0, 0.0, 0.804, 0.840, 0.388, 0.484, 32, collar_steel, uv_weight=0.56)
    # 24 proud hex mounting bolts outside r=0.4608 m turret base ring (r_bolt=0.0085 -> 0.4645..0.4815)
    for bi in range(24):
        ba = (2.0 * math.pi * bi) / 24.0
        bx = math.cos(ba) * 0.473
        by = math.sin(ba) * 0.473
        b.add_cylinder(f"tur_bolt_{bi}", (bx, by, 0.8435), 0.0085, 0.0085, 0.011, 6, collar_steel, uv_weight=0.02)
    b.add_cylinder("tur_well_flr", (0.0, 0.0, 0.585), 0.394, 0.394, 0.036, 24, dark_rec, uv_weight=0.30)
    _add_hollow_ring_z(b, "tur_well_wal", 0.0, 0.0, 0.585, 0.836, 0.380, 0.392, 28, dark_rec, uv_weight=0.30)
    bm_gt = bmesh.new()
    for gi in range(28):
        a = (2.0 * math.pi * gi) / 28.0
        px = math.cos(a) * 0.376
        py = math.sin(a) * 0.376
        m = Matrix.Translation((px, py, 0.804)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.022, 0.024, 0.046, 1.0))
        bmesh.ops.create_cube(bm_gt, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_gt, faces=bm_gt.faces)
    b._finish_bm("tur_teeth", bm_gt, collar_steel, smooth_angle_deg=24.0, uv_weight=0.22)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"evnt_{st}", (-0.71, side * 0.28, 0.778), (0.42, 0.26, 0.024), dark_rec, bevel=0.0, uv_weight=0.22)
        for li in range(5):
            b.add_box(f"evnt_s_{st}_{li}", (-0.86 + li * 0.075, side * 0.28, 0.788), (0.022, 0.24, 0.012), steel, bevel=0.0, uv_weight=0.04)

    # 5. Slung rear bulkhead fuel drum, twin short curved exhaust pipes & crossed U-cable
    b.add_cylinder("rear_drum", (-1.23, 0.0, 0.625), 0.128, 0.128, 0.44, 14, charcoal,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.38)
    for dy in (-0.14, 0.14):
        b.add_cylinder(f"drum_str_{dy:.2f}", (-1.23, dy, 0.625), 0.135, 0.135, 0.026, 14, steel,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.07)
        b.add_box(f"drum_mnt_{dy:.2f}", (-1.16, dy, 0.625), (0.12, 0.042, 0.18), steel, bevel=0.004, uv_weight=0.08)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_cylinder(f"ex_bas_{st}", (-1.09, side * 0.35, 0.67), 0.044, 0.044, 0.20, 12, steel, uv_weight=0.14)
        b.add_cylinder(f"ex_pip_{st}", (-1.09, side * 0.35, 0.85), 0.030, 0.028, 0.22, 12, charcoal, uv_weight=0.12)
        _add_angled_cyl(b, f"ex_tip_{st}", (-1.09, side * 0.35, 0.94), (-1.155, side * 0.35, 1.00), 0.029, 10, steel, uv_weight=0.06)
        b.add_cylinder(f"ex_br_{st}", (-1.154, side * 0.35, 0.999), 0.021, 0.021, 0.014, 10, dark_rec,
                       rot=(0.0, -0.78, 0.0), uv_weight=0.04)

    _add_rear_u_cable(b, steel)

    out_glb = b.finalize_and_bake(
        stem="veh_trench_tank",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.42,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_veh_trench_tank()
