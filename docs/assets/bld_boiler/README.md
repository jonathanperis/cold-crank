# Asset #1 / 49 — District Diesel Boiler (`bld_boiler`)

| Field | Value |
| :--- | :--- |
| **Name** | District Diesel Boiler |
| **Asset ID** | `bld_boiler` (`VisualKind.BuildingBoiler = 1`) |
| **Category / Tier** | Building · Tier 1 — Thermal / Fuel |
| **Review Status** | **Approved** (Option A 5-View Final Polish — Green-lit 2026-12-22) |
| **Source Mesh** | [`src/game/assets/meshes/bld_boiler.glb`](../../../src/game/assets/meshes/bld_boiler.glb) (`25,055 tris`, `6,790.0 KB` / `6.63 MB` / `6,952,960 bytes`, `StudioHero_bld_boiler_optA`, 2K projected Albedo JPEG + 1K Tangent Normal + 1K matte-calibrated ORM + 1K Emission) |
| **Projection Alignment** | `front` IoU **`0.9433`** (gain `[1.000, 1.000, 1.000]`) · `right` IoU **`0.9899`** (`[0.820, 0.820, 0.820]`) · `back` IoU **`0.9502`** (`[0.940, 0.920, 0.920]`) · `left` IoU **`0.9881`** (`[0.820, 0.820, 0.820]`) · `top` IoU **`0.9964`** (`[1.089, 1.022, 1.044]`) (`29.6%` valid atlas surface blended from 5 ortho plates, `cos³` / `ndot > 0.10`; fallback tone-matched `[1.245, 1.176, 1.105]`) |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `pos=(-1.776, 0.000, -1.958)` · `size=(3.552 × 3.025 × 4.030 m)` (strictly grounded at `Y = 0.000`) |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_boiler.py`](../../../tools/assets/studio/hero_bld_boiler.py) · [`export_boiler_bench.py`](../../../tools/assets/studio/export_boiler_bench.py) · [`bake_boiler_proj_guides.py`](../../../tools/assets/studio/bake_boiler_proj_guides.py) · [`project_multiview_boiler.py`](../../../tools/assets/studio/project_multiview_boiler.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting on a snow-dusted concrete plinth against an overcast arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world RTS courtyard placement with overhead flanged diesel pipelines, frosted-glass Greenhouse, brutalist housing, plowed road, and workers |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_boiler_turnaround.jpg`](../../concepts/assets/bld_boiler_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Multi-View Projected `bld_boiler.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 via [`tools/assets/render_asset_turntable.gd`](../../../tools/assets/render_asset_turntable.gd) |

---

## 1. Name

**District Diesel Boiler** (`bld_boiler`) — a brutalist riveted-steel horizontal cylindrical furnace anchored by four 2-tier stepped poured-concrete corner buttresses and twin tall rear smokestacks.

## 2. Why It Exists

- **Enforces the Diesel-Only Universe invariant:** *Cold Crank* has no separate electrical grid. Every unit of survival heat comes physically from burning Diesel transported through steel pipelines and valves.
- **Anchors district layout & spatial readability:** Players organize each `8×8` neighborhood around a Boiler's thermal umbrella so Housing stays habitable, Greenhouses avoid crop-freeze countdowns, and Hospitals can treat hypothermia.
- **Drives core RTS tensions:** 24/7 staffing (`2×12h`, `2 Workers`/shift), `LogisticsPriority.Critical`, `45 L` internal tank (`100 s` isolated buffer at `0.45 L/s`), `LocalAlarm` `vitalJob` exemption, and Raider AI priority target (brief chemical fire + heavy rubble on destruction).
- **Diegetic World Landmark:** Molten amber firebox grate glow (`#F29F3D`) and twin exhaust plumes let players read healthy vs. starved/gelified districts even in deep night whiteouts.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `30` | `BuildingCatalog.cs` |
| Shift Schedule | `2×12h` (`2 Workers` per shift) | `BuildingCatalog.cs` |
| Diesel Burn Rate | `0.45 L/s` | `BuildingCatalog.cs` |
| Local Tank Capacity | `45 L` (`100 s` isolated autonomy; starts at `40 L`) | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Default Logistics Priority | `Critical` | `BuildingCatalog.cs` |
| Pipeline Node | `Yes` | `BuildingCatalog.cs` |
| Thermal Output / Radius | M1: `+52°C`, `21 tiles` · M2+: `+68°C`, `24 tiles` | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Low-Reserve Alert | Triggers below `40 s` remaining or `StarvedOfFuel` | `PipelineFluidSystem.cs` |
| Grid Footprint / Collision | `8×8` square lot · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | `SpatialCollisionSystem.cs` |
| Ruin Profile | Brief fire + heavy cover rubble if destroyed | `docs/05-building-tree.md` |

## 4. Pipeline Benchmark (Cycles v2 vs. Option A vs. Option B)

| Pipeline | Spend | Mesh / Size | Verdict |
| :--- | :--- | :--- | :--- |
| **Cycles v2** (Blender 5.3 + procedural + 2K Nano Banana maps) | `$0.00` | `25,055 tris` · `7.69 MB` | Razor-sharp hard-surface baseline, clean UV/normals/ORM/emit, but slightly uniform/procedural surface patina vs. `01_concept_alone.jpg`. |
| **Option A — 4-View** (horizontal ortho projection onto v2 mesh) | `$0.00` | `25,055 tris` · `6.78 MB` · `22.0%` proj. | Exact geometry + gouache patina, but flat roof lid fell back to cooler v2 albedo and `right`/`left` buttresses ran slightly lighter than `front`. |
| **Option A — 5-View + Final Polish** (`+ top` ortho, tone-matched fallback, matte lid ORM, cavity mask, framing) | **`$0.00`** | `25,055 tris` · **`6.63 MB`** · **`29.6%`** proj. | **Installed final candidate:** `top` IoU **`0.9964`** (`439,183` texels), matte upward-facing ORM (`lid_orm_median = [0.0, 0.91, 0.04]` + `0.80×` lid midtone darkening), `v2` fallback gain `[1.245, 1.176, 1.105]`, `front_bulkhead` firebox orange bleed eliminated (`0.7451 → 0.2118` native v2 dark rust, `p50=0.0549`), `3/4 HERO` turntable framing fixed (`dist_mult=3.42`, `target.y -= 0.065·r`), and 8 unused legacy texture/import files pruned (`src/game/assets/meshes/bld_boiler_{bld_boiler_albedo.jpg,diffuse.jpg,normal.png,orm.png}` + `.import`). Passes `M4_GODOT_VERIFY_OK` (`glbs=49`, `total_tris=205906`, `avg_ms=0.274`). |
| **Option B** (`fal.ai` `meshy/v7/retexture`) | Skipped (`$0.00`) | — | `FAL_KEY` secret card timed out; ready to benchmark (`~$0.30` single call) if requested before green light. |

**Final verification status (`04_real_render_3d.png`):**
- Clerestory roof lid reads dark weathered matte gunmetal-charcoal with warm rust streaking — cool directional glare eliminated.
- `3/4 HERO` framing shows full ground-margin clearance beneath the front-right concrete buttress tip and clean headroom above both smokestack caps.
- `front_bulkhead` behind the firebox is clean of orange grate-bar bleed (`0.2118` max `R−B` from native v2 dark rust only; `p50 = 0.0549`).
- Mesh folder contains only the 5 active `bld_boiler` assets and their `.import` files (`bld_boiler.glb`, `bld_boiler_optA_albedo.jpg`, `bld_boiler_bld_boiler_normal.png`, `bld_boiler_bld_boiler_orm.png`, `bld_boiler_bld_boiler_emit.png`).
- **Approved (2026-12-22):** Ready to proceed to Asset #2 (`bld_expedition_core`).
