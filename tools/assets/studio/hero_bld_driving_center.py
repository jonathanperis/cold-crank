#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #19: Driving Center (`bld_driving_center`).

Matches docs/concepts/assets/bld_driving_center_turnaround.jpg 1:1 with a tight grounded
plinth (NO oversized flat square diorama board), strictly grounded at Z=0.000 and inside
±2.15 × ±2.15 m collision bounds:
  - Hollow dual-bay monolithic poured-concrete vehicle training garage (Z=0.04..1.72)
    with recessed roof deck (Z=1.66) and stepped perimeter parapet coping rim (Z=1.72..1.84)
  - Real recessed OPEN left arched bay (X=-1.24..-0.22) glowing warm amber (#F29F3D) inside
    with interior workbench, tool rack, spare barrel, folded door leaf, overhead rail & lamps
  - CLOSED right arched bay (X=+0.18..+1.22) with heavy riveted dark-steel double doors
  - Front cantilevered I-beam overhead gantry hoist (X=-0.73, Y=-1.18..-1.96) with upper tie-rod,
    lower gusset, wheeled trolley, gear drum, twin cables, pulley block, hook & draped power cable
  - Two pairs of heavy timber/steel wheel-alignment ramps + 7 grounded ribbed diesel barrels
  - Right (+X) cantilevered mullioned-glass instructor observation booth + caged steel roof ladder
  - Rear (+Y) recessed service door, twin swept vertical insulated pipes climbing over parapet,
    electrical junction box & conduit
  - Left (-X) double utility door, louver grille, 2 grounded transformer cabinets w/ conduit & barrel
  - Roof: front-left semicircular exhaust cowl, rear-left twin vent cowls, front-right vent hood,
    rear-right heavy HVAC plenum w/ 3 curved duct cowls, sculpted organic snow drifts

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_driving_center.py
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


def _make_mat(name: str, base_color, roughness: float = 0.78, metallic: float = 0.05,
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


def _tint_mat_copy(src_mat, new_name: str, mul_rgb):
    mat = src_mat.copy()
    mat.name = new_name
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bc_inp = bsdf.inputs["Base Color"]
    if bc_inp.is_linked:
        src_sock = bc_inp.links[0].from_socket
        nt.links.remove(bc_inp.links[0])
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "MULTIPLY"
        vm.inputs[1].default_value = mul_rgb
        nt.links.new(src_sock, vm.inputs[0])
        nt.links.new(vm.outputs["Vector"], bc_inp)
    else:
        r, g, bl, a = bc_inp.default_value
        bc_inp.default_value = (r * mul_rgb[0], g * mul_rgb[1], bl * mul_rgb[2], a)
    return mat


def _add_saddle_cradle(b: HeroSceneBuilder, name: str, center_pos: Vector, out_dir: Vector,
                       r_pipe: float, mat_iron, half_t: float = 0.032):
    """Oriented semicircular lower saddle cradle hugging underside of horizontal pipe along out_dir."""
    fwd = out_dir.normalized()
    up_v = Vector((0.0, 0.0, 1.0))
    side = Vector((-fwd.y, fwd.x, 0.0)).normalized()
    segs = 12
    a0, a1 = math.radians(205.0), math.radians(335.0)
    r_in = r_pipe - 0.005
    r_out = r_pipe + 0.048
    bm = bmesh.new()
    i0, i1, o0, o1 = [], [], [], []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        radial_in = side * (ca * r_in) + up_v * (sa * r_in)
        radial_out = side * (ca * r_out) + up_v * (sa * r_out)
        i0.append(bm.verts.new(center_pos - fwd * half_t + radial_in))
        i1.append(bm.verts.new(center_pos + fwd * half_t + radial_in))
        o0.append(bm.verts.new(center_pos - fwd * half_t + radial_out))
        o1.append(bm.verts.new(center_pos + fwd * half_t + radial_out))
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


def _add_step_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward_dir, depth: float,
                         peak_h: float, phase: float, mat_snow, n_len: int = 8, n_prof: int = 5):
    v0 = Vector(p0)
    v1 = Vector(p1)
    out = Vector(outward_dir).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.85) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.004 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
        ]
        for j in range(2, n_prof - 1):
            s = (j - 1) / float(n_prof - 2)
            pts.append(
                bp + out * (depth * env * s)
                + up * (peak_h * env * ((1.0 - s) ** 1.15) * (1.0 + 0.14 * math.sin(math.pi * s)))
            )
        pts.append(bp + out * (depth * env) - up * 0.002)
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(n_len - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_prof):
            jn = (j + 1) % n_prof
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.40)


