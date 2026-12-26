#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #48: Chemical Fire Plume (`part_fire_plume`).

Matches docs/concepts/assets/part_fire_plume_turnaround.jpg 1:1:
rounded molten base, sinuous S-curving billowing flame tongues, wide roaring depth in SIDE,
and thick curled soot-dark apex hook (not straight spikes or garlic petals).
Note: Historical Option A studio sculpt preserved for archival reference. The runtime `.glb` was
pruned in Wave 2A and replaced in live gameplay (`WorldRenderer`) by M7 volumetric billboard quads
(`vfx_fire.gdshader`); `verify_m4_headless.gd` now validates `47` runtime `.glb`s.
Orientation:
  - -Y = FRONT, +Y = BACK, +Z = UP, base strictly grounded at Z = 0.000
Target bounds: X ~ [-0.58, +0.60], Y ~ [-0.44, +0.44], Z = [0.000, ~1.64].
Emissive core (emit_strength = 1.0 to avoid Cycles [1,1,1] white clamp), non-emissive charred soot tips.

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_part_fire_plume.py
"""

import math
import os
import sys
import tempfile
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_fire_mat():
    """Procedural vertical + radial chemical flame shader (sRGB hue preserved, emit_strength = 1.0)."""
    mat = bpy.data.materials.new("Mat_FirePlume_Flame")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    z_div = nt.nodes.new("ShaderNodeMath")
    z_div.operation = "DIVIDE"
    z_div.inputs[1].default_value = 1.56
    nt.links.new(sep.outputs["Z"], z_div.inputs[0])

    x2 = nt.nodes.new("ShaderNodeMath")
    x2.operation = "MULTIPLY"
    nt.links.new(sep.outputs["X"], x2.inputs[0])
    nt.links.new(sep.outputs["X"], x2.inputs[1])
    y2 = nt.nodes.new("ShaderNodeMath")
    y2.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Y"], y2.inputs[0])
    nt.links.new(sep.outputs["Y"], y2.inputs[1])
    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(x2.outputs["Value"], r2.inputs[0])
    nt.links.new(y2.outputs["Value"], r2.inputs[1])
    r = nt.nodes.new("ShaderNodeMath")
    r.operation = "SQRT"
    nt.links.new(r2.outputs["Value"], r.inputs[0])
    r_div = nt.nodes.new("ShaderNodeMath")
    r_div.operation = "DIVIDE"
    r_div.inputs[1].default_value = 0.68
    nt.links.new(r.outputs["Value"], r_div.inputs[0])

    nz_off = nt.nodes.new("ShaderNodeMath")
    nz_off.operation = "SUBTRACT"
    nz_off.inputs[1].default_value = 0.5
    nt.links.new(noise.outputs["Fac"], nz_off.inputs[0])
    nz_amp = nt.nodes.new("ShaderNodeMath")
    nz_amp.operation = "MULTIPLY"
    nz_amp.inputs[1].default_value = 0.30
    nt.links.new(nz_off.outputs["Value"], nz_amp.inputs[0])

    z_wt = nt.nodes.new("ShaderNodeMath")
    z_wt.operation = "MULTIPLY"
    z_wt.inputs[1].default_value = 0.92
    nt.links.new(z_div.outputs["Value"], z_wt.inputs[0])
    r_wt = nt.nodes.new("ShaderNodeMath")
    r_wt.operation = "MULTIPLY"
    r_wt.inputs[1].default_value = 0.28
    nt.links.new(r_div.outputs["Value"], r_wt.inputs[0])

    loss = nt.nodes.new("ShaderNodeMath")
    loss.operation = "ADD"
    nt.links.new(z_wt.outputs["Value"], loss.inputs[0])
    nt.links.new(r_wt.outputs["Value"], loss.inputs[1])

    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.10
    nt.links.new(loss.outputs["Value"], inv.inputs[1])

    heat = nt.nodes.new("ShaderNodeMath")
    heat.operation = "ADD"
    heat.use_clamp = True
    nt.links.new(inv.outputs["Value"], heat.inputs[0])
    nt.links.new(nz_amp.outputs["Value"], heat.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "LINEAR"
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.016, 0.014, 0.015, 1.0)
    e1 = cr.elements[1]
    e1.position = 0.26
    e1.color = (0.036, 0.024, 0.020, 1.0)
    e2 = cr.elements.new(0.42)
    e2.color = (0.28, 0.038, 0.008, 1.0)
    e3 = cr.elements.new(0.62)
    e3.color = (0.86, 0.16, 0.012, 1.0)
    e4 = cr.elements.new(0.82)
    e4.color = (0.98, 0.56, 0.06, 1.0)
    e5 = cr.elements.new(0.96)
    e5.color = (1.00, 0.84, 0.22, 1.0)
    nt.links.new(heat.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    em_gate = nt.nodes.new("ShaderNodeMapRange")
    em_gate.clamp = True
    em_gate.inputs["From Min"].default_value = 0.34
    em_gate.inputs["From Max"].default_value = 0.72
    em_gate.inputs["To Min"].default_value = 0.0
    em_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(heat.outputs["Value"], em_gate.inputs["Value"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(em_gate.outputs["Result"], bsdf.inputs["Emission Strength"])
    return mat


def _loft_flame_tongue(b: HeroSceneBuilder, name: str, spine_pts, rx_vals, ry_vals,
                       twist_rad: float, n_circ: int, mat, fluted_amp: float = 0.08,
                       fluted_freq: int = 4, wave_phase: float = 0.0, uv_weight: float = 1.0,
                       cap_base: bool = True):
    """Loft a smooth billowing organic S-curved flame tongue using parallel transport frames."""
    bm = bmesh.new()
    rings = []
    n_seg = len(spine_pts)

    # Parallel transport frame avoids sudden flipping/pinching on tight S-curves!
    prev_t = (Vector(spine_pts[1]) - Vector(spine_pts[0])).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(prev_t.y) < 0.82 else Vector((1.0, 0.0, 0.0))
    u_ax = prev_t.cross(ref).normalized()
    v_ax = prev_t.cross(u_ax).normalized()

    for k in range(n_seg):
        p = Vector(spine_pts[k])
        if k == 0:
            tangent = prev_t
        elif k == n_seg - 1:
            tangent = (p - Vector(spine_pts[k - 1])).normalized()
        else:
            tangent = (Vector(spine_pts[k + 1]) - Vector(spine_pts[k - 1])).normalized()

        if k > 0:
            dq = prev_t.rotation_difference(tangent)
            u_ax = (dq @ u_ax).normalized()
            v_ax = tangent.cross(u_ax).normalized()
            prev_t = tangent

        t = k / max(1, n_seg - 1)
        tw = twist_rad * t
        ct, st = math.cos(tw), math.sin(tw)
        tu = u_ax * ct + v_ax * st
        tv = -u_ax * st + v_ax * ct

        rx = rx_vals[k]
        ry = ry_vals[k]
        if k == n_seg - 1 and rx < 0.009 and ry < 0.009:
            tip = bm.verts.new(p)
            rings.append([tip])
        else:
            ring = []
            # Subtle billowing pinch/swell along length so silhouettes feel gaseous, not tubular
            swell = 1.0 + 0.14 * math.sin(t * math.pi * 2.5 + wave_phase)
            for i in range(n_circ):
                ang = (2.0 * math.pi * i) / n_circ
                flute = 1.0 + fluted_amp * math.sin(ang * fluted_freq + t * 5.8 + wave_phase) * (1.0 - 0.35 * t)
                local = tu * (math.cos(ang) * rx * swell * flute) + tv * (math.sin(ang) * ry * swell * flute)
                vp = p + local
                if vp.z < 0.0:
                    vp.z = 0.0
                ring.append(bm.verts.new(vp))
            rings.append(ring)

    for k in range(n_seg - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r1) == 1:
            tip = r1[0]
            for i in range(n_circ):
                j = (i + 1) % n_circ
                bm.faces.new((r0[i], r0[j], tip))
        else:
            for i in range(n_circ):
                j = (i + 1) % n_circ
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    if cap_base and len(rings[0]) >= 3:
        bm.faces.new(list(reversed(rings[0])))

    b._finish_bm(name, bm, mat, smooth_angle_deg=88.0, uv_weight=uv_weight)


def _sample_s_curve(pts_ctrl, max_rx, max_ry, steps=12, base_scale=0.68, tip_round=0.0):
    """Evaluate a Catmull-Rom-like multi-point smooth curve (4+ control points for true S-bends)."""
    c = [Vector(p) for p in pts_ctrl]
    n_seg = len(c) - 1
    pts, rxs, rys = [], [], []
    for i in range(steps):
        t = i / (steps - 1)
        f = t * n_seg
        seg = min(int(f), n_seg - 1)
        lt = f - seg
        p0 = c[max(0, seg - 1)]
        p1 = c[seg]
        p2 = c[seg + 1]
        p3 = c[min(n_seg, seg + 2)]
        # Catmull-Rom spline
        t2, t3 = lt * lt, lt * lt * lt
        pos = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * lt
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        if pos.z < 0.0:
            pos.z = 0.0
        pts.append(pos)
        if i == steps - 1:
            rxs.append(max_rx * tip_round)
            rys.append(max_ry * tip_round)
        else:
            # Rounded full belly that holds volume through mid-upper flame before curling to a taper
            belly = math.sin(min(1.0, t * 1.15) * math.pi * 0.85)
            prof = base_scale * (1.0 - t) ** 0.55 + (1.0 - base_scale) * max(0.0, belly)
            if t > 0.72:
                k_tip = (t - 0.72) / 0.28
                prof *= (1.0 - (1.0 - tip_round) * (k_tip ** 1.45))
            rxs.append(max_rx * max(0.06, prof))
            rys.append(max_ry * max(0.06, prof))
    return pts, rxs, rys


def build_hero_part_fire_plume():
    reset_scene()
    tmp_dir = os.path.join(tempfile.gettempdir(), "coldcrank_part_fire_plume_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    create_bunker_materials(tmp_dir)
    fire_mat = _make_fire_mat()

    b = HeroSceneBuilder("part_fire_plume")

    # 1. Rounded glowing molten base bowl anchoring everything seamlessly (zero sharp bottom corners!)
    bowl_pts, bowl_rx, bowl_ry = _sample_s_curve(
        [(0.0, 0.0, 0.00), (0.01, -0.01, 0.16), (-0.01, 0.01, 0.38), (0.02, 0.00, 0.64), (0.00, 0.01, 0.88)],
        0.38, 0.34, steps=12, base_scale=0.68, tip_round=0.14,
    )
    _loft_flame_tongue(b, "molten_base", bowl_pts, bowl_rx, bowl_ry, twist_rad=0.45,
                       n_circ=16, mat=fire_mat, fluted_amp=0.06, fluted_freq=5, wave_phase=0.3, uv_weight=2.4)

    # 2. Central fluid billowing S-curved core rising into the chunky curling soot-dark apex hook
    core_pts, core_rx, core_ry = _sample_s_curve(
        [(0.00, 0.00, 0.16), (-0.06, 0.02, 0.56), (0.08, -0.03, 0.96), (0.04, 0.04, 1.28),
         (0.16, -0.02, 1.48), (0.28, 0.02, 1.64)],
        0.29, 0.25, steps=16, base_scale=0.80, tip_round=0.0,
    )
    _loft_flame_tongue(b, "apex_s_core", core_pts, core_rx, core_ry, twist_rad=0.55,
                       n_circ=14, mat=fire_mat, fluted_amp=0.05, fluted_freq=4, wave_phase=1.1,
                       uv_weight=2.0, cap_base=False)

    # 3. Gentle fluid billowing flame curls (smooth rising waves, zero harsh zigzag elbows!)
    s_tongues = [
        # (name, control_pts, rx, ry, twist, steps, n_circ, flute, phase, uv_w)
        ("t_soot_crown",
         [(-0.04, 0.06, 0.42), (-0.18, 0.12, 0.80), (-0.14, 0.08, 1.14), (-0.18, 0.02, 1.40), (-0.06, -0.02, 1.54)],
         0.21, 0.19, -0.45, 14, 12, 0.06, 2.0, 1.15),
        # Upper-left billowing flame wing sweeping smoothly outward then curving upward
        ("t_left_wing",
         [(-0.14, -0.02, 0.22), (-0.34, -0.06, 0.54), (-0.46, 0.02, 0.84), (-0.42, 0.05, 1.10), (-0.46, 0.02, 1.32)],
         0.19, 0.15, 0.50, 14, 12, 0.05, 0.7, 0.92),
        # Lower-left flaring curl
        ("t_left_flare",
         [(-0.18, 0.04, 0.10), (-0.36, 0.08, 0.30), (-0.48, -0.02, 0.54), (-0.44, -0.04, 0.74), (-0.48, 0.00, 0.90)],
         0.15, 0.12, -0.45, 12, 10, 0.05, 1.8, 0.65),
        # Upper-right sweeping S-wing matching turnaround right flank flare
        ("t_right_wing",
         [(0.16, 0.02, 0.20), (0.36, 0.06, 0.50), (0.48, -0.02, 0.80), (0.44, -0.04, 1.06), (0.50, 0.00, 1.26)],
         0.19, 0.15, -0.50, 14, 12, 0.05, 2.5, 0.92),
        # Lower-right curling lick
        ("t_right_flare",
         [(0.18, -0.06, 0.10), (0.36, -0.10, 0.28), (0.46, 0.02, 0.48), (0.42, 0.04, 0.68), (0.46, 0.02, 0.82)],
         0.14, 0.12, 0.45, 12, 10, 0.05, 0.4, 0.58),
        # Front fluid flame tongue crossing core face (-Y depth for roaring SIDE!)
        ("t_front_billow",
         [(0.04, -0.14, 0.12), (-0.08, -0.30, 0.42), (0.04, -0.32, 0.72), (-0.04, -0.24, 0.98), (0.04, -0.16, 1.20)],
         0.19, 0.15, 0.50, 14, 12, 0.05, 1.3, 0.82),
        # Front-right wrapping ember lick
        ("t_front_right",
         [(0.12, -0.14, 0.08), (0.28, -0.26, 0.36), (0.26, -0.24, 0.64), (0.32, -0.16, 0.88), (0.24, -0.08, 1.06)],
         0.15, 0.12, -0.45, 12, 10, 0.05, 3.0, 0.64),
        # Front-left curling inner ember
        ("t_front_left",
         [(-0.14, -0.12, 0.08), (-0.28, -0.24, 0.32), (-0.24, -0.24, 0.58), (-0.28, -0.14, 0.80), (-0.18, -0.08, 0.96)],
         0.15, 0.12, 0.45, 12, 10, 0.05, 0.9, 0.62),
        # Rear billowing S-curl (+Y depth matching turnaround BACK & SIDE!)
        ("t_back_billow",
         [(-0.04, 0.16, 0.14), (0.10, 0.32, 0.46), (-0.06, 0.34, 0.78), (0.04, 0.26, 1.08), (-0.04, 0.16, 1.32)],
         0.19, 0.15, -0.50, 14, 12, 0.05, 2.2, 0.88),
        # Rear-left broad flame curl
        ("t_back_left",
         [(-0.14, 0.14, 0.10), (-0.30, 0.28, 0.40), (-0.26, 0.24, 0.68), (-0.32, 0.14, 0.94), (-0.22, 0.08, 1.14)],
         0.16, 0.13, 0.45, 12, 10, 0.05, 1.5, 0.68),
        # Rear-right sweeping plume
        ("t_back_right",
         [(0.14, 0.14, 0.10), (0.30, 0.26, 0.38), (0.24, 0.22, 0.66), (0.30, 0.12, 0.90), (0.20, 0.06, 1.10)],
         0.16, 0.13, -0.45, 12, 10, 0.05, 0.2, 0.66),
    ]
    for name, cpts, rx, ry, tw, stp, nc, fl, ph, uw in s_tongues:
        pts, rxs, rys = _sample_s_curve(cpts, rx, ry, steps=stp, base_scale=0.64, tip_round=0.0)
        _loft_flame_tongue(b, name, pts, rxs, rys, twist_rad=tw, n_circ=nc, mat=fire_mat,
                           fluted_amp=fl, fluted_freq=4, wave_phase=ph, uv_weight=uw, cap_base=False)

    # Gentle Laplacian smoothing across each organic tongue eliminates elbow facets completely
    for obj, _, _ in b.parts:
        mod = obj.modifiers.new("Smooth", "SMOOTH")
        mod.factor = 0.5
        mod.iterations = 4
        with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
            bpy.ops.object.modifier_apply(modifier=mod.name)

    out_glb = b.finalize_and_bake(
        stem="part_fire_plume",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.32,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_part_fire_plume()
