# Trench Tank (`veh_trench_tank`)

- **Asset #:** 34 / 49 (**sixth vehicle — 28/28 buildings complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.VehicleTrenchTank = 49` (`CoreComponents.cs:96`)
- **Localization Key:** `SIM_VEH_TRENCH_TANK` (`"Trench Tank"`, `strings.csv:268`, `LocalizationTable.cs:240`)
- **Orientation Convention:** **`+X` Forward** · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Beyond the industrial belt, rival **Trench State** border outposts field heavy winterized armor to hold strategic passes and push back player expansion. The Trench Tank gives the rival faction a visually unmistakable silhouette — dark charcoal riveted plates, bolted side skirts, and faded crimson tactical stripes — sharing the same articulated turret system and physical Cold Crank rules as player tanks.

## What It Does

- Spawned via `SpawnMediumTank(x, y, factionId: 2)` (`SimulationWorld.cs:913-934`), which assigns `VisualKind.VehicleTrenchTank` for `FactionId = 2` (`Trench State`) defending frontier outposts (`InfiniteFrontierSystem.cs:77, 99-100`).
- Heavy rival armored hull (`IsMilitarySelectable = 0`) carrying `220 HP`, `26` damage per shot at `18`-tile range (`1.4 s` cooldown), `24 / 32` ammo, `80 / 80 L` `AdditiveDiesel` tank, and `4.0` tiles/s speed.
- Uses the heavy armor collision radius (`1.35 m`; `SpatialCollisionSystem.cs:62-65`).
- Dynamically mounts the separately articulated tank turret (`ARTICULATED_GLB_MAP[9] = "part_tank_turret"`, `main.gd (post-Wave 2B controllers)`) flush on the widened bolted turret race collar at `(px, 0.84f, pz)`, scale `0.82`, tracking hostile units even when gelified (`SimBridgeNode.cs (render/mount helpers)`). Rebuilt `libcoldcrank.dylib` (`GDEXT_DLOPEN_OK`, `900,704` bytes) to match the updated `0.84f` seating height.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Spawner / Faction | `SpawnMediumTank(..., factionId: 2)` · Trench State outpost defenders | `SimulationWorld.cs:913-934`, `InfiniteFrontierSystem.cs:77, 99-100` |
| Combat Profile | `220 HP` · `26` dmg · `18` tile range · `1.4 s` cooldown · `24 / 32` ammo | `SimulationWorld.cs:921-925` |
| Fuel & Mobility | `80 / 80 L` `AdditiveDiesel` · `4.0` tiles/s | `SimulationWorld.cs:917-920` |
| Collision Radius | `1.35 m` (heavy armor vehicle class) | `SpatialCollisionSystem.cs:62-65` |
| Articulated Turret | `part_tank_turret` at `(px, 0.84f, pz)`, scale `0.82` (tracks while gelified) | `main.gd (post-Wave 2B controllers)`, `SimBridgeNode.cs (render/mount helpers)` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_veh_trench_tank.py`](../../../tools/assets/studio/hero_veh_trench_tank.py)
- **Live Mesh:** `src/game/assets/meshes/veh_trench_tank.glb` (`1,964,288` bytes / `1,918.2 KB` / `1.87 MB`, `6,372` tris)
- **Material & Attributes:** `StudioHero_veh_trench_tank_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.362, 0.000, -0.847)` · `max=(1.252, 1.022, 0.847)` · `size=(2.614, 1.022, 1.694)` (grounded at `Y=0.000`, matches legacy `2.605 × 1.029 × 1.660 m`)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.977`) · `2048×2048` UV pos/nrm `valid_pct=94.0%`
- **5-View Silhouette IoU & Luminance Match (all 5 plates reused at `$0.00`):**
  - `front` (right profile): `iou=0.9489`, `gain=[1.000, 1.000, 1.000]`, `covered=187,679`
  - `right` (true front): `iou=0.9190`, `gain=[0.820, 0.820, 0.820]`, `covered=200,296`
  - `back` (left profile): `iou=0.9486`, `gain=[1.000, 1.024, 1.000]`, `covered=184,603`
  - `left` (true rear): `iou=0.9344`, `gain=[0.976, 1.024, 1.074]`, `covered=138,600`
  - `top` (top-down): `iou=0.9884`, `gain=[0.832, 0.832, 0.820]`, `covered=554,271`
