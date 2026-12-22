#!/usr/bin/env python3
"""Deterministic PBR Texture & Targeted Geometry Enhancer for all 39 baked-PBR GLBs.

Reads pristine backups from --backup-dir (defaults to scratch/glb_backup_b4) so repeated runs
are 100% idempotent and never compound darkening/sharpening. Zero fal.ai spend ($0.00).

Upgrades every baked asset in src/game/assets/meshes/*.glb:
  - Cohesive brutalist gunmetal-slate palette & luminance normalization (eliminates chalky outliers)
  - High-frequency diffuse micro-detail sharpening (unsharp + subtle S-curve)
  - Tangent-space normal map fusion (original normal + Sobel micro-relief from diffuse)
  - Physically plausible ORM calibration (snow / glass / warm windows / steel / concrete / rust)
  - Targeted hero fixes:
      * bld_hospital: replace flat tan roof cross pad with dark slate + Geneva-safe amber oct-emblem
      * bld_greenhouse: enrich dark curved glazing bays with warm amber-olive translucent sheen
      * bld_housing: +28% vertical scale (glTF Y-up) for monumental 5-story tenement skyline framing
      * bld_boiler / bld_refinery: boost molten furnace mouth contrast & steel specular separation
"""

import argparse
import io
import json
import os
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MESH_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")

# Per-asset target wall/hull mean luminance (0..255 sRGB) + optional cool-slate shift (R,G,B multipliers)
TARGET_LUMA = {
    # Chalky outliers pulled down smoothly to rich weathered brutalist slate
    "bld_ammo_factory": 106.0,
    "bld_snowplow_garage": 108.0,
    "bld_ruined": 104.0,
    "bld_rival_outpost": 106.0,
    "bld_militia_armory": 104.0,
    "bld_radar": 108.0,
    "bld_dual_factory": 106.0,
    "bld_driving_center": 104.0,
    "bld_steel_foundry": 104.0,
    "bld_tech_school": 108.0,
    "bld_expedition_core": 108.0,
    "bld_bunker": 104.0,
    "bld_additive_refinery": 108.0,
    "bld_barracks": 106.0,
    "bld_chemical_plant": 108.0,
    "bld_greenhouse": 108.0,
    "bld_hospital": 108.0,
    "bld_canteen": 104.0,
    "bld_oil_well": 102.0,
    "bld_reserve_tank": 106.0,
    "bld_train_station": 106.0,
    "bld_valve": 108.0,
    "bld_boiler": 98.0,
    "bld_refinery": 100.0,
    "bld_housing": 98.0,
    # Vehicles & trains (gunmetal steel matching 02-vehicles-and-train.jpg)
    "veh_medium_tank": 96.0,
    "veh_armored_train": 90.0,
    "veh_nomad_raider": 98.0,
    "veh_artillery": 96.0,
    "veh_consortium_train": 94.0,
    "veh_rubble_tractor": 96.0,
    "veh_snowplow": 94.0,
    "veh_halftrack": 96.0,
    "veh_trench_tank": 90.0,
    # Citizens (crisp readable uniforms + vivid class accents matching 06-citizens-classes-sheet.jpg)
    "cit_engineer": 98.0,
    "cit_driver": 92.0,
    "cit_militia": 88.0,
    "cit_worker": 88.0,
    "cit_soldier": 88.0,
}

# Cool arctic steel-slate grading factors (non-snow, non-window pixels)
COOL_GRADE = {
    "bld": np.array([0.92, 0.96, 1.03], dtype=np.float32),
    "veh": np.array([0.95, 0.98, 1.03], dtype=np.float32),
    "cit": np.array([1.00, 1.00, 1.00], dtype=np.float32),
}


def load_glb(path: str):
    raw = open(path, "rb").read()
    magic, version, length = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, f"Invalid GLB: {path}"
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    assert jtype == 0x4E4F534A
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    blen, btype = struct.unpack_from("<II", raw, 20 + jlen)
    assert btype == 0x004E4942
    bin_data = bytearray(raw[28 + jlen:28 + jlen + blen])
    return gltf, bin_data


def save_glb(path: str, gltf: dict, bin_data: bytes):
    jbytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    jpad = (4 - (len(jbytes) % 4)) % 4
    jbytes += b" " * jpad
    bpad = (4 - (len(bin_data) % 4)) % 4
    bbytes = bytes(bin_data) + (b"\x00" * bpad)
    total = 12 + 8 + len(jbytes) + 8 + len(bbytes)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(jbytes), 0x4E4F534A))
        f.write(jbytes)
        f.write(struct.pack("<II", len(bbytes), 0x004E4942))
        f.write(bbytes)


