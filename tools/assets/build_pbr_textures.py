#!/usr/bin/env python3
"""High-resolution (1024x1024) seamless procedural PBR texture generator for Cold Crank.

Generates 6 tileable PNG maps in src/game/assets/textures/:
  - brutalist_concrete_detail.png  (RGBA: board-formed poured concrete albedo modulation + A=roughness)
  - brutalist_concrete_normal.png  (RGB: tangent-space normal from concrete height + form seams)
  - brutalist_steel_detail.png     (RGBA: riveted gunmetal armor + brushed grain + crevice rust + A=roughness)
  - brutalist_steel_normal.png     (RGB: tangent-space normal with crisp raised rivet grids & panel bevels)
  - brutalist_snow_normal.png      (RGBA: wind-carved sastrugi ridges normal + A=height)
  - brutalist_glass_detail.png     (RGBA: frosted industrial wire-mesh glazing + frost edge + A=roughness)

Deterministic NumPy synthesis; requires PIL + NumPy only.
"""

import os
import numpy as np
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "textures")
SIZE = 2048
TAU = 2.0 * np.pi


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


def _height_to_normal(height: np.ndarray, strength: float) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL tangent-space (+Y up)
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    n = np.stack([nx * inv_len * 0.5 + 0.5, ny * inv_len * 0.5 + 0.5, nz * inv_len * 0.5 + 0.5], axis=-1)
    return np.clip(n * 255.0, 0.0, 255.0).astype(np.uint8)


def _save_rgba(name: str, rgb01: np.ndarray, a01: np.ndarray) -> None:
    arr = np.concatenate([np.clip(rgb01, 0.0, 1.0), np.clip(a01[..., None], 0.0, 1.0)], axis=-1)
    path = os.path.join(OUT_DIR, name)
    Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA").save(path, optimize=True)
    print(f"TEX {name:32s} {SIZE}x{SIZE}  {os.path.getsize(path)/1024.0:6.1f} KB")


def _save_rgb_u8(name: str, rgb_u8: np.ndarray) -> None:
    path = os.path.join(OUT_DIR, name)
    Image.fromarray(rgb_u8, mode="RGB").save(path, optimize=True)
    print(f"TEX {name:32s} {SIZE}x{SIZE}  {os.path.getsize(path)/1024.0:6.1f} KB")


def build_concrete() -> None:
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE

    macro = _fbm_tile(SIZE, [(4, 0.45), (8, 0.30), (16, 0.25)], 101)
    fine = _fbm_tile(SIZE, [(32, 0.38), (64, 0.34), (128, 0.28)], 102)
    pores = _fbm_tile(SIZE, [(128, 0.5), (256, 0.5)], 103)

    # Board-formed horizontal timber grain + 4x2 poured slab formwork seams
    board_freq = 16.0
    board_f = (v * board_freq) % 1.0
    board_groove = np.exp(-((np.minimum(board_f, 1.0 - board_f)) / 0.028) ** 2)

    panel_u = (u * 2.0) % 1.0
    panel_v = (v * 4.0) % 1.0
    seam_u = np.exp(-((np.minimum(panel_u, 1.0 - panel_u)) / 0.012) ** 2)
    seam_v = np.exp(-((np.minimum(panel_v, 1.0 - panel_v)) / 0.016) ** 2)
    seam = np.maximum(seam_u, seam_v)

    # Tie-rod dimples inside each panel
    tu = np.minimum(np.abs(panel_u - 0.14), np.abs(panel_u - 0.86))
    tv = np.minimum(np.abs(panel_v - 0.24), np.abs(panel_v - 0.76))
    tie_r = np.sqrt((tu * 2.0) ** 2 + (tv * 4.0) ** 2)
    tie_dimple = np.exp(-((tie_r) / 0.055) ** 2)

    # Vertical freeze-thaw grime streaks dripping from seams
    streak_noise = _fbm_tile(SIZE, [(16, 0.4), (32, 0.35), (64, 0.25)], 104)
    streak_cols = np.sin(u * TAU * 24.0 + streak_noise * 4.0) * 0.5 + 0.5
    drip = np.clip((1.0 - panel_v) * 1.15 - 0.1, 0.0, 1.0) * (streak_cols ** 2.2) * streak_noise

    # Subtle spalling chips
    spall = np.clip((macro * 0.65 + fine * 0.35 - 0.72) * 3.8, 0.0, 1.0)

    height = (
        0.52
        + (macro - 0.5) * 0.22
        + (fine - 0.5) * 0.14
        + (pores - 0.5) * 0.07
        - board_groove * 0.10
        - seam * 0.34
        - tie_dimple * 0.24
        - spall * 0.16
    )

    # Neutral albedo modulation around 0.5 so shader maps 0.5 -> exact vertex color
    val = 0.50 + (macro - 0.5) * 0.24 + (fine - 0.5) * 0.14 - seam * 0.22 - tie_dimple * 0.14 - drip * 0.15 - spall * 0.10 - board_groove * 0.04
    val = np.clip(val, 0.10, 0.90)
    rgb = np.stack([
        val * (1.00 - drip * 0.04),
        val * (1.00 - drip * 0.02),
        val * (1.02 - drip * 0.07),
    ], axis=-1)
    # Roughness: concrete 0.80..0.96, slightly damp/darker inside drip streaks
    rough = np.clip(0.86 + (fine - 0.5) * 0.12 + seam * 0.08 - drip * 0.14 + spall * 0.08, 0.66, 0.98)

    _save_rgba("brutalist_concrete_detail.png", rgb, rough)
    _save_rgb_u8("brutalist_concrete_normal.png", _height_to_normal(height, 7.5))


