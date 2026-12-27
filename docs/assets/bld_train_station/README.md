# Train Station (`bld_train_station`)

- **Asset #:** 20 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingTrainStation = 43`
- **Localization Key:** `SIM_BLD_TRAIN_STATION` (`"Train Station"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Long-range armored diesel trains carry heavy firepower and logistics across *Cold Crank*'s frozen frontier. The Train Station anchors the city's rail corridor, providing a heated depot hub, fueling/staging point, and pass-through rail node that connects the settlement's armored rail line.

## What It Does

- Forms a continuous pass-through rail node alongside `bld_rail_track` (`M5WarfareAndDiplomacySystem.cs:66`), allowing Armored Trains to traverse smoothly while intact (sabotage or destruction halts train transit).
- Operates on `2×12h` shifts staffed by `2 Workers` + `1 Driver`, consuming `0.30 Diesel/s` from an `80`-Diesel pipeline tank at `Critical` logistics priority.
- Maintains `+22°C` internal fueled warmth for staff (`CitizenRoutineSystem.cs:379`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `65 Steel` | `BuildingCatalog.cs:186` |
| Wreck Salvage | `29.25 Steel` (`max(6, 65 × 0.45)`) | `CombatAndDestructionSystem.cs` |
| Staffing / Shifts | `2 Workers + 1 Driver` · `ShiftMode.TwoShifts24h` | `BuildingCatalog.cs:186` |
| Fuel Consumption | `0.30 Diesel/s` | `BuildingCatalog.cs:186` |
| Internal Tank | `80 Diesel` (`isPipelineNode: true`, `LogisticsPriority.Critical`) | `BuildingCatalog.cs:186` |
| Rail Transit Role | Pass-through rail corridor node | `M5WarfareAndDiplomacySystem.cs:66` |
| Internal Warmth | `+22°C` when fueled | `CitizenRoutineSystem.cs:379` |
| Collision Footprint | `2.75 × 1.75 m` half-extents (`5.50 × 3.50 m`, straddling X-axis rail corridor) | `SpatialCollisionSystem.cs:42-45` |

## 3D Build & Option A 5-View Projection Metrics (Pass 2)

- **Builder Script:** [`tools/assets/studio/hero_bld_train_station.py`](../../../tools/assets/studio/hero_bld_train_station.py)
- **Live Mesh:** `src/game/assets/meshes/bld_train_station.glb` (`6,090,784` bytes / `5,948.0 KB` / `5.81 MB`, `22,330` tris)
- **Material & Attributes:** `StudioHero_bld_train_station_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-2.680, 0.000, -1.818)` · `max=(2.680, 3.190, 1.812)` · `size=(5.360, 3.190, 3.630)` (rail gauge `±0.420 m`, railhead `Y=0.240 m` matching `bld_rail_track`; symmetric `Z_mating = ±1.800 m`, `Y=0.880 m` 12-bolt pipe sockets + `12 mm` proud hex bolts stay within `0–8 mm` of original bounds)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.977`) · `2048×2048` UV pos/nrm guides (`valid_pct=90.7%`) + `protected_boxes` isolating symmetric front/back fueling stanchion piers, sub-deck drop risers, detailed track bed, elliptical portal iron arch trims, and hanging tunnel lanterns
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9875`, `gain=[1.000, 1.000, 1.000]`
  - `right`: `iou=0.8280` (intentional wider elliptical train-clearance arch + protruding stanchion pier & drop riser; zero gable/clock/rail drift)
  - `back`: `iou=0.9873`
  - `left`: `iou=0.8346` (same intentional arch + stanchion silhouette)
  - `top`: `iou=0.9904`
- **Projection & PBR Calibration:**
  - `coverage_pct=19.11%` · `v2_fallback_gain=[1.300, 1.300, 1.300]`
  - `lid_orm_median=[0.1255, 0.920, 0.0035]` (matte barrel roof, ridge monitor, canopies, water tower & platforms)
  - `emit_max_rgb=[0.806, 0.336, 0.042]`
  - Monolithic concrete parity: `conc_match=(3.45, 3.28, 2.80)` (`man_shaft_F/B` luma `0.502`/`0.508`, `-1.9%`/`-0.9%`) + `conc_base_match=(2.96, 2.80, 2.38)` (`man_plinth_F/B` `0.495`/`0.496`, `-3.4%`/`-3.2%`) vs `plat_F/B_ed` `0.512`
  - Track-bed parity vs `#21 bld_rail_track`: `ballast` `0.476` vs `0.478` (`-0.4%`), `sleepers_all` `0.412` vs `0.440` (`-6.3%`), `rail_hd` `0.514` vs `0.489` (`+5.2%`), `tie_plates` `0.329` vs `0.322` (`+2.3%`)
