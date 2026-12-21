#!/usr/bin/env python3
"""Cloud Multi-View Image-to-3D Generator for Cold Crank (fal.ai / Tripo3D / Meshy).

Reads clean 2x2 turnaround sheets from docs/concepts/assets/<stem>_turnaround.jpg,
splits & trims panel labels into 4 isolated views (front, side, back, hero), submits
multi-view PBR Image-to-3D jobs via REST (zero third-party pip deps!), and caches
raw downloaded .glb files in <out_dir>/<stem>_raw.glb.

Usage:
  FAL_KEY=... python3 tools/assets/generate_3d_cloud.py --out <raw_dir> [--provider fal|tripo|meshy] [--model rodin|trellis|tripo_fal] <stem1> [stem2 ...]
  # Or pass key files from T3 request_secret (values are NEVER printed or logged!):
  python3 tools/assets/generate_3d_cloud.py --fal-key-file /path/to/file --out <raw_dir> bld_expedition_core
"""

import argparse
import base64
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageChops, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
RAW_CONCEPTS_DIR = os.path.join(REPO_ROOT, "docs", "concepts", "raw")
CONCEPTS_DIR = os.path.join(REPO_ROOT, "docs", "concepts", "assets")


def _read_secret_file(path: str | None) -> str | None:
    if not path or not os.path.isfile(path):
        return None
    val = open(path, "r", encoding="utf-8").read().strip()
    return val or None


