#!/usr/bin/env python3
"""High-DPI 4x-Supersampled 1940s Brutalist Steel & Brass UI Pack for Cold Crank.

Generates:
  - 2x-sharp machined brushed cast-iron riveted 9-slice panels & metallic buttons/sockets
  - High-contrast luminous octagonal alert badges (red/amber) + dark-outlined ivory pictograms
  - Crisp 4x-supersampled resource, workforce, morale, weather, and engraved category icons
  - 3x 128x128 3D-shaded isometric road tile miniatures (ico_bld_101/102/103.png)
  - Preserves the 25 real Godot 3D GLB miniatures (ico_bld_<kind>.png) when --keep-miniatures
    is passed (or automatically when ico_bld_1.png is already a rendered miniature > 6 KB).

STRICT ART/LEGAL INVARIANTS:
  - NO Red Cross anywhere (ico_bld_5 uses amber crescent/shield)
  - NO electrical lightning bolts / poles / wires
"""

import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "ui")

C_BG_DARK = (17, 21, 26, 248)
C_BG_INSET = (9, 12, 16, 252)
C_PLATE_HI = (146, 162, 178, 255)
C_PLATE_LO = (6, 8, 12, 255)
C_AMBER = (242, 159, 61, 255)
C_AMBER_DIM = (162, 102, 34, 255)
C_CYAN = (63, 209, 232, 255)
C_CYAN_DIM = (28, 118, 140, 255)
C_RED = (217, 56, 41, 255)
C_STEEL = (196, 208, 220, 255)
C_PEWTER = (198, 210, 222, 255)
C_PEWTER_DARK = (106, 118, 134, 255)
C_BRASS = (216, 176, 98, 255)
C_BRASS_HI = (250, 220, 142, 255)
C_BRASS_LO = (112, 82, 34, 255)
C_SNOW = (232, 240, 248, 255)
C_IVORY = (248, 244, 234, 255)


