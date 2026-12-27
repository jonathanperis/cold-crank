# Radar Dish (`part_radar_dish`)

- **Asset #:** 43 / 49 (**first articulated part — 28/28 buildings, 9/9 vehicles, 5/5 citizens complete**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline + live `Y = 3.218 m` mount on `bld_radar` — green-lit 2026-12-25)
- **Articulated Slot:** `ARTICULATED_GLB_MAP[1] = "part_radar_dish"` (`src/game/scripts/main.gd (post-Wave 2B controllers)`)
- **Orientation Convention:** **`+X` Forward** (concave dish & feed horn) · `+Y` Left / `-Y` Right (Blender) · `-Z` Left / `+Z` Right (Godot) · `Y = 0.000` grounded, pedestal centered at `(0, 0)`
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Frozen blizzards reduce colony sightlines to short corridors, exposing outer pipelines and rail approaches to ambush. The rotating Radar Dish gives `bld_radar` a live mechanical silhouette that clearly telegraphs powered perimeter sweep vs. stalled/starved downtime at RTS camera zoom.

## What It Does

- Articulated roof-mounted mesh placed atop `bld_radar` (`VisualKind.BuildingRadar`) at **`Y = 3.218 m`** (`2 mm` gasket seat into `bld_radar`'s bolted iron `az_base` collar at `Y = 3.220 m`), `scale = 1.0`, offset `(tr.CurrX + 0.5, 3.218, tr.CurrY + 0.5)` (`SimBridgeNode.cs (render/mount helpers)`, rebuilt into `src/game/bin/libcoldcrank.dylib`).
- When the building is neither `StarvedOfFuel` nor `Understaffed`, spins continuously around its vertical pedestal axis at `(world.Clock.Tick + alpha) * 0.14 rad`; when offline, parks at `-tr.RotationStep45 * (PI / 4)`.
- Verified live by `verify_m4_headless.gd` (`dish_rot=ok` confirms angle changes across active simulation ticks).
- Static circular lattice dish stripped from `bld_radar.glb` (`11,320 → 8,104` tris, `max Y = 3.2375 m`, gated behind `--static-dish` in `hero_bld_radar.py`) and the `main.gd (post-Wave 2B controllers)` hide workaround removed so `Part_1_part_radar_dish` renders and rotates live in gameplay.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Articulated Kind ID | `partKind = 1` (`ARTICULATED_GLB_MAP[1]`) | `SimBridgeNode.cs (render/mount helpers)`, `main.gd (post-Wave 2B controllers)` |
| Host Building & Mount | `bld_radar` `az_base` · **`Y = 3.218 m`** · `scale = 1.0` · center `+0.5, +0.5` | `SimBridgeNode.cs (render/mount helpers)` |
| Active Rotation | `(tick + alpha) * 0.14 rad` when fueled & staffed | `SimBridgeNode.cs (render/mount helpers)` |
| M4 Tri Budget | `<= 8,000 tris` (`part_*` gate) | `verify_m4_headless.gd:85` |
| Emissive Element | Feed-horn emitter rod (`emit_max_rgb=[0.214, 0.855, 0.95]`) | `hero_part_radar_dish.py` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_part_radar_dish.py`](../../../tools/assets/studio/hero_part_radar_dish.py)
- **Live Mesh:** `src/game/assets/meshes/part_radar_dish.glb` (`1,725,724` bytes / `1,685.3 KB` / `1.65 MB`, `6,248` tris)
- **Material & Attributes:** `StudioHero_part_radar_dish_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.425, 0.000, -1.404)` · `max=(1.402, 1.733, 1.404)` · `size=(1.827, 1.733, 2.808)` (legacy `[-0.403, 0.000, -1.376]..[1.487, 1.710, 1.376]`)
- **UV Guide Bake:** `2048×2048` UV pos/nrm `valid_pct=76.3%` (`uv_utilization=70.0%`)
- **5-View Silhouette IoU & Luminance Match:**
  - `front` (`-Y` right flank): `iou=0.9495`, `gain=[1.000, 1.000, 1.000]`, `covered=48,224`
  - `right` (`+X` true front dish): `iou=0.9949`, `gain=[0.820, 0.820, 0.820]`, `covered=1,291,104`
  - `back` (`+Y` left flank): `iou=0.9414`, `gain=[0.977, 1.000, 0.957]`, `covered=50,552`
  - `left` (`-X` true back X-truss): `iou=0.9949`, `gain=[1.048, 1.097, 1.119]`, `covered=815,598`
  - `top` (`+Z` top-down): `iou=0.9705`, `gain=[0.820, 0.820, 0.820]`, `covered=549,739`
- **Projection, White-Leak & Emissive Calibration:**
  - `coverage_pct=71.84%` · `v2_fallback_gain=[0.85, 0.85, 0.85]`
  - `white_leak_luma=0.90`, `white_leak_v2_max=0.45` (non-emissive `luma > 0.95`: **`200 px → 2 px`**; `luma > 0.90`: `297 → 52 px`)
  - `orm_median=[0.125, 0.737, 0.176]`
  - `emit_max_rgb=[0.214, 0.855, 0.95]` (`emit > 0.1: 130 px`; native icy-cyan hue preserved via `emit_tint_srgb: null`)
- **Legacy Cleanup:** Zero legacy extracted textures existed (original `part_radar_dish.glb` used pure vertex colors). Cleanly imported with 4 newly extracted PBR maps (`albedo`, `normal`, `orm`, `emit`), zero UID/missing-file warnings.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=12` on `05_connected_3d.png` (mounted live at `Y = 3.218 m` atop stripped `bld_radar`, flanked by boiler/pipe/valve/reserve tank/bunker/engineer/militia)
  - `GDEXT_DLOPEN_OK` (`src/game/bin/libcoldcrank.dylib`, `900,704` bytes)
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=487149 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.281 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Geometry & Silhouette Parity:** Wide oval-clipped parabolic reflector dish with continuous mitered curved ribs (zero stair-step notches), outer wing horizontal louvers, rear X-braced diagonal truss frame, twin A-frame yoke arms, worm-drive rack column, curved toothed elevation sector gear, side spur drive gear on `+Y` flank, toothed azimuth slew ring, 8 radial gusset ribs, and bolted mounting flange grounded at `Y = 0.000` match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° views.
- **Material & Lighting:** Matte weathered gunmetal/slate-steel panels with painted rivets, subtle warm rust streaks, oily grime inside gear teeth, and a saturated icy-cyan emitter rod (`emit_max_rgb=[0.214, 0.855, 0.95]`) read crisply with zero back-face holes and white-edge leak trimmed to `2 px > 0.95`.
- **Connected 3D Integration (`05_connected_3d.png`):** Mounted live at `Y = 3.218 m` (`2 mm` gasket seat) onto `bld_radar`'s stripped bolted iron `az_base` collar (`max Y = 3.2375 m` with 8 outer hex bolts visible around the `r = 0.365 m` pedestal flange), zero gap, zero coplanar Z-fighting, clean parapet clearance across 360°, and cohesive framing alongside the `Y = 0.880 m` heating pipe loops (`bld_boiler` → `bld_pipe` → `bld_valve` → `bld_heated_pipe` → `bld_radar` → `bld_heated_pipe` → `bld_pipe` → `bld_reserve_tank`), `bld_bunker`, `#39 cit_engineer`, and `#42 cit_militia`. Note: a faint painted AO/rib mark remains on `bld_radar`'s legacy `paint_top.jpg` concrete deck under the pedestal shadow.
- **Paid API / fal.ai Spend:** `$0.00`
