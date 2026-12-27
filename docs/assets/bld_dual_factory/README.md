# Dual Factory (`bld_dual_factory`)

- **Asset #:** 27 / 49
- **Status:** **Approved** (`$0.00` Option A 5-view studio pipeline)
- **Visual Kind:** `VisualKind.BuildingDualFactory = 37`
- **Localization Key:** `SIM_BLD_DUAL_FACTORY` (`"Dual Factory"`; build button `strings.csv:40` `"Dual Fac (55)"` vs. catalog `50 Steel`)
- **Dossier Files:** [`01_concept_alone.jpg`](./01_concept_alone.jpg) · [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) · [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) · [`04_real_render_3d.png`](./04_real_render_3d.png) · [`05_connected_3d.png`](./05_connected_3d.png)

## Why It Exists

Late-game winter survival and defense demand shifting industrial capacity between civilian rubble-clearing tractors and armored military half-tracks without paying double footprint, fuel, and staffing costs. The Dual Factory solves this with a single retoolable twin-bay assembly hall.

## What It Does

- Built for `50 Steel` (`22.5 Steel` wreck salvage) staffed by `2` Workers + `1` Engineer (`ShiftMode.TwoShifts24h`), consuming `0.28 L/s` diesel (`35 L` tank, `isPipelineNode: true`, `LogisticsPriority.Normal`).
- Toggles between **Military Mode** (default) and **Civilian Mode** via `SimCommandKind.ToggleDualFactoryRetool`, retooling at `5.0 × (1.5 if Eng else 0.7) %/s` (`~13.3 s` staffed by an Engineer, `~28.6 s` without).
- In **Military Mode**, produces Armored Half-Tracks up to `3` active friendly combat vehicles (`3.5 %/s`, `0.15 Steel/s`, requires `>= 0.4 × dt` Steel).
- In **Civilian Mode**, produces Rubble Tractors up to `2` active friendly tractors (`3.5 %/s`, `0.10 Steel/s`, requires `>= 0.3 × dt` Steel).
- Provides `+22 °C` sheltered warmth (floored at `-1 °C`) for fueled workplace routine checks.

## Simulation Specifications (from C# Source)

| Property | Value | Source |
| :--- | :--- | :--- |
| Build Cost | `50 Steel` (`strings.csv:40` label notes `"Dual Fac (55)"`) | `src/ColdCrank.Simulation/Data/BuildingCatalog.cs:181-184` |
| Wreck Salvage | `22.5 Steel` (`max(6, 50 × 0.45)`) | `CombatAndDestructionSystem.cs:96` |
| Staffing & Fuel | `2` Workers + `1` Engineer (`ShiftMode.TwoShifts24h`) · `0.28 L/s` diesel · `35 L` tank · `isPipelineNode: true` · `LogisticsPriority.Normal` | `BuildingCatalog.cs:181-184` |
| Retool Toggle | `5.0 × (1.5 if Eng else 0.7) %/s` (`~13.3 s` w/ Eng · `~28.6 s` w/o Eng) | `CombatAndDestructionSystem.cs:193-214` |
| Military / Civil Output | Half-Tracks `< 3` (`3.5 %/s`, `0.15 Steel/s`) · Tractors `< 2` (`3.5 %/s`, `0.10 Steel/s`) | `CombatAndDestructionSystem.cs:216-243` |
| Shelter Warmth | `+22 °C` warmth (`>= -1 °C` floor) when fueled | `CitizenRoutineSystem.cs:374-382` |
| Collision Half-Extents | `halfW = 2.15 m`, `halfD = 2.15 m` | `SpatialCollisionSystem.cs:49-52` |

## 3D Build & Option A 5-View Projection Metrics

- **Builder Script:** [`tools/assets/studio/hero_bld_dual_factory.py`](../../../tools/assets/studio/hero_bld_dual_factory.py)
- **Live Mesh:** `src/game/assets/meshes/bld_dual_factory.glb` (`2,441,456` bytes / `2,384.2 KB` / `2.33 MB`, `12,008` tris)
- **Material & Attributes:** `StudioHero_bld_dual_factory_optA` · `POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, TANGENT, COLOR_0`
- **Bounds (Godot Y-up, m):** `min=(-1.732, 0.000, -2.040)` · `max=(1.732, 2.860, 2.080)` · `size=(3.464, 2.860, 4.120)` (strictly grounded at `Y=0.000`, inside `±2.15 m` collision bounds; twin stack crown `2.860 m` matches legacy `2.862 m` and `SimBridgeNode.cs (render/mount helpers)` `baseY=2.75f`; dual rear furnace fuel manifolds at `X_mating=±1.720 m`, `Y=0.880 m`, `Z=-1.600 m`, `12 mm` proud hex bolts)
- **UV Packing & Guide Bake:** `uv_utilization=70.0%` (`span=0.939`) · `2048×2048` UV pos/nrm `valid_pct=82.4%` + `protected_boxes` isolating both rear furnace fuel manifolds and tie-flue bridges
- **5-View Silhouette IoU & Luminance Match:**
  - `front`: `iou=0.9165`, `gain=[1.000, 1.000, 1.000]`, `covered=136,946`
  - `right`: `iou=0.9859`, `gain=[0.884, 0.820, 0.820]`, `covered=138,299`
  - `back`: `iou=0.9130`, `gain=[1.220, 1.220, 1.220]`, `covered=124,539`
  - `left`: `iou=0.9852`, `gain=[0.884, 0.820, 0.820]`, `covered=139,967`
  - `top`: `iou=0.9648`, `gain=[1.057, 0.913, 0.820]`, `covered=275,566`
