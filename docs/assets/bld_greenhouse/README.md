# Asset #10 / 49 — Frosted Greenhouse (`bld_greenhouse`)

| Field | Value |
| :--- | :--- |
| **Name** | Frosted Greenhouse |
| **Asset ID** | `bld_greenhouse` (`VisualKind.BuildingGreenhouse = 4`) |
| **Category / Tier** | Building · Tier 1 — Survival / Food Production |
| **Review Status** | **Approved** (Option A 5-View + Integrated `Y = 0.880 m` 12-bolt `-X`/`+X` thermal bulkheads & sockets — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_greenhouse.glb`](../../../src/game/assets/meshes/bld_greenhouse.glb) (`2,347,496 bytes` / `2,292.5 KB` / `2.24 MiB`, `11,300 tris`, `StudioHero_bld_greenhouse_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.9353` · `right=0.9951` · `back=0.9365` · `left=0.9936` · `top=0.9490` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.072, 0.000, -2.088]` · `max=[2.072, 2.440, 2.088]` · `size=[4.144, 2.440, 4.176] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision; `±2.060 m` flange mating faces + `12 mm` proud hex bolts)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_greenhouse.py`](../../../tools/assets/studio/hero_bld_greenhouse.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the frosted Quonset greenhouse on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard courtyard showing the warm-glowing greenhouse beside a heated pipeline, boiler, and housing blocks |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_greenhouse_turnaround.jpg`](../../concepts/assets/bld_greenhouse_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_greenhouse.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Frosted Greenhouse** (`bld_greenhouse`) — a heavy buttressed poured-concrete lower bunker base topped by a semicircular ribbed dark-iron Quonset barrel vault enclosed in frosted wired glass glowing warm amber-ivory-green over silhouetted hydroponic racks and interior heating pipes, with a front steel bulkhead airlock door, ground louver vents, rear flanged heating manifold, curved intake pipe, and wind-draped Arctic snow drifts.

## 2. Why It Exists

- **Local calorie lifeline:** Produces `RawFood` continuously inside the city's heated core (`docs/05-building-tree.md`), feeding District Canteens so citizens receive hot meals (+morale and +cold resistance).
- **Thermal inertia prevents instant death spirals:** When fuel or District Boiler heat drops below `-1°C`, a `180 s` thermal inertia countdown ticks before crops freeze (`IsFrozen = 1`), giving players a tense repair/valve-rerouting window (`AlertKind.GreenhouseCooling`).

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `30` | `BuildingCatalog.cs` |
| Shift / Crew | `2×12h` · `2` Workers | `BuildingCatalog.cs` |
| Diesel / Tank / Network | `0.20 Diesel/s` · `24 L` local tank · `Pipeline Node: Yes` · Priority `Normal` | `BuildingCatalog.cs` |
| Crop Output & Inertia | Requires fuel + local temp `>= -1°C`; yields `0.45 RawFood/s × staffRatio`; `180 s` inertia (`MaxInertiaSeconds = 180f`) before `IsFrozen = 1`, recharges `2× dt` when heated | `ProductionAndThermalSystem.cs` / `SimulationWorld.cs` |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | Lightweight glazed structure (low cover); collapses to `13.5 Steel` salvage (`max(6, 30 × 0.45)`) | `docs/05-building-tree.md` / `CombatAndDestructionSystem.cs` |
| Localization Keys | `SIM_BLD_GREENHOUSE` (`"Heated Greenhouse"`) · `UI_BLD_GREENHOUSE` (`"Greenh. (30)"`) · `SIM_ALERT_GREENHOUSE_COOL` (`"Greenhouse cooling"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `3,004,704 bytes` (`2,934.3 KB` / `2.87 MB`) · `11,300 tris` · `uv_utilization=70.0%` (`valid_pct=74.9%`) |
| **5-View IoU & Tone Gain** | `front=0.9353` (`[1.000, 1.000, 1.000]`) · `right=0.9951` (`[0.917, 0.903, 0.887]`) · `back=0.9365` (`[0.917, 0.919, 0.902]`) · `left=0.9936` (`[0.871, 0.874, 0.844]`) · `top=0.9490` (`[0.820, 0.820, 0.820]`) |
| **UV Projection Coverage & Fallback** | `32.03%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.000, 0.920, 0.0035]` · `vault_ridge=[0.851, 0.420, 0.051]` |
| **Emissive Frosted Glazing** | `emit_max_rgb=[0.500, 0.457, 0.348]` (`vault_ridge em_med=[0.341, 0.314, 0.235]`) |
| **Color & Snow Checks** | `bunker_wall med=[0.435, 0.439, 0.439]` vs `man_side=[0.431, 0.424, 0.412]` (`<1%–3%` match) · `sill_snow p90=[0.761, 0.792, 0.831]` · `curb_snow p90=[0.884, 0.914, 0.937]` |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned (`bld_greenhouse_{diffuse.jpg,normal.png,orm.png}` + `.import`s); `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + built-in `image-generator`) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=413423`, `archetypes=42`, `pipes=125`, `avg_ms=0.295`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - Raised side ground louver grilles (`Z=0.17 → 0.212`, `0.62 → 0.50 m` wide) to sit cleanly above `base_curb` (`Z=0.14`) and shifted twin exterior conduits (`y=1.16/1.28 → 0.74/0.84`) clear of louvers.
  - Centered `intake_pipe_R` at `y=+1.42` cleanly inside Bay 3 between the louver grille (`<=1.35`) and rear buttress (`>=1.55`).
  - Split `snow_sill_L/R` and bay-segmented `snow_curb_L/R` around the new center-bay concrete thermal bulkheads (stopping cleanly before `intake_pipe_R` at `y=1.28`).
  - Added recessed soot-black bore plugs (`bore_plug_L/R`, `r=0.154 m`, `5 mm` proud of `man_plate`) so both open `-X`/`+X` flange mouths read deep soot-black instead of grey wall-plate steel.
  - Repositioned background `bld_housing` and rear camera in `05_connected_3d.png` so Panel 2 shows an unobstructed rear facade and flanged heating manifold.
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180`):**
  - Clean 1:1 silhouette and material match across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` panels vs. [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Warm glowing frosted wired glass reveals soft silhouetted dome grow lamps, curved interior heating pipes, and tiered sage-green hydroponic beds framed by dark riveted gunmetal arches (`R=0.42` frosted glazing sheen), damp board-formed concrete with tone-matched center-bay thermal bulkheads, dark soot-black socket bores, clean bulkhead airlock door w/ porthole, flanged rear heating manifold, curved intake pipe, crisp sill/curb/cap snow drifts, and zero Z-fighting, clipping, or floating geometry.

## 6. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

- **`Pipeline Node: Yes`** (`isPipelineNode: true`, `0.20 Diesel/s`, `24 L` tank, Manhattan `<= 8` tiles): standardized `-X`/`+X` **`Y = 0.880 m`, `X = ±2.060 m`** 12-bolt sockets (`12 mm` proud hex bolts, deep soot-black bore plugs) cast into center-bay poured-concrete thermal intake bulkheads (`man_housing`, beveled `man_cap` w/ snow strip, sloped `man_base` buttress cradle flush with flanking buttresses, 8-bolt `man_plate`, curved steel saddle).
- **Direct Bolt-to-Bolt Mating:** Shown live in `05_connected_3d.png` linking `#1 bld_boiler` (`-7.62`) ↔ `#7 bld_valve` (`-4.88`) ↔ closed-loop `#6 bld_heated_pipe` (`-3.00`) ↔ **HERO `#10 bld_greenhouse` (`0.00`)** ↔ `#5 bld_pipe` (`+3.00`) ↔ `#6 bld_heated_pipe` (`+4.88`) ↔ `#8 bld_reserve_tank` (`+7.88`), surrounded by `bld_canteen`, `#9 bld_housing`, `veh_snowplow`, `cit_engineer`, and `cit_worker` × 2.
- **Thermal & Food-Chain Role:** Requires `#1 bld_boiler` heat (`>= -1°C`, `180 s` thermal inertia buffer before crops freeze) and supplies `0.45 RawFood/s` to `bld_canteen` feeding `#9 bld_housing`.
