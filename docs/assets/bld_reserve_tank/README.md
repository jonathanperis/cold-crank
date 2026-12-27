# Asset #8 / 49 — Fuel Reserve Tank (`bld_reserve_tank`)

| Field | Value |
| :--- | :--- |
| **Name** | Fuel Reserve Tank |
| **Asset ID** | `bld_reserve_tank` (`VisualKind.BuildingReserveTank = 24`) |
| **Category / Tier** | Building · Tier 1 — Thermal / Fuel Infrastructure |
| **Review Status** | **Approved** (Option A 5-View + Integrated `Y = 0.880 m` 12-bolt `-X`/`+X` sockets & inline valve — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_reserve_tank.glb`](../../../src/game/assets/meshes/bld_reserve_tank.glb) (`3,829,924 bytes` / `3,740.2 KB` / `3.65 MiB`, `16,944 tris`, `StudioHero_bld_reserve_tank_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.9082` · `right=0.9696` · `back=0.9103` · `left=0.9663` · `top=0.9702` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.072, 0.000, -1.467]` · `max=[2.072, 2.368, 1.467]` · `size=[4.144, 2.368, 2.934] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision; `±2.060 m` flange mating faces + `12 mm` proud hex bolts)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_reserve_tank.py`](../../../tools/assets/studio/hero_bld_reserve_tank.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the bunded horizontal diesel reserve tank on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard courtyard showing the tank behind an Isolation Valve feeding a District Boiler |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_reserve_tank_turnaround.jpg`](../../concepts/assets/bld_reserve_tank_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_reserve_tank.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Fuel Reserve Tank** (`bld_reserve_tank`) — a heavy horizontal riveted gunmetal diesel reservoir cradled on 3 concrete saddle piers inside a buttressed poured-concrete spill-containment bund basin, equipped with a glowing vertical molten-amber fuel-level sight-glass, right-end flanged discharge elbow with a crimson-red 5-spoke shutoff handwheel, top iron-grated maintenance catwalk with railings and front-right access ladder, pressure-relief vent stack with rain cap, and bolted fill hatch.

## 2. Why It Exists

- **Creates the tactical outage countdown:** Buffers `180 L` of `CommonDiesel` or `AdditiveDiesel` so when an upstream pipe ruptures or freezes, the protected district stays lit while `CountdownSeconds` ticks down (`docs/05-building-tree.md`).
- **High-stakes raid target:** Rival Nomads prioritize Reserve Tanks (`weight = 1.0` in `RivalNomadAISystem.cs`), and destroying a filled tank risks a dense chemical fire that blankets adjacent streets in smoke.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `20` | `BuildingCatalog.cs` |
| Shift / Crew | Passive (`0` required crew, `2×12h` default schedule) | `BuildingCatalog.cs` |
| Local Tank / Network | `180 L` capacity (`140.4 L` initial = `78%` start fill), `Pipeline Node: Yes`, Priority `Normal`; stores segment fluid (`CommonDiesel` or `AdditiveDiesel`) | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Countdown & Alerts | Computes `CountdownSeconds = (groupReserveVol + groupConsumerVol) / groupDemand`; exempt from `BuildingStarved` warning | `PipelineNetworkGraph.cs` / `PipelineFluidSystem.cs` |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | Priority Nomad raid target (`weight = 1.0`); chemical fire risk when destroyed full; collapses to `9.0 Steel` salvage rubble | `RivalNomadAISystem.cs` / `CombatAndDestructionSystem.cs` |
| Localization Keys | `SIM_BLD_RESERVE_TANK` (`"Reserve Tank"`) · `UI_BLD_TANK` (`"Tank (20)"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `4,738,664 bytes` (`4,627.6 KB` / `4.52 MB`) · `16,944 tris` · `uv_utilization=70.0%` |
| **5-View IoU & Tone Gain** | `front=0.9082` (`[1.000, 1.000, 1.000]`) · `right=0.9696` (`[1.095, 1.074, 1.018]`) · `back=0.9103` (`[1.000, 1.000, 0.966]`) · `left=0.9663` (`[0.886, 0.903, 0.887]`) · `top=0.9702` (`[1.220, 1.220, 1.201]`) |
| **UV Projection Coverage & Fallback** | `41.80%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.1255, 0.920, 0.0288]` · `dome_top=[1.000, 0.918, 0.039]` · `barrel_side=[0.875, 0.737, 0.157]` |
| **Emissive Sight-Glass** | `emit_max_rgb=[0.761, 0.333, 0.048]` (`sight_lo em_med=[0.325, 0.141, 0.020]`, dark bronze-amber upper level) |
| **Color & Snow Checks** | `shoulder p90=[0.855, 0.882, 0.914]` · `wheel p90=[0.812, 0.431, 0.424]` · `catwalk med=[0.369, 0.380, 0.400]` · `vent_cap med=[0.486, 0.498, 0.525]` · `hatch_lid med=[0.373, 0.380, 0.384]` |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned (`bld_reserve_tank_{diffuse.jpg,normal.png,orm.png}` + `.import`s); `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + built-in `image-generator`) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=410403`, `archetypes=42`, `pipes=125`, `avg_ms=0.285`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - Shortened `bund_end_L/R` Y-length (`2.48 → 2.08 m`) to eliminate coplanar Z-fighting at all 4 bund corners.
  - Added bolted terminal flange cap + grounded vertical support post (`Z=0.000`) beneath the right-end discharge elbow (`out_elbow`).
  - Staggered `sight_bezel_box`, `sight_cap_*`, `sight_glass_mid`, and `sight_glass_end_*` depths (`1–3 mm`) to eliminate coplanar crescent wedges in Cycles baking.
  - Trimmed an `18 px` protruding right-edge handwheel halo outside the dilated `ortho_alpha_front` mask on `paint_front.jpg` (`raw IoU=0.9798`, eliminating bbox-rectification horizontal squeeze from `0.9182`).
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180`):**
  - Clean silhouette and material cohesion across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` angles matching [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Rich molten-amber vertical fuel-level sight-glass (no blowout, no crescent artifacts), crisp crimson-red 5-spoke shutoff handwheel, dark diamond-bar catwalk grating, dark vent cap and fill hatch, bolted manways and rear inspection port, damp board-formed grey concrete with tie-rod dimples, organic wind-draped upper tank-shoulder snow drifts, matte dome roughness (`R=0.918`), and zero geometry clipping or floating parts.

## 6. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

`bld_reserve_tank` anchors district fuel buffering along the **Universal Cold Crank Ground Pipe Socket Standard** (`isPipelineNode: true`, Manhattan `<= 8` tiles):

- **Integrated Intake / Export Assemblies:** Replaced the initial plain dark iron piers and hidden side elbow with architectural hardware that unifies tank, bund, and pipe:
  - Sloped poured-concrete center cradle buttresses (`but_pipe_L`/`R`, tone-matched `Mat_ReserveTank_BundConc_Match` within `<1%` of `bund_end_L`) mirroring the exact silhouette of the corner bund buttresses.
  - Conical welded dome reinforcement collar skirts (`dome_skirt_L`/`R` + 12 bolts) seating flush into the curved dished end-domes.
  - Riveted girth clamp bands over the bund end-walls (`bund_clamp_L`/`R`) + curved steel saddle cradles (`pipe_saddle_L`/`R`) & bolted baseplates seating the cool gunmetal (`Mat_ReserveTank_SocketSteel_Match`) `Y = 0.880 m`, **`X = ±2.060 m`** 12-bolt sockets (`12 mm` proud hex bolts, inward-normal soot bore) seamlessly onto the bund.
  - Unobstructed front-facing inline crimson-red 5-spoke shutoff valve (`red_shutoff_valve` at `(1.73, -0.368, 0.880)`, `r = 0.145 m`) mounted directly onto the `+X` export manifold; `snow_bund_end_*` drifts split cleanly around both barrels.
- **Direct Bolt-to-Bolt Mating:** Shown live in `05_connected_3d.png` linking `#4 bld_refinery` (`-7.90`) ↔ `#7 bld_valve` (`-4.88`) ↔ `#5 bld_pipe` (`-3.00`) ↔ **HERO `#8 bld_reserve_tank` (`0.00`)** ↔ `#7 bld_valve` (`+3.00`) ↔ closed-loop `#6 bld_heated_pipe` (`+4.88`) ↔ `#1 bld_boiler` (`+7.62`), flanked by a twin `bld_reserve_tank` (`[-3.00, -5.40]`), `veh_snowplow`, `cit_engineer`, and `cit_worker`.
- **Tactical Role:** Buffers `180 L` (`140.4 L` initial) of `CommonDiesel` or `AdditiveDiesel` so districts run down `CountdownSeconds` during upstream outages; top Nomad raid target (`weight = 1.0`).

**Socket Upgrade Verification (2026-12-24, `$0.00`):**
- `16,944 tris`, `4.52 MB` (`4,738,664 bytes`), `coverage=41.80%`, `IoU=0.9082–0.9702`, `lid_orm_median=[0.1255, 0.920, 0.0288]`, `emit_max_rgb=[0.761, 0.333, 0.048]`, `bund_end_R prot=[0.529, 0.533, 0.522]` vs `bund_end_L=[0.533, 0.537, 0.518]`, zero orphan textures, zero bund-wall elbow ghosting on `+X` or `-X`, and **`M4_GODOT_VERIFY_OK`** (`glbs=49`, `total_tris=410403`, `avg_ms=0.285`, `tick=57`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