- **Projection, ORM, Parity & Emissive Calibration:**
  - `coverage_pct=18.92%` (`hall_core` interior/underside faces stay on clean neutral v2 fallback `[0.850, 0.850, 0.850]`; zero visible exterior fallback seams)
  - `lid_orm_median=[0.000, 0.930, 0.0029]` (dead-matte twin roof slopes, skylights, valley snow trough, rear annex roofs & plinth drifts)
  - Slate-blue iron header parity: `man_hdr` `0.354` (`sRGB=[0.337, 0.357, 0.380]`) / `man_post` `0.352` (framed with horizontal steel belt + 4 corner angle irons, matching weathered `anx_drB` `0.319` and riveted `ch_ped` `0.506`)
  - Smokestack white-leak cleanup: `white_leak_luma=0.36, white_leak_v2_max=0.16` reduced bright stack texels from `90 px → 28 px` out of `82,585` (`0 px` vertical shaft leak; remaining `28 px` are upward-facing collar-ledge frost at `z=1.705..1.77 m`, `nrm_z=+0.887`)
  - `emit_lit_px=3,601` · `emit_max_rgb=[0.788, 0.396, 0.082]` · `p95=[0.776, 0.392, 0.078]` · `mean=[0.714, 0.359, 0.073]` (molten tungsten-amber left ajar door crack & right open forge hearth; dark steel shelving & roof trusses remain unlit via albedo-modulated emission)
- **Legacy Cleanup:** Pruned 6 orphaned files (`bld_dual_factory_texture_diffuse.png{,.import}`, `bld_dual_factory_texture_normal.png{,.import}`, `bld_dual_factory_texture_metallic-texture_roughness.png{,.import}`) + cleared UID/import cache with zero missing-resource errors.
- **Verification:**
  - `ASSET_TURNTABLE_OK` on `04_real_render_3d.png` (`yaw=0°`) and scratch `verify_neg_x.png` (`yaw=180°` `-X` flank check)
  - `ASSET_CONNECTED_OK count=15` on `05_connected_3d.png`
  - `M4_GODOT_VERIFY_OK`: `glbs=49 total_tris=464905 channels=COLOR+UV+UV2`, `archetypes=42 pipes=125 dish_rot=ok sim_time=0.350`, `avg_ms=0.278 tick=57` *(historical pre-Wave 2A snapshot; current runtime gate: `glbs=47`)*

## Visual Audit (`04_real_render_3d.png` & `yaw=180°` vs. Concepts)

- **Hall Silhouette & Details:** Two-tier stepped brutalist plinth, wide 3-riser front loading steps, twin parallel M-roof gable hall with beveled parapet copings, twin frosted slate-blue skylight monitors with dark iron mullions, central valley exhaust vents and pipe stubs, 6 battered counterfort buttresses and 5 recessed dark wired-glass tall windows per flank, front steel junction cabinets seated cleanly beneath the first window sills, twin cantilevered rusted I-beam gantry crane booms with diagonal tension braces, trolleys, and chunky pulley hook blocks (zero white edge halos), ajar left cross-braced blast doors, wide-open right vehicle bay revealing interior steel shelves and live forge hearth, twin rear stepped furnace annexes with riveted double service doors, central connecting steam pipe, square riveted chimney pedestals, and twin tall tapered banded hollow smokestacks (`0 px` vertical shaft leak) with soot-black bores all match `01_concept_alone.jpg` and `03_turnaround_angles.jpg` cleanly across all 360° angles with zero Z-fighting, zero halos, and zero plastic sheen.
- **Dual Rear Furnace Fuel Manifolds:** Symmetrical riveted slate-blue iron intake headers (`X_mating=±1.720 m`, `Y=0.880 m`, `Z=-1.600 m`) tie cleanly into both chimney pedestals via horizontal flue bridges, framed by steel belts and 4 vertical corner angle irons with lower louvered inspection plates, grounded compact saddle piers seated flush on `plinth_inner`, twin angled gussets, universal 12-bolt circular collars, pitch soot-black hollow bores, top crimson spoked shutoff handwheels, and directional brass pressure gauges with dark needles (`+X` facing front 3/4 HERO, `-X` facing rear `yaw=180°`).
- **Note (Non-Visual UI Label Drift):** `strings.csv:40` displays `"Dual Fac (55)"` while `BuildingCatalog.cs:182` charges `50 Steel`.
- **Paid API / fal.ai Spend:** `$0.00`

## Connected 3D Assembly — Dual Through-Line Furnace Feed & Twin-Vehicle Yard

Rendered live in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_connected.gd`](../../../tools/assets/render_asset_connected.gd) → [`05_connected_3d.png`](./05_connected_3d.png):

- **`-X` Boiler Supply Line (`Y=0.880 m`, `Z=-1.600 m`, `X_mating=-1.720 m`):** `#6 bld_heated_pipe` (`-2.654`) → `#7 bld_valve` (`-4.522`) → `#5 bld_pipe` (`-6.390`) → `#1 bld_boiler` (`-9.124`), zero-gap bolted flange welds.
- **`+X` Reserve Tank Continuation Line (`Y=0.880 m`, `Z=-1.600 m`, `X_mating=+1.720 m`):** `#6 bld_heated_pipe` (`+2.654`) → `#5 bld_pipe` (`+4.522`) → `#8 bld_reserve_tank` (`+7.516`), zero-gap bolted flange welds.
- **Twin-Mode Production Yard (`ASSET_CONNECTED_OK count=15`):** Staged with both Dual Factory vehicle outputs — `veh_rubble_tractor` (`[-2.450, 0, 3.850]`, Civilian mode) and `veh_halftrack` (`[2.400, 0, 4.050]`, Military mode) — plus `cit_engineer`, 2 `cit_worker` units, `cit_driver`, and `cit_soldier`.
