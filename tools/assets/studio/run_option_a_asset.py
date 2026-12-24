#!/usr/bin/env python3
"""Portable 2-command orchestrator for Cold Crank Option A 5-view Studio Hero assets.

Zero hardcoded user-home, conversation-ID, or scratch paths. Uses CLI args or tempfile.gettempdir().

Subcommands:
  --prep        Backup legacy GLB, run hero_<id>.py, export bench & ortho guides,
                composite pure #FFFFFF ortho_*_white.jpg silhouettes, print GLB summary.
  --finish      Project 5 views, export optA GLB, validate budgets (<=8 MB, <=28k tris),
                prune orphaned legacy extracted textures + stale UID cache, reimport,
                render 04_real_render_3d.png + scratch verify_neg_x.png (yaw=180),
                run verify_m4_headless.gd, and print compact metrics JSON.
  --review-html Generate the canonical transparent :root-themed 4-panel HTML review page.
"""

import argparse
import glob
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
MESH_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")
GAME_DIR = os.path.join(REPO_ROOT, "src", "game")
DOSSIER_ROOT = os.path.join(REPO_ROOT, "docs", "assets")
TURNTABLE_GD = os.path.join(REPO_ROOT, "tools", "assets", "render_asset_turntable.gd")
MAX_GLB_BYTES = 8 * 1024 * 1024
MAX_TRIS = 28000


def _default_bench(stem: str) -> str:
    return os.path.join(tempfile.gettempdir(), f"coldcrank_{stem}_bench")


def _run(cmd, capture: bool = False, check: bool = True):
    print("[RUN]", " ".join(cmd), flush=True)
    res = subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )
    if capture and res.stdout:
        print(res.stdout, end="", flush=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed (exit {res.returncode}): {' '.join(cmd)}")
    return res


def _read_glb_stats(glb_path: str) -> dict:
    with open(glb_path, "rb") as f:
        magic, ver, length = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            raise ValueError(f"Invalid GLB header in {glb_path}")
        clen, _ctype = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(clen))
    mat = g["materials"][0]["name"] if g.get("materials") else ""
    prim = g["meshes"][0]["primitives"][0]
    attrs = list(prim["attributes"].keys())
    pos_acc = g["accessors"][prim["attributes"]["POSITION"]]
    idx_acc = g["accessors"][prim["indices"]]
    tris = idx_acc["count"] // 3
    mn = [round(float(x), 3) for x in pos_acc["min"]]
    mx = [round(float(x), 3) for x in pos_acc["max"]]
    sz = [round(float(mx[i] - mn[i]), 3) for i in range(3)]
    return {
        "bytes": int(length),
        "kb": round(length / 1024.0, 1),
        "mb": round(length / 1048576.0, 2),
        "tris": int(tris),
        "mat": mat,
        "attrs": attrs,
        "min": mn,
        "max": mx,
        "size": sz,
    }


def _composite_white_guides(bench_dir: str):
    from PIL import Image

    for view in ("front", "right", "back", "left", "top"):
        src = os.path.join(bench_dir, f"ortho_{view}.png")
        dst = os.path.join(bench_dir, f"ortho_{view}_white.jpg")
        im = Image.open(src).convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        bg.convert("RGB").save(dst, quality=95, optimize=True)


