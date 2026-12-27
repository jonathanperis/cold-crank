# Ruined Building (`bld_ruined`)

- **Asset #:** 22 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingRuined = 38`
- **Localization Key:** `SIM_BLD_RUIN` (`"Ruin"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

In Cold Crank, destroyed infrastructure never simply vanishes into empty snow. Collapsed structures remain as persistent urban scars that write physical rubble into the terrain grid, preserve district memory, provide tactical cover, and force players to decide whether to clear, salvage, rebuild, or fortify each bombed shell.

## What It Does

- Replaces any collapsed building via `CombatAndDestructionSystem.CollapseBuildingIntoRuin`, switching `DefId` to `VisualKind.BuildingRuined`, setting `CurrentHp = 0`, `Band = IntegrityBand.Ruin`, and `Flags = BuildingFlags.IsRubble | BuildingFlags.HasBlueprint`.
- Writes `RubbleLevel = 200` onto `SurfaceGrid` (providing cover and impeding heavy vehicles) and disables heat emission (`Active = 0`, marking thermal chunks dirty).
- Attaches a `RubbleComponent` recording `OriginalDefId`, `SalvageSteel`, `Priority`, and player/district `RuinDestiny` (`Reconstruct`, `Cannibalize`, or `FortifyBunker`).
- Triggers a proportional `ChemicalFireComponent` strictly when stored diesel volume is `>= 8.0 L` (`dur = min(90s, dieselVol × 0.45)`, `radius = clamp(ceil(dieselVol / 25), 2, 6)`), and triggers a secondary blast if an Ammo Factory collapses with `Ammo >= 5`.
- Excluded from enemy raider/radar targeting (`RivalNomadAISystem.cs:104`, `VisibilityAndRadarSystem.cs:51`) and from active building collision loops (`SpatialCollisionSystem.cs:178, 303, 358, 532`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Visual Kind / Sim ID | `VisualKind.BuildingRuined = 38` · `SIM_BLD_RUIN` (`"Ruin"`) | `CoreComponents.cs:85`, `LocalizationTable.cs:111` |
| State Transition | `Band = IntegrityBand.Ruin` · `Flags = IsRubble \| HasBlueprint` | `CombatAndDestructionSystem.cs:68-71` |
| Surface Grid Write | `SurfaceCell.RubbleLevel = 200` (`DirtySurface = true`) | `CombatAndDestructionSystem.cs:80-85` |
| Wreck Salvage | `max(6.0, SteelCost × 0.45)` Steel | `CombatAndDestructionSystem.cs:96` |
| Ruin Destinies | `Reconstruct (0)`, `Cannibalize (1)`, `FortifyBunker (2)` | `M3Components.cs:6-11` |
| Clearing / Rebuilding | Workers (slow T1) or Tractors (fast T2) clear; Engineers + Steel rebuild | `M3Components.cs:17-18` |
| Chemical Fire Rule | Only if `dieselVol >= 8f` (`0` fire below `8 L`) | `CombatAndDestructionSystem.cs:111-129` |
| Targeting & Collision | Excluded from radar/raider target scans and active building collision loops | `VisibilityAndRadarSystem.cs:51`, `RivalNomadAISystem.cs:104`, `SpatialCollisionSystem.cs:178, 303, 358, 532` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_ruined.py`](../../../tools/assets/studio/hero_bld_ruined.py)
- **Live Mesh:** `src/game/assets/meshes/bld_ruined.glb` (`3,852,672` bytes / `3,762.4 KB` / `3.67 MB`, `5,044` tris, non-emissive)
- **Material & Attributes:** `StudioHero_bld_ruined_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.602, 0.000, -1.571)` · `max=(1.577, 2.271, 1.579)` · `size=(3.179, 2.271, 3.150)` (strictly grounded at `Y=0.000`)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.944`) · `2048×2048` UV pos/nrm `valid_pct=89.0%` (using 2 contiguous sculpted rubble mounds + 18 angular slabs instead of loose icospheres)
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9796`, `gain=[1.000, 1.000, 1.000]`, `covered=148,749`
  - `right`: `iou=0.9580`, `gain=[1.000, 1.018, 1.000]`, `covered=144,687`
  - `back`: `iou=0.9785`, `gain=[0.963, 0.965, 0.966]`, `covered=148,785`
  - `left`: `iou=0.9679`, `gain=[0.928, 0.948, 0.950]`, `covered=180,305`
  - `top`: `iou=0.9974`, `gain=[1.080, 1.116, 1.113]`, `covered=310,386`
- **Projection & PBR Calibration:**
  - `coverage_pct=22.17%` · `v2_fallback_gain=[1.300, 1.300, 1.300]`
  - `lid_orm_median=[0.251, 0.930, 0.0029]` (dead-matte fractured concrete, soot & icy Arctic snow)
  - `emit_max_rgb=null` (strictly non-emissive dead ruin)
- **Legacy Cleanup:** Pruned 6 orphaned files (`bld_ruined_texture_diffuse.png{,.import}`, `bld_ruined_texture_normal.png{,.import}`, `bld_ruined_texture_metallic-texture_roughness.png{,.import}`) + cleared UID/import cache with zero missing-resource errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=13` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=451163 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.281 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Blast Silhouette & Open-Through Depth:** Jagged diagonal corner breach (`FRONT` / `SIDE +X`), central V-shaped rear blast breach (`BACK`), lower-left ground breach (`SIDE -X`), open roof cavity with 3 tucked jagged roof-slab corners, crossing steel I-beams, diagonal fallen girders, tilted interior concrete slab, and bent protruding rebar all match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` with zero white-halo bleed on open gaps and zero Z-fighting.
- **Material & Weathering Cohesion:** Board-formed concrete tie-rod dimples, hairline blast cracks, heavy charcoal soot smudges around windows/breaches, dark corroded burnt-rust steel girders/mullions/rebar, and cool icy Arctic packed snow skirts (`#CBD7E0–#DCE5EC`, matte `roughness=0.930`) stay remarkably consistent across all 5 orthographic projections and rear `3/4 HERO`.
- **Lighting & Non-Emissive Discipline:** Clean directional daylight casts sharp structural beam and mullion shadows through the ruined shell onto the ground plane with zero artificial glows, embers, or glossy plastic sheen.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Context — Bombed District, Clearing & Tactical Cover

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Disconnected Dead Shell (`isPipelineNode: false`, `Active = 0`, `RubbleLevel = 200`):** Never couples to live diesel sockets; surviving district heating lines physically bypass the collapsed block (`bld_boiler` → `bld_heated_pipe` → `bld_valve` → `bld_pipe` → `bld_heated_pipe` → `bld_canteen` along `Z = +5.600`, zero-gap `Y = 0.880 m` welds).
- **Clearing, Salvage & Tactical Cover:** Staged with `veh_rubble_tractor` (`[2.750, 0.000, 2.250]`, angled at the breached corner rubble), `cit_engineer` (rebuild), `cit_worker` (T1 clearing), `cit_militia` (rear V-breach cover, `InCover = 1`), and two intact `bld_housing` blocks (`ASSET_CONNECTED_OK count=13`).
