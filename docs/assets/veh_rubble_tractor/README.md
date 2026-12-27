# Rubble Tractor (`veh_rubble_tractor`)

- **Asset #:** 31 / 49 (**third vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleRubbleTractor = 41` (`CoreComponents.cs:88`)
- **Localization Key:** `SIM_VEH_TRACTOR` (`"Rubble Tractor"`, `strings.csv:155`, `LocalizationTable.cs:117`)
- **Orientation Convention:** **`+X` Forward** · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Artillery strikes, raids, and structural collapses leave shattered concrete ruins clogging buildable district lots. The Rubble Tractor is the colony's heavy dieselpunk salvage bulldozer, dramatically speeding up ruin clearance so workers can reclaim steel scrap or rebuild vital infrastructure before the next blizzard.

## What It Does

- Produced by the `BuildingDualFactory` in **Civil Mode** (`df.MilitaryMode == 0`): caps at `< 2` active tractors, advancing `+3.5 %/s` while draining `0.10 Steel/s` (`>= 0.3 * dt` Steel check), spawning at `(CurrX + 2, CurrY + 2)` (`CombatAndDestructionSystem.cs:230-244`). One initial tractor spawns at `(-1.8, 4.5)` (`SimulationWorld.cs:852`).
- Civilian heavy engineering crawler (`IsMilitarySelectable = 0`) with `110 HP`, `50 / 50 L` `AdditiveDiesel` tank, and `4.5` tiles/s speed (`SimulationWorld.cs:690-704`).
- Within `4.5` tiles of a `BuildingRuined` tile (`IsTractorNear`), accelerates `Cannibalize` salvage from `18 %/s` → **`32 %/s`** (`+78%`) and `Reconstruct` rubble clearing from `6 %/s` → **`22 %/s`** (`3.67×`) (`CombatAndDestructionSystem.cs:367-416`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Spawner / Cap | `BuildingDualFactory` (Civil Mode) · `< 2` active · `+3.5 %/s`, `-0.10 Steel/s` | `CombatAndDestructionSystem.cs:230-244` |
| Vehicle Profile | `110 HP` · `50 / 50 L` `AdditiveDiesel` · `4.5` tiles/s · `IsMilitarySelectable = 0` | `SimulationWorld.cs:690-704` |
| Ruin Clearing Boost | `4.5`-tile aura · `Cannibalize`: `18 → 32 %/s` (`+78%`) · `Reconstruct`: `6 → 22 %/s` (`3.67×`) | `CombatAndDestructionSystem.cs:367-416` |
| Collision Radius | `1.20 m` (shared non-tank vehicle radius) | `SpatialCollisionSystem.cs:67` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_rubble_tractor.py`](../../../tools/assets/studio/hero_veh_rubble_tractor.py)
- **Live Mesh:** `src/game/assets/meshes/veh_rubble_tractor.glb` (`2,218,288` bytes / `2,166.3 KB` / `2.12 MB`, `6,844` tris)
- **Material & Attributes:** `StudioHero_veh_rubble_tractor_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.270, 0.000, -0.764)` · `max=(1.340, 1.379, 0.764)` · `size=(2.610, 1.379, 1.528)` (grounded at `Y=0.000`, matches legacy `2.663 × 1.376 × 1.594 m`)
- **UV Packing & Guide Bake:** `uv_utilization=62.3%` (`span=1.051`) · `2048×2048` UV pos/nrm `valid_pct=89.7%`
- **5-View Silhouette IoU & Luminance Match:**
  - `front` (right profile): `iou=0.9570`, `gain=[1.000, 1.000, 1.000]`, `covered=154,455`
  - `right` (true front): `iou=0.9780`, `gain=[0.820, 0.820, 0.820]`, `covered=498,849`
  - `back` (left profile): `iou=0.9634`, `gain=[1.022, 1.025, 1.028]`, `covered=152,687`
  - `left` (true rear): `iou=0.9787`, `gain=[1.022, 1.000, 1.000]`, `covered=252,759`
  - `top` (top-down): `iou=0.9892`, `gain=[0.844, 0.820, 0.820]`, `covered=465,570`
- **Projection, ORM & Emissive Calibration:**
  - `coverage_pct=33.04%` · `v2_fallback_gain=[0.872, 0.850, 0.850]`
  - `lid_orm_median=[0.8745, 0.860, 0.100]` (satin-matte weathered ochre/gunmetal steel finish)
  - `emit_lit_px=587` · `emit_max_rgb=[0.878, 0.580, 0.173]` · `p95=[0.878, 0.580, 0.173]` · `mean=[0.549, 0.362, 0.108]` (warm orange-amber roof beacon + warm tungsten halogen headlights after Fix-Before-Presenting tint pass `emit_tint_srgb=[1.0, 0.66, 0.20]`)
- **Legacy Cleanup:** Pruned all 6 orphaned `veh_rubble_tractor_texture_*` files + `.import`s and cleared UID/import cache (`ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`).
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=468977 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.349`, `avg_ms=0.274 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Hard-Surface & Weathering Parity:** Curved concave bulldozer moldboard with scraped bare-steel lower edge and localized frost crust (zero rear-rib poke-through), 9 forged ground-contact teeth, crisp open vertical spill-guard bar rack, twin heavy outer push-arms and hydraulic lift rams with bright piston rods, 32-cleat crawler tracks with bolted drive sprockets/idlers/6 bogies/2 carrier rollers, weathered chipped ochre-yellow radiator nose/hood/saddle tanks/bulkhead, horizontal radiator louvers, detailed greasy open diesel engine bay, curved soot-blackened exhaust stack and mushroom air cleaner, 4-post tubular ROPS cage with clean open rear/side protective grille bars (zero white halos), and raised twin-shank forward-hooking C-claw rear ripper match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles.
- **Beacon & Headlight Lighting:** Pass-2 emission calibration (`emit_tint_srgb=[1.0, 0.66, 0.20]`, `emit_strength_scale=0.88`) resolved the initial pale-cream wash so the roof warning beacon glows rich orange-amber and both nose headlights emit warm tungsten halogen with zero bleed.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Context — Ruin Salvage & Dual Factory Operations

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **No External Pipe Socket or Turret (Self-Contained Engineering Vehicle):** `veh_rubble_tractor` interacts operationally via its `4.5`-tile salvage aura (`Cannibalize` `18 → 32 %/s`, `Reconstruct` `6 → 22 %/s` / `3.67×`), produced by `#27 bld_dual_factory` in Civil Mode (cap `< 2`).
- **Live Salvage Yard & Fuel Spine (`ASSET_CONNECTED_OK count=15`):** Foreground hero tractor angled into the shattered concrete rubble breach of `#22 bld_ruined`, paired with a second unit exiting `#27 bld_dual_factory` tied to the `Y = 0.880 m` diesel spine (`#8 bld_reserve_tank` → `#6 bld_heated_pipe` → `#7 bld_valve` → factory → `#6 bld_heated_pipe` → `#5 bld_pipe` → `#1 bld_boiler`), flanked by `#9 bld_housing` and 4 salvage-crew citizens (`cit_engineer`, `cit_driver`, two `cit_worker`s) showing human-to-machine scale.
