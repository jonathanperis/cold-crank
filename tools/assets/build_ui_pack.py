#!/usr/bin/env python3
"""Procedural 1940s Brutalist Riveted UI Pack & 28 Monochrome Build Icon Suite (Block 2 — 1:1 07-hud-mockup.jpg).

Generates:
  - Heavy 128x128 3D-beveled brushed cast-iron riveted 9-slice panel & metallic button plates
  - Heavy chamfered octagonal riveted alert frames (red & amber)
  - Crisp 48x48 resource, workforce, alert, monochrome weather, category icons
  - 28 individual crisp monochrome steel/snow building & road silhouette icons (ico_bld_<kind>.png)

STRICT LEGAL/ART INVARIANTS:
  - NO Red Cross anywhere (ico_bld_5 uses amber medical crescent/shield!)
  - NO electrical lightning bolts / poles / wires
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "ui")

C_BG_DARK = (18, 22, 26, 246)
C_BG_INSET = (10, 13, 17, 250)
C_PLATE = (40, 46, 54, 255)
C_PLATE_HI = (118, 128, 140, 255)
C_PLATE_MID = (68, 76, 88, 255)
C_PLATE_LO = (10, 12, 16, 255)
C_AMBER = (242, 159, 61, 255)
C_AMBER_DIM = (156, 96, 32, 255)
C_CYAN = (63, 209, 232, 255)
C_CYAN_DIM = (26, 108, 128, 255)
C_RED = (217, 56, 41, 255)
C_RED_DARK = (112, 22, 16, 255)
C_STEEL_ICON = (190, 202, 214, 255)
C_PEWTER = (190, 202, 214, 255)
C_PEWTER_HI = (224, 232, 240, 255)
C_PEWTER_SH = (104, 116, 130, 255)
C_ICON_DIM = (118, 130, 144, 255)
C_BRASS = (212, 174, 96, 255)
C_SNOW = (224, 232, 240, 255)


def _add_brushed_noise(im: Image.Image, strength: int = 10, seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.array(im, dtype=np.int16)
    h, w, _ = arr.shape
    h_streak = rng.integers(-strength, strength + 1, size=(h, 1, 1))
    v_streak = rng.integers(-strength // 3, strength // 3 + 1, size=(1, w, 1))
    grain = rng.integers(-strength // 2, strength // 2 + 1, size=(h, w, 1))
    arr[..., :3] = np.clip(arr[..., :3] + h_streak + v_streak + grain, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def _draw_rivet(draw: ImageDraw.ImageDraw, x: int, y: int, r: int = 5) -> None:
    draw.ellipse([x - r - 1, y - r + 1, x + r + 1, y + r + 2], fill=(4, 6, 8, 230))
    draw.ellipse([x - r, y - r, x + r, y + r], fill=(64, 72, 82, 255), outline=(14, 16, 20, 255))
    draw.ellipse([x - r + 1, y - r + 1, x + r - 1, y + r - 1], fill=(108, 118, 130, 255))
    hi_r = max(1, r // 2)
    draw.ellipse([x - hi_r, y - hi_r, x + 1, y + 1], fill=(214, 224, 236, 235))


def make_panel_9slice(name: str, w: int, h: int, bg_col, border_col, accent_col=None, rivets: bool = True, bevel: int = 5) -> None:
    im = Image.new("RGBA", (w, h), bg_col)
    im = _add_brushed_noise(im, strength=9, seed=hash(name) & 0xFFFF)
    # Subtle oxidized rust patina around corners + icy frost lip along top edge (07-hud-mockup.jpg)
    arr = np.array(im, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    d_corners = np.minimum.reduce([
        np.hypot(xx - 12.0, yy - 12.0),
        np.hypot(xx - (w - 13.0), yy - 12.0),
        np.hypot(xx - 12.0, yy - (h - 13.0)),
        np.hypot(xx - (w - 13.0), yy - (h - 13.0)),
    ])
    rust_m = np.clip(1.0 - d_corners / 24.0, 0.0, 1.0) ** 1.8 * (0.28 if rivets else 0.12)
    arr[..., 0] = arr[..., 0] * (1.0 - rust_m) + 92.0 * rust_m
    arr[..., 1] = arr[..., 1] * (1.0 - rust_m) + 50.0 * rust_m
    arr[..., 2] = arr[..., 2] * (1.0 - rust_m) + 28.0 * rust_m
    frost_m = np.clip(1.0 - yy / max(8.0, h * 0.14), 0.0, 1.0) * 0.10
    arr[..., :3] = np.clip(arr[..., :3] + frost_m[..., None] * np.array([185.0, 210.0, 228.0]), 0, 255)
    im = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    d = ImageDraw.Draw(im)
    # Outer dark outline + multi-step metallic 3D chamfer bevel
    d.rectangle([0, 0, w - 1, h - 1], outline=C_PLATE_LO, width=2)
    for b in range(bevel):
        t = b / max(1, bevel - 1)
        top_c = tuple(int(border_col[i] * (0.95 - t * 0.25) + C_PLATE_HI[i] * (0.38 * (1.0 - t))) for i in range(3)) + (255,)
        bot_c = tuple(int(border_col[i] * (0.40 - t * 0.18)) for i in range(3)) + (255,)
        d.line([2 + b, 2 + b, w - 3 - b, 2 + b], fill=tuple(min(255, c) for c in top_c), width=1)
        d.line([2 + b, 2 + b, 2 + b, h - 3 - b], fill=tuple(min(255, c) for c in top_c), width=1)
        d.line([2 + b, h - 3 - b, w - 3 - b, h - 3 - b], fill=bot_c, width=1)
        d.line([w - 3 - b, 2 + b, w - 3 - b, h - 3 - b], fill=bot_c, width=1)
    # Crisp icy frost specular edge along top bevel
    d.line([3, 3, w - 4, 3], fill=(182, 200, 214, 150), width=1)
    # Deep recessed inner gunmetal shadow groove
    g = 2 + bevel
    d.rectangle([g, g, w - 1 - g, h - 1 - g], outline=(4, 6, 8, 250), width=2)
    d.line([g + 2, g + 2, w - 3 - g, g + 2], fill=(24, 30, 36, 220), width=1)
    if accent_col is not None:
        d.line([g + 4, 3, w - g - 5, 3], fill=accent_col, width=2)
        d.line([g + 4, h - 4, w - g - 5, h - 4], fill=(accent_col[0] // 2, accent_col[1] // 2, accent_col[2] // 2, 220), width=2)
    if rivets:
        r = 5 if w >= 120 else 3
        off = 12 if w >= 120 else 9
        for rx, ry in [(off, off), (w - 1 - off, off), (off, h - 1 - off), (w - 1 - off, h - 1 - off)]:
            _draw_rivet(d, rx, ry, r=r)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def make_badge(name: str, border_col, bg_col, glow_col=None) -> None:
    s = 96
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = 15
    outer = [(c, 2), (s - c, 2), (s - 2, c), (s - 2, s - c), (s - c, s - 2), (c, s - 2), (2, s - c), (2, c)]
    d.polygon(outer, fill=(10, 12, 16, 255))
    mid = [(c + 2, 5), (s - c - 2, 5), (s - 5, c + 2), (s - 5, s - c - 2), (s - c - 2, s - 5), (c + 2, s - 5), (5, s - c - 2), (5, c + 2)]
    d.polygon(mid, fill=bg_col, outline=border_col)
    d.line(mid + [mid[0]], fill=border_col, width=4)
    # Luminous backlit radial glass glow inside recessed frame (07-hud-mockup.jpg right alert tiles!)
    if glow_col is not None:
        arr = np.array(im, dtype=np.float32)
        yy, xx = np.mgrid[0:s, 0:s]
        dist = np.hypot(xx - (s * 0.5), yy - (s * 0.5)) / (s * 0.44)
        glow = np.clip(1.0 - dist, 0.0, 1.0) ** 1.45
        inside = (arr[..., 3] > 200) & (np.abs(xx - s * 0.5) < s * 0.40) & (np.abs(yy - s * 0.5) < s * 0.40)
        for ch in range(3):
            arr[..., ch] = np.where(inside, np.clip(arr[..., ch] * 0.65 + glow_col[ch] * (0.28 + 0.72 * glow), 0, 255), arr[..., ch])
        im = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
        d = ImageDraw.Draw(im)
        d.line(mid + [mid[0]], fill=border_col, width=4)
    inner = [(c + 6, 10), (s - c - 6, 10), (s - 10, c + 6), (s - 10, s - c - 6), (s - c - 6, s - 10), (c + 6, s - 10), (10, s - c - 6), (10, c + 6)]
    d.line(inner + [inner[0]], fill=(8, 10, 12, 220), width=2)
    # Crisp glass glare arc along top inner bezel
    d.line([(c + 10, 14), (s - c - 10, 14)], fill=(255, 255, 255, 65), width=2)
    for rx, ry in [(21, 21), (s - 21, 21), (21, s - 21), (s - 21, s - 21)]:
        _draw_rivet(d, rx, ry, r=4)
    im.resize((64, 64), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, name), optimize=True)


def make_trapezoid_panel(name: str, w: int, h: int, top_inset: int, bot_inset: int, bg_col, border_col, accent_col=None, rivets: bool = True, divider_count: int = 0) -> None:
    """Sculpted chamfered trapezoidal battleship-console steel silhouette (07-hud-mockup.jpg)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    outer = [(top_inset, 1), (w - 1 - top_inset, 1), (w - 2 - bot_inset, h - 2), (1 + bot_inset, h - 2)]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(outer, fill=255)
    body = Image.new("RGBA", (w, h), bg_col)
    body = _add_brushed_noise(body, strength=10, seed=hash(name) & 0xFFFF)
    arr = np.array(body, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    # Top frost bevel sheen + bottom recessed shadow + corner rust patina
    frost = np.clip(1.0 - yy / max(8.0, h * 0.20), 0.0, 1.0) * 0.14
    bot_sh = np.clip((yy - h * 0.72) / max(8.0, h * 0.28), 0.0, 1.0) * 0.28
    arr[..., :3] = np.clip(arr[..., :3] * (1.0 - bot_sh[..., None]) + frost[..., None] * np.array([185.0, 210.0, 228.0]), 0, 255)
    d_c = np.minimum.reduce([
        np.hypot(xx - (top_inset + 14.0), yy - 12.0),
        np.hypot(xx - (w - top_inset - 15.0), yy - 12.0),
        np.hypot(xx - (bot_inset + 14.0), yy - (h - 13.0)),
        np.hypot(xx - (w - bot_inset - 15.0), yy - (h - 13.0)),
    ])
    rust = np.clip(1.0 - d_c / 26.0, 0.0, 1.0) ** 1.9 * 0.24
    arr[..., 0] = arr[..., 0] * (1.0 - rust) + 96.0 * rust
    arr[..., 1] = arr[..., 1] * (1.0 - rust) + 52.0 * rust
    arr[..., 2] = arr[..., 2] * (1.0 - rust) + 28.0 * rust
    body = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    im.paste(body, (0, 0), mask)
    d = ImageDraw.Draw(im)
    d.polygon(outer, outline=C_PLATE_LO)
    d.line(outer + [outer[0]], fill=C_PLATE_LO, width=3)
    in1 = [(top_inset + 3, 4), (w - 4 - top_inset, 4), (w - 5 - bot_inset, h - 5), (4 + bot_inset, h - 5)]
    d.line(in1 + [in1[0]], fill=border_col, width=2)
    d.line([in1[0], in1[1]], fill=(188, 206, 220, 190), width=2)
    in2 = [(top_inset + 7, 8), (w - 8 - top_inset, 8), (w - 9 - bot_inset, h - 9), (8 + bot_inset, h - 9)]
    d.line(in2 + [in2[0]], fill=(8, 10, 13, 240), width=2)
    if accent_col is not None:
        d.line([(top_inset + 12, 4), (w - 13 - top_inset, 4)], fill=accent_col, width=2)
    if divider_count > 1:
        span = (w - 2 * max(top_inset, bot_inset) - 20)
        x0 = max(top_inset, bot_inset) + 10
        for i in range(1, divider_count):
            dx = int(x0 + span * (i / divider_count))
            d.line([(dx, 9), (dx, h - 10)], fill=(12, 15, 19, 240), width=3)
            d.line([(dx + 2, 9), (dx + 2, h - 10)], fill=(86, 98, 112, 150), width=1)
    if rivets:
        for rx, ry in [
            (top_inset + 14, 11), (w - 15 - top_inset, 11),
            (bot_inset + 14, h - 12), (w - 15 - bot_inset, h - 12),
        ]:
            _draw_rivet(d, rx, ry, r=4 if h >= 56 else 3)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def make_socket_9slice(name: str, w: int, h: int, bg_col, rim_col, glow_col=None) -> None:
    """Deeply recessed beveled cast-iron key socket for the bottom trapezoidal dock."""
    im = Image.new("RGBA", (w, h), bg_col)
    im = _add_brushed_noise(im, strength=8, seed=hash(name) & 0xFFFF)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(8, 10, 14, 255), width=2)
    # Outer raised rim
    d.line([2, 2, w - 3, 2], fill=rim_col, width=2)
    d.line([2, 2, 2, h - 3], fill=rim_col, width=2)
    d.line([2, h - 3, w - 3, h - 3], fill=(16, 18, 22, 255), width=2)
    d.line([w - 3, 2, w - 3, h - 3], fill=(16, 18, 22, 255), width=2)
    # Deep recessed dark cavity
    d.rectangle([5, 5, w - 6, h - 6], fill=(12, 15, 20, 245) if glow_col is None else bg_col, outline=(4, 5, 7, 255), width=2)
    d.line([7, 7, w - 8, 7], fill=(0, 0, 0, 220), width=2)
    d.line([7, 7, 7, h - 8], fill=(0, 0, 0, 220), width=2)
    d.line([7, h - 7, w - 8, h - 7], fill=(84, 96, 110, 150), width=1)
    if glow_col is not None:
        d.rectangle([3, 3, w - 4, h - 4], outline=glow_col, width=2)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def _new_icon():
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _save_icon(im: Image.Image, name: str, engraved: bool = False) -> None:
    if engraved:
        # Brushed etched pewter grade + subtle 2px dark engraved drop-shadow for machined socket feel
        arr = np.array(im, dtype=np.float32)
        h, w, _ = arr.shape
        alpha = arr[..., 3] / 255.0
        # Soft vertical top-to-bottom pewter metallic sheen on near-neutral pixels
        lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
        sat = np.max(arr[..., :3], axis=2) - np.min(arr[..., :3], axis=2)
        neutral = (sat < 35.0) & (lum > 145.0)
        grad = np.linspace(1.06, 0.78, h, dtype=np.float32)[:, None]
        rng = np.random.default_rng(hash(name) & 0xFFFF)
        brush = rng.normal(0.0, 5.0, size=(h, 1)).astype(np.float32)
        for ch, tint in enumerate((C_PEWTER[0], C_PEWTER[1], C_PEWTER[2])):
            toned = np.clip((arr[..., ch] * 0.35 + tint * 0.65) * grad + brush, 0, 255)
            arr[..., ch] = np.where(neutral, toned, arr[..., ch])
        # Build dark engraved drop shadow shifted (+3, +4) in 128x128 space
        shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sh_arr = np.zeros((h, w, 4), dtype=np.uint8)
        sh_arr[4:, 3:, 0:3] = (8, 10, 14)
        sh_arr[4:, 3:, 3] = (alpha[:-4, :-3] * 195.0).astype(np.uint8)
        shadow = Image.fromarray(sh_arr, mode="RGBA")
        # Thin dark etched top inner bevel highlight via shifting neutral alpha down-right
        fg = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
        comp = Image.alpha_composite(shadow, fg)
        comp.resize((48, 48), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, name), optimize=True)
        return
    im.resize((48, 48), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, name), optimize=True)


