#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #21: Rail Track Segment (`bld_rail_track`).

Matches docs/concepts/assets/bld_rail_track_turnaround.jpg 1:1 and welds seamlessly end-to-end
with Asset #20 (`bld_train_station`) and `LayRailLine` 1-tile spacing:
  - Seamless 1-tile X-axis span (X=-0.505..+0.505, 5 mm weld margin on both ends)
  - Trapezoidal crushed-gravel ballast embankment (Z=0.000..0.110, Y=±0.880 -> ±0.720)
    with organic interior shoulder undulation + low-poly scattered shoulder stones
  - 3 alternating sleepers (0.333 m pitch): weathered creosote timber at X=±0.333 and
    chamfered precast concrete tie at X=0.000 (top Z=0.160)
  - Bolted dark-iron tie-plates, outer rail clips, raised square bolt/spike heads &
    mid-span bolted rail-web fishplates (X=±0.167)
  - Twin heavy brushed steel I-section rails at Y=±0.420, railhead Z=0.240 (exact match
    to bld_train_station!)
  - Sculpted organic Arctic snow drifts banked along both outer ballast slopes
  - Strictly non-emissive (has_emit=False)

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_rail_track.py
"""

import math
import os
import random
import sys
import tempfile
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_mat(name: str, base_color, roughness: float = 0.80, metallic: float = 0.05):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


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
        env = max(0.10, (math.sin(math.pi * t) ** 0.72) * (0.78 + 0.22 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.02 - up * 0.002,
            bp - out * 0.01 + up * (peak_h * env),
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
    b._finish_bm(name, bm, mat_snow, smooth_angle_deg=65.0, uv_weight=0.55)


def _add_ballast_bed(b: HeroSceneBuilder, mat_ballast):
    """Multi-segment sloped gravel ballast embankment welcoming seamless X=±0.505 tile welds."""
    xs = [-0.505, -0.34, -0.17, 0.0, 0.17, 0.34, 0.505]
    rings = []
    for xi, x in enumerate(xs):
        wob = 0.0 if xi in (0, len(xs) - 1) else 0.014 * math.sin(xi * 2.1)
        wob2 = 0.0 if xi in (0, len(xs) - 1) else 0.012 * math.cos(xi * 1.7)
        prof = [
            (x, -0.880 + wob, 0.0),
            (x, 0.880 + wob2, 0.0),
            (x, 0.720 + wob2 * 0.6, 0.110),
            (x, -0.720 + wob * 0.6, 0.110),
        ]
        rings.append([b_v for b_v in prof])
    bm = bmesh.new()
    v_rings = [[bm.verts.new(p) for p in r] for r in rings]
    for i in range(len(v_rings) - 1):
        r0, r1 = v_rings[i], v_rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("rail_ballast", bm, mat_ballast, smooth_angle_deg=28.0, uv_weight=3.8)


def _add_ballast_stones(b: HeroSceneBuilder, mat_ballast):
    """Subtle low-poly angular crushed-gravel stones tucked along upper gravel shoulders (clear of snow & weld seams)."""
    rng = random.Random(2107)
    bm = bmesh.new()
    for _ in range(36):
        sx = rng.uniform(-0.44, 0.44)
        side = -1.0 if rng.random() < 0.5 else 1.0
        sy = side * rng.uniform(0.56, 0.72)
        sz = 0.106
        r = rng.uniform(0.015, 0.026)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        yaw = rng.uniform(0.0, math.tau)
        cy, sya = math.cos(yaw), math.sin(yaw)
        for v in res["verts"]:
            px = v.co.x * rng.uniform(0.8, 1.25)
            py = v.co.y * rng.uniform(0.8, 1.25)
            pz = v.co.z * 0.55
            v.co = Vector((sx + px * cy - py * sya, sy + px * sya + py * cy, sz + pz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("ballast_stones", bm, mat_ballast, smooth_angle_deg=18.0, uv_weight=0.85)


def build_hero_rail_track():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_rail_track_v2_")
    mats = create_bunker_materials(tmp_dir)

    mats["ballast"] = _make_mat("Mat_Rail_Ballast", (0.28, 0.27, 0.26), roughness=0.96, metallic=0.02)
    mats["timber"] = _make_mat("Mat_Rail_Timber", (0.26, 0.18, 0.11), roughness=0.90, metallic=0.02)
    mats["conc_tie"] = _make_mat("Mat_Rail_Conc_Tie", (0.50, 0.49, 0.46), roughness=0.90, metallic=0.02)
    mats["rail_steel"] = _make_mat("Mat_Rail_Steel", (0.34, 0.36, 0.38), roughness=0.46, metallic=0.68)

    b = HeroSceneBuilder("bld_rail_track")
    iron = mats["iron"]
    snow = mats["snow"]

    # 1. Crushed gravel ballast embankment & shoulder stones
    _add_ballast_bed(b, mats["ballast"])
    _add_ballast_stones(b, mats["ballast"])

    # 2. Alternating weathered timber (X=±0.333) and precast concrete (X=0.000) sleepers (top Z=0.160)
    for si, sx in enumerate((-0.333, 0.0, 0.333)):
        if si == 1:
            b.add_box("sleeper_conc", (sx, 0.0, 0.131), (0.156, 1.34, 0.058), mats["conc_tie"], bevel=0.008, uv_weight=1.15)
        else:
            b.add_box(f"sleeper_wd_{si}", (sx, 0.0, 0.132), (0.148, 1.32, 0.056), mats["timber"], bevel=0.005, uv_weight=1.05)

        # Bolted dark-iron tie-plates, rail clips & 4 square spike heads at both rails (Y=±0.420)
        for ry_tag, ry in (("L", -0.420), ("R", 0.420)):
            b.add_box(f"tp_{si}_{ry_tag}", (sx, ry, 0.161), (0.180, 0.180, 0.014), iron, bevel=0.0, uv_weight=0.18)
            for c_tag, sy_c in (("in", -1.0), ("out", 1.0)):
                b.add_box(f"clip_{si}_{ry_tag}_{c_tag}", (sx, ry + sy_c * 0.068, 0.178), (0.048, 0.032, 0.022), iron, bevel=0.0, uv_weight=0.04)
                for bx_s in (-1.0, 1.0):
                    b.add_box(f"spk_{si}_{ry_tag}_{c_tag}_{int(bx_s)}", (sx + bx_s * 0.064, ry + sy_c * 0.072, 0.176),
                              (0.022, 0.022, 0.016), iron, bevel=0.0, uv_weight=0.02)

    # 3. Twin heavy steel I-section rails (seamless X=-0.505..+0.505, Y=±0.420, exact Z=0.240!)
    for ry_tag, ry in (("L", -0.420), ("R", 0.420)):
        b.add_box(f"rail_ft_{ry_tag}", (0.0, ry, 0.169), (1.010, 0.112, 0.018), iron, bevel=0.0, uv_weight=0.68)
        b.add_box(f"rail_wb_{ry_tag}", (0.0, ry, 0.197), (1.010, 0.034, 0.038), iron, bevel=0.0, uv_weight=0.42)
        b.add_box(f"rail_hd_{ry_tag}", (0.0, ry, 0.228), (1.010, 0.072, 0.024), mats["rail_steel"], bevel=0.003, uv_weight=0.72)
        # Mid-span bolted rail-web fishplates (X=±0.167)
        for fi, fx in enumerate((-0.167, 0.167)):
            for s_tag, sy_s in (("in", -1.0), ("out", 1.0)):
                b.add_box(f"fp_{ry_tag}_{fi}_{s_tag}", (fx, ry + sy_s * 0.025, 0.197), (0.110, 0.016, 0.030), iron, bevel=0.0, uv_weight=0.04)
                for b_off in (-0.032, 0.032):
                    b.add_box(f"fpb_{ry_tag}_{fi}_{s_tag}_{b_off:+.2f}", (fx + b_off, ry + sy_s * 0.036, 0.197),
                              (0.014, 0.010, 0.014), iron, bevel=0.0, uv_weight=0.01)

    # 4. Sculpted organic Arctic snow drifts banked cleanly outside upper ballast edge (zero slits!)
    _add_step_snow_drift(b, "snow_sl_F", (-0.49, -0.785, 0.002), (0.49, -0.785, 0.002), (0, -1, 0), 0.19, 0.088, 0.5, snow, 9, 5)
    _add_step_snow_drift(b, "snow_sl_B", (-0.49, 0.785, 0.002), (0.49, 0.785, 0.002), (0, 1, 0), 0.19, 0.086, 2.0, snow, 9, 5)

    out_glb = b.finalize_and_bake(
        stem="bld_rail_track",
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
    build_hero_rail_track()
