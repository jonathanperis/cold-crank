# Tank Turret (`part_tank_turret`)

- **Asset #:** 46 / 49 (**fourth articulated part**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline + dual-tank slate-gunmetal grading — green-lit 2026-12-25)
- **Articulated Slot:** `ARTICULATED_GLB_MAP[9] = "part_tank_turret"` (`src/game/scripts/main.gd`)
- **Orientation Convention:** **`+X` Forward** (heavy cannon & double-baffle brake) · `+Y` Left (cupola, periscope, whip antenna) / `-Y` Right (Blender) · `-Z` Left / `+Z` Right (Godot) · `Y = 0.000` grounded, race ring centered at `(0, 0)`
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Both the Medium Tank and Trench Tank share a standardized modular winter-pattern turret ring so heavy armor formations can rotate high-velocity ordnance across flanks independently of slow tracked hull turns.

## What It Does

- Articulated gun turret mounted atop **both** `veh_medium_tank` (`VisualKind.VehicleMediumTank`, **`Y = 0.87 m`**) and `veh_trench_tank` (`VisualKind.VehicleTrenchTank`, **`Y = 0.84 m`**), `scale = 0.82` (`SimBridgeNode.cs (render/mount helpers)`).
- Active only when `world.IsM5Enabled`; tracks the nearest hostile via `AimAngleToNearestHostile` regardless of cold-stall/gelification state.
- Strictly non-emissive (`has_emit=False`). Pair with [`veh_medium_tank`](../veh_medium_tank/README.md) and [`veh_trench_tank`](../veh_trench_tank/README.md).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Articulated Kind ID | `partKind = 9` (`ARTICULATED_GLB_MAP[9]`) | `SimBridgeNode.cs (render/mount helpers)`, `main.gd` |
| Host Vehicles & Mount | `veh_medium_tank` (**`Y = 0.87 m`**) & `veh_trench_tank` (**`Y = 0.84 m`**) · `scale = 0.82` | `SimBridgeNode.cs (render/mount helpers)` |
| Aiming Behavior | Tracks nearest hostile even when stalled/gelified | `SimBridgeNode.cs (render/mount helpers)` |
| M4 Tri Budget | `<= 8,000 tris` (`part_*` gate) | `verify_m4_headless.gd:91` |
| Emissive Element | None (`project_emissive: false`, `has_emit=False`) | `hero_part_tank_turret.py` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_part_tank_turret.py`](../../../tools/assets/studio/hero_part_tank_turret.py)
- **Live Mesh:** `src/game/assets/meshes/part_tank_turret.glb` (`960,928` bytes / `938.4 KB` / `0.92 MB`, `3,668` tris)
- **Material & Attributes:** `StudioHero_part_tank_turret_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.997, 0.000, -0.618)` · `max=(2.323, 1.485, 0.618)` · `size=(3.320, 1.485, 1.236)` (legacy `[-1.010, 0.000, -0.608]..[2.330, 1.500, 0.605]`)
- **UV Guide Bake:** `2048×2048` UV pos/nrm `valid_pct=74.5%` (`uv_utilization=70.0%`)
- **5-View Silhouette IoU & Luminance Match:**
  - `front` (`-Y` right flank): `iou=0.9805`, `gain=[1.000, 1.000, 1.000]`, `covered=423,762`
  - `right` (`+X` true front muzzle): `iou=0.9837`, `gain=[1.038, 1.018, 0.983]`, `covered=255,558`
  - `back` (`+Y` left flank): `iou=0.9738`, `gain=[0.982, 0.982, 0.950]`, `covered=425,444`
  - `left` (`-X` true rear stowage): `iou=0.9837`, `gain=[1.189, 1.207, 1.155]`, `covered=128,424`
  - `top` (`+Z` top-down roof): `iou=0.9891`, `gain=[0.823, 0.820, 0.820]`, `covered=461,611`
- **Projection, Dual-Tank Tone Matching & Leak Audit:** `coverage_pct=48.37%` · `v2_fallback_gain=[0.85, 0.85, 0.85]` · `albedo_gain_rgb=[0.45, 0.43, 0.42]` shifted steel from cool pale-blue (`sRGB med [0.561, 0.588, 0.612]`, `B-R=+0.051`) to winter slate-gunmetal (**`sRGB med [0.396, 0.400, 0.416]`**, **`B-R=+0.020`** — exact hue match to `veh_trench_tank`'s `+0.020` and within `0.007` of `veh_medium_tank`'s `+0.027`) · `white_leak_luma=0.90`, `white_leak_v2_max=0.45` (**`luma > 0.95: 0 px`**, **`luma > 0.90: 0 px`**, **`luma > 0.85: 0 px`**, down from `141 / 566 / 2,111 px`) · `orm_median=[0.000, 0.745, 0.153]` · `protected_cylinders_x` on muzzle bore `[2.04..2.34, cy=0.0, cz=0.375, r_max=0.044]` · strictly non-emissive.
- **Legacy Cleanup:** Zero legacy extracted textures existed (pure vertex-color legacy GLB). Cleanly imported with 3 newly extracted PBR maps (`albedo`, `normal`, `orm`), zero UID/missing-file warnings.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=13` on `05_connected_3d.png` (plus refreshed `veh_medium_tank/05_connected_3d.png` & `veh_trench_tank/05_connected_3d.png`, `count=15` each)
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=487149 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.348`, `avg_ms=0.282 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Geometry & Silhouette Parity:** Elongated sloped riveted polygonal turret grounded on a toothed azimuth race ring at `Y = 0.000`, heavy cast-steel mantlet with coax MG stub (`-Y`) and dark gunner sight slot (`+Y`), long tapered cannon ending in a chunky double-baffle muzzle brake with soot-darkened vents and hollow bore, raised commander cupola (`+Y`) with dark vision slits & tall vertical whip antenna, lower loader hatch (`-Y`), forward periscope, roof vent cap, side grab rails, rear beveled stowage bin with vertical clasp straps, and flanking canted X-embossed armored jerrycans match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° views.
- **Material & Lighting:** Matte dark winter slate-gunmetal tone-matched across **both** heavy tank hulls (`B-R=+0.020`), fine rivets, subtle warm rust streaks, oily gear grime, soot-darkened muzzle vents/bore, and light frost dusting read crisply with **`0 px` white-edge leak (`> 0.85`)** and zero back-face holes.
- **Dual-Tank Connected Integration (`05_connected_3d.png`):** Seated flush at live `SimBridgeNode.cs (render/mount helpers)` heights (`scale = 0.82`) on **both** `veh_medium_tank` (**`Y = 0.870 m`**, TR close-up showing the double-baffle muzzle brake, coax MG stub, and 24-bolt race collar) and `veh_trench_tank` (**`Y = 0.840 m`**, BL close-up showing the rear stowage bin, canted X-jerrycans, whip antenna, and 24-bolt race collar), backed by `#43 bld_rival_outpost`, `Y = 0.880 m` diesel pipe line, `#23 bld_bunker`, `#22 bld_ruined`, `#41 cit_soldier` ×2, and `#42 cit_militia`.
- **Paid API / fal.ai Spend:** `$0.00`
