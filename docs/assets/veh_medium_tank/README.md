# Medium Tank (`veh_medium_tank`)

- **Asset #:** 33 / 49 (**fifth vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleMediumTank = 46` (`CoreComponents.cs:93`)
- **Localization Key:** `SIM_VEH_MEDIUM_TANK` (`"Medium Tank"`, `strings.csv:265`, `LocalizationTable.cs:237`)
- **Orientation Convention:** **`+X` Forward** · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Light half-tracks cannot crack fortified rival bunkers or withstand enemy armor columns along the industrial frontier. The Medium Tank provides Cold Crank's mobile armored spearhead — a heavily riveted winterized chassis engineered for `AdditiveDiesel` endurance, heavy-caliber engagement range, and articulated turret fire even if the engine stalls in extreme cold.

## What It Does

- Heavy armored combat vehicle (`SpawnMediumTank`, `SimulationWorld.cs:913-934`; initial player hero tank spawned at `(20.5, 2.0)` facing west at `SimulationWorld.cs:1027-1028`).
- Carries `220 HP`, `26` damage per shell at `18`-tile range (`1.4 s` cooldown), `24 / 32` ammo, `80 / 80 L` `AdditiveDiesel` tank, and `4.0` tiles/s speed (`FactionId = 0`, `IsMilitarySelectable = 1`).
- Uses the heavy armor collision radius (`1.35 m`; `SpatialCollisionSystem.cs:62-65`).
- Dynamically mounts the separately articulated tank turret (`ARTICULATED_GLB_MAP[9] = "part_tank_turret"`, `main.gd (post-Wave 2B controllers)`) flush on the widened bolted turret race collar at `(px, 0.87f, pz)`, scale `0.82`, rotating to engage the nearest hostile even when gelified (`SimBridgeNode.cs (render/mount helpers)`). Rebuilt `libcoldcrank.dylib` to match the updated `0.87f` seating height.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Spawn / Role | `SpawnMediumTank` · Player hero tank `(20.5, 2.0)` (`FactionId = 0`, selectable) | `SimulationWorld.cs:913-934, 1027-1028` |
| Combat Profile | `220 HP` · `26` dmg · `18` tile range · `1.4 s` cooldown · `24 / 32` ammo | `SimulationWorld.cs:921-925` |
| Fuel & Mobility | `80 / 80 L` `AdditiveDiesel` · `4.0` tiles/s | `SimulationWorld.cs:917-920` |
| Collision Radius | `1.35 m` (heavy armor vehicle class) | `SpatialCollisionSystem.cs:62-65` |
| Articulated Turret | `part_tank_turret` at `(px, 0.87f, pz)`, scale `0.82` (tracks while gelified) | `main.gd (post-Wave 2B controllers)`, `SimBridgeNode.cs (render/mount helpers)` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_medium_tank.py`](../../../tools/assets/studio/hero_veh_medium_tank.py)
- **Live Mesh:** `src/game/assets/meshes/veh_medium_tank.glb` (`2,004,544` bytes / `1,957.6 KB` / `1.91 MB`, `6,512` tris)
- **Material & Attributes:** `StudioHero_veh_medium_tank_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.307, 0.000, -0.765)` · `max=(1.307, 1.124, 0.765)` · `size=(2.614, 1.124, 1.530)` (grounded at `Y=0.000`, matches legacy `2.601 × 1.082 × 1.545 m`)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.970`) · `2048×2048` UV pos/nrm `valid_pct=93.3%` · `protected_boxes` isolating the widened bolted turret race collar, 24 bolts, interior teeth/well, and shifted bow corner hatches
- **5-View Silhouette IoU & Luminance Match (reusing all 5 Phase 1 plates at `$0.00`):**
  - `front` (right profile): `iou=0.9335`, `gain=[1.000, 1.000, 1.000]`, `covered=152,366`
  - `right` (true front): `iou=0.9822`, `gain=[0.820, 0.820, 0.820]`, `covered=220,678`
  - `back` (left profile): `iou=0.9292`, `gain=[0.976, 0.976, 0.928]`, `covered=154,822`
  - `left` (true rear): `iou=0.9818`, `gain=[0.850, 0.820, 0.820]`, `covered=185,327`
  - **`top` (top-down):** **`iou=0.9970`**, `gain=[0.820, 0.820, 0.820]`, `covered=517,755`