def _add_brushed_noise(im: Image.Image, strength: int = 8, seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.array(im, dtype=np.int16)
    h, w, _ = arr.shape
    h_streak = rng.integers(-strength, strength + 1, size=(h, 1, 1))
    v_streak = rng.integers(-max(1, strength // 4), max(1, strength // 4) + 1, size=(1, w, 1))
    grain = rng.integers(-max(1, strength // 2), max(1, strength // 2) + 1, size=(h, w, 1))
    arr[..., :3] = np.clip(arr[..., :3] + h_streak + v_streak + grain, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def _draw_hex_rivet(draw: ImageDraw.ImageDraw, x: int, y: int, r: int = 6) -> None:
    draw.ellipse([x - r - 1, y - r + 2, x + r + 1, y + r + 3], fill=(3, 4, 6, 235))
    draw.ellipse([x - r, y - r, x + r, y + r], fill=(56, 64, 74, 255), outline=(10, 12, 16, 255), width=2)
    draw.ellipse([x - r + 2, y - r + 2, x + r - 2, y + r - 2], fill=(122, 134, 148, 255))
    hi_r = max(1, r // 2)
    draw.ellipse([x - hi_r, y - hi_r, x + 1, y + 1], fill=(228, 238, 248, 245))


def make_panel_9slice(name: str, w: int, h: int, bg_col, border_col, accent_col=None, rivets: bool = True, bevel: int = 8) -> None:
    """High-DPI machined steel 9-slice with double chamfer, brushed grain, frost lip & domed rivets."""
    im = Image.new("RGBA", (w, h), bg_col)
    im = _add_brushed_noise(im, strength=7, seed=hash(name) & 0xFFFF)
    arr = np.array(im, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    # Vertical steel sheen (brighter cool top, darker bottom oil shade)
    v_sheen = np.clip(1.0 - yy / max(1.0, float(h)), 0.0, 1.0) ** 1.4
    arr[..., :3] *= (0.82 + 0.30 * v_sheen[..., None])
    # Subtle oxidized corner patina + crisp top frost sheen
    d_corners = np.minimum.reduce([
        np.hypot(xx - w * 0.09, yy - h * 0.09),
        np.hypot(xx - w * 0.91, yy - h * 0.09),
        np.hypot(xx - w * 0.09, yy - h * 0.91),
        np.hypot(xx - w * 0.91, yy - h * 0.91),
    ])
    rust_m = np.clip(1.0 - d_corners / (min(w, h) * 0.24), 0.0, 1.0) ** 2.0 * (0.20 if rivets else 0.08)
    arr[..., 0] = arr[..., 0] * (1.0 - rust_m) + 102.0 * rust_m
    arr[..., 1] = arr[..., 1] * (1.0 - rust_m) + 56.0 * rust_m
    arr[..., 2] = arr[..., 2] * (1.0 - rust_m) + 30.0 * rust_m
    frost_m = np.clip(1.0 - yy / max(10.0, h * 0.14), 0.0, 1.0) * 0.12
    arr[..., :3] = np.clip(arr[..., :3] + frost_m[..., None] * np.array([196.0, 222.0, 240.0]), 0, 255)
    im = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    d = ImageDraw.Draw(im)

    d.rectangle([0, 0, w - 1, h - 1], outline=C_PLATE_LO, width=3)
    for b in range(bevel):
        t = b / max(1, bevel - 1)
        top_c = tuple(min(255, int(border_col[i] * (0.98 - t * 0.28) + C_PLATE_HI[i] * (0.44 * (1.0 - t)))) for i in range(3)) + (255,)
        bot_c = tuple(max(0, int(border_col[i] * (0.36 - t * 0.16))) for i in range(3)) + (255,)
        d.line([3 + b, 3 + b, w - 4 - b, 3 + b], fill=top_c, width=1)
        d.line([3 + b, 3 + b, 3 + b, h - 4 - b], fill=top_c, width=1)
        d.line([3 + b, h - 4 - b, w - 4 - b, h - 4 - b], fill=bot_c, width=1)
        d.line([w - 4 - b, 3 + b, w - 4 - b, h - 4 - b], fill=bot_c, width=1)

    d.line([4, 4, w - 5, 4], fill=(208, 226, 242, 185), width=2)
    g = 3 + bevel
    d.rectangle([g, g, w - 1 - g, h - 1 - g], outline=(4, 6, 8, 255), width=3)
    d.line([g + 3, g + 3, w - 4 - g, g + 3], fill=(42, 52, 64, 210), width=1)
    if accent_col is not None:
        d.line([g + 8, 5, w - g - 9, 5], fill=accent_col, width=3)
        d.line([g + 8, h - 6, w - g - 9, h - 6], fill=(accent_col[0] // 2, accent_col[1] // 2, accent_col[2] // 2, 230), width=2)
    if rivets:
        r = 7 if min(w, h) >= 180 else 4
        off = 19 if min(w, h) >= 180 else 12
        for rx, ry in [(off, off), (w - 1 - off, off), (off, h - 1 - off), (w - 1 - off, h - 1 - off)]:
            _draw_hex_rivet(d, rx, ry, r=r)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def make_socket_9slice(name: str, w: int, h: int, bg_col, rim_col, glow_col=None) -> None:
    im = Image.new("RGBA", (w, h), bg_col)
    im = _add_brushed_noise(im, strength=6, seed=hash(name) & 0xFFFF)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(5, 7, 10, 255), width=3)
    d.line([3, 3, w - 4, 3], fill=rim_col, width=3)
    d.line([3, 3, 3, h - 4], fill=rim_col, width=3)
    d.line([3, h - 4, w - 4, h - 4], fill=(14, 17, 22, 255), width=3)
    d.line([w - 4, 3, w - 4, h - 4], fill=(14, 17, 22, 255), width=3)
    d.rectangle([8, 8, w - 9, h - 9], fill=(11, 14, 19, 248) if glow_col is None else bg_col, outline=(3, 4, 6, 255), width=3)
    d.line([11, 11, w - 12, 11], fill=(0, 0, 0, 230), width=3)
    d.line([11, 11, 11, h - 12], fill=(0, 0, 0, 230), width=3)
    d.line([11, h - 11, w - 12, h - 11], fill=(96, 110, 126, 165), width=2)
    if glow_col is not None:
        d.rectangle([4, 4, w - 5, h - 5], outline=glow_col, width=3)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def make_badge(name: str, border_col, bg_col, glow_col) -> None:
    """High-DPI backlit octagonal riveted alert housing (256 -> 96 LANCZOS)."""
    s = 256
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = 42
    outer = [(c, 6), (s - c, 6), (s - 6, c), (s - 6, s - c), (s - c, s - 6), (c, s - 6), (6, s - c), (6, c)]
    d.polygon(outer, fill=(8, 10, 14, 255))
    mid = [(c + 6, 14), (s - c - 6, 14), (s - 14, c + 6), (s - 14, s - c - 6), (s - c - 6, s - 14), (c + 6, s - 14), (14, s - c - 6), (14, c + 6)]
    d.polygon(mid, fill=bg_col)
    arr = np.array(im, dtype=np.float32)
    yy, xx = np.mgrid[0:s, 0:s]
    dist = np.hypot(xx - s * 0.5, yy - s * 0.5) / (s * 0.42)
    glow = np.clip(1.0 - dist, 0.0, 1.0) ** 1.35
    inside = (arr[..., 3] > 200) & (np.abs(xx - s * 0.5) < s * 0.42) & (np.abs(yy - s * 0.5) < s * 0.42)
    for ch in range(3):
        arr[..., ch] = np.where(inside, np.clip(arr[..., ch] * 0.45 + glow_col[ch] * (0.25 + 0.78 * glow), 0, 255), arr[..., ch])
    im = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    d = ImageDraw.Draw(im)
    # Brushed steel bevel rim + glowing inner frame
    d.line(outer + [outer[0]], fill=(10, 12, 16, 255), width=8)
    d.line(mid + [mid[0]], fill=border_col, width=10)
    inner = [(c + 16, 28), (s - c - 16, 28), (s - 28, c + 16), (s - 28, s - c - 16), (s - c - 16, s - 28), (c + 16, s - 28), (28, s - c - 16), (28, c + 16)]
    d.line(inner + [inner[0]], fill=(12, 8, 8, 220), width=5)
    # Curved top glass specular highlight
    d.line([(c + 24, 34), (s - c - 24, 34)], fill=(255, 255, 255, 115), width=5)
    for rx, ry in [(56, 56), (s - 56, 56), (56, s - 56), (s - 56, s - 56)]:
        _draw_hex_rivet(d, rx, ry, r=9)
    im.resize((96, 96), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, name), optimize=True)


def make_trapezoid_panel(name: str, w: int, h: int, top_inset: int, bot_inset: int, bg_col, border_col, rivets: bool = True, divider_count: int = 0) -> None:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    outer = [(top_inset, 2), (w - 2 - top_inset, 2), (w - 3 - bot_inset, h - 3), (2 + bot_inset, h - 3)]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(outer, fill=255)
    body = _add_brushed_noise(Image.new("RGBA", (w, h), bg_col), strength=8, seed=hash(name) & 0xFFFF)
    im.paste(body, (0, 0), mask)
    d = ImageDraw.Draw(im)
    d.line(outer + [outer[0]], fill=C_PLATE_LO, width=5)
    in1 = [(top_inset + 5, 6), (w - 6 - top_inset, 6), (w - 7 - bot_inset, h - 7), (6 + bot_inset, h - 7)]
    d.line(in1 + [in1[0]], fill=border_col, width=3)
    d.line([in1[0], in1[1]], fill=(208, 224, 238, 200), width=3)
    if divider_count > 1:
        span = w - 2 * max(top_inset, bot_inset) - 24
        x0 = max(top_inset, bot_inset) + 12
        for i in range(1, divider_count):
            dx = int(x0 + span * (i / divider_count))
            d.line([(dx, 10), (dx, h - 12)], fill=(12, 15, 19, 240), width=3)
    if rivets:
        for rx, ry in [(top_inset + 20, 14), (w - 21 - top_inset, 14), (bot_inset + 20, h - 15), (w - 21 - bot_inset, h - 15)]:
            _draw_hex_rivet(d, rx, ry, r=5)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def _new_4x():
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _save_4x(im: Image.Image, name: str, out_size: int = 64, engraved: bool = False, drop_shadow: bool = False) -> None:
    if engraved:
        arr = np.array(im, dtype=np.float32)
        h, w, _ = arr.shape
        alpha = arr[..., 3] / 255.0
        lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
        sat = np.max(arr[..., :3], axis=2) - np.min(arr[..., :3], axis=2)
        neutral = (sat < 38.0) & (lum > 140.0)
        grad = np.linspace(1.10, 0.78, h, dtype=np.float32)[:, None]
        for ch, tint in enumerate(C_PEWTER[:3]):
            arr[..., ch] = np.where(neutral, np.clip((arr[..., ch] * 0.30 + tint * 0.70) * grad, 0, 255), arr[..., ch])
        sh_arr = np.zeros((h, w, 4), dtype=np.uint8)
        sh_arr[8:, 6:, 0:3] = (6, 8, 12)
        sh_arr[8:, 6:, 3] = (alpha[:-8, :-6] * 210.0).astype(np.uint8)
        im = Image.alpha_composite(Image.fromarray(sh_arr, mode="RGBA"), Image.fromarray(arr.astype(np.uint8), mode="RGBA"))
    elif drop_shadow:
        sh = im.split()[3].filter(ImageFilter.GaussianBlur(radius=6))
        sh_im = Image.new("RGBA", im.size, (8, 6, 4, 0))
        sh_im.putalpha(sh.point(lambda p: int(p * 0.85)))
        canvas = Image.new("RGBA", im.size, (0, 0, 0, 0))
        canvas.paste(sh_im, (4, 6), sh_im)
        im = Image.alpha_composite(canvas, im)
    im.resize((out_size, out_size), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, name), optimize=True)


def _droplet_4x(d: ImageDraw.ImageDraw, col, hi_col, rim_col):
    pts = [(128, 22), (192, 122), (198, 174), (176, 218), (128, 232), (80, 218), (58, 174), (64, 122)]
    d.polygon(pts, fill=col, outline=(12, 14, 18, 255))
    d.line(pts + [pts[0]], fill=(10, 12, 16, 255), width=8)
    d.ellipse([78, 124, 108, 182], fill=hi_col)
    d.ellipse([86, 134, 102, 164], fill=(255, 255, 255, 195))
    d.arc([74, 118, 182, 218], 20, 125, fill=rim_col, width=7)


def _draw_iso_road(name: str, mode: str) -> None:
    """Crisp 128x128 3D-shaded isometric road tile miniature matching our 25 GLB renders."""
    s = 256
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Isometric diamond slab with thickness
    top = [(128, 56), (236, 116), (128, 176), (20, 116)]
    left_side = [(20, 116), (128, 176), (128, 200), (20, 140)]
    right_side = [(128, 176), (236, 116), (236, 140), (128, 200)]

    if mode == "compact":
        d.polygon(left_side, fill=(106, 122, 138, 255), outline=(14, 18, 24, 255))
        d.polygon(right_side, fill=(76, 90, 106, 255), outline=(14, 18, 24, 255))
        d.polygon(top, fill=(176, 192, 208, 255), outline=(22, 28, 36, 255))
        # Twin compacted tire ruts
        d.line([(68, 92), (174, 150)], fill=(116, 130, 146, 255), width=22)
        d.line([(98, 74), (204, 132)], fill=(116, 130, 146, 255), width=22)
        d.line([(68, 92), (174, 150)], fill=(96, 110, 126, 255), width=10)
        d.line([(98, 74), (204, 132)], fill=(96, 110, 126, 255), width=10)
    elif mode == "concrete":
        d.polygon(left_side, fill=(72, 82, 94, 255), outline=(10, 12, 16, 255))
        d.polygon(right_side, fill=(48, 56, 66, 255), outline=(10, 12, 16, 255))
        d.polygon(top, fill=(104, 114, 126, 255), outline=(12, 15, 20, 255))
        # Snowbanks along edges + dashed lane markers
        d.line([(20, 116), (128, 56)], fill=(218, 232, 244, 255), width=16)
        d.line([(128, 176), (236, 116)], fill=(208, 224, 238, 255), width=16)
        for t0, t1 in [(0.18, 0.34), (0.44, 0.60), (0.70, 0.86)]:
            p0 = (74 + 108 * t0, 86 + 60 * t0)
            p1 = (74 + 108 * t1, 86 + 60 * t1)
            d.line([p0, p1], fill=(228, 236, 244, 230), width=7)
    else:  # heated
        d.polygon(left_side, fill=(64, 72, 84, 255), outline=(10, 12, 16, 255))
        d.polygon(right_side, fill=(44, 52, 62, 255), outline=(10, 12, 16, 255))
        d.polygon(top, fill=(78, 86, 98, 255), outline=(12, 15, 20, 255))
        # Amber glowing heated steel grating strips & warm curbs
        d.line([(50, 99), (156, 158)], fill=C_AMBER, width=10)
        d.line([(98, 72), (204, 131)], fill=C_AMBER, width=10)
        for t in (0.22, 0.42, 0.62, 0.82):
            cx = 74 + 108 * t
            cy = 86 + 60 * t
            d.line([(cx - 16, cy + 9), (cx + 16, cy - 9)], fill=(255, 198, 96, 255), width=7)
            d.line([(cx - 16, cy + 9), (cx + 16, cy - 9)], fill=(255, 232, 164, 255), width=2)
    d.line(top + [top[0]], fill=(14, 18, 24, 255), width=5)
    im.resize((128, 128), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, name), optimize=True)


def build_all_icons(keep_miniatures: bool) -> None:
    # 1. Resources (4x supersampled -> 64x64)
    im, d = _new_4x()
    _droplet_4x(d, C_AMBER, (255, 224, 150, 235), (168, 92, 22, 220))
    _save_4x(im, "ico_diesel_common.png", 64, drop_shadow=True)

    im, d = _new_4x()
    _droplet_4x(d, C_CYAN, (198, 248, 255, 240), (22, 124, 148, 220))
    _save_4x(im, "ico_diesel_additive.png", 64, drop_shadow=True)

    im, d = _new_4x()
    # Two stacked chamfered steel ingots
    for ox, oy in [(0, 40), (14, -22)]:
        d.polygon([(36 + ox, 120 + oy), (104 + ox, 76 + oy), (212 + ox, 76 + oy), (154 + ox, 120 + oy)], fill=(214, 224, 236, 255), outline=(12, 14, 18, 255))
        d.polygon([(36 + ox, 120 + oy), (154 + ox, 120 + oy), (154 + ox, 162 + oy), (36 + ox, 162 + oy)], fill=(124, 138, 154, 255), outline=(12, 14, 18, 255))
        d.polygon([(154 + ox, 120 + oy), (212 + ox, 76 + oy), (212 + ox, 118 + oy), (154 + ox, 162 + oy)], fill=(82, 94, 108, 255), outline=(12, 14, 18, 255))
        d.line([(40 + ox, 120 + oy), (152 + ox, 120 + oy)], fill=(242, 248, 255, 220), width=4)
    _save_4x(im, "ico_steel.png", 64, drop_shadow=True)

    im, d = _new_4x()
    d.rectangle([98, 32, 158, 58], fill=C_STEEL, outline=C_PLATE_LO, width=7)
    d.rectangle([106, 56, 150, 112], fill=(138, 214, 198, 210), outline=C_PLATE_LO, width=7)
    d.polygon([(106, 108), (150, 108), (218, 216), (38, 216)], fill=(78, 196, 178, 215), outline=C_PLATE_LO)
    d.line([(106, 108), (38, 216), (218, 216), (150, 108)], fill=C_PLATE_LO, width=7)
    d.polygon([(78, 152), (178, 152), (206, 206), (50, 206)], fill=(64, 232, 186, 255))
    d.ellipse([88, 166, 112, 190], fill=(224, 255, 244, 255))
    d.ellipse([142, 176, 162, 196], fill=(224, 255, 244, 255))
    d.line([(98, 122), (64, 196)], fill=(255, 255, 255, 160), width=6)
    _save_4x(im, "ico_chemicals.png", 64, drop_shadow=True)

    im, d = _new_4x()
    for ang_deg in (-24, 0, 24):
        a = math.radians(ang_deg)
        dx, dy = math.sin(a) * 68, -math.cos(a) * 68
        d.line([128, 218, 128 + dx * 1.48, 218 + dy * 1.48], fill=C_BRASS, width=14)
        for t in (0.64, 0.96, 1.28):
            px, py = 128 + dx * t, 218 + dy * t
            d.ellipse([px - 20, py - 28, px + 20, py + 28], fill=(236, 194, 92, 255), outline=(88, 62, 20, 255), width=5)
    _save_4x(im, "ico_food.png", 64, drop_shadow=True)

    im, d = _new_4x()
    for ox in (62, 128, 194):
        d.polygon([(ox - 20, 112), (ox, 36), (ox + 20, 112)], fill=(214, 148, 70, 255), outline=C_PLATE_LO)
        d.line([(ox - 20, 112), (ox, 36), (ox + 20, 112)], fill=C_PLATE_LO, width=6)
        d.rectangle([ox - 22, 112, ox + 22, 214], fill=C_BRASS, outline=C_PLATE_LO, width=6)
        d.rectangle([ox - 26, 202, ox + 26, 224], fill=C_BRASS_LO, outline=C_PLATE_LO, width=5)
        d.line([(ox - 10, 118), (ox - 10, 198)], fill=C_BRASS_HI, width=5)
    _save_4x(im, "ico_ammo.png", 64, drop_shadow=True)

    # 2. Workforce classes + NEW Morale Brass Shield/Furnace-Heart emblem
    im, d = _new_4x()
    d.pieslice([38, 48, 218, 224], 180, 360, fill=C_AMBER, outline=C_PLATE_LO, width=8)
    d.rectangle([26, 134, 230, 166], fill=(198, 122, 34, 255), outline=C_PLATE_LO, width=7)
    d.rectangle([114, 48, 142, 142], fill=(255, 212, 124, 255))
    d.pieslice([76, 164, 180, 236], 180, 360, fill=(144, 122, 102, 255), outline=C_PLATE_LO, width=6)
    _save_4x(im, "ico_worker.png", 64, drop_shadow=True)

    im, d = _new_4x()
    d.line([56, 202, 184, 74], fill=C_CYAN, width=36)
    d.line([56, 202, 184, 74], fill=(182, 246, 255, 220), width=10)
    d.ellipse([150, 34, 228, 112], fill=C_STEEL, outline=C_PLATE_LO, width=7)
    d.polygon([(176, 36), (234, 36), (208, 86)], fill=(0, 0, 0, 0))
    d.ellipse([34, 166, 100, 232], fill=C_STEEL, outline=C_PLATE_LO, width=7)
    d.ellipse([54, 186, 80, 212], fill=C_CYAN)
    _save_4x(im, "ico_engineer.png", 64, drop_shadow=True)

    im, d = _new_4x()
    d.pieslice([42, 38, 214, 194], 180, 360, fill=(122, 84, 54, 255), outline=C_PLATE_LO, width=8)
    d.rounded_rectangle([34, 118, 222, 196], radius=24, fill=(78, 56, 38, 255), outline=C_PLATE_LO, width=8)
    d.ellipse([46, 122, 122, 198], fill=C_BRASS, outline=C_PLATE_LO, width=8)
    d.ellipse([134, 122, 210, 198], fill=C_BRASS, outline=C_PLATE_LO, width=8)
    d.ellipse([62, 138, 106, 182], fill=(42, 84, 108, 255))
    d.ellipse([150, 138, 194, 182], fill=(42, 84, 108, 255))
    d.ellipse([70, 144, 86, 160], fill=(182, 236, 252, 220))
    d.ellipse([158, 144, 174, 160], fill=(182, 236, 252, 220))
    _save_4x(im, "ico_driver.png", 64, drop_shadow=True)

    im, d = _new_4x()
    d.pieslice([36, 46, 220, 228], 180, 360, fill=(104, 132, 96, 255), outline=C_PLATE_LO, width=8)
    d.rounded_rectangle([24, 132, 232, 168], radius=12, fill=(74, 96, 70, 255), outline=C_PLATE_LO, width=7)
    d.polygon([(92, 112), (128, 76), (164, 112), (164, 128), (128, 92), (92, 128)], fill=C_AMBER)
    _save_4x(im, "ico_soldier.png", 64, drop_shadow=True)

    # NEW: Morale Brass Shield + Warm Furnace Flame Emblem
    im, d = _new_4x()
    shield = [(128, 24), (214, 54), (198, 164), (128, 230), (58, 164), (42, 54)]
    d.polygon(shield, fill=(44, 52, 62, 255), outline=C_PLATE_LO)
    d.line(shield + [shield[0]], fill=C_BRASS, width=14)
    d.polygon([(128, 66), (166, 126), (156, 174), (128, 194), (100, 174), (90, 126)], fill=C_AMBER)
    d.polygon([(128, 100), (146, 138), (128, 174), (110, 138)], fill=(255, 226, 136, 255))
    _save_4x(im, "ico_morale.png", 64, drop_shadow=True)

    # 3. Crisp 4x Monochrome Weather Icons (NO lightning bolts, NO bullseye!)
    im, d = _new_4x()
    d.ellipse([44, 54, 152, 144], fill=C_SNOW)
    d.ellipse([96, 36, 208, 144], fill=C_SNOW)
    d.rectangle([76, 94, 180, 144], fill=C_SNOW)
    for sx, sy in [(76, 178), (128, 204), (180, 174), (104, 218), (156, 222)]:
        d.ellipse([sx - 11, sy - 11, sx + 11, sy + 11], fill=(196, 216, 234, 255))
    _save_4x(im, "ico_wx_snow.png", 64)

    im, d = _new_4x()
    for y, l in [(78, 192), (132, 216), (186, 168)]:
        d.line([32, y, l, y], fill=C_SNOW, width=18)
        d.arc([l - 36, y - 44, l + 32, y + 12], 200, 90, fill=(192, 214, 232, 255), width=14)
    _save_4x(im, "ico_wx_wind.png", 64)

    im, d = _new_4x()
    cx, cy = 128, 128
    for i in range(6):
        a = math.radians(i * 60)
        ex, ey = cx + math.cos(a) * 94, cy + math.sin(a) * 94
        d.line([cx, cy, ex, ey], fill=C_SNOW, width=16)
        for t in (0.54, 0.78):
            bx, by = cx + math.cos(a) * 94 * t, cy + math.sin(a) * 94 * t
            for s in (-1, 1):
                pa = a + s * 0.72
                d.line([bx, by, bx + math.cos(pa) * 32, by + math.sin(pa) * 32], fill=(202, 222, 240, 255), width=12)
    d.ellipse([106, 106, 150, 150], fill=C_SNOW)
    _save_4x(im, "ico_wx_blizzard.png", 64)

    # Upgraded Whiteout: storm cloud + slanted sleet needles + tight cyclone curl (NO bullseye!)
    im, d = _new_4x()
    d.ellipse([36, 36, 146, 126], fill=C_SNOW)
    d.ellipse([96, 22, 214, 126], fill=C_SNOW)
    d.rectangle([72, 74, 182, 126], fill=C_SNOW)
    for x0 in (62, 104, 146, 188):
        d.line([x0 + 18, 146, x0 - 22, 224], fill=(186, 224, 244, 255), width=14)
    d.arc([74, 168, 178, 232], 170, 355, fill=C_SNOW, width=12)
    _save_4x(im, "ico_wx_whiteout.png", 64)

    # 4. High-Contrast Dark-Outlined Ivory Alert Pictograms (pop over glowing red/amber glass!)
    im, d = _new_4x()
    # Heavy engine block / Cold Crank pictogram
    d.rounded_rectangle([48, 86, 208, 198], radius=16, fill=C_IVORY, outline=(36, 10, 8, 255), width=12)
    d.rectangle([86, 54, 170, 86], fill=C_IVORY, outline=(36, 10, 8, 255), width=12)
    d.rectangle([22, 114, 48, 170], fill=C_IVORY, outline=(36, 10, 8, 255), width=10)
    d.rectangle([208, 114, 234, 170], fill=C_IVORY, outline=(36, 10, 8, 255), width=10)
    d.rectangle([116, 106, 140, 152], fill=(156, 26, 18, 255))
    d.ellipse([115, 162, 141, 186], fill=(156, 26, 18, 255))
    _save_4x(im, "ico_alert_coldcrank.png", 64, drop_shadow=True)

    im, d = _new_4x()
    # Crisp explosive starburst raid icon
    pts = [(128 + math.cos((i / 16.0) * math.tau) * (106 if i % 2 == 0 else 48),
            128 + math.sin((i / 16.0) * math.tau) * (106 if i % 2 == 0 else 48)) for i in range(16)]
    d.polygon(pts, fill=C_IVORY, outline=(42, 12, 8, 255))
    d.line(pts + [pts[0]], fill=(42, 12, 8, 255), width=10)
    d.ellipse([96, 96, 160, 160], fill=(176, 36, 22, 255))
    _save_4x(im, "ico_alert_raid.png", 64, drop_shadow=True)

    im, d = _new_4x()
    # Crisp diesel pump icon
    d.rounded_rectangle([54, 42, 166, 214], radius=14, fill=C_IVORY, outline=(48, 28, 6, 255), width=12)
    d.rectangle([76, 68, 144, 120], fill=(78, 44, 10, 255), outline=(48, 28, 6, 255), width=8)
    d.line([168, 92, 212, 92, 212, 184, 186, 198], fill=C_IVORY, width=16)
    d.rectangle([40, 202, 182, 226], fill=C_IVORY, outline=(48, 28, 6, 255), width=10)
    _save_4x(im, "ico_alert_fuel.png", 64, drop_shadow=True)

    # 5. Engraved Pewter Category Icons (4x supersampled)
    def cat(fn, draw_fn):
        im2, d2 = _new_4x()
        draw_fn(d2)
        _save_4x(im2, fn, 64, engraved=True)

    cat("ico_cat_thermal.png", lambda dd: (
        dd.rectangle([66, 34, 104, 132], fill=C_SNOW),
        dd.rectangle([152, 34, 190, 132], fill=C_SNOW),
        dd.rounded_rectangle([42, 108, 214, 218], radius=18, fill=C_STEEL),
        dd.pieslice([92, 144, 164, 224], 180, 360, fill=C_AMBER),
    ))
    cat("ico_cat_base.png", lambda dd: (
        dd.rectangle([50, 52, 206, 218], fill=C_STEEL),
        dd.rectangle([38, 44, 218, 66], fill=C_SNOW),
        *[dd.rectangle([x, y, x + 32, y + 28], fill=C_AMBER if (x + y) % 3 == 0 else C_BG_INSET)
          for x in (74, 114, 154) for y in (84, 128, 172)],
    ))
    cat("ico_cat_t2.png", lambda dd: (
        dd.rectangle([48, 46, 104, 216], fill=C_SNOW),
        dd.rectangle([144, 84, 204, 216], fill=C_CYAN),
        dd.line([(76, 90), (176, 90)], fill=C_SNOW, width=18),
        dd.rectangle([32, 200, 224, 224], fill=C_PEWTER_DARK),
    ))
    cat("ico_cat_military.png", lambda dd: (
        dd.polygon([(34, 176), (68, 92), (188, 92), (222, 176), (222, 212), (34, 212)], fill=C_STEEL),
        dd.rectangle([76, 122, 180, 148], fill=C_BG_INSET),
        dd.line([(128, 92), (198, 56)], fill=C_SNOW, width=14),
    ))
    cat("ico_cat_roads.png", lambda dd: (
        dd.polygon([(92, 34), (164, 34), (224, 220), (32, 220)], fill=C_STEEL),
        dd.line([(128, 52), (128, 92)], fill=C_BG_INSET, width=16),
        dd.line([(128, 120), (128, 158)], fill=C_BG_INSET, width=16),
        dd.line([(128, 182), (128, 214)], fill=C_BG_INSET, width=16),
    ))

    # 6. Always regenerate crisp 3D-shaded isometric road tile icons
    _draw_iso_road("ico_bld_101.png", "compact")
    _draw_iso_road("ico_bld_102.png", "concrete")
    _draw_iso_road("ico_bld_103.png", "heated")

    if not keep_miniatures:
        print("WARN: --keep-miniatures not active; run render_hud_miniatures.gd to bake 3D GLB miniatures.")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    probe = os.path.join(OUT_DIR, "ico_bld_1.png")
    keep_miniatures = ("--keep-miniatures" in sys.argv) or (os.path.exists(probe) and os.path.getsize(probe) > 6000)

    make_panel_9slice("panel_metal_9slice.png", 256, 256, C_BG_DARK, (132, 146, 162, 255), accent_col=None, rivets=True, bevel=10)
    make_panel_9slice("panel_metal_amber.png", 256, 256, C_BG_DARK, C_AMBER_DIM, accent_col=C_AMBER, rivets=True, bevel=10)
    make_panel_9slice("panel_inset_9slice.png", 160, 160, C_BG_INSET, (84, 96, 112, 255), accent_col=None, rivets=False, bevel=6)
    make_trapezoid_panel("panel_title_tab.png", 360, 56, top_inset=24, bot_inset=4, bg_col=(28, 34, 42, 252), border_col=(142, 156, 172, 255), rivets=True)
    make_trapezoid_panel("panel_dock_trapezoid.png", 1240, 136, top_inset=48, bot_inset=4, bg_col=(20, 25, 32, 250), border_col=(132, 146, 162, 255), rivets=True)
    make_trapezoid_panel("panel_weather_tray.png", 536, 76, top_inset=4, bot_inset=28, bg_col=(14, 18, 24, 250), border_col=(106, 120, 136, 255), rivets=False, divider_count=4)
    make_panel_9slice("btn_metal_normal.png", 128, 96, (40, 48, 58, 255), (118, 132, 148, 255), accent_col=None, rivets=False, bevel=6)
    make_panel_9slice("btn_metal_hover.png", 128, 96, (52, 68, 84, 255), C_CYAN_DIM, accent_col=C_CYAN, rivets=False, bevel=6)
    make_panel_9slice("btn_metal_active.png", 128, 96, (78, 54, 26, 255), C_AMBER, accent_col=C_AMBER, rivets=False, bevel=6)
    make_socket_9slice("btn_socket_normal.png", 112, 112, (20, 25, 32, 255), (108, 122, 138, 255), glow_col=None)
    make_socket_9slice("btn_socket_hover.png", 112, 112, (26, 44, 56, 255), C_CYAN, glow_col=C_CYAN_DIM)
    make_socket_9slice("btn_socket_active.png", 112, 112, (62, 42, 18, 255), C_AMBER, glow_col=C_AMBER)
    make_badge("alert_badge_red.png", (252, 108, 78, 255), (146, 22, 14, 255), glow_col=(255, 114, 62))
    make_badge("alert_badge_amber.png", (255, 196, 82, 255), (126, 70, 14, 255), glow_col=(255, 196, 68))
    build_all_icons(keep_miniatures)
    count = len([f for f in os.listdir(OUT_DIR) if f.endswith(".png")])
    print(f"UI_PACK_DONE count={count} keep_miniatures={keep_miniatures} out={OUT_DIR}")


if __name__ == "__main__":
    main()
