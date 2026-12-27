# Armored Half-Track (`veh_halftrack`)

- **Asset #:** 30 / 49 (**second vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleHalfTrack = 39` (`CoreComponents.cs:86`)
- **Localization Key:** `SIM_VEH_HALFTRACK` (`"Armored Half-Track"`, `strings.csv:154`)
- **Orientation Convention:** **`+X` Forward** · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Frozen streets expose towed supply trains and infantry squads to brutal bandit raids and rival fire. The Armored Half-Track combines front rubber-tired steering agility with rear steel crawler traction to escort convoys, defend perimeter districts, and anchor mobile armor pushes across deep snow.

## What It Does

- Produced by the `BuildingDualFactory` in **Military Mode** (`df.MilitaryMode != 0`): caps at `< 3` active friendly half-tracks, advancing `+3.5 %/s` while draining `0.15 Steel/s` (`>= 0.4 * dt` Steel check), spawning at `(CurrX + 2, CurrY + 2)` (`CombatAndDestructionSystem.cs:215-228`). One initial friendly half-track spawns at `(-20, -3.5)` (`SimulationWorld.cs:851`).
- Selectable combat vehicle (`IsMilitarySelectable = 1`) carrying `140 HP`, `14` damage per shot at `15`-tile range (`0.65 s` cooldown), `32 / 48` ammo, `60 L` `AdditiveDiesel` tank, and `5.2` tiles/s speed (`SimulationWorld.cs:672-688`).
- Doubles as the M5 Diplomatic Convoy carrier (`45 / 45 L` `AdditiveDiesel`, `7.5` tiles/s; `M5WarfareAndDiplomacySystem.cs:412-418`).
- Mounts a separately articulated gun turret (`ARTICULATED_GLB_MAP[2] = "part_halftrack_turret"`, `main.gd (post-Wave 2B controllers)`) dead-center on the integrated bed-mounted armored turret ring pedestal at `-0.58 m` rearward along heading, `ty = 0.88 m`, scale `0.78`, which continues to rotate and engage even when the engine is gelified (`SimBridgeNode.cs (render/mount helpers)`). Rebuilt `libcoldcrank.dylib` to match the updated `-0.58 m` offset.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Spawner / Cap | `BuildingDualFactory` (Military Mode) · `< 3` active · `+3.5 %/s`, `-0.15 Steel/s` | `CombatAndDestructionSystem.cs:215-228` |
| Combat Profile | `140 HP` · `14` dmg · `15` tile range · `0.65 s` cooldown · `32 / 48` ammo | `SimulationWorld.cs:672-688` |
| Fuel & Mobility | `60 / 60 L` `AdditiveDiesel` · `5.2` tiles/s (`45 L` / `7.5` tiles/s convoy) | `SimulationWorld.cs:678`, `M5WarfareAndDiplomacySystem.cs:412-418` |
| Collision Radius | `1.20 m` (shared non-tank vehicle radius) | `SpatialCollisionSystem.cs:67` |
| Articulated Turret | `part_halftrack_turret` at `-0.58 m` X, `0.88 m` Y, scale `0.78` (tracks while gelified) | `main.gd (post-Wave 2B controllers)`, `SimBridgeNode.cs (render/mount helpers)` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_halftrack.py`](../../../tools/assets/studio/hero_veh_halftrack.py)
- **Live Mesh:** `src/game/assets/meshes/veh_halftrack.glb` (`2,346,524` bytes / `2,291.5 KB` / `2.24 MB`, `7,144` tris)
- **Material & Attributes:** `StudioHero_veh_halftrack_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.203, 0.000, -0.559)` · `max=(1.239, 0.987, 0.559)` · `size=(2.442, 0.987, 1.118)` (grounded at `Y=0.000`, matches legacy `2.45 × 0.99 × 1.14 m`)
- **UV Packing & Guide Bake:** `uv_utilization=62.9%` (`span=1.046`) · `2048×2048` UV pos/nrm `valid_pct=93.7%` · `protected_boxes` isolating the cargo-bed interior, armored turret ring pedestal, recessed gun well, and 4 corner stowage props
- **5-View Silhouette IoU & Luminance Match (reusing all 5 Phase 1 plates at `$0.00`):**
  - `front` (right profile): `iou=0.8605`, `gain=[1.000, 1.000, 1.000]`, `covered=251,127`
  - `right` (true front): `iou=0.9639`, `gain=[0.847, 0.820, 0.820]`, `covered=190,020`
  - `back` (left profile): `iou=0.8600`, `gain=[1.000, 1.000, 0.976]`, `covered=253,630`
  - `left` (true rear): `iou=0.9643`, `gain=[0.866, 0.845, 0.847]`, `covered=187,663`
  - `top` (top-down): `iou=0.9851`, `gain=[0.820, 0.820, 0.820]`, `covered=346,517`
- **Projection, ORM, Parity & Emissive Calibration:**
  - `coverage_pct=27.63%` · `v2_fallback_gain=[1.162, 1.072, 1.067]`
  - `lid_orm_median=[0.749, 0.860, 0.120]` (satin-matte weathered gunmetal steel finish)
  - Pedestal-to-bed steel parity: `ped_flange_hi` `0.341` (`-5.5%`) · `ped_drum` `0.346` (`-4.3%`) · `drums` `0.357` (`-1.1%`) vs `bed_side_walls` `0.361`; `0 px` white-leak (`> 0.82`) across all 7 zones (`white_leak_luma=0.42, white_leak_v2_max=0.16`)
  - `emit_max_rgb=[0.950, 0.741, 0.323]` (warm halogen nose headlights)
- **Legacy Cleanup:** Zero legacy `veh_halftrack_texture_*` files remain (all 6 deleted cleanly in working tree); UID/import cache purged with zero missing-resource errors.
- **Verification:**
  - `GDEXT_DLOPEN_OK symbol=coldcrank_gdextension_init` (`src/game/bin/libcoldcrank.dylib`, `900,704` bytes)
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=468977 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.343`, `avg_ms=0.274 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Silhouette & Hard-Surface Parity:** Sloped armored engine hood with 7-bar vertical grille, riveted front bumper with twin tow shackles, dual armored windshield vision slits with protective visors, round roof hatch, recessed side door slits, frost-dusted front fender running boards, treaded front steering tires, rear crawler track bogies (front drive sprocket, 4 road wheels, rear idler, steel cleats), ribbed flatbed cargo walls (2 mm tailgate/headboard Z-offset eliminating coplanar corner Z-fighting), and rear differential pumpkin axle match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° views with zero white edge leak and crisp satin-matte steel weathering.
- **Integrated Turret Ring Pedestal (`X = -0.580 m, Y = 0.880 m`):** Hollow armored steel cylinder drum anchored by 4 floor/wall cross-beams (seated below `well_floor` with zero Z-fighting) and diagonal gussets, topped by a stepped bolted circular azimuth bearing collar (`r_out = 0.402 m`), 16 proud hex mounting bolts (`r = 0.3905 m`, clearing `part_halftrack_turret`'s `r = 0.378 m` race ring), and a recessed soot-dark circular gun well. Four low-profile corner stowage props (2 forward olive-drab ammo crates, 2 rear corrugated fuel drums with rolled ribs and bung caps) stay `<= 0.820 m` and clear full 360° turret traverse.
- **Halogen Lighting:** Both circular front headlights emit crisp warm tungsten-amber (`emit_max_rgb=[0.950, 0.741, 0.323]`) with zero bleed onto adjacent fenders or grille bars.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Articulated Turret Mount & Armored Escort

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Live Turret Seating (`SimBridgeNode.cs (render/mount helpers)`, `ox = -0.58 m, ty = 0.88 m, scale = 0.78`):** Replaced the legacy `-0.34 m` offset that clipped the cab rear wall and stabbed through overhead I-beams. Foreground Unit A (`+34°` traverse) confirms flush contact between `#44 part_halftrack_turret`'s toothed race ring and the bolted steel collar with 16 proud bolts framing it. Unit B (`+153°` aft traverse) proves full 360° clearance between the turret rear ammo box, cab roof, and hatch. Note: `#44 part_halftrack_turret` is now tone-matched to `veh_halftrack`'s dark weathered gunmetal (`albedo_gain_rgb=[0.46, 0.41, 0.41]`, `B-R = +0.012`) and `05_connected_3d.png` was refreshed.
- **Factory, Fuel Spine & Escort Perimeter (`ASSET_CONNECTED_OK count=15`):** Two combat half-tracks staged exiting `#27 bld_dual_factory` (Military Mode spawner) tied to the `Y = 0.880 m` diesel spine (`#8 bld_reserve_tank` → `#6 bld_heated_pipe` → `#7 bld_valve` → factory → `#6 bld_heated_pipe` → `#5 bld_pipe` → `#1 bld_boiler`), flanked by `#23 bld_bunker`, two `cit_soldier` escorts, and `cit_driver`.
