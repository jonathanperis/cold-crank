#!/usr/bin/env python3
"""Procedural Seamless Brutalist PBR Texture Generator for Cold Crank (Milestone 7).

Generates 5 tileable 512x512 PNG maps in src/game/assets/textures/:
  - brutalist_concrete_detail.png (RGB weathered board-formed concrete; A roughness factor)
  - brutalist_concrete_normal.png (tangent-space normal map matching formwork seams & tie-holes)
  - brutalist_steel_detail.png    (RGB riveted oiled iron plates & seam grime; A roughness factor)
  - brutalist_steel_normal.png    (tangent-space normal map with rivets & plate bevels)
  - brutalist_snow_normal.png     (RGB wind-swept sastrugi snow drift normals; A height mask)

Deterministic seed, zero external assets, fast pure Python + Pillow.
"""

import math
import os
import random
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "textures")
SIZE = 512


def _clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def _hash2(ix: int, iy: int, period: int, seed: int) -> float:
    x = ix % period
    y = iy % period
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _value_noise(u: float, v: float, period: int, seed: int) -> float:
    x = u * period
    y = v * period
    x0 = int(math.floor(x))
    y0 = int(math.floor(y))
    fx = x - x0
    fy = y - y0
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)
    v00 = _hash2(x0, y0, period, seed)
    v10 = _hash2(x0 + 1, y0, period, seed)
    v01 = _hash2(x0, y0 + 1, period, seed)
    v11 = _hash2(x0 + 1, y0 + 1, period, seed)
    top = v00 + (v10 - v00) * sx
    bot = v01 + (v11 - v01) * sx
    return top + (bot - top) * sy


def _fbm_tileable(u: float, v: float, base_period: int, octaves: int, seed: int) -> float:
    total = 0.0
    amp = 0.5
    norm = 0.0
    p = base_period
    for o in range(octaves):
        total += _value_noise(u, v, p, seed + o * 31) * amp
        norm += amp
        amp *= 0.5
        p *= 2
    return total / norm if norm > 0.0 else 0.5


