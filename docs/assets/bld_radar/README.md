# Radio/Radar Tower (`bld_radar`)

- **Asset #:** 17 / 49
- **Status:** **Approved** (Option A 5-view + dual L-configured `Y = 0.880 m` `R_mating = 1.650 m` pipe sockets — Green-lit 2026-12-24)
- **Visual Kind:** `VisualKind.BuildingRadar = 6`
- **Localization Keys:** `SIM_BLD_RADAR` (`"Radio/Radar Tower"`), `SIM_ALERT_RADAR_CONTACT` (`"Radar contact"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

During severe Arctic blizzards and dense chemical fires, optical line-of-sight collapses to just a few tiles—blinding city defenders to incoming nomad raids and artillery batteries. The Radio/Radar Tower pierces whiteouts and smoke to extend tactical warning, forecast lead time, and indirect fire reach.

## What It Does

- Projects a `28`-tile radar detection envelope that pierces blizzard whiteouts and smoke clouds while fueled and staffed by an Engineer (`RadarContact` alert + `RadarPing` audio cue).
- Extends the meteorological forecast window from `12 h` (1 shift) to `48 h` (4 shifts), triggering early Severe Blizzard / Whiteout warnings up to `36 h` ahead.
- Enables blind-blip indirect artillery salvos (`FireOnRadarBlip` / `ArtilleryRadarSalvoFired`).
- Acts as a high-priority raider target (`0.75×` distance weight in `RivalNomadAISystem`) and stays exempt from `Local Alarm` civilian shutdown.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `30 Steel` | `BuildingCatalog.cs:95` |
| Wreck Salvage | `13.5 Steel` (`max(6, 30 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Staffing / Shifts | `1 Engineer` · `ShiftMode.TwoShifts24h` | `BuildingCatalog.cs:95` |
| Fuel Consumption | `0.15 Diesel/s` | `BuildingCatalog.cs:95` |
| Internal Tank | `20 Diesel` (`isPipelineNode: true`) | `BuildingCatalog.cs:95` |
| Logistics Priority | `LogisticsPriority.Critical` | `BuildingCatalog.cs:95` |
| Radar Radius | `28` tiles (pierces blizzard & smoke) | `VisibilityAndRadarSystem.cs:10, 61-68` |
| Forecast Horizon | `4` shifts (`48 h`) vs. `1` shift (`12 h`) unstaffed; `<= 36 h` warning | `ClimateAndForecastSystem.cs:54, 77` |
| Target Priority | `0.75×` Nomad Raider distance weight | `RivalNomadAISystem.cs:110` |
| Collision Footprint | `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | Standard building footprint |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_radar.py`](../../../tools/assets/studio/hero_bld_radar.py)
- **Live Mesh:** `src/game/assets/meshes/bld_radar.glb` (`4,343,356` bytes / `4,241.6 KB` / `4.14 MB`, `8,104` tris — static roof dish stripped for live articulated `part_radar_dish`)
- **Material & Attributes:** `StudioHero_bld_radar_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.662, 0.000, -1.662)` · `max=(1.930, 3.2375, 1.758)` · `size=(3.592, 3.2375, 3.420)` (strictly grounded at `Y=0.000`; bolted `az_base` turntable collar at `Y=3.220 m` + 8 hex bolts at `Y=3.2375 m` ready for live `part_radar_dish` mount; recessed `R_mating = 1.650 m` sockets stay inside original plinth footprint)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.956`) · `2048×2048` UV pos/nrm guides + `protected_boxes` isolating dual L-configured `Y=0.880 m` steel sockets and cast-concrete housings
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9559`, `gain=[1.000, 1.000, 1.000]`, `covered=293,423`
  - `right`: `iou=0.9504`, `gain=[1.117, 1.138, 1.099]`, `covered=272,584`
  - `back`: `iou=0.9516`, `gain=[1.000, 1.000, 0.982]`, `covered=287,658`
  - `left`: `iou=0.9645`, `gain=[0.931, 0.948, 0.930]`, `covered=281,725`
  - `top`: `iou=0.9859`, `gain=[1.220, 1.220, 1.099]`, `covered=125,867`
- **Projection & PBR Calibration:**
  - `coverage_pct=25.92%` · `v2_fallback_gain=[1.300, 1.300, 1.300]`
  - `lid_orm_median=[0.000, 0.930, 0.0035]` (matte concrete parapet, decks & socket caps)
  - `emit_max_rgb=[0.689, 0.394, 0.098]`
  - Split concrete matching: `conc_match=(2.42, 2.38, 2.32)` (`man_hous_L/B` sRGB med `[0.435..0.445]`) and `conc_base_match=(3.30, 3.15, 2.95)` (`man_base_L/B` sRGB med `[0.439..0.443]`) compensating low-Z damp gradient in `Mat_Concrete`
- **Legacy Cleanup:** Zero orphaned textures; `uid_cache.bin` purged and reimported cleanly with zero UID/missing-file errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=14` on `05_connected_3d.png` (refreshed with live `part_radar_dish` at `Y=3.218 m`)
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=487149 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.281 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Integration Note (Articulated Dish Mount)

Completed with Asset `#43` (`part_radar_dish`): the static circular roof dish (`3,216` tris) was stripped from `bld_radar.glb` (now `8,104` tris, `max Y = 3.2375 m`, gated behind `--static-dish` in `hero_bld_radar.py`), leaving the bolted iron `az_base` turntable collar (`Y = 3.220 m`, 8 outer hex bolts intact). `SimBridgeNode.cs (render/mount helpers)` now mounts live rotating `part_radar_dish.glb` at `Y = 3.218 m` (`2 mm` gasket seat, zero Z-fighting), `src/game/bin/libcoldcrank.dylib` was rebuilt (`GDEXT_DLOPEN_OK`), and the `main.gd (post-Wave 2B controllers)` hide workaround was removed so live sweeping renders in-game. Refreshed [`04_real_render_3d.png`](./04_real_render_3d.png) and [`05_connected_3d.png`](./05_connected_3d.png) reflect the split pedestal + live dish assembly.

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Silhouette & Open-Lattice Parabolic Dish:** Faithful 1:1 match to `03_turnaround_angles.jpg` across all four panels (`FRONT`, `SIDE +X/-X`, `BACK`, `3/4 HERO`). Recessing the dual L-sockets to `R_mating = 1.650 m` preserves the exact original `clay_bbox` (`front`/`back` IoUs lifted from `0.8506`/`0.8529` to **`0.9559`/`0.9516`**), eliminating dish double-rib shift and rear `45°`/`135°` embrasure projection streaks. Concentric rings, 16 radial ribs, tripod backing struts, A-frame yoke, counterweight box, and 3-legged feedhorn read razor-crisp with zero white-halo bleed.
- **Dual L-Configured Pipe Sockets (`-X` & `-Z`):** Recessed poured-concrete housings (`man_housing_L/B`, `man_base_L/B`), bolted steel backing plates, curved underside saddles, 12-bolt flanges (`12 mm` proud hex bolts), and soot-black hollow bores (`bore_plug_L/B`) blend smoothly into the watchtower concrete (`srgb_med` `0.439–0.445`) while leaving the `+X` Diesel Generator Annex and front `+Z` armored blast-door vestibule untouched.
- **Watchtower, Annex & Upper Slits:** Stepped octagonal plinth, 8 sloped buttress ribs, riveted circular-wheel blast door, 4 remaining lower vertical embrasures, cantilevered steel catwalk, riveted penthouse, generator annex with louvers/conduit/exhaust stack, warm amber diagonal slits (`225°`, `315°`, `45°`), matte parapet/decks (`0.930`), and sculpted snow drifts hold clean parity with `01_concept_alone.jpg`.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly & Universal Pipe Integration

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Dual L-Configured Sockets (`isPipelineNode: true`, `Y = 0.880 m`, `r_out = 0.270 m` 12-bolt flange, `r_bore = 0.156 m`):**
  - **`-X` intake port (`X = -1.650 m, Z = 0.000`):** Mates bolt-to-bolt (`6 mm` gasket kiss) via `#6 bld_heated_pipe` (`-2.590`) → `#7 bld_valve` (`-4.464`) → `#5 bld_pipe` (`-6.338`) → `#1 bld_boiler` (`-9.078`), drawing `0.15 Diesel/s` into the `20 L` Critical-priority tank.
  - **`-Z` rear branch port (`X = 0.000, Z = -1.650 m`, rotated `90°`):** Mates bolt-to-bolt via `#6 bld_heated_pipe` (`-2.590`) → `#5 bld_pipe` (`-4.464`) → `#8 bld_reserve_tank` (`-7.464`), feeding the backup reserve loop while keeping the `+X` generator annex and front blast-door entrance clear.
- **Operational Context:** Staged alongside `#16 bld_hospital`, `veh_halftrack`, `cit_engineer`, and `cit_soldier` units (`ASSET_CONNECTED_OK count=13`).
