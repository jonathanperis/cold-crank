# Raider Turret (`part_raider_turret`)

- **Asset #:** 45 / 49 (**third articulated part**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline — green-lit 2026-12-25)
- **Articulated Slot:** `ARTICULATED_GLB_MAP[3] = "part_raider_turret"` (`src/game/scripts/main.gd (post-Wave 2B controllers)`)
- **Orientation Convention:** **`+X` Forward** (perforated autocannon barrel) · `+Y` Left (ammo drum & brass belt) / `-Y` Right (Blender) · `-Z` Left / `+Z` Right (Godot) · `Y = 0.000` grounded, race ring centered at `(0, 0)`
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Nomad Raider buggies are cobbled together from salvaged convoy armor and scrap steel. Their independent rotating gun turret gives raiders a visually distinct rusted silhouette—with external drum magazine, brass belt feed, and propped-open top hatch—contrasting instantly against faction slate-steel hardware in blizzard skirmishes.

## What It Does

- Articulated gun turret mounted atop every hostile `veh_nomad_raider` (`FactionId == 1`) at `Y = 0.90 m`, **`aft offset = -0.64 m`**, `scale = 0.78` (`SimBridgeNode.cs (render/mount helpers)`).
- Automatically rotates toward the nearest player hostile via `AimAngleToNearestHostile` even when cold-stalled or gelified.
- Strictly non-emissive (`has_emit=False`). Pair with [`veh_nomad_raider`](../veh_nomad_raider/README.md).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Articulated Kind ID | `partKind = 3` (`ARTICULATED_GLB_MAP[3]`) | `SimBridgeNode.cs (render/mount helpers)`, `main.gd (post-Wave 2B controllers)` |
| Host Vehicle & Mount | `veh_nomad_raider` · `Y = 0.90 m` · `aft offset = -0.64 m` · `scale = 0.78` | `SimBridgeNode.cs (render/mount helpers)` |
| Aiming Behavior | Tracks nearest hostile even when stalled/gelified | `SimBridgeNode.cs (render/mount helpers)` |
| M4 Tri Budget | `<= 8,000 tris` (`part_*` gate) | `verify_m4_headless.gd:91` |
| Emissive Element | None (`project_emissive: false`, `has_emit=False`) | `hero_part_raider_turret.py` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_part_raider_turret.py`](../../../tools/assets/studio/hero_part_raider_turret.py)
- **Live Mesh:** `src/game/assets/meshes/part_raider_turret.glb` (`1,108,092` bytes / `1,082.1 KB` / `1.06 MB`, `3,788` tris)
- **Material & Attributes:** `StudioHero_part_raider_turret_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.468, 0.000, -0.536)` · `max=(1.410, 0.896, 0.468)` · `size=(1.878, 0.896, 1.004)` (legacy `[-0.448, 0.000, -0.530]..[1.420, 0.960, 0.460]`)
- **UV Guide Bake:** `2048×2048` UV pos/nrm `valid_pct=68.5%` (`uv_utilization=64.7%`)
- **5-View Silhouette IoU & Luminance Match (New High-Water Floor `0.9824`):**
  - `front` (`-Y` right flank): `iou=0.9860`, `gain=[1.000, 1.000, 1.000]`, `covered=435,865`
  - `right` (`+X` true front muzzle): `iou=0.9900`, `gain=[0.917, 0.976, 0.948]`, `covered=412,243`
  - `back` (`+Y` left flank w/ drum & brass belt): `iou=0.9913`, `gain=[1.000, 1.025, 0.973]`, `covered=374,704`
  - `left` (`-X` true rear hinged door): `iou=0.9824`, `gain=[0.897, 0.908, 0.877]`, `covered=395,120`
  - `top` (`+Z` top-down open hatch & well): `iou=0.9912`, `gain=[1.121, 1.136, 1.087]`, `covered=323,563`
- **Projection & Pixel Audit:** `coverage_pct=61.68%` · `v2_fallback_gain=[0.85, 0.85, 0.85]` · `luma > 0.95: 1 px` (`luma > 0.90: 53 px`, `luma > 0.85: 331 px`) · `orm_median=[0.000, 0.820, 0.157]` · `sRGB med=[0.439, 0.392, 0.361]` (`R-B=+0.078`, oxidized rust-steel harmonizing naturally with `veh_nomad_raider`'s `0.338` scrap steel) · `protected_cylinders_x` on muzzle bore `[1.18..1.43, cy=-0.05, cz=0.34, r_max=0.050]` · strictly non-emissive.
- **Legacy Cleanup:** Zero legacy extracted textures existed (pure vertex-color legacy GLB). Cleanly imported with 3 newly extracted PBR maps (`albedo`, `normal`, `orm`), zero UID/missing-file warnings.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png` (frontier ambush vs. gunmetal-matched `veh_halftrack` + `part_halftrack_turret`)
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=487149 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.349`, `avg_ms=0.274 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Geometry & Silhouette Parity:** Steeply sloped riveted scrap-steel turret grounded on a bolted circular bearing ring at `Y = 0.000`, 4 flush-tilted bolted weld patch plates, front-left dark recessed vision slit, slightly `-Y`-offset boxy mantlet with perforated cooling-jacket autocannon barrel, flared notched flash hider with hollow soot-black inner bore, under-barrel gas cylinder rod, external `+Y` cylindrical drum ammo magazine in U-cradle with curved gleaming brass cartridge feed belt, propped-open hinged roof hatch with grab handle over a deep soot-black open interior well, roof ventilator cap, and flush rear hinged access door with strap hinges & latch bar match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° views.
- **Material & Lighting:** Heavily weathered oxidized rust-brown and dark scavenged gunmetal with soot-scorched barrel perforations, brushed-brass cartridge belt links, oily bearing-ring grime, and zero glow read cleanly with zero back-face holes and `luma > 0.95: 1 px`.
- **Connected 3D Integration (`05_connected_3d.png`):** Seated flush at live `SimBridgeNode.cs (render/mount helpers)` coordinates (`aftOffset = -0.64 m`, `Y = 0.900 m`, `scale = 0.78`) inside `veh_nomad_raider`'s 16-bolt salvaged collar. TR close-up showcases the drum magazine, gleaming brass cartridge feed belt, perforated barrel, notched flash hider, and open hatch; BL confirms the rear hinged door, open U-cutout, and full 360° clearance over the cab roof grid rack and tall exhaust stack facing `#30 veh_halftrack` + `#44 part_halftrack_turret`, `#41 cit_soldier` ×2, and `#23 bld_bunker`.
- **Paid API / fal.ai Spend:** `$0.00`
