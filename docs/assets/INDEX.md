# Cold Crank — Asset Review Dossier & Master Index

Every asset in *Cold Crank* (`49` `.glb` meshes total) is reviewed **one by one** and archived here with **4 canonical images** plus design/simulation documentation before any rework or sign-off proceeds.

**Master World Style Reference:** [`docs/concepts/01-metropolis-blizzard.jpg`](../concepts/01-metropolis-blizzard.jpg)  
**Legacy Reference Turnarounds (untouched — validated by headless checks):** [`docs/concepts/assets/`](../concepts/assets/)  
**Turntable Renderer:** [`tools/assets/render_asset_turntable.gd`](../../tools/assets/render_asset_turntable.gd)

## Standard Per-Asset Folder Layout

Each asset directory `docs/assets/<asset_id>/` contains:

| File | Role |
| :--- | :--- |
| `01_concept_alone.jpg` | Standalone isolated hero concept art |
| `02_concept_integrated.jpg` | Concept art integrated into the live *Cold Crank* world |
| `03_turnaround_angles.jpg` | All-angles orthographic/isometric reference sheet (copy of `docs/concepts/assets/<asset_id>_turnaround.jpg`) |
| `04_real_render_3d.png` | Current live `.glb` rendered in Godot 4.7.2 Metal 4.0 across matching angles |
| `README.md` | Name, Why It Exists, What It Does, exact simulation specs, honest visual audit, review status |

---

## Review Queue (49 Assets)

### Core & Tier 1 Buildings (13)