def _prune_legacy_textures(stem: str):
    legacy_names = (
        f"{stem}_diffuse.jpg",
        f"{stem}_diffuse.jpg.import",
        f"{stem}_normal.png",
        f"{stem}_normal.png.import",
        f"{stem}_orm.png",
        f"{stem}_orm.png.import",
        f"{stem}_texture_diffuse.png",
        f"{stem}_texture_diffuse.png.import",
        f"{stem}_texture_diffuse.jpg",
        f"{stem}_texture_diffuse.jpg.import",
        f"{stem}_texture_normal.png",
        f"{stem}_texture_normal.png.import",
        f"{stem}_texture_normal.jpg",
        f"{stem}_texture_normal.jpg.import",
        f"{stem}_texture_orm.png",
        f"{stem}_texture_orm.png.import",
        f"{stem}_texture_orm.jpg",
        f"{stem}_texture_orm.jpg.import",
        f"{stem}_texture_metallic-texture_roughness.png",
        f"{stem}_texture_metallic-texture_roughness.png.import",
        f"{stem}_texture_metallic-texture_roughness.jpg",
        f"{stem}_texture_metallic-texture_roughness.jpg.import",
    )
    existing = [os.path.join(MESH_DIR, n) for n in legacy_names if os.path.exists(os.path.join(MESH_DIR, n))]
    if not existing:
        return []

    pat = rf"{re.escape(stem)}_(diffuse|normal|orm|texture_diffuse|texture_normal|texture_orm|texture_metallic-texture_roughness)\.(jpg|png)"
    rg = _run(["rg", "-l", pat, "src/", "tools/", "docs/"], capture=True, check=False)
    allowed_set = {os.path.relpath(p, REPO_ROOT) for p in existing if p.endswith(".import")}
    if rg.returncode == 0 and rg.stdout:
        hits = [line.strip() for line in rg.stdout.splitlines() if line.strip()]
        bad = [h for h in hits if h not in allowed_set]
        if bad:
            raise RuntimeError(f"Refusing to delete legacy textures still referenced in: {bad}")

    for p in existing:
        os.remove(p)

    uid_cache = os.path.join(GAME_DIR, ".godot", "uid_cache.bin")
    if os.path.exists(uid_cache):
        os.remove(uid_cache)
    for suf in ("diffuse", "normal", "orm", "texture_diffuse", "texture_normal", "texture_orm", "texture_metallic-texture_roughness"):
        for cached in glob.glob(os.path.join(GAME_DIR, ".godot", "imported", f"{stem}_{suf}*")):
            os.remove(cached)
    return [os.path.basename(p) for p in existing]


def cmd_prep(stem: str, bench_dir: str):
    os.makedirs(bench_dir, exist_ok=True)
    live_glb = os.path.join(MESH_DIR, f"{stem}.glb")
    legacy_glb = os.path.join(bench_dir, f"{stem}_legacy.glb")
    if os.path.isfile(live_glb) and not os.path.isfile(legacy_glb):
        shutil.copy2(live_glb, legacy_glb)

    hero_py = os.path.join(SCRIPT_DIR, f"hero_{stem}.py")
    if not os.path.isfile(hero_py):
        raise FileNotFoundError(f"Missing hero builder script: {hero_py}")

    _run([
        "blender", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", hero_py,
    ])
    shutil.copy2(live_glb, os.path.join(bench_dir, f"{stem}_v2.glb"))

    _run([
        "blender", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", os.path.join(SCRIPT_DIR, "export_asset_bench.py"),
        "--", "--asset", stem, "--bench", bench_dir,
    ])
    _run([
        "blender", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", os.path.join(SCRIPT_DIR, "bake_asset_proj_guides.py"),
        "--", "--asset", stem, "--bench", bench_dir,
    ])
    _composite_white_guides(bench_dir)
    stats = _read_glb_stats(os.path.join(bench_dir, f"{stem}_v2.glb"))
    print("[PREP_OK]", json.dumps({"asset": stem, "bench": bench_dir, **stats}), flush=True)


