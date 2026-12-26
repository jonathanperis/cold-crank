#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #17: Radio/Radar Tower (`bld_radar`).

Matches docs/concepts/assets/bld_radar_turnaround.jpg 1:1:
  - Stepped octagonal poured-concrete plinth (flat faces aligned to ±X/±Y via 22.5° offset)
  - Battered octagonal concrete watchtower shaft (Z=0.22..2.34) with 8 sloped corner buttress ribs
  - Lower narrow vertical dark embrasure slits & 8 upper horizontal observation ribbon slits
    (warm amber on front-left 225°, front-right 315°, and back-right 45°; rest cold dark slate)
  - Front (-Y) projecting armored blast-door vestibule with 3 steps, recessed riveted bulkhead
    door & central spoked circular locking wheel
  - Right (+X) rectangular concrete diesel generator annex with front/back louver grilles,
    outer service door, conduit pipe & tall cylindrical flanged steel exhaust stack w/ soot bore
  - Cantilevered octagonal steel observation catwalk with 8 diagonal knee-brace gussets & railing
  - Upper octagonal riveted dark-steel penthouse crowned by recessed concrete cap & parapet
  - Roof-mounted circular azimuth turntable, twin A-frame elevation yoke, rear counterweight
    transmitter box & circular open-lattice parabolic radar dish (5 concentric rings, 16 radial
    parabolic ribs, 3-legged tripod feedhorn pointing front-upward at 16° elevation)
  - Sculpted organic snow drifts tucked along plinths (clear of front steps), vestibule roof,
    generator annex parapet, and upper penthouse parapet rim

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_radar.py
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


def _add_oct_prism(b: HeroSceneBuilder, name: str, z0: float, z1: float, r_bot: float, r_top: float,
                   mat, bevel: float = 0.008, uv_w: float = 1.8):
    """8-sided frustum rotated 22.5° so flat faces align strictly to ±X, ±Y, and ±45°."""
    bm = bmesh.new()
    bot = []
    top = []
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        bot.append(bm.verts.new((ca * r_bot, sa * r_bot, z0)))
        top.append(bm.verts.new((ca * r_top, sa * r_top, z1)))
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_w)


