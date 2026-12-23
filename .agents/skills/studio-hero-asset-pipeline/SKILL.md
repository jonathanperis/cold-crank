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

## Active Generalized Tooling

Reusable scripts in `tools/assets/studio/` (battle-tested across Assets #1–#4, zero hardcoded paths):
- [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) (shared v2 modeling & Cycles Metal bake helpers, including `create_bunker_materials`, `add_octagonal_frustum`, `add_octagonal_railing`, `add_cage_ladder`, `add_contoured_snow_pad`)
- [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) (`-- --asset <id> --bench <dir>`)
- [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) (`-- --asset <id> --bench <dir>`)
- [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`--project|--export --asset <id> --bench <dir> [--config <json>]`)
- [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) (2-command orchestrator: `--prep`, `--finish`, `--review-html`)
- [`render_asset_turntable.gd`](../../../tools/assets/render_asset_turntable.gd) (`-- <id> <out_png> [yaw_deg]`, symmetrical `view_depth` framing)

## 7-Phase Procedure

### Phase 1 — Dossier & Spec Prep (Run in Parallel with Phase 2)
1. Create `docs/assets/<id>/` and mark `<id>` as **In Review** in `docs/assets/INDEX.md`.
2. Copy `docs/concepts/assets/<id>_turnaround.jpg` → `docs/assets/<id>/03_turnaround_angles.jpg` (never edit the source file).
3. Generate or reuse `01_concept_alone.jpg` (isolated 3/4 hero on overcast arctic studio backdrop) and `02_concept_integrated.jpg` (in-world RTS placement) via **2 concurrent** `image-generator` calls (`$0.00`) **in parallel** with writing/baking `hero_<id>.py`.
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

### Phase 3 — Automated Prep & Mandatory Clay Silhouette Gate
1. Run `python3 tools/assets/studio/run_option_a_asset.py --prep --asset <id> --bench <bench_dir>` (backs up legacy GLB, runs `hero_<id>.py`, exports base `.blend` + `<id>_geom.glb`, renders **5** `1024×1024` ortho clay views, bakes float32 `OPEN_EXR` depth + `2048×2048` UV world pos/norm, and composites pure `#FFFFFF` `ortho_*_white.jpg` guides).
2. **Row-order invariant:** Blender UV row `0` = **bottom**; PIL image row `0` = **top** — flip with `[::-1]` on every load/save boundary.
3. **Mandatory clay check BEFORE painting:** Inspect ALL 5 `ortho_{front,right,back,left,top}_white.jpg` silhouettes side-by-side against `03_turnaround_angles.jpg`. Fix geometry and re-run `--prep` if any defect appears: coplanar deck/slab z-fighting seams, colliding ladders/pipes, occluded windows/gauges, buried stairs, floating struts, or artificial oval snow blobs.

### Phase 4 — Pixel-Locked 5-View Gouache Painting (`$0.00`, Max 2 Concurrent)
1. Invoke built-in `image-generator` (`Model: "inherit"`) to paint **`front` solo FIRST**, using `ortho_front_white.jpg` as the immutable 1:1 silhouette mask and `01_concept_alone.jpg` as the style reference.
2. Paint **`right` + `back`** (2 concurrent), then **`left` + `top`** (2 concurrent), anchored to **both** their own `ortho_<view>_white.jpg` silhouette **and** `paint_front.jpg`. Never fire 3+ simultaneous `image-generator` requests (`HTTP 503` burst cap on `gemini-nano-banana-3`).
3. Hard prompt constraints for every plate:
   - Pure solid `#FFFFFF` background outside the exact silhouette — zero cast shadows, AO halos, ground planes, smoke plumes, text, numbers, grids, or Red Cross emblems.
   - Flat even overcast diffused lighting (albedo-ready projection plate).
   - Explicitly tell the painter to render flat white-looking clay roof lids, stack caps, tank crests, and deck tops as **dark weathered gunmetal/iron with subtle rust and thin rim frost** (never blank white).
   - Inspect every painted plate with `read_file` (`medium` res) before projection.

### Phase 5 — Depth-Buffered Projection, Matte Dome ORM & First-Pass Emissive Calibration
1. Create `<bench_dir>/<short>_proj_config.json` starting from the verified pass-1 preset:
   ```json
   {
     "depth_tol": 0.048,
     "min_ndot": 0.10,
     "ndot_pow": 3.0,
     "global_rough_floor": 0.74,
     "global_metal_cap": 0.16,
     "upward_nz_lo": 0.22,
     "upward_nz_hi": 0.72,
     "upward_rough_target": 0.88,
     "upward_metal_drop": 0.82,
     "lid_rough_target": 0.92,
     "lid_metal_max": 0.04,
     "lid_boxes": [],
     "protected_spheres": [],
     "protected_boxes": [],
     "project_emissive": true,
     "emit_albedo_scale": 0.65,
     "modulate_emit_from_albedo": true,
     "emit_luma_lo": 0.12,
     "emit_luma_hi": 0.72,
     "emit_albedo_gamma": 1.5,
     "emit_strength_scale": 0.84,
     "emit_tint_srgb": null
   }
   ```
   - For single-hue warm-amber emissive assets (e.g., boilers, oil wells), set `"emit_tint_srgb": [0.96, 0.40, 0.05]`; for multi-hue assets (amber windows + cyan sight glasses), set `null` to preserve native hues. Protect crisp dials/gauges via `protected_spheres`. Omit emissive keys on non-emissive assets.
2. `project_multiview_asset.py` automatically runs bbox rectification + IoU gate (`>= 0.72`, target `>= 0.92`), `1 px` erosion + white-leak drop (set `"white_leak_luma": 0.985` and `"white_leak_v2_max": 0.04` when painted Arctic snow caps sit over dark v2 steel), midtone luminance match to `front` (`[0.82, 1.22]`), tight depth (`+0.048 m`) & `cos³` normal weighting, tone-matched `v2` fallback (`[0.85, 1.30]`), matte curved-dome/cap ORM (`optA_maps/<id>_orm.png`), and albedo-modulated emission (`optA_maps/<id>_emit.png`). For hollow-bore pipe/valve assets, protect bores radially with `protected_cylinders_x` (`x_min`, `x_max`, `cy`, `cz`, `r_max`) and offset annular flange inner rings slightly outside the pipe bore (`+4..6 mm`) with a fresh unlinked dark-bore material to prevent coplanar Z-fighting teeth.

### Phase 6 — Automated Finish, UID Hygiene, 360° Turntable & M4 Gate
Run:
```bash
python3 tools/assets/studio/run_option_a_asset.py --finish --asset <id> --bench <bench_dir> --config <cfg_json>
```
This projects & exports `<id>_optA.glb` (`<= 8 MB`, `<= 28,000` tris), installs `src/game/assets/meshes/<id>.glb`, verifies zero refs via `rg`, deletes orphaned `<id>_{diffuse,normal,orm}*` and `<id>_texture_*` files + `.import`s, purges `src/game/.godot/uid_cache.bin` + old `.godot/imported/<id>*`, reimports cleanly (zero UID/missing errors), renders `docs/assets/<id>/04_real_render_3d.png` AND scratch `<bench_dir>/verify_neg_x.png` (`yaw_deg=180`), and verifies `M4_GODOT_VERIFY_OK` (`glbs=49`). `render_asset_turntable.gd` uses symmetrical `view_depth = |sin(yaw)|·half_x + |cos(yaw)|·half_z` framing for low elevations and `dist_mult=3.42` for `3/4 HERO`.

### Phase 7 — Fix-Before-Presenting 360° Visual Audit, Inline Review & Approval Commit
1. Inspect `<bench_dir>/optA_albedo.jpg` (`medium`), `docs/assets/<id>/04_real_render_3d.png` (**`high`**), AND `<bench_dir>/verify_neg_x.png` (`medium`) side-by-side against `01_concept_alone.jpg` and `03_turnaround_angles.jpg`.
2. **Fix-Before-Presenting Gate:** Whenever any fixable gap appears (thin/missing snow drifts, flange/bezel perspective clearance, coplanar bore Z-fighting, sheen, dial clarity, weathering mismatch), fix it at root cause (mesh, config, or plate) and re-run `--finish` **before** updating the review card or presenting to the user. Never ship a deferrable visual gap as an `"Honest minor nuance"`.
3. Update `docs/assets/<id>/README.md` with exact IoUs, fallback gains, coverage %, ORM/emit stats, byte/KB/MB size, tris, `M4_GODOT_VERIFY_OK`, and only genuine non-deferrable invariants (if any).
4. Generate the review HTML via `run_option_a_asset.py --review-html ...`. Validate via `html_preview` (`width: 728`, `appearance: "dark"`, `contentHeight <= 1805`, single-line captions) + `read_file`, then display via `html_render` (`height <= 2000`; never restate the page in prose).
5. **Stop and wait for explicit user green light.** Only after approval: mark `Approved` in `INDEX.md` and `README.md`, re-check `M4_GODOT_VERIFY_OK`, stage deletions explicitly with `git add -A -- <paths>`, commit (no AI attribution), push to `origin/main`, and confirm empty `git status --short`.
