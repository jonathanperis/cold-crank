# Asset #2 / 49 — Expedition Core (`bld_expedition_core`)

| Field | Value |
| :--- | :--- |
| **Name** | Expedition Core |
| **Asset ID** | `bld_expedition_core` (`VisualKind.BuildingExpeditionCore = 20`) |
| **Category / Tier** | Building · Tier 0 / Starting HQ — Thermal, Housing & Command |
| **Review Status** | **Approved** (Option A 5-View Final Polish — Green-lit 2026-12-22) |
| **Source Mesh** | [`src/game/assets/meshes/bld_expedition_core.glb`](../../../src/game/assets/meshes/bld_expedition_core.glb) (`17,982 tris`, `6,059.7 KB` / `5.92 MB` / `6,205,172 bytes`, `StudioHero_bld_expedition_core_optA`, 2K projected Albedo JPEG + 1K Tangent Normal + 1K matte-calibrated ORM + 1K Emission) |
| **Projection Alignment** | `front` IoU **`0.9899`** (gain `[1.000, 1.000, 1.000]`) · `right` IoU **`0.9909`** (`[0.878, 0.877, 0.893]`) · `back` IoU **`0.9899`** (`[1.220, 1.220, 1.220]`) · `left` IoU **`0.9912`** (`[0.832, 0.831, 0.877]`) · `top` IoU **`0.9961`** (`[0.820, 0.820, 0.820]`) (`30.9%` valid atlas surface, `cos³` / `ndot > 0.10`; fallback tone-matched `[1.300, 1.300, 1.300]`) |
| **Vertex Attributes** | `POSITION`, `NORMAL`, `TEXCOORD_0` (`UVMap`), `TEXCOORD_1` (`UVMap2` AO/wear), `TANGENT` (MikkTSpace), `COLOR_0` (`Col`) |
| **Mesh Bounds** | `pos=(-1.956, 0.000, -2.193)` · `size=(3.912 × 3.020 × 4.283 m)` (strictly grounded at `Y = 0.000`) |
| **Pipeline Scripts** | [`hero_bake_kit.py`](../../../tools/assets/studio/hero_bake_kit.py) · [`hero_bld_expedition_core.py`](../../../tools/assets/studio/hero_bld_expedition_core.py) · [`export_asset_bench.py`](../../../tools/assets/studio/export_asset_bench.py) · [`bake_asset_proj_guides.py`](../../../tools/assets/studio/bake_asset_proj_guides.py) · [`project_multiview_asset.py`](../../../tools/assets/studio/project_multiview_asset.py) (`$0.00` fal.ai spend) |
| **Anti-Aliasing** | Isolated turntable: `1920×1080` (`960×540`/panel), `4× MSAA + FXAA + 16× Aniso + debanding` |
| **Master World Style Ref** | [`docs/concepts/01-metropolis-blizzard.jpg`](../../concepts/01-metropolis-blizzard.jpg) |

---

## 4 Canonical Images

| # | Slot | File | Description |
| :--- | :--- | :--- | :--- |
| 1 | Concept Art Alone | [`01_concept_alone.jpg`](./01_concept_alone.jpg) | Standalone isolated 3/4 isometric hero painting of the octagonal concrete command bastion on an arctic studio backdrop |
| 2 | Concept Art Integrated | [`02_concept_integrated.jpg`](./02_concept_integrated.jpg) | In-world central plaza placement with overhead diesel pipelines, brutalist housing, plowed road, Snowplow, and citizens |
| 3 | Definition in Different Angles | [`03_turnaround_angles.jpg`](./03_turnaround_angles.jpg) | Front / Side / Back / 3/4 Isometric Hero turnaround sheet (canonical copy of [`docs/concepts/assets/bld_expedition_core_turnaround.jpg`](../../concepts/assets/bld_expedition_core_turnaround.jpg)) |
| 4 | Real Current 3D Render | [`04_real_render_3d.png`](./04_real_render_3d.png) | Option A 5-View Nano Banana 3 Projected `bld_expedition_core.glb` rendered isolated at `1920×1080` (`4× MSAA + FXAA + 16× Aniso`) in Godot 4.7.2 Metal 4.0 |

---

## 1. Name

**Expedition Core** (`bld_expedition_core`) — an octagonal poured-concrete command bunker bastion ringed by eight massive sloped corner buttresses, a recessed double-leaf blast-door porch, a panoramic armored visor cupola, chamfered roof turret with comms antennas, and twin rear generator housings feeding tall open-rim riveted smokestacks.

