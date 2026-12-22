#!/usr/bin/env python3
"""Bakes exact float32 orthographic camera depth maps + UV-space world position/normal
maps for depth-buffered multi-view camera projection onto bld_boiler v2.

Outputs in <bench_dir>:
  - ortho_depth_<view>.npy   (float32, 1024x1024, row-0 = TOP image row matching PIL!)
  - ortho_alpha_<view>.npy   (float32, 1024x1024, row-0 = TOP image row matching PIL!)
  - bake_pos.npy             (float32, 2048x2048x3, row-0 = BOTTOM matching Blender UV!)
  - bake_nrm.npy             (float32, 2048x2048x3, row-0 = BOTTOM matching Blender UV!)
  - bake_valid.npy           (bool,    2048x2048, True where valid UV surface baked)

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/bake_boiler_proj_guides.py -- <bench_dir>
"""

import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bench_dir = argv[0]
    blend_path = os.path.join(bench_dir, "bld_boiler_v2_base.blend")
    meta_path = os.path.join(bench_dir, "ortho_cams.json")
    cam_meta = json.load(open(meta_path, "r", encoding="utf-8"))

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.refresh_devices()
        if any(d.type == "METAL" for d in prefs.devices):
            for d in prefs.devices:
                d.use = (d.type == "METAL")
            scene.cycles.device = "GPU"
    except Exception:
        scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.samples = 1
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # Ensure pure Raw emissive depth material
    dmat = bpy.data.materials.new("DepthEmitMat")
    dmat.use_nodes = True
    nt = dmat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(geo.outputs["Position"], sub.inputs[0])
    nt.links.new(sub.outputs["Vector"], dot.inputs[0])
    nt.links.new(dot.outputs["Value"], comb.inputs["Red"])
    nt.links.new(dot.outputs["Value"], comb.inputs["Green"])
    nt.links.new(dot.outputs["Value"], comb.inputs["Blue"])
    nt.links.new(comb.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])

    # Assign DepthEmitMat for ortho depth renders
    obj.data.materials.clear()
    obj.data.materials.append(dmat)

    res = int(cam_meta["res"])
    center = Vector(cam_meta["center"])
    cam_data = bpy.data.cameras.new("DepthCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = float(cam_meta["ortho_scale"])
    cam_data.clip_start = 0.1
    cam_data.clip_end = 40.0
    cam = bpy.data.objects.new("DepthCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    # Disable AA filter jitter so depth edges stay exact
    scene.cycles.pixel_filter_type = "BOX"
    scene.cycles.filter_width = 0.01

    for vname, vinfo in cam_meta["views"].items():
        pos = Vector(vinfo["location"])
        direction = Vector(vinfo["dir"]).normalized()
        cam.location = pos
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        sub.inputs[1].default_value = (pos.x, pos.y, pos.z)
        dot.inputs[1].default_value = (direction.x, direction.y, direction.z)
        bpy.context.view_layer.update()

        exr_path = os.path.join(bench_dir, f"ortho_depth_{vname}.exr")
        scene.render.filepath = exr_path
        bpy.ops.render.render(write_still=True)

        exr_img = bpy.data.images.load(exr_path, check_existing=False)
        arr = np.array(exr_img.pixels[:], dtype=np.float32).reshape((res, res, 4))
        # Flip vertically so row-0 is TOP image row (matches PIL coordinates!)
        depth = arr[::-1, :, 0].copy()
        alpha = arr[::-1, :, 3].copy()
        depth[alpha < 0.5] = 999.0
        np.save(os.path.join(bench_dir, f"ortho_depth_{vname}.npy"), depth)
        np.save(os.path.join(bench_dir, f"ortho_alpha_{vname}.npy"), alpha)
        bpy.data.images.remove(exr_img)
        print(f"[GUIDES] depth {vname}: valid={(alpha >= 0.5).sum()} min={depth[alpha >= 0.5].min():.3f} max={depth[alpha >= 0.5].max():.3f}")

    # Bake 2048x2048 float32 world Position & world Normal onto UVMap!
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.data.uv_layers.active_index = 0
    obj.data.uv_layers[0].active_render = True

    b_res = 2048
    scene.render.bake.margin = 8
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = True

    def _bake_geo_vec(socket_name: str, out_prefix: str):
        im = bpy.data.images.new(out_prefix, width=b_res, height=b_res, alpha=True, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        # Fill sentinel so alpha distinguishes valid UV islands from empty gutter
        init = np.zeros((b_res, b_res, 4), dtype=np.float32)
        im.pixels.foreach_set(init.ravel())

        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(geo.outputs[socket_name], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = im
        nt.nodes.active = tex_n

        bpy.ops.object.bake(type="EMIT", use_clear=True)
        arr = np.array(im.pixels[:], dtype=np.float32).reshape((b_res, b_res, 4))
        vec = arr[:, :, :3].copy()
        valid = arr[:, :, 3] > 0.5
        np.save(os.path.join(bench_dir, f"{out_prefix}.npy"), vec)
        bpy.data.images.remove(im)
        return valid

    valid = _bake_geo_vec("Position", "bake_pos")
    _bake_geo_vec("Normal", "bake_nrm")
    np.save(os.path.join(bench_dir, "bake_valid.npy"), valid)
    print(f"[GUIDES] baked UV pos/nrm {b_res}x{b_res} valid_pct={valid.mean() * 100.0:.1f}%")


if __name__ == "__main__":
    main()
