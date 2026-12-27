# Asset #12 / 49 — Steel Foundry (`bld_steel_foundry`)

| Field | Value |
| :--- | :--- |
| **Name** | Steel Foundry |
| **Asset ID** | `bld_steel_foundry` (`VisualKind.BuildingSteelFoundry = 26`) |
| **Category / Tier** | Building · Tier 1 — Industrial / Metallurgy |
| **Review Status** | **Approved** (Option A 5-View + Dual L-Configured `Y = 0.880 m` 12-bolt `-X`/`-Z` bulkheads & sockets — Green-lit 2026-12-24) |
| **Source Mesh** | [`src/game/assets/meshes/bld_steel_foundry.glb`](../../../src/game/assets/meshes/bld_steel_foundry.glb) (`3,430,312 bytes` / `3,349.9 KB` / `3.27 MiB`, `9,932 tris`, `StudioHero_bld_steel_foundry_optA`, `$0.00` fal.ai spend) |
| **Projection Alignment** | Option A 5-View IoU: `front=0.8929` · `right=0.9277` · `back=0.8937` · `left=0.9253` · `top=0.9160` |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `min=[-2.072, 0.000, -1.352]` · `max=[2.108, 2.805, 1.300]` · `size=[4.180, 2.805, 2.652] m` *(strictly grounded at `Y = 0.000`, inside `±2.15 × ±2.15 m` collision; `-X = -2.060 m` & `-Z = -1.340 m` mating faces + `12 mm` proud hex bolts)* |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_steel_foundry.py`](../../../tools/assets/studio/hero_bld_steel_foundry.py) · [`run_option_a_asset.py`](../../../tools/assets/studio/run_option_a_asset.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the monolithic concrete smelting hall on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world blizzard diorama showing the operating steel foundry connected via heated pipes beside boilers and hauling workers |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_steel_foundry_turnaround.jpg`](../../concepts/assets/bld_steel_foundry_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_steel_foundry.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Steel Foundry** (`bld_steel_foundry`) — a monolithic brutalist poured-concrete smelting hall anchored by two towering front pylons flanking a sloped 4-bay molten blast-furnace hearth behind dark cast-iron grate bars, riveted steel X-braced upper fascia trusses, tall recessed wing slit windows glowing warm orange at the base, twin thick tapered exhaust smokestacks atop a stepped penthouse roof, a cantilevered steel I-beam overhead monorail gantry crane boom with hanging iron hook over a projecting concrete ingot casting dock, and a corbelled concrete awning over twin roll-up cargo doors on the opposite flank.

## 2. Why It Exists

- **Primary structural material engine:** Converts diesel heat into steady `Steel` production required for every building, vehicle, pipeline segment, and defensive fortification in the colony.
- **High-priority industrial landmark:** Acts as a heated industrial workplace (`CitizenRoutineSystem.cs`), draws pipeline diesel fuel directly from the district network, and anchors industrial blocks alongside Boilers and Fuel Reserve Tanks.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `30` | `BuildingCatalog.cs` |
| Shift / Crew | `1×12h` default (flexible `1–2×12h`) · `3` Workers | `BuildingCatalog.cs` |
| Diesel / Tank / Network | `0.30 Diesel/s` · `15 L` local tank · `Pipeline Node: Yes` · Priority `Low` | `BuildingCatalog.cs` |
| Output | `0.55 Steel/s × staffRatio` (tracked in `world.Economy.TotalSteelProduced`) | `ProductionAndThermalSystem.cs` |
| Heat & VFX | Counts as heated industrial workplace; exhaust smoke enabled when fueled | `CitizenRoutineSystem.cs` / `SimBridgeNode.cs` |
| Collision / Clearance | Standard building · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid footprint) | `SpatialCollisionSystem.cs` |
| Threat / Ruin Profile | High steel salvage value; collapses to `13.5 Steel` salvage (`max(6, 30 × 0.45)`) | `docs/05-building-tree.md` / `CombatAndDestructionSystem.cs` |
| Localization Keys | `SIM_BLD_STEEL_FOUNDRY` (`"Steel Foundry"`) · `UI_BLD_FOUNDRY` (`"Foundry (30)"`) | `LocalizationTable.cs` / `strings.csv` |

---

## 4. Pipeline & Verification Metrics

| Metric | Value |
| :--- | :--- |
| **Final `.glb`** | `4,175,764 bytes` (`4,077.9 KB` / `3.98 MB`) · `9,932 tris` · `uv_utilization=70.0%` (`valid_pct=80.4%`) |
| **5-View IoU & Tone Gain** | `front=0.8929` (`[1.000, 1.000, 1.000]`) · `right=0.9277` (`[0.966, 0.847, 0.820]`) · `back=0.8937` (`[0.966, 0.847, 0.820]`) · `left=0.9253` (`[0.950, 0.847, 0.820]`) · `top=0.9160` (`[1.036, 0.911, 0.820]`) |
| **UV Projection Coverage & Fallback** | `35.38%` primary projected texels · `v2_fallback_gain=[1.300, 1.300, 1.300]` |
| **ORM Calibration** | `lid_orm_median=[0.000, 0.930, 0.0029]` (`roof_pent orm=[0.749, 0.929, 0.0]`, `casting_dock_top orm=[0.773, 0.929, 0.0]`) |
| **Emissive Furnace & Slits** | `emit_max_rgb=[0.823, 0.336, 0.042]` (`molten_hearth=80,789 texels`) |
| **Concrete & Dark Bore Checks** | `left_wall=[0.510, 0.506, 0.471]` vs `manL_side=[0.514, 0.518, 0.475]` · `back_wall=[0.482, 0.451, 0.412]` vs `manB_side=[0.471, 0.443, 0.408]` · `bore_L=[0.067, 0.067, 0.067]` · `bore_B=[0.067, 0.067, 0.067]` |
| **Legacy Texture Hygiene** | All 6 legacy extracted files pruned (`bld_steel_foundry_{diffuse.jpg,normal.png,orm.png}` + `.import`s); `uid_cache.bin` purged; clean Godot reimport with zero missing-UID errors |
| **Paid API / `fal.ai` Spend** | `$0.00` (Blender 5.3.0 + built-in `image-generator`) |
| **M4 Headless Gate** | `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=419115`, `archetypes=42`, `pipes=125`, `avg_ms=0.290`, `tick=57`) *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)* |