def get_bv_bytes(gltf: dict, bin_data: bytearray, bv_idx: int) -> bytes:
    bv = gltf["bufferViews"][bv_idx]
    off = bv.get("byteOffset", 0)
    return bytes(bin_data[off:off + bv["byteLength"]])


def accessor_to_numpy(gltf: dict, bin_data: bytearray, acc_idx: int) -> np.ndarray:
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    cnt = acc["count"]
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    stride = bv.get("byteStride", 0)
    elem_sz = np.dtype(ctype).itemsize * ncomp
    if stride and stride != elem_sz:
        out = np.empty((cnt, ncomp), dtype=ctype)
        for i in range(cnt):
            s = off + i * stride
            out[i] = np.frombuffer(bin_data[s:s + elem_sz], dtype=ctype, count=ncomp)
        return out
    arr = np.frombuffer(bin_data[off:off + cnt * elem_sz], dtype=ctype, count=cnt * ncomp)
    return arr.reshape((cnt, ncomp)) if ncomp > 1 else arr


def write_accessor_positions_scaled_y(gltf: dict, bin_data: bytearray, scale_y: float):
    """Scale glTF Y-up vertex heights cleanly while keeping min_y grounded at 0.0."""
    for m in gltf.get("meshes", []):
        for prim in m.get("primitives", []):
            pidx = prim["attributes"].get("POSITION")
            if pidx is None:
                continue
            acc = gltf["accessors"][pidx]
            bv = gltf["bufferViews"][acc["bufferView"]]
            off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            cnt = acc["count"]
            stride = bv.get("byteStride", 12)
            # First find min_y so bottom stays strictly anchored
            ys = [struct.unpack_from("<f", bin_data, off + i * stride + 4)[0] for i in range(cnt)]
            min_y = min(ys)
            new_min = 1e9
            new_max = -1e9
            for i in range(cnt):
                ny = (ys[i] - min_y) * scale_y + min_y
                struct.pack_into("<f", bin_data, off + i * stride + 4, ny)
                if ny < new_min:
                    new_min = ny
                if ny > new_max:
                    new_max = ny
            if "min" in acc and "max" in acc:
                acc["min"][1] = float(new_min)
                acc["max"][1] = float(new_max)


def rasterize_uv_mask(gltf: dict, bin_data: bytearray, h: int, w: int, pred_fn) -> np.ndarray:
    """Build a crisp boolean UV mask covering triangles satisfying pred_fn(p0,p1,p2,normal)."""
    mask_img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask_img)
    for m in gltf.get("meshes", []):
        for prim in m.get("primitives", []):
            attrs = prim["attributes"]
            if "POSITION" not in attrs or "TEXCOORD_0" not in attrs or "indices" not in prim:
                continue
            pos = accessor_to_numpy(gltf, bin_data, attrs["POSITION"])
            uv = accessor_to_numpy(gltf, bin_data, attrs["TEXCOORD_0"])
            idx = accessor_to_numpy(gltf, bin_data, prim["indices"]).reshape(-1, 3)
            p0 = pos[idx[:, 0]]
            p1 = pos[idx[:, 1]]
            p2 = pos[idx[:, 2]]
            nrm = np.cross(p1 - p0, p2 - p0)
            nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
            nrm = nrm / np.maximum(nlen, 1e-8)
            keep = pred_fn(p0, p1, p2, nrm)
            sel = np.nonzero(keep)[0]
            for ti in sel:
                a, b, c = idx[ti]
                pts = [
                    (float(uv[a, 0] % 1.0) * (w - 1), float(uv[a, 1] % 1.0) * (h - 1)),
                    (float(uv[b, 0] % 1.0) * (w - 1), float(uv[b, 1] % 1.0) * (h - 1)),
                    (float(uv[c, 0] % 1.0) * (w - 1), float(uv[c, 1] % 1.0) * (h - 1)),
                ]
                draw.polygon(pts, fill=255)
    return np.asarray(mask_img, dtype=np.float32) / 255.0


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-5), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def box_blur_np(arr: np.ndarray, radius: int) -> np.ndarray:
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.BoxBlur(radius))
    return np.asarray(im, dtype=np.float32)


