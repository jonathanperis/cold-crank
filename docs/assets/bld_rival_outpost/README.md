# Rival Outpost (`bld_rival_outpost`)

- **Asset #:** 28 / 49 (**final building — 28 / 28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingRivalOutpost = 45`
- **Localization Key:** `SIM_BLD_RIVAL_OUTPOST` (`"Rival Outpost"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Confronting rival factions across the frozen frontier does not have to end in scorched-earth rubble. The Rival Outpost anchors hostile territory with diesel supply dependence, rewarding players who either starve its fuel line or cripple its garrison for an intact capture and refugee windfall.

## What It Does

- Catalog entry costs `80 Steel` (`36.0 Steel` wreck salvage) with `0.25 L/s` diesel burn, `40 L` tank, `isPipelineNode: true`, and `LogisticsPriority.Critical` (`BuildingCatalog.cs:195-198`).
- Spawned for enemy `factionId: 2` (`SimulationWorld.cs:1032`, `InfiniteFrontierSystem.cs:76,92`); drains `0.20 L/s` diesel from its reservoir until either fuel-starved (`<= 1.0 L`) OR weakened (`<= 35%` HP) with friendly combat units within `18` tiles (`M5WarfareAndDiplomacySystem.cs:490-509`).
- On `CaptureOutpostIntact`: flips the outpost and intact rival buildings within `16` tiles to player faction `0`, restores at least `15 L` diesel, subjugates the rival faction at `100` standing, absorbs `+4` Worker refugees (`morale = 42`), unlocks `RivalOutpostCapturedIntact` (`ACH_OUTPOST_INTERDICTED`), pushes `AlertKind.OutpostInterdicted`, and awards `+40%` Infinite Frontier progress (`M5WarfareAndDiplomacySystem.cs:528-583`, `InfiniteFrontierSystem.cs:128,142`).
- Provides `+22 °C` sheltered warmth (floored at `-1 °C`) when fueled (`CitizenRoutineSystem.cs:374-382`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `80 Steel` | `src/ColdCrank.Simulation/Data/BuildingCatalog.cs:195-198` |
| Wreck Salvage | `36.0 Steel` (`max(6, 80 × 0.45)`) | `CombatAndDestructionSystem.cs:96` |
| Fuel & Pipeline | `0.25 L/s` diesel · `40 L` tank · `isPipelineNode: true` · `LogisticsPriority.Critical` (`ShiftMode.TwoShifts24h`) | `BuildingCatalog.cs:195-198` |
| Enemy Drain & Capture | `factionId: 2` drains `0.20 L/s`; capture on `<= 1.0 L` OR `<= 35%` HP w/ friendly unit `<= 18` tiles | `M5WarfareAndDiplomacySystem.cs:490-509` |
| Capture Reward | Flips rival buildings `<= 16` tiles · subjugates faction (`100` standing) · `+4` Worker refugees (`42` morale) · `ACH_OUTPOST_INTERDICTED` · `+40%` Frontier | `M5WarfareAndDiplomacySystem.cs:528-583`, `InfiniteFrontierSystem.cs:128,142`, `SimBridgeNode.cs (render/mount helpers)` |
| Shelter Warmth | `+22 °C` warmth (`>= -1 °C` floor) when fueled | `CitizenRoutineSystem.cs:374-382` |
| Collision Half-Extents | `halfW = 2.15 m`, `halfD = 2.15 m` | `SpatialCollisionSystem.cs:49-52` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_rival_outpost.py`](../../../tools/assets/studio/hero_bld_rival_outpost.py)
- **Live Mesh:** `src/game/assets/meshes/bld_rival_outpost.glb` (`2,254,564` bytes / `2,201.7 KB` / `2.15 MB`, `9,692` tris)
- **Material & Attributes:** `StudioHero_bld_rival_outpost_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.800, 0.000, -1.862)` · `max=(1.800, 3.225, 1.800)` · `size=(3.600, 3.225, 3.662)` (strictly grounded at `Y=0.000`, inside `±2.15 m` collision bounds; watchtower crown `3.225 m` matches legacy `3.219 m`; fortified rear `-Z` fuel intake bulkhead at `Z_mating=-1.850 m`, `Y=0.880 m`, `X=0.000`, `12 mm` proud hex bolts)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.934`) · `2048×2048` UV pos/nrm `valid_pct=81.2%` + `protected_boxes` isolating both the rear fuel intake bulkhead and relocated 3-barrel fuel drum rack
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9881`, `gain=[1.000, 1.000, 1.000]`, `covered=233,053`
  - `right`: `iou=0.9427`, `gain=[0.910, 1.000, 0.982]`, `covered=232,001`
  - `back`: `iou=0.9880`, `gain=[0.893, 0.946, 0.913]`, `covered=168,088`
  - `left`: `iou=0.9465`, `gain=[0.820, 0.820, 0.836]`, `covered=230,822`
  - `top`: `iou=0.9850`, `gain=[0.820, 0.820, 0.820]`, `covered=496,229`