- **Train Clearance Verification (`#36 veh_armored_train` emerging at `[+2.450, 0.240, 0.000]`):**
  - Portal arch (`Ry=0.90 m, Rz=0.61 m, z_spring=1.60 m`, inner crown `2.190 m`): `0` clipping vertices across all `6,292` vertices inside `X ∈ [-1.99, +1.99]` (`min_clr=+0.1305 m`)
  - Hanging tunnel lanterns (`Y_bottom=2.037 m`): `0` clips (`min_vert_clr=+0.5330 m`)
  - Platform coping (`|Z|=0.840 m`): `min_lat_clr=+0.3810 m`
- **Legacy Cleanup:** Zero orphaned textures; `uid_cache.bin` purged and reimported cleanly with zero UID/missing-file errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=27` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=451163 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.280 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Elliptical Portal Arch & Clock:** Re-engineered portal opening from Pass 1's colliding semicircle (`309` clipped vertices) to a clean elliptical iron-trimmed arch (`crown_in = 2.190 m`, `0` clips vs `#36 veh_armored_train`). Outer gable silhouette shifts `0 px`; the brass-rimmed 10:10 analog clock (`x_face = 1.986 m`, `r = 0.208 m`) seats proudly as a keystone above the arch.
- **Vaulted Shed & Tunnel Lanterns:** Outer colonnade bays now carry concrete arched spandrel haunches echoing `01_concept_alone.jpg` / `03_turnaround_angles.jpg`, and 4 hanging enamel-dome amber tunnel lanterns glow warmly inside the vaulted shed (`+0.533 m` clear of train roof).
- **Brutalist Fueling Stanchions & Open Walkways:** Tapered poured-concrete piers with stepped plinth/coping (`-0.9%..-3.4%` vs platform concrete), vertical iron corner angles, tie bands, steel canopy capitals, and split truss girders (`0` clipping bars) replace the boxy Pass 1 columns. The waist-high horizontal feeder pipe is gone — replaced by compact vertical sub-platform drop risers with bolted culvert collars, keeping both passenger boarding walkways and waiting-room doors 100% open. Each pier's `+X` flank mounts a brass pressure gauge (readable dark needle) and crimson spoked shutoff handwheel, with twin diagonal steel gusset brackets grounding the `Z_mating = ±1.800 m` 12-bolt pipe socket saddle.
- **Seamless `#21` Track-Bed Parity:** Upgraded from 15 bare timber ties to 16 alternating creosote timber and precast concrete sleepers (`0.333 m` pitch), bolted dark-iron tie-plates, clips, square spikes, mid-span fishplates, crushed-gravel ballast stones, brushed steel railheads, and outer snow shoulder kisses (`-0.4%` ballast / `+2.3%` tie-plate parity vs `#21`).
- **Roof, Clerestory & Boiler Annex:** Curved standing-seam dark gunmetal barrel roof and louvered ridge monitor carry sculpted matte Arctic snow shoulders (`0.920` roughness); inner clerestory panes glow warm amber (`#F29F3D`), and the boiler/water tower annex stays crisp across 360°.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Dual Rail Corridor & Universal Pipe Integration

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **X-Axis Rail Corridor (`X = -2.680..+2.680 m`, gauge `±0.420 m`, railhead `Y = 0.240 m`):**
  - **`-X` & `+X` track welds:** `6` `#21 bld_rail_track` tiles west (`-3.180..-8.180`) and `8` east (`+3.180..+10.180`) weld cleanly end-to-end with matching ballast, alternating ties, tie-plates, and snow shoulders.
  - **Rolling stock:** `#36 veh_armored_train` at `[+2.450, 0.240, 0.000]` emerges directly out of the `+X` clock portal under warm tunnel light (`0` clipping verts, `+0.1305 m` arch clearance).
- **Perpendicular Z-Axis Diesel Pipeline (`isPipelineNode: true`, `Y = 0.880 m`, `r_out = 0.270 m` 12-bolt flange, `Z_mating = ±1.800 m`):**
  - **`-Z` branch (`rot_deg: 90`):** `#6 bld_heated_pipe` (`-2.740`) → `#7 bld_valve` (`-4.614`) → `#5 bld_pipe` (`-6.488`) → `#8 bld_reserve_tank` (`-9.488`).
  - **`+Z` branch (`rot_deg: 90`):** `#6 bld_heated_pipe` (`+2.740`) → `#5 bld_pipe` (`+4.614`) → `#1 bld_boiler` (`+7.354`).
- **Operational Context:** Staged with `cit_driver`, `cit_worker`, and `veh_snowplow` (`ASSET_CONNECTED_OK count=27`).
