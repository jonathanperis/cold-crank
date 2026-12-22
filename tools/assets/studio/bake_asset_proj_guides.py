#!/usr/bin/env python3
"""Generalized float32 BOX-filtered orthographic depth & UV-space world Pos/Norm baker.

Usage:
  blender --background --factory-startup --python-exit-code 1 \
    --python tools/assets/studio/bake_asset_proj_guides.py -- --asset <stem> --bench <dir>
"""

import argparse
import json
import os
import sys
import tempfile
import bpy
import numpy as np
from mathutils import Vector


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset", required=True)
    parser.add_argument("--bench", default="")
    parser.add_argument("--bake-res", type=int, default=2048)
    args = parser.parse_args(argv)

    stem = args.asset
    bench_dir = args.bench or os.path.join(tempfile.gettempdir(), f"coldcrank_{stem}_bench")
    blend_path = os.path.join(bench_dir, f"{stem}_v2_base.blend")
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

    obj.data.materials.clear()
    obj.data.materials.append(dmat)

    res = int(cam_meta["res"])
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
        depth = arr[::-1, :, 0].copy()
        alpha = arr[::-1, :, 3].copy()
        depth[alpha < 0.5] = 999.0
        np.save(os.path.join(bench_dir, f"ortho_depth_{vname}.npy"), depth)
        np.save(os.path.join(bench_dir, f"ortho_alpha_{vname}.npy"), alpha)
        bpy.data.images.remove(exr_img)
        valid_d = depth[alpha >= 0.5]
        print(f"[GUIDES] {stem} depth {vname}: valid={(alpha >= 0.5).sum()} min={valid_d.min():.3f} max={valid_d.max():.3f}")

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.data.uv_layers.active_index = 0
    obj.data.uv_layers[0].active_render = True

    b_res = args.bake_res
    scene.render.bake.margin = 8
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = True

    def _bake_geo_vec(socket_name: str, out_prefix: str):
        im = bpy.data.images.new(out_prefix, width=b_res, height=b_res, alpha=True, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(np.zeros((b_res, b_res, 4), dtype=np.float32).ravel())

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
        np.save(os.path.join(bench_dir, f"{out_prefix}.npy"), arr[:, :, :3].copy())
        valid = arr[:, :, 3] > 0.5
        bpy.data.images.remove(im)
        return valid

    valid = _bake_geo_vec("Position", "bake_pos")
    _bake_geo_vec("Normal", "bake_nrm")
    np.save(os.path.join(bench_dir, "bake_valid.npy"), valid)
    print(f"[GUIDES] {stem} baked UV pos/nrm {b_res}x{b_res} valid_pct={valid.mean() * 100.0:.1f}%")


if __name__ == "__main__":
    main()