| # | Asset ID | Display Name | Status | Dossier | Turnaround Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `bld_boiler` | District Diesel Boiler | **Approved** | [`README.md`](./bld_boiler/README.md) · [`01`](./bld_boiler/01_concept_alone.jpg) · [`02`](./bld_boiler/02_concept_integrated.jpg) · [`03`](./bld_boiler/03_turnaround_angles.jpg) · [`04`](./bld_boiler/04_real_render_3d.png) | [`bld_boiler_turnaround.jpg`](../concepts/assets/bld_boiler_turnaround.jpg) |
| 2 | `bld_expedition_core` | Expedition Core | **Approved** | [`README.md`](./bld_expedition_core/README.md) · [`01`](./bld_expedition_core/01_concept_alone.jpg) · [`02`](./bld_expedition_core/02_concept_integrated.jpg) · [`03`](./bld_expedition_core/03_turnaround_angles.jpg) · [`04`](./bld_expedition_core/04_real_render_3d.png) | [`bld_expedition_core_turnaround.jpg`](../concepts/assets/bld_expedition_core_turnaround.jpg) |
| 3 | `bld_oil_well` | Oil Well | **Approved** | [`README.md`](./bld_oil_well/README.md) · [`01`](./bld_oil_well/01_concept_alone.jpg) · [`02`](./bld_oil_well/02_concept_integrated.jpg) · [`03`](./bld_oil_well/03_turnaround_angles.jpg) · [`04`](./bld_oil_well/04_real_render_3d.png) | [`bld_oil_well_turnaround.jpg`](../concepts/assets/bld_oil_well_turnaround.jpg) |
| 4 | `bld_refinery` | Diesel Refinery | **Approved** | [`README.md`](./bld_refinery/README.md) · [`01`](./bld_refinery/01_concept_alone.jpg) · [`02`](./bld_refinery/02_concept_integrated.jpg) · [`03`](./bld_refinery/03_turnaround_angles.jpg) · [`04`](./bld_refinery/04_real_render_3d.png) | [`bld_refinery_turnaround.jpg`](../concepts/assets/bld_refinery_turnaround.jpg) |
| 5 | `bld_pipe` | Unheated Diesel Pipe | **Approved** | [`README.md`](./bld_pipe/README.md) · [`01`](./bld_pipe/01_concept_alone.jpg) · [`02`](./bld_pipe/02_concept_integrated.jpg) · [`03`](./bld_pipe/03_turnaround_angles.jpg) · [`04`](./bld_pipe/04_real_render_3d.png) | [`bld_pipe_turnaround.jpg`](../concepts/assets/bld_pipe_turnaround.jpg) |
| 6 | `bld_heated_pipe` | Heated Diesel Pipe | **Approved** | [`README.md`](./bld_heated_pipe/README.md) · [`01`](./bld_heated_pipe/01_concept_alone.jpg) · [`02`](./bld_heated_pipe/02_concept_integrated.jpg) · [`03`](./bld_heated_pipe/03_turnaround_angles.jpg) · [`04`](./bld_heated_pipe/04_real_render_3d.png) | [`bld_heated_pipe_turnaround.jpg`](../concepts/assets/bld_heated_pipe_turnaround.jpg) |
| 7 | `bld_valve` | Pipeline Valve | **Approved** | [`README.md`](./bld_valve/README.md) · [`01`](./bld_valve/01_concept_alone.jpg) · [`02`](./bld_valve/02_concept_integrated.jpg) · [`03`](./bld_valve/03_turnaround_angles.jpg) · [`04`](./bld_valve/04_real_render_3d.png) | [`bld_valve_turnaround.jpg`](../concepts/assets/bld_valve_turnaround.jpg) |
| 8 | `bld_reserve_tank` | Fuel Reserve Tank | **Approved** | [`README.md`](./bld_reserve_tank/README.md) · [`01`](./bld_reserve_tank/01_concept_alone.jpg) · [`02`](./bld_reserve_tank/02_concept_integrated.jpg) · [`03`](./bld_reserve_tank/03_turnaround_angles.jpg) · [`04`](./bld_reserve_tank/04_real_render_3d.png) | [`bld_reserve_tank_turnaround.jpg`](../concepts/assets/bld_reserve_tank_turnaround.jpg) |
| 9 | `bld_housing` | Brutalist Housing Block | **Approved** | [`README.md`](./bld_housing/README.md) · [`01`](./bld_housing/01_concept_alone.jpg) · [`02`](./bld_housing/02_concept_integrated.jpg) · [`03`](./bld_housing/03_turnaround_angles.jpg) · [`04`](./bld_housing/04_real_render_3d.png) | [`bld_housing_turnaround.jpg`](../concepts/assets/bld_housing_turnaround.jpg) |
| 10 | `bld_greenhouse` | Frosted Greenhouse | **Approved** | [`README.md`](./bld_greenhouse/README.md) · [`01`](./bld_greenhouse/01_concept_alone.jpg) · [`02`](./bld_greenhouse/02_concept_integrated.jpg) · [`03`](./bld_greenhouse/03_turnaround_angles.jpg) · [`04`](./bld_greenhouse/04_real_render_3d.png) · [`05`](./bld_greenhouse/05_connected_3d.png) | [`bld_greenhouse_turnaround.jpg`](../concepts/assets/bld_greenhouse_turnaround.jpg) |
| 11 | `bld_canteen` | District Canteen | **Approved** | [`README.md`](./bld_canteen/README.md) · [`01`](./bld_canteen/01_concept_alone.jpg) · [`02`](./bld_canteen/02_concept_integrated.jpg) · [`03`](./bld_canteen/03_turnaround_angles.jpg) · [`04`](./bld_canteen/04_real_render_3d.png) · [`05`](./bld_canteen/05_connected_3d.png) | [`bld_canteen_turnaround.jpg`](../concepts/assets/bld_canteen_turnaround.jpg) |
| 12 | `bld_steel_foundry` | Steel Foundry | **Approved** | [`README.md`](./bld_steel_foundry/README.md) · [`01`](./bld_steel_foundry/01_concept_alone.jpg) · [`02`](./bld_steel_foundry/02_concept_integrated.jpg) · [`03`](./bld_steel_foundry/03_turnaround_angles.jpg) · [`04`](./bld_steel_foundry/04_real_render_3d.png) · [`05`](./bld_steel_foundry/05_connected_3d.png) | [`bld_steel_foundry_turnaround.jpg`](../concepts/assets/bld_steel_foundry_turnaround.jpg) |
| 13 | `bld_snowplow_garage` | Snowplow Garage | **Approved** | [`README.md`](./bld_snowplow_garage/README.md) · [`01`](./bld_snowplow_garage/01_concept_alone.jpg) · [`02`](./bld_snowplow_garage/02_concept_integrated.jpg) · [`03`](./bld_snowplow_garage/03_turnaround_angles.jpg) · [`04`](./bld_snowplow_garage/04_real_render_3d.png) · [`05`](./bld_snowplow_garage/05_connected_3d.png) | [`bld_snowplow_garage_turnaround.jpg`](../concepts/assets/bld_snowplow_garage_turnaround.jpg) |

