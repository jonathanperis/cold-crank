# Asset #15 / 49 — Additive Refinery (`bld_additive_refinery`)

| Field | Value |
| :--- | :--- |
| **Name** | Additive Refinery |
| **Asset ID** | `bld_additive_refinery` (`VisualKind.BuildingAdditiveRefinery = 29`) |
| **Category / Tier** | Building · Tier 2 — Logistics / Anti-Gel Fuel Blending |
| **Review Status** | **Approved** — Option A 5-View + Standardized Y=0.880 m Pipe Sockets *(verified 2026-12-24)* |
| **Source Mesh** | [`src/game/assets/meshes/bld_additive_refinery.glb`](../../../src/game/assets/meshes/bld_additive_refinery.glb) (`3,626,304 bytes` / `3,541.3 KB` / `3.46 MiB`, `12,656 tris`, `StudioHero_bld_additive_refinery_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.8832` · `right=0.9777` · `back=0.8853` · `left=0.9569` · `top=0.9769` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.072, 0.000, -1.620]` · `max=[2.072, 4.126, 1.642]` · `size=[4.144, 4.126, 3.262] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision; `±2.060 m` flange mating faces + `12 mm` proud hex bolts)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_additive_refinery.py`](../../../tools/assets/studio/hero_bld_additive_refinery.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the concrete blending bunker and twin sight-glass additive distillation columns |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard diorama showing the operating Tier 2 energy hub connected via elevated steel pipelines to chemical plants and boilers |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_additive_refinery_turnaround.jpg`](../../concepts/assets/bld_additive_refinery_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_additive_refinery.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |
| 5 | Connected 3D Assembly | [`05_connected_3d.png`](./05_connected_3d.png) | Bolted inline at `Y = 0.880 m` between `#14 bld_chemical_plant` / `#7 bld_valve` / `#6 bld_heated_pipe` (`-X`) and `#6 bld_heated_pipe` / `#5 bld_pipe` / `#8 bld_reserve_tank` (`+X`) |

---

## 1. Name

**Additive Refinery** (`bld_additive_refinery`) — a Tier 2 winterized fuel blending complex pairing a brutalist concrete bunker (spin-wheel blast vault door, amber doorway lamp, selective glowing clerestory ribbon, rooftop railing) with twin tall riveted steel fractionating columns ringed by 360° illuminated pale-cream/chemical sight-glass lantern bands, circular walkway galleries, gooseneck return standpipes, thick overhead flanged transfer piping, and an X-braced steel scaffold platform.

## 2. Why It Exists

- **Prevents colony-wide fuel freeze-ups:** Blends raw `Chemicals` into anti-gel `AdditiveDiesel` injected into the colony's pipeline network (`PipelineNetworkGraph.cs`) so exposed pipes and boilers continue running through deep-freeze whiteout storms.
- **High-priority fuel lifeline:** Runs `2×12h` continuously (`LogisticsPriority.Critical`), buffers `60 L` of `AdditiveDiesel` (`30 L` starting reserve), and anchors late-game industrial hubs.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `50` | `BuildingCatalog.cs` |
| Shift / Crew | `2×12h` (`ShiftMode.TwoShifts24h`) · `2` Workers + `1` Engineer | `BuildingCatalog.cs` |
| Diesel / Tank / Output | `0.20 Diesel/s` + physical `Chemicals` · `2.2 AdditiveDiesel/s` · `60 L` tank (`30 L` starting `FluidType.AdditiveDiesel`) | `BuildingCatalog.cs` / `PipelineFluidSystem.cs` / `SimulationWorld.cs` |
| Network / Priority | `Pipeline Node: Yes` · Priority `Critical` · injects `AdditiveSupply` | `PipelineNetworkGraph.cs` |
| Heat & VFX | Counts as heated workplace; exhaust smoke enabled when fueled | `CitizenRoutineSystem.cs` / `SimBridgeNode.cs` |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | Collapses to `22.5 Steel` salvage (`max(6, 50 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Localization Key | `SIM_BLD_ADDITIVE_REFINERY` (`"Additive Refinery"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `4,401,528 bytes` (`4,298.4 KB` / `4.20 MB`) · `12,656 tris` · `uv_utilization=70.0%` (`valid_pct=80.3%`, `span=0.899`) |
| **5-View IoU & Tone Gain** | `front=0.8832` (`[1.000, 1.000, 1.000]`) · `right=0.9777` (`[1.220, 1.220, 1.157]`) · `back=0.8853` (`[0.937, 0.951, 0.966]`) · `left=0.9569` (`[0.820, 0.820, 0.820]`) · `top=0.9769` (`[1.220, 1.220, 1.220]`) |
| **UV Projection Coverage & Fallback** | `41.50%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.3765, 0.930, 0.0029]` (matte roof, column domes, bulkhead cap & manifold top) |
| **Dual-Hue Emissive** | `emit_max_rgb=[0.512, 0.491, 0.427]` (soft warm pale-cream lantern bands preserved via `emit_tint_srgb: null`, amber bunker clerestory & doorway lamp balanced) |
| **Pipe Socket Standard** | Dual `-X` / `+X` `Y = 0.880 m`, `Z = 0.000 m`, `X_mating = ±2.060 m` (`±2.072 m` bolts), `r_pipe = 0.205 m`, `r_out = 0.270 m` 12-bolt flanges, recessed soot-black `bore_plug_L/R` |
| **Concrete Tone Match (`-X`)** | `bunker_L_wall [0.565, 0.557, 0.529]` vs. `man_housing_L` avg `[0.568, 0.560, 0.541]` (`<1%` avg sRGB delta via `conc_L_match=(3.35, 3.05, 2.73)`) |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned; `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + reused existing Option A 5-view plates) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=428839`, `archetypes=42`, `pipes=125`, `avg_ms=0.271`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - Clay gate (`12,656 tris`): integrated a cast-concrete `-X` bulkhead (`man_housing_L`, `man_cap_L`, grounded `man_base_L`, 8-bolt `man_plate_L`, saddle) centered cleanly between the bunker buttresses (`bk_lad_L` & clerestory untouched); split the `+X` outer scaffold bay into twin pipe-pedestal posts + saddle girder (`man_beam_R`) + `pxb_R_ped`, narrowed `col_lad_R` (`w = 0.17`) clear of the flange & beam, and routed `col_header_pipe` straight from bunker core through `col_L` and `col_R` into `man_box_R` and the `+X` socket.
  - Concrete tone polish (`$0.00` plate reuse): initial `conc_L_match=(4.41, 3.96, 3.21)` read ~10% warmer/brighter than `bunker_L_wall` on the zoomed `-X` crop; re-tuned to `(3.35, 3.05, 2.73)` and re-baked/finished for `<1%` average concrete parity.
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180` + zoomed `-X`/`+X` flange crops):**
  - Clean 1:1 parity across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` panels vs. [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Deep pitch soot-black open bores on both 12-bolt flanges, matched cool board-formed concrete bulkhead on `-X`, cohesive dark X-braced pedestal & lower blending header on `+X`, textured warm pale-cream 360° sight-glass lantern bands, matte roof/domes (`R = 0.930`), and zero clipping, Z-fighting, or projection bleed.

## 6. Connected 3D Assembly & Universal Pipe Integration

- **Socket Spec (`isPipelineNode: true`):** `-X` and `+X` standard `Y = 0.880 m`, `Z = 0.000 m`, `r_pipe = 0.205 m`, `r_bore = 0.156 m`, `r_out = 0.270 m` 12-bolt flanges at `X = ±2.060 m` (`±2.072 m` hex bolts, strictly inside `±2.150 m` collision bounds).
- **Mating Pitch (`6 mm` gasket kiss):** Connects to `#5 bld_pipe` / `#6 bld_heated_pipe` / `#7 bld_valve` (`±0.934 m`) at **`±3.000 m`** center-to-center.
- **Live Render ([`05_connected_3d.png`](./05_connected_3d.png)):** Verified inline between upstream `#14 bld_chemical_plant` (`-9.788`) → `#5 bld_pipe` (`-6.748`) → `#7 bld_valve` (`-4.874`) → `#6 bld_heated_pipe` (`-3.000`) and downstream `#6 bld_heated_pipe` (`+3.000`) → `#5 bld_pipe` (`+4.874`) → `#8 bld_reserve_tank` (`+7.874`), flanked off-axis by `#1 bld_boiler`, `#4 bld_refinery`, `veh_snowplow`, `cit_engineer`, and `cit_worker` × 2. Zero gaps, vertical steps, or flange clipping across all 4 cameras.