- **Projection, ORM, Parity & Emissive Calibration:**
  - `coverage_pct=27.25%` · `v2_fallback_gain=[0.850, 0.850, 0.850]`
  - `lid_orm_median=[0.251, 0.860, 0.120]` (satin-matte cold slate-grey riveted armor steel finish)
  - Collar-to-hull steel parity: `tur_skirt` `0.409` (`+2.0%` vs `hull_side` `0.401`, `-8.5%` vs `hull_deck` `0.447`) · `hatches` `0.421` (`-5.8%` vs `hull_deck`) · `tur_collar` `0.349` (darker machined gunmetal bearing ring framing turret base); `0 px` white-leak (`> 0.82`) on `tur_collar`, `hatches`, and `well_flr`
  - `emit_max_rgb=[0.920, 0.718, 0.313]` (warm halogen bow headlights)
- **Legacy Cleanup:** Zero legacy `veh_medium_tank_texture_*` files remain (all 6 deleted cleanly in working tree); UID/import cache purged with zero missing-resource errors.
- **Verification:**
  - `GDEXT_DLOPEN_OK symbol=coldcrank_gdextension_init` (`src/game/bin/libcoldcrank.dylib`, `900,704` bytes)
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=471713 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.293 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Hull & Detail Parity:** Riveted cold slate-grey armor hull with warm rust streaks beneath track wells, wide 42-cleat crawler tracks with 5 spoked road wheels/4 return rollers/front drive sprockets/rear idlers, flush horizontal-slit armored driver visor, twin bow tow shackles, latched fender stowage boxes, shifted bow corner hatches (`r = 0.495 m` clearing the widened collar), louvered side/rear engine vents, twin rear-fender mufflers piped into vertical curved exhaust stacks with perforated heat shields, transverse muted blue-steel external rear fuel drum, braided figure-8 crossed rear tow cable, and lower rear service hatch match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero Z-fighting, zero white halos, and zero plastic sheen.
- **Widened Bolted Turret Race Collar (`(0, 0, 0.870 m)`):** Stepped circular race collar (`tur_skirt r_out = 0.490 m`, `tur_collar r_out = 0.484 m`) frames `#46 part_tank_turret`'s `r = 0.461 m` race ring with `23 mm` radial lip, 24 proud hex mounting bolts (`r = 0.473 m`), 28 interior azimuth gear teeth, and a hollow soot-black basket well (`well_flr = 0.173`). Zero ghost bleed from the narrower Phase 1 collar.
- **Halogen Lighting:** Both hooded bow headlights emit crisp warm tungsten-amber (`emit_max_rgb=[0.920, 0.718, 0.313]`) with zero bleed.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Articulated Tank Turret & Frontier Breakthrough

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Live Turret Seating (`SimBridgeNode.cs (render/mount helpers)`, `ty = 0.87 m, scale = 0.82`):** Eliminated the legacy `8.0 cm` floating air gap and `8.6 cm` radial overhang by lowering `VehicleMediumTank` mount height from `0.95f` → `0.87f` (leaving `VehicleTrenchTank` unchanged until Asset `#34`) and widening the hull race collar. Foreground Unit A (`+42°` traverse) confirms flush contact and 24 clamping bolts framing the toothed race ring; Unit B (`+164°` aft traverse) proves clean clearance over the transverse rear blue fuel drum (`1.047 m`) and twin curved exhaust stacks (`1.124 m`).
- **Frontier Breakthrough (`ASSET_CONNECTED_OK count=15`):** Two Medium Tanks advancing with `#30 veh_halftrack` + `#44` and two `cit_soldier` escorts against `#28 bld_rival_outpost` (fed by its `-Z` `Y = 0.880 m` heated diesel supply line), `#32 veh_nomad_raider` + `#45`, and `#22 bld_ruined`.