### Tier 2, Support, Rail & State Buildings (9)

| # | Asset ID | Display Name | Status | Dossier | Turnaround Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 14 | `bld_chemical_plant` | Chemical Plant | **Approved** | [`README.md`](./bld_chemical_plant/README.md) · [`01`](./bld_chemical_plant/01_concept_alone.jpg) · [`02`](./bld_chemical_plant/02_concept_integrated.jpg) · [`03`](./bld_chemical_plant/03_turnaround_angles.jpg) · [`04`](./bld_chemical_plant/04_real_render_3d.png) · [`05`](./bld_chemical_plant/05_connected_3d.png) | [`bld_chemical_plant_turnaround.jpg`](../concepts/assets/bld_chemical_plant_turnaround.jpg) |
| 15 | `bld_additive_refinery` | Additive Refinery | **Approved** | [`README.md`](./bld_additive_refinery/README.md) · [`01`](./bld_additive_refinery/01_concept_alone.jpg) · [`02`](./bld_additive_refinery/02_concept_integrated.jpg) · [`03`](./bld_additive_refinery/03_turnaround_angles.jpg) · [`04`](./bld_additive_refinery/04_real_render_3d.png) · [`05`](./bld_additive_refinery/05_connected_3d.png) | [`bld_additive_refinery_turnaround.jpg`](../concepts/assets/bld_additive_refinery_turnaround.jpg) |
| 16 | `bld_hospital` | District Hospital | **Approved** | [`README.md`](./bld_hospital/README.md) · [`01`](./bld_hospital/01_concept_alone.jpg) · [`02`](./bld_hospital/02_concept_integrated.jpg) · [`03`](./bld_hospital/03_turnaround_angles.jpg) · [`04`](./bld_hospital/04_real_render_3d.png) · [`05`](./bld_hospital/05_connected_3d.png) | [`bld_hospital_turnaround.jpg`](../concepts/assets/bld_hospital_turnaround.jpg) |
| 17 | `bld_radar` | Radar Tower | **Approved** | [`README.md`](./bld_radar/README.md) · [`01`](./bld_radar/01_concept_alone.jpg) · [`02`](./bld_radar/02_concept_integrated.jpg) · [`03`](./bld_radar/03_turnaround_angles.jpg) · [`04`](./bld_radar/04_real_render_3d.png) · [`05`](./bld_radar/05_connected_3d.png) | [`bld_radar_turnaround.jpg`](../concepts/assets/bld_radar_turnaround.jpg) |
| 18 | `bld_tech_school` | Technical School | **Approved** | [`README.md`](./bld_tech_school/README.md) · [`01`](./bld_tech_school/01_concept_alone.jpg) · [`02`](./bld_tech_school/02_concept_integrated.jpg) · [`03`](./bld_tech_school/03_turnaround_angles.jpg) · [`04`](./bld_tech_school/04_real_render_3d.png) · [`05`](./bld_tech_school/05_connected_3d.png) | [`bld_tech_school_turnaround.jpg`](../concepts/assets/bld_tech_school_turnaround.jpg) |
| 19 | `bld_driving_center` | Driving Center | **Approved** | [`README.md`](./bld_driving_center/README.md) · [`01`](./bld_driving_center/01_concept_alone.jpg) · [`02`](./bld_driving_center/02_concept_integrated.jpg) · [`03`](./bld_driving_center/03_turnaround_angles.jpg) · [`04`](./bld_driving_center/04_real_render_3d.png) · [`05`](./bld_driving_center/05_connected_3d.png) | [`bld_driving_center_turnaround.jpg`](../concepts/assets/bld_driving_center_turnaround.jpg) |
| 20 | `bld_train_station` | Train Station | **Approved** | [`README.md`](./bld_train_station/README.md) · [`01`](./bld_train_station/01_concept_alone.jpg) · [`02`](./bld_train_station/02_concept_integrated.jpg) · [`03`](./bld_train_station/03_turnaround_angles.jpg) · [`04`](./bld_train_station/04_real_render_3d.png) · [`05`](./bld_train_station/05_connected_3d.png) | [`bld_train_station_turnaround.jpg`](../concepts/assets/bld_train_station_turnaround.jpg) |
| 21 | `bld_rail_track` | Rail Track Segment | **Approved** | [`README.md`](./bld_rail_track/README.md) · [`01`](./bld_rail_track/01_concept_alone.jpg) · [`02`](./bld_rail_track/02_concept_integrated.jpg) · [`03`](./bld_rail_track/03_turnaround_angles.jpg) · [`04`](./bld_rail_track/04_real_render_3d.png) · [`05`](./bld_rail_track/05_connected_3d.png) | [`bld_rail_track_turnaround.jpg`](../concepts/assets/bld_rail_track_turnaround.jpg) |
| 22 | `bld_ruined` | Ruined Building | **Approved** | [`README.md`](./bld_ruined/README.md) · [`01`](./bld_ruined/01_concept_alone.jpg) · [`02`](./bld_ruined/02_concept_integrated.jpg) · [`03`](./bld_ruined/03_turnaround_angles.jpg) · [`04`](./bld_ruined/04_real_render_3d.png) · [`05`](./bld_ruined/05_connected_3d.png) | [`bld_ruined_turnaround.jpg`](../concepts/assets/bld_ruined_turnaround.jpg) |