def cmd_finish(stem: str, bench_dir: str, config_path: str, skip_project: bool):
    proj_py = os.path.join(SCRIPT_DIR, "project_multiview_asset.py")
    if not skip_project:
        cmd = [sys.executable, proj_py, "--project", "--asset", stem, "--bench", bench_dir]
        if config_path:
            cmd.extend(["--config", config_path])
        _run(cmd)

    _run([
        "blender", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", proj_py, "--", "--export", "--asset", stem, "--bench", bench_dir,
    ])

    opt_glb = os.path.join(bench_dir, f"{stem}_optA.glb")
    if not os.path.isfile(opt_glb):
        raise FileNotFoundError(f"Missing exported GLB: {opt_glb}")
    stats = _read_glb_stats(opt_glb)
    if stats["bytes"] > MAX_GLB_BYTES:
        raise RuntimeError(f"GLB exceeds 8 MB budget: {stats['mb']} MB ({stats['bytes']} bytes)")
    if stats["tris"] > MAX_TRIS:
        raise RuntimeError(f"GLB exceeds 28,000 tri budget: {stats['tris']} tris")

    live_glb = os.path.join(MESH_DIR, f"{stem}.glb")
    shutil.copy2(opt_glb, live_glb)
    pruned = _prune_legacy_textures(stem)

    imp = _run(["godot", "--headless", "--path", GAME_DIR, "--import", "--quit"], capture=True)
    if "Unrecognized UID" in imp.stdout or "Can't find file" in imp.stdout:
        imp2 = _run(["godot", "--headless", "--path", GAME_DIR, "--import", "--quit"], capture=True)
        if "Unrecognized UID" in imp2.stdout or "Can't find file" in imp2.stdout:
            raise RuntimeError("Stale Godot UID/missing-file errors persisted after 2nd import scan")

    x_front_parts = {"part_radar_dish", "part_halftrack_turret", "part_raider_turret", "part_tank_turret"}
    is_x_front = stem.startswith("veh_") or stem in x_front_parts
    base_yaw = "90" if is_x_front else "0"
    opp_yaw = "270" if is_x_front else "180"
    out_png = os.path.join(DOSSIER_ROOT, stem, "04_real_render_3d.png")
    neg_x_png = os.path.join(bench_dir, "verify_neg_x.png")
    t1 = _run([
        "godot", "--path", GAME_DIR, "--rendering-driver", "metal",
        "--script", TURNTABLE_GD, "--", stem, out_png, base_yaw,
    ], capture=True)
    if "ASSET_TURNTABLE_OK" not in t1.stdout:
        raise RuntimeError("Primary turntable render did not print ASSET_TURNTABLE_OK")
    t2 = _run([
        "godot", "--path", GAME_DIR, "--rendering-driver", "metal",
        "--script", TURNTABLE_GD, "--", stem, neg_x_png, opp_yaw,
    ], capture=True)
    if "ASSET_TURNTABLE_OK" not in t2.stdout:
        raise RuntimeError("-X verification turntable render did not print ASSET_TURNTABLE_OK")

    m4 = _run([
        "godot", "--headless", "--path", GAME_DIR,
        "--script", "res://scripts/verify_m4_headless.gd",
    ], capture=True)
    if "M4_GODOT_VERIFY_OK" not in m4.stdout:
        raise RuntimeError("verify_m4_headless.gd did not print M4_GODOT_VERIFY_OK")

    report = {}
    rep_path = os.path.join(bench_dir, "optA_report.json")
    if os.path.isfile(rep_path):
        report = json.load(open(rep_path, "r", encoding="utf-8"))
    active_files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(MESH_DIR, f"{stem}*")))
    m4_lines = [ln.strip() for ln in m4.stdout.splitlines() if ln.startswith("PASS m4_") or ln.startswith("M4_")]
    summary = {
        "asset": stem,
        "glb": stats,
        "pruned_legacy": pruned,
        "active_files": active_files,
        "coverage_pct": report.get("coverage_pct"),
        "v2_fallback_gain": report.get("v2_fallback_gain"),
        "lid_orm_median": report.get("lid_orm_median"),
        "emit_max_rgb": report.get("emit_max_rgb"),
        "ious": {k: v.get("iou") for k, v in report.get("views", {}).items()},
        "m4": m4_lines,
        "turntable": out_png,
        "verify_neg_x": neg_x_png,
    }
    print("[FINISH_OK]", json.dumps(summary, indent=2), flush=True)


def cmd_review_html(args):
    stem = args.asset
    bench_dir = args.bench or _default_bench(stem)
    dossier = os.path.join(DOSSIER_ROOT, stem)
    stats = _read_glb_stats(os.path.join(MESH_DIR, f"{stem}.glb"))
    rep_path = os.path.join(bench_dir, "optA_report.json")
    if args.iou and args.cov:
        iou_span = args.iou
        cov = args.cov
    elif os.path.isfile(rep_path):
        rep = json.load(open(rep_path, "r", encoding="utf-8"))
        ious = [v["iou"] for v in rep["views"].values()]
        iou_span = args.iou or f"{min(ious):.3f}–{max(ious):.3f}"
        cov = args.cov or f"{float(rep['coverage_pct']):.1f}%"
    else:
        iou_span = args.iou or "—"
        cov = args.cov or "—"
    title_name = args.title_name or stem
    conn_path = args.connected
    if conn_path == "auto":
        conn_path = os.path.join(dossier, "05_connected_3d.png")
    has_conn = bool(conn_path and os.path.isfile(conn_path))
    if has_conn:
        cap_style = "font-size: 10.5px; padding: 4px 8px;"
        doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    font-family: var(--font-sans);
    color: var(--foreground);
    font-size: 13px;
    line-height: 1.3;
  }}
  .meta-bar {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 6px;
  }}
  .stat {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 5px 10px;
  }}
  .stat-val {{
    font-size: 13px;
    font-weight: 700;
    color: var(--foreground);
    font-family: var(--font-mono);
  }}
  .stat-lbl {{
    font-size: 9.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted-foreground);
    white-space: nowrap;
  }}
  .pair-row {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 8px;
    margin-bottom: 6px;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    margin-bottom: 6px;
  }}
  .pair-row .panel {{ margin-bottom: 0; }}
  .panel img {{
    display: block;
    width: 100%;
    height: auto;
    aspect-ratio: 16 / 9;
    object-fit: cover;
  }}
  .cap {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding: 4px 10px;
    border-top: 1px solid var(--border);
    font-size: 10.5px;
    color: var(--muted-foreground);
  }}
  .cap span.desc {{
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }}
  .cap strong {{ color: var(--foreground); font-weight: 600; white-space: nowrap; }}
  .tag {{
    font-family: var(--font-mono);
    font-size: 9.5px;
    color: var(--accent);
    white-space: nowrap;
  }}