- **Projection, ORM, Parity & Emissive Calibration:**
  - `coverage_pct=30.99%` · `v2_fallback_gain=[0.850, 0.850, 0.850]`
  - `lid_orm_median=[0.3765, 0.930, 0.0029]` (matte watchtower roof cap, parapet rims, concrete roof deck & plinth drifts)
  - Monolithic concrete & iron parity: `man_housing_B` `0.508` vs `citadel_conc` `0.506` (`+0.3%`); `man_plate_B` `0.302` (`+5.7%`) / `man_post_B` `0.299` (`+4.4%`) vs `wt_iron` `0.286`
  - White-leak cleanup: `white_leak_luma=0.38, white_leak_v2_max=0.16` cleared watchtower (`227 px → 0 px`) and exhaust flue (`8 px → 0 px`)
  - `emit_lit_px=6,695` · `emit_max_rgb=[0.855, 0.216, 0.071]` · `p95=[0.561, 0.141, 0.047]` · `mean=[0.517, 0.130, 0.043]` (deep hostile crimson-orange watchtower 360° visor slit; zero yellow blowout)
- **Legacy Cleanup:** Pruned 6 orphaned files (`bld_rival_outpost_texture_diffuse.png{,.import}`, `bld_rival_outpost_texture_normal.png{,.import}`, `bld_rival_outpost_texture_metallic-texture_roughness.png{,.import}`) + cleared UID/import cache with zero missing-resource errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=13` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=467581 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.274 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Stronghold Silhouette & Details:** Square poured-concrete plinth, chamfered-square brutalist bunker citadel with 8 battered counterfort buttresses and bolted iron parapet tie-straps, front recessed riveted iron double blast gate with chamfer louver vents, weathered faded crimson-red and charcoal downward-V warning-chevron armored side blast panels, twin curved front-corner 3-course burlap sandbag arcs topped with crisp dark-iron concertina razor-wire coils (zero white sky halos), front-left octagonal riveted watchtower (`0 px` white-leak) with glowing crimson-orange 360° visor slit (`p95=[0.561, 0.141, 0.047]`), relocated rear-left 3-barrel rusted corrugated diesel drum rack (`X=-1.16, Y=1.50`), grounded rear exhaust flue (`0 px` white-leak) with collar/elbow duct/soot-black hollow bore, rooftop bolted hatch, louvered grille, and cool icy Arctic snow drifts all match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero Z-fighting, zero halos, and zero plastic sheen.
- **Fortified Rear `-Z` Fuel Intake Bulkhead:** Full-bay concrete vault (`+0.3%` concrete parity vs citadel walls) spans cleanly between rear buttresses (`Z_mating=-1.850 m`, `Y=0.880 m`, `X=0.000`) with riveted iron hood cap, twin corner armor straps, side recessed utility panels, lower crimson chevron louver plate, bolted iron faceplate, grounded steel saddle pier seated flush on `plinth_slab`, twin angled gussets, universal 12-bolt circular collar, pitch soot-black hollow bore, top crimson spoked shutoff handwheel, and `+X`-facing brass pressure gauge with dark needle.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Rear Supply Line & Interdiction Siege

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **`-Z` Hostile Diesel Supply Line (`Y=0.880 m`, `X=0.000`, `Z_mating=-1.850 m`, `rot_deg: 90`):** `#6 bld_heated_pipe` (`-2.784`) → `#7 bld_valve` (`-4.652`) → `#5 bld_pipe` (`-6.520`) → `#8 bld_reserve_tank` (`-9.514`), zero-gap bolted flange welds modeling the interdictable fuel line tied to `CaptureOutpostIntact`.
- **Frontier Interdiction Siege (`ASSET_CONNECTED_OK count=13`):** Staged with `#22 bld_ruined` (`[5.600, 0, -2.400]`), `veh_nomad_raider` patrol (`[-4.400, 0, -2.800]`), advancing `veh_halftrack` (`[4.150, 0, 3.600]`), 3 `cit_soldier` units, and 2 `cit_militia` flanking the shutoff valve.
