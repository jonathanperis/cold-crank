# Technical School (`bld_tech_school`)

- **Asset #:** 18 / 49
- **Status:** **Approved** (Option A 5-view + symmetric `Y = 0.880 m` `X_mating = ±1.870 m` pipe sockets — Green-lit 2026-12-24)
- **Visual Kind:** `VisualKind.BuildingTechSchool = 32`
- **Localization Key:** `SIM_BLD_TECH_SCHOOL` (`"Tech School"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Specialized industrial infrastructure (Refineries, Chemical Plants, Hospitals, and Radar Towers) stalls when Engineers fall ill or die in blizzards or raids. The Technical School provides a domestic training pipeline to promote Workers into Engineers and prevent specialist-loss softlocks.

## What It Does

- Converts available idle `Worker` citizens into `Engineer` specialists up to the city cap of `14`.
- Operates at `100%` speed (`40 s`) with `1` present Engineer instructor on a `1×12h` shift, or at `25%` speed (`160 s`) self-taught without an instructor (Anti-Softlock Invariant `#10`).
- Maintains `+22°C` internal fueled warmth and awards the `PromotedSpecialist` thought upon graduation.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `35 Steel` | `BuildingCatalog.cs:157` |
| Wreck Salvage | `15.75 Steel` (`max(6, 35 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Staffing / Shifts | `1 Engineer` instructor · `ShiftMode.OneShift12h` | `BuildingCatalog.cs:157` |
| Fuel Consumption | `0.10 Diesel/s` | `BuildingCatalog.cs:157` |
| Internal Tank | `15 Diesel` (`isPipelineNode: true`, `LogisticsPriority.Normal`) | `BuildingCatalog.cs:157` |
| Training Conversion | `Worker → Engineer`, city cap `14` | `SimulationWorld.cs:631`, `HospitalAndTrainingSystem.cs:195-255` |
| Training Time | `40 s` w/ instructor · `160 s` (`25%`) self-taught | `HospitalAndTrainingSystem.cs:186, 232` |
| Internal Warmth | `+22°C` when fueled | `CitizenRoutineSystem.cs:368` |
| Collision Footprint | `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | Standard building footprint |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_tech_school.py`](../../../tools/assets/studio/hero_bld_tech_school.py)
- **Live Mesh:** `src/game/assets/meshes/bld_tech_school.glb` (`4,343,400` bytes / `4,241.6 KB` / `4.14 MB`, `9,564` tris)
- **Material & Attributes:** `StudioHero_bld_tech_school_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.882, 0.000, -1.560)` · `max=(1.889, 3.266, 1.759)` · `size=(3.771, 3.266, 3.319)` (strictly grounded at `Y=0.000`; symmetric `X_mating = ±1.870 m` sockets + `12 mm` proud hex bolts stay strictly inside original footprint and `±2.15 × ±2.15 m` collision)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.905`) · `2048×2048` UV pos/nrm guides + `protected_boxes` (`|Y| <= 0.302`) isolating center-bay concrete bulkheads, 3-slat vents, and `Y=0.880 m` steel sockets
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9548`, `gain=[1.000, 1.000, 1.000]`, `covered=181,213`
  - `right`: `iou=0.9596`, `gain=[0.872, 0.898, 0.908]`, `covered=152,924`
  - `back`: `iou=0.9529`, `gain=[0.872, 0.930, 0.925]`, `covered=182,716`
  - `left`: `iou=0.9812`, `gain=[0.858, 0.883, 0.891]`, `covered=147,366`
  - `top`: `iou=0.9768`, `gain=[1.220, 1.187, 0.943]`, `covered=139,434`
- **Projection & PBR Calibration:**
  - `coverage_pct=21.92%` · `v2_fallback_gain=[1.300, 1.300, 1.300]`
  - `lid_orm_median=[0.000, 0.930, 0.0324]` (matte poured-concrete parapets, roof decks & bulkhead caps)
  - `emit_max_rgb=[0.690, 0.394, 0.099]`
  - Split concrete matching: `conc_match=(2.87, 2.59, 2.22)` (`man_hous_L/R_clean` luma `0.526`/`0.532` vs `wall_L/R_hi` `0.528`/`0.518`, `0.4–2.7%` delta) and `conc_base_match=(3.15, 2.80, 2.40)` (`man_base_L/R` luma `0.505`/`0.506`, `2–4%` delta) compensating `Mat_Concrete`'s low-Z damp gradient
- **Legacy Cleanup:** Zero orphaned textures; `uid_cache.bin` purged and reimported cleanly with zero UID/missing-file errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=14` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=437059 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.274 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Silhouette & 3-Bay Brutalist Massing:** Clean 1:1 match to `03_turnaround_angles.jpg` across all four panels (`FRONT`, `SIDE +X/-X`, `BACK`, `3/4 HERO`). Stepped poured-concrete academy with central taller workshop/lecture spine, lower flanking workshop wings, riveted dark-steel upper fascia bands, corner L-brackets, and tight grounded plinth.
- **Entrance & Glazing Details:** Four wide concrete front steps with side curbs, recessed double-leaf timber/iron doors flanked by warm amber brass sconces, sloped iron-ribbed glazed entrance canopy awning on diagonal brackets, warm amber tripartite upper lecture window triad, and multi-pane workshop windows framed cleanly by pilasters.
- **Roof Assemblies:** Three parallel sawtooth glazed clerestory skylight monitors with exact triangular gable cheeks, rear-left banded riveted iron boiler chimney stack with dark soot-black bore and twin curved side flue pipes, and front-right slender 4-legged brass/steel anemometer mast with spinning wind cups all hold sharp definition at 1080p AA.
- **Symmetric Center-Bay Pipe Bulkheads (`-X` & `+X`):** Replaces only the center workshop bay window per flank (`Y = -0.305..+0.305`, preserving all 4 pilasters and both outer tall warm windows per wing) with poured-concrete manifold bulkheads (`man_housing_L/R`, `man_base_L/R`), dark 3-slat upper vent louvers, bolted steel backing plates, curved underside saddles, 12-bolt flanges (`X_mating = ±1.870 m`, `12 mm` proud hex bolts), and pitch soot-black bores. Lifted `conc_match=(2.87, 2.59, 2.22)` brings housing parity to `0.4–2.7%` vs wing walls with zero visible emission bleed on bulkheads or bores (strictly `1 px` UV-atlas neighbor border in the `2048→1024` nearest diagnostic).
- **Material & Snow Calibration:** Board-formed concrete with muted rust weathering matches `01_concept_alone.jpg`; roof parapets, decks, and bulkhead caps stay matte (`0.930`), with split sculpted organic snow drifts tucked flush around `man_base_L/R` (clear of front steps), canopy, and roof corners.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly & Universal Pipe Integration

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Symmetric Ground Sockets (`isPipelineNode: true`, `Y = 0.880 m`, `r_out = 0.270 m` 12-bolt flange, `r_bore = 0.156 m`):**
  - **`-X` intake port (`X = -1.870 m, Z = 0.000`):** Mates bolt-to-bolt (`6 mm` gasket kiss) via `#6 bld_heated_pipe` (`-2.810`) → `#7 bld_valve` (`-4.684`) → `#5 bld_pipe` (`-6.558`) → `#1 bld_boiler` (`-9.298`), drawing `0.10 Diesel/s` into the `15 L` tank for `+22°C` internal warmth.
  - **`+X` pass-through port (`X = +1.870 m, Z = 0.000`):** Mates bolt-to-bolt via `#6 bld_heated_pipe` (`+2.810`) → `#5 bld_pipe` (`+4.684`) → `#17 bld_radar` (`+7.274`, `-X = -1.650 m`), daisy-chaining straight through to the Radar Tower.
- **Operational Context:** Staged with `#9 bld_housing`, `#16 bld_hospital`, `veh_snowplow`, `cit_engineer`, and `cit_worker` units (`ASSET_CONNECTED_OK count=14`).