</style>
</head>
<body>
  <div class="meta-bar">
    <div class="stat">
      <div class="stat-val">{int(args.num)} / 49</div>
      <div class="stat-lbl">{html.escape(stem)}</div>
    </div>
    <div class="stat">
      <div class="stat-val">{html.escape(args.tier)}</div>
      <div class="stat-lbl">{html.escape(args.role)}</div>
    </div>
    <div class="stat">
      <div class="stat-val">{stats['tris']:,} tris</div>
      <div class="stat-lbl">{stats['mb']:.2f} MB · 5-View · $0.00</div>
    </div>
    <div class="stat">
      <div class="stat-val">{html.escape(iou_span)}</div>
      <div class="stat-lbl">5-View IoU · {html.escape(cov)} Cov.</div>
    </div>
  </div>

  <div class="pair-row">
    <div class="panel">
      <img src="{os.path.join(dossier, '01_concept_alone.jpg')}" alt="{html.escape(title_name)} Concept Art Alone">
      <div class="cap" style="{cap_style}"><strong>1. Concept Alone</strong><span class="tag">HERO</span></div>
    </div>
    <div class="panel">
      <img src="{os.path.join(dossier, '02_concept_integrated.jpg')}" alt="{html.escape(title_name)} Concept Art Integrated">
      <div class="cap" style="{cap_style}"><strong>2. Concept Integrated</strong><span class="tag">IN-WORLD</span></div>
    </div>
  </div>

  <div class="panel">
    <img src="{os.path.join(dossier, '03_turnaround_angles.jpg')}" alt="{html.escape(title_name)} Multi-Angle Turnaround">
    <div class="cap"><strong>3. Definition in Different Angles</strong><span class="desc">03_turnaround_angles.jpg · Front · Side · Back · 3/4 Isometric Hero</span><span class="tag">TURNAROUND</span></div>
  </div>

  <div class="panel">
    <img src="{os.path.join(dossier, '04_real_render_3d.png')}" alt="Real 3D {html.escape(title_name)} Render">
    <div class="cap"><strong>4. Real 3D Render (Option A 5-View)</strong><span class="desc">04_real_render_3d.png · 1080p 4× MSAA+FXAA · Godot Metal 4.0</span><span class="tag">{html.escape(args.tag)}</span></div>
  </div>

  <div class="panel" style="margin-bottom: 0;">
    <img src="{conn_path}" alt="Connected 3D Assembly for {html.escape(title_name)}">
    <div class="cap"><strong>5. Connected in 3D</strong><span class="desc">{html.escape(args.conn_cap, quote=False)}</span><span class="tag">{html.escape(args.conn_tag)}</span></div>
  </div>
