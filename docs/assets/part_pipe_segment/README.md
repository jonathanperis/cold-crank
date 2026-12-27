# Pipe Segment (`part_pipe_segment`)

- **Asset #:** 47 / 49 (**fifth articulated part — 2 remaining**)
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline + live `Y = 2.048 m` gantry/riser alignment — green-lit 2026-12-26)
- **Articulated Slot:** `ARTICULATED_GLB_MAP[4] = "part_pipe_segment"` (`src/game/scripts/main.gd`)
- **Orientation & Modularity:** **`X ∈ [-0.500, +0.500]` (`1.000 m` exact modular span)** · `-Y` Front (brass collar & analog gauge) · `+Y` Back · `Y = 0.000` grounded saddle base (pipe centerline `Y = 0.232 m`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Cold Crank's fuel network links wells, refineries, tanks, boilers, and valves across city streets via overhead steel pipelines so diesel never sits frozen in buried trenches or blocks vehicle alleys.

## What It Does

- Modular `1.000 m` unit segment emitted orthogonally (`rot = 0` along X, `rot = PI/2` along Z, zero diagonals) by `EmitOrthogonalPipeRun` using Prim's Minimum Spanning Tree at **`Y = 2.048 m`** (saddle base grounded at `Y = 0.000`, pipe centerline at `+0.232 m` → **`Y = 2.280 m`** coaxial with `_pipe_riser_mmi`, `_pipe_elbow_mmi`, and `_pipe_wheel_mmi`; `SimBridgeNode.cs (render/mount helpers)`, `main.gd (post-Wave 2B controllers),1744`).
- Currently renders `125` live active pipeline segments in the headless M4 verification colony (`pipes=125`).
- Color-shifted per shader state (`AdditiveDiesel` `0.25`, `IsGelified` `0.75`, closed valve `1.0`). Strictly non-emissive (`has_emit=False`).

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Articulated Kind ID | `partKind = 4` (`ARTICULATED_GLB_MAP[4]`) | `SimBridgeNode.cs (render/mount helpers)`, `main.gd` |
| Span & Elevation | `1.000 m` orthogonal tiles · saddle **`Y = 2.048 m`** (centerline `Y = 2.280 m`) | `SimBridgeNode.cs (render/mount helpers)` |
| Routing Algorithm | Prim MST over `PipeNodes` (`<= 8` Manhattan tile links) | `SimBridgeNode.cs (render/mount helpers)` |
| M4 Tri Budget | `<= 8,000 tris` (`part_*` gate) | `verify_m4_headless.gd:91` |
| Emissive Element | None (`project_emissive: false`, `has_emit=False`) | `hero_part_pipe_segment.py` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_part_pipe_segment.py`](../../../tools/assets/studio/hero_part_pipe_segment.py)
- **Live Mesh:** `src/game/assets/meshes/part_pipe_segment.glb` (`1,222,348` bytes / `1,193.7 KB` / `1.17 MB`, `4,234` tris)
- **Material & Attributes:** `StudioHero_part_pipe_segment_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.500, 0.000, -0.228)` · `max=(0.500, 0.460, 0.228)` · `size=(1.000, 0.460, 0.456)` (exact `1.000 m` flange-to-flange modular span)
- **UV Guide Bake:** `2048×2048` UV pos/nrm `valid_pct=74.8%` (`uv_utilization=70.0%`)
- **5-View Silhouette IoU & Luminance Match (All-Time High-Water Floor `0.9829`):**
  - `front` (`-Y` brass collar & analog gauge): `iou=0.9832`, `gain=[1.000, 1.000, 1.000]`, `covered=850,463`
  - `right` (`+X` open 8-bolt end flange): `iou=0.9878`, `gain=[0.978, 0.956, 0.891]`, `covered=83,795`
  - `back` (`+Y` smooth brass rear collar): `iou=0.9829`, `gain=[1.000, 1.072, 1.049]`, `covered=888,392`
  - `left` (`-X` mirrored 8-bolt end flange): `iou=0.9876`, `gain=[0.978, 0.956, 0.891]`, `covered=83,146`
  - `top` (`+Z` top-down span): `iou=0.9915`, `gain=[0.936, 1.023, 1.024]`, `covered=897,825`
- **Projection & Pixel Audit:** `coverage_pct=65.22%` · `v2_fallback_gain=[0.85, 0.85, 0.85]` · `orm_median=[0.000, 0.741, 0.153]` · `sRGB med=[0.443, 0.439, 0.447]` (`B-R=+0.004`, matching `bld_pipe` `0.359` / `bld_heated_pipe` `0.417`) · `luma > 0.95: 227 px` (`226` outside `DialUV` along bright brushed-steel/frost top highlights, `rgb med=[0.976, 0.961, 0.878]`) · protected upright `DialUV` enamel pressure gauge (`[0.0, -0.195, 0.232], r=0.072`) · protected hollow soot-black inner bore (`x=[-0.51..0.51], cy=0.0, cz=0.232, r_max=0.126`, inward normals preserved & `saddle_leg` lowered to `z=-0.172, sz=0.088` clearing `r_in=0.116` by `12 mm`) · strictly non-emissive.
- **Live Gantry Alignment Fix:** Lowered `EmitOrthogonalPipeRun` in [`SimBridgeNode.cs`](../../../src/ColdCrank.GdExtension/SimBridgeNode.cs#L3574-L3588) from `2.28f` → **`2.048f`** (making the pipe centerline coaxial at `2.280 m` with `_pipe_riser_mmi` and `_pipe_elbow_mmi`), trimmed `_pipe_stanchion_mmi` crossbeam in [`main.gd`](../../../src/game/scripts/main.gd#L1470-L1476) to `Y = 1.99` (`top = 2.050 m`, `2 mm` flush under saddle base), shifted `_pipe_wheel_mmi` offset in [`main.gd`](../../../src/game/scripts/main.gd#L1744) from `+0.01` → **`+0.232`**, and rebuilt `src/game/bin/libcoldcrank.dylib` (`GDEXT_DLOPEN_OK`, `900,704` bytes).
- **Legacy Cleanup:** Zero legacy extracted textures existed (pure vertex-color legacy GLB). Cleanly imported with 3 newly extracted PBR maps (`albedo`, `normal`, `orm`), zero UID/missing-file warnings.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png` (5× X-run + 3× Z-run exact `1.000 m` flange-to-flange pitch beside `Y = 0.880 m` heating spine)
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=487149 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.276 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Geometry & Modularity:** Exact `1.000 m` flange-to-flange modular span with open hollow riveted steel barrel, twin proud 8-bolt circular end flanges + inner gasket rings (zero coplanar bolt or bore Z-fighting), 4 clamping seam bands with painted hinge clasps, riveted horizontal weld seams, tarnished antique-brass central collar, upright enamel analog pressure gauge (`DialUV`), and bolted twin-leg saddle cradle grounded at `Y = 0.000` match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° views.
- **Material & Lighting:** Matte weathered gunmetal/slate-steel and tarnished antique brass with fine rivets, warm rust streaks around bolts/seams, deep soot-black hollow bore, oily saddle grime, and light crest frost read crisply with zero white edge leak or back-face holes.
- **Connected 3D Modular Tiling (`05_connected_3d.png`):** Five `part_pipe_segment` units chained end-to-end along X (`rot_deg=0`) plus three orthogonally along Z (`rot_deg=90`) at exact `1.000 m` pitch confirm a **`0.000 mm` flange-to-flange 8-bolt kiss**, zero bolt overlap/Z-fighting, grounded twin-leg saddles, crisp enamel `DialUV` dial, deep soot-black hollow bore, and steel cohesion beside the `Y = 0.880 m` district heating spine (`bld_boiler` → `bld_heated_pipe` → `bld_valve` → `bld_pipe` → `bld_reserve_tank`), `#39 cit_engineer`, and `#38 cit_worker`.
- **Paid API / fal.ai Spend:** `$0.00`