def _add_buttress(b: HeroSceneBuilder, name: str, base_center, out_dir, width: float,
                  bot_len: float, top_len: float, height: float, mat_conc, uv_w: float = 0.36):
    c = Vector(base_center)
    o = Vector(out_dir).normalized()
    side = Vector((-o.y, o.x, 0.0)).normalized()
    hw = width * 0.5
    pts_2d = [(0.0, 0.0), (bot_len, 0.0), (top_len, height), (0.0, height)]
    bm = bmesh.new()
    vl = [bm.verts.new(c - side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    vr = [bm.verts.new(c + side * hw + o * d + Vector((0, 0, z))) for d, z in pts_2d]
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.006, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=uv_w)


def _add_segmental_arch_spandrels(b: HeroSceneBuilder, prefix: str, cx: float, y_face: float,
                                  depth: float, half_w: float, z_spring: float, z_top: float,
                                  arch_rise: float, mat_conc, mat_trim, n_seg: int = 12):
    """Segmental arch masonry spandrels (left/right corners) plus riveted steel arch trim ring."""
    # Parabolic/circular segmental arch curve from (-half_w, z_spring) to (+half_w, z_spring) peaking at z_spring+arch_rise
    z_apex = z_spring + arch_rise
    R = (half_w * half_w + arch_rise * arch_rise) / (2.0 * arch_rise)
    zc = z_apex - R
    y0 = y_face - depth * 0.5
    y1 = y_face + depth * 0.5

    # Build arch points left -> right
    pts = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        x = -half_w + 2.0 * half_w * t
        dz = math.sqrt(max(0.0, R * R - x * x))
        pts.append((cx + x, zc + dz))

    # Single unified manifold arch spandrel bmesh (zero internal slice faces -> zero zebra stripes!)
    bm_sp = bmesh.new()
    vf_bot = [bm_sp.verts.new((x_i, y0, z_i)) for x_i, z_i in pts]
    vf_top = [bm_sp.verts.new((x_i, y0, z_top)) for x_i, _ in pts]
    vb_bot = [bm_sp.verts.new((x_i, y1, z_i)) for x_i, z_i in pts]
    vb_top = [bm_sp.verts.new((x_i, y1, z_top)) for x_i, _ in pts]
    for i in range(n_seg):
        bm_sp.faces.new((vf_bot[i], vf_bot[i + 1], vf_top[i + 1], vf_top[i]))
        bm_sp.faces.new((vb_bot[i + 1], vb_bot[i], vb_top[i], vb_top[i + 1]))
        bm_sp.faces.new((vf_bot[i + 1], vf_bot[i], vb_bot[i], vb_bot[i + 1]))
        bm_sp.faces.new((vf_top[i], vf_top[i + 1], vb_top[i + 1], vb_top[i]))
    bm_sp.faces.new((vf_bot[0], vf_top[0], vb_top[0], vb_bot[0]))
    bm_sp.faces.new((vf_top[n_seg], vf_bot[n_seg], vb_bot[n_seg], vb_top[n_seg]))
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    b._finish_bm(f"{prefix}_sp", bm_sp, mat_conc, smooth_angle_deg=24.0, uv_weight=0.48)

    # Single unified manifold riveted steel arch trim band (zero internal slice faces!)
    y_tf = y_face - depth * 0.5 - 0.020
    y_tb = y_face - depth * 0.5 + 0.024
    trim_h = 0.044
    bm_tr = bmesh.new()
    tf_bot = [bm_tr.verts.new((x_i, y_tf, z_i - 0.008)) for x_i, z_i in pts]
    tf_top = [bm_tr.verts.new((x_i, y_tf, z_i + trim_h)) for x_i, z_i in pts]
    tb_bot = [bm_tr.verts.new((x_i, y_tb, z_i - 0.008)) for x_i, z_i in pts]
    tb_top = [bm_tr.verts.new((x_i, y_tb, z_i + trim_h)) for x_i, z_i in pts]
    for i in range(n_seg):
        bm_tr.faces.new((tf_bot[i], tf_bot[i + 1], tf_top[i + 1], tf_top[i]))
        bm_tr.faces.new((tb_bot[i + 1], tb_bot[i], tb_top[i], tb_top[i + 1]))
        bm_tr.faces.new((tf_bot[i + 1], tf_bot[i], tb_bot[i], tb_bot[i + 1]))
        bm_tr.faces.new((tf_top[i], tf_top[i + 1], tb_top[i + 1], tb_top[i]))
    bm_tr.faces.new((tf_bot[0], tf_top[0], tb_top[0], tb_bot[0]))
    bm_tr.faces.new((tf_top[n_seg], tf_bot[n_seg], tb_bot[n_seg], tb_top[n_seg]))
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    b._finish_bm(f"{prefix}_tr", bm_tr, mat_trim, smooth_angle_deg=24.0, uv_weight=0.18)


def _add_barrel(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float,
                mat_body, mat_hoop, r: float = 0.088, h: float = 0.260):
    b.add_cylinder(f"{name}_body", (cx, cy, z0 + h * 0.5), r, r, h, 14, mat_body, bevel=0.003, uv_weight=0.14)
    for hz in (z0 + 0.012, z0 + h * 0.34, z0 + h * 0.66, z0 + h - 0.012):
        b.add_cylinder(f"{name}_hp_{hz:.2f}", (cx, cy, hz), r + 0.006, r + 0.006, 0.016, 14, mat_hoop, bevel=0.0, uv_weight=0.03)


def _add_alignment_ramp(b: HeroSceneBuilder, name: str, cx: float, y_back: float, y_front: float,
                        width: float, h_back: float, mat_wood, mat_iron):
    """Heavy timber/steel vehicle wheel-alignment ramp resting flush on Z=0.000."""
    hw = width * 0.5
    # End wedges + sloped deck plank
    bm = bmesh.new()
    pts_yz = [
        (y_front, 0.0),
        (y_back, 0.0),
        (y_back, h_back),
        (y_back - 0.14, h_back),
        (y_front + 0.02, 0.018),
        (y_front, 0.012),
    ]
    vl = [bm.verts.new((cx - hw, py, pz)) for py, pz in pts_yz]
    vr = [bm.verts.new((cx + hw, py, pz)) for py, pz in pts_yz]
    n = len(pts_yz)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_wood, smooth_angle_deg=24.0, uv_weight=0.22)
    # Raised outer steel curb lip along both ramp edges
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"{name}_rail_{tag}", (cx + sx * (hw + 0.012), 0.5 * (y_back + y_front), h_back * 0.52),
                  (0.020, (y_back - y_front) * 0.94, 0.022), mat_iron, rot=(0.08, 0.0, 0.0), bevel=0.0, uv_weight=0.04)


