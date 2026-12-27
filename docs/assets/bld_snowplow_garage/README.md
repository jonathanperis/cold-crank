# Asset #13 / 49 — Snowplow Garage (`bld_snowplow_garage`)

| Field | Value |
| :--- | :--- |
| **Name** | Snowplow Garage |
| **Asset ID** | `bld_snowplow_garage` (`VisualKind.BuildingSnowplowGarage = 27`) |
| **Category / Tier** | Building · Tier 1 — Logistics / Snow Clearing |
| **Review Status** | **Approved** — Option A 5-View + Standardized Y=0.880 m Pipe Sockets *(verified 2026-12-24)* |
| **Source Mesh** | [`src/game/assets/meshes/bld_snowplow_garage.glb`](../../../src/game/assets/meshes/bld_snowplow_garage.glb) (`3,389,520 bytes` / `3,310.1 KB` / `3.23 MiB`, `9,682 tris`, `StudioHero_bld_snowplow_garage_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.9247` · `right=0.9915` · `back=0.9266` · `left=0.9892` · `top=0.9775` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.072, 0.000, -1.840]` · `max=[2.072, 2.485, 1.976]` · `size=[4.144, 2.485, 3.816] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision; `±2.060 m` flange mating faces + `12 mm` proud hex bolts)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_snowplow_garage.py`](../../../tools/assets/studio/hero_bld_snowplow_garage.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the dual-bay brutalist concrete garage on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard diorama showing a tracked snowplow rolling out onto a snow-choked arterial road beside heated pipes and fuel barrels |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_snowplow_garage_turnaround.jpg`](../../concepts/assets/bld_snowplow_garage_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_snowplow_garage.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Snowplow Garage** (`bld_snowplow_garage`) — a monolithic dual-bay brutalist poured-concrete vehicle depot seated on a two-tier stepped plinth, featuring twin riveted dark-steel sectional garage doors framed by black-and-amber diagonal hazard-striped corner pilasters, a heavy cantilevered concrete bay awning on 3 angled corbel brackets, 4 recessed clerestory ribbon windows per side (select warm workshop amber bays + cold frosted glass), a side personnel door with exterior steel diesel drums and hand-pumped refueling manifold, a rear vertical flanged exhaust duct, and paired rooftop exhaust stacks beside armored vent hoods.

## 2. Why It Exists

- **Keeps colony supply routes passable:** Automatically spawns, houses, and refuels an autonomous tracked Snowplow unit to clear accumulating snowbanks blocking trucks and workers during whiteout blizzards.
- **High-priority logistics anchor:** Operates `2×12h` continuously (`LogisticsPriority.Critical`), buffers `50 L` of pipeline diesel fuel (`40 L` starting reserve), and provides a heated interior workplace (`CitizenRoutineSystem.cs`).

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `30` | `BuildingCatalog.cs` |
| Shift / Crew | `2×12h` default (`ShiftMode.TwoShifts24h`) · `1` Worker + `1` Driver | `BuildingCatalog.cs` |
| Diesel / Tank / Network | `0.15 Diesel/s` · `50 L` local tank (`40 L` starting) · `Pipeline Node: Yes` · Priority `Critical` | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Vehicle Spawn | Automatically spawns a tracked Snowplow at `(tileX, tileY + 2)` | `SimulationWorld.cs` (`line 611`) |
| Heat & Shelter | Counts as heated workplace / shelter | `CitizenRoutineSystem.cs` (`line 357`) |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | Collapses to `13.5 Steel` salvage (`max(6, 30 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Localization Key | `SIM_BLD_SNOWPLOW_GARAGE` (`"Snowplow Garage"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `4,226,552 bytes` (`4,127.5 KB` / `4.03 MB`) · `9,682 tris` · `uv_utilization=70.0%` (`valid_pct=82.3%`, `span=0.936`) |
| **5-View IoU & Tone Gain** | `front=0.9247` (`[1.000, 1.000, 1.000]`) · `right=0.9915` (`[0.820, 0.820, 0.820]`) · `back=0.9266` (`[0.820, 0.820, 0.820]`) · `left=0.9892` (`[0.820, 0.820, 0.820]`) · `top=0.9775` (`[0.982, 0.945, 0.864]`) |
| **UV Projection Coverage & Fallback** | `29.71%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.000, 0.930, 0.0029]` (`roof_deck orm=[0.976, 0.929, 0.000]`) |
| **Emissive Workshop Glow** | `emit_max_rgb=[0.660, 0.377, 0.094]` (`wf_warm_cl=1,645 texels`) |
| **Concrete & Dark Bore Checks** | `right_wall=[0.435, 0.424, 0.400]` vs `manR_side=[0.424, 0.416, 0.392]` · `left_wall=[0.537, 0.525, 0.494]` vs `manL_side=[0.529, 0.522, 0.486]` · `bore_R=[0.063, 0.063, 0.063]` · `bore_L=[0.067, 0.067, 0.067]` |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned (`bld_snowplow_garage_{diffuse.jpg,normal.png,orm.png}` + `.import`s); `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + built-in `image-generator`) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=422031`, `archetypes=42`, `pipes=125`, `avg_ms=0.272`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - `paint_back.jpg` consistency alignment (`$0.00`): surgically swapped the warm-lit clerestory pane from screen-left (`+X`) to screen-right (`-X`, `wb_cl_0`) with an invisible mirror match so the interior warm workshop light aligns consistently across `FRONT` (`-X` bays), `BACK` (`-X` bay), and `RIGHT` (`-Y` bay).
  - Socket integration (`$0.00`): cast symmetric center-pilaster concrete bulkheads (`man_housing_L/R`, beveled `man_cap_L/R`, grounded `man_base_L/R` pedestals clearing `barrel_r0` by `4.5 cm` and `r_pdoor_jR`, 8-bolt `man_plate_L/R`, curved steel saddles, soot-black `bore_plug_L/R`), removed `r_switch` cleanly inside `man_housing_R`, tied `r_fuel_pipe` into the `+X` bulkhead via `r_fuel_tap`, split `snow_pl_L` around `man_base_L`, and matched `conc_R_match`/`conc_L_match` independently (`<1%` sRGB delta on both walls).
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180`):**
  - Clean 1:1 parity across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` panels vs. [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Crisp riveted charcoal-steel twin sectional garage doors, weathered diagonal black-and-amber hazard stripes, cantilevered 3-corbel concrete bay awning, warm tungsten clerestory workshop bays contrasted against dark frosted glass, steel personnel door, dual diesel drums with refueling manifold tapped into the `+X` intake bulkhead, per-side tone-matched bulkheads with deep soot-black flange bores, rear vertical flanged exhaust duct over wood crate, matte concrete roof (`R=0.929`), organic snow drifts, and zero clipping, bleed, or Z-fighting.

## 6. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

- **`Pipeline Node: Yes`** (`isPipelineNode: true`, `0.15 Diesel/s`, `50 L` tank, `Critical` priority, Manhattan `<= 8` tiles): standardized `-X`/`+X` **`Y = 0.880 m`, `X = ±2.060 m`** 12-bolt sockets (`12 mm` proud hex bolts, deep soot-black bores) cast directly into the center concrete pilasters (`man_housing`, beveled `man_cap`, grounded `man_base`, 8-bolt `man_plate`, curved steel saddle), with `r_fuel_tap` tying the exterior diesel drum refueling manifold directly into the `+X` intake.
- **Direct Bolt-to-Bolt Mating:** Shown live in `05_connected_3d.png` linking `#8 bld_reserve_tank` (`-7.88`) ↔ closed-loop `#6 bld_heated_pipe` (`-4.88`) ↔ `#7 bld_valve` (`-3.00`) ↔ **HERO `#13 bld_snowplow_garage` (`0.00`)** ↔ `#6 bld_heated_pipe` (`+3.00`) ↔ `#5 bld_pipe` (`+4.88`) ↔ `#1 bld_boiler` (`+7.62`), flanked by `#9 bld_housing`, `#11 bld_canteen`, `cit_worker`, and `cit_engineer`.
- **Logistics Role:** Auto-spawns and refuels `veh_snowplow` straight out the wide open front apron (`(tileX, tileY + 2)`) to clear snowbanks along colony roads.
