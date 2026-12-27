# Asset #5 / 49 — Unheated Diesel Pipe (`bld_pipe`)

| Field | Value |
| :--- | :--- |
| **Name** | Unheated Diesel Pipe (Pipeline) |
| **Asset ID** | `bld_pipe` (`VisualKind.BuildingPipe = 22`) |
| **Category / Tier** | Building · Tier 1 — Thermal / Fuel Infrastructure |
| **Review Status** | **Approved** (Option A 5-View + Universal `Y = 0.880 m` 12-bolt connections — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_pipe.glb`](../../../src/game/assets/meshes/bld_pipe.glb) (`7,906 tris`, `1,213.2 KB` / `1.18 MiB` / `1,242,352 bytes`, `StudioHero_bld_pipe_optA`, 2K projected Albedo JPEG + 1K Tangent Normal + 1K matte-calibrated ORM) |
| **Projection Alignment** | `front` IoU **`0.9845`** (gain `[1.000, 1.000, 1.000]`) · `right` IoU **`0.9668`** (`[1.170, 1.193, 1.098]`) · `back` IoU **`0.9820`** (`[1.102, 1.101, 1.057]`) · `left` IoU **`0.9683`** (`[1.219, 1.217, 1.164]`) · `top` IoU **`0.9749`** (`[1.220, 1.220, 1.220]`) (`54.5%` valid atlas surface, `cos³` / `ndot > 0.10`, `depth_tol = 0.048 m`; fallback tone-matched `[1.300, 1.300, 1.300]`; protected gauge sphere `(0.00, -0.355, 0.88)` `r=0.115`; radial inner-bore protection `protected_cylinders_x` `r_max=0.175`) |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `pos=(-0.956, 0.000, -0.430)` · `size=(1.912 × 1.149 × 0.809 m)` (strictly grounded at `Y = 0.000`, inside `±0.45 m` collision) |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_pipe.py`](../../../tools/assets/studio/hero_bld_pipe.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the unheated diesel pipe trestle span on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world frozen industrial pipeline corridor linking a Refinery and District Boiler alongside a plowed snowy road |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_pipe_turnaround.jpg`](../../concepts/assets/bld_pipe_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_pipe.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Unheated Diesel Pipe** (`bld_pipe`) — a heavy modular brutalist dieselpunk conduit spanning a chamfered poured-concrete footing pier on a riveted steel X-braced A-frame trestle, featuring a hollow-bore gunmetal barrel with 12-bolt circular end-flanges, riveted girth bands, an oxidized verdigris-teal expansion collar, an antique brass enamel pressure gauge with siphon tube, a bolted rear inspection hatch, and a 5-spoke cast-iron handwheel valve.

## 2. Why It Exists

- **Low-cost arterial backbone:** Links Oil Wells, Diesel Refineries, Reserve Tanks, District Boilers, and industry for only `2 Steel` with zero crew requirement.
- **Drives winter logistics tension:** Carries either `CommonDiesel` or `AdditiveDiesel` per connected segment. Unheated `CommonDiesel` segments **gelify** in severe blizzards unless purged with Additive Diesel via Isolation Valves or upgraded to Heated Pipes (`bld_heated_pipe`).
- **Tactical vulnerability:** Pipe ruptures drain the connected segment back to the nearest Isolation Valve (`docs/05-building-tree.md`), rewarding segmented valve layouts.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `2` | `BuildingCatalog.cs` |
| Shift / Crew | Passive (`0` required crew, `2×12h` default schedule) | `BuildingCatalog.cs` |
| Local Tank / Network | `0 L` local tank, `Pipeline Node: Yes`, Priority `Normal`, `IsHeated = 0` | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Gelification Behavior | `IsGelified = 1` on `CommonDiesel` at `<= -40°C` (M1) or `Whiteout` / `SevereBlizzard` with local tile `<= -35°C` (M2+); immune on `AdditiveDiesel`; thawed by Engineers or warming weather | `PipelineNetworkGraph.cs` / `CitizenRoutineSystem.cs` |
| Collision / Clearance | Linear infra (`IsLinearInfra = true`) · `0.52 × 0.45 m` half-extents (`1.04 × 0.90 m` solid); `1`-tile min clearance from linear infra, `2`-tile from buildings | `SpatialCollisionSystem.cs` |
| Ruin Profile | Rupture drains segment to nearest Isolation Valve | `docs/05-building-tree.md` |
| Localization Keys | `SIM_BLD_PIPE` (`"Pipeline"`) · `UI_BLD_PIPE` (`"Pipe (2)"`) | `SimBridgeNode.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Pipeline | Spend | Mesh / Size | Verdict |
| :--- | :--- | :--- | :--- |
| **Cycles v2 Base** (Blender 5.3 + procedural + 3K Nano Banana maps) | `$0.00` | `7,906 tris` · `5.29 MB` | Modular hollow-bore pipe trestle grounded at `Y = 0.000`, `70.0%` UV utilization (`84.2%` valid baked UV texels). Clay-gate & polish fixes: removed 4 oval snow pads, widened side X-brace gusset, reversed inner bore cylinder wall normals (`bmesh.ops.reverse_faces`) + separated outward baffle caps, switched `Mat_Pipe_Dark_Bore` to unlinked soot-black (`0.012, 0.015, 0.018`), sleeked end-flanges to `r=0.270 m`, extended `pipe_gauge` (`Y=-0.355`) and `rear_valve` (`X=-0.42, Y=+0.385`) w/ solid `rear_valve_neck`. |
| **Option A — 5-View Final Polish + Matte Pipe ORM** | **`$0.00`** | `7,906 tris` · **`3.81 MB`** · **`54.5%`** proj. | **Installed final candidate:** `0.9668–0.9845` 5-view IoU via `run_option_a_asset.py`, crisp protected antique brass pressure gauge dial, oxidized verdigris-teal expansion collar w/ tan strips, bolted rear hatch & 5-spoke cast-iron handwheel, matte curved-pipe ORM (`lid_orm_median = [0.749, 0.920, 0.0288]`), radial inner-bore protection (`protected_cylinders_x`, `bore_wall` & `baffle` median **`[0.110, 0.125, 0.137]`**, `outer_end` median `[0.329, 0.333, 0.357]`), zero legacy extracted textures, zero reimport warnings. Passes **`M4_GODOT_VERIFY_OK`** (`glbs=49`, `total_tris=248100`, `archetypes=42`, `pipes=125`, `avg_ms=0.276`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

**Final verification status (`04_real_render_3d.png` + `-X` turntable check vs. Concepts):**
- **Soot-black hollow bores resolved:** Unlinked soot-black `Mat_Pipe_Dark_Bore` + radial `protected_cylinders_x` (`r_max = 0.175`, added to [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py)) kept both inner bore cavities deep dark charcoal (`median [0.110, 0.125, 0.137]`, zero culling) with zero stripes on the outer cylindrical pipe barrel (`outer_end` median `[0.329, 0.333, 0.357]`).
- **`SIDE` gauge & handwheel clearance resolved:** Sleeked `r=0.270 m` 12-bolt flanges + extended `pipe_gauge` (`Y=-0.355`) and `rear_valve` (`X=-0.42, Y=+0.385` w/ `rear_valve_neck`) read clearly left & right of the flange on both `+X` and `-X` under `34°` perspective while remaining within `±0.45 m` collision.
- **Remaining nuances:** None visible across `FRONT`, `SIDE` (`+X` or `-X`), `BACK`, or `3/4 HERO`.
- **Approved base (2026-12-22).**

---

## 5. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

`bld_pipe` defines the **Universal Cold Crank Ground Pipe Socket Standard** shared across all `23` `PipeNode` buildings (`isPipelineNode: true`, `IsHeated = 0`, Manhattan `<= 8` tiles):

- **Canonical Interface:** **`Y = 0.880 m`**, **`Z = 0.000`**, **`r_pipe = 0.205 m`**, **`r_bore = 0.156 m`** inward-normal soot bore, **`r_out = 0.270 m`** 12-bolt circular flange (`X = ±0.934 m` mating faces, `±0.956 m` proud hex bolts, **`1.88 m`** center-to-center modular pitch).
- **Direct Bolt-to-Bolt Mating (zero adapters or dangling stubs):** Shown live in `05_connected_3d.png` linking `#4 bld_refinery` (`-6.78`) ↔ `#7 bld_valve` (`-3.76`) ↔ `bld_pipe` (`-1.88`) ↔ **HERO `#5 bld_pipe` (`0.00`)** ↔ closed-loop `#6 bld_heated_pipe` (`+1.88`) ↔ `bld_pipe` (`+3.76`) ↔ `#1 bld_boiler` (`+6.50`), alongside `veh_snowplow`, `cit_engineer`, and `cit_worker`.
- **Network & Failure Rules:** Carries `CommonDiesel` (gelifies in severe blizzards unless purged or replaced by `bld_heated_pipe`) or freeze-immune `AdditiveDiesel`; Engineers (`cit_engineer`) thaw gelified spans; pipe ruptures drain back to the nearest `bld_valve`.