def enhance_diffuse(stem: str, img_rgb: Image.Image, gltf: dict, bin_data: bytearray):
    arr = np.asarray(img_rgb, dtype=np.float32)
    h, w, _ = arr.shape
    cat = stem.split("_")[0]

    lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    mx = arr.max(axis=2)
    mn = arr.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1.0)

    # Feature masks (in 0..255 sRGB)
    snow_mask = smoothstep(186.0, 224.0, lum) * (1.0 - smoothstep(0.11, 0.20, sat))
    warm_mask = smoothstep(95.0, 155.0, arr[:, :, 0]) * smoothstep(26.0, 56.0, arr[:, :, 0] - arr[:, :, 2]) * (1.0 - snow_mask)
    cyan_mask = smoothstep(90.0, 145.0, arr[:, :, 2]) * smoothstep(22.0, 48.0, arr[:, :, 2] - arr[:, :, 0]) * (1.0 - snow_mask)
    dark_glass_mask = (1.0 - smoothstep(40.0, 68.0, lum)) * (1.0 - warm_mask) * (1.0 - cyan_mask)
    body_mask = np.clip(1.0 - snow_mask - warm_mask * 0.85 - cyan_mask * 0.85, 0.0, 1.0)

    # 1. Unified brutalist luminance calibration on non-snow/non-emissive wall/hull pixels
    body_valid = body_mask > 0.5
    cur_mean = float(lum[body_valid].mean()) if body_valid.any() else 108.0
    target = TARGET_LUMA.get(stem, 106.0)
    # Use smooth gamma solve clamped to preserve details without clipping highlights/blacks
    gain = np.clip(target / max(cur_mean, 20.0), 0.56, 1.48)
    graded = arr * (gain ** 0.86)
    # Apply subtle cool gunmetal slate shift on buildings & vehicles (keep citizens faithful!)
    cool = COOL_GRADE.get(cat, COOL_GRADE["bld"])
    graded = graded * cool[None, None, :]

    # Calm overly bright bleached bunker/militia snow-concrete domes slightly while keeping crisp white edges
    if stem in ("bld_bunker", "bld_militia_armory", "bld_ruined", "bld_ammo_factory", "bld_driving_center", "bld_snowplow_garage"):
        graded = graded * (1.0 - 0.14 * snow_mask[:, :, None])
        snow_keep = np.clip(arr * 0.86 * np.array([0.93, 0.96, 1.02])[None, None, :], 0, 240)
    else:
        snow_keep = np.clip(arr * np.array([0.94, 0.97, 1.02])[None, None, :], 0, 242)

    # Warm accent pop (furnaces, lit windows, hardhats, fur collars)
    warm_boost = arr.copy()
    warm_gray = 0.2126 * warm_boost[:, :, 0] + 0.7152 * warm_boost[:, :, 1] + 0.0722 * warm_boost[:, :, 2]
    sat_fac = 1.24 if cat == "cit" else (1.30 if stem in ("bld_boiler", "bld_refinery") else 1.18)
    warm_boost = np.clip(warm_gray[:, :, None] + (warm_boost - warm_gray[:, :, None]) * sat_fac, 0, 255)
    if stem in ("bld_boiler", "bld_refinery"):
        warm_boost = np.clip(warm_boost * np.array([1.14, 1.04, 0.90])[None, None, :], 0, 255)

    # Cyan accent pop (engineer backpack tank, valve hubs, consortium/player accents)
    cyan_boost = arr.copy()
    cy_gray = 0.2126 * cyan_boost[:, :, 0] + 0.7152 * cyan_boost[:, :, 1] + 0.0722 * cyan_boost[:, :, 2]
    cyan_boost = np.clip(cy_gray[:, :, None] + (cyan_boost - cy_gray[:, :, None]) * 1.22, 0, 255)

    out = graded * body_mask[:, :, None] + snow_keep * snow_mask[:, :, None] + warm_boost * (warm_mask * (1.0 - snow_mask))[:, :, None] + cyan_boost * (cyan_mask * (1.0 - snow_mask))[:, :, None]
    wsum = body_mask + snow_mask + warm_mask * (1.0 - snow_mask) + cyan_mask * (1.0 - snow_mask)
    out = out / np.maximum(wsum[:, :, None], 1e-4)

    # 2. Targeted hero fix: bld_hospital roof cross pad -> dark slate + Geneva-safe amber oct-beacon!
    if stem == "bld_hospital":
        roof_mask = rasterize_uv_mask(
            gltf, bin_data, h, w,
            lambda p0, p1, p2, nrm: (nrm[:, 1] > 0.86) & (((p0[:, 1] + p1[:, 1] + p2[:, 1]) / 3.0) > 2.25)
        )
        # Only repaint warm/tan/bright square patch pixels on the upward roof slab
        out_lum = 0.2126 * out[:, :, 0] + 0.7152 * out[:, :, 1] + 0.0722 * out[:, :, 2]
        patch = roof_mask * smoothstep(105.0, 145.0, out_lum) * smoothstep(10.0, 28.0, out[:, :, 0] - out[:, :, 2])
        slate_patch = np.array([76.0, 82.0, 90.0], dtype=np.float32)
        # Add subtle crisp noise grain so repainted concrete matches surrounding texture
        rng = np.random.default_rng(405)
        grain = rng.normal(0.0, 5.5, (h, w, 1)).astype(np.float32)
        out = out * (1.0 - patch[:, :, None]) + (slate_patch[None, None, :] + grain) * patch[:, :, None]

    # 3. Targeted hero fix: bld_greenhouse warm translucent interior botanical glow!
    greenhouse_glass = np.zeros((h, w), dtype=np.float32)
    if stem == "bld_greenhouse":
        upper_mask = rasterize_uv_mask(
            gltf, bin_data, h, w,
            lambda p0, p1, p2, nrm: (((p0[:, 1] + p1[:, 1] + p2[:, 1]) / 3.0) > 0.65) & (np.abs(nrm[:, 1]) > 0.22)
        )
        # Target smooth dark glazing bays inside dark iron structural ribs
        in_lum = 0.2126 * out[:, :, 0] + 0.7152 * out[:, :, 1] + 0.0722 * out[:, :, 2]
        greenhouse_glass = upper_mask * (1.0 - smoothstep(72.0, 108.0, in_lum)) * smoothstep(18.0, 32.0, in_lum)
        warm_glass = np.array([146.0, 124.0, 68.0], dtype=np.float32)
        out = out * (1.0 - greenhouse_glass[:, :, None] * 0.62) + warm_glass[None, None, :] * (greenhouse_glass[:, :, None] * 0.62)

    # 4. Crisp architectural high-pass unsharp micro-detail + subtle S-curve contrast
    blurred = np.asarray(
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.35)),
        dtype=np.float32,
    )
    highpass = out - blurred
    sharp_amt = 0.68 if cat in ("bld", "veh") else 0.52
    out = np.clip(out + highpass * sharp_amt, 0.0, 255.0)
    # Subtle S-curve preserving deep recesses & clean highlights
    nrm01 = out / 255.0
    scurve = nrm01 * nrm01 * (3.0 - 2.0 * nrm01)
    out = np.clip((nrm01 * 0.80 + scurve * 0.20) * 255.0, 0.0, 255.0)

    # Recompute masks from enhanced output for downstream normal & ORM synthesis
    out_lum = 0.2126 * out[:, :, 0] + 0.7152 * out[:, :, 1] + 0.0722 * out[:, :, 2]
    return Image.fromarray(out.astype(np.uint8), mode="RGB"), {
        "lum": out_lum,
        "snow": snow_mask,
        "warm": warm_mask * (1.0 - snow_mask),
        "cyan": cyan_mask * (1.0 - snow_mask),
        "glass": np.maximum(dark_glass_mask, greenhouse_glass),
        "cat": cat,
    }