## 5. Honest 360° Visual Audit

- **Fixes applied before presenting:**
  - Clay gate (`7,032 → 7,152 tris`): split the rear upper X-braced steel girder into 5 non-overlapping bays between the inner concrete piers and outer pylons; raised rear wing slit sills (`z0=0.63`) above shorter service doors (`h=0.35`) for a clean concrete header band; stopped `cast_port_L/R` cleanly beneath `cast_port_hd` to eliminate coplanar Z-fighting rectangles on the casting portal; deepened `l_corbel_F/C/B` (`h=0.24`) under the left awning and added 3 vertical louver mullions to `pent_cl_L`.
  - Bore & casting portal projection fix (`$0.00` plate reuse): left `cast_port_bore` and `stack_L/R_bore` unprotected so Option A projection keeps them deep soot-black from `paint_top.jpg` and `paint_right.jpg`.
  - Dual L-configured socket integration (`$0.00`): replaced `-X` `wl_slit_F/B` with a cantilevered concrete bulkhead (`man_housing_L`, `man_cap_L`, inverted `man_corbel_L` clearing twin cargo doors, 8-bolt `man_plate_L`, curved steel saddle, `bore_plug_L`) and anchored a grounded rear `-Z` bulkhead (`man_housing_B`, `man_cap_B`, sloped `man_base_B`, 8-bolt `man_plate_B`, curved steel saddle, `bore_plug_B`) inside the blank center bay — tuning `conc_L_match=(3.39, 3.20, 2.59)` and `conc_B_match=(3.11, 2.59, 2.12)` for `<1%` sRGB parity, and repositioning `bld_housing` / Panel 2 camera so both L-junction axes are unobstructed.
- **360° turntable check (`04_real_render_3d.png` + `verify_neg_x.png` at `yaw=180`):**
  - Clean 1:1 parity across `FRONT`, `SIDE (+X / -X)`, `BACK`, and both `3/4 HERO` panels vs. [`01_concept_alone.jpg`](./01_concept_alone.jpg) and [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg).
  - Rich molten orange-red 4-bay blast furnace behind sharp dark cast-iron grate bars, 40/60 warm-to-slate wing slit windows, tone-matched dual L-configured concrete bulkheads with deep soot-black bores, crisp board-formed concrete with vertical rust drips, dark riveted X-braced steel fascia trusses, twin riveted smokestacks, unobstructed `+X` cantilevered crane boom + trolley + J-hook over the ingot casting dock, corbelled left awning over twin corrugated roll-up cargo doors, matte concrete roof (`R=0.929`), and zero clipping, bleed, or Z-fighting.

## 6. Connections to Other Buildings

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png).

- **`Pipeline Node: Yes` — Dual L-Configured `Y = 0.880 m` 12-Bolt Sockets** (`isPipelineNode: true`, `0.30 Diesel/s`, `15 L` tank, Manhattan `<= 8` tiles):
  - **Primary `-X` intake (`X = -2.060 m`, `Z = 0.000`):** cantilevered concrete bulkhead tucked under `l_awning` and clearing both corrugated cargo doors (`Z >= 0.58`), deep soot-black bore (`[0.067, 0.067, 0.067]`).
  - **Secondary rear `-Z` branch (`X = -0.100 m`, `Z_godot = -1.340 m`):** grounded concrete bulkhead in the blank rear center bay between `pier_B_L/R`, deep soot-black bore (`[0.067, 0.067, 0.067]`).
  - **Unobstructed `+X` flank:** hero overhead monorail gantry crane boom, J-hook, and ingot casting dock stay 100% open for hauling workers.
- **Direct Bolt-to-Bolt Mating:** Shown live in `05_connected_3d.png` linking `#4 bld_refinery` (`-7.90`) ↔ `#7 bld_valve` (`-4.88`) ↔ closed-loop `#6 bld_heated_pipe` (`-3.00`) ↔ **HERO `#12 bld_steel_foundry` (`0.00`)** ↔ 90° rear branch (`rot_deg: 90`) `#6 bld_heated_pipe` (`-2.28`) ↔ `#7 bld_valve` (`-4.16`) ↔ `#8 bld_reserve_tank` (`-7.16`), supported by `#1 bld_boiler`, `#9 bld_housing`, `veh_snowplow`, `cit_worker` × 2, and `cit_engineer`.
- **Industrial Role:** Primary `Steel` engine (`0.55 Steel/s × staffRatio`, `30 Steel`, `3` Workers), enabling construction of every district building, pipeline segment, and fortification.
