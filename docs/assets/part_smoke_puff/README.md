# Smoke Puff (`part_smoke_puff`)

- **Asset #:** 49 / 49 (**seventh part / final asset — 49 / 49 complete**)
- **Status:** **Approved Dossier · Archived Runtime VFX** (`.glb` pruned from `src/game/assets/meshes/` in Wave 2A; replaced at runtime by volumetric billboard quads using `vfx_smoke.gdshader` — `47` runtime `.glb`s validated by `verify_m4_headless.gd`)
- **Status:** **Archived (Shader-Replaced VFX)** — historical Option A 5-view sculpt/dossier preserved; live runtime `.glb` pruned in Wave 2A and replaced by M7 volumetric billboard quads inside `WorldRenderer`.
- **Orientation:** `-Y` Front · `+Y` Back · `Y = 0.000` grounded base (`1.471 × 0.977 × 0.728 m`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Cold Crank's diesel-powered colony lives on heavy soot exhaust: active boilers, refineries, foundries, chemical fires, and armored trains all need crisp dark billowing smoke plumes to signal active production and danger against the pale arctic blizzard.

## What It Does

- Serves as the canonical diesel coal smoke puff 3D asset reference and M4 asset-gate mesh (`part_smoke_puff.glb`, `<= 8,000 tris`).
- Emitted by `SimBridgeNode.cs:3824-3929` (`case 8`) across four live sources:
  1. `ChemicalFires` (`7` rising puffs per fire, downwind drift + ember glow below `p < 0.22`).
  2. Active/critical industrial smokestacks (boilers `2×12`, refineries `12`, foundries/dual/ammo/additive/core/critical `8` puffs, with ember glow on boilers, foundries, dual factories, and refineries).
  3. Delicate white-blue exhaust steam wisps on boilers, canteens, greenhouses, and refineries (`3` wisps each).
  4. Running `ArmoredTrains` / `VehicleConsortiumTrain` stacks (`6` puffs per active locomotive).
- In live Godot gameplay (`WorldRenderer`), `pk == 8` is rendered as animated M7 volumetric billboard quads; the historical `.glb` is archived and no longer shipped in `src/game/assets/meshes/`.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Articulated Kind ID | `partKind = 8` (`ARTICULATED_GLB_MAP[8]`) | `SimBridgeNode.cs:3824`, `main.gd:417-419` |
| Fire Plume Puffs | `7` puffs/fire (`s = 0.90 + p × 2.25`) | `SimBridgeNode.cs:3829-3837` |
| Stack Puffs | `12` (boiler×2, refinery) · `8` (foundry/dual/ammo/addRef/core/crit) | `SimBridgeNode.cs:3863-3881` |
| Steam Wisps | `3` wisps (boiler, canteen, greenhouse, refinery) | `SimBridgeNode.cs:3885-3900` |
| Train Exhaust | `6` puffs/active train (`baseY = 2.58` Consortium / `2.16` Armored) | `SimBridgeNode.cs:3903-3926` |
| Runtime Replacement | M7 volumetric billboard quads | `WorldRenderer` (archived `.glb`) |
| M4 Tri Budget | `<= 8,000 tris` (`part_*` gate) | `verify_m4_headless.gd:85` |
| Emissive Element | None (`project_emissive: false`, `has_emit=False`) | `hero_part_smoke_puff.py` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_part_smoke_puff.py`](../../../tools/assets/studio/hero_part_smoke_puff.py)
- **Archived Source Sculpt (pruned from runtime `src/game/assets/meshes/`):** `part_smoke_puff.glb` (`966,996` bytes / `944.3 KB` / `0.92 MB`, `5,500` tris at approval)
- **Material & Attributes:** `StudioHero_part_smoke_puff_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.709, 0.000, -0.320)` · `max=(0.762, 0.977, 0.408)` · `size=(1.471, 0.977, 0.728)`
- **Sculpt Details:** 39 overlapping Blender `BALL` metaballs (`mb.resolution=0.036`, `raw_tris=6,908` → collapse-decimated to `5,500 tris` + Laplacian `Smooth` modifier) eliminating internal air holes and faceted polygons.
- **UV Guide Bake:** `2048×2048` UV pos/nrm `valid_pct=69.8%` (`uv_utilization=61.6%`)
- **5-View Silhouette IoU & Luminance Match (All-Time Record Floor `0.9955`):**
  - `front` (`-Y`): `iou=0.9958`, `gain=[1.000, 1.000, 1.000]`, `covered=1,105,869`
  - `right` (`+X`): `iou=0.9955`, `gain=[1.046, 1.045, 0.979]`, `covered=653,465`
  - `back` (`+Y`): `iou=0.9960`, `gain=[1.147, 1.171, 1.069]`, `covered=1,117,152`
  - `left` (`-X`): `iou=0.9962`, `gain=[1.070, 1.093, 1.022]`, `covered=643,027`
  - `top` (`+Z`): `iou=0.9965`, `gain=[1.121, 1.144, 1.069]`, `covered=1,011,917`
- **Projection Calibration & Pixel Audit (`2048×2048`):** `coverage_pct=87.38%` · `v2_fallback_gain=[1.300, 1.300, 1.300]` · `sRGB med=[0.259, 0.263, 0.275]` · `p95_luma=0.475` · `luma>0.85: 0 px` · `luma>0.90: 0 px` · `luma>0.95: 0 px` · `orm_median=[1.000, 0.961, 0.000]` · `metal_max=0.000` · ultra-matte soot calibration (`global_rough_floor=0.94`, `global_metal_cap=0.00`, `upward_rough_target=0.96`, `lid_rough_target=0.97`, `lid_metal_max=0.00`) · strictly non-emissive.
- **Legacy Cleanup:** Zero legacy extracted textures existed. Cleanly imported with 3 PBR maps (`albedo`, `normal`, `orm`) and zero UID/missing-file warnings.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` opposite-side check)
  - `ASSET_CONNECTED_OK count=22` on `05_connected_3d.png` (twin `bld_boiler` smokestacks + `#48 part_fire_plume` rising soot plume along the `Y = 0.880 m` heating spine)
  - Historical approval gate (`M4_GODOT_VERIFY_OK` pre-Wave 2A pruning): `glbs=49 total_tris=487149 channels=COLOR+UV+UV2` (current runtime gate: `glbs=47 total_tris=478117`).

