# Asset #4 / 49 — Diesel Refinery (`bld_refinery`)

| Field | Value |
| :--- | :--- |
| **Name** | Diesel Refinery (Basic Refinery) |
| **Asset ID** | `bld_refinery` (`VisualKind.BuildingRefinery = 3`) |
| **Category / Tier** | Building · Tier 1 — Thermal / Fuel Refining |
| **Review Status** | **Approved** (Option A 5-View + `Y = 0.880 m` 12-bolt `-X`/`+X` pipe sockets — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_refinery.glb`](../../../src/game/assets/meshes/bld_refinery.glb) (`22,292 tris`, `4,740.7 KB` / `4.63 MiB` / `4,854,452 bytes`, `StudioHero_bld_refinery_optA`, 2K projected Albedo JPEG + 1K Tangent Normal + 1K matte-calibrated ORM + 1K dual-hue amber+cyan albedo-modulated Emission) |
| **Projection Alignment** | `front` IoU **`0.8604`** (widened by new `±2.080 m` socket stubs vs. Dec 22 plate; gain `[1.000, 1.000, 1.000]`) · `right` IoU **`0.9518`** (`[0.916, 0.937, 0.920]`) · `back` IoU **`0.8593`** (`[0.916, 0.937, 0.920]`) · `left` IoU **`0.9425`** (`[0.841, 0.880, 0.866]`) · `top` IoU **`0.9697`** (`[0.936, 0.957, 1.044]`) (`33.53%` valid atlas surface, `cos³` / `ndot > 0.10`, `depth_tol = 0.048 m`; fallback tone-matched `[1.300, 1.300, 1.300]`; `protected_boxes` + `protected_cylinders_x` (`r = 0.285 m`) isolate new steel sockets/manifolds/risers/columns; `project_emissive=true`, `emit_albedo_scale=0.68`, `emit_tint_srgb=null`) |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `pos=(-2.092, 0.000, -2.000)` · `size=(4.184 × 4.671 × 4.000 m)` (strictly grounded at `Y = 0.000`; `±2.080 m` flange mating faces + `12 mm` proud hex bolts) |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_refinery.py`](../../../tools/assets/studio/hero_bld_refinery.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the brutalist distillation refinery on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world frozen industrial oil quarter placement with overhead pipelines, distant Oil Well & Reserve Tank, plowed supply road, and workers |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_refinery_turnaround.jpg`](../../concepts/assets/bld_refinery_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_refinery.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Diesel Refinery** (`bld_refinery`) — a brutalist dieselpunk cracking refinery built on a poured-concrete foundation slab with a warm-lit concrete control shack, twin horizontal riveted fuel storage tanks plumbed with oxidized verdigris-teal manifolds and frosted cyan sight-glass portholes, an L-shaped braced steel catwalk with double guardrails, rear heat-exchanger drums, and three domed distillation towers linked by thick flanged overhead U-arch crossover pipes.

## 2. Why It Exists

- **Converts crude into usable colony power:** Refines raw `CrudeOil` extracted by Oil Wells into `CommonDiesel`, feeding District Boilers, Greenhouses, Snowplows, and armored vehicles in a diesel-only energy economy.
- **Fast Tier 1 backbone with a winter catch:** Cheap and fast to erect early (`30 Steel`), but **cannot synthesize Additive Diesel** — setting up the critical Tier 2 transition before severe blizzards gelify common-diesel lines.
- **High-value tactical hazard:** Carries a **high chemical fire risk** when destroyed (`docs/05-building-tree.md`), pushing players to separate tankage, protect pipelines with isolation valves, and defend refinery quarters.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `30` | `BuildingCatalog.cs` |
| Shift Schedule | `2×12h` (`3 Workers` per shift; flags `Understaffed` when `staffRatio <= 0.01`) | `BuildingCatalog.cs` / `PipelineFluidSystem.cs` |
| Common Diesel Output | `2.4 L/s` base (scaled by `staffRatio` and available `CrudeOil`) | `BuildingCatalog.cs` / `PipelineFluidSystem.cs` |
| Crude Oil Consumption | `1.04×` output (`2.496 L/s` crude at full `2.4 L/s` rate) | `PipelineFluidSystem.cs` |
| Local Tank / Network | `40 L` Common Diesel buffer (`35 L` initial), `Pipeline Node: Yes`, Priority `Normal` | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Grid Footprint / Collision | `8×8` square lot · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | `SpatialCollisionSystem.cs` |
| Ruin Profile | High chemical fire risk, medium steel salvage return | `docs/05-building-tree.md` |
| Localization Keys | `SIM_BLD_REFINERY` (`"Basic Refinery"`) · `UI_BLD_REFINERY` (`"Refinery (30)"`) | `SimBridgeNode.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Pipeline | Spend | Mesh / Size | Verdict |
| :--- | :--- | :--- | :--- |
| **Cycles v2 Base** (Blender 5.3 + procedural + 3K Nano Banana maps) | `$0.00` | `20,632 tris` · `6.61 MB` | Clean distillation complex grounded at `Y = 0.000`, `70.0%` UV utilization (`92.3%` valid baked UV texels). Clay-gate fixes applied before painting: separated `tower_main_ladder` & `pipe_t3_left_arch`, eliminated coplanar catwalk deck seam, cleared `+X` annex window from rear drop pipe, raised `ctrl_win` above electrical box, removed awkward front tank-dome bump, smoothed crow's-nest rings to 24 segs. |
| **Option A — 5-View Final Polish + Matte Dome/Tank ORM + Dual-Hue Emission** | **`$0.00`** | `20,632 tris` · **`5.52 MB`** · **`35.2%`** proj. | **Installed final candidate:** `0.9495–0.9987` 5-view IoU (`top` exact 0-px bbox match), diamond steel grating catwalk deck, oxidized verdigris-teal tank manifolds, matte curved-dome/tank/cap ORM (`global_rough_floor = 0.74`, `global_metal_cap = 0.16`, `upward_nz_lo..hi = 0.22..0.72`, `upward_rough_target = 0.88`, `upward_metal_drop = 0.82`, `lid_rough_target = 0.92`, `lid_orm_median = [0.502, 0.920, 0.0035]`; `tank_upper` / `tower_domes` `[R=0.9176, M=0.0275]`; `ctrl_cap` / `annex_cap` `[R=0.9176, M=0.000]`), `v2` fallback gain `[1.300, 1.300, 1.300]`, dual-hue projected/modulated emission (`emit_tint_srgb = null`, `emit_max_rgb = [0.827, 0.819, 0.850]`), symmetrical `view_depth` turntable framing fix in [`render_asset_turntable.gd`](../../../tools/assets/render_asset_turntable.gd), 6 legacy extracted textures/imports pruned. Passes **`M4_GODOT_VERIFY_OK`** (`glbs=49`, `total_tris=241138`, `archetypes=42`, `pipes=125`, `avg_ms=0.275`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

**Final verification status (`04_real_render_3d.png` + `-X` turntable check vs. Concepts):**
- **Symmetrical `SIDE` framing resolved:** Replaced `along_z` check with symmetrical `view_depth = |sin(yaw)|·half_x + |cos(yaw)|·half_z` in [`render_asset_turntable.gd`](../../../tools/assets/render_asset_turntable.gd). `SIDE` (`+X` and `-X`) now shares generous, identical bottom and top margins with `FRONT` and `BACK`.
- **Matte domes, tanks & concrete caps resolved:** Added backward-compatible `global_rough_floor`, `global_metal_cap`, `upward_nz_lo/hi`, and `upward_metal_drop` controls in [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py). Concrete roof caps, horizontal tank barrels, and all three distillation domes now read as matte weathered gouache steel/concrete (`R = 0.9176`, `M = 0.000–0.0275`) with zero grazing sheen glare, while warm amber gridded windows and the frosted cyan sight-glass porthole remain crisp and luminous.
- **Remaining nuances:** None visible across `FRONT`, `SIDE` (`+X` or `-X`), `BACK`, or `3/4 HERO`.
- **Approved base (2026-12-22).**

---

## 5. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

`bld_refinery` serves as the central Crude-to-Diesel bridge in the colony pipeline network:

1. **Physical Crude-to-Diesel Pipeline Hub (`isPipelineNode: true`, Manhattan `<= 8` tiles, standardized `Y = 0.880 m` 12-bolt sockets):**
   - Symmetrical `-X` Crude Oil intake and `+X` Common Diesel export sockets via `HeroSceneBuilder.add_standard_pipe_socket()` with outer mating faces at **`X = ±2.080 m`**, **`Z = 0.000`**, **`Y = 0.880 m`** (`r_out = 0.270 m`, 12 proud hex bolts, `r_bore = 0.156 m` inward-normal soot bore), backed by riveted intake/export manifold boxes, vertical catwalk risers, inward tank feed pipe (`manifold_L_feed`), and steel saddle piers (`pier_socket_L`/`pier_socket_R`) standing on `plinth_slab`. Shifted `cat_col_4`/`cat_col_7` to Blender `Y = +0.36` and tucked `aux_pump_drum` inboard (`1.54, 0.34, 0.28`) to keep `tank_R_sight_side` (`Y = -0.46`) and `east_pump_body` unobstructed.
   - Mates **bolt-to-bolt** (`6 mm` gasket kiss) upstream (`-X`) via `bld_heated_pipe` (`-3.02`) ↔ `bld_valve` (`-4.90`) ↔ `bld_pipe` (`-6.78`) to `#3 bld_oil_well` (`-9.00`, `2.496 L/s` crude draw at full load), and downstream (`+X`) via `bld_heated_pipe` (`+3.02`) ↔ `bld_valve` (`+4.90`) ↔ `bld_pipe` (`+6.78`) to `#1 bld_boiler` (`+9.52`, `2.4 L/s` Common Diesel export) alongside `bld_reserve_tank` (`[+4.90, -5.80]`).
2. **Operational Ecosystem & Fire-Isolation Safety:**
   - Staffed by `3 Workers` per `12h` shift (`40 L` Common Diesel buffer, plowed road access via `veh_snowplow`). Because destruction carries a **high chemical fire risk**, flanking `bld_valve` isolation units cut upstream crude and downstream diesel runs cleanly during emergencies.

**Socket Upgrade Verification (2026-12-24, `$0.00`):**
- `22,292 tris`, `5.84 MB` (`6,127,852 bytes` / `5,984.2 KB`), `coverage_pct=33.53%`, `lid_orm_median=[0.3765, 0.920, 0.0035]`, `emit_max_rgb=[0.845, 0.819, 0.850]`, zero orphaned textures.
- `protected_boxes` + `protected_cylinders_x` (`r_max = 0.285 m`) keep new risers/manifolds/flanges cleanly on native Cycles dark iron/steel with zero sky bleed while leaving `ctrl_win`, `east_win`, and frosted cyan `tank_R_sight_side` intact.
- Passes `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=407251 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.295 tick=57`. *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
