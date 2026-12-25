#!/usr/bin/env python3
"""Studio Hero v4 Organic Human Rebuild — Asset #41: Soldier (`cit_soldier`).

Matches #38 `cit_worker`, #39 `cit_engineer`, #40 `cit_driver` v4 organic human standard,
and docs/assets/cit_soldier/01_concept_alone.jpg + 03_turnaround_angles.jpg:
  - Smooth sloping shoulders nested seamlessly into double-breasted olive wool greatcoat (hem Z=0.272 m)
  - NO detached shoulder balls or boxy lapels; surface-hugging lofted V-lapels + curved epaulettes
  - Anatomical 28x12 clean-shaven human head (+3 deg yaw), folded olive wool neck gaiter over chin,
    and pitched (-3.5 deg) sloped gunmetal Stahlhelm w/ arched brow visor, flared skirt & chinstrap
  - Contoured soft-edged khaki field rucksack hugging back cleanly, top rolled bedroll, cinch straps
    (+5 mm proud — zero Z-fight), flush oval canteen w/ hugging strap, 4 flapped ammo/hip pouches
  - Diagonal bolt-action rifle (muzzle Z >= 0.296, flat-ribbon catenary sling Z >= 0.278) gripped
    solidly by organic bent sleeves + sculpted curved gripping gloves (NO icosphere fists)
  - Tall combat boots (z_top=0.170) & naturally bloused winter trousers (Z=0.000 grounded)
  - Strictly non-emissive (has_emit=False), matte wool/canvas/leather/steel ORM (mat_cls=0.0), <= 9,000 tris.

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_cit_soldier.py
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


def _add_contour_ribbon(b: HeroSceneBuilder, name: str, pts_hw_ht, mat,
                        use_normal_y: bool = True, smooth_deg: float = 55.0,
                        uv_weight: float = 0.12):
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


def _add_flapped_pouch(b: HeroSceneBuilder, tag: str, pos, size, yaw: float, mat_body):
    """Beveled pouch with overhanging top flap facing strictly outward (local -Y -> (sin yaw, -cos yaw))."""
    px, py, pz = pos
    w, d, h = size
    b.add_box(f"pouch_{tag}", (px, py, pz), (w, d, h), mat_body,
              rot=(0.0, 0.0, yaw), bevel=0.0045, uv_weight=0.12)
    ox = math.sin(yaw) * 0.0024
    oy = -math.cos(yaw) * 0.0024
    b.add_box(f"pflap_{tag}", (px + ox, py + oy, pz + h * 0.29), (w + 0.004, d + 0.004, h * 0.36),
              mat_body, rot=(0.0, 0.0, yaw), bevel=0.003, uv_weight=0.07)


def _add_contoured_greatcoat_lapels(b: HeroSceneBuilder, mat_coat):
    """Surface-hugging lofted wide double-breasted wool V-lapels + curved shoulder epaulettes."""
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
        # Flat contoured epaulette strap lying smoothly along sloping shoulder (no vertical blade!)
        b.add_box(f"coat_epau_{st}", (side * 0.095, 0.004, 0.602), (0.044, 0.022, 0.008), mat_coat,
                  rot=(0.0, side * 0.56, 0.0), bevel=0.0025, uv_weight=0.05)


def _add_pitched_stahlhelm(b: HeroSceneBuilder, mat_steel, mat_strap,
                           yaw_deg: float = 3.0, pitch_deg: float = -3.5):
    """Sloped gunmetal steel Stahlhelm w/ arched visor, flared ear/nape skirt & chinstrap."""
    pivot = Vector((0.0, -0.008, 0.722))
    xform = (
        Matrix.Translation(pivot)
        @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(pitch_deg), 4, "X")
        @ Matrix.Translation(-pivot)
    )

    def _xf(rings):
        return [[tuple(xform @ Vector(p)) for p in r] for r in rings]

    cx, cy = 0.0, -0.006
    segs = 26

    def _skirt_ring(z_base: float, rx: float, ry: float, dip_back: float, flare_back: float,
                    visor_push: float = 0.0, dip_side: float = 0.0):
        pts = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            back_w = max(0.0, sa) ** 1.4
            side_w = (abs(ca) ** 1.6) * max(0.0, 1.0 - max(0.0, -sa * 0.7))
            front_w = max(0.0, -sa) ** 1.5
            flare = 1.0 + flare_back * (back_w + 0.45 * side_w)
            px = ca * rx * flare
            py = cy + sa * ry * flare - visor_push * front_w
            pz = z_base - dip_back * back_w - dip_side * side_w
            pts.append((cx + px, py, pz))
        return pts

    rings = [
        _skirt_ring(0.712, 0.068, 0.075, dip_back=0.024, flare_back=0.145, visor_push=0.014, dip_side=0.018),
        _skirt_ring(0.722, 0.065, 0.072, dip_back=0.017, flare_back=0.095, visor_push=0.010, dip_side=0.012),
        _skirt_ring(0.735, 0.061, 0.069, dip_back=0.006, flare_back=0.025, visor_push=0.003, dip_side=0.003),
        make_superellipse_ring(cx, cy + 0.002, 0.749, 0.058, 0.066, segs, power=0.98),
        make_superellipse_ring(cx, cy + 0.003, 0.763, 0.050, 0.058, segs, power=0.98),
        make_superellipse_ring(cx, cy + 0.004, 0.774, 0.036, 0.042, segs, power=0.98),
        make_superellipse_ring(cx, cy + 0.004, 0.781, 0.016, 0.019, segs, power=0.98),
    ]
    add_loft_rings(b, "hlm_shell", _xf(rings), mat_steel, smooth_deg=76.0, uv_weight=0.76)

    # Thin dark leather chinstrap hugging neatly from inside helmet side skirts under neck gaiter
    chin_pts = []
    for i in range(9):
        t = (i / 8.0) * 2.0 - 1.0
        px = t * 0.056
        py = cy - 0.010 - 0.042 * (1.0 - t * t)
        pz = 0.680 - 0.028 * (1.0 - t * t)
        chin_pts.append((px, py, pz, 0.0042, 0.0042))
    chin_xf = [(*tuple(xform @ Vector((p[0], p[1], p[2]))), p[3], p[4]) for p in chin_pts]
    add_organic_limb_tube(b, "hlm_chin", chin_xf, 8, mat_strap, fold_amp=0.0, smooth_deg=65.0, uv_weight=0.05)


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


def _add_rifle_and_sling(b: HeroSceneBuilder, mat_wood, mat_steel, mat_leather):
    """Diagonal bolt-action rifle (muzzle Z>=0.296) & flat-ribbon catenary sling (Z>=0.278)."""
    p_butt = Vector((-0.245, -0.095, 0.428))
    p_muz = Vector((0.265, -0.174, 0.298))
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

    # Contoured walnut buttstock, buttplate, grip wrist, forend & upper handguard
    _add_oriented_box(b, "rfl_butt", _rpt(0.11, 0.0, -0.008), (0.125, 0.024, 0.048), basis, mat_wood, bevel=0.005, uv_weight=0.14)
    _add_oriented_box(b, "rfl_bplt", _rpt(0.00, 0.0, -0.010), (0.012, 0.026, 0.052), basis, mat_steel, bevel=0.002, uv_weight=0.03)
    _add_oriented_box(b, "rfl_wrst", _rpt(0.28, 0.0, -0.006), (0.088, 0.021, 0.028), basis, mat_wood, bevel=0.005, uv_weight=0.08)
    _add_oriented_box(b, "rfl_fore", _rpt(0.57, 0.0, -0.004), (0.235, 0.023, 0.029), basis, mat_wood, bevel=0.0045, uv_weight=0.18)
    _add_oriented_box(b, "rfl_hgrd", _rpt(0.56, 0.0, 0.012), (0.155, 0.020, 0.014), basis, mat_wood, bevel=0.003, uv_weight=0.09)
    for bt in (0.61, 0.77):
        _add_oriented_box(b, f"rfl_bnd_{bt:.2f}", _rpt(bt, 0.0, 0.002), (0.016, 0.027, 0.034), basis, mat_steel, bevel=0.002, uv_weight=0.03)

    # Receiver, rear sight block, trigger guard, bolt handle knob, tapered barrel, front sight & rod
    _add_oriented_box(b, "rfl_recv", _rpt(0.39, 0.0, 0.010), (0.088, 0.022, 0.024), basis, mat_steel, bevel=0.003, uv_weight=0.07)
    _add_oriented_box(b, "rfl_rsgt", _rpt(0.49, 0.0, 0.021), (0.026, 0.013, 0.011), basis, mat_steel, bevel=0.0015, uv_weight=0.02)
    _add_oriented_box(b, "rfl_trig", _rpt(0.35, 0.0, -0.022), (0.044, 0.010, 0.018), basis, mat_steel, bevel=0.002, uv_weight=0.02)
    _add_oriented_cyl(b, "rfl_bolt", _rpt(0.37, 0.016, 0.008), 0.0052, 0.0052, 0.026, 8,
                      basis @ Matrix.Rotation(math.pi * 0.5, 3, "Z"), mat_steel, uv_weight=0.02)
    _add_oriented_cyl(b, "rfl_brl", _rpt(0.73, 0.0, 0.012), 0.0092, 0.0072, total_l * 0.54, 12, basis, mat_steel, uv_weight=0.14)
    _add_oriented_box(b, "rfl_fsgt", _rpt(0.955, 0.0, 0.024), (0.010, 0.008, 0.016), basis, mat_steel, bevel=0.001, uv_weight=0.01)
    _add_oriented_cyl(b, "rfl_rod", _rpt(0.86, 0.0, -0.001), 0.0038, 0.0038, total_l * 0.22, 8, basis, mat_steel, uv_weight=0.04)

    # Smooth flat-ribbon catenary brown leather sling (stays Z >= 0.278 strictly above leg split!)
    s0 = _rpt(0.14, 0.0, -0.026)
    s1 = _rpt(0.76, 0.0, -0.014)
    stations = []
    n_st = 11
    for i in range(n_st):
        f = i / float(n_st - 1)
        p = s0.lerp(s1, f)
        sag = 0.070 * (4.0 * f * (1.0 - f))
        pz = max(0.278, p.z - sag)
        stations.append((p.x, p.y - 0.004 * (4.0 * f * (1.0 - f)), pz, 0.0042, 0.0085))
    add_organic_limb_tube(b, "rfl_sling", stations, 8, mat_leather, fold_amp=0.0, smooth_deg=65.0, uv_weight=0.12)
    return _rpt(0.29, 0.0, -0.006), _rpt(0.61, 0.0, -0.010)


def _add_rucksack_bedroll_canteen(b: HeroSceneBuilder, mat_canvas, mat_roll, mat_leather, mat_canteen):
    """Soft-contoured khaki rucksack hugging back cleanly, bedroll, proud cinch straps & flush canteen."""
    # Lofted rounded canvas rucksack hugging curved jacket back (Y=0.070..0.166, Z=0.436..0.588)
    pack_rings = [
        make_superellipse_ring(0.0, 0.118, 0.436, 0.068, 0.046, 18, power=0.68),
        make_superellipse_ring(0.0, 0.120, 0.468, 0.074, 0.048, 18, power=0.66, back_push=0.004),
        make_superellipse_ring(0.0, 0.120, 0.514, 0.076, 0.049, 18, power=0.66, back_push=0.005),
        make_superellipse_ring(0.0, 0.118, 0.558, 0.074, 0.047, 18, power=0.68),
        make_superellipse_ring(0.0, 0.114, 0.588, 0.068, 0.042, 18, power=0.72),
    ]
    add_loft_rings(b, "pck_body", pack_rings, mat_canvas, smooth_deg=74.0, uv_weight=0.48)

    # Overhanging curved canvas top flap (Y=0.082..0.174, Z=0.528..0.590)
    flap_rings = [
        make_superellipse_ring(0.0, 0.128, 0.528, 0.077, 0.046, 18, power=0.65, back_push=0.004),
        make_superellipse_ring(0.0, 0.128, 0.562, 0.077, 0.047, 18, power=0.65, back_push=0.004),
        make_superellipse_ring(0.0, 0.124, 0.590, 0.072, 0.044, 18, power=0.68),
    ]
    add_loft_rings(b, "pck_flap", flap_rings, mat_canvas, smooth_deg=74.0, uv_weight=0.20)

    # Rolled khaki wool blanket bedroll across top of pack
    b.add_cylinder("pck_roll", (0.0, 0.128, 0.596), 0.029, 0.029, 0.178, 16, mat_roll,
                   rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.26)

    # Twin vertical leather cinch straps proudly clearing flap (+5 mm Y offset) + curved bedroll wraps
    for sx in (-0.048, 0.048):
        b.add_box(f"pck_str_b_{sx:.3f}", (sx, 0.176, 0.514), (0.013, 0.008, 0.148), mat_leather,
                  bevel=0.002, uv_weight=0.06)
        roll_arc = []
        for ai in range(9):
            ang = math.radians(-115.0 + ai * (230.0 / 8.0))  # back(+Y) over top(+Z) to front(-Y)
            py = 0.128 + math.sin(ang) * 0.0315
            pz = 0.596 + math.cos(ang) * 0.0315
            roll_arc.append((sx, py, pz, 0.0065, 0.004))
        add_organic_limb_tube(b, f"pck_str_t_{sx:.3f}", roll_arc, 8, mat_leather,
                              fold_amp=0.0, smooth_deg=60.0, uv_weight=0.04)

    # Rounded oval field canteen seated flush into rear pack (zero daylight gap in SIDE!)
    bm_c = bmesh.new()
    bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=1.0)
    bmesh.ops.scale(bm_c, vec=(0.036, 0.023, 0.044), verts=bm_c.verts)
    bmesh.ops.transform(bm_c, matrix=Matrix.Translation((0.0, 0.168, 0.486)), verts=bm_c.verts)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    b._finish_bm("pck_cntn", bm_c, mat_canteen, smooth_angle_deg=76.0, uv_weight=0.18)
    b.add_cylinder("pck_cap", (0.0, 0.168, 0.532), 0.011, 0.011, 0.018, 10, mat_leather, uv_weight=0.03)
    _add_contour_ribbon(b, "pck_cstr", [
        (0.0, 0.164, 0.440, 0.006, 0.004),
        (0.0, 0.186, 0.456, 0.006, 0.004),
        (0.0, 0.193, 0.486, 0.006, 0.004),
        (0.0, 0.186, 0.514, 0.006, 0.004),
        (0.0, 0.164, 0.526, 0.006, 0.004),
    ], mat_leather, use_normal_y=True, uv_weight=0.03)


def _add_gripping_glove(b: HeroSceneBuilder, tag: str, wrist: Vector, grip: Vector, side_sign: float, mat_glove):
    """Flared wool/leather gauntlet cuff + sculpted curved palm & curled fingers wrapping rifle."""
    dir_wg = grip - wrist
    u_fw = dir_wg.normalized()
    u_up = Vector((0.0, 0.0, 1.0))
    u_rt = u_fw.cross(u_up).normalized()
    u_up = u_rt.cross(u_fw).normalized()

    # Flared cuff nesting cleanly around tapered sleeve wrist end
    p_c0 = wrist - u_fw * 0.016
    p_c1 = wrist + u_fw * 0.006
    p_c2 = wrist + u_fw * 0.022
    cuff_stations = [
        (p_c0.x, p_c0.y, p_c0.z, 0.032, 0.033),
        (p_c1.x, p_c1.y, p_c1.z, 0.031, 0.031),
        (p_c2.x, p_c2.y, p_c2.z, 0.024, 0.025),
    ]
    add_organic_limb_tube(b, f"glv_cuf_{tag}", cuff_stations, 14, mat_glove,
                          fold_amp=0.02, fold_freq=4, smooth_deg=72.0, uv_weight=0.22)

    # Curved gripping palm & curled 4-finger wrap hugging snugly around rifle stock/forend
    g0 = grip - u_fw * 0.016 + u_up * 0.005
    g1 = grip + u_up * 0.002 - u_rt * (side_sign * 0.004)
    g2 = grip + u_fw * 0.016 - u_up * 0.009
    g3 = grip + u_fw * 0.008 - u_up * 0.015 + u_rt * (side_sign * 0.010)
    palm_stations = [
        (g0.x, g0.y, g0.z, 0.018, 0.022),
        (g1.x, g1.y, g1.z, 0.019, 0.024),
        (g2.x, g2.y, g2.z, 0.016, 0.021),
        (g3.x, g3.y, g3.z, 0.011, 0.015),
    ]
    add_organic_limb_tube(b, f"glv_plm_{tag}", palm_stations, 12, mat_glove,
                          fold_amp=0.02, fold_freq=4, smooth_deg=72.0, uv_weight=0.20)

    # Tucked thumb resting along top-side of stock/receiver
    t0 = g0 + u_rt * (side_sign * 0.012) + u_up * 0.008
    t1 = grip + u_rt * (side_sign * 0.014) + u_up * 0.016
    t2 = grip + u_fw * 0.018 + u_rt * (side_sign * 0.010) + u_up * 0.014
    add_organic_limb_tube(b, f"glv_thb_{tag}", [
        (t0.x, t0.y, t0.z, 0.010, 0.010),
        (t1.x, t1.y, t1.z, 0.009, 0.009),
        (t2.x, t2.y, t2.z, 0.007, 0.007),
    ], 10, mat_glove, fold_amp=0.0, smooth_deg=70.0, uv_weight=0.08)


def _add_organic_bent_arm(b: HeroSceneBuilder, tag: str, shoulder_root, deltoid, elbow, wrist, grip,
                          side_sign: float, mat_coat, mat_glove, fold_phase: float):
    """Organic bent sleeve rooted smoothly INSIDE sloping torso shoulder (no sharp crease or wing!)."""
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
    _add_gripping_glove(b, tag, w, grip, side_sign, mat_glove)


def build_hero_cit_soldier(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_cit_soldier_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    mat_coat = make_cit_mat("Mat_CS_Coat", (0.155, 0.168, 0.125), roughness=0.90, metallic=0.01)
    mat_pants = make_cit_mat("Mat_CS_Pants", (0.125, 0.132, 0.105), roughness=0.90, metallic=0.01)
    mat_leather = make_cit_mat("Mat_CS_Leather", (0.135, 0.082, 0.050), roughness=0.78, metallic=0.04)
    mat_boot = make_cit_mat("Mat_CS_Boot", (0.095, 0.082, 0.072), roughness=0.82, metallic=0.03)
    mat_sole = make_cit_mat("Mat_CS_Sole", (0.042, 0.040, 0.038), roughness=0.92, metallic=0.02)
    mat_canvas = make_cit_mat("Mat_CS_Canvas", (0.215, 0.202, 0.152), roughness=0.94, metallic=0.00)
    mat_roll = make_cit_mat("Mat_CS_Bedroll", (0.255, 0.240, 0.185), roughness=0.94, metallic=0.00)
    mat_canteen = make_cit_mat("Mat_CS_Canteen", (0.165, 0.168, 0.140), roughness=0.88, metallic=0.08)
    mat_steel = make_cit_mat("Mat_CS_Steel", (0.130, 0.142, 0.150), roughness=0.62, metallic=0.45)
    mat_wood = make_cit_mat("Mat_CS_Wood", (0.185, 0.095, 0.052), roughness=0.74, metallic=0.02)
    mat_gaiter = make_cit_mat("Mat_CS_Gaiter", (0.145, 0.156, 0.118), roughness=0.94, metallic=0.00)
    mat_glove = make_cit_mat("Mat_CS_Glove", (0.135, 0.132, 0.108), roughness=0.90, metallic=0.01)
    mat_skin = make_cit_mat("Mat_CS_Skin", (0.360, 0.248, 0.198), roughness=0.76, metallic=0.00)
    mat_brass = make_cit_mat("Mat_CS_Brass", (0.380, 0.285, 0.125), roughness=0.46, metallic=0.50)

    b = HeroSceneBuilder("StudioHero_cit_soldier")

    # 1. Grounded tall combat winter boots (z_top=0.170) & naturally bloused trousers (Z=0.156..0.310)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        add_human_boot(b, st, side * 0.065, side, mat_boot, mat_sole, z_top=0.170)
        leg_stations = [
            (side * 0.063,  0.006, 0.156, 0.041, 0.045),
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

    # 2. Draped olive-drab double-breasted wool greatcoat (hem strictly Z=0.272 m > 0.268 shader split!)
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

    # Flush lower front placket crease below belt + upturned storm collar + lofted V-lapels + 6 buttons
    b.add_box("coat_plk_lo", (-0.004, -0.080, 0.340), (0.032, 0.006, 0.116), mat_coat,
              rot=(0.06, 0.0, 0.0), bevel=0.002, uv_weight=0.10)
    collar_rings = [
        make_superellipse_ring(0.0, 0.004, 0.578, 0.082, 0.072, 22, power=0.92),
        make_superellipse_ring(0.0, 0.004, 0.608, 0.080, 0.070, 22, power=0.92),
        make_superellipse_ring(0.0, 0.004, 0.628, 0.066, 0.060, 22, power=0.95),
    ]
    add_loft_rings(b, "coat_collar", collar_rings, mat_coat, smooth_deg=74.0, uv_weight=0.50)
    _add_contoured_greatcoat_lapels(b, mat_coat)
    for bx in (-0.026, 0.026):
        for bz, by in ((0.460, -0.094), (0.495, -0.101), (0.530, -0.103)):
            b.add_cylinder(f"coat_btn_{bx:.3f}_{bz:.3f}", (bx, by, bz), 0.0062, 0.0062, 0.006, 8, mat_sole,
                           rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.02)

    # 3. Combat webbing, hollow brass buckle, 4 flapped pouches & contoured harness straps
    belt_rings = [
        make_superellipse_ring(0.0, 0.000, 0.405, 0.104, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.422, 0.103, 0.086, 22, power=0.88),
        make_superellipse_ring(0.0, 0.000, 0.440, 0.104, 0.086, 22, power=0.88),
    ]
    add_loft_rings(b, "belt_strap", belt_rings, mat_leather, smooth_deg=60.0, uv_weight=0.52)
    _add_framed_buckle(b, mat_brass)
    for side in (-1.0, 1.0):
        st = "L" if side > 0 else "R"
        # Front triple-cell leather cartridge pouches (outward yaw: atan2(side*0.066, 0.088))
        _add_flapped_pouch(b, f"f_{st}", (side * 0.066, -0.088, 0.422), (0.048, 0.030, 0.052),
                           side * 0.28, mat_leather)
        # Rear khaki canvas hip pouches flanking lower back below rucksack (outward toward +Y)
        _add_flapped_pouch(b, f"b_{st}", (side * 0.068, 0.086, 0.376), (0.052, 0.040, 0.062),
                           side * 2.75, mat_canvas)
        _add_contour_ribbon(b, f"hrn_vf_{st}", [
            (side * 0.070, -0.072, 0.436, 0.010, 0.0055),
            (side * 0.074, -0.084, 0.478, 0.010, 0.0055),
            (side * 0.076, -0.091, 0.520, 0.010, 0.0055),
            (side * 0.074, -0.082, 0.562, 0.010, 0.0055),
            (side * 0.069, -0.052, 0.594, 0.010, 0.0055),
        ], mat_leather, use_normal_y=True, uv_weight=0.10)
        b.add_box(f"hrn_bkl_{st}", (side * 0.076, -0.094, 0.515), (0.024, 0.009, 0.016), mat_brass,
                  bevel=0.0018, uv_weight=0.025)
        _add_contour_ribbon(b, f"hrn_top_{st}", [
            (side * 0.069, -0.050, 0.596, 0.010, 0.0055),
            (side * 0.068,  0.004, 0.604, 0.010, 0.0055),
            (side * 0.066,  0.058, 0.586, 0.010, 0.0055),
        ], mat_leather, use_normal_y=False, uv_weight=0.07)

    _add_contour_ribbon(b, "hrn_diag", [
        (-0.060, -0.088, 0.570, 0.0095, 0.005),
        (-0.030, -0.099, 0.534, 0.0095, 0.005),
        ( 0.004, -0.100, 0.496, 0.0095, 0.005),
        ( 0.038, -0.096, 0.462, 0.0095, 0.005),
        ( 0.068, -0.084, 0.436, 0.0095, 0.005),
    ], mat_leather, use_normal_y=True, uv_weight=0.10)
    b.add_box("hrn_diag_bkl", (0.016, -0.103, 0.483), (0.021, 0.009, 0.015), mat_brass,
              rot=(0.0, 0.72, 0.0), bevel=0.0015, uv_weight=0.02)

    # 4. Diagonal bolt-action rifle, flat-ribbon sling & organic bent combat arms w/ sculpted grips
    grip_r, grip_l = _add_rifle_and_sling(b, mat_wood, mat_steel, mat_leather)
    _add_organic_bent_arm(
        b, "R",
        shoulder_root=((-0.072, 0.002, 0.562), (-0.100, 0.003, 0.556)),
        deltoid=(-0.124, 0.004, 0.532),
        elbow=(-0.146, 0.006, 0.474),
        wrist=(-0.106, -0.092, 0.402),
        grip=grip_r, side_sign=-1.0, mat_coat=mat_coat, mat_glove=mat_glove, fold_phase=1.35,
    )
    _add_organic_bent_arm(
        b, "L",
        shoulder_root=((0.072, 0.002, 0.562), (0.100, 0.003, 0.556)),
        deltoid=(0.124, 0.004, 0.532),
        elbow=(0.146, -0.004, 0.474),
        wrist=(0.088, -0.116, 0.360),
        grip=grip_l, side_sign=1.0, mat_coat=mat_coat, mat_glove=mat_glove, fold_phase=0.35,
    )

    # 5. Contoured canvas rucksack, bedroll, cinch straps & flush rear canteen
    _add_rucksack_bedroll_canteen(b, mat_canvas, mat_roll, mat_leather, mat_canteen)

    # 6. Anatomical head (+3 deg yaw), folded olive wool neck gaiter & pitched Stahlhelm (-3.5 deg)
    add_human_head(b, "head", z_neck=0.620, z_crown=0.742, mat_skin=mat_skin, mat_hair=mat_leather,
                   bearded=False, cy=-0.008, yaw_deg=3.0)
    gaiter_rings = [
        make_superellipse_ring(0.0, -0.006, 0.586, 0.058, 0.058, 20, power=0.95, fold_amp=0.032, fold_freq=7),
        make_superellipse_ring(0.0, -0.008, 0.614, 0.059, 0.062, 20, power=0.95, front_push=0.009, fold_amp=0.035, fold_freq=8, fold_phase=0.5),
        make_superellipse_ring(0.0, -0.009, 0.638, 0.057, 0.061, 20, power=0.95, front_push=0.009, fold_amp=0.028, fold_freq=7, fold_phase=1.1),
        make_superellipse_ring(0.0, -0.009, 0.658, 0.052, 0.059, 20, power=0.95, front_push=0.008, fold_amp=0.015, fold_freq=6),
    ]
    add_loft_rings(b, "neck_gaiter", gaiter_rings, mat_gaiter, smooth_deg=76.0, uv_weight=0.44)
    _add_pitched_stahlhelm(b, mat_steel, mat_leather, yaw_deg=3.0, pitch_deg=-3.5)

    out_glb = b.finalize_and_bake(
        stem="cit_soldier",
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
    build_hero_cit_soldier()
