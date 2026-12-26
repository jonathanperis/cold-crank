#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #49: Diesel Smoke Puff (`part_smoke_puff`).

Matches docs/concepts/assets/part_smoke_puff_turnaround.jpg 1:1:
asymmetrical diagonal billowing cauliflower soot cloud sculpted with Blender BALL metaballs
(heavy upper-left crown, thick central-front billowing cluster, curled lower-right trailing tail).
Note: Historical Option A studio sculpt preserved for archival reference. The runtime `.glb` was
pruned in Wave 2A and replaced in live gameplay (`WorldRenderer`) by M7 volumetric billboard quads
(`vfx_smoke.gdshader`); `verify_m4_headless.gd` now validates `47` runtime `.glb`s.
Orientation:
  - -Y = FRONT, +Y = BACK, +Z = UP, grounded at Z = 0.000 by finalize_and_bake()
Target bounds: ~1.50 m wide (X) x 0.90 m deep (Y) x ~0.88-1.05 m tall (Z).
Strictly non-emissive (has_emit=False), ultra-matte charcoal soot (roughness=0.96, metallic=0.00).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_part_smoke_puff.py
"""

import os
import sys
import tempfile
import bpy
import bmesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _make_smoke_mat():
    """Ultra-matte non-emissive diesel charcoal soot material with soft multi-scale variation."""
    mat = bpy.data.materials.new("Mat_SmokePuff_Soot")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.4
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.25
    cr.elements[0].color = (0.022, 0.024, 0.026, 1.0)
    cr.elements[1].position = 0.78
    cr.elements[1].color = (0.075, 0.080, 0.085, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def build_hero_part_smoke_puff():
    reset_scene()
    tmp_dir = os.path.join(tempfile.gettempdir(), "coldcrank_part_smoke_puff_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    create_bunker_materials(tmp_dir)
    smoke_mat = _make_smoke_mat()

    b = HeroSceneBuilder("part_smoke_puff")

    # Dense overlapping BALL metaballs forming a solid plump diagonal cauliflower cloud (zero air holes!)
    lobes = [
        # Heavy billowing upper-left crown (X in [-0.62, -0.05], Z in [0.42, 0.96])
        (-0.34, 0.02, 0.78, 0.30),
        (-0.50, 0.04, 0.66, 0.27),
        (-0.20, 0.12, 0.82, 0.25),
        (-0.44, -0.12, 0.70, 0.24),
        (-0.58, -0.02, 0.52, 0.23),
        (-0.26, -0.14, 0.64, 0.26),
        (-0.14, 0.04, 0.68, 0.28),
        (-0.36, 0.18, 0.58, 0.25),
        (-0.56, 0.10, 0.44, 0.20),
        # Solid inner core bridging crown & lower belly (eliminates any see-through gap!)
        (-0.34, 0.00, 0.46, 0.30),
        (-0.46, 0.00, 0.44, 0.26),
        (-0.20, 0.00, 0.46, 0.30),
        (-0.24, 0.06, 0.34, 0.25),
        # Thick protruding central-front billowing cluster
        (0.02, -0.10, 0.48, 0.30),
        (-0.10, -0.24, 0.40, 0.25),
        (-0.24, -0.22, 0.28, 0.22),
        (0.14, -0.20, 0.34, 0.24),
        (0.18, 0.06, 0.56, 0.28),
        (0.04, 0.18, 0.52, 0.25),
        (-0.08, 0.00, 0.28, 0.27),
        (0.08, -0.06, 0.22, 0.24),
        (0.28, 0.10, 0.44, 0.23),
        (-0.34, -0.04, 0.28, 0.24),
        # Plump curled lower-right trailing tail (matching rounded turnaround curl, zero ginger fingers!)
        (0.32, -0.04, 0.32, 0.24),
        (0.46, 0.02, 0.28, 0.22),
        (0.58, 0.00, 0.26, 0.20),
        (0.66, 0.04, 0.36, 0.19),
        (0.44, -0.12, 0.22, 0.19),
        (0.24, -0.14, 0.22, 0.20),
        (0.54, 0.12, 0.36, 0.18),
        # Secondary cauliflower crest puffs
        (-0.30, 0.06, 0.94, 0.19),
        (-0.46, -0.06, 0.84, 0.17),
        (-0.14, -0.26, 0.54, 0.18),
        (0.22, -0.18, 0.50, 0.18),
        (0.14, 0.22, 0.68, 0.18),
        (-0.46, 0.18, 0.44, 0.19),
        (0.00, -0.32, 0.30, 0.16),
        (0.36, 0.18, 0.32, 0.17),
        (-0.20, -0.10, 0.16, 0.17),
    ]

    mb = bpy.data.metaballs.new("SmokeMeta")
    mb.resolution = 0.036
    mb.render_resolution = 0.036
    mb.threshold = 0.60
    mb_obj = bpy.data.objects.new("SmokeMeta", mb)
    bpy.context.collection.objects.link(mb_obj)

    for x, y, z, r in lobes:
        el = mb.elements.new(type="BALL")
        el.co = (x, y, z)
        el.radius = r
        el.stiffness = 2.0

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = mb_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj, depsgraph=depsgraph)
    mesh.name = "part_smoke_puff_smoke_cloud"
    cloud_obj = bpy.data.objects.new("smoke_cloud", mesh)
    bpy.context.collection.objects.link(cloud_obj)
    bpy.data.objects.remove(mb_obj, do_unlink=True)
    bpy.data.metaballs.remove(mb, do_unlink=True)

    # Collapse-decimate cleanly under 5,600 tris + gentle Laplacian smooth for velvety round lobes!
    bm_chk = bmesh.new()
    bm_chk.from_mesh(cloud_obj.data)
    bmesh.ops.triangulate(bm_chk, faces=bm_chk.faces)
    raw_tris = len(bm_chk.faces)
    bm_chk.free()
    if raw_tris > 5800:
        dec = cloud_obj.modifiers.new("Decimate", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = 5500.0 / float(raw_tris)
        with bpy.context.temp_override(object=cloud_obj, active_object=cloud_obj, selected_objects=[cloud_obj]):
            bpy.ops.object.modifier_apply(modifier=dec.name)
    sm = cloud_obj.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.5
    sm.iterations = 3
    with bpy.context.temp_override(object=cloud_obj, active_object=cloud_obj, selected_objects=[cloud_obj]):
        bpy.ops.object.modifier_apply(modifier=sm.name)

    bm = bmesh.new()
    bm.from_mesh(cloud_obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = True
    bm.normal_update()
    bm.to_mesh(cloud_obj.data)
    final_tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)
    bm.free()

    cloud_obj.data.materials.clear()
    cloud_obj.data.materials.append(smoke_mat)
    print(f"[SMOKE_META] raw_tris={raw_tris} final_tris={final_tris}")
    b.parts.append((cloud_obj, False, 1.0))

    out_glb = b.finalize_and_bake(
        stem="part_smoke_puff",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.38,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_part_smoke_puff()
