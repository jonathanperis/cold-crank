# Asset #42 — Militia (`cit_militia`)

**Review Status:** **Approved** (v4 organic human sculpt + zero-outline photorealistic 5-view repaint — completes **5/5 citizens**; green-lit 2026-12-25)  
**Category:** Citizens (`5` total · `#42` of `49` — completes **5/5 citizens** using v2 organic human helpers in [`hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py))  
**Tier / Role:** Citizen / Defense · Emergency mobilized worker-militia rifleman  
**Shader / Animation Note:** Rendered at `scale=0.88f` (`SimBridgeNode.cs (render/mount helpers)`) using upgraded pivot-based [`src/game/shaders/citizens_animated.gdshader`](../../../src/game/shaders/citizens_animated.gdshader) with `arm_swing_scale = 0.0` (landed in `3226c81` for `cit_soldier`/`cit_militia`) — overcoat hem `Z = 0.272 m`, rifle muzzle `Z = 0.284 m`, keeping steel rifle barrels 100% rigid during hip-pivot stride.

## Dossier Images

| File | Description |
| :--- | :--- |
| [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Isolated 3/4 front-left hero concept painting on overcast arctic studio sweep (`$0.00`, ochre hard hat, crimson armband & bolt-action rifle) |
| [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world RTS concept showing mobilized Militia defending sandbag barricades outside a warm-lit Militia Armory |
| [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Legacy turnaround reference sheet (copy of `docs/concepts/assets/cit_militia_turnaround.jpg`) |
| [`04_real_render_3d.png`](./04_real_render_3d.png) | Live Godot 4.7.2 Metal 4.0 isolated turntable render (`1920×1080`, `4× MSAA + FXAA + 16× Aniso + debanding`, `yaw=0°`, tall-asset vertical framing) |
| [`05_connected_3d.png`](./05_connected_3d.png) | Live Godot 4.7.2 Metal 4.0 armory mobilization courtyard (`ASSET_CONNECTED_OK count=14`) at `0.88×` scale contrasting `#38 cit_worker`, `#42 cit_militia`, and `#41 cit_soldier` |

## Why It Exists

When Nomad Raiders hit the district before regular Barracks infantry arrive, *Cold Crank* lets players call emergency militia straight from the civilian workforce. Sharing the Worker's ochre hard hat and charcoal wool coat while adding a vivid crimson left-arm armband and bolt-action rifle communicates "armed worker" at a single glance.

## What It Does

- **Emergency mobilization:** `ToggleEmergencyMilitia()` / `SimCommandKind.ToggleMilitia` flips up to `4` Workers (`IsMilitia = 1`) into selectable emergency defenders and back cleanly to civilian labor (`verify_m3_headless.gd:96-105`).
- **Combat profile:** `IsMilitarySelectable = 1`, `60` HP, `6` attack damage, `10`-tile range, `1.0 s` attack cooldown, `16 / 20` ammo magazine.
- **Armory pairing & accent:** Paired with `bld_militia_armory` (`archetype 14` in `main.gd (post-Wave 2B controllers)`), tagged with crimson HUD/unit accent `(0.78, 0.28, 0.22)`.

## Verified Simulation Specs (C# Source)

| Field | Value | Source |
| :--- | :--- | :--- |
| Archetype ID | `14` (`"cit_militia"`, `IsMilitia != 0`) | `src/game/scripts/main.gd (post-Wave 2B controllers)`, `SimBridgeNode.cs (render/mount helpers)` |
| Mobilization Command | `ToggleEmergencyMilitia()` / `SimCommandKind.ToggleMilitia` (up to `4` Workers) | `SimulationWorld.cs:800-835`, `verify_m3_headless.gd:96-105` |
| Accent Color | Crimson `(0.78, 0.28, 0.22)` | `src/ColdCrank.GdExtension/SimBridgeNode.cs (render/mount helpers)` |
| Combat Stats | `MaxHp=60`, `AttackDamage=6`, `AttackRange=10`, `AttackCooldown=1.0s`, `Ammo=16/20` | `SimulationWorld.cs:826-830` |
| Selection / Building | `IsMilitarySelectable=1` · paired with `bld_militia_armory` | `SimulationWorld.cs:828`, `BuildingCatalog.cs:172` |
| Orientation / Scale | Blender `-Y` → Godot `+Z` front · `scale=0.88f` | `SimBridgeNode.cs (render/mount helpers)`, `postprocess_glb.py:76` |

## Hero v4 Organic Human Build, Zero-Outline Repaint & Bake Metrics

- **Builder Scripts:** [`tools/assets/studio/hero_cit_kit.py`](../../../tools/assets/studio/hero_cit_kit.py) + [`tools/assets/studio/hero_cit_militia.py`](../../../tools/assets/studio/hero_cit_militia.py)
- **What Changed (v1 → v4, matching `#38 cit_worker`–`#41 cit_soldier`):**
  - **Zero-outline photorealistic 5-view repaint (`$0.00`, 5/5 first try):** Anchored all 5 plates directly to approved `#38 cit_worker`'s `paint_front.jpg` with identical weathered ochre 3-rib hard hat, charcoal wool felt weave, frost dusting, fierce clean-shaven working-class face, clean side-profile skin/ear/hair, plain brick-red woven cloth armband, and walnut/blued-steel rifle grain.
  - **Organic human build (`45.3 × 78.5 × 30.2 cm`):** Replaced detached shoulder balls, boxy lapels, and icosphere fists with sloping shoulders, lofted wide V-lapels, flat shoulder epaulettes (`rot_y = side * 0.56`), 2-wrap knit charcoal scarf, pitched (`-3.5°`) 3-rib hard hat, tucked bent sleeves (`add_organic_limb_tube`) + curved gripping gloves, proud 360° crimson left-arm armband (`+X`, `+5.5 mm`), hollow framed brass belt buckle + single right-hip flapped leather pouch (`-X`), steeper tucked bolt-action rifle (NO sling, NO backpack), and tall laced work boots (`z_top=0.168`).
- **Material:** `StudioHero_cit_militia_optA` (`has_emit=False`, `mat_cls=0.0`, matte wool/leather/hard-hat ORM; paired with `citizens_animated.gdshader` + `arm_swing_scale = 0.0`)
- **GLB Size / Geometry:** `1,519,264 bytes` (`1,483.7 KB` / `1.45 MB`, **25.9% smaller** than legacy `1.95 MB` / `2,049,612 bytes`) · `7,294 tris` (`1,706` headroom under `<= 9,000` `cit_*` cap) · `uv_utilization = 70.0%` · `valid_pct = 77.7%`
- **Vertex Attributes:** `POSITION`, `NORMAL`, `TEXCOORD_0`, `TEXCOORD_1`, `TANGENT`, `COLOR_0`
- **Godot Bounds (Y-up, `+Z` Front):** `min=(-0.189, 0.000, -0.120)` · `max=(0.264, 0.785, 0.182)` · `size=(0.453, 0.785, 0.302)` · boots strictly grounded at `Y = 0.000`
- **5-View Rectified Silhouette IoUs (`cit_militia_proj_config.json`, fresh v4 repaint at `$0.00`):**
  - `front` (`-Y`): `0.9826`
  - `right` (`+X` character left): `0.9590`
  - `back` (`+Y`): `0.9770`
  - `left` (`-X` character right): `0.9521`
  - `top` (`+Z`): `0.9860`
- **Projection, Armband, White-Leak & ORM Calibration:** `coverage_pct = 63.47%` · `depth_tol = 0.014` · `min_ndot = 0.12`, `ndot_pow = 2.2` · `v2_fallback_gain = [0.85, 0.85, 0.85]` · `lid_orm_median = [0.0, 0.902, 0.0021]` · `project_emissive = false` · `armband_L`: `13,193 px`, `rgb_med = (0.545, 0.318, 0.306)` (`r - g = +0.227`) · `white_leak_luma = 0.85`, `white_leak_v2_max = 0.16` (**`luma > 0.95: 0 px`**, `luma > 0.90: 12 px`, `0 px > 0.90` on `coat_front`, `coat_back`, `rifle_front`, `pants`, `boots`; `hardhat_top: 2 px`) · `coat_skirt_front = 0.250` (rifle-occluded shadow) vs `coat_skirt_back = 0.298`.
- **Legacy Texture Hygiene:** All `6` legacy `cit_militia_texture_*.png{,.import}` files already pruned; `ZERO_LEGACY_REFS` across `src/`, `tools/`, `docs/`.
- **Godot Verification:** `M4_GODOT_VERIFY_OK` (`glbs=49 total_tris=490365 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.348`, `avg_ms=0.279 tick=57`). *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*
- **Paid API / `fal.ai` Spend:** `$0.00` (Blender 5.3.0 + built-in `image-generator` Option A workflow).

## Honest 360° Visual Audit

Clay gate and all 5 zero-outline painted plates passed on the **very first try** with zero geometry, projection, or Z-fighting fixes required. Final high-res inspection across `FRONT`, `LEFT SIDE` (`verify_neg_x.png` `yaw=180°`), `RIGHT SIDE`, `BACK`, `3/4 FRONT HERO`, and `3/4 REAR`: **zero black outlines, zero edge slivers, zero white leaks (`0 px > 0.95`), zero cheek bleed, zero sheen, or proportion defects**. Weathered ochre 3-rib hard hat, fierce clean-shaven working-class face, thick charcoal knit scarf, frost-dusted charcoal wool overcoat with flat epaulettes and lofted V-lapels, plain faded-crimson 360° left-arm armband, plain leather belt with hollow brass buckle and single right-hip flap pouch (`-X`), steeper tucked walnut/blued-steel bolt-action rifle (no sling, no backpack), and tall laced work boots match `01_concept_alone.jpg`, `03_turnaround_angles.jpg`, and approved `#38 cit_worker`–`#41 cit_soldier` seamlessly.

## Connected 3D Integration (`05_connected_3d.png`)

- Live Godot 4.7.2 Metal 4.0 armory mobilization courtyard (`ASSET_CONNECTED_OK count=14`): unpiped `bld_militia_armory` framed in front of the 0 mm flush `Y = 0.880 m` rear district heating bypass (`bld_boiler` → `bld_heated_pipe` → `bld_valve` → `bld_pipe` → `bld_heated_pipe` → `bld_canteen`), flanked by `bld_housing` and `bld_bunker`, with 3 organic `cit_militia` at live **`0.88×` scale** (2 mid-stride confirming rigid straight rifles + hip-pivot stride + crimson armbands, 1 guard by sandbags) right beside approved `#38 cit_worker` and `#41 cit_soldier` — completing **5/5 cohesive photorealistic human citizens** across all 4 cameras.
