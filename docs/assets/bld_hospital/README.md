# District Hospital (`bld_hospital`)

- **Asset #:** 16 / 49
- **Status:** **Approved** — Option A 5-View + Standardized Y=0.880 m Pipe Sockets *(verified 2026-12-24)*
- **Visual Kind:** `VisualKind.BuildingHospital = 5`
- **Localization Keys:** `SIM_BLD_HOSPITAL` (`"Hospital"`), `SIM_PHASE_HOSPITAL` (`"Hospitalized"`), `SIM_THOUGHT_HOSPITAL`, `SIM_VOICE_HOSPITAL`, `SIM_ALERT_HOSP_FULL` (`"Hospital full"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

In *Cold Crank*, freezing blizzards and nomad raids push workers, engineers, and soldiers into hypothermia or combat injuries. The District Hospital is the city's dedicated survival and recovery anchor—competing directly with the Additive Refinery, Radar Tower, and field repair crews for scarce Engineers and heated diesel flow.

## What It Does

- Admits freezing (`ColdStage.Freezing` or worse) and wounded citizens (`Health < 70 HP`, including raider-wounded citizens clamped to `45 HP`) into open heated beds.
- Retains internal furnace warmth (`+22°C` offset when fueled) and stays operational only while fueled and at an effective temperature `>= -1°C`.
- Actively heals admitted citizens proportionally to assigned Engineer staffing (`engRatio`), restoring Body Temperature, Health, and Morale until discharge, after which citizens receive a temporary recovery buff and positive thought entry.
- Raises the critical `HospitalFull` alert when freezing/wounded citizens need care but all operational beds are occupied, and remains staffed during `Local Alarm` while civilians shelter.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `40 Steel` | `BuildingCatalog.cs:90` |
| Wreck Salvage | `18.0 Steel` (`max(6, 40 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Staffing / Shifts | `2 Engineers` · `ShiftMode.TwoShifts24h` | `BuildingCatalog.cs:90` |
| Fuel Consumption | `0.18 Diesel/s` | `BuildingCatalog.cs:90` |
| Internal Tank | `25 Diesel` (`isPipelineNode: true`) | `BuildingCatalog.cs:90` |
| Logistics Priority | `LogisticsPriority.Critical` | `BuildingCatalog.cs:90` |
| Bed Capacity | `8` beds (`BedCapacity = 8`) | `SimulationWorld.cs:623` |
| Heating Rule | Fueled + `localTemp + 22°C >= -1°C` | `HospitalAndTrainingSystem.cs:35-37` |
| Admission Threshold | `ColdState >= Freezing` or `Health < 70 HP` | `HospitalAndTrainingSystem.cs:128` |
| Healing Rate (`× engRatio`) | `+1.2°C/s` BodyTemp · `+8.0 HP/s` Health · `+1.0/s` Morale | `HospitalAndTrainingSystem.cs:87-92` |
| Discharge & Recovery | `BodyTemp >= 36.5°C` and `Health >= 95 HP` → `180 s` recovery timer | `HospitalAndTrainingSystem.cs:98-111` |
| Alert & Alarm | `AlertKind.HospitalFull` (Critical); exempt from `Local Alarm` shutdown | `HospitalAndTrainingSystem.cs:156`, `CitizenRoutineSystem.cs:164` |
| Collision Footprint | `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | Standard building footprint |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_hospital.py`](../../../tools/assets/studio/hero_bld_hospital.py)
- **Live Mesh:** `src/game/assets/meshes/bld_hospital.glb` (`5,400,460` bytes / `5,273.9 KB` / `5.15 MB`, `16,748` tris)
- **Material & Attributes:** `StudioHero_bld_hospital_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-2.112, 0.000, -1.490)` · `max=(2.112, 2.652, 1.670)` · `size=(4.224, 2.652, 3.160)` (strictly grounded at `Y=0.000`, inside `±2.15 × ±2.15 m`; `±2.100 m` flange mating faces + `12 mm` proud hex bolts)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.921`) · `2048×2048` UV pos/nrm `valid_pct=85.7%`
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9413`, `gain=[1.000, 1.000, 1.000]`, `covered=175,824`
  - `right`: `iou=0.9964`, `gain=[0.832, 0.834, 0.820]`, `covered=129,986`
  - `back`: `iou=0.9440`, `gain=[0.903, 0.904, 0.873]`, `covered=232,120`
  - `left`: `iou=0.9955`, `gain=[0.918, 0.904, 0.859]`, `covered=181,846`
  - `top`: `iou=0.9716`, `gain=[1.018, 1.017, 1.000]`, `covered=284,940`
- **Projection & PBR Calibration:**
  - `coverage_pct=26.76%` · `v2_fallback_gain=[1.300, 1.300, 1.300]`
  - `lid_orm_median=[0.000, 0.930, 0.0035]` (matte concrete roofs, helipad & bulkhead caps)
  - `emit_max_rgb=[0.690, 0.394, 0.099]` (warm amber windows/sconces only; `gold_cross` stays matte ochre, `pure_red_emblem_px=0`)
  - Concrete bulkhead match: Left `pil_L_conc [0.463, 0.467, 0.475]` vs. `man_housing_L [0.455, 0.455, 0.451]` / `man_base_L [0.467, 0.471, 0.463]`; Right `pil_R_conc [0.459, 0.467, 0.475]` vs. `man_housing_R [0.431, 0.431, 0.427]` / `man_base_R [0.455, 0.459, 0.455]`
- **Pipe Socket Standard:** Dual `-X` / `+X` `Y = 0.880 m`, `Z = 0.000 m`, `X_mating = ±2.100 m` (`±2.112 m` bolts), `r_pipe = 0.205 m`, `r_out = 0.270 m` 12-bolt flanges, recessed soot-black `bore_plug_L/R`
- **Legacy Cleanup:** Pruned 6 orphaned files (`bld_hospital_{diffuse,normal,orm}.{jpg,png}` + `.import`); purged `uid_cache.bin` and reimported cleanly with zero UID/missing-file errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=431459 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok`, `avg_ms=0.282` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Emblem Compliance:** Both the front vertical tower plaque and the flat rooftop helipad render crisp **weathered golden-amber/ochre industrial crosses inside dark slate/gunmetal bezels** (`pure_red_emblem_px=0`, zero Red Cross emblems anywhere across concepts, plates, or 3D output).
- **Bulkhead & Socket Integration:** Symmetric cast-concrete thermal bulkheads slot cleanly between `pil_{L/R}_±0.21` replacing only the 2 center lower windows while preserving all 7 remaining windows per flank (including the 3rd-story center window cleanly above `man_cap_L/R`), split plinth snow drifts, pitch soot-black open flange mouths, and `<2%` concrete parity across both flanks on the first build.
- **Open Drive-Through Ambulance Tunnel:** Clean daylight archway piercing straight through front-to-back beneath the right wing (`X = +0.82..+1.64`) with zero encroachment from the `+X` bulkhead, zero Z-fighting, and shaded concrete driveway/pier interiors.
- **Paid API / fal.ai Spend:** `$0.00` (reused existing Option A 5-view plates)

## Connected 3D Assembly & Universal Pipe Integration

- **Socket Spec (`isPipelineNode: true`):** `-X` and `+X` standard `Y = 0.880 m`, `Z = 0.000 m`, `r_pipe = 0.205 m`, `r_bore = 0.156 m`, `r_out = 0.270 m` 12-bolt flanges at `X = ±2.100 m` (`±2.112 m` hex bolts, strictly inside `±2.150 m` collision bounds).
- **Mating Pitch (`6 mm` gasket kiss):** Connects to `#5 bld_pipe` / `#6 bld_heated_pipe` / `#7 bld_valve` (`±0.934 m`) at **`±3.040 m`** center-to-center.
- **Live Render ([`05_connected_3d.png`](./05_connected_3d.png)):** Verified inline between upstream `#1 bld_boiler` (`-9.528`) → `#5 bld_pipe` (`-6.788`) → `#7 bld_valve` (`-4.914`) → `#6 bld_heated_pipe` (`-3.040`) and downstream `#6 bld_heated_pipe` (`+3.040`) → `#5 bld_pipe` (`+4.914`) → `#11 bld_canteen` (`+7.914`), flanked off-axis by `#9 bld_housing`, `#10 bld_greenhouse`, `veh_halftrack`, `cit_engineer` × 2, and `cit_worker`. Zero gaps, vertical steps, or flange clipping across all 4 cameras.
