# Barracks (`bld_barracks`)

- **Asset #:** 24 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingBarracks = 34`
- **Localization Key:** `SIM_BLD_BARRACKS` (`"Barracks"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Frozen frontier skirmishes quickly drain standing militia. The Barracks provides the colony's hardened military training and resupply hub—converting Workers into disciplined Soldiers while doubling as a heated shelter and ammunition depot during perimeter raids.

## What It Does

- Trains Workers into `CitizenClass.Soldier` over `32 s` via `TrainingCenterComponent` (`SimulationWorld.cs:648-654`).
- Staffed by `1` Worker on `ShiftMode.OneShift12h`, drawing `0.10 L/s` diesel from its `20 L` pipeline-linked tank (`isPipelineNode: true`, `LogisticsPriority.Normal`).
- Acts as a physical ammunition resupply anchor (`IsNearSupply`, `CombatAndDestructionSystem.cs:496, 663`) and provides `+22 °C` sheltered workplace warmth (floored at `-1 °C`, `CitizenRoutineSystem.cs:376-382`).
- Costs `35 Steel` in `BuildingCatalog.cs:167` *(note: legacy UI label `strings.csv:37` currently reads `"Barracks (40)"` — source catalog is authoritative)* and yields `15.75 Steel` wreck salvage (`35 × 0.45`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `35 Steel` *(UI label `strings.csv:37` says `40`)* | `BuildingCatalog.cs:167-170` |
| Wreck Salvage | `15.75 Steel` (`max(6, 35 × 0.45)`) | `CombatAndDestructionSystem.cs:96` |
| Staffing / Shifts | `1` Worker · `ShiftMode.OneShift12h` | `BuildingCatalog.cs:168` |
| Fuel / Tank | `0.10 L/s` diesel · `20 L` tank (`isPipelineNode: true`) | `BuildingCatalog.cs:169-170` |
| Training Role | `CitizenClass.Soldier` · `32.0 s` duration | `SimulationWorld.cs:648-654` |
| Supply & Shelter | Valid `IsNearSupply` ammo anchor · `+22 °C` warmth (`>= -1 °C` floor) | `CombatAndDestructionSystem.cs:496, 663`, `CitizenRoutineSystem.cs:376-382` |
| Collision Half-Extents | `halfW = 2.15 m`, `halfD = 2.15 m` | `SpatialCollisionSystem.cs:49-52` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_barracks.py`](../../../tools/assets/studio/hero_bld_barracks.py)
- **Live Mesh:** `src/game/assets/meshes/bld_barracks.glb` (`3,055,624` bytes / `2,984.0 KB` / `2.91 MB`, `12,716` tris)
- **Material & Attributes:** `StudioHero_bld_barracks_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.862, 0.000, -1.402)` · `max=(1.843, 2.547, 1.629)` · `size=(3.705, 2.547, 3.031)` (strictly grounded at `Y=0.000`, inside `±2.15 m` collision bounds; dual L-sockets at `X_mating=-1.850 m` / `Z_mating=-1.390 m`, `Y=0.880 m`, `12 mm` proud hex bolts)
- **UV Packing & Guide Bake:** `uv_utilization=69.1%` (`span=0.998`) · `2048×2048` UV pos/nrm `valid_pct=96.0%` + `protected_boxes` isolating `-X` and `-Z` military fuel bulkheads
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9713`, `gain=[1.000, 1.000, 1.000]`, `covered=267,468`
  - `right`: `iou=0.9417`, `gain=[0.947, 0.914, 0.827]`, `covered=194,990`
  - `back`: `iou=0.9702`, `gain=[0.898, 0.868, 0.820]`, `covered=189,396`
  - `left`: `iou=0.9318`, `gain=[0.825, 0.820, 0.820]`, `covered=149,679`
  - `top`: `iou=0.9168`, `gain=[0.825, 0.820, 0.820]`, `covered=436,977`
- **Projection, ORM, Concrete Parity & Native Dual-Hue Emission:**
  - `coverage_pct=26.66%` · `v2_fallback_gain=[0.850, 0.850, 0.850]`
  - `lid_orm_median=[0.000, 0.930, 0.0029]` (dead-matte concrete roof deck, parapet rims & Arctic snow)
  - Monolithic concrete parity: `man_housing_L` `0.435` vs `left_wall_conc` `0.437` (`-0.7%`), `man_housing_B` `0.432` vs `back_wall_conc` `0.455` (`-5.1%`)
  - Native dual-hue emission (`emit_tint_srgb: null`, zero post-scripts): `total_lit=19,496` px — warm amber windows (`18,715` px, `p95=[0.737, 0.522, 0.235]`) + vivid aviation-red mast beacon (`781` px, `p95=[0.859, 0.357, 0.255]`)
- **Legacy Cleanup:** Zero orphaned textures; `uid_cache.bin` purged and reimported cleanly with zero UID/missing-file errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=454781 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.267 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Silhouette & Hard-Surface Details:** Battered corner buttresses, clear pilaster bays, cantilevered octagonal watchtower with bolted olive-drab armor skirt and tubular roof guardrail, recessed double-leaf blast doors under transom glazing, 3 vertical slit windows, flanking 3-course frosted sandbag barricades with barbed wire and stacked olive-drab ammo crates, rooftop louvered HVAC box with twin curved ducts, armored roof escape hatch, rear iron roof-access ladder, electrical box/conduits, and tapered steel lattice radio mast all match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero Z-fighting and zero white-halo bleed.
- **Dual L-Socket Military Fuel Bulkheads:** `-X` (`X_mating=-1.850 m`) and `-Z` (`Z_mating=-1.390 m`) center-bay fortified bulkheads integrate flush between pilasters with lower olive-drab 3-slat louver plates, `-0.7%`/`-5.1%` concrete parity, bolted iron faceplates, twin angled steel gusset struts grounding the `Y=0.880 m` saddle cradle, pitch soot-black hollow bores, and a `-X` brass pressure gauge (readable dark needle) + crimson spoked shutoff handwheel on the rear bulkhead. Zero clipping with doors, windows, ladder, or conduits.
- **Native Dual-Hue Emission:** `emit_tint_srgb: null` paired with calibrated `win_warm`/`beacon_red` materials renders molten amber windows (`p95=[0.737, 0.522, 0.235]`) and a vivid aviation-red mast-tip beacon (`p95=[0.859, 0.357, 0.255]`) cleanly with zero post-scripts.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Dual L-Socket Military Heating & Compound

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **`-X` Diesel Heating Line (`Y=0.880 m`, `X_mating=-1.850 m`):** `#6 bld_heated_pipe` (`-2.784`) → `#7 bld_valve` (`-4.652`) → `#5 bld_pipe` (`-6.520`) → `#1 bld_boiler` (`-9.254`), zero-gap bolted flange welds.
- **`-Z` Reserve Supply Line (`Y=0.880 m`, `Z_mating=-1.390 m`, `rot_deg: 90`):** `#6 bld_heated_pipe` (`-2.324`) → `#5 bld_pipe` (`-4.192`) → `#8 bld_reserve_tank` (`-7.186`), zero-gap bolted flange welds.
- **Compound Context:** Staged with `#23 bld_bunker`, `veh_halftrack`, 4 `cit_soldier` in drill formation, and `cit_worker` (`ASSET_CONNECTED_OK count=15`).
