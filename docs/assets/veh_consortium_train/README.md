# Consortium Train (`veh_consortium_train`)

- **Asset #:** 37 / 49 (**ninth vehicle — completes 9/9 vehicles!**)
- **Status:** **Approved** (committed & pushed; `$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleConsortiumTrain = 50` (`CoreComponents.cs:97`)
- **Localization Key:** `SIM_VEH_CONSORTIUM_TRAIN` (`"Consortium Train"`, `strings.csv:269`, `LocalizationTable.cs:241`)
- **Orientation Convention:** **`+X` V-cowcatcher nose Forward** · `-X` Gun-car & cannon Rear · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` flange grounded (mounted live at **`Y = 0.226 m`** on `Y = 0.240 m` railheads)
- **Mesh Note:** Self-contained complete rear-cab locomotive, knuckle coupler/hoses, and stepped-wedge armored gun-car (NO railway tracks or ballast in mesh — `bld_rail_track` renders underneath in-world).
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

*Cold Crank*'s northern frontier threat culminates in the Rail Consortium's incendiary armored express—a visually unmistakable rival faction flagship carrying bold ochre/black hazard chevrons and flank-mounted pressurized chemical tanks that punish undefended rail lines and force players into tactical rail sabotage.

## What It Does

- **Hostile frontier rail patrol:** Shuttles at `4.8 tiles/s` along Rail Consortium corridors (`factionId = 3`), emitting `ConsortiumTrainInbound` warning alerts.
- **Incendiary barrage:** Because `IsIncendiary = true`, every `120` ticks when a hostile target is within `16` tiles, it ignites a `ChemicalFire` (`12 s`, radius `2` tiles, smoke radius `5`, heat output `28`, `IncendiaryBurst` VFX).
- **Rail sabotage counterplay:** Halts on broken `bld_rail_track` tiles (`0.65` tiles ahead check), unlocking the `RailSabotageHaltedTrain` milestone.
- **Flush live rail mounting (`SimBridgeNode.cs`):** Extended line `3501` (`py = 0.226f`) to include `VehicleConsortiumTrain` alongside `VehicleArmoredTrain`, seating all 16 wheel treads flush on `bld_rail_track` railheads (`Y = 0.240 m`), and raised twin-stack smoke plume `baseY` at line `3915` (`2.30f → 2.58f`, matching stack top `2.366 + 0.226 = 2.592 m`). Rebuilt `libcoldcrank.dylib` (`GDEXT_DLOPEN_OK`, `900,704` bytes).

## Simulation Specifications (from C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| `VisualKind` | `VisualKind.VehicleConsortiumTrain = 50` | `src/ColdCrank.Simulation/Components/CoreComponents.cs:97` |
| Localization Key | `SIM_VEH_CONSORTIUM_TRAIN` (`"Consortium Train"`) | `src/game/localization/strings.csv:269`, `LocalizationTable.cs:241` |
| Starting Spawn | Northern rail `x=-22, railY=-34, [-30..26]` (+ Zone 2+ Infinite Frontier) | `SimulationWorld.cs:1044`, `InfiniteFrontierSystem.cs:108` |
| `MaxHp` | `360` | `SimulationWorld.cs:978` |
| Fuel / Type / Burn | `140 / 140 L` (`AdditiveDiesel`), `0.06 L/s` | `SimulationWorld.cs:974`, `M5WarfareAndDiplomacySystem.cs:139` |
| `Speed` | `4.8` tiles/s | `SimulationWorld.cs:974` |
| Weapon / Range | `24` dmg · `18` tiles · `1.2 s` cooldown · `48 / 60` ammo | `SimulationWorld.cs:979` |
| Cargo / Flag | `25` Steel · `40` Diesel · `IsIncendiary = true` | `SimulationWorld.cs:988-990` |
| Incendiary Trigger | Every `120` ticks (`16`-tile hostile check): `ChemicalFire` (`12 s`, `r=2`, `heat=28`) | `M5WarfareAndDiplomacySystem.cs:147-155,196-210` |
| Render / VFX | **`Y=0.226f`**, `scale=1.0`, `IsRailOrStaticVehicle`, twin-stack smoke **`baseY=2.58f`** | `SimBridgeNode.cs (render/mount helpers)`, `SpatialCollisionSystem.cs:72` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_consortium_train.py`](../../../tools/assets/studio/hero_veh_consortium_train.py)
- **Live Mesh:** `src/game/assets/meshes/veh_consortium_train.glb` (`2,054,744` bytes / `2,006.6 KB` / `1.96 MB`, **73% smaller** than legacy `7.17 MB`) · `9,468` tris
- **Material & Attributes:** `StudioHero_veh_consortium_train_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds & Gauge (Y-up, `+X` V-cowcatcher nose):** `min=(-3.220, 0.000, -0.833)` · `max=(3.200, 2.366, 0.833)` · `size=(6.420, 2.366, 1.666)` · all 16 flanged wheels strictly grounded at `Y = 0.000` on exact `±0.420 m` rail gauge (treads `r = 0.166 m` at `Y = 0.180` → seated flush on `Y = 0.240 m` railheads when placed at `Y = 0.226 m`).
- **UV Packing & Guide Bake:** `uv_utilization = 70.0%` · `valid_pct = 79.6%`
- **5-View Rectified Silhouette IoUs (all 5 plates reused at `$0.00`):**
  - `front` (right profile, `-Y`): `0.9492` (`gain=[1.000, 1.000, 1.000]`, `covered=474,909`)
  - `right` (true front, `+X`): `0.9916` (`gain=[0.820, 0.820, 1.179]`, `covered=159,536`)
  - `back` (left profile, `+Y`): `0.9470` (`gain=[1.048, 1.051, 1.027]`, `covered=474,213`)
  - `left` (true rear, `-X`): `0.9930` (`gain=[0.912, 0.866, 0.820]`, `covered=203,407`)
  - `top` (`+Z`): `0.9876` (`gain=[1.048, 1.051, 1.000]`, `covered=487,016`)
- **Projection, Tone Parity, White-Leak Hygiene & ORM Calibration:**
  - `coverage_pct = 49.47%` (all-time vehicle record) · `ndot_pow = 2.2` · `depth_tol = 0.048` · `v2_fallback_gain = [1.113, 0.983, 0.850]` · `lid_orm_median = [0.8745, 0.880, 0.100]`
  - Region parity (`optA_albedo.jpg`): `loco_side = 0.337`, `loco_roof = 0.350` (**`+3.9%`**), `tank_body = 0.347` (**`+3.0%`** vs `loco_side`), `tank_top = 0.350` (**`+0.9%`** vs `tank_body`), `v_plow = 0.348`, `med_luma = 0.350`.
  - White-leak hygiene (`white_leak_luma = 0.48`, `white_leak_v2_max = 0.20`): `non_em_gt0.82` dropped **`298 → 3 px`**, `non_em_gt0.90` dropped **`9 → 1 px`** (`0 px` on `loco_side`, `loco_roof`, `tank_body`, `tank_top`, `v_plow`).
- **Emissive Calibration (3 locomotive headlights):** `emit_tint_srgb = [1.0, 0.80, 0.38]` · `emit_strength_scale = 0.90` · `emit_lit_px = 269` · `max/p95 = [0.898, 0.718, 0.341]` · `mean = [0.597, 0.477, 0.225]`
- **Legacy Cleanup:** All `6` orphaned `veh_consortium_train_texture_*` files + `.import`s already pruned; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Verification:**
  - `GDEXT_DLOPEN_OK` (`libcoldcrank.dylib`, `900,704` bytes, `SimBridgeNode.cs` `Y = 0.226f` & `baseY = 2.58f`)
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=26` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=473333 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.349`, `avg_ms=0.289 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Geometry & Hygiene:** Clay gate passed cleanly on first build (zero poking ribs, zero Z-fighting, crisp slotted V-cowcatcher, rear 5-rung ladder). White-leak hygiene dropped non-emissive edge leaks **`298 → 3 px > 0.82`** (`1 px > 0.90`) while keeping bold ochre/black hazard chevrons, terracotta pressurized chemical tanks, twin soot-black hollow stacks, all 3 warm-amber headlights, and `±3.9%` regional tone parity intact across 360°.
- **Paid API / `fal.ai` Spend:** `$0.00`

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 northern-corridor raid staging (`ASSET_CONNECTED_OK count=26`): `veh_consortium_train` seated at exact **`Y = 0.226 m`** with all 16 flanged treads flush on 14 seamless `bld_rail_track` segments (`Y = 0.240 m` railheads), escorted by `veh_nomad_raider` (`part_raider_turret` seated flush at `Y = 0.900 m`) past `bld_ruined`, backed by `bld_rival_outpost` with mated `-Z` heated diesel line (`bld_heated_pipe` → `bld_valve` → `bld_reserve_tank`), `bld_oil_well`, `cit_militia`, and `cit_worker`.
