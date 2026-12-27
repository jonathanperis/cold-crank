# Asset #38 — Worker (`cit_worker`)

**Review Status:** **Approved** (committed & pushed; v3 organic human rebuild + pivot locomotion + 5-view repaint, `$0.00` spend)  
**Category:** Citizens (`5` total · `#38` of `49` — establishes v2 organic human sculpting helpers in [`hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py))  
**Tier / Role:** Citizen / Labor · Core colony workforce, shift operator & mobilizable militia  
**Shader / Animation Note:** Rendered at `scale=0.88f` (`SimBridgeNode.cs (render/mount helpers)`) using upgraded [`src/game/shaders/citizens_animated.gdshader`](../../../src/game/shaders/citizens_animated.gdshader) — true **pivot-based human locomotion** (hip-pivot leg swing around `y = 0.285` blended smoothly below `0.268`, stride bob, lateral weight shift, forward lean, subtle torso counter-twist around `Y`, and shoulder-pivot arm swing around `y = 0.545` protecting the coat chest & right-hip tool pouch `|x| <= 0.1367`). Zero rest offset when `move_amp == 0.0` or `sin(phase) == 0.0`.

## Dossier Images

| File | Description |
| :--- | :--- |
| [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Isolated 3/4 hero concept painting on overcast arctic studio sweep (`$0.00`, bearded worker in hard hat & peacoat) |
| [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world RTS concept showing `cit_worker` shift crew patrolling heated boiler walkways |
| [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Legacy turnaround reference sheet (copy of `docs/concepts/assets/cit_worker_turnaround.jpg`) |
| [`04_real_render_3d.png`](./04_real_render_3d.png) | Live Godot 4.7.2 Metal 4.0 isolated turntable render (`1920×1080`, `4× MSAA + FXAA + 16× Aniso + debanding`, `yaw=0°`, vertical framing for tall narrow citizens) |
| [`05_connected_3d.png`](./05_connected_3d.png) | Live Godot 4.7.2 Metal 4.0 colony shift courtyard (`ASSET_CONNECTED_OK count=11`) at `0.88×` scale proving pivot-based stride animation |

## Why It Exists

*Cold Crank*'s district economy lives or dies by flesh-and-blood shift crews walking between heated boilers, refineries, greenhouses, and housing blocks. The Worker is the colony's visual baseline citizen—rugged double-breasted charcoal wool, thick ribbed knit scarf, weathered ochre hard hat, and hip tools that stay instantly readable at RTS zoom against bright snowfields.

## What It Does

- **Core building shifts:** Fills `RequiredWorkers` (`1–3`) slots across production, utility, and logistics buildings in `BuildingCatalog.cs`.
- **Thermal survival stages:** Spawns at `37.0°C` body temp (`0%` hunger, `100%` health, `80%` morale) and shifts cleanly through `Comfortable` (`>=35.5°C`), `Cold` (`>=33.5°C`), `Freezing` (`>=31.0°C`), and `Hypothermia` (`<31.0°C`).
- **Promotion & defense:** Trainable into `Engineer` (cap `14`) or `Driver` (cap `10`), and mobilizable up to `4` into `Militia` (`60` HP, `6` dmg, `10`-tile range) during raids.

## Verified Simulation Specs (C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| `VisualKind` | `VisualKind.CitizenWorker = 10` | `src/ColdCrank.Simulation/Components/CoreComponents.cs:63`, `main.gd (post-Wave 2B controllers)` |
| `CitizenClass` / Key | `CitizenClass.Worker = 0` · `SIM_CLASS_WORKER` | `src/game/localization/strings.csv:73`, `LocalizationTable.cs:23` |
| Spawn Vitals | `BodyTemp=37.0°C`, `Hunger=0%`, `Health=100%`, `Morale=80%` | `SimulationWorld.cs:1404-1439` |
| Thermal Stages | `>=35.5°C` Comfortable · `>=33.5°C` Cold · `>=31.0°C` Freezing · `<31.0°C` Hypothermia | `CitizenRoutineSystem.cs:400-402` |
| Staffing / Training | `RequiredWorkers: 1–3` · Train → Engineer (`cap 14`) / Driver (`cap 10`) | `BuildingCatalog.cs`, `HospitalAndTrainingSystem.cs:189-264` |
| Militia Mobilization | Up to `4` mobilized · `MaxHp=60`, `AttackDamage=6`, `Range=10` | `SimulationWorld.cs:818-830` |
| Orientation / Scale | Blender `-Y` → Godot `+Z` front · `scale=0.88f` | `SimBridgeNode.cs (render/mount helpers)`, `postprocess_glb.py:76` |

## Hero v3 Organic Human Build, Option A Projection & Bake Metrics

- **Builder Scripts:** [`tools/assets/studio/hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py) (new organic helpers `add_human_head`, `add_human_hand_glove`, `add_human_boot`, `add_organic_limb_tube`; legacy helpers kept intact for `#39`–`#42`) + [`tools/assets/studio/hero_cit_worker.py`](../../../tools/assets/studio/hero_cit_worker.py)
- **What Changed vs. Robotic v1:** Eliminated detached icosphere shoulder pauldrons (continuous sloped shoulders nested into torso), stiff A-pose (`45.2 cm → 41.9 cm` relaxed bent-elbow silhouette), pincer-gap hands (softly curled cupped gloved hands + tucked thumbs), boxy tile lapels (sweeping flush V-notched lapels + storm collar + 3 intertwined knit scarf wraps), flat cylinder face (`28×12` anatomical head with brow/orbit/cheek/jaw, sculpted 3D nose + nostrils, C-shaped ears, trimmed beard + mustache, `+3°` yaw, `-3.5°` pitched hard hat), and balloon-to-soda-can legs (bloused trousers into chunky laced lug-sole boots).
- **Material:** `StudioHero_cit_worker_optA` (`has_emit=False`, `mat_cls=0.0`, matte cloth/leather/skin ORM; paired with pivot-based `citizens_animated.gdshader`)
- **GLB Size / Geometry:** `1,544,896 bytes` (`1,508.7 KB` / `1.47 MB`, **19% smaller** than legacy `1.81 MB`) · `8,478 tris` (budget `<= 9,000 tris` for `cit_*`) · `uv_utilization = 63.4%` · `valid_pct = 77.8%`
- **Vertex Attributes:** `POSITION`, `NORMAL`, `TEXCOORD_0`, `TEXCOORD_1`, `TANGENT`, `COLOR_0`
- **Godot Bounds (Y-up, `+Z` Front):** `min=(-0.210, 0.000, -0.114)` · `max=(0.209, 0.785, 0.110)` · `size=(0.419, 0.785, 0.224)` · boots strictly grounded at `Y = 0.000`, coat hem `Y = 0.272`, pouch `|x| <= 0.1367`
- **5-View Rectified Silhouette IoUs (`cit_worker_proj_config.json`, fresh 5-view repaint at `$0.00`):**
  - `front` (`-Y`): `0.9838`
  - `right` (`+X` character left): `0.9595`
  - `back` (`+Y`): `0.9546`
  - `left` (`-X` character right): `0.9741`
  - `top` (`+Z`): `0.9889`
- **Projection, Parity, White-Leak Hygiene & ORM Calibration:** `coverage_pct = 64.8%` · `depth_tol = 0.014` · `min_ndot = 0.12`, `ndot_pow = 2.4` · `v2_fallback_gain = [0.850, 0.850, 0.850]` · `lid_orm_median = [0.000, 0.8798, 0.0029]` · `project_emissive = false` · `coat_front = 0.284` vs `coat_back = 0.285` (`-0.4%` delta) · `white_leak_luma = 0.85`, `white_leak_v2_max = 0.16` (`luma > 0.95: 11 px`, `luma > 0.90: 49 px`, `luma > 0.82: 221 px`; `0 px > 0.90` on `coat_front`, `coat_back`, `pants`, and `helmet_top`)
- **Legacy Texture Hygiene:** Pruned all `6` legacy `cit_worker_texture_*` files + `.import`s and cleared `uid_cache.bin`; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Turntable Framing Upgrade:** Vertical half-height distance floor in [`tools/assets/render_asset_turntable.gd`](../../../tools/assets/render_asset_turntable.gd) keeps generous hard-hat and boot margins across all 4 panels without affecting building/vehicle framing.
- **Godot Verification:** `M4_GODOT_VERIFY_OK` (`glbs=49 total_tris=477933 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.344`, `avg_ms=0.281 tick=57`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
- **Paid API / `fal.ai` Spend:** `$0.00` (Blender 5.3.0 + built-in `image-generator` Option A workflow).

## Honest 360° Visual Audit

Clay gate caught and fixed 6 defects before painting (sharp sleeve rims, protruding chest placket tabs, sausage-roll beard shelf, almond lapel notches, hovering boot laces / boxy knee patches, wrist-cuff gap). Rebuilt 5-view Option A plates matched `01_concept_alone.jpg` with rich lifelike facial detail, frost-dusted matte wool, scuffed ochre hard hat, framed brass buckle, hip pouch, and dangling iron wrench. First `--finish` pass landed at `9,054` tris (`54` over the `9,000` `cit_*` budget); trimming invisible scarf/coat loop segments dropped it cleanly to **`8,478` tris** while raising coverage to `64.8%` and cutting `luma > 0.95` edge pixels `53 → 11 px`. Inspected across `FRONT`, `LEFT SIDE`, `RIGHT SIDE` (`verify_neg_x.png` `yaw=180°`), `BACK`, `3/4 FRONT HERO`, and `3/4 REAR`: **zero geometry, face-bleed, sheen, or proportion defects**.

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 colony shift courtyard (`ASSET_CONNECTED_OK count=11`): flush heated pipe spine (`bld_valve` → `bld_heated_pipe` → `bld_boiler` → `bld_heated_pipe` → `bld_canteen`), `bld_housing`, `veh_snowplow`, 3 organic `cit_worker`s at live **`0.88×` scale** (2 mid-stride at opposite phases `custom.b = 0.25 / 0.75` demonstrating natural hip-pivot leg swing, shoulder-pivot arm swing, and torso counter-twist with zero coat/pouch/arm tearing, plus 1 standing by firebox), and 1 `cit_engineer` inspecting `bld_valve`. All 4 camera angles frame cleanly with zero edge slivers or clipped silhouettes.
