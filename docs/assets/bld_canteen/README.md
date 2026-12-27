# Asset #11 / 49 — District Canteen (`bld_canteen`)

| Field | Value |
| :--- | :--- |
| **Name** | District Canteen |
| **Asset ID** | `bld_canteen` (`VisualKind.BuildingCanteen = 25`) |
| **Category / Tier** | Building · Tier 1 — Survival / Mess Hall |
| **Review Status** | **Approved** (Option A 5-View + Integrated `Y = 0.880 m` 12-bolt `-X`/`+X` cantilevered bulkheads & sockets — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_canteen.glb`](../../../src/game/assets/meshes/bld_canteen.glb) (`3,542,308 bytes` / `3,459.3 KB` / `3.38 MiB`, `10,624 tris`, `StudioHero_bld_canteen_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.9578` · `right=0.9871` · `back=0.9565` · `left=0.9881` · `top=0.9591` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.072, 0.000, -1.790]` · `max=[2.072, 2.772, 1.994]` · `size=[4.144, 2.772, 3.784] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision; `±2.060 m` flange mating faces + `12 mm` proud hex bolts)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_canteen.py`](../../../tools/assets/studio/hero_bld_canteen.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the battered concrete mess hall on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard street scene showing the glowing canteen beside a greenhouse, housing blocks, and queuing citizens |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_canteen_turnaround.jpg`](../../concepts/assets/bld_canteen_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_canteen.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**District Canteen** (`bld_canteen`) — a battered brutalist poured-concrete mess hall crowned with a riveted dark-steel fascia band, central sloped glowing glazed skylight monitor, thick tapered kitchen chimney stack, 3 roof louver vents, warm tungsten-amber clerestory ribbon and lower dining windows, stepped front entrance with cantilevered riveted canopy, rear loading dock, and a right-side wall-mounted steel coal/ash hopper over a coal pile beside wooden ration crates, oil drums, and a roof ladder.

## 2. Why It Exists

- **Turns raw rations into morale and cold resistance:** Converts `RawFood` from Greenhouses into buffered `HotMeals`, restoring morale and granting `ColdResistanceTimer` when hungry citizens commute in (`CommutingToCanteen`, `CitizenRoutineSystem.cs`).
- **Low-cost district anchor:** Costs just `15 Steel` and `1` Worker (`BuildingCatalog.cs`), keeping neighborhoods functioning through multi-day blizzards via its `160`-meal buffer.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `15` | `BuildingCatalog.cs` |
| Shift / Crew | `2×12h` (flexible `1–2×12h`) · `1` Worker | `BuildingCatalog.cs` |
| Diesel / Tank / Network | `0.08 Diesel/s` · `15 L` local tank · `Pipeline Node: Yes` · Priority `Normal` | `BuildingCatalog.cs` |
| Meal Conversion & Buffer | `RawFood → HotMeals` at `0.90/s × staffRatio` · `160` max buffer (`24` starting meals) | `ProductionAndThermalSystem.cs` / `SimulationWorld.cs` |
| Citizen Benefit | Hungry citizens commute (`CommutingToCanteen`) to restore morale and gain `ColdResistanceTimer` | `CitizenRoutineSystem.cs` |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | Moderate cover; collapses to `6.75 Steel` salvage (`max(6, 15 × 0.45)`) | `docs/05-building-tree.md` / `CombatAndDestructionSystem.cs` |
| Localization Keys | `SIM_BLD_CANTEEN` (`"Canteen"`) · `UI_BLD_CANTEEN` (`"Canteen (15)"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `4,422,896 bytes` (`4,319.2 KB` / `4.22 MB`) · `10,624 tris` · `uv_utilization=70.0%` (`valid_pct=82.6%`) |
| **5-View IoU & Tone Gain** | `front=0.9578` (`[1.000, 1.000, 1.000]`) · `right=0.9871` (`[1.220, 1.217, 0.942]`) · `back=0.9565` (`[0.981, 0.963, 0.820]`) · `left=0.9881` (`[0.912, 0.896, 0.823]`) · `top=0.9591` (`[1.220, 1.220, 1.211]`) |
| **UV Projection Coverage & Fallback** | `26.62%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.000, 0.930, 0.0225]` |
| **Emissive Windows & Skylight** | `emit_max_rgb=[0.666, 0.394, 0.109]` (`sky_top em_med=[0.580, 0.341, 0.094]`) |
| **Color, Door & Socket Checks** | `hall_core med=[0.384, 0.396, 0.384]` vs `man_side=[0.376, 0.380, 0.369]` (`~1%` match) · `man_corbel=[0.412, 0.408, 0.396]` · `bore_plug=[0.063, 0.063, 0.059]` |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned (`bld_canteen_{diffuse.jpg,normal.png,orm.png}` + `.import`s); `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + built-in `image-generator`) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=416335`, `archetypes=42`, `pipes=125`, `avg_ms=0.297`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - Clay gate: lowered `hopper_bin` top beneath tilted `hopper_roof` and repositioned `snow_hopper` to remove a sliver overlap; shifted `crate_1/2/3` and `barrel_r_0/1` forward clear of the roof ladder; centered `b_dock` seamlessly against rear steps; shortened `back_pipe_L` clear of `b_door_L`; added pipe valve stems for `side_r_wh_0/1`.
  - UV rebalance (`$0.00` plate reuse): cut hidden-face `hall_core` `uv_weight` (`12.0 → 4.2`) and boosted hero doors/props (`b_door_L/R` `0.45 → 2.6`), boosting rear door resolution **57×** so the corrugated shutter and riveted double doors render razor-sharp.
  - Skylight calibration: switched flat `skylight_top_glass` to muted `Mat_Canteen_Skylight_Top` (`emit_strength=0.12`) and lowered `emit_strength_scale` (`0.86 → 0.68`) to eliminate pale-white blowout in `3/4 HERO`.
  - Socket integration (`$0.00`): replaced `-X` `wl_panel` with symmetric cantilevered concrete thermal bulkheads (`man_housing`, drip coping `man_cap`, inverted sloped `man_corbel` clearing `crate_2` `Z <= 0.365` & `lad_st_A` `Y >= 0.34`, 8-bolt `man_plate`, curved steel saddle) and recessed soot-black `bore_plug_L/R` (`r=0.154 m`).
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180`):**
  - Clean 1:1 parity across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` panels vs. [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Warm tungsten-amber clerestory/dining/skylight glow, crisp rear corrugated shutter & riveted double doors, riveted steel fascia, dark damp concrete/tar roof (`R=0.930`), deep soot-black chimney and socket bores, zero `wl_panel` ghosting on `-X`, coal/ash hopper over charcoal pile, wooden crates, oil barrels, flanged steam pipes, crisp canopy/hopper/roof snow drifts, and zero clipping, bleed, or Z-fighting.

## 6. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

- **`Pipeline Node: Yes`** (`isPipelineNode: true`, `0.08 Diesel/s`, `15 L` tank, Manhattan `<= 8` tiles): standardized `-X`/`+X` **`Y = 0.880 m`, `X = ±2.060 m`** 12-bolt sockets (`12 mm` proud hex bolts, deep soot-black bores) mounted on cantilevered center-bay poured-concrete thermal bulkheads (`man_housing`, beveled `man_cap` `22 mm` below clerestory sills, inverted sloped `man_corbel` clearing ground crates & barrels, 8-bolt `man_plate`, curved steel saddle), plumbing directly into `side_r_pipe_0/1`.
- **Direct Bolt-to-Bolt Mating:** Shown live in `05_connected_3d.png` linking `#10 bld_greenhouse` (`-7.88`) ↔ closed-loop `#6 bld_heated_pipe` (`-4.88`) ↔ `#7 bld_valve` (`-3.00`) ↔ **HERO `#11 bld_canteen` (`0.00`)** ↔ `#6 bld_heated_pipe` (`+3.00`) ↔ `#5 bld_pipe` (`+4.88`) ↔ `#1 bld_boiler` (`+7.62`), flanked by twin `#9 bld_housing` blocks, `veh_snowplow`, `cit_worker` × 3, and `cit_engineer`.
- **Food-Chain & Morale Hub:** Converts `RawFood` from `#10 bld_greenhouse` into buffered `HotMeals` (`0.90/s`, `160` max) for commuting citizens from `#9 bld_housing` (`ColdResistanceTimer` + morale recovery).
