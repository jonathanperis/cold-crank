#!/usr/bin/env python3
"""Downsize embedded GLB textures in-place while preserving mesh/UV/material data.

Targets studio hero VRAM budgets under BC7/BasisU import:
  - Hero tier (buildings except pipe/valve/rail, and vehicles):
      albedo/normal <= 1024x1024, orm/emit <= 512x512
  - Small tier (citizens, parts, bld_pipe, bld_heated_pipe, bld_valve, bld_rail_track):
      albedo/normal <= 512x512, orm/emit <= 256x256
  - Citizens (cit_*): strips unused ORM texture slot (not bound by citizens_animated.gdshader).
"""

from __future__ import annotations

import argparse
import io
import json
import os
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SMALL_BUILDINGS = {"bld_pipe", "bld_heated_pipe", "bld_valve", "bld_rail_track"}
GLB_MAGIC = 0x46546C67
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942


def classify_tier(stem: str) -> str:
    if stem.startswith("cit_") or stem.startswith("part_") or stem in SMALL_BUILDINGS:
        return "small"
    return "hero"


def classify_image_role(name: str, mime: str) -> str:
    low = name.lower()
    if "normal" in low:
        return "normal"
    if "orm" in low:
        return "orm"
    if "emit" in low or "emissive" in low or "emission" in low:
        return "emit"
    if "albedo" in low or "base" in low or mime == "image/jpeg":
        return "albedo"
    return "albedo"


def max_dim_for(tier: str, role: str) -> int:
    if tier == "small":
        return 512 if role in ("albedo", "normal") else 256
    return 1024 if role in ("albedo", "normal") else 512


