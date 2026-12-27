# Militia Armory (`bld_militia_armory`)

- **Asset #:** 25 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingMilitiaArmory = 35`
- **Localization Key:** `SIM_BLD_MILITIA_ARMORY` (`"Militia Armory"`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Regular Soldiers take `32 s` to train at the Barracks, leaving outer districts vulnerable when nomad raids strike suddenly. The Militia Armory serves as a cheap, passive neighborhood cache enabling emergency worker-to-militia mobilization and local ammunition resupply during a district alarm.

## What It Does

- Built for `20 Steel` (`9.0 Steel` wreck salvage) with `0` mandatory staff and `0` diesel consumption (`isPipelineNode: false`, `LogisticsPriority.Normal`).
- Counts as a physical ammunition resupply anchor (`IsNearSupply`, `CombatAndDestructionSystem.cs:663`) alongside the Barracks, Bunker, and Ammo Factory.
- Provides `+22 °C` sheltered warmth (floored at `-1 °C`) for citizen routine checks (`CitizenRoutineSystem.cs:377-382`) and serves as the design-spec depot for emergency local militia mobilization (`docs/05-building-tree.md:63`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `20 Steel` | `BuildingCatalog.cs:172-174` |
| Wreck Salvage | `9.0 Steel` (`max(6, 20 × 0.45)`) | `CombatAndDestructionSystem.cs:96` |
| Staffing / Fuel | `0` workers · `0` diesel (`isPipelineNode: false`, `ShiftMode.TwoShifts24h`) | `BuildingCatalog.cs:172-174` |
| Supply & Shelter | Valid `IsNearSupply` ammo anchor · `+22 °C` warmth (`>= -1 °C` floor) | `CombatAndDestructionSystem.cs:663`, `CitizenRoutineSystem.cs:377-382` |
| Mobilization Role | Passive district crisis cache for Militia mobilization | `docs/05-building-tree.md:63` |
| Collision Half-Extents | `halfW = 2.15 m`, `halfD = 2.15 m` | `SpatialCollisionSystem.cs:49-52` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_militia_armory.py`](../../../tools/assets/studio/hero_bld_militia_armory.py)
- **Live Mesh:** `src/game/assets/meshes/bld_militia_armory.glb` (`1,378,656` bytes / `1,346.3 KB` / `1.31 MB`, `5,578` tris)
- **Material & Attributes:** `StudioHero_bld_militia_armory_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.900, 0.000, -1.880)` · `max=(1.910, 2.940, 1.910)` · `size=(3.810, 2.940, 3.790)` (strictly grounded at `Y=0.000`, inside `±2.15 m` collision bounds)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.903`) · `2048×2048` UV pos/nrm `valid_pct=78.5%`
- **5-View Silhouette IoU & Luminance Match (highest `min(IoU)` to date: `0.9724`):**
  - `front`: `iou=0.9850`, `gain=[1.000, 1.000, 1.000]`, `covered=162,476`
  - `right`: `iou=0.9734`, `gain=[0.889, 0.890, 0.873]`, `covered=201,045`
  - `back`: `iou=0.9828`, `gain=[0.903, 0.890, 0.859]`, `covered=226,544`
  - `left`: `iou=0.9724`, `gain=[0.860, 0.862, 0.832]`, `covered=229,636`
  - `top`: `iou=0.9973`, `gain=[0.889, 0.862, 0.820]`, `covered=242,857`
- **Projection, ORM & Emissive Calibration:**
  - `coverage_pct=29.84%` · `v2_fallback_gain=[0.884, 0.905, 0.850]`
  - `lid_orm_median=[0.000, 0.930, 0.0029]` (dead-matte concrete roof deck, parapet snow cushions & plinth drifts)
  - `emit_max_rgb=[0.844, 0.457, 0.106]` (`emit_lit_px=163`, `p95=[0.804, 0.435, 0.098]`, caged warm-amber bulkhead lantern bulb only)
- **Legacy Cleanup:** Pruned 6 orphaned files (`bld_militia_armory_texture_diffuse.png{,.import}`, `bld_militia_armory_texture_normal.png{,.import}`, `bld_militia_armory_texture_metallic-texture_roughness.png{,.import}`) + cleared UID/import cache with zero missing-resource errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=16` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=454781 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.282 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Vault Silhouette & Details:** Two-tier stepped square plinth, front steps, pyramidal-battered poured-concrete vault walls with formwork tie-rod dimples and freeze-thaw drips, twin dark louvered clerestory grilles on all 4 sides, overhanging beveled parapet crown with drifted cool-icy snow cushions, projecting riveted double-leaf iron blast doors, flanking 3-course burlap sandbag stacks, right-side concrete loading dock with 3 stacked olive-drab ammo crates, grounded cast-iron stove smokestack (4 struts, dark conical rain cap), and rear gooseneck iron roof-access ladder all match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero Z-fighting, zero white halos, and zero plastic sheen.
- **Lantern Accent:** Single caged warm-amber bulkhead lantern (`p95=[0.804, 0.435, 0.098]`) casts a clean focal glow above the double doors with zero blowout onto the portal frame.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Context — Neighborhood Mobilization & Ammo Anchor

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **Intentionally Unpiped (`isPipelineNode: false`):** Draws `0` diesel and requires `0` standing workers (`BuildingCatalog.cs:172-174`). Self-heated by its rooftop cast-iron stove smokestack—matching `01_concept_alone.jpg` and `02_concept_integrated.jpg` with zero external pipe flanges.
- **Rear Heated District Bypass (`Z=-5.600 m`, `Y=0.880 m`):** `#1 bld_boiler` (`-6.800`) → `#6 bld_heated_pipe` (`-4.066`) → `#7 bld_valve` (`-2.198`) → `#5 bld_pipe` (`-0.330`) → `#6 bld_heated_pipe` (`+1.538`) → `#11 bld_canteen` (`+4.532`) runs cleanly behind the unpiped Armory with zero-gap bolted flange welds.
- **Neighborhood Context (`ASSET_CONNECTED_OK count=16`):** Flanked by two `#9 bld_housing` blocks (`[-5.800, 0, 0.600]`, `[5.800, 0, -0.400]`), outer-street `#23 bld_bunker` (`[6.800, 0, 5.400]`), 4 mobilizing `cit_militia` in front of the lantern portal and sandbags, and 2 `cit_worker` units resupplying ammo crates at the `+X` loading dock.