def fuse_normal_map(nrm_img: Image.Image, diff_lum: np.ndarray, cat: str) -> Image.Image:
    nw, nh = nrm_img.size
    n_arr = np.asarray(nrm_img.convert("RGB"), dtype=np.float32) / 127.5 - 1.0

    # Resize diffuse luminance to match normal resolution cleanly
    l_img = Image.fromarray(np.clip(diff_lum, 0, 255).astype(np.uint8)).resize((nw, nh), Image.BILINEAR)
    l_arr = np.asarray(l_img, dtype=np.float32)
    # High-pass so broad painted shading doesn't fake slope normals — only crisp seams, rivets & formwork!
    l_blur = np.asarray(l_img.filter(ImageFilter.GaussianBlur(radius=3.2)), dtype=np.float32)
    hp = (l_arr - l_blur) / 255.0

    # Sobel X/Y gradients
    hp_pad = np.pad(hp, 1, mode="wrap")
    gx = (
        (hp_pad[:-2, 2:] + 2.0 * hp_pad[1:-1, 2:] + hp_pad[2:, 2:])
        - (hp_pad[:-2, :-2] + 2.0 * hp_pad[1:-1, :-2] + hp_pad[2:, :-2])
    )
    gy = (
        (hp_pad[2:, :-2] + 2.0 * hp_pad[2:, 1:-1] + hp_pad[2:, 2:])
        - (hp_pad[:-2, :-2] + 2.0 * hp_pad[:-2, 1:-1] + hp_pad[:-2, 2:])
    )
    strength = 2.4 if cat in ("bld", "veh") else 1.6
    # Keep normal perturbation bounded so edges never flip
    dx = np.clip(-gx * strength, -0.45, 0.45)
    dy = np.clip(gy * strength, -0.45, 0.45)

    blend_x = n_arr[:, :, 0] + dx * 0.65
    blend_y = n_arr[:, :, 1] + dy * 0.65
    blend_z = np.maximum(n_arr[:, :, 2], 0.25)
    inv_len = 1.0 / np.sqrt(np.maximum(blend_x * blend_x + blend_y * blend_y + blend_z * blend_z, 1e-6))
    out = np.stack([blend_x * inv_len, blend_y * inv_len, blend_z * inv_len], axis=2)
    out = np.clip((out * 0.5 + 0.5) * 255.0, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def calibrate_orm(orm_img: Image.Image, masks: dict, stem: str) -> Image.Image:
    ow, oh = orm_img.size
    orm = np.asarray(orm_img.convert("RGB"), dtype=np.float32) / 255.0

    def resize_m(m):
        return np.asarray(Image.fromarray((np.clip(m, 0.0, 1.0) * 255.0).astype(np.uint8)).resize((ow, oh), Image.BILINEAR), dtype=np.float32) / 255.0

    snow = resize_m(masks["snow"])
    warm = resize_m(masks["warm"])
    cyan = resize_m(masks["cyan"])
    glass = resize_m(masks["glass"])
    cat = masks["cat"]

    ao = np.power(np.clip(orm[:, :, 0], 0.12, 1.0), 1.15)
    rough = orm[:, :, 1]
    metal = orm[:, :, 2]

    if cat == "veh":
        # Heavy riveted armor steel with weathered matte grime & metallic edges
        rough = np.clip(rough * 0.80 + 0.10, 0.28, 0.78)
        metal = np.clip(np.maximum(metal, 0.44) * (1.0 - snow * 0.95), 0.0, 0.86)
    elif cat == "cit":
        # Wool coats & leather matte; goggles/tanks/helmets semi-gloss metallic
        rough = np.clip(rough * 0.92 + 0.08, 0.42, 0.92)
        metal = np.clip(metal * 0.85, 0.0, 0.55)
    else:
        # Buildings: distinct matte concrete vs metallic piping/roofs/steelwork
        is_steel_bld = stem in ("bld_refinery", "bld_additive_refinery", "bld_oil_well", "bld_boiler", "bld_valve", "bld_reserve_tank", "bld_chemical_plant")
        if is_steel_bld:
            rough = np.clip(rough * 0.84 + 0.08, 0.26, 0.84)
            metal = np.clip(np.maximum(metal, 0.34), 0.0, 0.82)
        else:
            rough = np.clip(rough * 0.92 + 0.06, 0.34, 0.92)
            metal = np.clip(metal * 0.95, 0.0, 0.68)

    # Override physically distinct material classes cleanly
    rough = rough * (1.0 - glass) + 0.20 * glass
    metal = metal * (1.0 - glass) + 0.34 * glass
    rough = rough * (1.0 - warm) + 0.22 * warm
    metal = metal * (1.0 - warm) + 0.06 * warm
    rough = rough * (1.0 - cyan) + 0.26 * cyan
    metal = metal * (1.0 - cyan) + 0.20 * cyan
    rough = rough * (1.0 - snow) + 0.90 * snow
    metal = metal * (1.0 - snow) + 0.00 * snow

    out = np.stack([ao, np.clip(rough, 0.14, 0.96), np.clip(metal, 0.0, 0.92)], axis=2)
    return Image.fromarray((out * 255.0).astype(np.uint8), mode="RGB")


def rebuild_bin_with_replaced_images(gltf: dict, bin_data: bytearray, replacements: dict) -> bytearray:
    """Safely rebuild GLB bufferViews updating image payloads & 4-byte offsets."""
    bvs = gltf["bufferViews"]
    new_bin = bytearray()
    for i, bv in enumerate(bvs):
        old_off = bv.get("byteOffset", 0)
        old_len = bv["byteLength"]
        payload = replacements.get(i)
        if payload is None:
            payload = bytes(bin_data[old_off:old_off + old_len])
        pad = (4 - (len(new_bin) % 4)) % 4
        if pad:
            new_bin.extend(b"\x00" * pad)
        bv["byteOffset"] = len(new_bin)
        bv["byteLength"] = len(payload)
        new_bin.extend(payload)
    if gltf.get("buffers"):
        gltf["buffers"][0]["byteLength"] = len(new_bin)
    return new_bin


def process_asset(backup_dir: str, out_dir: str, stem: str):
    src = os.path.join(backup_dir, f"{stem}.glb")
    dst = os.path.join(out_dir, f"{stem}.glb")
    gltf, bin_data = load_glb(src)
    mats = gltf.get("materials", [])
    imgs = gltf.get("images", [])
    texs = gltf.get("textures", [])
    if not imgs or not mats:
        return False

    bc_bv = nrm_bv = orm_bv = None
    bc_img_idx = nrm_img_idx = orm_img_idx = None
    for m in mats:
        pbr = m.get("pbrMetallicRoughness", {})
        if "baseColorTexture" in pbr:
            bc_img_idx = texs[pbr["baseColorTexture"]["index"]]["source"]
            bc_bv = imgs[bc_img_idx].get("bufferView")
        if "normalTexture" in m:
            nrm_img_idx = texs[m["normalTexture"]["index"]]["source"]
            nrm_bv = imgs[nrm_img_idx].get("bufferView")
        if "metallicRoughnessTexture" in pbr:
            orm_img_idx = texs[pbr["metallicRoughnessTexture"]["index"]]["source"]
            orm_bv = imgs[orm_img_idx].get("bufferView")
    if bc_bv is None:
        return False

    bc_raw = get_bv_bytes(gltf, bin_data, bc_bv)
    bc_img = Image.open(io.BytesIO(bc_raw)).convert("RGB")
    before_mean = float(np.asarray(bc_img, dtype=np.float32).mean())

    enh_bc, masks = enhance_diffuse(stem, bc_img, gltf, bin_data)
    after_mean = float(np.asarray(enh_bc, dtype=np.float32).mean())

    replacements = {}
    bc_buf = io.BytesIO()
    mime = imgs[bc_img_idx].get("mimeType", "image/jpeg")
    if mime == "image/jpeg":
        enh_bc.save(bc_buf, format="JPEG", quality=92, optimize=True)
    else:
        enh_bc.save(bc_buf, format="PNG", optimize=False)
        imgs[bc_img_idx]["mimeType"] = "image/png"
    replacements[bc_bv] = bc_buf.getvalue()

    if nrm_bv is not None:
        nrm_raw = get_bv_bytes(gltf, bin_data, nrm_bv)
        nrm_img = Image.open(io.BytesIO(nrm_raw))
        enh_nrm = fuse_normal_map(nrm_img, masks["lum"], masks["cat"])
        nbuf = io.BytesIO()
        enh_nrm.save(nbuf, format="PNG")
        imgs[nrm_img_idx]["mimeType"] = "image/png"
        replacements[nrm_bv] = nbuf.getvalue()

    if orm_bv is not None:
        orm_raw = get_bv_bytes(gltf, bin_data, orm_bv)
        orm_img = Image.open(io.BytesIO(orm_raw))
        enh_orm = calibrate_orm(orm_img, masks, stem)
        obuf = io.BytesIO()
        enh_orm.save(obuf, format="PNG")
        imgs[orm_img_idx]["mimeType"] = "image/png"
        replacements[orm_bv] = obuf.getvalue()

    # Targeted vertical monumentality boost on bld_housing (+28% Y height, anchored at min_y=0)
    if stem == "bld_housing":
        write_accessor_positions_scaled_y(gltf, bin_data, 1.28)

    new_bin = rebuild_bin_with_replaced_images(gltf, bin_data, replacements)
    save_glb(dst, gltf, new_bin)
    kb = os.path.getsize(dst) / 1024.0
    print(f"ENHANCED {stem:<26s} mean {before_mean:5.1f} -> {after_mean:5.1f}  size={kb:7.1f} KB")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backup-dir", required=True)
    ap.add_argument("--out-dir", default=MESH_DIR)
    ap.add_argument("stems", nargs="*")
    args = ap.parse_args()

    stems = args.stems if args.stems else sorted(TARGET_LUMA.keys())
    count = 0
    for s in stems:
        if process_asset(args.backup_dir, args.out_dir, s):
            count += 1
    print(f"ENHANCE_BAKED_DONE count={count}")


if __name__ == "__main__":
    main()
