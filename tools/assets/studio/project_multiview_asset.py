#!/usr/bin/env python3
"""Generalized depth-buffered, tone-matched 5-view Option A projector & GLB packer.

Implements the verified Cold Crank Option A pipeline for any Studio Hero asset:
  - Foreground bbox rectification + IoU gate (`iou_<view>.png`)
  - 1px mask erosion & white-leak suppression
  - Cross-view midtone linear RGB normalization anchored to `front` (snow-protected)
  - Tight depth tolerance (+0.048m) & cos^3 normal weighting (ndot > 0.10)
  - Automatic `emit_mask` protection + optional config `protected_boxes` / `protected_spheres`
  - Tone-matched `v2` fallback ([0.85, 1.30])
  - Matte upward-facing ORM calibration (preserving R=AO) + optional `lid_boxes` darkening
    written to `optA_maps/<stem>_orm.png` so Godot overwrites the extracted ORM in place

Usage:
  1. Pure-Python projection:
     python3 tools/assets/studio/project_multiview_asset.py --project --asset <stem> --bench <dir> [--config <json>]
  2. Blender GLB export:
     blender --background --factory-startup --python-exit-code 1 \
       --python tools/assets/studio/project_multiview_asset.py -- --export --asset <stem> --bench <dir>
"""

import argparse
import json
import os
import sys
import tempfile
import numpy as np