def _droplet(d: ImageDraw.ImageDraw, col, hi_col):
    pts = [(64, 14), (96, 62), (98, 86), (86, 108), (64, 114), (42, 108), (30, 86), (32, 62)]
    d.polygon(pts, fill=col, outline=(12, 14, 18, 255))
    d.ellipse([40, 62, 54, 88], fill=hi_col)


def build_all_icons() -> None:
    # 1. Resources
    im, d = _new_icon()
    _droplet(d, C_AMBER, (255, 224, 160, 220))
    _save_icon(im, "ico_diesel_common.png")

    im, d = _new_icon()
    _droplet(d, C_CYAN, (186, 246, 255, 230))
    _save_icon(im, "ico_diesel_additive.png")

    im, d = _new_icon()
    d.polygon([(18, 76), (52, 54), (110, 54), (82, 76)], fill=(198, 208, 220, 255), outline=C_PLATE_LO)
    d.polygon([(18, 76), (82, 76), (82, 98), (18, 98)], fill=(122, 134, 148, 255), outline=C_PLATE_LO)
    d.polygon([(82, 76), (110, 54), (110, 76), (82, 98)], fill=(86, 96, 108, 255), outline=C_PLATE_LO)
    d.polygon([(26, 48), (60, 28), (102, 28), (74, 48)], fill=(214, 224, 236, 255), outline=C_PLATE_LO)
    d.polygon([(26, 48), (74, 48), (74, 62), (26, 62)], fill=(138, 150, 164, 255), outline=C_PLATE_LO)
    _save_icon(im, "ico_steel.png")

    im, d = _new_icon()
    d.rectangle([50, 18, 78, 30], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    d.rectangle([54, 30, 74, 58], fill=(140, 205, 196, 190), outline=C_PLATE_LO, width=3)
    d.polygon([(54, 54), (74, 54), (106, 108), (22, 108)], fill=(102, 210, 188, 220), outline=C_PLATE_LO)
    d.polygon([(42, 78), (86, 78), (100, 104), (28, 104)], fill=(64, 228, 182, 255))
    d.ellipse([48, 86, 58, 96], fill=(220, 255, 240, 255))
    d.ellipse([70, 92, 78, 100], fill=(220, 255, 240, 255))
    _save_icon(im, "ico_chemicals.png")

    im, d = _new_icon()
    for ang_deg in (-24, 0, 24):
        a = math.radians(ang_deg)
        dx, dy = math.sin(a) * 34, -math.cos(a) * 34
        d.line([64, 108, 64 + dx * 1.4, 108 + dy * 1.4], fill=C_BRASS, width=7)
        for t in (0.65, 0.95, 1.25):
            px, py = 64 + dx * t, 108 + dy * t
            d.ellipse([px - 10, py - 15, px + 10, py + 15], fill=(228, 186, 88, 255), outline=(92, 66, 22, 255), width=2)
    _save_icon(im, "ico_food.png")

    im, d = _new_icon()
    for ox in (32, 64, 96):
        d.polygon([(ox - 10, 56), (ox, 20), (ox + 10, 56)], fill=(208, 146, 72, 255), outline=C_PLATE_LO)
        d.rectangle([ox - 11, 56, ox + 11, 108], fill=C_BRASS, outline=C_PLATE_LO, width=3)
        d.rectangle([ox - 13, 102, ox + 13, 112], fill=(162, 128, 62, 255), outline=C_PLATE_LO, width=2)
    _save_icon(im, "ico_ammo.png")

    # 2. Workforce classes
    im, d = _new_icon()
    d.pieslice([20, 26, 108, 112], 180, 360, fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.rectangle([14, 68, 114, 82], fill=(196, 124, 38, 255), outline=C_PLATE_LO, width=3)
    d.rectangle([58, 24, 70, 72], fill=(255, 204, 112, 255))
    d.pieslice([40, 82, 88, 118], 180, 360, fill=(142, 118, 98, 255))
    _save_icon(im, "ico_worker.png")

    im, d = _new_icon()
    d.line([28, 102, 92, 38], fill=C_CYAN, width=18)
    d.ellipse([76, 18, 114, 56], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    d.polygon([(88, 20), (116, 20), (104, 42)], fill=(0, 0, 0, 0))
    d.ellipse([18, 84, 50, 116], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    d.ellipse([28, 94, 40, 106], fill=C_CYAN)
    _save_icon(im, "ico_engineer.png")

    im, d = _new_icon()
    d.pieslice([22, 20, 106, 98], 180, 360, fill=(116, 82, 54, 255), outline=C_PLATE_LO, width=4)
    d.rounded_rectangle([18, 60, 110, 98], radius=12, fill=(76, 54, 38, 255), outline=C_PLATE_LO, width=4)
    d.ellipse([24, 62, 62, 98], fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.ellipse([66, 62, 104, 98], fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.ellipse([32, 70, 54, 90], fill=(42, 72, 92, 255))
    d.ellipse([74, 70, 96, 90], fill=(42, 72, 92, 255))
    _save_icon(im, "ico_driver.png")

    im, d = _new_icon()
    d.pieslice([18, 24, 110, 114], 180, 360, fill=(98, 122, 92, 255), outline=C_PLATE_LO, width=4)
    d.rounded_rectangle([12, 66, 116, 84], radius=6, fill=(72, 92, 68, 255), outline=C_PLATE_LO, width=3)
    d.polygon([(46, 56), (64, 38), (82, 56), (82, 64), (64, 46), (46, 64)], fill=C_AMBER)
    _save_icon(im, "ico_soldier.png")

    # 3. Clean Monochrome Weather Forecast Icons (matching 07-hud-mockup.jpg, ZERO lightning!)
    im, d = _new_icon()
    d.ellipse([22, 26, 76, 72], fill=C_SNOW)
    d.ellipse([48, 18, 104, 72], fill=C_SNOW)
    d.rectangle([38, 46, 90, 72], fill=C_SNOW)
    for sx, sy in [(38, 90), (64, 102), (90, 88), (52, 110), (78, 112)]:
        d.ellipse([sx - 5, sy - 5, sx + 5, sy + 5], fill=C_STEEL_ICON)
    _save_icon(im, "ico_wx_snow.png")

    im, d = _new_icon()
    for y, l in [(40, 96), (66, 108), (92, 84)]:
        d.line([16, y, l, y], fill=C_SNOW, width=9)
        d.arc([l - 18, y - 22, l + 16, y + 6], 200, 90, fill=C_STEEL_ICON, width=7)
    _save_icon(im, "ico_wx_wind.png")

    im, d = _new_icon()
    cx, cy = 64, 64
    for i in range(6):
        a = math.radians(i * 60)
        ex, ey = cx + math.cos(a) * 46, cy + math.sin(a) * 46
        d.line([cx, cy, ex, ey], fill=C_SNOW, width=8)
        for t in (0.55, 0.78):
            bx, by = cx + math.cos(a) * 46 * t, cy + math.sin(a) * 46 * t
            for s in (-1, 1):
                pa = a + s * 0.7
                d.line([bx, by, bx + math.cos(pa) * 16, by + math.sin(pa) * 16], fill=C_STEEL_ICON, width=6)
    d.ellipse([54, 54, 74, 74], fill=C_SNOW)
    _save_icon(im, "ico_wx_blizzard.png")

    im, d = _new_icon()
    d.ellipse([18, 22, 110, 106], fill=(54, 62, 74, 210), outline=C_SNOW, width=5)
    for r in (16, 28, 40):
        d.arc([64 - r, 64 - r, 64 + r, 64 + r], 20, 290, fill=C_SNOW, width=6)
    _save_icon(im, "ico_wx_whiteout.png")

    # 4. Alerts (engine block, combat explosion, fuel pump — NO lightning!)
    im, d = _new_icon()
    d.rounded_rectangle([24, 42, 104, 98], radius=8, fill=C_RED, outline=C_PLATE_LO, width=4)
    d.rectangle([42, 26, 86, 42], fill=C_RED, outline=C_PLATE_LO, width=4)
    d.rectangle([12, 56, 24, 84], fill=C_AMBER, outline=C_PLATE_LO, width=3)
    d.rectangle([104, 56, 116, 84], fill=C_AMBER, outline=C_PLATE_LO, width=3)
    d.rectangle([58, 52, 70, 76], fill=C_SNOW)
    d.ellipse([58, 82, 70, 93], fill=C_SNOW)
    _save_icon(im, "ico_alert_coldcrank.png")

    im, d = _new_icon()
    pts = [(64 + math.cos((i / 16.0) * math.tau) * (52 if i % 2 == 0 else 24),
            64 + math.sin((i / 16.0) * math.tau) * (52 if i % 2 == 0 else 24)) for i in range(16)]
    d.polygon(pts, fill=C_RED, outline=C_AMBER)
    d.ellipse([48, 48, 80, 80], fill=C_AMBER)
    _save_icon(im, "ico_alert_raid.png")

    im, d = _new_icon()
    d.rounded_rectangle([28, 22, 84, 108], radius=6, fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.rectangle([38, 34, 74, 60], fill=(22, 28, 36, 255), outline=C_PLATE_LO, width=3)
    d.line([84, 46, 104, 46, 104, 92, 92, 98], fill=C_AMBER, width=8)
    d.rectangle([20, 102, 92, 114], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    _save_icon(im, "ico_alert_fuel.png")

    # 5. Monochrome Category Icons
    def mono(fn, draw_fn):
        im2, d2 = _new_icon()
        draw_fn(d2)
        _save_icon(im2, fn, engraved=True)

    mono("ico_cat_thermal.png", lambda dd: (
        dd.rectangle([34, 18, 52, 66], fill=C_SNOW),
        dd.rectangle([76, 18, 94, 66], fill=C_SNOW),
        dd.rounded_rectangle([22, 54, 106, 108], radius=8, fill=C_STEEL_ICON),
        dd.rectangle([48, 72, 80, 108], fill=C_BG_INSET),
    ))
    mono("ico_cat_base.png", lambda dd: (
        dd.rectangle([26, 28, 102, 108], fill=C_STEEL_ICON),
        dd.rectangle([38, 40, 56, 56], fill=C_BG_INSET),
        dd.rectangle([72, 40, 90, 56], fill=C_BG_INSET),
        dd.rectangle([38, 68, 56, 84], fill=C_BG_INSET),
        dd.rectangle([72, 68, 90, 84], fill=C_BG_INSET),
    ))
    mono("ico_cat_t2.png", lambda dd: (
        dd.rectangle([24, 24, 52, 108], fill=C_SNOW),
        dd.rectangle([72, 42, 102, 108], fill=C_STEEL_ICON),
        dd.line([38, 44, 88, 44], fill=C_SNOW, width=9),
        dd.rectangle([16, 100, 112, 112], fill=C_ICON_DIM),
    ))
    mono("ico_cat_military.png", lambda dd: (
        dd.polygon([(18, 88), (34, 48), (94, 48), (110, 88), (110, 104), (18, 104)], fill=C_STEEL_ICON),
        dd.rectangle([38, 62, 90, 74], fill=C_BG_INSET),
    ))
    mono("ico_cat_roads.png", lambda dd: (
        dd.polygon([(46, 18), (82, 18), (112, 110), (16, 110)], fill=C_STEEL_ICON),
        dd.line([64, 28, 64, 48], fill=C_BG_INSET, width=8),
        dd.line([64, 62, 64, 80], fill=C_BG_INSET, width=8),
        dd.line([64, 92, 64, 108], fill=C_BG_INSET, width=8),
    ))

    # 6. All 28 Individual Monochrome Building & Road Silhouette Icons (ico_bld_<kind>.png)
    # Thermal (21, 3, 22, 23, 24, 1)
    mono("ico_bld_21.png", lambda dd: (  # Oil Well derrick
        dd.line([34, 108, 64, 18], fill=C_SNOW, width=8),
        dd.line([94, 108, 64, 18], fill=C_SNOW, width=8),
        dd.line([42, 74, 86, 74], fill=C_STEEL_ICON, width=6),
        dd.line([50, 48, 78, 48], fill=C_STEEL_ICON, width=6),
        dd.rectangle([22, 102, 106, 112], fill=C_SNOW),
    ))
    mono("ico_bld_3.png", lambda dd: (  # Refinery
        dd.rectangle([24, 22, 48, 108], fill=C_SNOW),
        dd.rectangle([58, 38, 82, 108], fill=C_STEEL_ICON),
        dd.rectangle([90, 62, 110, 108], fill=C_SNOW),
        dd.line([36, 52, 98, 52], fill=C_SNOW, width=7),
        dd.rectangle([16, 102, 114, 112], fill=C_ICON_DIM),
    ))
    mono("ico_bld_22.png", lambda dd: (  # Pipe trestle
        dd.rectangle([12, 42, 116, 62], fill=C_SNOW),
        dd.rectangle([22, 34, 34, 70], fill=C_STEEL_ICON),
        dd.rectangle([94, 34, 106, 70], fill=C_STEEL_ICON),
        dd.line([64, 62, 46, 110], fill=C_ICON_DIM, width=7),
        dd.line([64, 62, 82, 110], fill=C_ICON_DIM, width=7),
    ))
    mono("ico_bld_23.png", lambda dd: (  # Valve wheel
        dd.rectangle([12, 66, 116, 86], fill=C_STEEL_ICON),
        dd.rectangle([58, 36, 70, 68], fill=C_SNOW),
        dd.ellipse([36, 14, 92, 48], outline=C_SNOW, width=9),
        dd.line([38, 31, 90, 31], fill=C_SNOW, width=6),
    ))
    mono("ico_bld_24.png", lambda dd: (  # Reserve Tank
        dd.rounded_rectangle([24, 32, 104, 106], radius=18, fill=C_STEEL_ICON),
        dd.line([24, 58, 104, 58], fill=C_BG_INSET, width=6),
        dd.line([24, 82, 104, 82], fill=C_BG_INSET, width=6),
        dd.rectangle([52, 20, 76, 36], fill=C_SNOW),
    ))
    mono("ico_bld_1.png", lambda dd: (  # Boiler
        dd.rectangle([30, 14, 52, 62], fill=C_SNOW),
        dd.rectangle([76, 14, 98, 62], fill=C_SNOW),
        dd.rounded_rectangle([20, 52, 108, 110], radius=10, fill=C_STEEL_ICON),
        dd.pieslice([44, 72, 84, 112], 180, 360, fill=C_AMBER),
    ))

    # Base (2, 4, 25, 26, 27)
    mono("ico_bld_2.png", lambda dd: (  # Housing 4-story block
        dd.rectangle([24, 20, 104, 110], fill=C_STEEL_ICON),
        dd.rectangle([18, 18, 110, 28], fill=C_SNOW),
        *[dd.rectangle([x, y, x + 16, y + 14], fill=C_AMBER if (x + y) % 3 == 0 else C_BG_INSET)
          for x in (34, 56, 78) for y in (36, 58, 80)],
    ))
    mono("ico_bld_4.png", lambda dd: (  # Greenhouse dome
        dd.pieslice([16, 26, 112, 122], 180, 360, fill=C_STEEL_ICON, outline=C_SNOW, width=5),
        dd.line([64, 26, 64, 74], fill=C_SNOW, width=5),
        dd.arc([36, 26, 92, 122], 180, 360, fill=C_SNOW, width=4),
        dd.rectangle([14, 74, 114, 108], fill=C_ICON_DIM),
        dd.rectangle([28, 84, 100, 96], fill=C_SNOW),
    ))
    mono("ico_bld_25.png", lambda dd: (  # Canteen
        dd.rectangle([20, 54, 108, 108], fill=C_STEEL_ICON),
        dd.polygon([(12, 56), (64, 26), (116, 56)], fill=C_SNOW),
        dd.rectangle([48, 72, 80, 108], fill=C_BG_INSET),
        dd.rectangle([82, 22, 96, 48], fill=C_SNOW),
    ))
    mono("ico_bld_26.png", lambda dd: (  # Steel Foundry
        dd.rectangle([82, 14, 102, 68], fill=C_SNOW),
        dd.polygon([(16, 108), (16, 56), (44, 38), (44, 56), (72, 38), (72, 56), (112, 56), (112, 108)], fill=C_STEEL_ICON),
        dd.rectangle([46, 76, 82, 108], fill=C_AMBER),
    ))
    mono("ico_bld_27.png", lambda dd: (  # Snowplow Garage
        dd.rectangle([18, 42, 110, 108], fill=C_STEEL_ICON),
        dd.rectangle([14, 34, 114, 46], fill=C_SNOW),
        dd.rectangle([32, 60, 96, 108], fill=C_BG_INSET),
        dd.line([36, 72, 92, 72], fill=C_ICON_DIM, width=5),
        dd.line([36, 86, 92, 86], fill=C_ICON_DIM, width=5),
    ))

    # Tier 2 (28, 29, 31, 5, 6, 32, 33)
    mono("ico_bld_28.png", lambda dd: (  # Chemical Plant
        dd.ellipse([18, 36, 62, 80], fill=C_STEEL_ICON),
        dd.ellipse([66, 36, 110, 80], fill=C_SNOW),
        dd.rectangle([28, 70, 52, 108], fill=C_ICON_DIM),
        dd.rectangle([76, 70, 100, 108], fill=C_ICON_DIM),
        dd.line([40, 26, 88, 26], fill=C_SNOW, width=7),
    ))
    mono("ico_bld_29.png", lambda dd: (  # Additive Refinery (cyan hint)
        dd.rectangle([22, 18, 46, 108], fill=C_SNOW),
        dd.rectangle([58, 32, 82, 108], fill=C_CYAN),
        dd.rectangle([92, 52, 112, 108], fill=C_STEEL_ICON),
        dd.line([34, 48, 102, 48], fill=C_SNOW, width=7),
    ))
    mono("ico_bld_31.png", lambda dd: (  # Heated Pipe (amber stripe)
        dd.rectangle([12, 40, 116, 64], fill=C_SNOW),
        dd.rectangle([12, 52, 116, 60], fill=C_AMBER),
        dd.line([64, 64, 46, 110], fill=C_ICON_DIM, width=7),
        dd.line([64, 64, 82, 110], fill=C_ICON_DIM, width=7),
    ))
    mono("ico_bld_5.png", lambda dd: (  # Hospital — ZERO RED CROSS! Uses amber crescent/shield
        dd.rectangle([22, 30, 106, 108], fill=C_STEEL_ICON),
        dd.rectangle([16, 22, 112, 34], fill=C_SNOW),
        dd.ellipse([44, 46, 84, 86], fill=C_AMBER),
        dd.ellipse([56, 46, 94, 86], fill=C_STEEL_ICON),
    ))
    mono("ico_bld_6.png", lambda dd: (  # Radar tower
        dd.line([44, 110, 64, 52], fill=C_SNOW, width=7),
        dd.line([84, 110, 64, 52], fill=C_SNOW, width=7),
        dd.arc([24, 16, 104, 84], 190, 350, fill=C_SNOW, width=10),
        dd.line([64, 48, 92, 24], fill=C_CYAN, width=6),
    ))
    mono("ico_bld_32.png", lambda dd: (  # Tech School (book/gear gable)
        dd.rectangle([20, 44, 108, 108], fill=C_STEEL_ICON),
        dd.polygon([(12, 48), (64, 18), (116, 48)], fill=C_SNOW),
        dd.ellipse([48, 58, 80, 90], outline=C_BG_INSET, width=8),
    ))
    mono("ico_bld_33.png", lambda dd: (  # Driving Center (chevron track gate)
        dd.rectangle([18, 42, 110, 108], fill=C_STEEL_ICON),
        dd.ellipse([42, 54, 86, 98], outline=C_BG_INSET, width=8),
        dd.line([64, 54, 64, 98], fill=C_BG_INSET, width=6),
    ))

    # Military & Rail (34, 35, 36, 37, 7, 44, 43)
    mono("ico_bld_34.png", lambda dd: (  # Barracks
        dd.rectangle([16, 44, 112, 108], fill=C_STEEL_ICON),
        dd.rectangle([22, 22, 46, 52], fill=C_SNOW),
        dd.rectangle([52, 68, 76, 108], fill=C_BG_INSET),
        dd.rectangle([82, 58, 100, 74], fill=C_BG_INSET),
    ))
    mono("ico_bld_35.png", lambda dd: (  # Militia Armory (shield)
        dd.polygon([(64, 16), (104, 30), (96, 80), (64, 112), (32, 80), (24, 30)], fill=C_STEEL_ICON, outline=C_SNOW, width=4),
        dd.polygon([(64, 38), (82, 64), (64, 90), (46, 64)], fill=C_BG_INSET),
    ))
    mono("ico_bld_36.png", lambda dd: (  # Ammo Factory
        dd.polygon([(14, 108), (14, 54), (48, 34), (48, 54), (82, 34), (82, 54), (114, 54), (114, 108)], fill=C_STEEL_ICON),
        dd.rectangle([42, 72, 54, 104], fill=C_SNOW),
        dd.rectangle([60, 68, 72, 104], fill=C_SNOW),
        dd.rectangle([78, 72, 90, 104], fill=C_SNOW),
    ))
    mono("ico_bld_37.png", lambda dd: (  # Dual Factory (twin smokestacks + cog)
        dd.rectangle([22, 14, 42, 60], fill=C_SNOW),
        dd.rectangle([86, 14, 106, 60], fill=C_SNOW),
        dd.rectangle([16, 52, 112, 108], fill=C_STEEL_ICON),
        dd.rectangle([34, 72, 56, 108], fill=C_AMBER),
        dd.rectangle([72, 72, 94, 108], fill=C_AMBER),
    ))
    mono("ico_bld_7.png", lambda dd: (  # Bunker pillbox
        dd.polygon([(14, 96), (32, 48), (96, 48), (114, 96), (114, 108), (14, 108)], fill=C_STEEL_ICON),
        dd.rectangle([34, 64, 94, 76], fill=C_BG_INSET),
    ))
    mono("ico_bld_44.png", lambda dd: (  # Rail track
        dd.line([40, 14, 24, 114], fill=C_SNOW, width=9),
        dd.line([88, 14, 104, 114], fill=C_SNOW, width=9),
        for_y := [26, 48, 70, 94],
        [dd.line([20, y, 108, y], fill=C_ICON_DIM, width=7) for y in for_y],
    ))
    mono("ico_bld_43.png", lambda dd: (  # Train station arch
        dd.rectangle([16, 34, 112, 108], fill=C_STEEL_ICON),
        dd.pieslice([34, 54, 94, 114], 180, 360, fill=C_BG_INSET),
        dd.rectangle([34, 84, 94, 108], fill=C_BG_INSET),
        dd.polygon([(10, 36), (64, 16), (118, 36)], fill=C_SNOW),
    ))

    # Roads (101, 102, 103)
    mono("ico_bld_101.png", lambda dd: (  # Compact snow track
        dd.line([40, 18, 32, 110], fill=C_ICON_DIM, width=10),
        dd.line([88, 18, 96, 110], fill=C_ICON_DIM, width=10),
    ))
    mono("ico_bld_102.png", lambda dd: (  # Concrete plowed avenue
        dd.polygon([(46, 16), (82, 16), (112, 110), (16, 110)], fill=C_STEEL_ICON),
        dd.line([64, 26, 64, 48], fill=C_BG_INSET, width=8),
        dd.line([64, 62, 64, 82], fill=C_BG_INSET, width=8),
        dd.line([64, 92, 64, 108], fill=C_BG_INSET, width=8),
    ))
    mono("ico_bld_103.png", lambda dd: (  # Heated road (amber curbs)
        dd.polygon([(46, 16), (82, 16), (112, 110), (16, 110)], fill=C_STEEL_ICON),
        dd.line([44, 16, 16, 110], fill=C_AMBER, width=9),
        dd.line([84, 16, 112, 110], fill=C_AMBER, width=9),
    ))


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    make_panel_9slice("panel_metal_9slice.png", 128, 128, C_BG_DARK, (118, 130, 144, 255), accent_col=None, rivets=True, bevel=6)
    make_panel_9slice("panel_metal_amber.png", 128, 128, C_BG_DARK, C_AMBER_DIM, accent_col=C_AMBER, rivets=True, bevel=6)
    make_panel_9slice("panel_inset_9slice.png", 80, 80, C_BG_INSET, (74, 84, 98, 255), accent_col=None, rivets=False, bevel=3)
    make_trapezoid_panel("panel_title_tab.png", 180, 28, top_inset=12, bot_inset=2, bg_col=(28, 34, 41, 250), border_col=(128, 140, 154, 255), accent_col=None, rivets=True)
    make_trapezoid_panel("panel_dock_trapezoid.png", 620, 68, top_inset=24, bot_inset=2, bg_col=(20, 25, 31, 248), border_col=(118, 130, 144, 255), accent_col=None, rivets=True)
    make_trapezoid_panel("panel_weather_tray.png", 268, 38, top_inset=2, bot_inset=14, bg_col=(14, 18, 23, 248), border_col=(96, 108, 122, 255), accent_col=None, rivets=False, divider_count=4)
    make_panel_9slice("btn_metal_normal.png", 64, 48, (38, 46, 56, 255), (104, 116, 130, 255), accent_col=None, rivets=False, bevel=3)
    make_panel_9slice("btn_metal_hover.png", 64, 48, (54, 66, 80, 255), C_CYAN_DIM, accent_col=C_CYAN, rivets=False, bevel=3)
    make_panel_9slice("btn_metal_active.png", 64, 48, (76, 54, 28, 255), C_AMBER, accent_col=C_AMBER, rivets=False, bevel=3)
    make_socket_9slice("btn_socket_normal.png", 56, 56, (22, 27, 33, 255), (96, 108, 122, 255), glow_col=None)
    make_socket_9slice("btn_socket_hover.png", 56, 56, (30, 44, 54, 255), C_CYAN, glow_col=C_CYAN_DIM)
    make_socket_9slice("btn_socket_active.png", 56, 56, (62, 42, 18, 255), C_AMBER, glow_col=C_AMBER)
    make_badge("alert_badge_red.png", (245, 92, 68, 255), (138, 22, 14, 255), glow_col=(255, 110, 62))
    make_badge("alert_badge_amber.png", (252, 182, 72, 255), (118, 66, 16, 255), glow_col=(255, 188, 64))
    build_all_icons()
    count = len([f for f in os.listdir(OUT_DIR) if f.endswith(".png")])
    print(f"UI_PACK_DONE count={count} out={OUT_DIR}")


if __name__ == "__main__":
    main()
