# Nomad Raider (`veh_nomad_raider`)

- **Asset #:** 32 / 49 (**fourth vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleNomadRaider = 40` (`CoreComponents.cs:87`)
- **Localization Key:** `SIM_VEH_RAIDER` (`"Nomad Raider"`, `strings.csv:156`, `LocalizationTable.cs:118`)
- **Orientation Convention:** **`+X` Forward** · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Frozen frontier routes leave exposed oil wells, reserve tanks, and radar posts vulnerable to roving wasteland warbands. The Nomad Raider enforces symmetrical Cold Crank survival rules on the enemy: hostile scavenger trucks burn finite fuel, carry finite ammo, siphon player diesel up close, and gelify in severe blizzards when running unwinterized Common Diesel.

## What It Does

- Spawned symmetrically by `RivalNomadAISystem.SpawnRaidWave` starting at **Shift 4 Severe Blizzard** (`1` lead raider on `AdditiveDiesel` + `2` flankers on `CommonDiesel`; `RivalNomadAISystem.cs:15-20, 86-94`) and as frontier oil-camp defenders (`InfiniteFrontierSystem.cs:68-71`).
- Hostile combat vehicle (`FactionId = 1`) with `75 HP`, `10` damage at `12`-tile range (`0.9 s` cooldown), `24 / 24` ammo, `45 / 45 L` diesel tank, and `5.0` tiles/s speed (`SimulationWorld.cs:707-723`).
- Burns `0.08 L/s` moving toward peripheral player targets; siphons `1.0 L/s` Diesel physically from player `DieselReservoir`s within `6` tiles (`dSq <= 36`). Common Diesel raiders gelify after `6 s` in `SevereBlizzard` (`<= -40 °C`; `RivalNomadAISystem.cs:40-78`).
- Mounts a separately articulated turret (`ARTICULATED_GLB_MAP[3] = "part_raider_turret"`, `main.gd (post-Wave 2B controllers)`) dead-center on the salvaged bed-mounted bolted turret ring pedestal at `-0.64 m` rearward along heading, `ty = 0.90 m`, scale `0.78`, continuing to track even when gelified (`SimBridgeNode.cs (render/mount helpers)`). Rebuilt `libcoldcrank.dylib` to match the updated `-0.64 m` offset.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Faction / Spawner | `FactionId = 1` (Nomads) · Shift 4 raid (`1` Additive + `2` Common) · frontier camps | `RivalNomadAISystem.cs:15-20, 86-94`, `InfiniteFrontierSystem.cs:68-71` |
| Combat Profile | `75 HP` · `10` dmg · `12` tile range · `0.9 s` cooldown · `24 / 24` ammo | `SimulationWorld.cs:707-723` |
| Fuel & Raiding | `45 / 45 L` (`Additive`/`Common`) · `5.0` tiles/s · `0.08 L/s` burn · `1.0 L/s` siphon (`<= 6` tiles) | `RivalNomadAISystem.cs:40-78` |
| Cold Crank Rules | `CommonDiesel` flankers gelify after `6 s` in `SevereBlizzard`; `AdditiveDiesel` lead immune | `RivalNomadAISystem.cs:42-54` |
| Collision Radius | `1.20 m` (shared non-tank vehicle radius) | `SpatialCollisionSystem.cs:67` |
| Articulated Turret | `part_raider_turret` at `-0.64 m` X, `0.90 m` Y, scale `0.78` (tracks while gelified) | `main.gd (post-Wave 2B controllers)`, `SimBridgeNode.cs (render/mount helpers)` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_nomad_raider.py`](../../../tools/assets/studio/hero_veh_nomad_raider.py)
- **Live Mesh:** `src/game/assets/meshes/veh_nomad_raider.glb` (`2,346,112` bytes / `2,291.1 KB` / `2.24 MB`, `8,222` tris)
- **Material & Attributes:** `StudioHero_veh_nomad_raider_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.203, 0.000, -0.544)` · `max=(1.300, 1.198, 0.544)` · `size=(2.503, 1.198, 1.088)` (grounded at `Y=0.000`, matches legacy `2.449 × 1.072 × 1.085 m`)
- **UV Packing & Guide Bake:** `uv_utilization=60.5%` (`span=1.067`) · `2048×2048` UV pos/nrm `valid_pct=88.5%` · `protected_boxes` isolating bed interior, salvaged turret ring pedestal, recessed gun well, forward siphon drums, and rear corner salvage boxes
- **5-View Silhouette IoU & Luminance Match (reusing all 5 Phase 1 plates at `$0.00`):**
  - `front` (right profile): `iou=0.9433`, `gain=[1.000, 1.000, 1.000]`, `covered=236,772`
  - `right` (true front): `iou=0.9769`, `gain=[0.820, 0.856, 0.846]`, `covered=182,737`
  - `back` (left profile): `iou=0.9443`, `gain=[1.024, 1.027, 1.000]`, `covered=234,778`
  - `left` (true rear): `iou=0.9786`, `gain=[1.048, 1.085, 1.093]`, `covered=122,496`
  - `top` (top-down): `iou=0.9902`, `gain=[0.874, 0.878, 0.918]`, `covered=254,875`
- **Projection, ORM, Parity & Emissive Calibration:**
  - `coverage_pct=25.58%` · `v2_fallback_gain=[0.850, 1.071, 1.300]`
  - `lid_orm_median=[0.749, 0.880, 0.100]` (matte oxidized rust-brown & weathered slate-gunmetal scrap finish)
  - Pedestal-to-bed oxidized steel parity: `ped_flange_hi` `0.321` (`-4.8%`) · `ped_drum` `0.324` (`-4.1%`) · `siphon_drums` `0.329` (`-2.4%`) vs `bed_side_walls` `0.338`; `0 px` white-leak (`> 0.82`) across all 7 zones (`white_leak_luma=0.42, white_leak_v2_max=0.16`)
  - `emit_max_rgb=[0.920, 0.718, 0.313]` (warm halogen fender headlights)
- **Legacy Cleanup:** Zero legacy `veh_nomad_raider_texture_*` files remain (all 6 deleted cleanly in working tree); UID/import cache purged with zero missing-resource errors.
- **Verification:**
  - `GDEXT_DLOPEN_OK symbol=coldcrank_gdextension_init` (`src/game/bin/libcoldcrank.dylib`, `900,704` bytes)
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=470817 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.290 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Hard-Surface & Scavenger Parity:** 5-spike oxidized front ramming plow with bare scraped metallic tusks, dark 7-bar vertical radiator grille, riveted armored cab with dual front/side/rear vision slits, clean non-Z-fighting welded steel roof grid rack, tall left-side vertical curved exhaust stack with perforated heat shield, treaded front steering tires with bolted rusted hubs, rear trapezoidal crawler tracks with 2 spoked dual road wheels/drive sprocket/idler/rocker arm, patched scrap-steel cargo bed with diagonal braces, open U-shaped rear cutout, flat hanging coiled rear-right tow chain, unobstructed 3-rung rear-left boarding ladder, and rear differential pumpkin axle match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° views with zero white edge leak, zero Z-fighting, and zero detached geometry.
- **Integrated Turret Ring Pedestal (`X = -0.640 m, Y = 0.900 m`):** Hollow oxidized scrap-steel drum anchored by 4 cross-beams (seated below `well_floor` with zero Z-fighting) and 4 gussets, topped by a stepped bolted circular azimuth bearing collar (`r_out = 0.388 m`), 16 proud hex mounting bolts (`r = 0.377 m`, clearing `part_raider_turret`'s `r = 0.365 m` base ring), and a recessed soot-dark circular gun well visible through the open rear U-cutout. Two forward siphon fuel drums (`Z <= 0.830 m`) and two rear corner scrap ammo boxes (`Z <= 0.789 m`) clear full 360° turret traverse and the rear boarding cutout.
- **Halogen Lighting:** Both round fender headlights emit crisp warm tungsten-amber (`emit_max_rgb=[0.920, 0.718, 0.313]`) with zero bleed onto adjacent fenders or hood straps.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Articulated Turret Mount & Frontier Fuel Raid

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Live Turret Seating (`SimBridgeNode.cs (render/mount helpers)`, `aftOffset = -0.64 m, ty = 0.90 m, scale = 0.78`):** Replaced the legacy `0.00 m` offset that embedded `#45 part_raider_turret` `-42.5 cm` straight into the cab roof and grid rack. Foreground Unit A (`+38°` traverse) confirms flush contact and seamless oxidized rust-steel material harmony on the bolted collar with 16 proud bolts framing it. Unit B (`+155°` aft traverse) proves full 360° clearance over the roof grid rack, tall exhaust stack, and forward siphon drums.
- **Frontier Oil-Well Ambush (`ASSET_CONNECTED_OK count=15`):** Two Nomad Raiders staged raiding an exposed `Y = 0.880 m` frontier fuel line (`#3 bld_oil_well` → `#5 bld_pipe` → `#7 bld_valve` → `#6 bld_heated_pipe` → `#8 bld_reserve_tank`), flanked by `#22 bld_ruined`, with `#23 bld_bunker`, `#30 veh_halftrack` + `#44 part_halftrack_turret`, and two `cit_soldier` defenders responding.