def _add_curved_cowl(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float,
                     width: float, depth: float, height: float, axis: str, mat_steel, mat_iron):
    """Semicircular ribbed steel exhaust cowl / ventilator hood seated cleanly on roof deck."""
    segs = 10
    bm = bmesh.new()
    hw = width * 0.5
    hd = depth * 0.5
    r_arch = hd if axis == "X" else hw
    # Extrude arch profile along axis
    rings = []
    for side_s in (-1.0, 1.0):
        ring = []
        for k in range(segs + 1):
            ang = math.pi * (k / float(segs))
            if axis == "X":
                ring.append(bm.verts.new((cx + side_s * hw, cy + math.cos(ang) * r_arch, z0 + math.sin(ang) * height)))
            else:
                ring.append(bm.verts.new((cx + math.cos(ang) * r_arch, cy + side_s * hd, z0 + math.sin(ang) * height)))
        rings.append(ring)
    for k in range(segs):
        bm.faces.new((rings[0][k], rings[0][k + 1], rings[1][k + 1], rings[1][k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[1])
    bm.faces.new((rings[0][0], rings[1][0], rings[1][-1], rings[0][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_steel, smooth_angle_deg=42.0, uv_weight=0.38)
    # Base collar flange
    b.add_box(f"{name}_base", (cx, cy, z0 + 0.018), (width + 0.04, depth + 0.04, 0.036), mat_iron, bevel=0.0, uv_weight=0.08)


def _add_louver_x(b: HeroSceneBuilder, name: str, wx: float, cy: float, cz: float, sx: float,
                  w: float, h: float, mat_iron, mat_dark, n_slats: int = 5):
    b.add_box(f"{name}_fr", (wx + sx * 0.018, cy, cz), (0.036, w + 0.04, h + 0.04), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_bg", (wx + sx * 0.008, cy, cz), (0.016, w, h), mat_dark, bevel=0.0, uv_weight=0.05)
    for si in range(n_slats):
        sz = cz - h * 0.42 + h * 0.84 * (si / float(max(1, n_slats - 1)))
        b.add_box(f"{name}_sl_{si}", (wx + sx * 0.026, cy, sz), (0.024, w - 0.02, 0.014), mat_iron,
                  rot=(0.0, sx * 0.42, 0.0), bevel=0.0, uv_weight=0.02)


def _add_hook(b: HeroSceneBuilder, cx: float, cy: float, z_top: float, mat_iron):
    """Forged curved crane hook suspended beneath the pulley block."""
    pts = [
        (cx, cy, z_top),
        (cx, cy, z_top - 0.045),
        (cx, cy - 0.038, z_top - 0.072),
        (cx, cy - 0.042, z_top - 0.112),
        (cx, cy - 0.006, z_top - 0.132),
        (cx, cy + 0.034, z_top - 0.112),
        (cx, cy + 0.040, z_top - 0.078),
    ]
    for i in range(len(pts) - 1):
        r0 = 0.018 - i * 0.0014
        r1 = 0.018 - (i + 1) * 0.0014
        b.add_cyl_between(f"crane_hk_{i}", pts[i], pts[i + 1], r0, max(0.008, r1), 6, mat_iron, uv_weight=0.02)


def build_hero_driving_center():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_driving_center_v2_")
    mats = create_bunker_materials(tmp_dir)

    mats["bay_glow"] = _make_mat(
        "Mat_Drive_Bay_Glow", (0.98, 0.64, 0.22), roughness=0.38, metallic=0.0,
        emit_color=(1.0, 0.56, 0.14), emit_strength=2.2,
    )
    mats["booth_glass"] = _make_mat(
        "Mat_Drive_Booth_Glass", (0.34, 0.38, 0.42), roughness=0.40, metallic=0.18,
        emit_color=(0.90, 0.58, 0.22), emit_strength=0.32,
    )
    mats["lamp_warm"] = _make_mat(
        "Mat_Drive_Lamp_Warm", (1.0, 0.72, 0.30), roughness=0.22, metallic=0.0,
        emit_color=(1.0, 0.58, 0.14), emit_strength=3.0,
    )
    mats["timber"] = _make_mat("Mat_Drive_Timber", (0.30, 0.22, 0.14), roughness=0.88, metallic=0.02)
    mats["dark_recess"] = _make_mat("Mat_Drive_Dark", (0.04, 0.045, 0.05), roughness=0.92, metallic=0.05)
    soot_bore = _make_mat("Mat_Drive_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)

    b = HeroSceneBuilder("bld_driving_center")
    conc = mats["concrete"]
    steel = mats["steel"]
    iron = mats["iron"]
    pipe = mats["pipe"]
    snow = mats["snow"]
    mats["conc_match"] = _tint_mat_copy(conc, "Mat_Drive_Conc_Match", (3.65, 3.28, 2.70))
    mats["conc_base_match"] = _tint_mat_copy(conc, "Mat_Drive_ConcBase_Match", (3.65, 3.28, 2.70))
    mats["iron_match"] = _tint_mat_copy(iron, "Mat_Drive_Iron_Match", (1.02, 1.02, 1.00))
    mats["socket_steel"] = _tint_mat_copy(pipe, "Mat_Drive_Socket_Steel", (1.10, 1.18, 1.25))

    # =====================================================================
    # 1. TIGHT STEPPED CONCRETE PLINTH (split cleanly around open left bay!)
    # =====================================================================
    # Main side/rear/front-right plinth collar (Z=0.00..0.11, top 0.11; bay floor flush Z=0.00..0.048)
    b.add_box("plinth_bay_fl", (-0.73, -0.10, 0.024), (1.04, 2.18, 0.048), mats["dark_recess"], bevel=0.0, uv_weight=1.4)
    b.add_box("plinth_right", (0.69, 0.0, 0.055), (1.82, 2.48, 0.110), conc, bevel=0.006, uv_weight=2.1)
    b.add_box("plinth_left", (-1.42, 0.0, 0.055), (0.36, 2.48, 0.110), conc, bevel=0.006, uv_weight=1.2)
    b.add_box("plinth_rear_mid", (-0.73, 1.09, 0.055), (1.02, 0.30, 0.110), conc, bevel=0.006, uv_weight=0.7)

    # =====================================================================
    # 2. HOLLOW DUAL-BAY GARAGE HALL (X=-1.52..+1.52, Y=-1.18..+1.18, Z=0.04..1.72)
    #    Wall tops stop at Z=1.640 beneath recessed roof_deck (Z=1.640..1.660) to eliminate Z-fighting!
    # =====================================================================
    # Full-width back wall (Y=+0.94..+1.18, Z=0.04..1.64)
    b.add_box("hall_back", (0.0, 1.06, 0.840), (3.04, 0.24, 1.600), conc, bevel=0.008, uv_weight=3.8)
    # Right solid hall (X=-0.22..+1.52, Y=-1.18..+0.94, Z=0.04..1.64)
    b.add_box("hall_right", (0.65, -0.12, 0.840), (1.74, 2.12, 1.600), conc, bevel=0.008, uv_weight=4.6)
    # Left solid wall (X=-1.52..-1.24, Y=-1.18..+0.94, Z=0.04..1.64)
    b.add_box("hall_left", (-1.38, -0.12, 0.840), (0.28, 2.12, 1.600), conc, bevel=0.008, uv_weight=2.2)
    # Front/roof header above open left bay (X=-1.24..-0.22, Y=-1.18..+0.94, Z=1.38..1.64)
    b.add_box("hall_hdr_open", (-0.73, -0.12, 1.510), (1.02, 2.12, 0.260), conc, bevel=0.006, uv_weight=1.8)

    # Recessed concrete roof deck (Z=1.642..1.662 — proudly separated from walls at 1.640!)
    b.add_box("roof_deck", (0.0, 0.0, 1.652), (2.82, 2.14, 0.020), conc, bevel=0.0, uv_weight=3.2)
    # Perimeter upper fascia + stepped parapet coping rim (Z=1.56..1.84, hollow 4-sided rim!)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_box(f"fascia_{tag}", (0.0, sy * 1.15, 1.640), (3.10, 0.14, 0.160), conc, bevel=0.006, uv_weight=1.1)
        b.add_box(f"parapet_{tag}", (0.0, sy * 1.13, 1.780), (3.08, 0.13, 0.120), conc, bevel=0.005, uv_weight=0.95)
        b.add_box(f"par_cap_{tag}", (0.0, sy * 1.13, 1.844), (3.12, 0.15, 0.024), iron, bevel=0.0, uv_weight=0.35)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"fascia_{tag}", (sx * 1.49, 0.0, 1.642), (0.14, 2.16, 0.156), conc, bevel=0.006, uv_weight=0.90)
        b.add_box(f"parapet_{tag}", (sx * 1.47, 0.0, 1.778), (0.13, 2.14, 0.116), conc, bevel=0.005, uv_weight=0.78)
        b.add_box(f"par_cap_{tag}", (sx * 1.47, 0.0, 1.842), (0.15, 2.16, 0.024), iron, bevel=0.0, uv_weight=0.30)

    # =====================================================================
    # 3. OPEN LEFT BAY (X=-1.24..-0.22): SEGMENTAL ARCH & WARM INTERIOR
    # =====================================================================
    _add_segmental_arch_spandrels(b, "bay_L", -0.73, -1.08, 0.20, 0.51, 1.04, 1.38, 0.28, conc, iron, n_seg=12)
    # Interior warm backlit recess wall & overhead workshop lights
    b.add_box("bay_back_warm", (-0.73, 0.918, 0.68), (0.94, 0.024, 1.08), mats["bay_glow"], bevel=0.0, uv_weight=0.85)
    b.add_box("bay_side_warm_L", (-1.224, 0.06, 0.72), (0.024, 1.36, 0.92), mats["bay_glow"], bevel=0.0, uv_weight=0.58)
    b.add_box("bay_side_warm_R", (-0.236, 0.06, 0.72), (0.024, 1.36, 0.92), mats["bay_glow"], bevel=0.0, uv_weight=0.58)
    # Folded dark-steel door leaf tucked along inner left side
    b.add_box("bay_fold_door", (-1.18, -0.78, 0.58), (0.055, 0.56, 1.04), steel, bevel=0.003, uv_weight=0.25)
    # Interior workbench (-X), tool rack & spare barrel (+X), overhead steel rail & twin amber lamps
    b.add_box("bay_bench_top", (-1.06, 0.28, 0.44), (0.28, 0.90, 0.036), mats["timber"], bevel=0.0, uv_weight=0.18)
    for lx in (-1.16, -0.96):
        for ly in (-0.12, 0.68):
            b.add_box(f"bay_bl_{lx:.2f}_{ly:.2f}", (lx, ly, 0.24), (0.03, 0.03, 0.38), iron, bevel=0.0, uv_weight=0.02)
    b.add_box("bay_tool_rack", (-0.31, 0.38, 0.58), (0.14, 0.68, 0.96), steel, bevel=0.003, uv_weight=0.22)
    _add_barrel(b, "bay_in_barrel", -0.39, -0.44, 0.048, steel, iron, r=0.084, h=0.25)
    # Interior overhead crane rail beam & warm workshop lamps
    b.add_box("bay_in_rail", (-0.73, -0.06, 1.30), (0.12, 1.96, 0.08), iron, bevel=0.0, uv_weight=0.20)
    for ly in (-0.52, 0.32):
        b.add_box(f"bay_lamp_sh_{ly:.2f}", (-0.73, ly, 1.24), (0.22, 0.14, 0.036), iron, bevel=0.0, uv_weight=0.04)
        b.add_box(f"bay_lamp_gl_{ly:.2f}", (-0.73, ly, 1.212), (0.18, 0.10, 0.022), mats["lamp_warm"], bevel=0.0, uv_weight=0.04)

    # =====================================================================
    # 4. CLOSED RIGHT BAY (X=+0.18..+1.22): ARCHED RIVETED DOUBLE DOORS
    # =====================================================================
    _add_segmental_arch_spandrels(b, "bay_R", 0.70, -1.21, 0.12, 0.52, 1.04, 1.42, 0.28, conc, iron, n_seg=12)
    b.add_box("bay_R_jL", (0.17, -1.196, 0.59), (0.045, 0.064, 0.96), iron, bevel=0.0, uv_weight=0.08)
    b.add_box("bay_R_jR", (1.23, -1.196, 0.59), (0.045, 0.064, 0.96), iron, bevel=0.0, uv_weight=0.08)
    # Recessed double-leaf steel door backing inside arch (seated cleanly on plinth Z=0.110)
    b.add_box("bay_R_door", (0.70, -1.192, 0.73), (1.02, 0.032, 1.24), steel, bevel=0.0, uv_weight=0.92)
    # Vertical astragal seam & v-ribs proud of horizontal ribs (-1.225 vs -1.218) — zero Z-fighting!
    b.add_box("bay_R_seam", (0.70, -1.216, 0.73), (0.028, 0.018, 1.24), iron, bevel=0.0, uv_weight=0.05)
    for hz in (0.28, 0.58, 0.88, 1.12):
        b.add_box(f"bay_R_rib_{hz:.2f}", (0.70, -1.210, hz), (1.00, 0.016, 0.034), iron, bevel=0.0, uv_weight=0.06)
    for vx in (0.38, 1.02):
        b.add_box(f"bay_R_vrib_{vx:.2f}", (vx, -1.216, 0.69), (0.026, 0.018, 1.16), iron, bevel=0.0, uv_weight=0.05)
    for hx in (0.21, 1.19):
        for hz in (0.32, 0.92):
            b.add_box(f"bay_R_hng_{hx:.2f}_{hz:.2f}", (hx, -1.222, hz), (0.075, 0.022, 0.046), iron, bevel=0.0, uv_weight=0.02)
    for hx in (0.64, 0.76):
        b.add_box(f"bay_R_hdl_{hx:.2f}", (hx, -1.228, 0.56), (0.018, 0.022, 0.12), iron, bevel=0.0, uv_weight=0.02)

    # =====================================================================
    # 5. BATTERED BUTTRESSES & PILASTERS (all 4 elevations)
    # =====================================================================
    for px in (-1.42, -0.02, 1.42):
        _add_buttress(b, f"but_F_{px:+.2f}", (px, -1.18, 0.04), (0, -1, 0), 0.18, 0.22, 0.05, 1.54, conc, uv_w=0.28)
    for py in (-1.08, 1.08):
        _add_buttress(b, f"but_R_{py:+.2f}", (1.52, py, 0.04), (1, 0, 0), 0.18, 0.20, 0.05, 1.54, conc, uv_w=0.26)
    # Stub pilaster under right observation booth stopping cleanly at Z=0.62
    _add_buttress(b, "but_R_stub", (1.52, -0.44, 0.04), (1, 0, 0), 0.18, 0.16, 0.08, 0.58, conc, uv_w=0.14)
    for px in (-1.42, -0.44, 0.48, 1.42):
        _add_buttress(b, f"but_B_{px:+.2f}", (px, 1.18, 0.04), (0, 1, 0), 0.18, 0.22, 0.05, 1.54, conc, uv_w=0.28)
    for py in (-1.08, 0.04, 1.08):
        _add_buttress(b, f"but_L_{py:+.2f}", (-1.52, py, 0.04), (-1, 0, 0), 0.18, 0.20, 0.05, 1.54, conc, uv_w=0.26)

    # =====================================================================
    # 6. FRONT CANTILEVERED I-BEAM OVERHEAD GANTRY HOIST (X=-0.73, Y=-1.18..-1.96)
    # =====================================================================
    b.add_box("crane_anchor", (-0.73, -1.21, 1.46), (0.34, 0.06, 0.28), iron, bevel=0.0, uv_weight=0.12)
    # I-beam web + top/bottom flanges
    b.add_box("crane_web", (-0.73, -1.58, 1.44), (0.048, 0.78, 0.10), iron, bevel=0.0, uv_weight=0.14)
    b.add_box("crane_fl_t", (-0.73, -1.58, 1.495), (0.12, 0.78, 0.022), steel, bevel=0.0, uv_weight=0.14)
    b.add_box("crane_fl_b", (-0.73, -1.58, 1.385), (0.12, 0.78, 0.022), steel, bevel=0.0, uv_weight=0.14)
    b.add_box("crane_stop", (-0.73, -1.965, 1.44), (0.13, 0.024, 0.13), iron, bevel=0.0, uv_weight=0.04)
    # Upper diagonal tie-rod strut & lower gusset brace
    b.add_cyl_between("crane_tie_L", (-0.77, -1.20, 1.66), (-0.77, -1.86, 1.50), 0.014, 0.014, 6, iron, uv_weight=0.04)
    b.add_cyl_between("crane_tie_R", (-0.69, -1.20, 1.66), (-0.69, -1.86, 1.50), 0.014, 0.014, 6, iron, uv_weight=0.04)
    b.add_cyl_between("crane_gusset", (-0.73, -1.20, 1.28), (-0.73, -1.48, 1.39), 0.024, 0.020, 6, iron, uv_weight=0.05)
    # Wheeled trolley, gear drum, twin cables, pulley block & forged curved steel hook
    b.add_box("crane_trolley", (-0.73, -1.78, 1.36), (0.16, 0.16, 0.09), steel, bevel=0.004, uv_weight=0.08)
    b.add_cylinder("crane_drum", (-0.73, -1.78, 1.31), 0.048, 0.048, 0.14, 12, iron, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.05)
    for tx in (-0.76, -0.70):
        b.add_cyl_between(f"crane_cab_{tx:.2f}", (tx, -1.78, 1.29), (tx, -1.78, 1.07), 0.008, 0.008, 5, iron, uv_weight=0.02)
    b.add_box("crane_pulley", (-0.73, -1.78, 1.05), (0.09, 0.10, 0.09), steel, bevel=0.003, uv_weight=0.04)
    _add_hook(b, -0.73, -1.78, 1.01, iron)
    # 3-loop draped power cable festoon beneath I-beam
    for li in range(3):
        y0 = -1.24 - li * 0.17
        ym = y0 - 0.085
        y1 = y0 - 0.17
        b.add_cyl_between(f"crane_fest_a_{li}", (-0.67, y0, 1.37), (-0.67, ym, 1.28), 0.009, 0.009, 5, iron, uv_weight=0.01)
        b.add_cyl_between(f"crane_fest_b_{li}", (-0.67, ym, 1.28), (-0.67, y1, 1.37), 0.009, 0.009, 5, iron, uv_weight=0.01)

    # =====================================================================
    # 7. FRONT ALIGNMENT RAMPS & 7 GROUNDED RIBBED DIESEL BARRELS
    # =====================================================================
    for rx, rname in ((-1.02, "ramp_L1"), (-0.44, "ramp_L2"), (0.42, "ramp_R1"), (0.98, "ramp_R2")):
        _add_alignment_ramp(b, rname, rx, -1.26, -1.86, 0.16, 0.078, mats["timber"], iron)

    barrel_coords = [
        ("bar_fl", -1.56, -1.36),
        ("bar_fc1", -0.08, -1.36),
        ("bar_fc2", 0.10, -1.44),
        ("bar_fr1", 1.42, -1.38),
        ("bar_fr2", 1.62, -1.36),
        ("bar_fr3", 1.46, -1.56),
        ("bar_fr4", 1.65, -1.55),
        ("bar_l_spare", -1.72, -0.82),
    ]
    for bname, bx, by in barrel_coords:
        _add_barrel(b, bname, bx, by, 0.0, steel, iron)

    # =====================================================================
    # 8. RIGHT (+X) CANTILEVERED OBSERVATION BOOTH & CAGED ROOF LADDER
    # =====================================================================
    bx0, bx1 = 1.52, 1.94
    by0, by1 = -0.96, 0.08
    bcx, bcy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    bw, bd = bx1 - bx0, by1 - by0
    # 3 angled steel corbel brackets (Z=0.56..0.78)
    for ky in (-0.82, -0.44, -0.06):
        bm = bmesh.new()
        pts_xz = [(bx0, 0.54), (bx0 + 0.04, 0.54), (bx1 - 0.02, 0.78), (bx0, 0.78)]
        vl = [bm.verts.new((px, ky - 0.036, pz)) for px, pz in pts_xz]
        vr = [bm.verts.new((px, ky + 0.036, pz)) for px, pz in pts_xz]
        for i in range(4):
            inext = (i + 1) % 4
            bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
        bm.faces.new(list(reversed(vl)))
        bm.faces.new(vr)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._finish_bm(f"booth_corb_{ky:.2f}", bm, iron, smooth_angle_deg=24.0, uv_weight=0.08)

    # Lower riveted dark-steel apron (Z=0.78..1.04)
    b.add_box("booth_apron", (bcx, bcy, 0.91), (bw, bd, 0.26), steel, bevel=0.005, uv_weight=0.68)
    b.add_box("booth_sill", (bcx + 0.01, bcy, 1.048), (bw + 0.04, bd + 0.04, 0.026), iron, bevel=0.0, uv_weight=0.16)
    # Wraparound mullioned glazing (Z=1.06..1.48)
    b.add_box("booth_core_gl", (bcx, bcy, 1.27), (bw - 0.04, bd - 0.04, 0.42), mats["booth_glass"], bevel=0.0, uv_weight=0.82)
    for mi in range(6):
        my = by0 + bd * (mi / 5.0)
        b.add_box(f"booth_mx_{mi}", (bx1 - 0.008, my, 1.27), (0.028, 0.024, 0.43), iron, bevel=0.0, uv_weight=0.03)
    for sy_tag, my in (("F", by0), ("B", by1)):
        for mi in range(3):
            mx = bx0 + bw * (mi / 2.0)
            b.add_box(f"booth_my_{sy_tag}_{mi}", (mx, my, 1.27), (0.024, 0.028, 0.43), iron, bevel=0.0, uv_weight=0.03)
    for hz in (1.20, 1.35):
        b.add_box(f"booth_hmx_{hz:.2f}", (bx1 - 0.008, bcy, hz), (0.024, bd, 0.018), iron, bevel=0.0, uv_weight=0.03)
        b.add_box(f"booth_hmf_{hz:.2f}", (bcx, by0, hz), (bw, 0.024, 0.018), iron, bevel=0.0, uv_weight=0.03)
        b.add_box(f"booth_hmb_{hz:.2f}", (bcx, by1, hz), (bw, 0.024, 0.018), iron, bevel=0.0, uv_weight=0.03)
    # Sloped shed roof (Z=1.50..1.58, tilted slightly downward toward +X)
    b.add_box("booth_roof", (bcx + 0.02, bcy, 1.535), (bw + 0.08, bd + 0.08, 0.056), steel, rot=(0.0, 0.09, 0.0), bevel=0.004, uv_weight=0.45)

    # Caged steel roof access ladder (X=+1.56, Y=+0.46, Z=0.04..1.84) + parapet grab hoops
    ly_lad = 0.46
    for tag, dy in (("L", -0.14), ("R", 0.14)):
        b.add_cyl_between(f"lad_rail_{tag}", (1.58, ly_lad + dy, 0.04), (1.58, ly_lad + dy, 2.00), 0.014, 0.014, 6, iron, uv_weight=0.05)
        b.add_cyl_between(f"lad_grab_t_{tag}", (1.58, ly_lad + dy, 2.00), (1.44, ly_lad + dy, 2.04), 0.014, 0.014, 6, iron, uv_weight=0.02)
        b.add_cyl_between(f"lad_grab_b_{tag}", (1.44, ly_lad + dy, 2.04), (1.44, ly_lad + dy, 1.84), 0.014, 0.014, 6, iron, uv_weight=0.02)
    for ri in range(10):
        rz = 0.22 + ri * 0.17
        b.add_cyl_between(f"lad_rung_{ri}", (1.58, ly_lad - 0.14, rz), (1.58, ly_lad + 0.14, rz), 0.009, 0.009, 5, iron, uv_weight=0.01)
    for hz in (0.96, 1.21, 1.46, 1.72):
        pts = [(1.58, ly_lad - 0.16, hz)]
        for k in range(1, 6):
            ang = math.pi * (k / 6.0)
            pts.append((1.58 + math.sin(ang) * 0.22, ly_lad - math.cos(ang) * 0.19, hz))
        pts.append((1.58, ly_lad + 0.16, hz))
        for k in range(len(pts) - 1):
            b.add_cyl_between(f"lad_hoop_{hz:.2f}_{k}", pts[k], pts[k + 1], 0.009, 0.009, 5, iron, uv_weight=0.01)
    for ang_deg in (45, 90, 135):
        ang = math.radians(ang_deg)
        hx = 1.58 + math.sin(ang) * 0.22
        hy = ly_lad - math.cos(ang) * 0.19
        b.add_cyl_between(f"lad_str_{ang_deg}", (hx, hy, 0.96), (hx, hy, 1.72), 0.008, 0.008, 5, iron, uv_weight=0.01)

    # =====================================================================
    # 9. REAR (+Y) PIPE SOCKET BULKHEAD (Godot -Z), TWIN SWEPT PIPES & JUNCTION BOX
    # =====================================================================
    b.add_box("man_housing_B", (0.010, 1.2025, 0.925), (0.700, 0.125, 0.570), mats["conc_match"], bevel=0.007, uv_weight=1.9)
    b.add_box("man_cap_B", (0.010, 1.2125, 1.231), (0.720, 0.145, 0.042), mats["conc_match"], bevel=0.005, uv_weight=0.65)
    b.add_box("man_base_B", (0.010, 1.244, 0.3275), (0.700, 0.208, 0.655), mats["conc_base_match"], bevel=0.006, uv_weight=1.4)
    b.add_box("man_plate_B", (0.0, 1.276, 0.880), (0.480, 0.032, 0.480), mats["iron_match"], bevel=0.004, uv_weight=0.90)
    bm_mb = bmesh.new()
    bolt_rot_x = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for bx, bz in ((-0.185, -0.185), (0.0, -0.185), (0.185, -0.185), (-0.185, 0.0), (0.185, 0.0), (-0.185, 0.185), (0.0, 0.185), (0.185, 0.185)):
        bmesh.ops.create_cone(
            bm_mb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.020, matrix=Matrix.Translation((bx, 1.295, 0.880 + bz)) @ bolt_rot_x,
        )
    b._finish_bm("man_plate_bolts_B", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    _add_saddle_cradle(b, "man_saddle_B", Vector((0.0, 1.318, 0.880)), Vector((0.0, 1.0, 0.0)), 0.205, mats["iron_match"], half_t=0.024)
    b.add_box("man_splate_B", (0.0, 1.318, 0.660), (0.340, 0.056, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.38)
    b.add_standard_pipe_socket(
        "pipe_socket_B", Vector((0.0, 1.120, 0.880)), Vector((0.0, 1.0, 0.0)), 0.270,
        mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
    )
    b.add_cylinder(
        "bore_plug_B", (0.0, 1.362, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
        rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.45,
    )
    # Twin swept insulated vertical pipes climbing over rear parapet onto roof deck
    for pi, px in enumerate((-0.74, -0.58)):
        b.add_swept_pipe(
            f"b_pipe_{pi}",
            [(px, 1.24, 0.12), (px, 1.24, 1.92), (px, 0.90, 1.92), (px, 0.90, 1.66)],
            radius=0.044, segs=10, mat=pipe, flange_mat=iron, bend_radius=0.08, flanges=True, uv_weight=0.34,
        )
    # Electrical junction box + horizontal conduit
    b.add_box("b_jbox", (0.94, 1.22, 0.56), (0.32, 0.10, 0.36), iron, bevel=0.004, uv_weight=0.12)
    b.add_swept_pipe(
        "b_cond",
        [(0.34, 1.21, 0.56), (0.78, 1.21, 0.56)],
        radius=0.020, segs=6, mat=pipe, flange_mat=iron, bend_radius=0.04, flanges=False, uv_weight=0.06,
    )

    # =====================================================================
    # 10. LEFT (-X) UTILITY DOOR, LOUVER, 2 TRANSFORMER CABINETS & PIPE SOCKET
    # =====================================================================
    b.add_box("l_door_fr", (-1.535, 0.58, 0.42), (0.05, 0.68, 0.72), iron, bevel=0.0, uv_weight=0.18)
    b.add_box("l_door_lf", (-1.556, 0.58, 0.41), (0.024, 0.60, 0.66), steel, bevel=0.003, uv_weight=0.28)
    b.add_box("l_door_sm", (-1.570, 0.58, 0.41), (0.016, 0.020, 0.66), iron, bevel=0.0, uv_weight=0.02)
    _add_louver_x(b, "l_louver", -1.522, 0.58, 1.24, -1.0, 0.46, 0.24, iron, mats["dark_recess"], n_slats=5)
    # Pair of grounded electrical transformer/switchgear cabinets (clear of plinth X=-1.60!)
    for ci, cy in enumerate((-0.54, -0.24)):
        b.add_box(f"l_tx_{ci}", (-1.71, cy, 0.23), (0.18, 0.22, 0.46), steel, bevel=0.004, uv_weight=0.20)
        b.add_box(f"l_tx_cap_{ci}", (-1.71, cy, 0.472), (0.20, 0.24, 0.026), iron, bevel=0.0, uv_weight=0.06)
        turn_z = 0.60 if ci == 1 else 0.96
        b.add_swept_pipe(
            f"l_tx_pipe_{ci}",
            [(-1.71, cy, 0.48), (-1.71, cy, turn_z), (-1.52, cy, turn_z)],
            radius=0.022, segs=8, mat=pipe, flange_mat=iron, bend_radius=0.05, flanges=False, uv_weight=0.08,
        )
    # -X socket bulkhead integrated cleanly between l_tx_1 (-0.13) and l_door_fr (+0.24)
    b.add_box("man_housing_L", (-1.570, -0.015, 0.925), (0.180, 0.490, 0.570), mats["conc_match"], bevel=0.007, uv_weight=1.7)
    b.add_box("man_cap_L", (-1.578, -0.015, 1.231), (0.200, 0.510, 0.042), mats["conc_match"], bevel=0.005, uv_weight=0.60)
    b.add_box("man_base_L", (-1.615, 0.0, 0.3275), (0.270, 0.240, 0.655), mats["conc_base_match"], bevel=0.006, uv_weight=1.0)
    b.add_box("man_plate_L", (-1.666, 0.0, 0.880), (0.032, 0.440, 0.440), mats["iron_match"], bevel=0.004, uv_weight=0.85)
    bm_ml = bmesh.new()
    bolt_rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for by, bz in ((-0.170, -0.170), (0.0, -0.170), (0.170, -0.170), (-0.170, 0.0), (0.170, 0.0), (-0.170, 0.170), (0.0, 0.170), (0.170, 0.170)):
        bmesh.ops.create_cone(
            bm_ml, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
            depth=0.020, matrix=Matrix.Translation((-1.685, by, 0.880 + bz)) @ bolt_rot_y,
        )
    b._finish_bm("man_plate_bolts_L", bm_ml, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
    _add_saddle_cradle(b, "man_saddle_L", Vector((-1.712, 0.0, 0.880)), Vector((-1.0, 0.0, 0.0)), 0.205, mats["iron_match"], half_t=0.032)
    b.add_box("man_splate_L", (-1.712, 0.0, 0.660), (0.072, 0.240, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.35)
    b.add_standard_pipe_socket(
        "pipe_socket_L", Vector((-1.530, 0.0, 0.880)), Vector((-1.0, 0.0, 0.0)), 0.270,
        mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
    )
    b.add_cylinder(
        "bore_plug_L", (-1.772, 0.0, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
        rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
    )

    # =====================================================================
    # 11. ROOF MECHANICALS (seated flush on Z=1.660)
    # =====================================================================
    _add_curved_cowl(b, "rf_fl_cowl", -0.92, -0.52, 1.660, 0.34, 0.44, 0.24, "X", steel, iron)
    _add_curved_cowl(b, "rf_bl_cowl_L", -1.06, 0.50, 1.660, 0.24, 0.40, 0.22, "X", steel, iron)
    _add_curved_cowl(b, "rf_bl_cowl_R", -0.76, 0.50, 1.660, 0.24, 0.40, 0.22, "X", steel, iron)
    b.add_box("rf_fr_hood", (0.76, -0.48, 1.75), (0.36, 0.32, 0.18), steel, bevel=0.005, uv_weight=0.24)
    b.add_box("rf_fr_cap", (0.76, -0.48, 1.852), (0.40, 0.36, 0.026), iron, bevel=0.0, uv_weight=0.10)
    # Rear-right heavy square HVAC plenum + 3 curved duct cowls
    b.add_box("rf_hvac_box", (0.76, 0.46, 1.79), (0.52, 0.46, 0.26), steel, bevel=0.006, uv_weight=0.45)
    b.add_box("rf_hvac_cap", (0.76, 0.46, 1.930), (0.56, 0.50, 0.024), iron, bevel=0.0, uv_weight=0.18)
    _add_curved_cowl(b, "rf_hvac_d1", 0.38, 0.46, 1.660, 0.22, 0.24, 0.19, "Y", steel, iron)
    _add_curved_cowl(b, "rf_hvac_d2", 0.76, 0.80, 1.660, 0.24, 0.22, 0.19, "X", steel, iron)
    _add_curved_cowl(b, "rf_hvac_d3", 1.12, 0.46, 1.660, 0.20, 0.24, 0.18, "Y", steel, iron)

    # =====================================================================
    # 12. SCULPTED ORGANIC SNOW DRIFTS (clear of ramps, barrels & doors!)
    # =====================================================================
    _add_step_snow_drift(b, "snow_pl_B1", (-1.56, 1.242, 0.002), (-0.88, 1.242, 0.002), (0, 1, 0), 0.16, 0.056, 0.5, snow, 6, 5)
    _add_step_snow_drift(b, "snow_pl_B2", (0.58, 1.242, 0.002), (1.56, 1.242, 0.002), (0, 1, 0), 0.16, 0.056, 1.3, snow, 7, 5)
    _add_step_snow_drift(b, "snow_pl_L", (-1.602, 0.94, 0.002), (-1.602, 1.22, 0.002), (-1, 0, 0), 0.14, 0.050, 2.0, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_R1", (1.602, -1.16, 0.002), (1.602, 0.26, 0.002), (1, 0, 0), 0.15, 0.054, 1.0, snow, 7, 5)
    _add_step_snow_drift(b, "snow_pl_R2", (1.602, 0.68, 0.002), (1.602, 1.22, 0.002), (1, 0, 0), 0.14, 0.050, 2.4, snow, 5, 5)
    # 4 inner-parapet roof corner drifts (Z=1.662)
    _add_step_snow_drift(b, "snow_rf_FL", (-1.38, -1.04, 1.662), (-0.34, -1.04, 1.662), (0, 1, 0), 0.18, 0.036, 0.4, snow, 6, 5)
    _add_step_snow_drift(b, "snow_rf_FR", (0.34, -1.04, 1.662), (1.38, -1.04, 1.662), (0, 1, 0), 0.18, 0.036, 1.5, snow, 6, 5)
    _add_step_snow_drift(b, "snow_rf_BL", (-1.38, 1.04, 1.662), (-0.28, 1.04, 1.662), (0, -1, 0), 0.16, 0.036, 2.1, snow, 6, 5)
    _add_step_snow_drift(b, "snow_rf_BR", (0.34, 1.04, 1.662), (1.38, 1.04, 1.662), (0, -1, 0), 0.16, 0.036, 0.9, snow, 6, 5)
    # Thin snow crease along observation booth roof
    _add_step_snow_drift(b, "snow_booth", (1.535, -0.94, 1.584), (1.535, 0.06, 1.584), (1, 0, 0), 0.14, 0.024, 1.8, snow, 6, 5)

    out_glb = b.finalize_and_bake(
        stem="bld_driving_center",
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
    build_hero_driving_center()
