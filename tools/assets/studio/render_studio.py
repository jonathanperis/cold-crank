#!/usr/bin/env python3
"""Headless Blender 5.3.0 4-angle studio turntable renderer (2x2 contact sheet, NumPy/bpy only).

Usage:
  blender --background --factory-startup --python tools/assets/studio/render_studio.py -- <out_dir> <stem1> [stem2 ...]
"""

import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
MESH_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")

TILE_W = 512
TILE_H = 384


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _setup_world_and_lights(radius: float):
    scene = bpy.context.scene
    engines = [item.identifier for item in scene.render.bl_rna.properties['engine'].enum_items]
    if 'BLENDER_EEVEE_NEXT' in engines:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    elif 'BLENDER_EEVEE' in engines:
        scene.render.engine = 'BLENDER_EEVEE'
    else:
        scene.render.engine = 'BLENDER_WORKBENCH'

    scene.render.resolution_x = TILE_W
    scene.render.resolution_y = TILE_H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    if hasattr(scene.view_settings, 'view_transform'):
        vt_items = [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
        scene.view_settings.view_transform = 'AgX' if 'AgX' in vt_items else 'Standard'

    world = bpy.data.worlds.new("ArcticStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.76, 0.81, 0.88, 1.0)
        bg.inputs[1].default_value = 1.15

    # Clean pale arctic studio floor plane
    bpy.ops.mesh.primitive_plane_add(size=max(24.0, radius * 12.0), location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("SnowFloor")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.79, 0.84, 0.90, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.92
    floor.data.materials.append(fmat)

    dist = max(6.0, radius * 3.0)
    key = bpy.data.lights.new("KeySun", 'SUN')
    key.energy = 3.8
    key.color = (1.0, 0.96, 0.90)
    key_obj = bpy.data.objects.new("KeySun", key)
    bpy.context.collection.objects.link(key_obj)
    key_obj.rotation_euler = (math.radians(52), 0.0, math.radians(-38))

    rim = bpy.data.lights.new("RimLight", 'AREA')
    rim.energy = 180.0 * max(1.0, radius * 0.6)
    rim.size = dist * 0.6
    rim.color = (0.68, 0.82, 1.0)
    rim_obj = bpy.data.objects.new("RimLight", rim)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (-dist * 0.8, dist * 0.9, dist * 0.6)
    rim_obj.rotation_euler = (rim_obj.location * -1.0).to_track_quat('-Z', 'Y').to_euler()


def _attach_studio_mat(obj):
    mat = bpy.data.materials.new("StudioAssetMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    # Leave layer_name empty so Blender reads the active imported glTF COLOR_0 attribute ("Color")!
    uv2 = nt.nodes.new("ShaderNodeUVMap")
    uv2.uv_map = "UVMap.001" if "UVMap.001" in [u.name for u in obj.data.uv_layers] else (obj.data.uv_layers[1].name if len(obj.data.uv_layers) > 1 else "")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.85

    nt.links.new(uv2.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(vcol.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(sep.outputs["X"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Metallic"].default_value = 0.25
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Warm glow where material alpha < 0.38 (lit windows, furnace, beacons)
    lt_node = nt.nodes.new("ShaderNodeMath")
    lt_node.operation = 'LESS_THAN'
    lt_node.inputs[1].default_value = 0.38
    nt.links.new(vcol.outputs["Alpha"], lt_node.inputs[0])
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Emission Color"])
    mul_em = nt.nodes.new("ShaderNodeMath")
    mul_em.operation = 'MULTIPLY'
    mul_em.inputs[1].default_value = 1.8
    nt.links.new(lt_node.outputs["Value"], mul_em.inputs[0])
    nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)


def render_stem(stem: str, out_dir: str):
    glb_path = os.path.join(MESH_DIR, f"{stem}.glb")
    if not os.path.isfile(glb_path):
        print(f"SKIP missing {glb_path}")
        return
    _clear_scene()
    bpy.ops.import_scene.gltf(filepath=glb_path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        return
    for o in meshes:
        _attach_studio_mat(o)

    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (bmin + bmax) * 0.5
    size = bmax - bmin
    radius = max(0.6, size.length * 0.5)

    _setup_world_and_lights(radius)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 45.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    views = [
        ("FRONT", (0.0, -radius * 3.1, center.z + radius * 0.25)),
        ("SIDE", (radius * 3.1, 0.0, center.z + radius * 0.25)),
        ("BACK", (0.0, radius * 3.1, center.z + radius * 0.25)),
        ("HERO", (radius * 2.15, -radius * 2.25, center.z + radius * 1.45)),
    ]

    tmp_dir = os.path.join(out_dir, "_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    # Assemble 2x2 grid in pure NumPy via bpy.data.images (no external PIL inside Blender!)
    canvas = np.ones((TILE_H * 2, TILE_W * 2, 4), dtype=np.float32)
    coords = [(1, 0), (1, 1), (0, 0), (0, 1)]  # Blender image origin is bottom-left!
    for idx, (label, pos) in enumerate(views):
        cam_obj.location = (center.x + pos[0], center.y + pos[1], pos[2])
        direction = center - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(tmp_dir, f"{stem}_{label}.png")
        bpy.context.scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(fp, check_existing=False)
        px = np.array(img.pixels[:], dtype=np.float32).reshape((TILE_H, TILE_W, 4))
        row, col = coords[idx]
        canvas[row * TILE_H:(row + 1) * TILE_H, col * TILE_W:(col + 1) * TILE_W, :] = px
        bpy.data.images.remove(img)

    # Crisp thin dark divider cross separating the 4 turntable views
    canvas[TILE_H - 2:TILE_H + 2, :, :3] = 0.08
    canvas[:, TILE_W - 2:TILE_W + 2, :3] = 0.08

    out_sheet = os.path.join(out_dir, f"{stem}_3d.png")
    sheet_img = bpy.data.images.new(f"sheet_{stem}", width=TILE_W * 2, height=TILE_H * 2, alpha=False)
    sheet_img.pixels.foreach_set(canvas.ravel())
    sheet_img.filepath_raw = out_sheet
    sheet_img.file_format = 'PNG'
    sheet_img.save()
    bpy.data.images.remove(sheet_img)
    print(f"RENDERED {out_sheet}")


def main():
    argv = sys.argv
    if "--" not in argv:
        raise SystemExit("Pass -- <out_dir> <stem1> [stem2 ...]")
    args = argv[argv.index("--") + 1:]
    out_dir = args[0]
    os.makedirs(out_dir, exist_ok=True)
    for stem in args[1:]:
        render_stem(stem, out_dir)


if __name__ == "__main__":
    main()