def build_steel() -> None:
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE

    macro = _fbm_tile(SIZE, [(4, 0.45), (8, 0.30), (16, 0.25)], 201)
    fine = _fbm_tile(SIZE, [(32, 0.45), (64, 0.35), (128, 0.20)], 202)
    brush_h = _fbm_tile(SIZE, [(64, 0.6), (128, 0.4)], 203)
    # Directional horizontal brushed grain
    brush = 0.5 + 0.5 * np.sin(v * TAU * 96.0 + brush_h * 2.5)

    # 2x4 armor plate grid with beveled panel seams
    pu = (u * 2.0) % 1.0
    pv = (v * 4.0) % 1.0
    edge_u = np.minimum(pu, 1.0 - pu)
    edge_v = np.minimum(pv, 1.0 - pv)
    seam_u = np.exp(-((edge_u) / 0.011) ** 2)
    seam_v = np.exp(-((edge_v) / 0.015) ** 2)
    seam = np.maximum(seam_u, seam_v)

    # Per-panel subtle value variation (cold riveted steel patchiness)
    pid_x = np.floor(u * 2.0).astype(np.int32)
    pid_y = np.floor(v * 4.0).astype(np.int32)
    panel_hash = (((pid_x * 73856093) ^ (pid_y * 19349663)) & 255) / 255.0
    panel_var = (panel_hash - 0.5) * 0.14

    # Raised rivet rows along ALL 4 edges of every steel plate
    rivet_zone_u = (edge_u > 0.025) & (edge_u < 0.075)
    rivet_zone_v = (edge_v > 0.045) & (edge_v < 0.105)
    riv_row_h = np.exp(-((np.abs(edge_v - 0.072)) / 0.020) ** 2)
    riv_row_v = np.exp(-((np.abs(edge_u - 0.048)) / 0.015) ** 2)
    riv_dot_h = np.exp(-((((pu * 10.0) % 1.0) - 0.5) / 0.19) ** 2)
    riv_dot_v = np.exp(-((((pv * 6.0) % 1.0) - 0.5) / 0.21) ** 2)
    rivets = np.maximum(riv_row_h * riv_dot_h, riv_row_v * riv_dot_v)
    rivets = np.clip(rivets, 0.0, 1.0)
    # Suppress rivets right inside seam gap
    rivets *= (1.0 - np.clip(seam * 2.0, 0.0, 1.0))

    # Localized crevice rust near seams & rivets (restrained industrial accent!)
    crevice = np.clip(seam * 0.85 + (rivets > 0.12).astype(np.float32) * 0.30, 0.0, 1.0)
    rust_noise = _fbm_tile(SIZE, [(8, 0.45), (16, 0.35), (32, 0.20)], 204)
    rust_mask = np.clip((crevice * 0.85 + macro * 0.25) * rust_noise - 0.26, 0.0, 1.0) * 1.45
    rust_mask = np.clip(rust_mask, 0.0, 0.80)

    # Subtle edge highlight immediately beside seams
    bevel_hi = np.clip(np.exp(-((np.abs(edge_u - 0.022)) / 0.008) ** 2) + np.exp(-((np.abs(edge_v - 0.032)) / 0.010) ** 2), 0.0, 1.0)

    height = 0.50 + panel_var * 0.35 + (macro - 0.5) * 0.10 + (fine - 0.5) * 0.07 + (brush - 0.5) * 0.035 - seam * 0.42 + rivets * 0.40

    val = np.clip(0.50 + panel_var + (macro - 0.5) * 0.16 + (fine - 0.5) * 0.10 + (brush - 0.5) * 0.04 + bevel_hi * 0.09 - seam * 0.28 + rivets * 0.14, 0.10, 0.92)
    # Slight warm tint ONLY in rust_mask; cold oiled gunmetal elsewhere
    r = val * (1.0 - rust_mask * 0.35) + rust_mask * 0.32
    g = val * (1.0 - rust_mask * 0.55) + rust_mask * 0.17
    b = val * (1.02 - rust_mask * 0.72) + rust_mask * 0.09
    rgb = np.stack([r, g, b], axis=-1)
    # Roughness: oiled iron 0.34..0.56, matte rust 0.78..0.90
    rough = np.clip(0.44 + (fine - 0.5) * 0.14 + seam * 0.22 + rust_mask * 0.42 - bevel_hi * 0.12, 0.24, 0.95)

    _save_rgba("brutalist_steel_detail.png", rgb, rough)
    _save_rgb_u8("brutalist_steel_normal.png", _height_to_normal(height, 10.5))


