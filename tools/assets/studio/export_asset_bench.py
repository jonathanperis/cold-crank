#!/usr/bin/env python3
"""Generalized 5-view orthographic clay+AO & clean geometry exporter for Option A.

Usage:
  blender --background --factory-startup --python-exit-code 1 \
    --python tools/assets/studio/export_asset_bench.py -- --asset <stem> --bench <dir> [--ortho-scale <float>]
"""

import argparse
import json
import math
import os
import struct
import sys
import tempfile
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import reset_scene


def extract_v2_maps_from_glb(glb_path: str, out_dir: str):
    """Extracts embedded albedo/normal/orm/emit images straight from <stem>_v2.glb."""
    os.makedirs(out_dir, exist_ok=True)
    raw = open(glb_path, "rb").read()
    jlen, _ = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    blen, _ = struct.unpack_from("<II", raw, 20 + jlen)
    bin_data = raw[28 + jlen:28 + jlen + blen]
    saved = {}
    for img in gltf.get("images", []):
        name = img.get("name", "img")
        mime = img.get("mimeType", "image/png")
        ext = ".jpg" if "jpeg" in mime else ".png"
        bv = gltf["bufferViews"][img["bufferView"]]
        off = bv.get("byteOffset", 0)
        blob = bin_data[off:off + bv["byteLength"]]
        dst = os.path.join(out_dir, f"{name}{ext}")
        with open(dst, "wb") as f:
            f.write(blob)
        saved[name] = dst
    print("[BENCH] extracted v2 maps:", saved)
    return saved


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset", required=True)
    parser.add_argument("--bench", default="")
    parser.add_argument("--ortho-scale", type=float, default=0.0)
    parser.add_argument("--res", type=int, default=1024)
    args = parser.parse_args(argv)

    stem = args.asset
    bench_dir = args.bench or os.path.join(tempfile.gettempdir(), f"coldcrank_{stem}_bench")
    maps_dir = os.path.join(bench_dir, "v2_maps")
    os.makedirs(bench_dir, exist_ok=True)
    os.makedirs(maps_dir, exist_ok=True)

    v2_glb = os.path.join(bench_dir, f"{stem}_v2.glb")
    if not os.path.isfile(v2_glb):
        v2_glb = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes", f"{stem}.glb")
    if not os.path.isfile(v2_glb):
        raise FileNotFoundError(f"Missing GLB: {v2_glb}")
    extract_v2_maps_from_glb(v2_glb, maps_dir)

    reset_scene()
    bpy.ops.import_scene.gltf(filepath=v2_glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    obj = meshes[0]
    obj.name = f"{stem}_geom"
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    min_b = Vector((min(xs), min(ys), min(zs)))
    max_b = Vector((max(xs), max(ys), max(zs)))
    center = (min_b + max_b) * 0.5
    max_dim = max(max_b.x - min_b.x, max_b.y - min_b.y, max_b.z - min_b.z)
    ortho_scale = args.ortho_scale if args.ortho_scale > 0.0 else round(max_dim * 1.18, 3)

    print(
        f"[BENCH] asset={stem} tris={sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)} "
        f"uvs={[u.name for u in obj.data.uv_layers]} colors={[c.name for c in obj.data.color_attributes]} "
        f"ortho_scale={ortho_scale:.3f}"
    )

    blend_path = os.path.join(bench_dir, f"{stem}_v2_base.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("[BENCH] saved", blend_path)

    # Export clean untextured geometry GLB with intact attributes
    clay_mat = bpy.data.materials.new("ClayGuide")
    clay_mat.use_nodes = True
    nt = clay_mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.62, 0.66, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(clay_mat)
    geom_glb = os.path.join(bench_dir, f"{stem}_geom.glb")
    bpy.ops.export_scene.gltf(
        filepath=geom_glb,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",
        export_image_format="AUTO",
    )
    print(f"[BENCH] exported clean geom glb={geom_glb} size_kb={os.path.getsize(geom_glb) / 1024.0:.1f}")

    # Render 5 exact orthographic clay+AO plates (transparent PNGs)
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ao_n = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_n.samples = 12
    ao_n.inputs["Distance"].default_value = 0.65
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.90
    mix_ao.inputs["A"].default_value = (0.72, 0.75, 0.79, 1.0)
    nt.links.new(ao_n.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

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
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = args.res
    scene.render.resolution_y = args.res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    world = bpy.data.worlds.new("OrthoWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.88, 0.91, 0.94, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    sun_data = bpy.data.lights.new("OrthoSun", type="SUN")
    sun_data.energy = 1.6
    sun_data.angle = math.radians(24.0)
    sun = bpy.data.objects.new("OrthoSun", sun_data)
    bpy.context.collection.objects.link(sun)

    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.1
    cam_data.clip_end = 40.0
    cam = bpy.data.objects.new("OrthoCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    dist = max(10.0, max_dim * 2.5)
    views = {
        "front": center + Vector((0.0, -dist, 0.0)),
        "right": center + Vector((dist, 0.0, 0.0)),
        "back": center + Vector((0.0, dist, 0.0)),
        "left": center + Vector((-dist, 0.0, 0.0)),
        "top": center + Vector((0.0, 0.0, dist)),
    }
    cam_meta = {
        "asset": stem,
        "res": args.res,
        "ortho_scale": ortho_scale,
        "center": [center.x, center.y, center.z],
        "min_b": [min_b.x, min_b.y, min_b.z],
        "max_b": [max_b.x, max_b.y, max_b.z],
        "views": {},
    }

    for vname, pos in views.items():
        cam.location = pos
        direction = (center - pos).normalized()
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        if vname == "top":
            sun.rotation_euler = (math.radians(28.0), 0.0, math.radians(32.0))
        else:
            sun.rotation_euler = (math.radians(46.0), 0.0, cam.rotation_euler.z + math.radians(28.0))
        bpy.context.view_layer.update()

        out_png = os.path.join(bench_dir, f"ortho_{vname}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)

        cam_meta["views"][vname] = {
            "png": out_png,
            "location": [pos.x, pos.y, pos.z],
            "dir": [direction.x, direction.y, direction.z],
            "right": list(cam.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))),
            "up": list(cam.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))),
        }
        print(f"[BENCH] rendered {out_png}")

    meta_path = os.path.join(bench_dir, "ortho_cams.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(cam_meta, f, indent=2)
    print("[BENCH] wrote", meta_path)


if __name__ == "__main__":
    main()
