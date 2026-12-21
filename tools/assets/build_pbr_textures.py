#!/usr/bin/env python3
"""2048x2048 Seamless Toroidal PBR Texture Baker for Cold Crank (NB3 + Procedural Fallback).

Ports Super Mango Whimsy's mathematical toroidal seamless baking helpers
(`periodic_gaussian_blur`, `measure_seams`, `enforce_seamless`,
`apply_subtle_crevice_ao`, `scharr_gradients_periodic`,
`height_to_multiscale_normal`) preserving Godot 4 OpenGL tangent-space normals
(+X right, +Y up, +Z out).

If Nano Banana 3 raw source plates exist under `docs/concepts/raw/materials/`:
  - nb_<mat>_albedo.jpg  (for mat in concrete, steel, snow, glass, road)
  - nb_<mat>_depth.jpg   (optional pixel-aligned grayscale height/depth plate)
they are seamlessly tiled, crevice-AO shaded, upsampled to 2048x2048, and
converted into calibrated RGBA detail + multi-scale OpenGL normal maps.
Otherwise, deterministic 2048x2048 brutalist synthesis produces the full 9-map
suite under `src/game/assets/textures/`:
  - brutalist_concrete_detail.png  (RGBA: board-formed poured concrete + A=roughness)
  - brutalist_concrete_normal.png  (RGB: OpenGL tangent-space normal)
  - brutalist_steel_detail.png     (RGBA: riveted gunmetal + crevice rust + A=roughness)
  - brutalist_steel_normal.png     (RGB: OpenGL tangent-space normal)
  - brutalist_snow_detail.png      (RGBA: wind-swept sastrugi snow + A=roughness)
  - brutalist_snow_normal.png      (RGBA: OpenGL sastrugi normal + A=height)
  - brutalist_glass_detail.png     (RGBA: frosted wired glazing + mullions + A=roughness)
  - brutalist_glass_normal.png     (RGB: recessed mullions + diamond wire normal)
  - brutalist_road_detail.png      (RGBA: frozen dark tarmac/slush/ice + A=roughness)

Requires PIL + NumPy only.
"""

from __future__ import annotations

import os
from typing import Tuple

import numpy as np
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
RAW_MAT_DIR = os.path.join(REPO_ROOT, "docs", "concepts", "raw", "materials")
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "textures")
SIZE = 2048
TAU = 2.0 * np.pi


# ---------------------------------------------------------------------------
# Super Mango Toroidal Seamless Signal Helpers (Pure NumPy + Pillow)
# ---------------------------------------------------------------------------

def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def periodic_gaussian_blur(field: np.ndarray, sigma: float) -> np.ndarray:
    """Separable periodic (wrap-around) 2D Gaussian blur for 100% seamless relief."""
    if sigma <= 0.05:
        return field.copy()
    radius = max(1, int(round(3.0 * sigma)))
    x = np.arange(-radius, radius + 1, dtype=np.float32)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= np.sum(k)

    tmp = np.zeros_like(field, dtype=np.float32)
    for idx, w in enumerate(k):
        tmp += w * np.roll(field, idx - radius, axis=1)

    out = np.zeros_like(field, dtype=np.float32)
    for idx, w in enumerate(k):
        out += w * np.roll(tmp, idx - radius, axis=0)
    return out


def measure_seams(arr: np.ndarray) -> Tuple[float, float]:
    dx = float(np.mean(np.abs(arr[:, 0] - arr[:, -1])))
    dy = float(np.mean(np.abs(arr[0, :] - arr[-1, :])))
    return dx, dy