## 2. Why It Exists

- **Starting anchor & colony lifeline:** Every expedition drops centered on the Core at `(16, -16)` before any District Boilers or Refineries are constructed.
- **Initial shelter & thermal sanctuary:** Houses the starting `16` citizens and emits enough baseline heat (`+28°C` / `+42°C`) to prevent immediate opening-minute hypothermia.
- **Central pipeline hub:** Connects directly to the city's diesel network (`Critical` priority, `60 L` internal buffer) with enough autonomy (`~458 s` starting / `500 s` full) to recover from early supply hiccups without instant fail states.
- **Visual landmark:** Its unmistakable octagonal silhouette, warm glowing command visor band, and illuminated blast-door threshold anchor the player's camera orientation during whiteouts.

## 3. What It Does (Exact Simulation & Engineering Specs)

| Spec | Value | Source |
| :--- | :--- | :--- |
| Steel Cost | `0` (starting HQ) | `BuildingCatalog.cs` |
| Shift Schedule | `2×12h` (passive / `0` required crew) | `BuildingCatalog.cs` |
| Diesel Burn Rate | `0.12 L/s` | `BuildingCatalog.cs` |
| Local Tank Capacity | `60 L` (`55 L` initial → `458 s` opening autonomy / `500 s` full) | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Housing Capacity | `16` citizens | `BuildingCatalog.cs` |
| Thermal Output / Radius | M1: `+28°C`, `7 tiles` · M2+: `+42°C`, `9 tiles` | `BuildingCatalog.cs` / `SimulationWorld.cs` |
| Default Logistics Priority | `Critical` | `BuildingCatalog.cs` |
| Pipeline Node | `Yes` | `BuildingCatalog.cs` |
| Grid Footprint / Collision | `8×8` square lot · `2.15 × 2.15 m` half-extents (`4.30 × 4.30 m` solid) | `SpatialCollisionSystem.cs` |
| Localization Key | `SIM_BLD_EXPEDITION_CORE` | `SimBridgeNode.cs` |

---

## 4. Pipeline & Verification Metrics

| Pipeline | Spend | Mesh / Size | Verdict |
| :--- | :--- | :--- | :--- |
| **Cycles v2 Base** (Blender 5.3 + procedural + 2K Nano Banana maps) | `$0.00` | `17,982 tris` · `6.64 MB` | Clean octagonal bastion, `58.9%` UV utilization (`91.5%` valid baked UV texels), grounded at `Y = 0.000`, asymmetric burnt-tungsten `VisorUV` (`visor_lit` `0.92` / `visor_dim` `0.24`), 4 oval roof snow pads removed (`-992 tris`). |
| **Option A — 5-View Final Polish + Matte Roof ORM** | **`$0.00`** | `17,982 tris` · **`5.92 MB`** · **`30.9%`** proj. | **Installed final candidate:** `0.9899–0.9961` 5-view IoU (`top` exact 0-px bbox match), wispy wind-blown roof snow drifts, rear-right turret louver echo removed, matte upward roof ORM (`lid_orm_median = [0.1255, 0.92, 0.0075]` + `0.90×` lid darkening), `v2` fallback gain `[1.300, 1.300, 1.300]`, 16 legacy textures/imports pruned, stale Godot UID cache cleared (**zero** reimport errors). Passes **`M4_GODOT_VERIFY_OK`** (`glbs=49`, `total_tris=218688`, `avg_ms=0.286`). |

**Final verification status (`04_real_render_3d.png`):**
- Asymmetric burnt-tungsten `VisorUV` command glazing reads cold dark reflective slate under the brow with muted warm pockets on `FRONT` and `FR` (`visor_dim` on `FL`), matching `01_concept_alone.jpg`.
- Rear-right upper turret slope is clean weathered slate concrete with zero mirrored louver echo (`SIDE` and `3/4 HERO`).
- Chamfered turret and upper octagonal concrete deck feature natural wispy wind-blown snow drifts tucked into seams and ledges (zero oval snow blisters).
- Clean Godot headless reimport after clearing `src/game/.godot/uid_cache.bin` produced **zero** `Unrecognized UID` / `Can't find file` errors; only the 5 active `bld_expedition_core` assets and 5 `.import` files remain.
- **Approved (2026-12-22):** Ready to proceed to Asset #3 (`bld_oil_well`).
