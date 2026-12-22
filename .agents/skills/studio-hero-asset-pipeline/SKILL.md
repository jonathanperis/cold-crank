---
name: studio-hero-asset-pipeline
description: >-
  Builds, textures via 5-view Option A Nano Banana multi-view projection, calibrates
  matte upward-facing ORM maps, renders 1080p AA isolated turntables, verifies the M4
  Godot gate, and prepares the 4-image review dossier for any Cold Crank 3D asset.
  Use when creating, upgrading, re-texturing, auditing, or approving an asset listed
  in docs/assets/INDEX.md.
---

# Cold Crank — Studio Hero Option A 5-View Asset Pipeline

Verified golden pipeline from approved Asset #1 (`bld_boiler`: `25,055 tris`, `6.63 MB`, `0.943–0.996` 5-view IoU, `$0.00` spend, `M4_GODOT_VERIFY_OK`). Respect the strict 1-by-1 approval gate and `$0.00` default spend rules in `AGENTS.md`.

## Tooling Note (Generalize on Asset #2)

The initial reference scripts in `tools/assets/studio/` were written for `bld_boiler`:
- [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) (reusable v2 modeling & Cycles bake kit)
- [`hero_bld_boiler.py`](../../../tools/assets/studio/hero_bld_boiler.py) (asset-specific builder)
- [`export_boiler_bench.py`](../../../tools/assets/studio/export_boiler_bench.py), [`bake_boiler_proj_guides.py`](../../../tools/assets/studio/bake_boiler_proj_guides.py), [`project_multiview_boiler.py`](../../../tools/assets/studio/project_multiview_boiler.py)

When starting Asset #2 (`bld_expedition_core`), parameterize the bench/guide/projector trio with `--asset <stem>` (and optional protected masks/regions) instead of duplicating per-asset copies.

## 7-Phase Procedure

### Phase 1 — Dossier & Spec Prep
1. Create `docs/assets/<id>/` and mark `<id>` as **In Review** in `docs/assets/INDEX.md`.
2. Copy `docs/concepts/assets/<id>_turnaround.jpg` → `docs/assets/<id>/03_turnaround_angles.jpg` (never edit the source file).
3. Generate or reuse `01_concept_alone.jpg` (isolated 3/4 hero on overcast arctic studio backdrop) and `02_concept_integrated.jpg` (in-world RTS placement) via `image-generator` (`$0.00`).
4. Read exact costs, shifts, fuel/output rates, collision half-extents, and role from C# catalogs (`BuildingCatalog.cs`, `SimulationWorld.cs`, `SpatialCollisionSystem.cs`, `docs/05-building-tree.md`). Draft `docs/assets/<id>/README.md`.

### Phase 2 — Blender 5.3.0 Hard-Surface Build & v2 Base Bake
1. Write `tools/assets/studio/hero_<id>.py` using `hero_bake_kit.py`. Always invoke Blender with `--background --factory-startup --python-exit-code 1`.
2. **Coordinate convention:** Blender `-Y = Front` → Godot `+Z` (glTF Y-up). Keep mesh strictly grounded at `Y = 0.000`.
3. **Critical UV/tangent fixes (prevent plastic shading & 80%-dead UV soup):**
   - Pack area-weighted UVs (`uv_weight` per part + `pack_islands(scale=False)`) **before** `EDGE_SPLIT`.
   - Call `bmesh.ops.triangulate` before glTF export so MikkTSpace `TANGENT` exports with zero warnings.
   - Keep `ao_samples=4` in Cycles Metal bakes (12 stalls Metal unnecessarily).
   - Export `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` BVH AO + curvature wear), `TANGENT`, and `COLOR_0` (`Col` with material-class alpha).
   - Name the exported material `StudioHero_<id>` so `brutalist_pbr.gdshader` activates its `studio_hero_pbr` + `baked_emission_tex` branch without altering non-upgraded assets.
   - Strip temporary bake UV layers (e.g. `DialUV`, `FireUV`) before glTF export.
   - Keep geometry clean and legible (`<= 28,000` tris target; `<= 8 MB` final `.glb`).

