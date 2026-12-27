# Asset #6 / 49 — Heated Diesel Pipe (`bld_heated_pipe`)

| Field | Value |
| :--- | :--- |
| **Name** | Heated Diesel Pipe (Heated Pipeline) |
| **Asset ID** | `bld_heated_pipe` (`VisualKind.BuildingHeatedPipe = 31`) |
| **Category / Tier** | Building · Tier 2 — Thermal / Fuel Infrastructure |
| **Review Status** | **Approved** (Option A 5-View + Closed heat-trace return loop & universal `Y = 0.880 m` connections — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_heated_pipe.glb`](../../../src/game/assets/meshes/bld_heated_pipe.glb) (`11,008 tris`, `1,542.9 KB` / `1.51 MiB` / `1,579,904 bytes`, `StudioHero_bld_heated_pipe_optA`, 2K projected Albedo JPEG + 1K Tangent Normal + 1K matte-calibrated ORM + 1K albedo-modulated Emission) |
| **Projection Alignment** | `front` IoU **`0.8688`** (gain `[1.000, 1.000, 1.000]`) · `right` IoU **`0.9916`** (`[1.203, 1.158, 1.076]`) · `back` IoU **`0.8687`** (`[1.055, 1.036, 1.000]`) · `left` IoU **`0.9914`** (`[1.180, 1.136, 1.037]`) · `top` IoU **`0.9899`** (`[1.220, 1.220, 1.220]`) (`53.70%` valid atlas surface, `cos³` / `ndot > 0.10`, `depth_tol = 0.048 m`, `white_leak_luma = 0.985`, `white_leak_v2_max = 0.04`; fallback tone-matched `[1.300, 1.300, 1.300]`; `2` `protected_cylinders_x` upper soot bores + `2` `protected_boxes` around closed heat-trace return elbows; `emit_max_rgb = [0.787, 0.344, 0.049]`) |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `pos=(-0.954, 0.000, -0.393)` · `size=(1.908 × 1.157 × 0.781 m)` (`max Z = +0.388`, strictly grounded at `Y = 0.000`, inside `±0.45 m` collision) |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_heated_pipe.py`](../../../tools/assets/studio/hero_bld_heated_pipe.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the dual-tier heated diesel pipe on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard corridor of heated diesel pipes with glowing amber thermal gauges linking a Refinery and District Boiler |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_heated_pipe_turnaround.jpg`](../../concepts/assets/bld_heated_pipe_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_heated_pipe.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Heated Diesel Pipe** (`bld_heated_pipe`) — a dual-tier insulated dieselpunk conduit carrying a heavy riveted main diesel line above a parallel steam-trace return pipe, anchored on a tall battered poured-concrete pier with twin riveted steel H-strap hanger brackets, paired central manifold clamp collars, a glowing warm molten-amber gridded thermal sight-glass gauge on the front face, and a bolted hinged inspection hatch with a brass shutoff handwheel at the rear.

## 2. Why It Exists

- **Prevents arterial winter freeze-ups:** Upgrades critical trunk spans beyond unheated pipe (`bld_pipe`) so `CommonDiesel` stays fluid during severe blizzards and whiteouts without relying purely on scarce `AdditiveDiesel`.
- **Adds continuous fuel-management tension:** Each segment burns `0.02 L/s` from a `4 L` local buffer (`130 s` opening / `200 s` full), forcing players to guard heated corridors against fuel starvation.
- **High-value maintenance target:** Unlike cheap `2 Steel` unheated pipe, rupturing a `6 Steel` heated segment demands an Engineer and additional steel to rebuild (`docs/05-building-tree.md`).

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `6` | `BuildingCatalog.cs` |
| Shift / Crew | Passive (`0` required crew, `2×12h` default schedule) | `BuildingCatalog.cs` |
| Diesel Burn Rate | `0.02 L/s` | `BuildingCatalog.cs` |
| Local Tank / Network | `4 L` capacity (`2.6 L` initial = `65%` default → `130 s` opening / `200 s` full buffer), `Pipeline Node: Yes`, Priority `Normal`, `IsHeated = 1` | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Anti-Gelification | Prevents `CommonDiesel` gelification during `SevereBlizzard` (`<= -35°C` tile / `-40°C` ambient) and `Whiteout` provided node is not `StarvedOfFuel` | `PipelineNetworkGraph.cs` |
| Collision / Clearance | Linear infra (`IsLinearInfra = true`) · `0.52 × 0.45 m` half-extents (`1.04 × 0.90 m` solid); `1`-tile min clearance from linear infra, `2`-tile from buildings | `SpatialCollisionSystem.cs` |
| Ruin Profile | Rupture requires an Engineer and extra steel to rebuild | `docs/05-building-tree.md` |
| Localization Key | `SIM_BLD_HEATED_PIPE` (`"Heated Pipeline"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Pipeline | Spend | Mesh / Size | Verdict |
| :--- | :--- | :--- | :--- |
| **Cycles v2 Base** (Blender 5.3 + procedural + 3K Nano Banana maps) | `$0.00` | `11,524 tris` · `5.81 MB` (`5,945.2 KB`) | Dual-tier heated pipe trestle strictly grounded at `Y = 0.000`, `70.0%` UV utilization (`86.2%` valid baked UV texels), `has_emit=True`. Root-cause fixes applied in [`hero_bld_heated_pipe.py`](../../../tools/assets/studio/hero_bld_heated_pipe.py): (1) offset flange inner rings (`r_in = 0.162 / 0.066`) with `Mat_HeatedPipe_Dark_Bore` to eliminate coplanar pipe-mouth Z-fighting; (2) extended stepped front porthole turret (`Y = -0.376`, bolts `-0.388` Godot `+Z`) so the bronze bezel clears the `34°` perspective `r = 0.268` end-flange in `SIDE` (`+X` / `-X`) while staying balanced with `rear_valve` (`-0.393`) and inside `±0.45 m` collision. |
| **Option A — 5-View Final Polish + Snow Caps & Matte ORM** | **`$0.00`** | `11,524 tris` · **`4.38 MB`** (`4,488.7 KB` / `4,596,400 bytes`) · **`53.60%`** proj. | **Installed final candidate:** `0.9828–0.9916` 5-view IoU via `run_option_a_asset.py`; added configurable `white_leak_luma = 0.985` / `white_leak_v2_max = 0.04` in [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) so painted Arctic snow caps stop getting discarded against dark v2 steel (`top_crown med = [0.753, 0.792, 0.824]`, `p90 = [0.882, 0.910, 0.933]`); albedo-modulated molten-amber gridded sight-glass (`emit_max_rgb = [0.787, 0.344, 0.049]`); matte curved-pipe ORM (`lid_orm_median = [0.749, 0.920, 0.0288]`); `4` `protected_cylinders_x` radial bore masks (`upper_bore` & `lower_bore med = [0.114, 0.125, 0.137]`); zero legacy extracted textures; zero reimport warnings. Passes **`M4_GODOT_VERIFY_OK`** (`glbs=49`, `total_tris=258920`, `archetypes=42`, `pipes=125`, `avg_ms=0.276`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

**Final verification status (`04_real_render_3d.png` + `-X` turntable check vs. Concepts):**
- **Soot-black hollow bores resolved:** Offset `flange_uL/uR` (`r_in = 0.162`) and `flange_lL/lR` (`r_in = 0.066`) with `Mat_HeatedPipe_Dark_Bore` hold both upper and lower mouths at **`[0.114, 0.125, 0.137]`** with zero Z-fighting teeth or back-face culling across `+X`, `-X`, and `3/4 HERO`.
- **`SIDE` front-turret clearance resolved:** The extended riveted front porthole turret and bronze outer bezel (`+0.388` Godot Z) peek crisply past the flange edge on LEFT of `+X` `SIDE` and RIGHT of `-X` `SIDE`, balancing the antique brass 5-spoke rear handwheel (`-0.393`) while remaining strictly inside `±0.45 m` collision.
- **Arctic snow-cap parity resolved:** Configurable white-leak drop (`0.985` / `0.04`) + repainted `paint_top_v2` drape 4 organic cool-white snow caps cleanly across all 4 bare upper pipe barrel crowns (`top_crown p90 = [0.882, 0.910, 0.933]`), while keeping the central drum, bolted vent cap, paired clamp collars, hanger bands, and end-flange rims dark weathered riveted gunmetal/iron.
- **Remaining nuances:** None visible across `FRONT`, `SIDE` (`+X` or `-X`), `BACK`, or `3/4 HERO`.
- **Closed Heat-Trace Loop Upgrade (2026-12-24, `$0.00`):** Replaced the dangling outer `Y = 0.420 m` lower steam-trace pipe ends (`X = ±0.90 m`) with self-contained 90° flanged return elbows (`trace_loop_L`/`R`, `bend_radius = 0.135 m`) rising at `X = ±0.56 m` back into the underside of the main `Y = 0.880 m` barrel, complete with pier penetration collars (`±0.275 m`), pre-elbow horizontal collars (`±0.415 m`), and upper T-junction collars (`±0.56 m, Z = 0.648 m`). `bld_heated_pipe` now mates cleanly with every single-port `Y = 0.880 m` building, valve, and unheated pipe with zero dangling stubs. Verified `11,008 tris`, `4.30 MB` (`4,505,600 bytes`), `coverage = 53.70%`, `IoU = 0.8687–0.9916`, `lid_orm_median = [0.749, 0.920, 0.0288]`, `emit_max_rgb = [0.787, 0.344, 0.049]`, zero orphan textures, `verify_neg_x.png` clean, and **`M4_GODOT_VERIFY_OK`** (`glbs=49 total_tris=406735 archetypes=42 pipes=125 avg_ms=0.277 tick=57`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

---

## 5. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

`bld_heated_pipe` is the anti-freeze arterial trunk upgrade sharing the **Universal Cold Crank Ground Pipe Socket Standard** (`isPipelineNode: true`, `IsHeated = 1`, Manhattan `<= 8` tiles):

- **Closed Heat-Trace Loop + Single Universal Interface:** Self-contained 90° flanged return elbows (`X = ±0.56 m`, `bend_radius = 0.135 m`) eliminate dangling lower stubs so `bld_heated_pipe` exposes the exact **`Y = 0.880 m`, `Z = 0.000`, `r_out = 0.270 m` 12-bolt flange** (`1.88 m` center-to-center pitch) matching every other asset.
- **Direct Bolt-to-Bolt Mating:** Shown live in `05_connected_3d.png` linking `#4 bld_refinery` (`-6.78`) ↔ `#5 bld_pipe` (`-3.76`) ↔ `#6 bld_heated_pipe` (`-1.88`) ↔ **HERO `#6 bld_heated_pipe` (`0.00`)** ↔ `#7 bld_valve` (`+1.88`) ↔ `#6 bld_heated_pipe` (`+3.76`) ↔ `#1 bld_boiler` (`+6.50`), alongside `veh_snowplow`, `cit_engineer`, and `cit_worker`.
- **Network & Failure Rules:** Burns `0.02 L/s` (`4 L` local buffer → `130 s` opening / `200 s` full) to prevent `CommonDiesel` gelification during `SevereBlizzard` and `Whiteout`; rupture requires an Engineer (`cit_engineer`) and extra steel to rebuild.
