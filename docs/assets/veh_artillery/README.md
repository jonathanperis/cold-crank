# Self-Propelled Artillery (`veh_artillery`)

- **Asset #:** 35 / 49 (**seventh vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleArtillery = 47` (`CoreComponents.cs:94`)
- **Localization Key:** `SIM_VEH_ARTILLERY` (`"Artillery SPG"`, `strings.csv:266`, `LocalizationTable.cs:238`)
- **Orientation Convention:** **`+X` Forward** · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded
- **Mesh Note:** Self-contained low-slung chassis, full-depth bolted side armor skirts, open-topped sloped rear gun casemate, heavy elevated 155mm howitzer (`22.8°`), and swept concave rear earth-spade stabilizers (no separate articulated `part_*` turret).
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

*Cold Crank*'s siege warfare loop pits brutalist industrial defenders against encroaching rival trench lines and artillery batteries across frozen valleys. `veh_artillery` delivers mobile indirect bombardment far beyond direct-fire tank range, turning radar pings (`bld_radar`) into long-range area-denial salvos capable of collapsing hostile fortifications and severing rail corridors.

## What It Does

- **Long-range indirect fire:** Fires high-explosive 155mm salvos out to `32` tiles, engaging either visually acquired targets (`0.5`-tile dispersion) or blind radar blips (`3.2`-tile dispersion).
- **Area blast & siege damage:** Damages all hostile units and structures within a `2.5`-tile blast radius (`34` dmg open / `18` dmg in cover), collapsing destroyed buildings into ruins (`bld_ruined`) and breaking rail tiles.
- **Logistics loop:** Runs on `AdditiveDiesel` (`60 L` tank) and auto-resupplies shells from player economy reserves (`1.5 ammo/s`) when near supply infrastructure.

## Simulation Specifications (from C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| `VisualKind` | `VisualKind.VehicleArtillery = 47` | `src/ColdCrank.Simulation/Components/CoreComponents.cs:94` |
| Localization Key | `SIM_VEH_ARTILLERY` (`"Artillery SPG"`) | `src/game/localization/strings.csv:266`, `LocalizationTable.cs:238` |
| Starting Spawn | Player SPG at `(-12, -12)` | `src/ColdCrank.Simulation/Core/SimulationWorld.cs:1029` |
| `MaxHp` | `130` | `SimulationWorld.cs:946` |
| Fuel / Type | `60 / 60 L` (`FluidType.AdditiveDiesel`) | `SimulationWorld.cs:942` |
| `Speed` | `2.6` tiles/s | `SimulationWorld.cs:942` |
| `Ammo` / `MaxAmmo` | `18 / 24` | `SimulationWorld.cs:947` |
| `AttackRange` | `32` tiles | `SimulationWorld.cs:947` |
| `AmmoPerSalvo` | `3.0` | `SimulationWorld.cs:954` |
| `SalvoCooldown` | `4.0 s` | `SimulationWorld.cs:955` |
| `DispersionRadius` | `3.2` blind radar-blip / `0.5` visual | `SimulationWorld.cs:953`, `M5WarfareAndDiplomacySystem.cs:245` |
| `FireOnRadarBlip` | `true` (`1`) | `SimulationWorld.cs:936,952` |
| Blast Radius / Damage | `2.5` tiles · `34` dmg open / `18` dmg in cover | `M5WarfareAndDiplomacySystem.cs:268-281` |
| Player Auto-Resupply | `1.5 ammo/s` | `M5WarfareAndDiplomacySystem.cs:233-237` |
| Collision Radius | `1.35 m` (heavy armor class) | `src/ColdCrank.Simulation/Systems/SpatialCollisionSystem.cs:62-65` |

## 3D Build & Option A 5-View Projection Metrics (Overhaul v3)

