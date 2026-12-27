# Defensive Bunker (`bld_bunker`)

- **Asset #:** 23 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingBunker = 7`
- **Localization Key:** `SIM_BLD_BUNKER` (`"Bunker"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

When nomad raiders and Trench State armor push down exposed Arctic boulevards, thin infantry lines freeze or break. The Defensive Bunker anchors perimeter chokepoints—and lets players rapidly harden collapsed ruins into low-profile octagonal concrete fortifications for half the steel cost.

## What It Does

- Serves as an automated/garrisonable defensive emplacement (`CombatUnitComponent`, `InCover = 1`) holding physical ammo reserves and engaging hostile units within `14–16` tiles.
- Built fresh for `20 Steel` or raised directly on top of a ruined building via `RuinDestiny.FortifyBunker` for `10 Steel` (`CombatAndDestructionSystem.cs:387-412`).
- Requires `0` mandatory workers and `0` diesel (`isPipelineNode: false`), provides `+22 °C` sheltered warmth (floored at `-1 °C`) for nearby routine checks (`CitizenRoutineSystem.cs:378-383`), and counts as a local ammunition supply anchor (`IsNearSupply`, `CombatAndDestructionSystem.cs:663`).
- Actively targeted by rival nomad raids (`RivalNomadAISystem.cs:106`) and marked in steel-blue cover overlays on Radar mode `F5` (`SimBridgeNode.cs (render/mount helpers)`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `20 Steel` (fresh) · `10 Steel` (`FortifyBunker` on ruin) | `BuildingCatalog.cs:100`, `CombatAndDestructionSystem.cs:390` |
| Wreck Salvage | `9.0 Steel` (`max(6, 20 × 0.45)`) | `CombatAndDestructionSystem.cs:96` |
| Staffing / Fuel | `0` workers · `0` diesel (`isPipelineNode: false`, `LogisticsPriority.Normal`) | `BuildingCatalog.cs:100` |
| Combat (Fresh Build) | `HP=100`, `Dmg=16`, `Range=16`, `Cd=0.7s`, `Ammo=36/48`, `InCover=1` | `SimulationWorld.cs:659-667` |
| Combat (Fortified Ruin) | `HP=100`, `Dmg=14`, `Range=14`, `Cd=0.8s`, `Ammo=30/40`, `InCover=1` | `CombatAndDestructionSystem.cs:402-406` |
| Shelter & Supply Role | `+22 °C` warmth (`>= -1 °C` floor) · valid `IsNearSupply` anchor | `CitizenRoutineSystem.cs:378-383`, `CombatAndDestructionSystem.cs:663` |
| Collision Half-Extents | `halfW = 2.35 m`, `halfD = 2.35 m` | `SpatialCollisionSystem.cs:46-48` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_bunker.py`](../../../tools/assets/studio/hero_bld_bunker.py)
- **Live Mesh:** `src/game/assets/meshes/bld_bunker.glb` (`2,497,512` bytes / `2,439.0 KB` / `2.38 MB`, `7,728` tris)
- **Material & Attributes:** `StudioHero_bld_bunker_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.973, 0.000, -1.930)` · `max=(1.957, 1.863, 1.936)` · `size=(3.930, 1.863, 3.866)` (strictly grounded at `Y=0.000`, inside `±2.35 m` collision bounds)
- **UV Packing & Guide Bake:** `uv_utilization=66.2%` (`span=1.020`) · `2048×2048` UV pos/nrm `valid_pct=93.8%`
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9925`, `gain=[1.000, 1.000, 1.000]`, `covered=320,268`
  - `right`: `iou=0.9782`, `gain=[1.019, 1.037, 1.000]`, `covered=325,037`
  - `back`: `iou=0.9814`, `gain=[0.964, 0.948, 0.948]`, `covered=278,753`
  - `left`: `iou=0.9466`, `gain=[1.100, 1.076, 1.018]`, `covered=317,316`
  - `top`: `iou=0.9973`, `gain=[0.836, 0.820, 0.820]`, `covered=536,656`
- **Projection, ORM & Emissive Calibration:**
  - `coverage_pct=30.05%` · `v2_fallback_gain=[0.850, 0.850, 0.850]`
  - `lid_orm_median=[0.1255, 0.930, 0.0029]` (dead-matte concrete roof shoulder & Arctic snow blanket)
  - `emit_max_rgb=[0.781, 0.411, 0.099]` (`emit_lit_px=870`, `p95=[0.776, 0.408, 0.098]`, warm tungsten amber ajar blast-door crack only)
- **Legacy Cleanup:** Pruned 6 orphaned files (`bld_bunker_texture_diffuse.png{,.import}`, `bld_bunker_texture_normal.png{,.import}`, `bld_bunker_texture_metallic-texture_roughness.png{,.import}`) + cleared UID/import cache with zero missing-resource errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=14` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=451163 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.270 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Fortification Silhouette:** Two-tier stepped octagonal plinth, battered octagonal casemate, chamfered roof shoulder crowned by a broad flat-topped lumpy Arctic snow blanket, deep recessed pitch-dark firing slits, bolted gunmetal embrasure collars with wrap-around corner tie-straps, 3 staggered courses of plump olive-khaki burlap sandbags, and 4 diagonal helical concertina barbed-wire coils with iron pickets match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` across all 360° angles with zero Z-fighting and zero white halos on wire loops.
- **Rear Blast Entrance & Amber Crack Calibration:** After replacing the clipped linear v2 door glow (`[1.0, 1.0, 0.784]`) with albedo-modulated warm tungsten amber (`emit_max_rgb=[0.781, 0.411, 0.099]`), the ajar latch-side vertical crack on `BACK` (`+Y`) reads cleanly as warm interior bunker light with zero bleed onto the hinges or concrete jambs.
- **Snow & Concrete Finish:** Cool icy Arctic snow drifts (`roughness=0.930`) and weathered board-formed concrete tie-rod panels read matte under Metal 4.0 daylight with zero plastic sheen across both `FRONT`/`SIDE +X`/`SIDE -X`/`BACK` and `3/4 HERO`.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Context — Perimeter Defense, Ammo Anchor & Fortified Ruin

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Intentionally Unpiped (`isPipelineNode: false`, `0` diesel):** Self-contained octagonal concrete pillbox (`20 Steel` fresh, `10 Steel` via `RuinDestiny.FortifyBunker` on top of `bld_ruined`) guarding outer approaches without exposing volatile fuel mains to enemy fire.
- **Tactical & Rear-Line Integration:** Staged forward of the protected rear colony line (`bld_boiler` → `bld_heated_pipe` → `bld_valve` → `bld_pipe` → `bld_heated_pipe` → `bld_radar` along `Z = -5.600`, zero-gap `Y = 0.880 m` welds), paired with `veh_halftrack` patrol, `cit_soldier` garrison (`IsNearSupply` ammo anchor, `+22 °C` shelter), `cit_militia`, and adjacent `bld_ruined` awaiting `FortifyBunker` (`ASSET_CONNECTED_OK count=14`).
