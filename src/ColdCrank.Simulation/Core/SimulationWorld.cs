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

    // M2 + RCT individual NPC pools
    public readonly ComponentPool<ChemicalPlantComponent> ChemicalPlants = new(32, 8);
    public readonly ComponentPool<HospitalComponent> Hospitals = new(32, 8);
    public readonly ComponentPool<TrainingCenterComponent> TrainingCenters = new(32, 8);
    public readonly ComponentPool<CitizenProfileComponent> CitizenProfiles = new(1024, 128);

    // M3 RTS combat, ruins, chemical fire, dual factories & milestones
    public readonly ComponentPool<RubbleComponent> Rubbles = new(256, 32);
    public readonly ComponentPool<ChemicalFireComponent> ChemicalFires = new(64, 16);
    public readonly ComponentPool<CombatUnitComponent> CombatUnits = new(512, 64);
    public readonly ComponentPool<DualFactoryComponent> DualFactories = new(32, 8);
    public StrategicMilestonesState Milestones;

    // M5 Tier 3 warfare, Armored Trains, Artillery, 3 Rival factions & Pragmatic Diplomacy
    public readonly ComponentPool<M5UnitKindComponent> M5UnitKinds = new(256, 32);
    public readonly ComponentPool<ArmoredTrainComponent> ArmoredTrains = new(16, 8);
    public readonly ComponentPool<ArtilleryComponent> Artilleries = new(32, 8);
    public readonly ComponentPool<DiplomaticConvoyComponent> DiplomaticConvoys = new(32, 8);
    public readonly FactionDiplomacyState[] FactionDiplomacy = new FactionDiplomacyState[4];
    public M5MilestonesState M5Milestones;

    // M8 Infinite Procedural Frontier & Sandbox Victory/Defeat state
    public readonly bool IsM8Enabled;
    public byte MatchOutcome;
    public byte EndlessContinueAccepted;
    public int StreamedFrontierChunks;

    public readonly CityEconomyState Economy = new();
    public readonly PipelineNetworkGraph PipelineGraph = new();
    public readonly ClimateState Climate = new();
    public readonly AudioEventQueue AudioEvents = new();
    public readonly CombatVfxQueue CombatVfx = new();
    public readonly DistrictPolicy[] DistrictPolicies = new DistrictPolicy[8];
    public readonly ChunkManager Chunks;
    public readonly SimSnapshot Snapshot = new(1280);
    public readonly ulong Seed;
    public readonly bool IsM1Enabled;
    public readonly bool IsM2Enabled;
    public readonly bool IsM3Enabled;
    public readonly bool IsM5Enabled;

    private FixedRng _simRng;
    internal FixedRng SimRng
    {
        get => _simRng;
        set => _simRng = value;
    }
    public float AmbientTempC { get; private set; } = -15f;

    public SimulationWorld(ulong seed, bool enableM1 = false, bool enableM2 = false, bool enableM3 = false, bool enableM5 = false, bool enableM8 = false)
    {
        Seed = seed;
        Chunks = new ChunkManager(seed);
        IsM8Enabled = enableM8;
        IsM5Enabled = enableM5 || enableM8;
        IsM3Enabled = enableM3 || IsM5Enabled;
        IsM2Enabled = enableM2 || IsM3Enabled;
        IsM1Enabled = enableM1 || IsM2Enabled;
        _simRng = new FixedRng(FixedRng.SplitMix64(seed ^ 0xA5A55A5A3C3CC3C3UL));
        for (int i = 0; i < DistrictPolicies.Length; i++)
        {
            DistrictPolicies[i] = new DistrictPolicy { DistrictId = i };
        }
        for (int f = 0; f < FactionDiplomacy.Length; f++)
        {
            FactionDiplomacy[f] = new FactionDiplomacyState
            {
                Faction = (RivalFactionId)f,
                Status = DiplomacyStatus.Hostile,
                Standing = 0,
                OutpostEntity = EntityId.None,
            };
        }
    }

    internal void SetAmbientTempInternal(float tempCelsius)
    {
        if (MathF.Abs(AmbientTempC - tempCelsius) > 0.0001f)
        {
            AmbientTempC = tempCelsius;
            Chunks.MarkAllThermalDirty();
        }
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
            if (Clock.Tick > 0 && (Clock.Tick % SimConstants.TicksPerShift) == 0)
            {
                AudioEvents.Emit(Clock.CurrentShift == ShiftPhase.Day ? AudioCueKind.ShiftWhistleDay : AudioCueKind.ShiftWhistleNight, Clock.Tick);
            }
            Economy.ClearAlerts();
            const float dt = SimConstants.FixedDeltaSeconds;
            if (IsM2Enabled)
            {
                ClimateAndForecastSystem.Step(this, dt);
            }
            CitizenRoutineSystem.Step(this, dt);
            PipelineFluidSystem.Step(this, dt);
            ProductionAndThermalSystem.Step(this, dt);
            if (IsM2Enabled)
            {
                HospitalAndTrainingSystem.Step(this, dt);
            }
            SnowplowVehicleSystem.Step(this, dt);
            if (IsM3Enabled)
            {
                VisibilityAndRadarSystem.Step(this, dt);
                RivalNomadAISystem.Step(this, dt);
                if (IsM5Enabled)
                {
                    M5WarfareAndDiplomacySystem.Step(this, dt);
                }
                CombatAndDestructionSystem.Step(this, dt);
                if (IsM8Enabled)
                {
                    InfiniteFrontierSystem.Step(this);
                }
            }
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
                    Climate.ManualTempOverride = IsM2Enabled ? (byte)1 : (byte)0;
                    if (MathF.Abs(AmbientTempC - cmd.Float0) > 0.0001f)
                    {
                        AmbientTempC = cmd.Float0;
                        Chunks.MarkAllThermalDirty();
                    }
                    break;

                case SimCommandKind.SetDistrictBlizzardPolicy:
                {
                    int d = cmd.Arg0;
                    if (d >= 0 && d < DistrictPolicies.Length && cmd.Flag0 <= 1)
                    {
                        DistrictPolicies[d].BlizzardProtocol = (BlizzardProtocol)cmd.Flag0;
                        if (DistrictPolicies[d].BlizzardProtocol == BlizzardProtocol.Manual)
                        {
                            DistrictPolicies[d].AutoPurgeTriggered = 0;
                        }
                    }
                    break;
                }

                case SimCommandKind.SetClimateAutoSchedule:
                    Climate.AutoScheduleEnabled = cmd.Flag0;
                    if (cmd.Flag0 != 0)
                    {
                        Climate.ManualTempOverride = 0;
                    }
                    break;

                case SimCommandKind.TriggerEngineerPurge:
                {
                    if (!IsM2Enabled) break;
                    EntityId requested = cmd.Arg0 != 0 ? new EntityId((uint)cmd.Arg0) : EntityId.None;
                    DispatchEngineerPurge(requested);
                    break;
                }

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
                {
                    EntityId re = new((uint)cmd.Arg0);
                    if (Rubbles.Has(re) && cmd.Flag0 <= 2)
                    {
                        Rubbles.GetRef(re).Destiny = (RuinDestiny)cmd.Flag0;
                    }
                    break;
                }
                case SimCommandKind.SetDistrictRuinPolicy:
                {
                    int d = cmd.Arg0;
                    if (d >= 0 && d < DistrictPolicies.Length && cmd.Flag0 <= 2)
                    {
                        DistrictPolicies[d].RuinPolicy = (RuinPolicy)cmd.Flag0;
                    }
                    break;
                }
                case SimCommandKind.OrderUnitMoveAttack:
                    IssueOrderToSelectedUnits(BitConverter.Int32BitsToSingle(cmd.Arg0), BitConverter.Int32BitsToSingle(cmd.Arg1));
                    break;
                case SimCommandKind.ToggleMilitia:
                    ToggleEmergencyMilitia();
                    break;
                case SimCommandKind.ToggleDualFactoryRetool:
                {
                    EntityId df = new((uint)cmd.Arg0);
                    if (DualFactories.Has(df))
                    {
                        DualFactories.GetRef(df).IsRetooling = 1;
                        DualFactories.GetRef(df).RetoolProgress = 0f;
                    }
                    break;
                }
                case SimCommandKind.SpawnNomadRaid:
                    if (IsM3Enabled) RivalNomadAISystem.SpawnRaidWave(this, -32f, -6f);
                    break;
                case SimCommandKind.DiplomacyAction:
                    if (IsM5Enabled) M5WarfareAndDiplomacySystem.IssueDiplomacyAction(this, (byte)cmd.Arg0, cmd.Flag0);
                    break;
                case SimCommandKind.ToggleArtilleryFireOnBlip:
                {
                    EntityId ae = new((uint)cmd.Arg0);
                    if (Artilleries.Has(ae)) Artilleries.GetRef(ae).FireOnRadarBlip = cmd.Flag0;
                    break;
                }
                case SimCommandKind.CaptureRivalOutpost:
                    if (IsM5Enabled) M5WarfareAndDiplomacySystem.CaptureOutpostIntact(this, new EntityId((uint)cmd.Arg0));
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
                IsHeated = kind == VisualKind.BuildingHeatedPipe ? (byte)1 : (byte)0,
                IsGelified = 0,
            });
        }

        if (def.TankCapacity > 0f)
        {
            float startVol = kind switch
            {
                VisualKind.BuildingReserveTank => def.TankCapacity * 0.78f,
                VisualKind.BuildingRefinery => 35f,
                VisualKind.BuildingAdditiveRefinery => 30f,
                VisualKind.BuildingBoiler => 40f,
                VisualKind.BuildingExpeditionCore => 55f,
                VisualKind.BuildingSnowplowGarage => 40f,
                _ => def.TankCapacity * 0.65f,
            };
            DieselReservoirs.Add(id, new DieselReservoir
            {
                CurrentVolume = startVol,
                MaxVolume = def.TankCapacity,
                Fluid = kind == VisualKind.BuildingAdditiveRefinery ? FluidType.AdditiveDiesel : FluidType.CommonDiesel,
                ConsumptionPerSecond = def.DieselConsumePerSec,
                CountdownSeconds = def.DieselConsumePerSec > 0f ? startVol / def.DieselConsumePerSec : 999f,
            });
        }

        if (def.RequiredWorkers > 0 || def.RequiredDrivers > 0 || (IsM2Enabled && def.RequiredEngineers > 0))
        {
            ShiftSchedules.Add(id, new ShiftSchedule
            {
                Mode = def.DefaultShiftMode,
                RequiredWorkers = def.RequiredWorkers,
                RequiredDrivers = def.RequiredDrivers,
                RequiredEngineers = IsM2Enabled ? def.RequiredEngineers : (byte)0,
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
                    HeatOutput = IsM2Enabled ? 42f : def.HeatOutput,
                    RadiusTiles = IsM2Enabled ? 9 : def.HeatRadius,
                    Active = 1,
                };
                HeatEmitters.Add(id, emitter);
                Chunks.MarkThermalDirtyInRadius(tileX, tileY, emitter.RadiusTiles);
                break;
            }
            case VisualKind.BuildingBoiler:
                if (IsM2Enabled && HeatEmitters.Has(id))
                {
                    ref HeatEmitterComponent be = ref HeatEmitters.GetRef(id);
                    be.HeatOutput = 68f;
                    be.RadiusTiles = 18;
                    Chunks.MarkThermalDirtyInRadius(tileX, tileY, be.RadiusTiles);
                }
                break;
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
            case VisualKind.BuildingChemicalPlant:
                ChemicalPlants.Add(id, new ChemicalPlantComponent
                {
                    BaseYieldPerSecond = def.ChemicalsProducePerSec,
                    RemainingRichness = 500f,
                    InitialRichness = 500f,
                    ResidualFloorFraction = 0.20f,
                });
                break;
            case VisualKind.BuildingHospital:
                Hospitals.Add(id, new HospitalComponent
                {
                    BedCapacity = 8,
                    OccupiedBeds = 0,
                    IsHeated = 1,
                    TreatedCount = 0,
                });
                break;
            case VisualKind.BuildingTechSchool:
                TrainingCenters.Add(id, new TrainingCenterComponent
                {
                    TargetClass = CitizenClass.Engineer,
                    TrainDurationSeconds = 40f,
                    TraineeEntity = EntityId.None,
                });
                break;
            case VisualKind.BuildingDrivingCenter:
                TrainingCenters.Add(id, new TrainingCenterComponent
                {
                    TargetClass = CitizenClass.Driver,
                    TrainDurationSeconds = 28f,
                    TraineeEntity = EntityId.None,
                });
                break;
            case VisualKind.BuildingBarracks:
                TrainingCenters.Add(id, new TrainingCenterComponent
                {
                    TargetClass = CitizenClass.Soldier,
                    TrainDurationSeconds = 32f,
                    TraineeEntity = EntityId.None,
                });
                break;
            case VisualKind.BuildingDualFactory:
                DualFactories.Add(id, new DualFactoryComponent { MilitaryMode = 1, IsRetooling = 0 });
                break;
            case VisualKind.BuildingBunker:
                if (IsM3Enabled)
                {
                    CombatUnits.Add(id, new CombatUnitComponent
                    {
                        FactionId = 0, IsMilitarySelectable = 1, MaxHp = 100f, CurrentHp = 100f,
                        AttackDamage = 16f, AttackRange = 16f, AttackCooldown = 0.7f, Ammo = 36f, MaxAmmo = 48f, InCover = 1,
                    });
                }
                break;
        }
    }

    public EntityId SpawnHalfTrack(float x, float y, byte factionId = 0)
    {
        EntityId id = Entities.Create();
        Transforms.Add(id, new SimTransform2D { PrevX = x, PrevY = y, CurrX = x, CurrY = y });
        Vehicles.Add(id, new VehicleComponent
        {
            Fuel = 60f, MaxFuel = 60f, FuelType = FluidType.AdditiveDiesel, Active = 1, Speed = 5.2f, EngineState = ColdCrankState.Running,
        });
        CombatUnits.Add(id, new CombatUnitComponent
        {
            FactionId = factionId, IsMilitarySelectable = 1, MaxHp = 140f, CurrentHp = 140f,
            AttackDamage = 14f, AttackRange = 15f, AttackCooldown = 0.65f, Ammo = 32f, MaxAmmo = 48f,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(cc);
        return id;
    }

    public EntityId SpawnRubbleTractor(float x, float y)
    {
        EntityId id = Entities.Create();
        Transforms.Add(id, new SimTransform2D { PrevX = x, PrevY = y, CurrX = x, CurrY = y });
        Vehicles.Add(id, new VehicleComponent
        {
            Fuel = 50f, MaxFuel = 50f, FuelType = FluidType.AdditiveDiesel, Active = 1, Speed = 4.5f, EngineState = ColdCrankState.Running,
        });
        CombatUnits.Add(id, new CombatUnitComponent
        {
            FactionId = 0, IsMilitarySelectable = 0, MaxHp = 110f, CurrentHp = 110f,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(cc);
        return id;
    }

    public EntityId SpawnNomadRaider(float x, float y, FluidType fuelType)
    {
        EntityId id = Entities.Create();
        Transforms.Add(id, new SimTransform2D { PrevX = x, PrevY = y, CurrX = x, CurrY = y });
        Vehicles.Add(id, new VehicleComponent
        {
            Fuel = 45f, MaxFuel = 45f, FuelType = fuelType, Active = 1, Speed = 5.0f, EngineState = ColdCrankState.Running,
        });
        CombatUnits.Add(id, new CombatUnitComponent
        {
            FactionId = 1, IsMilitarySelectable = 0, MaxHp = 75f, CurrentHp = 75f,
            AttackDamage = 10f, AttackRange = 12f, AttackCooldown = 0.9f, Ammo = 24f, MaxAmmo = 24f,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(cc);
        return id;
    }

    public int BoxSelectUnits(float x0, float z0, float x1, float z1, bool civilMode)
    {
        float minX = MathF.Min(x0, x1);
        float maxX = MathF.Max(x0, x1);
        float minZ = MathF.Min(z0, z1);
        float maxZ = MathF.Max(z0, z1);
        int selected = 0;

        ReadOnlySpan<EntityId> entities = CombatUnits.Entities;
        Span<CombatUnitComponent> units = CombatUnits.Data;
        for (int i = 0; i < entities.Length; i++)
        {
            units[i].IsSelected = 0;
            if (units[i].FactionId != 0) continue;
            bool matchClass = civilMode ? units[i].IsMilitarySelectable == 0 : units[i].IsMilitarySelectable != 0;
            if (!matchClass) continue;

            ref readonly SimTransform2D tr = ref Transforms.GetRef(entities[i]);
            if (tr.CurrX >= minX && tr.CurrX <= maxX && tr.CurrY >= minZ && tr.CurrY <= maxZ)
            {
                units[i].IsSelected = 1;
                selected++;
            }
        }
        return selected;
    }

    public void SaveControlGroup(int groupIndex)
    {
        if (groupIndex is < 1 or > 9) return;
        ushort bit = (ushort)(1 << groupIndex);
        Span<CombatUnitComponent> units = CombatUnits.Data;
        for (int i = 0; i < units.Length; i++)
        {
            if (units[i].IsSelected != 0) units[i].ControlGroupMask |= bit;
            else units[i].ControlGroupMask &= (ushort)~bit;
        }
    }

    public int RecallControlGroup(int groupIndex)
    {
        if (groupIndex is < 1 or > 9) return 0;
        ushort bit = (ushort)(1 << groupIndex);
        int count = 0;
        Span<CombatUnitComponent> units = CombatUnits.Data;
        for (int i = 0; i < units.Length; i++)
        {
            if ((units[i].ControlGroupMask & bit) != 0 && units[i].FactionId == 0)
            {
                units[i].IsSelected = 1;
                count++;
            }
            else
            {
                units[i].IsSelected = 0;
            }
        }
        return count;
    }

    public void IssueOrderToSelectedUnits(float wx, float wz)
    {
        Span<CombatUnitComponent> units = CombatUnits.Data;
        ReadOnlySpan<EntityId> entities = CombatUnits.Entities;
        int offset = 0;
        for (int i = 0; i < entities.Length; i++)
        {
            if (units[i].FactionId != 0 || units[i].IsSelected == 0 || Buildings.Has(entities[i])) continue;
            units[i].MoveOrderX = wx + ((offset % 3) - 1) * 1.4f;
            units[i].MoveOrderY = wz + ((offset / 3) - 0.5f) * 1.4f;
            units[i].HasMoveOrder = 1;
            offset++;
        }
    }

    public void ToggleEmergencyMilitia()
    {
        if (Economy.MilitiaCount > 0)
        {
            // Demobilize back to civilian Worker pool.
            ReadOnlySpan<EntityId> cEntities = Citizens.Entities;
            for (int i = 0; i < cEntities.Length; i++)
            {
                ref CitizenComponent cit = ref Citizens.GetRef(cEntities[i]);
                if (cit.IsMilitia == 0) continue;
                cit.IsMilitia = 0;
                CombatUnits.Remove(cEntities[i]);
            }
            Economy.MilitiaCount = 0;
            return;
        }

        // Mobilize up to 4 Workers as emergency Militia!
        int mobilized = 0;
        ReadOnlySpan<EntityId> entities = Citizens.Entities;
        for (int i = 0; i < entities.Length && mobilized < 4; i++)
        {
            EntityId cid = entities[i];
            ref CitizenComponent cit = ref Citizens.GetRef(cid);
            if (cit.Class != CitizenClass.Worker || cit.IsMilitia != 0) continue;
            cit.IsMilitia = 1;
            CombatUnits.Add(cid, new CombatUnitComponent
            {
                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 60f, CurrentHp = 60f,
                AttackDamage = 6f, AttackRange = 10f, AttackCooldown = 1.0f, Ammo = 16f, MaxAmmo = 20f,
            });
            mobilized++;
        }
        Economy.MilitiaCount = mobilized;
    }

    public void PopulateM3FullSliceScenario()
    {
        PopulateM2BlizzardScenario();
        Economy.Ammo = 90f;
        Economy.Steel = 210f;

        // Add Tier 2/3 military & dual-production buildings snapped to exact 6x6 square lots!
        SpawnBuilding(-24, -12, (ushort)VisualKind.BuildingBarracks, districtId: 0);
        SpawnBuilding(-24, 6, (ushort)VisualKind.BuildingMilitiaArmory, districtId: 0);
        EntityId ammoFac = SpawnBuilding(-12, 6, (ushort)VisualKind.BuildingAmmoFactory, districtId: 0);
        EntityId dualFac = SpawnBuilding(-6, 6, (ushort)VisualKind.BuildingDualFactory, districtId: 0);
        SpawnBuilding(-29, -1, (ushort)VisualKind.BuildingBunker, districtId: 0);
        SpawnBuilding(-29, -11, (ushort)VisualKind.BuildingBunker, districtId: 0);

        // Armed Half-Track patrolling west + Rubble Tractor standing by.
        SpawnHalfTrack(-16f, -3f, factionId: 0);
        SpawnRubbleTractor(-6f, 2f);

        // Upgrade existing Soldiers into selectable infantry squads + add 4 extra Soldiers & 2 extra Drivers!
        EntityId home = FindBuildingAtTile(12, 6, 2);
        // Assign dedicated crews to AmmoFactory & DualFactory so the Chemicals dilemma (Invariant #5) runs from Tick 0!
        void StaffUnit(EntityId wp, float x, float y, CitizenClass cls, ShiftPhase shift, RoutinePhase phase)
        {
            EntityId cid = SpawnCitizen(x, y, cls);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = wp, AssignedShift = shift, Phase = phase });
        }
        StaffUnit(ammoFac, -12f, 6f, CitizenClass.Worker, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(ammoFac, -12f, 6f, CitizenClass.Worker, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(ammoFac, -12f, 6f, CitizenClass.Engineer, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(ammoFac, 12f, 6f, CitizenClass.Engineer, ShiftPhase.Night, RoutinePhase.AtHome);
        StaffUnit(dualFac, -6f, 6f, CitizenClass.Worker, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(dualFac, -6f, 6f, CitizenClass.Engineer, ShiftPhase.Day, RoutinePhase.Working);
        ReadOnlySpan<EntityId> cEntities = Citizens.Entities;
        for (int i = 0; i < cEntities.Length; i++)
        {
            if (Citizens.GetRef(cEntities[i]).Class == CitizenClass.Soldier && !CombatUnits.Has(cEntities[i]))
            {
                CombatUnits.Add(cEntities[i], new CombatUnitComponent
                {
                    FactionId = 0, IsMilitarySelectable = 1, MaxHp = 80f, CurrentHp = 80f,
                    AttackDamage = 9f, AttackRange = 13f, AttackCooldown = 0.85f, Ammo = 24f, MaxAmmo = 30f,
                });
                Transforms.GetRef(cEntities[i]).CurrX = -18f + (i % 4) * 1.4f;
                Transforms.GetRef(cEntities[i]).CurrY = -4f + ((i % 2) * 2.0f);
            }
        }
        for (int s = 0; s < 4; s++)
        {
            EntityId sid = SpawnCitizen(-21f + (s * 1.2f), -6f, CitizenClass.Soldier);
            CitizenRoutines.Add(sid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
            CombatUnits.Add(sid, new CombatUnitComponent
            {
                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 80f, CurrentHp = 80f,
                AttackDamage = 9f, AttackRange = 13f, AttackCooldown = 0.85f, Ammo = 24f, MaxAmmo = 30f,
            });
        }
        for (int d = 0; d < 2; d++)
        {
            EntityId did = SpawnCitizen(-6f + (d * 2f), -3f, CitizenClass.Driver);
            CitizenRoutines.Add(did, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        // Add 2 extra Workers for AmmoFactory & DualFactory.
        for (int w = 0; w < 2; w++)
        {
            EntityId wid = SpawnCitizen(-2f + w, 5f, CitizenClass.Worker);
            CitizenRoutines.Add(wid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        PipelineGraph.RefreshTopology(this);
        UpdateThermalGrids();
        VisibilityAndRadarSystem.Step(this, 0f);
        SyncInitialM1Telemetry();
        ExportSnapshot();
    }

    public EntityId SpawnMediumTank(float x, float y, byte factionId = 0)
    {
        EntityId id = Entities.Create();
        Transforms.Add(id, new SimTransform2D { PrevX = x, PrevY = y, CurrX = x, CurrY = y });
        Vehicles.Add(id, new VehicleComponent
        {
            Fuel = 80f, MaxFuel = 80f, FuelType = FluidType.AdditiveDiesel, Active = 1, Speed = 4.0f, EngineState = ColdCrankState.Running,
        });
        CombatUnits.Add(id, new CombatUnitComponent
        {
            FactionId = factionId, IsMilitarySelectable = factionId == 0 ? (byte)1 : (byte)0, MaxHp = 220f, CurrentHp = 220f,
            AttackDamage = 26f, AttackRange = 18f, AttackCooldown = 1.4f, Ammo = 24f, MaxAmmo = 32f,
        });
        M5UnitKinds.Add(id, new M5UnitKindComponent
        {
            Kind = factionId == 2 ? VisualKind.VehicleTrenchTank : VisualKind.VehicleMediumTank,
            Faction = (RivalFactionId)factionId,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(cc);
        return id;
    }

    public EntityId SpawnArtillery(float x, float y, byte factionId = 0, bool fireOnRadarBlip = true)
    {
        EntityId id = Entities.Create();
        Transforms.Add(id, new SimTransform2D { PrevX = x, PrevY = y, CurrX = x, CurrY = y });
        Vehicles.Add(id, new VehicleComponent
        {
            Fuel = 60f, MaxFuel = 60f, FuelType = FluidType.AdditiveDiesel, Active = 1, Speed = 2.6f, EngineState = ColdCrankState.Running,
        });
        CombatUnits.Add(id, new CombatUnitComponent
        {
            FactionId = factionId, IsMilitarySelectable = factionId == 0 ? (byte)1 : (byte)0, MaxHp = 130f, CurrentHp = 130f,
            AttackDamage = 0f, AttackRange = 32f, AttackCooldown = 4.0f, Ammo = 18f, MaxAmmo = 24f,
        });
        Artilleries.Add(id, new ArtilleryComponent
        {
            FactionId = factionId,
            FireOnRadarBlip = fireOnRadarBlip ? (byte)1 : (byte)0,
            DispersionRadius = 3.2f,
            AmmoPerSalvo = 3.0f,
            SalvoCooldown = 4.0f,
            SalvoTimer = 0.5f,
        });
        M5UnitKinds.Add(id, new M5UnitKindComponent
        {
            Kind = VisualKind.VehicleArtillery,
            Faction = (RivalFactionId)factionId,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(cc);
        return id;
    }

    public EntityId SpawnArmoredTrain(int startX, int railY, int minX, int maxX, byte factionId, FluidType fuelType = FluidType.AdditiveDiesel, bool isIncendiary = false)
    {
        EntityId id = Entities.Create();
        Transforms.Add(id, new SimTransform2D { PrevX = startX, PrevY = railY, CurrX = startX, CurrY = railY });
        Vehicles.Add(id, new VehicleComponent
        {
            Fuel = 140f, MaxFuel = 140f, FuelType = fuelType, Active = 1, Speed = 4.8f, EngineState = ColdCrankState.Running,
        });
        CombatUnits.Add(id, new CombatUnitComponent
        {
            FactionId = factionId, IsMilitarySelectable = factionId == 0 ? (byte)1 : (byte)0, MaxHp = 360f, CurrentHp = 360f,
            AttackDamage = 24f, AttackRange = 18f, AttackCooldown = 1.2f, Ammo = 48f, MaxAmmo = 60f,
        });
        ArmoredTrains.Add(id, new ArmoredTrainComponent
        {
            FactionId = factionId,
            RailMinX = minX,
            RailMaxX = maxX,
            RailY = railY,
            Direction = 1,
            CargoSteel = 25f,
            CargoDiesel = 40f,
            IsIncendiary = isIncendiary ? (byte)1 : (byte)0,
        });
        M5UnitKinds.Add(id, new M5UnitKindComponent
        {
            Kind = factionId == 3 ? VisualKind.VehicleConsortiumTrain : VisualKind.VehicleArmoredTrain,
            Faction = (RivalFactionId)factionId,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk(startX, railY);
        Chunks.GetOrCreateChunk(cc);
        return id;
    }

    public void LayRailLine(int minX, int maxX, int railY, byte factionId = 0)
    {
        for (int x = minX; x <= maxX; x++)
        {
            SpawnBuilding(x, railY, (ushort)VisualKind.BuildingRailTrack, districtId: factionId == 0 ? 0 : 1, factionId: factionId);
        }
    }

    public void PopulateM5FrontierWarScenario()
    {
        PopulateM3FullSliceScenario();
        Economy.Steel = 280f;
        Economy.Ammo = 135f;
        Economy.Chemicals = 95f;
        Economy.CommonDieselStored = 160f;
        Economy.AdditiveReservePool = 90f;

        // Player northern armored rail corridor (y = -18, x = -22..18) + Train Station + Player Armored Train.
        LayRailLine(-22, 18, -18, factionId: 0);
        SpawnBuilding(-14, -18, (ushort)VisualKind.BuildingTrainStation, districtId: 0, factionId: 0);
        SpawnArmoredTrain(0, -18, -22, 18, factionId: 0, FluidType.AdditiveDiesel, isIncendiary: false);

        // Player Tier 3 mobile force: Medium Tank framed along south boulevard + eastern defensive Bunkers on 6x6 lots + Artillery.
        SpawnBuilding(18, 6, (ushort)VisualKind.BuildingBunker, districtId: 0, factionId: 0);
        SpawnBuilding(18, -6, (ushort)VisualKind.BuildingBunker, districtId: 0, factionId: 0);
        EntityId heroTank = SpawnMediumTank(15.5f, 3.5f, factionId: 0);
        Transforms.GetRef(heroTank).RotationStep45 = 4; // Facing west down the south boulevard!
        SpawnArtillery(-10f, -12f, factionId: 0, fireOnRadarBlip: true);

        // Rival #2 — Trench State persistent outpost (east, factionId = 2) + Bunker + Trench Tank!
        EntityId trenchOutpost = SpawnBuilding(34, -18, (ushort)VisualKind.BuildingRivalOutpost, districtId: 2, factionId: 2);
        FactionDiplomacy[2].OutpostEntity = trenchOutpost;
        SpawnBuilding(29, -15, (ushort)VisualKind.BuildingBunker, districtId: 2, factionId: 2);
        EntityId trenchBunker = FindBuildingAtTile(29, -15, 1);
        if (trenchBunker.IsValid && CombatUnits.Has(trenchBunker))
        {
            CombatUnits.GetRef(trenchBunker).FactionId = 2;
        }
        SpawnMediumTank(28f, -13f, factionId: 2);

        // Rival #3 — Rail Consortium corridor (north, y = -28, x = -24..20) + Incendiary Armored Train!
        LayRailLine(-24, 20, -28, factionId: 3);
        SpawnArmoredTrain(-18, -28, -24, 20, factionId: 3, FluidType.AdditiveDiesel, isIncendiary: true);

        // Rival #1 — Nomad scouts positioned near western & northern frontier (triggers living-world skirmishes!).
        SpawnNomadRaider(-26f, -25f, FluidType.AdditiveDiesel);
        SpawnNomadRaider(-28f, -21f, FluidType.CommonDiesel);

        PipelineGraph.RefreshTopology(this);
        UpdateThermalGrids();
        VisibilityAndRadarSystem.Step(this, 0f);
        SyncInitialM1Telemetry();
        ExportSnapshot();
    }

    public void PopulateM8InfiniteFrontierScenario()
    {
        PopulateM5FrontierWarScenario();
        // Pre-mark core chunks populated so initial Zone 0 never double-spawns procedural camps on top of starter city.
        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        for (int i = 0; i < chunks.Count; i++)
        {
            if (chunks[i].Zone == WorldZone.Zone0Core)
            {
                chunks[i].IsPopulated = 1;
            }
        }
        InfiniteFrontierSystem.StreamFrontierAround(this, 0, 0);
        UpdateThermalGrids();
        ExportSnapshot();
    }

    public string BuildChunkDepositsSummary(int tileX, int tileY)
    {
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk(tileX, tileY);
        WorldChunk ch = Chunks.GetOrCreateChunk(cc);
        string zName = ch.Zone switch
        {
            WorldZone.Zone0Core => "Zone 0 · Core",
            WorldZone.Zone1IndustrialBelt => "Zone 1 · Industrial Belt",
            _ => "Zone 2+ · Deep Frontier",
        };
        return $"{zName} ({cc.X},{cc.Y}) | Oil {ch.OilDepositRichness} · Ore {ch.OreDepositRichness} · Chem {ch.ChemicalDepositRichness}";
    }

    public string BuildDiplomacySummary()
    {
        if (!IsM5Enabled) return string.Empty;
        string FName(int f) => f switch
        {
            1 => LocalizationTable.Get("SIM_FAC_NOMADS"),
            2 => LocalizationTable.Get("SIM_FAC_TRENCH"),
            3 => LocalizationTable.Get("SIM_FAC_CONSORTIUM"),
            _ => "Player",
        };
        string SName(DiplomacyStatus s) => s switch
        {
            DiplomacyStatus.Truce => LocalizationTable.Get("SIM_DIP_TRUCE"),
            DiplomacyStatus.Trade => LocalizationTable.Get("SIM_DIP_TRADE"),
            DiplomacyStatus.Subjugated => LocalizationTable.Get("SIM_DIP_SUBJUGATED"),
            _ => LocalizationTable.Get("SIM_DIP_HOSTILE"),
        };
        System.Text.StringBuilder sb = new(256);
        for (int f = 1; f <= 3; f++)
        {
            ref readonly FactionDiplomacyState d = ref FactionDiplomacy[f];
            if (f > 1) sb.Append('\n');
            sb.Append(FName(f)).Append(": ").Append(SName(d.Status));
            if (d.TruceRemainingSeconds > 0.5f)
            {
                sb.Append(" (").Append((int)d.TruceRemainingSeconds).Append("s)");
            }
            sb.Append(" | ").Append(LocalizationTable.Get("SIM_DIP_DEALS")).Append(':').Append(d.DealsCompleted);
        }
        sb.Append('\n').Append(LocalizationTable.Get("SIM_M5_CONVOYS")).Append(':').Append(DiplomaticConvoys.Count)
          .Append(" | ").Append(LocalizationTable.Get("SIM_M5_REFUGEES")).Append(':').Append(M5Milestones.TotalRefugeesAbsorbed)
          .Append(" | ").Append(LocalizationTable.Get("SIM_M5_SALVOS")).Append(':').Append(M5Milestones.TotalArtillerySalvos);
        return sb.ToString();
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

    private static bool IsLinearInfra(ushort defId) =>
        defId == (ushort)VisualKind.BuildingPipe
        || defId == (ushort)VisualKind.BuildingValve
        || defId == (ushort)VisualKind.BuildingHeatedPipe
        || defId == (ushort)VisualKind.BuildingRailTrack;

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

        bool aLin = IsLinearInfra(defId);
        ReadOnlySpan<EntityId> entities = Buildings.Entities;
        for (int i = 0; i < entities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref Transforms.GetRef(entities[i]);
            bool bLin = IsLinearInfra(Buildings.GetRef(entities[i]).DefId);
            int minClearance = (aLin && bLin) ? 1 : (aLin || bLin) ? 2 : 4;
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

        // Symmetric 6x6 modular square lot grid (6-tile lot pitch = exact ConnectManhattanMax for razor-straight 90-degree pipes!)
        // Producer Segment (West of Main Valve at (-9, -6))
        EntityId oilWell = SpawnBuilding(-24, -6, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        SpawnBuilding(-18, -6, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId refinery = SpawnBuilding(-12, -6, (ushort)VisualKind.BuildingRefinery, districtId: 0);

        // Main Isolation Valve centered on street x=-9 bridging Producer <-> District Segment
        SpawnBuilding(-9, -6, (ushort)VisualKind.BuildingValve, districtId: 0);

        // District Segment (East of valve) — 6x6 square blocks framed by 3-tile Grand Boulevards & symmetric cross-streets!
        SpawnBuilding(-6, -6, (ushort)VisualKind.BuildingReserveTank, districtId: 0);
        // Unobstructed Grand N-S Boulevard (x=-1..1) overhead pipe bridge curb towers
        SpawnBuilding(-3, -6, (ushort)VisualKind.BuildingPipe, districtId: 0);
        SpawnBuilding(3, -6, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId boiler = SpawnBuilding(6, -6, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        SpawnBuilding(6, -12, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId core = SpawnBuilding(12, -12, (ushort)VisualKind.BuildingExpeditionCore, districtId: 0);
        EntityId greenhouse = SpawnBuilding(6, 0, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        EntityId canteen = SpawnBuilding(6, 6, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        EntityId foundry = SpawnBuilding(-6, 0, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        SpawnBuilding(-6, 2, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId garage = SpawnBuilding(-6, -12, (ushort)VisualKind.BuildingSnowplowGarage, districtId: 0);

        // Position starter Snowplow prominently at Grand Boulevard intersection heading east.
        if (Vehicles.Count > 0)
        {
            EntityId plowId = Vehicles.Entities[0];
            ref SimTransform2D ptr = ref Transforms.GetRef(plowId);
            ptr.PrevX = 0.5f; ptr.PrevY = -2.5f; ptr.CurrX = 0.5f; ptr.CurrY = -2.5f;
            ptr.RotationStep45 = 0;
        }

        // Housing blocks snapped to symmetric 6x6 lots inside Boiler's warm thermal core
        EntityId housing1 = SpawnBuilding(12, 6, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing2 = SpawnBuilding(12, 0, (ushort)VisualKind.BuildingHousing, districtId: 0);

        // Symmetric Road Grid framing every 6x6 city block (Grand E-W y=-4..-2, Grand N-S x=-1..1, South Promenade y=3, North y=-9, cross-streets x=-15,-9,9,15)
        for (int x = -27; x <= 21; x++) { SetRoadTile(x, -4, 2); SetRoadTile(x, -3, 2); SetRoadTile(x, -2, 2); }
        for (int y = -15; y <= 11; y++) { SetRoadTile(-1, y, 2); SetRoadTile(0, y, 2); SetRoadTile(1, y, 2); }
        for (int x = 2; x <= 21; x++) SetRoadTile(x, 3, 3);
        for (int x = -27; x <= -2; x++) SetRoadTile(x, 3, 1);
        for (int x = -27; x <= 18; x++) SetRoadTile(x, -9, 2);
        for (int y = -14; y <= 9; y++)
        {
            SetRoadTile(9, y, 2);
            SetRoadTile(15, y, 2);
            SetRoadTile(-15, y, 1);
            if (y != -6) SetRoadTile(-9, y, 1);
        }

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

        PipelineGraph.RefreshTopology(this);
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
        if (IsM2Enabled)
        {
            AttachCitizenProfile(id, citizenClass);
        }
        return id;
    }

    private void AttachCitizenProfile(EntityId id, CitizenClass cls)
    {
        uint nameSeed = ((uint)_simRng.NextUInt64());
        byte age = (byte)(21 + (int)(((uint)_simRng.NextUInt64()) % 36U));
        CitizenTraitFlags traits = CitizenTraitFlags.None;
        float coldMult = 1.0f;
        float hungerMult = 1.0f;
        float fatigueMult = 1.0f;
        float refusalFloor = 42f;

        uint roll = ((uint)_simRng.NextUInt64()) % 100U;
        if (roll < 24)
        {
            traits |= CitizenTraitFlags.ColdHardened;
            coldMult = 0.72f;
        }
        else if (roll < 46)
        {
            traits |= CitizenTraitFlags.ColdSensitive;
            coldMult = 1.38f;
        }

        uint roll2 = ((uint)_simRng.NextUInt64()) % 100U;
        if (roll2 < 22)
        {
            traits |= CitizenTraitFlags.IronStamina;
            fatigueMult = 0.70f;
        }
        else if (roll2 < 40)
        {
            traits |= CitizenTraitFlags.FastMetabolism;
            hungerMult = 1.32f;
        }
        else if (roll2 < 56)
        {
            traits |= CitizenTraitFlags.Stoic;
            refusalFloor = 28f;
        }
        else if (roll2 < 72)
        {
            traits |= CitizenTraitFlags.VocalCritic;
            refusalFloor = 58f;
        }

        if (cls == CitizenClass.Engineer && (((uint)_simRng.NextUInt64()) % 2U) == 0)
        {
            traits |= CitizenTraitFlags.Methodical;
        }
        if (age >= 45)
        {
            traits |= CitizenTraitFlags.Veteran;
            coldMult *= 0.92f;
            fatigueMult *= 0.92f;
        }

        CitizenProfileComponent prof = new()
        {
            NameSeed = nameSeed,
            AgeYears = age,
            Traits = traits,
            ColdToleranceMult = coldMult,
            HungerRateMult = hungerMult,
            FatigueRateMult = fatigueMult,
            MoraleRefusalFloor = refusalFloor,
        };
        prof.PushThought(CitizenThoughtKind.WarmAndContent, Clock.Tick, force: true);
        CitizenProfiles.Add(id, prof);
    }

    public void DispatchEngineerPurge(EntityId requestedTarget)
    {
        EntityId target = requestedTarget;
        if (!target.IsValid || !Entities.IsAlive(target))
        {
            target = CitizenRoutineSystem.FindNearestGelifiedTarget(this, 0f, 0f);
        }
        if (!target.IsValid)
        {
            return;
        }

        ReadOnlySpan<EntityId> cEntities = CitizenRoutines.Entities;
        Span<CitizenRoutineComponent> routines = CitizenRoutines.Data;
        int bestIdx = -1;
        bool bestWasReserve = false;

        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId cid = cEntities[i];
            if (Citizens.GetRef(cid).Class != CitizenClass.Engineer) continue;
            if (routines[i].Phase is RoutinePhase.Hospitalized or RoutinePhase.Training) continue;
            bool isReserve = !routines[i].WorkplaceEntity.IsValid || !Entities.IsAlive(routines[i].WorkplaceEntity);
            if (isReserve)
            {
                bestIdx = i;
                bestWasReserve = true;
                break;
            }
            if (bestIdx < 0)
            {
                bestIdx = i;
            }
        }

        if (bestIdx >= 0)
        {
            EntityId eng = cEntities[bestIdx];
            if (!bestWasReserve)
            {
                routines[bestIdx].WorkplaceEntity = EntityId.None;
            }
            routines[bestIdx].PurgeTargetEntity = target;
            routines[bestIdx].PurgeProgress = 0f;
            routines[bestIdx].Phase = RoutinePhase.PurgingColdCrank;
            if (CitizenProfiles.Has(eng))
            {
                CitizenProfiles.GetRef(eng).PushThought(CitizenThoughtKind.PurgingGelifiedPipe, Clock.Tick, force: true);
            }
        }
    }

    public EntityId FindSelectableEntityAtWorld(float wx, float wz)
    {
        float alpha = Clock.InterpolationAlpha;

        // 1. Citizens first (RCT-style easy clicking!)
        EntityId bestCit = EntityId.None;
        float bestCitDistSq = 1.6f * 1.6f;
        ReadOnlySpan<EntityId> cEntities = Citizens.Entities;
        for (int i = 0; i < cEntities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref Transforms.GetRef(cEntities[i]);
            float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
            float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
            float dSq = ((px - wx) * (px - wx)) + ((pz - wz) * (pz - wz));
            if (dSq < bestCitDistSq)
            {
                bestCitDistSq = dSq;
                bestCit = cEntities[i];
            }
        }
        if (bestCit.IsValid) return bestCit;

        // 2. Vehicles
        EntityId bestVeh = EntityId.None;
        float bestVehDistSq = 2.0f * 2.0f;
        ReadOnlySpan<EntityId> vEntities = Vehicles.Entities;
        for (int i = 0; i < vEntities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref Transforms.GetRef(vEntities[i]);
            float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
            float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
            float dSq = ((px - wx) * (px - wx)) + ((pz - wz) * (pz - wz));
            if (dSq < bestVehDistSq)
            {
                bestVehDistSq = dSq;
                bestVeh = vEntities[i];
            }
        }
        if (bestVeh.IsValid) return bestVeh;

        // 3. Buildings
        return FindBuildingAtTile((int)MathF.Floor(wx), (int)MathF.Floor(wz), 2);
    }

    public EntityId FindCitizenWithThought(CitizenThoughtKind kind)
    {
        ReadOnlySpan<EntityId> pEntities = CitizenProfiles.Entities;
        Span<CitizenProfileComponent> profiles = CitizenProfiles.Data;
        for (int i = 0; i < pEntities.Length; i++)
        {
            if (profiles[i].GetThoughtFromNewest(0) == kind)
            {
                return pEntities[i];
            }
        }
        return EntityId.None;
    }

    public void PopulateM2BlizzardScenario()
    {
        Economy.Steel = 160f;
        Economy.CrudeOil = 100f;
        Economy.RawFood = 36f;
        Economy.Chemicals = 45f;
        Economy.AdditiveReservePool = 60f;
        DistrictPolicies[0].BlizzardProtocol = BlizzardProtocol.Manual;

        // Symmetric 6x6 modular square lot grid (6-tile lot pitch = exact ConnectManhattanMax for razor-straight 90-degree pipes!)
        // Producer Segment (West of main valve (-9, -6))
        EntityId oilWell = SpawnBuilding(-24, -6, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        SpawnBuilding(-24, 0, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        SpawnBuilding(-18, -6, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId refinery = SpawnBuilding(-12, -6, (ushort)VisualKind.BuildingRefinery, districtId: 0);

        // Main Isolation Valve centered on street x=-9
        SpawnBuilding(-9, -6, (ushort)VisualKind.BuildingValve, districtId: 0);

        // Protected District Core (East of valve) — 6x6 square blocks framed by 3-tile Grand Boulevards & symmetric cross-streets!
        SpawnBuilding(-6, -6, (ushort)VisualKind.BuildingReserveTank, districtId: 0);
        // Unobstructed Grand N-S Boulevard (x=-1..1) overhead pipe bridge curb towers
        SpawnBuilding(-3, -6, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        SpawnBuilding(3, -6, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId boiler = SpawnBuilding(6, -6, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        SpawnBuilding(6, -12, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId core = SpawnBuilding(12, -12, (ushort)VisualKind.BuildingExpeditionCore, districtId: 0);
        EntityId greenhouse = SpawnBuilding(6, 0, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        EntityId canteen = SpawnBuilding(6, 6, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        EntityId foundry = SpawnBuilding(-6, 0, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        SpawnBuilding(-6, 2, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId garage = SpawnBuilding(-6, -12, (ushort)VisualKind.BuildingSnowplowGarage, districtId: 0);

        // Position starter Snowplow prominently at Grand Boulevard intersection heading east.
        if (Vehicles.Count > 0)
        {
            EntityId plowId = Vehicles.Entities[0];
            ref SimTransform2D ptr = ref Transforms.GetRef(plowId);
            ptr.PrevX = 0.5f; ptr.PrevY = -2.5f; ptr.CurrX = 0.5f; ptr.CurrY = -2.5f;
            ptr.RotationStep45 = 0;
        }

        // Tier 2 Structures (M2) snapped to exact 6x6 square lots!
        EntityId chemPlant = SpawnBuilding(-18, 0, (ushort)VisualKind.BuildingChemicalPlant, districtId: 0);
        EntityId addRefinery = SpawnBuilding(-12, 0, (ushort)VisualKind.BuildingAdditiveRefinery, districtId: 0);
        EntityId hospital = SpawnBuilding(12, 0, (ushort)VisualKind.BuildingHospital, districtId: 0);
        EntityId radar = SpawnBuilding(12, -6, (ushort)VisualKind.BuildingRadar, districtId: 0);
        EntityId techSchool = SpawnBuilding(-12, -12, (ushort)VisualKind.BuildingTechSchool, districtId: 0);
        EntityId driveCenter = SpawnBuilding(-18, -12, (ushort)VisualKind.BuildingDrivingCenter, districtId: 0);

        // Exposed Southern Branch in District 1 (isolated closed valve keeps it on Common Diesel -> real gelification & Engineer purge in Severe Blizzard!)
        EntityId southValve = SpawnBuilding(-18, 6, (ushort)VisualKind.BuildingValve, districtId: 1);
        Valves.GetRef(southValve).IsOpen = 0;
        Valves.GetRef(southValve).InjectedFluid = FluidType.CommonDiesel;
        SpawnBuilding(-18, 9, (ushort)VisualKind.BuildingPipe, districtId: 1);
        SpawnBuilding(-24, 9, (ushort)VisualKind.BuildingPipe, districtId: 1);

        // Housing blocks snapped to symmetric 6x6 lots inside Boiler's warm thermal core
        EntityId housing1 = SpawnBuilding(12, 6, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing2 = SpawnBuilding(18, 0, (ushort)VisualKind.BuildingHousing, districtId: 0);

        // Symmetric Road Grid framing every 6x6 city block (Grand E-W y=-4..-2, Grand N-S x=-1..1, South Promenade y=3, North y=-9, cross-streets x=-15,-9,9,15)
        for (int x = -27; x <= 21; x++) { SetRoadTile(x, -4, 2); SetRoadTile(x, -3, 2); SetRoadTile(x, -2, 2); }
        for (int y = -15; y <= 11; y++) { SetRoadTile(-1, y, 2); SetRoadTile(0, y, 2); SetRoadTile(1, y, 2); }
        for (int x = 2; x <= 21; x++) SetRoadTile(x, 3, 3);
        for (int x = -27; x <= -2; x++) SetRoadTile(x, 3, 1);
        for (int x = -27; x <= 18; x++) SetRoadTile(x, -9, 2);
        for (int y = -14; y <= 9; y++)
        {
            SetRoadTile(9, y, 2);
            SetRoadTile(15, y, 2);
            SetRoadTile(-15, y, 1);
            if (y != -6) SetRoadTile(-9, y, 1);
        }

        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        for (int c = 0; c < chunks.Count; c++)
        {
            SurfaceCell[] surface = chunks[c].Surface;
            for (int i = 0; i < surface.Length; i++)
            {
                if (surface[i].RoadTier is 1 or 2)
                {
                    surface[i].SnowDepth = 30;
                }
            }
            chunks[c].DirtySurface = true;
        }

        // Starter population: 60 citizens (40 Workers, 10 Engineers, 6 Drivers, 4 Soldiers) with individual RCT profiles!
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

        // Workers (40 total)
        AssignCrew(oilWell, CitizenClass.Worker, 2, 2);
        AssignCrew(refinery, CitizenClass.Worker, 3, 3);
        AssignCrew(boiler, CitizenClass.Worker, 2, 2);
        AssignCrew(greenhouse, CitizenClass.Worker, 2, 2);
        AssignCrew(canteen, CitizenClass.Worker, 1, 1);
        AssignCrew(foundry, CitizenClass.Worker, 3, 0);
        AssignCrew(garage, CitizenClass.Worker, 1, 1);
        AssignCrew(chemPlant, CitizenClass.Worker, 2, 2);
        AssignCrew(addRefinery, CitizenClass.Worker, 2, 2);
        // Reserve Workers (7 -> 33 + 7 = 40) walking visibly along main avenues!
        for (int i = 0; i < 7; i++)
        {
            float wx = -12f + (i * 4.2f);
            EntityId cid = SpawnCitizen(wx, -2.5f, CitizenClass.Worker);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = NextHome(), WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        // Engineers (10 total: Hospital 2+2, Radar 1+1, AddRefinery 1+1, ChemPlant 1+1)
        // Wait — 2+2+1+1+1+1+1+1 = 10; leave 0? Better give 12 Engineers? Keep 10: Hospital 1+1 (operational), Radar 1+1, AddRefinery 1+1, ChemPlant 1+1, 2 reserve (also TechSchool + active purge!).
        AssignCrew(hospital, CitizenClass.Engineer, 1, 1);
        AssignCrew(radar, CitizenClass.Engineer, 1, 1);
        AssignCrew(addRefinery, CitizenClass.Engineer, 1, 1);
        AssignCrew(chemPlant, CitizenClass.Engineer, 1, 1);
        for (int i = 0; i < 2; i++)
        {
            EntityId home = NextHome();
            EntityId cid = SpawnCitizen(2.0f + (i * 2.5f), -2.5f, CitizenClass.Engineer);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        // Drivers (6 total: Garage 1+1, DrivingCenter 1 day, 3 reserve)
        AssignCrew(garage, CitizenClass.Driver, 1, 1);
        AssignCrew(driveCenter, CitizenClass.Driver, 1, 0);
        for (int i = 0; i < 3; i++)
        {
            EntityId home = NextHome();
            EntityId cid = SpawnCitizen(-2.0f + (i * 3.0f), -2.5f, CitizenClass.Driver);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        // Soldiers (4 total)
        for (int i = 0; i < 4; i++)
        {
            EntityId home = NextHome();
            ref readonly SimTransform2D ht = ref Transforms.GetRef(home);
            EntityId cid = SpawnCitizen(ht.CurrX, ht.CurrY, CitizenClass.Soldier);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        }

        // Tally initial Day-shift staff presence so Radar starts operational (48h forecast) at Tick 0.
        ReadOnlySpan<EntityId> rtEntities = CitizenRoutines.Entities;
        Span<CitizenRoutineComponent> rtData = CitizenRoutines.Data;
        for (int i = 0; i < rtEntities.Length; i++)
        {
            if (rtData[i].Phase != RoutinePhase.Working || !rtData[i].WorkplaceEntity.IsValid || !ShiftSchedules.Has(rtData[i].WorkplaceEntity))
            {
                continue;
            }
            ref ShiftSchedule ws = ref ShiftSchedules.GetRef(rtData[i].WorkplaceEntity);
            CitizenClass cls = Citizens.GetRef(rtEntities[i]).Class;
            if (cls == CitizenClass.Driver) ws.PresentDrivers++;
            else if (cls == CitizenClass.Engineer) ws.PresentEngineers++;
            else ws.PresentWorkers++;
        }

        PipelineGraph.RefreshTopology(this);
        UpdateThermalGrids();
        ClimateAndForecastSystem.Step(this, 0f);
        SyncInitialM1Telemetry();
        ExportSnapshot();
    }

    private void UpdateClimateAndSnow()
    {
        if (AmbientTempC > -10f || (Clock.Tick % 10) != 0)
        {
            return;
        }

        byte increment = IsM2Enabled
            ? (byte)Math.Clamp((int)MathF.Ceiling(Climate.SnowfallRate), 1, 4)
            : (AmbientTempC <= -40f ? (byte)2 : (byte)1);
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
            ref readonly VehicleComponent v = ref Vehicles.GetRef(id);
            byte vKind = (byte)VisualKind.VehicleSnowplow;
            byte faction = 0;
            if (IsM3Enabled && CombatUnits.Has(id))
            {
                ref readonly CombatUnitComponent cu = ref CombatUnits.GetRef(id);
                faction = cu.FactionId;
                vKind = cu.FactionId != 0
                    ? (byte)VisualKind.VehicleNomadRaider
                    : (cu.IsMilitarySelectable != 0 ? (byte)VisualKind.VehicleHalfTrack : (byte)VisualKind.VehicleRubbleTractor);
            }
            Snapshot.Write(new RenderInstance
            {
                EntityRawId = id.Raw,
                PrevX = tr.PrevX,
                PrevY = tr.PrevY,
                CurrX = tr.CurrX,
                CurrY = tr.CurrY,
                RotationStep45 = tr.RotationStep45,
                VisualKind = vKind,
                StateColorCode = (v.Active == 0 || v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified) ? (byte)3 : v.FuelType == FluidType.AdditiveDiesel ? (byte)2 : (byte)1,
                FactionId = faction,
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

        if (IsM2Enabled)
        {
            Climate.MixIntoHash(ref h);
            Economy.MixM2IntoHash(ref h);
            for (int i = 0; i < DistrictPolicies.Length; i++)
            {
                h.MixByte((byte)DistrictPolicies[i].BlizzardProtocol);
                h.MixByte(DistrictPolicies[i].AutoPurgeTriggered);
            }
            h.MixInt32(PipeNodes.Count);
            for (int i = 0; i < PipeNodes.Count; i++)
            {
                h.MixUInt32(PipeNodes.Entities[i].Raw);
                ref readonly PipeNodeComponent pn = ref PipeNodes.Data[i];
                h.MixByte((byte)pn.CurrentFluid);
                h.MixByte(pn.IsGelified);
                h.MixFloat(pn.ThawProgress);
            }
            h.MixInt32(Hospitals.Count);
            for (int i = 0; i < Hospitals.Count; i++)
            {
                h.MixUInt32(Hospitals.Entities[i].Raw);
                ref readonly HospitalComponent hc = ref Hospitals.Data[i];
                h.MixByte(hc.OccupiedBeds);
                h.MixInt32(hc.TreatedCount);
            }
            h.MixInt32(TrainingCenters.Count);
            for (int i = 0; i < TrainingCenters.Count; i++)
            {
                h.MixUInt32(TrainingCenters.Entities[i].Raw);
                ref readonly TrainingCenterComponent tc = ref TrainingCenters.Data[i];
                h.MixFloat(tc.Progress);
                h.MixInt32(tc.TrainedCount);
            }
            h.MixInt32(ChemicalPlants.Count);
            for (int i = 0; i < ChemicalPlants.Count; i++)
            {
                h.MixUInt32(ChemicalPlants.Entities[i].Raw);
                h.MixFloat(ChemicalPlants.Data[i].RemainingRichness);
            }
            h.MixInt32(Vehicles.Count);
            for (int i = 0; i < Vehicles.Count; i++)
            {
                h.MixByte((byte)Vehicles.Data[i].EngineState);
                h.MixFloat(Vehicles.Data[i].ThawProgress);
            }
            h.MixInt32(CitizenProfiles.Count);
            for (int i = 0; i < CitizenProfiles.Count; i++)
            {
                h.MixUInt32(CitizenProfiles.Entities[i].Raw);
                ref readonly CitizenProfileComponent cp = ref CitizenProfiles.Data[i];
                h.MixUInt32(cp.NameSeed);
                h.MixByte(cp.AgeYears);
                h.MixUInt16((ushort)cp.Traits);
                h.MixByte(cp.RefusingDoubleShift);
                h.MixInt32(cp.MealsEaten);
                h.MixInt32(cp.HypothermiaEpisodes);
                h.MixInt32(cp.PurgesCompleted);
                h.MixByte((byte)cp.GetThoughtFromNewest(0));
            }
        }

        if (IsM3Enabled)
        {
            Economy.MixM3IntoHash(ref h);
            Milestones.MixIntoHash(ref h);
            h.MixInt32(Rubbles.Count);
            for (int i = 0; i < Rubbles.Count; i++)
            {
                h.MixUInt32(Rubbles.Entities[i].Raw);
                ref readonly RubbleComponent rb = ref Rubbles.Data[i];
                h.MixUInt16(rb.OriginalDefId);
                h.MixByte((byte)rb.Destiny);
                h.MixFloat(rb.ClearProgress);
                h.MixFloat(rb.RebuildProgress);
            }
            h.MixInt32(ChemicalFires.Count);
            for (int i = 0; i < ChemicalFires.Count; i++)
            {
                h.MixUInt32(ChemicalFires.Entities[i].Raw);
                h.MixFloat(ChemicalFires.Data[i].RemainingSeconds);
            }
            h.MixInt32(CombatUnits.Count);
            for (int i = 0; i < CombatUnits.Count; i++)
            {
                h.MixUInt32(CombatUnits.Entities[i].Raw);
                ref readonly CombatUnitComponent cu = ref CombatUnits.Data[i];
                h.MixByte(cu.FactionId);
                h.MixFloat(cu.CurrentHp);
                h.MixFloat(cu.Ammo);
                h.MixByte(cu.IsSelected);
                h.MixUInt16(cu.ControlGroupMask);
            }
            h.MixInt32(DualFactories.Count);
            for (int i = 0; i < DualFactories.Count; i++)
            {
                h.MixByte(DualFactories.Data[i].MilitaryMode);
                h.MixFloat(DualFactories.Data[i].RetoolProgress);
            }
        }

        if (IsM5Enabled)
        {
            M5Milestones.MixIntoHash(ref h);
            for (int f = 1; f <= 3; f++)
            {
                FactionDiplomacy[f].MixIntoHash(ref h);
            }
            h.MixInt32(M5UnitKinds.Count);
            for (int i = 0; i < M5UnitKinds.Count; i++)
            {
                h.MixUInt32(M5UnitKinds.Entities[i].Raw);
                h.MixByte((byte)M5UnitKinds.Data[i].Kind);
                h.MixByte((byte)M5UnitKinds.Data[i].Faction);
            }
            h.MixInt32(ArmoredTrains.Count);
            for (int i = 0; i < ArmoredTrains.Count; i++)
            {
                h.MixUInt32(ArmoredTrains.Entities[i].Raw);
                ref readonly ArmoredTrainComponent trn = ref ArmoredTrains.Data[i];
                h.MixByte(trn.FactionId);
                h.MixByte(trn.HaltedByBrokenRail);
                h.MixInt32(trn.HaltedRailTileX);
                h.MixByte((byte)trn.Direction);
            }
            h.MixInt32(Artilleries.Count);
            for (int i = 0; i < Artilleries.Count; i++)
            {
                h.MixUInt32(Artilleries.Entities[i].Raw);
                ref readonly ArtilleryComponent art = ref Artilleries.Data[i];
                h.MixByte(art.FireOnRadarBlip);
                h.MixFloat(art.SalvoTimer);
                h.MixInt32(art.TotalSalvosFired);
                h.MixInt32(art.TotalBlindBlipSalvos);
            }
            h.MixInt32(DiplomaticConvoys.Count);
            for (int i = 0; i < DiplomaticConvoys.Count; i++)
            {
                h.MixUInt32(DiplomaticConvoys.Entities[i].Raw);
                ref readonly DiplomaticConvoyComponent dc = ref DiplomaticConvoys.Data[i];
                h.MixByte((byte)dc.TargetFaction);
                h.MixByte(dc.ActionKind);
                h.MixByte(dc.Delivered);
            }
        }

        if (IsM8Enabled)
        {
            h.MixByte(MatchOutcome);
            h.MixByte(EndlessContinueAccepted);
            h.MixInt32(StreamedFrontierChunks);
        }

        return h.Value;
    }
}