## Visual Audit (`04_real_render_3d.png`, `05_connected_3d.png` & `yaw=180°` vs. Concepts)

- **Silhouette & Sculpt:** Solid dense diagonal billowing cauliflower cloud with heavy upper-left crown, plump central-front cluster, and curled lower-right tail matches `01_concept_alone.jpg` and `03_turnaround_angles.jpg` across all 360° angles with zero air holes, detached droplets, or polygon faceting.
- **Material & Lighting:** Velvety ultra-matte charcoal and diesel-soot gouache (`orm_median=[1.000, 0.961, 0.000]`, `metal_max=0.000`, `luma>0.85: 0 px`) renders soft sculptural puff crevices and dusty slate crests with zero specular glare, zero seam artifacts, and zero white edge halos.
- **Connected 3D Industrial & Fire Plumes (`05_connected_3d.png`):** Four escalating `part_smoke_puff` instances per `bld_boiler` stack (`Y = 3.025 m`) merge into twin billowing diesel plumes drifting cleanly across `bld_greenhouse` without clipping stack caps or boiler roofing, while three rising puffs trail cleanly off the approved `#48 part_fire_plume` courtyard pair along the `Y = 0.880 m` `bld_reserve_tank → bld_heated_pipe → bld_valve → bld_pipe → bld_boiler → bld_heated_pipe → bld_greenhouse` spine with `#38 cit_worker` and `#39 cit_engineer` crew (`0.88×`).
- **Paid API / fal.ai Spend:** `$0.00`