def _add_oct_ring(b: HeroSceneBuilder, name: str, z0: float, z1: float,
                  r_in_b: float, r_out_b: float, r_in_t: float, r_out_t: float,
                  mat, uv_w: float = 1.4):
    """Hollow 8-sided ring (catwalk deck, parapet rim) rotated 22.5°."""
    bm = bmesh.new()
    vi_b, vo_b, vi_t, vo_t = [], [], [], []
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        vi_b.append(bm.verts.new((ca * r_in_b, sa * r_in_b, z0)))
        vo_b.append(bm.verts.new((ca * r_out_b, sa * r_out_b, z0)))
        vi_t.append(bm.verts.new((ca * r_in_t, sa * r_in_t, z1)))
        vo_t.append(bm.verts.new((ca * r_out_t, sa * r_out_t, z1)))
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((vo_b[k], vo_b[kn], vo_t[kn], vo_t[k]))
        bm.faces.new((vi_t[k], vi_t[kn], vi_b[kn], vi_b[k]))
        bm.faces.new((vi_t[k], vo_t[k], vo_t[kn], vi_t[kn]))
        bm.faces.new((vo_b[k], vi_b[k], vi_b[kn], vo_b[kn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_w)


def _add_oct_buttress(b: HeroSceneBuilder, name: str, ang_deg: float, r_in_bot: float, r_in_top: float,
                      ext_bot: float, ext_top: float, width: float, z0: float, z1: float, mat, uv_w: float = 0.52):
    ang = math.radians(ang_deg)
    out = Vector((math.cos(ang), math.sin(ang), 0.0))
    side = Vector((-out.y, out.x, 0.0))
    hw = width * 0.5
    pts = [
        (r_in_bot, z0),
        (r_in_bot + ext_bot, z0),
        (r_in_top + ext_top, z1),
        (r_in_top, z1),
    ]
    bm = bmesh.new()
    vl = [bm.verts.new(out * r - side * hw + Vector((0, 0, z))) for r, z in pts]
    vr = [bm.verts.new(out * r + side * hw + Vector((0, 0, z))) for r, z in pts]
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat, smooth_angle_deg=30.0, uv_weight=uv_w)


def _add_oriented_box(b: HeroSceneBuilder, name: str, center: Vector, u_axis: Vector, v_axis: Vector, w_axis: Vector,
                      sx: float, sy: float, sz: float, mat, bevel: float = 0.0, uv_w: float = 0.14):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    rot_m = Matrix((
        (u_axis.x * sx, v_axis.x * sy, w_axis.x * sz, center.x),
        (u_axis.y * sx, v_axis.y * sy, w_axis.y * sz, center.y),
        (u_axis.z * sx, v_axis.z * sy, w_axis.z * sz, center.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat, smooth_angle_deg=26.0, uv_weight=uv_w)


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
                       r_pipe: float, mat_iron, half_t: float = 0.048):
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.38)


def _add_hollow_cyl(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float, z1: float,
                    r_out: float, r_in: float, segs: int, mat_out, mat_in, uv_out: float = 0.52, uv_in: float = 0.18):
    # Outer shell
    bm = bmesh.new()
    ob, ot, ib, it = [], [], [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        ob.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z0)))
        ot.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z1)))
        ib.append(bm.verts.new((cx + ca * (r_in + 0.004), cy + sa * (r_in + 0.004), z0)))
        it.append(bm.verts.new((cx + ca * (r_in + 0.004), cy + sa * (r_in + 0.004), z1)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
        bm.faces.new((ot[k], ot[kn], it[kn], it[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_out, smooth_angle_deg=48.0, uv_weight=uv_out)

    # Soot-black hollow inner bore inset 4mm clear of outer lip
    b_in = bmesh.new()
    vb, vt = [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        vb.append(b_in.verts.new((cx + ca * r_in, cy + sa * r_in, z0 + 0.04)))
        vt.append(b_in.verts.new((cx + ca * r_in, cy + sa * r_in, z1 - 0.008)))
    for k in range(segs):
        kn = (k + 1) % segs
        b_in.faces.new((vt[k], vt[kn], vb[kn], vb[k]))
    b_in.faces.new(vb)
    bmesh.ops.recalc_face_normals(b_in, faces=b_in.faces)
    b._finish_bm(f"{name}_bore", b_in, mat_in, smooth_angle_deg=48.0, uv_weight=uv_in)


def _add_tube_loop(b: HeroSceneBuilder, name: str, pts_3d, radius: float, segs: int, mat, uv_w: float = 0.08):
    """Closed smooth cylindrical ring through pts_3d (for concentric parabolic dish rings)."""
    n = len(pts_3d)
    bm = bmesh.new()
    rings = []
    for i in range(n):
        p_prev = pts_3d[(i - 1) % n]
        p_curr = pts_3d[i]
        p_next = pts_3d[(i + 1) % n]
        tang = (p_next - p_prev).normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.85 else Vector((1.0, 0.0, 0.0))
        u = tang.cross(up_ref).normalized()
        v = tang.cross(u).normalized()
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(p_curr + (u * math.cos(a) + v * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(n):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r1[s], r1[sn], r0[sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=55.0, uv_weight=uv_w)


def _oct_face_apothem(r_circ: float) -> float:
    return r_circ * math.cos(math.radians(22.5))


def build_hero_radar():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_radar_v2_")
    mats = create_bunker_materials(tmp_dir)

    mats["slit_dark"] = _make_mat("Mat_Radar_Slit_Dark", (0.09, 0.12, 0.15), roughness=0.42, metallic=0.22)
    mats["slit_warm"] = _make_mat(
        "Mat_Radar_Slit_Warm", (0.98, 0.66, 0.24), roughness=0.30, metallic=0.0,
        emit_color=(1.0, 0.56, 0.14), emit_strength=2.2,
    )
    mats["dark_bore"] = _make_mat("Mat_Radar_Dark_Bore", (0.03, 0.035, 0.04), roughness=0.95, metallic=0.02)
    mats["feed_tip"] = _make_mat("Mat_Radar_Feed_Tip", (0.42, 0.54, 0.58), roughness=0.45, metallic=0.30)
    soot_bore = _make_mat("Mat_Radar_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)

    b = HeroSceneBuilder("bld_radar")
    conc = mats["concrete"]
    steel = mats["steel"]
    iron = mats["iron"]
    pipe = mats["pipe"]
    snow = mats["snow"]
    sd = mats["slit_dark"]
    sw = mats["slit_warm"]
    bore = mats["dark_bore"]
    mats["conc_match"] = _tint_mat_copy(conc, "Mat_Radar_Conc_Match", (2.42, 2.38, 2.32))
    mats["conc_base_match"] = _tint_mat_copy(conc, "Mat_Radar_ConcBase_Match", (3.30, 3.15, 2.95))
    mats["iron_match"] = _tint_mat_copy(iron, "Mat_Radar_Iron_Match", (1.02, 1.02, 1.00))
    mats["socket_steel"] = _tint_mat_copy(pipe, "Mat_Radar_Socket_Steel", (1.10, 1.18, 1.25))

    # =====================================================================
    # 1. STEPPED OCTAGONAL CONCRETE PLINTH (Z=0.00..0.32)
    # =====================================================================
    _add_oct_prism(b, "plinth_lo", 0.000, 0.180, 1.66, 1.60, conc, bevel=0.010, uv_w=2.4)
    _add_oct_prism(b, "plinth_hi", 0.176, 0.320, 1.49, 1.45, conc, bevel=0.008, uv_w=2.0)

    # =====================================================================
    # 2. BATTERED OCTAGONAL WATCHTOWER SHAFT (Z=0.22..2.34) + 8 BUTTRESS RIBS
    # =====================================================================
    _add_oct_prism(b, "tower_shaft", 0.220, 2.340, 1.42, 1.08, conc, bevel=0.008, uv_w=3.8)
    for k in range(8):
        ang_d = 22.5 + k * 45.0
        _add_oct_buttress(b, f"but_{k}", ang_d, 1.24, 0.96, 0.34, 0.16, 0.24, 0.180, 2.280, conc, uv_w=0.46)

    # Slope helper for flat octagonal face midpoint at height z
    def face_r(z: float) -> float:
        t = (z - 0.220) / (2.340 - 0.220)
        return _oct_face_apothem(1.42 * (1.0 - t) + 1.08 * t)

    # Front lower vertical embrasure slits — keep all 6 clear of buttress; upper horizontal observation slits!
    # Slope helper: tilt observation slit panes/frames by batter angle (atan2(1.42-1.08, 2.12)*cos22.5 ≈ 8.4°)
    # Actually keep vertical boxes but shift r_mid slightly OUTWARD (+0.035) AND shorten height cleanly so corners never sink inside battered wall!
    # Lower narrow vertical embrasure slits (Z=0.62..1.04) — skip front (270°), right (0°), and L-socket faces (90°, 180°)
    for f_ang in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(f_ang)
        n_dir = Vector((math.cos(ar), math.sin(ar), 0.0))
        t_dir = Vector((-n_dir.y, n_dir.x, 0.0))
        z_mid = 0.83
        r_mid = face_r(z_mid)
        c_pos = n_dir * (r_mid + 0.022) + Vector((0, 0, z_mid))
        # Dark steel surround frame & deep recessed bore
        _add_oriented_box(b, f"emb_fr_{int(f_ang)}", c_pos, t_dir, n_dir, Vector((0, 0, 1)), 0.135, 0.068, 0.44, iron, uv_w=0.05)
        _add_oriented_box(b, f"emb_in_{int(f_ang)}", c_pos + n_dir * 0.024, t_dir, n_dir, Vector((0, 0, 1)), 0.075, 0.030, 0.37, bore, uv_w=0.04)

    # Upper horizontal observation ribbon slits (Z=1.82..1.98) on ALL 8 faces!
    warm_faces = {225, 315, 45}  # front-left, front-right, back-right matching turnaround
    for f_ang in (0, 45, 90, 135, 180, 225, 270, 315):
        ar = math.radians(f_ang)
        n_dir = Vector((math.cos(ar), math.sin(ar), 0.0))
        t_dir = Vector((-n_dir.y, n_dir.x, 0.0))
        z_mid = 1.90
        r_mid = face_r(z_mid)
        c_pos = n_dir * (r_mid + 0.018) + Vector((0, 0, z_mid))
        mat_pane = sw if f_ang in warm_faces else sd
        _add_oriented_box(b, f"slit_hd_{f_ang}", c_pos + Vector((0, 0, 0.095)), t_dir, n_dir, Vector((0, 0, 1)), 0.56, 0.092, 0.036, iron, uv_w=0.06)
        _add_oriented_box(b, f"slit_sl_{f_ang}", c_pos - Vector((0, 0, 0.095)), t_dir, n_dir, Vector((0, 0, 1)), 0.56, 0.096, 0.036, iron, uv_w=0.06)
        _add_oriented_box(b, f"slit_jL_{f_ang}", c_pos - t_dir * 0.262, t_dir, n_dir, Vector((0, 0, 1)), 0.036, 0.088, 0.16, iron, uv_w=0.03)
        _add_oriented_box(b, f"slit_jR_{f_ang}", c_pos + t_dir * 0.262, t_dir, n_dir, Vector((0, 0, 1)), 0.036, 0.088, 0.16, iron, uv_w=0.03)
        _add_oriented_box(b, f"slit_pn_{f_ang}", c_pos + n_dir * 0.016, t_dir, n_dir, Vector((0, 0, 1)), 0.49, 0.044, 0.15, mat_pane, uv_w=0.14)

    # =====================================================================
    # 2b. DUAL L-CONFIGURED Y=0.880m FUEL/THERMAL PIPE SOCKETS (-X & +Y/Godot -Z)
    #     Mating faces at R=1.650m (bolts 1.662m, inside original plinth bbox!)
    # =====================================================================
    up_v = Vector((0.0, 0.0, 1.0))
    for tag, out_vec, bolt_rot, plug_rot in (
        ("L", Vector((-1.0, 0.0, 0.0)), Matrix.Rotation(math.pi * 0.5, 4, "Y"), (0.0, math.pi * 0.5, 0.0)),
        ("B", Vector((0.0, 1.0, 0.0)), Matrix.Rotation(math.pi * 0.5, 4, "X"), (math.pi * 0.5, 0.0, 0.0)),
    ):
        side_vec = Vector((-out_vec.y, out_vec.x, 0.0))
        _add_oriented_box(b, f"man_housing_{tag}", out_vec * 1.255 + Vector((0, 0, 0.935)), side_vec, out_vec, up_v, 0.54, 0.35, 0.58, mats["conc_match"], bevel=0.008, uv_w=2.0)
        _add_oriented_box(b, f"man_cap_{tag}", out_vec * 1.262 + Vector((0, 0, 1.2375)), side_vec, out_vec, up_v, 0.58, 0.385, 0.045, mats["conc_match"], bevel=0.006, uv_w=0.68)
        _add_oriented_box(b, f"man_base_{tag}", out_vec * 1.35 + Vector((0, 0, 0.3275)), side_vec, out_vec, up_v, 0.44, 0.36, 0.655, mats["conc_base_match"], bevel=0.007, uv_w=1.2)
        _add_oriented_box(b, f"man_plate_{tag}", out_vec * 1.445 + Vector((0, 0, 0.880)), side_vec, out_vec, up_v, 0.48, 0.036, 0.48, mats["iron_match"], bevel=0.004, uv_w=0.95)
        bm_mb = bmesh.new()
        for bs, bz in ((-0.185, -0.185), (0.0, -0.185), (0.185, -0.185), (-0.185, 0.0), (0.185, 0.0), (-0.185, 0.185), (0.0, 0.185), (0.185, 0.185)):
            bpos = out_vec * 1.467 + side_vec * bs + Vector((0.0, 0.0, 0.880 + bz))
            bmesh.ops.create_cone(
                bm_mb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                depth=0.022, matrix=Matrix.Translation(bpos) @ bolt_rot,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
        _add_saddle_cradle(b, f"man_saddle_{tag}", out_vec * 1.505 + Vector((0, 0, 0.880)), out_vec, 0.205, mats["iron_match"], half_t=0.044)
        _add_oriented_box(b, f"man_splate_{tag}", out_vec * 1.505 + Vector((0, 0, 0.662)), side_vec, out_vec, up_v, 0.34, 0.095, 0.024, mats["iron_match"], bevel=0.004, uv_w=0.42)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", out_vec * 1.370 + Vector((0, 0, 0.880)), out_vec, 0.280,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", out_vec * 1.622 + Vector((0, 0, 0.880)), 0.154, 0.154, 0.012, 20, soot_bore,
            rot=plug_rot, uv_weight=0.45,
        )

    # =====================================================================
    # 3. FRONT (-Y) ARMORED BLAST-DOOR VESTIBULE (X=-0.42..+0.42, Y=-1.64..-1.10)
    # =====================================================================
    b.add_box("vest_core", (0.0, -1.36, 0.48), (0.84, 0.52, 0.96), conc, bevel=0.009, uv_weight=1.1)
    # Concrete roof hood slab + slight inset deck (staggered 4mm clear of hood rim)
    b.add_box("vest_cap", (0.0, -1.40, 0.99), (0.90, 0.58, 0.08), conc, bevel=0.006, uv_weight=0.58)
    b.add_box("vest_rdeck", (0.0, -1.39, 1.032), (0.76, 0.44, 0.012), conc, bevel=0.0, uv_weight=0.35)
    # Projecting flanking jamb piers (X=±0.34, proud of door)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"vest_jamb_{tag}", (sx * 0.35, -1.56, 0.50), (0.16, 0.20, 0.92), conc, bevel=0.007, uv_weight=0.36)
    # 3 crisp concrete entrance steps (Y=-1.75..-1.56, Z=0.00..0.15, bevel=0.0)
    for si in range(3):
        sh = 0.052 * (3 - si)
        sy = -1.57 - 0.062 * (si + 0.5)
        b.add_box(f"vest_step_{si}", (0.0, sy, sh * 0.5), (0.58, 0.066, sh), conc, bevel=0.0, uv_weight=0.14)
    # Deeply recessed riveted steel circular-wheel blast/vault door (handwheel shaft seated flush into door leaf!)
    b.add_box("door_fr", (0.0, -1.622, 0.51), (0.52, 0.042, 0.72), iron, bevel=0.0, uv_weight=0.22)
    b.add_box("door_leaf", (0.0, -1.630, 0.51), (0.42, 0.028, 0.64), steel, bevel=0.006, uv_weight=0.38)
    # axis="-Y" puts stem inward toward door leaf (zero protruding handle spike!)
    b.add_cylinder("door_ring", (0.0, -1.644, 0.51), 0.145, 0.145, 0.018, 12, iron, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.0, uv_weight=0.08)
    b.add_spoked_handwheel("door_wheel", (0.0, -1.662, 0.51), radius=0.105, axis="-Y", mat_wheel=iron, mat_stem=pipe, spokes=5, uv_weight=0.12)
    for hz in (0.34, 0.68):
        b.add_box(f"door_hg_{hz:.2f}", (-0.215, -1.646, hz), (0.042, 0.032, 0.065), iron, bevel=0.0, uv_weight=0.03)

    # =====================================================================
    # 4. RIGHT (+X) DIESEL GENERATOR ANNEX & EXHAUST STACK (X=+1.10..+1.90)
    # =====================================================================
    b.add_box("gen_core", (1.48, 0.0, 0.490), (0.76, 0.88, 0.980), conc, bevel=0.008, uv_weight=1.4)
    b.add_box("gen_plinth", (1.50, 0.0, 0.080), (0.86, 0.96, 0.160), conc, bevel=0.006, uv_weight=0.55)
    # Recessed roof deck at Z=0.982 inside staggered parapet rim (Z=0.98..1.055)
    b.add_box("gen_rdeck", (1.48, 0.0, 0.982), (0.62, 0.72, 0.014), conc, bevel=0.0, uv_weight=0.42)
    b.add_box("gen_par_O", (1.83, 0.0, 1.022), (0.08, 0.88, 0.072), conc, bevel=0.004, uv_weight=0.22)
    for tag, sy in (("F", -1.0), ("B", 1.0)):
        b.add_box(f"gen_par_{tag}", (1.48, sy * 0.405, 1.018), (0.72, 0.075, 0.064), conc, bevel=0.004, uv_weight=0.18)
        # Recessed horizontal intake louver grille (4 slats, bevel=0.0)
        b.add_box(f"gen_lv_fr_{tag}", (1.52, sy * 0.446, 0.72), (0.36, 0.024, 0.22), iron, bevel=0.0, uv_weight=0.08)
        b.add_box(f"gen_lv_bg_{tag}", (1.52, sy * 0.440, 0.72), (0.31, 0.014, 0.17), bore, bevel=0.0, uv_weight=0.04)
        for li in range(4):
            lz = 0.645 + li * 0.048
            b.add_box(f"gen_sl_{tag}_{li}", (1.52, sy * 0.456, lz), (0.31, 0.016, 0.014), steel, bevel=0.0, uv_weight=0.02)

    # Outer +X recessed riveted steel service door + vertical flanged conduit pipe
    b.add_box("gen_dfr", (1.864, -0.02, 0.49), (0.036, 0.38, 0.62), iron, bevel=0.0, uv_weight=0.16)
    b.add_box("gen_dleaf", (1.872, -0.02, 0.49), (0.024, 0.31, 0.55), steel, bevel=0.004, uv_weight=0.28)
    b.add_swept_pipe(
        "gen_conduit",
        [(1.88, 0.26, 0.04), (1.88, 0.26, 0.88), (1.76, 0.26, 0.88)],
        radius=0.034, segs=8, mat=pipe, flange_mat=iron, bend_radius=0.055, flanges=True, uv_weight=0.18,
    )

    # Tall thick cylindrical flanged diesel exhaust stack with deep soot-black hollow bore
    sx_c, sy_c = 1.54, 0.0
    b.add_cylinder("stk_collar", (sx_c, sy_c, 1.030), 0.215, 0.195, 0.100, 14, conc, bevel=0.005, uv_weight=0.24)
    b.add_cylinder("stk_flange", (sx_c, sy_c, 1.095), 0.178, 0.178, 0.034, 14, iron, bevel=0.0, uv_weight=0.12)
    _add_hollow_cyl(b, "stk_tube", sx_c, sy_c, 1.110, 1.880, 0.138, 0.110, 16, iron, bore, uv_out=0.58, uv_in=0.18)
    # Bolted rim lip at top + mid clamp ring
    b.add_cylinder("stk_midband", (sx_c, sy_c, 1.500), 0.148, 0.148, 0.036, 16, steel, bevel=0.0, uv_weight=0.10)
    _add_hollow_cyl(b, "stk_rim", sx_c, sy_c, 1.855, 1.895, 0.156, 0.112, 16, steel, bore, uv_out=0.14, uv_in=0.04)

    # =====================================================================
    # 5. CANTILEVERED OCTAGONAL STEEL CATWALK & RAILING (Z=2.08..2.74)
    # =====================================================================
    _add_oct_ring(b, "cat_deck", 2.320, 2.390, 0.96, 1.46, 0.96, 1.46, steel, uv_w=1.8)
    _add_oct_ring(b, "cat_fascia", 2.290, 2.400, 1.43, 1.48, 1.43, 1.48, iron, uv_w=0.68)
    # 8 diagonal knee-brace gussets under corners
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        p_in = Vector((ca * 1.00, sa * 1.00, 2.04))
        p_out = Vector((ca * 1.44, sa * 1.44, 2.30))
        b.add_cyl_between(f"cat_br_{k}", p_in, p_out, 0.032, 0.028, 5, iron, uv_weight=0.06)
        # Perimeter railing stanchion at corner + mid-edge
        b.add_cyl_between(f"rail_pc_{k}", (ca * 1.44, sa * 1.44, 2.39), (ca * 1.44, sa * 1.44, 2.74), 0.015, 0.015, 5, iron, uv_weight=0.03)
        ang_n = math.radians(22.5 + ((k + 1) % 8) * 45.0)
        cn, sn_a = math.cos(ang_n), math.sin(ang_n)
        mx, my = (ca + cn) * 0.5 * 1.44, (sa + sn_a) * 0.5 * 1.44
        b.add_cyl_between(f"rail_pm_{k}", (mx, my, 2.39), (mx, my, 2.74), 0.013, 0.013, 5, iron, uv_weight=0.03)
        # Top & mid rails
        b.add_cyl_between(f"rail_top_{k}", (ca * 1.44, sa * 1.44, 2.74), (cn * 1.44, sn_a * 1.44, 2.74), 0.014, 0.014, 5, iron, uv_weight=0.05)
        b.add_cyl_between(f"rail_mid_{k}", (ca * 1.44, sa * 1.44, 2.57), (cn * 1.44, sn_a * 1.44, 2.57), 0.011, 0.011, 5, iron, uv_weight=0.04)

    # =====================================================================
    # 6. UPPER OCTAGONAL RIVETED-STEEL PENTHOUSE (Z=2.36..3.18)
    # =====================================================================
    _add_oct_prism(b, "pent_wall", 2.360, 3.000, 1.05, 1.04, steel, bevel=0.008, uv_w=2.4)
    # Mid horizontal iron strap + 8 corner pilaster ribs
    _add_oct_ring(b, "pent_band", 2.660, 2.720, 1.03, 1.07, 1.03, 1.07, iron, uv_w=0.45)
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        n_dir = Vector((ca, sa, 0.0))
        t_dir = Vector((-sa, ca, 0.0))
        _add_oriented_box(b, f"pent_rib_{k}", n_dir * 1.055 + Vector((0, 0, 2.68)), t_dir, n_dir, Vector((0, 0, 1)), 0.052, 0.044, 0.62, iron, uv_w=0.04)
    # Heavy chamfered concrete parapet cap + recessed deck (staggered 4mm clear!)
    _add_oct_prism(b, "pent_roof_base", 2.990, 3.120, 1.11, 1.10, conc, bevel=0.008, uv_w=1.8)
    _add_oct_ring(b, "pent_par", 3.116, 3.190, 0.94, 1.11, 0.94, 1.09, conc, uv_w=0.95)
    _add_oct_prism(b, "pent_rdeck", 3.118, 3.130, 0.935, 0.935, conc, bevel=0.0, uv_w=0.85)

    # =====================================================================
    # 7. ROOF-MOUNTED AZIMUTH TURNTABLE, YOKE, COUNTERWEIGHT & OPEN-LATTICE DISH
    #    Z = 3.13 .. 5.04 m (grounded squarely on pent_rdeck!)
    # =====================================================================
    b.add_cylinder("az_base", (0.0, 0.0, 3.175), 0.56, 0.52, 0.09, 16, iron, bevel=0.0, uv_weight=0.45)
    for k in range(8):
        a = k * (math.pi * 0.25)
        b.add_cylinder(f"az_bolt_{k}", (math.cos(a) * 0.49, math.sin(a) * 0.49, 3.225), 0.022, 0.022, 0.025, 6, steel, bevel=0.0, uv_weight=0.02)
    # Static upper drum/yoke/dish omitted by default so articulated part_radar_dish mounts flush on az_base (Y=3.218m)
    if "--static-dish" in sys.argv:
        b.add_cylinder("az_drum", (0.0, 0.0, 3.290), 0.43, 0.43, 0.14, 16, steel, bevel=0.0, uv_weight=0.42)
        b.add_cylinder("az_top", (0.0, 0.0, 3.385), 0.46, 0.46, 0.055, 16, iron, bevel=0.0, uv_weight=0.35)

        # Twin A-frame elevation trunnion yoke (X=±0.24, Z=3.40..4.08)
        for tag, sx in (("L", -1.0), ("R", 1.0)):
            px = sx * 0.24
            b.add_cyl_between(f"yoke_F_{tag}", (px, -0.26, 3.40), (px, 0.02, 4.06), 0.036, 0.032, 6, iron, uv_weight=0.10)
            b.add_cyl_between(f"yoke_B_{tag}", (px, 0.28, 3.40), (px, 0.02, 4.06), 0.036, 0.032, 6, iron, uv_weight=0.10)
            b.add_cyl_between(f"yoke_X_{tag}", (px, -0.17, 3.66), (px, 0.18, 3.66), 0.022, 0.022, 5, iron, uv_weight=0.04)
            b.add_cylinder(f"yoke_brg_{tag}", (px, 0.02, 4.06), 0.088, 0.088, 0.095, 12, steel, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.08)
        b.add_cylinder("elev_axle", (0.0, 0.02, 4.06), 0.052, 0.052, 0.62, 12, iron, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.0, uv_weight=0.10)

        # Rear counterweight & transmitter box tilted along optical axis (16° upward facing -Y)
        tilt = math.radians(16.0)
        axis_fwd = Vector((0.0, -math.cos(tilt), math.sin(tilt))).normalized()   # forward skyward (-Y, +Z)
        axis_up = Vector((0.0, math.sin(tilt), math.cos(tilt))).normalized()
        axis_rt = Vector((1.0, 0.0, 0.0))
        piv = Vector((0.0, 0.02, 4.06))

        for tag, sx in (("L", -1.0), ("R", 1.0)):
            p_cw0 = piv + axis_rt * (sx * 0.15)
            p_cw1 = piv - axis_fwd * 0.52 + axis_rt * (sx * 0.15) - axis_up * 0.06
            b.add_cyl_between(f"cw_boom_{tag}", p_cw0, p_cw1, 0.030, 0.030, 6, iron, uv_weight=0.06)
        cw_ctr = piv - axis_fwd * 0.52 - axis_up * 0.04
        _add_oriented_box(b, "cw_box", cw_ctr, axis_rt, axis_fwd, axis_up, 0.42, 0.34, 0.38, steel, bevel=0.008, uv_w=0.68)
        _add_oriented_box(b, "cw_lid", cw_ctr + axis_up * 0.20, axis_rt, axis_fwd, axis_up, 0.45, 0.37, 0.032, iron, uv_w=0.18)

        # Circular Open-Lattice Parabolic Radar Dish (centered forward of trunnion, R=0.78m!)
        dish_vtx = piv + axis_fwd * 0.06 + axis_up * 0.16
        R_dish = 0.78
        depth_dish = 0.28

        def dish_pt(r: float, theta: float) -> Vector:
            d = depth_dish * (r / R_dish) ** 2
            return dish_vtx + (axis_rt * math.cos(theta) + axis_up * math.sin(theta)) * r + axis_fwd * d

        # Solid central hub plate + backing boss connecting straight to elevation axle
        hub_back = dish_vtx - axis_fwd * 0.10
        b.add_cyl_between("dish_stem", piv, dish_vtx + axis_fwd * 0.02, 0.075, 0.065, 10, iron, uv_weight=0.12)
        b.add_cyl_between("dish_hub", dish_vtx - axis_fwd * 0.05, dish_vtx + axis_fwd * 0.05, 0.17, 0.16, 14, steel, uv_weight=0.22)
        b.add_cyl_between("dish_hub_cap", dish_vtx + axis_fwd * 0.05, dish_vtx + axis_fwd * 0.09, 0.09, 0.07, 10, iron, uv_weight=0.08)

        # 5 concentric parabolic open-lattice steel rings (outer rim thicker; ring 2..4 use 12..14 segs for ultra-crisp joints!)
        ring_specs = [(0.20, 0.015), (0.34, 0.015), (0.49, 0.015), (0.63, 0.016), (0.78, 0.028)]
        for ri, (rr, tr) in enumerate(ring_specs):
            pts = [dish_pt(rr, 2.0 * math.pi * k / 24) for k in range(24)]
            _add_tube_loop(b, f"dish_ring_{ri}", pts, tr, 6, iron if ri == 4 else steel, uv_w=0.12 if ri == 4 else 0.08)

        # 16 radial parabolic ribs curving cleanly from hub (r=0.16) to outer rim (r=0.78)
        for si in range(16):
            th = 2.0 * math.pi * si / 16.0
            for ci in range(4):
                r0 = 0.16 + (0.78 - 0.16) * (ci / 4.0)
                r1 = 0.16 + (0.78 - 0.16) * ((ci + 1) / 4.0)
                b.add_cyl_between(f"dish_rib_{si}_{ci}", dish_pt(r0, th), dish_pt(r1, th), 0.013, 0.013, 5, steel, uv_weight=0.025)

        # Rear reinforcement tripod struts linking dish ring (r=0.52) back to elevation hub
        for ang_d in (30.0, 150.0, 270.0):
            th = math.radians(ang_d)
            b.add_cyl_between(f"dish_bk_{int(ang_d)}", hub_back, dish_pt(0.50, th) - axis_fwd * 0.018, 0.020, 0.018, 5, iron, uv_weight=0.04)

        # 3-legged tripod feedhorn projecting forward along optical axis (shift legs slightly clear of front edge)
        feed_ctr = dish_vtx + axis_fwd * 0.56
        for ang_d in (90.0, 210.0, 330.0):
            th = math.radians(ang_d)
            b.add_cyl_between(f"feed_leg_{int(ang_d)}", dish_pt(0.62, th), feed_ctr - axis_fwd * 0.03, 0.016, 0.014, 5, iron, uv_weight=0.05)
        # 3-legged tripod feedhorn anchored cleanly on outer steel ring (r=0.63) -> 0.56m forward
        # Plus fix gen_core top/vest_jamb flush seam if any: drop vest_cap inner edge clear of tower wall
        b.add_cyl_between("feed_body", feed_ctr - axis_fwd * 0.08, feed_ctr + axis_fwd * 0.06, 0.052, 0.062, 10, steel, uv_weight=0.09)
        b.add_cyl_between("feed_tip", feed_ctr + axis_fwd * 0.06, feed_ctr + axis_fwd * 0.11, 0.040, 0.022, 10, mats["feed_tip"], uv_weight=0.04)

    # =====================================================================
    # 8. SCULPTED ORGANIC SNOW DRIFTS (clear of front steps!)
    # =====================================================================
    # Plinth snow drifts on outer octagonal edges (skip front door 270°, generator 0°, and L-socket faces 90°/180°)
    for f_ang, ph in ((45, 0.3), (135, 1.9), (225, 0.8), (315, 1.6)):
        ar = math.radians(f_ang)
        n_dir = Vector((math.cos(ar), math.sin(ar), 0.0))
        t_dir = Vector((-n_dir.y, n_dir.x, 0.0))
        r_p = _oct_face_apothem(1.62)
        p_c = n_dir * (r_p + 0.02) + Vector((0, 0, 0.002))
        _add_step_snow_drift(b, f"snow_pl_{f_ang}", p_c - t_dir * 0.42, p_c + t_dir * 0.42, n_dir, 0.18, 0.065, ph, snow, 6, 5)
    # Vestibule canopy snow drift
    _add_step_snow_drift(b, "snow_vest", (-0.36, -1.62, 1.036), (0.36, -1.62, 1.036), (0, 1, 0), 0.18, 0.036, 0.7, snow, 6, 5)
    # Generator annex roof edge drift
    _add_step_snow_drift(b, "snow_gen_F", (1.18, -0.35, 0.990), (1.74, -0.35, 0.990), (0, 1, 0), 0.14, 0.032, 1.3, snow, 6, 5)
    _add_step_snow_drift(b, "snow_gen_B", (1.18, 0.35, 0.990), (1.74, 0.35, 0.990), (0, -1, 0), 0.14, 0.032, 2.1, snow, 6, 5)
    # Upper penthouse parapet snow wisps on front & sides
    for f_ang, ph in ((90, 0.4), (180, 1.2), (270, 2.0), (0, 2.8)):
        ar = math.radians(f_ang)
        n_dir = Vector((math.cos(ar), math.sin(ar), 0.0))
        t_dir = Vector((-n_dir.y, n_dir.x, 0.0))
        r_p = _oct_face_apothem(0.96)
        p_c = n_dir * r_p + Vector((0, 0, 3.132))
        _add_step_snow_drift(b, f"snow_pent_{f_ang}", p_c - t_dir * 0.28, p_c + t_dir * 0.28, -n_dir, 0.14, 0.030, ph, snow, 6, 5)

    out_glb = b.finalize_and_bake(
        stem="bld_radar",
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
    build_hero_radar()
