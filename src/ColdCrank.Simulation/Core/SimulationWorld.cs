using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.Networks;
using ColdCrank.Simulation.Snapshots;
using ColdCrank.Simulation.Systems;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Core;

/// <summary>
/// Deterministic 10 Hz headless simulation world (zero Godot dependency, 100% AOT-safe for csharpc).
/// </summary>
public sealed class SimulationWorld
{
    public readonly SimClock Clock = new();
    public readonly CommandQueue Commands = new();
    public readonly EntityRegistry Entities = new();

    public readonly ComponentPool<SimTransform2D> Transforms = new(2048, 1280);
    public readonly ComponentPool<BuildingComponent> Buildings = new(512, 128);
    public readonly ComponentPool<HeatEmitterComponent> HeatEmitters = new(512, 128);
    public readonly ComponentPool<CitizenComponent> Citizens = new(2048, 1024);

    // M1 ECS/SoA pools (allocated compactly, only ticked when IsM1Enabled is true so M0a parity stays bit-exact).
    public readonly ComponentPool<DieselReservoir> DieselReservoirs = new(256, 64);
    public readonly ComponentPool<ShiftSchedule> ShiftSchedules = new(256, 64);
    public readonly ComponentPool<GreenhouseThermal> GreenhouseThermals = new(64, 16);
    public readonly ComponentPool<CanteenComponent> Canteens = new(64, 16);
    public readonly ComponentPool<OilWellComponent> OilWells = new(64, 16);
    public readonly ComponentPool<ValveComponent> Valves = new(128, 32);
    public readonly ComponentPool<PipeNodeComponent> PipeNodes = new(512, 128);
    public readonly ComponentPool<HousingComponent> Housings = new(128, 32);
    public readonly ComponentPool<CitizenRoutineComponent> CitizenRoutines = new(1024, 128);
    public readonly ComponentPool<VehicleComponent> Vehicles = new(128, 32);

    public readonly CityEconomyState Economy = new();
    public readonly PipelineNetworkGraph PipelineGraph = new();
    public readonly ChunkManager Chunks;
    public readonly SimSnapshot Snapshot = new(1280);
    public readonly bool IsM1Enabled;

    private FixedRng _simRng;
    public float AmbientTempC { get; private set; } = -15f;

    public SimulationWorld(ulong seed, bool enableM1 = false)
    {
        Chunks = new ChunkManager(seed);
        IsM1Enabled = enableM1;
        _simRng = new FixedRng(FixedRng.SplitMix64(seed ^ 0xA5A55A5A3C3CC3C3UL));
    }

    public void EnqueueCommand(in SimCommand command)
    {
        Commands.Enqueue(command);
    }

    public void StepRealTime(double realDeltaSeconds)
    {
        // Always apply planning/configuration commands immediately (works in Tactical Pause 0x).
        ProcessPendingCommands();
        if (Chunks.HasAnyDirtyThermal())
        {
            UpdateThermalGrids();
        }

        int ticks = Clock.ConsumeFixedTicks(realDeltaSeconds);
        for (int i = 0; i < ticks; i++)
        {
            StepFixedTick();
        }

        ExportSnapshot();
    }

    public void StepFixedTicks(int count)
    {
        for (int i = 0; i < count; i++)
        {
            StepFixedTick();
        }
    }

    public void StepFixedTick()
    {
        ProcessPendingCommands();
        Clock.AdvanceOneTick();
        UpdateClimateAndSnow();
        UpdateThermalGrids();
        if (IsM1Enabled)
        {
            Economy.ClearAlerts();
            const float dt = SimConstants.FixedDeltaSeconds;
            CitizenRoutineSystem.Step(this, dt);
            PipelineFluidSystem.Step(this, dt);
            ProductionAndThermalSystem.Step(this, dt);
            SnowplowVehicleSystem.Step(this, dt);
            if ((Clock.Tick % 20) == 0)
            {
                Economy.UpdateTrends();
            }
            UpdateThermalGrids();
        }
        else
        {
            UpdateCitizens();
        }
        ExportSnapshot();
    }

