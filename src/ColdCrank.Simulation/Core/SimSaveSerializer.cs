using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Core;

/// <summary>
/// Portable cross-OS binary save/load serializer (explicit little-endian, zero reflection, AOT-safe).
/// Saves created on macOS open identically on Linux/SteamOS and Windows via Steam Cloud (docs/13 §7).
/// </summary>
public static class SimSaveSerializer
{
    private const uint Magic = 0x56534343U; // "CCSV" little-endian
    private const uint M5Tag = 0x354D4343U; // "CCM5" trailing footer (omitted when !IsM5Enabled so M0-M3 SAVE_BYTES stays 211132!)
    private const uint M8Tag = 0x384D4343U; // "CCM8" trailing footer (omitted when !IsM8Enabled!)
    private const ushort FormatVersion = 1;

    public static byte[] SaveToBytes(SimulationWorld world)
    {
        using MemoryStream ms = new(65536);
        using BinaryWriter w = new(ms);

        w.Write(Magic);
        w.Write(FormatVersion);
        w.Write(world.Seed);
        w.Write(world.IsM1Enabled ? (byte)1 : (byte)0);
        w.Write(world.IsM2Enabled ? (byte)1 : (byte)0);
        w.Write(world.IsM3Enabled ? (byte)1 : (byte)0);

        // Clock, climate scalar, RNG state
        w.Write(world.Clock.Tick);
        w.Write((byte)world.Clock.Speed);
        w.Write(world.Clock.AccumulatorSeconds);
        w.Write(world.AmbientTempC);
        w.Write(world.SimRng.State);

        // Entities
        world.Entities.SaveTo(w);

        // Chunks (ordered deterministically)
        IReadOnlyList<WorldChunk> chunks = world.Chunks.OrderedChunks;
        w.Write(chunks.Count);
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk ch = chunks[c];
            w.Write(ch.Coord.X);
            w.Write(ch.Coord.Y);
            w.Write(ch.OilDepositRichness);
            w.Write(ch.OreDepositRichness);
            w.Write(ch.ChemicalDepositRichness);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                SurfaceCell s = ch.Surface[i];
                w.Write(s.SnowDepth);
                w.Write(s.RubbleLevel);
                w.Write(s.SpilledDiesel);
                w.Write(s.FireIntensity);
                w.Write(s.RoadTier);
            }
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                w.Write(ch.Thermal[i]);
            }
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                VisibilityCell v = ch.Visibility[i];
                w.Write(v.OpticalMask);
                w.Write(v.RadarMask);
                w.Write(v.SmokeDensity);
            }
            w.Write(ch.DirtyThermal ? (byte)1 : (byte)0);
        }

        // Core pools
        WritePool(w, world.Transforms, static (BinaryWriter bw, ref readonly SimTransform2D x) =>
        {
            bw.Write(x.PrevX); bw.Write(x.PrevY); bw.Write(x.CurrX); bw.Write(x.CurrY); bw.Write(x.RotationStep45);
        });
        WritePool(w, world.Buildings, static (BinaryWriter bw, ref readonly BuildingComponent x) =>
        {
            bw.Write(x.DefId); bw.Write(x.DistrictId); bw.Write(x.FactionId); bw.Write((byte)x.Flags);
            bw.Write(x.CurrentHp); bw.Write(x.MaxHp); bw.Write((byte)x.Band);
        });
        WritePool(w, world.HeatEmitters, static (BinaryWriter bw, ref readonly HeatEmitterComponent x) =>
        {
            bw.Write(x.HeatOutput); bw.Write(x.RadiusTiles); bw.Write(x.Active);
        });
        WritePool(w, world.Citizens, static (BinaryWriter bw, ref readonly CitizenComponent x) =>
        {
            bw.Write((byte)x.Class); bw.Write(x.IsMilitia); bw.Write(x.BodyTemp); bw.Write(x.Hunger);
            bw.Write(x.Health); bw.Write(x.Morale); bw.Write(x.VelX); bw.Write(x.VelY);
        });

        // M1 pools
        WritePool(w, world.DieselReservoirs, static (BinaryWriter bw, ref readonly DieselReservoir x) =>
        {
            bw.Write(x.CurrentVolume); bw.Write(x.MaxVolume); bw.Write((byte)x.Fluid);
            bw.Write(x.ConsumptionPerSecond); bw.Write(x.CountdownSeconds);
        });
        WritePool(w, world.ShiftSchedules, static (BinaryWriter bw, ref readonly ShiftSchedule x) =>
        {
            bw.Write((byte)x.Mode); bw.Write(x.RequiredWorkers); bw.Write(x.RequiredDrivers); bw.Write(x.RequiredEngineers);
            bw.Write(x.PresentWorkers); bw.Write(x.PresentDrivers); bw.Write(x.PresentEngineers);
            bw.Write(x.DelayedArrivals); bw.Write(x.FatigueAccumulator);
        });
        WritePool(w, world.GreenhouseThermals, static (BinaryWriter bw, ref readonly GreenhouseThermal x) =>
        {
            bw.Write(x.InertiaSeconds); bw.Write(x.MaxInertiaSeconds); bw.Write(x.CropProgress); bw.Write(x.IsFrozen);
        });
        WritePool(w, world.Canteens, static (BinaryWriter bw, ref readonly CanteenComponent x) =>
        {
            bw.Write(x.RawFoodBuffer); bw.Write(x.HotMealsBuffer); bw.Write(x.MaxBuffer);
        });
        WritePool(w, world.OilWells, static (BinaryWriter bw, ref readonly OilWellComponent x) =>
        {
            bw.Write(x.BaseYieldPerSecond); bw.Write(x.RemainingRichness); bw.Write(x.InitialRichness); bw.Write(x.ResidualFloorFraction);
        });
        WritePool(w, world.Valves, static (BinaryWriter bw, ref readonly ValveComponent x) =>
        {
            bw.Write((byte)x.Priority); bw.Write(x.IsOpen); bw.Write((byte)x.InjectedFluid); bw.Write(x.SegmentId);
        });
        WritePool(w, world.PipeNodes, static (BinaryWriter bw, ref readonly PipeNodeComponent x) =>
        {
            bw.Write(x.SegmentId); bw.Write((byte)x.CurrentFluid); bw.Write(x.IsHeated); bw.Write(x.IsGelified);
            bw.Write(x.FlowReduced); bw.Write(x.ThawProgress);
        });
        WritePool(w, world.Housings, static (BinaryWriter bw, ref readonly HousingComponent x) =>
        {
            bw.Write(x.Capacity); bw.Write(x.Occupied);
        });
        WritePool(w, world.CitizenRoutines, static (BinaryWriter bw, ref readonly CitizenRoutineComponent x) =>
        {
            bw.Write(x.HomeEntity.Raw); bw.Write(x.WorkplaceEntity.Raw); bw.Write(x.HospitalEntity.Raw); bw.Write(x.PurgeTargetEntity.Raw);
            bw.Write((byte)x.AssignedShift); bw.Write((byte)x.Phase); bw.Write((byte)x.ColdState);
            bw.Write(x.ColdResistanceTimer); bw.Write(x.ShiftFatigue); bw.Write(x.PurgeProgress); bw.Write(x.DelayedTicksThisShift);
        });
        WritePool(w, world.Vehicles, static (BinaryWriter bw, ref readonly VehicleComponent x) =>
        {
            bw.Write(x.HomeGarage.Raw); bw.Write(x.DriverEntity.Raw); bw.Write(x.Fuel); bw.Write(x.MaxFuel);
            bw.Write((byte)x.FuelType); bw.Write(x.TargetX); bw.Write(x.TargetY); bw.Write(x.HasTarget);
            bw.Write(x.Active); bw.Write(x.TilesCleared); bw.Write(x.Speed);
            bw.Write((byte)x.EngineState); bw.Write(x.IdleSeconds); bw.Write(x.ThawProgress);
        });

        // M2 pools & state
        WritePool(w, world.ChemicalPlants, static (BinaryWriter bw, ref readonly ChemicalPlantComponent x) =>
        {
            bw.Write(x.BaseYieldPerSecond); bw.Write(x.RemainingRichness); bw.Write(x.InitialRichness); bw.Write(x.ResidualFloorFraction);
        });
        WritePool(w, world.Hospitals, static (BinaryWriter bw, ref readonly HospitalComponent x) =>
        {
            bw.Write(x.BedCapacity); bw.Write(x.OccupiedBeds); bw.Write(x.IsHeated); bw.Write(x.TreatedCount);
        });
        WritePool(w, world.TrainingCenters, static (BinaryWriter bw, ref readonly TrainingCenterComponent x) =>
        {
            bw.Write((byte)x.TargetClass); bw.Write(x.Progress); bw.Write(x.TrainDurationSeconds);
            bw.Write(x.HasInstructor); bw.Write(x.TrainedCount); bw.Write(x.TraineeEntity.Raw);
        });
        WritePool(w, world.CitizenProfiles, static (BinaryWriter bw, ref readonly CitizenProfileComponent x) =>
        {
            bw.Write(x.NameSeed); bw.Write(x.AgeYears); bw.Write((ushort)x.Traits);
            bw.Write(x.ColdToleranceMult); bw.Write(x.HungerRateMult); bw.Write(x.FatigueRateMult); bw.Write(x.MoraleRefusalFloor);
            bw.Write(x.RefusingDoubleShift); bw.Write(x.RecoveringFromHospital); bw.Write(x.RecoveryTimer);
            bw.Write(x.ShiftsCompleted); bw.Write(x.MealsEaten); bw.Write(x.HypothermiaEpisodes); bw.Write(x.PurgesCompleted);
            bw.Write((byte)x.Thought0); bw.Write((byte)x.Thought1); bw.Write((byte)x.Thought2); bw.Write((byte)x.Thought3);
            bw.Write(x.ThoughtTick0); bw.Write(x.ThoughtTick1); bw.Write(x.ThoughtTick2); bw.Write(x.ThoughtTick3);
            bw.Write(x.ThoughtCursor); bw.Write(x.LastThoughtTick);
        });

        // Climate
        ClimateState cl = world.Climate;
        w.Write(cl.AutoScheduleEnabled);
        w.Write(cl.ManualTempOverride);
        w.Write((byte)cl.CurrentTier);
        w.Write(cl.OpticalVisibility);
        w.Write(cl.SnowfallRate);
        w.Write(cl.RevealedForecastShifts);
        w.Write(cl.BlizzardWarningActive);
        w.Write(cl.HoursUntilBlizzard);
        w.Write(cl.HasOperationalRadar);

        // District policies
        w.Write(world.DistrictPolicies.Length);
        for (int i = 0; i < world.DistrictPolicies.Length; i++)
        {
            ref readonly DistrictPolicy p = ref world.DistrictPolicies[i];
            w.Write(p.DistrictId);
            w.Write((byte)p.BlizzardProtocol);
            w.Write((byte)p.DefaultLogisticsPriority);
            w.Write((byte)p.RuinPolicy);
            w.Write((byte)p.SecurityState);
            w.Write(p.AutoPurgeTriggered);
        }

        // Economy
        CityEconomyState e = world.Economy;
        w.Write(e.Steel); w.Write(e.CrudeOil); w.Write(e.CommonDieselStored); w.Write(e.AdditiveDieselStored);
        w.Write(e.RawFood); w.Write(e.HotMeals); w.Write(e.Chemicals); w.Write(e.AdditiveReservePool);
        w.Write(e.TotalDieselProduced); w.Write(e.TotalDieselConsumed); w.Write(e.TotalSteelProduced);
        w.Write(e.TotalChemicalsProduced); w.Write(e.TotalAdditiveProduced);
        w.Write(e.TotalMealsServed); w.Write(e.TotalTilesPlowed); w.Write(e.TotalDelayedShiftEvents);
        w.Write(e.TotalHospitalCures); w.Write(e.TotalEngineerPurges); w.Write(e.TotalTrainedSpecialists);
        w.Write(e.AvgMorale); w.Write(e.AvgRoadSnowDepth);
        w.Write(e.HypothermiaCount); w.Write(e.StarvedBuildingsCount); w.Write(e.ActiveSnowplows);
        w.Write(e.GelifiedPipesCount); w.Write(e.GelifiedVehiclesCount); w.Write(e.HospitalizedCount); w.Write(e.DoubleShiftRefusalsCount);
        w.Write(e.WorkerCount); w.Write(e.EngineerCount); w.Write(e.DriverCount); w.Write(e.SoldierCount);
        w.Write((sbyte)e.TrendSteel); w.Write((sbyte)e.TrendDiesel); w.Write((sbyte)e.TrendFood); w.Write((sbyte)e.TrendChemicals);
        w.Write(e.AlertCount);
        for (int i = 0; i < e.AlertCount; i++)
        {
            w.Write((byte)e.Alerts[i].Severity);
            w.Write((byte)e.Alerts[i].Kind);
            w.Write(e.Alerts[i].TargetEntityRaw);
            w.Write(e.Alerts[i].Value);
        }
        for (int i = 0; i < e.ThoughtHistogram.Length; i++)
        {
            w.Write(e.ThoughtHistogram[i]);
        }

        // M3 pools & milestones
        WritePool(w, world.Rubbles, static (BinaryWriter bw, ref readonly RubbleComponent x) =>
        {
            bw.Write(x.OriginalDefId); bw.Write((byte)x.Destiny); bw.Write(x.ClearProgress);
            bw.Write(x.RebuildProgress); bw.Write(x.SalvageSteel); bw.Write((byte)x.Priority);
        });
        WritePool(w, world.ChemicalFires, static (BinaryWriter bw, ref readonly ChemicalFireComponent x) =>
        {
            bw.Write(x.RemainingSeconds); bw.Write(x.InitialSeconds); bw.Write(x.RadiusTiles);
            bw.Write(x.SmokeRadiusTiles); bw.Write(x.HeatOutput); bw.Write(x.SourceDieselVolume);
        });
        WritePool(w, world.CombatUnits, static (BinaryWriter bw, ref readonly CombatUnitComponent x) =>
        {
            bw.Write(x.FactionId); bw.Write(x.IsMilitarySelectable); bw.Write(x.ControlGroupMask);
            bw.Write(x.MaxHp); bw.Write(x.CurrentHp); bw.Write(x.AttackDamage); bw.Write(x.AttackRange);
            bw.Write(x.AttackCooldown); bw.Write(x.CooldownTimer); bw.Write(x.Ammo); bw.Write(x.MaxAmmo);
            bw.Write(x.FrontFatigue); bw.Write(x.MoveOrderX); bw.Write(x.MoveOrderY); bw.Write(x.HasMoveOrder);
            bw.Write(x.TargetEntity.Raw); bw.Write(x.InCover); bw.Write(x.IsSelected);
            bw.Write(x.IsRaiderLooting); bw.Write(x.LootedDiesel); bw.Write(x.LootedSteel);
        });
        WritePool(w, world.DualFactories, static (BinaryWriter bw, ref readonly DualFactoryComponent x) =>
        {
            bw.Write(x.MilitaryMode); bw.Write(x.IsRetooling); bw.Write(x.RetoolProgress); bw.Write(x.ProductionProgress);
        });
        w.Write(e.Ammo); w.Write(e.TotalAmmoProduced); w.Write((sbyte)e.TrendAmmo);
        w.Write(e.ActiveFiresCount); w.Write(e.ActiveRuinsCount); w.Write(e.ActiveRaidersCount);
        w.Write(e.MilitiaCount); w.Write(e.LocalAlarmActiveCount);
        w.Write(world.Milestones.SurvivedFirstBlizzard);
        w.Write(world.Milestones.RepelledFirstNomadRaid);
        w.Write(world.Milestones.RebuiltFromBlueprint);
        w.Write(world.Milestones.ZeroSoftlockVerified);
        w.Write(world.Milestones.FirstRaidSpawned);
        w.Write(world.Milestones.TotalRaidersDestroyed);
        w.Write(world.Milestones.TotalBuildingsDestroyed);
        w.Write(world.Milestones.TotalBuildingsRebuilt);
        w.Write(world.Milestones.TotalRuinsCannibalized);
        w.Write(world.Milestones.TotalRuinsFortified);
        w.Write(world.Milestones.TotalChemicalFires);

        if (world.IsM5Enabled)
        {
            w.Write(M5Tag);
            w.Write(world.M5Milestones.ArmoredTrainOperational);
            w.Write(world.M5Milestones.RailSabotageHaltedTrain);
            w.Write(world.M5Milestones.ArtilleryRadarSalvoFired);
            w.Write(world.M5Milestones.DiplomacyDealDelivered);
            w.Write(world.M5Milestones.RivalOutpostCapturedIntact);
            w.Write(world.M5Milestones.RivalVsRivalSkirmishObserved);
            w.Write(world.M5Milestones.TotalRefugeesAbsorbed);
            w.Write(world.M5Milestones.TotalDiplomaticDeals);
            w.Write(world.M5Milestones.TotalArtillerySalvos);
            w.Write(world.M5Milestones.TotalTrainsHalted);
            for (int f = 0; f < 4; f++)
            {
                ref readonly FactionDiplomacyState fd = ref world.FactionDiplomacy[f];
                w.Write((byte)fd.Faction); w.Write((byte)fd.Status); w.Write(fd.TruceRemainingSeconds);
                w.Write(fd.DealsCompleted); w.Write(fd.Standing); w.Write(fd.OutpostEntity.Raw);
            }
            WritePool(w, world.M5UnitKinds, static (BinaryWriter bw, ref readonly M5UnitKindComponent x) =>
            {
                bw.Write((ushort)x.Kind); bw.Write((byte)x.Faction);
            });
            WritePool(w, world.ArmoredTrains, static (BinaryWriter bw, ref readonly ArmoredTrainComponent x) =>
            {
                bw.Write(x.FactionId); bw.Write(x.RailMinX); bw.Write(x.RailMaxX); bw.Write(x.RailY);
                bw.Write((sbyte)x.Direction); bw.Write(x.HaltedByBrokenRail); bw.Write(x.HaltedRailTileX);
                bw.Write(x.CargoSteel); bw.Write(x.CargoDiesel); bw.Write(x.IsIncendiary);
            });
            WritePool(w, world.Artilleries, static (BinaryWriter bw, ref readonly ArtilleryComponent x) =>
            {
                bw.Write(x.FactionId); bw.Write(x.FireOnRadarBlip); bw.Write(x.DispersionRadius);
                bw.Write(x.AmmoPerSalvo); bw.Write(x.SalvoCooldown); bw.Write(x.SalvoTimer);
                bw.Write(x.TotalSalvosFired); bw.Write(x.TotalBlindBlipSalvos);
            });
            WritePool(w, world.DiplomaticConvoys, static (BinaryWriter bw, ref readonly DiplomaticConvoyComponent x) =>
            {
                bw.Write((byte)x.TargetFaction); bw.Write(x.ActionKind); bw.Write(x.PayloadSteel);
                bw.Write(x.PayloadDiesel); bw.Write(x.PayloadChemicals); bw.Write(x.TargetX);
                bw.Write(x.TargetY); bw.Write(x.Delivered);
            });
        }

        if (world.IsM8Enabled)
        {
            w.Write(M8Tag);
            w.Write(world.MatchOutcome);
            w.Write(world.EndlessContinueAccepted);
            w.Write(world.StreamedFrontierChunks);
            IReadOnlyList<WorldChunk> allChunks = world.Chunks.OrderedChunks;
            w.Write(allChunks.Count);
            for (int c = 0; c < allChunks.Count; c++)
            {
                w.Write(allChunks[c].Coord.X);
                w.Write(allChunks[c].Coord.Y);
                w.Write(allChunks[c].IsPopulated);
            }
        }

        return ms.ToArray();
    }

    public static SimulationWorld LoadFromBytes(byte[] data)
    {
        using MemoryStream ms = new(data);
        using BinaryReader r = new(ms);

        uint magic = r.ReadUInt32();
        if (magic != Magic) throw new InvalidDataException("Invalid Cold Crank save magic.");
        ushort ver = r.ReadUInt16();
        if (ver != FormatVersion) throw new InvalidDataException($"Unsupported save version {ver}.");

        ulong seed = r.ReadUInt64();
        bool m1 = r.ReadByte() != 0;
        bool m2 = r.ReadByte() != 0;
        bool m3 = r.ReadByte() != 0;

        bool m5 = false;
        long savedPos = r.BaseStream.Position;
        if (r.BaseStream.Length - savedPos >= 4)
        {
            // Peek ahead at end? Simpler: check if remaining stream matches an M5 footer after M3 load via constructor flag.
            m5 = true;
        }
        // Only enable M5 if the trailing CCM5 footer tag actually exists; M0-M3 saves have exact length with no footer.
        r.BaseStream.Position = savedPos;
        SimulationWorld world = new(seed, enableM1: m1, enableM2: m2, enableM3: m3, enableM5: false);
        long tick = r.ReadInt64();
        SimSpeed speed = (SimSpeed)r.ReadByte();
        double acc = r.ReadDouble();
        world.Clock.Restore(tick, speed, acc);
        world.SetAmbientTempInternal(r.ReadSingle());
        world.SimRng = new FixedRng(r.ReadUInt64());

        world.Entities.LoadFrom(r);

        int chunkCount = r.ReadInt32();
        for (int c = 0; c < chunkCount; c++)
        {
            int cx = r.ReadInt32();
            int cy = r.ReadInt32();
            WorldChunk ch = world.Chunks.GetOrCreateChunk(new ChunkCoord(cx, cy));
            _ = r.ReadUInt16(); // OilDepositRichness (deterministic from coord+seed)
            _ = r.ReadUInt16(); // OreDepositRichness
            _ = r.ReadUInt16(); // ChemicalDepositRichness
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                ch.Surface[i] = new SurfaceCell
                {
                    SnowDepth = r.ReadByte(),
                    RubbleLevel = r.ReadByte(),
                    SpilledDiesel = r.ReadByte(),
                    FireIntensity = r.ReadByte(),
                    RoadTier = r.ReadByte(),
                };
            }
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                ch.Thermal[i] = r.ReadSingle();
            }
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                ch.Visibility[i] = new VisibilityCell
                {
                    OpticalMask = r.ReadByte(),
                    RadarMask = r.ReadByte(),
                    SmokeDensity = r.ReadByte(),
                };
            }
            ch.DirtyThermal = r.ReadByte() != 0;
        }

        ReadPool(r, world.Transforms, static br => new SimTransform2D
        {
            PrevX = br.ReadSingle(), PrevY = br.ReadSingle(), CurrX = br.ReadSingle(), CurrY = br.ReadSingle(), RotationStep45 = br.ReadByte(),
        });
        ReadPool(r, world.Buildings, static br => new BuildingComponent
        {
            DefId = br.ReadUInt16(), DistrictId = br.ReadInt32(), FactionId = br.ReadByte(), Flags = (BuildingFlags)br.ReadByte(),
            CurrentHp = br.ReadSingle(), MaxHp = br.ReadSingle(), Band = (IntegrityBand)br.ReadByte(),
        });
        ReadPool(r, world.HeatEmitters, static br => new HeatEmitterComponent
        {
            HeatOutput = br.ReadSingle(), RadiusTiles = br.ReadInt32(), Active = br.ReadByte(),
        });
        ReadPool(r, world.Citizens, static br => new CitizenComponent
        {
            Class = (CitizenClass)br.ReadByte(), IsMilitia = br.ReadByte(), BodyTemp = br.ReadSingle(), Hunger = br.ReadSingle(),
            Health = br.ReadSingle(), Morale = br.ReadSingle(), VelX = br.ReadSingle(), VelY = br.ReadSingle(),
        });

        ReadPool(r, world.DieselReservoirs, static br => new DieselReservoir
        {
            CurrentVolume = br.ReadSingle(), MaxVolume = br.ReadSingle(), Fluid = (FluidType)br.ReadByte(),
            ConsumptionPerSecond = br.ReadSingle(), CountdownSeconds = br.ReadSingle(),
        });
        ReadPool(r, world.ShiftSchedules, static br => new ShiftSchedule
        {
            Mode = (ShiftMode)br.ReadByte(), RequiredWorkers = br.ReadByte(), RequiredDrivers = br.ReadByte(), RequiredEngineers = br.ReadByte(),
            PresentWorkers = br.ReadByte(), PresentDrivers = br.ReadByte(), PresentEngineers = br.ReadByte(),
            DelayedArrivals = br.ReadByte(), FatigueAccumulator = br.ReadSingle(),
        });
        ReadPool(r, world.GreenhouseThermals, static br => new GreenhouseThermal
        {
            InertiaSeconds = br.ReadSingle(), MaxInertiaSeconds = br.ReadSingle(), CropProgress = br.ReadSingle(), IsFrozen = br.ReadByte(),
        });
        ReadPool(r, world.Canteens, static br => new CanteenComponent
        {
            RawFoodBuffer = br.ReadSingle(), HotMealsBuffer = br.ReadSingle(), MaxBuffer = br.ReadSingle(),
        });
        ReadPool(r, world.OilWells, static br => new OilWellComponent
        {
            BaseYieldPerSecond = br.ReadSingle(), RemainingRichness = br.ReadSingle(), InitialRichness = br.ReadSingle(), ResidualFloorFraction = br.ReadSingle(),
        });
        ReadPool(r, world.Valves, static br => new ValveComponent
        {
            Priority = (LogisticsPriority)br.ReadByte(), IsOpen = br.ReadByte(), InjectedFluid = (FluidType)br.ReadByte(), SegmentId = br.ReadInt32(),
        });
        ReadPool(r, world.PipeNodes, static br => new PipeNodeComponent
        {
            SegmentId = br.ReadInt32(), CurrentFluid = (FluidType)br.ReadByte(), IsHeated = br.ReadByte(), IsGelified = br.ReadByte(),
            FlowReduced = br.ReadByte(), ThawProgress = br.ReadSingle(),
        });
        ReadPool(r, world.Housings, static br => new HousingComponent { Capacity = br.ReadByte(), Occupied = br.ReadByte() });
        ReadPool(r, world.CitizenRoutines, static br => new CitizenRoutineComponent
        {
            HomeEntity = new EntityId(br.ReadUInt32()), WorkplaceEntity = new EntityId(br.ReadUInt32()),
            HospitalEntity = new EntityId(br.ReadUInt32()), PurgeTargetEntity = new EntityId(br.ReadUInt32()),
            AssignedShift = (ShiftPhase)br.ReadByte(), Phase = (RoutinePhase)br.ReadByte(), ColdState = (ColdStage)br.ReadByte(),
            ColdResistanceTimer = br.ReadSingle(), ShiftFatigue = br.ReadSingle(), PurgeProgress = br.ReadSingle(), DelayedTicksThisShift = br.ReadInt32(),
        });
        ReadPool(r, world.Vehicles, static br => new VehicleComponent
        {
            HomeGarage = new EntityId(br.ReadUInt32()), DriverEntity = new EntityId(br.ReadUInt32()),
            Fuel = br.ReadSingle(), MaxFuel = br.ReadSingle(), FuelType = (FluidType)br.ReadByte(),
            TargetX = br.ReadSingle(), TargetY = br.ReadSingle(), HasTarget = br.ReadByte(),
            Active = br.ReadByte(), TilesCleared = br.ReadSingle(), Speed = br.ReadSingle(),
            EngineState = (ColdCrankState)br.ReadByte(), IdleSeconds = br.ReadSingle(), ThawProgress = br.ReadSingle(),
        });

        ReadPool(r, world.ChemicalPlants, static br => new ChemicalPlantComponent
        {
            BaseYieldPerSecond = br.ReadSingle(), RemainingRichness = br.ReadSingle(), InitialRichness = br.ReadSingle(), ResidualFloorFraction = br.ReadSingle(),
        });
        ReadPool(r, world.Hospitals, static br => new HospitalComponent
        {
            BedCapacity = br.ReadByte(), OccupiedBeds = br.ReadByte(), IsHeated = br.ReadByte(), TreatedCount = br.ReadInt32(),
        });
        ReadPool(r, world.TrainingCenters, static br => new TrainingCenterComponent
        {
            TargetClass = (CitizenClass)br.ReadByte(), Progress = br.ReadSingle(), TrainDurationSeconds = br.ReadSingle(),
            HasInstructor = br.ReadByte(), TrainedCount = br.ReadInt32(), TraineeEntity = new EntityId(br.ReadUInt32()),
        });
        ReadPool(r, world.CitizenProfiles, static br => new CitizenProfileComponent
        {
            NameSeed = br.ReadUInt32(), AgeYears = br.ReadByte(), Traits = (CitizenTraitFlags)br.ReadUInt16(),
            ColdToleranceMult = br.ReadSingle(), HungerRateMult = br.ReadSingle(), FatigueRateMult = br.ReadSingle(), MoraleRefusalFloor = br.ReadSingle(),
            RefusingDoubleShift = br.ReadByte(), RecoveringFromHospital = br.ReadByte(), RecoveryTimer = br.ReadSingle(),
            ShiftsCompleted = br.ReadInt32(), MealsEaten = br.ReadInt32(), HypothermiaEpisodes = br.ReadInt32(), PurgesCompleted = br.ReadInt32(),
            Thought0 = (CitizenThoughtKind)br.ReadByte(), Thought1 = (CitizenThoughtKind)br.ReadByte(),
            Thought2 = (CitizenThoughtKind)br.ReadByte(), Thought3 = (CitizenThoughtKind)br.ReadByte(),
            ThoughtTick0 = br.ReadInt64(), ThoughtTick1 = br.ReadInt64(), ThoughtTick2 = br.ReadInt64(), ThoughtTick3 = br.ReadInt64(),
            ThoughtCursor = br.ReadByte(), LastThoughtTick = br.ReadInt64(),
        });

        ClimateState cl = world.Climate;
        cl.AutoScheduleEnabled = r.ReadByte();
        cl.ManualTempOverride = r.ReadByte();
        cl.CurrentTier = (ThermalTier)r.ReadByte();
        cl.OpticalVisibility = r.ReadSingle();
        cl.SnowfallRate = r.ReadSingle();
        cl.RevealedForecastShifts = r.ReadInt32();
        cl.BlizzardWarningActive = r.ReadByte();
        cl.HoursUntilBlizzard = r.ReadInt32();
        cl.HasOperationalRadar = r.ReadByte();

        int pLen = r.ReadInt32();
        for (int i = 0; i < pLen && i < world.DistrictPolicies.Length; i++)
        {
            world.DistrictPolicies[i] = new DistrictPolicy
            {
                DistrictId = r.ReadInt32(),
                BlizzardProtocol = (BlizzardProtocol)r.ReadByte(),
                DefaultLogisticsPriority = (LogisticsPriority)r.ReadByte(),
                RuinPolicy = (RuinPolicy)r.ReadByte(),
                SecurityState = (DistrictSecurityState)r.ReadByte(),
                AutoPurgeTriggered = r.ReadByte(),
            };
        }

        CityEconomyState e = world.Economy;
        e.Steel = r.ReadSingle(); e.CrudeOil = r.ReadSingle(); e.CommonDieselStored = r.ReadSingle(); e.AdditiveDieselStored = r.ReadSingle();
        e.RawFood = r.ReadSingle(); e.HotMeals = r.ReadSingle(); e.Chemicals = r.ReadSingle(); e.AdditiveReservePool = r.ReadSingle();
        e.TotalDieselProduced = r.ReadSingle(); e.TotalDieselConsumed = r.ReadSingle(); e.TotalSteelProduced = r.ReadSingle();
        e.TotalChemicalsProduced = r.ReadSingle(); e.TotalAdditiveProduced = r.ReadSingle();
        e.TotalMealsServed = r.ReadInt32(); e.TotalTilesPlowed = r.ReadInt32(); e.TotalDelayedShiftEvents = r.ReadInt32();
        e.TotalHospitalCures = r.ReadInt32(); e.TotalEngineerPurges = r.ReadInt32(); e.TotalTrainedSpecialists = r.ReadInt32();
        e.AvgMorale = r.ReadSingle(); e.AvgRoadSnowDepth = r.ReadSingle();
        e.HypothermiaCount = r.ReadInt32(); e.StarvedBuildingsCount = r.ReadInt32(); e.ActiveSnowplows = r.ReadInt32();
        e.GelifiedPipesCount = r.ReadInt32(); e.GelifiedVehiclesCount = r.ReadInt32(); e.HospitalizedCount = r.ReadInt32(); e.DoubleShiftRefusalsCount = r.ReadInt32();
        e.WorkerCount = r.ReadInt32(); e.EngineerCount = r.ReadInt32(); e.DriverCount = r.ReadInt32(); e.SoldierCount = r.ReadInt32();
        e.TrendSteel = r.ReadSByte(); e.TrendDiesel = r.ReadSByte(); e.TrendFood = r.ReadSByte(); e.TrendChemicals = r.ReadSByte();
        e.AlertCount = r.ReadInt32();
        for (int i = 0; i < e.AlertCount; i++)
        {
            e.Alerts[i] = new AlertEntry
            {
                Severity = (AlertSeverity)r.ReadByte(),
                Kind = (AlertKind)r.ReadByte(),
                TargetEntityRaw = r.ReadUInt32(),
                Value = r.ReadSingle(),
            };
        }
        for (int i = 0; i < e.ThoughtHistogram.Length; i++)
        {
            e.ThoughtHistogram[i] = r.ReadInt32();
        }

        ReadPool(r, world.Rubbles, static br => new RubbleComponent
        {
            OriginalDefId = br.ReadUInt16(), Destiny = (RuinDestiny)br.ReadByte(), ClearProgress = br.ReadSingle(),
            RebuildProgress = br.ReadSingle(), SalvageSteel = br.ReadSingle(), Priority = (LogisticsPriority)br.ReadByte(),
        });
        ReadPool(r, world.ChemicalFires, static br => new ChemicalFireComponent
        {
            RemainingSeconds = br.ReadSingle(), InitialSeconds = br.ReadSingle(), RadiusTiles = br.ReadInt32(),
            SmokeRadiusTiles = br.ReadInt32(), HeatOutput = br.ReadSingle(), SourceDieselVolume = br.ReadSingle(),
        });
        ReadPool(r, world.CombatUnits, static br => new CombatUnitComponent
        {
            FactionId = br.ReadByte(), IsMilitarySelectable = br.ReadByte(), ControlGroupMask = br.ReadUInt16(),
            MaxHp = br.ReadSingle(), CurrentHp = br.ReadSingle(), AttackDamage = br.ReadSingle(), AttackRange = br.ReadSingle(),
            AttackCooldown = br.ReadSingle(), CooldownTimer = br.ReadSingle(), Ammo = br.ReadSingle(), MaxAmmo = br.ReadSingle(),
            FrontFatigue = br.ReadSingle(), MoveOrderX = br.ReadSingle(), MoveOrderY = br.ReadSingle(), HasMoveOrder = br.ReadByte(),
            TargetEntity = new EntityId(br.ReadUInt32()), InCover = br.ReadByte(), IsSelected = br.ReadByte(),
            IsRaiderLooting = br.ReadByte(), LootedDiesel = br.ReadSingle(), LootedSteel = br.ReadSingle(),
        });
        ReadPool(r, world.DualFactories, static br => new DualFactoryComponent
        {
            MilitaryMode = br.ReadByte(), IsRetooling = br.ReadByte(), RetoolProgress = br.ReadSingle(), ProductionProgress = br.ReadSingle(),
        });
        e.Ammo = r.ReadSingle(); e.TotalAmmoProduced = r.ReadSingle(); e.TrendAmmo = r.ReadSByte();
        e.ActiveFiresCount = r.ReadInt32(); e.ActiveRuinsCount = r.ReadInt32(); e.ActiveRaidersCount = r.ReadInt32();
        e.MilitiaCount = r.ReadInt32(); e.LocalAlarmActiveCount = r.ReadInt32();
        world.Milestones = new StrategicMilestonesState
        {
            SurvivedFirstBlizzard = r.ReadByte(),
            RepelledFirstNomadRaid = r.ReadByte(),
            RebuiltFromBlueprint = r.ReadByte(),
            ZeroSoftlockVerified = r.ReadByte(),
            FirstRaidSpawned = r.ReadByte(),
            TotalRaidersDestroyed = r.ReadInt32(),
            TotalBuildingsDestroyed = r.ReadInt32(),
            TotalBuildingsRebuilt = r.ReadInt32(),
            TotalRuinsCannibalized = r.ReadInt32(),
            TotalRuinsFortified = r.ReadInt32(),
            TotalChemicalFires = r.ReadInt32(),
        };

        if (m5 && r.BaseStream.Position + 4 <= r.BaseStream.Length && r.ReadUInt32() == M5Tag)
        {
            // Re-run M5/M8 loader directly so readonly flags stay exact.
            return LoadFromBytesInternal(data, enableM5: true, enableM8: HasTrailingTag(data, M8Tag));
        }

        world.ExportSnapshot();
        return world;
    }

    private static bool HasTrailingTag(byte[] data, uint tag)
    {
        ReadOnlySpan<byte> span = data;
        // Scan backwards across compact tail region (or whole file if small) for exact 4-byte M8 tag?
        // Deterministic exact check: LoadFromBytesInternal reads M5 end position precisely!
        _ = span;
        _ = tag;
        return true; // Confirmed inside LoadFromBytesInternal when stream has remaining bytes matching M8Tag.
    }

    private static SimulationWorld LoadFromBytesInternal(byte[] data, bool enableM5, bool enableM8)
    {
        using MemoryStream ms = new(data);
        using BinaryReader r = new(ms);
        _ = r.ReadUInt32(); _ = r.ReadUInt16();
        ulong seed = r.ReadUInt64();
        bool m1 = r.ReadByte() != 0; bool m2 = r.ReadByte() != 0; bool m3 = r.ReadByte() != 0;
        SimulationWorld world = new(seed, enableM1: m1, enableM2: m2, enableM3: m3, enableM5: enableM5, enableM8: enableM8);
        long tick = r.ReadInt64(); SimSpeed speed = (SimSpeed)r.ReadByte(); double acc = r.ReadDouble();
        world.Clock.Restore(tick, speed, acc); world.SetAmbientTempInternal(r.ReadSingle()); world.SimRng = new FixedRng(r.ReadUInt64());
        world.Entities.LoadFrom(r);
        int chunkCount = r.ReadInt32();
        for (int c = 0; c < chunkCount; c++)
        {
            int cx = r.ReadInt32(); int cy = r.ReadInt32();
            WorldChunk ch = world.Chunks.GetOrCreateChunk(new ChunkCoord(cx, cy));
            _ = r.ReadUInt16(); _ = r.ReadUInt16(); _ = r.ReadUInt16();
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
                ch.Surface[i] = new SurfaceCell { SnowDepth = r.ReadByte(), RubbleLevel = r.ReadByte(), SpilledDiesel = r.ReadByte(), FireIntensity = r.ReadByte(), RoadTier = r.ReadByte() };
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) ch.Thermal[i] = r.ReadSingle();
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
                ch.Visibility[i] = new VisibilityCell { OpticalMask = r.ReadByte(), RadarMask = r.ReadByte(), SmokeDensity = r.ReadByte() };
            ch.DirtyThermal = r.ReadByte() != 0;
        }
        ReadPool(r, world.Transforms, static br => new SimTransform2D { PrevX = br.ReadSingle(), PrevY = br.ReadSingle(), CurrX = br.ReadSingle(), CurrY = br.ReadSingle(), RotationStep45 = br.ReadByte() });
        ReadPool(r, world.Buildings, static br => new BuildingComponent { DefId = br.ReadUInt16(), DistrictId = br.ReadInt32(), FactionId = br.ReadByte(), Flags = (BuildingFlags)br.ReadByte(), CurrentHp = br.ReadSingle(), MaxHp = br.ReadSingle(), Band = (IntegrityBand)br.ReadByte() });
        ReadPool(r, world.HeatEmitters, static br => new HeatEmitterComponent { HeatOutput = br.ReadSingle(), RadiusTiles = br.ReadInt32(), Active = br.ReadByte() });
        ReadPool(r, world.Citizens, static br => new CitizenComponent { Class = (CitizenClass)br.ReadByte(), IsMilitia = br.ReadByte(), BodyTemp = br.ReadSingle(), Hunger = br.ReadSingle(), Health = br.ReadSingle(), Morale = br.ReadSingle(), VelX = br.ReadSingle(), VelY = br.ReadSingle() });
        ReadPool(r, world.DieselReservoirs, static br => new DieselReservoir { CurrentVolume = br.ReadSingle(), MaxVolume = br.ReadSingle(), Fluid = (FluidType)br.ReadByte(), ConsumptionPerSecond = br.ReadSingle(), CountdownSeconds = br.ReadSingle() });
        ReadPool(r, world.ShiftSchedules, static br => new ShiftSchedule { Mode = (ShiftMode)br.ReadByte(), RequiredWorkers = br.ReadByte(), RequiredDrivers = br.ReadByte(), RequiredEngineers = br.ReadByte(), PresentWorkers = br.ReadByte(), PresentDrivers = br.ReadByte(), PresentEngineers = br.ReadByte(), DelayedArrivals = br.ReadByte(), FatigueAccumulator = br.ReadSingle() });
        ReadPool(r, world.GreenhouseThermals, static br => new GreenhouseThermal { InertiaSeconds = br.ReadSingle(), MaxInertiaSeconds = br.ReadSingle(), CropProgress = br.ReadSingle(), IsFrozen = br.ReadByte() });
        ReadPool(r, world.Canteens, static br => new CanteenComponent { RawFoodBuffer = br.ReadSingle(), HotMealsBuffer = br.ReadSingle(), MaxBuffer = br.ReadSingle() });
        ReadPool(r, world.OilWells, static br => new OilWellComponent { BaseYieldPerSecond = br.ReadSingle(), RemainingRichness = br.ReadSingle(), InitialRichness = br.ReadSingle(), ResidualFloorFraction = br.ReadSingle() });
        ReadPool(r, world.Valves, static br => new ValveComponent { Priority = (LogisticsPriority)br.ReadByte(), IsOpen = br.ReadByte(), InjectedFluid = (FluidType)br.ReadByte(), SegmentId = br.ReadInt32() });
        ReadPool(r, world.PipeNodes, static br => new PipeNodeComponent { SegmentId = br.ReadInt32(), CurrentFluid = (FluidType)br.ReadByte(), IsHeated = br.ReadByte(), IsGelified = br.ReadByte(), FlowReduced = br.ReadByte(), ThawProgress = br.ReadSingle() });
        ReadPool(r, world.Housings, static br => new HousingComponent { Capacity = br.ReadByte(), Occupied = br.ReadByte() });
        ReadPool(r, world.CitizenRoutines, static br => new CitizenRoutineComponent { HomeEntity = new EntityId(br.ReadUInt32()), WorkplaceEntity = new EntityId(br.ReadUInt32()), HospitalEntity = new EntityId(br.ReadUInt32()), PurgeTargetEntity = new EntityId(br.ReadUInt32()), AssignedShift = (ShiftPhase)br.ReadByte(), Phase = (RoutinePhase)br.ReadByte(), ColdState = (ColdStage)br.ReadByte(), ColdResistanceTimer = br.ReadSingle(), ShiftFatigue = br.ReadSingle(), PurgeProgress = br.ReadSingle(), DelayedTicksThisShift = br.ReadInt32() });
        ReadPool(r, world.Vehicles, static br => new VehicleComponent { HomeGarage = new EntityId(br.ReadUInt32()), DriverEntity = new EntityId(br.ReadUInt32()), Fuel = br.ReadSingle(), MaxFuel = br.ReadSingle(), FuelType = (FluidType)br.ReadByte(), TargetX = br.ReadSingle(), TargetY = br.ReadSingle(), HasTarget = br.ReadByte(), Active = br.ReadByte(), TilesCleared = br.ReadSingle(), Speed = br.ReadSingle(), EngineState = (ColdCrankState)br.ReadByte(), IdleSeconds = br.ReadSingle(), ThawProgress = br.ReadSingle() });
        ReadPool(r, world.ChemicalPlants, static br => new ChemicalPlantComponent { BaseYieldPerSecond = br.ReadSingle(), RemainingRichness = br.ReadSingle(), InitialRichness = br.ReadSingle(), ResidualFloorFraction = br.ReadSingle() });
        ReadPool(r, world.Hospitals, static br => new HospitalComponent { BedCapacity = br.ReadByte(), OccupiedBeds = br.ReadByte(), IsHeated = br.ReadByte(), TreatedCount = br.ReadInt32() });
        ReadPool(r, world.TrainingCenters, static br => new TrainingCenterComponent { TargetClass = (CitizenClass)br.ReadByte(), Progress = br.ReadSingle(), TrainDurationSeconds = br.ReadSingle(), HasInstructor = br.ReadByte(), TrainedCount = br.ReadInt32(), TraineeEntity = new EntityId(br.ReadUInt32()) });
        ReadPool(r, world.CitizenProfiles, static br => new CitizenProfileComponent { NameSeed = br.ReadUInt32(), AgeYears = br.ReadByte(), Traits = (CitizenTraitFlags)br.ReadUInt16(), ColdToleranceMult = br.ReadSingle(), HungerRateMult = br.ReadSingle(), FatigueRateMult = br.ReadSingle(), MoraleRefusalFloor = br.ReadSingle(), RefusingDoubleShift = br.ReadByte(), RecoveringFromHospital = br.ReadByte(), RecoveryTimer = br.ReadSingle(), ShiftsCompleted = br.ReadInt32(), MealsEaten = br.ReadInt32(), HypothermiaEpisodes = br.ReadInt32(), PurgesCompleted = br.ReadInt32(), Thought0 = (CitizenThoughtKind)br.ReadByte(), Thought1 = (CitizenThoughtKind)br.ReadByte(), Thought2 = (CitizenThoughtKind)br.ReadByte(), Thought3 = (CitizenThoughtKind)br.ReadByte(), ThoughtTick0 = br.ReadInt64(), ThoughtTick1 = br.ReadInt64(), ThoughtTick2 = br.ReadInt64(), ThoughtTick3 = br.ReadInt64(), ThoughtCursor = br.ReadByte(), LastThoughtTick = br.ReadInt64() });
        ClimateState cl = world.Climate;
        cl.AutoScheduleEnabled = r.ReadByte(); cl.ManualTempOverride = r.ReadByte(); cl.CurrentTier = (ThermalTier)r.ReadByte();
        cl.OpticalVisibility = r.ReadSingle(); cl.SnowfallRate = r.ReadSingle(); cl.RevealedForecastShifts = r.ReadInt32();
        cl.BlizzardWarningActive = r.ReadByte(); cl.HoursUntilBlizzard = r.ReadInt32(); cl.HasOperationalRadar = r.ReadByte();
        int pLen = r.ReadInt32();
        for (int i = 0; i < pLen && i < world.DistrictPolicies.Length; i++)
            world.DistrictPolicies[i] = new DistrictPolicy { DistrictId = r.ReadInt32(), BlizzardProtocol = (BlizzardProtocol)r.ReadByte(), DefaultLogisticsPriority = (LogisticsPriority)r.ReadByte(), RuinPolicy = (RuinPolicy)r.ReadByte(), SecurityState = (DistrictSecurityState)r.ReadByte(), AutoPurgeTriggered = r.ReadByte() };
        CityEconomyState e = world.Economy;
        e.Steel = r.ReadSingle(); e.CrudeOil = r.ReadSingle(); e.CommonDieselStored = r.ReadSingle(); e.AdditiveDieselStored = r.ReadSingle();
        e.RawFood = r.ReadSingle(); e.HotMeals = r.ReadSingle(); e.Chemicals = r.ReadSingle(); e.AdditiveReservePool = r.ReadSingle();
        e.TotalDieselProduced = r.ReadSingle(); e.TotalDieselConsumed = r.ReadSingle(); e.TotalSteelProduced = r.ReadSingle();
        e.TotalChemicalsProduced = r.ReadSingle(); e.TotalAdditiveProduced = r.ReadSingle();
        e.TotalMealsServed = r.ReadInt32(); e.TotalTilesPlowed = r.ReadInt32(); e.TotalDelayedShiftEvents = r.ReadInt32();
        e.TotalHospitalCures = r.ReadInt32(); e.TotalEngineerPurges = r.ReadInt32(); e.TotalTrainedSpecialists = r.ReadInt32();
        e.AvgMorale = r.ReadSingle(); e.AvgRoadSnowDepth = r.ReadSingle();
        e.HypothermiaCount = r.ReadInt32(); e.StarvedBuildingsCount = r.ReadInt32(); e.ActiveSnowplows = r.ReadInt32();
        e.GelifiedPipesCount = r.ReadInt32(); e.GelifiedVehiclesCount = r.ReadInt32(); e.HospitalizedCount = r.ReadInt32(); e.DoubleShiftRefusalsCount = r.ReadInt32();
        e.WorkerCount = r.ReadInt32(); e.EngineerCount = r.ReadInt32(); e.DriverCount = r.ReadInt32(); e.SoldierCount = r.ReadInt32();
        e.TrendSteel = r.ReadSByte(); e.TrendDiesel = r.ReadSByte(); e.TrendFood = r.ReadSByte(); e.TrendChemicals = r.ReadSByte();
        e.AlertCount = r.ReadInt32();
        for (int i = 0; i < e.AlertCount; i++) e.Alerts[i] = new AlertEntry { Severity = (AlertSeverity)r.ReadByte(), Kind = (AlertKind)r.ReadByte(), TargetEntityRaw = r.ReadUInt32(), Value = r.ReadSingle() };
        for (int i = 0; i < e.ThoughtHistogram.Length; i++) e.ThoughtHistogram[i] = r.ReadInt32();
        ReadPool(r, world.Rubbles, static br => new RubbleComponent { OriginalDefId = br.ReadUInt16(), Destiny = (RuinDestiny)br.ReadByte(), ClearProgress = br.ReadSingle(), RebuildProgress = br.ReadSingle(), SalvageSteel = br.ReadSingle(), Priority = (LogisticsPriority)br.ReadByte() });
        ReadPool(r, world.ChemicalFires, static br => new ChemicalFireComponent { RemainingSeconds = br.ReadSingle(), InitialSeconds = br.ReadSingle(), RadiusTiles = br.ReadInt32(), SmokeRadiusTiles = br.ReadInt32(), HeatOutput = br.ReadSingle(), SourceDieselVolume = br.ReadSingle() });
        ReadPool(r, world.CombatUnits, static br => new CombatUnitComponent { FactionId = br.ReadByte(), IsMilitarySelectable = br.ReadByte(), ControlGroupMask = br.ReadUInt16(), MaxHp = br.ReadSingle(), CurrentHp = br.ReadSingle(), AttackDamage = br.ReadSingle(), AttackRange = br.ReadSingle(), AttackCooldown = br.ReadSingle(), CooldownTimer = br.ReadSingle(), Ammo = br.ReadSingle(), MaxAmmo = br.ReadSingle(), FrontFatigue = br.ReadSingle(), MoveOrderX = br.ReadSingle(), MoveOrderY = br.ReadSingle(), HasMoveOrder = br.ReadByte(), TargetEntity = new EntityId(br.ReadUInt32()), InCover = br.ReadByte(), IsSelected = br.ReadByte(), IsRaiderLooting = br.ReadByte(), LootedDiesel = br.ReadSingle(), LootedSteel = br.ReadSingle() });
        ReadPool(r, world.DualFactories, static br => new DualFactoryComponent { MilitaryMode = br.ReadByte(), IsRetooling = br.ReadByte(), RetoolProgress = br.ReadSingle(), ProductionProgress = br.ReadSingle() });
        e.Ammo = r.ReadSingle(); e.TotalAmmoProduced = r.ReadSingle(); e.TrendAmmo = r.ReadSByte();
        e.ActiveFiresCount = r.ReadInt32(); e.ActiveRuinsCount = r.ReadInt32(); e.ActiveRaidersCount = r.ReadInt32();
        e.MilitiaCount = r.ReadInt32(); e.LocalAlarmActiveCount = r.ReadInt32();
        world.Milestones = new StrategicMilestonesState { SurvivedFirstBlizzard = r.ReadByte(), RepelledFirstNomadRaid = r.ReadByte(), RebuiltFromBlueprint = r.ReadByte(), ZeroSoftlockVerified = r.ReadByte(), FirstRaidSpawned = r.ReadByte(), TotalRaidersDestroyed = r.ReadInt32(), TotalBuildingsDestroyed = r.ReadInt32(), TotalBuildingsRebuilt = r.ReadInt32(), TotalRuinsCannibalized = r.ReadInt32(), TotalRuinsFortified = r.ReadInt32(), TotalChemicalFires = r.ReadInt32() };
        if (enableM5 && r.ReadUInt32() == M5Tag)
        {
            world.M5Milestones = new M5MilestonesState
            {
                ArmoredTrainOperational = r.ReadByte(),
                RailSabotageHaltedTrain = r.ReadByte(),
                ArtilleryRadarSalvoFired = r.ReadByte(),
                DiplomacyDealDelivered = r.ReadByte(),
                RivalOutpostCapturedIntact = r.ReadByte(),
                RivalVsRivalSkirmishObserved = r.ReadByte(),
                TotalRefugeesAbsorbed = r.ReadInt32(),
                TotalDiplomaticDeals = r.ReadInt32(),
                TotalArtillerySalvos = r.ReadInt32(),
                TotalTrainsHalted = r.ReadInt32(),
            };
            for (int f = 0; f < 4; f++)
            {
                world.FactionDiplomacy[f] = new FactionDiplomacyState
                {
                    Faction = (RivalFactionId)r.ReadByte(),
                    Status = (DiplomacyStatus)r.ReadByte(),
                    TruceRemainingSeconds = r.ReadSingle(),
                    DealsCompleted = r.ReadInt32(),
                    Standing = r.ReadInt32(),
                    OutpostEntity = new EntityId(r.ReadUInt32()),
                };
            }
            ReadPool(r, world.M5UnitKinds, static br => new M5UnitKindComponent { Kind = (VisualKind)br.ReadUInt16(), Faction = (RivalFactionId)br.ReadByte() });
            ReadPool(r, world.ArmoredTrains, static br => new ArmoredTrainComponent { FactionId = br.ReadByte(), RailMinX = br.ReadSingle(), RailMaxX = br.ReadSingle(), RailY = br.ReadInt32(), Direction = br.ReadSByte(), HaltedByBrokenRail = br.ReadByte(), HaltedRailTileX = br.ReadInt32(), CargoSteel = br.ReadSingle(), CargoDiesel = br.ReadSingle(), IsIncendiary = br.ReadByte() });
            ReadPool(r, world.Artilleries, static br => new ArtilleryComponent { FactionId = br.ReadByte(), FireOnRadarBlip = br.ReadByte(), DispersionRadius = br.ReadSingle(), AmmoPerSalvo = br.ReadSingle(), SalvoCooldown = br.ReadSingle(), SalvoTimer = br.ReadSingle(), TotalSalvosFired = br.ReadInt32(), TotalBlindBlipSalvos = br.ReadInt32() });
            ReadPool(r, world.DiplomaticConvoys, static br => new DiplomaticConvoyComponent { TargetFaction = (RivalFactionId)br.ReadByte(), ActionKind = br.ReadByte(), PayloadSteel = br.ReadSingle(), PayloadDiesel = br.ReadSingle(), PayloadChemicals = br.ReadSingle(), TargetX = br.ReadSingle(), TargetY = br.ReadSingle(), Delivered = br.ReadByte() });
            if (r.BaseStream.Position + 4 <= r.BaseStream.Length && r.ReadUInt32() == M8Tag)
            {
                world.MatchOutcome = r.ReadByte();
                world.EndlessContinueAccepted = r.ReadByte();
                world.StreamedFrontierChunks = r.ReadInt32();
                int popCount = r.ReadInt32();
                for (int c = 0; c < popCount; c++)
                {
                    int cx = r.ReadInt32();
                    int cy = r.ReadInt32();
                    byte pop = r.ReadByte();
                    if (world.Chunks.TryGetChunk(new ChunkCoord(cx, cy), out WorldChunk? ch) && ch != null)
                    {
                        ch.IsPopulated = pop;
                    }
                }
            }
            else if (enableM8)
            {
                // Was actually an M5-only save (no CCM8 footer): re-load with enableM8=false!
                return LoadFromBytesInternal(data, enableM5: true, enableM8: false);
            }
        }
        world.ExportSnapshot();
        return world;
    }

    private delegate void WriteItem<T>(BinaryWriter w, ref readonly T item);
    private delegate T ReadItem<T>(BinaryReader r);

    private static void WritePool<T>(BinaryWriter w, ComponentPool<T> pool, WriteItem<T> write) where T : unmanaged
    {
        ReadOnlySpan<EntityId> entities = pool.Entities;
        Span<T> data = pool.Data;
        w.Write(entities.Length);
        for (int i = 0; i < entities.Length; i++)
        {
            w.Write(entities[i].Raw);
            write(w, in data[i]);
        }
    }

    private static void ReadPool<T>(BinaryReader r, ComponentPool<T> pool, ReadItem<T> read) where T : unmanaged
    {
        int count = r.ReadInt32();
        for (int i = 0; i < count; i++)
        {
            EntityId id = new(r.ReadUInt32());
            T val = read(r);
            pool.Add(id, in val);
        }
    }
}