- **Projection, ORM, Collar Parity & Emissive Calibration:**
  - `coverage_pct=27.11%` · `v2_fallback_gain=[1.300, 1.223, 1.213]`
  - `lid_orm_median=[0.251, 0.880, 0.100]` (matte dark charcoal-gunmetal armor steel finish)
  - `tur_collar` `med_sRGB=[0.345, 0.349, 0.365]` (`luma_s=0.350`, **`-0.0%`** vs `hull_deck` `0.350`, `-5.2%` vs `hull_side` `0.369`) · `tur_skirt` `med_sRGB=[0.349, 0.353, 0.369]` (`luma_s=0.353`, `-4.3%` vs `hull_side`) · `well_flr` `med_sRGB=[0.196, 0.196, 0.204]` (`luma_s=0.197`) · `white_leak_gt0.82=0` across all sampled regions
  - `emit_lit_px=208` · `emit_max_rgb=[0.776, 0.639, 0.357]` · `p95=[0.776, 0.639, 0.357]` · `mean=[0.587, 0.482, 0.269]` (subtle combat-halogen fender headlights)
- **Legacy Cleanup:** Pruned all 6 orphaned `veh_trench_tank_texture_*` files + `.import`s and cleared UID/import cache (`ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`).
- **Verification:**
  - `GDEXT_DLOPEN_OK` (`libcoldcrank.dylib`, `900,704` bytes, `SimBridgeNode.cs (render/mount helpers)` `0.84f` mount)
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=472521 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.356 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Widened Bolted Turret Collar:** Replaced the narrow `r_out=0.400 m` off-center ring with a centered `(0.0, 0.0)` two-step bolted race collar (`tur_skirt r_out=0.490 m`, `tur_collar r_out=0.484 m` top `Z=0.840 m`) framing `part_tank_turret`'s `r=0.461 m` base ring with `23 mm` outer lip, 24 proud hex mounting bolts (`r=0.473 m`), 28 internal gear teeth, and a hollow soot-black gun well. Protected procedural charcoal-steel patina (`Mat_TT_CollarCharcoal` / `Mat_TT_CollarSteel`) matches `hull_deck` exactly (`-0.0%`, `0 px` white leak).
- **Hull, Skirts & Faction Parity:** Dark charcoal-gunmetal riveted armor with weathered Trench State crimson-red tactical stripes on front fenders, front vertical skirt panels, and lower-rear skirt edges; bolted `Schürzen` side armor skirts with grab bars and access slits hovering over 5 exposed lower road-wheel rims and oiled 42-cleat tracks; dual symmetrical flush driver/co-driver glacis vision visors; fender-mounted combat-halogen headlights behind protective arched brush-guard hoops; oxidized bow tow shackles; low side storage boxes; twin louvered rear engine deck vents; angled rear fender mufflers; twin short curved vertical exhaust pipes; slung horizontal rear bulkhead fuel drum in iron straps; and taut crossed braided rear tow cable (zero rear seam line) match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero white halos, zero Z-fighting, and zero plastic sheen.
- **Halogen Lighting:** Both brush-guarded fender headlights emit soft warm combat-halogen (`p95=[0.776, 0.639, 0.357]`) with zero bleed onto adjacent crimson fender stripes.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 defense staging (`ASSET_CONNECTED_OK count=15`): two `veh_trench_tank` hulls with articulated `part_tank_turret` (`scale=0.82`) seated flush at **`Y=0.840 m`** (zero air gap, zero overhang, all 24 hex bolts framing the turret base ring; previously `11.2 cm` floating gap and `6.1 cm` radial overhang at `0.95f`), backed by `bld_rival_outpost` fed by the `bld_heated_pipe` → `bld_valve` → `bld_reserve_tank` diesel spine, `bld_bunker`, and `cit_militia` defenders facing an approaching player `veh_medium_tank` (`Y=0.870 m` flush mount) and `cit_soldier` beside `bld_ruined`.
- Note: `#46 part_tank_turret` is now tone-matched to dark winter slate-gunmetal (`albedo_gain_rgb=[0.45, 0.43, 0.42]`, `B-R=+0.020`, `0 px > 0.85` leak) and `05_connected_3d.png` was refreshed.