def enforce_seamless(
    arr: np.ndarray,
    band: int = 32,
    threshold: float = 0.015,
    axes: Tuple[str, ...] = ("x", "y"),
) -> Tuple[np.ndarray, Tuple[float, float], Tuple[float, float], str]:
    """Symmetric cosine cross-fade enforcing mathematical edge-seamlessness."""
    out = arr.astype(np.float32).copy()
    before = measure_seams(out)
    applied = []
    i = np.arange(band, dtype=np.float32)
    alpha = 0.25 * (1.0 + np.cos(np.pi * (i / float(band))))

    if "x" in axes and before[0] > threshold:
        a = alpha[None, :, None] if out.ndim == 3 else alpha[None, :]
        left = out[:, :band].copy()
        right_rev = out[:, -band:][:, ::-1].copy()
        out[:, :band] = (1.0 - a) * left + a * right_rev
        out[:, -band:] = ((1.0 - a) * right_rev + a * left)[:, ::-1]
        applied.append("X")

    if "y" in axes and before[1] > threshold:
        a = alpha[:, None, None] if out.ndim == 3 else alpha[:, None]
        top = out[:band, :].copy()
        bot_rev = out[-band:, :][::-1, :].copy()
        out[:band, :] = (1.0 - a) * top + a * bot_rev
        out[-band:, :] = ((1.0 - a) * bot_rev + a * top)[::-1, :]
        applied.append("Y")

    after = measure_seams(out)
    return np.clip(out, 0.0, 1.0), before, after, ("+".join(applied) if applied else "none")


def apply_subtle_crevice_ao(
    rgb: np.ndarray,
    depth: np.ndarray,
    lo: float = 0.15,
    hi: float = 0.65,
    max_ao: float = 0.11,
) -> np.ndarray:
    """Subtle crevice AO (<=12%) from NB3 depth while guarding dark crevices."""
    clamped_ao = min(max_ao, 0.12)
    crevice = 1.0 - smoothstep(lo, hi, depth)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    dark_guard = smoothstep(0.05, 0.22, lum)
    ao_factor = 1.0 - clamped_ao * crevice * dark_guard
    return np.clip(rgb * ao_factor[..., None], 0.0, 1.0)