### Military & Defense Buildings (6)

| # | Asset ID | Display Name | Status | Dossier | Turnaround Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 23 | `bld_bunker` | Defensive Bunker | **Approved** | [`README.md`](./bld_bunker/README.md) · [`01`](./bld_bunker/01_concept_alone.jpg) · [`02`](./bld_bunker/02_concept_integrated.jpg) · [`03`](./bld_bunker/03_turnaround_angles.jpg) · [`04`](./bld_bunker/04_real_render_3d.png) · [`05`](./bld_bunker/05_connected_3d.png) | [`bld_bunker_turnaround.jpg`](../concepts/assets/bld_bunker_turnaround.jpg) |
| 24 | `bld_barracks` | Barracks | **Approved** | [`README.md`](./bld_barracks/README.md) · [`01`](./bld_barracks/01_concept_alone.jpg) · [`02`](./bld_barracks/02_concept_integrated.jpg) · [`03`](./bld_barracks/03_turnaround_angles.jpg) · [`04`](./bld_barracks/04_real_render_3d.png) · [`05`](./bld_barracks/05_connected_3d.png) | [`bld_barracks_turnaround.jpg`](../concepts/assets/bld_barracks_turnaround.jpg) |
| 25 | `bld_militia_armory` | Militia Armory | **Approved** | [`README.md`](./bld_militia_armory/README.md) · [`01`](./bld_militia_armory/01_concept_alone.jpg) · [`02`](./bld_militia_armory/02_concept_integrated.jpg) · [`03`](./bld_militia_armory/03_turnaround_angles.jpg) · [`04`](./bld_militia_armory/04_real_render_3d.png) · [`05`](./bld_militia_armory/05_connected_3d.png) | [`bld_militia_armory_turnaround.jpg`](../concepts/assets/bld_militia_armory_turnaround.jpg) |
| 26 | `bld_ammo_factory` | Ammo Factory | **Approved** | [`README.md`](./bld_ammo_factory/README.md) · [`01`](./bld_ammo_factory/01_concept_alone.jpg) · [`02`](./bld_ammo_factory/02_concept_integrated.jpg) · [`03`](./bld_ammo_factory/03_turnaround_angles.jpg) · [`04`](./bld_ammo_factory/04_real_render_3d.png) · [`05`](./bld_ammo_factory/05_connected_3d.png) | [`bld_ammo_factory_turnaround.jpg`](../concepts/assets/bld_ammo_factory_turnaround.jpg) |
| 27 | `bld_dual_factory` | Dual Factory | **Approved** | [`README.md`](./bld_dual_factory/README.md) · [`01`](./bld_dual_factory/01_concept_alone.jpg) · [`02`](./bld_dual_factory/02_concept_integrated.jpg) · [`03`](./bld_dual_factory/03_turnaround_angles.jpg) · [`04`](./bld_dual_factory/04_real_render_3d.png) · [`05`](./bld_dual_factory/05_connected_3d.png) | [`bld_dual_factory_turnaround.jpg`](../concepts/assets/bld_dual_factory_turnaround.jpg) |
| 28 | `bld_rival_outpost` | Rival Outpost | **Approved** | [`README.md`](./bld_rival_outpost/README.md) · [`01`](./bld_rival_outpost/01_concept_alone.jpg) · [`02`](./bld_rival_outpost/02_concept_integrated.jpg) · [`03`](./bld_rival_outpost/03_turnaround_angles.jpg) · [`04`](./bld_rival_outpost/04_real_render_3d.png) · [`05`](./bld_rival_outpost/05_connected_3d.png) | [`bld_rival_outpost_turnaround.jpg`](../concepts/assets/bld_rival_outpost_turnaround.jpg) |