def build_snow() -> None:
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE

    macro = _fbm_tile(SIZE, [(3, 0.50), (6, 0.30), (12, 0.20)], 301)
    wind = _fbm_tile(SIZE, [(8, 0.45), (16, 0.35), (32, 0.20)], 302)
    sparkle = _fbm_tile(SIZE, [(64, 0.5), (128, 0.5)], 303)

    # Strong directional arctic sastrugi ridges aligned obliquely to wind
    phase = (u * 5.0 + v * 2.0) * TAU + macro * 4.5 + wind * 2.0
    ridge = np.power(0.5 + 0.5 * np.sin(phase), 1.75)
    fine_rip = 0.5 + 0.5 * np.sin((u * 14.0 + v * 6.0) * TAU + wind * 3.0)

    height = np.clip(0.45 * macro + 0.35 * ridge + 0.14 * fine_rip + 0.06 * sparkle, 0.0, 1.0)
    normal_u8 = _height_to_normal(height, 6.2).astype(np.float32) / 255.0
    _save_rgba("brutalist_snow_normal.png", normal_u8, height)


def build_glass() -> None:
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = x / SIZE
    v = y / SIZE

    frost = _fbm_tile(SIZE, [(6, 0.40), (16, 0.35), (32, 0.25)], 401)
    # Industrial wired glass grid (subtle diagonal diamond mesh)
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
    _save_rgba("brutalist_glass_detail.png", rgb, rough)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    build_concrete()
    build_steel()
    build_snow()
    build_glass()
    total_kb = sum(
        os.path.getsize(os.path.join(OUT_DIR, f))
        for f in os.listdir(OUT_DIR)
        if f.endswith(".png")
    ) / 1024.0
    print(f"PBR_TEXTURES_V2_DONE size={SIZE} total={total_kb:.1f} KB out={OUT_DIR}")


if __name__ == "__main__":
    main()