def renormalize_normal_image(img: Image.Image) -> Image.Image:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    vec = arr * (2.0 / 255.0) - 1.0
    length = np.sqrt(np.sum(vec * vec, axis=2, keepdims=True))
    safe_len = np.where(length > 1e-6, length, 1.0)
    unit = vec / safe_len
    out = np.clip((unit * 0.5 + 0.5) * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def pad4(data: bytes, fill: bytes) -> bytes:
    rem = len(data) % 4
    if rem == 0:
        return data
    return data + fill * (4 - rem)


def read_glb(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    if len(raw) < 20:
        raise ValueError(f"{path}: file too short")
    magic, version, _total_len = struct.unpack_from("<III", raw, 0)
    if magic != GLB_MAGIC or version != 2:
        raise ValueError(f"{path}: not a valid glTF 2.0 binary")
    c0_len, c0_type = struct.unpack_from("<II", raw, 12)
    if c0_type != CHUNK_JSON:
        raise ValueError(f"{path}: missing JSON chunk")
    json_start = 20
    json_end = json_start + c0_len
    gltf = json.loads(raw[json_start:json_end].decode("utf-8"))
    bin_bytes = b""
    if json_end + 8 <= len(raw):
        c1_len, c1_type = struct.unpack_from("<II", raw, json_end)
        if c1_type != CHUNK_BIN:
            raise ValueError(f"{path}: unexpected second chunk type {c1_type:#x}")
        bin_bytes = raw[json_end + 8 : json_end + 8 + c1_len]
    return gltf, bin_bytes


def write_glb(path: Path, gltf: dict, bin_bytes: bytes) -> int:
    json_bytes = pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    bin_padded = pad4(bin_bytes, b"\x00")
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_padded)
    header = struct.pack("<III", GLB_MAGIC, 2, total_len)
    c0 = struct.pack("<II", len(json_bytes), CHUNK_JSON) + json_bytes
    c1 = struct.pack("<II", len(bin_padded), CHUNK_BIN) + bin_padded
    tmp = path.with_suffix(".glb.tmp")
    tmp.write_bytes(header + c0 + c1)
    os.replace(tmp, path)
    return total_len


def strip_citizen_orm(gltf: dict, keep_image_indices: set[int]) -> int:
    """Remove unused ORM texture bindings on citizen materials and mark image slots droppable."""
    images = gltf.get("images", [])
    textures = gltf.get("textures", [])
    orm_tex_indices: set[int] = set()
    for ti, tex in enumerate(textures):
        src = tex.get("source")
        if src is not None and 0 <= src < len(images):
            role = classify_image_role(images[src].get("name", ""), images[src].get("mimeType", ""))
            if role == "orm":
                orm_tex_indices.add(ti)
    if not orm_tex_indices:
        return 0
    for mat in gltf.get("materials", []):
        occ = mat.get("occlusionTexture")
        if occ and occ.get("index") in orm_tex_indices:
            del mat["occlusionTexture"]
        pbr = mat.get("pbrMetallicRoughness", {})
        mr = pbr.get("metallicRoughnessTexture")
        if mr and mr.get("index") in orm_tex_indices:
            del pbr["metallicRoughnessTexture"]
    # Collect images still referenced by kept textures.
    used_sources = set()
    for ti, tex in enumerate(textures):
        if ti not in orm_tex_indices and "source" in tex:
            used_sources.add(tex["source"])
    dropped = len(keep_image_indices - used_sources)
    keep_image_indices.intersection_update(used_sources)

    # Compact textures list and remap material texture indices.
    tex_remap: dict[int, int] = {}
    new_textures = []
    for ti, tex in enumerate(textures):
        if ti in orm_tex_indices:
            continue
        tex_remap[ti] = len(new_textures)
        new_textures.append(tex)
    gltf["textures"] = new_textures

    def remap_tex_ref(obj: dict, key: str) -> None:
        if key in obj and isinstance(obj[key], dict) and obj[key].get("index") in tex_remap:
            obj[key]["index"] = tex_remap[obj[key]["index"]]

    for mat in gltf.get("materials", []):
        remap_tex_ref(mat, "normalTexture")
        remap_tex_ref(mat, "occlusionTexture")
        remap_tex_ref(mat, "emissiveTexture")
        pbr = mat.get("pbrMetallicRoughness")
        if isinstance(pbr, dict):
            remap_tex_ref(pbr, "baseColorTexture")
            remap_tex_ref(pbr, "metallicRoughnessTexture")
    return dropped


def optimize_glb(path: Path, dry_run: bool) -> tuple[int, int, list[str]]:
    stem = path.stem
    tier = classify_tier(stem)
    orig_size = path.stat().st_size
    gltf, bin_bytes = read_glb(path)
    buffer_views = gltf.get("bufferViews", [])
    images = gltf.get("images", [])
    if not images:
        return orig_size, orig_size, []

    notes: list[str] = []
    keep_img_indices = set(range(len(images)))
    dropped_orm = 0
    if stem.startswith("cit_"):
        dropped_orm = strip_citizen_orm(gltf, keep_img_indices)
        if dropped_orm:
            notes.append(f"stripped_orm={dropped_orm}")

    img_bv_set = {im["bufferView"] for im in images if "bufferView" in im}
    bv_to_img_idx = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    # Build new images array (compact) and new bufferViews preserving all non-image views byte-for-byte.
    img_idx_remap: dict[int, int] = {}
    new_images = []
    new_img_bytes: dict[int, bytes] = {}
    for old_idx, im in enumerate(images):
        if old_idx not in keep_img_indices:
            continue
        bv = buffer_views[im["bufferView"]]
        off = bv.get("byteOffset", 0)
        blen = bv["byteLength"]
        src_bytes = bin_bytes[off : off + blen]
        name = im.get("name", "")
        mime = im.get("mimeType", "image/png")
        role = classify_image_role(name, mime)
        limit = max_dim_for(tier, role)

        pil = Image.open(io.BytesIO(src_bytes))
        w, h = pil.size
        out_bytes = src_bytes
        if max(w, h) > limit:
            scale = limit / float(max(w, h))
            nw = max(4, int(round(w * scale)))
            nh = max(4, int(round(h * scale)))
            resized = pil.resize((nw, nh), Image.Resampling.LANCZOS)
            if role == "normal":
                resized = renormalize_normal_image(resized)
            buf = io.BytesIO()
            if mime == "image/jpeg":
                resized.convert("RGB").save(buf, format="JPEG", quality=90, optimize=True)
            else:
                resized.save(buf, format="PNG", optimize=True)
            out_bytes = buf.getvalue()
            notes.append(f"{role}:{w}x{h}->{nw}x{nh}")
        elif dropped_orm == 0:
            # Keep original bytes untouched when already within target dimension.
            out_bytes = src_bytes

        new_idx = len(new_images)
        img_idx_remap[old_idx] = new_idx
        new_images.append(dict(im))
        new_img_bytes[old_idx] = out_bytes

    if not notes:
        return orig_size, orig_size, notes

    # Remap texture sources to compacted images list.
    for tex in gltf.get("textures", []):
        if "source" in tex:
            tex["source"] = img_idx_remap[tex["source"]]

    # Rebuild BIN chunk and compact bufferViews (updating accessor/image bufferView references).
    new_bin = bytearray()
    new_bvs = []
    bv_remap: dict[int, int] = {}
    for old_bvi, bv in enumerate(buffer_views):
        if old_bvi in img_bv_set:
            old_img_idx = bv_to_img_idx[old_bvi]
            if old_img_idx not in keep_img_indices:
                continue
            payload = new_img_bytes[old_img_idx]
            new_bv = dict(bv)
            new_bv["byteOffset"] = len(new_bin)
            new_bv["byteLength"] = len(payload)
            new_bin.extend(pad4(payload, b"\x00"))
            bv_remap[old_bvi] = len(new_bvs)
            new_bvs.append(new_bv)
            new_images[img_idx_remap[old_img_idx]]["bufferView"] = bv_remap[old_bvi]
        else:
            off = bv.get("byteOffset", 0)
            blen = bv["byteLength"]
            payload = bin_bytes[off : off + blen]
            new_bv = dict(bv)
            new_bv["byteOffset"] = len(new_bin)
            new_bv["byteLength"] = blen
            new_bin.extend(pad4(payload, b"\x00"))
            bv_remap[old_bvi] = len(new_bvs)
            new_bvs.append(new_bv)

    for acc in gltf.get("accessors", []):
        if "bufferView" in acc:
            acc["bufferView"] = bv_remap[acc["bufferView"]]
        sparse = acc.get("sparse")
        if isinstance(sparse, dict):
            if "indices" in sparse and "bufferView" in sparse["indices"]:
                sparse["indices"]["bufferView"] = bv_remap[sparse["indices"]["bufferView"]]
            if "values" in sparse and "bufferView" in sparse["values"]:
                sparse["values"]["bufferView"] = bv_remap[sparse["values"]["bufferView"]]

    gltf["bufferViews"] = new_bvs
    gltf["images"] = new_images
    if gltf.get("buffers"):
        gltf["buffers"][0]["byteLength"] = len(new_bin)

    est_json = pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    new_size = 12 + 8 + len(est_json) + 8 + len(new_bin)
    if not dry_run:
        new_size = write_glb(path, gltf, bytes(new_bin))
    return orig_size, new_size, notes


def main() -> int:
    parser = argparse.ArgumentParser(description="Downsize embedded GLB textures cleanly in-place.")
    parser.add_argument("--meshes-dir", required=True, help="Directory containing .glb files.")
    parser.add_argument("--dry-run", action="store_true", help="Report planned changes without writing.")
    args = parser.parse_args()

    meshes_dir = Path(args.meshes_dir)
    if not meshes_dir.is_dir():
        print(f"ERROR: directory not found: {meshes_dir}", file=sys.stderr)
        return 1

    glb_paths = sorted(meshes_dir.glob("*.glb"))
    total_before = 0
    total_after = 0
    changed = 0
    for path in glb_paths:
        before, after, notes = optimize_glb(path, dry_run=args.dry_run)
        total_before += before
        total_after += after
        if notes:
            changed += 1
            print(f"{path.name:30s} {before/1024:7.1f} KB -> {after/1024:7.1f} KB  [{', '.join(notes)}]")

    pct = ((total_before - total_after) / max(1, total_before)) * 100.0
    print(
        f"OPTIMIZE_GLB_SUMMARY files={len(glb_paths)} changed={changed} "
        f"before_mb={total_before/(1024*1024):.2f} after_mb={total_after/(1024*1024):.2f} "
        f"saved_pct={pct:.1f}% dry_run={args.dry_run}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