### Vehicles & Trains (9)

| # | Asset ID | Display Name | Status | Dossier | Turnaround Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 29 | `veh_snowplow` | Snowplow | **Approved** | [`README.md`](./veh_snowplow/README.md) · [`01`](./veh_snowplow/01_concept_alone.jpg) · [`02`](./veh_snowplow/02_concept_integrated.jpg) · [`03`](./veh_snowplow/03_turnaround_angles.jpg) · [`04`](./veh_snowplow/04_real_render_3d.png) · [`05`](./veh_snowplow/05_connected_3d.png) | [`veh_snowplow_turnaround.jpg`](../concepts/assets/veh_snowplow_turnaround.jpg) |
| 30 | `veh_halftrack` | Armored Halftrack | **Approved** | [`README.md`](./veh_halftrack/README.md) · [`01`](./veh_halftrack/01_concept_alone.jpg) · [`02`](./veh_halftrack/02_concept_integrated.jpg) · [`03`](./veh_halftrack/03_turnaround_angles.jpg) · [`04`](./veh_halftrack/04_real_render_3d.png) · [`05`](./veh_halftrack/05_connected_3d.png) | [`veh_halftrack_turnaround.jpg`](../concepts/assets/veh_halftrack_turnaround.jpg) |
| 31 | `veh_rubble_tractor` | Rubble Tractor | **Approved** | [`README.md`](./veh_rubble_tractor/README.md) · [`01`](./veh_rubble_tractor/01_concept_alone.jpg) · [`02`](./veh_rubble_tractor/02_concept_integrated.jpg) · [`03`](./veh_rubble_tractor/03_turnaround_angles.jpg) · [`04`](./veh_rubble_tractor/04_real_render_3d.png) · [`05`](./veh_rubble_tractor/05_connected_3d.png) | [`veh_rubble_tractor_turnaround.jpg`](../concepts/assets/veh_rubble_tractor_turnaround.jpg) |
| 32 | `veh_nomad_raider` | Nomad Raider | **Approved** | [`README.md`](./veh_nomad_raider/README.md) · [`01`](./veh_nomad_raider/01_concept_alone.jpg) · [`02`](./veh_nomad_raider/02_concept_integrated.jpg) · [`03`](./veh_nomad_raider/03_turnaround_angles.jpg) · [`04`](./veh_nomad_raider/04_real_render_3d.png) · [`05`](./veh_nomad_raider/05_connected_3d.png) | [`veh_nomad_raider_turnaround.jpg`](../concepts/assets/veh_nomad_raider_turnaround.jpg) |
| 33 | `veh_medium_tank` | Medium Tank | **Approved** | [`README.md`](./veh_medium_tank/README.md) · [`01`](./veh_medium_tank/01_concept_alone.jpg) · [`02`](./veh_medium_tank/02_concept_integrated.jpg) · [`03`](./veh_medium_tank/03_turnaround_angles.jpg) · [`04`](./veh_medium_tank/04_real_render_3d.png) · [`05`](./veh_medium_tank/05_connected_3d.png) | [`veh_medium_tank_turnaround.jpg`](../concepts/assets/veh_medium_tank_turnaround.jpg) |
| 34 | `veh_trench_tank` | Trench Tank | **Approved** | [`README.md`](./veh_trench_tank/README.md) · [`01`](./veh_trench_tank/01_concept_alone.jpg) · [`02`](./veh_trench_tank/02_concept_integrated.jpg) · [`03`](./veh_trench_tank/03_turnaround_angles.jpg) · [`04`](./veh_trench_tank/04_real_render_3d.png) · [`05`](./veh_trench_tank/05_connected_3d.png) | [`veh_trench_tank_turnaround.jpg`](../concepts/assets/veh_trench_tank_turnaround.jpg) |
| 35 | `veh_artillery` | Self-Propelled Artillery | **Approved** | [`README.md`](./veh_artillery/README.md) · [`01`](./veh_artillery/01_concept_alone.jpg) · [`02`](./veh_artillery/02_concept_integrated.jpg) · [`03`](./veh_artillery/03_turnaround_angles.jpg) · [`04`](./veh_artillery/04_real_render_3d.png) · [`05`](./veh_artillery/05_connected_3d.png) | [`veh_artillery_turnaround.jpg`](../concepts/assets/veh_artillery_turnaround.jpg) |
| 36 | `veh_armored_train` | Armored Train | **Approved** | [`README.md`](./veh_armored_train/README.md) · [`01`](./veh_armored_train/01_concept_alone.jpg) · [`02`](./veh_armored_train/02_concept_integrated.jpg) · [`03`](./veh_armored_train/03_turnaround_angles.jpg) · [`04`](./veh_armored_train/04_real_render_3d.png) · [`05`](./veh_armored_train/05_connected_3d.png) | [`veh_armored_train_turnaround.jpg`](../concepts/assets/veh_armored_train_turnaround.jpg) |
| 37 | `veh_consortium_train` | Consortium Train | **Approved** | [`README.md`](./veh_consortium_train/README.md) · [`01`](./veh_consortium_train/01_concept_alone.jpg) · [`02`](./veh_consortium_train/02_concept_integrated.jpg) · [`03`](./veh_consortium_train/03_turnaround_angles.jpg) · [`04`](./veh_consortium_train/04_real_render_3d.png) · [`05`](./veh_consortium_train/05_connected_3d.png) | [`veh_consortium_train_turnaround.jpg`](../concepts/assets/veh_consortium_train_turnaround.jpg) |

