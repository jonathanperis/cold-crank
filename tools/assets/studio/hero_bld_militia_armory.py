#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #25: Militia Armory (`bld_militia_armory`).

Matches docs/concepts/assets/bld_militia_armory_turnaround.jpg 1:1, strictly grounded at Z=0.000
and cleanly inside ±2.15 × ±2.15 m collision bounds (~3.44 × 2.94 × 3.58 m):
  - Two-tier stepped square poured-concrete plinth + wide front entry steps
  - Heavy pyramidal-battered brutalist concrete vault body
  - Recessed upper clerestory collar with twin wide steel louver grilles on all 4 sides
  - Overhanging beveled concrete parapet crown & recessed roof deck with snow corner drifts
  - Projecting front blast portal with heavy riveted double-leaf iron doors, centered caged
    warm-amber bulkhead lantern & flanking 3-course burlap sandbag stacks
  - Right-side (+X) concrete loading dock with coping lip & 3 stacked olive-drab ammo crates
  - Rear-right rooftop cast-iron stove smokestack (4 grounded rain-cap struts!) & curved
    gooseneck iron roof-access ladder
  - Tight perimeter Arctic snow drifts around plinth edges

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_militia_armory.py
"""

import math
import os
import random
import sys
import tempfile
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_mat(name: str, base_color, roughness: float = 0.85, metallic: float = 0.02,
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


def _add_tube(bm: bmesh.types.BMesh, pts, radius: float, sides: int = 6):
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        pp = pts[max(0, i - 1)]
        pn = pts[min(n - 1, i + 1)]
        tang = (pn - pp).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((1.0, 0.0, 0.0))
        u_ax = tang.cross(up).normalized()
        v_ax = tang.cross(u_ax).normalized()
        rings.append([
            bm.verts.new(p + (u_ax * math.cos(2.0 * math.pi * s / sides)
                              + v_ax * math.sin(2.0 * math.pi * s / sides)) * radius)
            for s in range(sides)
        ])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r1[s], r1[sn], r0[sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _add_sandbag_stack(b: HeroSceneBuilder, name: str, x0: float, x1: float,
                       y_mid: float, z_base: float, burlap, seed: int):
    rng = random.Random(seed)
    bm_sb = bmesh.new()
    span = x1 - x0
    courses = [(0.000, 0.130, 3), (0.125, 0.126, 3), (0.246, 0.122, 3)]
    for dz, h, count in courses:
        bw = span / max(1.0, count - 0.18)
        for i in range(count):
            frac = (i + 0.5) / float(count)
            x = x0 + frac * span + rng.uniform(-0.008, 0.008)
            y = y_mid + rng.uniform(-0.012, 0.012)
            z = z_base + dz + h * 0.48
            tmp = bmesh.new()
            bmesh.ops.create_cube(tmp, size=1.0)
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=0.28, segments=1, affect="EDGES", clamp_overlap=True)
            rot = Matrix.Rotation(rng.uniform(-0.06, 0.06), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "X")
            bmesh.ops.transform(tmp, matrix=Matrix.Translation((x, y, z)) @ rot @ Matrix.Diagonal((bw * 0.94, 0.21, h, 1.0)), verts=tmp.verts)
            me_t = bpy.data.meshes.new("_sb_arm")
            tmp.to_mesh(me_t)
            tmp.free()
            bm_sb.from_mesh(me_t)
            bpy.data.meshes.remove(me_t)
    bmesh.ops.recalc_face_normals(bm_sb, faces=bm_sb.faces)
    b._finish_bm(f"sandbag_{name}", bm_sb, burlap, smooth_angle_deg=55.0, uv_weight=0.55)


def _add_louver_grille(b: HeroSceneBuilder, name: str, center, size_wh, axis: str,
                       sign: float, steel, iron, dark_rec):
    cx, cy, cz = center
    w, h = size_wh
    if axis == "Y":
        b.add_box(f"{name}_back", (cx, cy + sign * 0.01, cz), (w, 0.04, h), dark_rec, bevel=0.0, uv_weight=0.16)
        b.add_box(f"{name}_top", (cx, cy + sign * 0.025, cz + h * 0.5), (w + 0.04, 0.05, 0.026), steel, bevel=0.003, uv_weight=0.14)
        b.add_box(f"{name}_bot", (cx, cy + sign * 0.025, cz - h * 0.5), (w + 0.04, 0.05, 0.026), steel, bevel=0.003, uv_weight=0.14)
        b.add_box(f"{name}_L", (cx - w * 0.5, cy + sign * 0.025, cz), (0.028, 0.05, h), steel, bevel=0.003, uv_weight=0.12)
        b.add_box(f"{name}_R", (cx + w * 0.5, cy + sign * 0.025, cz), (0.028, 0.05, h), steel, bevel=0.003, uv_weight=0.12)
        for li in range(3):
            zl = cz - 0.052 + li * 0.052
            b.add_box(f"{name}_bl_{li}", (cx, cy + sign * 0.032, zl), (w - 0.04, 0.032, 0.018), iron, rot=(sign * 0.25, 0.0, 0.0), bevel=0.0, uv_weight=0.10)
    else:
        b.add_box(f"{name}_back", (cx + sign * 0.01, cy, cz), (0.04, w, h), dark_rec, bevel=0.0, uv_weight=0.16)
        b.add_box(f"{name}_top", (cx + sign * 0.025, cy, cz + h * 0.5), (0.05, w + 0.04, 0.026), steel, bevel=0.003, uv_weight=0.14)
        b.add_box(f"{name}_bot", (cx + sign * 0.025, cy, cz - h * 0.5), (0.05, w + 0.04, 0.026), steel, bevel=0.003, uv_weight=0.14)
        b.add_box(f"{name}_L", (cx + sign * 0.025, cy - w * 0.5, cz), (0.05, 0.028, h), steel, bevel=0.003, uv_weight=0.12)
        b.add_box(f"{name}_R", (cx + sign * 0.025, cy + w * 0.5, cz), (0.05, 0.028, h), steel, bevel=0.003, uv_weight=0.12)
        for li in range(3):
            zl = cz - 0.052 + li * 0.052
            b.add_box(f"{name}_bl_{li}", (cx + sign * 0.032, cy, zl), (0.032, w - 0.04, 0.018), iron, rot=(0.0, -sign * 0.25, 0.0), bevel=0.0, uv_weight=0.10)


def _add_gooseneck_ladder(b: HeroSceneBuilder, cx: float, iron):
    """Unified manifold gooseneck roof-access ladder climbing rear (+Y) wall onto roof deck."""
    bm = bmesh.new()
    hw = 0.11
    for sx in (-1.0, 1.0):
        x = cx + sx * hw
        pts = [
            Vector((x, 1.12, 1.56)),
            Vector((x, 1.29, 1.56)),
            Vector((x, 1.29, 2.38)),
            Vector((x, 1.26, 2.47)),
            Vector((x, 1.17, 2.52)),
            Vector((x, 1.05, 2.52)),
            Vector((x, 0.96, 2.46)),
            Vector((x, 0.94, 2.36)),
            Vector((x, 0.94, 2.18)),
        ]
        _add_tube(bm, pts, 0.012, 6)
        # Wall stand-off brackets
        for zb in (1.66, 1.98, 2.24):
            _add_tube(bm, [Vector((x, 1.04 if zb < 1.94 else 1.18, zb)), Vector((x, 1.29, zb))], 0.009, 5)
    for zr in (1.66, 1.82, 1.98, 2.14, 2.28):
        _add_tube(bm, [Vector((cx - hw, 1.29, zr)), Vector((cx + hw, 1.29, zr))], 0.009, 5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm("rear_gooseneck_ladder", bm, iron, smooth_angle_deg=48.0, uv_weight=0.38)


def _add_snow_drift(b: HeroSceneBuilder, name: str, p0, p1, outward, depth: float,
                    peak_h: float, phase: float, snow, n_len: int = 8):
    v0, v1 = Vector(p0), Vector(p1)
    out = Vector(outward).normalized()
    up = Vector((0.0, 0.0, 1.0))
    bm = bmesh.new()
    rings = []
    for i in range(n_len):
        t = 0.02 + 0.96 * (i / float(n_len - 1))
        bp = v0.lerp(v1, t)
        env = max(0.08, (math.sin(math.pi * t) ** 0.78) * (0.76 + 0.24 * math.sin(3.0 * math.pi * t + phase)))
        pts = [
            bp - out * 0.008 - up * 0.002,
            bp - out * 0.004 + up * (peak_h * env),
            bp + out * (depth * env * 0.45) + up * (peak_h * env * 0.72),
            bp + out * (depth * env * 0.80) + up * (peak_h * env * 0.30),
            bp + out * (depth * env) - up * 0.002,
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(n_len - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(5):
            jn = (j + 1) % 5
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, snow, smooth_angle_deg=65.0, uv_weight=0.38)


def build_hero_militia_armory(tmp_dir: str | None = None):
    reset_scene()
    if tmp_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="coldcrank_armory_")
    os.makedirs(tmp_dir, exist_ok=True)

    create_bunker_materials(tmp_dir)
    conc = _make_mat("Mat_Armory_Concrete", (0.25, 0.26, 0.27), roughness=0.88, metallic=0.02)
    dark_rec = _make_mat("Mat_Armory_DarkRecess", (0.045, 0.048, 0.055), roughness=0.92, metallic=0.02)
    steel = _make_mat("Mat_Armory_Steel", (0.068, 0.072, 0.078), roughness=0.56, metallic=0.45)
    iron = _make_mat("Mat_Armory_Iron", (0.048, 0.048, 0.050), roughness=0.66, metallic=0.42)
    olive = _make_mat("Mat_Armory_Olive", (0.145, 0.168, 0.122), roughness=0.66, metallic=0.28)
    burlap = _make_mat("Mat_Armory_Sandbag", (0.30, 0.27, 0.18), roughness=0.94, metallic=0.0)
    snow = _make_mat("Mat_Armory_Snow", (0.68, 0.73, 0.78), roughness=0.92, metallic=0.0)
    lantern_glow = _make_mat(
        "Mat_Armory_Lantern", (0.96, 0.56, 0.16), roughness=0.22, metallic=0.0,
        emit_color=(0.96, 0.56, 0.16), emit_strength=2.4,
    )

    b = HeroSceneBuilder("StudioHero_bld_militia_armory")

    # 1. Two-tier stepped square concrete plinth + front steps (Z=0.000..0.240)
    b.add_box("plinth_lo", (0.0, 0.0, 0.060), (3.44, 3.44, 0.120), conc, bevel=0.012, uv_weight=1.00)
    b.add_box("plinth_hi", (0.0, 0.0, 0.180), (3.12, 3.12, 0.120), conc, bevel=0.012, uv_weight=0.95)
    # Wide front entry steps (offset 2 mm below plinth heights -> zero Z-fighting!)
    b.add_box("step_lo", (0.0, -1.74, 0.059), (1.48, 0.34, 0.118), conc, bevel=0.009, uv_weight=0.52)
    b.add_box("step_hi", (0.0, -1.52, 0.178), (1.44, 0.30, 0.118), conc, bevel=0.009, uv_weight=0.52)

    # 2. Pyramidal-battered brutalist concrete vault body (Z=0.240..1.660)
    b.add_trapezoid("vault_body", (0.0, 0.0, 0.950), (2.62, 2.62), (2.16, 2.16), 1.420, conc, bevel=0.018, uv_weight=1.35)

    # 3. Recessed upper clerestory louver collar + twin wide steel louver grilles on all 4 sides
    b.add_box("collar_core", (0.0, 0.0, 1.800), (2.10, 2.10, 0.280), conc, bevel=0.008, uv_weight=0.88)
    for sx in (-0.48, 0.48):
        _add_louver_grille(b, f"lv_F_{sx:.2f}", (sx, -1.05, 1.800), (0.72, 0.20), "Y", -1.0, steel, iron, dark_rec)
        _add_louver_grille(b, f"lv_B_{sx:.2f}", (sx, 1.05, 1.800), (0.72, 0.20), "Y", 1.0, steel, iron, dark_rec)
        _add_louver_grille(b, f"lv_L_{sx:.2f}", (-1.05, sx, 1.800), (0.72, 0.20), "X", -1.0, steel, iron, dark_rec)
        _add_louver_grille(b, f"lv_R_{sx:.2f}", (1.05, sx, 1.800), (0.72, 0.20), "X", 1.0, steel, iron, dark_rec)

    # 4. Overhanging beveled parapet crown & recessed roof deck (Z=1.940..2.320)
    b.add_trapezoid("crown_flare", (0.0, 0.0, 1.990), (2.12, 2.12), (2.40, 2.40), 0.100, conc, bevel=0.014, uv_weight=0.85)
    b.add_box("roof_slab", (0.0, 0.0, 2.110), (2.38, 2.38, 0.140), conc, bevel=0.012, uv_weight=1.00)
    b.add_box("par_F", (0.0, -1.11, 2.250), (2.40, 0.18, 0.140), conc, bevel=0.012, uv_weight=0.58)
    b.add_box("par_B", (0.0, 1.11, 2.250), (2.40, 0.18, 0.140), conc, bevel=0.012, uv_weight=0.58)
    b.add_box("par_L", (-1.11, 0.0, 2.250), (0.18, 2.04, 0.140), conc, bevel=0.012, uv_weight=0.55)
    b.add_box("par_R", (1.11, 0.0, 2.250), (0.18, 2.04, 0.140), conc, bevel=0.012, uv_weight=0.55)

    # 5. Front (-Y) projecting blast portal, double iron doors, warm caged lantern & sandbags
    b.add_box("portal_jL", (-0.54, -1.31, 0.740), (0.20, 0.40, 1.00), conc, bevel=0.012, uv_weight=0.45)
    b.add_box("portal_jR", (0.54, -1.31, 0.740), (0.20, 0.40, 1.00), conc, bevel=0.012, uv_weight=0.45)
    b.add_box("portal_hdr", (0.0, -1.32, 1.320), (1.30, 0.44, 0.16), conc, bevel=0.014, uv_weight=0.55)
    b.add_box("portal_back", (0.0, -1.24, 0.740), (0.90, 0.08, 1.00), dark_rec, bevel=0.0, uv_weight=0.22)
    for side in (-1.0, 1.0):
        dx = side * 0.215
        b.add_box(f"bdoor_{'R' if side > 0 else 'L'}", (dx, -1.335, 0.720), (0.41, 0.046, 0.95), steel, bevel=0.006, uv_weight=0.55)
        b.add_box(f"bdoor_bar_{'R' if side > 0 else 'L'}", (dx, -1.362, 0.720), (0.36, 0.018, 0.06), iron, bevel=0.002, uv_weight=0.16)
        b.add_box(f"bdoor_hdl_{'R' if side > 0 else 'L'}", (side * 0.075, -1.368, 0.720), (0.032, 0.026, 0.13), iron, bevel=0.002, uv_weight=0.12)
        for hz in (0.40, 1.04):
            b.add_cylinder(f"bdoor_hg_{side:.0f}_{hz:.2f}", (side * 0.41, -1.362, hz), 0.020, 0.020, 0.09, 8, iron, uv_weight=0.12)

    # Caged warm bulkhead lantern centered on portal lintel (protected_sphere=[0.0, -1.565, 1.295])
    b.add_box("lantern_hood", (0.0, -1.545, 1.335), (0.14, 0.065, 0.055), iron, bevel=0.005, uv_weight=0.18)
    bm_lg = bmesh.new()
    bmesh.ops.create_uvsphere(bm_lg, u_segments=10, v_segments=8, radius=0.048,
                              matrix=Matrix.Translation((0.0, -1.565, 1.295)))
    b._finish_bm("lantern_bulb", bm_lg, lantern_glow, smooth_angle_deg=65.0, uv_weight=0.35)
    bm_cg = bmesh.new()
    for rot_a in (0.0, math.pi * 0.5):
        pts = [
            Vector((math.sin(t) * 0.058 * math.cos(rot_a),
                    -1.565 - math.sin(t) * 0.058 * math.sin(rot_a),
                    1.295 + math.cos(t) * 0.058))
            for t in [i * math.pi / 8.0 for i in range(9)]
        ]
        _add_tube(bm_cg, pts, 0.005, 4)
    b._finish_bm("lantern_cage", bm_cg, iron, smooth_angle_deg=45.0, uv_weight=0.15)

    # Twin 3-course burlap sandbag stacks flanking blast portal
    _add_sandbag_stack(b, "FL", -1.32, -0.68, -1.45, 0.240, burlap, seed=41)
    _add_sandbag_stack(b, "FR", 0.68, 1.32, -1.45, 0.240, burlap, seed=73)

    # 6. Right (+X) concrete loading dock & 3 stacked olive-drab military ammo crates
    b.add_box("dock_base", (1.36, 0.0, 0.410), (0.50, 1.72, 0.340), conc, bevel=0.010, uv_weight=0.68)
    b.add_box("dock_lip", (1.39, 0.0, 0.608), (0.56, 1.78, 0.056), conc, bevel=0.009, uv_weight=0.58)
    b.add_box("crate_1", (1.44, 0.32, 0.724), (0.24, 0.30, 0.176), olive, rot=(0, 0, 0.06), bevel=0.008, uv_weight=0.35)
    b.add_box("crate_2", (1.46, 0.65, 0.724), (0.24, 0.30, 0.176), olive, rot=(0, 0, -0.05), bevel=0.008, uv_weight=0.35)
    b.add_box("crate_3", (1.45, 0.48, 0.896), (0.22, 0.28, 0.168), olive, rot=(0, 0, 0.11), bevel=0.008, uv_weight=0.32)

    # 7. Rear-right rooftop cast-iron stove smokestack (4 grounded struts!) + gooseneck ladder
    sx, sy = 0.44, 0.44
    b.add_cylinder("stk_base", (sx, sy, 2.230), 0.22, 0.185, 0.10, 12, iron, uv_weight=0.35)
    b.add_cylinder("stk_pipe", (sx, sy, 2.510), 0.155, 0.150, 0.46, 12, iron, uv_weight=0.58)
    b.add_cylinder("stk_collar", (sx, sy, 2.710), 0.195, 0.195, 0.055, 12, steel, uv_weight=0.25)
    bm_st = bmesh.new()
    for si in range(4):
        a = math.radians(45.0 + si * 90.0)
        p0 = Vector((sx + math.cos(a) * 0.145, sy + math.sin(a) * 0.145, 2.720))
        p1 = Vector((sx + math.cos(a) * 0.175, sy + math.sin(a) * 0.175, 2.865))
        _add_tube(bm_st, [p0, p1], 0.015, 6)
    b._finish_bm("stk_struts", bm_st, iron, smooth_angle_deg=45.0, uv_weight=0.24)
    b.add_cylinder("stk_cap", (sx, sy, 2.890), 0.235, 0.045, 0.10, 12, iron, uv_weight=0.45)

    _add_gooseneck_ladder(b, 0.66, iron)

    # 8. Sculpted Arctic snow cushions on roof parapet corners + tight perimeter plinth drifts
    _add_snow_drift(b, "sn_par_F", (-1.14, -1.11, 2.318), (0.35, -1.11, 2.318), (0, 1, 0), 0.20, 0.056, 0.5, snow, 8)
    _add_snow_drift(b, "sn_par_FL", (-1.11, -1.14, 2.318), (-1.11, -0.15, 2.318), (1, 0, 0), 0.20, 0.058, 1.4, snow, 7)
    _add_snow_drift(b, "sn_par_BL", (-1.11, 0.15, 2.318), (-1.11, 1.14, 2.318), (1, 0, 0), 0.20, 0.056, 2.1, snow, 7)
    _add_snow_drift(b, "sn_par_B", (-1.14, 1.11, 2.318), (0.30, 1.11, 2.318), (0, -1, 0), 0.20, 0.054, 0.9, snow, 7)
    _add_snow_drift(b, "sn_par_FR", (0.45, -1.11, 2.318), (1.14, -1.11, 2.318), (0, 1, 0), 0.22, 0.054, 2.8, snow, 6)
    _add_snow_drift(b, "sn_par_R", (1.11, -1.14, 2.318), (1.11, 0.15, 2.318), (-1, 0, 0), 0.20, 0.054, 1.7, snow, 7)

    # Tight lower plinth perimeter drifts (leaving front entry steps clear!)
    _add_snow_drift(b, "sn_lo_FL", (-1.68, -1.72, 0.002), (-0.78, -1.72, 0.002), (0, -1, 0), 0.18, 0.062, 0.6, snow, 6)
    _add_snow_drift(b, "sn_lo_FR", (0.78, -1.72, 0.002), (1.68, -1.72, 0.002), (0, -1, 0), 0.18, 0.062, 1.8, snow, 6)
    _add_snow_drift(b, "sn_lo_L", (-1.72, -1.62, 0.002), (-1.72, 1.62, 0.002), (-1, 0, 0), 0.21, 0.068, 1.1, snow, 9)
    _add_snow_drift(b, "sn_lo_R", (1.72, -1.62, 0.002), (1.72, 1.62, 0.002), (1, 0, 0), 0.20, 0.064, 2.5, snow, 9)
    _add_snow_drift(b, "sn_lo_B", (-1.62, 1.72, 0.002), (1.62, 1.72, 0.002), (0, 1, 0), 0.21, 0.066, 0.4, snow, 9)

    out_glb = b.finalize_and_bake(
        stem="bld_militia_armory",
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
    build_hero_militia_armory()
