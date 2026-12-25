#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #32: Nomad Raider (`veh_nomad_raider`).

Matches docs/concepts/assets/veh_nomad_raider_turnaround.jpg 1:1.
Vehicle orientation invariant:
  - +X = Vehicle FRONT (5-spike ramming plow, slatted grille, halogen headlights)
  - -X = Vehicle REAR (scrap cargo bed, bed-centered turret ring pedestal at X=-0.640 Z=0.900 m, open U-cutout, corner stowage, chain, ladder)
  - -Y = RIGHT flank, +Y = LEFT flank (tall perforated exhaust stack behind cab door)
  - +Z = UP (grounded strictly at Z=0.000)
Target bounds: ~2.50 × 1.09 × 1.20 m (matches legacy 2.449 × 1.085 × 1.072 m & radius=1.20 m; turret ring mounts part_raider_turret at X=-0.640, Z=0.900 m, scale=0.78).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_veh_nomad_raider.py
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


def _make_mat(name: str, base_color, roughness: float = 0.76, metallic: float = 0.36,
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


def _make_weathered_mat(name: str, base_rgb, roughness: float = 0.74, metallic: float = 0.28, amp: float = 0.16):
    """Procedural oxidized scrap patina for protected interior geometry."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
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


def _add_annular_ring(b: HeroSceneBuilder, name: str, cx: float, cy: float,
                      z0: float, z1: float, r_in: float, r_out: float,
                      segs: int, mat, smooth_deg: float = 35.0, uv_weight: float = 0.35):
    """Closed manifold hollow cylinder ring with zero coplanar caps."""
    bm = bmesh.new()
    ob, ot, ib, it = [], [], [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        ob.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z0)))
        ot.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z1)))
        ib.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z0)))
        it.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ib[j], ib[i], it[i], it[j]))
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ib[i], ib[j], ob[j], ob[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=smooth_deg, uv_weight=uv_weight)


def _poly_arc_pts(centers_r, n_arc: int = 6):
    pts = []
    for cx, cz, r, a0, a1 in centers_r:
        for i in range(n_arc + 1):
            a = math.radians(a0 + (a1 - a0) * (i / float(n_arc)))
            pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    return pts


def _add_prism_y(b: HeroSceneBuilder, name: str, pts_xz, y0: float, y1: float, mat,
                 smooth_deg: float = 28.0, uv_weight: float = 0.75):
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


def _add_front_wheel(b: HeroSceneBuilder, tag: str, cy: float, rubber, steel, rust):
    cx, cz = 0.76, 0.250
    r_tire = 0.235
    half_w = 0.088
    # Tire body + 20 cross-lug tread blocks (outermost lug strictly kisses Z=0.000!)
    b.add_cylinder(f"fwh_tire_{tag}", (cx, cy, cz), r_tire, r_tire, half_w * 2.0, 20, rubber,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.50)
    bm = bmesh.new()
    n_lugs = 20
    for i in range(n_lugs):
        a = (2.0 * math.pi * i) / n_lugs
        px = cx + math.cos(a) * (r_tire + 0.007)
        pz = cz + math.sin(a) * (r_tire + 0.007)
        m = (
            Matrix.Translation((px, cy, pz))
            @ Matrix.Rotation(-a, 4, "Y")
            @ Matrix.Diagonal((0.016, half_w * 1.98, 0.032, 1.0))
        )
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(f"fwh_lugs_{tag}", bm, rubber, smooth_angle_deg=24.0, uv_weight=0.36)
    sign = 1.0 if cy > 0 else -1.0
    b.add_cylinder(f"fwh_rim_{tag}", (cx, cy + sign * 0.016, cz), 0.130, 0.130, half_w * 1.72, 14, rust,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.24)
    b.add_cylinder(f"fwh_hub_{tag}", (cx, cy + sign * 0.070, cz), 0.056, 0.048, 0.064, 10, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.10)


def _add_raider_track(b: HeroSceneBuilder, tag: str, cy: float, rubber, steel, rust, dark_rec):
    """Rear half-track crawler with front drive sprocket, rear idler & 2 large dual road wheels."""
    half_w = 0.100
    y0, y1 = cy - half_w, cy + half_w
    p_out = _poly_arc_pts([
        (-0.14, 0.245, 0.140, 95.0, -42.0),     # front drive sprocket
        (-0.38, 0.132, 0.114, -42.0, -90.0),    # front large road wheel
        (-0.74, 0.132, 0.114, -90.0, -138.0),   # rear large road wheel
        (-0.98, 0.240, 0.136, -138.0, -265.0),  # rear idler wheel
    ], n_arc=6)
    p_in = []
    for x, z in p_out:
        dx, dz = -0.56 - x, 0.21 - z
        dl = max(1e-4, math.hypot(dx, dz))
        p_in.append((x + dx / dl * 0.024, z + dz / dl * 0.024))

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
    b._finish_bm(f"rt_belt_{tag}", bm, rubber, smooth_angle_deg=35.0, uv_weight=0.68)

    # 28 transverse grouser cleats (bottom hits Z=0.000: 0.132 - 0.114 - 0.018 = 0.000!)
    cl = [0.0]
    for i in range(n):
        ax, az = p_out[i]
        bx, bz = p_out[(i + 1) % n]
        cl.append(cl[-1] + math.hypot(bx - ax, bz - az))
    total_len = cl[-1]
    bm_c = bmesh.new()
    n_cleats = 28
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
        if nx * (px + 0.56) + nz * (pz - 0.21) < 0:
            nx, nz = -nx, -nz
        ang = math.atan2(nz, nx)
        m = (
            Matrix.Translation((px + nx * 0.009, cy, pz + nz * 0.009))
            @ Matrix.Rotation(-ang, 4, "Y")
            @ Matrix.Diagonal((0.018, half_w * 2.02, 0.024, 1.0))
        )
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    b._finish_bm(f"rt_cleat_{tag}", bm_c, steel, smooth_angle_deg=24.0, uv_weight=0.45)

    # Dark inner suspension plate, drive sprocket, rear idler, 2 large road wheels & rocker beam
    b.add_box(f"rt_back_{tag}", (-0.56, cy, 0.205), (0.82, half_w * 1.15, 0.16), dark_rec, bevel=0.0, uv_weight=0.26)
    b.add_cylinder(f"rt_spr_{tag}", (-0.14, cy, 0.245), 0.118, 0.118, half_w * 1.72, 14, rust,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.26)
    b.add_cylinder(f"rt_idl_{tag}", (-0.98, cy, 0.240), 0.114, 0.114, half_w * 1.72, 14, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.24)
    for wi, wx in enumerate((-0.38, -0.74)):
        b.add_cylinder(f"rt_rw_{tag}_{wi}", (wx, cy, 0.132), 0.094, 0.094, half_w * 1.70, 14, rust,
                       rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.18)
    sign = 1.0 if cy > 0 else -1.0
    b.add_box(f"rt_arm_{tag}", (-0.56, cy + sign * (half_w * 0.72), 0.195), (0.48, 0.048, 0.072), steel, bevel=0.005, uv_weight=0.18)
    b.add_cylinder(f"rt_piv_{tag}", (-0.56, cy + sign * (half_w * 0.90), 0.220), 0.046, 0.046, 0.048, 10, rust,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.08)


def _add_spike_plow(b: HeroSceneBuilder, rust, steel, dark_rec):
    """Bent scrap-steel front ramming plow with 5 sharp forged triangular spikes."""
    _add_prism_y(b, "ram_plate", [
        (1.03, 0.14), (1.13, 0.14), (1.09, 0.34), (1.08, 0.49), (1.02, 0.49), (1.01, 0.30),
    ], -0.52, 0.52, rust, smooth_deg=24.0, uv_weight=0.68)
    # Upper angled lip rail & gusset mount struts tying cleanly into front bumper frame
    b.add_box("ram_lip", (1.055, 0.0, 0.488), (0.095, 1.05, 0.032), steel, bevel=0.004, uv_weight=0.22)
    for side in (-1.0, 1.0):
        b.add_box(f"ram_gus_{side:.0f}", (0.985, side * 0.25, 0.30), (0.14, 0.056, 0.18), dark_rec, bevel=0.004, uv_weight=0.12)

    # 5 sharp triangular forged steel ramming spikes bolted across front face
    for si, sy in enumerate((-0.40, -0.20, 0.0, 0.20, 0.40)):
        bm = bmesh.new()
        hw = 0.032
        v0 = bm.verts.new((1.06, sy - hw, 0.145))
        v1 = bm.verts.new((1.06, sy + hw, 0.145))
        v2 = bm.verts.new((1.05, sy + hw * 0.72, 0.355))
        v3 = bm.verts.new((1.05, sy - hw * 0.72, 0.355))
        tip = bm.verts.new((1.30, sy, 0.148))
        bm.faces.new((v0, v1, tip))
        bm.faces.new((v1, v2, tip))
        bm.faces.new((v2, v3, tip))
        bm.faces.new((v3, v0, tip))
        bm.faces.new((v0, v3, v2, v1))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._finish_bm(f"ram_spk_{si}", bm, steel, smooth_angle_deg=22.0, uv_weight=0.11)


def _add_coiled_chain(b: HeroSceneBuilder, rust, steel):
    """Flat hanging coiled tow chain bundle draped against rear-right corner (-Y tailgate)."""
    for li, (dy, dz, rad) in enumerate(((-0.012, 0.0, 0.092), (0.008, -0.018, 0.078), (0.000, -0.032, 0.062))):
        bm = bmesh.new()
        maj_s, min_s = 14, 6
        r_min = 0.014
        rings = []
        for i in range(maj_s):
            a = (2.0 * math.pi * i) / maj_s
            cy_l = -0.36 + dy + math.cos(a) * (rad * 0.85)
            cz_l = 0.70 + dz + math.sin(a) * (rad * 1.18)
            ring = []
            for j in range(min_s):
                b_a = (2.0 * math.pi * j) / min_s
                rx = -1.182 + math.cos(b_a) * r_min
                ry = cy_l + math.cos(a) * math.sin(b_a) * r_min
                rz = cz_l + math.sin(a) * math.sin(b_a) * r_min
                ring.append(bm.verts.new((rx, ry, rz)))
            rings.append(ring)
        for i in range(maj_s):
            ni = (i + 1) % maj_s
            for j in range(min_s):
                nj = (j + 1) % min_s
                bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._finish_bm(f"chain_{li}", bm, steel if li % 2 == 0 else rust, smooth_angle_deg=45.0, uv_weight=0.08)


def build_hero_veh_nomad_raider(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_nomad_raider_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    rust = _make_mat("Mat_NR_Rust", (0.145, 0.082, 0.056), roughness=0.78, metallic=0.28)
    steel = _make_mat("Mat_NR_Steel", (0.092, 0.084, 0.080), roughness=0.64, metallic=0.42)
    rubber = _make_mat("Mat_NR_Rubber", (0.042, 0.042, 0.045), roughness=0.90, metallic=0.04)
    drum_mat = _make_mat("Mat_NR_Drum", (0.130, 0.072, 0.048), roughness=0.72, metallic=0.34)
    ped_rust = _make_weathered_mat("Mat_NR_PedRust", (0.141, 0.080, 0.054), roughness=0.76, metallic=0.26, amp=0.18)
    ped_iron = _make_weathered_mat("Mat_NR_PedIron", (0.098, 0.062, 0.044), roughness=0.72, metallic=0.34, amp=0.15)
    gun_well = _make_mat("Mat_NR_GunWell", (0.016, 0.014, 0.014), roughness=0.94, metallic=0.05)
    siphon_drum = _make_weathered_mat("Mat_NR_SiphonDrum", (0.148, 0.076, 0.048), roughness=0.74, metallic=0.30, amp=0.16)
    dark_rec = _make_mat("Mat_NR_DarkRecess", (0.032, 0.032, 0.036), roughness=0.92, metallic=0.05)
    warm_light = _make_mat(
        "Mat_NR_WarmLight", (1.0, 0.80, 0.36), roughness=0.18, metallic=0.0,
        emit_color=(1.0, 0.80, 0.36), emit_strength=1.65,
    )

    b = HeroSceneBuilder("StudioHero_veh_nomad_raider")

    # 1. Front steering tires + axle/differential (strictly Z=0.000..0.500)
    b.add_cylinder("axle_front", (0.76, 0.0, 0.250), 0.032, 0.032, 0.86, 10, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.16)
    bm_df = bmesh.new()
    bmesh.ops.create_uvsphere(bm_df, u_segments=10, v_segments=8, radius=0.082,
                              matrix=Matrix.Translation((0.76, 0.0, 0.250)))
    b._finish_bm("diff_front", bm_df, steel, smooth_angle_deg=55.0, uv_weight=0.12)
    _add_front_wheel(b, "R", -0.43, rubber, steel, rust)
    _add_front_wheel(b, "L", 0.43, rubber, steel, rust)

    # 2. Rear trapezoidal crawler tracks (2 large dual road wheels!) & differential pumpkin
    _add_raider_track(b, "R", -0.43, rubber, steel, rust, dark_rec)
    _add_raider_track(b, "L", 0.43, rubber, steel, rust, dark_rec)
    b.add_cylinder("axle_rear", (-0.68, 0.0, 0.220), 0.040, 0.040, 0.72, 10, steel,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.14)
    bm_dr = bmesh.new()
    bmesh.ops.create_uvsphere(bm_dr, u_segments=10, v_segments=8, radius=0.098,
                              matrix=Matrix.Translation((-0.68, 0.0, 0.220)))
    b._finish_bm("diff_rear", bm_dr, steel, smooth_angle_deg=55.0, uv_weight=0.14)

    # 3. Chassis rails, rear cross-beam & 5-spike front ramming plow
    for side in (-1.0, 1.0):
        b.add_box(f"rail_{side:.0f}", (-0.06, side * 0.24, 0.36), (2.18, 0.068, 0.11), steel, bevel=0.005, uv_weight=0.44)
    b.add_box("bumper_r", (-1.14, 0.0, 0.38), (0.075, 0.96, 0.11), steel, bevel=0.006, uv_weight=0.28)
    _add_spike_plow(b, rust, steel, dark_rec)

    # 4. Armored hood, radiator grille, side engine pipes, fenders & halogen headlights
    _add_prism_y(b, "hood_body", [
        (0.38, 0.39), (1.02, 0.39), (1.02, 0.65), (0.38, 0.72),
    ], -0.29, 0.29, rust, smooth_deg=26.0, uv_weight=0.72)
    b.add_box("rad_frame", (1.022, 0.0, 0.525), (0.044, 0.42, 0.24), steel, bevel=0.005, uv_weight=0.26)
    b.add_box("rad_back", (1.026, 0.0, 0.525), (0.022, 0.34, 0.19), dark_rec, bevel=0.0, uv_weight=0.20)
    for bi in range(7):
        by = -0.145 + bi * (0.29 / 6.0)
        b.add_box(f"rad_bar_{bi}", (1.042, by, 0.525), (0.014, 0.018, 0.20), steel, bevel=0.0, uv_weight=0.05)

    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        # Hood strap brackets & side engine manifold pipe
        for sx in (0.58, 0.80):
            b.add_box(f"hstrap_{st}_{sx:.2f}", (sx, side * 0.298, 0.56), (0.036, 0.020, 0.22), steel, bevel=0.002, uv_weight=0.05)
        b.add_cylinder(f"epipe_{st}", (0.58, side * 0.325, 0.58), 0.024, 0.024, 0.34, 10, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.09)
        # Flared fenders & running boards
        _add_prism_y(b, f"fend_{st}", [
            (0.45, 0.47), (0.56, 0.56), (0.95, 0.56), (1.04, 0.46),
            (0.98, 0.44), (0.92, 0.51), (0.58, 0.51), (0.50, 0.43),
        ], side * 0.29 - 0.18 if side < 0 else side * 0.29,
           side * 0.29 if side < 0 else side * 0.29 + 0.18,
           rust, smooth_deg=28.0, uv_weight=0.38)
        b.add_box(f"rboard_{st}", (0.20, side * 0.44, 0.37), (0.48, 0.14, 0.036), steel, bevel=0.004, uv_weight=0.18)
        # Round fender halogen headlights
        b.add_cylinder(f"hl_can_{st}", (0.96, side * 0.365, 0.625), 0.056, 0.050, 0.095, 12, steel,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.12)
        b.add_cylinder(f"hl_ln_{st}", (1.01, side * 0.365, 0.625), 0.042, 0.042, 0.018, 12, warm_light,
                       rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.10)

    # 5. Sloped armored cab, vision slits, roof steel grid rack & tall LEFT exhaust stack
    _add_prism_y(b, "cab_hull", [
        (-0.06, 0.38), (0.44, 0.38), (0.44, 0.69), (0.31, 0.96), (-0.06, 0.96),
    ], -0.42, 0.42, rust, smooth_deg=26.0, uv_weight=1.05)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"vis_fr_{st}", (0.382, side * 0.17, 0.825), (0.042, 0.23, 0.092), steel,
                  rot=(0.0, -0.45, 0.0), bevel=0.004, uv_weight=0.12)
        b.add_box(f"vis_sl_{st}", (0.398, side * 0.17, 0.825), (0.020, 0.18, 0.036), dark_rec,
                  rot=(0.0, -0.45, 0.0), bevel=0.0, uv_weight=0.08)
        # Side door panel & dark recessed window
        b.add_box(f"door_f_{st}", (0.18, side * 0.426, 0.66), (0.36, 0.018, 0.46), rust, bevel=0.003, uv_weight=0.22)
        b.add_box(f"dvis_{st}", (0.19, side * 0.436, 0.815), (0.19, 0.016, 0.082), dark_rec, bevel=0.0, uv_weight=0.09)
    # Rear horizontal vision slit
    b.add_box("vis_bk_fr", (-0.066, 0.0, 0.825), (0.026, 0.30, 0.105), steel, bevel=0.003, uv_weight=0.10)
    b.add_box("vis_bk_sl", (-0.078, 0.0, 0.825), (0.016, 0.24, 0.052), dark_rec, bevel=0.0, uv_weight=0.07)

    # Welded steel roof grid rack (crossbars offset +5 mm to prevent coplanar Z-fighting!)
    for rx, ry in ((-0.02, -0.34), (-0.02, 0.34), (0.29, -0.34), (0.29, 0.34)):
        b.add_box(f"rr_ft_{rx:.2f}_{ry:.2f}", (rx, ry, 0.985), (0.028, 0.028, 0.055), steel, bevel=0.0, uv_weight=0.04)
    for ry in (-0.34, -0.17, 0.0, 0.17, 0.34):
        b.add_box(f"rr_lng_{ry:.2f}", (0.135, ry, 1.020), (0.34, 0.024 if abs(ry) > 0.3 else 0.018, 0.020), steel, bevel=0.0, uv_weight=0.06)
    for rx in (-0.03, 0.08, 0.19, 0.30):
        b.add_box(f"rr_x_{rx:.2f}", (rx, 0.0, 1.032), (0.024 if rx in (-0.03, 0.30) else 0.018, 0.70, 0.018), steel, bevel=0.0, uv_weight=0.06)

    # Tall vertical curved exhaust stack with perforated heat shield on vehicle LEFT (+Y)
    ex_x, ex_y = -0.07, 0.465
    _add_angled_cyl(b, "exh_elb", (0.02, 0.38, 0.46), (ex_x, ex_y, 0.56), 0.028, 10, steel, uv_weight=0.07)
    b.add_cylinder("exh_shd", (ex_x, ex_y, 0.78), 0.046, 0.046, 0.42, 12, steel, uv_weight=0.22)
    b.add_cylinder("exh_top", (ex_x, ex_y, 1.05), 0.028, 0.026, 0.14, 12, rust, uv_weight=0.09)
    _add_angled_cyl(b, "exh_tip", (ex_x, ex_y, 1.11), (ex_x - 0.06, ex_y, 1.18), 0.027, 12, rust, uv_weight=0.07)
    b.add_cylinder("exh_bore", (ex_x - 0.058, ex_y, 1.178), 0.020, 0.020, 0.016, 12, dark_rec, rot=(0.0, -0.68, 0.0), uv_weight=0.04)

    # 6. Scrap-riveted open-backed cargo bed, turret mounting ring, 3 drums, chain & rear ladder
    b.add_box("bed_floor", (-0.61, 0.0, 0.49), (1.10, 1.02, 0.08), steel, bevel=0.006, uv_weight=0.76)
    # Front headboard slightly proud (+4 mm taller & wider) for clean zero-Z-fight corner caps!
    b.add_box("bed_head", (-0.08, 0.0, 0.68), (0.056, 1.028, 0.314), rust, bevel=0.005, uv_weight=0.44)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"bed_w_{st}", (-0.61, side * 0.485, 0.68), (1.06, 0.052, 0.304), rust, bevel=0.006, uv_weight=0.68)
        for ri in range(4):
            rx = -1.06 + ri * 0.30
            b.add_box(f"bed_rb_{st}_{ri}", (rx, side * 0.518, 0.68), (0.036, 0.022, 0.30), steel, bevel=0.002, uv_weight=0.07)
        # Diagonal rear scrap-steel brace
        _add_angled_cyl(b, f"bed_br_{st}", (-1.09, side * 0.515, 0.57), (-0.70, side * 0.515, 0.81), 0.016, 8, steel, uv_weight=0.06)

    # Open U-shaped rear corner walls slightly proud of side walls (zero coplanar corner dots!)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        b.add_box(f"bed_rc_{st}", (-1.135, side * 0.369, 0.68), (0.056, 0.290, 0.314), rust, bevel=0.005, uv_weight=0.22)
    b.add_box("bed_rsill", (-1.135, 0.0, 0.545), (0.056, 0.48, 0.052), steel, bevel=0.004, uv_weight=0.14)

    # Salvaged bolted scrap-steel turret ring pedestal (X=-0.640, Y=0.000, top Z=0.900 m)
    # Matches SimBridgeNode.cs partKind=3 mount (aftOffset=-0.64, ty=0.90, scale=0.78 -> turret ring_base r=0.365 m).
    px, py = -0.640, 0.0
    _add_annular_ring(b, "ped_skirt", px, py, 0.530, 0.576, 0.338, 0.358, 20, ped_iron, uv_weight=0.22)
    _add_annular_ring(b, "ped_drum", px, py, 0.530, 0.854, 0.326, 0.340, 24, ped_rust, uv_weight=0.68)
    # 4 bolted structural cross-beams anchoring pedestal cleanly to bed floor & walls (strictly below well_floor Z=0.775)
    b.add_box("ped_beam_y", (px, py, 0.645), (0.104, 0.916, 0.230), ped_iron, bevel=0.005, uv_weight=0.34)
    b.add_box("ped_beam_x", (-0.610, py, 0.645), (0.996, 0.104, 0.230), ped_iron, bevel=0.005, uv_weight=0.34)
    for gi, ang_deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        gx, gy = px + ca * 0.378, py + sa * 0.378
        b.add_box(f"ped_gus_{gi}", (gx, gy, 0.6525), (0.105, 0.032, 0.245), ped_iron,
                  rot=(0.0, 0.0, ang), bevel=0.003, uv_weight=0.10)
    # Stepped bolted circular azimuth bearing collar (top seat strictly Z=0.900 m)
    _add_annular_ring(b, "ped_flange_lo", px, py, 0.854, 0.878, 0.326, 0.398, 32, ped_iron, uv_weight=0.32)
    _add_annular_ring(b, "ped_flange_hi", px, py, 0.878, 0.900, 0.326, 0.388, 32, ped_rust, uv_weight=0.34)
    # 16 proud hex mounting bolts outside r=0.365 m turret base ring (r_bolt=0.009 -> 0.368..0.386)
    for bi in range(16):
        ba = (2.0 * math.pi * bi) / 16.0
        bx = px + math.cos(ba) * 0.377
        by = py + math.sin(ba) * 0.377
        b.add_cylinder(f"ped_bolt_{bi}", (bx, by, 0.9035), 0.009, 0.009, 0.011, 6, ped_iron, uv_weight=0.02)
    # Recessed soot-dark circular gun well inside pedestal (visible through rear U-cutout when unmounted)
    _add_annular_ring(b, "well_liner", px, py, 0.785, 0.899, 0.314, 0.326, 24, ped_iron, uv_weight=0.28)
    b.add_cylinder("well_floor", (px, py, 0.785), 0.316, 0.316, 0.020, 24, gun_well, uv_weight=0.24)

    # Zero-clipping scavenger stowage in 4 bed corners (Z <= 0.830 m, clear of r=0.405 m & open rear U-cutout)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        dy_d = side * 0.350
        b.add_cylinder(f"sdrum_f_{tag}", (-0.220, dy_d, 0.675), 0.092, 0.092, 0.290, 14, siphon_drum, uv_weight=0.26)
        for rz in (0.620, 0.735):
            b.add_cylinder(f"sdrb_f_{tag}_{rz:.3f}", (-0.220, dy_d, rz), 0.096, 0.096, 0.018, 14, ped_iron, uv_weight=0.05)
        b.add_cylinder(f"sbung_f_{tag}", (-0.202, dy_d - side * 0.030, 0.824), 0.020, 0.020, 0.012, 8, ped_iron, uv_weight=0.02)
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        cy_c = side * 0.355
        b.add_box(f"sbox_r_{tag}", (-1.025, cy_c, 0.655), (0.145, 0.180, 0.250), ped_iron, bevel=0.005, uv_weight=0.24)
        b.add_box(f"sbox_lid_{tag}", (-1.025, cy_c, 0.778), (0.153, 0.188, 0.022), ped_rust, bevel=0.003, uv_weight=0.09)
        b.add_box(f"sbox_clp_{tag}", (-0.950, cy_c, 0.758), (0.012, 0.042, 0.042), ped_rust, bevel=0.001, uv_weight=0.03)

    # Flat coiled heavy tow chain on rear-right corner + unobstructed 3-rung rear ladder aft of bumper_r!
    _add_coiled_chain(b, rust, steel)
    for ly in (0.14, 0.30):
        b.add_box(f"lad_rl_{ly:.2f}", (-1.188, ly, 0.39), (0.024, 0.022, 0.30), steel, bevel=0.0, uv_weight=0.05)
    for lz in (0.28, 0.38, 0.48):
        b.add_box(f"lad_rg_{lz:.2f}", (-1.192, 0.22, lz), (0.022, 0.17, 0.020), rust, bevel=0.0, uv_weight=0.04)

    out_glb = b.finalize_and_bake(
        stem="veh_nomad_raider",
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
    build_hero_veh_nomad_raider()
