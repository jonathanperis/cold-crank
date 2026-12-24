"""Reusable Blender 5.3.0 Hard-Surface Studio Hero Modeling & Cycles PBR Bake Toolkit (v2).

Upgrades in v2:
  - True area-weighted UV atlas packer running BEFORE EDGE_SPLIT (eliminates 80%-dead
    black rivet-diamond soup; multiplies texel density on hero gauges, firebox, louvers,
    valve, concrete & drum by 10x-16x).
  - Wires Cold Crank's 2K Nano Banana seamless textures AND axis-invariant cavity-depth
    from the 2K normal maps (1.0 - B) into Cycles ShaderNodeBevel + Bump bakes.
  - Cycles ShaderNodeBevel edge-catch works cleanly across split hard edges.
  - Realistic weathered painted-gunmetal PBR calibration (no black-crushed pipes/stacks,
    no sky-mirror glare).
  - Upright pressure gauge dial texture (DialUV) + painted multi-tongue diesel flame
    firebox texture (FireUV), both cleaned automatically before glTF export.
  - Hard-surface architectural primitives: segmental arch vault, sloped louver hood,
    curved drum-hugging ladder, and contoured flat snow blankets.

Coordinate Convention (Blender Z-up -> Godot Y-up via glTF):
  Blender -Y = Front (Godot +Z, faces road/camera)
  Blender +Y = Rear  (Godot -Z)
  Blender +X = Right (Godot +X)
  Blender +Z = Up    (Godot +Y)
"""

import math
import os
import random
import subprocess
import tempfile
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
TEX_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "textures")
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_tex(filename: str, colorspace: str = "sRGB"):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.isfile(path):
        return None
    name = os.path.basename(path)
    if name in bpy.data.images:
        img = bpy.data.images[name]
    else:
        img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def make_gauge_dial_png(out_path: str, size: int = 512, needle_frac: float = 0.28):
    """Generates an upright antique enamel diesel pressure gauge dial via NumPy + Blender."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cx = (size - 1) * 0.5
    cy = (size - 1) * 0.5
    dx = (xx - cx) / (size * 0.5)
    # Screen coordinates: top is dy=-1, bottom is dy=+1; flip vertically for Blender row-0=bottom
    dy = (yy - cy) / (size * 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    # Standard math angle (+Y up): 90 deg = 12 o'clock (top), 225 deg = 7:30, 315 deg = 4:30
    ang = np.arctan2(-dy, dx)

    img = np.zeros((size, size, 4), dtype=np.float32)
    vig = np.clip(1.0 - 0.56 * np.power(np.clip(r / 0.94, 0.0, 1.2), 2.3), 0.26, 1.0)
    stain = 1.0 - 0.14 * np.clip((-dy * 0.65 + dx * 0.35 + 0.35), 0.0, 1.0)
    img[:, :, 0] = 0.87 * vig * stain
    img[:, :, 1] = 0.82 * vig * stain
    img[:, :, 2] = 0.70 * vig * stain
    img[:, :, 3] = 1.0

    # Outer dark cast-iron bezel lip inside rim
    bezel = r > 0.87
    img[bezel, :3] = np.array([0.11, 0.10, 0.09], dtype=np.float32)

    # Fine concentric inner scale circle
    inner_ring = (r > 0.58) & (r < 0.605)
    img[inner_ring, :3] = np.array([0.16, 0.14, 0.12], dtype=np.float32)

    # Clockwise 270 deg scale starting at 225 deg (lower-left) over the TOP (90 deg) to -45 deg (lower-right)
    start_a = math.radians(225.0)
    sweep = math.radians(270.0)
    cw_rel = (start_a - ang) % (2.0 * math.pi)
    danger = (cw_rel > sweep * 0.76) & (cw_rel <= sweep) & (r > 0.62) & (r < 0.75)
    img[danger, :3] = np.array([0.66, 0.13, 0.09], dtype=np.float32)

    # Major (11) and minor (41) tick marks
    for i in range(41):
        frac = i / 40.0
        a = start_a - frac * sweep
        major = (i % 4) == 0
        r0 = 0.59 if major else 0.68
        r1 = 0.81
        hw = 0.024 if major else 0.012
        ca, sa = math.cos(a), math.sin(a)
        along = dx * ca + (-dy) * sa
        perp = np.abs(-dx * sa + (-dy) * ca)
        tick = (along >= r0) & (along <= r1) & (perp <= hw)
        img[tick, :3] = np.array([0.09, 0.08, 0.07], dtype=np.float32)

    # Indicator needle (~10 o'clock default when needle_frac=0.28)
    na = start_a - needle_frac * sweep
    ca, sa = math.cos(na), math.sin(na)
    along = dx * ca + (-dy) * sa
    perp = np.abs(-dx * sa + (-dy) * ca)
    taper = np.clip(0.040 * (1.0 - (along / 0.84)) + 0.012, 0.008, 0.040)
    needle = (along >= -0.22) & (along <= 0.74) & (perp <= taper)
    img[needle, :3] = np.array([0.07, 0.06, 0.06], dtype=np.float32)

    # Brass center pin
    pin = r < 0.105
    img[pin, :3] = np.array([0.34, 0.26, 0.15], dtype=np.float32)
    pin_hi = r < 0.058
    img[pin_hi, :3] = np.array([0.52, 0.42, 0.23], dtype=np.float32)

    # Flip vertically so row 0 in Blender matches bottom-left UV (0, 0) -> UPRIGHT top arch!
    bimg = bpy.data.images.new("gauge_dial_tmp", width=size, height=size, alpha=False)
    bimg.colorspace_settings.name = "sRGB"
    bimg.pixels.foreach_set(img[::-1].ravel())
    bimg.filepath_raw = out_path
    bimg.file_format = "PNG"
    bimg.save()
    return bimg


def make_firebox_glow_png(out_path: str, size: int = 512):
    """Generates a multi-tongue molten diesel firebox flame texture via pure NumPy."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / float(size - 1)          # 0 (left) .. 1 (right)
    v = 1.0 - yy / float(size - 1)    # 1 (top) .. 0 (bottom coal bed)

    # Undulating flame tongues rising cleanly from the incandescent coal bed
    warp = (
        0.085 * np.sin(u * 23.0 + v * 6.5)
        + 0.055 * np.sin(u * 41.0 - v * 9.0 + 1.4)
        + 0.032 * np.cos(u * 73.0 + v * 14.0 - 0.7)
    )
    tongues = (
        0.22 * np.power(0.5 + 0.5 * np.sin(u * 17.5 + warp * 4.5 + 0.4), 1.6)
        + 0.18 * np.power(0.5 + 0.5 * np.sin(u * 31.0 - warp * 5.2 + 2.1), 2.0)
        + 0.12 * np.power(0.5 + 0.5 * np.cos(u * 53.0 + v * 5.0), 1.8)
    )
    # Hotter toward center and lower coal bed, charred soot along top arch & side walls
    side_falloff = np.power(np.clip(np.sin(u * math.pi), 0.0, 1.0), 0.48)
    coal_glow = np.exp(-np.power(np.maximum(0.0, v - 0.08) / 0.30, 1.5)) * 0.65
    heat = np.clip((1.0 - v * 1.10 + tongues * (0.95 - 0.45 * v) + coal_glow * 0.45) * side_falloff, 0.0, 1.0)

    # Rich soot-red -> molten furnace orange (#F29F3D) -> bright golden coal bed (no white blowout)
    stops = np.array([0.00, 0.18, 0.40, 0.64, 0.84, 1.00], dtype=np.float32)
    cols = np.array([
        [0.06, 0.015, 0.008],   # Charred upper arch soot
        [0.28, 0.045, 0.012],   # Deep ember glow
        [0.72, 0.165, 0.024],   # Rich furnace orange-red
        [0.95, 0.420, 0.065],   # Molten flame amber
        [1.00, 0.660, 0.160],   # Bright diesel amber (#F29F3D feel)
        [1.00, 0.820, 0.320],   # Hot coal bed core
    ], dtype=np.float32)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    for c in range(3):
        rgb[:, :, c] = np.interp(heat, stops, cols[:, c])

    # Soft organic glowing coal chunks along bottom bed (zero hard horizontal line or polka dots!)
    lump = 0.5 + 0.5 * np.sin(u * 48.0 + 0.5) * np.cos(u * 23.0 + v * 29.0) + 0.25 * np.sin(u * 91.0 - v * 41.0)
    coal_fade = np.power(np.clip((0.20 - v) / 0.20, 0.0, 1.0), 1.6)
    coal_dim = np.clip((lump - 0.55) / 0.55, 0.0, 1.0) * coal_fade
    rgb *= (1.0 - 0.55 * coal_dim[:, :, None])

    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb, 0.0, 1.0)
    bimg = bpy.data.images.new("firebox_glow_tmp", width=size, height=size, alpha=False)
    bimg.colorspace_settings.name = "sRGB"
    bimg.pixels.foreach_set(rgba[::-1].ravel())
    bimg.filepath_raw = out_path
    bimg.file_format = "PNG"
    bimg.save()
    return bimg


