# Asset #41 — Soldier (`cit_soldier`)

**Review Status:** **Approved** (v4 organic human sculpt + zero-outline photorealistic 5-view repaint + rigid two-handed rifle carry shader fix; 360° & connected 3D audited; approved 2026-12-25)  
**Category:** Citizens (`5` total · `#41` of `49` — 4th citizen using v2 organic human helpers in [`hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py))  
**Tier / Role:** Citizen / Combat · Professional garrison infantry & mobile perimeter rifleman  
**Shader / Animation Note:** Rendered at `scale=0.88f` (`SimBridgeNode.cs (render/mount helpers)`) using upgraded pivot-based [`src/game/shaders/citizens_animated.gdshader`](../../../src/game/shaders/citizens_animated.gdshader) with new **`arm_swing_scale = 0.0`** uniform set for armed riflemen (`cit_soldier` kind `13`, `cit_militia` kind `14` in `main.gd (post-Wave 2B controllers)` and `render_asset_connected.gd:186`) — greatcoat hem `Z = 0.272 m`, rifle muzzle `Z = 0.298 m`, sling `Z >= 0.278 m`, keeping steel rifle barrels 100% rigid during leg stride.

## Dossier Images

| File | Description |
| :--- | :--- |
| [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Isolated 3/4 front-left hero concept painting on overcast arctic studio sweep (`$0.00`, `Stahlhelm`, olive greatcoat & bolt-action rifle) |
| [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world RTS concept showing an infantry squad patrolling concrete trench barriers beside a warm-lit defensive bunker |
| [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Legacy turnaround reference sheet (copy of `docs/concepts/assets/cit_soldier_turnaround.jpg`) |
| [`04_real_render_3d.png`](./04_real_render_3d.png) | Live Godot 4.7.2 Metal 4.0 isolated turntable render (`1920×1080`, `4× MSAA + FXAA + 16× Aniso + debanding`, `yaw=0°`, tall-asset vertical framing) |
| [`05_connected_3d.png`](./05_connected_3d.png) | Live Godot 4.7.2 Metal 4.0 garrison courtyard (`ASSET_CONNECTED_OK count=12`) at `0.88×` scale with rigid-rifle stride proof beside `#38 cit_worker` & `#40 cit_driver` |

## Why It Exists

Regular garrison infantry are *Cold Crank*'s mobile line of defense against Nomad Raiders and hostile patrols outside fixed bunker arcs. The sloped gunmetal `Stahlhelm`, frost-dusted olive-drab greatcoat, khaki field rucksack with rolled bedroll, and diagonal bolt-action rifle keep Soldiers visually distinct from civilian Workers and crimson-armband emergency Militia at RTS zoom.

## What It Does

- **Garrison combat unit:** `IsMilitarySelectable = 1`, `80` HP, `9` attack damage, `13`-tile range, `0.85 s` attack cooldown, `24 / 30` ammo magazine.
- **Training & starting squad:** Trained at `bld_barracks` (`TrainDurationSeconds = 32f`), with `4` garrison Soldiers spawned at scenario start.
- **Shift exemption & accent:** Exempt from civilian shift schedules (`CitizenRoutineSystem.cs:151`) and tagged with olive HUD/unit accent `(0.29, 0.36, 0.30)`.

## Verified Simulation Specs (C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| `VisualKind` | `VisualKind.CitizenSoldier = 13` | `src/ColdCrank.Simulation/Components/CoreComponents.cs:66`, `main.gd (post-Wave 2B controllers)` |
| `CitizenClass` / Key | `CitizenClass.Soldier = 3` · `SIM_CLASS_SOLDIER` | `src/game/localization/strings.csv:76`, `LocalizationTable.cs:26` |
| Accent Color | Olive `(0.29, 0.36, 0.30)` | `src/ColdCrank.GdExtension/SimBridgeNode.cs (render/mount helpers)` |
| Training Building | `bld_barracks` (`TrainDurationSeconds = 32f`) | `SimulationWorld.cs:651` |
| Combat Stats | `MaxHp=80`, `AttackDamage=9`, `AttackRange=13`, `AttackCooldown=0.85s`, `Ammo=24/30` | `SimulationWorld.cs:873-890` |
| Starting Squad / Shift | `4` garrison soldiers · `IsMilitarySelectable=1` · exempt from civilian shifts | `SimulationWorld.cs:873-890`, `CitizenRoutineSystem.cs:151` |
| Orientation / Scale | Blender `-Y` → Godot `+Z` front · `scale=0.88f` | `SimBridgeNode.cs (render/mount helpers)`, `postprocess_glb.py:76` |

## Hero v4 Organic Human Build, Zero-Outline Repaint & Bake Metrics

- **Builder Scripts:** [`tools/assets/studio/hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py) + [`tools/assets/studio/hero_cit_soldier.py`](../../../tools/assets/studio/hero_cit_soldier.py)
- **What Changed (v1 → v4, matching `#38 cit_worker`, `#39 cit_engineer`, `#40 cit_driver`):**
  - **Rigid two-handed rifle carry (`citizens_animated.gdshader` + `main.gd` + `render_asset_connected.gd`):** Added `uniform float arm_swing_scale = 1.0;` (`0.0` for `cit_soldier`/`cit_militia`) so steel rifle barrels and gripping arms remain rigid during stride while hip-pivot legs swing cleanly.
  - **Zero-outline photorealistic 5-view repaint (`$0.00`, 5/5 first try):** Anchored all 5 plates directly to approved `#38 cit_worker`'s `paint_front.jpg` with realistic olive wool felt weave, matte gunmetal `Stahlhelm` rim wear, walnut rifle grain, blued steel, khaki canvas, and clean side-profile skin/ear/hair/chinstrap (zero olive cloth bleed onto cheeks).
  - **Organic human sculpt (`53.1 × 78.2 × 37.9 cm`):** Replaced detached shoulder balls, boxy lapels, and icosphere fists with sloping shoulders, relaxed bent sleeves (`arm_stations` tucked near ribs), sculpted curved gripping gloves wrapping stock & forend, surface-hugging lofted V-lapels + flat shoulder epaulettes, hollow framed brass buckle, 4 outward-oriented flapped pouches, contoured khaki canvas rucksack + bedroll + curved wrapping cinch straps + flush oval canteen, folded olive wool neck gaiter over chin, pitched sloped `Stahlhelm` w/ chinstrap, and tall combat boots (`z_top=0.170`).
- **Material:** `StudioHero_cit_soldier_optA` (`has_emit=False`, `mat_cls=0.0`, matte wool/canvas/leather/steel ORM; paired with `citizens_animated.gdshader` + `arm_swing_scale = 0.0`)
- **GLB Size / Geometry:** `1,650,072 bytes` (`1,611.4 KB` / `1.57 MB`, **21.9% smaller** than legacy `2.01 MB` / `2,111,548 bytes`) · `8,068 tris` (`932` headroom under `<= 9,000` `cit_*` cap) · `uv_utilization = 70.0%` · `valid_pct = 78.1%`
- **Vertex Attributes:** `POSITION`, `NORMAL`, `TEXCOORD_0`, `TEXCOORD_1`, `TANGENT`, `COLOR_0`
- **Godot Bounds (Y-up, `+Z` Front):** `min=(-0.261, 0.000, -0.197)` · `max=(0.270, 0.782, 0.182)` · `size=(0.531, 0.782, 0.379)` · boots strictly grounded at `Y = 0.000`
- **5-View Rectified Silhouette IoUs (`cit_soldier_proj_config.json`, fresh v4 repaint at `$0.00`):**
  - `front` (`-Y`): `0.9908`
  - `right` (`+X` character left): `0.9585`
  - `back` (`+Y`): `0.9889`
  - `left` (`-X` character right): `0.9599`
  - `top` (`+Z`): `0.9879`
- **Projection, White-Leak & ORM Calibration:** `coverage_pct = 54.7%` · `depth_tol = 0.014` · `min_ndot = 0.12`, `ndot_pow = 2.2` · `v2_fallback_gain = [0.85, 0.85, 0.85]` · `lid_orm_median = [0.0, 0.902, 0.0021]` · `project_emissive = false` · `white_leak_luma = 0.85`, `white_leak_v2_max = 0.16` (**`luma > 0.95: 1 px`**, `luma > 0.90: 6 px`, **`0 px > 0.90`** across `helmet_top`, `coat_front`, `coat_back`, `rucksack`, `rifle_front`, `pants`, and `boots`!) · `coat_skirt_front = 0.269` (rifle-occluded wool shadow) vs `coat_skirt_back = 0.330` (frost-dusted rear skirt).
- **Legacy Texture Hygiene:** All `6` legacy `cit_soldier_texture_*.png{,.import}` files already pruned; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Godot Verification (archived pre-Wave-2A studio gate):** `M4_GODOT_VERIFY_OK` (`glbs=49 total_tris=487145 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.274 tick=57`; post-Wave-2A runtime validates `47` `.glb`s after pruning archived VFX meshes `part_fire_plume` and `part_smoke_puff`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
- **Paid API / `fal.ai` Spend:** `$0.00` (Blender 5.3.0 + built-in `image-generator` Option A workflow).

## Honest 360° Visual Audit

Clay pass 1 caught 4 issues before painting (sideways epaulette blades, chicken-wing elbows/shoulder pinch, flat top cinch straps floating off the bedroll, and drooping left gripping hand); all 4 were fixed in `hero_cit_soldier.py` and verified clean on pass 2 across all 5 ortho views. Final high-res inspection across `FRONT`, `LEFT SIDE` (`verify_neg_x.png` `yaw=180°`), `RIGHT SIDE`, `BACK`, `3/4 FRONT HERO`, and `3/4 REAR`: **zero black outlines, zero edge slivers, zero olive cheek bleed, zero sheen, or proportion defects**. Sloped gunmetal `Stahlhelm`, stern weathered eyes/brow, folded ribbed olive wool neck gaiter, frost-dusted olive double-breasted greatcoat, flat epaulettes, hollow brass buckle, triple-cell front leather cartridge pouches, walnut/blued-steel bolt-action rifle with catenary leather sling, contoured khaki rucksack + rolled bedroll + wrapped cinch straps + flush oval canteen, twin rear hip pouches, and tall laced combat boots match `01_concept_alone.jpg`, `03_turnaround_angles.jpg`, `#38 cit_worker`, `#39 cit_engineer`, and `#40 cit_driver` seamlessly.

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 garrison courtyard (`ASSET_CONNECTED_OK count=12`): 0 mm flush `Y = 0.880 m` pipe spine (`bld_ammo_factory` → `bld_pipe` → `bld_valve` → `bld_heated_pipe` → `bld_barracks`), forward `bld_bunker` + `veh_halftrack`, 3 organic `cit_soldier`s at live **`0.88×` scale** (2 mid-stride confirming rigid straight rifles + clean hip-pivot stride, plus 1 bunker guard), alongside approved `#38 cit_worker` and `#40 cit_driver` cleanly framed together across all 4 cameras.
