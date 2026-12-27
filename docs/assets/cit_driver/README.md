# Asset #40 — Driver (`cit_driver`)

**Review Status:** **Approved** (v4 organic human sculpt + zero-outline photorealistic 5-view repaint matched to `#38 cit_worker` & `#39 cit_engineer`; 360° & connected 3D audited; approved 2026-12-25)  
**Category:** Citizens (`5` total · `#40` of `49` — 3rd citizen using v2 organic human helpers in [`hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py))  
**Tier / Role:** Citizen / Crew · Armored vehicle, snowplow & locomotive operator  
**Shader / Animation Note:** Rendered at `scale=0.88f` (`SimBridgeNode.cs (render/mount helpers)`) using upgraded pivot-based [`src/game/shaders/citizens_animated.gdshader`](../../../src/game/shaders/citizens_animated.gdshader) (coat hem `Z = 0.272 m`, side pouches tucked to analytic max `|x| = 0.1170` body / `0.1216` flap `< 0.138` arm-swing threshold).

## Dossier Images

| File | Description |
| :--- | :--- |
| [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Isolated 3/4 front-left hero concept painting on overcast arctic studio sweep (`$0.00`, leather `shlemofon` helmet & shearling bomber) |
| [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world RTS concept showing two drivers prepping an idling V-plow halftrack outside a warm-lit brutalist garage |
| [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Legacy turnaround reference sheet (copy of `docs/concepts/assets/cit_driver_turnaround.jpg`) |
| [`04_real_render_3d.png`](./04_real_render_3d.png) | Live Godot 4.7.2 Metal 4.0 isolated turntable render (`1920×1080`, `4× MSAA + FXAA + 16× Aniso + debanding`, `yaw=0°`, tall-asset vertical framing) |
| [`05_connected_3d.png`](./05_connected_3d.png) | Live Godot 4.7.2 Metal 4.0 garage & driving center courtyard (`ASSET_CONNECTED_OK count=12`) at `0.88×` scale beside `#38 cit_worker` and `#39 cit_engineer` |

## Why It Exists

Keeping *Cold Crank*'s roads plowed, armored convoys running, and rail stations operating across whiteout storms requires dedicated crewmen distinct from charcoal Workers and slate-teal Engineers. The Driver's warm dark-walnut leather bomber jacket, oatmeal-cream shearling collar/boot cuffs, and ribbed tanker `shlemofon` read immediately at RTS zoom beside vehicles and garages.

## What It Does

- **Vehicle & rail staffing:** Fills `RequiredDrivers = 1` at `bld_snowplow_garage`, `bld_driving_center`, and `bld_train_station`.
- **Training pipeline:** Promoted from `Worker` at `bld_driving_center` (`TrainDurationSeconds = 28f` with instructor, `0.25×` self-taught, `maxCap = 10`).
- **Starting roster & HUD accent:** Spawns `6` total (`Garage 1+1`, `DrivingCenter 1 day`, `3` reserve) and carries warm amber HUD/unit accent `(0.949, 0.624, 0.239)`.

## Verified Simulation Specs (C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| `VisualKind` | `VisualKind.CitizenDriver = 12` | `src/ColdCrank.Simulation/Components/CoreComponents.cs:65`, `main.gd (post-Wave 2B controllers)` |
| `CitizenClass` / Key | `CitizenClass.Driver = 2` · `SIM_CLASS_DRIVER` | `src/game/localization/strings.csv:75`, `LocalizationTable.cs:25` |
| Accent Color | Amber `(0.949, 0.624, 0.239)` | `src/ColdCrank.GdExtension/SimBridgeNode.cs (render/mount helpers)` |
| Training Building | `bld_driving_center` (`28 s`, `0.25×` self-taught, `maxCap = 10`) | `SimulationWorld.cs:640-646`, `HospitalAndTrainingSystem.cs:186-254` |
| Required Staffing | `bld_snowplow_garage` (`1`), `bld_driving_center` (`1`), `bld_train_station` (`1`) | `src/ColdCrank.Simulation/Data/BuildingCatalog.cs:135,163,190` |
| Starting Roster | `6` total (`Garage 1+1`, `DrivingCenter 1 day`, `3` reserve) | `SimulationWorld.cs:1791-1797` |
| Orientation / Scale | Blender `-Y` → Godot `+Z` front · `scale=0.88f` | `SimBridgeNode.cs (render/mount helpers)`, `postprocess_glb.py:76` |

## Hero v4 Organic Human Build, Zero-Outline Repaint & Bake Metrics

- **Builder Scripts:** [`tools/assets/studio/hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py) + [`tools/assets/studio/hero_cit_driver.py`](../../../tools/assets/studio/hero_cit_driver.py)
- **What Changed (v1 → v4, matching `#38 cit_worker` & `#39 cit_engineer`):**
  - **Zero-outline photorealistic 5-view repaint (`$0.00`, 5/5 first try):** Repainted all 5 orthographic plates anchored directly to approved `#38 cit_worker`'s `paint_front.jpg` with strict zero-ink-outline / zero-cel-shading guidance, realistic walnut leather hide grain, frost dusting, and muted oatmeal-cream shearling.
  - **Organic human build (`39.8 × 78.1 × 22.8 cm`):** Replaced detached shoulder balls, boxy lapels, and stiff A-pose with smooth sloping shoulders nested into the `22`-seg S-curve bomber jacket (`Z = 0.272..0.624 m`), relaxed bent sleeves tapering cleanly into tall flared leather gauntlets, olive knit turtleneck, and bloused trousers over plush shearling ankle cuffs (`Z = 0.130..0.166 m`) & laced lug-sole boots (`Z = 0.000`).
  - **Plush shearling collar, V-lapels & harness:** Replaced boxy collar tiles with a continuous front-dipping rolled shearling collar + surface-hugging lofted V-lapels, hollow framed brass belt buckle, chest/diagonal Sam Browne harness straps w/ brass adjusters, back X-crossed straps hugging the spine (`+0.005 m` offset, zero bowing/Z-fighting), and 5 flapped leather pouches oriented strictly outward (`4` front/side + rear-right `-X` matching `03_turnaround_angles.jpg`).
  - **Head & tanker `shlemofon`:** Upgraded to the `28×12` clean-shaven anatomical head (`+3°` yaw) + pitched (`-3.5°`) quilted 3-rib leather tanker helmet, rounded earflaps + intercom cups, chinstrap, rear nape flap, and twin aged-brass aviator brow goggles.
- **Material:** `StudioHero_cit_driver_optA` (`has_emit=False`, `mat_cls=0.0`, matte leather/shearling/cloth ORM; paired with pivot-based `citizens_animated.gdshader`)
- **GLB Size / Geometry:** `1,558,668 bytes` (`1,522.1 KB` / `1.49 MB`, **27.0% smaller** than legacy `2.04 MB` / `2,134,424 bytes`) · `7,694 tris` (`1,306` headroom under `<= 9,000` `cit_*` cap) · `uv_utilization = 70.0%` · `valid_pct = 77.2%`
- **Vertex Attributes:** `POSITION`, `NORMAL`, `TEXCOORD_0`, `TEXCOORD_1`, `TANGENT`, `COLOR_0`
- **Godot Bounds (Y-up, `+Z` Front):** `min=(-0.199, 0.000, -0.114)` · `max=(0.199, 0.781, 0.114)` · `size=(0.398, 0.781, 0.228)` · boots strictly grounded at `Y = 0.000`
- **5-View Rectified Silhouette IoUs (`cit_driver_proj_config.json`, fresh v4 repaint at `$0.00`):**
  - `front` (`-Y`): `0.9760`
  - `right` (`+X` character left): `0.9730`
  - `back` (`+Y`): `0.9838`
  - `left` (`-X` character right): `0.9668`
  - `top` (`+Z`): `0.9872`
- **Projection, Parity, Shearling & ORM Calibration:** `coverage_pct = 63.93%` · `depth_tol = 0.014` · `min_ndot = 0.12`, `ndot_pow = 2.4` · `v2_fallback_gain = [0.862, 0.855, 0.969]` · `lid_orm_median = [0.0, 0.851, 0.0063]` · `project_emissive = false` · `p_s max |x| = 0.1170 m` body / `0.1216 m` flap (`< 0.138`) · `coat_skirt_front = 0.269` vs `coat_skirt_back = 0.277` (**`+2.8%` delta**) · `white_leak_luma = 0.85`, `white_leak_v2_max = 0.16` (`luma > 0.95: 4 px`, `luma > 0.90: 13 px`, `0 px > 0.90` on `jacket_front`, `jacket_back`, `pants`, `shear_collar`, and `boot_cuffs`; `helmet_top: 2 px`, `boots: 1 px`; `shear_collar med = 0.356`, `boot_cuffs med = 0.333`).
- **Legacy Texture Hygiene:** All `6` legacy `cit_driver_texture_*.png{,.import}` files already pruned; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Godot Verification:** `M4_GODOT_VERIFY_OK` (`glbs=49 total_tris=483679 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.283 tick=57`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
- **Paid API / `fal.ai` Spend:** `$0.00` (Blender 5.3.0 + built-in `image-generator` Option A workflow).

## Honest 360° Visual Audit

Clay pass 1 caught 3 defects before painting (back X-straps bowing off the spine, sleeve cuff undercut, and thin shearling boot cuffs); all 3 were resolved in `hero_cit_driver.py` and verified clean on pass 2 across all 5 ortho views. Final high-res inspection across `FRONT`, `LEFT SIDE` (`verify_neg_x.png` `yaw=180°`), `RIGHT SIDE`, `BACK`, `3/4 FRONT HERO`, and `3/4 REAR`: **zero black outlines, zero edge slivers, zero face-bleed, sheen, or proportion defects**. Clean-shaven rugged face, 3-rib quilted brown `shlemofon` helmet with intercom ear cups, chinstrap, and brass brow goggles, plush oatmeal-cream shearling collar/V-lapels/cuffs, olive knit turtleneck, frost-dusted dark-walnut leather bomber jacket, Sam Browne + vertical chest harness straps, hollow brass belt buckle, tightly hugging X-back straps, 5 flapped leather pouches (including rear-right `-X`), olive trousers with worn knee patches, and laced lug-sole boots match `01_concept_alone.jpg`, `03_turnaround_angles.jpg`, `#38 cit_worker`, and `#39 cit_engineer` seamlessly.

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 garage & driving center courtyard (`ASSET_CONNECTED_OK count=12`): 0 mm flush `Y = 0.880 m` pipe spine (`bld_snowplow_garage` → `bld_pipe` → `bld_valve` → `bld_heated_pipe` → `bld_driving_center`), `veh_snowplow` & `veh_halftrack` parked cleanly across the apron, 3 organic `cit_driver`s at live **`0.88×` scale** (2 mid-stride confirming pivot-based gait with zero jacket/pouch shear, plus 1 inspecting `veh_snowplow`), alongside approved `#38 cit_worker` trainee and `#39 cit_engineer` inspecting `bld_valve` — confirming 1:1 photorealistic style, material, and scale coherence across all 4 cameras.
