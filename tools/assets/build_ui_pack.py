#!/usr/bin/env python3
"""Procedural 1940s Brutalist Riveted UI Pack & Custom Icon Suite for Cold Crank (Phase B).

Matches docs/concepts/07-hud-mockup.jpg:
  - Dark oiled gunmetal riveted 9-slice panel & metallic button plates
  - Crisp 64x64 beveled industrial icons for:
      * Resources (diesel common/additive, steel, chemicals, food, ammo)
      * Workforce (worker, engineer, driver, soldier)
      * Weather forecast (snow, wind, blizzard, whiteout)
      * Alerts (cold crank engine stall, combat/raid, low fuel pump)
      * Build categories (thermal, base/ind, t2, military, roads)
  - STRICT LEGAL/ART INVARIANTS:
      * NO Red Cross anywhere
      * NO electrical lightning bolts / poles / wires
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "ui")

C_BG_DARK = (21, 25, 30, 242)
C_BG_INSET = (13, 16, 20, 248)
C_PLATE = (42, 48, 56, 255)
C_PLATE_HI = (78, 86, 98, 255)
C_PLATE_LO = (16, 19, 23, 255)
C_AMBER = (242, 159, 61, 255)
C_AMBER_DIM = (156, 96, 32, 255)
C_CYAN = (63, 209, 232, 255)
C_CYAN_DIM = (26, 108, 128, 255)
C_RED = (217, 56, 41, 255)
C_RED_DARK = (118, 24, 18, 255)
C_STEEL_ICON = (182, 194, 208, 255)
C_BRASS = (212, 174, 96, 255)
C_SNOW = (224, 234, 244, 255)
C_RIVET_HI = (112, 122, 134, 255)
C_RIVET_SH = (12, 14, 18, 255)


def _add_brushed_noise(im: Image.Image, strength: int = 8, seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.array(im, dtype=np.int16)
    h, w, _ = arr.shape
    streak = rng.integers(-strength, strength + 1, size=(h, 1, 1))
    grain = rng.integers(-strength // 2, strength // 2 + 1, size=(h, w, 1))
    arr[..., :3] = np.clip(arr[..., :3] + streak + grain, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def _draw_rivet(draw: ImageDraw.ImageDraw, x: int, y: int, r: int = 3) -> None:
    draw.ellipse([x - r, y - r + 1, x + r, y + r + 1], fill=C_RIVET_SH)
    draw.ellipse([x - r, y - r, x + r, y + r], fill=C_PLATE_HI)
    draw.ellipse([x - max(1, r - 2), y - max(1, r - 2), x, y], fill=C_SNOW)


def make_panel_9slice(name: str, w: int, h: int, bg_col, border_col, accent_col=None, rivets: bool = True) -> None:
    im = Image.new("RGBA", (w, h), bg_col)
    im = _add_brushed_noise(im, strength=7, seed=hash(name) & 0xFFFF)
    d = ImageDraw.Draw(im)
    # Outer metallic bevel frame
    d.rectangle([0, 0, w - 1, h - 1], outline=C_PLATE_LO, width=2)
    d.rectangle([2, 2, w - 3, h - 3], outline=border_col, width=2)
    d.line([3, 3, w - 4, 3], fill=C_PLATE_HI, width=1)
    d.line([3, 3, 3, h - 4], fill=C_PLATE_HI, width=1)
    d.line([3, h - 4, w - 4, h - 4], fill=C_PLATE_LO, width=1)
    d.line([w - 4, 3, w - 4, h - 4], fill=C_PLATE_LO, width=1)
    if accent_col is not None:
        d.line([8, 4, w - 9, 4], fill=accent_col, width=2)
    if rivets:
        for rx, ry in [(10, 10), (w - 11, 10), (10, h - 11), (w - 11, h - 11)]:
            _draw_rivet(d, rx, ry, r=3)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def make_badge(name: str, border_col, bg_col) -> None:
    s = 64
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Chamfered octagonal steel plate
    c = 10
    pts = [(c, 2), (s - c, 2), (s - 2, c), (s - 2, s - c), (s - c, s - 2), (c, s - 2), (2, s - c), (2, c)]
    d.polygon(pts, fill=bg_col, outline=border_col)
    pts2 = [(c + 2, 5), (s - c - 2, 5), (s - 5, c + 2), (s - 5, s - c - 2), (s - c - 2, s - 5), (c + 2, s - 5), (5, s - c - 2), (5, c + 2)]
    d.line(pts2 + [pts2[0]], fill=border_col, width=3)
    for rx, ry in [(14, 14), (s - 14, 14), (14, s - 14), (s - 14, s - 14)]:
        _draw_rivet(d, rx, ry, r=2)
    im.save(os.path.join(OUT_DIR, name), optimize=True)


def _new_icon():
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _save_icon(im: Image.Image, name: str) -> None:
    small = im.resize((48, 48), Image.Resampling.LANCZOS)
    small.save(os.path.join(OUT_DIR, name), optimize=True)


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
    # Heavy steel I-beam ingot stack
    d.polygon([(18, 76), (52, 54), (110, 54), (82, 76)], fill=(198, 208, 220, 255), outline=C_PLATE_LO)
    d.polygon([(18, 76), (82, 76), (82, 98), (18, 98)], fill=(122, 134, 148, 255), outline=C_PLATE_LO)
    d.polygon([(82, 76), (110, 54), (110, 76), (82, 98)], fill=(86, 96, 108, 255), outline=C_PLATE_LO)
    d.polygon([(26, 48), (60, 28), (102, 28), (74, 48)], fill=(214, 224, 236, 255), outline=C_PLATE_LO)
    d.polygon([(26, 48), (74, 48), (74, 62), (26, 62)], fill=(138, 150, 164, 255), outline=C_PLATE_LO)
    _save_icon(im, "ico_steel.png")

    im, d = _new_icon()
    # Industrial glass chemical flask
    d.rectangle([50, 18, 78, 30], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    d.rectangle([54, 30, 74, 58], fill=(140, 205, 196, 190), outline=C_PLATE_LO, width=3)
    d.polygon([(54, 54), (74, 54), (106, 108), (22, 108)], fill=(102, 210, 188, 220), outline=C_PLATE_LO)
    d.polygon([(42, 78), (86, 78), (100, 104), (28, 104)], fill=(64, 228, 182, 255))
    d.ellipse([48, 86, 58, 96], fill=(220, 255, 240, 255))
    d.ellipse([70, 92, 78, 100], fill=(220, 255, 240, 255))
    _save_icon(im, "ico_chemicals.png")

    im, d = _new_icon()
    # Wheat / Greenhouse ration sheaf
    for ang_deg, cx in [(-24, 44), (0, 64), (24, 84)]:
        a = math.radians(ang_deg)
        dx, dy = math.sin(a) * 34, -math.cos(a) * 34
        d.line([64, 108, 64 + dx * 1.4, 108 + dy * 1.4], fill=C_BRASS, width=7)
        for t in (0.65, 0.95, 1.25):
            px, py = 64 + dx * t, 108 + dy * t
            d.ellipse([px - 10, py - 15, px + 10, py + 15], fill=(228, 186, 88, 255), outline=(92, 66, 22, 255), width=2)
    _save_icon(im, "ico_food.png")

    im, d = _new_icon()
    # Three upright brass artillery/rifle cartridges
    for ox in (32, 64, 96):
        d.polygon([(ox - 10, 56), (ox, 20), (ox + 10, 56)], fill=(208, 146, 72, 255), outline=C_PLATE_LO)
        d.rectangle([ox - 11, 56, ox + 11, 108], fill=C_BRASS, outline=C_PLATE_LO, width=3)
        d.rectangle([ox - 13, 102, ox + 13, 112], fill=(162, 128, 62, 255), outline=C_PLATE_LO, width=2)
    _save_icon(im, "ico_ammo.png")

    # 2. Workforce classes
    im, d = _new_icon()  # Worker hardhat
    d.pieslice([20, 26, 108, 112], 180, 360, fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.rectangle([14, 68, 114, 82], fill=(196, 124, 38, 255), outline=C_PLATE_LO, width=3)
    d.rectangle([58, 24, 70, 72], fill=(255, 204, 112, 255))
    d.pieslice([40, 82, 88, 118], 180, 360, fill=(142, 118, 98, 255))
    _save_icon(im, "ico_worker.png")

    im, d = _new_icon()  # Engineer wrench & cyan gauge
    d.line([28, 102, 92, 38], fill=C_CYAN, width=18)
    d.ellipse([76, 18, 114, 56], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    d.polygon([(88, 20), (116, 20), (104, 42)], fill=(0, 0, 0, 0))
    d.ellipse([18, 84, 50, 116], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    d.ellipse([28, 94, 40, 106], fill=C_CYAN)
    _save_icon(im, "ico_engineer.png")

    im, d = _new_icon()  # Driver frost goggles
    d.pieslice([22, 20, 106, 98], 180, 360, fill=(116, 82, 54, 255), outline=C_PLATE_LO, width=4)
    d.rounded_rectangle([18, 60, 110, 98], radius=12, fill=(76, 54, 38, 255), outline=C_PLATE_LO, width=4)
    d.ellipse([24, 62, 62, 98], fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.ellipse([66, 62, 104, 98], fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.ellipse([32, 70, 54, 90], fill=(42, 72, 92, 255))
    d.ellipse([74, 70, 96, 90], fill=(42, 72, 92, 255))
    _save_icon(im, "ico_driver.png")

    im, d = _new_icon()  # Soldier steel helmet
    d.pieslice([18, 24, 110, 114], 180, 360, fill=(98, 122, 92, 255), outline=C_PLATE_LO, width=4)
    d.rounded_rectangle([12, 66, 116, 84], radius=6, fill=(72, 92, 68, 255), outline=C_PLATE_LO, width=3)
    d.polygon([(46, 56), (64, 38), (82, 56), (82, 64), (64, 46), (46, 64)], fill=C_AMBER)
    _save_icon(im, "ico_soldier.png")

    # 3. Climate forecast icons (NO lightning!)
    im, d = _new_icon()  # Light snow
    d.ellipse([22, 28, 76, 72], fill=C_STEEL_ICON)
    d.ellipse([48, 18, 104, 72], fill=C_SNOW)
    d.rectangle([38, 46, 92, 72], fill=C_SNOW)
    for sx, sy in [(38, 90), (64, 100), (90, 88), (52, 110), (78, 112)]:
        d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=C_CYAN)
    _save_icon(im, "ico_wx_snow.png")

    im, d = _new_icon()  # Arctic wind gusts
    for y, l in [(40, 96), (66, 108), (92, 84)]:
        d.line([16, y, l, y], fill=C_CYAN, width=9)
        d.arc([l - 18, y - 22, l + 16, y + 6], 200, 90, fill=C_SNOW, width=7)
    _save_icon(im, "ico_wx_wind.png")

    im, d = _new_icon()  # Blizzard snowflake
    cx, cy = 64, 64
    for i in range(6):
        a = math.radians(i * 60)
        ex, ey = cx + math.cos(a) * 46, cy + math.sin(a) * 46
        d.line([cx, cy, ex, ey], fill=C_SNOW, width=8)
        for t in (0.55, 0.78):
            bx, by = cx + math.cos(a) * 46 * t, cy + math.sin(a) * 46 * t
            for s in (-1, 1):
                pa = a + s * 0.7
                d.line([bx, by, bx + math.cos(pa) * 16, by + math.sin(pa) * 16], fill=C_CYAN, width=6)
    d.ellipse([54, 54, 74, 74], fill=C_CYAN)
    _save_icon(im, "ico_wx_blizzard.png")

    im, d = _new_icon()  # Severe whiteout vortex
    d.ellipse([18, 22, 110, 106], fill=(58, 72, 92, 230), outline=C_CYAN, width=5)
    for r in (16, 28, 40):
        d.arc([64 - r, 64 - r, 64 + r, 64 + r], 20, 290, fill=C_SNOW, width=6)
    _save_icon(im, "ico_wx_whiteout.png")

    # 4. Alerts (engine block, combat explosion, fuel pump — NO lightning!)
    im, d = _new_icon()  # Cold Crank engine block stall
    d.rounded_rectangle([24, 42, 104, 98], radius=8, fill=C_RED, outline=C_PLATE_LO, width=4)
    d.rectangle([42, 26, 86, 42], fill=C_RED, outline=C_PLATE_LO, width=4)
    d.rectangle([12, 56, 24, 84], fill=C_AMBER, outline=C_PLATE_LO, width=3)
    d.rectangle([104, 56, 116, 84], fill=C_AMBER, outline=C_PLATE_LO, width=3)
    # Exclamation mark inside engine block (NO lightning bolt!)
    d.rectangle([58, 52, 70, 76], fill=C_SNOW)
    d.ellipse([58, 82, 70, 93], fill=C_SNOW)
    _save_icon(im, "ico_alert_coldcrank.png")

    im, d = _new_icon()  # Combat/Raid burst
    pts = []
    for i in range(16):
        a = (i / 16.0) * math.tau
        r = 52 if i % 2 == 0 else 24
        pts.append((64 + math.cos(a) * r, 64 + math.sin(a) * r))
    d.polygon(pts, fill=C_RED, outline=C_AMBER)
    d.ellipse([48, 48, 80, 80], fill=C_AMBER)
    _save_icon(im, "ico_alert_raid.png")

    im, d = _new_icon()  # Fuel pump warning
    d.rounded_rectangle([28, 22, 84, 108], radius=6, fill=C_AMBER, outline=C_PLATE_LO, width=4)
    d.rectangle([38, 34, 74, 60], fill=(22, 28, 36, 255), outline=C_PLATE_LO, width=3)
    d.line([84, 46, 104, 46, 104, 92, 92, 98], fill=C_AMBER, width=8)
    d.rectangle([20, 102, 92, 114], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3)
    _save_icon(im, "ico_alert_fuel.png")

    # 5. Build categories & core silhouettes
    def cat_icon(fn, draw_fn):
        im2, d2 = _new_icon()
        draw_fn(d2)
        _save_icon(im2, fn)

    cat_icon("ico_cat_thermal.png", lambda dd: (
        dd.rectangle([36, 18, 54, 66], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3),
        dd.rectangle([74, 18, 92, 66], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3),
        dd.rounded_rectangle([22, 54, 106, 110], radius=10, fill=(104, 116, 130, 255), outline=C_PLATE_LO, width=4),
        dd.rectangle([48, 72, 80, 104], fill=C_AMBER, outline=C_PLATE_LO, width=3),
    ))
    cat_icon("ico_cat_base.png", lambda dd: (
        dd.rectangle([26, 30, 102, 110], fill=(138, 150, 164, 255), outline=C_PLATE_LO, width=4),
        dd.rectangle([38, 42, 56, 58], fill=C_AMBER),
        dd.rectangle([72, 42, 90, 58], fill=(42, 54, 68, 255)),
        dd.rectangle([38, 70, 56, 86], fill=(42, 54, 68, 255)),
        dd.rectangle([72, 70, 90, 86], fill=C_AMBER),
    ))
    cat_icon("ico_cat_t2.png", lambda dd: (
        dd.rectangle([26, 26, 54, 110], fill=C_STEEL_ICON, outline=C_PLATE_LO, width=3),
        dd.rectangle([74, 42, 102, 110], fill=C_CYAN, outline=C_PLATE_LO, width=3),
        dd.line([40, 44, 88, 44], fill=C_AMBER, width=8),
        dd.rectangle([16, 100, 112, 112], fill=(92, 102, 114, 255)),
    ))
    cat_icon("ico_cat_military.png", lambda dd: (
        dd.polygon([(18, 86), (34, 46), (94, 46), (110, 86), (110, 104), (18, 104)], fill=(128, 138, 132, 255), outline=C_PLATE_LO),
        dd.rectangle([38, 58, 90, 74], fill=C_PLATE_LO),
        dd.rectangle([48, 62, 80, 70], fill=C_AMBER),
    ))
    cat_icon("ico_cat_roads.png", lambda dd: (
        dd.polygon([(46, 18), (82, 18), (112, 110), (16, 110)], fill=(104, 116, 128, 255), outline=C_PLATE_LO),
        dd.line([64, 28, 64, 46], fill=C_SNOW, width=7),
        dd.line([64, 60, 64, 78], fill=C_SNOW, width=7),
        dd.line([64, 90, 64, 106], fill=C_SNOW, width=7),
    ))


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    make_panel_9slice("panel_metal_9slice.png", 96, 96, C_BG_DARK, (96, 108, 122, 255), accent_col=None, rivets=True)
    make_panel_9slice("panel_metal_amber.png", 96, 96, C_BG_DARK, C_AMBER_DIM, accent_col=C_AMBER, rivets=True)
    make_panel_9slice("panel_inset_9slice.png", 64, 64, C_BG_INSET, (64, 74, 86, 255), accent_col=None, rivets=False)
    make_panel_9slice("btn_metal_normal.png", 64, 44, (44, 52, 62, 255), (92, 104, 118, 255), accent_col=None, rivets=False)
    make_panel_9slice("btn_metal_hover.png", 64, 44, (58, 68, 82, 255), C_CYAN_DIM, accent_col=C_CYAN, rivets=False)
    make_panel_9slice("btn_metal_active.png", 64, 44, (78, 56, 30, 255), C_AMBER, accent_col=C_AMBER, rivets=False)
    make_badge("alert_badge_red.png", C_RED, C_RED_DARK)
    make_badge("alert_badge_amber.png", C_AMBER, (68, 44, 18, 245))
    build_all_icons()
    count = len([f for f in os.listdir(OUT_DIR) if f.endswith(".png")])
    print(f"UI_PACK_DONE count={count} out={OUT_DIR}")


if __name__ == "__main__":
    main()
