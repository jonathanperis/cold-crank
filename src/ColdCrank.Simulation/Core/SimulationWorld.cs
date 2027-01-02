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
    public byte IsSandboxMode;
    public byte MatchOutcome;
    public byte EndlessContinueAccepted;
    public int StreamedFrontierChunks;

    // Wave 3 game loop, progression, mortality, diplomacy & fleet production queue state
    public DifficultyMode Difficulty;
    public GameModeKind GameMode;
    public byte EnforceTechUnlocks;
    public byte EnforceDepositPlacement;
    public byte OnboardingStep;
    public int TotalCitizensDied;
    public float TotalTrainCargoDelivered;
    public int PopulationGrowthTimerTicks;
    public int RefugeeConvoyTimerTicks;
    public int WaveDirectorTimerTicks;
    public int EscalationLevel;
    public int NomadAppeasementCount;
    public EntityId NomadCampEntity;
    public byte RadioUltimatumActive;
    public byte RadioUltimatumFaction;
    public float RadioUltimatumSecondsLeft;
    public float CoreCollapseSeconds;
    public byte QueuedTrainCount;
    public EntityId QueuedTrainStationEntity;
    public float TrainBuildProgress;
    public byte BlizzardExposureObserved;
    public float MilitiaCooldownSeconds;

    public readonly CityEconomyState Economy = new();
    public readonly PipelineNetworkGraph PipelineGraph = new();
    public readonly SpatialCollisionGrid CollisionGrid = new();
    public readonly NavigationGrid Navigation = new();
    public readonly VisibilityRuntimeCache VisibilityCache = new();
    public int BuildingTopologyVersion { get; private set; }
    public int SolidBuildingVersion { get; private set; }
    public int SurfaceCostVersion { get; private set; }
    public int NavTopologyVersion => BuildingTopologyVersion + SurfaceCostVersion;
    public int BuildingRenderVersion { get; private set; }
    public int PipeRenderVersion { get; private set; }
    public int SurfaceRenderVersion { get; private set; }
    private bool _snapshotDirty = true;
    private bool _snowNavDirty;
    private int _techUnlockCacheVer = -1;
    private byte _techUnlockFlags;
    private byte[] _workforceScratch = new byte[6 * 256];
    internal Span<byte> GetWorkforceScratch(int sCount)
    {
        int need = sCount * 6;
        if (_workforceScratch.Length < need)
        {
            int cap = _workforceScratch.Length;
            while (cap < need) cap *= 2;
            _workforceScratch = new byte[cap];
        }
        Span<byte> span = _workforceScratch.AsSpan(0, need);
        span.Clear();
        return span;
    }

    private EntityId[] _steelDropoffs = new EntityId[16];
    private int _steelDropoffCount;
    private int _steelDropoffVer = -1;
    internal ReadOnlySpan<EntityId> GetSteelDropoffBuildings()
    {
        if (_steelDropoffVer == BuildingTopologyVersion)
        {
            return new ReadOnlySpan<EntityId>(_steelDropoffs, 0, _steelDropoffCount);
        }
        ReadOnlySpan<EntityId> bEntities = Buildings.Entities;
        Span<BuildingComponent> buildings = Buildings.Data;
        int n = 0;
        for (int i = 0; i < bEntities.Length; i++)
        {
            ref readonly BuildingComponent b = ref buildings[i];
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (b.DefId is not (
                (ushort)VisualKind.BuildingExpeditionCore or
                (ushort)VisualKind.BuildingTrainStation or
                (ushort)VisualKind.BuildingAmmoFactory or
                (ushort)VisualKind.BuildingDualFactory))
            {
                continue;
            }
            if (n == _steelDropoffs.Length) Array.Resize(ref _steelDropoffs, _steelDropoffs.Length * 2);
            _steelDropoffs[n++] = bEntities[i];
        }
        _steelDropoffCount = n;
        _steelDropoffVer = BuildingTopologyVersion;
        return new ReadOnlySpan<EntityId>(_steelDropoffs, 0, _steelDropoffCount);
    }

    private int[] _thermalEmitterEx = new int[32];
    private int[] _thermalEmitterEy = new int[32];
    private int[] _thermalEmitterR = new int[32];
    private float[] _thermalEmitterHeat = new float[32];

    internal byte GetTechUnlockFlags()
    {
        if (_techUnlockCacheVer == BuildingTopologyVersion)
        {
            return _techUnlockFlags;
        }
        byte mask = 0;
        ReadOnlySpan<EntityId> bEnts = Buildings.Entities;
        Span<BuildingComponent> bData = Buildings.Data;
        for (int i = 0; i < bEnts.Length; i++)
        {
            if (bData[i].FactionId != 0 || bData[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            switch ((VisualKind)bData[i].DefId)
            {
                case VisualKind.BuildingRefinery: mask |= 1 << 0; break;
                case VisualKind.BuildingBoiler: mask |= 1 << 1; break;
                case VisualKind.BuildingSteelFoundry: mask |= 1 << 2; break;
                case VisualKind.BuildingChemicalPlant: mask |= 1 << 3; break;
                case VisualKind.BuildingAdditiveRefinery: mask |= 1 << 4; break;
                case VisualKind.BuildingDualFactory: mask |= 1 << 5; break;
                case VisualKind.BuildingTechSchool:
                case VisualKind.BuildingDrivingCenter:
                case VisualKind.BuildingBarracks:
                    mask |= 1 << 6;
                    break;
            }
        }
        _techUnlockFlags = mask;
        _techUnlockCacheVer = BuildingTopologyVersion;
        return mask;
    }

    public void MarkBuildingRenderDirty() => BuildingRenderVersion++;
    public void MarkPipeRenderDirty() => PipeRenderVersion++;
    public void MarkSurfaceRenderDirty() => SurfaceRenderVersion++;

    public void EnsureSnapshotCurrent()
    {
        if (_snapshotDirty)
        {
            ExportSnapshot();
        }
    }

    private readonly List<EntityId> _pendingDestroy = new(32);
    private readonly List<EntityId> _pendingCollapse = new(16);

    // Lazy O(1) dynamically resizing rail lookup cache (invalidated on building spawn/collapse/rebuild/load)
    private long[] _railKeys = new long[4096];
    private byte[] _railUsed = new byte[4096];
    private int _railCount;
    private bool _railDirty = true;
    private int _railBuiltBldCount = -1;

    public void BumpNavTopologyVersion()
    {
        SurfaceCostVersion++;
    }

    public void MarkSnowNavDirty()
    {
        _snowNavDirty = true;
        SurfaceRenderVersion++;
    }

    public void QueueDestroyEntity(EntityId id)
    {
        if (id.IsValid)
        {
            _pendingDestroy.Add(id);
        }
    }

    public void QueueCollapseBuilding(EntityId id)
    {
        if (id.IsValid && !_pendingCollapse.Contains(id))
        {
            _pendingCollapse.Add(id);
        }
    }

    public void FlushPendingCollapses()
    {
        if (_pendingCollapse.Count == 0) return;
        for (int i = 0; i < _pendingCollapse.Count; i++)
        {
            EntityId id = _pendingCollapse[i];
            if (Buildings.Has(id) && Buildings.GetRef(id).DefId != (ushort)VisualKind.BuildingRuined)
            {
                CombatAndDestructionSystem.CollapseBuildingIntoRuin(this, id);
            }
        }
        _pendingCollapse.Clear();
    }

    public void FlushPendingDestroys()
    {
        int count = _pendingDestroy.Count;
        if (count == 0) return;
        if (count == 1)
        {
            EntityId id = _pendingDestroy[0];
            _pendingDestroy.Clear();
            if (Entities.IsAlive(id))
            {
                DestroyEntityAndComponents(id);
            }
            return;
        }

        // Batch-destroy: remove components first, then do ONE pass over cross-entity pools instead of O(K * C).
        bool anyBuilding = false;
        bool anyCitizen = false;
        bool anyVehicleOrPipe = false;
        for (int i = 0; i < count; i++)
        {
            EntityId id = _pendingDestroy[i];
            if (!Entities.IsAlive(id))
            {
                _pendingDestroy[i] = EntityId.None;
                continue;
            }
            RemoveEntityComponentsOnly(id, out bool wasBld, out bool wasCit, out bool wasVehOrPipe);
            anyBuilding |= wasBld;
            anyCitizen |= wasCit;
            anyVehicleOrPipe |= wasVehOrPipe;
            Entities.Destroy(id);
        }

        // Single-pass reference scrubbing using O(1) !Entities.IsAlive(refId) checks!
        if (anyBuilding || anyVehicleOrPipe)
        {
            Span<CitizenRoutineComponent> rts = CitizenRoutines.Data;
            ReadOnlySpan<EntityId> rtEnts = CitizenRoutines.Entities;
            for (int i = 0; i < rts.Length; i++)
            {
                if (anyBuilding)
                {
                    if (rts[i].HomeEntity.IsValid && !Entities.IsAlive(rts[i].HomeEntity)) rts[i].HomeEntity = EntityId.None;
                    if (rts[i].WorkplaceEntity.IsValid && !Entities.IsAlive(rts[i].WorkplaceEntity))
                    {
                        if (rts[i].Phase == RoutinePhase.Garrisoned)
                        {
                            rts[i].Phase = RoutinePhase.AtHome;
                            EntityId ce = rtEnts[i];
                            if (Transforms.Has(ce))
                            {
                                ref SimTransform2D ctr = ref Transforms.GetRef(ce);
                                ctr.CurrX += 2.2f;
                                ctr.PrevX = ctr.CurrX;
                            }
                        }
                        else if (rts[i].Phase == RoutinePhase.Training)
                        {
                            rts[i].Phase = RoutinePhase.AtHome;
                        }
                        rts[i].WorkplaceEntity = EntityId.None;
                    }
                    if (rts[i].HospitalEntity.IsValid && !Entities.IsAlive(rts[i].HospitalEntity)) rts[i].HospitalEntity = EntityId.None;
                }
                if (rts[i].PurgeTargetEntity.IsValid && !Entities.IsAlive(rts[i].PurgeTargetEntity))
                {
                    rts[i].PurgeTargetEntity = EntityId.None;
                    rts[i].PurgeProgress = 0f;
                }
                if (rts[i].HaulTargetEntity.IsValid && !Entities.IsAlive(rts[i].HaulTargetEntity))
                {
                    rts[i].HaulTargetEntity = EntityId.None;
                }
            }
            if (anyBuilding)
            {
                for (int f = 0; f < FactionDiplomacy.Length; f++)
                {
                    if (FactionDiplomacy[f].OutpostEntity.IsValid && !Entities.IsAlive(FactionDiplomacy[f].OutpostEntity))
                        FactionDiplomacy[f].OutpostEntity = EntityId.None;
                }
                if (NomadCampEntity.IsValid && !Entities.IsAlive(NomadCampEntity)) NomadCampEntity = EntityId.None;
                if (QueuedTrainStationEntity.IsValid && !Entities.IsAlive(QueuedTrainStationEntity))
                {
                    QueuedTrainStationEntity = EntityId.None;
                    QueuedTrainCount = 0;
                    TrainBuildProgress = 0f;
                }
            }
        }
        if (anyCitizen || anyBuilding)
        {
            Span<VehicleComponent> vehs = Vehicles.Data;
            for (int i = 0; i < vehs.Length; i++)
            {
                if (anyCitizen && vehs[i].DriverEntity.IsValid && !Entities.IsAlive(vehs[i].DriverEntity)) vehs[i].DriverEntity = EntityId.None;
                if (anyBuilding && vehs[i].HomeGarage.IsValid && !Entities.IsAlive(vehs[i].HomeGarage)) vehs[i].HomeGarage = EntityId.None;
            }
        }
        {
            Span<CombatUnitComponent> cus = CombatUnits.Data;
            for (int i = 0; i < cus.Length; i++)
            {
                if (cus[i].TargetEntity.IsValid && !Entities.IsAlive(cus[i].TargetEntity)) cus[i].TargetEntity = EntityId.None;
            }
        }
        if (anyCitizen)
        {
            Span<TrainingCenterComponent> tcs = TrainingCenters.Data;
            for (int i = 0; i < tcs.Length; i++)
            {
                if (tcs[i].TraineeEntity.IsValid && !Entities.IsAlive(tcs[i].TraineeEntity)) tcs[i].TraineeEntity = EntityId.None;
            }
        }
        for (int ai = 0; ai < Economy.AlertCount; ai++)
        {
            uint raw = Economy.Alerts[ai].TargetEntityRaw;
            if (raw != 0 && !Entities.IsAlive(new EntityId(raw))) Economy.Alerts[ai].TargetEntityRaw = 0;
        }

        _pendingDestroy.Clear();
        if (anyBuilding)
        {
            MarkAllCachesDirty();
        }
    }

    internal void MarkRailIndexDirty()
    {
        _railDirty = true;
    }

    internal void MarkAllCachesDirty(bool solidChanged = true)
    {
        BuildingTopologyVersion++;
        BuildingRenderVersion++;
        PipeRenderVersion++;
        _railDirty = true;
        PipelineGraph.MarkTopologyDirty();
        Chunks.MarkRoadIndexDirty();
        if (solidChanged)
        {
            SolidBuildingVersion++;
            CollisionGrid.InvalidateBuildings();
            Navigation.Invalidate();
        }
        _snapshotDirty = true;
    }

    private static int HashRailTile(long key, int mask)
    {
        ulong u = (ulong)key;
        u ^= u >> 30;
        u *= 0xBF58476D1CE4E5B9UL;
        u ^= u >> 27;
        return (int)(u & (ulong)mask);
    }

    private void GrowRailTable()
    {
        int newSize = _railKeys.Length * 2;
        int newMask = newSize - 1;
        long[] newKeys = new long[newSize];
        byte[] newUsed = new byte[newSize];
        for (int i = 0; i < _railKeys.Length; i++)
        {
            if (_railUsed[i] == 0) continue;
            long key = _railKeys[i];
            int idx = HashRailTile(key, newMask);
            for (int probe = 0; probe < newSize; probe++)
            {
                int slot = (idx + probe) & newMask;
                if (newUsed[slot] == 0)
                {
                    newKeys[slot] = key;
                    newUsed[slot] = 1;
                    break;
                }
            }
        }
        _railKeys = newKeys;
        _railUsed = newUsed;
    }

    public bool IsOperationalRailAt(int tileX, int tileY)
    {
        ReadOnlySpan<EntityId> bEntities = Buildings.Entities;
        if (_railDirty || _railBuiltBldCount != bEntities.Length)
        {
            Array.Clear(_railUsed, 0, _railUsed.Length);
            _railCount = 0;
            Span<BuildingComponent> buildings = Buildings.Data;
            for (int i = 0; i < bEntities.Length; i++)
            {
                if (buildings[i].DefId is not ((ushort)VisualKind.BuildingRailTrack or (ushort)VisualKind.BuildingTrainStation))
                    continue;
                if ((buildings[i].Flags & BuildingFlags.IsRubble) != 0) continue;
                if (_railCount * 2 >= _railKeys.Length)
                {
                    GrowRailTable();
                }
                int mask = _railKeys.Length - 1;
                ref readonly SimTransform2D tr = ref Transforms.GetRef(bEntities[i]);
                long key = ((long)(int)MathF.Floor(tr.CurrX) << 32) | (uint)(int)MathF.Floor(tr.CurrY);
                int idx = HashRailTile(key, mask);
                for (int probe = 0; probe < _railKeys.Length; probe++)
                {
                    int slot = (idx + probe) & mask;
                    if (_railUsed[slot] == 0)
                    {
                        _railKeys[slot] = key;
                        _railUsed[slot] = 1;
                        _railCount++;
                        break;
                    }
                    if (_railKeys[slot] == key) break;
                }
            }
            _railDirty = false;
            _railBuiltBldCount = bEntities.Length;
        }

        int qMask = _railKeys.Length - 1;
        long qKey = ((long)tileX << 32) | (uint)tileY;
        int qIdx = HashRailTile(qKey, qMask);
        for (int probe = 0; probe < _railKeys.Length; probe++)
        {
            int slot = (qIdx + probe) & qMask;
            if (_railUsed[slot] == 0) return false;
            if (_railKeys[slot] == qKey) return true;
        }
        return false;
    }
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
            DistrictPolicies[i] = new DistrictPolicy { DistrictId = i, DefaultLogisticsPriority = LogisticsPriority.Normal };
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
        if (!float.IsFinite(tempCelsius))
        {
            return;
        }
        float clamped = Math.Clamp(tempCelsius, -120f, 60f);
        if (MathF.Abs(AmbientTempC - clamped) > 0.0001f)
        {
            AmbientTempC = clamped;
            Chunks.MarkAllThermalDirty();
        }
    }

    internal void RestoreAmbientTempExact(float tempCelsius)
    {
        if (!float.IsFinite(tempCelsius))
        {
            return;
        }
        AmbientTempC = Math.Clamp(tempCelsius, -120f, 60f);
        Chunks.MarkAllThermalDirty();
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
        // Sync Prev -> Curr once at tick start for all dynamic entities so 10 Hz interpolation is exact even when stopped/idle.
        ReadOnlySpan<EntityId> syncCit = Citizens.Entities;
        for (int i = 0; i < syncCit.Length; i++)
        {
            ref SimTransform2D tr = ref Transforms.GetRef(syncCit[i]);
            tr.PrevX = tr.CurrX;
            tr.PrevY = tr.CurrY;
        }
        ReadOnlySpan<EntityId> syncVeh = Vehicles.Entities;
        for (int i = 0; i < syncVeh.Length; i++)
        {
            ref SimTransform2D tr = ref Transforms.GetRef(syncVeh[i]);
            tr.PrevX = tr.CurrX;
            tr.PrevY = tr.CurrY;
        }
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
            if (MilitiaCooldownSeconds > 0f)
            {
                MilitiaCooldownSeconds = MathF.Max(0f, MilitiaCooldownSeconds - dt);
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
                if (GameMode == GameModeKind.ExpeditionFirstWhiteout)
                {
                    StepOnboardingProgress();
                }
            }
            if ((Clock.Tick % 20) == 0)
            {
                Economy.UpdateTrends();
            }
            UpdateThermalGrids();
            SpatialCollisionSystem.ResolveAll(this);
            FlushPendingDestroys();
            if (_snowNavDirty && (Clock.Tick % 10) == 0)
            {
                _snowNavDirty = false;
                SurfaceCostVersion++;
            }
        }
        else
        {
            UpdateCitizens();
        }
        _snapshotDirty = true;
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
                    if (!float.IsFinite(cmd.Float0) || cmd.Float0 < 0f || cmd.Float0 > ushort.MaxValue)
                    {
                        break;
                    }
                    ushort defId = (ushort)cmd.Float0;
                    int districtId = Math.Clamp(cmd.Arg2 & 0xFFFF, 0, DistrictPolicies.Length - 1);
                    byte factionId = 0; // Player PlaceBuilding always spawns player-owned buildings.
                    if (!BuildingCatalog.IsPlayerBuildable(defId))
                    {
                        break;
                    }
                    (ChunkCoord bChunk, _, _) = ChunkManager.WorldToChunk(cmd.Arg0, cmd.Arg1);
                    if (!Chunks.CanCreateChunk(bChunk))
                    {
                        break;
                    }
                    if (IsM1Enabled)
                    {
                        if (!CanPlaceBuildingAt(cmd.Arg0, cmd.Arg1, defId))
                        {
                            break;
                        }
                        Economy.Steel -= BuildingCatalog.Get((VisualKind)defId).SteelCost;
                    }
                    EntityId placed = SpawnBuilding(cmd.Arg0, cmd.Arg1, defId, districtId, cmd.Flag0, factionId, playerPlaced: true);
                    break;
                }

                case SimCommandKind.PlaceRoad:
                {
                    byte roadTier = cmd.Flag0;
                    if (roadTier == 0 || roadTier > 3)
                    {
                        break;
                    }
                    (ChunkCoord rChunk, _, _) = ChunkManager.WorldToChunk(cmd.Arg0, cmd.Arg1);
                    if (!Chunks.CanCreateChunk(rChunk))
                    {
                        break;
                    }
                    SurfaceCell existingCell = Chunks.GetSurfaceAt(cmd.Arg0, cmd.Arg1);
                    if (existingCell.TerrainKind == 1 || existingCell.RoadTier >= roadTier)
                    {
                        break;
                    }
                    if (SpatialCollisionSystem.IsPointBlockedByBuilding(this, cmd.Arg0 + 0.5f, cmd.Arg1 + 0.5f, 0.25f))
                    {
                        break;
                    }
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
                    if (Valves.Has(ve) && Buildings.Has(ve) && Buildings.GetRef(ve).FactionId == 0)
                    {
                        Valves.GetRef(ve).IsOpen = cmd.Flag0 != 0 ? (byte)1 : (byte)0;
                        PipelineGraph.MarkGroupsDirty();
                        BuildingRenderVersion++;
                        PipeRenderVersion++;
                    }
                    break;
                }

                case SimCommandKind.SetBuildingShiftMode:
                {
                    EntityId be = new((uint)cmd.Arg0);
                    if (ShiftSchedules.Has(be) && Buildings.Has(be) && Buildings.GetRef(be).FactionId == 0 && cmd.Flag0 is >= 1 and <= 3)
                    {
                        ShiftSchedules.GetRef(be).Mode = (ShiftMode)cmd.Flag0;
                        BuildingRenderVersion++;
                    }
                    break;
                }

                case SimCommandKind.SetValveFluid:
                {
                    EntityId ve = new((uint)cmd.Arg0);
                    if (Valves.Has(ve) && Buildings.Has(ve) && Buildings.GetRef(ve).FactionId == 0)
                    {
                        Valves.GetRef(ve).InjectedFluid = cmd.Flag0 != 0 ? FluidType.AdditiveDiesel : FluidType.CommonDiesel;
                        PipelineGraph.MarkGroupsDirty();
                        BuildingRenderVersion++;
                        PipeRenderVersion++;
                    }
                    break;
                }

                case SimCommandKind.SpawnCitizen:
                {
                    float x = BitConverter.Int32BitsToSingle(cmd.Arg0);
                    float y = BitConverter.Int32BitsToSingle(cmd.Arg1);
                    if (!SimMath.IsFiniteCoord(x) || !SimMath.IsFiniteCoord(y))
                    {
                        break;
                    }
                    (ChunkCoord cChunk, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
                    if (!Chunks.CanCreateChunk(cChunk))
                    {
                        break;
                    }
                    CitizenClass cls = (CitizenClass)(cmd.Flag0 & 0x03);
                    bool isMilitia = (cmd.Flag0 & 0x80) != 0;
                    EntityId cid = SpawnCitizen(x, y, cls, isMilitia);
                    if (IsM1Enabled && !CitizenRoutines.Has(cid))
                    {
                        CitizenRoutines.Add(cid, new CitizenRoutineComponent { AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
                    }
                    break;
                }

                case SimCommandKind.SetAmbientTemp:
                    if (!float.IsFinite(cmd.Float0))
                    {
                        break;
                    }
                    Climate.ManualTempOverride = IsM2Enabled ? (byte)1 : (byte)0;
                    SetAmbientTempInternal(cmd.Float0);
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
                    if (cmd.Flag0 > 1) break;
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
                    if (districtId >= 0 && districtId < DistrictPolicies.Length)
                    {
                        DistrictPolicies[districtId].SecurityState = enabled ? DistrictSecurityState.LocalAlarm : DistrictSecurityState.Normal;
                    }
                    Span<BuildingComponent> buildings = Buildings.Data;
                    for (int b = 0; b < buildings.Length; b++)
                    {
                        if (buildings[b].FactionId == 0 && buildings[b].DistrictId == districtId)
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
                    BuildingRenderVersion++;
                    break;
                }

                case SimCommandKind.SetValvePriority:
                {
                    EntityId ve = new((uint)cmd.Arg0);
                    if (Valves.Has(ve) && Buildings.Has(ve) && Buildings.GetRef(ve).FactionId == 0 && cmd.Flag0 <= (byte)LogisticsPriority.Critical)
                    {
                        Valves.GetRef(ve).Priority = (LogisticsPriority)cmd.Flag0;
                        BuildingRenderVersion++;
                        PipeRenderVersion++;
                    }
                    break;
                }
                case SimCommandKind.SetRuinDestiny:
                {
                    EntityId re = new((uint)cmd.Arg0);
                    if (Rubbles.Has(re) && Buildings.Has(re) && Buildings.GetRef(re).FactionId == 0 && cmd.Flag0 <= 2)
                    {
                        Rubbles.GetRef(re).Destiny = (RuinDestiny)cmd.Flag0;
                        BuildingRenderVersion++;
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
                {
                    float ox = BitConverter.Int32BitsToSingle(cmd.Arg0);
                    float oy = BitConverter.Int32BitsToSingle(cmd.Arg1);
                    if (SimMath.IsFiniteCoord(ox) && SimMath.IsFiniteCoord(oy))
                    {
                        IssueOrderToSelectedUnits(ox, oy);
                    }
                    break;
                }
                case SimCommandKind.ToggleMilitia:
                    ToggleEmergencyMilitia();
                    break;
                case SimCommandKind.ToggleDualFactoryRetool:
                {
                    EntityId df = new((uint)cmd.Arg0);
                    if (DualFactories.Has(df) && Buildings.Has(df) && Buildings.GetRef(df).FactionId == 0)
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
                    if (Artilleries.Has(ae) && Artilleries.GetRef(ae).FactionId == 0) Artilleries.GetRef(ae).FireOnRadarBlip = cmd.Flag0 != 0 ? (byte)1 : (byte)0;
                    break;
                }
                case SimCommandKind.CaptureRivalOutpost:
                    if (IsM5Enabled)
                    {
                        EntityId opId = new((uint)cmd.Arg0);
                        if (M5WarfareAndDiplomacySystem.CanPlayerCaptureOutpost(this, opId))
                        {
                            M5WarfareAndDiplomacySystem.CaptureOutpostIntact(this, opId);
                        }
                    }
                    break;
                case SimCommandKind.QueueVehicleProduction:
                {
                    QueueVehicleProductionImmediate(new EntityId((uint)cmd.Arg0), cmd.Flag0);
                    break;
                }
                case SimCommandKind.ToggleVehicleIdleWarm:
                {
                    EntityId vId = new((uint)cmd.Arg0);
                    if (Vehicles.Has(vId) && (!CombatUnits.Has(vId) || CombatUnits.GetRef(vId).FactionId == 0))
                    {
                        Vehicles.GetRef(vId).IdleWarmToggle = cmd.Flag0 != 0 ? (byte)1 : (byte)0;
                    }
                    break;
                }
                case SimCommandKind.SetUnitStance:
                {
                    if (cmd.Flag0 > (byte)UnitStance.Retreat) break;
                    UnitStance st = (UnitStance)cmd.Flag0;
                    Span<CombatUnitComponent> units = CombatUnits.Data;
                    for (int u = 0; u < units.Length; u++)
                    {
                        if (units[u].FactionId == 0 && units[u].IsSelected != 0)
                        {
                            units[u].Stance = st;
                        }
                    }
                    break;
                }
                case SimCommandKind.OrderUnitFocusTarget:
                {
                    EntityId tgt = new((uint)cmd.Arg0);
                    if (!Entities.IsAlive(tgt)) break;
                    Span<CombatUnitComponent> units = CombatUnits.Data;
                    for (int u = 0; u < units.Length; u++)
                    {
                        if (units[u].FactionId == 0 && units[u].IsSelected != 0)
                        {
                            units[u].TargetEntity = tgt;
                            if (Transforms.Has(tgt))
                            {
                                ref readonly SimTransform2D tt = ref Transforms.GetRef(tgt);
                                units[u].MoveOrderX = tt.CurrX;
                                units[u].MoveOrderY = tt.CurrY;
                                units[u].HasMoveOrder = 1;
                            }
                        }
                    }
                    break;
                }
                case SimCommandKind.OrderArtilleryFireMission:
                {
                    float fx = BitConverter.Int32BitsToSingle(cmd.Arg0);
                    float fy = BitConverter.Int32BitsToSingle(cmd.Arg1);
                    if (!SimMath.IsFiniteCoord(fx) || !SimMath.IsFiniteCoord(fy)) break;
                    ReadOnlySpan<EntityId> aEnts = Artilleries.Entities;
                    for (int ai = 0; ai < aEnts.Length; ai++)
                    {
                        EntityId ae = aEnts[ai];
                        if (CombatUnits.Has(ae) && CombatUnits.GetRef(ae).FactionId == 0)
                        {
                            ref ArtilleryComponent art = ref Artilleries.GetRef(ae);
                            art.FireMissionX = fx;
                            art.FireMissionY = fy;
                            art.HasFireMission = 1;
                        }
                    }
                    break;
                }
                case SimCommandKind.RespondRadioUltimatum:
                {
                    if (RadioUltimatumActive == 0) break;
                    byte ultFac = RadioUltimatumFaction is >= 1 and <= 3 ? RadioUltimatumFaction : (byte)1;
                    if (cmd.Flag0 != 0)
                    {
                        if (M5WarfareAndDiplomacySystem.IssueDiplomacyAction(this, ultFac, 1))
                        {
                            RadioUltimatumActive = 0;
                            RadioUltimatumSecondsLeft = 0f;
                            NomadAppeasementCount++;
                        }
                    }
                    else
                    {
                        RadioUltimatumActive = 0;
                        RadioUltimatumSecondsLeft = 0f;
                        RivalNomadAISystem.SpawnEscalatedRaidWave(this);
                    }
                    break;
                }
                case SimCommandKind.AssignBuildingDistrict:
                {
                    EntityId be = new((uint)cmd.Arg0);
                    if (Buildings.Has(be) && Buildings.GetRef(be).FactionId == 0 && cmd.Arg1 >= 0 && cmd.Arg1 < DistrictPolicies.Length)
                    {
                        Buildings.GetRef(be).DistrictId = cmd.Arg1;
                        BuildingRenderVersion++;
                    }
                    break;
                }
                case SimCommandKind.SetDistrictLogisticsPriority:
                {
                    int d = cmd.Arg0;
                    if (d >= 0 && d < DistrictPolicies.Length && cmd.Flag0 <= 2)
                    {
                        DistrictPolicies[d].DefaultLogisticsPriority = (LogisticsPriority)cmd.Flag0;
                    }
                    break;
                }
                case SimCommandKind.SetDistrictEvacuate:
                {
                    int d = cmd.Arg0;
                    if (d >= 0 && d < DistrictPolicies.Length)
                    {
                        DistrictPolicies[d].SecurityState = cmd.Flag0 != 0 ? DistrictSecurityState.Evacuate : DistrictSecurityState.Normal;
                    }
                    break;
                }
                case SimCommandKind.DemolishBuilding:
                {
                    EntityId be = new((uint)cmd.Arg0);
                    DemolishBuildingImmediate(be);
                    break;
                }
                case SimCommandKind.GarrisonBunker:
                {
                    GarrisonBunkerImmediate(new EntityId((uint)cmd.Arg0));
                    break;
                }
                case SimCommandKind.UngarrisonBunker:
                {
                    UngarrisonBunkerImmediate(new EntityId((uint)cmd.Arg0));
                    break;
                }
            }
        }

        Commands.Clear();
    }

    public void SetDistrictAdditiveDiesel(int districtId, bool additive)
    {
        Span<BuildingComponent> buildings = Buildings.Data;
        for (int b = 0; b < buildings.Length; b++)
        {
            if (buildings[b].FactionId == 0 && (districtId < 0 || buildings[b].DistrictId == districtId))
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

        BuildingRenderVersion++;
        PipeRenderVersion++;
        _snapshotDirty = true;
    }

    private void RemoveEntityComponentsOnly(EntityId id, out bool wasBuilding, out bool wasCitizen, out bool wasVehicleOrPipe)
    {
        wasBuilding = Buildings.Has(id);
        wasCitizen = Citizens.Has(id);
        wasVehicleOrPipe = Vehicles.Has(id) || PipeNodes.Has(id);
        if (wasCitizen && CitizenRoutines.Has(id))
        {
            ref readonly CitizenRoutineComponent deadRt = ref CitizenRoutines.GetRef(id);
            if (deadRt.Phase == RoutinePhase.Garrisoned && deadRt.WorkplaceEntity.IsValid && CombatUnits.Has(deadRt.WorkplaceEntity))
            {
                ref CombatUnitComponent bc = ref CombatUnits.GetRef(deadRt.WorkplaceEntity);
                if (bc.GarrisonCount > 0) bc.GarrisonCount--;
            }
            if (deadRt.Phase == RoutinePhase.Training && deadRt.WorkplaceEntity.IsValid && TrainingCenters.Has(deadRt.WorkplaceEntity))
            {
                ref TrainingCenterComponent tc = ref TrainingCenters.GetRef(deadRt.WorkplaceEntity);
                if (tc.TraineeEntity == id)
                {
                    tc.TraineeEntity = EntityId.None;
                    tc.Progress = 0f;
                }
            }
        }
        if (wasBuilding && TrainingCenters.Has(id))
        {
            EntityId trainee = TrainingCenters.GetRef(id).TraineeEntity;
            if (trainee.IsValid && CitizenRoutines.Has(trainee))
            {
                ref CitizenRoutineComponent trt = ref CitizenRoutines.GetRef(trainee);
                trt.WorkplaceEntity = EntityId.None;
                trt.Phase = RoutinePhase.AtHome;
            }
            TrainingCenters.GetRef(id).TraineeEntity = EntityId.None;
            TrainingCenters.GetRef(id).Progress = 0f;
        }
        if (HeatEmitters.Has(id) && Transforms.Has(id))
        {
            ref readonly SimTransform2D htr = ref Transforms.GetRef(id);
            Chunks.MarkThermalDirtyInRadius((int)MathF.Floor(htr.CurrX), (int)MathF.Floor(htr.CurrY), HeatEmitters.GetRef(id).RadiusTiles);
        }
        Transforms.Remove(id);
        Buildings.Remove(id);
        HeatEmitters.Remove(id);
        Citizens.Remove(id);
        DieselReservoirs.Remove(id);
        ShiftSchedules.Remove(id);
        GreenhouseThermals.Remove(id);
        Canteens.Remove(id);
        OilWells.Remove(id);
        Valves.Remove(id);
        PipeNodes.Remove(id);
        Housings.Remove(id);
        CitizenRoutines.Remove(id);
        Vehicles.Remove(id);
        ChemicalPlants.Remove(id);
        Hospitals.Remove(id);
        TrainingCenters.Remove(id);
        CitizenProfiles.Remove(id);
        Rubbles.Remove(id);
        ChemicalFires.Remove(id);
        CombatUnits.Remove(id);
        DualFactories.Remove(id);
        M5UnitKinds.Remove(id);
        ArmoredTrains.Remove(id);
        Artilleries.Remove(id);
        DiplomaticConvoys.Remove(id);
    }

    public bool DestroyEntityAndComponents(EntityId id)
    {
        if (!id.IsValid)
        {
            return false;
        }
        bool wasSolid = Buildings.Has(id) && !IsLinearInfra(Buildings.GetRef(id).DefId) && Buildings.GetRef(id).DefId != (ushort)VisualKind.BuildingRuined;
        RemoveEntityComponentsOnly(id, out bool wasBuilding, out bool wasCitizen, out bool wasVehicleOrPipe);
        // Scrub cross-entity references (type-gated so destroying citizens/fires/convoys skips irrelevant O(C) scans).
        if (wasBuilding)
        {
            Span<CitizenRoutineComponent> rts = CitizenRoutines.Data;
            ReadOnlySpan<EntityId> rtEnts = CitizenRoutines.Entities;
            for (int i = 0; i < rts.Length; i++)
            {
                if (rts[i].HomeEntity == id) rts[i].HomeEntity = EntityId.None;
                if (rts[i].WorkplaceEntity == id)
                {
                    if (rts[i].Phase == RoutinePhase.Garrisoned)
                    {
                        rts[i].Phase = RoutinePhase.AtHome;
                        EntityId ce = rtEnts[i];
                        if (Transforms.Has(ce))
                        {
                            ref SimTransform2D ctr = ref Transforms.GetRef(ce);
                            ctr.CurrX += 2.2f;
                            ctr.PrevX = ctr.CurrX;
                        }
                    }
                    else if (rts[i].Phase == RoutinePhase.Training)
                    {
                        rts[i].Phase = RoutinePhase.AtHome;
                    }
                    rts[i].WorkplaceEntity = EntityId.None;
                }
                if (rts[i].HospitalEntity == id) rts[i].HospitalEntity = EntityId.None;
                if (rts[i].PurgeTargetEntity == id) { rts[i].PurgeTargetEntity = EntityId.None; rts[i].PurgeProgress = 0f; }
                if (rts[i].HaulTargetEntity == id) rts[i].HaulTargetEntity = EntityId.None;
            }
            for (int f = 0; f < FactionDiplomacy.Length; f++)
            {
                if (FactionDiplomacy[f].OutpostEntity == id) FactionDiplomacy[f].OutpostEntity = EntityId.None;
            }
            if (NomadCampEntity == id) NomadCampEntity = EntityId.None;
            if (QueuedTrainStationEntity == id)
            {
                QueuedTrainStationEntity = EntityId.None;
                QueuedTrainCount = 0;
                TrainBuildProgress = 0f;
            }
        }
        else if (wasVehicleOrPipe)
        {
            Span<CitizenRoutineComponent> allRts = CitizenRoutines.Data;
            for (int i = 0; i < allRts.Length; i++)
            {
                if (allRts[i].PurgeTargetEntity == id) { allRts[i].PurgeTargetEntity = EntityId.None; allRts[i].PurgeProgress = 0f; }
                if (allRts[i].HaulTargetEntity == id) allRts[i].HaulTargetEntity = EntityId.None;
            }
        }
        if (wasCitizen || wasBuilding)
        {
            Span<VehicleComponent> vehs = Vehicles.Data;
            for (int i = 0; i < vehs.Length; i++)
            {
                if (wasCitizen && vehs[i].DriverEntity == id) vehs[i].DriverEntity = EntityId.None;
                if (wasBuilding && vehs[i].HomeGarage == id) vehs[i].HomeGarage = EntityId.None;
            }
        }
        Span<CombatUnitComponent> cus = CombatUnits.Data;
        for (int i = 0; i < cus.Length; i++)
        {
            if (cus[i].TargetEntity == id) cus[i].TargetEntity = EntityId.None;
        }
        if (wasCitizen)
        {
            Span<TrainingCenterComponent> tcs = TrainingCenters.Data;
            for (int i = 0; i < tcs.Length; i++)
            {
                if (tcs[i].TraineeEntity == id) tcs[i].TraineeEntity = EntityId.None;
            }
        }
        for (int ai = 0; ai < Economy.AlertCount; ai++)
        {
            if (Economy.Alerts[ai].TargetEntityRaw == id.Raw) Economy.Alerts[ai].TargetEntityRaw = 0;
        }
        if (wasBuilding)
        {
            MarkAllCachesDirty(solidChanged: wasSolid);
        }
        return Entities.Destroy(id);
    }

    internal void ReattachBuildingComponentsAfterRebuild(EntityId id, int tileX, int tileY, VisualKind kind, byte factionId)
    {
        if (kind == VisualKind.BuildingBoiler)
        {
            HeatEmitterComponent emitter = new() { HeatOutput = 45f, RadiusTiles = 10, Active = 1 };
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
            AttachM1BuildingComponents(id, tileX, tileY, kind, isRebuild: true);
            if (DieselReservoirs.Has(id))
            {
                DieselReservoirs.GetRef(id).CurrentVolume = 0f; // Anti-exploit: rebuilt tanks/buildings start empty!
            }
            if (factionId != 0 && CombatUnits.Has(id))
            {
                CombatUnits.GetRef(id).FactionId = factionId;
            }
        }
    }

    public bool DemolishBuildingImmediate(EntityId be)
    {
        if (!Buildings.Has(be)) return false;
        ref readonly BuildingComponent b = ref Buildings.GetRef(be);
        if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingExpeditionCore) return false;
        float refund = b.DefId == (ushort)VisualKind.BuildingRuined
            ? (Rubbles.Has(be) ? Rubbles.GetRef(be).SalvageSteel : 4f)
            : BuildingCatalog.Get((VisualKind)b.DefId).SteelCost * 0.5f;
        if (IsM1Enabled) Economy.Steel += refund;
        if (Transforms.Has(be))
        {
            ref readonly SimTransform2D tr = ref Transforms.GetRef(be);
            (ChunkCoord cc, int lx, int ly) = ChunkManager.WorldToChunk((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY));
            if (Chunks.TryGetChunk(cc, out WorldChunk? ch) && ch != null)
            {
                ch.Surface[WorldChunk.CellIndex(lx, ly)].RubbleLevel = 0;
                ch.DirtySurface = true;
            }
        }
        if (b.DefId == (ushort)VisualKind.BuildingBunker && CombatUnits.Has(be))
        {
            while (CombatUnits.GetRef(be).GarrisonCount > 0)
            {
                if (!UngarrisonBunkerImmediate(be)) break;
            }
        }
        if (DualFactories.Has(be) && IsM1Enabled)
        {
            ref readonly DualFactoryComponent dfc = ref DualFactories.GetRef(be);
            float qRefund = 0f;
            if (dfc.QueueCount > 0 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueuedUnitKind, out float s0, out _, out _)) qRefund += s0 * 0.5f;
            if (dfc.QueueCount > 1 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueueSlot1, out float s1, out _, out _)) qRefund += s1 * 0.5f;
            if (dfc.QueueCount > 2 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueueSlot2, out float s2, out _, out _)) qRefund += s2 * 0.5f;
            if (dfc.QueueCount > 3 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueueSlot3, out float s3, out _, out _)) qRefund += s3 * 0.5f;
            Economy.Steel += qRefund;
        }
        if (QueuedTrainStationEntity.IsValid && QueuedTrainStationEntity.Raw == be.Raw && QueuedTrainCount > 0)
        {
            Economy.Steel += QueuedTrainCount * 60f;
            QueuedTrainCount = 0;
            QueuedTrainStationEntity = EntityId.None;
            TrainBuildProgress = 0f;
        }
        DestroyEntityAndComponents(be);
        MarkAllCachesDirty();
        return true;
    }

    public bool QueueVehicleProductionImmediate(EntityId bId, byte unitKind)
    {
        if (!Buildings.Has(bId) || Buildings.GetRef(bId).FactionId != 0) return false;
        if (!BuildingCatalog.GetVehicleProductionSpec(unitKind, out float steelCost, out bool reqMil, out bool isTrain)) return false;
        if (unitKind is (byte)VisualKind.VehicleMediumTank or (byte)VisualKind.VehicleArtillery or (byte)VisualKind.VehicleArmoredTrain)
        {
            if (!IsM5Enabled) return false;
            if (EnforceTechUnlocks != 0 && unitKind != (byte)VisualKind.VehicleArmoredTrain && !BuildingCatalog.IsBuildingUnlocked(this, (ushort)VisualKind.BuildingTrainStation))
                return false;
        }
        if (unitKind == (byte)VisualKind.VehicleSnowplow && Buildings.GetRef(bId).DefId == (ushort)VisualKind.BuildingSnowplowGarage)
        {
            if (Economy.Steel < steelCost) return false;
            Economy.Steel -= steelCost;
            ref readonly SimTransform2D gtr = ref Transforms.GetRef(bId);
            EntityId plow = SpawnSnowplow(bId, gtr.CurrX + 2.5f, gtr.CurrY + 2.5f);
            // Bind an available idle Driver if present (no free crew duplication).
            ReadOnlySpan<EntityId> cEnts = Citizens.Entities;
            for (int ci = 0; ci < cEnts.Length; ci++)
            {
                if (Citizens.GetRef(cEnts[ci]).Class != CitizenClass.Driver) continue;
                if (CitizenRoutines.Has(cEnts[ci]) && CitizenRoutines.GetRef(cEnts[ci]).Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.Garrisoned) continue;
                bool taken = false;
                Span<VehicleComponent> allV = Vehicles.Data;
                for (int vi = 0; vi < allV.Length; vi++) { if (allV[vi].DriverEntity.Raw == cEnts[ci].Raw) { taken = true; break; } }
                if (!taken) { Vehicles.GetRef(plow).DriverEntity = cEnts[ci]; break; }
            }
            return true;
        }
        if (isTrain && Buildings.GetRef(bId).DefId == (ushort)VisualKind.BuildingTrainStation)
        {
            if (QueuedTrainCount < 3 && Economy.Steel >= steelCost && BuildingCatalog.IsBuildingUnlocked(this, (ushort)VisualKind.BuildingTrainStation))
            {
                Economy.Steel -= steelCost;
                QueuedTrainStationEntity = bId;
                QueuedTrainCount++;
                return true;
            }
            return false;
        }
        if (!isTrain && DualFactories.Has(bId))
        {
            if (!BuildingCatalog.IsBuildingUnlocked(this, (ushort)VisualKind.BuildingDualFactory)) return false;
            if (Economy.Steel < steelCost) return false;
            ref DualFactoryComponent df = ref DualFactories.GetRef(bId);
            bool wasEmpty = df.QueueCount == 0;
            if (df.TryEnqueue(unitKind))
            {
                Economy.Steel -= steelCost;
                if (wasEmpty && reqMil != (df.MilitaryMode != 0))
                {
                    df.IsRetooling = 1;
                    df.RetoolProgress = 0f;
                }
                return true;
            }
        }
        return false;
    }

    public bool GarrisonBunkerImmediate(EntityId bunkerId)
    {
        if (!Buildings.Has(bunkerId) || !CombatUnits.Has(bunkerId)) return false;
        ref readonly BuildingComponent b = ref Buildings.GetRef(bunkerId);
        if (b.FactionId != 0 || b.DefId != (ushort)VisualKind.BuildingBunker) return false;
        ref CombatUnitComponent bu = ref CombatUnits.GetRef(bunkerId);
        if (bu.GarrisonCount >= 4) return false;
        ref readonly SimTransform2D bt = ref Transforms.GetRef(bunkerId);
        EntityId best = EntityId.None;
        float bestSq = 18f * 18f;
        ReadOnlySpan<EntityId> cEnts = Citizens.Entities;
        for (int i = 0; i < cEnts.Length; i++)
        {
            EntityId cid = cEnts[i];
            if (CitizenRoutines.Has(cid) && CitizenRoutines.GetRef(cid).Phase is RoutinePhase.Garrisoned or RoutinePhase.Hospitalized or RoutinePhase.Training) continue;
            ref readonly CitizenComponent c = ref Citizens.GetRef(cid);
            if (c.Class != CitizenClass.Soldier && c.IsMilitia == 0) continue;
            if (!Transforms.Has(cid)) continue;
            ref readonly SimTransform2D ct = ref Transforms.GetRef(cid);
            float dSq = ((ct.CurrX - bt.CurrX) * (ct.CurrX - bt.CurrX)) + ((ct.CurrY - bt.CurrY) * (ct.CurrY - bt.CurrY));
            if (dSq < bestSq) { bestSq = dSq; best = cid; }
        }
        if (!best.IsValid) return false;
        // Park the real entity inside the bunker (preserves HP, Temp, Hunger, Morale, Class, IsMilitia, Ammo, Profile).
        if (!CitizenRoutines.Has(best))
        {
            CitizenRoutines.Add(best, new CitizenRoutineComponent { HomeEntity = bunkerId, AssignedShift = ShiftPhase.Day });
        }
        ref CitizenRoutineComponent rt = ref CitizenRoutines.GetRef(best);
        rt.Phase = RoutinePhase.Garrisoned;
        rt.WorkplaceEntity = bunkerId;
        ref SimTransform2D gtr = ref Transforms.GetRef(best);
        gtr.CurrX = bt.CurrX; gtr.CurrY = bt.CurrY; gtr.PrevX = bt.CurrX; gtr.PrevY = bt.CurrY;
        if (CombatUnits.Has(best))
        {
            ref CombatUnitComponent gcu = ref CombatUnits.GetRef(best);
            gcu.IsSelected = 0;
            gcu.ControlGroupMask = 0;
        }
        bu.GarrisonCount++;
        return true;
    }

    public bool UngarrisonBunkerImmediate(EntityId bunkerId)
    {
        if (!Buildings.Has(bunkerId) || !CombatUnits.Has(bunkerId)) return false;
        ref readonly BuildingComponent b = ref Buildings.GetRef(bunkerId);
        if (b.FactionId != 0 || b.DefId != (ushort)VisualKind.BuildingBunker) return false;
        ref CombatUnitComponent bu = ref CombatUnits.GetRef(bunkerId);
        if (bu.GarrisonCount == 0) return false;
        ref readonly SimTransform2D bt = ref Transforms.GetRef(bunkerId);
        // Release parked citizen entity first so no HP/ammo/class cheat occurs.
        ReadOnlySpan<EntityId> rtEnts = CitizenRoutines.Entities;
        for (int i = 0; i < rtEnts.Length; i++)
        {
            EntityId cid = rtEnts[i];
            ref CitizenRoutineComponent rt = ref CitizenRoutines.GetRef(cid);
            if (rt.Phase == RoutinePhase.Garrisoned && rt.WorkplaceEntity == bunkerId)
            {
                rt.Phase = RoutinePhase.AtHome;
                rt.WorkplaceEntity = EntityId.None;
                if (Transforms.Has(cid))
                {
                    ref SimTransform2D ctr = ref Transforms.GetRef(cid);
                    ctr.CurrX = bt.CurrX + 2.8f; ctr.CurrY = bt.CurrY;
                    ctr.PrevX = ctr.CurrX; ctr.PrevY = ctr.CurrY;
                }
                bu.GarrisonCount--;
                return true;
            }
        }
        // Fallback ONLY for pre-seeded Sandbox bunkers that started with GarrisonCount > 0 and no parked entity.
        if (IsSandboxMode == 0)
        {
            bu.GarrisonCount = 0;
            return false;
        }
        EntityId sid = SpawnCitizen(bt.CurrX + 2.8f, bt.CurrY, CitizenClass.Soldier);
        CitizenRoutines.Add(sid, new CitizenRoutineComponent { HomeEntity = bunkerId, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        CombatUnits.Add(sid, new CombatUnitComponent
        {
            FactionId = 0, IsMilitarySelectable = 1, MaxHp = 85f, CurrentHp = 85f,
            AttackDamage = 11f, AttackRange = 12f, AttackCooldown = 0.8f, Ammo = 24f, MaxAmmo = 24f,
            Armor = ArmorClass.Light,
        });
        bu.GarrisonCount--;
        return true;
    }

    public EntityId SpawnBuilding(int tileX, int tileY, ushort defId, int districtId = 0, byte rotationStep45 = 0, byte factionId = 0, bool playerPlaced = false)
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
        if (Chunks.CanCreateChunk(chunkCoord)) Chunks.GetOrCreateChunk(chunkCoord);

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
            bool zeroFreeResources = playerPlaced;
            AttachM1BuildingComponents(id, tileX, tileY, (VisualKind)defId, isRebuild: zeroFreeResources, zeroFreeResources: zeroFreeResources);
        }

        bool isSolid = !IsLinearInfra(defId) && defId != (ushort)VisualKind.BuildingRuined;
        MarkAllCachesDirty(solidChanged: isSolid);
        return id;
    }

    private void AttachM1BuildingComponents(EntityId id, int tileX, int tileY, VisualKind kind, bool isRebuild = false, bool zeroFreeResources = false)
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
            float startVol = zeroFreeResources ? 0f : kind switch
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
                    be.RadiusTiles = 24;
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
                    HotMealsBuffer = zeroFreeResources ? 0f : 24f,
                    MaxBuffer = 160f,
                });
                break;
            case VisualKind.BuildingSnowplowGarage:
                if (!isRebuild) SpawnSnowplow(id, tileX, tileY + 2);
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
                        Armor = ArmorClass.Fortified,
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
            Armor = ArmorClass.Armored,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        if (Chunks.CanCreateChunk(cc)) Chunks.GetOrCreateChunk(cc);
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
            FactionId = 0, IsMilitarySelectable = 0, MaxHp = 110f, CurrentHp = 110f, Armor = ArmorClass.Armored,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        if (Chunks.CanCreateChunk(cc)) Chunks.GetOrCreateChunk(cc);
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
            Armor = ArmorClass.Light,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        if (Chunks.CanCreateChunk(cc)) Chunks.GetOrCreateChunk(cc);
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
            if (CitizenRoutines.Has(entities[i]) && CitizenRoutines.GetRef(entities[i]).Phase == RoutinePhase.Garrisoned) continue;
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
            int row = offset / 3;
            units[i].MoveOrderY = wz + (row - 0.5f) * 1.4f;
            units[i].HasMoveOrder = 1;
            offset++;
        }
    }

    public void ToggleEmergencyMilitia()
    {
        if (Economy.MilitiaCount > 0)
        {
            // Demobilize back to civilian Worker pool, refund remaining Ammo, persist HP ratio, and start cooldown.
            ReadOnlySpan<EntityId> cEntities = Citizens.Entities;
            for (int i = 0; i < cEntities.Length; i++)
            {
                EntityId ce = cEntities[i];
                ref CitizenComponent cit = ref Citizens.GetRef(ce);
                if (cit.IsMilitia == 0) continue;
                cit.IsMilitia = 0;
                if (CombatUnits.Has(ce))
                {
                    ref readonly CombatUnitComponent cu = ref CombatUnits.GetRef(ce);
                    if (cu.Ammo > 0f) Economy.Ammo += cu.Ammo;
                    if (cu.MaxHp > 0f) cit.Health = Math.Clamp((cu.CurrentHp / cu.MaxHp) * 100f, 1f, 100f);
                }
                if (CitizenRoutines.Has(ce))
                {
                    ref CitizenRoutineComponent crt = ref CitizenRoutines.GetRef(ce);
                    if (crt.Phase == RoutinePhase.Garrisoned)
                    {
                        EntityId bnk = crt.WorkplaceEntity;
                        if (bnk.IsValid && CombatUnits.Has(bnk) && CombatUnits.GetRef(bnk).GarrisonCount > 0)
                        {
                            CombatUnits.GetRef(bnk).GarrisonCount--;
                        }
                        crt.Phase = RoutinePhase.AtHome;
                        crt.WorkplaceEntity = EntityId.None;
                        if (Transforms.Has(ce))
                        {
                            ref SimTransform2D ctr = ref Transforms.GetRef(ce);
                            ctr.CurrX += 2.2f;
                            ctr.PrevX = ctr.CurrX;
                        }
                    }
                }
                CombatUnits.Remove(ce);
            }
            Economy.MilitiaCount = 0;
            MilitiaCooldownSeconds = 15f;
            return;
        }

        if (MilitiaCooldownSeconds > 0f) return;
        if (EnforceDepositPlacement != 0)
        {
            bool hasArmory = false;
            ReadOnlySpan<EntityId> bEnts = Buildings.Entities;
            for (int bi = 0; bi < bEnts.Length; bi++)
            {
                ref readonly BuildingComponent bc = ref Buildings.GetRef(bEnts[bi]);
                if (bc.FactionId == 0 && bc.DefId == (ushort)VisualKind.BuildingMilitiaArmory && bc.CurrentHp > 0f)
                {
                    hasArmory = true;
                    break;
                }
            }
            if (!hasArmory) return;
        }

        // Mobilize up to 4 available Workers as emergency Militia using real Economy.Ammo and citizen HP.
        int mobilized = 0;
        ReadOnlySpan<EntityId> entities = Citizens.Entities;
        for (int i = 0; i < entities.Length && mobilized < 4; i++)
        {
            EntityId cid = entities[i];
            ref CitizenComponent cit = ref Citizens.GetRef(cid);
            if (cit.Class != CitizenClass.Worker || cit.IsMilitia != 0) continue;
            if (CitizenRoutines.Has(cid) && CitizenRoutines.GetRef(cid).Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.Garrisoned)
            {
                continue;
            }
            float ammoTake = MathF.Min(16f, MathF.Max(0f, Economy.Ammo));
            Economy.Ammo -= ammoTake;
            float hpFrac = Math.Clamp(cit.Health / 100f, 0.1f, 1.0f);
            cit.IsMilitia = 1;
            CombatUnits.Add(cid, new CombatUnitComponent
            {
                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 60f, CurrentHp = 60f * hpFrac,
                AttackDamage = 6f, AttackRange = 10f, AttackCooldown = 1.0f, Ammo = ammoTake, MaxAmmo = 20f,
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

        // Add Tier 2/3 military & dual-production buildings snapped to exact 8x8 square lots!
        SpawnBuilding(-32, -16, (ushort)VisualKind.BuildingBarracks, districtId: 0);
        SpawnBuilding(-32, 8, (ushort)VisualKind.BuildingMilitiaArmory, districtId: 0);
        EntityId ammoFac = SpawnBuilding(-16, 8, (ushort)VisualKind.BuildingAmmoFactory, districtId: 0);
        EntityId dualFac = SpawnBuilding(-8, 8, (ushort)VisualKind.BuildingDualFactory, districtId: 0);
        EntityId bW1 = SpawnBuilding(-38, 0, (ushort)VisualKind.BuildingBunker, districtId: 0);
        if (CombatUnits.Has(bW1)) CombatUnits.GetRef(bW1).GarrisonCount = 1;
        EntityId bW2 = SpawnBuilding(-38, -14, (ushort)VisualKind.BuildingBunker, districtId: 0);
        if (CombatUnits.Has(bW2)) CombatUnits.GetRef(bW2).GarrisonCount = 1;

        // Armed Half-Track patrolling west + Rubble Tractor standing by on the open Grand N-S Boulevard edge.
        SpawnHalfTrack(-20f, -3.5f, factionId: 0);
        SpawnRubbleTractor(-1.8f, 4.5f);

        // Upgrade existing Soldiers into selectable infantry squads + add 4 extra Soldiers & 2 extra Drivers!
        EntityId home = FindBuildingAtTile(16, 8, 2);
        // Assign dedicated crews to AmmoFactory & DualFactory so the Chemicals dilemma (Invariant #5) runs from Tick 0!
        void StaffUnit(EntityId wp, float x, float y, CitizenClass cls, ShiftPhase shift, RoutinePhase phase)
        {
            EntityId cid = SpawnCitizen(x, y, cls);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = wp, AssignedShift = shift, Phase = phase });
        }
        StaffUnit(ammoFac, -16f, 8f, CitizenClass.Worker, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(ammoFac, -16f, 8f, CitizenClass.Worker, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(ammoFac, -16f, 8f, CitizenClass.Engineer, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(ammoFac, 16f, 8f, CitizenClass.Engineer, ShiftPhase.Night, RoutinePhase.AtHome);
        StaffUnit(dualFac, -8f, 8f, CitizenClass.Worker, ShiftPhase.Day, RoutinePhase.Working);
        StaffUnit(dualFac, -8f, 8f, CitizenClass.Engineer, ShiftPhase.Day, RoutinePhase.Working);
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
                Transforms.GetRef(cEntities[i]).CurrX = -22f + (i % 4) * 1.4f;
                Transforms.GetRef(cEntities[i]).CurrY = -3.5f + ((i % 2) * 1.5f);
            }
        }
        for (int s = 0; s < 4; s++)
        {
            EntityId sid = SpawnCitizen(-26f + (s * 1.2f), -3.5f, CitizenClass.Soldier);
            CitizenRoutines.Add(sid, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
            CombatUnits.Add(sid, new CombatUnitComponent
            {
                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 80f, CurrentHp = 80f,
                AttackDamage = 9f, AttackRange = 13f, AttackCooldown = 0.85f, Ammo = 24f, MaxAmmo = 30f,
            });
        }
        for (int d = 0; d < 2; d++)
        {
            EntityId did = SpawnCitizen(-8f + (d * 2f), -3.5f, CitizenClass.Driver);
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
        SpatialCollisionSystem.ResolveAll(this);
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
            Armor = ArmorClass.Armored,
        });
        M5UnitKinds.Add(id, new M5UnitKindComponent
        {
            Kind = factionId == 2 ? VisualKind.VehicleTrenchTank : VisualKind.VehicleMediumTank,
            Faction = (RivalFactionId)factionId,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        if (Chunks.CanCreateChunk(cc)) Chunks.GetOrCreateChunk(cc);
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
            Armor = ArmorClass.Armored,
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
        if (Chunks.CanCreateChunk(cc)) Chunks.GetOrCreateChunk(cc);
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
            Armor = ArmorClass.Fortified,
        });
        ArmoredTrains.Add(id, new ArmoredTrainComponent
        {
            FactionId = factionId,
            RailMinX = minX,
            RailMaxX = maxX,
            RailY = railY,
            Direction = 1,
            DirX = 1,
            DirY = 0,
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
        Economy.AdditiveReservePool = 0f;
        DepositPhysicalAdditiveBounty(90f);

        // Player northern armored rail corridor (y = -24, x = -28..24) + Train Station + forward Radar + Player Armored Train.
        LayRailLine(-28, 24, -24, factionId: 0);
        SpawnBuilding(-16, -24, (ushort)VisualKind.BuildingTrainStation, districtId: 0, factionId: 0);
        SpawnBuilding(-24, -29, (ushort)VisualKind.BuildingRadar, districtId: 0, factionId: 0);
        SpawnArmoredTrain(0, -24, -28, 24, factionId: 0, FluidType.AdditiveDiesel, isIncendiary: false);

        // Player Tier 3 mobile force: Medium Tank centered on 3.70m x=20 avenue + eastern defensive Bunkers on 8x8 lots + Artillery.
        EntityId m5b1 = SpawnBuilding(24, 8, (ushort)VisualKind.BuildingBunker, districtId: 0, factionId: 0);
        if (CombatUnits.Has(m5b1)) CombatUnits.GetRef(m5b1).GarrisonCount = 1;
        EntityId m5b2 = SpawnBuilding(24, -8, (ushort)VisualKind.BuildingBunker, districtId: 0, factionId: 0);
        if (CombatUnits.Has(m5b2)) CombatUnits.GetRef(m5b2).GarrisonCount = 1;
        EntityId heroTank = SpawnMediumTank(20.5f, 2.0f, factionId: 0);
        Transforms.GetRef(heroTank).RotationStep45 = 4; // Facing west down the south boulevard!
        SpawnArtillery(-12f, -12f, factionId: 0, fireOnRadarBlip: true);

        // Rival #2 — Trench State persistent outpost (east, factionId = 2) + supplied Rival Oil Well (no AFK self-surrender!) + Bunker + Trench Tank!
        EntityId trenchOutpost = SpawnBuilding(40, -24, (ushort)VisualKind.BuildingRivalOutpost, districtId: 2, factionId: 2);
        FactionDiplomacy[2].OutpostEntity = trenchOutpost;
        SpawnBuilding(44, -18, (ushort)VisualKind.BuildingOilWell, districtId: 2, factionId: 2);
        SpawnBuilding(34, -18, (ushort)VisualKind.BuildingBunker, districtId: 2, factionId: 2);
        EntityId trenchBunker = FindBuildingAtTile(34, -18, 1);
        if (trenchBunker.IsValid && CombatUnits.Has(trenchBunker))
        {
            ref CombatUnitComponent tbc = ref CombatUnits.GetRef(trenchBunker);
            tbc.FactionId = 2;
            tbc.GarrisonCount = 1;
        }
        SpawnMediumTank(30.5f, -12.5f, factionId: 2);

        // Rival #3 — Rail Consortium corridor (north, y = -34, x = -30..26) + Incendiary Armored Train!
        LayRailLine(-30, 26, -34, factionId: 3);
        SpawnArmoredTrain(-22, -34, -30, 26, factionId: 3, FluidType.AdditiveDiesel, isIncendiary: true);

        // Rival #1 — Nomad scouts positioned near western & northern frontier (triggers living-world skirmishes!).
        SpawnNomadRaider(-32f, -30f, FluidType.AdditiveDiesel);
        SpawnNomadRaider(-34f, -26f, FluidType.CommonDiesel);

        PipelineGraph.RefreshTopology(this);
        UpdateThermalGrids();
        VisibilityAndRadarSystem.Step(this, 0f);
        SpatialCollisionSystem.ResolveAll(this);
        SyncInitialM1Telemetry();
        ExportSnapshot();
    }

    public void PopulateM8InfiniteFrontierScenario(DifficultyMode difficulty = DifficultyMode.Standard)
    {
        PopulateM5FrontierWarScenario();
        Difficulty = difficulty;
        if (difficulty != DifficultyMode.Standard)
        {
            float resMult = difficulty == DifficultyMode.Harsh ? 0.78f : 0.65f;
            float tempDrop = difficulty == DifficultyMode.Harsh ? 4f : 8f;
            Economy.Steel *= resMult;
            Economy.CrudeOil *= resMult;
            Economy.RawFood *= resMult;
            Economy.Chemicals *= resMult;
            Economy.Ammo *= resMult;
            SetAmbientTempInternal(AmbientTempC - tempDrop);
        }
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

    public void PopulateMinuteZeroExpeditionScenario(DifficultyMode difficulty = DifficultyMode.Standard)
    {
        Difficulty = difficulty;
        GameMode = GameModeKind.ExpeditionFirstWhiteout;
        EnforceTechUnlocks = 1;
        EnforceDepositPlacement = 1;
        IsSandboxMode = 0;
        OnboardingStep = 0;

        float resMult = difficulty switch
        {
            DifficultyMode.Standard => 1.0f,
            DifficultyMode.Harsh => 0.75f,
            _ => 0.65f, // Ironman
        };
        Economy.Steel = difficulty switch
        {
            DifficultyMode.Standard => 160f,
            DifficultyMode.Harsh => 140f,
            _ => 125f, // Ironman
        };
        Economy.CrudeOil = 95f * resMult;
        Economy.RawFood = 60f * resMult;
        Economy.Chemicals = 25f * resMult;
        Economy.Ammo = 30f * resMult;
        Economy.AdditiveReservePool = 0f;

        // Guarantee accessible Tier 1 & Tier 2 deposit patches around the landing site (no ice ridges in [-12..12]!).
        Chunks.StampDepositPatchWorld(-16, -8, 3, 2);   // Oil West
        Chunks.StampDepositPatchWorld(24, -16, 3, 2);   // Oil East
        Chunks.StampDepositPatchWorld(16, 8, 3, 3);     // Ore SE
        Chunks.StampDepositPatchWorld(-24, 16, 3, 3);   // Ore SW
        Chunks.StampDepositPatchWorld(-32, 24, 3, 4);   // Chemical SW
        for (int z = -12; z <= 12; z++)
        {
            for (int x = -12; x <= 12; x++)
            {
                (ChunkCoord cc, int lx, int ly) = ChunkManager.WorldToChunk(x, z);
                WorldChunk ch = Chunks.GetOrCreateChunk(cc);
                int idx = WorldChunk.CellIndex(lx, ly);
                if (ch.Surface[idx].TerrainKind == 1) ch.Surface[idx].TerrainKind = 0;
            }
        }

        // Compact staging road cross out from the Expedition Core
        for (int x = -14; x <= 14; x++) SetRoadTile(x, 4, 1);
        for (int y = -10; y <= 10; y++) SetRoadTile(4, y, 1);

        // Minute-0 Core (sole initial building — holds physical starter rations in OutputBuffer so Tick 1 preserves them!)
        EntityId core = SpawnBuilding(0, 0, (ushort)VisualKind.BuildingExpeditionCore, districtId: 0, factionId: 0);
        Buildings.GetRef(core).OutputBuffer = Economy.RawFood;

        // 45 expedition citizens in 3 deterministic organic huddles clear of roads (x=4 / y=4), doorway & Day-0 lots.
        for (int w = 0; w < 33; w++)
        {
            int huddle = w / 11;
            int idx = w % 11;
            float angle = (idx * 2.39996f) + (huddle * 1.15f); // Golden-angle deterministic cluster
            float rad = 0.55f + (MathF.Sqrt((idx + 0.5f) / 11.0f) * 1.65f);
            float cx = huddle switch { 0 => -5.4f, 1 => -6.8f, _ => 8.4f };
            float cz = huddle switch { 0 => 6.9f, 1 => -5.6f, _ => 7.6f };
            SimMath.SinCos(angle, out float sinA, out float cosA);
            float wx = cx + (cosA * rad);
            float wz = cz + (sinA * rad);
            EntityId cid = SpawnCitizen(wx, wz, CitizenClass.Worker);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = core, AssignedShift = (w % 2 == 0) ? ShiftPhase.Day : ShiftPhase.Night, Phase = RoutinePhase.AtHome });
        }
        for (int e = 0; e < 4; e++)
        {
            EntityId cid = SpawnCitizen(-3.2f + e * 2.1f, -5.0f, CitizenClass.Engineer);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = core, AssignedShift = (e % 2 == 0) ? ShiftPhase.Day : ShiftPhase.Night, Phase = RoutinePhase.AtHome });
        }
        EntityId drv0 = EntityId.None, drv1 = EntityId.None;
        for (int d = 0; d < 4; d++)
        {
            EntityId cid = SpawnCitizen(5.6f + (d * 1.1f), -2.2f + (d * 1.2f), CitizenClass.Driver);
            if (d == 0) drv0 = cid;
            if (d == 1) drv1 = cid;
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = core, AssignedShift = (d % 2 == 0) ? ShiftPhase.Day : ShiftPhase.Night, Phase = RoutinePhase.AtHome });
        }
        for (int s = 0; s < 4; s++)
        {
            EntityId sid = SpawnCitizen(-5.8f - (s * 0.4f), -1.8f + (s * 1.5f), CitizenClass.Soldier);
            CitizenRoutines.Add(sid, new CitizenRoutineComponent { HomeEntity = core, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
            CombatUnits.Add(sid, new CombatUnitComponent
            {
                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 85f, CurrentHp = 85f,
                AttackDamage = 11f, AttackRange = 12f, AttackCooldown = 0.8f, Ammo = 24f, MaxAmmo = 24f,
                Armor = ArmorClass.Light,
            });
        }

        // Initial fleet: 1 Snowplow + 1 Cargo Half-Track (Common Diesel, Drivers bound!)
        EntityId plow = SpawnSnowplow(core, 4.5f, 4.5f);
        Vehicles.GetRef(plow).DriverEntity = drv0;
        Vehicles.GetRef(plow).IdleWarmToggle = 1;
        EntityId ht = SpawnHalfTrack(4.5f, -4.5f, factionId: 0);
        ref VehicleComponent htv = ref Vehicles.GetRef(ht);
        htv.FuelType = FluidType.CommonDiesel;
        htv.DriverEntity = drv1;
        htv.VehicleRole = 1; // CargoHauler
        htv.IdleWarmToggle = 1;

        // Zone 1 Perimeter Rivals (supplied Nomad Camp, supplied Trench Outpost + Tank, Consortium Rail Corridor)
        NomadCampEntity = SpawnBuilding(-42, -16, (ushort)VisualKind.BuildingRivalOutpost, districtId: 1, factionId: 1);
        FactionDiplomacy[1].OutpostEntity = NomadCampEntity;
        SpawnBuilding(-48, -16, (ushort)VisualKind.BuildingOilWell, districtId: 1, factionId: 1);
        EntityId trenchOp = SpawnBuilding(42, -24, (ushort)VisualKind.BuildingRivalOutpost, districtId: 2, factionId: 2);
        FactionDiplomacy[2].OutpostEntity = trenchOp;
        SpawnBuilding(46, -18, (ushort)VisualKind.BuildingOilWell, districtId: 2, factionId: 2);
        SpawnMediumTank(38f, -20f, factionId: 2);
        LayRailLine(-30, 24, -36, factionId: 3);
        SpawnArmoredTrain(-20, -36, -30, 24, factionId: 3, FluidType.AdditiveDiesel, isIncendiary: true);

        // Pre-mark central chunks populated so frontier streaming only expands outside the landing site.
        for (int cy = -1; cy <= 0; cy++)
        {
            for (int cx = -1; cx <= 0; cx++)
            {
                Chunks.GetOrCreateChunk(new ChunkCoord(cx, cy)).IsPopulated = 1;
            }
        }
        float tempOff = difficulty switch
        {
            DifficultyMode.Standard => 0f,
            DifficultyMode.Harsh => -4f,
            _ => -6f,
        };
        ClimateAndForecastSystem.EnsureForecastHorizon(Climate, Seed, 0, tempOff);
        SetAmbientTempInternal(-15f + tempOff);
        PipelineGraph.RefreshTopology(this);
        UpdateThermalGrids();
        VisibilityAndRadarSystem.Step(this, 0f);
        SpatialCollisionSystem.ResolveAll(this);
        SyncInitialM1Telemetry();
        ExportSnapshot();
    }

    private void StepOnboardingProgress()
    {
        if (OnboardingStep >= 4) return;
        bool hasWell = false, hasRef = false, hasBoiler = false, hasFoundry = false, hasHouse = false, hasGh = false, hasCant = false, hasRadar = false, hasValve = false;
        ReadOnlySpan<EntityId> bEnts = Buildings.Entities;
        Span<BuildingComponent> bData = Buildings.Data;
        for (int i = 0; i < bEnts.Length; i++)
        {
            if (bData[i].FactionId != 0 || bData[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            switch ((VisualKind)bData[i].DefId)
            {
                case VisualKind.BuildingOilWell: hasWell = true; break;
                case VisualKind.BuildingRefinery: hasRef = true; break;
                case VisualKind.BuildingBoiler: hasBoiler = true; break;
                case VisualKind.BuildingSteelFoundry: hasFoundry = true; break;
                case VisualKind.BuildingHousing: hasHouse = true; break;
                case VisualKind.BuildingGreenhouse: hasGh = true; break;
                case VisualKind.BuildingCanteen: hasCant = true; break;
                case VisualKind.BuildingRadar: hasRadar = true; break;
                case VisualKind.BuildingValve: hasValve = true; break;
            }
        }
        if (OnboardingStep == 0 && hasWell && hasRef && hasBoiler && hasFoundry) OnboardingStep = 1;
        if (OnboardingStep == 1 && hasHouse && hasGh && hasCant) OnboardingStep = 2;
        if (OnboardingStep == 2 && hasRadar && hasValve) OnboardingStep = 3;
        if (OnboardingStep == 3 && Economy.TotalAdditiveProduced > 0.5f && Milestones.RepelledFirstNomadRaid != 0) OnboardingStep = 4;
    }

    private EntityId SpawnSandboxRuin(int tileX, int tileY, ushort originalDefId, int districtId, bool withFire)
    {
        EntityId id = SpawnBuilding(tileX, tileY, (ushort)VisualKind.BuildingRuined, districtId: districtId);
        ref BuildingComponent b = ref Buildings.GetRef(id);
        b.CurrentHp = 0f;
        b.Band = IntegrityBand.Ruin;
        b.Flags = BuildingFlags.IsRubble | BuildingFlags.HasBlueprint;

        (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(tileX, tileY);
        if (Chunks.TryGetChunk(coord, out WorldChunk? ch) && ch != null)
        {
            ch.Surface[WorldChunk.CellIndex(lx, ly)].RubbleLevel = 200;
            ch.DirtySurface = true;
        }

        Rubbles.Add(id, new RubbleComponent
        {
            OriginalDefId = originalDefId,
            Destiny = RuinDestiny.Reconstruct,
            ClearProgress = 0f,
            RebuildProgress = 0f,
            SalvageSteel = 12f,
            Priority = BuildingCatalog.Get((VisualKind)originalDefId).DefaultPriority,
        });

        if (withFire)
        {
            EntityId fireId = Entities.Create();
            Transforms.Add(fireId, new SimTransform2D { PrevX = tileX, PrevY = tileY, CurrX = tileX, CurrY = tileY });
            ChemicalFires.Add(fireId, new ChemicalFireComponent
            {
                RemainingSeconds = 600f,
                InitialSeconds = 600f,
                RadiusTiles = 3,
                SmokeRadiusTiles = 6,
                HeatOutput = 36f,
                SourceDieselVolume = 80f,
            });
            HeatEmitters.Add(fireId, new HeatEmitterComponent { HeatOutput = 36f, RadiusTiles = 5, Active = 1 });
            Chunks.MarkThermalDirtyInRadius(tileX, tileY, 5);
        }

        return id;
    }

    public void PopulateSandboxMetropolisScenario()
    {
        IsSandboxMode = 1;
        // Realistic starting reserves aligned with engine caps (no infinite cheat pools):
        // 6 OilWells + 4 Refineries + 3 ChemPlants + 3 AdditiveRefineries sustain multi-day play,
        // then genuinely collapse toward Cold Crank implosion once core deposits deplete to their 20% floor.
        Economy.Steel = 850f;
        Economy.CrudeOil = 360f;
        Economy.RawFood = 180f;
        Economy.Chemicals = 240f;
        Economy.AdditiveReservePool = 0f; // Physical Additive lives inside ReserveTanks/AdditiveRefineries (zero phantom pool).
        Economy.Ammo = 180f;
        DistrictPolicies[0].BlizzardProtocol = BlizzardProtocol.AutoInjectAdditive;
        // Opening Cold-War armed standoff truce (~4.3 days @ 1x) before frontier tensions go hot.
        for (int f = 1; f <= 3; f++)
        {
            FactionDiplomacy[f].Status = DiplomacyStatus.Truce;
            FactionDiplomacy[f].TruceRemainingSeconds = 1800f;
        }

        // ── Symmetric Heated & Paved Boulevard Grid (exact 8x8 modular square lots) ──
        for (int x = -44; x <= 40; x++)
        {
            byte tier = (x >= -20 && x <= 32) ? (byte)3 : (byte)2;
            SetRoadTile(x, -5, tier);
            SetRoadTile(x, -4, tier);
            SetRoadTile(x, -3, tier);
        }
        for (int y = -20; y <= 34; y++)
        {
            byte tier = (y >= -16 && y <= 24) ? (byte)3 : (byte)2;
            SetRoadTile(-1, y, tier);
            SetRoadTile(0, y, tier);
            SetRoadTile(1, y, tier);
        }
        for (int x = -42; x <= 38; x++) SetRoadTile(x, -12, 2);
        for (int x = -42; x <= 38; x++) SetRoadTile(x, 4, x >= 2 ? (byte)3 : (byte)2);
        for (int x = -42; x <= 38; x++) SetRoadTile(x, 12, 2);
        for (int x = -42; x <= 38; x++) SetRoadTile(x, 20, 2);
        for (int x = -42; x <= 38; x++) SetRoadTile(x, 28, 2);
        for (int y = -18; y <= 30; y++)
        {
            SetRoadTile(-36, y, 1);
            SetRoadTile(-28, y, 1);
            SetRoadTile(-20, y, 1);
            if (y != -8) SetRoadTile(-12, y, 1);
            if (y != 8) SetRoadTile(12, y, 2);
            SetRoadTile(20, y, 2);
            SetRoadTile(28, y, 2);
            SetRoadTile(36, y, 2);
        }

        // Light snow dusting on non-heated avenues so both active Snowplows work from Tick 0.
        IReadOnlyList<WorldChunk> preChunks = Chunks.OrderedChunks;
        for (int c = 0; c < preChunks.Count; c++)
        {
            SurfaceCell[] surface = preChunks[c].Surface;
            for (int i = 0; i < surface.Length; i++)
            {
                if (surface[i].RoadTier is 1 or 2)
                {
                    surface[i].SnowDepth = 24;
                }
            }
            preChunks[c].DirtySurface = true;
        }

        // ── Northern Twin-Rail Viaducts (2-tile abutment buffers keep trains flush inside rails) ──
        LayRailLine(-40, 36, -24, factionId: 0);
        EntityId station1 = SpawnBuilding(-16, -24, (ushort)VisualKind.BuildingTrainStation, districtId: 0, factionId: 0);
        EntityId station2 = SpawnBuilding(16, -24, (ushort)VisualKind.BuildingTrainStation, districtId: 0, factionId: 0);
        SpawnArmoredTrain(-4, -24, -38, 34, factionId: 0, FluidType.AdditiveDiesel, isIncendiary: false);

        LayRailLine(-40, 40, -34, factionId: 3);
        SpawnArmoredTrain(-18, -34, -38, 38, factionId: 3, FluidType.AdditiveDiesel, isIncendiary: true);

        // ── Row y = -16 ──
        EntityId well1 = SpawnBuilding(-40, -16, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        EntityId well2 = SpawnBuilding(-32, -16, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        EntityId ref1 = SpawnBuilding(-24, -16, (ushort)VisualKind.BuildingRefinery, districtId: 0);
        EntityId ref2 = SpawnBuilding(-16, -16, (ushort)VisualKind.BuildingRefinery, districtId: 0);
        EntityId garage1 = SpawnBuilding(-8, -16, (ushort)VisualKind.BuildingSnowplowGarage, districtId: 0);
        SpawnBuilding(8, -16, (ushort)VisualKind.BuildingReserveTank, districtId: 0);
        EntityId core = SpawnBuilding(16, -16, (ushort)VisualKind.BuildingExpeditionCore, districtId: 0);
        EntityId housing1 = SpawnBuilding(24, -16, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing2 = SpawnBuilding(32, -16, (ushort)VisualKind.BuildingHousing, districtId: 0);

        // ── Row y = -8 (Main Trunk + Grand Boulevard Bridge #1) ──
        EntityId well3 = SpawnBuilding(-40, -8, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        EntityId well4 = SpawnBuilding(-32, -8, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        EntityId ref3 = SpawnBuilding(-24, -8, (ushort)VisualKind.BuildingRefinery, districtId: 0);
        EntityId ref4 = SpawnBuilding(-16, -8, (ushort)VisualKind.BuildingRefinery, districtId: 0);
        SpawnBuilding(-12, -8, (ushort)VisualKind.BuildingValve, districtId: 0);
        EntityId addReserve = SpawnBuilding(-8, -8, (ushort)VisualKind.BuildingReserveTank, districtId: 0);
        if (DieselReservoirs.Has(addReserve)) DieselReservoirs.GetRef(addReserve).Fluid = FluidType.AdditiveDiesel;
        SpawnBuilding(-4, -8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        SpawnBuilding(4, -8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId boiler1 = SpawnBuilding(8, -8, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        EntityId radar1 = SpawnBuilding(16, -8, (ushort)VisualKind.BuildingRadar, districtId: 0);
        EntityId hosp1 = SpawnBuilding(24, -8, (ushort)VisualKind.BuildingHospital, districtId: 0);
        EntityId housing3 = SpawnBuilding(32, -8, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId sb1 = SpawnBuilding(40, -8, (ushort)VisualKind.BuildingBunker, districtId: 0);
        if (CombatUnits.Has(sb1)) CombatUnits.GetRef(sb1).GarrisonCount = 1;

        // ── Row y = 0 ──
        EntityId well5 = SpawnBuilding(-40, 0, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        EntityId well6 = SpawnBuilding(-32, 0, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        EntityId chem1 = SpawnBuilding(-24, 0, (ushort)VisualKind.BuildingChemicalPlant, districtId: 0);
        EntityId addRef1 = SpawnBuilding(-16, 0, (ushort)VisualKind.BuildingAdditiveRefinery, districtId: 0);
        EntityId foundry1 = SpawnBuilding(-8, 0, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        EntityId gh1 = SpawnBuilding(8, 0, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        EntityId canteen1 = SpawnBuilding(16, 0, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        if (Canteens.Has(canteen1)) Canteens.GetRef(canteen1).RawFoodBuffer = 90f;
        EntityId housing4 = SpawnBuilding(24, 0, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing5 = SpawnBuilding(32, 0, (ushort)VisualKind.BuildingHousing, districtId: 0);
        SpawnSandboxRuin(40, 0, (ushort)VisualKind.BuildingReserveTank, districtId: 0, withFire: true);

        // ── Row y = +8 (Grand Boulevard Bridge #2) ──
        EntityId addRef3 = SpawnBuilding(-40, 8, (ushort)VisualKind.BuildingAdditiveRefinery, districtId: 0);
        EntityId chem2 = SpawnBuilding(-32, 8, (ushort)VisualKind.BuildingChemicalPlant, districtId: 0);
        EntityId chem3 = SpawnBuilding(-24, 8, (ushort)VisualKind.BuildingChemicalPlant, districtId: 0);
        EntityId addRef2 = SpawnBuilding(-16, 8, (ushort)VisualKind.BuildingAdditiveRefinery, districtId: 0);
        EntityId boiler2 = SpawnBuilding(-8, 8, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        SpawnBuilding(-4, 8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        SpawnBuilding(4, 8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId gh2 = SpawnBuilding(8, 8, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        SpawnBuilding(12, 8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId boiler3 = SpawnBuilding(16, 8, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        EntityId housing6 = SpawnBuilding(24, 8, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing7 = SpawnBuilding(32, 8, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId sb2 = SpawnBuilding(40, 8, (ushort)VisualKind.BuildingBunker, districtId: 0);
        if (CombatUnits.Has(sb2)) CombatUnits.GetRef(sb2).GarrisonCount = 1;

        // ── Row y = +16 (Western worker housing + Canteen #2 inside Boiler #2's heat dome!) ──
        EntityId foundry2 = SpawnBuilding(-40, 16, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        EntityId boiler5 = SpawnBuilding(-32, 16, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        EntityId foundry3 = SpawnBuilding(-48, 16, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        EntityId housing8 = SpawnBuilding(-24, 16, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing9 = SpawnBuilding(-16, 16, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId canteen2 = SpawnBuilding(-8, 16, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        if (Canteens.Has(canteen2)) Canteens.GetRef(canteen2).RawFoodBuffer = 90f;
        EntityId gh3 = SpawnBuilding(8, 16, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        EntityId hosp2 = SpawnBuilding(16, 16, (ushort)VisualKind.BuildingHospital, districtId: 0);
        EntityId boiler4 = SpawnBuilding(24, 16, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        EntityId housing10 = SpawnBuilding(32, 16, (ushort)VisualKind.BuildingHousing, districtId: 0);

        // ── Row y = +24 (Grand Boulevard Bridge #3) ──
        EntityId radar2 = SpawnBuilding(-40, 24, (ushort)VisualKind.BuildingRadar, districtId: 0);
        EntityId barracks = SpawnBuilding(-32, 24, (ushort)VisualKind.BuildingBarracks, districtId: 0);
        EntityId ammo1 = SpawnBuilding(-24, 24, (ushort)VisualKind.BuildingAmmoFactory, districtId: 0);
        EntityId housing11 = SpawnBuilding(-16, 24, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId dualFac = SpawnBuilding(-8, 24, (ushort)VisualKind.BuildingDualFactory, districtId: 0);
        SpawnBuilding(-4, 24, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        SpawnBuilding(4, 24, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId garage2 = SpawnBuilding(8, 24, (ushort)VisualKind.BuildingSnowplowGarage, districtId: 0);
        EntityId techSchool = SpawnBuilding(16, 24, (ushort)VisualKind.BuildingTechSchool, districtId: 0);
        EntityId driveCenter = SpawnBuilding(24, 24, (ushort)VisualKind.BuildingDrivingCenter, districtId: 0);
        SpawnBuilding(32, 24, (ushort)VisualKind.BuildingReserveTank, districtId: 0);

        // ── Row y = +32 (Militia Armory, Ammo #2, Closed Test Line, Reconstructable Ruin & Reserve Tank #4) ──
        SpawnBuilding(-32, 32, (ushort)VisualKind.BuildingMilitiaArmory, districtId: 0);
        EntityId ammo2 = SpawnBuilding(-24, 32, (ushort)VisualKind.BuildingAmmoFactory, districtId: 0);
        EntityId southValve = SpawnBuilding(-16, 32, (ushort)VisualKind.BuildingValve, districtId: 1);
        Valves.GetRef(southValve).IsOpen = 0;
        Valves.GetRef(southValve).InjectedFluid = FluidType.CommonDiesel;
        SpawnBuilding(-16, 35, (ushort)VisualKind.BuildingPipe, districtId: 1);
        SpawnBuilding(-8, 35, (ushort)VisualKind.BuildingPipe, districtId: 1);

        SpawnSandboxRuin(8, 32, (ushort)VisualKind.BuildingHousing, districtId: 0, withFire: false);
        EntityId sb3 = SpawnBuilding(16, 32, (ushort)VisualKind.BuildingBunker, districtId: 0);
        if (CombatUnits.Has(sb3)) CombatUnits.GetRef(sb3).GarrisonCount = 1;
        SpawnBuilding(32, 32, (ushort)VisualKind.BuildingReserveTank, districtId: 0);

        // Western Perimeter Bunkers
        EntityId sb4 = SpawnBuilding(-48, -8, (ushort)VisualKind.BuildingBunker, districtId: 0);
        if (CombatUnits.Has(sb4)) CombatUnits.GetRef(sb4).GarrisonCount = 1;
        EntityId sb5 = SpawnBuilding(-48, 8, (ushort)VisualKind.BuildingBunker, districtId: 0);
        if (CombatUnits.Has(sb5)) CombatUnits.GetRef(sb5).GarrisonCount = 1;

        // ── Rival Frontier Outposts (supplied with same-faction Oil Wells so truces never starve in 200s!) ──
        EntityId trenchOutpost = SpawnBuilding(56, -24, (ushort)VisualKind.BuildingRivalOutpost, districtId: 2, factionId: 2);
        FactionDiplomacy[2].OutpostEntity = trenchOutpost;
        SpawnBuilding(62, -20, (ushort)VisualKind.BuildingOilWell, districtId: 2, factionId: 2);
        EntityId trenchBunker = SpawnBuilding(50, -16, (ushort)VisualKind.BuildingBunker, districtId: 2, factionId: 2);
        if (trenchBunker.IsValid && CombatUnits.Has(trenchBunker))
        {
            ref CombatUnitComponent tbc = ref CombatUnits.GetRef(trenchBunker);
            tbc.FactionId = 2;
            tbc.GarrisonCount = 1;
        }
        SpawnMediumTank(50.0f, -8.0f, factionId: 2);
        SpawnMediumTank(52.0f, -20.0f, factionId: 2);

        EntityId nomadOutpost = SpawnBuilding(-56, -24, (ushort)VisualKind.BuildingRivalOutpost, districtId: 1, factionId: 1);
        FactionDiplomacy[1].OutpostEntity = nomadOutpost;
        SpawnBuilding(-62, -20, (ushort)VisualKind.BuildingOilWell, districtId: 1, factionId: 1);
        SpawnNomadRaider(-52.0f, -20.0f, FluidType.AdditiveDiesel);
        SpawnNomadRaider(-52.0f, -26.0f, FluidType.CommonDiesel);
        SpawnNomadRaider(-50.0f, -14.0f, FluidType.AdditiveDiesel);

        // ── All 9 Vehicle & Train Archetypes Alive (articulated turrets #44/#45/#46) ──
        // Note: BuildingSnowplowGarage spawns 1 starter snowplow per garage (garage1 & garage2 = 2 plows!).
        // Note: Vehicles.Entities[0] is the northern ArmoredTrain! Match plow1 by HomeGarage == garage1.
        for (int vi = 0; vi < Vehicles.Count; vi++)
        {
            EntityId vid = Vehicles.Entities[vi];
            if (ArmoredTrains.Has(vid)) continue;
            if (Vehicles.Data[vi].HomeGarage == garage1)
            {
                ref SimTransform2D p1tr = ref Transforms.GetRef(vid);
                p1tr.PrevX = 0.5f; p1tr.PrevY = -3.5f; p1tr.CurrX = 0.5f; p1tr.CurrY = -3.5f;
                p1tr.RotationStep45 = 0;
            }
            else if (Vehicles.Data[vi].HomeGarage == garage2)
            {
                ref SimTransform2D p2tr = ref Transforms.GetRef(vid);
                p2tr.PrevX = 20.5f; p2tr.PrevY = 4.5f; p2tr.CurrX = 20.5f; p2tr.CurrY = 4.5f;
                p2tr.RotationStep45 = 6;
            }
        }

        SpawnHalfTrack(-20.5f, -3.5f, factionId: 0);
        SpawnHalfTrack(-1.5f, 12.5f, factionId: 0);
        SpawnRubbleTractor(2.0f, 28.5f);
        SpawnRubbleTractor(2.0f, 4.5f);

        EntityId tank1 = SpawnMediumTank(36.5f, -3.5f, factionId: 0);
        Transforms.GetRef(tank1).RotationStep45 = 0;
        EntityId tank2 = SpawnMediumTank(28.5f, 12.0f, factionId: 0);
        Transforms.GetRef(tank2).RotationStep45 = 0;

        SpawnArtillery(-12.5f, -12.0f, factionId: 0, fireOnRadarBlip: true);
        SpawnArtillery(12.5f, 20.0f, factionId: 0, fireOnRadarBlip: true);

        // ── Full Day+Night Staffing Across All 11 Housing Blocks + Core (~195 Citizens, 214 Beds) ──
        EntityId[] homes = [housing1, housing2, housing3, housing4, housing5, housing6, housing7, housing8, housing9, housing10, housing11, core];
        int[] homeUsed = new int[homes.Length];
        int[] homeCaps = new int[homes.Length];
        for (int hi = 0; hi < homes.Length; hi++)
        {
            homeCaps[hi] = Housings.Has(homes[hi]) ? Housings.GetRef(homes[hi]).Capacity : 16;
        }
        EntityId NearestHome(float wx, float wz)
        {
            int bestIdx = -1;
            float bestDistSq = float.MaxValue;
            for (int hi = 0; hi < homes.Length; hi++)
            {
                if (homeUsed[hi] >= homeCaps[hi]) continue;
                ref readonly SimTransform2D ht = ref Transforms.GetRef(homes[hi]);
                float dx = ht.CurrX - wx;
                float dz = ht.CurrY - wz;
                float dSq = (dx * dx) + (dz * dz);
                if (dSq < bestDistSq)
                {
                    bestDistSq = dSq;
                    bestIdx = hi;
                }
            }
            if (bestIdx < 0) bestIdx = 0;
            homeUsed[bestIdx]++;
            return homes[bestIdx];
        }

        void AssignCrew(EntityId workplace, CitizenClass cls, int dayCount, int nightCount)
        {
            ref readonly SimTransform2D wt = ref Transforms.GetRef(workplace);
            for (int d = 0; d < dayCount; d++)
            {
                EntityId cid = SpawnCitizen(wt.CurrX, wt.CurrY, cls);
                CitizenRoutines.Add(cid, new CitizenRoutineComponent
                {
                    HomeEntity = NearestHome(wt.CurrX, wt.CurrY),
                    WorkplaceEntity = workplace,
                    AssignedShift = ShiftPhase.Day,
                    Phase = RoutinePhase.Working,
                    ColdState = ColdStage.Comfortable,
                });
            }
            for (int n = 0; n < nightCount; n++)
            {
                EntityId home = NearestHome(wt.CurrX, wt.CurrY);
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

        // Core oil, refining, heating, food, logistics & chemical workforce (ZERO understaffed producers!)
        AssignCrew(well1, CitizenClass.Worker, 2, 2);
        AssignCrew(well2, CitizenClass.Worker, 2, 2);
        AssignCrew(well3, CitizenClass.Worker, 2, 2);
        AssignCrew(well4, CitizenClass.Worker, 2, 2);
        AssignCrew(well5, CitizenClass.Worker, 2, 2);
        AssignCrew(well6, CitizenClass.Worker, 2, 2);
        AssignCrew(ref1, CitizenClass.Worker, 3, 3);
        AssignCrew(ref2, CitizenClass.Worker, 3, 3);
        AssignCrew(ref3, CitizenClass.Worker, 3, 3);
        AssignCrew(ref4, CitizenClass.Worker, 3, 3);
        AssignCrew(boiler1, CitizenClass.Worker, 2, 2);
        AssignCrew(boiler2, CitizenClass.Worker, 2, 2);
        AssignCrew(boiler3, CitizenClass.Worker, 2, 2);
        AssignCrew(boiler4, CitizenClass.Worker, 2, 2);
        AssignCrew(chem1, CitizenClass.Worker, 2, 2);
        AssignCrew(chem2, CitizenClass.Worker, 2, 2);
        AssignCrew(chem3, CitizenClass.Worker, 2, 2);
        AssignCrew(addRef1, CitizenClass.Worker, 2, 2);
        AssignCrew(addRef2, CitizenClass.Worker, 2, 2);
        AssignCrew(addRef3, CitizenClass.Worker, 2, 2);
        AssignCrew(gh1, CitizenClass.Worker, 2, 2);
        AssignCrew(gh2, CitizenClass.Worker, 2, 2);
        AssignCrew(gh3, CitizenClass.Worker, 2, 2);
        AssignCrew(canteen1, CitizenClass.Worker, 1, 1);
        AssignCrew(canteen2, CitizenClass.Worker, 1, 1);
        AssignCrew(garage1, CitizenClass.Worker, 1, 1);
        AssignCrew(garage2, CitizenClass.Worker, 1, 1);
        AssignCrew(station1, CitizenClass.Worker, 2, 2);
        AssignCrew(station2, CitizenClass.Worker, 2, 2);
        AssignCrew(foundry1, CitizenClass.Worker, 3, 0);
        AssignCrew(foundry2, CitizenClass.Worker, 3, 0);
        AssignCrew(foundry3, CitizenClass.Worker, 3, 0);
        AssignCrew(ammo1, CitizenClass.Worker, 2, 0);
        AssignCrew(ammo2, CitizenClass.Worker, 2, 0);
        AssignCrew(dualFac, CitizenClass.Worker, 2, 0);
        AssignCrew(barracks, CitizenClass.Worker, 1, 0);
        for (int i = 0; i < 8; i++)
        {
            float wx = (i < 5) ? (-10f + i * 5.0f) : (-0.6f + (i % 2) * 1.2f);
            float wz = (i < 5) ? -3.0f : (2.0f + (i - 5) * 6.0f);
            EntityId cid = SpawnCitizen(wx, wz, CitizenClass.Worker);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = NearestHome(wx, wz), WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome, ColdState = ColdStage.Comfortable });
        }

        // Engineers (Day + Night on Chem, Additive, Hospitals & Radars + Day on Tech/Ammo/Dual)
        AssignCrew(chem1, CitizenClass.Engineer, 1, 1);
        AssignCrew(chem2, CitizenClass.Engineer, 1, 1);
        AssignCrew(chem3, CitizenClass.Engineer, 1, 1);
        AssignCrew(addRef1, CitizenClass.Engineer, 1, 1);
        AssignCrew(addRef2, CitizenClass.Engineer, 1, 1);
        AssignCrew(addRef3, CitizenClass.Engineer, 1, 1);
        AssignCrew(hosp1, CitizenClass.Engineer, 2, 2);
        AssignCrew(hosp2, CitizenClass.Engineer, 2, 2);
        AssignCrew(radar1, CitizenClass.Engineer, 1, 1);
        AssignCrew(radar2, CitizenClass.Engineer, 1, 1);
        AssignCrew(techSchool, CitizenClass.Engineer, 1, 0);
        AssignCrew(ammo1, CitizenClass.Engineer, 1, 0);
        AssignCrew(ammo2, CitizenClass.Engineer, 1, 0);
        AssignCrew(dualFac, CitizenClass.Engineer, 1, 0);
        // 6 reserve engineers (3 West near Chem/Refineries, 3 East near Boilers/Hospitals) so purges never stall production.
        for (int i = 0; i < 6; i++)
        {
            float ex = (i < 3) ? (-22.0f + i * 4.0f) : (8.0f + (i - 3) * 4.5f);
            float ez = (i < 3) ? -3.2f : -3.2f;
            EntityId cid = SpawnCitizen(ex, ez, CitizenClass.Engineer);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = NearestHome(ex, ez), WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome, ColdState = ColdStage.Comfortable });
        }

        // Drivers (Garages, Train Stations, Driving Center + strolling reserve)
        AssignCrew(garage1, CitizenClass.Driver, 1, 1);
        AssignCrew(garage2, CitizenClass.Driver, 1, 1);
        AssignCrew(station1, CitizenClass.Driver, 1, 1);
        AssignCrew(station2, CitizenClass.Driver, 1, 1);
        AssignCrew(driveCenter, CitizenClass.Driver, 1, 0);
        for (int i = 0; i < 3; i++)
        {
            float dx = -4.0f + (i * 3.5f);
            EntityId cid = SpawnCitizen(dx, -3.8f, CitizenClass.Driver);
            CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = NearestHome(dx, -3.8f), WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome, ColdState = ColdStage.Comfortable });
        }

        // Soldiers (8 selectable infantry patrolling east & west boulevards)
        for (int s = 0; s < 8; s++)
        {
            float sx = (s < 4) ? (-26.0f + s * 1.6f) : (22.0f + (s - 4) * 1.6f);
            float sz = (s % 2 == 0) ? -3.4f : 4.2f;
            EntityId sid = SpawnCitizen(sx, sz, CitizenClass.Soldier);
            CitizenRoutines.Add(sid, new CitizenRoutineComponent { HomeEntity = NearestHome(sx, sz), WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome, ColdState = ColdStage.Comfortable });
            CombatUnits.Add(sid, new CombatUnitComponent
            {
                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 80f, CurrentHp = 80f,
                AttackDamage = 9f, AttackRange = 13f, AttackCooldown = 0.85f, Ammo = 24f, MaxAmmo = 30f,
            });
        }

        // Pre-mobilized Militia (4 armed citizens flanking Militia Armory at y=+32)
        for (int m = 0; m < 4; m++)
        {
            float mx = -33.0f + (m * 1.5f);
            float mz = 28.2f + ((m % 2) * 0.9f);
            EntityId mid = SpawnCitizen(mx, mz, CitizenClass.Worker, isMilitia: true);
            CitizenRoutines.Add(mid, new CitizenRoutineComponent { HomeEntity = NearestHome(mx, mz), WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome, ColdState = ColdStage.Comfortable });
            CombatUnits.Add(mid, new CombatUnitComponent
            {
                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 70f, CurrentHp = 70f,
                AttackDamage = 7f, AttackRange = 11f, AttackCooldown = 0.95f, Ammo = 20f, MaxAmmo = 24f,
            });
        }
        Economy.MilitiaCount = 4;
        AssignCrew(boiler5, CitizenClass.Worker, 2, 2);

        // Tally initial Day-shift staff presence so every producer, radar & hospital operates from Tick 0.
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

        // Mark all 4 central handcrafted chunks (-1,-1 .. 0,0) populated so frontier streaming expands cleanly around the perimeter.
        for (int cy = -1; cy <= 0; cy++)
        {
            for (int cx = -1; cx <= 0; cx++)
            {
                Chunks.GetOrCreateChunk(new ChunkCoord(cx, cy)).IsPopulated = 1;
            }
        }
        InfiniteFrontierSystem.StreamFrontierAround(this, 0, 0);
        PipelineGraph.RefreshTopology(this);
        UpdateThermalGrids();
        ClimateAndForecastSystem.Step(this, 0f);
        VisibilityAndRadarSystem.Step(this, 0f);
        SpatialCollisionSystem.ResolveAll(this);
        SyncInitialM1Telemetry();
        ExportSnapshot();
    }

    public string BuildChunkDepositsSummary(int tileX, int tileY)
    {
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk(tileX, tileY);
        WorldZone zone;
        ushort oil, ore, chem;
        if (Chunks.TryGetChunk(cc, out WorldChunk? ch) && ch != null)
        {
            zone = ch.Zone;
            oil = ch.OilDepositRichness;
            ore = ch.OreDepositRichness;
            chem = ch.ChemicalDepositRichness;
        }
        else
        {
            Chunks.ComputeChunkDeposits(cc, out zone, out oil, out ore, out chem);
        }
        string zName = zone switch
        {
            WorldZone.Zone0Core => LocalizationTable.Get("SIM_ZONE_CORE"),
            WorldZone.Zone1IndustrialBelt => LocalizationTable.Get("SIM_ZONE_BELT"),
            _ => LocalizationTable.Get("SIM_ZONE_FRONTIER"),
        };
        return $"{zName} ({cc.X},{cc.Y}) | {LocalizationTable.Get("SIM_DEP_OIL")} {oil} · {LocalizationTable.Get("SIM_DEP_ORE")} {ore} · {LocalizationTable.Get("SIM_DEP_CHEM")} {chem}";
    }

    public string BuildDiplomacySummary()
    {
        if (!IsM5Enabled) return string.Empty;
        string FName(int f) => f switch
        {
            1 => LocalizationTable.Get("SIM_FAC_NOMADS"),
            2 => LocalizationTable.Get("SIM_FAC_TRENCH"),
            3 => LocalizationTable.Get("SIM_FAC_CONSORTIUM"),
            _ => LocalizationTable.Get("SIM_FAC_PLAYER"),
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
                int trSec = (int)d.TruceRemainingSeconds;
                sb.Append(" (").Append(trSec / 60).Append(':').Append((trSec % 60).ToString("D2")).Append(')');
            }
            if (d.CooldownSeconds > 0.5f)
            {
                int cdSec = (int)d.CooldownSeconds;
                sb.Append(" [CD ").Append(cdSec / 60).Append(':').Append((cdSec % 60).ToString("D2")).Append(']');
            }
            sb.Append(" | ").Append(LocalizationTable.Get("SIM_DIP_DEALS")).Append(": ").Append(d.DealsCompleted);
        }
        sb.Append('\n').Append(LocalizationTable.Get("SIM_M5_CONVOYS")).Append(": ").Append(DiplomaticConvoys.Count)
          .Append(" | ").Append(LocalizationTable.Get("SIM_M5_REFUGEES")).Append(": ").Append(M5Milestones.TotalRefugeesAbsorbed)
          .Append(" | ").Append(LocalizationTable.Get("SIM_M5_SALVOS")).Append(": ").Append(M5Milestones.TotalArtillerySalvos);
        return sb.ToString();
    }

    public float DepositPhysicalAdditiveBounty(float liters)
    {
        float remaining = MathF.Max(0f, liters);
        if (remaining <= 0f) return 0f;
        ReadOnlySpan<EntityId> bEnts = Buildings.Entities;
        // 1. Existing player Additive Reserve Tanks with space
        for (int pass = 0; pass < 4 && remaining > 0.001f; pass++)
        {
            for (int i = 0; i < bEnts.Length && remaining > 0.001f; i++)
            {
                EntityId be = bEnts[i];
                ref readonly BuildingComponent bc = ref Buildings.GetRef(be);
                if (bc.FactionId != 0 || bc.DefId == (ushort)VisualKind.BuildingRuined || !DieselReservoirs.Has(be)) continue;
                ref DieselReservoir dr = ref DieselReservoirs.GetRef(be);
                float space = MathF.Max(0f, dr.MaxVolume - dr.CurrentVolume);
                if (space <= 0.001f) continue;
                bool match = pass switch
                {
                    0 => bc.DefId == (ushort)VisualKind.BuildingReserveTank && dr.Fluid == FluidType.AdditiveDiesel,
                    1 => bc.DefId == (ushort)VisualKind.BuildingReserveTank && dr.CurrentVolume <= 0.01f,
                    2 => bc.DefId == (ushort)VisualKind.BuildingAdditiveRefinery,
                    _ => bc.DefId == (ushort)VisualKind.BuildingExpeditionCore && (dr.Fluid == FluidType.AdditiveDiesel || dr.CurrentVolume <= 0.01f),
                };
                if (!match) continue;
                float take = MathF.Min(remaining, space);
                dr.Fluid = FluidType.AdditiveDiesel;
                dr.CurrentVolume += take;
                remaining -= take;
            }
        }
        return liters - remaining;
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
        if (chunk.Surface[idx].RoadTier != roadTier)
        {
            chunk.Surface[idx].RoadTier = roadTier;
            BuildingRenderVersion++;
            Chunks.MarkRoadIndexDirty();
        }
        if (roadTier == 3)
        {
            chunk.Surface[idx].SnowDepth = 0;
        }
        chunk.DirtySurface = true;
        SurfaceRenderVersion++;
        BumpNavTopologyVersion();
    }

    private static bool IsLinearInfra(ushort defId) =>
        defId == (ushort)VisualKind.BuildingPipe
        || defId == (ushort)VisualKind.BuildingValve
        || defId == (ushort)VisualKind.BuildingHeatedPipe
        || defId == (ushort)VisualKind.BuildingRailTrack;

    public bool CanPlaceBuildingAt(int tileX, int tileY, ushort defId)
    {
        return SpatialCollisionSystem.CanPlaceBuildingAt(this, tileX, tileY, defId);
    }

    public EntityId FindBuildingAtTile(int tileX, int tileY, int searchRadius = 2)
    {
        if (searchRadius < 0)
        {
            return EntityId.None;
        }

        ReadOnlySpan<EntityId> entities = Buildings.Entities;
        long sr = searchRadius;
        long bestDistSq = (sr * sr) + 1L;
        EntityId best = EntityId.None;

        for (int i = 0; i < entities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref Transforms.GetRef(entities[i]);
            long dx = (long)(int)MathF.Floor(tr.CurrX) - tileX;
            long dy = (long)(int)MathF.Floor(tr.CurrY) - tileY;
            long dSq = (dx * dx) + (dy * dy);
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

        // Symmetric 8x8 modular square lot grid (3.70m minimum roadway clearance between 4.30m buildings; pitch = exact ConnectManhattanMax!)
        // Producer Segment (West of Main Valve at (-12, -8))
        EntityId oilWell = SpawnBuilding(-32, -8, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        SpawnBuilding(-24, -8, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId refinery = SpawnBuilding(-16, -8, (ushort)VisualKind.BuildingRefinery, districtId: 0);

        // Main Isolation Valve centered on street x=-12 bridging Producer <-> District Segment
        SpawnBuilding(-12, -8, (ushort)VisualKind.BuildingValve, districtId: 0);

        // District Segment (East of valve) — 8x8 square blocks framed by 3-tile Grand Boulevards & 3.70m clear cross-streets!
        SpawnBuilding(-8, -8, (ushort)VisualKind.BuildingReserveTank, districtId: 0);
        // Unobstructed Grand N-S Boulevard (x=-1..1) overhead pipe bridge curb towers
        SpawnBuilding(-4, -8, (ushort)VisualKind.BuildingPipe, districtId: 0);
        SpawnBuilding(4, -8, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId boiler = SpawnBuilding(8, -8, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        SpawnBuilding(8, -16, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId core = SpawnBuilding(16, -16, (ushort)VisualKind.BuildingExpeditionCore, districtId: 0);
        EntityId greenhouse = SpawnBuilding(8, 0, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        EntityId canteen = SpawnBuilding(8, 8, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        if (Canteens.Has(canteen)) Canteens.GetRef(canteen).RawFoodBuffer = Economy.RawFood;
        EntityId foundry = SpawnBuilding(-8, 0, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        SpawnBuilding(-8, 3, (ushort)VisualKind.BuildingPipe, districtId: 0);
        EntityId garage = SpawnBuilding(-8, -16, (ushort)VisualKind.BuildingSnowplowGarage, districtId: 0);

        // Position starter Snowplow prominently at Grand Boulevard intersection heading east.
        for (int vi = 0; vi < Vehicles.Count; vi++)
        {
            EntityId plowId = Vehicles.Entities[vi];
            if (ArmoredTrains.Has(plowId)) continue;
            if (Vehicles.Data[vi].HomeGarage == garage)
            {
                ref SimTransform2D ptr = ref Transforms.GetRef(plowId);
                ptr.PrevX = 0.5f; ptr.PrevY = -3.5f; ptr.CurrX = 0.5f; ptr.CurrY = -3.5f;
                ptr.RotationStep45 = 0;
                break;
            }
        }

        // Housing blocks snapped to symmetric 8x8 lots inside Boiler's warm thermal core
        EntityId housing1 = SpawnBuilding(16, 8, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing2 = SpawnBuilding(16, 0, (ushort)VisualKind.BuildingHousing, districtId: 0);

        // Symmetric Road Grid framing every 8x8 city block (Grand E-W y=-5..-3, Grand N-S x=-1..1, South Promenade y=4, North y=-12, cross-streets x=-20,-12,12,20)
        for (int x = -36; x <= 28; x++) { SetRoadTile(x, -5, 2); SetRoadTile(x, -4, 2); SetRoadTile(x, -3, 2); }
        for (int y = -20; y <= 14; y++) { SetRoadTile(-1, y, 2); SetRoadTile(0, y, 2); SetRoadTile(1, y, 2); }
        for (int x = 2; x <= 28; x++) SetRoadTile(x, 4, 3);
        for (int x = -36; x <= -2; x++) SetRoadTile(x, 4, 1);
        for (int x = -36; x <= 24; x++) SetRoadTile(x, -12, 2);
        for (int y = -18; y <= 12; y++)
        {
            SetRoadTile(12, y, 2);
            SetRoadTile(20, y, 2);
            SetRoadTile(-20, y, 1);
            if (y != -8) SetRoadTile(-12, y, 1);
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
        SpatialCollisionSystem.ResolveAll(this);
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
        if (target.IsValid && Entities.IsAlive(target))
        {
            bool wrongFaction = (Buildings.Has(target) && Buildings.GetRef(target).FactionId != 0)
                || (CombatUnits.Has(target) && CombatUnits.GetRef(target).FactionId != 0);
            if (wrongFaction) target = EntityId.None;
        }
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
        Economy.AdditiveReservePool = 0f;
        DistrictPolicies[0].BlizzardProtocol = BlizzardProtocol.Manual;

        // Symmetric 8x8 modular square lot grid (3.70m minimum roadway clearance between 4.30m buildings; pitch = exact ConnectManhattanMax!)
        // Producer Segment (West of main valve (-12, -8))
        EntityId oilWell = SpawnBuilding(-32, -8, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        SpawnBuilding(-32, 0, (ushort)VisualKind.BuildingOilWell, districtId: 0);
        SpawnBuilding(-24, -8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId refinery = SpawnBuilding(-16, -8, (ushort)VisualKind.BuildingRefinery, districtId: 0);

        // Main Isolation Valve centered on street x=-12
        SpawnBuilding(-12, -8, (ushort)VisualKind.BuildingValve, districtId: 0);

        // Protected District Core (East of valve) — 8x8 square blocks framed by 3-tile Grand Boulevards & 3.70m clear cross-streets!
        SpawnBuilding(-8, -8, (ushort)VisualKind.BuildingReserveTank, districtId: 0);
        // Unobstructed Grand N-S Boulevard (x=-1..1) overhead pipe bridge curb towers
        SpawnBuilding(-4, -8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        SpawnBuilding(4, -8, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId boiler = SpawnBuilding(8, -8, (ushort)VisualKind.BuildingBoiler, districtId: 0);
        SpawnBuilding(8, -16, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId core = SpawnBuilding(16, -16, (ushort)VisualKind.BuildingExpeditionCore, districtId: 0);
        EntityId greenhouse = SpawnBuilding(8, 0, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        EntityId canteen = SpawnBuilding(8, 8, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        if (Canteens.Has(canteen)) Canteens.GetRef(canteen).RawFoodBuffer = Economy.RawFood;
        EntityId foundry = SpawnBuilding(-8, 0, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        SpawnBuilding(-8, 3, (ushort)VisualKind.BuildingHeatedPipe, districtId: 0);
        EntityId garage = SpawnBuilding(-8, -16, (ushort)VisualKind.BuildingSnowplowGarage, districtId: 0);

        // Position starter Snowplow prominently at Grand Boulevard intersection heading east.
        for (int vi = 0; vi < Vehicles.Count; vi++)
        {
            EntityId plowId = Vehicles.Entities[vi];
            if (ArmoredTrains.Has(plowId)) continue;
            if (Vehicles.Data[vi].HomeGarage == garage)
            {
                ref SimTransform2D ptr = ref Transforms.GetRef(plowId);
                ptr.PrevX = 0.5f; ptr.PrevY = -3.5f; ptr.CurrX = 0.5f; ptr.CurrY = -3.5f;
                ptr.RotationStep45 = 0;
                break;
            }
        }

        // Tier 2 Structures (M2) snapped to exact 8x8 square lots!
        EntityId chemPlant = SpawnBuilding(-24, 0, (ushort)VisualKind.BuildingChemicalPlant, districtId: 0);
        EntityId addRefinery = SpawnBuilding(-16, 0, (ushort)VisualKind.BuildingAdditiveRefinery, districtId: 0);
        EntityId hospital = SpawnBuilding(16, 0, (ushort)VisualKind.BuildingHospital, districtId: 0);
        EntityId radar = SpawnBuilding(16, -8, (ushort)VisualKind.BuildingRadar, districtId: 0);
        EntityId techSchool = SpawnBuilding(-16, -16, (ushort)VisualKind.BuildingTechSchool, districtId: 0);
        EntityId driveCenter = SpawnBuilding(-24, -16, (ushort)VisualKind.BuildingDrivingCenter, districtId: 0);

        // Exposed Southern Branch in District 1 (isolated closed valve keeps it on Common Diesel -> real gelification & Engineer purge in Severe Blizzard!)
        EntityId southValve = SpawnBuilding(-24, 8, (ushort)VisualKind.BuildingValve, districtId: 1);
        Valves.GetRef(southValve).IsOpen = 0;
        Valves.GetRef(southValve).InjectedFluid = FluidType.CommonDiesel;
        SpawnBuilding(-24, 12, (ushort)VisualKind.BuildingPipe, districtId: 1);
        SpawnBuilding(-32, 12, (ushort)VisualKind.BuildingPipe, districtId: 1);

        // Housing blocks snapped to symmetric 8x8 lots inside Boiler's warm thermal core
        EntityId housing1 = SpawnBuilding(16, 8, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId housing2 = SpawnBuilding(24, 0, (ushort)VisualKind.BuildingHousing, districtId: 0);

        // Symmetric Road Grid framing every 8x8 city block (Grand E-W y=-5..-3, Grand N-S x=-1..1, South Promenade y=4, North y=-12, cross-streets x=-20,-12,12,20)
        for (int x = -36; x <= 28; x++) { SetRoadTile(x, -5, 2); SetRoadTile(x, -4, 2); SetRoadTile(x, -3, 2); }
        for (int y = -20; y <= 14; y++) { SetRoadTile(-1, y, 2); SetRoadTile(0, y, 2); SetRoadTile(1, y, 2); }
        for (int x = 2; x <= 28; x++) SetRoadTile(x, 4, 3);
        for (int x = -36; x <= -2; x++) SetRoadTile(x, 4, 1);
        for (int x = -36; x <= 24; x++) SetRoadTile(x, -12, 2);
        for (int y = -18; y <= 12; y++)
        {
            SetRoadTile(12, y, 2);
            SetRoadTile(20, y, 2);
            SetRoadTile(-20, y, 1);
            if (y != -8) SetRoadTile(-12, y, 1);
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

        DepositPhysicalAdditiveBounty(60f);
        PipelineGraph.RefreshTopology(this);
        UpdateThermalGrids();
        ClimateAndForecastSystem.Step(this, 0f);
        SpatialCollisionSystem.ResolveAll(this);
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
            bool snowBucketCrossed = false;
            for (int i = 0; i < surface.Length; i++)
            {
                if (IsM1Enabled && surface[i].RoadTier == 3)
                {
                    if ((surface[i].SnowDepth >> 4) != 0) snowBucketCrossed = true;
                    surface[i].SnowDepth = 0; // Heated corridors prevent snow buildup.
                    continue;
                }
                byte prev = surface[i].SnowDepth;
                int next = prev + increment;
                byte clamped = next > 255 ? (byte)255 : (byte)next;
                if ((prev >> 4) != (clamped >> 4)) snowBucketCrossed = true;
                surface[i].SnowDepth = clamped;
            }
            if (snowBucketCrossed)
            {
                MarkSnowNavDirty();
            }
            chunk.DirtySurface = true;
        }
    }

    private void UpdateThermalGrids()
    {
        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        int firstDirty = -1;
        for (int c = 0; c < chunks.Count; c++)
        {
            if (chunks[c].DirtyThermal)
            {
                firstDirty = c;
                break;
            }
        }
        if (firstDirty < 0)
        {
            return;
        }

        // Precompute active emitter geometry once in exact 0..E-1 order (preserves bit-exact FP addition order).
        ReadOnlySpan<EntityId> emitterEntities = HeatEmitters.Entities;
        Span<HeatEmitterComponent> emitters = HeatEmitters.Data;
        int activeCount = 0;
        for (int e = 0; e < emitterEntities.Length; e++)
        {
            ref readonly HeatEmitterComponent emitter = ref emitters[e];
            if (emitter.Active == 0 || emitter.RadiusTiles <= 0)
            {
                continue;
            }
            if (activeCount == _thermalEmitterEx.Length)
            {
                int newCap = _thermalEmitterEx.Length * 2;
                Array.Resize(ref _thermalEmitterEx, newCap);
                Array.Resize(ref _thermalEmitterEy, newCap);
                Array.Resize(ref _thermalEmitterR, newCap);
                Array.Resize(ref _thermalEmitterHeat, newCap);
            }
            ref readonly SimTransform2D tr = ref Transforms.GetRef(emitterEntities[e]);
            _thermalEmitterEx[activeCount] = (int)MathF.Floor(tr.CurrX);
            _thermalEmitterEy[activeCount] = (int)MathF.Floor(tr.CurrY);
            _thermalEmitterR[activeCount] = emitter.RadiusTiles;
            _thermalEmitterHeat[activeCount] = emitter.HeatOutput;
            activeCount++;
        }

        float ambient = AmbientTempC;
        for (int c = firstDirty; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            if (!chunk.DirtyThermal)
            {
                continue;
            }

            float[] thermal = chunk.Thermal;
            Array.Fill(thermal, ambient);

            int originX = chunk.OriginTileX;
            int originY = chunk.OriginTileY;
            int maxTileX = originX + SimConstants.ChunkSize - 1;
            int maxTileY = originY + SimConstants.ChunkSize - 1;

            for (int e = 0; e < activeCount; e++)
            {
                int ex = _thermalEmitterEx[e];
                int ey = _thermalEmitterEy[e];
                int r = _thermalEmitterR[e];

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
                float heat = _thermalEmitterHeat[e];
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
                        thermal[rowOffset + (tx - originX)] += heat * factor;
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
        _snapshotDirty = false;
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
        h.MixUInt64(SimRng.State);
        h.MixInt32(Entities.AliveCount);

        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        h.MixInt32(chunks.Count);
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            h.MixInt32(chunk.Coord.X);
            h.MixInt32(chunk.Coord.Y);
            h.MixByte((byte)chunk.Zone);
            h.MixByte(chunk.IsPopulated);
            h.MixByte(chunk.IsDormant ? (byte)1 : (byte)0);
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
                h.MixByte(s.TerrainKind);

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
            if (IsM1Enabled) h.MixFloat(b.OutputBuffer);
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

        // Hash exact render-snapshot view directly from live ECS pools (100% read-only, zero Snapshot mutation).
        ReadOnlySpan<EntityId> sbEnts = Buildings.Entities;
        Span<BuildingComponent> sbData = Buildings.Data;
        ReadOnlySpan<EntityId> scEnts = Citizens.Entities;
        Span<CitizenComponent> scData = Citizens.Data;
        ReadOnlySpan<EntityId> svEnts = Vehicles.Entities;
        h.MixInt32(sbEnts.Length + scEnts.Length + svEnts.Length);
        for (int i = 0; i < sbEnts.Length; i++)
        {
            EntityId id = sbEnts[i];
            ref readonly SimTransform2D tr = ref Transforms.GetRef(id);
            ref readonly BuildingComponent b = ref sbData[i];
            byte colorCode = ((b.Flags & BuildingFlags.UnderLocalAlarm) != 0 || (b.Flags & BuildingFlags.StarvedOfFuel) != 0)
                ? (byte)3
                : (b.Flags & BuildingFlags.UsesAdditiveDiesel) != 0
                ? (byte)2
                : b.DefId == (ushort)VisualKind.BuildingBoiler ? (byte)1 : (byte)0;
            h.MixUInt32(id.Raw);
            h.MixFloat(tr.PrevX); h.MixFloat(tr.PrevY); h.MixFloat(tr.CurrX); h.MixFloat(tr.CurrY);
            h.MixByte(tr.RotationStep45); h.MixByte((byte)b.DefId); h.MixByte(colorCode); h.MixByte(b.FactionId);
        }
        for (int i = 0; i < scEnts.Length; i++)
        {
            EntityId id = scEnts[i];
            ref readonly SimTransform2D tr = ref Transforms.GetRef(id);
            ref readonly CitizenComponent c = ref scData[i];
            byte colorCode = c.BodyTemp < 33f ? (byte)3 : c.Class == CitizenClass.Engineer ? (byte)2 : c.IsMilitia != 0 ? (byte)3 : (byte)1;
            h.MixUInt32(id.Raw);
            h.MixFloat(tr.PrevX); h.MixFloat(tr.PrevY); h.MixFloat(tr.CurrX); h.MixFloat(tr.CurrY);
            h.MixByte(tr.RotationStep45); h.MixByte((byte)((int)VisualKind.CitizenWorker + (int)c.Class)); h.MixByte(colorCode); h.MixByte(0);
        }
        for (int i = 0; i < svEnts.Length; i++)
        {
            EntityId id = svEnts[i];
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
            byte stateCol = (v.Active == 0 || v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified) ? (byte)3 : v.FuelType == FluidType.AdditiveDiesel ? (byte)2 : (byte)1;
            h.MixUInt32(id.Raw);
            h.MixFloat(tr.PrevX); h.MixFloat(tr.PrevY); h.MixFloat(tr.CurrX); h.MixFloat(tr.CurrY);
            h.MixByte(tr.RotationStep45); h.MixByte(vKind); h.MixByte(stateCol); h.MixByte(faction);
        }

        if (IsM1Enabled)
        {
            Economy.MixIntoHash(ref h);
            h.MixFloat(Economy.PrevSteel); h.MixFloat(Economy.PrevDiesel); h.MixFloat(Economy.PrevFood);
            h.MixFloat(Economy.PrevChemicals); h.MixFloat(Economy.PrevAmmo); h.MixFloat(Economy.PrevAdditive);
            h.MixByte((byte)Economy.TrendAdditive);
            h.MixInt32(Economy.WorkerCount); h.MixInt32(Economy.EngineerCount);
            h.MixInt32(Economy.DriverCount); h.MixInt32(Economy.SoldierCount);
            h.MixInt32(OilWells.Count);
            for (int i = 0; i < OilWells.Count; i++)
            {
                h.MixUInt32(OilWells.Entities[i].Raw);
                h.MixFloat(OilWells.Data[i].BaseYieldPerSecond);
                h.MixFloat(OilWells.Data[i].RemainingRichness);
                h.MixFloat(OilWells.Data[i].InitialRichness);
                h.MixFloat(OilWells.Data[i].ResidualFloorFraction);
            }
            h.MixInt32(GreenhouseThermals.Count);
            for (int i = 0; i < GreenhouseThermals.Count; i++)
            {
                h.MixUInt32(GreenhouseThermals.Entities[i].Raw);
                ref readonly GreenhouseThermal gt = ref GreenhouseThermals.Data[i];
                h.MixFloat(gt.InertiaSeconds); h.MixFloat(gt.MaxInertiaSeconds); h.MixFloat(gt.CropProgress); h.MixByte(gt.IsFrozen);
            }
            h.MixInt32(Canteens.Count);
            for (int i = 0; i < Canteens.Count; i++)
            {
                h.MixUInt32(Canteens.Entities[i].Raw);
                ref readonly CanteenComponent cn = ref Canteens.Data[i];
                h.MixFloat(cn.RawFoodBuffer); h.MixFloat(cn.HotMealsBuffer); h.MixFloat(cn.MaxBuffer);
            }
            h.MixInt32(ShiftSchedules.Count);
            for (int i = 0; i < ShiftSchedules.Count; i++)
            {
                h.MixUInt32(ShiftSchedules.Entities[i].Raw);
                ref readonly ShiftSchedule ss = ref ShiftSchedules.Data[i];
                h.MixByte((byte)ss.Mode);
                h.MixByte(ss.RequiredWorkers); h.MixByte(ss.RequiredDrivers); h.MixByte(ss.RequiredEngineers);
                h.MixByte(ss.PresentWorkers); h.MixByte(ss.PresentDrivers); h.MixByte(ss.PresentEngineers);
                h.MixFloat(ss.FatigueAccumulator); h.MixByte(ss.DelayedArrivals);
            }
            h.MixInt32(Housings.Count);
            for (int i = 0; i < Housings.Count; i++)
            {
                h.MixUInt32(Housings.Entities[i].Raw);
                h.MixByte(Housings.Data[i].Capacity); h.MixByte(Housings.Data[i].Occupied);
            }
            h.MixInt32(DieselReservoirs.Count);
            for (int i = 0; i < DieselReservoirs.Count; i++)
            {
                h.MixUInt32(DieselReservoirs.Entities[i].Raw);
                ref readonly DieselReservoir dr = ref DieselReservoirs.Data[i];
                h.MixFloat(dr.CurrentVolume); h.MixFloat(dr.MaxVolume); h.MixFloat(dr.ConsumptionPerSecond);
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
                h.MixUInt32(v.DriverEntity.Raw);
                h.MixUInt32(v.HomeGarage.Raw);
                h.MixFloat(v.Fuel);
                h.MixFloat(v.MaxFuel);
                h.MixFloat(v.Speed);
                h.MixByte(v.Active);
                h.MixFloat(v.TilesCleared);
                h.MixByte(v.IdleWarmToggle);
                h.MixByte(v.VehicleRole);
                h.MixFloat(v.PurgeGraceSeconds);
                h.MixFloat(v.CarriedCrude);
                h.MixFloat(v.CarriedChemicals);
                h.MixByte((byte)v.FuelType);
                h.MixFloat(v.TargetX);
                h.MixFloat(v.TargetY);
                h.MixByte(v.HasTarget);
                h.MixFloat(v.IdleSeconds);
            }
            h.MixInt32(CitizenRoutines.Count);
            for (int i = 0; i < CitizenRoutines.Count; i++)
            {
                h.MixUInt32(CitizenRoutines.Entities[i].Raw);
                ref readonly CitizenRoutineComponent rc = ref CitizenRoutines.Data[i];
                h.MixUInt32(rc.HomeEntity.Raw);
                h.MixUInt32(rc.WorkplaceEntity.Raw);
                h.MixUInt32(rc.HospitalEntity.Raw);
                h.MixUInt32(rc.PurgeTargetEntity.Raw);
                h.MixUInt32(rc.HaulTargetEntity.Raw);
                h.MixByte((byte)rc.AssignedShift);
                h.MixByte((byte)rc.Phase);
                h.MixByte((byte)rc.ColdState);
                h.MixFloat(rc.ColdResistanceTimer);
                h.MixFloat(rc.ShiftFatigue);
                h.MixFloat(rc.PurgeProgress);
                h.MixFloat(rc.CarriedSteel);
                h.MixFloat(rc.CarriedRawFood);
                h.MixFloat(rc.CriticalExposureSeconds);
                h.MixInt32(rc.DelayedTicksThisShift);
            }
        }

        if (IsM2Enabled)
        {
            Climate.MixIntoHash(ref h);
            for (int fi = 0; fi < Climate.Forecast.Length; fi++)
            {
                h.MixInt32(Climate.Forecast[fi].StartShiftIndex);
                h.MixFloat(Climate.Forecast[fi].TargetTempC);
                h.MixByte((byte)Climate.Forecast[fi].Tier);
            }
            Economy.MixM2IntoHash(ref h);
            for (int i = 0; i < DistrictPolicies.Length; i++)
            {
                h.MixByte((byte)DistrictPolicies[i].BlizzardProtocol);
                h.MixByte((byte)DistrictPolicies[i].DefaultLogisticsPriority);
                h.MixByte((byte)DistrictPolicies[i].RuinPolicy);
                h.MixByte((byte)DistrictPolicies[i].SecurityState);
                h.MixByte(DistrictPolicies[i].AutoPurgeTriggered);
            }
            h.MixInt32(PipeNodes.Count);
            for (int i = 0; i < PipeNodes.Count; i++)
            {
                h.MixUInt32(PipeNodes.Entities[i].Raw);
                ref readonly PipeNodeComponent pn = ref PipeNodes.Data[i];
                h.MixInt32(pn.SegmentId);
                h.MixByte((byte)pn.CurrentFluid);
                h.MixByte(pn.IsHeated);
                h.MixByte(pn.IsGelified);
                h.MixByte(pn.FlowReduced);
                h.MixFloat(pn.ThawProgress);
            }
            h.MixInt32(Hospitals.Count);
            for (int i = 0; i < Hospitals.Count; i++)
            {
                h.MixUInt32(Hospitals.Entities[i].Raw);
                ref readonly HospitalComponent hc = ref Hospitals.Data[i];
                h.MixByte(hc.BedCapacity);
                h.MixByte(hc.OccupiedBeds);
                h.MixByte(hc.IsHeated);
                h.MixInt32(hc.TreatedCount);
            }
            h.MixInt32(TrainingCenters.Count);
            for (int i = 0; i < TrainingCenters.Count; i++)
            {
                h.MixUInt32(TrainingCenters.Entities[i].Raw);
                ref readonly TrainingCenterComponent tc = ref TrainingCenters.Data[i];
                h.MixByte((byte)tc.TargetClass);
                h.MixFloat(tc.Progress);
                h.MixFloat(tc.TrainDurationSeconds);
                h.MixByte(tc.HasInstructor);
                h.MixInt32(tc.TrainedCount);
                h.MixUInt32(tc.TraineeEntity.Raw);
            }
            h.MixInt32(ChemicalPlants.Count);
            for (int i = 0; i < ChemicalPlants.Count; i++)
            {
                h.MixUInt32(ChemicalPlants.Entities[i].Raw);
                ref readonly ChemicalPlantComponent cp = ref ChemicalPlants.Data[i];
                h.MixFloat(cp.BaseYieldPerSecond);
                h.MixFloat(cp.RemainingRichness);
                h.MixFloat(cp.InitialRichness);
                h.MixFloat(cp.ResidualFloorFraction);
            }
            h.MixInt32(Vehicles.Count);
            for (int i = 0; i < Vehicles.Count; i++)
            {
                h.MixUInt32(Vehicles.Entities[i].Raw);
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
                h.MixFloat(cp.ColdToleranceMult);
                h.MixFloat(cp.HungerRateMult);
                h.MixFloat(cp.FatigueRateMult);
                h.MixFloat(cp.MoraleRefusalFloor);
                h.MixByte(cp.RefusingDoubleShift);
                h.MixByte(cp.RecoveringFromHospital);
                h.MixFloat(cp.RecoveryTimer);
                h.MixInt32(cp.ShiftsCompleted);
                h.MixInt32(cp.MealsEaten);
                h.MixInt32(cp.HypothermiaEpisodes);
                h.MixInt32(cp.PurgesCompleted);
                h.MixByte((byte)cp.GetThoughtFromNewest(0));
                h.MixByte((byte)cp.GetThoughtFromNewest(1));
                h.MixByte((byte)cp.GetThoughtFromNewest(2));
                h.MixByte((byte)cp.GetThoughtFromNewest(3));
                h.MixInt64(cp.ThoughtTick0);
                h.MixInt64(cp.ThoughtTick1);
                h.MixInt64(cp.ThoughtTick2);
                h.MixInt64(cp.ThoughtTick3);
                h.MixByte(cp.ThoughtCursor);
                h.MixInt64(cp.LastThoughtTick);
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
                h.MixFloat(rb.SalvageSteel);
                h.MixByte((byte)rb.Priority);
            }
            h.MixInt32(ChemicalFires.Count);
            for (int i = 0; i < ChemicalFires.Count; i++)
            {
                h.MixUInt32(ChemicalFires.Entities[i].Raw);
                ref readonly ChemicalFireComponent cf = ref ChemicalFires.Data[i];
                h.MixFloat(cf.RemainingSeconds);
                h.MixFloat(cf.InitialSeconds);
                h.MixInt32(cf.RadiusTiles);
                h.MixInt32(cf.SmokeRadiusTiles);
                h.MixFloat(cf.HeatOutput);
                h.MixFloat(cf.SourceDieselVolume);
            }
            h.MixInt32(CombatUnits.Count);
            for (int i = 0; i < CombatUnits.Count; i++)
            {
                h.MixUInt32(CombatUnits.Entities[i].Raw);
                ref readonly CombatUnitComponent cu = ref CombatUnits.Data[i];
                h.MixByte(cu.FactionId);
                h.MixByte(cu.IsMilitarySelectable);
                h.MixFloat(cu.MaxHp);
                h.MixFloat(cu.CurrentHp);
                h.MixFloat(cu.AttackDamage);
                h.MixFloat(cu.AttackRange);
                h.MixFloat(cu.AttackCooldown);
                h.MixFloat(cu.Ammo);
                h.MixFloat(cu.MaxAmmo);
                h.MixFloat(cu.FrontFatigue);
                h.MixByte(cu.HasMoveOrder);
                h.MixUInt32(cu.TargetEntity.Raw);
                h.MixByte(cu.InCover);
                h.MixByte((byte)cu.Armor);
                h.MixByte((byte)cu.Stance);
                h.MixByte(cu.GarrisonCount);
                h.MixFloat(cu.MoveOrderX);
                h.MixFloat(cu.MoveOrderY);
                h.MixByte(cu.IsRaiderLooting);
                h.MixFloat(cu.LootedDiesel);
                h.MixFloat(cu.LootedSteel);
                h.MixFloat(cu.CooldownTimer);
            }
            h.MixInt32(DualFactories.Count);
            for (int i = 0; i < DualFactories.Count; i++)
            {
                h.MixUInt32(DualFactories.Entities[i].Raw);
                ref readonly DualFactoryComponent df = ref DualFactories.Data[i];
                h.MixByte(df.MilitaryMode);
                h.MixByte(df.IsRetooling);
                h.MixFloat(df.RetoolProgress);
                h.MixFloat(df.ProductionProgress);
                h.MixByte(df.QueuedUnitKind);
                h.MixByte(df.QueueCount);
                h.MixByte(df.QueueSlot1);
                h.MixByte(df.QueueSlot2);
                h.MixByte(df.QueueSlot3);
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
                h.MixFloat(trn.RailMinX);
                h.MixFloat(trn.RailMaxX);
                h.MixInt32(trn.RailY);
                h.MixByte(trn.IsIncendiary);
                h.MixByte(trn.HaltedByBrokenRail);
                h.MixInt32(trn.HaltedRailTileX);
                h.MixByte((byte)trn.Direction);
                h.MixByte((byte)trn.DirX);
                h.MixByte((byte)trn.DirY);
                h.MixFloat(trn.CargoSteel);
                h.MixFloat(trn.CargoDiesel);
            }
            h.MixInt32(Artilleries.Count);
            for (int i = 0; i < Artilleries.Count; i++)
            {
                h.MixUInt32(Artilleries.Entities[i].Raw);
                ref readonly ArtilleryComponent art = ref Artilleries.Data[i];
                h.MixByte(art.FactionId);
                h.MixByte(art.FireOnRadarBlip);
                h.MixFloat(art.DispersionRadius);
                h.MixFloat(art.AmmoPerSalvo);
                h.MixFloat(art.SalvoCooldown);
                h.MixFloat(art.SalvoTimer);
                h.MixInt32(art.TotalSalvosFired);
                h.MixInt32(art.TotalBlindBlipSalvos);
                h.MixFloat(art.FireMissionX);
                h.MixFloat(art.FireMissionY);
                h.MixByte(art.HasFireMission);
            }
            h.MixInt32(DiplomaticConvoys.Count);
            for (int i = 0; i < DiplomaticConvoys.Count; i++)
            {
                h.MixUInt32(DiplomaticConvoys.Entities[i].Raw);
                ref readonly DiplomaticConvoyComponent dc = ref DiplomaticConvoys.Data[i];
                h.MixByte((byte)dc.TargetFaction);
                h.MixByte(dc.ActionKind);
                h.MixFloat(dc.PayloadSteel);
                h.MixFloat(dc.PayloadDiesel);
                h.MixFloat(dc.PayloadChemicals);
                h.MixFloat(dc.TargetX);
                h.MixFloat(dc.TargetY);
                h.MixByte(dc.Delivered);
            }
        }

        h.MixByte(IsSandboxMode);
        h.MixByte(MatchOutcome);
        h.MixByte(EndlessContinueAccepted);
        h.MixInt32(StreamedFrontierChunks);
        h.MixByte((byte)Difficulty);
        h.MixByte((byte)GameMode);
        h.MixByte(EnforceTechUnlocks);
        h.MixByte(EnforceDepositPlacement);
        h.MixByte(OnboardingStep);
        h.MixInt32(TotalCitizensDied);
        h.MixFloat(TotalTrainCargoDelivered);
        h.MixInt32(PopulationGrowthTimerTicks);
        h.MixInt32(RefugeeConvoyTimerTicks);
        h.MixInt32(WaveDirectorTimerTicks);
        h.MixInt32(EscalationLevel);
        h.MixInt32(NomadAppeasementCount);
        h.MixUInt32(NomadCampEntity.Raw);
        h.MixByte(RadioUltimatumActive);
        h.MixByte(RadioUltimatumFaction);
        h.MixFloat(RadioUltimatumSecondsLeft);
        h.MixFloat(CoreCollapseSeconds);
        h.MixByte(QueuedTrainCount);
        h.MixUInt32(QueuedTrainStationEntity.Raw);
        h.MixFloat(TrainBuildProgress);
        h.MixByte(BlizzardExposureObserved);
        h.MixFloat(MilitiaCooldownSeconds);

        return h.Value;
    }
}