### Citizens (5)

| # | Asset ID | Display Name | Status | Dossier | Turnaround Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 38 | `cit_worker` | Worker | **Approved** | [`README.md`](./cit_worker/README.md) · [`01`](./cit_worker/01_concept_alone.jpg) · [`02`](./cit_worker/02_concept_integrated.jpg) · [`03`](./cit_worker/03_turnaround_angles.jpg) · [`04`](./cit_worker/04_real_render_3d.png) · [`05`](./cit_worker/05_connected_3d.png) | [`cit_worker_turnaround.jpg`](../concepts/assets/cit_worker_turnaround.jpg) |
| 39 | `cit_engineer` | Engineer | **Approved** | [`README.md`](./cit_engineer/README.md) · [`01`](./cit_engineer/01_concept_alone.jpg) · [`02`](./cit_engineer/02_concept_integrated.jpg) · [`03`](./cit_engineer/03_turnaround_angles.jpg) · [`04`](./cit_engineer/04_real_render_3d.png) · [`05`](./cit_engineer/05_connected_3d.png) | [`cit_engineer_turnaround.jpg`](../concepts/assets/cit_engineer_turnaround.jpg) |
| 40 | `cit_driver` | Driver | **Approved** | [`README.md`](./cit_driver/README.md) · [`01`](./cit_driver/01_concept_alone.jpg) · [`02`](./cit_driver/02_concept_integrated.jpg) · [`03`](./cit_driver/03_turnaround_angles.jpg) · [`04`](./cit_driver/04_real_render_3d.png) · [`05`](./cit_driver/05_connected_3d.png) | [`cit_driver_turnaround.jpg`](../concepts/assets/cit_driver_turnaround.jpg) |
| 41 | `cit_soldier` | Soldier | **Approved** | [`README.md`](./cit_soldier/README.md) · [`01`](./cit_soldier/01_concept_alone.jpg) · [`02`](./cit_soldier/02_concept_integrated.jpg) · [`03`](./cit_soldier/03_turnaround_angles.jpg) · [`04`](./cit_soldier/04_real_render_3d.png) · [`05`](./cit_soldier/05_connected_3d.png) | [`cit_soldier_turnaround.jpg`](../concepts/assets/cit_soldier_turnaround.jpg) |
| 42 | `cit_militia` | Militia | **Approved** | [`README.md`](./cit_militia/README.md) · [`01`](./cit_militia/01_concept_alone.jpg) · [`02`](./cit_militia/02_concept_integrated.jpg) · [`03`](./cit_militia/03_turnaround_angles.jpg) · [`04`](./cit_militia/04_real_render_3d.png) · [`05`](./cit_militia/05_connected_3d.png) | [`cit_militia_turnaround.jpg`](../concepts/assets/cit_militia_turnaround.jpg) |

