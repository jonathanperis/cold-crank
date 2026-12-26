#!/usr/bin/env python3
"""Pack HUD icons (ico_*.png and alert_badge_*.png) into a single lossless atlas."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image


def next_pow2(n: int) -> int:
    v = 1
    while v < n:
        v <<= 1
    return v


def pack_shelf(items: list[tuple[str, Image.Image]], pad: int, max_width: int) -> tuple[int, int, dict[str, list[int]]]:
    x = pad
    y = pad
    row_h = 0
    used_w = 0
    placements: dict[str, list[int]] = {}
    for name, img in items:
        w, h = img.size
        if x + w + pad > max_width and x > pad:
            x = pad
            y += row_h + pad
            row_h = 0
        placements[name] = [x, y, w, h]
        x += w + pad
        row_h = max(row_h, h)
        used_w = max(used_w, x)
    total_h = y + row_h + pad
    return next_pow2(max(used_w, 64)), next_pow2(max(total_h, 64)), placements


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 2D HUD icon atlas PNG + JSON metadata.")
    parser.add_argument("--ui-dir", required=True, help="Directory holding UI PNGs.")
    parser.add_argument("--out-atlas", required=True, help="Output atlas PNG path.")
    parser.add_argument("--out-json", required=True, help="Output atlas region JSON path.")
    parser.add_argument("--pad", type=int, default=2, help="Padding between sprites in pixels.")
    args = parser.parse_args()

    ui_dir = Path(args.ui_dir)
    if not ui_dir.is_dir():
        print(f"ERROR: ui-dir not found: {ui_dir}", file=sys.stderr)
        return 1

    files = sorted(
        [
            p for p in ui_dir.glob("*.png")
            if p.name.startswith("ico_") or p.name.startswith("alert_badge_")
        ],
        key=lambda p: p.name,
    )
    if not files:
        print("ERROR: no matching ico_*.png / alert_badge_*.png files found", file=sys.stderr)
        return 1

    loaded: list[tuple[str, Image.Image]] = []
    for p in files:
        loaded.append((p.name, Image.open(p).convert("RGBA")))
    # Sort tallest first for compact shelf packing.
    loaded.sort(key=lambda item: (-item[1].size[1], -item[1].size[0], item[0]))

    best = None
    for cand_w in (512, 1024, 2048):
        aw, ah, placements = pack_shelf(loaded, args.pad, cand_w)
        if aw <= 2048 and ah <= 2048:
            area = aw * ah
            if best is None or area < best[0]:
                best = (area, aw, ah, placements)
    if best is None:
        print("ERROR: icons do not fit inside 2048x2048 atlas", file=sys.stderr)
        return 1

    _, aw, ah, placements = best
    atlas = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
    for name, img in loaded:
        px, py, _pw, _ph = placements[name]
        atlas.paste(img, (px, py))

    out_atlas = Path(args.out_atlas)
    out_atlas.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(out_atlas, format="PNG", optimize=True)

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(dict(sorted(placements.items())), indent=2) + "\n", encoding="utf-8")

    print(f"HUD_ATLAS_OK icons={len(loaded)} size={aw}x{ah} out={out_atlas}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