</body>
</html>
"""
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(doc)
        print(f"[REVIEW_HTML_OK] {args.out}")
        return
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    font-family: var(--font-sans);
    color: var(--foreground);
    font-size: 13px;
    line-height: 1.35;
  }}
  .meta-bar {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 8px;
  }}
  .stat {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 6px 10px;
  }}
  .stat-val {{
    font-size: 13px;
    font-weight: 700;
    color: var(--foreground);
    font-family: var(--font-mono);
  }}
  .stat-lbl {{
    font-size: 9.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted-foreground);
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    margin-bottom: 8px;
  }}
  .panel img {{
    display: block;
    width: 100%;
    height: auto;
    aspect-ratio: 16 / 9;
    object-fit: cover;
  }}
  .cap {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding: 5px 10px;
    border-top: 1px solid var(--border);
    font-size: 11px;
    color: var(--muted-foreground);
  }}
  .cap strong {{ color: var(--foreground); font-weight: 600; }}
  .tag {{
    font-family: var(--font-mono);
    font-size: 9.5px;
    color: var(--accent);
    white-space: nowrap;
  }}
</style>
</head>
<body>
  <div class="meta-bar">
    <div class="stat">
      <div class="stat-val">{int(args.num)} / 49</div>
      <div class="stat-lbl">{html.escape(stem)}</div>
    </div>
    <div class="stat">
      <div class="stat-val">{html.escape(args.tier)}</div>
      <div class="stat-lbl">{html.escape(args.role)}</div>
    </div>
    <div class="stat">
      <div class="stat-val">{stats['tris']:,} tris</div>
      <div class="stat-lbl">{stats['mb']:.2f} MB · 5-View · $0.00</div>
    </div>
    <div class="stat">
      <div class="stat-val">{iou_span}</div>
      <div class="stat-lbl">5-View IoU · {cov} Cov.</div>
    </div>
  </div>

  <div class="panel">
    <img src="{os.path.join(dossier, '01_concept_alone.jpg')}" alt="{html.escape(title_name)} Concept Art Alone">
    <div class="cap"><strong>1. Concept Art Alone</strong><span>01_concept_alone.jpg · Isolated 3/4 hero on arctic studio backdrop</span><span class="tag">HERO</span></div>
  </div>

  <div class="panel">
    <img src="{os.path.join(dossier, '02_concept_integrated.jpg')}" alt="{html.escape(title_name)} Concept Art Integrated">
    <div class="cap"><strong>2. Concept Art Integrated</strong><span>{html.escape(args.world_cap, quote=False)}</span><span class="tag">IN-WORLD</span></div>
  </div>

  <div class="panel">
    <img src="{os.path.join(dossier, '03_turnaround_angles.jpg')}" alt="{html.escape(title_name)} Multi-Angle Turnaround">
    <div class="cap"><strong>3. Definition in Different Angles</strong><span>03_turnaround_angles.jpg · Front · Side · Back · 3/4 Isometric Hero</span><span class="tag">TURNAROUND</span></div>
  </div>

  <div class="panel" style="margin-bottom: 0;">
    <img src="{os.path.join(dossier, '04_real_render_3d.png')}" alt="Real 3D {html.escape(title_name)} Render">
    <div class="cap"><strong>4. Real 3D Render (Option A 5-View)</strong><span>04_real_render_3d.png · 1080p 4× MSAA+FXAA · Godot Metal 4.0</span><span class="tag">{html.escape(args.tag)}</span></div>
  </div>
</body>
</html>
"""
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"[REVIEW_HTML_OK] {args.out}")


def main():
    parser = argparse.ArgumentParser(description="Cold Crank Option A 5-view asset pipeline orchestrator")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prep", action="store_true", help="Build hero mesh, export bench, bake ortho guides & white silhouettes")
    mode.add_argument("--finish", action="store_true", help="Project, export, prune, reimport, render 360° & verify M4")
    mode.add_argument("--review-html", action="store_true", help="Write canonical 4-panel review HTML")
    parser.add_argument("--asset", required=True, help="Asset stem, e.g. bld_pipe")
    parser.add_argument("--bench", default="", help="Scratch bench directory (defaults to tempdir/coldcrank_<asset>_bench)")
    parser.add_argument("--config", default="", help="Optional JSON projection config for --finish")
    parser.add_argument("--skip-project", action="store_true", help="Reuse existing optA_albedo.jpg/optA_maps in --finish")
    parser.add_argument("--num", type=int, default=0, help="Asset index (1..49) for --review-html")
    parser.add_argument("--tier", default="", help="Short tier label for --review-html")
    parser.add_argument("--role", default="", help="Short stat sublabel for --review-html")
    parser.add_argument("--world-cap", default="02_concept_integrated.jpg · In-world arctic placement", help="Caption 2 text")
    parser.add_argument("--tag", default="OPT A · 5V", help="Panel 4 badge text")
    parser.add_argument("--title-name", default="", help="Alt-text display name")
    parser.add_argument("--out", default="", help="Output HTML path for --review-html")
    parser.add_argument("--connected", default="", help="Optional 05_connected_3d.png path (or 'auto') for 5-panel layout")
    parser.add_argument("--conn-cap", default="05_connected_3d.png · Live network assembly · Godot Metal 4.0", help="Caption 5 description")
    parser.add_argument("--conn-tag", default="CONNECTED", help="Panel 5 badge text")
    parser.add_argument("--iou", default="", help="Optional IoU range override when bench report is absent")
    parser.add_argument("--cov", default="", help="Optional coverage pct override when bench report is absent")
    args = parser.parse_args()

    bench_dir = args.bench or _default_bench(args.asset)
    if args.prep:
        cmd_prep(args.asset, bench_dir)
    elif args.finish:
        cmd_finish(args.asset, bench_dir, args.config, args.skip_project)
    else:
        if not args.out or args.num <= 0:
            parser.error("--review-html requires --num and --out")
        cmd_review_html(args)


if __name__ == "__main__":
    main()
