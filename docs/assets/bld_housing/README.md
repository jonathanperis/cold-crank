# Asset #9 / 49 — Brutalist Housing Block (`bld_housing`)

| Field | Value |
| :--- | :--- |
| **Name** | Brutalist Housing Block |
| **Asset ID** | `bld_housing` (`VisualKind.BuildingHousing = 2`) |
| **Category / Tier** | Building · Tier 1 — Survival / Residential |
| **Review Status** | **Approved** (Option A 5-View + Connected Thermal District verified — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_housing.glb`](../../../src/game/assets/meshes/bld_housing.glb) (`4,270,304 bytes` / `4,170.2 KB` / `4.07 MiB`, `16,340 tris`, `StudioHero_bld_housing_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.9961` · `right=0.9915` · `back=0.9935` · `left=0.9944` · `top=0.9980` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.040, 0.000, -1.190]` · `max=[2.040, 4.040, 1.190]` · `size=[4.080, 4.040, 2.380] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_housing.py`](../../../tools/assets/studio/hero_bld_housing.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the 5-story brutalist tenement block on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard boulevard showing housing blocks warmed by a District Boiler and insulated pipes |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_housing_turnaround.jpg`](../../concepts/assets/bld_housing_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_housing.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Brutalist Housing Block** (`bld_housing`) — a 5-story precast concrete Soviet *Khrushchyovka*-style tenement featuring 7 rhythmic alternating bays (4 cantilevered balcony columns and 3 recessed stairwell columns with flat concrete entrance canopies), ~35% warm tungsten-amber lit apartment windows / ~65% dark cold reflective glass, side steel fire-escape ladders with parapet goosenecks, rear heating manifold riser, rooftop mechanical bulkhead with antenna mast, twin iron exhaust stacks, and wind-draped Arctic snow drifts.

## 2. Why It Exists

- **High-density population shelter:** Houses `18` citizens inside a compact poured-concrete footprint (`docs/05-building-tree.md`), anchoring residential districts inside a District Boiler's thermal radius.
- **Thermal & siege tension:** Requires active District Boiler heat (`HousingTooCold` warning when unheated), risks heavy civilian casualties under bombardment, and collapses into dense reinforced concrete rubble that doubles as cheap bunker fortification.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `25` | `BuildingCatalog.cs` |
| Shift / Crew | Passive (`0` required crew, `2×12h` default schedule) | `BuildingCatalog.cs` |
| Housing Capacity | `18` citizens (`HousingComponent.Capacity = 18`) | `BuildingCatalog.cs` / `M1Components.cs` |
| Priority & Heat | Priority `Critical` · `Pipeline Node: No` · relies on District Boiler thermal radius (emits `HousingTooCold` / `SIM_THOUGHT_HOUSING_COLD` when unheated) | `BuildingCatalog.cs` / `CitizenRoutineSystem.cs` |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | Dense concrete rubble for cheap bunker fortification; collapses to `11.25 Steel` salvage (`max(6, 25 × 0.45)`) | `docs/05-building-tree.md` / `CombatAndDestructionSystem.cs` |
| Localization Keys | `SIM_BLD_HOUSING` (`"Housing Block"`) · `UI_BLD_HOUSING` (`"Housing (25)"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `5,007,524 bytes` (`4,890.2 KB` / `4.78 MB`) · `16,340 tris` · `uv_utilization=70.0%` (`valid_pct=76.3%`) |
| **5-View IoU & Tone Gain** | `front=0.9961` (`[1.000, 1.000, 1.000]`) · `right=0.9915` (`[0.820, 0.820, 0.820]`) · `back=0.9935` (`[0.950, 1.000, 0.950]`) · `left=0.9944` (`[0.834, 0.820, 0.820]`) · `top=0.9980` (`[1.220, 1.220, 1.220]`) |
| **UV Projection Coverage & Fallback** | `59.99%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.1255, 0.930, 0.0029]` · `roof_slab=[0.922, 0.929, 0.000]` · `balcony_top=[0.145, 0.929, 0.000]` |
| **Emissive Windows** | `emit_max_rgb=[0.902, 0.515, 0.147]` (`10,770` texels `> 0.05`, `em_med=[0.447, 0.255, 0.071]`, `em_p95=[0.898, 0.514, 0.145]`) |
| **Color & Snow Checks** | `roof_slab alb_med=[0.376, 0.404, 0.431]` (dark damp tar/gravel concrete) · `rf_F p90=[0.898, 0.925, 0.953]` · `rf_B p90=[0.890, 0.914, 0.941]` · `plinth_snow p90=[0.890, 0.922, 0.953]` · `par_top med=[0.616, 0.635, 0.655]` |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned (`bld_housing_{diffuse.jpg,normal.png,orm.png}` + `.import`s); `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + built-in `image-generator`) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=291250`, `archetypes=42`, `pipes=125`, `avg_ms=0.278`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - Dropped default `0.014 m` micro-bevels (`bevel=0.0`) on tiny window bars/panes, balcony floors/cheeks/rails, and utility cabinets to reduce geometry from `35,892` → `16,340 tris` (`-54.5%`) and `.glb` from `7.62` → `4.78 MB` with zero visible degradation.
  - Raised rear horizontal heating pipe (`Z=0.52 → 0.635`) and centered utility cabinets symmetrically beside `util_door` to eliminate back ground-floor window overlap.
  - Shifted side windows outward (`wy=±0.38 → ±0.44`) and moved `side_r_riser` / `side_r_jbox` to `Y=+0.19` for clean clearance between the fire-escape ladder and right-hand window column.
  - Trimmed a `14 px` protruding right-edge pipe echo outside the dilated `ortho_alpha_back` mask on `paint_back.jpg` (`raw IoU=0.9923`, bbox `(76, 82, 946, 943)` vs clay `(78, 82, 946, 942)`).
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180`):**
  - Clean 1:1 silhouette, bay rhythm, and material parity across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` views matching [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Exact deterministic ~35% warm tungsten-amber lit / ~65% dark cold slate-glass windows across all 4 elevations, dark damp bituminous tar/gravel roof slab (`R=0.929`), crisp wind-draped snow drifts tucked into parapet corners, bulkhead lip, canopies, and plinth curbs, clean side fire-escape ladders and conduit risers, twin iron stacks, and zero visible glow bleed, clipping, or Z-fighting.

## 6. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

- **`Pipeline Node: No`** (`isPipelineNode: false` in `BuildingCatalog.cs`) — zero diesel pipe sockets needed (`$0.00` mesh reuse; `16,340 tris`, `4.78 MB`). The `2.15 m` cleared walkway between the tenement and `#1 bld_boiler` keeps residential facades separated from industrial diesel manifolds.
- **District Thermal Shelter Umbrella:** Relies on active `#1 bld_boiler` (`+45°C`, `7–9` tile radius) or `#2 bld_expedition_core` heat coverage (otherwise triggers `HousingTooCold` / `SIM_THOUGHT_HOUSING_COLD`). In `05_connected_3d.png`, `#1 bld_boiler` (`X = +6.00`) is supplied along its `+X` boulevard flank by closed-loop `#6 bld_heated_pipe` (`+8.74`) ↔ `#7 bld_valve` (`+10.62`) ↔ `#8 bld_reserve_tank` (`+13.62`).
- **Modular Brutalist Street & Courtyard Blocks:** Symmetric 5-story precast tenements (`4.08 × 2.38 m` inside `4.30 × 4.30 m` lot) cluster around plowed avenues (`veh_snowplow`) and civic hubs (`bld_canteen`) with crisp walkable alleys.
- **Citizen Commuter & Shelter Anchor:** Houses `18` citizens (`Critical` priority, `25 Steel`, `0` crew), dispatching `cit_worker` and `cit_engineer` commuters from its 3 front concrete entrance canopies to Boilers, Canteens, and industrial worksites.
