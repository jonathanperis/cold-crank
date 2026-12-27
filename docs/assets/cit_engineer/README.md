# Asset #39 — Engineer (`cit_engineer`)

**Review Status:** **Approved** (v4 organic human sculpt + zero-outline photorealistic 5-view repaint matched to `#38 cit_worker`; 360° & connected 3D audited; approved 2026-12-25)  
**Category:** Citizens (`5` total · `#39` of `49` — 2nd citizen using v2 organic human helpers in [`hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py))  
**Tier / Role:** Citizen / Specialist · High-tech facility operator, hospital medic & Cold Crank purger  
**Shader / Animation Note:** Rendered at `scale=0.88f` (`SimBridgeNode.cs (render/mount helpers)`) using upgraded pivot-based [`src/game/shaders/citizens_animated.gdshader`](../../../src/game/shaders/citizens_animated.gdshader) (coat hem `Z = 0.272 m`, side pouches tucked to `|x| <= 0.1339 < 0.138` arm-swing threshold).

## Dossier Images

| File | Description |
| :--- | :--- |
| [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Isolated 3/4 front-left hero concept painting on overcast arctic studio sweep (`$0.00`, slate-teal overcoat, goggles, pressurized tank backpack) |
| [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world RTS concept showing two engineers inspecting frosty pipeline dials beside a brutalist diesel facility |
| [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Legacy turnaround reference sheet (copy of `docs/concepts/assets/cit_engineer_turnaround.jpg`) |
| [`04_real_render_3d.png`](./04_real_render_3d.png) | Live Godot 4.7.2 Metal 4.0 isolated turntable render (`1920×1080`, `4× MSAA + FXAA + 16× Aniso + debanding`, `yaw=0°`, tall-asset vertical framing) |
| [`05_connected_3d.png`](./05_connected_3d.png) | Live Godot 4.7.2 Metal 4.0 technical facility courtyard (`ASSET_CONNECTED_OK count=11`) at `0.88×` scale with pivot-based stride proof beside `#38 cit_worker` |

## Why It Exists

*Cold Crank*'s industrial survival depends on specialized technicians who keep volatile chemical refineries, hospitals, radar domes, and pressurized steam lines running at `-40°C`. The Engineer's frost-dusted slate-teal overcoat, gunmetal goggle helmet, hip wrench/gauge, and brushed-steel pressurized backpack make technical staff unmistakably readable beside warm amber boilers and grey charcoal Workers.

## What It Does

- **Specialist staffing:** Fills `RequiredEngineers` (`1–2`) across `bld_hospital` (`2`), `bld_radar` (`1`), `bld_chemical_plant` (`1`), `bld_additive_refinery` (`1`), `bld_tech_school` (`1`), `bld_ammo_factory` (`1`), and `bld_dual_factory` (`1`).
- **Training pipeline:** Promoted from `Worker` at `bld_tech_school` (`TrainDurationSeconds = 40f` with instructor, `0.25×` self-taught, `maxCap = 14`).
- **Medical & purge duties:** Accelerates hospital recovery (`+1.2 × engRatio °C/s`), carries cyan HUD/unit accent `(0.247, 0.820, 0.910)`, and runs `RoutinePhase.PurgingColdCrank` maintenance sweeps.

## Verified Simulation Specs (C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| `VisualKind` | `VisualKind.CitizenEngineer = 11` | `src/ColdCrank.Simulation/Components/CoreComponents.cs:64`, `main.gd (post-Wave 2B controllers)` |
| `CitizenClass` / Key | `CitizenClass.Engineer = 1` · `SIM_CLASS_ENGINEER` | `src/game/localization/strings.csv:74`, `LocalizationTable.cs:24` |
| Accent Color | Cyan `(0.247, 0.820, 0.910)` | `src/ColdCrank.GdExtension/SimBridgeNode.cs (render/mount helpers)` |
| Training Building | `bld_tech_school` (`40 s`, `0.25×` self-taught, `maxCap = 14`) | `SimulationWorld.cs:633`, `HospitalAndTrainingSystem.cs:186-254` |
| Required Staffing | `bld_hospital` (`2`), `bld_radar` (`1`), `bld_chemical_plant` (`1`), `bld_additive_refinery` (`1`), `bld_tech_school` (`1`), `bld_ammo_factory` (`1`), `bld_dual_factory` (`1`) | `src/ColdCrank.Simulation/Data/BuildingCatalog.cs` |
| Hospital / Purge Role | `+1.2 * engRatio °C/s` recovery · `RoutinePhase.PurgingColdCrank` | `HospitalAndTrainingSystem.cs:90` |
| Orientation / Scale | Blender `-Y` → Godot `+Z` front · `scale=0.88f` | `SimBridgeNode.cs (render/mount helpers)`, `postprocess_glb.py:76` |

## Hero v4 Organic Human Build, Zero-Outline Repaint & Bake Metrics

- **Builder Scripts:** [`tools/assets/studio/hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py) + [`tools/assets/studio/hero_cit_engineer.py`](../../../tools/assets/studio/hero_cit_engineer.py)
- **What Changed (v3 → v4, matching `#38 cit_worker`):**
  - **Zero-outline photorealistic 5-view repaint (`$0.00`):** Repainted all 5 orthographic plates anchored directly to approved `#38 cit_worker`'s `paint_front.jpg` with strict zero-ink-outline / zero-cel-shading guidance, eliminating the subtle cartoon contour lines present in v3.
  - **Refined human proportions (`40.2 × 78.3 × 29.3 cm`):** Leaner torso/shoulders (`arm_stations` tucked `-6 mm`, outer `|x| = 0.201 m`), full cozy charcoal scarf + broader chest tail, and bloused olive trousers over laced lug-sole boots.
  - **Flared arctic steel helmet & tall gauntlets:** Flared steel helmet skirt dropping `8–16 mm` at sides/rear (`Z = 0.688..0.776`, twin brass brow goggles pitched `-3.5°`), paired with tall flared brown leather gauntlets (`sleeve_L/R` ending `Z = 0.412`).
  - **Snugger raised tank & crisp belt gauge:** Pressurized backpack tank raised tighter to the spine (`cy = 0.124`, `Z = 0.406..0.668`, brass 4-spoke wheel `Z = 0.726`) with pale-cyan frosted sight glass and copper tubing; belt-mounted analog pressure gauge raised cleanly (`gx = 0.064, gz = 0.402`, bezel `r = 0.026`, `159 px`, crisp needle & ticks on aged-cream face).
- **Material:** `StudioHero_cit_engineer_optA` (`has_emit=False`, `mat_cls=0.0`, matte cloth/leather/skin/steel ORM; paired with pivot-based `citizens_animated.gdshader`)
- **GLB Size / Geometry:** `1,737,272 bytes` (`1,696.6 KB` / `1.66 MB`, **17.6% smaller** than legacy `2.01 MB`) · `8,716 tris` (`284` headroom under `<= 9,000` `cit_*` cap) · `uv_utilization = 70.0%` · `valid_pct = 78.3%`
- **Vertex Attributes:** `POSITION`, `NORMAL`, `TEXCOORD_0`, `TEXCOORD_1`, `TANGENT`, `COLOR_0`
- **Godot Bounds (Y-up, `+Z` Front):** `min=(-0.201, 0.000, -0.186)` · `max=(0.201, 0.783, 0.107)` · `size=(0.402, 0.783, 0.293)` · boots strictly grounded at `Y = 0.000`
- **5-View Rectified Silhouette IoUs (`cit_engineer_proj_config.json`, fresh v4 repaint at `$0.00`):**
  - `front` (`-Y`): `0.9817`
  - `right` (`+X` character left): `0.9660`
  - `back` (`+Y`): `0.9700`
  - `left` (`-X` character right): `0.9654`
  - `top` (`+Z`): `0.9914`
- **Projection, Parity, Gauge & ORM Calibration:** `coverage_pct = 55.7%` · `depth_tol = 0.014` · `min_ndot = 0.12`, `ndot_pow = 2.4` · `v2_fallback_gain = [0.85, 0.85, 0.85]` · `lid_orm_median = [0.0, 0.8784, 0.0039]` · `project_emissive = false` · `pouch max |x| = 0.1339` (`< 0.138`) · `coat_skirt_front = 0.340` vs `coat_skirt_back = 0.340` (**`+0.2%` delta**) · `white_leak_luma = 0.85`, `white_leak_v2_max = 0.16` (`luma > 0.95: 108 → 20 px`, `luma > 0.90: 222 → 47 px`, `0 px > 0.90` on `coat_front`, `coat_back`, `tank_body`, and `pants`; `helmet_top: 2 px`, `boots: 6 px`; `gauge_dial px = 159`, `luma min/med/max = 0.134 / 0.457 / 0.840`).
- **Legacy Texture Hygiene:** All `10` legacy `cit_engineer_texture_*` files (both `.png` and `.jpg` + `.import`s) already pruned; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Godot Verification:** `M4_GODOT_VERIFY_OK` (`glbs=49 total_tris=480535 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.344`, `avg_ms=0.284 tick=57`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
- **Paid API / `fal.ai` Spend:** `$0.00` (Blender 5.3.0 + built-in `image-generator` Option A workflow).

## Honest 360° Visual Audit

Clay gate passed cleanly (`8,716` tris — `284` tris under the `9,000` citizen cap). Inspected across `FRONT`, `LEFT SIDE` (`verify_neg_x.png` `yaw=180°`), `RIGHT SIDE`, `BACK`, `3/4 FRONT HERO`, and `3/4 REAR` at high resolution: **zero black outlines, zero edge slivers, zero face-bleed, sheen, or proportion defects**. Focused bearded face, flared steel helmet with twin brass brow goggles, cozy scarf + draped tail, frost-dusted slate-teal overcoat, tall flared brown leather gauntlets, contoured harness/belt/framed buckle/pouches, right-hip pipe wrench, sharp cream-dial pressure gauge, brushed-steel pressurized backpack tank with pale-cyan sight glass, twin curved copper pipes, top brass 4-spoke valve wheel, and laced lug-sole boots match `01_concept_alone.jpg` and approved `#38 cit_worker` seamlessly.

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 technical facility courtyard (`ASSET_CONNECTED_OK count=11`): flush heated pipe spine (`bld_valve` → `bld_heated_pipe` → `bld_chemical_plant` → `bld_heated_pipe` → `bld_reserve_tank`), staffed `bld_tech_school` and `bld_hospital`, 3 organic `cit_engineer`s at live **`0.88×` scale** (2 mid-stride confirming pivot-based gait with zero coat/pouch/tank shear, plus 1 standing inspecting `bld_valve`), and 1 approved `#38 cit_worker` trainee confirming 1:1 photorealistic style, material, and scale coherence across all 4 cameras.
