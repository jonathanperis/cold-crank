# Fire Plume (`part_fire_plume`)

- **Asset #:** 48 / 49 (**sixth part / first VFX mesh — 1 remaining**)
- **Status:** **Approved Dossier · Archived Runtime VFX** (`.glb` pruned from `src/game/assets/meshes/` in Wave 2A; replaced at runtime by volumetric billboard quads using `vfx_fire.gdshader` — `47` runtime `.glb`s validated by `verify_m4_headless.gd`)
- **Status:** **Archived (Shader-Replaced VFX)** — historical Option A 5-view sculpt/dossier preserved; live runtime `.glb` pruned in Wave 2A and replaced by M7 volumetric billboard quads (`vfx_fire.gdshader`) inside `WorldRenderer`.
- **Orientation:** `-Y` Front · `+Y` Back · `Y = 0.000` grounded molten base (`1.186 × 1.606 × 0.876 m`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Cold Crank's fuel spills, ruptured chemical tanks, and industrial fires need an unmistakable golden-amber-to-soot silhouette that punches through arctic blizzard haze even at far RTS zoom.

## What It Does

- Serves as the canonical chemical fire plume 3D asset reference and M4 asset-gate mesh (`part_fire_plume.glb`, `<= 8,000 tris`).
- Emitted in pairs per active `ChemicalFires` entity by `SimBridgeNode.cs:3809-3821` (`case 7`), scaled by `Math.Clamp(fires[i].RadiusTiles * 0.85f, 1.35f, 3.0f)`.
- In live Godot gameplay (`WorldRenderer`), `pk == 7` is rendered as animated M7 volumetric billboard quads (`vfx_fire.gdshader`); the historical `.glb` is archived and no longer shipped in `src/game/assets/meshes/`.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Articulated Kind ID | `partKind = 7` (`ARTICULATED_GLB_MAP[7]`) | `SimBridgeNode.cs:3809`, `main.gd:417-419` |
| Scale Formula | `s = Math.Clamp(RadiusTiles * 0.85f, 1.35f, 3.0f)` | `SimBridgeNode.cs:3816` |
| Pairing & Offsets | Primary `(s×1.15, s×1.45)` + secondary `(s×0.72, s×0.95)` offset | `SimBridgeNode.cs:3818-3819` |
| Runtime Replacement | M7 volumetric billboard quads (`vfx_fire.gdshader`) | `WorldRenderer` (archived `.glb`) |
| M4 Tri Budget | `<= 8,000 tris` (`part_*` gate) | `verify_m4_headless.gd:85` |
| Emissive Element | Glowing golden-amber core, non-emissive charred soot tips | `hero_part_fire_plume.py` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_part_fire_plume.py`](../../../tools/assets/studio/hero_part_fire_plume.py)
- **Archived Source Sculpt (pruned from runtime `src/game/assets/meshes/`):** `part_fire_plume.glb` (`2,199,644` bytes / `2,148.1 KB` / `2.10 MB`, `3,532` tris at approval)
- **Material & Attributes:** `StudioHero_part_fire_plume_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-0.572, 0.000, -0.445)` · `max=(0.614, 1.606, 0.431)` · `size=(1.186, 1.606, 0.876)`
- **UV Guide Bake:** `2048×2048` UV pos/nrm `valid_pct=80.5%` (`uv_utilization=70.0%`)
- **5-View Silhouette IoU & Luminance Match (All-Time Record Floor `0.9935`):**
  - `front` (`-Y`): `iou=0.9964`, `gain=[1.000, 1.000, 1.000]`, `covered=538,961`
  - `right` (`+X`): `iou=0.9966`, `gain=[0.820, 0.902, 1.220]`, `covered=378,882`
  - `back` (`+Y`): `iou=0.9959`, `gain=[0.890, 1.146, 1.220]`, `covered=515,032`
  - `left` (`-X`): `iou=0.9972`, `gain=[0.900, 0.974, 1.051]`, `covered=343,033`
  - `top` (`+Z`): `iou=0.9935`, `gain=[1.220, 1.220, 0.829]`, `covered=185,189`
- **Projection Calibration & Pixel Audit (`2048×2048`):** `coverage_pct=39.37%` · `v2_fallback_gain=[1.300, 1.300, 1.300]` · `emit_tint_srgb=null` (preserves golden-yellow-to-diesel-orange gradient) · `emit_max_rgb=[0.949, 0.878, 0.478]` · `emit>0.1 px: 2,373,352` · `luma>0.95 total: 9 px / non_emit: 0 px` · `luma>0.90 total: 9,297 px / non_emit: 7 px` · `orm_median=[0.125, 0.922, 0.000]` · `global_rough_floor=0.88`, `global_metal_cap=0.00`, `white_leak_luma=0.995`, `white_leak_v2_max=0.02`.
- **Legacy Cleanup:** Pruned orphaned intermediate `part_fire_plume_part_fire_plume_albedo.jpg` (+ `.import`) and rebuilt `src/game/.godot/uid_cache.bin` cleanly with zero missing-resource or UID warnings.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` opposite-side check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png` (paired chemical fire + ruin blaze along the `Y = 0.880 m` `bld_refinery` → `bld_chemical_plant` → `bld_reserve_tank` spine, zero `#49` usage)
  - Historical approval gate (`M4_GODOT_VERIFY_OK` pre-Wave 2A pruning): `glbs=49 total_tris=487149 channels=COLOR+UV+UV2` (current runtime gate: `glbs=47 total_tris=478117`).

## Visual Audit (`04_real_render_3d.png`, `05_connected_3d.png` & `yaw=180°` vs. Concepts)

- **Silhouette & Sculpt:** Fluid billowing Catmull-Rom S-tongues with Laplacian smoothing (`3,532 tris`) eliminate harsh polygonal elbows and capture the roaring rounded base, curled flaring flanks, full side depth, and chunky soot-dark apex hook cleanly across all 360° angles.
- **Material & Emission:** Tactile dieselpunk gouache brushwork transitions cleanly from a glowing molten golden-yellow core (`emit_max_rgb=[0.949, 0.878, 0.478]`, `non_emit luma>0.95: 0 px`, zero washed-out white clipping) through saturated diesel orange and burnt crimson crevices into ultra-matte non-emissive charred charcoal-soot upper curls (`orm_median=[0.125, 0.922, 0.000]`), with zero white silhouette halos or plastic specular glare.
- **Connected 3D Industrial Fire (`05_connected_3d.png`):** Paired primary/secondary plumes (`1.22×/1.42×` & `0.80×/0.96×`) sit grounded cleanly (`Y = 0.000`) beside the front-left bay of `bld_chemical_plant` and the `Y = 0.880 m` `bld_refinery → bld_pipe → bld_valve → bld_heated_pipe → bld_chemical_plant → bld_heated_pipe → bld_pipe → bld_reserve_tank` spine, with a secondary blaze beside `bld_ruined` and responding `#38 cit_worker`, `#39 cit_engineer`, and `#42 cit_militia` crew (`0.88×`). The molten golden-amber core harmonizes naturally with `bld_heated_pipe`'s orange sight glass and pops cleanly against the brutalist steel and snow-grey concrete across every zoom level.
- **Paid API / fal.ai Spend:** `$0.00`
