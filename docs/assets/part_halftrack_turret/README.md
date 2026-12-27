# Halftrack Turret (`part_halftrack_turret`)

- **Asset #:** 44 / 49 (**second articulated part**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline + hull-matched gunmetal grading — green-lit 2026-12-25)
- **Articulated Slot:** `ARTICULATED_GLB_MAP[2] = "part_halftrack_turret"` (`src/game/scripts/main.gd (post-Wave 2B controllers)`)
- **Orientation Convention:** **`+X` Forward** (autocannon barrel) · `-Y` Right / `+Y` Left (Blender) · `+Z` Right / `-Z` Left (Godot) · `Y = 0.000` grounded, race ring centered at `(0, 0)`
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

An armored escort halftrack needs an independent traversing weapon mount so it can engage flanking raiders on the move—and stay lethal as a stationary bunker turret even when blizzard cold stalls or gelifies the truck's diesel engine.

## What It Does

- Articulated gun turret mounted atop every player-selectable `veh_halftrack` (`FactionId == 0`, `IsMilitarySelectable != 0`) at `Y = 0.88 m`, offset **`-0.58 m`** aft along heading, `scale = 0.78` (`SimBridgeNode.cs (render/mount helpers)`).
- Traverses continuously to aim toward the nearest hostile via `AimAngleToNearestHostile` even when the vehicle engine is `ColdCrankStalled` or `Gelified`.
- Pair with [`veh_halftrack`](../veh_halftrack/README.md) (`140 HP`, `14` dmg, `15`-tile range, `0.65 s` cooldown, `32 / 48` ammo).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Articulated Kind ID | `partKind = 2` (`ARTICULATED_GLB_MAP[2]`) | `SimBridgeNode.cs (render/mount helpers)`, `main.gd (post-Wave 2B controllers)` |
| Host Vehicle & Mount | `veh_halftrack` · `Y = 0.88 m` · aft `offset = -0.58 m` · `scale = 0.78` | `SimBridgeNode.cs (render/mount helpers)` |
| Aiming Behavior | Tracks nearest hostile even when stalled/gelified | `SimBridgeNode.cs (render/mount helpers)` |
| M4 Tri Budget | `<= 8,000 tris` (`part_*` gate) | `verify_m4_headless.gd:91` |
| Emissive Element | Pale icy-cyan commander cupola vision slits (`emit_max_rgb=[0.457, 0.734, 0.755]`) | `hero_part_halftrack_turret.py` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_part_halftrack_turret.py`](../../../tools/assets/studio/hero_part_halftrack_turret.py)
- **Live Mesh:** `src/game/assets/meshes/part_halftrack_turret.glb` (`979,964` bytes / `957.0 KB` / `0.93 MB`, `3,944` tris)
- **Material & Attributes:** `StudioHero_part_halftrack_turret_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.714, 0.000, -0.527)` · `max=(1.768, 0.607, 0.527)` · `size=(2.482, 0.607, 1.054)` (legacy `[-0.690, 0.000, -0.536]..[1.790, 0.560, 0.534]`)
- **UV Guide Bake:** `2048×2048` UV pos/nrm `valid_pct=74.8%` (`uv_utilization=70.0%`)
- **5-View Silhouette IoU & Luminance Match:**
  - `front` (`-Y` right flank): `iou=0.9603`, `gain=[1.000, 1.000, 1.000]`, `covered=423,323`
  - `right` (`+X` true front muzzle): `iou=0.9894`, `gain=[1.000, 1.020, 1.000]`, `covered=295,034`
  - `back` (`+Y` left flank): `iou=0.9839`, `gain=[0.980, 1.000, 0.964]`, `covered=423,599`
  - `left` (`-X` true rear ammo box): `iou=0.9871`, `gain=[0.905, 0.962, 0.964]`, `covered=298,314`
  - `top` (`+Z` top-down roof): `iou=0.9913`, `gain=[0.905, 0.892, 0.868]`, `covered=567,276`
- **Projection, Hull Tone-Matching, White-Leak & Emissive Calibration:**
  - `coverage_pct=46.98%` · `v2_fallback_gain=[0.85, 0.85, 0.85]`
  - Optional `albedo_gain_rgb=[0.46, 0.41, 0.41]` (added in [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py)) shifted non-emissive steel from cool pale-blue (`sRGB med [0.561, 0.584, 0.608]`, `B-R = +0.047`) to weathered dark gunmetal (**`sRGB med [0.396, 0.388, 0.408]`**, **`B-R = +0.012`** — exact hue match to `veh_halftrack`'s `B-R = +0.012`).
  - `white_leak_luma=0.90`, `white_leak_v2_max=0.45` (**`luma > 0.95: 0 px`**, **`luma > 0.90: 0 px`**, down from `24 / 210 px`).
  - `orm_median=[0.000, 0.741, 0.137]`
  - `emit_max_rgb=[0.457, 0.734, 0.755]` (`emit > 0.1: 325 px`; soft icy-cyan cupola slits preserved untouched via `emit_tint_srgb: null`)
  - Protected hollow muzzle bore via `protected_cylinders_x` (`[1.56..1.79, cy=0.0, cz=0.295, r_max=0.032]`).
- **Legacy Cleanup:** Zero legacy extracted textures existed (pure vertex-color legacy GLB). Cleanly imported with 4 newly extracted PBR maps, zero UID/missing-file warnings.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=90°`) and scratch `verify_neg_x.png` (`yaw=270°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png` (and refreshed `docs/assets/veh_halftrack/05_connected_3d.png`)
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=487149 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.277 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=270°` vs. Concepts)

- **Geometry & Silhouette Parity:** Octagonal sloped riveted armor hull on toothed azimuth race ring grounded at `Y = 0.000`, armored mantlet with dual sight/coax slots, corrugated recoil sleeve with under-barrel damper rod, slotted muzzle brake with dark soot inner bore, commander circular cupola hatch (`-Y`) with pale-cyan vision slits, front-left periscope optic (`+Y`), roof vent cap, side tubular grab rails, and flush rear ammo stowage box with non-Z-fighting raised X-emboss ribs match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° views.
- **Material & Lighting:** Matte weathered dark-gunmetal armor tone-matched directly to `veh_halftrack`'s cab/bed (`B-R = +0.012`), fine rivets, warm rust streaks, oily gear grime, soot-darkened muzzle vents/bore, and soft icy-cyan armored glass slits read crisply with **`0 px` white-edge leak (`> 0.90`)** and zero back-face holes.
- **Connected 3D Integration (`05_connected_3d.png`):** Seated flush at live `SimBridgeNode.cs (render/mount helpers)` coordinates (`aftOffset = -0.58 m`, `Y = 0.880 m`, `scale = 0.78`) inside `veh_halftrack`'s 16-bolt circular pedestal collar across forward (`+34°`) and rear (`+153°`) traverse angles with zero gap, zero Z-fighting, and full cab-roof/hatch clearance beside `#27 bld_dual_factory`, the `Y = 0.880 m` diesel pipe spine, `#23 bld_bunker`, `#41 cit_soldier` ×2, and `#40 cit_driver`.
- **Paid API / fal.ai Spend:** `$0.00`