### Articulated Parts & VFX Meshes (7)

| # | Asset ID | Display Name | Status | Dossier | Turnaround Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 43 | `part_radar_dish` | Radar Dish | **Approved** | [`README.md`](./part_radar_dish/README.md) · [`01`](./part_radar_dish/01_concept_alone.jpg) · [`02`](./part_radar_dish/02_concept_integrated.jpg) · [`03`](./part_radar_dish/03_turnaround_angles.jpg) · [`04`](./part_radar_dish/04_real_render_3d.png) · [`05`](./part_radar_dish/05_connected_3d.png) | [`part_radar_dish_turnaround.jpg`](../concepts/assets/part_radar_dish_turnaround.jpg) |
| 44 | `part_halftrack_turret` | Halftrack Turret | **Approved** | [`README.md`](./part_halftrack_turret/README.md) · [`01`](./part_halftrack_turret/01_concept_alone.jpg) · [`02`](./part_halftrack_turret/02_concept_integrated.jpg) · [`03`](./part_halftrack_turret/03_turnaround_angles.jpg) · [`04`](./part_halftrack_turret/04_real_render_3d.png) · [`05`](./part_halftrack_turret/05_connected_3d.png) | [`part_halftrack_turret_turnaround.jpg`](../concepts/assets/part_halftrack_turret_turnaround.jpg) |
| 45 | `part_raider_turret` | Raider Turret | Queued | — | [`part_raider_turret_turnaround.jpg`](../concepts/assets/part_raider_turret_turnaround.jpg) |
| 46 | `part_tank_turret` | Tank Turret | Queued | — | [`part_tank_turret_turnaround.jpg`](../concepts/assets/part_tank_turret_turnaround.jpg) |
| 47 | `part_pipe_segment` | Pipe Segment | Queued | — | [`part_pipe_segment_turnaround.jpg`](../concepts/assets/part_pipe_segment_turnaround.jpg) |
| 48 | `part_fire_plume` | Fire Plume | Queued | — | [`part_fire_plume_turnaround.jpg`](../concepts/assets/part_fire_plume_turnaround.jpg) |
| 49 | `part_smoke_puff` | Smoke Puff | Queued | — | [`part_smoke_puff_turnaround.jpg`](../concepts/assets/part_smoke_puff_turnaround.jpg) |

---

## Summary Counts

- **Total Assets:** `49` (`28` buildings, `9` vehicles/trains, `5` citizens, `7` parts/VFX meshes)
- **Approved:** `9` (`bld_boiler`, `bld_expedition_core`, `bld_oil_well`, `bld_refinery`, `bld_pipe`, `bld_heated_pipe`, `bld_valve`, `bld_reserve_tank`, `bld_housing`)
- **In Review:** `0`
- **Queued:** `40`
