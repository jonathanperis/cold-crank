#!/usr/bin/env python3
"""Headless Blender 5.3.0 4-angle studio turntable renderer with 2K PBR texture suite (NumPy/bpy only).

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/render_studio.py -- <out_dir> <stem1> [stem2 ...]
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
TEX_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "textures")

TILE_W = 512
TILE_H = 384

_TEX_CACHE = {}


def _load_tex(filename: str, non_color: bool = False):
    key = (filename, non_color)
    if key in _TEX_CACHE:
        try:
            _ = _TEX_CACHE[key].name
            return _TEX_CACHE[key]
        except ReferenceError:
            pass
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
    _TEX_CACHE[key] = img
    return img


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _TEX_CACHE.clear()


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
        bg.inputs[0].default_value = (0.58, 0.65, 0.74, 1.0)
        bg.inputs[1].default_value = 0.62

    # Clean cool-slate arctic studio floor plane (no blinding white bounce!)
    bpy.ops.mesh.primitive_plane_add(size=max(24.0, radius * 12.0), location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("SnowFloor")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.64, 0.70, 0.77, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.94
    floor.data.materials.append(fmat)

    dist = max(6.0, radius * 3.0)
    key = bpy.data.lights.new("KeySun", 'SUN')
    key.energy = 2.65
    key.color = (1.0, 0.94, 0.86)
    key_obj = bpy.data.objects.new("KeySun", key)
    bpy.context.collection.objects.link(key_obj)
    key_obj.rotation_euler = (math.radians(52), 0.0, math.radians(-38))

    rim = bpy.data.lights.new("RimLight", 'AREA')
    rim.energy = 95.0 * max(1.0, radius * 0.55)
    rim.size = dist * 0.65
    rim.color = (0.66, 0.81, 1.0)
    rim_obj = bpy.data.objects.new("RimLight", rim)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (-dist * 0.85, dist * 0.90, dist * 0.58)
    rim_obj.rotation_euler = (rim_obj.location * -1.0).to_track_quat('-Z', 'Y').to_euler()


def _math_node(nt, op: str, a=None, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    if a is not None:
        if isinstance(a, (int, float)):
            n.inputs[0].default_value = float(a)
        else:
            nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _mix_rgba(nt, fac, a, b, blend: str = 'MIX'):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = 'RGBA'
    m.blend_type = blend
    m.clamp_factor = True
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, m.inputs[0])
    if isinstance(a, tuple):
        m.inputs[6].default_value = a
    else:
        nt.links.new(a, m.inputs[6])
    if isinstance(b, tuple):
        m.inputs[7].default_value = b
    else:
        nt.links.new(b, m.inputs[7])
    return m.outputs[2]


def _mix_float(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = 'FLOAT'
    m.clamp_factor = True
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, m.inputs[0])
    if isinstance(a, (int, float)):
        m.inputs[2].default_value = float(a)
    else:
        nt.links.new(a, m.inputs[2])
    if isinstance(b, (int, float)):
        m.inputs[3].default_value = float(b)
    else:
        nt.links.new(b, m.inputs[3])
    return m.outputs[0]


def _tex_node(nt, img, vec_out):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.extension = 'REPEAT'
    nt.links.new(vec_out, t.inputs["Vector"])
    return t.outputs["Color"]


def _has_baked_pbr_tex(obj) -> bool:
    for mat in obj.data.materials:
        if mat and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image is not None:
                    return True
    return False


def _attach_studio_mat(obj):
    if _has_baked_pbr_tex(obj):
        for mat in obj.data.materials:
            if mat and mat.node_tree:
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf and "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.45
        return
    mat = bpy.data.materials.new("StudioAssetMatPBR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    vcol = nt.nodes.new("ShaderNodeVertexColor")
    # Empty layer_name reads the active imported glTF COLOR_0 attribute ("Color")!
    uv_names = [u.name for u in obj.data.uv_layers]
    uv0_node = nt.nodes.new("ShaderNodeUVMap")
    uv0_node.uv_map = uv_names[0] if len(uv_names) >= 1 else ""
    uv2_node = nt.nodes.new("ShaderNodeUVMap")
    uv2_node.uv_map = uv_names[1] if len(uv_names) >= 2 else (uv_names[0] if uv_names else "")

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.85, 0.85, 0.85)
    nt.links.new(uv0_node.outputs["UV"], mapping.inputs["Vector"])
    uv_scaled = mapping.outputs["Vector"]

    sep_uv2 = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv2_node.outputs["UV"], sep_uv2.inputs["Vector"])
    ao_val = sep_uv2.outputs["X"]
    wear_val = sep_uv2.outputs["Y"]

    # Sample our 6 seamless 2K PBR textures
    conc_det = _tex_node(nt, _load_tex("brutalist_concrete_detail.png", False), uv_scaled)
    conc_nrm = _tex_node(nt, _load_tex("brutalist_concrete_normal.png", True), uv_scaled)
    steel_det = _tex_node(nt, _load_tex("brutalist_steel_detail.png", False), uv_scaled)
    steel_nrm = _tex_node(nt, _load_tex("brutalist_steel_normal.png", True), uv_scaled)
    snow_nrm = _tex_node(nt, _load_tex("brutalist_snow_normal.png", True), uv_scaled)
    glass_det = _tex_node(nt, _load_tex("brutalist_glass_detail.png", False), uv_scaled)
    has_snow_det = os.path.isfile(os.path.join(TEX_DIR, "brutalist_snow_detail.png"))
    snow_det = _tex_node(nt, _load_tex("brutalist_snow_detail.png", False), uv_scaled) if has_snow_det else None
    has_glass_nrm = os.path.isfile(os.path.join(TEX_DIR, "brutalist_glass_normal.png"))
    glass_nrm = _tex_node(nt, _load_tex("brutalist_glass_normal.png", True), uv_scaled) if has_glass_nrm else None

    # Material-class alpha masks matching brutalist_pbr.gdshader & geo_kit.py:
    # 1.00=CONC, 0.92=SNOW, 0.80=STEEL, 0.68=GLASS, 0.55=FLUID, 0.30=WIN_LIT, 0.15=BEACON
    alpha = vcol.outputs["Alpha"]
    is_conc = _math_node(nt, 'GREATER_THAN', alpha, 0.95)
    is_snow = _math_node(nt, 'MULTIPLY', _math_node(nt, 'GREATER_THAN', alpha, 0.86), _math_node(nt, 'LESS_THAN', alpha, 0.951))
    is_steel = _math_node(nt, 'MULTIPLY', _math_node(nt, 'GREATER_THAN', alpha, 0.73), _math_node(nt, 'LESS_THAN', alpha, 0.861))
    is_glass = _math_node(nt, 'MULTIPLY', _math_node(nt, 'GREATER_THAN', alpha, 0.62), _math_node(nt, 'LESS_THAN', alpha, 0.731))
    is_emissive = _math_node(nt, 'LESS_THAN', alpha, 0.38)

    # Base color per material class
    base_col = vcol.outputs["Color"]
    col_conc = _mix_rgba(nt, 0.72, base_col, _mix_rgba(nt, 1.0, base_col, conc_det, 'MULTIPLY'))
    col_snow = _mix_rgba(nt, 0.55, base_col, snow_det) if snow_det is not None else _mix_rgba(nt, 0.25, base_col, (0.86, 0.91, 0.96, 1.0))
    steel_mul = _mix_rgba(nt, 0.78, base_col, _mix_rgba(nt, 1.0, base_col, steel_det, 'MULTIPLY'))
    wear_fac = _math_node(nt, 'MULTIPLY', wear_val, 0.22)
    col_steel = _mix_rgba(nt, wear_fac, steel_mul, (0.58, 0.62, 0.66, 1.0))
    col_glass = _mix_rgba(nt, 0.55, base_col, glass_det)

    c = base_col
    c = _mix_rgba(nt, is_conc, c, col_conc)
    c = _mix_rgba(nt, is_snow, c, col_snow)
    c = _mix_rgba(nt, is_steel, c, col_steel)
    c = _mix_rgba(nt, is_glass, c, col_glass)

    # Multiply final albedo by BVH contact occlusion (UV2.x)
    c_ao = _mix_rgba(nt, 0.88, c, ao_val, 'MULTIPLY')
    nt.links.new(c_ao, bsdf.inputs["Base Color"])

    # Roughness & Metallic per class
    rough = 0.65
    rough = _mix_float(nt, is_conc, rough, 0.88)
    rough = _mix_float(nt, is_snow, rough, 0.92)
    rough = _mix_float(nt, is_steel, rough, _mix_float(nt, wear_val, 0.44, 0.28))
    rough = _mix_float(nt, is_glass, rough, 0.14)
    nt.links.new(rough, bsdf.inputs["Roughness"])

    metal = 0.08
    metal = _mix_float(nt, is_conc, metal, 0.04)
    metal = _mix_float(nt, is_snow, metal, 0.0)
    metal = _mix_float(nt, is_steel, metal, 0.58)
    metal = _mix_float(nt, is_glass, metal, 0.25)
    nt.links.new(metal, bsdf.inputs["Metallic"])

    # Blended tangent-space normal map matching material class
    nrm_flat = (0.5, 0.5, 1.0, 1.0)
    nrm_col = nrm_flat
    nrm_col = _mix_rgba(nt, is_conc, nrm_col, conc_nrm)
    nrm_col = _mix_rgba(nt, is_snow, nrm_col, snow_nrm)
    nrm_col = _mix_rgba(nt, is_steel, nrm_col, steel_nrm)
    if glass_nrm is not None:
        nrm_col = _mix_rgba(nt, is_glass, nrm_col, glass_nrm)

    nrm_str = 0.0
    nrm_str = _mix_float(nt, is_conc, nrm_str, 0.70)
    nrm_str = _mix_float(nt, is_snow, nrm_str, 0.45)
    nrm_str = _mix_float(nt, is_steel, nrm_str, 0.65)
    if glass_nrm is not None:
        nrm_str = _mix_float(nt, is_glass, nrm_str, 0.55)

    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.uv_map = uv_names[0] if uv_names else ""
    nt.links.new(nrm_str, nrm_node.inputs["Strength"])
    nt.links.new(nrm_col, nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    # Warm glow where material alpha < 0.38 (lit windows, furnace, headlights, beacons)
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Emission Color"])
    em_str = _math_node(nt, 'MULTIPLY', is_emissive, 1.9)
    nt.links.new(em_str, bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)


def render_stem(stem: str, out_dir: str, mesh_dir: str = MESH_DIR):
    glb_path = os.path.join(mesh_dir, f"{stem}.glb")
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
    canvas = np.ones((TILE_H * 2, TILE_W * 2, 4), dtype=np.float32)
    coords = [(1, 0), (1, 1), (0, 0), (0, 1)]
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

    canvas[TILE_H - 2:TILE_H + 2, :, :3] = 0.08
    canvas[:, TILE_W - 2:TILE_W + 2, :3] = 0.08

    out_sheet = os.path.join(out_dir, f"{stem}_3d.png")
    sheet_img = bpy.data.images.new(f"sheet_{stem}", width=TILE_W * 2, height=TILE_H * 2, alpha=False)
    sheet_img.pixels.foreach_set(canvas.ravel())
    sheet_img.filepath_raw = out_sheet
    sheet_img.file_format = 'PNG'
    sheet_img.save()
    bpy.data.images.remove(sheet_img)
    print(f"RENDERED_PBR {out_sheet}")


def main():
    argv = sys.argv
    if "--" not in argv:
        raise SystemExit("Pass -- [--mesh-dir <dir>] <out_dir> <stem1> [stem2 ...]")
    args = argv[argv.index("--") + 1:]
    mesh_dir = MESH_DIR
    if len(args) >= 2 and args[0] == "--mesh-dir":
        mesh_dir = args[1]
        args = args[2:]
    out_dir = args[0]
    os.makedirs(out_dir, exist_ok=True)
    for stem in args[1:]:
        render_stem(stem, out_dir, mesh_dir=mesh_dir)


if __name__ == "__main__":
    main()