### Phase 3 — 5-View Orthographic Clay & Depth Guide Export
1. Save base `.blend`, clean untextured `<id>_geom.glb`, and extracted `v2_maps/` to a scratch bench directory (`<bench_dir>`).
2. Render **5** `1024×1024` orthographic views: `front`, `right`, `back`, `left`, and **`top`** (without `top`, flat roofs/caps/ledges fall back to cooler procedural v2 albedo).
3. Composite transparent clay PNGs onto pure `#FFFFFF` JPEGs using **system `python3` + PIL** (Blender's bundled Python lacks `PIL`). Use `np.ptp(...)` for NumPy 2.x compatibility.
4. Render exact float32 `OPEN_EXR` depth + alpha maps using `Raw` color management and `BOX` pixel filter (`filter_width=0.01`) so silhouette edges have zero AA depth jitter.
5. Bake `2048×2048` float32 UV-space world Position (`bake_pos.npy`), Normal (`bake_nrm.npy`), and validity (`bake_valid.npy`). **Row-order invariant:** Blender UV row `0` = **bottom**; PIL image row `0` = **top** — flip with `[::-1]` on every load/save boundary.

### Phase 4 — Pixel-Locked 5-View Gouache Painting (`$0.00`)
1. Invoke built-in `image-generator` (`Model: "inherit"`) to paint **`front` first**, using `ortho_front_white.jpg` as the immutable 1:1 silhouette mask and `01_concept_alone.jpg` as the style reference.
2. Paint `right`, `back`, `left`, and `top` anchored to **both** their own `ortho_<view>_white.jpg` silhouette **and** `paint_front.jpg` as the exact color/luminance/brushwork anchor.
3. Hard prompt constraints for every plate:
   - Pure solid `#FFFFFF` background outside the exact silhouette — zero cast shadows, AO halos, ground planes, smoke plumes, text, numbers, grids, or Red Cross emblems.
   - Flat even overcast diffused lighting (albedo-ready projection plate).
   - Explicitly tell the painter to render flat white-looking clay roof lids, stack caps, and deck tops as **dark weathered gunmetal/iron with subtle rust and thin rim frost** (never blank white).
   - Inspect every painted plate with `read_file` (`medium` res) before projection.

### Phase 5 — Depth-Buffered Projection & Matte Roof ORM Calibration
Run pure-Python projection (`python3 ... --project <bench_dir>`):
1. **Rectify & IoU-gate each view:** Detect foreground bbox against corner background median (morphological 3×3 min→max denoise), rectify onto exact clay bbox, save `iou_<view>.png`. Require IoU `>= 0.72` (target `>= 0.92`; regenerate any drifted view once before proceeding).
2. **Erode & anti-leak:** Erode clay mask by `1 px` (`MinFilter(3)`) and drop white leaks (`samp_luma > 0.94 & v2_luma < 0.16`).
3. **Cross-view midtone luminance match:** Anchor to `front` in linear RGB on eroded midtones (`0.04 < luma < 0.55`), clamped `[0.82, 1.22]`, protecting snow highlights via `_smoothstep(0.55, 0.82, luma)`.
4. **Depth & normal weighting:** Use tight depth tolerance (`+0.048 m`) to prevent projection bleeding behind grates/bars, and `cos³` normal weighting (`ndot > 0.10`) for smooth grazing coverage.
5. **Protected masks:** Exclude emissive regions (`emit_mask`), crisp upright dials/gauges, and deep occluded cavities behind grates (prevents orange-bar bleed onto rear bulkheads).
6. **Tone-matched v2 fallback:** Match unprojected `v2_albedo` midtones to projected midtones (`[0.85, 1.30]`, snow/emissive/gauge protected) so undersides and rivet skirts blend cleanly.
7. **Matte upward-facing ORM calibration:** Load `v2_maps/<id>_orm.png`, keep `R` (AO) intact, raise `G` (roughness) toward `0.86` across upward-facing surfaces (`N.z > 0.62`, smoothstep `0.62..0.90`) and `>= 0.91` on flat roof lids; drop `B` (metallic) by `62%` on upward surfaces and `<= 0.04` on flat lids (eliminates cool sky/key glare). Optionally darken flat metal lid midtones (`~0.80×` linear, frost protected). Save to `optA_maps/<id>_orm.png` (**exact same filename** so Godot overwrites the extracted ORM in place).
8. Inspect `optA_albedo.jpg` (`medium` res) and verify metrics JSON before exporting.

### Phase 6 — Export, Prune, Reimport, Turntable & M4 Gate
1. Export via Blender (`--export <bench_dir>`), preferring `optA_maps/<id>_orm.png` if present. Copy `<id>_optA.glb` → `src/game/assets/meshes/<id>.glb`. Verify size `<= 8 MB` and tris `<= 28,000`.
2. Prune orphaned extracted textures + `.import` files in `src/game/assets/meshes/` after confirming zero references with `rg`.
3. Run chained:
   ```bash
   godot --headless --path src/game --import --quit && \
   godot --path src/game --rendering-driver metal --script ../../tools/assets/render_asset_turntable.gd -- <id> ../../docs/assets/<id>/04_real_render_3d.png && \
   godot --headless --path src/game --script res://scripts/verify_m4_headless.gd
   ```
4. Confirm `ASSET_TURNTABLE_OK`, `M4_GODOT_VERIFY_OK` (`glbs=49`, zero missing-texture warnings). Keep `render_asset_turntable.gd` framing unclipped (`3/4 HERO` uses `dist_mult=3.42` and elevated `target.y -= 0.065 * _radius`).

### Phase 7 — Visual Audit, Inline Review & Approval Commit
1. Inspect `docs/assets/<id>/04_real_render_3d.png` at **`high`** res side-by-side against `01_concept_alone.jpg` and `03_turnaround_angles.jpg`. Check roof glare, corner tone seams, silhouette framing, floating parts, and bleed.
2. Update `docs/assets/<id>/README.md` with exact IoUs, tone/fallback gains, coverage %, ORM stats, byte size, tris, `M4_GODOT_VERIFY_OK`, and any honest remaining nuances.
3. Build the 4-panel review HTML (transparent `html`/`body`, `:root` theme CSS variables, plain absolute image paths, single-line captions). Validate via `html_preview` (`width: 728`, `appearance: "dark"`) + `read_file`, then display via `html_render` (`height <= 2000`; never restate the page in prose).
4. **Stop and wait for explicit user green light.** Only after approval: mark `Approved` in `INDEX.md` and `README.md`, re-check `M4_GODOT_VERIFY_OK`, commit (no AI attribution), and push to `origin/main`.
