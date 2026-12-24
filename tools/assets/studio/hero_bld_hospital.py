#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #16: District Hospital (`bld_hospital`).

Matches docs/concepts/assets/bld_hospital_turnaround.jpg 1:1 with golden-amber
industrial cross emblems (STRICTLY ZERO Red Cross emblems):
  - Right-wing OPEN drive-through ambulance tunnel archway (X=+0.82..+1.64,
    Y=-1.42..+1.42, Z=0.020..0.680), cleanly piercing front-to-back with
    4 warm recessed soffit ceiling lamps
  - Main flanking 3-story brutalist clinical wings (Z=0.00..2.02) with 4 sweeping
    battered outer corner buttresses, rhythmic pilasters, mixed-lit recessed ward
    windows (~30% softly warm amber, ~70% cold dark frosted slate)
  - Front center projecting vestibule portico with 5 entrance steps, recessed
    double doors, inner amber wall sconces & canopy soffit lamp
  - Front left 1-story clinic intake extension with 2 front + 2 side dark windows
    and a thick flanged horizontal steel roof steam pipe running into the portico
  - Rear center solid concrete utility/boiler annex with 2 recessed vent louvers
    and 2 small rooftop exhaust housings
  - Central stepped medical tower core (Z=0.00..2.60) with vertical front
    golden-amber industrial cross plaque in dark gunmetal bezel, flat rooftop
    horizontal golden-amber cross helipad, curved flanged shoulder steam pipes
    and side roof-access ladders
  - Main wing rooftop perimeter safety railings, 2 boxy 2x2-fan HVAC units,
    and sculpted organic snow drifts tucked along ledges and plinth perimeters

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_hospital.py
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


def _add_saddle_cradle_x(b: HeroSceneBuilder, name: str, cx: float, cz: float, r_pipe: float,
                         mat_iron, half_t: float = 0.042):
    """Curved lower semicircular saddle cradle hugging underside of X-axis horizontal pipe."""
    segs = 12
    a0, a1 = math.radians(205.0), math.radians(335.0)
    r_in = r_pipe - 0.005
    r_out = r_pipe + 0.048
    bm = bmesh.new()
    i0, i1, o0, o1 = [], [], [], []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        i0.append(bm.verts.new((cx - half_t, ca * r_in, cz + sa * r_in)))
        i1.append(bm.verts.new((cx + half_t, ca * r_in, cz + sa * r_in)))
        o0.append(bm.verts.new((cx - half_t, ca * r_out, cz + sa * r_out)))
        o1.append(bm.verts.new((cx + half_t, ca * r_out, cz + sa * r_out)))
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
                         peak_h: float, phase: float, mat_snow, n_len: int = 9, n_prof: int = 5):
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.45)


def _add_buttress(b: HeroSceneBuilder, name: str, base_center, out_dir, width: float,
                  bot_len: float, top_len: float, height: float, mat_conc, uv_w: float = 0.65):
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
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=30.0, uv_weight=uv_w)


