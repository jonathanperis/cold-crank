# Ammo Factory (`bld_ammo_factory`)

- **Asset #:** 26 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingAmmoFactory = 36`
- **Localization Key:** `SIM_BLD_AMMO_FACTORY` (`"Ammo Factory"`; build button `strings.csv:39` `"Ammo Fac (45)"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Every Bunker, Soldier, and armored vehicle burns physical ammunition during nomad raids. The Ammo Factory converts Steel and contested Chemicals into live ammunition rounds, forcing a hard economy tradeoff against Additive Refinery diesel winterization (`Invariant #5`).

## What It Does

- Built for `45 Steel` (`20.25 Steel` wreck salvage) staffed by `2` Workers + `1` Engineer (`ShiftMode.TwoShifts24h`), consuming `0.22 L/s` diesel (`25 L` tank, `isPipelineNode: true`, `LogisticsPriority.Critical`).
- Produces `0.85 Ammo/s` (`0.7×` if `Damaged`) consuming `0.35 Chem + 0.20 Steel` per Ammo up to a `250` stockpile; pushes `AlertKind.AmmoLow` below `8` Ammo.
- Secondary blast hazard: collapsing while `Ammo >= 5` consumes up to `12` Ammo and deals `35` HP area damage within `5.0` tiles (`dSq <= 25f`).
- Serves as a valid `IsNearSupply` ammo resupply anchor and provides `+22 °C` sheltered warmth (floored at `-1 °C`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `45 Steel` (`strings.csv:39`: `"Ammo Fac (45)"`) | `src/ColdCrank.Simulation/Data/BuildingCatalog.cs:176-179` |
| Wreck Salvage | `20.25 Steel` (`max(6, 45 × 0.45)`) | `CombatAndDestructionSystem.cs:96` |
| Staffing & Fuel | `2` Workers + `1` Engineer (`ShiftMode.TwoShifts24h`) · `0.22 L/s` diesel · `25 L` tank · `isPipelineNode: true` · `LogisticsPriority.Critical` | `BuildingCatalog.cs:176-179` |
| Output & Inputs | `0.85 Ammo/s` (`0.7×` if `Damaged`), `0.35 Chem + 0.20 Steel` per Ammo, `250` cap · `AlertKind.AmmoLow` `< 8` Ammo | `CombatAndDestructionSystem.cs:162-190` |
| Secondary Blast Hazard | Collapse with `Ammo >= 5`: `−12` max Ammo, `35` HP damage within `5.0` tiles (`dSq <= 25f`) | `CombatAndDestructionSystem.cs:135-151` |
| Supply & Shelter | Valid `IsNearSupply` anchor · `+22 °C` warmth (`>= -1 °C` floor) | `CombatAndDestructionSystem.cs:496, 663`, `CitizenRoutineSystem.cs:374-382` |
| Collision Half-Extents | `halfW = 2.15 m`, `halfD = 2.15 m` | `SpatialCollisionSystem.cs:49-52` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_ammo_factory.py`](../../../tools/assets/studio/hero_bld_ammo_factory.py)
- **Live Mesh:** `src/game/assets/meshes/bld_ammo_factory.glb` (`2,121,852` bytes / `2,072.1 KB` / `2.02 MB`, `8,614` tris)
- **Material & Attributes:** `StudioHero_bld_ammo_factory_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.654, 0.000, -2.121)` · `max=(1.677, 3.160, 2.003)` · `size=(3.331, 3.160, 4.124)` (strictly grounded at `Y=0.000`, inside `±2.15 m` collision bounds; dual through-line furnace fuel manifolds at `X_mating=±1.360 m`, `Y=0.880 m`, `Z=-1.460 m`, `12 mm` proud hex bolts)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.927`) · `2048×2048` UV pos/nrm `valid_pct=85.1%` + `protected_boxes` isolating both `-X` and `+X` furnace fuel manifolds
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9764`, `gain=[1.000, 1.000, 1.000]`, `covered=175,170`
  - `right`: `iou=0.9132`, `gain=[0.965, 0.948, 1.000]`, `covered=249,629`
  - `back`: `iou=0.9702`, `gain=[1.220, 1.220, 1.220]`, `covered=189,011`
  - `left`: `iou=0.9147`, `gain=[0.965, 0.948, 0.983]`, `covered=248,811`
  - `top`: `iou=0.9722`, `gain=[0.870, 0.820, 0.820]`, `covered=387,767`
- **Projection, ORM, Parity & White-Leak Fix:**
  - `coverage_pct=31.04%` · `v2_fallback_gain=[0.850, 0.850, 0.850]`
  - `lid_orm_median=[0.502, 0.930, 0.0029]` (matte snow-covered pitched roofs, ridge monitor cap & plinth drifts)
  - Cast-iron furnace parity: `man_plate` `0.291` / `man_post` `0.290` vs `furn_side` `0.272` (`+7.1% / +6.8%`, `0.019` sRGB diff — visually seamless across 360°)
  - Smokestack white-leak fix: `white_leak_luma=0.36, white_leak_v2_max=0.16` (linear-space gate) eliminated hidden `-Y` stack background bleed from `9,153 px → 0 px` out of `99,300` texels
  - `emit_lit_px=3,559` · `emit_max_rgb=[0.816, 0.412, 0.082]` · `p95=[0.776, 0.392, 0.078]` · `mean=[0.611, 0.308, 0.062]` (molten tungsten-amber ajar door interior, hooded lamp & front/mid clerestory bays; rear bays cold/unlit)
- **Legacy Cleanup:** Pruned 6 orphaned files (`bld_ammo_factory_texture_diffuse.png{,.import}`, `bld_ammo_factory_texture_normal.png{,.import}`, `bld_ammo_factory_texture_metallic-texture_roughness.png{,.import}`) + cleared UID/import cache with zero missing-resource errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=459445 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.349`, `avg_ms=0.286 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Hall Silhouette & Details:** Cruciform stepped concrete foundation, 3-riser front loading apron, 4 sloped counterfort buttresses per flank, weathered board-formed poured concrete with tie-rod dimples and freeze-thaw drips, ajar cross-braced riveted sliding blast doors with overhead steel track, centered hooded amber bulkhead lamp, 5 stacked slatted timber/iron munitions crates, louvered ridge monitor, snow-blanketed side aisle roofs, rear riveted cast-iron furnace annex with twin bolted square hatches and lowered side hatches clearing the manifolds, and tall tapered banded cylindrical smokestack (`0 px` white-leak) with soot-black hollow bore all match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero Z-fighting, zero white halos, and zero plastic sheen.
- **Dual Furnace Fuel Manifolds:** Symmetrical cast-iron through-line manifolds (`X_mating=±1.360 m`, `Y=0.880 m`, `Z=-1.460 m`) bolt flush into the furnace annex with riveted bulkhead plates, grounded steel saddle piers seated on `plinth_rear`, twin angled knee-brace gussets, universal 12-bolt circular collars, pitch soot-black hollow bores, top crimson spoked shutoff handwheels, and directional brass pressure gauges with readable dark needles (`+X` faces front 3/4 HERO, `-X` faces rear `yaw=180°`).
- **Glazing & Lighting:** Front and middle clerestory bays glow warm molten amber (`p95=[0.776, 0.392, 0.078]`), while rear clerestory bays remain dark cold wired glass (`#1A222B`) and the rear furnace wall carries zero glows.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Dual Through-Line Furnace Feed & Munitions Yard

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **`-X` Boiler Supply Line (`Y=0.880 m`, `Z=-1.460 m`, `X_mating=-1.360 m`):** `#6 bld_heated_pipe` (`-2.294`) → `#7 bld_valve` (`-4.162`) → `#5 bld_pipe` (`-6.030`) → `#1 bld_boiler` (`-8.764`), zero-gap bolted flange welds.
- **`+X` Reserve Tank Continuation Line (`Y=0.880 m`, `Z=-1.460 m`, `X_mating=+1.360 m`):** `#6 bld_heated_pipe` (`+2.294`) → `#5 bld_pipe` (`+4.162`) → `#8 bld_reserve_tank` (`+7.156`), zero-gap bolted flange welds.
- **Munitions Yard & Defense Context (`ASSET_CONNECTED_OK count=15`):** Staged with `veh_halftrack` (`[3.850, 0, 3.600]`), `#23 bld_bunker` (`[-6.400, 0, 4.400]`), `cit_engineer`, 2 `cit_worker` units, and 2 `cit_soldier` guards.