    private void ProcessPendingCommands()
    {
        ReadOnlySpan<SimCommand> cmds = Commands.AsSpan();
        for (int i = 0; i < cmds.Length; i++)
        {
            ref readonly SimCommand cmd = ref cmds[i];
            switch (cmd.Kind)
            {
                case SimCommandKind.SetSpeed:
                    Clock.Speed = cmd.Flag0 switch
                    {
                        0 => SimSpeed.Paused,
                        1 => SimSpeed.Normal1x,
                        2 => SimSpeed.Fast2x,
                        4 => SimSpeed.Ultra4x,
                        _ => Clock.Speed,
                    };
                    break;

                case SimCommandKind.PlaceBuilding:
                {
                    ushort defId = (ushort)cmd.Float0;
                    int districtId = cmd.Arg2 & 0xFFFF;
                    byte factionId = (byte)((cmd.Arg2 >> 16) & 0xFF);
                    if (IsM1Enabled)
                    {
                        if (!CanPlaceBuildingAt(cmd.Arg0, cmd.Arg1, defId))
                        {
                            break;
                        }
                        Economy.Steel -= BuildingCatalog.Get((VisualKind)defId).SteelCost;
                    }
                    SpawnBuilding(cmd.Arg0, cmd.Arg1, defId, districtId, cmd.Flag0, factionId);
                    break;
                }

                case SimCommandKind.PlaceRoad:
                {
                    byte roadTier = cmd.Flag0;
                    if (IsM1Enabled)
                    {
                        float cost = BuildingCatalog.GetRoadSteelCost(roadTier);
                        if (Economy.Steel < cost)
                        {
                            break;
                        }
                        Economy.Steel -= cost;
                    }
                    SetRoadTile(cmd.Arg0, cmd.Arg1, roadTier);
                    break;
                }

                case SimCommandKind.ToggleValveOpen:
                {
                    EntityId ve = new((uint)cmd.Arg0);
                    if (Valves.Has(ve))
                    {
                        Valves.GetRef(ve).IsOpen = cmd.Flag0;
                    }
                    break;
                }

                case SimCommandKind.SetBuildingShiftMode:
                {
                    EntityId be = new((uint)cmd.Arg0);
                    if (ShiftSchedules.Has(be) && cmd.Flag0 is >= 1 and <= 3)
                    {
                        ShiftSchedules.GetRef(be).Mode = (ShiftMode)cmd.Flag0;
                    }
                    break;
                }

                case SimCommandKind.SetValveFluid:
                {
                    EntityId ve = new((uint)cmd.Arg0);
                    if (Valves.Has(ve))
                    {
                        Valves.GetRef(ve).InjectedFluid = cmd.Flag0 != 0 ? FluidType.AdditiveDiesel : FluidType.CommonDiesel;
                    }
                    break;
                }

                case SimCommandKind.SpawnCitizen:
                {
                    float x = BitConverter.Int32BitsToSingle(cmd.Arg0);
                    float y = BitConverter.Int32BitsToSingle(cmd.Arg1);
                    CitizenClass cls = (CitizenClass)(cmd.Flag0 & 0x03);
                    bool isMilitia = (cmd.Flag0 & 0x80) != 0;
                    SpawnCitizen(x, y, cls, isMilitia);
                    break;
                }

                case SimCommandKind.SetAmbientTemp:
                    if (MathF.Abs(AmbientTempC - cmd.Float0) > 0.0001f)
                    {
                        AmbientTempC = cmd.Float0;
                        Chunks.MarkAllThermalDirty();
                    }
                    break;

                case SimCommandKind.SetDistrictAlarm:
                {
                    int districtId = cmd.Arg0;
                    bool enabled = cmd.Flag0 != 0;
                    Span<BuildingComponent> buildings = Buildings.Data;
                    for (int b = 0; b < buildings.Length; b++)
                    {
                        if (buildings[b].DistrictId == districtId)
                        {
                            if (enabled)
                            {
                                buildings[b].Flags |= BuildingFlags.UnderLocalAlarm;
                            }
                            else
                            {
                                buildings[b].Flags &= ~BuildingFlags.UnderLocalAlarm;
                            }
                        }
                    }
                    break;
                }

                case SimCommandKind.SetValvePriority:
                {
                    EntityId ve = new((uint)cmd.Arg0);
                    if (Valves.Has(ve) && cmd.Flag0 <= (byte)LogisticsPriority.Critical)
                    {
                        Valves.GetRef(ve).Priority = (LogisticsPriority)cmd.Flag0;
                    }
                    break;
                }
                case SimCommandKind.SetRuinDestiny:
                    // Reserved for M3 ruin destiny system.
                    break;
            }
        }

        Commands.Clear();
    }

    public void SetDistrictAdditiveDiesel(int districtId, bool additive)
    {
        Span<BuildingComponent> buildings = Buildings.Data;
        for (int b = 0; b < buildings.Length; b++)
        {
            if (districtId < 0 || buildings[b].DistrictId == districtId)
            {
                if (additive)
                {
                    buildings[b].Flags |= BuildingFlags.UsesAdditiveDiesel;
                }
                else
                {
                    buildings[b].Flags &= ~BuildingFlags.UsesAdditiveDiesel;
                }
            }
        }

        ExportSnapshot();
    }

    public EntityId SpawnBuilding(int tileX, int tileY, ushort defId, int districtId = 0, byte rotationStep45 = 0, byte factionId = 0)
    {
        EntityId id = Entities.Create();

        SimTransform2D transform = new()
        {
            PrevX = tileX,
            PrevY = tileY,
            CurrX = tileX,
            CurrY = tileY,
            RotationStep45 = rotationStep45,
        };
        Transforms.Add(id, transform);

        BuildingComponent building = new()
        {
            DefId = defId,
            DistrictId = districtId,
            FactionId = factionId,
            Flags = BuildingFlags.Operational,
            CurrentHp = 100f,
            MaxHp = 100f,
            Band = IntegrityBand.Intact,
        };
        Buildings.Add(id, building);

        (ChunkCoord chunkCoord, _, _) = ChunkManager.WorldToChunk(tileX, tileY);
        Chunks.GetOrCreateChunk(chunkCoord);

        if (defId == (ushort)VisualKind.BuildingBoiler)
        {
            HeatEmitterComponent emitter = new()
            {
                HeatOutput = 45f,
                RadiusTiles = 10,
                Active = 1,
            };
            if (IsM1Enabled)
            {
                BuildingDef bDef = BuildingCatalog.Get(VisualKind.BuildingBoiler);
                emitter.HeatOutput = bDef.HeatOutput;
                emitter.RadiusTiles = bDef.HeatRadius;
            }
            HeatEmitters.Add(id, emitter);
            Chunks.MarkThermalDirtyInRadius(tileX, tileY, emitter.RadiusTiles);
        }

        if (IsM1Enabled)
        {
            AttachM1BuildingComponents(id, tileX, tileY, (VisualKind)defId);
        }

        return id;
    }