def _trim_panel_to_square(panel: Image.Image, canvas_size: int = 1024) -> Image.Image:
    """Removes outer divider bars & corner text labels (including anti-aliased halos), autocrops subject."""
    w, h = panel.size
    mx = int(w * 0.03)
    my = int(h * 0.06)
    crop = panel.crop((mx, my, w - mx, h - my)).convert("RGB")

    # Estimate studio background color from bottom-left, bottom-right, and top-right corners
    px = crop.load()
    cw, ch = crop.size
    bg_samples = [
        px[5, ch - 6],
        px[cw - 6, ch - 6],
        px[cw - 6, 5],
        px[cw // 2, 5],
    ]
    bg = tuple(int(sum(s[c] for s in bg_samples) / len(bg_samples)) for c in range(3))
    bg_img = Image.new("RGB", crop.size, bg)
    diff_gray = ImageChops.difference(crop, bg_img).convert("L")
    mask = diff_gray.point(lambda v: 255 if v > 18 else 0)

    # Remove isolated corner label glyphs (including soft gray/white AA halos) across all 4 corners
    # (42% x 22% each) without touching subject pixels connected past the inner boundary of the corner zone.
    zx = int(cw * 0.42)
    zy = int(ch * 0.22)
    label_diff = diff_gray.point(lambda v: 255 if v > 28 else 0)
    lpx = label_diff.load()
    erase_mask = Image.new("L", (cw, ch), 0)
    epx = erase_mask.load()
    max_comp_area = int(cw * ch * 0.022)
    corners = [
        (0, 0, zx, zy, "tl"),
        (cw - zx, 0, cw, zy, "tr"),
        (0, ch - zy, zx, ch, "bl"),
        (cw - zx, ch - zy, cw, ch, "br"),
    ]
    for x0, y0, x1, y1, tag in corners:
        zw, zh = x1 - x0, y1 - y0
        visited = bytearray(zw * zh)
        for sy in range(y0, y1):
            for sx in range(x0, x1):
                vi = (sy - y0) * zw + (sx - x0)
                if lpx[sx, sy] == 0 or visited[vi]:
                    continue
                comp = []
                touches_body = False
                stack = [(sx, sy)]
                visited[vi] = 1
                while stack:
                    cx, cy = stack.pop()
                    comp.append((cx, cy))
                    if (tag in ("tl", "bl") and cx == x1 - 1) or (tag in ("tr", "br") and cx == x0):
                        touches_body = True
                    if (tag in ("tl", "tr") and cy == y1 - 1) or (tag in ("bl", "br") and cy == y0):
                        touches_body = True
                    for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                        if x0 <= nx < x1 and y0 <= ny < y1:
                            nvi = (ny - y0) * zw + (nx - x0)
                            if not visited[nvi] and lpx[nx, ny] > 0:
                                visited[nvi] = 1
                                stack.append((nx, ny))
                if not touches_body and len(comp) < max_comp_area:
                    for cx, cy in comp:
                        epx[cx, cy] = 255

    # Dilate erased glyph mask by 3px radius to strip anti-aliased white/gray halos
    erase_dilated = erase_mask.filter(ImageFilter.MaxFilter(7))
    crop.paste(bg_img, (0, 0), erase_dilated)
    mask.paste(0, (0, 0), erase_dilated)

    bbox = mask.getbbox()
    if bbox is None:
        subject = crop
    else:
        pad_x = max(12, int((bbox[2] - bbox[0]) * 0.08))
        pad_y = max(12, int((bbox[3] - bbox[1]) * 0.08))
        x0 = max(0, bbox[0] - pad_x)
        y0 = max(0, bbox[1] - pad_y)
        x1 = min(cw, bbox[2] + pad_x)
        y1 = min(ch, bbox[3] + pad_y)
        subject = crop.crop((x0, y0, x1, y1))

    # Center subject inside square studio canvas (~86% max extent)
    out = Image.new("RGB", (canvas_size, canvas_size), bg)
    target = int(canvas_size * 0.86)
    sw, sh = subject.size
    scale = min(target / max(1, sw), target / max(1, sh))
    nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    resized = subject.resize((nw, nh), Image.Resampling.LANCZOS)
    out.paste(resized, ((canvas_size - nw) // 2, (canvas_size - nh) // 2))
    return out


def split_turnaround(sheet_path: str, out_prefix: str) -> dict[str, str]:
    im = Image.open(sheet_path).convert("RGB")
    w, h = im.size
    gray = im.convert("L")
    gpx = gray.load()

    row_means = [sum(gpx[x, y] for x in range(0, w, 2)) / max(1, (w + 1) // 2) for y in range(h)]
    top_bg = sorted(gpx[x, 2] for x in range(0, w, 4))[w // 8]

    # Detect optional full-width header banner rule inside y = 3%..14%
    y_top = 0
    best_rule = -1
    for y in range(int(h * 0.03), int(h * 0.14)):
        diff_frac = sum(1 for x in range(0, w, 2) if abs(gpx[x, y] - top_bg) > 10) / max(1, (w + 1) // 2)
        above = sum(row_means[max(0, y - 6):y]) / max(1, min(6, y))
        below = sum(row_means[y + 1:min(h, y + 7)]) / max(1, min(6, h - y - 1))
        is_dark_line = (row_means[y] < above - 12.0 and row_means[y] < below - 12.0)
        if diff_frac >= 0.65 or is_dark_line:
            best_rule = y
    if best_rule >= 0:
        y_top = min(int(h * 0.20), best_rule + 10)

    # Detect middle horizontal divider rule in y = 44%..58%
    y_mid = (y_top + h) // 2
    y_lo, y_hi = int(h * 0.44), int(h * 0.58)
    min_rm = min(range(y_lo, y_hi), key=lambda y: row_means[y])
    rm_nbr = 0.5 * (row_means[max(0, min_rm - 8)] + row_means[min(h - 1, min_rm + 8)])
    if row_means[min_rm] < rm_nbr - 10.0:
        y_mid = min_rm

    # Detect vertical divider rule in x = 45%..55%
    col_means = [sum(gpx[x, y] for y in range(y_top, h, 2)) / max(1, (h - y_top + 1) // 2) for x in range(w)]
    x_mid = w // 2
    x_lo, x_hi = int(w * 0.45), int(w * 0.55)
    min_cm = min(range(x_lo, x_hi), key=lambda x: col_means[x])
    cm_nbr = 0.5 * (col_means[max(0, min_cm - 8)] + col_means[min(w - 1, min_cm + 8)])
    if col_means[min_cm] < cm_nbr - 10.0:
        x_mid = min_cm

    panels = {
        "front": im.crop((0, y_top, max(1, x_mid - 4), max(y_top + 1, y_mid - 4))),
        "side": im.crop((min(w - 1, x_mid + 4), y_top, w, max(y_top + 1, y_mid - 4))),
        "back": im.crop((0, min(h - 1, y_mid + 4), max(1, x_mid - 4), h)),
        "hero": im.crop((min(w - 1, x_mid + 4), min(h - 1, y_mid + 4), w, h)),
    }
    paths = {}
    for view, p in panels.items():
        sq = _trim_panel_to_square(p, canvas_size=1024)
        fp = f"{out_prefix}_{view}.png"
        sq.save(fp, "PNG", optimize=True)
        paths[view] = fp
    return paths


def _img_data_uri(path: str) -> str:
    im = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=92, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _http_json(url: str, headers: dict, method: str = "GET", payload: dict | None = None, timeout: int = 120) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:800]
        raise RuntimeError(f"HTTP {e.code} {url}: {body}") from e


def _download_file(url: str, dst_path: str, timeout: int = 180):
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        blob = resp.read()
    tmp = dst_path + ".part"
    with open(tmp, "wb") as f:
        f.write(blob)
    os.replace(tmp, dst_path)


def _find_glb_url(obj) -> str | None:
    if isinstance(obj, dict):
        model_urls = obj.get("model_urls")
        if isinstance(model_urls, dict):
            g = model_urls.get("glb")
            if isinstance(g, dict) and isinstance(g.get("url"), str):
                return g["url"]
            if isinstance(g, str) and g.startswith("http"):
                return g
        for k in ("model_glb", "model_mesh", "pbr_model", "glb", "mesh", "base_model"):
            v = obj.get(k)
            if isinstance(v, dict) and isinstance(v.get("url"), str):
                return v["url"]
            if isinstance(v, str) and v.startswith("http") and ".glb" in v.lower():
                return v
        for v in obj.values():
            found = _find_glb_url(v)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_glb_url(item)
            if found:
                return found
    return None


def _run_fal_asset(stem: str, view_paths: dict[str, str], fal_key: str, model_kind: str, dst_glb: str):
    headers = {
        "Authorization": f"Key {fal_key}",
        "Content-Type": "application/json",
    }
    hero_uri = _img_data_uri(view_paths["hero"])
    front_uri = _img_data_uri(view_paths["front"])
    side_uri = _img_data_uri(view_paths["side"])
    back_uri = _img_data_uri(view_paths["back"])

    if model_kind == "trellis2":
        endpoint = "fal-ai/trellis-2"
        body = {
            "image_url": hero_uri,
            "texture_size": 1024,
        }
    elif model_kind == "hunyuan3":
        endpoint = "fal-ai/hunyuan3d-v3/image-to-3d"
        body = {
            "input_image_url": front_uri,
            "back_image_url": back_uri,
            "left_image_url": side_uri,
            "enable_pbr": True,
            "generate_type": "Normal",
        }
    elif model_kind == "rodin_v2":
        endpoint = "fal-ai/hyper3d/rodin/v2"
        body = {
            "prompt": f"Highly detailed weathered 1940s brutalist dieselpunk {stem.replace('_', ' ')} game asset, crisp architectural hard-surface edges, matte poured board-formed concrete, dark riveted oiled gunmetal steel, rust streaks, frost and snowdrifts.",
            "input_image_urls": [hero_uri, front_uri, side_uri, back_uri],
            "condition_mode": "concat",
            "geometry_file_format": "glb",
            "material": "PBR",
            "quality_mesh_option": "20K Triangle" if (stem.startswith("bld_") or stem.startswith("veh_")) else "8K Quad",
        }
    elif model_kind == "rodin":
        endpoint = "fal-ai/hyper3d/rodin"
        body = {
            "prompt": f"Highly detailed weathered brutalist dieselpunk 1940s {stem.replace('_', ' ')} game asset, crisp edges, realistic matte concrete and riveted oiled gunmetal steel PBR textures.",
            "input_image_urls": [hero_uri, front_uri, side_uri, back_uri],
            "condition_mode": "concat",
            "geometry_file_format": "glb",
            "material": "PBR",
            "quality": "medium",
            "tier": "Regular",
            "mesh_mode": "Raw",
        }
    elif model_kind == "tripo_h3":
        endpoint = "tripo3d/h3.1/multiview-to-3d"
        body = {
            "image_urls": [front_uri, side_uri, back_uri],
        }
    elif model_kind == "trellis":
        endpoint = "fal-ai/trellis/multi"
        body = {
            "image_urls": [front_uri, side_uri, back_uri],
            "ss_guidance_strength": 7.5,
            "ss_sampling_steps": 12,
            "slat_guidance_strength": 3.0,
            "texture_size": "1024",
            "remesh": True,
        }
    elif model_kind == "tripo_fal":
        endpoint = "tripo3d/tripo/v2.5/multiview-to-3d"
        body = {
            "front_image_url": front_uri,
            "left_image_url": side_uri,
            "back_image_url": back_uri,
            "texture": "standard",
            "pbr": True,
            "face_limit": 12000 if stem.startswith("bld_") else (6000 if stem.startswith("veh_") else 2000),
        }
    else:
        raise ValueError(f"Unknown fal model_kind: {model_kind}")

    submit_url = f"https://queue.fal.run/{endpoint}"
    sub = _http_json(submit_url, headers, method="POST", payload=body, timeout=90)
    status_url = sub.get("status_url")
    response_url = sub.get("response_url")
    if not status_url or not response_url:
        raise RuntimeError(f"Unexpected fal submit response for {stem}: {list(sub.keys())}")

    t0 = time.time()
    while time.time() - t0 < 480:
        st = _http_json(status_url, {"Authorization": f"Key {fal_key}"}, method="GET", timeout=60)
        state = st.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"fal job {state} for {stem}: {st}")
        time.sleep(4)
    else:
        raise RuntimeError(f"fal job timed out for {stem}")

    res = _http_json(response_url, {"Authorization": f"Key {fal_key}"}, method="GET", timeout=90)
    glb_url = _find_glb_url(res)
    if not glb_url:
        raise RuntimeError(f"No GLB URL in fal response for {stem}: {list(res.keys())}")
    _download_file(glb_url, dst_glb)
    kb = os.path.getsize(dst_glb) / 1024.0
    print(f"CLOUD_GLB_OK {stem:24s} provider=fal/{model_kind} size={kb:7.1f} KB elapsed={time.time()-t0:.1f}s")


def _run_tripo_direct(stem: str, view_paths: dict[str, str], tripo_key: str, dst_glb: str):
    headers = {"Authorization": f"Bearer {tripo_key}", "Content-Type": "application/json"}
    # Upload PNGs via multipart isn't needed if Tripo accepts file tokens — upload via /v2/openapi/upload
    tokens = {}
    for view in ("front", "side", "back"):
        boundary = f"----ColdCrank{int(time.time()*1000)}{view}"
        raw = open(view_paths[view], "rb").read()
        data = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{stem}_{view}.png\"\r\n"
            f"Content-Type: image/png\r\n\r\n"
        ).encode("utf-8") + raw + f"\r\n--{boundary}--\r\n".encode("utf-8")
        req = urllib.request.Request(
            "https://api.tripo3d.ai/v2/openapi/upload",
            data=data,
            headers={"Authorization": f"Bearer {tripo_key}", "Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            j = json.loads(resp.read().decode("utf-8"))
        tokens[view] = j["data"]["image_token"]

    body = {
        "type": "multiview_to_model",
        "model_version": "v2.5-20250123",
        "files": [
            {"type": "png", "file_token": tokens["front"]},
            {"type": "png", "file_token": tokens["side"]},
            {"type": "png", "file_token": tokens["back"]},
            {"type": "png", "file_token": tokens["side"]},
        ],
        "texture": True,
        "pbr": True,
    }
    sub = _http_json("https://api.tripo3d.ai/v2/openapi/task", headers, method="POST", payload=body, timeout=90)
    task_id = sub["data"]["task_id"]
    t0 = time.time()
    while time.time() - t0 < 480:
        st = _http_json(f"https://api.tripo3d.ai/v2/openapi/task/{task_id}", {"Authorization": f"Bearer {tripo_key}"}, timeout=60)
        status = st["data"]["status"]
        if status == "success":
            url = st["data"]["output"].get("pbr_model") or st["data"]["output"].get("model")
            _download_file(url, dst_glb)
            kb = os.path.getsize(dst_glb) / 1024.0
            print(f"CLOUD_GLB_OK {stem:24s} provider=tripo_direct size={kb:7.1f} KB elapsed={time.time()-t0:.1f}s")
            return
        if status in ("failed", "cancelled", "unknown"):
            raise RuntimeError(f"Tripo task {status} for {stem}: {st}")
        time.sleep(4)
    raise RuntimeError(f"Tripo task timed out for {stem}")


def _run_meshy_direct(stem: str, view_paths: dict[str, str], meshy_key: str, dst_glb: str):
    headers = {"Authorization": f"Bearer {meshy_key}", "Content-Type": "application/json"}
    body = {
        "image_urls": [
            _img_data_uri(view_paths["front"]),
            _img_data_uri(view_paths["side"]),
            _img_data_uri(view_paths["back"]),
        ],
        "ai_model": "meshy-5",
        "enable_pbr": True,
        "should_texture": True,
        "should_remesh": True,
        "target_polycount": 10000 if stem.startswith("bld_") else (5500 if stem.startswith("veh_") else 1700),
    }
    sub = _http_json("https://api.meshy.ai/openapi/v1/multi-image-to-3d", headers, method="POST", payload=body, timeout=90)
    task_id = sub["result"]
    t0 = time.time()
    while time.time() - t0 < 480:
        st = _http_json(f"https://api.meshy.ai/openapi/v1/multi-image-to-3d/{task_id}", {"Authorization": f"Bearer {meshy_key}"}, timeout=60)
        status = st.get("status", "")
        if status == "SUCCEEDED":
            url = st["model_urls"]["glb"]
            _download_file(url, dst_glb)
            kb = os.path.getsize(dst_glb) / 1024.0
            print(f"CLOUD_GLB_OK {stem:24s} provider=meshy_direct size={kb:7.1f} KB elapsed={time.time()-t0:.1f}s")
            return
        if status in ("FAILED", "CANCELED"):
            raise RuntimeError(f"Meshy task {status} for {stem}: {st}")
        time.sleep(5)
    raise RuntimeError(f"Meshy task timed out for {stem}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="Directory for cached raw .glb files and cropped views")
    ap.add_argument("--provider", default="auto", choices=["auto", "fal", "tripo", "meshy"])
    ap.add_argument("--model", default="rodin", choices=["rodin", "rodin_v2", "trellis2", "hunyuan3", "tripo_h3", "trellis", "tripo_fal"])
    ap.add_argument("--suffix", default="", help="Optional suffix inserted before _raw.glb for A/B caching")
    ap.add_argument("--fal-key-file")
    ap.add_argument("--tripo-key-file")
    ap.add_argument("--meshy-key-file")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--crop-only", action="store_true")
    ap.add_argument("stems", nargs="+")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    crops_dir = os.path.join(args.out, "_crops")
    os.makedirs(crops_dir, exist_ok=True)

    fal_key = _read_secret_file(args.fal_key_file) or os.environ.get("FAL_KEY") or os.environ.get("FAL_API_KEY")
    tripo_key = _read_secret_file(args.tripo_key_file) or os.environ.get("TRIPO_API_KEY")
    meshy_key = _read_secret_file(args.meshy_key_file) or os.environ.get("MESHY_API_KEY")

    provider = args.provider
    if provider == "auto" and not args.crop_only:
        if fal_key:
            provider = "fal"
        elif tripo_key:
            provider = "tripo"
        elif meshy_key:
            provider = "meshy"
        else:
            raise SystemExit("ERROR: No cloud Image-to-3D API key provided (FAL_KEY / TRIPO_API_KEY / MESHY_API_KEY).")

    def process_one(stem: str):
        raw_v2 = os.path.join(RAW_CONCEPTS_DIR, f"{stem}_v2_raw.jpg")
        sheet = raw_v2 if os.path.isfile(raw_v2) else os.path.join(CONCEPTS_DIR, f"{stem}_turnaround.jpg")
        if not os.path.isfile(sheet):
            raise FileNotFoundError(f"Missing turnaround sheet: {sheet}")
        views = split_turnaround(sheet, os.path.join(crops_dir, stem))
        if args.crop_only:
            print(f"CROPPED_OK {stem}")
            return
        dst_glb = os.path.join(args.out, f"{stem}{args.suffix}_raw.glb")
        if os.path.isfile(dst_glb) and os.path.getsize(dst_glb) > 4096 and not args.force:
            print(f"CACHE_HIT {stem} ({os.path.getsize(dst_glb)/1024:.1f} KB)")
            return
        if provider == "fal":
            _run_fal_asset(stem, views, fal_key, args.model, dst_glb)
        elif provider == "tripo":
            _run_tripo_direct(stem, views, tripo_key, dst_glb)
        elif provider == "meshy":
            _run_meshy_direct(stem, views, meshy_key, dst_glb)

    errors = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(process_one, s): s for s in args.stems}
        for f in as_completed(futs):
            stem = futs[f]
            try:
                f.result()
            except Exception as e:
                print(f"CLOUD_GLB_FAIL {stem}: {e}", file=sys.stderr)
                errors.append((stem, str(e)))
    if errors:
        raise SystemExit(f"Failed {len(errors)} asset(s): {[s for s, _ in errors]}")


if __name__ == "__main__":
    main()
