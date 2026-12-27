# Asset #3 / 49 — Oil Well (`bld_oil_well`)

| Field | Value |
| :--- | :--- |
| **Name** | Oil Well |
| **Asset ID** | `bld_oil_well` (`VisualKind.BuildingOilWell = 21`) |
| **Category / Tier** | Building · Tier 1 — Thermal / Fuel Extraction |
| **Review Status** | **Approved** (Option A 5-View + `Y = 0.880 m` 12-bolt `-X`/`+X` pipe sockets — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_oil_well.glb`](../../../src/game/assets/meshes/bld_oil_well.glb) (`13,526 tris`, `4,172.9 KB` / `4.08 MiB` / `4,273,028 bytes`, `StudioHero_bld_oil_well_optA`, 2K projected Albedo JPEG + 1K Tangent Normal + 1K matte-calibrated ORM + 1K albedo-modulated amber Emission) |
| **Projection Alignment** | `front` IoU **`0.8544`** (widened by new `±1.280 m` socket stubs vs. Dec 22 plate; gain `[1.000, 1.000, 1.000]`) · `right` IoU **`0.9695`** (`[1.220, 1.220, 1.220]`) · `back` IoU **`0.8533`** (`[1.220, 1.220, 1.220]`) · `left` IoU **`0.9654`** (`[1.220, 1.220, 1.220]`) · `top` IoU **`0.9316`** (`[1.220, 1.220, 1.211]`) (`37.02%` valid atlas surface, `cos³` / `ndot > 0.10`, `depth_tol = 0.048 m`; fallback tone-matched `[1.300, 1.300, 1.300]`; protected gauge sphere `(0.76, 1.24, 0.56)` + `protected_cylinders_x` (`r = 0.285 m`) hugging steel sockets only; `project_emissive=true` + `emit_albedo_scale=0.62`) |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `pos=(-1.292, 0.000, -1.959)` · `size=(2.584 × 3.357 × 3.979 m)` (strictly grounded at `Y = 0.000`; `±1.280 m` flange mating faces + `12 mm` proud hex bolts) |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_oil_well.py`](../../../tools/assets/studio/hero_bld_oil_well.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the brutalist pumpjack oil well on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world frozen industrial oilfield placement with overhead crude pipelines, distant Diesel Refinery, plowed supply road, and workers |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_oil_well_turnaround.jpg`](../../concepts/assets/bld_oil_well_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_oil_well.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Oil Well** (`bld_oil_well`) — a brutalist dieselpunk pumpjack perched atop a buttressed poured-concrete pedestal with an open steel lattice Samson-post tower, arched riveted horsehead, spoked crank counterweights, and rear armored diesel motor house with a capped exhaust stack, brass pressure gauge, warm amber viewing slit, and crimson shutoff valves.

## 2. Why It Exists

- **Upstream anchor of the Diesel-Only Universe:** Extracts raw Crude Oil that feeds Diesel Refineries (`3.2 L/s` base), keeping Boilers, Greenhouses, Snowplows, and armored fleets alive.
- **Drives territorial expansion & outpost defense:** Outer crude deposits pull players beyond the Expedition Core's thermal shelter and expose wells to Nomad Raiders (`weight = 0.65`).
- **Depletion tension without softlocks:** Wells progressively exhaust from `600` richness down to a guaranteed **`20%` (`0.64 L/s`) residual floor** so a colony never permanently stalls, pushing players to claim fresh frontier wells while raising `OilWellExhausting` alerts below `25%`.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `15` | `BuildingCatalog.cs` |
| Shift Schedule | `2×12h` (`2 Workers` per shift; stalls when `staffRatio <= 0.01`) | `BuildingCatalog.cs` / `PipelineFluidSystem.cs` |
| Base Crude Oil Yield | `3.2 L/s` (feeds global `CrudeOil`, capped at `800 L`) | `BuildingCatalog.cs` / `PipelineFluidSystem.cs` |
| Richness & Depletion | `InitialRichness = 600`, drains `yield × 0.03` per tick | `SimulationWorld.cs` / `PipelineFluidSystem.cs` |
| Anti-Softlock Floor | `20%` residual (`0.64 L/s`); alerts below `25%` (`OilWellExhausting`) | `SimulationWorld.cs` / `PipelineFluidSystem.cs` |
| Local Tank / Network | `30 L` (`19.5 L` initial), `Pipeline Node: Yes`, Priority `Normal` | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Grid Footprint / Collision | `8×8` square lot · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | `SpatialCollisionSystem.cs` |
| Raider AI Weight | `0.65` | `RivalNomadAISystem.cs` |
| Ruin Profile | Moderate chemical fire risk, low steel return | `docs/05-building-tree.md` |
| Localization Key | `SIM_BLD_OIL_WELL` | `SimBridgeNode.cs` |

---

## 4. Pipeline & Verification Metrics

| Pipeline | Spend | Mesh / Size | Verdict |
| :--- | :--- | :--- | :--- |
| **Cycles v2 Base** (Blender 5.3 + procedural + 2K Nano Banana maps) | `$0.00` | `12,218 tris` · `6.04 MB` | Clean pumpjack & concrete pedestal grounded at `Y = 0.000`, `70.0%` UV utilization (`94.7%` valid baked UV texels). Fixed clay-review defects: proud front stairs, flush anchored cage-ladder hoops, unobstructed brass pressure gauge, continuous 24-segment bull-gear torus rim, `Mat_OilWell_Amber_Slit` (`0.85`). |
| **Option A — 5-View Final Polish + Matte Roof ORM** | **`$0.00`** | `12,218 tris` · **`5.21 MB`** · **`39.1%`** proj. | **Installed final candidate:** `0.9656–0.9954` 5-view IoU (`left` surgically cleaned), matte upward roof/deck ORM (`upward_rough_target = 0.86`, `lid_orm_median = [0.000, 0.910, 0.0075]`, plinth deck `0.92×` / motor roof `0.84×` darkening), `v2` fallback gain `[1.300, 1.300, 1.300]`, projected + albedo-modulated burnt-amber emission (`optA_maps/bld_oil_well_emit.png`, `emit_max_rgb = [0.783, 0.326, 0.041]`, `emit_tint_srgb = [0.96, 0.40, 0.05]`, `emit_strength_scale = 0.82`), `along_z` turntable framing fix in [`render_asset_turntable.gd`](../../../tools/assets/render_asset_turntable.gd), 6 legacy extracted textures/imports pruned, stale UID cache cleared (**zero** reimport errors). Passes **`M4_GODOT_VERIFY_OK`** (`glbs=49`, `total_tris=225706`, `archetypes=42`, `pipes=125`, `avg_ms=0.276`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

**Final verification status (`04_real_render_3d.png` + `-X` turntable check):**
- **`mh_slit_glow` & `beacon_bulb` resolved:** Enabling backward-compatible `project_emissive` + `modulate_emit_from_albedo` in [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) projected `paint_right.jpg`'s recessed burnt-amber gradient and drove `emit` intensity from projected albedo luminance/warmth (`emit_max_rgb = [0.783, 0.326, 0.041]`). In `SIDE` and `3/4 HERO`, the viewing slit now reads as a dark-framed recessed amber glow matching `01_concept_alone.jpg` with zero flat butter-yellow blowout.
- **`-X` flank wedge resolved:** `paint_left.jpg` was surgically repainted to remove the extra lower-right triangular plinth wedge (`left` IoU `0.9656`) and verified live on the 3D mesh via a `yaw=180` scratch turntable render (`SIDE` and `3/4 HERO` show spotless flat board-formed concrete).
- **Remaining nuances:** None visible from `FRONT`, `SIDE` (`+X` or `-X`), `BACK`, or `3/4 HERO`.
- **Approved base (2026-12-22).**

---

## 5. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

`bld_oil_well` connects to the frontier crude extraction chain in **two** ways:

1. **Physical Crude Pipeline Hub (`isPipelineNode: true`, Manhattan `<= 8` tiles, standardized `Y = 0.880 m` 12-bolt sockets):**
   - Symmetrical `-X` and `+X` sockets via `HeroSceneBuilder.add_standard_pipe_socket()` with outer mating faces at **`X = ±1.280 m`**, **`Z = 0.000`**, **`Y = 0.880 m`** (`r_out = 0.270 m`, 12 proud hex bolts, `r_bore = 0.156 m` inward-normal soot bore, cradled on concrete saddle piers `pier_socket_L`/`pier_socket_R`; rear flank buttresses `butt_RL`/`butt_RR` shifted to Blender `Y = +0.39` to open a clean center bay clear of handrails and crude collector piping).
   - Mates **bolt-to-bolt** (`6 mm` gasket kiss) on `-X` to twin upstream `bld_oil_well` units (`X = -4.44`) via `bld_pipe` (`-2.22`), and on `+X` through `bld_pipe` (`+2.22`) ↔ `bld_valve` (`+4.10`) ↔ `bld_heated_pipe` (`+5.98`) into downstream **`bld_refinery`** (`+8.92`, `1:1` Crude→Diesel conversion) and field **`bld_reserve_tank`** (`[-4.44, -5.60]`).
2. **Operational Ecosystem & Frontier Defense:**
   - Requires `2 Workers` per `12h` shift (`3.2 L/s` base Crude Oil yield down to a `20%` / `0.64 L/s` anti-softlock floor), plowed supply road access (`veh_snowplow`), and pulls Nomad Raiders (`weight = 0.65`) toward exposed frontier wells.

**Socket Upgrade Verification (2026-12-24, `$0.00`):**
- `13,526 tris`, `5.44 MB` (`5,704,768 bytes` / `5,571.1 KB`), `coverage_pct=37.02%`, `lid_orm_median=[0.000, 0.910, 0.0075]`, `emit_max_rgb=[0.784, 0.327, 0.041]`, zero orphaned textures.
- Tight `protected_cylinders_x` (`r_max = 0.285 m`) isolates native Cycles steel on the circular flanges/bolts/soot bores while projecting matching pale weathered board-formed concrete across `pier_socket_L`/`R` and relocated `butt_RL`/`butt_RR`.
- Passes `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=405591 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.288 tick=57`. *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