    private void AttachM1BuildingComponents(EntityId id, int tileX, int tileY, VisualKind kind)
    {
        BuildingDef def = BuildingCatalog.Get(kind);

        if (def.IsPipelineNode)
        {
            PipeNodes.Add(id, new PipeNodeComponent
            {
                SegmentId = 0,
                CurrentFluid = FluidType.CommonDiesel,
                IsHeated = 0,
                IsGelified = 0,
            });
        }

        if (def.TankCapacity > 0f)
        {
            float startVol = kind switch
            {
                VisualKind.BuildingReserveTank => def.TankCapacity * 0.78f,
                VisualKind.BuildingRefinery => 35f,
                VisualKind.BuildingBoiler => 40f,
                VisualKind.BuildingExpeditionCore => 55f,
                VisualKind.BuildingSnowplowGarage => 40f,
                _ => def.TankCapacity * 0.65f,
            };
            DieselReservoirs.Add(id, new DieselReservoir
            {
                CurrentVolume = startVol,
                MaxVolume = def.TankCapacity,
                Fluid = FluidType.CommonDiesel,
                ConsumptionPerSecond = def.DieselConsumePerSec,
                CountdownSeconds = def.DieselConsumePerSec > 0f ? startVol / def.DieselConsumePerSec : 999f,
            });
        }

        if (def.RequiredWorkers > 0 || def.RequiredDrivers > 0)
        {
            ShiftSchedules.Add(id, new ShiftSchedule
            {
                Mode = def.DefaultShiftMode,
                RequiredWorkers = def.RequiredWorkers,
                RequiredDrivers = def.RequiredDrivers,
            });
        }

        if (def.HousingCapacity > 0)
        {
            Housings.Add(id, new HousingComponent { Capacity = def.HousingCapacity, Occupied = 0 });
        }

        switch (kind)
        {
            case VisualKind.BuildingExpeditionCore:
            {
                HeatEmitterComponent emitter = new()
                {
                    HeatOutput = def.HeatOutput,
                    RadiusTiles = def.HeatRadius,
                    Active = 1,
                };
                HeatEmitters.Add(id, emitter);
                Chunks.MarkThermalDirtyInRadius(tileX, tileY, emitter.RadiusTiles);
                break;
            }
            case VisualKind.BuildingOilWell:
                OilWells.Add(id, new OilWellComponent
                {
                    BaseYieldPerSecond = def.CrudeProducePerSec,
                    RemainingRichness = 600f,
                    InitialRichness = 600f,
                    ResidualFloorFraction = 0.20f,
                });
                break;
            case VisualKind.BuildingValve:
                Valves.Add(id, new ValveComponent
                {
                    Priority = LogisticsPriority.Normal,
                    IsOpen = 1,
                    InjectedFluid = FluidType.CommonDiesel,
                    SegmentId = 0,
                });
                break;
            case VisualKind.BuildingGreenhouse:
                GreenhouseThermals.Add(id, new GreenhouseThermal
                {
                    InertiaSeconds = 180f,
                    MaxInertiaSeconds = 180f,
                    CropProgress = 0f,
                    IsFrozen = 0,
                });
                break;
            case VisualKind.BuildingCanteen:
                Canteens.Add(id, new CanteenComponent
                {
                    RawFoodBuffer = 0f,
                    HotMealsBuffer = 24f,
                    MaxBuffer = 160f,
                });
                break;
            case VisualKind.BuildingSnowplowGarage:
                SpawnSnowplow(id, tileX, tileY + 2);
                break;
        }
    }