def _bilinear_sample(img: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    x0 = np.clip(np.floor(px).astype(np.int32), 0, w - 1)
    y0 = np.clip(np.floor(py).astype(np.int32), 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    fx = np.clip(px - x0, 0.0, 1.0)[..., None]
    fy = np.clip(py - y0, 0.0, 1.0)[..., None]
    c00 = img[y0, x0]
    c10 = img[y0, x1]
    c01 = img[y1, x0]
    c11 = img[y1, x1]
    return (c00 * (1 - fx) + c10 * fx) * (1 - fy) + (c01 * (1 - fx) + c11 * fx) * fy


def _bbox_from_mask(mask: np.ndarray):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _find_map_file(maps_dir: str, stem: str, suffixes):
    for suf in suffixes:
        p = os.path.join(maps_dir, f"{stem}_{suf}")
        if os.path.isfile(p):
            return p
    raise FileNotFoundError(f"Missing map for {stem} among {suffixes} in {maps_dir}")


def _build_region_mask(pos: np.ndarray, nrm_u: np.ndarray, cfg: dict, key: str) -> np.ndarray:
    mask = np.zeros(pos.shape[:2], dtype=bool)
    if key == "protected":
        for sp in cfg.get("protected_spheres", []):
            c = np.array(sp["center"], dtype=np.float32)
            r = float(sp["radius"])
            mask |= np.linalg.norm(pos - c, axis=2) < r
        for bx in cfg.get("protected_boxes", []):
            mn = np.array(bx["min"], dtype=np.float32)
            mx = np.array(bx["max"], dtype=np.float32)
            m = (
                (pos[:, :, 0] >= mn[0]) & (pos[:, :, 0] <= mx[0])
                & (pos[:, :, 1] >= mn[1]) & (pos[:, :, 1] <= mx[1])
                & (pos[:, :, 2] >= mn[2]) & (pos[:, :, 2] <= mx[2])
            )
            if "min_nz" in bx:
                m &= nrm_u[:, :, 2] >= float(bx["min_nz"])
            mask |= m
        for cy in cfg.get("protected_cylinders_x", []):
            x0, x1 = float(cy["x_min"]), float(cy["x_max"])
            cy_y, cy_z = float(cy["cy"]), float(cy["cz"])
            r_max = float(cy["r_max"])
            rad = np.sqrt((pos[:, :, 1] - cy_y) ** 2 + (pos[:, :, 2] - cy_z) ** 2)
            mask |= (pos[:, :, 0] >= x0) & (pos[:, :, 0] <= x1) & (rad <= r_max)
    return mask


def run_project(stem: str, bench_dir: str, cfg: dict):
    from PIL import Image, ImageFilter

    cam_meta = json.load(open(os.path.join(bench_dir, "ortho_cams.json"), "r", encoding="utf-8"))
    res = int(cam_meta["res"])
    ortho_scale = float(cam_meta["ortho_scale"])

    pos = np.load(os.path.join(bench_dir, "bake_pos.npy"))
    nrm = np.load(os.path.join(bench_dir, "bake_nrm.npy"))
    valid = np.load(os.path.join(bench_dir, "bake_valid.npy"))
    bh, bw = pos.shape[:2]
    nlen = np.linalg.norm(nrm, axis=2, keepdims=True)
    nrm_u = np.where(nlen > 1e-4, nrm / np.maximum(nlen, 1e-4), 0.0)

    maps_dir = os.path.join(bench_dir, "v2_maps")
    v2_albedo_path = _find_map_file(maps_dir, stem, ("albedo.jpg", "albedo.png", "diffuse.jpg", "diffuse.png"))
    v2_alb_srgb = np.array(Image.open(v2_albedo_path).convert("RGB").resize((bw, bh), Image.LANCZOS), dtype=np.float32) / 255.0
    v2_alb_lin = np.power(np.clip(v2_alb_srgb[::-1], 0.0, 1.0), 2.2)

    emit_mask = np.zeros((bh, bw), dtype=bool)
    emit_path = os.path.join(maps_dir, f"{stem}_emit.png")
    if os.path.isfile(emit_path):
        emit_srgb = np.array(Image.open(emit_path).convert("RGB").resize((bw, bh), Image.LANCZOS), dtype=np.float32) / 255.0
        emit_mask = emit_srgb[::-1].max(axis=2) > 0.08

    protected_mask = _build_region_mask(pos, nrm_u, cfg, "protected") & (~emit_mask)
    project_emissive = bool(cfg.get("project_emissive", False))
    emit_albedo_scale = float(cfg.get("emit_albedo_scale", 1.0))
    depth_tol = float(cfg.get("depth_tol", 0.048))
    min_ndot = float(cfg.get("min_ndot", 0.10))
    ndot_pow = float(cfg.get("ndot_pow", 3.0))
    white_leak_luma = float(cfg.get("white_leak_luma", 0.94))
    white_leak_v2_max = float(cfg.get("white_leak_v2_max", 0.16))

    acc_rgb = np.zeros((bh, bw, 3), dtype=np.float32)
    acc_w = np.zeros((bh, bw), dtype=np.float32)
    anchor_med = None
    view_names = tuple(v for v in ("front", "right", "back", "left", "top") if v in cam_meta["views"])

    report = {}
    for vname in view_names:
        vinfo = cam_meta["views"][vname]
        paint_path = os.path.join(bench_dir, f"paint_{vname}.jpg")
        if not os.path.isfile(paint_path):
            paint_path = os.path.join(bench_dir, f"paint_{vname}.png")
        if not os.path.isfile(paint_path):
            raise FileNotFoundError(f"Missing painted view: paint_{vname}.jpg/.png in {bench_dir}")

        depth = np.load(os.path.join(bench_dir, f"ortho_depth_{vname}.npy"))
        alpha = np.load(os.path.join(bench_dir, f"ortho_alpha_{vname}.npy"))
        clay_mask = alpha >= 0.5
        tb = _bbox_from_mask(clay_mask)

        pim = Image.open(paint_path).convert("RGB")
        parr = np.array(pim, dtype=np.float32)
        corners = np.concatenate(
            [
                parr[:12, :12].reshape(-1, 3),
                parr[:12, -12:].reshape(-1, 3),
                parr[-12:, :12].reshape(-1, 3),
                parr[-12:, -12:].reshape(-1, 3),
            ],
            axis=0,
        )
        bg = np.median(corners, axis=0)
        diff = np.linalg.norm(parr - bg[None, None, :], axis=2)
        pmask = diff > 14.0
        pmask_img = Image.fromarray((pmask.astype(np.uint8) * 255)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
        pb = _bbox_from_mask(np.array(pmask_img) > 127)
        if pb is None or tb is None:
            raise RuntimeError(f"Empty foreground bbox for view {vname}")

        cropped = pim.crop(pb)
        resized = cropped.resize((tb[2] - tb[0], tb[3] - tb[1]), Image.LANCZOS)
        canvas = Image.new("RGB", (res, res), (255, 255, 255))
        canvas.paste(resized, (tb[0], tb[1]))
        canvas.save(os.path.join(bench_dir, f"paint_{vname}_rect.jpg"), quality=94, optimize=True)

        carr = np.array(canvas, dtype=np.float32)
        cmask = np.linalg.norm(carr - bg[None, None, :], axis=2) > 14.0
        inter = float((cmask & clay_mask).sum())
        union = float((cmask | clay_mask).sum())
        iou = inter / max(1.0, union)

        ov = np.zeros((res, res, 3), dtype=np.uint8)
        ov[clay_mask] = [0, 180, 220]
        ov[cmask] = [240, 80, 40]
        ov[clay_mask & cmask] = [235, 235, 235]
        Image.fromarray(ov).save(os.path.join(bench_dir, f"iou_{vname}.png"))

        eroded = np.array(Image.fromarray((clay_mask.astype(np.uint8) * 255)).filter(ImageFilter.MinFilter(3))) > 127

        lin_paint = np.power(np.clip(carr / 255.0, 0.0, 1.0), 2.2)
        luma = 0.2126 * lin_paint[:, :, 0] + 0.7152 * lin_paint[:, :, 1] + 0.0722 * lin_paint[:, :, 2]
        mid_mask = eroded & (luma > 0.04) & (luma < 0.55)
        gain = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        if mid_mask.sum() > 200:
            med_rgb = np.median(lin_paint[mid_mask], axis=0)
            if vname == "front":
                anchor_med = med_rgb
            elif anchor_med is not None:
                gain = np.clip(anchor_med / np.maximum(med_rgb, 1e-4), 0.82, 1.22).astype(np.float32)
                snow_keep = _smoothstep(0.55, 0.82, luma)[..., None]
                eff_gain = gain[None, None, :] * (1.0 - snow_keep) + snow_keep
                lin_paint = np.clip(lin_paint * eff_gain, 0.0, 1.0)

        cam_pos = np.array(vinfo["location"], dtype=np.float32)
        cam_dir = np.array(vinfo["dir"], dtype=np.float32)
        cam_dir /= max(1e-6, np.linalg.norm(cam_dir))
        cam_right = np.array(vinfo["right"], dtype=np.float32)
        cam_up = np.array(vinfo["up"], dtype=np.float32)

        rel = pos - cam_pos[None, None, :]
        d = np.einsum("ijk,k->ij", rel, cam_dir)
        u_cam = np.einsum("ijk,k->ij", rel, cam_right) / ortho_scale + 0.5
        v_cam = 0.5 - np.einsum("ijk,k->ij", rel, cam_up) / ortho_scale
        px_f = u_cam * (res - 1)
        py_f = v_cam * (res - 1)
        in_frame = (px_f >= 1.0) & (px_f <= res - 2.0) & (py_f >= 1.0) & (py_f <= res - 2.0)
        px_i = np.clip(np.round(px_f).astype(np.int32), 0, res - 1)
        py_i = np.clip(np.round(py_f).astype(np.int32), 0, res - 1)

        vis = in_frame & eroded[py_i, px_i] & (d <= depth[py_i, px_i] + depth_tol) & (~protected_mask)
        ndot = np.maximum(0.0, np.einsum("ijk,k->ij", nrm_u, -cam_dir))
        sampled = _bilinear_sample(lin_paint, px_f, py_f)
        w_v = np.where(valid & vis & (ndot > min_ndot), np.power(ndot, ndot_pow), 0.0)

        samp_luma = sampled.max(axis=2)
        v2_luma = v2_alb_lin.max(axis=2)
        w_v = np.where((samp_luma > white_leak_luma) & (v2_luma < white_leak_v2_max), 0.0, w_v)

        acc_rgb += sampled * w_v[..., None]
        acc_w += w_v
        report[vname] = {
            "iou": round(iou, 4),
            "paint_bbox": pb,
            "clay_bbox": tb,
            "tone_gain": [round(float(g), 3) for g in gain],
            "covered_texels": int((w_v > 0.05).sum()),
        }
        print(f"[PROJ] {stem} {vname:5s} iou={iou:.4f} gain={[round(float(g), 3) for g in gain]} covered={(w_v > 0.05).sum()}")

    proj_rgb = acc_rgb / np.maximum(acc_w[..., None], 1e-6)
    blend = _smoothstep(0.04, 0.28, acc_w)
    blend = np.where((emit_mask & (not project_emissive)) | protected_mask, 0.0, blend)

    v2_luma_lin = 0.2126 * v2_alb_lin[:, :, 0] + 0.7152 * v2_alb_lin[:, :, 1] + 0.0722 * v2_alb_lin[:, :, 2]
    proj_luma_lin = 0.2126 * proj_rgb[:, :, 0] + 0.7152 * proj_rgb[:, :, 1] + 0.0722 * proj_rgb[:, :, 2]
    proj_mid = (
        valid & (blend > 0.5) & (~emit_mask) & (~protected_mask)
        & (v2_luma_lin > 0.04) & (v2_luma_lin < 0.55)
        & (proj_luma_lin > 0.04) & (proj_luma_lin < 0.55)
    )
    v2_fallback_gain = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    if proj_mid.sum() > 200:
        v2_fallback_gain = np.clip(
            np.median(proj_rgb[proj_mid], axis=0) / np.maximum(np.median(v2_alb_lin[proj_mid], axis=0), 1e-4),
            0.85,
            1.30,
        ).astype(np.float32)
    snow_keep_v2 = _smoothstep(0.55, 0.82, v2_luma_lin)[..., None]
    eff_v2_gain = v2_fallback_gain[None, None, :] * (1.0 - snow_keep_v2) + snow_keep_v2
    v2_matched_lin = np.where(
        (emit_mask | protected_mask)[..., None],
        v2_alb_lin,
        np.clip(v2_alb_lin * eff_v2_gain, 0.0, 1.0),
    )

    out_lin = v2_matched_lin * (1.0 - blend[..., None]) + proj_rgb * blend[..., None]
    if abs(emit_albedo_scale - 1.0) > 1e-4 and emit_mask.any():
        out_lin = np.where(emit_mask[..., None], np.clip(out_lin * emit_albedo_scale, 0.0, 1.0), out_lin)

    # Optional lid_boxes darkening in linear space (protects snow/frost rim highlights)
    for bx in cfg.get("lid_boxes", []):
        mn = np.array(bx["min"], dtype=np.float32)
        mx = np.array(bx["max"], dtype=np.float32)
        darken = float(bx.get("darken", 1.0))
        if abs(darken - 1.0) < 1e-4:
            continue
        lid_mask = (
            valid & (~emit_mask)
            & (pos[:, :, 0] >= mn[0]) & (pos[:, :, 0] <= mx[0])
            & (pos[:, :, 1] >= mn[1]) & (pos[:, :, 1] <= mx[1])
            & (pos[:, :, 2] >= mn[2]) & (pos[:, :, 2] <= mx[2])
            & (nrm_u[:, :, 2] >= float(bx.get("min_nz", 0.72)))
        )
        if lid_mask.sum() > 0:
            ll = 0.2126 * out_lin[:, :, 0] + 0.7152 * out_lin[:, :, 1] + 0.0722 * out_lin[:, :, 2]
            sk = _smoothstep(0.52, 0.80, ll)
            mult = darken * (1.0 - sk) + sk
            out_lin = np.where(lid_mask[..., None], np.clip(out_lin * mult[..., None], 0.0, 1.0), out_lin)

    # Optional non-emissive linear albedo grading (e.g. matching articulated turret steel to host hull)
    alb_gain_cfg = cfg.get("albedo_gain_rgb", None)
    if alb_gain_cfg is not None:
        ag = np.array(alb_gain_cfg, dtype=np.float32).reshape(1, 1, 3)
        grade_mask = valid & (~emit_mask) & (~protected_mask)
        out_lin = np.where(grade_mask[..., None], np.clip(out_lin * ag, 0.0, 1.0), out_lin)

    out_srgb = np.clip(np.power(np.clip(out_lin, 0.0, 1.0), 1.0 / 2.2) * 255.0, 0, 255).astype(np.uint8)
    out_path = os.path.join(bench_dir, "optA_albedo.jpg")
    Image.fromarray(out_srgb[::-1]).save(out_path, quality=92, optimize=True)

    # Matte upward-facing ORM calibration (keep R=AO untouched, overwrite exact filename in optA_maps/)
    v2_orm_path = _find_map_file(maps_dir, stem, ("orm.png",))
    orm_img = np.array(Image.open(v2_orm_path).convert("RGB"), dtype=np.float32)[::-1] / 255.0
    oh, ow = orm_img.shape[:2]
    sy, sx = max(1, bh // oh), max(1, bw // ow)
    pos_o = pos[::sy, ::sx][:oh, :ow]
    nrm_o = nrm_u[::sy, ::sx][:oh, :ow]
    val_o = valid[::sy, ::sx][:oh, :ow]
    emit_o = emit_mask[::sy, ::sx][:oh, :ow]
    prot_o = protected_mask[::sy, ::sx][:oh, :ow]

    up_mask = val_o & (~emit_o) & (~prot_o)
    up_nz_lo = float(cfg.get("upward_nz_lo", 0.62))
    up_nz_hi = float(cfg.get("upward_nz_hi", 0.90))
    up_m_drop = float(cfg.get("upward_metal_drop", 0.62))
    global_r_floor = float(cfg.get("global_rough_floor", 0.0))
    global_m_cap = float(cfg.get("global_metal_cap", 1.0))
    top_up = _smoothstep(up_nz_lo, up_nz_hi, nrm_o[:, :, 2])
    up_r_target = float(cfg.get("upward_rough_target", 0.86))
    lid_r_target = float(cfg.get("lid_rough_target", 0.91))
    lid_m_max = float(cfg.get("lid_metal_max", 0.04))

    g = orm_img[:, :, 1].copy()
    b = orm_img[:, :, 2].copy()
    if global_r_floor > 0.0:
        g = np.where(up_mask, np.maximum(g, global_r_floor), g)
    if global_m_cap < 1.0:
        b = np.where(up_mask, np.minimum(b, global_m_cap), b)
    g = np.where(up_mask, np.maximum(g, g + (up_r_target - g) * top_up * 0.85), g)
    b = np.where(up_mask, b * (1.0 - up_m_drop * top_up), b)

    lid_o_any = np.zeros((oh, ow), dtype=bool)
    for bx in cfg.get("lid_boxes", []):
        mn = np.array(bx["min"], dtype=np.float32)
        mx = np.array(bx["max"], dtype=np.float32)
        lm = (
            up_mask
            & (pos_o[:, :, 0] >= mn[0]) & (pos_o[:, :, 0] <= mx[0])
            & (pos_o[:, :, 1] >= mn[1]) & (pos_o[:, :, 1] <= mx[1])
            & (pos_o[:, :, 2] >= mn[2]) & (pos_o[:, :, 2] <= mx[2])
            & (nrm_o[:, :, 2] >= float(bx.get("min_nz", 0.72)))
        )
        lid_o_any |= lm
    if lid_o_any.sum() > 0:
        g = np.where(lid_o_any, np.maximum(g, lid_r_target), g)
        b = np.where(lid_o_any, np.minimum(b, lid_m_max), b)

    orm_out = orm_img.copy()
    orm_out[:, :, 1] = np.clip(g, 0.0, 1.0)
    orm_out[:, :, 2] = np.clip(b, 0.0, 1.0)
    lid_orm_med = [round(float(v), 4) for v in np.median(orm_out[lid_o_any], axis=0)] if lid_o_any.sum() > 0 else []

    opt_maps_dir = os.path.join(bench_dir, "optA_maps")
    os.makedirs(opt_maps_dir, exist_ok=True)
    opt_orm_path = os.path.join(opt_maps_dir, f"{stem}_orm.png")
    Image.fromarray(np.clip(orm_out[::-1] * 255.0, 0, 255).astype(np.uint8)).save(opt_orm_path)

    emit_max_rgb = None
    if bool(cfg.get("modulate_emit_from_albedo", False)) and os.path.isfile(emit_path):
        v2_emit_srgb = np.array(Image.open(emit_path).convert("RGB"), dtype=np.float32)[::-1] / 255.0
        eh, ew = v2_emit_srgb.shape[:2]
        base_strength = v2_emit_srgb.max(axis=2)
        proj_alb_e = np.array(Image.fromarray(out_srgb).resize((ew, eh), Image.BILINEAR), dtype=np.float32) / 255.0
        p_r, p_g, p_b = proj_alb_e[:, :, 0], proj_alb_e[:, :, 1], proj_alb_e[:, :, 2]
        p_luma = 0.2126 * p_r + 0.7152 * p_g + 0.0722 * p_b
        w_luma = np.power(
            _smoothstep(float(cfg.get("emit_luma_lo", 0.14)), float(cfg.get("emit_luma_hi", 0.72)), p_luma),
            float(cfg.get("emit_albedo_gamma", 1.6)),
        )
        base_mask = _smoothstep(0.08, 0.25, base_strength)
        strength = float(cfg.get("emit_strength_scale", 0.82))
        tint_cfg = cfg.get("emit_tint_srgb", [0.96, 0.40, 0.05])
        if tint_cfg is None:
            # Preserve per-pixel native hue from v2_emit_srgb (supports warm amber + cool cyan together)
            norm_hue = np.clip(v2_emit_srgb / np.maximum(base_strength[:, :, None], 1e-4), 0.0, 1.0)
            w_glow = w_luma * base_mask
            opt_emit_srgb = np.clip(w_glow[:, :, None] * norm_hue * strength, 0.0, 1.0)
        else:
            w_warm = _smoothstep(0.02, 0.16, p_r - p_b)
            w_glow = w_luma * w_warm * base_mask
            tint = np.array(tint_cfg, dtype=np.float32)
            opt_emit_srgb = np.clip(w_glow[:, :, None] * tint[None, None, :] * strength, 0.0, 1.0)
        opt_emit_path = os.path.join(opt_maps_dir, f"{stem}_emit.png")
        Image.fromarray(np.clip(opt_emit_srgb[::-1] * 255.0, 0, 255).astype(np.uint8)).save(opt_emit_path)
        emit_max_rgb = [round(float(opt_emit_srgb[:, :, c].max()), 3) for c in range(3)]
        print(f"[PROJ] {stem} saved {opt_emit_path} emit_max_rgb={emit_max_rgb}")

    cov_pct = float((blend[valid] > 0.5).mean() * 100.0)
    fb_gain_list = [round(float(x), 3) for x in v2_fallback_gain]
    print(
        f"[PROJ] {stem} saved {out_path} coverage={cov_pct:.1f}% "
        f"v2_fallback_gain={fb_gain_list} lid_orm_median={lid_orm_med}"
    )
    print(f"[PROJ] {stem} saved {opt_orm_path} report={json.dumps(report)}")
    report_payload = {
        "asset": stem,
        "coverage_pct": round(cov_pct, 2),
        "v2_fallback_gain": fb_gain_list,
        "lid_orm_median": lid_orm_med,
        "views": report,
    }
    if emit_max_rgb is not None:
        report_payload["emit_max_rgb"] = emit_max_rgb
    with open(os.path.join(bench_dir, "optA_report.json"), "w", encoding="utf-8") as f:
        json.dump(report_payload, f, indent=2)


def run_export(stem: str, bench_dir: str):
    import bpy

    blend_path = os.path.join(bench_dir, f"{stem}_v2_base.blend")
    albedo_path = os.path.join(bench_dir, "optA_albedo.jpg")
    maps_dir = os.path.join(bench_dir, "v2_maps")
    norm_path = _find_map_file(maps_dir, stem, ("normal.png", "normal.jpg"))
    opt_orm_path = os.path.join(bench_dir, "optA_maps", f"{stem}_orm.png")
    orm_path = opt_orm_path if os.path.isfile(opt_orm_path) else _find_map_file(maps_dir, stem, ("orm.png",))
    opt_emit_path = os.path.join(bench_dir, "optA_maps", f"{stem}_emit.png")
    emit_path = opt_emit_path if os.path.isfile(opt_emit_path) else os.path.join(maps_dir, f"{stem}_emit.png")

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    obj.name = f"{stem}_optA"

    if len(obj.data.uv_layers) >= 1:
        obj.data.uv_layers[0].name = "UVMap"
        obj.data.uv_layers.active_index = 0
        obj.data.uv_layers[0].active_render = True
    if len(obj.data.uv_layers) >= 2:
        obj.data.uv_layers[1].name = "UVMap2"

    obj.data.materials.clear()
    mat = bpy.data.materials.new(f"StudioHero_{stem}_optA")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    ta = nt.nodes.new("ShaderNodeTexImage")
    ia = bpy.data.images.load(albedo_path)
    ia.colorspace_settings.name = "sRGB"
    ia.pack()
    ta.image = ia
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tn = nt.nodes.new("ShaderNodeTexImage")
    inrm = bpy.data.images.load(norm_path)
    inrm.colorspace_settings.name = "Non-Color"
    inrm.pack()
    tn.image = inrm
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85
    nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    to = nt.nodes.new("ShaderNodeTexImage")
    iorm = bpy.data.images.load(orm_path)
    iorm.colorspace_settings.name = "Non-Color"
    iorm.pack()
    to.image = iorm
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    gltf_ng = bpy.data.node_groups.new("glTF Settings", "ShaderNodeTree")
    gltf_ng.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gltf_n = nt.nodes.new("ShaderNodeGroup")
    gltf_n.node_tree = gltf_ng
    gltf_n.name = "glTF Material Output"
    nt.links.new(sep.outputs["Red"], gltf_n.inputs["Occlusion"])

    if os.path.isfile(emit_path):
        te = nt.nodes.new("ShaderNodeTexImage")
        iem = bpy.data.images.load(emit_path)
        iem.colorspace_settings.name = "sRGB"
        iem.pack()
        te.image = iem
        nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0

    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0

    out_glb = os.path.join(bench_dir, f"{stem}_optA.glb")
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
    print(f"[PROJ] exported {out_glb} size_kb={os.path.getsize(out_glb) / 1024.0:.1f}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--project", action="store_true")
    group.add_argument("--export", action="store_true")
    parser.add_argument("--asset", required=True)
    parser.add_argument("--bench", default="")
    parser.add_argument("--config", default="")
    args = parser.parse_args(argv)

    bench_dir = args.bench or os.path.join(tempfile.gettempdir(), f"coldcrank_{args.asset}_bench")
    cfg = json.load(open(args.config, "r", encoding="utf-8")) if args.config else {}
    if args.project:
        run_project(args.asset, bench_dir, cfg)
    else:
        run_export(args.asset, bench_dir)
