# Heavy Tracked Snowplow (`veh_snowplow`)

- **Asset #:** 29 / 49 (**first vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleSnowplow = 30`
- **Localization Key:** `SIM_VEH_SNOWPLOW` (`"Snowplow"`)
- **Orientation Convention:** **`+X` Forward** · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Unheated roads rapidly fill with snow during cold snaps and blizzards, paralyzing supply trucks, citizen shifts, and armored response columns. The Heavy Tracked Snowplow keeps the city's paved arteries open while creating an urgent winterization dependency between Common Diesel and Additive Diesel.

## What It Does

- Spawned and crewed by the `BuildingSnowplowGarage` (requires `>= 1` present Driver on shift; `SimulationWorld.cs:611-612, 1123-1150`).
- Patrols to the snowiest navigable road tile (`SnowDepth >= 16`, non-heated `RoadTier` 1–2) at `5.5` tiles/s, clearing a `3×3` swath to zero snow while burning `0.08 L/s` diesel (`40 L` tank capacity; `SnowplowVehicleSystem.cs:145-204, 243-325`).
- Returns to its home garage when fuel drops below `20%` (`< 8 L`), refueling within `4.4` tiles from the garage reservoir (`SnowplowVehicleSystem.cs:40-49, 138-144`).
- **Cold Crank Mechanic:** On `CommonDiesel`, stalls after `5 s` unstaffed/empty in `IntenseCold`+ or gelifies after `6 s` at `<= -35 °C` during `SevereBlizzard` (active warm-idle burns `0.04 L/s` to resist `+1` tier; natural thaw runs at `10 %/s` once `>= -20 °C`). `AdditiveDiesel` is completely immune across all 4 thermal tiers (`SnowplowVehicleSystem.cs:53-135`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Spawner / Crew | `BuildingSnowplowGarage` · requires `>= 1` Driver on shift | `SimulationWorld.cs:611-612, 1123`, `SnowplowVehicleSystem.cs:34-38` |
| Tank & Burn Rate | `40 L` max fuel · `0.08 L/s` moving · `0.04 L/s` warm-idle | `SimulationWorld.cs:1137-1138`, `SnowplowVehicleSystem.cs:159, 169, 188` |
| Speed & Swath | `5.5` tiles/s · clears `3×3` road swath (`SnowDepth = 0`) | `SimulationWorld.cs:1145`, `SnowplowVehicleSystem.cs:301-325` |
| Refuel Threshold | `< 20%` fuel (`< 8 L`) returns home · refuels within `4.4` tiles | `SnowplowVehicleSystem.cs:40-49, 138-144` |
| Cold Crank Rules | `CommonDiesel`: `5 s` stall (unstaffed/empty), `6 s` gelify (`<= -35 °C` SevereBlizzard), `10 %/s` thaw (`>= -20 °C`) · `AdditiveDiesel`: immune | `SnowplowVehicleSystem.cs:53-135` |
| Collision Radius | `1.20 m` (shared non-tank vehicle radius) | `SpatialCollisionSystem.cs:57-68` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_snowplow.py`](../../../tools/assets/studio/hero_veh_snowplow.py)
- **Orchestrator Update:** [`tools/assets/studio/run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) now uses automatic `yaw=90°` / `270°` turntable framing for `+X`-forward `veh_*` assets (`FRONT`, `LEFT SIDE`, `BACK`, `3/4 FRONT-LEFT HERO`).
- **Live Mesh:** `src/game/assets/meshes/veh_snowplow.glb` (`2,099,484` bytes / `2,050.3 KB` / `2.00 MB`, `5,080` tris)
- **Material & Attributes:** `StudioHero_veh_snowplow_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.160, 0.000, -0.738)` · `max=(1.285, 1.148, 0.738)` · `size=(2.445, 1.148, 1.476)` (grounded at `Y=0.000`, matches legacy `2.35 × 1.06 × 1.42 m`)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.996`) · `2048×2048` UV pos/nrm **`valid_pct=96.2%`** (new all-time record)
- **5-View Silhouette IoU & Luminance Match:**
  - `front` (right profile): `iou=0.9808`, `gain=[1.000, 1.000, 1.000]`, `covered=467,265`
  - `right` (true front): `iou=0.9851`, `gain=[0.842, 0.820, 0.820]`, `covered=695,815`
  - `back` (left profile): `iou=0.9788`, `gain=[1.026, 1.026, 1.000]`, `covered=488,518`
  - `left` (true rear): `iou=0.9909`, `gain=[0.820, 0.820, 0.820]`, `covered=364,533`
  - `top` (top-down): `iou=0.9655`, `gain=[0.820, 0.820, 0.820]`, `covered=461,346`
- **Projection, ORM & Emissive Calibration:**
  - `coverage_pct=39.89%` · `v2_fallback_gain=[0.850, 0.850, 0.850]`
  - `lid_orm_median=[0.3765, 0.840, 0.140]` (satin-matte industrial gunmetal/slate-steel finish)
  - `emit_lit_px=1,079` · `emit_max_rgb=[0.949, 0.702, 0.282]` · `p95=[0.949, 0.702, 0.282]` · `mean=[0.692, 0.512, 0.206]` (warm tungsten-amber halogen headlights & 4 cab roof work lamps)
- **Legacy Cleanup:** Pruned all 10 orphaned files (`veh_snowplow_texture_{diffuse.png, normal.png, normal.jpg, metallic-texture_roughness.png, metallic-texture_roughness.jpg}{,.import}`) + cleared UID/import cache with zero missing-resource errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=467581 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.346`, `avg_ms=0.274 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Mechanical Silhouette & Details:** Curved riveted V-plow blade with scraped bare-steel wear edge and zero gusset/arm poke-through, twin angled hydraulic lift rams and heavy push-beams, 28-cleat crawler track belts with front idlers, rear drive sprockets, 5 bogie rollers and 2 return rollers per side, open-sided exposed diesel engine bay, vertical rusted exhaust pipe with soot-black hollow bore and mushroom air cleaner, riveted armored operator cab with frosted unlit windows and twin fender toolboxes, cradle-seated transverse rear cylindrical fuel tank, wound cable drum winch, twin tow shackles, and forged twin-tooth rear ice ripper all match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero Z-fighting, zero white edge halos, and zero plastic sheen.
- **Halogen Lighting:** Both nose headlights and all 4 cab roof floodlamps emit crisp warm tungsten-amber (`p95=[0.949, 0.702, 0.282]`) with zero bleed onto surrounding rivets.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Context — Snowplow Garage & Heated-Avenue Operations

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **No External Pipe Socket (Self-Contained Vehicle):** `veh_snowplow` connects operationally rather than via a fixed flange — spawned, crewed (`>= 1` Driver on shift), and refueled within `4.4` tiles by `#13 bld_snowplow_garage` (`40 L` tank, returns below `20%` / `8 L`).
- **Live Avenue & Depot Context (`ASSET_CONNECTED_OK count=15`):** Two `veh_snowplow` units (one rolling straight out of the left bay apron, one actively clearing forward at `-12°`) framed against `#13 bld_snowplow_garage` tied into the `Y=0.880 m` diesel spine (`#8 bld_reserve_tank` → `#6 bld_heated_pipe` → `#7 bld_valve` → garage → `#6 bld_heated_pipe` → `#5 bld_pipe` → `#1 bld_boiler`), flanked by two `#9 bld_housing` blocks and `cit_driver`, `cit_engineer`, and two `cit_worker` citizens showing true human-to-machine scale.