    public EntityId SpawnSnowplow(EntityId garageEntity, float x, float y)
    {
        EntityId id = Entities.Create();
        Transforms.Add(id, new SimTransform2D
        {
            PrevX = x,
            PrevY = y,
            CurrX = x,
            CurrY = y,
            RotationStep45 = 0,
        });
        Vehicles.Add(id, new VehicleComponent
        {
            HomeGarage = garageEntity,
            DriverEntity = EntityId.None,
            Fuel = 40f,
            MaxFuel = 40f,
            FuelType = FluidType.CommonDiesel,
            TargetX = x,
            TargetY = y,
            HasTarget = 0,
            Active = 1,
            TilesCleared = 0f,
            Speed = 5.5f,
        });
        (ChunkCoord chunkCoord, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(chunkCoord);
        return id;
    }

    public void SetRoadTile(int tileX, int tileY, byte roadTier)
    {
        (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(tileX, tileY);
        WorldChunk chunk = Chunks.GetOrCreateChunk(coord);
        int idx = WorldChunk.CellIndex(lx, ly);
        chunk.Surface[idx].RoadTier = roadTier;
        if (roadTier == 3)
        {
            chunk.Surface[idx].SnowDepth = 0;
        }
        chunk.DirtySurface = true;
    }

    public bool CanPlaceBuildingAt(int tileX, int tileY, ushort defId)
    {
        if (IsM1Enabled)
        {
            float cost = BuildingCatalog.Get((VisualKind)defId).SteelCost;
            if (Economy.Steel < cost)
            {
                return false;
            }
        }

        int minClearance = (defId == (ushort)VisualKind.BuildingPipe || defId == (ushort)VisualKind.BuildingValve) ? 1 : 2;
        ReadOnlySpan<EntityId> entities = Buildings.Entities;
        for (int i = 0; i < entities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref Transforms.GetRef(entities[i]);
            int dx = Math.Abs((int)tr.CurrX - tileX);
            int dy = Math.Abs((int)tr.CurrY - tileY);
            if (Math.Max(dx, dy) <= minClearance)
            {
                return false;
            }
        }

        return true;
    }

    public EntityId FindBuildingAtTile(int tileX, int tileY, int searchRadius = 2)
    {
        ReadOnlySpan<EntityId> entities = Buildings.Entities;
        int bestDistSq = (searchRadius * searchRadius) + 1;
        EntityId best = EntityId.None;

        for (int i = 0; i < entities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref Transforms.GetRef(entities[i]);
            int dx = (int)tr.CurrX - tileX;
            int dy = (int)tr.CurrY - tileY;
            int dSq = (dx * dx) + (dy * dy);
            if (dSq < bestDistSq)
            {
                bestDistSq = dSq;
                best = entities[i];
            }
        }

        return best;
    }

    public void PopulateM1StarterCity()
    {
        Economy.Steel = 120f;
        Economy.CrudeOil = 90f;
        Economy.RawFood = 30f;

        // Producer Segment (West of main valve at (-9, -6))
        EntityId oilWell = SpawnBuilding(-24, -6, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        SpawnBuilding(-19, -6, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId refinery = SpawnBuilding(-14, -6, (ushort)VisualKind.BuildingRefinery, districtId: 0);

        // Main Isolation Valve bridging Producer <-> District Segment
        SpawnBuilding(-9, -6, (ushort)VisualKind.BuildingValve, districtId: 0);

        // District Segment (East of valve)
        SpawnBuilding(-4, -6, (ushort)VisualKind.BuildingReserveTank, districtId: 0);
        SpawnBuilding(1, -6, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId boiler = SpawnBuilding(6, -6, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        SpawnBuilding(8, -10, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId core = SpawnBuilding(12, -12, (ushort)VisualKind.BuildingExpeditionCore, districtId: 0);
        EntityId greenhouse = SpawnBuilding(1, -1, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        SpawnBuilding(5, -1, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId canteen = SpawnBuilding(5, 2, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        EntityId foundry = SpawnBuilding(-4, 0, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        EntityId garage = SpawnBuilding(-4, -12, (ushort)VisualKind.BuildingSnowplowGarage, districtId: 0);

        // Housing blocks clustered inside Boiler's warm thermal core (>= +11C even at -25C)
        EntityId housing1 = SpawnBuilding(8, 2, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing2 = SpawnBuilding(11, -1, (ushort)VisualKind.BuildingHousing, districtId: 0);

        // Road hierarchy: 2-tile-wide Concrete main avenues (2), Compacted outer lane (1), Heated corridor (3)
        for (int x = -24; x <= 14; x++) { SetRoadTile(x, -3, 2); SetRoadTile(x, -2, 2); }
        for (int y = -14; y <= 8; y++) { SetRoadTile(3, y, 2); SetRoadTile(4, y, 2); }
        for (int x = -16; x <= 12; x++) SetRoadTile(x, -12, 1);
        for (int x = 1; x <= 11; x++) SetRoadTile(x, 2, 3);
        for (int y = -6; y <= 2; y++) SetRoadTile(6, y, 3);

        // Seed initial moderate snow on non-heated roads so the Snowplow gets moving right away.
        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        for (int c = 0; c < chunks.Count; c++)
        {
            SurfaceCell[] surface = chunks[c].Surface;
            for (int i = 0; i < surface.Length; i++)
            {
                if (surface[i].RoadTier is 1 or 2)
                {
                    surface[i].SnowDepth = 28;
                }
            }
            chunks[c].DirtySurface = true;
        }

        // Starter population: 52 citizens (38 Workers, 6 Engineers, 4 Drivers, 4 Soldiers) — docs/09 §1.2.
        EntityId[] homes = [housing1, housing2, core];
        int homeCursor = 0;
        EntityId NextHome()
        {
            EntityId h = homes[homeCursor % homes.Length];
            homeCursor++;
            return h;
        }

        void AssignCrew(EntityId workplace, CitizenClass cls, int dayCount, int nightCount)
        {
            ref readonly SimTransform2D wt = ref Transforms.GetRef(workplace);
            for (int d = 0; d < dayCount; d++)
            {
                EntityId cid = SpawnCitizen(wt.CurrX, wt.CurrY, cls);
                CitizenRoutines.Add(cid, new CitizenRoutineComponent
                {
                    HomeEntity = NextHome(),
                    WorkplaceEntity = workplace,
                    AssignedShift = ShiftPhase.Day,
                    Phase = RoutinePhase.Working,
                    ColdState = ColdStage.Comfortable,
                });
            }
            for (int n = 0; n < nightCount; n++)
            {
                EntityId home = NextHome();
                ref readonly SimTransform2D ht = ref Transforms.GetRef(home);
                EntityId cid = SpawnCitizen(ht.CurrX, ht.CurrY, cls);
                CitizenRoutines.Add(cid, new CitizenRoutineComponent
                {
                    HomeEntity = home,
                    WorkplaceEntity = workplace,
                    AssignedShift = ShiftPhase.Night,
                    Phase = RoutinePhase.AtHome,
                    ColdState = ColdStage.Comfortable,
                });
            }
        }

        // Workers assigned to core 2x12h & 1x12h workplaces (26 workers assigned + 12 reserve = 38).
        AssignCrew(oilWell, CitizenClass.Worker, 2, 2);
        AssignCrew(refinery, CitizenClass.Worker, 3, 3);
        AssignCrew(boiler, CitizenClass.Worker, 2, 2);
        AssignCrew(greenhouse, CitizenClass.Worker, 2, 2);
        AssignCrew(canteen, CitizenClass.Worker, 1, 1);
        AssignCrew(foundry, CitizenClass.Worker, 3, 0);
        AssignCrew(garage, CitizenClass.Worker, 1, 1);
        for (int i = 0; i < 13; i++)
        {
            EntityId home = NextHome();
            ref readonly SimTransform2D ht = ref Transforms.GetRef(home);
            EntityId cid = SpawnCitizen(ht.CurrX + ((i % 3) - 1) * 0.5f, ht.CurrY + ((i / 3) % 3 - 1) * 0.5f, CitizenClass.Worker);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        // 4 Drivers (1 Day + 1 Night at Snowplow Garage, 2 reserve).
        AssignCrew(garage, CitizenClass.Driver, 1, 1);
        for (int i = 0; i < 2; i++)
        {
            EntityId home = NextHome();
            ref readonly SimTransform2D ht = ref Transforms.GetRef(home);
            EntityId cid = SpawnCitizen(ht.CurrX, ht.CurrY, CitizenClass.Driver);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        // 6 Engineers & 4 Soldiers (ready for M2/M3 specializations).
        for (int i = 0; i < 6; i++)
        {
            EntityId home = NextHome();
            ref readonly SimTransform2D ht = ref Transforms.GetRef(home);
            EntityId cid = SpawnCitizen(ht.CurrX, ht.CurrY, CitizenClass.Engineer);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }
        for (int i = 0; i < 4; i++)
        {
            EntityId home = NextHome();
            ref readonly SimTransform2D ht = ref Transforms.GetRef(home);
            EntityId cid = SpawnCitizen(ht.CurrX, ht.CurrY, CitizenClass.Soldier);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        UpdateThermalGrids();
        SyncInitialM1Telemetry();
        ExportSnapshot();
    }

    private void SyncInitialM1Telemetry()
    {
        int workers = 0, engineers = 0, drivers = 0, soldiers = 0;
        Span<CitizenComponent> cits = Citizens.Data;
        for (int i = 0; i < cits.Length; i++)
        {
            switch (cits[i].Class)
            {
                case CitizenClass.Worker: workers++; break;
                case CitizenClass.Engineer: engineers++; break;
                case CitizenClass.Driver: drivers++; break;
                case CitizenClass.Soldier: soldiers++; break;
            }
        }
        Economy.WorkerCount = workers;
        Economy.EngineerCount = engineers;
        Economy.DriverCount = drivers;
        Economy.SoldierCount = soldiers;

        float commonDiesel = 0f, additiveDiesel = 0f;
        Span<DieselReservoir> reservoirs = DieselReservoirs.Data;
        for (int i = 0; i < reservoirs.Length; i++)
        {
            if (reservoirs[i].Fluid == FluidType.AdditiveDiesel) additiveDiesel += reservoirs[i].CurrentVolume;
            else commonDiesel += reservoirs[i].CurrentVolume;
        }
        Economy.CommonDieselStored = commonDiesel;
        Economy.AdditiveDieselStored = additiveDiesel;

        float meals = 0f;
        Span<CanteenComponent> canteens = Canteens.Data;
        for (int i = 0; i < canteens.Length; i++) meals += canteens[i].HotMealsBuffer;
        Economy.HotMeals = meals;

        int activePlows = 0;
        Span<VehicleComponent> vehicles = Vehicles.Data;
        for (int i = 0; i < vehicles.Length; i++)
        {
            if (vehicles[i].Active != 0) activePlows++;
        }
        Economy.ActiveSnowplows = activePlows;
        Economy.SeedTrendBaselines();
    }

    public EntityId SpawnCitizen(float x, float y, CitizenClass citizenClass, bool isMilitia = false)
    {
        EntityId id = Entities.Create();

        SimTransform2D transform = new()
        {
            PrevX = x,
            PrevY = y,
            CurrX = x,
            CurrY = y,
            RotationStep45 = 0,
        };
        Transforms.Add(id, transform);

        float vx = (_simRng.NextFloat01() * 2f - 1f) * 3.5f;
        float vy = (_simRng.NextFloat01() * 2f - 1f) * 3.5f;
        if (MathF.Abs(vx) < 0.4f)
        {
            vx = vx >= 0f ? 0.8f : -0.8f;
        }
        if (MathF.Abs(vy) < 0.4f)
        {
            vy = vy >= 0f ? 0.8f : -0.8f;
        }

        CitizenComponent citizen = new()
        {
            Class = citizenClass,
            IsMilitia = isMilitia ? (byte)1 : (byte)0,
            BodyTemp = 37f,
            Hunger = 0f,
            Health = 100f,
            Morale = 80f,
            VelX = vx,
            VelY = vy,
        };
        Citizens.Add(id, citizen);

        (ChunkCoord chunkCoord, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(chunkCoord);
        return id;
    }

    private void UpdateClimateAndSnow()
    {
        if (AmbientTempC > -10f || (Clock.Tick % 10) != 0)
        {
            return;
        }

        byte increment = AmbientTempC <= -40f ? (byte)2 : (byte)1;
        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            if (chunk.IsDormant)
            {
                continue;
            }

            SurfaceCell[] surface = chunk.Surface;
            for (int i = 0; i < surface.Length; i++)
            {
                if (IsM1Enabled && surface[i].RoadTier == 3)
                {
                    surface[i].SnowDepth = 0; // Heated corridors prevent snow buildup.
                    continue;
                }
                int next = surface[i].SnowDepth + increment;
                surface[i].SnowDepth = next > 255 ? (byte)255 : (byte)next;
            }
            chunk.DirtySurface = true;
        }
    }

    private void UpdateThermalGrids()
    {
        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        ReadOnlySpan<EntityId> emitterEntities = HeatEmitters.Entities;
        Span<HeatEmitterComponent> emitters = HeatEmitters.Data;

        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            if (!chunk.DirtyThermal)
            {
                continue;
            }

            float[] thermal = chunk.Thermal;
            float ambient = AmbientTempC;
            for (int i = 0; i < thermal.Length; i++)
            {
                thermal[i] = ambient;
            }

            int originX = chunk.OriginTileX;
            int originY = chunk.OriginTileY;
            int maxTileX = originX + SimConstants.ChunkSize - 1;
            int maxTileY = originY + SimConstants.ChunkSize - 1;

            for (int e = 0; e < emitterEntities.Length; e++)
            {
                ref readonly HeatEmitterComponent emitter = ref emitters[e];
                if (emitter.Active == 0 || emitter.RadiusTiles <= 0)
                {
                    continue;
                }

                ref readonly SimTransform2D tr = ref Transforms.GetRef(emitterEntities[e]);
                int ex = (int)tr.CurrX;
                int ey = (int)tr.CurrY;
                int r = emitter.RadiusTiles;

                int minX = Math.Max(originX, ex - r);
                int maxX = Math.Min(maxTileX, ex + r);
                int minY = Math.Max(originY, ey - r);
                int maxY = Math.Min(maxTileY, ey + r);

                if (minX > maxX || minY > maxY)
                {
                    continue;
                }

                int rSq = r * r;
                float invRSq = 1f / rSq;
                for (int ty = minY; ty <= maxY; ty++)
                {
                    int dy = ty - ey;
                    int dySq = dy * dy;
                    int rowOffset = (ty - originY) * SimConstants.ChunkSize;
                    for (int tx = minX; tx <= maxX; tx++)
                    {
                        int dx = tx - ex;
                        int distSq = (dx * dx) + dySq;
                        if (distSq >= rSq)
                        {
                            continue;
                        }

                        float factor = 1f - (distSq * invRSq);
                        thermal[rowOffset + (tx - originX)] += emitter.HeatOutput * factor;
                    }
                }
            }

            chunk.DirtyThermal = false;
        }
    }

    private void UpdateCitizens()
    {
        ReadOnlySpan<EntityId> entities = Citizens.Entities;
        Span<CitizenComponent> citizens = Citizens.Data;
        const float dt = SimConstants.FixedDeltaSeconds;

        for (int i = 0; i < entities.Length; i++)
        {
            EntityId id = entities[i];
            ref SimTransform2D tr = ref Transforms.GetRef(id);
            ref CitizenComponent citizen = ref citizens[i];

            tr.PrevX = tr.CurrX;
            tr.PrevY = tr.CurrY;

            float nx = tr.CurrX + (citizen.VelX * dt);
            float ny = tr.CurrY + (citizen.VelY * dt);

            if (nx < SimConstants.TestWorldMin)
            {
                nx = SimConstants.TestWorldMin;
                citizen.VelX = MathF.Abs(citizen.VelX);
            }
            else if (nx > SimConstants.TestWorldMax)
            {
                nx = SimConstants.TestWorldMax;
                citizen.VelX = -MathF.Abs(citizen.VelX);
            }

            if (ny < SimConstants.TestWorldMin)
            {
                ny = SimConstants.TestWorldMin;
                citizen.VelY = MathF.Abs(citizen.VelY);
            }
            else if (ny > SimConstants.TestWorldMax)
            {
                ny = SimConstants.TestWorldMax;
                citizen.VelY = -MathF.Abs(citizen.VelY);
            }

            tr.CurrX = nx;
            tr.CurrY = ny;

            int tileX = (int)MathF.Floor(nx);
            int tileY = (int)MathF.Floor(ny);
            float localTemp = Chunks.GetTemperatureAt(tileX, tileY, AmbientTempC);

            if (localTemp < 0f)
            {
                float chillRate = (-localTemp) * 0.0005f;
                citizen.BodyTemp = MathF.Max(28f, citizen.BodyTemp - chillRate);
            }
            else
            {
                citizen.BodyTemp = MathF.Min(37f, citizen.BodyTemp + 0.02f);
            }

            citizen.Hunger = MathF.Min(100f, citizen.Hunger + 0.01f);
            if (citizen.BodyTemp < 33f || citizen.Hunger > 70f)
            {
                citizen.Morale = MathF.Max(0f, citizen.Morale - 0.03f);
            }
            else
            {
                citizen.Morale = MathF.Min(100f, citizen.Morale + 0.005f);
            }
        }
    }

    public void ExportSnapshot()
    {
        ReadOnlySpan<EntityId> bEntities = Buildings.Entities;
        Span<BuildingComponent> buildings = Buildings.Data;
        ReadOnlySpan<EntityId> cEntities = Citizens.Entities;
        Span<CitizenComponent> citizens = Citizens.Data;
        ReadOnlySpan<EntityId> vEntities = Vehicles.Entities;
        Span<VehicleComponent> vehicles = Vehicles.Data;

        Snapshot.Tick = Clock.Tick;
        Snapshot.Speed = Clock.Speed;
        Snapshot.Shift = Clock.CurrentShift;
        Snapshot.DayNumber = Clock.DayNumber;
        Snapshot.AmbientTempC = AmbientTempC;
        Snapshot.AliveEntities = Entities.AliveCount;
        Snapshot.ActiveChunkCount = Chunks.ChunkCount;
        Snapshot.BeginWrite(bEntities.Length + cEntities.Length + vEntities.Length);

        for (int i = 0; i < bEntities.Length; i++)
        {
            EntityId id = bEntities[i];
            ref readonly SimTransform2D tr = ref Transforms.GetRef(id);
            ref readonly BuildingComponent b = ref buildings[i];
            byte colorCode = ((b.Flags & BuildingFlags.UnderLocalAlarm) != 0 || (b.Flags & BuildingFlags.StarvedOfFuel) != 0)
                ? (byte)3
                : (b.Flags & BuildingFlags.UsesAdditiveDiesel) != 0
                ? (byte)2
                : b.DefId == (ushort)VisualKind.BuildingBoiler ? (byte)1 : (byte)0;

            Snapshot.Write(new RenderInstance
            {
                EntityRawId = id.Raw,
                PrevX = tr.PrevX,
                PrevY = tr.PrevY,
                CurrX = tr.CurrX,
                CurrY = tr.CurrY,
                RotationStep45 = tr.RotationStep45,
                VisualKind = (byte)b.DefId,
                StateColorCode = colorCode,
                FactionId = b.FactionId,
            });
        }

        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId id = cEntities[i];
            ref readonly SimTransform2D tr = ref Transforms.GetRef(id);
            ref readonly CitizenComponent c = ref citizens[i];
            byte colorCode = c.BodyTemp < 33f
                ? (byte)3
                : c.Class == CitizenClass.Engineer ? (byte)2
                : c.IsMilitia != 0 ? (byte)3 : (byte)1;

            Snapshot.Write(new RenderInstance
            {
                EntityRawId = id.Raw,
                PrevX = tr.PrevX,
                PrevY = tr.PrevY,
                CurrX = tr.CurrX,
                CurrY = tr.CurrY,
                RotationStep45 = tr.RotationStep45,
                VisualKind = (byte)((int)VisualKind.CitizenWorker + (int)c.Class),
                StateColorCode = colorCode,
                FactionId = 0,
            });
        }

        for (int i = 0; i < vEntities.Length; i++)
        {
            EntityId id = vEntities[i];
            ref readonly SimTransform2D tr = ref Transforms.GetRef(id);
            ref readonly VehicleComponent v = ref vehicles[i];
            Snapshot.Write(new RenderInstance
            {
                EntityRawId = id.Raw,
                PrevX = tr.PrevX,
                PrevY = tr.PrevY,
                CurrX = tr.CurrX,
                CurrY = tr.CurrY,
                RotationStep45 = tr.RotationStep45,
                VisualKind = (byte)VisualKind.VehicleSnowplow,
                StateColorCode = v.Active == 0 ? (byte)3 : v.FuelType == FluidType.AdditiveDiesel ? (byte)2 : (byte)1,
                FactionId = 0,
            });
        }
    }

    public ulong ComputeStateHash()
    {
        StateHasher h = StateHasher.Create();
        h.MixInt64(Clock.Tick);
        h.MixByte((byte)Clock.Speed);
        h.MixByte((byte)Clock.CurrentShift);
        h.MixFloat(AmbientTempC);
        h.MixInt32(Entities.AliveCount);

        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        h.MixInt32(chunks.Count);
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            h.MixInt32(chunk.Coord.X);
            h.MixInt32(chunk.Coord.Y);
            h.MixByte((byte)chunk.Zone);
            h.MixUInt16(chunk.OilDepositRichness);
            h.MixUInt16(chunk.OreDepositRichness);
            h.MixUInt16(chunk.ChemicalDepositRichness);

            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                SurfaceCell s = chunk.Surface[i];
                h.MixByte(s.SnowDepth);
                h.MixByte(s.RubbleLevel);
                h.MixByte(s.SpilledDiesel);
                h.MixByte(s.FireIntensity);
                h.MixByte(s.RoadTier);

                h.MixFloat(chunk.Thermal[i]);

                VisibilityCell v = chunk.Visibility[i];
                h.MixByte(v.OpticalMask);
                h.MixByte(v.RadarMask);
                h.MixByte(v.SmokeDensity);
            }
        }

        h.MixInt32(Transforms.Count);
        for (int i = 0; i < Transforms.Count; i++)
        {
            h.MixUInt32(Transforms.Entities[i].Raw);
            ref readonly SimTransform2D tr = ref Transforms.Data[i];
            h.MixFloat(tr.PrevX);
            h.MixFloat(tr.PrevY);
            h.MixFloat(tr.CurrX);
            h.MixFloat(tr.CurrY);
            h.MixByte(tr.RotationStep45);
        }

        h.MixInt32(Buildings.Count);
        for (int i = 0; i < Buildings.Count; i++)
        {
            h.MixUInt32(Buildings.Entities[i].Raw);
            ref readonly BuildingComponent b = ref Buildings.Data[i];
            h.MixUInt16(b.DefId);
            h.MixInt32(b.DistrictId);
            h.MixByte(b.FactionId);
            h.MixByte((byte)b.Flags);
            h.MixFloat(b.CurrentHp);
            h.MixFloat(b.MaxHp);
            h.MixByte((byte)b.Band);
        }

        h.MixInt32(HeatEmitters.Count);
        for (int i = 0; i < HeatEmitters.Count; i++)
        {
            h.MixUInt32(HeatEmitters.Entities[i].Raw);
            ref readonly HeatEmitterComponent e = ref HeatEmitters.Data[i];
            h.MixFloat(e.HeatOutput);
            h.MixInt32(e.RadiusTiles);
            h.MixByte(e.Active);
        }

        h.MixInt32(Citizens.Count);
        for (int i = 0; i < Citizens.Count; i++)
        {
            h.MixUInt32(Citizens.Entities[i].Raw);
            ref readonly CitizenComponent c = ref Citizens.Data[i];
            h.MixByte((byte)c.Class);
            h.MixByte(c.IsMilitia);
            h.MixFloat(c.BodyTemp);
            h.MixFloat(c.Hunger);
            h.MixFloat(c.Health);
            h.MixFloat(c.Morale);
            h.MixFloat(c.VelX);
            h.MixFloat(c.VelY);
        }

        h.MixInt32(Snapshot.RenderCount);
        ReadOnlySpan<RenderInstance> instances = Snapshot.Instances;
        for (int i = 0; i < instances.Length; i++)
        {
            ref readonly RenderInstance ri = ref instances[i];
            h.MixUInt32(ri.EntityRawId);
            h.MixFloat(ri.PrevX);
            h.MixFloat(ri.PrevY);
            h.MixFloat(ri.CurrX);
            h.MixFloat(ri.CurrY);
            h.MixByte(ri.RotationStep45);
            h.MixByte(ri.VisualKind);
            h.MixByte(ri.StateColorCode);
            h.MixByte(ri.FactionId);
        }

        if (IsM1Enabled)
        {
            Economy.MixIntoHash(ref h);
            h.MixInt32(DieselReservoirs.Count);
            for (int i = 0; i < DieselReservoirs.Count; i++)
            {
                h.MixUInt32(DieselReservoirs.Entities[i].Raw);
                ref readonly DieselReservoir dr = ref DieselReservoirs.Data[i];
                h.MixFloat(dr.CurrentVolume);
                h.MixByte((byte)dr.Fluid);
                h.MixFloat(dr.CountdownSeconds);
            }
            h.MixInt32(Valves.Count);
            for (int i = 0; i < Valves.Count; i++)
            {
                h.MixUInt32(Valves.Entities[i].Raw);
                ref readonly ValveComponent v = ref Valves.Data[i];
                h.MixByte((byte)v.Priority);
                h.MixByte(v.IsOpen);
                h.MixByte((byte)v.InjectedFluid);
                h.MixInt32(v.SegmentId);
            }
            h.MixInt32(Vehicles.Count);
            for (int i = 0; i < Vehicles.Count; i++)
            {
                h.MixUInt32(Vehicles.Entities[i].Raw);
                ref readonly VehicleComponent v = ref Vehicles.Data[i];
                h.MixFloat(v.Fuel);
                h.MixByte(v.Active);
                h.MixFloat(v.TilesCleared);
            }
        }

        return h.Value;
    }
}