def _add_window_y(b: HeroSceneBuilder, name: str, cx: float, wy: float, cz: float, sy: float,
                  w: float, h: float, mat_iron, mat_pane, n_mull: int = 1, uv_w: float = 0.24):
    b.add_box(f"{name}_sill", (cx, wy + sy * 0.024, cz - h * 0.5 - 0.015), (w + 0.046, 0.050, 0.024), mat_iron, bevel=0.0, uv_weight=0.09)
    b.add_box(f"{name}_hd", (cx, wy + sy * 0.020, cz + h * 0.5 + 0.013), (w + 0.038, 0.042, 0.022), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_jL", (cx - w * 0.5 - 0.012, wy + sy * 0.020, cz), (0.022, 0.042, h), mat_iron, bevel=0.0, uv_weight=0.05)
    b.add_box(f"{name}_jR", (cx + w * 0.5 + 0.012, wy + sy * 0.020, cz), (0.022, 0.042, h), mat_iron, bevel=0.0, uv_weight=0.05)
    b.add_box(f"{name}_pane", (cx, wy + sy * 0.008, cz), (w - 0.004, 0.014, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    for mi in range(1, n_mull + 1):
        mx = cx - w * 0.5 + w * (mi / float(n_mull + 1))
        b.add_box(f"{name}_m{mi}", (mx, wy + sy * 0.022, cz), (0.014, 0.018, h - 0.004), mat_iron, bevel=0.0, uv_weight=0.03)
    # Subtle horizontal transom bar matching turnaround industrial sashes
    b.add_box(f"{name}_tr", (cx, wy + sy * 0.022, cz + h * 0.14), (w - 0.004, 0.016, 0.013), mat_iron, bevel=0.0, uv_weight=0.03)


def _add_window_x(b: HeroSceneBuilder, name: str, wx: float, cy: float, cz: float, sx: float,
                  w: float, h: float, mat_iron, mat_pane, n_mull: int = 1, uv_w: float = 0.24):
    b.add_box(f"{name}_sill", (wx + sx * 0.024, cy, cz - h * 0.5 - 0.015), (0.050, w + 0.046, 0.024), mat_iron, bevel=0.0, uv_weight=0.09)
    b.add_box(f"{name}_hd", (wx + sx * 0.020, cy, cz + h * 0.5 + 0.013), (0.042, w + 0.038, 0.022), mat_iron, bevel=0.0, uv_weight=0.08)
    b.add_box(f"{name}_jL", (wx + sx * 0.020, cy - w * 0.5 - 0.012, cz), (0.042, 0.022, h), mat_iron, bevel=0.0, uv_weight=0.05)
    b.add_box(f"{name}_jR", (wx + sx * 0.020, cy + w * 0.5 + 0.012, cz), (0.042, 0.022, h), mat_iron, bevel=0.0, uv_weight=0.05)
    b.add_box(f"{name}_pane", (wx + sx * 0.008, cy, cz), (0.014, w - 0.004, h - 0.004), mat_pane, bevel=0.0, uv_weight=uv_w)
    for mi in range(1, n_mull + 1):
        my = cy - w * 0.5 + w * (mi / float(n_mull + 1))
        b.add_box(f"{name}_m{mi}", (wx + sx * 0.022, my, cz), (0.018, 0.014, h - 0.004), mat_iron, bevel=0.0, uv_weight=0.03)
    b.add_box(f"{name}_tr", (wx + sx * 0.022, cy, cz + h * 0.14), (0.016, w - 0.004, 0.013), mat_iron, bevel=0.0, uv_weight=0.03)


def _add_railing_run(b: HeroSceneBuilder, name: str, p0, p1, z_base: float, height: float,
                     n_posts: int, mat_iron):
    v0 = Vector((p0[0], p0[1], z_base))
    v1 = Vector((p1[0], p1[1], z_base))
    # Top and mid horizontal rails
    b.add_cyl_between(f"{name}_top", v0 + Vector((0, 0, height)), v1 + Vector((0, 0, height)), 0.009, 0.009, 5, mat_iron, uv_weight=0.06)
    b.add_cyl_between(f"{name}_mid", v0 + Vector((0, 0, height * 0.52)), v1 + Vector((0, 0, height * 0.52)), 0.007, 0.007, 5, mat_iron, uv_weight=0.05)
    for i in range(n_posts):
        t = i / float(max(1, n_posts - 1))
        bp = v0.lerp(v1, t)
        b.add_cyl_between(f"{name}_p{i}", bp, bp + Vector((0, 0, height)), 0.009, 0.009, 5, mat_iron, uv_weight=0.03)


def _add_hvac_unit(b: HeroSceneBuilder, name: str, cx: float, cy: float, z0: float, mat_steel, mat_iron, mat_bore):
    """Boxy twin-fan rooftop HVAC / air-handler unit with 2x2 dark fan shrouds."""
    # Base curb (staggered cleanly above roof deck)
    b.add_box(f"{name}_curb", (cx, cy, z0 + 0.015), (0.50, 0.52, 0.030), mat_iron, bevel=0.0, uv_weight=0.22)
    b.add_box(f"{name}_body", (cx, cy, z0 + 0.130), (0.46, 0.48, 0.200), mat_steel, bevel=0.006, uv_weight=0.58)
    b.add_box(f"{name}_lip", (cx, cy, z0 + 0.236), (0.49, 0.51, 0.018), mat_iron, bevel=0.0, uv_weight=0.26)
    # 2x2 circular dark fan shrouds + recessed soot-dark centers
    for ix, dx in enumerate((-0.115, 0.115)):
        for iy, dy in enumerate((-0.120, 0.120)):
            b.add_cylinder(f"{name}_sh{ix}{iy}", (cx + dx, cy + dy, z0 + 0.258), 0.088, 0.084, 0.032, 12, mat_iron, bevel=0.0, uv_weight=0.08)
            b.add_cylinder(f"{name}_in{ix}{iy}", (cx + dx, cy + dy, z0 + 0.270), 0.068, 0.068, 0.014, 12, mat_bore, bevel=0.0, uv_weight=0.06)
    # Side louver strip bars
    for lz in (0.08, 0.13, 0.18):
        b.add_box(f"{name}_lv_{lz:.2f}", (cx, cy - 0.234, z0 + lz), (0.34, 0.014, 0.016), mat_iron, bevel=0.0, uv_weight=0.05)


def build_hero_hospital():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_hospital_v2_")
    mats = create_bunker_materials(tmp_dir)

    # STRICTLY ZERO RED CROSS: weathered golden-amber/ochre industrial cross on dark slate bezel
    mats["glass_dark"] = _make_mat("Mat_Hosp_Glass_Dark", (0.10, 0.13, 0.16), roughness=0.42, metallic=0.22)
    mats["glass_warm"] = _make_mat(
        "Mat_Hosp_Glass_Warm", (0.98, 0.66, 0.24), roughness=0.32, metallic=0.0,
        emit_color=(1.0, 0.56, 0.14), emit_strength=2.2,
    )
    mats["lamp_warm"] = _make_mat(
        "Mat_Hosp_Lamp_Warm", (1.0, 0.72, 0.30), roughness=0.25, metallic=0.0,
        emit_color=(1.0, 0.58, 0.16), emit_strength=2.8,
    )
    mats["gold_cross"] = _make_mat(
        "Mat_Hosp_Gold_Cross", (0.82, 0.56, 0.14), roughness=0.62, metallic=0.15,
    )
    mats["bezel_dark"] = _make_mat(
        "Mat_Hosp_Bezel_Dark", (0.12, 0.14, 0.16), roughness=0.78, metallic=0.12,
    )
    mats["door_dark"] = _make_mat(
        "Mat_Hosp_Door_Dark", (0.18, 0.16, 0.14), roughness=0.76, metallic=0.22,
    )
    mats["dark_bore"] = _make_mat(
        "Mat_Hosp_Dark_Bore", (0.04, 0.045, 0.05), roughness=0.94, metallic=0.02,
    )
    soot_bore = _make_mat("Mat_Hosp_Socket_Dark_Bore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)

    b = HeroSceneBuilder("bld_hospital")
    conc = mats["concrete"]
    steel = mats["steel"]
    iron = mats["iron"]
    pipe = mats["pipe"]
    snow = mats["snow"]
    gd = mats["glass_dark"]
    gw = mats["glass_warm"]
    lw = mats["lamp_warm"]
    mats["conc_L_match"] = _tint_mat_copy(conc, "Mat_Hosp_ConcL_Match", (2.65, 2.55, 2.35))
    mats["conc_R_match"] = _tint_mat_copy(conc, "Mat_Hosp_ConcR_Match", (2.45, 2.35, 2.18))
    mats["iron_match"] = _tint_mat_copy(iron, "Mat_Hosp_Iron_Match", (1.25, 1.22, 1.20))
    mats["socket_steel"] = _tint_mat_copy(pipe, "Mat_Hosp_Socket_Steel", (1.10, 1.18, 1.25))

    # =====================================================================
    # 1. RIGHT-WING OPEN DRIVE-THROUGH AMBULANCE TUNNEL (X=+0.58..+1.84)
    #    Clear opening: X=+0.82..+1.64, Y=-1.42..+1.42, Z=0.020..0.680
    # =====================================================================
    b.add_box("amb_driveway", (1.23, 0.0, 0.010), (0.82, 2.84, 0.020), conc, bevel=0.0, uv_weight=1.4)
    # Inner pier wall (X=+0.58..+0.82) & outer pier wall (X=+1.64..+1.84) — full front-to-back, stop cleanly under bridge Z=0.680
    b.add_box("amb_pier_in", (0.70, 0.0, 0.340), (0.24, 2.84, 0.680), conc, bevel=0.008, uv_weight=1.5)
    b.add_box("amb_pier_out", (1.74, 0.0, 0.340), (0.20, 2.84, 0.680), conc, bevel=0.008, uv_weight=1.5)
    # Outward-only pier plinth curbs (do NOT encroach into +0.82..+1.64 clear driveway!)
    for sy_tag, y_mid, y_len in (("F", -1.13, 0.62), ("B", 1.13, 0.62)):
        b.add_box(f"amb_pl_in_{sy_tag}", (0.68, y_mid, 0.080), (0.24, y_len, 0.160), conc, bevel=0.006, uv_weight=0.35)
        b.add_box(f"amb_pl_out_{sy_tag}", (1.79, y_mid, 0.080), (0.22, y_len, 0.160), conc, bevel=0.006, uv_weight=0.35)
        # Heavy concrete portico front/back face piers flanking archway (stop cleanly at Z=0.680 below lintel!)
        sy_sign = -1.0 if sy_tag == "F" else 1.0
        b.add_box(f"amb_fp_in_{sy_tag}", (0.70, sy_sign * 1.40, 0.340), (0.26, 0.14, 0.680), conc, bevel=0.008, uv_weight=0.45)
        b.add_box(f"amb_fp_out_{sy_tag}", (1.74, sy_sign * 1.40, 0.340), (0.24, 0.14, 0.680), conc, bevel=0.008, uv_weight=0.45)
        # Corner chamfer trims inside portal lintel corners
        for cx_c, s_x in ((0.84, 1.0), (1.62, -1.0)):
            b.add_box(f"amb_ch_{sy_tag}_{s_x:+.0f}", (cx_c, sy_sign * 1.38, 0.64), (0.06, 0.12, 0.08), conc, bevel=0.0, uv_weight=0.06)
        # Archway lintel beam across front/back portal (Z=0.68..0.94, proud by +12mm on Y to clear bridge)
        b.add_box(f"amb_lintel_{sy_tag}", (1.23, sy_sign * 1.40, 0.81), (1.30, 0.18, 0.26), conc, bevel=0.008, uv_weight=0.65)
        # Dark steel inner bumper edge at bottom of archway piers
        b.add_box(f"amb_bpin_{sy_tag}", (0.824, sy_sign * 1.34, 0.16), (0.014, 0.22, 0.28), iron, bevel=0.0, uv_weight=0.08)
        b.add_box(f"amb_bpout_{sy_tag}", (1.636, sy_sign * 1.34, 0.16), (0.014, 0.22, 0.28), iron, bevel=0.0, uv_weight=0.08)

    # Solid bridge ceiling slab over the entire tunnel (Z=0.68..0.90), slightly inset on X/Y so zero coplanar face sharing
    b.add_box("amb_bridge", (1.21, 0.0, 0.790), (1.24, 2.74, 0.220), conc, bevel=0.0, uv_weight=1.4)
    # Recessed portico parapet rims on front & back extensions (Z=0.90..0.945, staggered clear of bridge)
    for sy_tag, y_mid, y_par in (("F", -1.12, -1.40), ("B", 1.12, 1.40)):
        # Recessed parapet rims on front & back extensions (Z=0.908..0.980, X=+0.594..+1.846 strictly inset from lintel!)
        b.add_box(f"amb_par_end_{sy_tag}", (1.23, y_par, 0.945), (1.28, 0.10, 0.070), conc, bevel=0.005, uv_weight=0.35)
        b.add_box(f"amb_par_out_{sy_tag}", (1.798, y_mid, 0.940), (0.096, 0.56, 0.064), conc, bevel=0.004, uv_weight=0.22)
        b.add_box(f"amb_par_in_{sy_tag}", (0.642, y_mid, 0.940), (0.096, 0.56, 0.064), conc, bevel=0.004, uv_weight=0.22)
        # Subtle recessed roof pad sitting at Z=0.902 (clearly below 0.94 parapet)
        b.add_box(f"amb_rdeck_{sy_tag}", (1.23, y_mid, 0.902), (1.06, 0.48, 0.014), conc, bevel=0.0, uv_weight=0.55)
    # Continuous outer side frieze spanning X=1.828..1.856 (+16mm proud of bridge/pier seam, stopping at Y=±1.30!)
    # Z=0.680..0.930 stops clearly below amb_par_out top (0.972), and X=1.856 clears amb_fp_out (1.860) and amb_lintel (1.880)!
    b.add_box("amb_side_frieze_R", (1.842, 0.0, 0.805), (0.028, 2.60, 0.250), conc, bevel=0.0, uv_weight=0.95)

    # 4 warm recessed tunnel ceiling lamps (2 front, 2 back, strictly clear below soffit Z=0.680)
    for ly in (-1.16, 1.16):
        for lx in (1.04, 1.42):
            b.add_box(f"amb_lfr_{lx:.2f}_{ly:+.2f}", (lx, ly, 0.674), (0.10, 0.10, 0.014), iron, bevel=0.0, uv_weight=0.04)
            b.add_box(f"amb_lmp_{lx:.2f}_{ly:+.2f}", (lx, ly, 0.665), (0.072, 0.072, 0.012), lw, bevel=0.0, uv_weight=0.06)

    # Side lower outer plinth on +X flank outside the tunnel (Z=0.00..0.16)
    b.add_box("side_r_plinth", (1.85, 0.0, 0.080), (0.14, 1.72, 0.160), conc, bevel=0.006, uv_weight=0.45)
    # Right side parapet band ends clear of outer buttresses (Y=-1.34..+1.34, Z=0.68..0.94)
    # Recessed right side upper pier trim clear of amb_par_out
    b.add_box("amb_bridge_bot_trim_F", (1.23, -1.32, 0.676), (0.82, 0.10, 0.014), conc, bevel=0.0, uv_weight=0.08)
    b.add_box("amb_bridge_bot_trim_B", (1.23, 1.32, 0.676), (0.82, 0.10, 0.014), conc, bevel=0.0, uv_weight=0.08)

    # =====================================================================
    # 2. MAIN FLANKING 3-STORY CLINICAL WINGS (Y=-0.82..+0.82, Z=0.00..2.02)
    # =====================================================================
    # Left wing solid full height (X=-1.84..-0.58, Z=0.00..1.94)
    b.add_box("wing_L_core", (-1.21, 0.0, 0.970), (1.26, 1.64, 1.940), conc, bevel=0.010, uv_weight=3.8)
    b.add_box("wing_L_plinth", (-1.22, 0.0, 0.080), (1.36, 1.72, 0.160), conc, bevel=0.008, uv_weight=0.95)
    # 2.5mm offset on rear center annex corners & clean vertical pilasters on flanks
    # Front/back wing roof snow drifts & right-wall buttress clearance
    b.add_box("wing_R_core", (1.21, 0.0, 1.420), (1.26, 1.64, 1.040), conc, bevel=0.010, uv_weight=3.2)

    # Wing recessed roof decks (Z=1.942) + perimeter parapet rims (Z=1.94..2.02, staggered clear of tower)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        cx = sx * 1.21
        b.add_box(f"wroof_{tag}", (cx, 0.0, 1.942), (1.10, 1.46, 0.016), conc, bevel=0.0, uv_weight=1.1)
        b.add_box(f"wpar_F_{tag}", (cx, -0.78, 1.985), (1.26, 0.10, 0.090), conc, bevel=0.005, uv_weight=0.45)
        b.add_box(f"wpar_B_{tag}", (cx, 0.78, 1.985), (1.26, 0.10, 0.090), conc, bevel=0.005, uv_weight=0.45)
        b.add_box(f"wpar_O_{tag}", (sx * 1.80, 0.0, 1.988), (0.10, 1.46, 0.096), conc, bevel=0.005, uv_weight=0.45)
        # Subtle upper cornice band below parapet (Z=1.86..1.93)
        b.add_box(f"wcorn_{tag}", (cx, 0.0, 1.895), (1.30, 1.68, 0.062), conc, bevel=0.005, uv_weight=0.65)

    # 4 Sweeping Battered Outer Corner Buttresses (outer foot reaches X=±2.03, well inside ±2.15!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tag = ("R" if sx > 0 else "L") + ("B" if sy > 0 else "F")
            _add_buttress(b, f"but_{tag}", (sx * 1.83, sy * 0.67, 0.0), (sx, 0.0, 0.0), 0.24, 0.20, 0.03, 1.96, conc, uv_w=0.68)

    # Rhythmic concrete pilasters — FRONT (-Y) & BACK (+Y)
    wing_bays_x = (-1.52, -1.16, -0.80)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        pil_xs = (sx * 1.70, sx * 1.34, sx * 0.98)
        for px in pil_xs:
            # Front pilasters stop neatly on top of lower extensions (Z=0.80/0.94..1.90)
            z_lo = 0.80 if sx < 0 else 0.94
            h_p = 1.90 - z_lo
            b.add_box(f"pil_F_{tag}_{px:+.2f}", (px, -0.84, z_lo + h_p * 0.5), (0.095, 0.065, h_p), conc, bevel=0.005, uv_weight=0.22)
            # Back pilasters: full height on Left (-X) wing; above tunnel bridge on Right (+X) wing
            zb_lo = 0.16 if sx < 0 else 0.94
            hb_p = 1.90 - zb_lo
            b.add_box(f"pil_B_{tag}_{px:+.2f}", (px, 0.84, zb_lo + hb_p * 0.5), (0.095, 0.065, hb_p), conc, bevel=0.005, uv_weight=0.22)

    # Wing Windows — FRONT (-Y): 3 bays x 2 upper stories (Z=1.24, 1.66) per wing
    front_win_layout = [
        # Left wing (-X): ~35% warm
        (-1.52, 1.24, gw), (-1.16, 1.24, gd), (-0.80, 1.24, gd),
        (-1.52, 1.66, gd), (-1.16, 1.66, gw), (-0.80, 1.66, gd),
        # Right wing (+X): ~35% warm
        (0.80, 1.24, gw), (1.16, 1.24, gd), (1.52, 1.24, gd),
        (0.80, 1.66, gd), (1.16, 1.66, gw), (1.52, 1.66, gd),
    ]
    for i, (wx, wz, wm) in enumerate(front_win_layout):
        _add_window_y(b, f"wf_w{i}", wx, -0.822, wz, -1.0, 0.21, 0.26, iron, wm, n_mull=1)

    # Wing Windows — BACK (+Y): Left (-X, screen-right in BACK) has 3 floors; Right (+X, screen-left) has 2 upper floors
    back_win_layout = [
        # Left wing (-X): 3 rows
        (-1.52, 0.48, gd), (-1.16, 0.48, gd), (-0.80, 0.48, gw),
        (-1.52, 1.18, gd), (-1.16, 1.18, gd), (-0.80, 1.18, gd),
        (-1.52, 1.62, gd), (-1.16, 1.62, gw), (-0.80, 1.62, gd),
        # Right wing (+X): 2 upper rows above open tunnel exit
        (0.80, 1.24, gd), (1.16, 1.24, gd), (1.52, 1.24, gw),
        (0.80, 1.66, gw), (1.16, 1.66, gd), (1.52, 1.66, gd),
    ]
    for i, (wx, wz, wm) in enumerate(back_win_layout):
        _add_window_y(b, f"wb_w{i}", wx, 0.822, wz, 1.0, 0.21, 0.26, iron, wm, n_mull=1)

    # Side Flanks (±X): 3 columns (Y=-0.42, 0.00, +0.42) x 3 stories (Z=0.48, 1.08, 1.62)
    # Note: lower right wall rises flush behind amb_side_frieze_R (Z=0.68..0.94); pilasters sit proud by +18mm
    for sx_tag, sx in (("L", -1.0), ("R", 1.0)):
        for py in (-0.21, 0.21):
            b.add_box(f"pil_{sx_tag}_{py:+.2f}", (sx * 1.874, py, 1.02), (0.072, 0.088, 1.72), conc, bevel=0.005, uv_weight=0.22)
        side_cols = (-0.42, 0.00, 0.42)
        side_rows = (0.48, 1.08, 1.62)
        warm_set = {(2, 0), (0, 2)} if sx < 0 else {(1, 1), (0, 2), (2, 0)}
        for ci, cy in enumerate(side_cols):
            for ri, rz in enumerate(side_rows):
                if ci == 1 and ri in (0, 1):
                    continue
                wm = gw if (ci, ri) in warm_set else gd
                _add_window_x(b, f"ws_{sx_tag}_{ci}_{ri}", sx * 1.855, cy, rz, sx, 0.22, 0.29, iron, wm, n_mull=1)

    # 2b. Symmetric -X / +X Cast-Concrete Thermal Bulkheads & Standardized Y=0.880m Pipe Sockets (X=±2.100m)
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for tag, sx, mat_c in (("L", -1.0, mats["conc_L_match"]), ("R", 1.0, mats["conc_R_match"])):
        b.add_box(f"man_housing_{tag}", (sx * 1.895, 0.0, 0.945), (0.15, 0.50, 0.57), mat_c, bevel=0.008, uv_weight=1.8)
        b.add_box(f"man_cap_{tag}", (sx * 1.905, 0.0, 1.2525), (0.17, 0.53, 0.045), mat_c, bevel=0.006, uv_weight=0.65)
        _add_buttress(b, f"man_base_{tag}", (sx * 1.84, 0.0, 0.0), (sx, 0.0, 0.0), 0.36, 0.17, 0.20, 0.660, mat_c, uv_w=0.95)
        b.add_box(f"man_plate_{tag}", (sx * 1.972, 0.0, 0.880), (0.032, 0.46, 0.46), mats["iron_match"], bevel=0.004, uv_weight=0.90)
        bm_mb = bmesh.new()
        for by_b, bz_b in ((-0.185, -0.185), (0.0, -0.185), (0.185, -0.185), (-0.185, 0.0), (0.185, 0.0), (-0.185, 0.185), (0.0, 0.185), (0.185, 0.185)):
            bmesh.ops.create_cone(
                bm_mb, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                depth=0.022, matrix=Matrix.Translation((sx * 1.992, by_b, 0.880 + bz_b)) @ rot_y,
            )
        b._finish_bm(f"man_plate_bolts_{tag}", bm_mb, mats["socket_steel"], smooth_angle_deg=35.0, uv_weight=0.22)
        _add_saddle_cradle_x(b, f"man_saddle_{tag}", sx * 2.008, 0.880, 0.205, mats["iron_match"], half_t=0.042)
        b.add_box(f"man_splate_{tag}", (sx * 2.008, 0.0, 0.662), (0.095, 0.34, 0.024), mats["iron_match"], bevel=0.004, uv_weight=0.42)
        b.add_standard_pipe_socket(
            f"pipe_socket_{tag}", (sx * 1.820, 0.00, 0.880), (sx, 0.0, 0.0), 0.280,
            mats["socket_steel"], mats["iron_match"], mats["socket_steel"], soot_bore,
        )
        b.add_cylinder(
            f"bore_plug_{tag}", (sx * 2.072, 0.0, 0.880), 0.154, 0.154, 0.012, 20, soot_bore,
            rot=(0.0, math.pi * 0.5, 0.0), uv_weight=0.45,
        )

    # =====================================================================
    # 3. FRONT CENTER ENTRANCE VESTIBULE PORTICO (X=-0.60..+0.60, Y=-1.46..-0.82)
    # =====================================================================
    # Heavy projecting tapered flanking piers (X=±0.50)
    for s_tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"ent_pier_{s_tag}", (sx * 0.50, -1.14, 0.49), (0.20, 0.64, 0.98), conc, bevel=0.009, uv_weight=0.62)
        b.add_box(f"ent_pfoot_{s_tag}", (sx * 0.52, -1.18, 0.085), (0.26, 0.72, 0.17), conc, bevel=0.006, uv_weight=0.28)
        # Sloped front buttress nose on outer vestibule pier corners (staggered 4mm clear of canopy/parapet!)
        _add_buttress(b, f"ent_but_{s_tag}", (sx * 0.52, -1.44, 0.0), (0.0, -1.0, 0.0), 0.18, 0.12, 0.02, 0.89, conc, uv_w=0.25)

    # Vestibule recessed back wall, floor landing & canopy roof slab
    b.add_box("ent_back", (0.0, -0.94, 0.47), (0.82, 0.24, 0.94), conc, bevel=0.0, uv_weight=0.55)
    b.add_box("ent_land", (0.0, -1.20, 0.11), (0.82, 0.36, 0.22), conc, bevel=0.0, uv_weight=0.32)
    b.add_box("ent_canopy", (0.0, -1.16, 0.81), (1.04, 0.64, 0.18), conc, bevel=0.008, uv_weight=0.72)
    # Recessed roof deck on portico canopy (Z=0.902) + parapet rim (Z=0.90..0.96)
    b.add_box("ent_rdeck", (0.0, -1.14, 0.902), (0.90, 0.50, 0.014), conc, bevel=0.0, uv_weight=0.42)
    # Center pier ent_par_L/R: X=-0.55 ± 0.045 = -0.595..-0.505; ent_par_F: Y=-1.43 ± 0.045 = -1.475..-1.385.
    # Fix small square black notch on upper-right edge of LEFT view: ent_but_L was Y=-1.44..; actually ent_par_F X=-0.60..+0.60 shares X=-0.60 with ent_pier_L X=-0.60!
    b.add_box("ent_par_F", (0.0, -1.43, 0.935), (1.18, 0.09, 0.072), conc, bevel=0.005, uv_weight=0.32)
    b.add_box("ent_par_L", (-0.55, -1.14, 0.930), (0.084, 0.50, 0.064), conc, bevel=0.0, uv_weight=0.14)
    b.add_box("ent_par_R", (0.55, -1.14, 0.930), (0.084, 0.50, 0.064), conc, bevel=0.0, uv_weight=0.14)
    # Front-to-side face cap strip covering corner step between vestibule pier and right ambulance wall
    b.add_box("amb_pier_top_in_L", (0.64, -1.43, 0.81), (0.09, 0.06, 0.24), conc, bevel=0.0, uv_weight=0.06)

    # 5-step wide concrete front entrance stairs (Y=-1.64..-1.34, Z=0.00..0.22, bevel=0.0)
    for si in range(5):
        sh = 0.044 * (5 - si)
        sy_pos = -1.34 - 0.060 * (si + 0.5)
        b.add_box(f"ent_step_{si}", (0.0, sy_pos, sh * 0.5), (0.82, 0.064, sh), conc, bevel=0.0, uv_weight=0.14)
    for s_tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"ent_curb_{s_tag}", (sx * 0.44, -1.50, 0.13), (0.072, 0.34, 0.26), conc, bevel=0.004, uv_weight=0.16)

    # Recessed industrial double-leaf entrance doors + transom + warm inner sconces & soffit lamp
    b.add_box("ent_door_fr", (0.0, -1.07, 0.47), (0.48, 0.036, 0.50), iron, bevel=0.0, uv_weight=0.22)
    b.add_box("ent_door_L", (-0.108, -1.082, 0.44), (0.20, 0.022, 0.43), mats["door_dark"], bevel=0.0, uv_weight=0.18)
    b.add_box("ent_door_R", (0.108, -1.082, 0.44), (0.20, 0.022, 0.43), mats["door_dark"], bevel=0.0, uv_weight=0.18)
    b.add_box("ent_door_tr", (0.0, -1.082, 0.68), (0.42, 0.022, 0.06), gd, bevel=0.0, uv_weight=0.08)
    for s_tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"ent_sc_fr_{s_tag}", (sx * 0.382, -1.24, 0.48), (0.028, 0.048, 0.072), iron, bevel=0.0, uv_weight=0.03)
        b.add_box(f"ent_sc_gl_{s_tag}", (sx * 0.365, -1.24, 0.48), (0.022, 0.032, 0.050), lw, bevel=0.0, uv_weight=0.04)
    b.add_box("ent_soff_lamp", (0.0, -1.28, 0.714), (0.22, 0.06, 0.016), lw, bevel=0.0, uv_weight=0.05)

    # =====================================================================
    # 4. FRONT LEFT 1-STORY CLINIC INTAKE WING (X=-1.86..-0.60, Y=-1.40..-0.82)
    # =====================================================================
    # Stepped parapet cap on cl_core (staggered 6mm proud on X to prevent coplanar seam with but_LF!)
    b.add_box("cl_core", (-1.23, -1.11, 0.375), (1.26, 0.58, 0.750), conc, bevel=0.008, uv_weight=1.3)
    b.add_box("cl_plinth", (-1.24, -1.12, 0.080), (1.36, 0.66, 0.160), conc, bevel=0.006, uv_weight=0.55)
    b.add_box("cl_rdeck", (-1.23, -1.11, 0.754), (1.12, 0.44, 0.014), conc, bevel=0.0, uv_weight=0.45)
    # Clean clinic left parapet (inset -10mm on X from cl_par_F end X=-1.860, top Z=0.814 below cl_par_F top Z=0.826!)
    b.add_box("cl_par_F", (-1.23, -1.37, 0.790), (1.26, 0.08, 0.072), conc, bevel=0.004, uv_weight=0.28)
    b.add_box("cl_par_L", (-1.805, -1.16, 0.784), (0.08, 0.34, 0.060), conc, bevel=0.004, uv_weight=0.18)
    # 1.2m clear roof step at Z=0.790 on left clinic corner (-X=-1.86) — ensure cl_par_L doesn't overlap but_LF
    for px in (-1.78, -1.23, -0.68):
        b.add_box(f"cl_pil_{px:+.2f}", (px, -1.41, 0.41), (0.088, 0.060, 0.66), conc, bevel=0.004, uv_weight=0.14)
    # 2 dark recessed vertical windows on front (-Y) and 2 on left (-X)
    for wi, wx in enumerate((-1.50, -0.96)):
        _add_window_y(b, f"cl_wf_{wi}", wx, -1.402, 0.44, -1.0, 0.19, 0.28, iron, gd, n_mull=1)
    for wi, wy in enumerate((-1.24, -0.96)):
        _add_window_x(b, f"cl_wl_{wi}", -1.862, wy, 0.44, -1.0, 0.17, 0.28, iron, gd, n_mull=1)
    # Thick horizontal flanged exterior roof steam pipe running into center portico pier
    b.add_swept_pipe(
        "cl_steam_pipe",
        [(-1.52, -0.82, 0.875), (-1.52, -1.08, 0.875), (-0.58, -1.08, 0.875)],
        radius=0.052, segs=10, mat=pipe, flange_mat=iron,
        bend_radius=0.08, flanges=True, uv_weight=0.45,
    )
    for sx_s in (-1.32, -0.90):
        b.add_box(f"cl_psad_{sx_s:.2f}", (sx_s, -1.08, 0.80), (0.06, 0.12, 0.09), iron, bevel=0.0, uv_weight=0.04)

    # =====================================================================
    # 5. REAR CENTER BOILER / UTILITY ANNEX (X=-0.54..+0.54, Y=+0.92..+1.42)
    # =====================================================================
    b.add_box("anx_core", (0.0, 1.15, 0.415), (1.08, 0.56, 0.830), conc, bevel=0.008, uv_weight=1.1)
    b.add_box("anx_plinth", (0.0, 1.16, 0.080), (1.18, 0.64, 0.160), conc, bevel=0.006, uv_weight=0.45)
    b.add_box("anx_rdeck", (0.0, 1.15, 0.834), (0.94, 0.42, 0.014), conc, bevel=0.0, uv_weight=0.38)
    b.add_box("anx_par_B", (0.0, 1.40, 0.865), (1.08, 0.08, 0.064), conc, bevel=0.004, uv_weight=0.22)
    for s_tag, sx in (("L", -1.0), ("R", 1.0)):
        b.add_box(f"anx_par_{s_tag}", (sx * 0.50, 1.15, 0.862), (0.08, 0.46, 0.060), conc, bevel=0.004, uv_weight=0.14)
        b.add_box(f"anx_pil_{s_tag}", (sx * 0.46, 1.44, 0.44), (0.12, 0.06, 0.72), conc, bevel=0.005, uv_weight=0.14)
        # 2 tiny dark recessed vent louvers on rear (+Y)
        b.add_box(f"anx_vfr_{s_tag}", (sx * 0.24, 1.434, 0.54), (0.14, 0.022, 0.16), iron, bevel=0.0, uv_weight=0.05)
        b.add_box(f"anx_vin_{s_tag}", (sx * 0.24, 1.442, 0.54), (0.10, 0.016, 0.12), mats["dark_bore"], bevel=0.0, uv_weight=0.04)
        # 2 small rooftop exhaust housings
        b.add_box(f"anx_ex_{s_tag}", (sx * 0.26, 1.16, 0.895), (0.20, 0.22, 0.110), steel, bevel=0.004, uv_weight=0.16)
        b.add_box(f"anx_excap_{s_tag}", (sx * 0.26, 1.16, 0.958), (0.23, 0.25, 0.020), iron, bevel=0.0, uv_weight=0.09)

    # =====================================================================
    # 6. CENTRAL STEPPED MEDICAL TOWER CORE (X=-0.58..+0.58, Z=0.00..2.60)
    # =====================================================================
    b.add_box("tow_core", (0.0, 0.0, 1.210), (1.16, 1.84, 2.420), conc, bevel=0.010, uv_weight=3.9)
    # Flanking stepped outer vertical piers framing the recessed central window spine
    for sy_tag, sy in (("F", -1.0), ("B", 1.0)):
        for sx_tag, sx in (("L", -1.0), ("R", 1.0)):
            b.add_box(f"tow_pier_{sy_tag}_{sx_tag}", (sx * 0.48, sy * 0.935, 1.68), (0.22, 0.08, 1.48), conc, bevel=0.006, uv_weight=0.45)
        # Central bay horizontal spandrels + vertical mullions (3 cols x 3 rows)
        t_cols = (-0.21, 0.00, 0.21)
        t_rows = (1.14, 1.48, 1.82)
        for ci, wx in enumerate(t_cols):
            for ri, wz in enumerate(t_rows):
                # Front middle row softly warm amber-lit, rest cold dark slate
                is_warm = (sy < 0 and ri == 1) or (sy > 0 and ri == 0 and ci == 2)
                _add_window_y(b, f"tw_{sy_tag}_{ci}_{ri}", wx, sy * 0.922, wz, sy, 0.15, 0.21, iron, gw if is_warm else gd, n_mull=1, uv_w=0.18)

    # Stepped penthouse crown (Z=2.42..2.60)
    b.add_box("tow_crown", (0.0, 0.0, 2.510), (1.00, 1.68, 0.180), conc, bevel=0.008, uv_weight=2.1)
    # Recessed inner crown roof pad (Z=2.602) clear of stepped rim
    b.add_box("tow_cr_par_F", (0.0, -0.80, 2.615), (1.00, 0.08, 0.036), conc, bevel=0.0, uv_weight=0.22)
    b.add_box("tow_cr_par_B", (0.0, 0.80, 2.615), (1.00, 0.08, 0.036), conc, bevel=0.0, uv_weight=0.22)
    b.add_box("tow_cr_par_L", (-0.46, 0.0, 2.615), (0.08, 1.52, 0.036), conc, bevel=0.0, uv_weight=0.24)
    b.add_box("tow_cr_par_R", (0.46, 0.0, 2.615), (0.08, 1.52, 0.036), conc, bevel=0.0, uv_weight=0.24)

    # Front (-Y) Vertical Golden-Amber Industrial Cross Plaque (STRICTLY ZERO Red Cross!)
    b.add_box("emblem_F_bz", (0.0, -0.928, 2.24), (0.48, 0.056, 0.48), mats["bezel_dark"], bevel=0.005, uv_weight=0.45)
    # Perimeter trim frame proud of bezel face
    b.add_box("emblem_F_tT", (0.0, -0.958, 2.465), (0.48, 0.018, 0.032), iron, bevel=0.0, uv_weight=0.06)
    b.add_box("emblem_F_tB", (0.0, -0.958, 2.015), (0.48, 0.018, 0.032), iron, bevel=0.0, uv_weight=0.06)
    b.add_box("emblem_F_tL", (-0.225, -0.958, 2.24), (0.032, 0.018, 0.42), iron, bevel=0.0, uv_weight=0.06)
    b.add_box("emblem_F_tR", (0.225, -0.958, 2.24), (0.032, 0.018, 0.42), iron, bevel=0.0, uv_weight=0.06)
    b.add_box("emblem_F_cv", (0.0, -0.962, 2.24), (0.115, 0.034, 0.34), mats["gold_cross"], bevel=0.004, uv_weight=0.28)
    b.add_box("emblem_F_ch", (0.0, -0.966, 2.24), (0.34, 0.034, 0.115), mats["gold_cross"], bevel=0.004, uv_weight=0.28)

    # Rooftop Horizontal Golden-Amber Industrial Cross Helipad (Z=2.60..2.652)
    b.add_box("helipad_bz", (0.0, 0.0, 2.612), (0.78, 1.18, 0.024), mats["bezel_dark"], bevel=0.0, uv_weight=1.1)
    b.add_box("helipad_rF", (0.0, -0.57, 2.626), (0.78, 0.036, 0.024), conc, bevel=0.0, uv_weight=0.14)
    b.add_box("helipad_rB", (0.0, 0.57, 2.626), (0.78, 0.036, 0.024), conc, bevel=0.0, uv_weight=0.14)
    b.add_box("helipad_rL", (-0.37, 0.0, 2.626), (0.036, 1.10, 0.024), conc, bevel=0.0, uv_weight=0.16)
    b.add_box("helipad_rR", (0.37, 0.0, 2.626), (0.036, 1.10, 0.024), conc, bevel=0.0, uv_weight=0.16)
    b.add_box("helipad_cv", (0.0, 0.0, 2.634), (0.165, 0.58, 0.028), mats["gold_cross"], bevel=0.003, uv_weight=0.35)
    b.add_box("helipad_ch", (0.0, 0.0, 2.638), (0.52, 0.165, 0.028), mats["gold_cross"], bevel=0.003, uv_weight=0.35)

    # Curved flanged exterior shoulder steam pipes hugging BOTH upper tower sides (±X)
    for sx_tag, sx in (("L", -1.0), ("R", 1.0)):
        for pi, py in enumerate((-0.44, -0.14)):
            b.add_swept_pipe(
                f"sh_pipe_{sx_tag}_{pi}",
                [(sx * 0.74, py, 1.94), (sx * 0.74, py, 2.26), (sx * 0.56, py, 2.26)],
                radius=0.052, segs=10, mat=pipe, flange_mat=iron,
                bend_radius=0.085, flanges=True, uv_weight=0.32,
            )
        # Roof-access ladder on tower side climbing from wing roof (Z=1.95) to crown (Z=2.45)
        ly_a, ly_b = 0.24, 0.40
        lx = sx * 0.64
        for l_tag, ly in (("A", ly_a), ("B", ly_b)):
            b.add_cyl_between(f"tlad_{sx_tag}_{l_tag}", (lx, ly, 1.95), (lx, ly, 2.48), 0.011, 0.011, 5, iron, uv_weight=0.04)
            b.add_cyl_between(f"tlad_gn_{sx_tag}_{l_tag}", (lx, ly, 2.48), (sx * 0.50, ly, 2.48), 0.010, 0.010, 5, iron, uv_weight=0.03)
        for ri in range(5):
            rz = 2.02 + ri * 0.10
            b.add_cyl_between(f"tlad_rg_{sx_tag}_{ri}", (lx, ly_a, rz), (lx, ly_b, rz), 0.008, 0.008, 5, pipe, uv_weight=0.02)

    # =====================================================================
    # 7. MAIN WING ROOFTOP SAFETY RAILINGS & 2x2-FAN HVAC UNITS
    # =====================================================================
    for sx_tag, sx in (("L", -1.0), ("R", 1.0)):
        x_in, x_out = sx * 0.62, sx * 1.80
        _add_railing_run(b, f"rail_F_{sx_tag}", (x_in, -0.78), (x_out, -0.78), 2.03, 0.125, 5, iron)
        _add_railing_run(b, f"rail_B_{sx_tag}", (x_in, 0.78), (x_out, 0.78), 2.03, 0.125, 5, iron)
        _add_railing_run(b, f"rail_O_{sx_tag}", (x_out, -0.72), (x_out, 0.72), 2.03, 0.125, 5, iron)
        _add_hvac_unit(b, f"hvac_{sx_tag}", sx * 1.32, 0.06, 1.950, steel, iron, mats["dark_bore"])

    # =====================================================================
    # 8. SCULPTED ORGANIC SNOW DRIFTS (clear of stairs & tunnel driveway!)
    # =====================================================================
    _add_step_snow_drift(b, "snow_wL_F", (-1.70, -0.72, 1.950), (-0.64, -0.72, 1.950), (0, 1, 0), 0.22, 0.048, 0.4, snow, 8, 5)
    _add_step_snow_drift(b, "snow_wR_F", (0.64, -0.72, 1.950), (1.70, -0.72, 1.950), (0, 1, 0), 0.22, 0.048, 1.2, snow, 8, 5)
    _add_step_snow_drift(b, "snow_wL_B", (-1.70, 0.72, 1.950), (-0.64, 0.72, 1.950), (0, -1, 0), 0.22, 0.046, 2.0, snow, 8, 5)
    _add_step_snow_drift(b, "snow_wR_B", (0.64, 0.72, 1.950), (1.70, 0.72, 1.950), (0, -1, 0), 0.22, 0.046, 2.7, snow, 8, 5)
    # Vestibule portico canopy snow drift
    _add_step_snow_drift(b, "snow_ent_F", (-0.44, -1.38, 0.908), (0.44, -1.38, 0.908), (0, 1, 0), 0.22, 0.042, 0.8, snow, 7, 5)
    # Clinic intake wing & rear annex drifts
    _add_step_snow_drift(b, "snow_cl_F", (-1.74, -1.32, 0.760), (-0.68, -1.32, 0.760), (0, 1, 0), 0.18, 0.036, 1.5, snow, 7, 5)
    _add_step_snow_drift(b, "snow_anx_B", (-0.42, 1.34, 0.840), (0.42, 1.34, 0.840), (0, -1, 0), 0.16, 0.034, 0.9, snow, 6, 5)
    # Ambulance portico lintel edge snow
    _add_step_snow_drift(b, "snow_amb_F", (0.72, -1.34, 0.908), (1.72, -1.34, 0.908), (0, 1, 0), 0.16, 0.034, 1.8, snow, 7, 5)
    _add_step_snow_drift(b, "snow_amb_B", (0.72, 1.34, 0.908), (1.72, 1.34, 0.908), (0, -1, 0), 0.16, 0.034, 2.4, snow, 7, 5)
    # Plinth base perimeter drifts (strictly clear of stairs & open tunnel!)
    _add_step_snow_drift(b, "snow_pl_cl", (-1.82, -1.45, 0.002), (-0.70, -1.45, 0.002), (0, -1, 0), 0.16, 0.056, 0.5, snow, 7, 5)
    _add_step_snow_drift(b, "snow_pl_L_F", (-1.92, -0.82, 0.002), (-1.92, -0.24, 0.002), (-1, 0, 0), 0.15, 0.054, 1.4, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_L_B", (-1.92,  0.24, 0.002), (-1.92,  0.82, 0.002), (-1, 0, 0), 0.15, 0.054, 1.8, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_R_F", (1.92, -0.82, 0.002), (1.92, -0.24, 0.002), (1, 0, 0), 0.15, 0.054, 2.2, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_R_B", (1.92,  0.24, 0.002), (1.92,  0.82, 0.002), (1, 0, 0), 0.15, 0.054, 2.6, snow, 5, 5)
    _add_step_snow_drift(b, "snow_pl_BL", (-1.82, 0.88, 0.002), (-0.64, 0.88, 0.002), (0, 1, 0), 0.15, 0.052, 0.9, snow, 7, 5)

    out_glb = b.finalize_and_bake(
        stem="bld_hospital",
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
    build_hero_hospital()
