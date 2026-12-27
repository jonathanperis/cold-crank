# Driving Center (`bld_driving_center`)

- **Asset #:** 19 / 49
- **Status:** **Approved** (Option A 5-view + dual L-configured `Y = 0.880 m` `-X = -1.800 m` & `-Z = -1.390 m` pipe sockets — Green-lit 2026-12-24)
- **Visual Kind:** `VisualKind.BuildingDrivingCenter = 33`
- **Localization Key:** `SIM_BLD_DRIVING_CENTER` (`"Driving Center"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Snowplows, armored halftracks, tanks, and train stations all stall without trained Drivers. The Driving Center provides a dedicated driver-qualification bay and vehicle maintenance workshop that promotes Workers into Drivers and prevents transport and plowing collapse.

## What It Does

- Converts available idle `Worker` citizens into `Driver` specialists up to the city cap of `10`.
- Runs at `100%` speed (`28 s`) with `1` present Driver instructor on a `1×12h` shift, or at `25%` speed (`112 s`) self-taught without an instructor (Anti-Softlock Invariant `#10`).
- Maintains `+22°C` internal fueled warmth and awards the `PromotedSpecialist` thought upon graduation.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `35 Steel` | `BuildingCatalog.cs:162` |
| Wreck Salvage | `15.75 Steel` (`max(6, 35 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Staffing / Shifts | `1 Driver` instructor · `ShiftMode.OneShift12h` | `BuildingCatalog.cs:162` |
| Fuel Consumption | `0.14 Diesel/s` | `BuildingCatalog.cs:162` |
| Internal Tank | `20 Diesel` (`isPipelineNode: true`, `LogisticsPriority.Normal`) | `BuildingCatalog.cs:162` |
| Training Conversion | `Worker → Driver`, city cap `10` | `SimulationWorld.cs:640`, `HospitalAndTrainingSystem.cs:195-255` |
| Training Time | `28 s` w/ instructor · `112 s` (`25%`) self-taught | `HospitalAndTrainingSystem.cs:186, 232` |
| Internal Warmth | `+22°C` when fueled | `CitizenRoutineSystem.cs:369` |
| Collision Footprint | `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | Standard building footprint |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_driving_center.py`](../../../tools/assets/studio/hero_bld_driving_center.py)
- **Live Mesh:** `src/game/assets/meshes/bld_driving_center.glb` (`4,253,872` bytes / `4,154.2 KB` / `4.06 MB`, `11,948` tris)
- **Material & Attributes:** `StudioHero_bld_driving_center_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.812, 0.000, -1.402)` · `max=(2.001, 2.052, 1.977)` · `size=(3.813, 2.052, 3.379)` (strictly grounded at `Y=0.000`; dual L-configured `Y=0.880 m` sockets at `-X = -1.800 m` and `-Z = -1.390 m` + `12 mm` proud hex bolts stay within `0–3 mm` of original bounds and strictly inside `±2.15 × ±2.15 m`)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.885`) · `2048×2048` UV pos/nrm guides + `protected_boxes` isolating `-X` and `-Z` poured-concrete bulkheads and `Y=0.880 m` steel sockets while keeping `l_door_fr` (`+0.24`) and `l_tx_1` (`-0.13`) projected
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9697`, `gain=[1.000, 1.000, 1.000]`, `covered=205,966`
  - `right`: `iou=0.9798`, `gain=[0.965, 0.820, 0.820]`, `covered=147,763`
  - `back`: `iou=0.9782`, `gain=[0.820, 0.820, 0.820]`, `covered=142,704`
  - `left`: `iou=0.9785`, `gain=[0.820, 0.820, 0.820]`, `covered=60,633`
  - `top`: `iou=0.9727`, `gain=[0.900, 0.820, 0.820]`, `covered=471,997`
- **Projection & PBR Calibration:**
  - `coverage_pct=30.68%` · `v2_fallback_gain=[1.300, 1.300, 1.300]`
  - `lid_orm_median=[0.000, 0.920, 0.0035]` (matte concrete roof deck, parapet, booth roof & bulkhead caps)
  - `emit_max_rgb=[0.806, 0.336, 0.042]`
  - Matched bulkhead concrete: `conc_match` & `conc_base_match` `(3.65, 3.28, 2.70)` yielding `man_hous_B/base_B` `0.532`/`0.544` vs `wall_B_mid` `0.539` (`-1.3%` / `+0.9%`) and `man_hous_L/base_L` `0.544`/`0.536` vs `wall_L_mid` `0.552` (`-1.4%` / `-2.9%`)
- **Legacy Cleanup:** Zero orphaned textures; `uid_cache.bin` purged and reimported cleanly with zero UID/missing-file errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=14` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=439915 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.343`, `avg_ms=0.281 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Silhouette & Dual-Bay Architecture:** Crisp 1:1 match to `03_turnaround_angles.jpg` across all four panels (`FRONT`, `SIDE +X/-X`, `BACK`, `3/4 HERO`). Unified manifold segmental arch spandrels and dark-iron arch trim eliminated all internal slice striping (`9,268 → 9,092 tris`), reading smoothly across both bays.
- **Open Workshop Bay & Gantry Hoist:** Recessed left arched bay glows rich molten amber (`#F29F3D`) over interior workbench, tool rack, folded steel door leaf, spare drum, and overhead rail; straight-ahead cantilevered I-beam gantry hoist, diagonal tie-rod, draped festoon loops, trolley, pulley block, and hook stay sharp against bright backdrops.
- **Exterior Equipment & Flanks:** Closed right bay riveted double steel doors with clean non-coplanar stiffeners, 2 pairs of timber/iron wheel-alignment ramps, 8 grounded ribbed diesel barrels, right cantilevered mullioned-glass observation booth with caged roof access ladder, rear twin swept insulated vertical pipes/service door/junction box, and left double utility door/louver/twin transformer cabinets all pass 360° inspection.
- **Dual L-Configured Pipe Sockets (`-X` & `-Z`):** Leaves the front dual arched bays/gantry hoist and `+X` cantilevered observation booth/caged ladder 100% untouched. Removes the rear center service door (`b_door_*`, retaining front bays + `-X` double utility door) and lowers `l_tx_pipe_1` turn height to `0.60 m` (`156 mm` clear below the `-X` pipe flange), seating poured-concrete bulkheads (`conc_match`/`conc_base_match = (3.65, 3.28, 2.70)`, `-2.9%..+0.9%` vs wall concrete), steel backing plates, saddles, 12-bolt flanges, and pitch soot-black bores cleanly with zero clipping or ghost door bleed.
- **Roof & Snow Calibration:** Dark weathered gunmetal iron parapet coping, exhaust cowls, HVAC plenum, observation booth shed roof, and bulkhead caps stay matte (`0.920`) with zero blank-white metal artifacts; sculpted organic snow drifts tuck cleanly behind plinth edges (rear `snow_pl_B2` trimmed to `X >= 0.58 m` clear of `man_base_B`) and parapet corners.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly & Universal Pipe Integration

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Dual L-Configured Ground Sockets (`isPipelineNode: true`, `Y = 0.880 m`, `r_out = 0.270 m` 12-bolt flange, `r_bore = 0.156 m`):**
  - **`-X` intake port (`X = -1.800 m, Z = 0.000`):** Mates bolt-to-bolt (`6 mm` gasket kiss) via `#6 bld_heated_pipe` (`-2.740`) → `#7 bld_valve` (`-4.614`) → `#5 bld_pipe` (`-6.488`) → `#13 bld_snowplow_garage` (`-9.488`, `±2.060 m`), drawing `0.14 Diesel/s` into the `20 L` tank for `+22°C` internal warmth.
  - **`-Z` rear branch port (`X = 0.000, Z = -1.390 m`, rotated `90°`):** Mates bolt-to-bolt via `#6 bld_heated_pipe` (`-2.330`) → `#5 bld_pipe` (`-4.204`) → `#8 bld_reserve_tank` (`-7.204`, `±2.060 m`), keeping the `+X` observation booth and front vehicle bays open.
- **Operational Context:** Staged with `#18 bld_tech_school`, `veh_snowplow`, `veh_halftrack`, `cit_driver`, and `cit_worker` units (`ASSET_CONNECTED_OK count=14`).