def _height_to_normal_png(height, strength: float, out_path: str, alpha_buf=None):
    img = Image.new("RGBA", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        ym = (y - 1) % SIZE
        yp = (y + 1) % SIZE
        row_m = height[ym]
        row_p = height[yp]
        row = height[y]
        for x in range(SIZE):
            xm = (x - 1) % SIZE
            xp = (x + 1) % SIZE
            dx = (row[xp] - row[xm]) * strength
            dy = (row_p[x] - row_m[x]) * strength
            nx, ny, nz = -dx, -dy, 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            r = int(_clamp01(nx * inv * 0.5 + 0.5) * 255.0)
            g = int(_clamp01(ny * inv * 0.5 + 0.5) * 255.0)
            b = int(_clamp01(nz * inv * 0.5 + 0.5) * 255.0)
            a = int(_clamp01(alpha_buf[y][x]) * 255.0) if alpha_buf is not None else 255
            px[x, y] = (r, g, b, a)
    img.save(out_path, optimize=True)


def build_concrete():
    """Board-formed brutalist poured concrete slabs, tie-rod holes, soot streaks."""
    rng = random.Random(1942)
    h = [[0.0] * SIZE for _ in range(SIZE)]
    det = Image.new("RGBA", (SIZE, SIZE))
    px = det.load()

    slab_w = 128
    slab_h = 64
    for y in range(SIZE):
        sy_idx = y // slab_h
        ly = y % slab_h
        row_offset = (sy_idx % 2) * (slab_w // 2)
        for x in range(SIZE):
            u = x / SIZE
            v = y / SIZE
            sx = (x + row_offset) % SIZE
            sx_idx = sx // slab_w
            lx = sx % slab_w

            # Base aggregate + macro weathering
            n_lo = _fbm_tileable(u, v, 4, 3, 101)
            n_hi = _fbm_tileable(u, v, 32, 2, 202)
            # Subtle horizontal formwork wood-board grain
            board_line = 0.04 * math.sin((y % 16) / 16.0 * math.pi)
            slab_var = (_hash2(sx_idx, sy_idx, 16, 303) - 0.5) * 0.14

            # Recessed mortar seams between poured concrete slabs
            seam_x = min(lx, slab_w - lx)
            seam_y = min(ly, slab_h - ly)
            seam_d = min(seam_x, seam_y)
            seam_mask = 1.0 - _clamp01(seam_d / 3.5)

            # Vertical rain/soot drip streaks beneath horizontal seams
            streak_noise = _value_noise(u, (sy_idx * 0.13) % 1.0, 24, 404)
            drip = max(0.0, streak_noise - 0.52) * math.exp(-ly / 22.0) * 0.55

            # Recessed formwork tie-rod dimples (2 per slab)
            tie_mask = 0.0
            for tx in (28, slab_w - 28):
                dx = lx - tx
                dy = ly - (slab_h * 0.5)
                d2 = dx * dx + dy * dy
                if d2 < 20.0:
                    tie_mask = max(tie_mask, 1.0 - math.sqrt(d2) / math.sqrt(20.0))

            height_v = 0.55 + (n_lo - 0.5) * 0.22 + (n_hi - 0.5) * 0.16 + board_line - seam_mask * 0.34 - tie_mask * 0.42
            h[y][x] = _clamp01(height_v)

            lum = 0.52 + slab_var + (n_lo - 0.5) * 0.22 + (n_hi - 0.5) * 0.14 - seam_mask * 0.24 - tie_mask * 0.28 - drip
            # Faint cool/rust staining
            r = _clamp01(lum + drip * 0.08 + (n_lo - 0.5) * 0.04)
            g = _clamp01(lum)
            b = _clamp01(lum - drip * 0.04 + 0.015)
            rough = _clamp01(0.86 + (1.0 - n_hi) * 0.10 - drip * 0.12 + seam_mask * 0.08)
            px[x, y] = (int(r * 255), int(g * 255), int(b * 255), int(rough * 255))

    _ = rng
    det.save(os.path.join(OUT_DIR, "brutalist_concrete_detail.png"), optimize=True)
    _height_to_normal_png(h, 5.2, os.path.join(OUT_DIR, "brutalist_concrete_normal.png"))


def build_steel():
    """Riveted oiled brutalist steel plates with subtle rust & worn edges."""
    h = [[0.0] * SIZE for _ in range(SIZE)]
    det = Image.new("RGBA", (SIZE, SIZE))
    px = det.load()

    pw = 128
    ph = 128
    for y in range(SIZE):
        py_idx = y // ph
        ly = y % ph
        roff = (py_idx % 2) * 64
        for x in range(SIZE):
            u = x / SIZE
            v = y / SIZE
            sx = (x + roff) % SIZE
            px_idx = sx // pw
            lx = sx % pw

            n_lo = _fbm_tileable(u, v, 4, 3, 505)
            n_hi = _fbm_tileable(u, v, 24, 2, 606)
            plate_var = (_hash2(px_idx, py_idx, 16, 707) - 0.5) * 0.12

            edge_x = min(lx, pw - lx)
            edge_y = min(ly, ph - ly)
            edge_d = min(edge_x, edge_y)
            seam = 1.0 - _clamp01(edge_d / 3.0)
            bevel_hi = _clamp01(1.0 - abs(edge_d - 4.5) / 2.5)

            # Raised rivet rows along plate perimeters
            rivet = 0.0
            in_border = (edge_y >= 6 and edge_y <= 14) or (edge_x >= 6 and edge_x <= 14)
            if in_border and edge_d >= 5:
                rx = ((lx + 10) % 20) - 10
                ry = ((ly + 10) % 20) - 10
                d2 = rx * rx + ry * ry
                if d2 < 11.0:
                    rivet = math.sqrt(max(0.0, 1.0 - d2 / 11.0))

            # Subtle rust pooling near seams
            rust = _clamp01((seam * 0.75 + max(0.0, n_lo - 0.55) * 0.9) * (0.4 + 0.6 * n_hi))

            height_v = 0.5 + (n_hi - 0.5) * 0.10 - seam * 0.38 + bevel_hi * 0.08 + rivet * 0.36
            h[y][x] = _clamp01(height_v)

            lum = 0.50 + plate_var + (n_lo - 0.5) * 0.18 + (n_hi - 0.5) * 0.10 - seam * 0.24 + bevel_hi * 0.12 + rivet * 0.14
            r = _clamp01(lum + rust * 0.14)
            g = _clamp01(lum + rust * 0.03)
            b = _clamp01(lum - rust * 0.06)
            rough = _clamp01(0.42 + (1.0 - n_lo) * 0.20 + rust * 0.30 - bevel_hi * 0.10)
            px[x, y] = (int(r * 255), int(g * 255), int(b * 255), int(rough * 255))

    det.save(os.path.join(OUT_DIR, "brutalist_steel_detail.png"), optimize=True)
    _height_to_normal_png(h, 6.0, os.path.join(OUT_DIR, "brutalist_steel_normal.png"))


def build_snow():
    """Wind-carved sastrugi arctic snow normal map + height mask in alpha."""
    h = [[0.0] * SIZE for _ in range(SIZE)]
    for y in range(SIZE):
        v = y / SIZE
        for x in range(SIZE):
            u = x / SIZE
            # Diagonal wind-driven sastrugi ridges (tileable along integer cycles!)
            warp = _fbm_tileable(u, v, 4, 3, 808)
            ang = (u * 3.0 + v * 1.0 + warp * 0.65) * math.tau
            ridge = math.pow(0.5 + 0.5 * math.sin(ang), 1.65)
            dunes = _fbm_tileable(u, v, 6, 4, 909)
            sparkle = _fbm_tileable(u, v, 48, 2, 1010)
            h[y][x] = _clamp01(dunes * 0.52 + ridge * 0.34 + sparkle * 0.14)

    _height_to_normal_png(h, 7.5, os.path.join(OUT_DIR, "brutalist_snow_normal.png"), alpha_buf=h)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    build_concrete()
    build_steel()
    build_snow()
    total_kb = sum(
        os.path.getsize(os.path.join(OUT_DIR, f))
        for f in os.listdir(OUT_DIR)
        if f.endswith(".png")
    ) / 1024.0
    for f in sorted(os.listdir(OUT_DIR)):
        if f.endswith(".png"):
            print(f"GENERATED {f}  size={os.path.getsize(os.path.join(OUT_DIR, f)) / 1024.0:.1f} KB")
    print(f"PBR_TEX_DONE total={total_kb:.1f} KB out={OUT_DIR}")


if __name__ == "__main__":
    main()