def _new_mat(name: str):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1100, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (760, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _add_bevel_edge_mask(nt, radius: float = 0.018, samples: int = 4, from_min: float = 0.05, from_max: float = 0.38):
    """Creates a ShaderNodeBevel normal + split-edge-safe wear mask via distance to True Normal."""
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = samples
    bev.inputs["Radius"].default_value = radius
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    nt.links.new(bev.outputs["Normal"], dist.inputs[0])
    nt.links.new(geo.outputs["True Normal"], dist.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = from_min
    mr.inputs["From Max"].default_value = from_max
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    mr.clamp = True
    nt.links.new(dist.outputs["Value"], mr.inputs["Value"])
    return bev, mr.outputs["Result"], geo


def _build_weathered_metal_mat(name: str, base_rgb, rust_rgb, wear_rgb,
                               steel_tex, steel_nrm_tex,
                               metallic_base: float = 0.28, metallic_wear: float = 0.54,
                               rough_min: float = 0.50, rough_max: float = 0.84,
                               rust_thresh: float = 0.30, rust_strength: float = 0.72,
                               bevel_radius: float = 0.018, soot_z_range=None):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.72, 0.72, 0.72)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # 2K Nano Banana riveted steel detail albedo (box-projected, omnidirectional)
    t_st = nt.nodes.new("ShaderNodeTexImage")
    t_st.projection = "BOX"
    t_st.projection_blend = 0.20
    if steel_tex:
        t_st.image = steel_tex
    nt.links.new(mp.outputs["Vector"], t_st.inputs["Vector"])

    # Axis-invariant cavity depth (1.0 - B) from 2K Nano Banana steel normal map (rivet rims & seams!)
    cavity_sock = None
    if steel_nrm_tex:
        t_sn = nt.nodes.new("ShaderNodeTexImage")
        t_sn.projection = "BOX"
        t_sn.projection_blend = 0.20
        t_sn.image = steel_nrm_tex
        nt.links.new(mp.outputs["Vector"], t_sn.inputs["Vector"])
        sep_sn = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_sn.outputs["Color"], sep_sn.inputs["Color"])
        inv_b = nt.nodes.new("ShaderNodeMath")
        inv_b.operation = "SUBTRACT"
        inv_b.inputs[0].default_value = 1.0
        nt.links.new(sep_sn.outputs["Blue"], inv_b.inputs[1])
        cavity_sock = inv_b.outputs["Value"]

    # Broad subtle variation + fine vertical rust-drip streaks
    n_broad = nt.nodes.new("ShaderNodeTexNoise")
    n_broad.inputs["Scale"].default_value = 3.8
    n_broad.inputs["Detail"].default_value = 10.0
    n_broad.inputs["Roughness"].default_value = 0.66
    nt.links.new(tc.outputs["Object"], n_broad.inputs["Vector"])

    mp_drip = nt.nodes.new("ShaderNodeMapping")
    mp_drip.inputs["Scale"].default_value = (7.5, 7.5, 0.70)
    nt.links.new(tc.outputs["Object"], mp_drip.inputs["Vector"])
    n_drip = nt.nodes.new("ShaderNodeTexNoise")
    n_drip.inputs["Scale"].default_value = 3.4
    n_drip.inputs["Detail"].default_value = 12.0
    n_drip.inputs["Roughness"].default_value = 0.76
    nt.links.new(mp_drip.outputs["Vector"], n_drip.inputs["Vector"])

    # Cycles AO grime (crevices collect dark umber soot & localized rust!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.45
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.22
    ao_r.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88
    ao_r.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mul_rust = nt.nodes.new("ShaderNodeMath")
    mul_rust.operation = "MULTIPLY"
    nt.links.new(n_broad.outputs["Fac"], mul_rust.inputs[0])
    nt.links.new(n_drip.outputs["Fac"], mul_rust.inputs[1])
    rust_r = nt.nodes.new("ShaderNodeValToRGB")
    rust_r.color_ramp.elements[0].position = rust_thresh
    rust_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rust_r.color_ramp.elements[1].position = rust_thresh + 0.24
    rust_r.color_ramp.elements[1].color = (rust_strength, rust_strength, rust_strength, 1.0)
    nt.links.new(mul_rust.outputs["Value"], rust_r.inputs["Fac"])

    add_crev = nt.nodes.new("ShaderNodeMath")
    add_crev.operation = "MAXIMUM"
    nt.links.new(rust_r.outputs["Color"], add_crev.inputs[0])
    crev_scl = nt.nodes.new("ShaderNodeMath")
    crev_scl.operation = "MULTIPLY"
    crev_scl.inputs[1].default_value = 0.46
    nt.links.new(ao_r.outputs["Color"], crev_scl.inputs[0])
    nt.links.new(crev_scl.outputs["Value"], add_crev.inputs[1])

    # Mid-slate weathered painted steel base * 2K steel plate map
    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    mix_base.blend_type = "MULTIPLY"
    mix_base.inputs["Factor"].default_value = 0.65
    mix_base.inputs["A"].default_value = (*base_rgb, 1.0)
    if steel_tex:
        nt.links.new(t_st.outputs["Color"], mix_base.inputs["B"])
    else:
        mix_base.inputs["B"].default_value = (0.76, 0.76, 0.76, 1.0)

    # Layer warm rust patina streaks
    mix_rust = nt.nodes.new("ShaderNodeMix")
    mix_rust.data_type = "RGBA"
    mix_rust.inputs["B"].default_value = (*rust_rgb, 1.0)
    nt.links.new(add_crev.outputs["Value"], mix_rust.inputs["Factor"])
    nt.links.new(mix_base.outputs["Result"], mix_rust.inputs["A"])

    # Dark umber-soot crevice AO pooling baked straight into Albedo
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.inputs["B"].default_value = (0.025, 0.022, 0.020, 1.0)
    ao_fac = nt.nodes.new("ShaderNodeMath")
    ao_fac.operation = "MULTIPLY"
    ao_fac.inputs[1].default_value = 0.58
    nt.links.new(ao_r.outputs["Color"], ao_fac.inputs[0])
    nt.links.new(ao_fac.outputs["Value"], mix_ao.inputs["Factor"])
    nt.links.new(mix_rust.outputs["Result"], mix_ao.inputs["A"])

    # Split-edge-safe Bevel edge-wear mask (brushed bare-steel edge highlights!)
    bev, edge_sock, _ = _add_bevel_edge_mask(nt, radius=bevel_radius, samples=4)
    edge_scl = nt.nodes.new("ShaderNodeMath")
    edge_scl.operation = "MULTIPLY"
    edge_scl.inputs[1].default_value = 0.55
    nt.links.new(edge_sock, edge_scl.inputs[0])

    mix_wear = nt.nodes.new("ShaderNodeMix")
    mix_wear.data_type = "RGBA"
    mix_wear.inputs["B"].default_value = (*wear_rgb, 1.0)
    nt.links.new(edge_scl.outputs["Value"], mix_wear.inputs["Factor"])
    nt.links.new(mix_ao.outputs["Result"], mix_wear.inputs["A"])

    final_col_sock = mix_wear.outputs["Result"]
    final_soot_sock = None
    if soot_z_range is not None:
        sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep_z.inputs["Vector"])
        soot_mr = nt.nodes.new("ShaderNodeMapRange")
        soot_mr.inputs["From Min"].default_value = soot_z_range[0]
        soot_mr.inputs["From Max"].default_value = soot_z_range[1]
        soot_mr.inputs["To Min"].default_value = 0.0
        soot_mr.inputs["To Max"].default_value = 0.68
        soot_mr.clamp = True
        nt.links.new(sep_z.outputs["Z"], soot_mr.inputs["Value"])
        mix_soot = nt.nodes.new("ShaderNodeMix")
        mix_soot.data_type = "RGBA"
        mix_soot.inputs["B"].default_value = (0.042, 0.042, 0.046, 1.0)
        nt.links.new(soot_mr.outputs["Result"], mix_soot.inputs["Factor"])
        nt.links.new(final_col_sock, mix_soot.inputs["A"])
        final_col_sock = mix_soot.outputs["Result"]
        final_soot_sock = soot_mr.outputs["Result"]

    nt.links.new(final_col_sock, bsdf.inputs["Base Color"])

    # Painted weathered steel metallic (rises cleanly on chipped bevel rims, drops on rust!)
    m_rust = nt.nodes.new("ShaderNodeMapRange")
    m_rust.inputs["To Min"].default_value = metallic_base
    m_rust.inputs["To Max"].default_value = 0.08
    nt.links.new(add_crev.outputs["Value"], m_rust.inputs["Value"])
    m_edge = nt.nodes.new("ShaderNodeMix")
    m_edge.data_type = "FLOAT"
    m_edge.inputs["B"].default_value = metallic_wear
    nt.links.new(edge_scl.outputs["Value"], m_edge.inputs["Factor"])
    nt.links.new(m_rust.outputs["Result"], m_edge.inputs["A"])
    nt.links.new(m_edge.outputs["Result"], bsdf.inputs["Metallic"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.inputs["To Min"].default_value = rough_min
    r_mr.inputs["To Max"].default_value = rough_max
    nt.links.new(add_crev.outputs["Value"], r_mr.inputs["Value"])
    if final_soot_sock is not None:
        r_soot = nt.nodes.new("ShaderNodeMix")
        r_soot.data_type = "FLOAT"
        r_soot.inputs["B"].default_value = 0.92
        nt.links.new(final_soot_sock, r_soot.inputs["Factor"])
        nt.links.new(r_mr.outputs["Result"], r_soot.inputs["A"])
        nt.links.new(r_soot.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Combine plate detail bump + normal-map cavity seams/rivets -> Bevel.Normal!
    h_sock = n_drip.outputs["Fac"]
    if steel_tex:
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(t_st.outputs["Color"], bw.inputs["Color"])
        h_mix = nt.nodes.new("ShaderNodeMix")
        h_mix.data_type = "FLOAT"
        h_mix.inputs["Factor"].default_value = 0.35
        nt.links.new(bw.outputs["Val"], h_mix.inputs["A"])
        nt.links.new(n_drip.outputs["Fac"], h_mix.inputs["B"])
        h_sock = h_mix.outputs["Result"]
    if cavity_sock is not None:
        c_sub = nt.nodes.new("ShaderNodeMath")
        c_sub.operation = "SUBTRACT"
        nt.links.new(h_sock, c_sub.inputs[0])
        c_mul = nt.nodes.new("ShaderNodeMath")
        c_mul.operation = "MULTIPLY"
        c_mul.inputs[1].default_value = 1.6
        nt.links.new(cavity_sock, c_mul.inputs[0])
        nt.links.new(c_mul.outputs["Value"], c_sub.inputs[1])
        h_sock = c_sub.outputs["Value"]

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(h_sock, bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_boiler_materials(tmp_dir: str):
    """Builds v2 calibrated multi-layer Cycles PBR materials tuned 1:1 to Cold Crank concept art."""
    conc_tex = _load_tex("brutalist_concrete_detail.png", "sRGB")
    conc_nrm_tex = _load_tex("brutalist_concrete_normal.png", "Non-Color")
    steel_tex = _load_tex("brutalist_steel_detail.png", "sRGB")
    steel_nrm_tex = _load_tex("brutalist_steel_normal.png", "Non-Color")
    snow_tex = _load_tex("brutalist_snow_detail.png", "sRGB")
    mats = {}

    # 1. Painted gunmetal boiler steel (mid-slate cool gunmetal + subtle warm rust streaks)
    mats["steel"] = _build_weathered_metal_mat(
        "Mat_Gunmetal_Steel",
        base_rgb=(0.145, 0.168, 0.198),
        rust_rgb=(0.24, 0.115, 0.052),
        wear_rgb=(0.34, 0.38, 0.42),
        steel_tex=steel_tex, steel_nrm_tex=steel_nrm_tex,
        metallic_base=0.28, metallic_wear=0.56,
        rough_min=0.48, rough_max=0.82,
        rust_thresh=0.31, rust_strength=0.72,
    )

    # 2. Pipe / flange / louver trim steel (slightly lighter cool steel so manifolds pop!)
    mats["pipe"] = _build_weathered_metal_mat(
        "Mat_Pipe_Steel",
        base_rgb=(0.205, 0.222, 0.245),
        rust_rgb=(0.27, 0.128, 0.058),
        wear_rgb=(0.40, 0.43, 0.46),
        steel_tex=steel_tex, steel_nrm_tex=steel_nrm_tex,
        metallic_base=0.34, metallic_wear=0.58,
        rough_min=0.46, rough_max=0.80,
        rust_thresh=0.33, rust_strength=0.66,
    )

    # 3. Dark wrought iron (grates, flanges, ladders, firebox portal, stack caps — NOT pure black!)
    mats["iron"] = _build_weathered_metal_mat(
        "Mat_Dark_Iron",
        base_rgb=(0.075, 0.084, 0.098),
        rust_rgb=(0.16, 0.075, 0.036),
        wear_rgb=(0.22, 0.25, 0.28),
        steel_tex=steel_tex, steel_nrm_tex=steel_nrm_tex,
        metallic_base=0.30, metallic_wear=0.54,
        rough_min=0.52, rough_max=0.86,
        rust_thresh=0.34, rust_strength=0.58,
        bevel_radius=0.012,
    )

    # 4. Smokestack steel (matching gunmetal body fading cleanly to matte soot crown)
    mats["stack"] = _build_weathered_metal_mat(
        "Mat_Stack_Steel",
        base_rgb=(0.165, 0.185, 0.212),
        rust_rgb=(0.24, 0.118, 0.055),
        wear_rgb=(0.32, 0.35, 0.39),
        steel_tex=steel_tex, steel_nrm_tex=steel_nrm_tex,
        metallic_base=0.26, metallic_wear=0.50,
        rough_min=0.52, rough_max=0.86,
        rust_thresh=0.32, rust_strength=0.68,
        soot_z_range=(1.85, 2.96),
    )

    # 5. Board-formed poured brutalist concrete (2K board seams & tie-rod dimples + Bevel edges!)
    mat_c, nt_c, bsdf_c, _ = _new_mat("Mat_Concrete")
    tc_c = nt_c.nodes.new("ShaderNodeTexCoord")
    mp_c = nt_c.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Scale"].default_value = (0.52, 0.52, 0.52)
    nt_c.links.new(tc_c.outputs["Object"], mp_c.inputs["Vector"])

    t_c = nt_c.nodes.new("ShaderNodeTexImage")
    t_c.projection = "BOX"
    t_c.projection_blend = 0.16
    if conc_tex:
        t_c.image = conc_tex
    nt_c.links.new(mp_c.outputs["Vector"], t_c.inputs["Vector"])

    conc_cav_sock = None
    if conc_nrm_tex:
        t_cn = nt_c.nodes.new("ShaderNodeTexImage")
        t_cn.projection = "BOX"
        t_cn.projection_blend = 0.16
        t_cn.image = conc_nrm_tex
        nt_c.links.new(mp_c.outputs["Vector"], t_cn.inputs["Vector"])
        sep_cn = nt_c.nodes.new("ShaderNodeSeparateColor")
        nt_c.links.new(t_cn.outputs["Color"], sep_cn.inputs["Color"])
        inv_cb = nt_c.nodes.new("ShaderNodeMath")
        inv_cb.operation = "SUBTRACT"
        inv_cb.inputs[0].default_value = 1.0
        nt_c.links.new(sep_cn.outputs["Blue"], inv_cb.inputs[1])
        conc_cav_sock = inv_cb.outputs["Value"]

    n_c = nt_c.nodes.new("ShaderNodeTexNoise")
    n_c.inputs["Scale"].default_value = 5.0
    n_c.inputs["Detail"].default_value = 12.0
    n_c.inputs["Roughness"].default_value = 0.78
    nt_c.links.new(tc_c.outputs["Object"], n_c.inputs["Vector"])

    # Vertical damp/thaw stain streaks along concrete piers
    mp_cw = nt_c.nodes.new("ShaderNodeMapping")
    mp_cw.inputs["Scale"].default_value = (4.8, 4.8, 0.75)
    nt_c.links.new(tc_c.outputs["Object"], mp_cw.inputs["Vector"])
    n_cw = nt_c.nodes.new("ShaderNodeTexNoise")
    n_cw.inputs["Scale"].default_value = 2.8
    n_cw.inputs["Detail"].default_value = 10.0
    nt_c.links.new(mp_cw.outputs["Vector"], n_cw.inputs["Vector"])

    mix_c = nt_c.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.inputs["Factor"].default_value = 0.88
    mix_c.inputs["A"].default_value = (0.215, 0.232, 0.246, 1.0)
    if conc_tex:
        nt_c.links.new(t_c.outputs["Color"], mix_c.inputs["B"])
    else:
        mix_c.inputs["B"].default_value = (0.80, 0.80, 0.80, 1.0)

    # Darken tie-rod dimples & board seams straight from normal map cavity channel!
    c_col_sock = mix_c.outputs["Result"]
    if conc_cav_sock is not None:
        cav_amp = nt_c.nodes.new("ShaderNodeMapRange")
        cav_amp.inputs["From Min"].default_value = 0.02
        cav_amp.inputs["From Max"].default_value = 0.26
        cav_amp.inputs["To Min"].default_value = 0.0
        cav_amp.inputs["To Max"].default_value = 0.62
        cav_amp.clamp = True
        nt_c.links.new(conc_cav_sock, cav_amp.inputs["Value"])
        mix_cav = nt_c.nodes.new("ShaderNodeMix")
        mix_cav.data_type = "RGBA"
        mix_cav.inputs["B"].default_value = (0.048, 0.048, 0.046, 1.0)
        nt_c.links.new(cav_amp.outputs["Result"], mix_cav.inputs["Factor"])
        nt_c.links.new(c_col_sock, mix_cav.inputs["A"])
        c_col_sock = mix_cav.outputs["Result"]

    # Ground-thaw damp grime band near Z=0..0.46
    sep_cz = nt_c.nodes.new("ShaderNodeSeparateXYZ")
    nt_c.links.new(tc_c.outputs["Object"], sep_cz.inputs["Vector"])
    grime_mr = nt_c.nodes.new("ShaderNodeMapRange")
    grime_mr.inputs["From Min"].default_value = 0.0
    grime_mr.inputs["From Max"].default_value = 0.46
    grime_mr.inputs["To Min"].default_value = 0.56
    grime_mr.inputs["To Max"].default_value = 0.0
    grime_mr.clamp = True
    nt_c.links.new(sep_cz.outputs["Z"], grime_mr.inputs["Value"])
    mix_cg = nt_c.nodes.new("ShaderNodeMix")
    mix_cg.data_type = "RGBA"
    mix_cg.inputs["B"].default_value = (0.068, 0.068, 0.064, 1.0)
    nt_c.links.new(grime_mr.outputs["Result"], mix_cg.inputs["Factor"])
    nt_c.links.new(c_col_sock, mix_cg.inputs["A"])

    # Vertical damp/rust drip streaks
    sw_r = nt_c.nodes.new("ShaderNodeValToRGB")
    sw_r.color_ramp.elements[0].position = 0.48
    sw_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    sw_r.color_ramp.elements[1].position = 0.78
    sw_r.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1.0)
    nt_c.links.new(n_cw.outputs["Fac"], sw_r.inputs["Fac"])
    mix_cs = nt_c.nodes.new("ShaderNodeMix")
    mix_cs.data_type = "RGBA"
    mix_cs.inputs["B"].default_value = (0.105, 0.088, 0.068, 1.0)
    nt_c.links.new(sw_r.outputs["Color"], mix_cs.inputs["Factor"])
    nt_c.links.new(mix_cg.outputs["Result"], mix_cs.inputs["A"])

    # Cycles AO grime in concrete crevices
    ao_c = nt_c.nodes.new("ShaderNodeAmbientOcclusion")
    ao_c.samples = 4
    ao_c.inputs["Distance"].default_value = 0.48
    ao_cr = nt_c.nodes.new("ShaderNodeValToRGB")
    ao_cr.color_ramp.elements[0].position = 0.22
    ao_cr.color_ramp.elements[0].color = (0.55, 0.55, 0.55, 1.0)
    ao_cr.color_ramp.elements[1].position = 0.85
    ao_cr.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt_c.links.new(ao_c.outputs["AO"], ao_cr.inputs["Fac"])
    mix_cao = nt_c.nodes.new("ShaderNodeMix")
    mix_cao.data_type = "RGBA"
    mix_cao.inputs["B"].default_value = (0.045, 0.044, 0.042, 1.0)
    nt_c.links.new(ao_cr.outputs["Color"], mix_cao.inputs["Factor"])
    nt_c.links.new(mix_cs.outputs["Result"], mix_cao.inputs["A"])

    # Split-edge-safe Bevel chipped pale edges!
    bev_c, edge_c, _ = _add_bevel_edge_mask(nt_c, radius=0.020, samples=4)
    edge_cs = nt_c.nodes.new("ShaderNodeMath")
    edge_cs.operation = "MULTIPLY"
    edge_cs.inputs[1].default_value = 0.34
    nt_c.links.new(edge_c, edge_cs.inputs[0])
    mix_ce = nt_c.nodes.new("ShaderNodeMix")
    mix_ce.data_type = "RGBA"
    mix_ce.inputs["B"].default_value = (0.40, 0.42, 0.44, 1.0)
    nt_c.links.new(edge_cs.outputs["Value"], mix_ce.inputs["Factor"])
    nt_c.links.new(mix_cao.outputs["Result"], mix_ce.inputs["A"])
    nt_c.links.new(mix_ce.outputs["Result"], bsdf_c.inputs["Base Color"])

    bsdf_c.inputs["Roughness"].default_value = 0.89
    bsdf_c.inputs["Metallic"].default_value = 0.02

    # Crisp board-form + dimple bump chained onto Bevel.Normal
    hc_sock = n_c.outputs["Fac"]
    if conc_tex:
        bw_c = nt_c.nodes.new("ShaderNodeRGBToBW")
        nt_c.links.new(t_c.outputs["Color"], bw_c.inputs["Color"])
        hc_mix = nt_c.nodes.new("ShaderNodeMix")
        hc_mix.data_type = "FLOAT"
        hc_mix.inputs["Factor"].default_value = 0.30
        nt_c.links.new(bw_c.outputs["Val"], hc_mix.inputs["A"])
        nt_c.links.new(n_c.outputs["Fac"], hc_mix.inputs["B"])
        hc_sock = hc_mix.outputs["Result"]
    if conc_cav_sock is not None:
        cc_sub = nt_c.nodes.new("ShaderNodeMath")
        cc_sub.operation = "SUBTRACT"
        nt_c.links.new(hc_sock, cc_sub.inputs[0])
        cc_mul = nt_c.nodes.new("ShaderNodeMath")
        cc_mul.operation = "MULTIPLY"
        cc_mul.inputs[1].default_value = 1.9
        nt_c.links.new(conc_cav_sock, cc_mul.inputs[0])
        nt_c.links.new(cc_mul.outputs["Value"], cc_sub.inputs[1])
        hc_sock = cc_sub.outputs["Value"]

    b_c = nt_c.nodes.new("ShaderNodeBump")
    b_c.inputs["Strength"].default_value = 0.62
    b_c.inputs["Distance"].default_value = 0.024
    nt_c.links.new(hc_sock, b_c.inputs["Height"])
    nt_c.links.new(bev_c.outputs["Normal"], b_c.inputs["Normal"])
    nt_c.links.new(b_c.outputs["Normal"], bsdf_c.inputs["Normal"])
    mats["concrete"] = mat_c

    # 6. Weathered dark oxidized crimson handwheel valve (matches concept, NOT candy red!)
    mat_r, nt_r, bsdf_r, _ = _new_mat("Mat_Red_Valve")
    tc_r = nt_r.nodes.new("ShaderNodeTexCoord")
    n_r = nt_r.nodes.new("ShaderNodeTexNoise")
    n_r.inputs["Scale"].default_value = 16.0
    n_r.inputs["Detail"].default_value = 8.0
    nt_r.links.new(tc_r.outputs["Object"], n_r.inputs["Vector"])
    mix_r = nt_r.nodes.new("ShaderNodeMix")
    mix_r.data_type = "RGBA"
    mix_r.inputs["A"].default_value = (0.20, 0.028, 0.020, 1.0)
    mix_r.inputs["B"].default_value = (0.10, 0.048, 0.036, 1.0)
    rf = nt_r.nodes.new("ShaderNodeValToRGB")
    rf.color_ramp.elements[0].position = 0.54
    rf.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rf.color_ramp.elements[1].position = 0.72
    rf.color_ramp.elements[1].color = (0.85, 0.85, 0.85, 1.0)
    nt_r.links.new(n_r.outputs["Fac"], rf.inputs["Fac"])
    nt_r.links.new(rf.outputs["Color"], mix_r.inputs["Factor"])
    bev_r, edge_r, _ = _add_bevel_edge_mask(nt_r, radius=0.010, samples=4)
    mix_re = nt_r.nodes.new("ShaderNodeMix")
    mix_re.data_type = "RGBA"
    mix_re.inputs["B"].default_value = (0.34, 0.34, 0.35, 1.0)
    er_s = nt_r.nodes.new("ShaderNodeMath")
    er_s.operation = "MULTIPLY"
    er_s.inputs[1].default_value = 0.45
    nt_r.links.new(edge_r, er_s.inputs[0])
    nt_r.links.new(er_s.outputs["Value"], mix_re.inputs["Factor"])
    nt_r.links.new(mix_r.outputs["Result"], mix_re.inputs["A"])
    nt_r.links.new(mix_re.outputs["Result"], bsdf_r.inputs["Base Color"])
    nt_r.links.new(bev_r.outputs["Normal"], bsdf_r.inputs["Normal"])
    bsdf_r.inputs["Roughness"].default_value = 0.50
    bsdf_r.inputs["Metallic"].default_value = 0.24
    mats["red_valve"] = mat_r

    # 7. Aged brass bezel (pressure gauges)
    mat_b, nt_b, bsdf_b, _ = _new_mat("Mat_Brass")
    bsdf_b.inputs["Base Color"].default_value = (0.36, 0.27, 0.14, 1.0)
    bsdf_b.inputs["Roughness"].default_value = 0.42
    bsdf_b.inputs["Metallic"].default_value = 0.78
    mats["brass"] = mat_b

    # 8. Upright enamel pressure gauge dial (DialUV)
    dial_png = os.path.join(tmp_dir, "gauge_dial.png")
    dial_img = make_gauge_dial_png(dial_png, size=512, needle_frac=0.28)
    mat_g, nt_g, bsdf_g, _ = _new_mat("Mat_Gauge_Dial")
    uv_g = nt_g.nodes.new("ShaderNodeUVMap")
    uv_g.uv_map = "DialUV"
    t_g = nt_g.nodes.new("ShaderNodeTexImage")
    t_g.image = dial_img
    nt_g.links.new(uv_g.outputs["UV"], t_g.inputs["Vector"])
    nt_g.links.new(t_g.outputs["Color"], bsdf_g.inputs["Base Color"])
    bsdf_g.inputs["Roughness"].default_value = 0.22
    bsdf_g.inputs["Metallic"].default_value = 0.04
    mats["gauge_dial"] = mat_g

    # 9. Sculpted wind-packed snow
    mat_sn, nt_sn, bsdf_sn, _ = _new_mat("Mat_Snow")
    tc_sn = nt_sn.nodes.new("ShaderNodeTexCoord")
    mp_sn = nt_sn.nodes.new("ShaderNodeMapping")
    mp_sn.inputs["Scale"].default_value = (1.1, 1.1, 1.1)
    nt_sn.links.new(tc_sn.outputs["Object"], mp_sn.inputs["Vector"])
    t_sn = nt_sn.nodes.new("ShaderNodeTexImage")
    t_sn.projection = "BOX"
    t_sn.projection_blend = 0.3
    if snow_tex:
        t_sn.image = snow_tex
    nt_sn.links.new(mp_sn.outputs["Vector"], t_sn.inputs["Vector"])
    mix_sn = nt_sn.nodes.new("ShaderNodeMix")
    mix_sn.data_type = "RGBA"
    mix_sn.inputs["A"].default_value = (0.70, 0.77, 0.85, 1.0)
    mix_sn.inputs["B"].default_value = (0.83, 0.88, 0.93, 1.0)
    if snow_tex:
        nt_sn.links.new(t_sn.outputs["Color"], mix_sn.inputs["Factor"])
    nt_sn.links.new(mix_sn.outputs["Result"], bsdf_sn.inputs["Base Color"])
    bsdf_sn.inputs["Roughness"].default_value = 0.92
    bsdf_sn.inputs["Metallic"].default_value = 0.0
    n_sn = nt_sn.nodes.new("ShaderNodeTexNoise")
    n_sn.inputs["Scale"].default_value = 10.0
    n_sn.inputs["Detail"].default_value = 6.0
    nt_sn.links.new(tc_sn.outputs["Object"], n_sn.inputs["Vector"])
    b_sn = nt_sn.nodes.new("ShaderNodeBump")
    b_sn.inputs["Strength"].default_value = 0.18
    b_sn.inputs["Distance"].default_value = 0.012
    nt_sn.links.new(n_sn.outputs["Fac"], b_sn.inputs["Height"])
    nt_sn.links.new(b_sn.outputs["Normal"], bsdf_sn.inputs["Normal"])
    mats["snow"] = mat_sn

    # 10. Painted multi-tongue molten diesel firebox glow (FireUV)
    fire_png = os.path.join(tmp_dir, "firebox_glow.png")
    fire_img = make_firebox_glow_png(fire_png, size=512)
    mat_f, nt_f, bsdf_f, _ = _new_mat("Mat_Firebox_Core")
    uv_f = nt_f.nodes.new("ShaderNodeUVMap")
    uv_f.uv_map = "FireUV"
    t_f = nt_f.nodes.new("ShaderNodeTexImage")
    t_f.image = fire_img
    nt_f.links.new(uv_f.outputs["UV"], t_f.inputs["Vector"])
    bsdf_f.inputs["Base Color"].default_value = (0.04, 0.01, 0.005, 1.0)
    nt_f.links.new(t_f.outputs["Color"], bsdf_f.inputs["Emission Color"])
    bsdf_f.inputs["Emission Strength"].default_value = 0.96
    bsdf_f.inputs["Roughness"].default_value = 0.85
    bsdf_f.inputs["Metallic"].default_value = 0.0
    mats["firebox"] = mat_f

    # 11. Coal-bed firebox floor glowing warmly
    mat_coal, _, bsdf_coal, _ = _new_mat("Mat_Coal_Bed")
    bsdf_coal.inputs["Base Color"].default_value = (0.06, 0.015, 0.006, 1.0)
    bsdf_coal.inputs["Emission Color"].default_value = (0.95, 0.38, 0.04, 1.0)
    bsdf_coal.inputs["Emission Strength"].default_value = 0.88
    bsdf_coal.inputs["Roughness"].default_value = 0.90
    mats["coal_bed"] = mat_coal

    # 12. Concrete stairs with subtle distance-based warm amber hearth light spill!
    mat_st = mat_c.copy()
    mat_st.name = "Mat_Concrete_Steps_Warm"
    nt_st = mat_st.node_tree
    bsdf_st = next(n for n in nt_st.nodes if n.type == "BSDF_PRINCIPLED")
    tc_st = next(n for n in nt_st.nodes if n.type == "TEX_COORD")
    dist_st = nt_st.nodes.new("ShaderNodeVectorMath")
    dist_st.operation = "DISTANCE"
    dist_st.inputs[1].default_value = (0.0, -1.60, 0.42)
    nt_st.links.new(tc_st.outputs["Object"], dist_st.inputs[0])
    spill_mr = nt_st.nodes.new("ShaderNodeMapRange")
    spill_mr.inputs["From Min"].default_value = 0.10
    spill_mr.inputs["From Max"].default_value = 0.85
    spill_mr.inputs["To Min"].default_value = 0.16
    spill_mr.inputs["To Max"].default_value = 0.0
    spill_mr.clamp = True
    nt_st.links.new(dist_st.outputs["Value"], spill_mr.inputs["Value"])
    bsdf_st.inputs["Emission Color"].default_value = (1.0, 0.44, 0.10, 1.0)
    nt_st.links.new(spill_mr.outputs["Result"], bsdf_st.inputs["Emission Strength"])
    mats["steps_warm"] = mat_st

    return mats


def make_visor_glow_png(out_path: str, width: int = 512, height: int = 128):
    """Generates dark reflective bunker glass with subtle asymmetric burnt-tungsten glow."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    u = xx / float(max(1, width - 1))
    v = 1.0 - yy / float(max(1, height - 1))  # 1 = top overhang, 0 = lower console sill

    # Deep cold reflective slate bunker glass (darker upper overhang -> slightly lighter sill)
    base = np.zeros((height, width, 3), dtype=np.float32)
    base[:, :, 0] = 0.045 - 0.010 * v
    base[:, :, 1] = 0.060 - 0.010 * v
    base[:, :, 2] = 0.078 - 0.010 * v

    # Asymmetric subtler burnt-tungsten glow pools; keep upper ~38% dark cold glass
    pocket_main = np.exp(-np.power((u - 0.62) / 0.14, 2.0)) * np.exp(-np.power((v - 0.24) / 0.26, 2.0))
    pocket_sec = 0.38 * np.exp(-np.power((u - 0.28) / 0.11, 2.0)) * np.exp(-np.power((v - 0.22) / 0.24, 2.0))
    brow_mask = np.clip((0.62 - v) / 0.26, 0.0, 1.0)
    side_mask = np.power(np.clip(np.sin(u * math.pi), 0.0, 1.0), 0.40)
    glow = np.clip((pocket_main + pocket_sec) * 0.64 * brow_mask * side_mask, 0.0, 0.64)

    amber = np.array([0.86, 0.48, 0.14], dtype=np.float32)
    warm_hi = np.array([0.96, 0.68, 0.26], dtype=np.float32)
    t_hi = np.clip(glow / 0.64, 0.0, 1.0)
    tint = amber[None, None, :] * (1.0 - t_hi[..., None]) + warm_hi[None, None, :] * t_hi[..., None]
    rgb = np.clip(base * (1.0 - glow[..., None] * 0.72) + tint * glow[..., None], 0.0, 1.0)

    rgba = np.ones((height, width, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb
    bimg = bpy.data.images.new("visor_glow_tmp", width=width, height=height, alpha=False)
    bimg.colorspace_settings.name = "sRGB"
    bimg.pixels.foreach_set(rgba[::-1].ravel())
    bimg.filepath_raw = out_path
    bimg.file_format = "PNG"
    bimg.save()
    return bimg


def create_bunker_materials(tmp_dir: str):
    """Extends create_boiler_materials() with bunker visor glass & warm lintel lamp materials."""
    mats = create_boiler_materials(tmp_dir)

    visor_png = os.path.join(tmp_dir, "visor_glow.png")
    visor_img = make_visor_glow_png(visor_png, width=512, height=128)
    mat_vl, nt_vl, bsdf_vl, _ = _new_mat("Mat_Bunker_Visor_Lit")
    uv_vl = nt_vl.nodes.new("ShaderNodeUVMap")
    uv_vl.uv_map = "VisorUV"
    t_vl = nt_vl.nodes.new("ShaderNodeTexImage")
    t_vl.image = visor_img
    nt_vl.links.new(uv_vl.outputs["UV"], t_vl.inputs["Vector"])
    nt_vl.links.new(t_vl.outputs["Color"], bsdf_vl.inputs["Base Color"])
    nt_vl.links.new(t_vl.outputs["Color"], bsdf_vl.inputs["Emission Color"])
    bsdf_vl.inputs["Emission Strength"].default_value = 0.92
    bsdf_vl.inputs["Roughness"].default_value = 0.18
    bsdf_vl.inputs["Metallic"].default_value = 0.38
    mats["visor_lit"] = mat_vl

    mat_vm, nt_vm, bsdf_vm, _ = _new_mat("Mat_Bunker_Visor_Dim")
    uv_vm = nt_vm.nodes.new("ShaderNodeUVMap")
    uv_vm.uv_map = "VisorUV"
    t_vm = nt_vm.nodes.new("ShaderNodeTexImage")
    t_vm.image = visor_img
    nt_vm.links.new(uv_vm.outputs["UV"], t_vm.inputs["Vector"])
    nt_vm.links.new(t_vm.outputs["Color"], bsdf_vm.inputs["Base Color"])
    nt_vm.links.new(t_vm.outputs["Color"], bsdf_vm.inputs["Emission Color"])
    bsdf_vm.inputs["Emission Strength"].default_value = 0.24
    bsdf_vm.inputs["Roughness"].default_value = 0.18
    bsdf_vm.inputs["Metallic"].default_value = 0.40
    mats["visor_dim"] = mat_vm

    mat_vd, _, bsdf_vd, _ = _new_mat("Mat_Bunker_Visor_Dark")
    bsdf_vd.inputs["Base Color"].default_value = (0.045, 0.058, 0.075, 1.0)
    bsdf_vd.inputs["Roughness"].default_value = 0.20
    bsdf_vd.inputs["Metallic"].default_value = 0.42
    mats["visor_dark"] = mat_vd

    mat_ll, _, bsdf_ll, _ = _new_mat("Mat_Lintel_Amber_Light")
    bsdf_ll.inputs["Base Color"].default_value = (0.95, 0.62, 0.24, 1.0)
    bsdf_ll.inputs["Emission Color"].default_value = (0.95, 0.62, 0.24, 1.0)
    bsdf_ll.inputs["Emission Strength"].default_value = 2.4
    bsdf_ll.inputs["Roughness"].default_value = 0.25
    bsdf_ll.inputs["Metallic"].default_value = 0.05
    mats["lintel_light"] = mat_ll

    return mats


# ---------------------------------------------------------------------------
# Hard-Surface Geometry Builder (Unwrap BEFORE EDGE_SPLIT -> Zero Atlas Waste!)
# ---------------------------------------------------------------------------

class HeroSceneBuilder:
    def __init__(self, name: str):
        self.name = name
        # (obj, keep_uv, uv_weight)
        self.parts = []

    def _finish_bm(self, part_name: str, bm: bmesh.types.BMesh, mat, smooth_angle_deg: float = 42.0,
                   bevel_width: float = 0.0, bevel_segs: int = 1, keep_uv: bool = False,
                   uv_weight: float = 1.0):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel_width > 0.0 and len(bm.edges) > 0:
            sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(32.0)]
            if sharp_edges:
                bmesh.ops.bevel(
                    bm,
                    geom=sharp_edges,
                    offset=bevel_width,
                    segments=bevel_segs,
                    profile=0.5,
                    affect="EDGES",
                    clamp_overlap=True,
                )
        bm.normal_update()
        thresh = math.radians(smooth_angle_deg)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) >= thresh:
                e.smooth = False
            else:
                e.smooth = True

        mesh = bpy.data.meshes.new(f"{self.name}_{part_name}")
        bm.to_mesh(mesh)
        bm.free()

        obj = bpy.data.objects.new(part_name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)
        self.parts.append((obj, keep_uv, uv_weight))
        return obj

    def _xform_mat(self, center, rot=(0.0, 0.0, 0.0)):
        m = Matrix.Translation(Vector(center))
        if rot[2]:
            m = m @ Matrix.Rotation(rot[2], 4, "Z")
        if rot[1]:
            m = m @ Matrix.Rotation(rot[1], 4, "Y")
        if rot[0]:
            m = m @ Matrix.Rotation(rot[0], 4, "X")
        return m

    def add_box(self, name: str, center, size, mat, rot=(0.0, 0.0, 0.0), bevel: float = 0.014,
                bevel_segs: int = 1, uv_weight: float = 1.0):
        bm = bmesh.new()
        sx, sy, sz = size
        mat_x = self._xform_mat(center, rot) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=mat_x)
        return self._finish_bm(name, bm, mat, smooth_angle_deg=38.0, bevel_width=bevel, bevel_segs=bevel_segs, uv_weight=uv_weight)

    def add_trapezoid(self, name: str, center, bot_xy, top_xy, height: float, mat,
                      rot=(0.0, 0.0, 0.0), bevel: float = 0.018, shift_top_xy=(0.0, 0.0), uv_weight: float = 1.0):
        bm = bmesh.new()
        bx, by = bot_xy[0] * 0.5, bot_xy[1] * 0.5
        tx, ty = top_xy[0] * 0.5, top_xy[1] * 0.5
        stx, sty = shift_top_xy
        hz = height * 0.5
        vs = [
            bm.verts.new((-bx, -by, -hz)),
            bm.verts.new((bx, -by, -hz)),
            bm.verts.new((bx, by, -hz)),
            bm.verts.new((-bx, by, -hz)),
            bm.verts.new((-tx + stx, -ty + sty, hz)),
            bm.verts.new((tx + stx, -ty + sty, hz)),
            bm.verts.new((tx + stx, ty + sty, hz)),
            bm.verts.new((-tx + stx, ty + sty, hz)),
        ]
        bm.faces.new((vs[3], vs[2], vs[1], vs[0]))
        bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
        bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
        bm.faces.new((vs[1], vs[2], vs[6], vs[5]))
        bm.faces.new((vs[2], vs[3], vs[7], vs[6]))
        bm.faces.new((vs[3], vs[0], vs[4], vs[7]))
        bmesh.ops.transform(bm, matrix=self._xform_mat(center, rot), verts=bm.verts)
        return self._finish_bm(name, bm, mat, smooth_angle_deg=38.0, bevel_width=bevel, uv_weight=uv_weight)

    def add_sloped_hood(self, name: str, center, bot_xy, top_xy, height: float, mat, bevel: float = 0.015, uv_weight: float = 1.5):
        """Chamfered inward-sloped trapezoidal clerestory louver hood."""
        return self.add_trapezoid(name, center, bot_xy, top_xy, height, mat, bevel=bevel, uv_weight=uv_weight)

    def add_cylinder(self, name: str, center, r_bot: float, r_top: float, height: float,
                     segs: int, mat, rot=(0.0, 0.0, 0.0), cap_ends: bool = True, bevel: float = 0.0,
                     uv_weight: float = 1.0):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=r_bot, radius2=r_top, depth=height, matrix=self._xform_mat(center, rot),
        )
        return self._finish_bm(name, bm, mat, smooth_angle_deg=44.0, bevel_width=bevel, uv_weight=uv_weight)

    def add_cyl_between(self, name: str, p0, p1, r0: float, r1: float, segs: int, mat,
                        cap_ends: bool = True, uv_weight: float = 0.5):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return None
        mid = (v0 + v1) * 0.5
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=length, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4(),
        )
        return self._finish_bm(name, bm, mat, smooth_angle_deg=46.0, uv_weight=uv_weight)

    def add_arched_vault(self, name: str, center_y: float, length_y: float, base_z: float,
                         width_x: float, wall_h: float, arch_r: float, segs: int, mat,
                         bevel: float = 0.014, uv_weight: float = 1.3):
        """Horizontal barrel-vault extrusion running along Y (arched top + straight short lower walls)."""
        bm = bmesh.new()
        hy = length_y * 0.5
        hw = width_x * 0.5
        profile = [(-hw, base_z), (hw, base_z), (hw, base_z + wall_h)]
        for i in range(segs + 1):
            a = math.pi * (i / float(segs))
            px = math.cos(a) * arch_r
            pz = base_z + wall_h + math.sin(a) * arch_r
            profile.append((px, pz))
        profile.append((-hw, base_z + wall_h))

        v_front = [bm.verts.new((px, center_y - hy, pz)) for (px, pz) in profile]
        v_back = [bm.verts.new((px, center_y + hy, pz)) for (px, pz) in profile]
        n = len(profile)
        bm.faces.new(v_front)
        bm.faces.new(list(reversed(v_back)))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((v_front[i], v_back[i], v_back[j], v_front[j]))
        return self._finish_bm(name, bm, mat, smooth_angle_deg=40.0, bevel_width=bevel, uv_weight=uv_weight)

    def add_segmental_arch_vault(self, name: str, center_y: float, length_y: float, base_z: float,
                                 width_x: float, side_h: float, arch_rise: float, segs: int, mat,
                                 bevel: float = 0.012, uv_weight: float = 1.5, hollow_thick: float = 0.0):
        """Wide segmental arch (straight lower sides + gentle shallow curved brow arch)."""
        hy = length_y * 0.5
        hw = width_x * 0.5
        outer = [(-hw, base_z), (hw, base_z), (hw, base_z + side_h)]
        for i in range(segs + 1):
            t = i / float(segs)
            px = hw * (1.0 - 2.0 * t)
            pz = base_z + side_h + math.sin(t * math.pi) * arch_rise
            outer.append((px, pz))
        outer.append((-hw, base_z + side_h))

        bm = bmesh.new()
        if hollow_thick > 0.0:
            # Open-ended arched surround frame sleeve with real inner recess depth!
            iw = hw - hollow_thick
            ish = max(0.08, side_h - hollow_thick * 0.25)
            irise = max(0.03, arch_rise - hollow_thick * 0.15)
            inner = [(-iw, base_z), (iw, base_z), (iw, base_z + ish)]
            for i in range(segs + 1):
                t = i / float(segs)
                px = iw * (1.0 - 2.0 * t)
                pz = base_z + ish + math.sin(t * math.pi) * irise
                inner.append((px, pz))
            inner.append((-iw, base_z + ish))
            n = len(outer)
            vf_o = [bm.verts.new((px, center_y - hy, pz)) for (px, pz) in outer]
            vb_o = [bm.verts.new((px, center_y + hy, pz)) for (px, pz) in outer]
            vf_i = [bm.verts.new((px, center_y - hy, pz)) for (px, pz) in inner]
            vb_i = [bm.verts.new((px, center_y + hy, pz)) for (px, pz) in inner]
            for i in range(n):
                j = (i + 1) % n
                if i == 0:
                    continue  # leave floor open for firebox sill/coal bed
                bm.faces.new((vf_o[i], vb_o[i], vb_o[j], vf_o[j]))
                bm.faces.new((vf_i[j], vb_i[j], vb_i[i], vf_i[i]))
                bm.faces.new((vf_o[i], vf_o[j], vf_i[j], vf_i[i]))
                bm.faces.new((vb_o[j], vb_o[i], vb_i[i], vb_i[j]))
        else:
            vf = [bm.verts.new((px, center_y - hy, pz)) for (px, pz) in outer]
            vb = [bm.verts.new((px, center_y + hy, pz)) for (px, pz) in outer]
            bm.faces.new(vf)
            bm.faces.new(list(reversed(vb)))
            n = len(outer)
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
        return self._finish_bm(name, bm, mat, smooth_angle_deg=40.0, bevel_width=bevel, uv_weight=uv_weight)

    def add_firebox_backdrop(self, name: str, y_pos: float, base_z: float, width_x: float,
                             side_h: float, arch_rise: float, segs: int, mat, uv_weight: float = 3.2):
        """Dedicated segmental-arch flame backdrop wall facing -Y with exact FireUV [0..1]."""
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("FireUV")
        hw = width_x * 0.5
        max_z = base_z + side_h + arch_rise
        pts = [(-hw, base_z), (hw, base_z), (hw, base_z + side_h)]
        for i in range(segs + 1):
            t = i / float(segs)
            pts.append((hw * (1.0 - 2.0 * t), base_z + side_h + math.sin(t * math.pi) * arch_rise))
        pts.append((-hw, base_z + side_h))
        verts = [bm.verts.new((px, y_pos, pz)) for (px, pz) in pts]
        f = bm.faces.new(verts)
        for loop in f.loops:
            vx, _, vz = loop.vert.co
            u = (vx + hw) / max(0.01, width_x)
            v = (vz - base_z) / max(0.01, max_z - base_z)
            loop[uv_layer].uv = (u, v)
        bm.normal_update()
        f.normal_update()
        if f.normal.dot(Vector((0.0, -1.0, 0.0))) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=[f])
        f.smooth = False
        mesh = bpy.data.meshes.new(f"{self.name}_{name}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)
        self.parts.append((obj, True, uv_weight))
        return obj

    def add_arch_rib(self, name: str, y_pos: float, thickness_y: float, base_z: float,
                     wall_h: float, r_inner: float, r_outer: float, segs: int, mat,
                     add_rivets: bool = True, rivet_mat=None, double_row: bool = False):
        """Raised bolted circumferential flange rib hugging the arched boiler drum + optional double-row rivets."""
        bm = bmesh.new()
        hy = thickness_y * 0.5
        rings_f = []
        rings_b = []
        for i in range(segs + 1):
            a = math.pi * (i / float(segs))
            ca, sa = math.cos(a), math.sin(a)
            rings_f.append((
                bm.verts.new((ca * r_inner, y_pos - hy, base_z + wall_h + sa * r_inner)),
                bm.verts.new((ca * r_outer, y_pos - hy, base_z + wall_h + sa * r_outer)),
            ))
            rings_b.append((
                bm.verts.new((ca * r_inner, y_pos + hy, base_z + wall_h + sa * r_inner)),
                bm.verts.new((ca * r_outer, y_pos + hy, base_z + wall_h + sa * r_outer)),
            ))
        for i in range(segs):
            fi0, fo0 = rings_f[i]
            fi1, fo1 = rings_f[i + 1]
            bi0, bo0 = rings_b[i]
            bi1, bo1 = rings_b[i + 1]
            bm.faces.new((fi0, fo0, fo1, fi1))
            bm.faces.new((bi1, bo1, bo0, bi0))
            bm.faces.new((fo0, bo0, bo1, fo1))
            bm.faces.new((fi1, bi1, bi0, fi0))
        bm.faces.new((rings_f[0][0], rings_b[0][0], rings_b[0][1], rings_f[0][1]))
        bm.faces.new((rings_f[-1][1], rings_b[-1][1], rings_b[-1][0], rings_f[-1][0]))
        self._finish_bm(name, bm, mat, smooth_angle_deg=38.0, uv_weight=0.85)

        if add_rivets and rivet_mat is not None:
            rm = bmesh.new()
            y_rows = (y_pos - hy * 0.55, y_pos + hy * 0.55) if double_row else (y_pos,)
            step_n = max(10, int(segs * 0.68))
            for yr in y_rows:
                for i in range(1, step_n):
                    a = math.pi * (i / float(step_n))
                    ca, sa = math.cos(a), math.sin(a)
                    rmid = r_outer + 0.005
                    bmesh.ops.create_icosphere(
                        rm, subdivisions=1, radius=0.017,
                        matrix=Matrix.Translation((ca * rmid, yr, base_z + wall_h + sa * rmid)),
                    )
            # Low uv_weight so rivets never steal precious atlas pixels from hero surfaces!
            self._finish_bm(f"{name}_rivets", rm, rivet_mat, smooth_angle_deg=60.0, uv_weight=0.22)

    def add_drum_seam_strap(self, name: str, y_start: float, y_end: float, angle_deg: float,
                            base_z: float, wall_h: float, arch_r: float, width: float, thick: float,
                            mat, rivet_mat=None):
        """Longitudinal riveted steel lap-seam strap running along the cylindrical boiler drum."""
        a = math.radians(angle_deg)
        ca, sa = math.cos(a), math.sin(a)
        px = ca * (arch_r + thick * 0.35)
        pz = base_z + wall_h + sa * (arch_r + thick * 0.35)
        ymid = 0.5 * (y_start + y_end)
        ylen = abs(y_end - y_start)
        self.add_box(name, (px, ymid, pz), (thick, ylen, width), mat, rot=(0.0, -a, 0.0), bevel=0.004, uv_weight=0.55)
        if rivet_mat is not None:
            rm = bmesh.new()
            n = max(6, int(ylen / 0.22))
            for i in range(n + 1):
                yy = y_start + (y_end - y_start) * (i / float(n))
                rx = ca * (arch_r + thick * 0.85)
                rz = base_z + wall_h + sa * (arch_r + thick * 0.85)
                bmesh.ops.create_icosphere(rm, subdivisions=1, radius=0.014, matrix=Matrix.Translation((rx, yy, rz)))
            self._finish_bm(f"{name}_rivets", rm, rivet_mat, smooth_angle_deg=60.0, uv_weight=0.20)

    def add_swept_pipe(self, name: str, pts, radius: float, segs: int, mat, flange_mat=None,
                       bend_radius: float = 0.14, flanges: bool = True, flange_every_bend: bool = True,
                       uv_weight: float = 1.0):
        raw = [Vector(p) for p in pts]
        path = []
        for i, p in enumerate(raw):
            if i == 0 or i == len(raw) - 1:
                path.append(p)
                continue
            v1, v2 = raw[i - 1] - p, raw[i + 1] - p
            l1, l2 = v1.length, v2.length
            if l1 < 1e-4 or l2 < 1e-4:
                continue
            d1, d2 = v1.normalized(), v2.normalized()
            if d1.dot(d2) < -0.98:
                path.append(p)
                continue
            br = min(bend_radius, l1 * 0.42, l2 * 0.42)
            ps, pe = p + d1 * br, p + d2 * br
            for k in range(5):
                t = k / 4.0
                path.append((1 - t) * (1 - t) * ps + 2 * (1 - t) * t * p + t * t * pe)

        bm = bmesh.new()
        rings = []
        prev_up = None
        for i, p in enumerate(path):
            if i == 0:
                tang = (path[1] - path[0]).normalized()
            elif i == len(path) - 1:
                tang = (path[-1] - path[-2]).normalized()
            else:
                tang = (path[i + 1] - path[i - 1]).normalized()
            if prev_up is None:
                ref = Vector((0, 0, 1)) if abs(tang.z) < 0.85 else Vector((1, 0, 0))
                side = tang.cross(ref).normalized()
                up = side.cross(tang).normalized()
            else:
                up = prev_up - tang * prev_up.dot(tang)
                if up.length < 1e-4:
                    ref = Vector((0, 0, 1)) if abs(tang.z) < 0.85 else Vector((1, 0, 0))
                    up = tang.cross(ref).normalized()
                else:
                    up.normalize()
                side = tang.cross(up).normalized()
            prev_up = up
            rings.append([
                bm.verts.new(p + (side * math.cos(2.0 * math.pi * s / segs) + up * math.sin(2.0 * math.pi * s / segs)) * radius)
                for s in range(segs)
            ])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        self._finish_bm(name, bm, mat, smooth_angle_deg=55.0, uv_weight=uv_weight)

        if flanges:
            fmat = flange_mat or mat
            fm = bmesh.new()
            for i in range(len(raw) - 1):
                a, b = raw[i], raw[i + 1]
                d = b - a
                if d.length < radius * 2.2:
                    continue
                dn = d.normalized()
                fracs = [0.22, 0.78] if (d.length > 0.65 and flange_every_bend) else [0.5]
                for fr in fracs:
                    cp = a + d * fr
                    q = Vector((0, 0, 1)).rotation_difference(dn)
                    bmesh.ops.create_cone(
                        fm, cap_ends=True, segments=segs,
                        radius1=radius * 1.38, radius2=radius * 1.38, depth=radius * 0.48,
                        matrix=Matrix.Translation(cp) @ q.to_matrix().to_4x4(),
                    )
            if len(fm.verts) > 0:
                self._finish_bm(f"{name}_flanges", fm, fmat, smooth_angle_deg=38.0, uv_weight=0.55)
            else:
                fm.free()

    def add_spoked_handwheel(self, name: str, center, radius: float, axis: str, mat_wheel, mat_stem,
                             spokes: int = 5, uv_weight: float = 2.8):
        c = Vector(center)
        if axis == "X":
            rot, n = (0.0, math.pi * 0.5, 0.0), Vector((1, 0, 0))
        elif axis == "-X":
            rot, n = (0.0, -math.pi * 0.5, 0.0), Vector((-1, 0, 0))
        elif axis == "Y":
            rot, n = (-math.pi * 0.5, 0.0, 0.0), Vector((0, 1, 0))
        elif axis == "-Y":
            rot, n = (math.pi * 0.5, 0.0, 0.0), Vector((0, -1, 0))
        else:
            rot, n = (0.0, 0.0, 0.0), Vector((0, 0, 1))

        bm = bmesh.new()
        major_s, minor_s, tube_r = 22, 8, radius * 0.145
        rings = []
        for i in range(major_s):
            th = 2.0 * math.pi * (i / float(major_s))
            ct, st = math.cos(th), math.sin(th)
            rings.append([
                bm.verts.new((ct * (radius + math.cos(2.0 * math.pi * j / minor_s) * tube_r),
                              st * (radius + math.cos(2.0 * math.pi * j / minor_s) * tube_r),
                              math.sin(2.0 * math.pi * j / minor_s) * tube_r))
                for j in range(minor_s)
            ])
        for i in range(major_s):
            r0, r1 = rings[i], rings[(i + 1) % major_s]
            for j in range(minor_s):
                jn = (j + 1) % minor_s
                bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
        for s in range(spokes):
            a = 2.0 * math.pi * (s / float(spokes))
            v1 = Vector((math.cos(a) * radius * 0.96, math.sin(a) * radius * 0.96, 0.0))
            q = Vector((0, 0, 1)).rotation_difference(v1.normalized())
            bmesh.ops.create_cone(
                bm, cap_ends=True, segments=6, radius1=radius * 0.088, radius2=radius * 0.075,
                depth=v1.length, matrix=Matrix.Translation(v1 * 0.5) @ q.to_matrix().to_4x4(),
            )
        bmesh.ops.transform(bm, matrix=self._xform_mat(c, rot), verts=bm.verts)
        self._finish_bm(f"{name}_wheel", bm, mat_wheel, smooth_angle_deg=55.0, uv_weight=uv_weight)
        # Bolted cast-iron bonnet flange + stem anchoring cleanly into pipe
        self.add_cyl_between(f"{name}_bonnet", c - n * 0.14, c - n * 0.22, radius * 0.34, radius * 0.34, 10, mat_stem, uv_weight=0.7)
        self.add_cyl_between(f"{name}_hub", c + n * 0.045, c - n * 0.15, radius * 0.24, radius * 0.17, 10, mat_stem, uv_weight=0.7)

    def add_ladder(self, name: str, base_pos, height: float, width: float, face_normal, mat,
                   rung_step: float = 0.21, uv_weight: float = 0.45):
        bp = Vector(base_pos)
        fn = Vector(face_normal).normalized()
        right = Vector((0, 0, 1)).cross(fn).normalized()
        hw = width * 0.5
        bm = bmesh.new()
        for sx in (-1.0, 1.0):
            mid = bp + right * (sx * hw) + Vector((0, 0, height * 0.5))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.016, radius2=0.016, depth=height, matrix=Matrix.Translation(mid))
        rungs = max(2, int(height / rung_step))
        for i in range(1, rungs + 1):
            z = height * (i / float(rungs + 0.3))
            p0 = bp - right * hw + Vector((0, 0, z))
            p1 = bp + right * hw + Vector((0, 0, z))
            mid = (p0 + p1) * 0.5
            q = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized())
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.011, radius2=0.011, depth=width, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4())
        for frac in (0.15, 0.50, 0.85):
            z = height * frac
            for sx in (-1.0, 1.0):
                p0 = bp + right * (sx * hw) + Vector((0, 0, z))
                p1 = p0 - fn * 0.14
                mid = (p0 + p1) * 0.5
                q = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized())
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.012, radius2=0.012, depth=0.16, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4())
        return self._finish_bm(name, bm, mat, smooth_angle_deg=42.0, uv_weight=uv_weight)

    def add_curved_drum_ladder(self, name: str, y_center: float, width: float, base_z: float,
                               wall_h: float, drum_r: float, ang_start_deg: float, ang_end_deg: float,
                               rungs: int, mat, uv_weight: float = 0.45):
        """Maintenance ladder curving snugly along the boiler barrel vault cylinder arc."""
        bm = bmesh.new()
        hw = width * 0.5
        segs = max(8, rungs)
        pts_c = []
        for i in range(segs + 1):
            t = i / float(segs)
            a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * t)
            r_off = drum_r + 0.085
            pts_c.append(Vector((math.cos(a) * r_off, y_center, base_z + wall_h + math.sin(a) * r_off)))
        for sy in (-hw, hw):
            for i in range(segs):
                p0 = pts_c[i] + Vector((0, sy, 0))
                p1 = pts_c[i + 1] + Vector((0, sy, 0))
                d = p1 - p0
                q = Vector((0, 0, 1)).rotation_difference(d.normalized())
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.016, radius2=0.016, depth=d.length * 1.08,
                                      matrix=Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4())
        for i in range(rungs + 1):
            t = i / float(max(1, rungs))
            a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * t)
            r_off = drum_r + 0.085
            pc = Vector((math.cos(a) * r_off, y_center, base_z + wall_h + math.sin(a) * r_off))
            q = Vector((0, 0, 1)).rotation_difference(Vector((0, 1, 0)))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.011, radius2=0.011, depth=width,
                                  matrix=Matrix.Translation(pc) @ q.to_matrix().to_4x4())
        # Stand-off brackets anchoring curve to boiler drum
        for t in (0.15, 0.50, 0.85):
            a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * t)
            ca, sa = math.cos(a), math.sin(a)
            for sy in (-hw, hw):
                p0 = Vector((ca * (drum_r - 0.01), y_center + sy, base_z + wall_h + sa * (drum_r - 0.01)))
                p1 = Vector((ca * (drum_r + 0.085), y_center + sy, base_z + wall_h + sa * (drum_r + 0.085)))
                d = p1 - p0
                q = Vector((0, 0, 1)).rotation_difference(d.normalized())
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.012, radius2=0.012, depth=d.length,
                                      matrix=Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4())
        return self._finish_bm(name, bm, mat, smooth_angle_deg=42.0, uv_weight=uv_weight)

    def add_louver_panel(self, name: str, center, width: float, height: float, slats: int,
                         face_normal, mat_frame, mat_slat, uv_weight: float = 2.0):
        c = Vector(center)
        fn = Vector(face_normal).normalized()
        right = Vector((0, 0, 1)).cross(fn).normalized()
        up = Vector((0, 0, 1))
        rot_m = Matrix((right, fn, up)).transposed().to_4x4()
        base_m = Matrix.Translation(c) @ rot_m

        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0, matrix=base_m @ Matrix.Translation((0, -0.022, 0)) @ Matrix.Diagonal((width, 0.055, height, 1)))
        self._finish_bm(f"{name}_back", bm_f, mat_frame, smooth_angle_deg=35.0, uv_weight=uv_weight * 0.7)

        bm_s = bmesh.new()
        step = (height * 0.86) / float(max(1, slats))
        z0 = -height * 0.43 + step * 0.5
        for i in range(slats):
            zz = z0 + i * step
            sm = base_m @ Matrix.Translation((0, 0.022, zz)) @ Matrix.Rotation(math.radians(-28.0), 4, "X") @ Matrix.Diagonal((width * 0.94, 0.058, step * 0.44, 1))
            bmesh.ops.create_cube(bm_s, size=1.0, matrix=sm)
        self._finish_bm(f"{name}_slats", bm_s, mat_slat, smooth_angle_deg=38.0, uv_weight=uv_weight)

    def add_pressure_gauge(self, name: str, center, radius: float, face_normal, mat_brass, mat_dial,
                           uv_weight: float = 4.2):
        """Chamfered dark-brass analog gauge housing with proud upright DialUV enamel face."""
        c = Vector(center)
        fn = Vector(face_normal).normalized()
        q = Vector((0, 0, 1)).rotation_difference(fn)
        rot_e = q.to_euler()
        self.add_cylinder(f"{name}_body", c - fn * 0.032, radius * 1.15, radius * 1.10, 0.068, 20, mat_brass, rot=rot_e, bevel=0.006, uv_weight=1.4)

        # Build dial disc with UP aligned with world +Z so 12 o'clock is truly UP!
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("DialUV")
        right = Vector((0, 0, 1)).cross(fn).normalized()
        up = fn.cross(right).normalized()  # right x up = fn -> outward face!
        # Verify handedness: we want viewer looking along -fn to see right on their RIGHT
        if right.cross(up).dot(fn) < 0:
            right = -right
        center_dial = c + fn * 0.024
        segs = 20
        verts = []
        for i in range(segs):
            a = 2.0 * math.pi * (i / float(segs))
            co = center_dial + (right * math.cos(a) + up * math.sin(a)) * (radius * 0.94)
            verts.append(bm.verts.new(co))
        f = bm.faces.new(verts)
        for loop in f.loops:
            rel = loop.vert.co - center_dial
            lx = rel.dot(-right)  # viewer's left-to-right when staring into -fn
            ly = rel.dot(up)      # bottom-to-top
            loop[uv_layer].uv = (0.5 + lx / (radius * 1.92), 0.5 + ly / (radius * 1.92))
        bm.normal_update()
        f.normal_update()
        if f.normal.dot(fn) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=[f])
        f.smooth = False
        mesh = bpy.data.meshes.new(f"{self.name}_{name}_dial")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"{name}_dial", mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat_dial)
        self.parts.append((obj, True, uv_weight))

    def add_contoured_snow_pad(self, name: str, center, size_xy, thickness: float, mat,
                               seed: int = 1, rot_z: float = 0.0, arch_drop: float = 0.0,
                               uv_weight: float = 0.55, round_corners: bool = False):
        """Thin wind-sculpted beveled snow blanket conforming cleanly to concrete ledges or arches."""
        rng = random.Random(seed)
        sx, sy = size_xy
        nx, ny = 8, 6
        bm = bmesh.new()
        top_grid = []
        bot_grid = []
        for j in range(ny + 1):
            vy_n = (j / float(ny)) * 2.0 - 1.0
            t_row, b_row = [], []
            for i in range(nx + 1):
                vx_n = (i / float(nx)) * 2.0 - 1.0
                if round_corners:
                    r2 = vx_n * vx_n + vy_n * vy_n
                    rad_lim = math.sqrt(max(1.0, r2))
                    px_n, py_n = vx_n / rad_lim, vy_n / rad_lim
                    edge_f = max(0.0, 1.0 - (px_n * px_n + py_n * py_n))
                else:
                    px_n, py_n = vx_n, vy_n
                    edge_f = max(0.0, (1.0 - px_n * px_n) * (1.0 - py_n * py_n))
                edge_h = math.pow(edge_f, 0.45)
                wob = 1.0 + 0.14 * math.sin(px_n * 3.1 + seed) * math.cos(py_n * 2.8 - seed * 0.6) + rng.uniform(-0.04, 0.04)
                px = px_n * sx * 0.5 * (0.92 + 0.08 * wob)
                py = py_n * sy * 0.5 * (0.92 + 0.08 * wob)
                drop = arch_drop * (px_n * px_n)
                tz = edge_h * thickness * (0.85 + 0.25 * math.sin(px_n * 2.4 + seed)) - drop
                bz = -0.008 - drop
                t_row.append(bm.verts.new((px, py, tz)))
                b_row.append(bm.verts.new((px, py, bz)))
            top_grid.append(t_row)
            bot_grid.append(b_row)
        for j in range(ny):
            for i in range(nx):
                bm.faces.new((top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]))
                bm.faces.new((bot_grid[j][i + 1], bot_grid[j][i], bot_grid[j + 1][i], bot_grid[j + 1][i + 1]))
        for i in range(nx):
            bm.faces.new((bot_grid[0][i], bot_grid[0][i + 1], top_grid[0][i + 1], top_grid[0][i]))
            bm.faces.new((bot_grid[ny][i + 1], bot_grid[ny][i], top_grid[ny][i], top_grid[ny][i + 1]))
        for j in range(ny):
            bm.faces.new((bot_grid[j + 1][0], bot_grid[j][0], top_grid[j][0], top_grid[j + 1][0]))
            bm.faces.new((bot_grid[j][nx], bot_grid[j + 1][nx], top_grid[j + 1][nx], top_grid[j][nx]))
        bmesh.ops.transform(bm, matrix=self._xform_mat(center, (0.0, 0.0, rot_z)), verts=bm.verts)
        return self._finish_bm(name, bm, mat, smooth_angle_deg=72.0, uv_weight=uv_weight)

    def add_octagonal_frustum(self, name: str, center_xy, z_bot: float, z_top: float,
                              apothem_bot: float, apothem_top: float, mat,
                              bevel: float = 0.018, uv_weight: float = 1.3):
        """Flat-sided regular octagonal frustum with flat faces aligned strictly to +-X and +-Y."""
        cx, cy = center_xy
        rb = apothem_bot / math.cos(math.pi / 8.0)
        rt = apothem_top / math.cos(math.pi / 8.0)
        bm = bmesh.new()
        v_bot, v_top = [], []
        for k in range(8):
            a = math.radians(22.5 + k * 45.0)
            ca, sa = math.cos(a), math.sin(a)
            v_bot.append(bm.verts.new((cx + ca * rb, cy + sa * rb, z_bot)))
            v_top.append(bm.verts.new((cx + ca * rt, cy + sa * rt, z_top)))
        for k in range(8):
            nk = (k + 1) % 8
            bm.faces.new((v_bot[k], v_bot[nk], v_top[nk], v_top[k]))
        bm.faces.new(list(reversed(v_bot)))
        bm.faces.new(v_top)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel > 0.0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        return self._finish_bm(name, bm, mat, smooth_angle_deg=35.0, uv_weight=uv_weight)

    def add_octagonal_railing(self, name: str, center_xy, z_base: float, apothem: float,
                              height: float, mat, skip_back_half_x: float = 0.0, uv_weight: float = 0.32):
        """Slender tubular posts + dual rails around an octagonal deck, skipping rear stack opening."""
        cx, cy = center_xy
        r = apothem / math.cos(math.pi / 8.0)
        verts = []
        for k in range(8):
            a = math.radians(22.5 + k * 45.0)
            verts.append(Vector((cx + math.cos(a) * r, cy + math.sin(a) * r, z_base)))

        def _skipped(pt: Vector) -> bool:
            return skip_back_half_x > 0.0 and pt.y > cy + apothem * 0.5 and abs(pt.x - cx) < skip_back_half_x

        bm = bmesh.new()
        for k in range(8):
            p0 = verts[k]
            p1 = verts[(k + 1) % 8]
            # Split each side into 2 rail segments with mid-post for clean industrial spacing
            pm = (p0 + p1) * 0.5
            pts = (p0, pm, p1)
            for p in (p0, pm):
                if not _skipped(p):
                    mid = p + Vector((0.0, 0.0, height * 0.5))
                    bmesh.ops.create_cone(
                        bm, cap_ends=True, segments=6, radius1=0.013, radius2=0.013,
                        depth=height, matrix=Matrix.Translation(mid),
                    )
            for j in range(2):
                a_pt, b_pt = pts[j], pts[j + 1]
                if _skipped(a_pt) and _skipped(b_pt):
                    continue
                if _skipped((a_pt + b_pt) * 0.5):
                    continue
                for hz in (height * 0.52, height * 0.96):
                    q0 = a_pt + Vector((0.0, 0.0, hz))
                    q1 = b_pt + Vector((0.0, 0.0, hz))
                    d = q1 - q0
                    if d.length < 1e-4:
                        continue
                    rot_q = Vector((0, 0, 1)).rotation_difference(d.normalized())
                    bmesh.ops.create_cone(
                        bm, cap_ends=True, segments=6, radius1=0.012, radius2=0.012,
                        depth=d.length, matrix=Matrix.Translation((q0 + q1) * 0.5) @ rot_q.to_matrix().to_4x4(),
                    )
        return self._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=uv_weight)

    def add_cage_ladder(self, name: str, base_pos, height: float, width: float, face_normal,
                        mat, rung_step: float = 0.22, cage_start_h: float = 0.52, uv_weight: float = 0.36):
        """Industrial ladder with semicircular safety cage hoops and vertical rear spine bars."""
        bp = Vector(base_pos)
        fn = Vector(face_normal).normalized()
        right = Vector((0, 0, 1)).cross(fn).normalized()
        hw = width * 0.5
        bm = bmesh.new()

        # Side rails & rungs
        for sx in (-1.0, 1.0):
            mid = bp + right * (sx * hw) + Vector((0, 0, height * 0.5))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.015, radius2=0.015, depth=height, matrix=Matrix.Translation(mid))
        rungs = max(2, int(height / rung_step))
        for i in range(1, rungs + 1):
            z = height * (i / float(rungs + 0.3))
            p0 = bp - right * hw + Vector((0, 0, z))
            p1 = bp + right * hw + Vector((0, 0, z))
            q = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized())
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.010, radius2=0.010, depth=width,
                                  matrix=Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4())
        # Wall stand-off brackets
        for frac in (0.14, 0.45, 0.78):
            z = height * frac
            for sx in (-1.0, 1.0):
                p0 = bp + right * (sx * hw) + Vector((0, 0, z))
                p1 = p0 - fn * 0.14
                q = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized())
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.011, radius2=0.011, depth=0.15,
                                      matrix=Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4())

        # Safety cage hoops & rear spine bars
        cage_r = width * 0.88
        cage_c_off = fn * (cage_r * 0.58)
        hoop_h_list = []
        hz = cage_start_h
        while hz <= height - 0.04:
            hoop_h_list.append(hz)
            hz += 0.44
        if hoop_h_list and hoop_h_list[-1] < height - 0.12:
            hoop_h_list.append(height - 0.05)

        hoop_segs = 6
        for zz in hoop_h_list:
            pts = []
            for j in range(hoop_segs + 1):
                ang = math.radians(-85.0 + 170.0 * (j / float(hoop_segs)))
                pts.append(bp + cage_c_off + (fn * math.cos(ang) + right * math.sin(ang)) * cage_r + Vector((0, 0, zz)))
            for j in range(hoop_segs):
                p0, p1 = pts[j], pts[j + 1]
                d = p1 - p0
                q = Vector((0, 0, 1)).rotation_difference(d.normalized())
                bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.009, radius2=0.009, depth=d.length * 1.05,
                                      matrix=Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4())
        if len(hoop_h_list) >= 2:
            z0, z1 = hoop_h_list[0], hoop_h_list[-1]
            span = z1 - z0
            zm = 0.5 * (z0 + z1)
            for ang_deg in (-52.0, 0.0, 52.0):
                ang = math.radians(ang_deg)
                sp_xy = bp + cage_c_off + (fn * math.cos(ang) + right * math.sin(ang)) * cage_r
                bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.009, radius2=0.009, depth=span,
                                      matrix=Matrix.Translation(sp_xy + Vector((0, 0, zm))))
        return self._finish_bm(name, bm, mat, smooth_angle_deg=45.0, uv_weight=uv_weight)

    def add_standard_pipe_socket(self, name: str, wall_pos, out_dir, length: float,
                                 mat_pipe, mat_flange, mat_bolt, mat_bore,
                                 r_pipe: float = 0.205, r_bore: float = 0.156,
                                 r_flange: float = 0.270, flange_w: float = 0.068,
                                 n_bolts: int = 12, segs: int = 20):
        """Standard Cold Crank ground-level 12-bolt pipe socket (Y=0.880 m, r_out=0.270 m).
        Outer mating face sits exactly at wall_pos + out_dir.normalized() * length.
        """
        wp = Vector(wall_pos)
        fwd = Vector(out_dir).normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        right = up_ref.cross(fwd).normalized()
        up = fwd.cross(right).normalized()

        # Frame matrix maps local +Z -> fwd, local X -> right, local Y -> up
        frame = Matrix((
            (right.x, up.x, fwd.x, wp.x),
            (right.y, up.y, fwd.y, wp.y),
            (right.z, up.z, fwd.z, wp.z),
            (0.0,     0.0,  0.0,   1.0),
        ))

        def _ring_pt(d_val: float, rad: float, ang: float) -> Vector:
            return frame @ Vector((math.cos(ang) * rad, math.sin(ang) * rad, d_val))

        # 1. Outer pipe barrel (0.0 -> length - flange_w * 0.5) + wall-penetration collar
        d_bar_end = max(0.08, length - flange_w * 0.5)
        bm_bar = bmesh.new()
        bmesh.ops.create_cone(
            bm_bar, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r_pipe, radius2=r_pipe, depth=d_bar_end,
            matrix=frame @ Matrix.Translation((0.0, 0.0, d_bar_end * 0.5)),
        )
        self._finish_bm(f"{name}_barrel", bm_bar, mat_pipe, smooth_angle_deg=42.0, uv_weight=0.75)

        bm_col = bmesh.new()
        col_w = 0.065
        col_c = min(0.08, d_bar_end * 0.45)
        bmesh.ops.create_cone(
            bm_col, cap_ends=True, cap_tris=False, segments=segs,
            radius1=0.252, radius2=0.252, depth=col_w,
            matrix=frame @ Matrix.Translation((0.0, 0.0, col_c)),
        )
        self._finish_bm(f"{name}_wall_collar", bm_col, mat_flange, smooth_angle_deg=35.0, uv_weight=0.35)

        # 2. Annular 12-bolt end-flange (r_in = r_bore + 0.006 prevents coplanar Z-fighting teeth!)
        d0 = length - flange_w
        d1 = length
        r_in_fl = r_bore + 0.006
        bm_fl = bmesh.new()
        vo0, vo1, vi0, vi1 = [], [], [], []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            vo0.append(bm_fl.verts.new(_ring_pt(d0, r_flange, a)))
            vo1.append(bm_fl.verts.new(_ring_pt(d1, r_flange, a)))
            vi0.append(bm_fl.verts.new(_ring_pt(d0, r_in_fl, a)))
            vi1.append(bm_fl.verts.new(_ring_pt(d1, r_in_fl, a)))
        for i in range(segs):
            j = (i + 1) % segs
            bm_fl.faces.new((vo0[i], vo0[j], vo1[j], vo1[i]))
            bm_fl.faces.new((vo0[j], vo0[i], vi0[i], vi0[j]))
            bm_fl.faces.new((vo1[i], vo1[j], vi1[j], vi1[i]))
            bm_fl.faces.new((vi0[j], vi1[j], vi1[i], vi0[i]))
        self._finish_bm(f"{name}_flange", bm_fl, mat_flange, smooth_angle_deg=34.0, uv_weight=0.55)

        # 12 proud hex bolts (protruding 12mm past outer face & 14mm behind inner face)
        bm_bt = bmesh.new()
        r_bolt_ring = 0.238
        b_d0 = d0 - 0.014
        b_d1 = d1 + 0.012
        b_depth = b_d1 - b_d0
        b_mid = 0.5 * (b_d0 + b_d1)
        for i in range(n_bolts):
            a = (2.0 * math.pi * i) / n_bolts + math.pi / n_bolts
            bm_m = frame @ Matrix.Translation((math.cos(a) * r_bolt_ring, math.sin(a) * r_bolt_ring, b_mid))
            bmesh.ops.create_cone(
                bm_bt, cap_ends=True, cap_tris=False, segments=6,
                radius1=0.020, radius2=0.020, depth=b_depth, matrix=bm_m,
            )
        self._finish_bm(f"{name}_bolts", bm_bt, mat_bolt, smooth_angle_deg=20.0, uv_weight=0.22)

        # 3. Hollow pitch-black soot bore + recessed back-cap (bypass _finish_bm so recalc never flips open tube!)
        bm_br = bmesh.new()
        d_cap = min(0.04, d1 - 0.06)
        rb0, rb1 = [], []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            rb0.append(bm_br.verts.new(_ring_pt(d_cap, r_bore, a)))
            rb1.append(bm_br.verts.new(_ring_pt(d1, r_bore, a)))
        for i in range(segs):
            j = (i + 1) % segs
            bm_br.faces.new((rb0[j], rb1[j], rb1[i], rb0[i]))
        cap_f = bm_br.faces.new(rb0)
        bm_br.normal_update()
        for f in bm_br.faces:
            fc = f.calc_center_median()
            local_c = frame.inverted() @ fc
            if f == cap_f:
                want = fwd
            else:
                want = (frame.to_3x3() @ Vector((-local_c.x, -local_c.y, 0.0))).normalized()
            if f.normal.dot(want) < 0.0:
                f.normal_flip()
            f.smooth = (f != cap_f)
        for e in bm_br.edges:
            e.smooth = (cap_f not in e.link_faces)
        mesh_br = bpy.data.meshes.new(f"{self.name}_{name}_bore")
        bm_br.to_mesh(mesh_br)
        bm_br.free()
        obj_br = bpy.data.objects.new(f"{name}_bore", mesh_br)
        bpy.context.collection.objects.link(obj_br)
        obj_br.data.materials.append(mat_bore)
        self.parts.append((obj_br, False, 0.35))

    def _poly_uv_area(self, poly, uv_layer):
        uvs = [uv_layer[li].uv for li in poly.loop_indices]
        if len(uvs) < 3:
            return 0.0
        acc = 0.0
        u0, v0 = uvs[0]
        for i in range(1, len(uvs) - 1):
            x1, y1 = uvs[i].x - u0, uvs[i].y - v0
            x2, y2 = uvs[i + 1].x - u0, uvs[i + 1].y - v0
            acc += abs(x1 * y2 - x2 * y1) * 0.5
        return acc

    def finalize_and_bake(self, stem: str, out_dir: str = OUT_DIR, albedo_res: int = 4096,
                          aux_res: int = 1024, normal_res: int = 2048, ao_samples: int = 4,
                          ao_distance: float = 0.72, mat_cls: float = 1.0, tmp_dir: str = None):
        if tmp_dir is None:
            tmp_dir = tempfile.mkdtemp(prefix=f"hero_bake_{stem}_")
        os.makedirs(tmp_dir, exist_ok=True)
        os.makedirs(out_dir, exist_ok=True)

        # STEP A: Unwrap each welded/un-split part cleanly BEFORE join & EDGE_SPLIT!
        # Scale each part's UV islands proportionally to sqrt(world_area) * uv_weight
        part_stats = []
        bpy.ops.object.select_all(action="DESELECT")
        for obj, keep_uv, uv_w in self.parts:
            if not keep_uv:
                if not obj.data.uv_layers:
                    obj.data.uv_layers.new(name="UVMap")
                else:
                    obj.data.uv_layers[0].name = "UVMap"
            elif "UVMap" not in obj.data.uv_layers:
                obj.data.uv_layers.new(name="UVMap")
            obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]

            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(
                angle_limit=math.radians(66.0),
                island_margin=0.004,
                area_weight=0.0,
                correct_aspect=True,
                scale_to_bounds=False,
            )
            bpy.ops.object.mode_set(mode="OBJECT")
            obj.select_set(False)

            uv_d = obj.data.uv_layers["UVMap"].data
            w_area = sum(p.area for p in obj.data.polygons)
            u_area = sum(self._poly_uv_area(p, uv_d) for p in obj.data.polygons)
            target_u_area = max(1e-6, w_area * (uv_w ** 2))
            if u_area > 1e-8:
                s = math.sqrt(target_u_area / u_area)
                us = [d.uv.x for d in uv_d]
                vs = [d.uv.y for d in uv_d]
                cu = 0.5 * (min(us) + max(us))
                cv = 0.5 * (min(vs) + max(vs))
                for d in uv_d:
                    d.uv.x = (d.uv.x - cu) * s
                    d.uv.y = (d.uv.y - cv) * s
                part_stats.append((obj.name, w_area, uv_w, target_u_area))

        # Pre-normalize combined UV area to ~0.72 so pack_islands(scale=False) fits tightly in 1x1!
        total_u = sum(ps[3] for ps in part_stats)
        if total_u > 1e-6:
            norm_s = math.sqrt(0.70 / total_u)
            for obj, _, _ in self.parts:
                for d in obj.data.uv_layers["UVMap"].data:
                    d.uv.x *= norm_s
                    d.uv.y *= norm_s

        # STEP B: Join all parts into one welded mesh & pack UV islands preserving hero ratios!
        bpy.ops.object.select_all(action="DESELECT")
        for obj, _, _ in self.parts:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0][0]
        if len(self.parts) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = stem
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        # Ground strictly at Z = 0.0
        min_z = min(v.co.z for v in obj.data.vertices)
        if abs(min_z) > 1e-5:
            obj.location.z -= min_z
            bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

        obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=True, scale=False, margin=0.002)
        bpy.ops.object.mode_set(mode="OBJECT")

        # Guarantee everything lies inside [0, 1] x [0, 1] preserving exact hero texel weights!
        uv_d = obj.data.uv_layers["UVMap"].data
        min_u = min(d.uv.x for d in uv_d)
        max_u = max(d.uv.x for d in uv_d)
        min_v = min(d.uv.y for d in uv_d)
        max_v = max(d.uv.y for d in uv_d)
        span = max(max_u - min_u, max_v - min_v)
        if span > 1.0 or min_u < 0.0 or min_v < 0.0 or max_u > 1.0 or max_v > 1.0:
            fit_s = 0.992 / max(1e-6, span)
            for d in uv_d:
                d.uv.x = 0.004 + (d.uv.x - min_u) * fit_s
                d.uv.y = 0.004 + (d.uv.y - min_v) * fit_s
        packed_u_area = sum(self._poly_uv_area(p, uv_d) for p in obj.data.polygons)
        print(f"[HERO_PACK] stem={stem} uv_utilization={packed_u_area * 100.0:.1f}% span={span:.3f}")

        # STEP C: Apply EDGE_SPLIT AFTER UV packing so normals are razor-sharp WITHOUT exploding atlas!
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle = False
        mod.use_edge_sharp = True
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)

        # Configure Cycles (Apple M1 Metal GPU with graceful CPU fallback)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        device_used = "CPU"
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL"
            prefs.refresh_devices()
            metal_devs = [d for d in prefs.devices if d.type == "METAL"]
            if metal_devs:
                for d in prefs.devices:
                    d.use = (d.type == "METAL")
                scene.cycles.device = "GPU"
                device_used = "METAL"
            else:
                scene.cycles.device = "CPU"
        except Exception:
            scene.cycles.device = "CPU"

        scene.cycles.use_denoising = False
        scene.cycles.max_bounces = 2
        scene.cycles.diffuse_bounces = 1
        scene.cycles.glossy_bounces = 1
        scene.render.bake.margin = 8
        scene.render.bake.margin_type = "EXTEND"
        scene.render.bake.use_clear = True
        scene.view_settings.view_transform = "Raw"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        scene.view_settings.gamma = 1.0
        if scene.world is None:
            scene.world = bpy.data.worlds.new("BakeWorld")
        scene.world.use_nodes = True

        def _make_bake_img(img_name: str, res: int, colorspace: str):
            if img_name in bpy.data.images:
                bpy.data.images.remove(bpy.data.images[img_name])
            im = bpy.data.images.new(img_name, width=res, height=res, alpha=False)
            im.colorspace_settings.name = colorspace
            return im

        def _bake_via_emit(out_img, mode: str, samples: int = 1):
            saved_links = []
            temp_nodes = []
            for mat in obj.data.materials:
                if mat is None or not mat.use_nodes:
                    continue
                nt = mat.node_tree
                out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
                bsdf_n = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if out_n is None or bsdf_n is None:
                    continue
                old_src = out_n.inputs["Surface"].links[0].from_socket if out_n.inputs["Surface"].is_linked else None
                saved_links.append((nt, out_n, old_src))

                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Strength"].default_value = 1.0
                temp_nodes.append((nt, em))

                if mode == "ALBEDO":
                    inp = bsdf_n.inputs["Base Color"]
                    if inp.is_linked:
                        nt.links.new(inp.links[0].from_socket, em.inputs["Color"])
                    else:
                        em.inputs["Color"].default_value = inp.default_value
                elif mode == "ROUGHNESS":
                    inp = bsdf_n.inputs["Roughness"]
                    if inp.is_linked:
                        nt.links.new(inp.links[0].from_socket, em.inputs["Color"])
                    else:
                        v = float(inp.default_value)
                        em.inputs["Color"].default_value = (v, v, v, 1.0)
                elif mode == "METALLIC":
                    inp = bsdf_n.inputs["Metallic"]
                    if inp.is_linked:
                        nt.links.new(inp.links[0].from_socket, em.inputs["Color"])
                    else:
                        v = float(inp.default_value)
                        em.inputs["Color"].default_value = (v, v, v, 1.0)
                elif mode == "EMISSION":
                    s_inp = bsdf_n.inputs["Emission Strength"]
                    c_inp = bsdf_n.inputs["Emission Color"]
                    if s_inp.is_linked:
                        nt.links.new(s_inp.links[0].from_socket, em.inputs["Strength"])
                    else:
                        em.inputs["Strength"].default_value = float(s_inp.default_value)
                    if c_inp.is_linked:
                        nt.links.new(c_inp.links[0].from_socket, em.inputs["Color"])
                    else:
                        em.inputs["Color"].default_value = c_inp.default_value
                elif mode == "AO":
                    ao_n = nt.nodes.new("ShaderNodeAmbientOcclusion")
                    ao_n.samples = ao_samples
                    ao_n.inputs["Distance"].default_value = ao_distance
                    temp_nodes.append((nt, ao_n))
                    nt.links.new(ao_n.outputs["AO"], em.inputs["Color"])

                nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
                tex_n = nt.nodes.new("ShaderNodeTexImage")
                tex_n.image = out_img
                nt.nodes.active = tex_n
                temp_nodes.append((nt, tex_n))

            scene.cycles.samples = samples
            bpy.ops.object.bake(type="EMIT", use_clear=True)

            for nt, out_n, old_src in saved_links:
                if old_src is not None:
                    nt.links.new(old_src, out_n.inputs["Surface"])
            for nt, tn in reversed(temp_nodes):
                nt.nodes.remove(tn)

        def _bake_normal(out_img, samples: int = 4):
            temp_nodes = []
            for mat in obj.data.materials:
                if mat is None or not mat.use_nodes:
                    continue
                nt = mat.node_tree
                tex_n = nt.nodes.new("ShaderNodeTexImage")
                tex_n.image = out_img
                nt.nodes.active = tex_n
                temp_nodes.append((nt, tex_n))
            scene.cycles.samples = samples
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_clear=True)
            for nt, tn in reversed(temp_nodes):
                nt.nodes.remove(tn)

        print(f"[HERO_BAKE] stem={stem} device={device_used} albedo={albedo_res} tris={sum(len(p.vertices)-2 for p in obj.data.polygons)}")
        img_albedo = _make_bake_img(f"{stem}_albedo", albedo_res, "sRGB")
        _bake_via_emit(img_albedo, "ALBEDO", samples=2)

        img_rough = _make_bake_img(f"{stem}_rough", aux_res, "Non-Color")
        _bake_via_emit(img_rough, "ROUGHNESS", samples=1)

        img_metal = _make_bake_img(f"{stem}_metal", aux_res, "Non-Color")
        _bake_via_emit(img_metal, "METALLIC", samples=1)

        img_ao = _make_bake_img(f"{stem}_ao", aux_res, "Non-Color")
        _bake_via_emit(img_ao, "AO", samples=2)

        img_emit = _make_bake_img(f"{stem}_emit", aux_res, "sRGB")
        _bake_via_emit(img_emit, "EMISSION", samples=1)

        img_norm = _make_bake_img(f"{stem}_normal", normal_res, "Non-Color")
        _bake_normal(img_norm, samples=4)

        albedo_png = os.path.join(tmp_dir, f"{stem}_albedo.png")
        albedo_jpg = os.path.join(tmp_dir, f"{stem}_albedo.jpg")
        norm_png = os.path.join(tmp_dir, f"{stem}_normal.png")
        orm_png = os.path.join(tmp_dir, f"{stem}_orm.png")
        emit_png = os.path.join(tmp_dir, f"{stem}_emit.png")

        img_albedo.filepath_raw = albedo_png
        img_albedo.file_format = "PNG"
        img_albedo.save()

        img_norm.filepath_raw = norm_png
        img_norm.file_format = "PNG"
        img_norm.save()

        img_emit.filepath_raw = emit_png
        img_emit.file_format = "PNG"
        img_emit.save()

        ao_arr = np.array(img_ao.pixels[:], dtype=np.float32).reshape((aux_res, aux_res, 4))[:, :, 0]
        r_arr = np.array(img_rough.pixels[:], dtype=np.float32).reshape((aux_res, aux_res, 4))[:, :, 0]
        m_arr = np.array(img_metal.pixels[:], dtype=np.float32).reshape((aux_res, aux_res, 4))[:, :, 0]
        orm_rgba = np.ones((aux_res, aux_res, 4), dtype=np.float32)
        orm_rgba[:, :, 0] = np.clip(ao_arr, 0.0, 1.0)
        orm_rgba[:, :, 1] = np.clip(r_arr, 0.0, 1.0)
        orm_rgba[:, :, 2] = np.clip(m_arr, 0.0, 1.0)
        img_orm = _make_bake_img(f"{stem}_orm", aux_res, "Non-Color")
        img_orm.pixels.foreach_set(orm_rgba.ravel())
        img_orm.filepath_raw = orm_png
        img_orm.file_format = "PNG"
        img_orm.save()

        albedo_final_path = albedo_png
        try:
            subprocess.run(
                [
                    "python3", "-c",
                    f"from PIL import Image; Image.open({albedo_png!r}).convert('RGB').save({albedo_jpg!r}, quality=90, optimize=True)"
                ],
                check=True,
            )
            if os.path.isfile(albedo_jpg):
                albedo_final_path = albedo_jpg
        except Exception as e:
            print(f"[HERO_BAKE] warn: JPEG conversion skipped ({e}), keeping PNG")

        emit_arr = np.array(img_emit.pixels[:], dtype=np.float32).reshape((aux_res, aux_res, 4))[:, :, :3]
        has_emit = float(emit_arr.max()) > 0.02

        obj.data.materials.clear()
        final_mat = bpy.data.materials.new(f"StudioHero_{stem}")
        final_mat.use_nodes = True
        nt = final_mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

        tex_a = nt.nodes.new("ShaderNodeTexImage")
        ia = bpy.data.images.load(albedo_final_path)
        ia.colorspace_settings.name = "sRGB"
        ia.pack()
        tex_a.image = ia
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

        tex_n = nt.nodes.new("ShaderNodeTexImage")
        inrm = bpy.data.images.load(norm_png)
        inrm.colorspace_settings.name = "Non-Color"
        inrm.pack()
        tex_n.image = inrm
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.0
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        iorm = bpy.data.images.load(orm_png)
        iorm.colorspace_settings.name = "Non-Color"
        iorm.pack()
        tex_orm.image = iorm
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        gltf_ng = bpy.data.node_groups.new("glTF Settings", "ShaderNodeTree")
        gltf_ng.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        gltf_n = nt.nodes.new("ShaderNodeGroup")
        gltf_n.node_tree = gltf_ng
        gltf_n.name = "glTF Material Output"
        nt.links.new(sep.outputs["Red"], gltf_n.inputs["Occlusion"])

        if has_emit:
            tex_e = nt.nodes.new("ShaderNodeTexImage")
            iem = bpy.data.images.load(emit_png)
            iem.colorspace_settings.name = "sRGB"
            iem.pack()
            tex_e.image = iem
            nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 1.0

        obj.data.materials.append(final_mat)
        for p in obj.data.polygons:
            p.material_index = 0

        # Triangulate cleanly for MikkTSpace tangents
        bm_tri = bmesh.new()
        bm_tri.from_mesh(obj.data)
        bmesh.ops.triangulate(bm_tri, faces=bm_tri.faces)
        bm_tri.to_mesh(obj.data)
        bm_tri.free()

        # Inject Col + UVMap2 (BVH AO + curvature wear)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.normal_update()
        uv2 = bm.loops.layers.uv.get("UVMap2") or bm.loops.layers.uv.new("UVMap2")
        col = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")
        bvh = BVHTree.FromBMesh(bm) if len(bm.faces) > 0 else None
        golden = math.pi * (3.0 - math.sqrt(5.0))
        hemi = []
        for i in range(8):
            z = (i + 0.5) / 8.0
            r = math.sqrt(max(0.0, 1.0 - z * z))
            th = golden * i
            hemi.append(Vector((math.cos(th) * r, math.sin(th) * r, z)).normalized())
        vert_ao = {}
        vert_wear = {}
        for v in bm.verts:
            mc = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2 and e.is_convex:
                    mc = max(mc, min(1.0, e.calc_face_angle(0.0) / 1.4))
            vert_wear[v] = mc
            if bvh is not None:
                p = v.co
                n = v.normal.normalized() if v.normal.length > 1e-4 else Vector((0, 0, 1))
                up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
                t = up.cross(n).normalized()
                b = n.cross(t).normalized()
                orig = p + n * 0.02
                unocc = 0.0
                for dl in hemi:
                    ray = (t * dl.x + b * dl.y + n * dl.z).normalized()
                    hit = bvh.ray_cast(orig, ray, 1.4)
                    if hit[0] is not None:
                        frac = hit[3] / 1.4
                        unocc += 0.25 + 0.75 * (frac * frac)
                    else:
                        unocc += 1.0
                vert_ao[v] = max(0.35, min(1.0, unocc / len(hemi)))
            else:
                vert_ao[v] = 1.0
        rgba = (0.985, 0.985, 0.985, max(0.0, min(1.0, mat_cls)))
        for f in bm.faces:
            for loop in f.loops:
                loop[uv2].uv = (vert_ao[loop.vert], vert_wear[loop.vert])
                loop[col] = rgba
        bm.to_mesh(obj.data)
        bm.free()

        # Remove temporary bake UV layers so only UVMap (TEXCOORD_0) + UVMap2 (TEXCOORD_1) remain
        for tmp_uv in ("DialUV", "FireUV", "VisorUV"):
            if tmp_uv in obj.data.uv_layers:
                obj.data.uv_layers.remove(obj.data.uv_layers[tmp_uv])

        obj.data.uv_layers.active_index = 0
        obj.data.uv_layers[0].active_render = True
        if "Col" in obj.data.color_attributes:
            ci = list(obj.data.color_attributes).index(obj.data.color_attributes["Col"])
            obj.data.color_attributes.active_color_index = ci
            obj.data.color_attributes.render_color_index = ci

        out_glb = os.path.join(out_dir, f"{stem}.glb")
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.gltf(
            filepath=out_glb,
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

        tris = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
        xs = [v.co.x for v in obj.data.vertices]
        ys = [v.co.y for v in obj.data.vertices]
        zs = [v.co.z for v in obj.data.vertices]
        kb = os.path.getsize(out_glb) / 1024.0
        print(
            f"HERO_GLB_OK stem={stem} tris={tris} size_kb={kb:.1f} has_emit={has_emit} tmp_dir={tmp_dir} "
            f"blender_bounds=[X:({min(xs):.3f},{max(xs):.3f}) Y:({min(ys):.3f},{max(ys):.3f}) Z:({min(zs):.3f},{max(zs):.3f})] "
            f"out={out_glb}"
        )
        return out_glb
