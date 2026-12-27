# Asset #7 / 49 — Isolation Valve (`bld_valve`)

| Field | Value |
| :--- | :--- |
| **Name** | Isolation Valve (Pipeline Valve) |
| **Asset ID** | `bld_valve` (`VisualKind.BuildingValve = 23`) |
| **Category / Tier** | Building · Tier 1 — Thermal / Fuel Infrastructure |
| **Review Status** | **Approved** (Option A 5-View + Universal `Y = 0.880 m` 12-bolt isolation connections — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_valve.glb`](../../../src/game/assets/meshes/bld_valve.glb) (`15,514 tris`, `1,968.6 KB` / `1.92 MiB` / `2,015,884 bytes`, `StudioHero_bld_valve_optA`, 2K projected Albedo JPEG + 1K Tangent Normal + 1K matte-calibrated ORM + 1K albedo-modulated Emission) |
| **Projection Alignment** | `front` IoU **`0.9924`** (gain `[1.000, 1.000, 1.000]`) · `right` IoU **`0.9914`** (`[0.876, 0.874, 0.917]`) · `back` IoU **`0.9902`** (`[1.091, 1.073, 1.095]`) · `left` IoU **`0.9920`** (`[0.876, 0.889, 0.933]`) · `top` IoU **`0.9984`** (`[1.220, 1.220, 1.158]`) (`49.38%` valid atlas surface, `cos³` / `ndot > 0.10`, `depth_tol = 0.048 m`, `white_leak_luma = 0.985`, `white_leak_v2_max = 0.04`; fallback tone-matched `[1.300, 1.300, 1.300]`; `2` `protected_cylinders_x` inner bores; `emit_max_rgb = [0.480, 0.440, 0.361]`, native hue preserved via `emit_tint_srgb: null`) |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `pos=(-0.954, 0.000, -0.620)` · `size=(1.908 × 1.820 × 1.240 m)` (strictly grounded at `Y = 0.000`; plinth inside `±0.78 × ±0.65 m` collision; exact inline pipe-port mating `Z = 0.880 m`, `r_out = 0.205 m`, `r_in = 0.156 m`, 12-bolt flanges `r_out = 0.268 m` at `X = ±0.90`, span `1.908 m` matching `bld_pipe` & `bld_heated_pipe`) |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_valve.py`](../../../tools/assets/studio/hero_bld_valve.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting matching Cold Crank pipe flanges & concrete patina |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard district junction showing the valve bolted inline between `bld_pipe` / `bld_heated_pipe` runs |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_valve_turnaround.jpg`](../../concepts/assets/bld_valve_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_valve.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Isolation Valve** (`bld_valve`) — an armored brutalist poured-concrete valve vault anchored on a two-tier stepped concrete plinth with twin wrap-around riveted steel straps, bolted corner base plates, inline hollow-bore gunmetal pipe stubs with 12-bolt flanges mated `0.0 mm` to `bld_pipe` and `bld_heated_pipe`, a recessed front octagonal instrument bay with 4 pressure gauges, a rear bolted hinged maintenance door, and a domed cast-iron bonnet crowned by a large horizontal 5-spoke shutoff wheel.

## 2. Why It Exists

- **District-level flow isolation & rupture containment:** Segments arterial pipelines so a rupture drains only back to the nearest closed valve instead of emptying the whole city's fuel network (`docs/05-building-tree.md`).
- **Pre-blizzard Additive Diesel purging:** Switches connected district branches from `CommonDiesel` to `AdditiveDiesel` (`ValveComponent.InjectedFluid`) and sets logistics priority (`Critical / Normal / Low`).
- **Coherent modular pipe family:** Built to the exact `Z = 0.880 m` centerline, `r_out = 0.205 m` barrel, `r_in = 0.156 m` soot-black bore, and `r_out = 0.268 m` 12-bolt flange (`X = ±0.90`, total span `1.908 m`) of `bld_pipe` and `bld_heated_pipe`.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `5` | `BuildingCatalog.cs` |
| Shift / Crew | Passive (`0` required crew, `2×12h` default schedule; Engineer repair priority) | `BuildingCatalog.cs` / `docs/05-building-tree.md` |
| Network / Flow Control | `Pipeline Node: Yes`, `ValveComponent { Priority = Normal (Critical/Normal/Low), IsOpen = 1, InjectedFluid = CommonDiesel / AdditiveDiesel }` | `M1Components.cs` / `SimulationWorld.cs` / `ClimateAndForecastSystem.cs` |
| Gelification Behavior | Exempt from gelification (`!world.Valves.Has(e)`); isolates connected branches and injects Additive Diesel during blizzard warnings | `PipelineNetworkGraph.cs` |
| Collision / Clearance | Linear infra (`IsLinearInfra = true`) · `0.78 × 0.65 m` half-extents (`1.56 × 1.30 m` solid); `1`-tile min clearance from linear infra, `2`-tile from buildings | `SpatialCollisionSystem.cs` |
| Pipe-Port Mating Spec | `Z = 0.880 m` centerline · `r_out = 0.205 m` stub · `r_in = 0.156 m` soot-black bore · `r_out = 0.268 m` 12-bolt flange at `X = ±0.90` (`1.908 m` total span) | Coherent w/ `bld_pipe` & `bld_heated_pipe` |
| Ruin Profile | Small rubble; highest Engineer repair priority | `docs/05-building-tree.md` |
| Localization Keys | `SIM_BLD_VALVE` (`"Isolation Valve"`) · `UI_BLD_VALVE` (`"Valve (5)"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Pipeline | Spend | Mesh / Size | Verdict |
| :--- | :--- | :--- | :--- |
| **Cycles v2 Base** (Blender 5.3 + procedural + 3K Nano Banana maps) | `$0.00` | `15,514 tris` · `5.78 MB` (`5,915.0 KB`) | Coherent concrete valve vault strictly grounded at `Y = 0.000`, `70.0%` UV utilization (`87.4%` valid baked UV texels), `has_emit=True`. Clay gate widened `plinth_t1/t2` to `1.54×1.24` / `1.42×1.12` (inside `±0.78×±0.65 m` collision) and seated all 4 corner armor plates cleanly. Added 16 sculpted organic wind-drift snow fillets tucked into both plinth steps and roof pockets (`_add_step_snow_drift`, outer bounds unchanged at `1.908×1.820×1.240 m`). Offset dark-bore flange rings (`r_in = 0.162`, `Mat_Valve_Dark_Bore`) eliminate coplanar pipe-mouth Z-fighting. |
| **Option A — 5-View Final Polish + Sculpted Snow Drifts & Native Dial Glow** | **`$0.00`** | `15,514 tris` · **`4.89 MB`** (`5,005.9 KB` / `5,126,048 bytes`) · **`49.38%`** proj. | **Installed final candidate:** Record **`0.9902–0.9984`** 5-view IoU via `run_option_a_asset.py` (all 6 legacy `bld_valve_texture_*` files + `.import`s pruned with zero external refs via `rg` and zero UID warnings). Sculpted step/roof drifts read crisp cool-white (`step_snow med = [0.835, 0.859, 0.890]`, `p90 = [0.910, 0.925, 0.953]`, matte `R = 0.920, M = 0.0035`), native backlit cream-amber + turquoise-arc gauge tint preserved (`emit_tint_srgb: null`, `emit_max_rgb = [0.480, 0.440, 0.361]`), soot-black hollow bores (`side_bore med = [0.110, 0.125, 0.137]`). Passes **`M4_GODOT_VERIFY_OK`** (`glbs=49`, `total_tris=272034`, `archetypes=42`, `pipes=125`, `avg_ms=0.275`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

**Final verification status (`04_real_render_3d.png` + `-X` turntable check vs. Concepts & Pipe Family):**
- **Pipe-to-valve coherence verified (`0.0 mm` mate):** Exact `Z = 0.880 m` centerline, `r_out = 0.205 m` gunmetal stubs, `r_in = 0.156 m` velvet soot-black bores (`[0.110, 0.125, 0.137]`), and `r_out = 0.268 m` 12-bolt end-flanges at `X = ±0.90` (`1.908 m` span) match `bld_pipe` and `bld_heated_pipe` directly — zero Z-fighting teeth or culling on `+X`, `-X`, or `3/4 HERO`.
- **Sculpted plinth-step & roof snow drifts resolved:** Real 3D wind-drift fillets along both stepped concrete ledges (`t1`/`t2`) and roof pockets match `01_concept_alone.jpg` (`step_snow med = [0.835, 0.859, 0.890]`, dead-matte `R = 0.920, M = 0.0035`) with crisp concrete bevels preserved and zero outer-bound growth.
- **Instrument bay & rear door fidelity:** Recessed chamfered-octagon front bay preserves crisp ticks, needle, and turquoise-teal upper arc on the backlit hero gauge alongside 3 smaller analog dials and the antique brass regulator knob; rear bolted cast-iron door carries forged twin straps, left knuckles, and right D-pull handle.
- **Legacy hygiene:** Extended [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) and cleanly pruned all 6 orphaned `bld_valve_texture_*` files + `.import`s (zero external refs via `rg`, zero UID/missing-file warnings).
- **Remaining defects:** None visible across `FRONT`, `SIDE` (`+X` or `-X`), `BACK`, or `3/4 HERO`.
- **Approved base (2026-12-22).**

---

## 5. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

`bld_valve` is the **district isolation and Additive Diesel purge boundary** built natively to the universal Cold Crank ground pipe standard (`isPipelineNode: true`, Manhattan `<= 8` tiles, exempt from gelification):

- **Exact Inline Interface:** `Y = 0.880 m`, `Z = 0.000`, `r_out = 0.205 m` gunmetal stubs, `r_in = 0.156 m` soot-black bores, `r_out = 0.268 m` 12-bolt circular flanges (`X = ±0.934 m` mating faces, **`1.88 m`** center-to-center pitch), mating `0.0 mm` cleanly with unheated `#5 bld_pipe`, closed-loop `#6 bld_heated_pipe`, and every standardized `PipeNode` building.
- **Direct Bolt-to-Bolt Mating:** Shown live in `05_connected_3d.png` bridging an unheated `#4 bld_refinery` (`-6.78`) ↔ `2× bld_pipe` (`-3.76`, `-1.88`) feed into **HERO `#7 bld_valve` (`0.00`)** and onward across `2× bld_heated_pipe` (`+1.88`, `+3.76`) straight into `#2 bld_expedition_core` (`+6.68`), flanked by `bld_reserve_tank` (`[-3.60, -5.50]`), `veh_snowplow`, `cit_engineer` (highest repair priority), and `cit_worker`.
- **Flow Control & Containment:** Toggles `IsOpen`, sets branch logistics priority (`Critical / Normal / Low`), injects `AdditiveDiesel` before blizzard strikes, and stops rupture drainage cleanly at the valve boundary.
