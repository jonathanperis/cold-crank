# Asset #14 / 49 — Chemical Plant (`bld_chemical_plant`)

| Field | Value |
| :--- | :--- |
| **Name** | Chemical Plant |
| **Asset ID** | `bld_chemical_plant` (`VisualKind.BuildingChemicalPlant = 28`) |
| **Category / Tier** | Building · Tier 2 — Industrial / Chemical Synthesis |
| **Review Status** | **Approved** — Option A 5-View + Standardized Y=0.880 m Pipe Sockets *(verified 2026-12-24)* |
| **Source Mesh** | [`src/game/assets/meshes/bld_chemical_plant.glb`](../../../src/game/assets/meshes/bld_chemical_plant.glb) (`3,632,680 bytes` / `3,547.5 KB` / `3.46 MiB`, `13,296 tris`, `StudioHero_bld_chemical_plant_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.9376` · `right=0.9876` · `back=0.9384` · `left=0.9493` · `top=0.9849` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.145, 0.000, -1.495]` · `max=[2.134, 3.572, 1.482]` · `size=[4.279, 3.572, 2.977] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision; `±2.100 m` flange mating faces + `12 mm` proud hex bolts)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_chemical_plant.py`](../../../tools/assets/studio/hero_bld_chemical_plant.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the monolithic chemical synthesis tower, twin riveted vats, and spherical Horton tank |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard diorama showing the Tier 2 chemical plant beside an Additive Refinery, heated pipelines, and tank catwalk crew |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_chemical_plant_turnaround.jpg`](../../concepts/assets/bld_chemical_plant_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_chemical_plant.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |
| 5 | Connected 3D Assembly | [`05_connected_3d.png`](./05_connected_3d.png) | Bolted inline at `Y = 0.880 m` between `#4 bld_refinery` / `#7 bld_valve` / `#6 bld_heated_pipe` (`-X`) and `#6 bld_heated_pipe` / `#5 bld_pipe` / `#8 bld_reserve_tank` (`+X`) |

---

## 1. Name

**Chemical Plant** (`bld_chemical_plant`) — a Tier 2 monolithic brutalist concrete reactor tower anchored on a buttressed bunker plinth flanked by X-braced steel scaffold wings, supporting twin tall riveted cylindrical distillation/reactor vats, a front-right riveted spherical Horton pressure tank, overhead flanged transfer pipes on open steel truss bridges, caged ladders, wrap-around catwalk galleries, sloped front equipment cabinets, and 3 narrow front slit windows glowing warm control-room amber in the lower quarter.

## 2. Why It Exists

- **Unlocks winterized fuel chemistry:** Synthesizes raw `Chemicals` required by Additive Refineries to produce anti-gel diesel additives and late-game industrial/military outputs.
- **Deposit-depletion pressure:** Draws from a finite `500`-richness chemical vein that decays toward a `20%` residual floor (`ResidualFloorFraction = 0.20`, `PipelineFluidSystem.cs`), driving colony expansion to new sites.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `45` | `BuildingCatalog.cs` |
| Shift / Crew | `2×12h` (`ShiftMode.TwoShifts24h`) · `2` Workers + `1` Engineer | `BuildingCatalog.cs` |
| Diesel / Tank / Network | `0.28 Diesel/s` · `30 L` local tank · `Pipeline Node: Yes` · Priority `Normal` | `BuildingCatalog.cs` |
| Chemical Yield & Vein | `1.4 Chemicals/s` base yield · `InitialRichness=500` · `20%` residual floor | `SimulationWorld.cs` / `PipelineFluidSystem.cs` |
| Heat & Shelter | Counts as heated workplace / shelter | `CitizenRoutineSystem.cs` (`lines 162, 364`) |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | Collapses to `20.25 Steel` salvage (`max(6, 45 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Localization Key | `SIM_BLD_CHEMICAL_PLANT` (`"Chemical Plant"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `4,478,172 bytes` (`4,373.2 KB` / `4.27 MB`) · `13,296 tris` · `uv_utilization=70.0%` (`valid_pct=82.1%`, `span=0.907`) |
| **5-View IoU & Tone Gain** | `front=0.9376` (`[1.000, 1.000, 1.000]`) · `right=0.9876` (`[1.040, 1.020, 0.981]`) · `back=0.9384` (`[0.910, 0.910, 0.908]`) · `left=0.9493` (`[0.831, 0.831, 0.859]`) · `top=0.9849` (`[1.174, 1.174, 1.153]`) |
| **UV Projection Coverage & Fallback** | `40.65%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.000, 0.930, 0.0029]` (matte roof, tank domes, manifold tops & crossover bridge) |
| **Emissive Control Slits** | `emit_max_rgb=[0.716, 0.409, 0.102]` (3 narrow front slits glowing warm amber in lower 25%) |
| **Pipe Socket Standard** | Dual `-X` / `+X` `Y = 0.880 m`, `Z = 0.000 m`, `X_mating = ±2.100 m` (`±2.112 m` bolts), `r_pipe = 0.205 m`, `r_out = 0.270 m` 12-bolt flanges, recessed soot-black `bore_plug_L/R` |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned; `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + reused existing Option A 5-view plates) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=425707`, `archetypes=42`, `pipes=125`, `avg_ms=0.282`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - Clay gate (`13,296 tris`): split `wing_deck_L/R` around the `Y ∈ [-0.26, +0.26]` pipe bay (`r = 0.205 m`, `Z_bot = 0.675 m`) with iron deck curbs, replaced the center outer trestle leg with twin X-braced pipe-pedestal legs + saddle girder cap (`man_beam_L/R`), split `rl_L/R_out` handrails cleanly around both sockets, widened the `-X` handrail gate (`Y = 0.58..1.12`) so `lvat_lad_lo` (`Y = +0.45`, seated onto `man_bridge_L` `Y = -0.18..+0.55`) has a fully unobstructed climb with zero railing crossing rungs, and shifted `rvat_lad` (`Y = +0.355`, `w = 0.16`, `hoop_z_start = 1.22`) clear of `man_beam_R` and the `+X` 12-bolt flange.
  - Projection polish: zoomed `-X` flange crop caught `protected_boxes[2]` (`man_bridge_L`) swallowing `13 cm` of `lvat_body` (`Z = 1.18..1.46`), producing a bright v2 fallback band behind the bridge rail; tightened `protected_boxes[1..3]` to `max X = -1.88..-1.95` and re-projected (`$0.00`), restoring seamless dark gunmetal Option A skin across the full vat height.
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180` + zoomed `-X`/`+X` flange crops):**
  - Clean 1:1 parity across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` panels vs. [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Deep pitch soot-black inner bores on both open 12-bolt flanges, matched dark iron pedestals & X-bracing, seamless `man_box_R` manifold tying `horton_sph`, `rvat_body`, and plinth core, cohesive `man_box_L` discharge nozzle & crossover ladder bridge, matte stained domes (`R = 0.930`), warm lower-quarter control slits, and zero clipping, Z-fighting, or projection bleed.

## 6. Connected 3D Assembly & Universal Pipe Integration

- **Socket Spec (`isPipelineNode: true`):** `-X` and `+X` standard `Y = 0.880 m`, `Z = 0.000 m`, `r_pipe = 0.205 m`, `r_bore = 0.156 m`, `r_out = 0.270 m` 12-bolt flanges at `X = ±2.100 m` (`±2.112 m` hex bolts, strictly inside `±2.150 m` collision bounds).
- **Mating Pitch (`6 mm` gasket kiss):** Connects to `#5 bld_pipe` / `#6 bld_heated_pipe` / `#7 bld_valve` (`±0.934 m`) at **`±3.040 m`** center-to-center.
- **Live Render ([`05_connected_3d.png`](./05_connected_3d.png)):** Verified inline between upstream `#4 bld_refinery` (`-9.808`) → `#5 bld_pipe` (`-6.788`) → `#7 bld_valve` (`-4.914`) → `#6 bld_heated_pipe` (`-3.040`) and downstream `#6 bld_heated_pipe` (`+3.040`) → `#5 bld_pipe` (`+4.914`) → `#8 bld_reserve_tank` (`+7.914`), flanked off-axis by `bld_additive_refinery`, `#1 bld_boiler`, `veh_snowplow`, `cit_engineer`, and `cit_worker` × 2. Zero gaps, vertical steps, or flange clipping across all 4 cameras.
