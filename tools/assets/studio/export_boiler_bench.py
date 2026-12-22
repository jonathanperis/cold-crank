#!/usr/bin/env python3
"""Exports clean v2 bld_boiler geometry, .blend, v2 baked maps, and 4 orthographic clay renders
for the 3-way texture pipeline benchmark (Cycles v2 vs Option A Projection vs Option B Meshy 7).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/export_boiler_bench.py -- <bench_dir>
"""

import json
import math
import os
import shutil
import struct
import sys
import tempfile
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, create_boiler_materials, reset_scene

BENCH_DEFAULT = os.path.join(tempfile.gettempdir(), "coldcrank_boiler_bench")
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
CURRENT_V2_GLB = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes", "bld_boiler.glb")


def extract_v2_maps_from_glb(glb_path: str, out_dir: str):
    """Extracts embedded albedo/normal/orm/emit images straight from bld_boiler_v2.glb."""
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
    bench_dir = argv[0] if argv else BENCH_DEFAULT
    maps_dir = os.path.join(bench_dir, "v2_maps")
    os.makedirs(bench_dir, exist_ok=True)
    os.makedirs(maps_dir, exist_ok=True)

    # 1. Extract exact v2 baked textures from current verified bld_boiler.glb
    v2_glb = os.path.join(bench_dir, "bld_boiler_v2.glb")
    if not os.path.isfile(v2_glb):
        v2_glb = CURRENT_V2_GLB
    extract_v2_maps_from_glb(v2_glb, maps_dir)

    # 2. Import exact v2 mesh geometry (guarantees 100% identical UVMap, UVMap2, TANGENT, vertices!)
    reset_scene()
    bpy.ops.import_scene.gltf(filepath=v2_glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    obj = meshes[0]
    obj.name = "bld_boiler_geom"
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    # Convert back to Blender Z-up? Wait: glTF importer automatically transforms Y-up -> Blender Z-up!
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    print(
        "[BENCH] imported v2 mesh tris=",
        sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons),
        "uvs=",
        [u.name for u in obj.data.uv_layers],
        "colors=",
        [c.name for c in obj.data.color_attributes],
    )

    # Compute exact bounding box center & orthographic framing scale
    zs = [v.co.z for v in obj.data.vertices]
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    min_b = Vector((min(xs), min(ys), min(zs)))
    max_b = Vector((max(xs), max(ys), max(zs)))
    center = Vector((0.5 * (min_b.x + max_b.x), 0.5 * (min_b.y + max_b.y), 0.5 * (min_b.z + max_b.z)))
    ortho_scale = 4.60

    # Save base .blend retaining original v2 material + maps for projection step
    blend_path = os.path.join(bench_dir, "bld_boiler_v2_base.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("[BENCH] saved", blend_path)

    # 3. Export clean untextured geometry GLB (~1.8 MB) for Option B Meshy 7 Retexture upload
    saved_mat = obj.data.materials[0] if obj.data.materials else None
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

    # Assign neutral clay to export clean untextured GLB with intact UVMap + UVMap2 + Col + TANGENT
    obj.data.materials.clear()
    obj.data.materials.append(clay_mat)
    geom_glb = os.path.join(bench_dir, "bld_boiler_geom.glb")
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
    print(f"[BENCH] exported clean geom glb={geom_glb} size_kb={os.path.getsize(geom_glb)/1024.0:.1f}")

    # 4. Render 4 exact 1024x1024 orthographic clay+AO+normal-hint guides (transparent PNG!)
    # Pure readable clay+AO shading so Nano Banana 3 sees every pipe, rivet, grate bar, dial, louver, valve!
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ao_n = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_n.samples = 12
    ao_n.inputs["Distance"].default_value = 0.65
    # Multiply light cool clay base by Cycles AO so recessed louvers/grates/buttresses pop crisply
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
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    # Neutral overcast world + soft key directional sun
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
    sun.rotation_euler = (math.radians(48.0), 0.0, math.radians(32.0))

    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.1
    cam_data.clip_end = 40.0
    cam = bpy.data.objects.new("OrthoCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    dist = 10.0
    # Blender Z-up: Front faces -Y -> camera sits at -Y looking +Y!
    views = {
        "front": center + Vector((0.0, -dist, 0.0)),
        "right": center + Vector((dist, 0.0, 0.0)),
        "back":  center + Vector((0.0, dist, 0.0)),
        "left":  center + Vector((-dist, 0.0, 0.0)),
        "top":   center + Vector((0.0, 0.0, dist)),
    }
    cam_meta = {
        "res": 1024,
        "ortho_scale": ortho_scale,
        "center": [center.x, center.y, center.z],
        "min_b": [min_b.x, min_b.y, min_b.z],
        "max_b": [max_b.x, max_b.y, max_b.z],
        "views": {},
    }

    for vname, pos in views.items():
        cam.location = pos
        direction = (center - pos).normalized()
        if vname == "top":
            cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
            sun.rotation_euler = (math.radians(28.0), 0.0, math.radians(32.0))
        else:
            cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
            # Slightly rotate key light relative to camera so every face reads crisply
            sun.rotation_euler = (math.radians(46.0), 0.0, cam.rotation_euler.z + math.radians(28.0))
        bpy.context.view_layer.update()

        out_png = os.path.join(bench_dir, f"ortho_{vname}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)

        # Save white-background JPEG/PNG copy too so image-generator sees clean crisp silhouette on #FFFFFF
        cam_meta["views"][vname] = {
            "png": out_png,
            "location": [pos.x, pos.y, pos.z],
            "dir": [direction.x, direction.y, direction.z],
            "right": list(cam.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))),
            "up": list(cam.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))),
        }
        print(f"[BENCH] rendered {out_png}")

    # Restore saved material? No need to re-save .blend (already saved with v2 material above).
    meta_path = os.path.join(bench_dir, "ortho_cams.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(cam_meta, f, indent=2)
    print("[BENCH] wrote", meta_path)


if __name__ == "__main__":
    main()
