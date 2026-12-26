#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #47: Modular Overhead Pipe Segment (`part_pipe_segment`).

Matches docs/concepts/assets/part_pipe_segment_turnaround.jpg 1:1.
Orientation & modularity invariant (SimBridgeNode.cs ARTICULATED_GLB_MAP[4], EmitOrthogonalPipeRun at Y=2.28m):
  - EXACT X span: [-0.500, +0.500] (1.000 m modular unit tiled seamlessly end-to-end along X & Z!)
  - Main pipe centerline strictly at (Y=0.000, Z=0.000)
  - -Y = FRONT (central antique-brass collar & upright enamel analog pressure gauge)
  - +Y = BACK, +Z = UP, saddle bracket rests at Z = -0.232
Target bounds: X = [-0.500, +0.500], Y ~ [-0.24, +0.23], Z ~ [-0.232, +0.23] (legacy [-0.500,-0.231,-0.295]..[0.500,0.203,0.323]).
Strictly non-emissive (has_emit=False).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_part_pipe_segment.py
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

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, make_gauge_dial_png, reset_scene


def _make_mat(name: str, base_color, roughness: float = 0.74, metallic: float = 0.42):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _make_dial_mat(tmp_dir: str):
    dial_png = os.path.join(tmp_dir, "pipe_seg_dial.png")
    bimg = make_gauge_dial_png(dial_png, size=512, needle_frac=0.62)
    mat = bpy.data.materials.new("Mat_PipeSeg_Dial")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "DialUV"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bimg
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def _add_hollow_annulus_x(b: HeroSceneBuilder, name: str, x0: float, x1: float,
                          r_out: float, r_in: float, segs: int, mat_ext, mat_inner=None,
                          uv_weight: float = 0.8):
    """Hollow cylindrical ring along X with clean outer & optional recessed dark-bore inner faces."""
    bm = bmesh.new()
    vo0, vo1, vi0, vi1 = [], [], [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        cy, sz = math.cos(a), math.sin(a)
        vo0.append(bm.verts.new((x0, cy * r_out, sz * r_out)))
        vo1.append(bm.verts.new((x1, cy * r_out, sz * r_out)))
        vi0.append(bm.verts.new((x0, cy * r_in, sz * r_in)))
        vi1.append(bm.verts.new((x1, cy * r_in, sz * r_in)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((vo0[i], vo1[i], vo1[j], vo0[j]))
        bm.faces.new((vo0[j], vi0[j], vi0[i], vo0[i]))
        bm.faces.new((vo1[i], vi1[i], vi1[j], vo1[j]))
        if mat_inner is None:
            bm.faces.new((vi0[j], vi1[j], vi1[i], vi0[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat_ext, smooth_angle_deg=32.0, uv_weight=uv_weight)

    if mat_inner is not None:
        bm_i = bmesh.new()
        ri0, ri1 = [], []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            cy, sz = math.cos(a), math.sin(a)
            ri0.append(bm_i.verts.new((x0 + 0.001, cy * r_in, sz * r_in)))
            ri1.append(bm_i.verts.new((x1 - 0.001, cy * r_in, sz * r_in)))
        for i in range(segs):
            j = (i + 1) % segs
            bm_i.faces.new((ri0[j], ri1[j], ri1[i], ri0[i]))
        # Explicitly orient open-cylinder bore normals INWARD toward (x, 0, 0)
        # Bypass b._finish_bm because bmesh.ops.recalc_face_normals flips open tubes outward!
        bm_i.normal_update()
        for f in bm_i.faces:
            fc = f.calc_center_median()
            inward = Vector((0.0, -fc.y, -fc.z))
            if f.normal.dot(inward) < 0.0:
                f.normal_flip()
            f.smooth = True
        for e in bm_i.edges:
            e.smooth = True
        mesh_i = bpy.data.meshes.new(f"{b.name}_{name}_bore")
        bm_i.to_mesh(mesh_i)
        bm_i.free()
        obj_i = bpy.data.objects.new(f"{name}_bore", mesh_i)
        bpy.context.collection.objects.link(obj_i)
        obj_i.data.materials.append(mat_inner)
        b.parts.append((obj_i, False, 0.35))


def _add_flange_bolts_x(b: HeroSceneBuilder, name: str, x_face: float, r_ring: float, count: int, mat):
    bm = bmesh.new()
    for i in range(count):
        a = (2.0 * math.pi * i) / count + math.pi / count
        m = (
            Matrix.Translation((x_face, math.cos(a) * r_ring, math.sin(a) * r_ring))
            @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        )
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.017, radius2=0.017, depth=0.014, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._finish_bm(name, bm, mat, smooth_angle_deg=20.0, uv_weight=0.08)


def build_hero_part_pipe_segment():
    reset_scene()
    tmp_dir = os.path.join(tempfile.gettempdir(), "coldcrank_part_pipe_segment_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    create_bunker_materials(tmp_dir)

    gunmetal = _make_mat("Mat_PipeSeg_Gunmetal", (0.28, 0.30, 0.32), roughness=0.74, metallic=0.44)
    dark_iron = _make_mat("Mat_PipeSeg_DarkIron", (0.17, 0.18, 0.20), roughness=0.78, metallic=0.38)
    brass = _make_mat("Mat_PipeSeg_Brass", (0.58, 0.45, 0.24), roughness=0.58, metallic=0.62)
    soot_bore = _make_mat("Mat_PipeSeg_SootBore", (0.006, 0.006, 0.006), roughness=0.96, metallic=0.02)
    dial_mat = _make_dial_mat(tmp_dir)

    b = HeroSceneBuilder("part_pipe_segment")

    # 1. Main open hollow riveted steel pipe (EXACT X in [-0.500, +0.500], centerline Y=0, Z=0!)
    _add_hollow_annulus_x(b, "pipe_main", -0.498, 0.498, 0.146, 0.116, 24, gunmetal, soot_bore, uv_weight=3.0)

    # Twin 8-bolt double-stepped end flanges ending flush at EXACT X = -0.500 and X = +0.500
    # Inner flange bore r_in = 0.122 (+6mm outside pipe bore 0.116) -> ZERO coplanar Z-fighting teeth!
    # Bolts protrude proudly from ±0.486 to ±0.500 (zero coplanar black bolt caps!)
    for sign, tag in ((-1.0, "L"), (1.0, "R")):
        xa = sign * 0.438
        xb = sign * 0.486
        _add_hollow_annulus_x(b, f"flange_outer_{tag}", min(xa, xb), max(xa, xb), 0.228, 0.122, 24,
                              dark_iron, soot_bore, uv_weight=0.72)
        ga = sign * 0.486
        gb = sign * 0.500
        _add_hollow_annulus_x(b, f"flange_gasket_{tag}", min(ga, gb), max(ga, gb), 0.162, 0.122, 24,
                              gunmetal, None, uv_weight=0.18)
        # Inner stepped reinforcement collar behind flange
        x2a = sign * 0.408
        x2b = sign * 0.438
        _add_hollow_annulus_x(b, f"flange_step_{tag}", min(x2a, x2b), max(x2a, x2b), 0.172, 0.145, 24,
                              gunmetal, None, uv_weight=0.28)
        # 8 chunky hex bolts protruding cleanly on inner & outer flange faces
        _add_flange_bolts_x(b, f"bolts_in_{tag}", sign * 0.427, 0.194, 8, gunmetal)
        _add_flange_bolts_x(b, f"bolts_out_{tag}", sign * 0.493, 0.194, 8, gunmetal)

    # Raised clamping seam bands at X = ±0.355 and ±0.165
    for bx in (-0.355, -0.165, 0.165, 0.355):
        _add_hollow_annulus_x(b, f"clamp_{bx:.3f}", bx - 0.018, bx + 0.018, 0.158, 0.144, 22,
                              dark_iron, None, uv_weight=0.14)

    # Horizontal riveted weld seam strips along -Y and +Y flanks
    bm_rv = bmesh.new()
    for side in (-1.0, 1.0):
        st = "F" if side < 0 else "B"
        b.add_box(f"seam_{st}", (0.0, side * 0.148, 0.0), (0.86, 0.012, 0.022), dark_iron, bevel=0.002, uv_weight=0.08)
        for rx in (-0.39, -0.29, -0.22, -0.12, 0.12, 0.22, 0.29, 0.39):
            bmesh.ops.create_icosphere(bm_rv, subdivisions=1, radius=0.009,
                                       matrix=Matrix.Translation((rx, side * 0.152, 0.0)))
    bmesh.ops.recalc_face_normals(bm_rv, faces=bm_rv.faces)
    b._finish_bm("seam_rivets", bm_rv, gunmetal, smooth_angle_deg=45.0, uv_weight=0.04)

    # 2. Central weathered antique-brass pressure collar band + upright analog gauge on -Y (FRONT)
    _add_hollow_annulus_x(b, "brass_collar", -0.070, 0.070, 0.168, 0.145, 24, brass, None, uv_weight=0.65)
    for rx in (-0.064, 0.064):
        _add_hollow_annulus_x(b, f"brass_rim_{rx:.3f}", rx - 0.012, rx + 0.012, 0.178, 0.145, 24,
                              brass, None, uv_weight=0.14)
    # Gauge stem + upright enamel pressure gauge dial facing -Y (FRONT) with guaranteed world +Z UP!
    b.add_cylinder("gauge_boss", (0.0, -0.172, 0.0), 0.036, 0.032, 0.036, 12, brass,
                   rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.06)
    g_r = 0.068
    b.add_cylinder("pipe_gauge_body", (0.0, -0.163, 0.0), g_r * 1.15, g_r * 1.10, 0.068, 20, brass,
                   rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.006, uv_weight=1.4)
    bm_d = bmesh.new()
    uv_l = bm_d.loops.layers.uv.new("DialUV")
    dy_dial = -0.219
    d_verts = []
    for i in range(20):
        a = 2.0 * math.pi * (i / 20.0)
        d_verts.append(bm_d.verts.new((math.cos(a) * g_r * 0.94, dy_dial, math.sin(a) * g_r * 0.94)))
    df = bm_d.faces.new(d_verts)
    for loop in df.loops:
        co = loop.vert.co
        # Looking along +Y (from FRONT -Y toward origin): +X is viewer's RIGHT, +Z is UP
        loop[uv_l].uv = (0.5 + co.x / (g_r * 1.92), 0.5 + co.z / (g_r * 1.92))
    bm_d.normal_update()
    df.normal_update()
    if df.normal.y > 0.0:
        bmesh.ops.reverse_faces(bm_d, faces=[df])
    df.smooth = False
    dm = bpy.data.meshes.new("part_pipe_segment_pipe_gauge_dial")
    bm_d.to_mesh(dm)
    bm_d.free()
    d_obj = bpy.data.objects.new("pipe_gauge_dial", dm)
    bpy.context.collection.objects.link(d_obj)
    d_obj.data.materials.append(dial_mat)
    b.parts.append((d_obj, True, 2.8))

    # 3. Twin-leg bolted steel saddle cradle underneath (base grounded strictly at Z=-0.232)
    b.add_box("saddle_base", (0.0, 0.0, -0.218), (0.425, 0.285, 0.028), dark_iron, bevel=0.004, uv_weight=0.45)
    # Twin vertical cradle walls supporting underside of pipe at X = ±0.145
    for sx in (-0.145, 0.145):
        b.add_box(f"saddle_leg_{sx:.3f}", (sx, 0.0, -0.172), (0.048, 0.255, 0.088), dark_iron,
                  bevel=0.004, uv_weight=0.22)
        b.add_box(f"saddle_web_{sx:.3f}", (sx + (0.042 if sx > 0 else -0.042), 0.0, -0.178),
                  (0.048, 0.036, 0.072), gunmetal, rot=(0.0, -0.52 if sx > 0 else 0.52, 0.0),
                  bevel=0.002, uv_weight=0.05)
    # Horizontal cross-plate connecting cradle legs below brass collar
    b.add_box("saddle_mid", (0.0, 0.0, -0.188), (0.26, 0.235, 0.036), gunmetal, bevel=0.003, uv_weight=0.16)
    # 4 hex anchor bolts on saddle base flange corners
    bm_ab = bmesh.new()
    for ax in (-0.182, 0.182):
        for ay in (-0.112, 0.112):
            bmesh.ops.create_cone(bm_ab, cap_ends=True, cap_tris=False, segments=6,
                                  radius1=0.015, radius2=0.015, depth=0.020,
                                  matrix=Matrix.Translation((ax, ay, -0.200)))
    bmesh.ops.recalc_face_normals(bm_ab, faces=bm_ab.faces)
    b._finish_bm("saddle_bolts", bm_ab, gunmetal, smooth_angle_deg=20.0, uv_weight=0.04)

    out_glb = b.finalize_and_bake(
        stem="part_pipe_segment",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.36,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_part_pipe_segment()
