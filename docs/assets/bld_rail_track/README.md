# Rail Track Segment (`bld_rail_track`)

- **Asset #:** 21 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingRailTrack = 44`
- **Localization Key:** `SIM_BLD_RAIL_TRACK` (`"Armored Rail"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Heavy armored trains require unbroken, frost-hardened rail corridors across the frozen tundra. Each Rail Track Segment forms a modular `1.0 m` track tile that links Train Stations and patrol routes—and serves as a strategic sabotage and repair chokepoint during frontier warfare.

## What It Does

- Laid sequentially along X-axis corridors (`SimulationWorld.LayRailLine`, 1-tile spacing) to form continuous transit paths for Armored and Consortium Trains (`M5WarfareAndDiplomacySystem.cs:66`).
- Destroying any segment into rubble halts train transit (`ArmoredTrainHalted`).
- Requires zero staff or fuel (`8 Steel` build cost, `6.0 Steel` salvage floor) and uses non-blocking linear collision clearance (`SpatialCollisionSystem.cs:23-31`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `8 Steel` | `BuildingCatalog.cs:191` |
| Wreck Salvage | `6.0 Steel` (`max(6, 8 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Staffing / Shifts | `0` staff · passive (`ShiftMode.TwoShifts24h`) | `BuildingCatalog.cs:191` |
| Fuel / Tank | `0` (`isPipelineNode: false`, `LogisticsPriority.Normal`) | `BuildingCatalog.cs:191` |
| Rail Transit Role | Modular `1.0 m` corridor tile; sabotage halts trains | `SimulationWorld.cs:1006`, `M5WarfareAndDiplomacySystem.cs:66` |
| Collision Profile | Linear passable infrastructure (`halfW=0, halfD=0`) | `SpatialCollisionSystem.cs:23-31` |

## Rail Coherence Note

Built for seamless end-to-end welding with Asset `#20` (`bld_train_station`): exact `Y=±0.420 m` rail gauge, exact `Z=0.240 m` railhead top height, matching `Y=±0.880 → ±0.720 m` crushed-gravel ballast trapezoid, and `X ∈ [-0.505, +0.505] m` (`5 mm` overlap margin per tile to prevent daylight seams).

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_rail_track.py`](../../../tools/assets/studio/hero_bld_rail_track.py)
- **Live Mesh:** `src/game/assets/meshes/bld_rail_track.glb` (`882,268` bytes / `861.6 KB` / `0.84 MB`, `2,004` tris, non-emissive)
- **Material & Attributes:** `StudioHero_bld_rail_track_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.505, 0.000, -0.965)` · `max=(0.505, 0.240, 0.934)` · `size=(1.010, 0.240, 1.899)` (strictly grounded at `Y=0.000`)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.856`) · `2048×2048` UV pos/nrm `valid_pct=73.0%`
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9873`, `gain=[1.000, 1.000, 1.000]`, `covered=118,616`
  - `right`: `iou=0.9625`, `gain=[0.978, 1.173, 1.220]`, `covered=134,325`
  - `back`: `iou=0.9912`, `gain=[0.978, 1.045, 1.043]`, `covered=114,163`
  - `left`: `iou=0.9223`, `gain=[0.957, 1.146, 1.164]`, `covered=132,627`
  - `top`: `iou=0.9997`, `gain=[0.879, 1.022, 1.218]`, `covered=831,013`
- **Projection & PBR Calibration:**
  - `coverage_pct=36.04%` · `v2_fallback_gain=[0.850, 0.850, 0.850]`
  - `lid_orm_median=[0.502, 0.9608, 0.0035]` (dead-matte ballast, sleepers & snow; brushed steel railheads retain subtle metallic sheen)
  - `emit_max_rgb=null` (non-emissive)
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=35` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=451163 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.343`, `avg_ms=0.276 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Silhouette & Top-Down Snow Alignment:** After tinting the near-white bottom snow strip of `paint_top.jpg` into cool icy Arctic snow (`RGB(208, 220, 230)`), `top` IoU snapped to `0.9997` (`paint_bbox == clay_bbox = [281, 78, 743, 946]`), completely eliminating front-slope sleeper bleed across all four quadrants.
- **Rails, Sleepers & Hardware:** Alternating creosote-brown timber sleepers (`X=±0.333`) and precast grey concrete center tie (`X=0.000`), rusted bolted dark-iron tie-plates/clips/spikes, mid-span bolted rail-web fishplates, and twin brushed cold-steel I-section rails read razor-sharp at 1080p AA across `FRONT`, `SIDE +X/-X`, `BACK`, and `3/4 HERO`.
- **Ballast & Snow Integration:** Crushed-grey gravel cut end-faces and upper shoulder stones integrate smoothly against matte icy Arctic snow drifts (`roughness=0.961`), ready to tile end-to-end with zero cracks.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Modular Rail Corridor & Rolling Stock Integration

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Modular `#21 ↔ #21` End-to-End Welds (`1.0 m` pitch, `X ∈ [-0.505, +0.505]`):** `13` contiguous east corridor tiles (`-2.500..+9.500`), `3` west corridor tiles (`-8.860..-10.860`), and `10` parallel Consortium spur tiles (`-4.500..+4.500` at `Z = -5.500`) tile cleanly with continuous ballast slopes, alternating timber/concrete sleepers, tie-plates, clips, fishplates, brushed steel railheads, and outer Arctic snow drifts (zero daylight cracks).
- **Hub Parity Weld (`#20 bld_train_station` ↔ `#21`):** Station centered at `[-5.680, 0.000, 0.000]` welds seamlessly on both flanks (`-8.360` / `-3.000 m`) with matched `±0.420 m` gauge, `Y = 0.240 m` railhead top height, ballast tone (`-0.4%`), and alternating sleeper rhythm.
- **Rolling Stock Seating (Both Factions):** `#36 veh_armored_train` (`[+4.600, 0.240, 0.000]`) and `#37 veh_consortium_train` (`[0.000, 0.240, -5.500]`) share identical contact wheel gauge (`|Z| ∈ [0.365, 0.456] m`) and sit flush on `#21`'s `Y = 0.240 m` steel railheads.
- **Operational Context:** Staged with `#20`'s `+Z` fuel line (`#6 bld_heated_pipe` → `#5 bld_pipe` → `#1 bld_boiler`), `2` `cit_worker` units, and `veh_snowplow` (`ASSET_CONNECTED_OK count=35`).