def scharr_gradients_periodic(h: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Periodic wrap-around 3x3 Scharr derivatives (dh/dx_img, dh/dy_img)."""
    hm1_m1 = np.roll(np.roll(h, 1, axis=0), 1, axis=1)
    hm1_0 = np.roll(h, 1, axis=0)
    hm1_p1 = np.roll(np.roll(h, 1, axis=0), -1, axis=1)
    h0_m1 = np.roll(h, 1, axis=1)
    h0_p1 = np.roll(h, -1, axis=1)
    hp1_m1 = np.roll(np.roll(h, -1, axis=0), 1, axis=1)
    hp1_0 = np.roll(h, -1, axis=0)
    hp1_p1 = np.roll(np.roll(h, -1, axis=0), -1, axis=1)

    gx = (3.0 * (hm1_p1 - hm1_m1) + 10.0 * (h0_p1 - h0_m1) + 3.0 * (hp1_p1 - hp1_m1)) / 32.0
    gy = (3.0 * (hp1_m1 - hm1_m1) + 10.0 * (hp1_0 - hm1_0) + 3.0 * (hp1_p1 - hm1_p1)) / 32.0
    return gx, gy


def height_to_multiscale_normal(
    h: np.ndarray,
    scales: Tuple[Tuple[float, float], ...],
    strength: float,
) -> np.ndarray:
    """OpenGL tangent-space normal map (+X right, +Y up, +Z out) for Godot 4."""
    gx_total = np.zeros_like(h, dtype=np.float32)
    gy_total = np.zeros_like(h, dtype=np.float32)
    for sigma, weight in scales:
        hs = periodic_gaussian_blur(h, sigma)
        gx, gy = scharr_gradients_periodic(hs)
        gx_total += weight * gx
        gy_total += weight * gy

    nx = -strength * gx_total
    ny = +strength * gy_total
    nz = np.ones_like(h, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    rgb = np.stack([0.5 * (nx * inv_len) + 0.5, 0.5 * (ny * inv_len) + 0.5, 0.5 * (nz * inv_len) + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0.0, 255.0).astype(np.uint8)


# ---------------------------------------------------------------------------
# Procedural Noise & IO Helpers
# ---------------------------------------------------------------------------

def _tile_noise(size: int, freq: int, rng: np.random.Generator) -> np.ndarray:
    grid = rng.random((freq, freq), dtype=np.float32)
    coords = np.linspace(0.0, float(freq), size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32) % freq
    i1 = (i0 + 1) % freq
    f = coords - np.floor(coords)
    f = f * f * (3.0 - 2.0 * f)
    top = grid[i0[:, None], i0[None, :]] * (1.0 - f[None, :]) + grid[i0[:, None], i1[None, :]] * f[None, :]
    bot = grid[i1[:, None], i0[None, :]] * (1.0 - f[None, :]) + grid[i1[:, None], i1[None, :]] * f[None, :]
    return top * (1.0 - f[:, None]) + bot * f[:, None]


def _fbm_tile(size: int, octaves, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp_sum = 0.0
    for freq, amp in octaves:
        acc += _tile_noise(size, freq, rng) * amp
        amp_sum += amp
    return acc / max(amp_sum, 1e-6)


def _load_nb_pair(mat_name: str):
    alb_path = os.path.join(RAW_MAT_DIR, f"nb_{mat_name}_albedo.jpg")
    if not os.path.isfile(alb_path):
        return None, None
    im = Image.open(alb_path).convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    rgb = np.asarray(im, dtype=np.float32) / 255.0
    rgb, b, a, tag = enforce_seamless(rgb, band=32, threshold=0.015)

    dep_path = os.path.join(RAW_MAT_DIR, f"nb_{mat_name}_depth.jpg")
    if os.path.isfile(dep_path):
        dm = Image.open(dep_path).convert("L").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        dep = np.asarray(dm, dtype=np.float32) / 255.0
        dep, _, _, _ = enforce_seamless(dep, band=32, threshold=0.015)
    else:
        lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        lo, hi = float(np.percentile(lum, 2)), float(np.percentile(lum, 98))
        dep = np.clip((lum - lo) / max(hi - lo, 1e-5), 0.0, 1.0)
    print(f"[NB3] {mat_name:10s} seamless({tag}): ({b[0]:.4f},{b[1]:.4f}) -> ({a[0]:.4f},{a[1]:.4f})")
    return rgb, dep


def _recenter_lum(rgb: np.ndarray, target_mean: float) -> np.ndarray:
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    m = max(float(np.mean(lum)), 1e-4)
    return np.clip(rgb * (target_mean / m), 0.02, 0.96)


def _save_rgba(name: str, rgb01: np.ndarray, a01: np.ndarray) -> None:
    arr = np.concatenate([np.clip(rgb01, 0.0, 1.0), np.clip(a01[..., None], 0.0, 1.0)], axis=-1)
    path = os.path.join(OUT_DIR, name)
    Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA").save(path, optimize=True)
    sx, sy = measure_seams(arr[..., :3])
    print(f"TEX {name:32s} {SIZE}x{SIZE}  {os.path.getsize(path)/1024.0:7.1f} KB  seam=({sx:.4f},{sy:.4f})")


def _save_rgb_u8(name: str, rgb_u8: np.ndarray) -> None:
    path = os.path.join(OUT_DIR, name)
    Image.fromarray(rgb_u8, mode="RGB").save(path, optimize=True)
    f = rgb_u8.astype(np.float32) / 255.0
    sx, sy = measure_seams(f)
    print(f"TEX {name:32s} {SIZE}x{SIZE}  {os.path.getsize(path)/1024.0:7.1f} KB  seam=({sx:.4f},{sy:.4f})")


# ---------------------------------------------------------------------------
# Material Builders (NB3 Auto-Bake with Deterministic 2K Fallback)
# ---------------------------------------------------------------------------

def build_concrete() -> None:
    nb_rgb, nb_dep = _load_nb_pair("concrete")
    if nb_rgb is not None:
        rgb = apply_subtle_crevice_ao(_recenter_lum(nb_rgb, 0.68), nb_dep, 0.15, 0.65, 0.11)
        rough = np.clip(0.96 - nb_dep * 0.22, 0.74, 0.96)
        _save_rgba("brutalist_concrete_detail.png", rgb, rough)
        _save_rgb_u8("brutalist_concrete_normal.png", height_to_multiscale_normal(nb_dep, ((0.6, 0.45), (1.8, 0.35), (4.5, 0.20)), 8.0))
        return

    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE
    macro = _fbm_tile(SIZE, [(4, 0.45), (8, 0.30), (16, 0.25)], 101)
    fine = _fbm_tile(SIZE, [(32, 0.38), (64, 0.34), (128, 0.28)], 102)
    pores = _fbm_tile(SIZE, [(128, 0.5), (256, 0.5)], 103)

    board_f = (v * 16.0) % 1.0
    board_groove = np.exp(-((np.minimum(board_f, 1.0 - board_f)) / 0.028) ** 2)
    panel_u = (u * 2.0) % 1.0
    panel_v = (v * 4.0) % 1.0
    seam = np.maximum(
        np.exp(-((np.minimum(panel_u, 1.0 - panel_u)) / 0.012) ** 2),
        np.exp(-((np.minimum(panel_v, 1.0 - panel_v)) / 0.016) ** 2),
    )
    tu = np.minimum(np.abs(panel_u - 0.14), np.abs(panel_u - 0.86))
    tv = np.minimum(np.abs(panel_v - 0.24), np.abs(panel_v - 0.76))
    tie_dimple = np.exp(-((np.sqrt((tu * 2.0) ** 2 + (tv * 4.0) ** 2)) / 0.055) ** 2)
    streak_noise = _fbm_tile(SIZE, [(16, 0.4), (32, 0.35), (64, 0.25)], 104)
    streak_cols = np.sin(u * TAU * 24.0 + streak_noise * 4.0) * 0.5 + 0.5
    drip = np.clip((1.0 - panel_v) * 1.15 - 0.1, 0.0, 1.0) * (streak_cols ** 2.2) * streak_noise
    spall = np.clip((macro * 0.65 + fine * 0.35 - 0.72) * 3.8, 0.0, 1.0)

    height = (
        0.52 + (macro - 0.5) * 0.22 + (fine - 0.5) * 0.14 + (pores - 0.5) * 0.07
        - board_groove * 0.10 - seam * 0.34 - tie_dimple * 0.24 - spall * 0.16
    )
    val = np.clip(0.50 + (macro - 0.5) * 0.24 + (fine - 0.5) * 0.14 - seam * 0.22 - tie_dimple * 0.14 - drip * 0.15 - spall * 0.10 - board_groove * 0.04, 0.10, 0.90)
    rgb = np.stack([val * (1.0 - drip * 0.04), val * (1.0 - drip * 0.02), val * (1.02 - drip * 0.07)], axis=-1)
    rough = np.clip(0.86 + (fine - 0.5) * 0.12 + seam * 0.08 - drip * 0.14 + spall * 0.08, 0.66, 0.98)
    _save_rgba("brutalist_concrete_detail.png", rgb, rough)
    _save_rgb_u8("brutalist_concrete_normal.png", height_to_multiscale_normal(height, ((0.6, 0.50), (1.6, 0.32), (3.5, 0.18)), 9.5))


def build_steel() -> None:
    nb_rgb, nb_dep = _load_nb_pair("steel")
    if nb_rgb is not None:
        rgb = apply_subtle_crevice_ao(_recenter_lum(nb_rgb, 0.62), nb_dep, 0.15, 0.65, 0.11)
        rough = np.clip(0.82 - nb_dep * 0.52, 0.30, 0.82)
        _save_rgba("brutalist_steel_detail.png", rgb, rough)
        _save_rgb_u8("brutalist_steel_normal.png", height_to_multiscale_normal(nb_dep, ((0.5, 0.52), (1.4, 0.32), (3.2, 0.16)), 11.0))
        return

    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE
    macro = _fbm_tile(SIZE, [(4, 0.45), (8, 0.30), (16, 0.25)], 201)
    fine = _fbm_tile(SIZE, [(32, 0.45), (64, 0.35), (128, 0.20)], 202)
    brush_h = _fbm_tile(SIZE, [(64, 0.6), (128, 0.4)], 203)
    brush = 0.5 + 0.5 * np.sin(v * TAU * 96.0 + brush_h * 2.5)

    pu = (u * 2.0) % 1.0
    pv = (v * 4.0) % 1.0
    edge_u = np.minimum(pu, 1.0 - pu)
    edge_v = np.minimum(pv, 1.0 - pv)
    seam = np.maximum(np.exp(-((edge_u) / 0.011) ** 2), np.exp(-((edge_v) / 0.015) ** 2))
    pid_x = np.floor(u * 2.0).astype(np.int32)
    pid_y = np.floor(v * 4.0).astype(np.int32)
    panel_var = ((((pid_x * 73856093) ^ (pid_y * 19349663)) & 255) / 255.0 - 0.5) * 0.14

    riv_row_h = np.exp(-((np.abs(edge_v - 0.072)) / 0.020) ** 2)
    riv_row_v = np.exp(-((np.abs(edge_u - 0.048)) / 0.015) ** 2)
    riv_dot_h = np.exp(-((((pu * 10.0) % 1.0) - 0.5) / 0.19) ** 2)
    riv_dot_v = np.exp(-((((pv * 6.0) % 1.0) - 0.5) / 0.21) ** 2)
    rivets = np.clip(np.maximum(riv_row_h * riv_dot_h, riv_row_v * riv_dot_v), 0.0, 1.0) * (1.0 - np.clip(seam * 2.0, 0.0, 1.0))

    crevice = np.clip(seam * 0.85 + (rivets > 0.12).astype(np.float32) * 0.30, 0.0, 1.0)
    rust_noise = _fbm_tile(SIZE, [(8, 0.45), (16, 0.35), (32, 0.20)], 204)
    rust_mask = np.clip((crevice * 0.85 + macro * 0.25) * rust_noise - 0.26, 0.0, 1.0) * 1.45
    rust_mask = np.clip(rust_mask, 0.0, 0.80)
    bevel_hi = np.clip(np.exp(-((np.abs(edge_u - 0.022)) / 0.008) ** 2) + np.exp(-((np.abs(edge_v - 0.032)) / 0.010) ** 2), 0.0, 1.0)

    height = 0.50 + panel_var * 0.35 + (macro - 0.5) * 0.10 + (fine - 0.5) * 0.07 + (brush - 0.5) * 0.035 - seam * 0.42 + rivets * 0.40
    val = np.clip(0.50 + panel_var + (macro - 0.5) * 0.16 + (fine - 0.5) * 0.10 + (brush - 0.5) * 0.04 + bevel_hi * 0.09 - seam * 0.28 + rivets * 0.14, 0.10, 0.92)
    rgb = np.stack([
        val * (1.0 - rust_mask * 0.35) + rust_mask * 0.32,
        val * (1.0 - rust_mask * 0.55) + rust_mask * 0.17,
        val * (1.02 - rust_mask * 0.72) + rust_mask * 0.09,
    ], axis=-1)
    rough = np.clip(0.44 + (fine - 0.5) * 0.14 + seam * 0.22 + rust_mask * 0.42 - bevel_hi * 0.12, 0.24, 0.95)
    _save_rgba("brutalist_steel_detail.png", rgb, rough)
    _save_rgb_u8("brutalist_steel_normal.png", height_to_multiscale_normal(height, ((0.5, 0.55), (1.4, 0.30), (3.0, 0.15)), 12.5))


def build_snow() -> None:
    nb_rgb, nb_dep = _load_nb_pair("snow")
    if nb_rgb is not None:
        rgb = apply_subtle_crevice_ao(nb_rgb, nb_dep, 0.12, 0.60, 0.08)
        rough = np.clip(0.95 - nb_dep * 0.23, 0.72, 0.95)
        normal_01 = height_to_multiscale_normal(nb_dep, ((0.8, 0.38), (2.5, 0.37), (6.0, 0.25)), 6.5).astype(np.float32) / 255.0
        _save_rgba("brutalist_snow_detail.png", rgb, rough)
        _save_rgba("brutalist_snow_normal.png", normal_01, nb_dep)
        return

    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE
    macro = _fbm_tile(SIZE, [(3, 0.50), (6, 0.30), (12, 0.20)], 301)
    wind = _fbm_tile(SIZE, [(8, 0.45), (16, 0.35), (32, 0.20)], 302)
    sparkle = _fbm_tile(SIZE, [(64, 0.5), (128, 0.5)], 303)
    phase = (u * 5.0 + v * 2.0) * TAU + macro * 4.5 + wind * 2.0
    ridge = np.power(0.5 + 0.5 * np.sin(phase), 1.75)
    fine_rip = 0.5 + 0.5 * np.sin((u * 14.0 + v * 6.0) * TAU + wind * 3.0)

    height = np.clip(0.45 * macro + 0.35 * ridge + 0.14 * fine_rip + 0.06 * sparkle, 0.0, 1.0)
    # Cool blue-slate troughs fading to crisp wind-crusted arctic ridges
    t = smoothstep(0.18, 0.88, height)
    rgb = np.stack([
        0.54 + t * 0.28 + (sparkle - 0.5) * 0.03,
        0.61 + t * 0.25 + (sparkle - 0.5) * 0.03,
        0.70 + t * 0.21 + (sparkle - 0.5) * 0.025,
    ], axis=-1)
    rough = np.clip(0.94 - ridge * 0.18 + (sparkle - 0.5) * 0.06, 0.72, 0.96)
    normal_01 = height_to_multiscale_normal(height, ((0.8, 0.35), (2.4, 0.38), (5.5, 0.27)), 7.2).astype(np.float32) / 255.0
    _save_rgba("brutalist_snow_detail.png", rgb, rough)
    _save_rgba("brutalist_snow_normal.png", normal_01, height)


def build_glass() -> None:
    nb_rgb, nb_dep = _load_nb_pair("glass")
    if nb_rgb is not None:
        rgb = apply_subtle_crevice_ao(nb_rgb, nb_dep, 0.10, 0.55, 0.09)
        rough = np.clip(0.14 + (1.0 - nb_dep) * 0.70, 0.14, 0.84)
        _save_rgba("brutalist_glass_detail.png", rgb, rough)
        _save_rgb_u8("brutalist_glass_normal.png", height_to_multiscale_normal(nb_dep, ((0.5, 0.55), (1.4, 0.30), (3.0, 0.15)), 8.5))
        return

    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE
    frost = _fbm_tile(SIZE, [(6, 0.40), (16, 0.35), (32, 0.25)], 401)
    pu = (u * 4.0) % 1.0
    pv = (v * 4.0) % 1.0
    frame = np.maximum(
        np.exp(-((np.minimum(pu, 1.0 - pu)) / 0.025) ** 2),
        np.exp(-((np.minimum(pv, 1.0 - pv)) / 0.025) ** 2),
    )
    edge_dist = np.minimum(np.minimum(pu, 1.0 - pu), np.minimum(pv, 1.0 - pv))
    rim_frost = np.clip((0.18 - edge_dist) / 0.18, 0.0, 1.0) * (0.55 + 0.45 * frost)
    wire = np.maximum(
        np.exp(-((np.abs(((u * 16.0 + v * 16.0) % 1.0) - 0.5)) / 0.028) ** 2),
        np.exp(-((np.abs(((u * 16.0 - v * 16.0) % 1.0) - 0.5)) / 0.028) ** 2),
    ) * 0.28

    base_r = np.clip(0.18 + rim_frost * 0.36 + frost * 0.08 - frame * 0.12 - wire * 0.06, 0.03, 0.85)
    base_g = np.clip(0.24 + rim_frost * 0.40 + frost * 0.10 - frame * 0.15 - wire * 0.07, 0.04, 0.88)
    base_b = np.clip(0.30 + rim_frost * 0.44 + frost * 0.11 - frame * 0.17 - wire * 0.08, 0.05, 0.92)
    rgb = np.stack([base_r, base_g, base_b], axis=-1)
    rough = np.clip(0.18 + rim_frost * 0.62 + frost * 0.16 + frame * 0.45, 0.10, 0.94)
    glass_h = np.clip(0.45 + frame * 0.45 + wire * 0.22 + rim_frost * 0.08, 0.0, 1.0)
    _save_rgba("brutalist_glass_detail.png", rgb, rough)
    _save_rgb_u8("brutalist_glass_normal.png", height_to_multiscale_normal(glass_h, ((0.5, 0.60), (1.4, 0.40)), 9.5))


def build_road() -> None:
    nb_rgb, nb_dep = _load_nb_pair("road")
    if nb_rgb is not None:
        rgb = apply_subtle_crevice_ao(nb_rgb, nb_dep, 0.14, 0.62, 0.10)
        rough = np.clip(0.34 + nb_dep * 0.56, 0.34, 0.90)
        _save_rgba("brutalist_road_detail.png", rgb, rough)
        return

    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE
    macro = _fbm_tile(SIZE, [(4, 0.45), (8, 0.35), (16, 0.20)], 501)
    gravel = _fbm_tile(SIZE, [(32, 0.45), (64, 0.35), (128, 0.20)], 502)
    crack_n = _fbm_tile(SIZE, [(8, 0.5), (16, 0.3), (32, 0.2)], 503)
    cracks = np.exp(-((np.abs(np.sin((u * 3.0 + crack_n * 1.4) * TAU))) / 0.032) ** 2)
    cracks = np.maximum(cracks, np.exp(-((np.abs(np.sin((v * 2.0 - crack_n * 1.2) * TAU))) / 0.028) ** 2) * 0.7)
    slush = smoothstep(0.56, 0.80, macro * 0.75 + gravel * 0.25)
    ice_vein = np.clip(cracks * (0.45 + 0.55 * gravel), 0.0, 1.0)

    tarmac = np.stack([
        0.10 + (gravel - 0.5) * 0.06 + (macro - 0.5) * 0.04,
        0.115 + (gravel - 0.5) * 0.06 + (macro - 0.5) * 0.04,
        0.135 + (gravel - 0.5) * 0.07 + (macro - 0.5) * 0.045,
    ], axis=-1)
    frost_col = np.array([0.46, 0.53, 0.62], dtype=np.float32)
    slush_col = np.array([0.24, 0.27, 0.32], dtype=np.float32)
    rgb = tarmac * (1.0 - slush[..., None] * 0.55) + slush_col * (slush[..., None] * 0.55)
    rgb = rgb * (1.0 - ice_vein[..., None] * 0.65) + frost_col * (ice_vein[..., None] * 0.65)
    # Wet/ice cracks glossier (0.34), dry compacted tarmac/gravel rougher (0.86)
    rough = np.clip(0.82 - slush * 0.22 - ice_vein * 0.42 + (gravel - 0.5) * 0.14, 0.34, 0.92)
    _save_rgba("brutalist_road_detail.png", rgb, rough)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    build_concrete()
    build_steel()
    build_snow()
    build_glass()
    build_road()
    pngs = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".png"))
    total_kb = sum(os.path.getsize(os.path.join(OUT_DIR, f)) for f in pngs) / 1024.0
    print(f"PBR_TEXTURES_V3_DONE count={len(pngs)} size={SIZE} total={total_kb:.1f} KB out={OUT_DIR}")


if __name__ == "__main__":
    main()
