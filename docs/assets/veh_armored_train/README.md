# Armored Train (`veh_armored_train`)

- **Asset #:** 36 / 49 (**eighth vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleArmoredTrain = 48` (`CoreComponents.cs:95`)
- **Localization Key:** `SIM_VEH_ARMORED_TRAIN` (`"Armored Train"`, `strings.csv:267`, `LocalizationTable.cs:239`)
- **Orientation Convention:** **`+X` V-plow nose Forward** · `-X` Gun-car & cannon Rear · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` flange grounded (mounted live at **`Y = 0.226 m`** on `Y = 0.240 m` railheads)
- **Mesh Note:** Self-contained complete locomotive, knuckle coupler/hoses, and sloped armored gun-car (NO railway tracks or ballast in mesh — `bld_rail_track` renders underneath in-world).
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

*Cold Crank*'s frontier victory loop depends on projecting mobile heavy firepower and bulk steel/diesel supply down exposed rail lines through severe blizzards. `veh_armored_train` pairs a V-plowed armored diesel locomotive with a sloped turret gun-car so the player can hold northern corridors, deliver cargo between stations, and punish rival raiders without burning fragile truck convoys.

## What It Does

- **Rail corridor patrol & shuttle:** Runs continuously along operational `bld_rail_track` tiles at `4.8 tiles/s`, auto-reversing at corridor endpoints and topping up `+15 L` fuel on return loops.
- **Cold Crank symmetry & sabotage risk:** Checks rail continuity `0.65` tiles ahead (`IsOperationalRailAt`); broken track halts the train with `ArmoredTrainHalted` alert + `TrainHorn` cue. Stalls/gelifies in Severe Blizzard (`-40°C`) if fueled with `CommonDiesel` instead of `AdditiveDiesel`.
- **Direct fire defense & milestone:** Engages hostiles out to `18` tiles (`24` dmg every `1.2 s`, `48/60` ammo) and unlocks the `ArmoredTrainOperational` milestone (`+20%` frontier victory progress).
- **Flush live rail mounting (`SimBridgeNode.cs`):** Updated `SimBridgeNode.cs` line `3501` (`py = 0.226f` for `VehicleArmoredTrain`, previously `0.0f` sinking into ballast) so all 16 wheel treads rest flush on `bld_rail_track` / `bld_train_station` railheads (`Y = 0.240 m`), inner flanges dip `14 mm` inside the gauge edge, and the cab/smokestack clear the station arch (`2.170 m` vs `2.190 m`). Updated train smoke plume origin at line `3915` (`1.88f → 2.16f`). Rebuilt `libcoldcrank.dylib` (`GDEXT_DLOPEN_OK`, `900,704` bytes).

## Simulation Specifications (from C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| `VisualKind` | `VisualKind.VehicleArmoredTrain = 48` | `src/ColdCrank.Simulation/Components/CoreComponents.cs:95` |
| Localization Key | `SIM_VEH_ARMORED_TRAIN` (`"Armored Train"`) | `src/game/localization/strings.csv:267`, `LocalizationTable.cs:239` |
| Starting Spawn | Player corridor `x=0, railY=-24, [-28..24]` | `src/ColdCrank.Simulation/Core/SimulationWorld.cs:1022` |
| `MaxHp` | `360` | `SimulationWorld.cs:978` |
| Fuel / Type / Burn | `140 / 140 L` (`AdditiveDiesel`), `0.06 L/s`, `+15 L` loop top-up | `SimulationWorld.cs:974`, `M5WarfareAndDiplomacySystem.cs:139,165` |
| `Speed` | `4.8` tiles/s | `SimulationWorld.cs:974` |
| Weapon / Range | `24` dmg · `18` tiles · `1.2 s` cooldown · `48 / 60` ammo | `SimulationWorld.cs:979` |
| Cargo | `25` Steel · `40` Diesel (`IsIncendiary = false`) | `SimulationWorld.cs:988-990` |
| Milestone Bonus | `ArmoredTrainOperational` (`+20%` frontier victory) | `InfiniteFrontierSystem.cs:129,141` |
| Render / Collision / VFX | **`Y=0.226f`**, `scale=1.0`, `IsRailOrStaticVehicle`, smoke **`baseY=2.16f`**, headlight pool `9.0×4.2 m` | `SimBridgeNode.cs (render/mount helpers)`, `SpatialCollisionSystem.cs:72` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_armored_train.py`](../../../tools/assets/studio/hero_veh_armored_train.py)
- **Live Mesh:** `src/game/assets/meshes/veh_armored_train.glb` (`1,923,332` bytes / `1,878.3 KB` / `1.83 MB`, **74% smaller** than legacy `7.20 MB`) · `9,316` tris
- **Material & Attributes:** `StudioHero_veh_armored_train_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds & Gauge (Y-up, `+X` V-plow nose):** `min=(-3.277, 0.000, -0.760)` · `max=(3.200, 1.944, 0.760)` · `size=(6.477, 1.944, 1.520)` · all 16 flanged wheels strictly grounded at `Y = 0.000` on exact `±0.420 m` rail gauge (treads `r = 0.166 m` at `Y = 0.180` → seated flush on `Y = 0.240 m` railheads when placed at `Y = 0.226 m`).
- **UV Packing & Guide Bake:** `uv_utilization = 70.0%` · `valid_pct = 78.3%`
- **5-View Rectified Silhouette IoUs (all 5 plates reused at `$0.00` — all-time record):**
  - `front` (right profile, `-Y`): `0.9817` (`gain=[1.000, 1.000, 1.000]`, `covered=384,161`)
  - `right` (true front, `+X`): `0.9854` (`gain=[0.843, 0.846, 0.848]`, `covered=80,140`)
  - `back` (left profile, `+Y`): `0.9806` (`gain=[1.000, 1.000, 0.979]`, `covered=388,885`)
  - `left` (true rear, `-X`): `0.9909` (`gain=[0.826, 0.846, 0.820]`, `covered=143,105`)
  - `top` (`+Z`): `0.9939` (`gain=[0.820, 0.820, 0.820]`, `covered=823,541`)
- **Projection, Tone Parity, White-Leak Hygiene & ORM Calibration:**
  - `coverage_pct = 39.4%` (`39.35%`) · `ndot_pow = 2.2` · `depth_tol = 0.048` · `v2_fallback_gain = [1.014, 1.013, 0.974]` · `lid_orm_median = [0.749, 0.880, 0.100]`
  - Harmonized `lid_boxes` darkening (`loco_roof: 0.76`, `loco_nose: 0.65`, `gcar_side: 0.82`): `loco_side = 0.368`, `loco_roof = 0.396` (**`+7.6%`**, down from `+22.1%`), `loco_nose = 0.403` (**`+9.4%`**, down from `+33.2%`), `gcar_side = 0.401` (**`+8.8%`**, down from `+19.3%`), `gcar_roof = 0.390` (`-2.8%` vs `gcar_side`), `v_plow = 0.421`, `med_luma = 0.390`.
  - White-leak hygiene (`white_leak_luma = 0.52`, `white_leak_v2_max = 0.22`): `non_hl_gt0.82 = 0 px` (down from `500`), `non_hl_gt0.90 = 0 px` (down from `333`), `hl_gt0.82 = 58 px`.
- **Emissive Calibration (3 locomotive headlights):** `emit_tint_srgb = [1.0, 0.80, 0.38]` · `emit_strength_scale = 0.90` · `emit_lit_px = 200` · `max/p95 = [0.898, 0.718, 0.341]` · `mean = [0.651, 0.521, 0.246]`
- **Legacy Cleanup:** All `6` orphaned `veh_armored_train_texture_*` files + `.import`s already pruned; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Verification:**
  - `GDEXT_DLOPEN_OK` (`libcoldcrank.dylib`, `900,704` bytes, `SimBridgeNode.cs` `Y = 0.226f` & `baseY = 2.16f`)
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=25` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=473333 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.273 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Clay-gate fixes (prior pass):** Tucked `plow_beam` / `loco_sill` cleanly behind the curved V-plow, separated twin roof radiator fans, merged the mid-train coupler drawbar, thinned recessed windshield slits, and shifted the front boarding step clear of the bogie wheel.
- **Parity & hygiene pass:** Unified locomotive roof/nose and sloped gun-car side plates within `±9.4%` of `loco_side` and eliminated every non-headlight white-leak pixel (`500 → 0 px > 0.82`, `333 → 0 px > 0.90`) while keeping all 3 headlights glowing warm golden-amber (`emit_lit_px = 200`).
- **360° check:** Crisp twin roof fans, hollow soot smokestack, frosted curved V-plow, riveted gun-car flanks & turret cannon, generous framing margins, zero railway tracks, text, numbers, halos, or grazing sheen.
- **Paid API / `fal.ai` Spend:** `$0.00`

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 rail-corridor staging (`ASSET_CONNECTED_OK count=25`): `veh_armored_train` seated at exact **`Y = 0.226 m`** with all 16 flanged treads flush on `bld_rail_track` (`Y = 0.240 m` brushed-steel I-railheads) exiting `bld_train_station`'s vaulted clock arch (`±0.420 m` exact gauge), backed by mated `-Z`/`+Z` heated diesel lines (`bld_boiler` → `bld_heated_pipe` → `bld_train_station` → `bld_heated_pipe` → `bld_valve` → `bld_reserve_tank`), screened by `bld_bunker`, `cit_driver`, `cit_soldier`, and `cit_worker`.
- Note: `#37 veh_consortium_train` stays untouched until its own 1-by-1 review slot.