- **Builder Script:** [`tools/assets/studio/hero_veh_artillery.py`](../../../tools/assets/studio/hero_veh_artillery.py)
- **Live Mesh:** `src/game/assets/meshes/veh_artillery.glb` (`2,202,488` bytes / `2,150.9 KB` / `2.10 MB`, `8,732` tris)
- **Material & Attributes:** `StudioHero_veh_artillery_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, `+X` nose):** `min=(-1.645, 0.000, -0.831)` · `max=(1.653, 1.726, 0.831)` · `size=(3.298, 1.726, 1.662)` (grounded at `Y = 0.000`, matching legacy `3.316 × 1.618 × 1.606 m`)
- **UV Packing & Guide Bake:** `uv_utilization = 70.0%` (`span = 0.997`) · `2048×2048` UV pos/nrm `valid_pct = 93.3%`
- **5-View Rectified Silhouette IoUs (freshly repainted deep olive-drab plates, `$0.00`):**
  - `front` (right profile, `-Y`): `0.9712` (`gain=[1.000, 1.000, 1.000]`, `covered=235,330`)
  - `right` (true front, `+X`): `0.9378` (`gain=[0.820, 0.820, 0.820]`, `covered=188,377`)
  - `back` (left profile, `+Y`): `0.9731` (`gain=[1.024, 1.024, 1.000]`, `covered=236,128`)
  - `left` (true rear, `-X`): `0.9898` (`gain=[0.820, 0.820, 0.820]`, `covered=176,873`)
  - `top` (`+Z`): `0.9907` (`gain=[0.820, 0.836, 0.820]`, `covered=529,875`)
- **Projection, Tone Parity, White-Leak Hygiene & ORM Calibration:**
  - `coverage_pct = 25.8%` · `ndot_pow = 1.6` · `depth_tol = 0.045` · `v2_fallback_gain = [1.176, 1.039, 1.082]` · `lid_orm_median = [0.000, 0.880, 0.080]`
  - Region parity (`optA_albedo.jpg`): `cas_side = 0.370`, `fender_top = 0.370` (`+0.0%`), `side_skirt = 0.346` (`-6.4%`), `glacis = 0.330` (`-10.9%` with `darken: 0.86` compensating direct overhead sun so front/3/4 renders match the casemate tone visually), `med_luma = 0.333`.
  - White-leak hygiene (`white_leak_luma = 0.45`, `white_leak_v2_max = 0.22`): `non_hl_gt0.82 = 8 px`, `non_hl_gt0.90 = 0 px`, warm headlight lenses preserved (`hl_gt0.82 = 315 px`).
- **Emissive Calibration (headlights):** `emit_tint_srgb = [1.0, 0.84, 0.44]` · `emit_strength_scale = 0.96` · `emit_lit_px = 213` · `max/p95 = [0.957, 0.804, 0.420]` · `mean = [0.667, 0.560, 0.292]`
- **Legacy Cleanup:** All `6` legacy `veh_artillery_texture_*` files + `.import`s already pruned; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=473333 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.333 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Overhaul Summary & Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

Rebuilt from scratch to match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` proportions 1:1 after rejecting the boxy, pale-glacis v2 pass:
1. **Low-slung sloped casemate:** Lowered roof crest from `Z = 1.445 m` to **`Z = 1.245 m`** (`0.745 H` turnaround ratio) with aggressive `16.7°` inward tumblehome, welded trapezoidal cheek shields, armored lower mantlet sill plate, and snug rear ammo bustle (`Z = 0.730..1.032 m`, blank ochre band wrapping rear corners, zero text/numbers).
2. **Full-depth bolted side armor skirts:** Replaced thin `14.5 cm` strip with heavy `30 cm` `Schürzen`-style skirts (`Z = 0.255..0.555 m`) with tapered end caps, 4 vertical riveted ribs, and 3 integrated horizontal climbing grab rungs protruding directly from the skirt face.
3. **Beefed-up `22.8°` 155mm howitzer & curved earth spades:** Scaled up barrel jacket/mid/forward diameters, twin-baffle slotted muzzle brake (`0.30 × 0.152 × 0.154 m`), upper recuperator, twin lower recoil cylinders (towering `+47 cm` above the casemate roof), and sculpted wide concave curved rear plow earth spades with triangular gusset ribs grounded strictly at `Z = 0.000`.
4. **Bold glacis headlights & unified deep olive-drab 5-view repaint:** Replaced heavy dark headlight shrouds with clean beveled cylindrical housings and bright warm cream-amber lenses; repainted all 5 Option A views against the rebuilt clay masks in rich unified weathered olive-drab steel with zero pale tan wash-out, oxidized rusty bronze mufflers, dark oily casemate interior, and `0 px` non-headlight white leak `> 0.90`.
- **Paid API / `fal.ai` Spend:** `$0.00`

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 siege-battery staging (`ASSET_CONNECTED_OK count=15`): two rebuilt low-slung `veh_artillery` 155mm SPGs anchored with deployed concave earth spades beside `bld_radar` (built-in parabolic dish, zero duplicate `part_radar_dish`), fed by a flush-flanged `bld_ammo_factory` → `bld_heated_pipe` → `bld_valve` → `bld_heated_pipe` → `bld_radar` → `bld_heated_pipe` → `bld_reserve_tank` heated diesel & shell-resupply spine, screened by `bld_bunker`, `veh_halftrack` (`part_halftrack_turret` seated flush at `Y=0.880 m`), `cit_engineer`, `cit_soldier`, and `cit_worker`.
