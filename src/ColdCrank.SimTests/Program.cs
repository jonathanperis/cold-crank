using System.Globalization;
using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.Systems;
using ColdCrank.Simulation.World;

internal static class Program
{
    private static int s_failedCount;
    private static int s_runCount;

    private static int Main()
    {
        s_failedCount = 0;
        s_runCount = 0;
        RunTest("EcsGenerationalSparseSet", TestEcsGenerationalSparseSet);
            RunTest("ChunkDeterminismAndZones", TestChunkDeterminismAndZones);
            RunTest("TacticalPauseAndShiftClock", TestTacticalPauseAndShiftClock);
            RunTest("ThermalHeatmapAndSnow", TestThermalHeatmapAndSnow);
            RunTest("ThousandEntitiesParityStress", TestThousandEntitiesParityStress);
            RunTest("M1PipelineRationingAndTankCountdown", TestM1PipelineRationingAndTankCountdown);
            RunTest("M1GreenhouseInertiaAndCanteenMeals", TestM1GreenhouseInertiaAndCanteenMeals);
            RunTest("M1SnowDelayAndSnowplowRecovery", TestM1SnowDelayAndSnowplowRecovery);
            RunTest("M1ThreeDayCitySimulationParity", TestM1ThreeDayCitySimulationParity);
            RunTest("M1DynamicBuildAndWorkforceAssignment", TestM1DynamicBuildAndWorkforceAssignment);
            RunTest("M2ColdCrankAndPipeGelificationRecovery", TestM2ColdCrankAndPipeGelificationRecovery);
            RunTest("M2ChemicalAdditiveAndDistrictAutoPurge", TestM2ChemicalAdditiveAndDistrictAutoPurge);
            RunTest("M2HospitalHypothermiaAndAntiSoftlockTraining", TestM2HospitalHypothermiaAndAntiSoftlockTraining);
            RunTest("M2RctIndividualNpcTraitsThoughtsAndRefusal", TestM2RctIndividualNpcTraitsThoughtsAndRefusal);
            RunTest("M2SevereBlizzardSurvivalParity", TestM2SevereBlizzardSurvivalParity);
            RunTest("M0aPortableSaveRoundTripParity", TestM0aPortableSaveRoundTripParity);
            RunTest("M3IntegrityBandsRepairAndThreeRuinDestinies", TestM3IntegrityBandsRepairAndThreeRuinDestinies);
            RunTest("M3ChemicalFireProportionalAndSmokeBlocksOptical", TestM3ChemicalFireProportionalAndSmokeBlocksOptical);
            RunTest("M3NomadRaidSymmetryCoverLocalAlarmAndMilitia", TestM3NomadRaidSymmetryCoverLocalAlarmAndMilitia);
            RunTest("M3BoxSelectMilitaryVsAltCivilAndControlGroups", TestM3BoxSelectMilitaryVsAltCivilAndControlGroups);
            RunTest("M3ThirtyMinuteContinuousAllInvariantsParity", TestM3ThirtyMinuteContinuousAllInvariantsParity);
            RunTest("M5ArmoredTrainAndRailSabotageSymmetry", TestM5ArmoredTrainAndRailSabotageSymmetry);
            RunTest("M5ArtilleryBlindRadarBlipDispersionAndAmmo", TestM5ArtilleryBlindRadarBlipDispersionAndAmmo);
            RunTest("M5AllThreeRivalsAndOutpostInterdictionCapture", TestM5AllThreeRivalsAndOutpostInterdictionCapture);
            RunTest("M5PragmaticDiplomacyPhysicalConvoyAndRivalVsRival", TestM5PragmaticDiplomacyPhysicalConvoyAndRivalVsRival);
            RunTest("M5FullFrontierCampaignSaveLoadParity", TestM5FullFrontierCampaignSaveLoadParity);
            RunTest("M8InfiniteChunkStreamingZoneProgressionDeterminism", TestM8InfiniteChunkStreamingZoneProgressionDeterminism);
            RunTest("M8VictorySandboxContinueAndNoMagicCoreDefeat", TestM8VictorySandboxContinueAndNoMagicCoreDefeat);
            RunTest("M8InfiniteFrontierSaveLoadParity", TestM8InfiniteFrontierSaveLoadParity);
            RunTest("CollisionAndSquareBuildingSystem", TestCollisionAndSquareBuildingSystem);
            RunTest("SandboxMetropolisAll49AssetsParity", TestSandboxMetropolisAll49AssetsParity);
            RunTest("P0CorruptAndOomSaveHardening", TestP0CorruptAndOomSaveHardening);
            RunTest("P0V2CompressedSaveParityAndRatio", TestP0V2CompressedSaveParityAndRatio);
            RunTest("P1NumericAndCatalogValidationGuards", TestP1NumericAndCatalogValidationGuards);
            RunTest("P1EntityId12BitGenerationChurn", TestP1EntityId12BitGenerationChurn);
            RunTest("P1SpatialHashAndPipelineO1Determinism", TestP1SpatialHashAndPipelineO1Determinism);
            RunTest("P1ObstacleAwareFlowFieldAndAStar", TestP1ObstacleAwareFlowFieldAndAStar);
            RunTest("P1PhysicalLogisticsNoTeleportation", TestP1PhysicalLogisticsNoTeleportation);
            RunTest("P2SandboxModeNoPassiveDay4Victory", TestP2SandboxModeNoPassiveDay4Victory);
            RunTest("Wave1LargeSaveMinRecordBytesAndV3Crc", TestWave1LargeSaveMinRecordBytesAndV3Crc);
            RunTest("Wave1RuinCleanupBarracksRailAndTrainSafety", TestWave1RuinCleanupBarracksRailAndTrainSafety);
            RunTest("Wave3MinuteZeroExpeditionAndTierUnlocks", TestWave3MinuteZeroExpeditionAndTierUnlocks);
            RunTest("Wave3MortalityDefeatAndNoAfkVictory", TestWave3MortalityDefeatAndNoAfkVictory);
            RunTest("Wave3FleetProductionBunkerGarrisonAndColdCrank", TestWave3FleetProductionBunkerGarrisonAndColdCrank);
            RunTest("Wave3TwoWayFoW2DRailArmorAndRivalDoctrines", TestWave3TwoWayFoW2DRailArmorAndRivalDoctrines);
            RunTest("Wave5TenDayActivePlayerSoakAndWhiteoutWrap", TestWave5TenDayActivePlayerSoakAndWhiteoutWrap);
            RunTest("Wave5LegacyV1V2V3SaveMigrationAndCorruptFuzz", TestWave5LegacyV1V2V3SaveMigrationAndCorruptFuzz);
            RunTest("Wave5LocalizationAllowlistAndPlatformSafety", TestWave5LocalizationAllowlistAndPlatformSafety);
            RunTest("Wave6DHardeningRegressions", TestWave6DHardeningRegressions);
            RunTest("Wave6FHardeningRegressions", TestWave6FHardeningRegressions);
            RunTest("Wave6HHardeningRegressions", TestWave6HHardeningRegressions);
            RunTest("Wave6JHardeningRegressions", TestWave6JHardeningRegressions);
            RunTest("Wave6LHardeningRegressions", TestWave6LHardeningRegressions);
            RunTest("AdversarialSpeedAndBoundsHardening", TestAdversarialSpeedAndBoundsHardening);

        if (s_failedCount > 0)
        {
            Console.WriteLine($"TESTS_FAILED ({s_failedCount}/{s_runCount})");
            return 1;
        }
        Console.WriteLine($"ALL_TESTS_PASSED ({s_runCount}/{s_runCount})");
        return 0;
    }

    private static void RunTest(string name, Action test)
    {
        s_runCount++;
        try
        {
            test();
            Console.WriteLine("PASS " + name);
        }
        catch (Exception ex)
        {
            s_failedCount++;
            Console.WriteLine($"FAIL {name}: {ex.Message}");
        }
    }

    private static void Assert(bool condition, string message)
    {
        if (!condition)
        {
            throw new InvalidOperationException(message);
        }
    }

    private static void TestEcsGenerationalSparseSet()
    {
        EntityRegistry registry = new(16);
        ComponentPool<SimTransform2D> pool = new(16, 8);

        EntityId[] created = new EntityId[10];
        for (int i = 0; i < created.Length; i++)
        {
            created[i] = registry.Create();
            Assert(registry.IsAlive(created[i]), "Created entity must be alive.");
            pool.Add(created[i], new SimTransform2D { CurrX = i * 2f, CurrY = i * 3f });
        }

        Assert(registry.AliveCount == 10, "AliveCount must be 10.");
        Assert(pool.Count == 10, "Pool count must be 10.");

        EntityId stale0 = created[0];
        EntityId stale4 = created[4];
        EntityId stale9 = created[9];

        Assert(registry.Destroy(stale0) && pool.Remove(stale0), "Destroy/remove stale0 failed.");
        Assert(registry.Destroy(stale4) && pool.Remove(stale4), "Destroy/remove stale4 failed.");
        Assert(registry.Destroy(stale9) && pool.Remove(stale9), "Destroy/remove stale9 failed.");

        Assert(!registry.IsAlive(stale0), "stale0 must be dead.");
        Assert(!registry.IsAlive(stale4), "stale4 must be dead.");
        Assert(!registry.IsAlive(stale9), "stale9 must be dead.");
        Assert(!pool.Has(stale4), "stale4 must not remain in pool.");
        Assert(registry.AliveCount == 7, "AliveCount must be 7 after destroys.");
        Assert(pool.Count == 7, "Pool count must be 7 after swap-removes.");

        // Recycle slot and verify generation incremented.
        EntityId recycled = registry.Create();
        Assert(recycled.Index == stale9.Index, "LIFO recycle should reuse slot 9.");
        Assert(recycled.Generation == (ushort)(stale9.Generation + 1), "Recycled entity must increment generation.");
        Assert(registry.IsAlive(recycled), "Recycled entity must be alive.");
        Assert(!registry.IsAlive(stale9), "Old handle must remain dead after recycle.");
        Assert(!pool.Has(recycled), "New generation must not inherit old component.");

        pool.Add(recycled, new SimTransform2D { CurrX = 99f, CurrY = -42f });
        Assert(pool.Count == 8, "Pool count must be 8.");

        ReadOnlySpan<EntityId> denseEntities = pool.Entities;
        Span<SimTransform2D> denseData = pool.Data;
        bool foundRecycled = false;
        for (int i = 0; i < denseEntities.Length; i++)
        {
            Assert(registry.IsAlive(denseEntities[i]), "Dense pool must only contain live entities.");
            if (denseEntities[i] == recycled)
            {
                foundRecycled = denseData[i].CurrX == 99f && denseData[i].CurrY == -42f;
            }
        }
        Assert(foundRecycled, "Recycled entity data must be intact in dense array.");
    }

    private static void TestChunkDeterminismAndZones()
    {
        const ulong seed = 0xC01DC2A4UL;
        SimulationWorld worldA = new(seed);
        SimulationWorld worldB = new(seed);

        ChunkCoord[] orderA =
        [
            new ChunkCoord(0, 0),
            new ChunkCoord(1, 1),
            new ChunkCoord(3, -2),
            new ChunkCoord(6, 0),
        ];

        ChunkCoord[] orderB =
        [
            new ChunkCoord(6, 0),
            new ChunkCoord(3, -2),
            new ChunkCoord(1, 1),
            new ChunkCoord(0, 0),
        ];

        for (int i = 0; i < orderA.Length; i++)
        {
            worldA.Chunks.GetOrCreateChunk(orderA[i]);
            worldB.Chunks.GetOrCreateChunk(orderB[i]);
        }

        Assert(worldA.Chunks.GetOrCreateChunk(new ChunkCoord(0, 0)).Zone == WorldZone.Zone0Core, "(0,0) must be Zone0Core.");
        Assert(worldA.Chunks.GetOrCreateChunk(new ChunkCoord(1, 1)).Zone == WorldZone.Zone0Core, "(1,1) must be Zone0Core.");
        Assert(worldA.Chunks.GetOrCreateChunk(new ChunkCoord(3, -2)).Zone == WorldZone.Zone1IndustrialBelt, "(3,-2) must be Zone1IndustrialBelt.");
        Assert(worldA.Chunks.GetOrCreateChunk(new ChunkCoord(6, 0)).Zone == WorldZone.Zone2DeepFrontier, "(6,0) must be Zone2DeepFrontier.");

        ulong hashA = worldA.ComputeStateHash();
        ulong hashB = worldB.ComputeStateHash();
        Assert(hashA == hashB, "Chunk loading order must not alter deterministic world hash.");
    }

    private static void TestTacticalPauseAndShiftClock()
    {
        SimulationWorld world = new(0x51A7F00DUL);
        world.EnqueueCommand(SimCommand.SetSpeed(SimSpeed.Paused));
        world.EnqueueCommand(SimCommand.PlaceBuilding(32, 32, (ushort)VisualKind.BuildingBoiler, districtId: 1));
        world.StepRealTime(1.0);

        Assert(world.Clock.Tick == 0, "Tick must stay 0 during Tactical Pause.");
        Assert(world.Clock.Speed == SimSpeed.Paused, "Speed must be Paused.");
        Assert(world.Buildings.Count == 1, "Building must be placed while paused.");
        float tempAtBoiler = world.Chunks.GetTemperatureAt(32, 32, world.AmbientTempC);
        Assert(tempAtBoiler > 20f, "Thermal grid must update while paused so F1 reflects placed boiler.");

        // Switch to 2x and 4x and verify Day -> Night -> Day rollover (DayNumber == 2).
        world.EnqueueCommand(SimCommand.SetSpeed(SimSpeed.Fast2x));
        world.StepRealTime(0.5); // 0.5s * 2x = 1.0s => 10 ticks (capped at MaxTicksPerFrame=8)
        Assert(world.Clock.Tick == 8, "Expected 8 ticks after first capped Fast2x step.");
        world.StepRealTime(0.0); // Consume remaining 2 ticks from accumulator.
        Assert(world.Clock.Tick == 10, "Expected 10 total ticks after draining Fast2x accumulator.");

        world.EnqueueCommand(SimCommand.SetSpeed(SimSpeed.Ultra4x));
        world.StepRealTime(0.2); // 0.2s * 4x = 0.8s => 8 ticks
        Assert(world.Clock.Tick == 18, "Expected 18 ticks after Ultra4x step.");
        Assert(world.Clock.CurrentShift == ShiftPhase.Day, "Tick 18 must be Day shift.");

        world.StepFixedTicks(SimConstants.TicksPerShift - (int)world.Clock.Tick);
        Assert(world.Clock.Tick == SimConstants.TicksPerShift, "Expected exact shift boundary.");
        Assert(world.Clock.CurrentShift == ShiftPhase.Night, "Should roll over to Night shift.");
        Assert(world.Clock.DayNumber == 1, "Still Day 1 during first Night shift.");

        world.StepFixedTicks(SimConstants.TicksPerShift);
        Assert(world.Clock.Tick == SimConstants.TicksPerDay, "Expected exact day boundary.");
        Assert(world.Clock.CurrentShift == ShiftPhase.Day, "Should roll over back to Day shift.");
        Assert(world.Clock.DayNumber == 2, "DayNumber must advance to 2.");
    }

    private static void TestThermalHeatmapAndSnow()
    {
        SimulationWorld world = new(0xB011E400UL);
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-20f));
        world.EnqueueCommand(SimCommand.PlaceBuilding(32, 32, (ushort)VisualKind.BuildingBoiler));
        world.StepFixedTicks(50);

        float centerTemp = world.Chunks.GetTemperatureAt(32, 32, -20f);
        float farTemp = world.Chunks.GetTemperatureAt(2, 2, -20f);
        Assert(centerTemp >= 20f, "Boiler center temperature must be >= 20C.");
        Assert(farTemp <= -19.9f, "Far tile (2,2) must remain near ambient <= -19.9C.");

        WorldChunk chunk = world.Chunks.GetOrCreateChunk(new ChunkCoord(0, 0));
        SimulationWorld baseline = new(0xB011E400UL);
        WorldChunk baseChunk = baseline.Chunks.GetOrCreateChunk(new ChunkCoord(0, 0));
        Assert(chunk.Surface[0].SnowDepth > baseChunk.Surface[0].SnowDepth, "Snow must accumulate on SurfaceGrid over 50 ticks.");
    }

    private static void TestThousandEntitiesParityStress()
    {
        SimulationWorld world = new(0x1337C01DC2A4UL);
        FixedRng rng = new(0xF00DBA5E12345678UL);

        // Place 20 District Boilers across chunks (0,0), (-1,0), (0,-1), (-1,-1).
        for (int i = 0; i < 20; i++)
        {
            int bx = -50 + ((i % 5) * 30);
            int by = -50 + ((i / 5) * 36);
            world.EnqueueCommand(SimCommand.PlaceBuilding(bx, by, (ushort)VisualKind.BuildingBoiler, districtId: i % 4));
        }

        // Spawn 1,000 citizens covering all 4 classes across negative and positive chunk coordinates.
        for (int i = 0; i < 1000; i++)
        {
            float cx = -56f + (rng.NextFloat01() * 176f);
            float cy = -56f + (rng.NextFloat01() * 176f);
            byte cls = (byte)(i % 4);
            bool militia = cls == 0 && (i % 16 == 0);
            world.EnqueueCommand(SimCommand.SpawnCitizen(cx, cy, cls, districtId: i % 4, isMilitia: militia));
        }

        // Run 600 fixed ticks (60s in-game @ 10 Hz) with blizzard drop at tick 300.
        world.StepFixedTicks(300);
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-42f));
        world.EnqueueCommand(SimCommand.SetDistrictAlarm(districtId: 1, enabled: true));
        world.StepFixedTicks(300);

        world.EnsureSnapshotCurrent();
        Assert(world.Entities.AliveCount == 1020, "Expected 1020 alive entities (20 boilers + 1000 citizens).");
        Assert(world.Snapshot.RenderCount == 1020, "Expected 1020 render instances.");
        Assert(world.Chunks.ChunkCount >= 4, "Expected at least 4 active chunks.");

        ulong hash = world.ComputeStateHash();
        Console.WriteLine(string.Format(
            CultureInfo.InvariantCulture,
            "STATS entities={0} render={1} chunks={2} tick={3} ambient={4:F1}",
            world.Entities.AliveCount,
            world.Snapshot.RenderCount,
            world.Chunks.ChunkCount,
            world.Clock.Tick,
            world.AmbientTempC));
        Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "PARITY_HASH=0x{0:X16}", hash));
    }

    private static void TestM1PipelineRationingAndTankCountdown()
    {
        SimulationWorld world = new(0x11112222UL, enableM1: true);
        world.Economy.CrudeOil = 0f;

        // Place Refinery (empty crude -> 0 new production), Valve, Boiler (Critical), Foundry (Low), ReserveTank.
        EntityId refinery = world.SpawnBuilding(-10, 0, (ushort)VisualKind.BuildingRefinery);
        world.DieselReservoirs.GetRef(refinery).CurrentVolume = 0f;
        EntityId valve = world.SpawnBuilding(-5, 0, (ushort)VisualKind.BuildingValve);
        EntityId tank = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingReserveTank);
        world.DieselReservoirs.GetRef(tank).CurrentVolume = 50f;
        EntityId boiler = world.SpawnBuilding(5, 0, (ushort)VisualKind.BuildingBoiler);
        world.DieselReservoirs.GetRef(boiler).CurrentVolume = 5f;
        EntityId foundry = world.SpawnBuilding(0, 5, (ushort)VisualKind.BuildingSteelFoundry);
        world.DieselReservoirs.GetRef(foundry).CurrentVolume = 5f;

        // Close valve -> isolated district runs on ReserveTank with finite tactical countdown.
        world.EnqueueCommand(SimCommand.ToggleValveOpen((int)valve.Raw, false));
        world.StepFixedTicks(100); // 10s
        Assert(world.DieselReservoirs.GetRef(boiler).CurrentVolume > 10f, "Boiler (Critical) must stay supplied by ReserveTank.");
        float countdown = world.DieselReservoirs.GetRef(tank).CountdownSeconds;
        Assert(countdown > 0f && countdown < 200f, "ReserveTank must show finite countdown while isolated.");

        // Force tiny supply to prove Critical (Boiler) survives longer than Low (Foundry).
        world.DieselReservoirs.GetRef(tank).CurrentVolume = 0f;
        world.DieselReservoirs.GetRef(boiler).CurrentVolume = 10f;
        world.DieselReservoirs.GetRef(foundry).CurrentVolume = 2f;
        world.StepFixedTicks(80); // 8s -> Foundry (0.30/s * 8 = 2.4) starves; Boiler (0.45/s * 8 = 3.6) stays alive!
        Assert((world.Buildings.GetRef(foundry).Flags & BuildingFlags.StarvedOfFuel) != 0, "Low-priority Foundry must starve before Critical Boiler.");
        Assert((world.Buildings.GetRef(boiler).Flags & BuildingFlags.StarvedOfFuel) == 0, "Critical Boiler must remain fueled.");

        // Verify Oil Well progressive exhaustion hits >= 20% residual floor (Invariant #10).
        EntityId well = world.SpawnBuilding(-20, 0, (ushort)VisualKind.BuildingOilWell);
        EntityId worker = world.SpawnCitizen(-20f, 0f, CitizenClass.Worker);
        world.CitizenRoutines.Add(worker, new CitizenRoutineComponent { HomeEntity = boiler, WorkplaceEntity = well, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        EntityId worker2 = world.SpawnCitizen(-20f, 0f, CitizenClass.Worker);
        world.CitizenRoutines.Add(worker2, new CitizenRoutineComponent { HomeEntity = boiler, WorkplaceEntity = well, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        world.OilWells.GetRef(well).RemainingRichness = 85f;
        world.StepFixedTicks(200);
        ref readonly OilWellComponent wellComp = ref world.OilWells.GetRef(well);
        Assert(wellComp.RemainingRichness >= wellComp.InitialRichness * wellComp.ResidualFloorFraction - 0.001f, "Oil well must respect 20% residual floor.");
    }

    private static void TestM1GreenhouseInertiaAndCanteenMeals()
    {
        SimulationWorld world = new(0x33334444UL, enableM1: true);
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-25f));
        EntityId gh = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingGreenhouse);
        world.DieselReservoirs.GetRef(gh).CurrentVolume = 0f; // No boiler nearby -> cooling countdown starts.

        world.StepFixedTicks(100); // 10s (inertia starts at 180s -> must NOT be frozen yet!)
        ref readonly GreenhouseThermal gState = ref world.GreenhouseThermals.GetRef(gh);
        Assert(gState.IsFrozen == 0, "Greenhouse must stay unfrozen during thermal inertia countdown.");
        Assert(gState.InertiaSeconds < 179f && gState.InertiaSeconds > 160f, "Greenhouse inertia must count down physically.");

        // Drain inertia completely -> freezes.
        world.GreenhouseThermals.GetRef(gh).InertiaSeconds = 0.5f;
        world.StepFixedTicks(20);
        Assert(world.GreenhouseThermals.GetRef(gh).IsFrozen == 1, "Greenhouse must freeze once inertia reaches 0.");

        // Verify Canteen hot meal grants ColdResistanceTimer & restores Morale during Night shift.
        EntityId housing = world.SpawnBuilding(10, 0, (ushort)VisualKind.BuildingHousing);
        EntityId canteen = world.SpawnBuilding(12, 0, (ushort)VisualKind.BuildingCanteen);
        world.Canteens.GetRef(canteen).HotMealsBuffer = 5f;
        EntityId c = world.SpawnCitizen(12f, 0f, CitizenClass.Worker);
        world.Citizens.GetRef(c).Hunger = 50f;
        world.Citizens.GetRef(c).Morale = 60f;
        world.CitizenRoutines.Add(c, new CitizenRoutineComponent { HomeEntity = housing, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Night, Phase = RoutinePhase.AtHome });

        world.StepFixedTicks(5);
        Assert(world.Economy.TotalMealsServed >= 1, "Citizen must consume a hot meal from Canteen.");
        Assert(world.CitizenRoutines.GetRef(c).ColdResistanceTimer > 50f, "Hot meal must grant ColdResistanceTimer.");
        Assert(world.Citizens.GetRef(c).Morale > 65f, "Hot meal must raise Morale.");
    }

    private static void TestM1SnowDelayAndSnowplowRecovery()
    {
        SimulationWorld unplowed = new(0x55556666UL, enableM1: true);
        SimulationWorld plowed = new(0x55556666UL, enableM1: true);

        static EntityId SetupDistrict(SimulationWorld w, bool withPlow)
        {
            for (int x = 0; x <= 20; x++) w.SetRoadTile(x, 0, 1);
            for (int cy = -1; cy <= 0; cy++)
            {
                var ch = w.Chunks.GetOrCreateChunk(new ChunkCoord(0, cy));
                for (int i = 0; i < ch.Surface.Length; i++) ch.Surface[i].SnowDepth = 220;
            }

            EntityId home = w.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing);
            EntityId boiler = w.SpawnBuilding(20, 0, (ushort)VisualKind.BuildingBoiler);
            EntityId citizen = w.SpawnCitizen(0f, 0f, CitizenClass.Worker);
            w.CitizenRoutines.Add(citizen, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = boiler, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });

            if (withPlow)
            {
                EntityId garage = w.SpawnBuilding(0, 3, (ushort)VisualKind.BuildingSnowplowGarage);
                EntityId drv = w.SpawnCitizen(0f, 3f, CitizenClass.Driver);
                w.CitizenRoutines.Add(drv, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = garage, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
            }
            return citizen;
        }

        EntityId cSlow = SetupDistrict(unplowed, withPlow: false);
        EntityId cFast = SetupDistrict(plowed, withPlow: true);

        unplowed.StepFixedTicks(100);
        plowed.StepFixedTicks(100);

        Assert(plowed.Economy.TotalTilesPlowed > 10, "Snowplow must physically clear SurfaceGrid road tiles.");
        float xSlow = unplowed.Transforms.GetRef(cSlow).CurrX;
        float xFast = plowed.Transforms.GetRef(cFast).CurrX;
        Assert(xFast > xSlow + 1.0f, $"Cleared road must let citizen commute faster (plowed={xFast:F2} vs unplowed={xSlow:F2}).");
    }

    private static void TestM1ThreeDayCitySimulationParity()
    {
        SimulationWorld world = new(0x1337C01DC2A4UL, enableM1: true);
        world.PopulateM1StarterCity();

        // Day 1: normal operation across shift change at 18:00 (tick 2100).
        world.StepFixedTicks(SimConstants.TicksPerDay);

        // Day 2: isolate main valve for 30s (300 ticks) then reopen, and put SteelFoundry on Double Shift!
        EntityId valve = world.Valves.Entities[0];
        world.EnqueueCommand(SimCommand.ToggleValveOpen((int)valve.Raw, false));
        EntityId foundry = EntityId.None;
        for (int i = 0; i < world.Buildings.Count; i++)
        {
            if (world.Buildings.Data[i].DefId == (ushort)VisualKind.BuildingSteelFoundry)
            {
                foundry = world.Buildings.Entities[i];
                break;
            }
        }
        Assert(foundry.IsValid, "Starter city must contain a SteelFoundry.");
        world.EnqueueCommand(SimCommand.SetBuildingShiftMode((int)foundry.Raw, (byte)ShiftMode.DoubleShiftEmergency));
        world.StepFixedTicks(300);
        world.EnqueueCommand(SimCommand.ToggleValveOpen((int)valve.Raw, true));
        world.StepFixedTicks(SimConstants.TicksPerDay - 300);

        // Day 3: cold drop to -25°C tests sustained heating & snowplowing.
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-25f));
        world.StepFixedTicks(SimConstants.TicksPerDay);

        Assert(world.Clock.DayNumber == 4, "Expected start of Day 4 after 3 full in-game days.");
        Assert(world.Economy.TotalDieselProduced > 100f, "Refinery must produce substantial Diesel over 3 days.");
        Assert(world.Economy.TotalSteelProduced > 20f, "SteelFoundry must produce Steel over 3 days.");
        Assert(world.Economy.TotalTilesPlowed > 0, "Snowplow must plow road snow over 3 days.");
        Assert(world.Economy.TotalMealsServed > 0, "Canteen must serve hot meals over 3 days.");
        Assert(world.Economy.AvgMorale >= 55f, $"Starter city morale must remain healthy >= 55% over 3 days (got {world.Economy.AvgMorale:F1}%).");

        ulong hash = world.ComputeStateHash();
        Console.WriteLine(string.Format(
            CultureInfo.InvariantCulture,
            "M1_STATS day={0} diesel={1:F1}/{2:F1} steel={3:F1} meals={4} plowed={5} delays={6} morale={7:F1}",
            world.Clock.DayNumber,
            world.Economy.TotalDieselProduced,
            world.Economy.TotalDieselConsumed,
            world.Economy.Steel,
            world.Economy.TotalMealsServed,
            world.Economy.TotalTilesPlowed,
            world.Economy.TotalDelayedShiftEvents,
            world.Economy.AvgMorale));
        Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "M1_PARITY_HASH=0x{0:X16}", hash));
    }

    private static void TestM1DynamicBuildAndWorkforceAssignment()
    {
        SimulationWorld world = new(0x77778888UL, enableM1: true);
        world.PopulateM1StarterCity();

        // Overlap & minimum 6-tile building spacing rejection against Boiler tile (8, -8).
        Assert(!world.CanPlaceBuildingAt(8, -8, (ushort)VisualKind.BuildingHousing), "Must reject overlapping placement.");
        Assert(!world.CanPlaceBuildingAt(4, -8, (ushort)VisualKind.BuildingHousing), "Must reject full building within 5 tiles of Boiler.");
        Assert(world.CanPlaceBuildingAt(-8, 8, (ushort)VisualKind.BuildingSteelFoundry), "Open 8x8 square lot with enough Steel must be placeable.");

        // Insufficient Steel rejection.
        float savedSteel = world.Economy.Steel;
        world.Economy.Steel = 5f;
        Assert(!world.CanPlaceBuildingAt(-8, 8, (ushort)VisualKind.BuildingSteelFoundry), "Must reject placement when Steel is insufficient.");
        world.Economy.Steel = savedSteel;

        // Place new SteelFoundry connected to pipe network on open 8x8 lot (-8, 8); idle reserve Workers should auto-assign!
        float steelBefore = world.Economy.Steel;
        world.EnqueueCommand(SimCommand.PlaceBuilding(-8, 8, (ushort)VisualKind.BuildingSteelFoundry));
        world.StepFixedTicks(120); // 12s: auto-assign + commute + smelt!

        Assert(world.Economy.Steel < steelBefore || world.Economy.TotalSteelProduced > 0.5f, "New foundry must deduct Steel and begin smelting.");
        EntityId newFoundry = world.FindBuildingAtTile(-8, 8, 1);
        Assert(newFoundry.IsValid, "Placed SteelFoundry must exist at (-8, 8).");
        Assert(world.ShiftSchedules.GetRef(newFoundry).PresentWorkers >= 1, "Idle reserve Workers must automatically assign to newly placed SteelFoundry.");
    }

    private static void TestM2ColdCrankAndPipeGelificationRecovery()
    {
        SimulationWorld world = new(0x22223333UL, enableM2: true);
        world.Climate.AutoScheduleEnabled = 0;

        // Setup: Refinery -> Valve -> ReserveTank -> Boiler + exposed Pipe node far from Boiler.
        world.Economy.CrudeOil = 100f;
        world.Economy.AdditiveReservePool = 0f;
        EntityId refinery = world.SpawnBuilding(-15, 0, (ushort)VisualKind.BuildingRefinery);
        EntityId valve = world.SpawnBuilding(-10, 0, (ushort)VisualKind.BuildingValve);
        EntityId tank = world.SpawnBuilding(-5, 0, (ushort)VisualKind.BuildingReserveTank);
        world.DieselReservoirs.GetRef(tank).CurrentVolume = 40f;
        EntityId pipe = world.SpawnBuilding(-1, 0, (ushort)VisualKind.BuildingPipe);
        EntityId boiler = world.SpawnBuilding(4, 0, (ushort)VisualKind.BuildingBoiler);
        EntityId exposed = world.SpawnBuilding(-25, 20, (ushort)VisualKind.BuildingPipe);

        // 1. Tier 2 (-30C): unheated Common Diesel pipe experiences reduced flow (FlowReduced=1).
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-30f));
        world.StepFixedTicks(10);
        Assert(world.PipeNodes.GetRef(boiler).FlowReduced == 1, "Tier 2 (-30C) must mark FlowReduced on unheated Common Diesel.");
        Assert(world.PipeNodes.GetRef(exposed).IsGelified == 0, "Tier 2 (-30C) must NOT gelify pipes yet.");

        // 2. Tier 3 (-45C): exposed unheated Common Diesel pipe gelifies and stops flow!
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-45f));
        world.StepFixedTicks(10);
        Assert(world.PipeNodes.GetRef(exposed).IsGelified == 1, "Tier 3 (-45C) must gelify exposed unheated Common Diesel pipe.");
        Assert(world.Economy.GelifiedPipesCount >= 1, "Economy must track gelified pipe count.");

        // 3. Snowplow Cold Crank: Common Diesel vehicle stalls/gelifies in -45C; Additive vehicle keeps running!
        EntityId gCommon = world.SpawnBuilding(20, 20, (ushort)VisualKind.BuildingSnowplowGarage);
        EntityId vCommon = world.Vehicles.Entities[0];
        world.Vehicles.GetRef(vCommon).FuelType = FluidType.CommonDiesel;
        world.Vehicles.GetRef(vCommon).Fuel = 30f;
        EntityId drv1 = world.SpawnCitizen(20f, 20f, CitizenClass.Driver);
        world.CitizenRoutines.Add(drv1, new CitizenRoutineComponent { HomeEntity = boiler, WorkplaceEntity = gCommon, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        EntityId vAdd = world.SpawnSnowplow(gCommon, 25f, 25f);
        world.Vehicles.GetRef(vAdd).FuelType = FluidType.AdditiveDiesel;
        world.Vehicles.GetRef(vAdd).Fuel = 30f;
        world.StepFixedTicks(80); // 8s exposed at -45C
        Assert(world.Vehicles.GetRef(vCommon).EngineState == ColdCrankState.Gelified, "Common Diesel snowplow must gelify in Severe Blizzard.");
        Assert(world.Vehicles.GetRef(vAdd).EngineState == ColdCrankState.Running, "Additive Diesel snowplow must stay Running in Severe Blizzard.");

        // 4. Active Engineer purge recovers gelified pipe during the blizzard!
        EntityId eng = world.SpawnCitizen(-24f, 20f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(eng, new CitizenRoutineComponent { HomeEntity = boiler, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        world.StepFixedTicks(50); // Engineer walks 1 tile & purges in <= 3s!
        Assert(world.PipeNodes.GetRef(exposed).IsGelified == 0 || world.Economy.TotalEngineerPurges >= 1, "Engineer must actively purge gelified pipe under blizzard.");

        // 5. Natural slow thaw post-blizzard when temp returns to -15C (no eternal micro!).
        world.PipeNodes.GetRef(exposed).IsGelified = 1;
        world.PipeNodes.GetRef(exposed).ThawProgress = 0f;
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-15f));
        world.StepFixedTicks(120); // 12s @ 10%/s -> thawed!
        Assert(world.PipeNodes.GetRef(exposed).IsGelified == 0, "Gelified pipe must thaw naturally at -15C.");
        Assert(world.DieselReservoirs.GetRef(refinery).MaxVolume > 0f && world.Valves.Has(valve) && world.PipeNodes.Has(pipe), "Setup nodes must remain valid.");
    }

    private static void TestM2ChemicalAdditiveAndDistrictAutoPurge()
    {
        SimulationWorld world = new(0x44445555UL, enableM2: true);
        world.Economy.CrudeOil = 200f;
        world.Economy.Chemicals = 0f;
        world.Economy.AdditiveReservePool = 0f;

        EntityId boiler = world.SpawnBuilding(2, 2, (ushort)VisualKind.BuildingBoiler);
        world.DieselReservoirs.GetRef(boiler).CurrentVolume = 400f;
        world.DieselReservoirs.GetRef(boiler).ConsumptionPerSecond = 0f;
        EntityId home = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing);
        Assert(boiler.IsValid, "Boiler valid.");
        EntityId chemPlant = world.SpawnBuilding(-10, 0, (ushort)VisualKind.BuildingChemicalPlant);
        EntityId addRef = world.SpawnBuilding(-5, 0, (ushort)VisualKind.BuildingAdditiveRefinery);
        EntityId addTank = world.SpawnBuilding(-5, -4, (ushort)VisualKind.BuildingReserveTank);
        world.DieselReservoirs.GetRef(addTank).Fluid = FluidType.AdditiveDiesel;
        world.DieselReservoirs.GetRef(addTank).CurrentVolume = 20f;
        EntityId valve = world.SpawnBuilding(0, -5, (ushort)VisualKind.BuildingValve);
        world.ChemicalPlants.GetRef(chemPlant).RemainingRichness = 220f;
        world.ChemicalPlants.GetRef(chemPlant).InitialRichness = 220f;

        // Crew ChemicalPlant + AdditiveRefinery with Workers & Engineers.
        for (int i = 0; i < 2; i++)
        {
            EntityId w1 = world.SpawnCitizen(-10f, 0f, CitizenClass.Worker);
            world.CitizenRoutines.Add(w1, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = chemPlant, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
            EntityId w2 = world.SpawnCitizen(-5f, 0f, CitizenClass.Worker);
            world.CitizenRoutines.Add(w2, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = addRef, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        }
        EntityId e1 = world.SpawnCitizen(-10f, 0f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(e1, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = chemPlant, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        EntityId e2 = world.SpawnCitizen(-5f, 0f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(e2, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = addRef, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });

        // Without Radar: forecast horizon is 1 shift (12h).
        world.StepFixedTicks(60);
        Assert(world.Climate.RevealedForecastShifts == 1, "Without operational Radar, forecast horizon must be 1 shift (12h).");
        Assert(world.Economy.TotalChemicalsProduced > 1f, "ChemicalPlant must produce Chemicals.");
        Assert(world.Economy.TotalAdditiveProduced > 1f, "AdditiveRefinery must blend Chemicals into Additive Diesel.");
        Assert(world.ChemicalPlants.GetRef(chemPlant).RemainingRichness >= world.ChemicalPlants.GetRef(chemPlant).InitialRichness * 0.20f - 0.001f, "ChemicalPlant must respect 20% residual floor.");

        // Add operational Radar -> expands horizon to 4 shifts (48h) and triggers District AutoInjectAdditive!
        EntityId radar = world.SpawnBuilding(-5, 5, (ushort)VisualKind.BuildingRadar);
        world.DieselReservoirs.GetRef(radar).CurrentVolume = 20f;
        EntityId e3 = world.SpawnCitizen(-5f, 5f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(e3, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = radar, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        world.EnqueueCommand(SimCommand.SetDistrictBlizzardPolicy(0, (byte)BlizzardProtocol.AutoInjectAdditive));

        // Jump to shift 2 (+80 ticks so day engineer finishes physical commute into Radar inside 36h window!).
        world.StepFixedTicks((SimConstants.TicksPerShift * 2) - (int)world.Clock.Tick + 80);
        Assert(world.Climate.RevealedForecastShifts == 4, $"Operational Radar must reveal 4 shifts (48h), got {world.Climate.RevealedForecastShifts} (shift={world.Clock.CurrentShift}, e3Phase={world.CitizenRoutines.GetRef(e3).Phase}, e3Temp={world.Citizens.GetRef(e3).BodyTemp:F1}, e3Pos={world.Transforms.GetRef(e3).CurrX:F1},{world.Transforms.GetRef(e3).CurrY:F1}, starved={(world.Buildings.GetRef(radar).Flags & BuildingFlags.StarvedOfFuel) != 0}, eng={world.ShiftSchedules.GetRef(radar).PresentEngineers}).");
        Assert(world.Climate.BlizzardWarningActive == 1, "Radar must trigger 36h Severe Blizzard warning.");
        Assert(world.Valves.GetRef(valve).InjectedFluid == FluidType.AdditiveDiesel,
            $"AutoInjectAdditive policy must switch district Valve to Additive Diesel proactively (addStored={world.Economy.AdditiveDieselStored:F1}, addPool={world.Economy.AdditiveReservePool:F1}, crude={world.Economy.CrudeOil:F1}, chem={world.Economy.Chemicals:F1}, autoTrig={world.DistrictPolicies[0].AutoPurgeTriggered}, addProd={world.Economy.TotalAdditiveProduced:F1}).");
    }

    private static void TestM2HospitalHypothermiaAndAntiSoftlockTraining()
    {
        // Part 1: Hospital with Engineer cures SevereHypothermia citizen.
        SimulationWorld world = new(0x66667777UL, enableM2: true);
        world.Climate.AutoScheduleEnabled = 0;
        EntityId boiler = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBoiler);
        EntityId home = world.SpawnBuilding(4, 0, (ushort)VisualKind.BuildingHousing);
        EntityId hosp = world.SpawnBuilding(6, 0, (ushort)VisualKind.BuildingHospital);
        EntityId eng = world.SpawnCitizen(6f, 0f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(eng, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = hosp, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });

        EntityId patient = world.SpawnCitizen(6f, 1f, CitizenClass.Worker);
        world.Citizens.GetRef(patient).BodyTemp = 30.2f;
        world.Citizens.GetRef(patient).Health = 55f;
        world.CitizenRoutines.Add(patient, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.SeekingShelter, ColdState = ColdStage.SevereHypothermia });
        world.StepFixedTicks(150); // 15s treatment
        Assert(world.Economy.TotalHospitalCures >= 1, "Hospital with Engineer must cure SevereHypothermia citizen.");
        Assert(world.Citizens.GetRef(patient).BodyTemp >= 36.4f, "Discharged citizen must be warmed back up.");
        Assert(world.CitizenProfiles.GetRef(patient).RecoveringFromHospital == 1, "Discharged citizen must carry temporary recovery flag.");
        Assert(boiler.IsValid, "Boiler valid.");

        // Part 2: ANTI-SOFTLOCK — TechSchool with ZERO Engineers trains a Worker into an Engineer at 25% speed!
        SimulationWorld noEngWorld = new(0x88889999UL, enableM2: true);
        noEngWorld.Climate.AutoScheduleEnabled = 0;
        EntityId h2 = noEngWorld.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing);
        EntityId school = noEngWorld.SpawnBuilding(2, 0, (ushort)VisualKind.BuildingTechSchool);
        noEngWorld.DieselReservoirs.GetRef(school).CurrentVolume = 100f;
        noEngWorld.DieselReservoirs.GetRef(school).ConsumptionPerSecond = 0f;
        EntityId trainee = noEngWorld.SpawnCitizen(2f, 0f, CitizenClass.Worker);
        noEngWorld.CitizenRoutines.Add(trainee, new CitizenRoutineComponent { HomeEntity = h2, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });

        noEngWorld.StepFixedTicks(100); // 10s
        Assert(noEngWorld.TrainingCenters.GetRef(school).HasInstructor == 0, "TechSchool must detect 0 instructors.");
        float prog10s = noEngWorld.TrainingCenters.GetRef(school).Progress;
        Assert(prog10s > 4f && prog10s < 10f, $"Self-taught rate must be ~25% speed (~6.25% in 10s), got {prog10s:F2}%.");

        noEngWorld.StepFixedTicks(1650); // 165s more -> completes 160s self-taught Engineer training!
        Assert(noEngWorld.Citizens.GetRef(trainee).Class == CitizenClass.Engineer, "Worker must graduate to Engineer even with 0 instructors (anti-softlock).");
        Assert(noEngWorld.Economy.TotalTrainedSpecialists >= 1, "Trained specialist counter must increment.");
    }

    private static void TestM2RctIndividualNpcTraitsThoughtsAndRefusal()
    {
        SimulationWorld world = new(0x9999AAAAUL, enableM2: true);
        world.Climate.AutoScheduleEnabled = 0;
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-32f));

        EntityId home = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing);
        EntityId foundry = world.SpawnBuilding(30, 0, (ushort)VisualKind.BuildingSteelFoundry);
        world.ShiftSchedules.GetRef(foundry).Mode = ShiftMode.DoubleShiftEmergency;

        // Spawn two identical Workers outdoors side-by-side, differing ONLY in RCT traits!
        EntityId cSensitive = world.SpawnCitizen(20f, 20f, CitizenClass.Worker);
        EntityId cHardened = world.SpawnCitizen(20f, 20f, CitizenClass.Worker);
        world.CitizenRoutines.Add(cSensitive, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = foundry, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.CommutingToWork });
        world.CitizenRoutines.Add(cHardened, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = foundry, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.CommutingToWork });

        ref CitizenProfileComponent pSens = ref world.CitizenProfiles.GetRef(cSensitive);
        pSens.Traits = CitizenTraitFlags.ColdSensitive | CitizenTraitFlags.VocalCritic;
        pSens.ColdToleranceMult = 1.45f;
        pSens.MoraleRefusalFloor = 65f;
        pSens.FatigueRateMult = 1.3f;

        ref CitizenProfileComponent pHard = ref world.CitizenProfiles.GetRef(cHardened);
        pHard.Traits = CitizenTraitFlags.ColdHardened | CitizenTraitFlags.Stoic;
        pHard.ColdToleranceMult = 0.65f;
        pHard.MoraleRefusalFloor = 25f;
        pHard.FatigueRateMult = 0.7f;

        world.StepFixedTicks(120); // 12s cold exposure
        float tempSens = world.Citizens.GetRef(cSensitive).BodyTemp;
        float tempHard = world.Citizens.GetRef(cHardened).BodyTemp;
        Assert(tempSens < tempHard - 0.5f, $"ColdSensitive NPC must chill faster than ColdHardened (sens={tempSens:F2}, hard={tempHard:F2}).");

        // Advance to Night shift (Double Shift override!) and set identical Morale=40 -> VocalCritic refuses while Stoic obeys!
        world.StepFixedTicks(SimConstants.TicksPerShift - (int)world.Clock.Tick - 5);
        world.Citizens.GetRef(cSensitive).Morale = 40f;
        world.Citizens.GetRef(cHardened).Morale = 40f;
        world.CitizenRoutines.GetRef(cSensitive).ShiftFatigue = 10f;
        world.CitizenRoutines.GetRef(cHardened).ShiftFatigue = 10f;
        world.StepFixedTicks(15);
        Assert(world.CitizenProfiles.GetRef(cSensitive).RefusingDoubleShift == 1, "Low-morale VocalCritic must refuse Double Shift individually.");
        Assert(world.CitizenProfiles.GetRef(cHardened).RefusingDoubleShift == 0, "Stoic NPC must still accept Double Shift at same morale.");
        Assert(world.CitizenProfiles.GetRef(cSensitive).GetThoughtFromNewest(0) == CitizenThoughtKind.RefusedDoubleShift, "Refusing NPC must record RefusedDoubleShift thought in ring buffer.");
        Assert(world.Economy.ThoughtHistogram[(int)CitizenThoughtKind.RefusedDoubleShift] >= 1, "ThoughtHistogram must aggregate individual NPC thoughts.");
    }

    private static void TestM2SevereBlizzardSurvivalParity()
    {
        SimulationWorld world = new(0x1337C01DC2A4UL, enableM2: true);
        world.PopulateM2BlizzardScenario();
        world.EnqueueCommand(SimCommand.SetDistrictBlizzardPolicy(0, (byte)BlizzardProtocol.AutoInjectAdditive));

        // Simulate 4 full in-game days (16,800 ticks): Moderate -> Intense -> Severe Blizzard (-45/-48C) -> Thaw (-16C)!
        world.StepFixedTicks(SimConstants.TicksPerDay * 4);

        Assert(world.Clock.DayNumber == 5, "Expected Day 5 after 4 full days of M2 climate cycle.");
        Assert(world.Economy.TotalChemicalsProduced > 20f, "ChemicalPlant must produce Chemicals over 4 days.");
        Assert(world.Economy.TotalAdditiveProduced > 20f, "AdditiveRefinery must produce Additive Diesel over 4 days.");
        Assert(world.Economy.AvgMorale >= 45f, $"M2 city morale must survive Severe Blizzard >= 45% (got {world.Economy.AvgMorale:F1}%).");
        Assert(world.CitizenProfiles.Count == 60, "All 60 citizens must hold individual RCT profiles.");

        ulong hash = world.ComputeStateHash();
        Console.WriteLine(string.Format(
            CultureInfo.InvariantCulture,
            "M2_STATS day={0} chem={1:F1} add={2:F1} addPool={3:F1} cures={4} purges={5} trained={6} gelP={7} morale={8:F1}",
            world.Clock.DayNumber,
            world.Economy.TotalChemicalsProduced,
            world.Economy.TotalAdditiveProduced,
            world.Economy.AdditiveReservePool,
            world.Economy.TotalHospitalCures,
            world.Economy.TotalEngineerPurges,
            world.Economy.TotalTrainedSpecialists,
            world.Economy.GelifiedPipesCount,
            world.Economy.AvgMorale));
        Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "M2_PARITY_HASH=0x{0:X16}", hash));
    }

    private static void TestM0aPortableSaveRoundTripParity()
    {
        SimulationWorld continuous = new(0x5A7E10ADUL, enableM2: true);
        continuous.PopulateM2BlizzardScenario();
        continuous.StepFixedTicks(180);

        byte[] bytes = SimSaveSerializer.SaveToBytes(continuous);
        Assert(bytes.Length > 1000, $"Portable save buffer too small ({bytes.Length} bytes).");
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(bytes);

        continuous.StepFixedTicks(120);
        loaded.StepFixedTicks(120);

        ulong hCont = continuous.ComputeStateHash();
        ulong hLoad = loaded.ComputeStateHash();
        Assert(hCont == hLoad, $"Save/Load round-trip hash mismatch: cont=0x{hCont:X16} vs load=0x{hLoad:X16}");
        Console.WriteLine($"SAVE_BYTES={bytes.Length} SAVE_PARITY_HASH=0x{hLoad:X16}");
    }

    private static void TestM3IntegrityBandsRepairAndThreeRuinDestinies()
    {
        SimulationWorld world = new(0x30013001UL, enableM3: true);
        world.Climate.AutoScheduleEnabled = 0;
        world.Economy.Steel = 200f;

        EntityId b1 = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing);
        EntityId b2 = world.SpawnBuilding(10, 0, (ushort)VisualKind.BuildingHousing);
        EntityId b3 = world.SpawnBuilding(20, 0, (ushort)VisualKind.BuildingHousing);
        EntityId bRep = world.SpawnBuilding(30, 0, (ushort)VisualKind.BuildingSteelFoundry);

        // 1. Damage bands: Damaged -> Critical -> automatic repair.
        CombatAndDestructionSystem.ApplyBuildingDamage(world, bRep, 45f);
        Assert(world.Buildings.GetRef(bRep).Band == IntegrityBand.Damaged, "55% HP must be Damaged.");
        CombatAndDestructionSystem.ApplyBuildingDamage(world, bRep, 35f);
        Assert(world.Buildings.GetRef(bRep).Band == IntegrityBand.Critical, "20% HP must be Critical.");
        EntityId eng = world.SpawnCitizen(30f, 0f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(eng, new CitizenRoutineComponent { HomeEntity = b1, WorkplaceEntity = EntityId.None, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        world.StepFixedTicks(200); // 20s automatic repair
        Assert(world.Buildings.GetRef(bRep).CurrentHp > 80f, "Automatic repair must heal damaged building.");

        // 2. Collapse 3 buildings into Ruins + Blueprints, apply the 3 distinct destinies!
        CombatAndDestructionSystem.ApplyBuildingDamage(world, b1, 150f);
        CombatAndDestructionSystem.ApplyBuildingDamage(world, b2, 150f);
        CombatAndDestructionSystem.ApplyBuildingDamage(world, b3, 150f);
        Assert(world.Rubbles.Count == 3, "Expected 3 rubble+blueprint ruins.");

        world.EnqueueCommand(SimCommand.SetRuinDestiny((int)b1.Raw, (byte)RuinDestiny.Reconstruct));
        world.EnqueueCommand(SimCommand.SetRuinDestiny((int)b2.Raw, (byte)RuinDestiny.Cannibalize));
        world.EnqueueCommand(SimCommand.SetRuinDestiny((int)b3.Raw, (byte)RuinDestiny.FortifyBunker));
        world.StepFixedTicks(300); // 30s

        Assert(world.Milestones.TotalBuildingsRebuilt >= 1, "Reconstruct destiny must restore building from Blueprint.");
        Assert(world.Milestones.TotalRuinsCannibalized >= 1 && !world.Entities.IsAlive(b2), "Cannibalize destiny must salvage Steel and remove ruin.");
        Assert(world.Milestones.TotalRuinsFortified >= 1 && world.Buildings.GetRef(b3).DefId == (ushort)VisualKind.BuildingBunker, "Fortify destiny must convert ruin into Bunker.");
    }

    private static void TestM3ChemicalFireProportionalAndSmokeBlocksOptical()
    {
        SimulationWorld world = new(0x30023002UL, enableM3: true);
        world.Climate.AutoScheduleEnabled = 0;

        // 1. Empty ReserveTank (<8L) -> ZERO chemical fire (anti-exploit!).
        EntityId emptyTank = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingReserveTank);
        world.DieselReservoirs.GetRef(emptyTank).CurrentVolume = 2f;
        CombatAndDestructionSystem.ApplyBuildingDamage(world, emptyTank, 200f);
        Assert(world.ChemicalFires.Count == 0, "Empty tank (<8L) must NOT spawn chemical fire.");

        // 2. Full ReserveTank (120L) -> Chemical Fire spawns, melts snow, opaque smoke blocks optical vision, Radar pierces!
        EntityId fullTank = world.SpawnBuilding(20, 0, (ushort)VisualKind.BuildingReserveTank);
        world.DieselReservoirs.GetRef(fullTank).CurrentVolume = 120f;
        EntityId radar = world.SpawnBuilding(12, 0, (ushort)VisualKind.BuildingRadar);
        EntityId rEng = world.SpawnCitizen(12f, 0f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(rEng, new CitizenRoutineComponent { HomeEntity = radar, WorkplaceEntity = radar, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        CombatAndDestructionSystem.ApplyBuildingDamage(world, fullTank, 200f);
        Assert(world.ChemicalFires.Count == 1, "Full tank must spawn chemical fire proportional to real diesel.");
        world.StepFixedTicks(5);

        VisibilityCell smokeCell = VisibilityAndRadarSystem.GetVisibilityAt(world, 20, 0);
        Assert(smokeCell.SmokeDensity > 128, "Active chemical fire must emit dense smoke.");
        Assert(smokeCell.OpticalMask == 0, "Opaque chemical smoke must block optical vision.");
        Assert(smokeCell.RadarMask > 0, "Operational Radar must penetrate chemical smoke.");
        SurfaceCell surf = world.Chunks.GetSurfaceAt(20, 0);
        Assert(surf.SnowDepth == 0 && surf.FireIntensity > 0, "Chemical fire must melt snow and paint FireIntensity.");
    }

    private static void TestM3NomadRaidSymmetryCoverLocalAlarmAndMilitia()
    {
        SimulationWorld world = new(0x30033003UL, enableM3: true);
        world.PopulateM3FullSliceScenario();
        world.Climate.AutoScheduleEnabled = 0;
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-45f));

        // 1. Verify Chemical dilemma (AmmoFactory produces Ammo while competing for Chemicals).
        float chemBefore = world.Economy.Chemicals;
        float chemProdBefore = world.Economy.TotalChemicalsProduced;
        world.StepFixedTicks(40);
        float chemConsumed = (chemBefore + (world.Economy.TotalChemicalsProduced - chemProdBefore)) - world.Economy.Chemicals;
        Assert(world.Economy.TotalAmmoProduced > 1f, $"AmmoFactory must produce physical Ammo (got {world.Economy.TotalAmmoProduced:F2}).");
        Assert(chemConsumed > 0.3f, $"AmmoFactory + AdditiveRefinery must consume physical Chemicals (got {chemConsumed:F2}, Invariant #5).");

        // 2. Mobilize & demobilize Emergency Militia.
        world.EnqueueCommand(SimCommand.ToggleMilitia());
        world.StepFixedTicks(2);
        Assert(world.Economy.MilitiaCount == 4, "Militia must mobilize 4 Workers.");
        world.EnqueueCommand(SimCommand.ToggleMilitia());
        world.StepFixedTicks(2);
        Assert(world.Economy.MilitiaCount == 0, "Second toggle must demobilize Militia back to civilian pool.");

        // 3. Nomad Raid symmetry: Common Diesel raiders gelify in -45C while Additive leader stays mobile!
        EntityId addRaider = world.SpawnNomadRaider(-85f, -6f, FluidType.AdditiveDiesel);
        EntityId comRaider = world.SpawnNomadRaider(-85f, -2f, FluidType.CommonDiesel);
        world.StepFixedTicks(80); // 8s at -45C
        Assert(world.Vehicles.GetRef(comRaider).EngineState == ColdCrankState.Gelified, "Common Diesel Nomad Raider must gelify at -45C (Invariant #9!).");
        Assert(world.Vehicles.GetRef(addRaider).EngineState == ColdCrankState.Running, "Additive Nomad Raider must keep moving at -45C.");
        Assert(world.Transforms.GetRef(addRaider).CurrX > world.Transforms.GetRef(comRaider).CurrX + 4f, "Additive raider must advance further than gelified Common raider.");

        // 4. Local Alarm triggers automatically when building takes damage.
        EntityId housing = world.FindBuildingAtTile(16, 8, 2);
        CombatAndDestructionSystem.ApplyBuildingDamage(world, housing, 20f);
        Assert(world.DistrictPolicies[0].SecurityState == DistrictSecurityState.LocalAlarm, "Attacked district must activate Local Alarm automatically.");
    }

    private static void TestM3BoxSelectMilitaryVsAltCivilAndControlGroups()
    {
        SimulationWorld world = new(0x30043004UL, enableM3: true);
        world.PopulateM3FullSliceScenario();

        // Military box select grabs Half-Track & Soldiers/Bunkers, excludes civil RubbleTractor & workers!
        int milCount = world.BoxSelectUnits(-34f, -18f, -16f, 2f, civilMode: false);
        Assert(milCount >= 2, $"Military box select must pick friendly combat units/bunkers (got {milCount}).");

        // Control Group 1 save & recall!
        world.SaveControlGroup(1);
        world.BoxSelectUnits(50f, 50f, 60f, 60f, civilMode: false); // clear selection
        int recalled = world.RecallControlGroup(1);
        Assert(recalled == milCount, $"Control Group 1 recall must restore {milCount} units (got {recalled}).");

        // Alt+ civil box select picks RubbleTractor on Grand N-S Boulevard near (-1.8, 4.5) without selecting military!
        int civCount = world.BoxSelectUnits(-10f, 0f, 1f, 8f, civilMode: true);
        Assert(civCount >= 1, $"Alt+ civil box select must pick RubbleTractor (got {civCount}).");

        // Military move order advances Half-Track toward target.
        world.RecallControlGroup(1);
        world.EnqueueCommand(SimCommand.OrderUnitMoveAttack(-10f, -3f));
        world.StepFixedTicks(20);
        Assert(world.CombatUnits.Count > 0, "Combat units remain alive after move order.");
    }

    private static void TestM3ThirtyMinuteContinuousAllInvariantsParity()
    {
        SimulationWorld world = new(0x1337C01DC2A4UL, enableM3: true);
        world.PopulateM3FullSliceScenario();
        world.EnqueueCommand(SimCommand.SetDistrictBlizzardPolicy(0, (byte)BlizzardProtocol.AutoInjectAdditive));

        // 30 real minutes at 1x speed = 1,800s * 10 Hz = 18,000 fixed ticks (> 4.2 full in-game days!).
        // Exercises M0-M3 together: 4 thermal tiers, 1st Nomad Raid in Severe Blizzard, Radar, Hospital,
        // Additive vs Ammo dilemma, Blueprints, RCT citizens, and zero softlock.
        world.StepFixedTicks(18000);

        Assert(world.Clock.Tick == 18000, "Must execute exactly 18,000 ticks (30 min @ 1x).");
        Assert(world.Entities.AliveCount > 0 && world.Citizens.Count >= 60, "Population must survive full 30-min session.");
        Assert(world.Economy.TotalChemicalsProduced > 50f, "Chemicals must run across 30-min session.");
        Assert(world.Economy.TotalAdditiveProduced > 50f, "Additive Diesel must run across 30-min session.");
        Assert(world.Economy.TotalAmmoProduced > 10f, "AmmoFactory must produce Ammo across 30-min session.");
        Assert(world.Milestones.FirstRaidSpawned == 1, "1st Nomad Raid must trigger during 1st Severe Blizzard.");
        Assert(world.Milestones.SurvivedFirstBlizzard == 1, "SurvivedFirstBlizzard milestone must trigger.");
        Assert(world.Economy.AvgMorale >= 75f, $"M3 30-min city morale must remain healthy >= 75% (got {world.Economy.AvgMorale:F1}%).");

        // Confirm portable save/load round-trip ALSO holds on the full M3 world!
        byte[] saveBytes = SimSaveSerializer.SaveToBytes(world);
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(saveBytes);
        Assert(loaded.ComputeStateHash() == world.ComputeStateHash(), "Full M3 portable save hash must match immediately after load.");

        ulong hash = world.ComputeStateHash();
        Console.WriteLine(string.Format(
            CultureInfo.InvariantCulture,
            "M3_STATS ticks={0} day={1} ammo={2:F1} add={3:F1} chem={4:F1} raidsKilled={5} repelled={6} fires={7} ruins={8} morale={9:F1} saveKB={10}",
            world.Clock.Tick,
            world.Clock.DayNumber,
            world.Economy.TotalAmmoProduced,
            world.Economy.TotalAdditiveProduced,
            world.Economy.TotalChemicalsProduced,
            world.Milestones.TotalRaidersDestroyed,
            world.Milestones.RepelledFirstNomadRaid,
            world.Milestones.TotalChemicalFires,
            world.Milestones.TotalBuildingsDestroyed,
            world.Economy.AvgMorale,
            saveBytes.Length / 1024));
        Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "M3_PARITY_HASH=0x{0:X16}", hash));
    }

    private static void TestM5ArmoredTrainAndRailSabotageSymmetry()
    {
        SimulationWorld world = new(0x50015001UL, enableM5: true);
        world.LayRailLine(-10, 10, -24, factionId: 0);
        EntityId train = world.SpawnArmoredTrain(-6, -24, -10, 10, factionId: 0, FluidType.AdditiveDiesel);
        world.StepFixedTicks(20); // 2s eastward
        Assert(world.Transforms.GetRef(train).CurrX > -5f, "Player Armored Train must move along intact rail.");
        Assert(world.M5Milestones.ArmoredTrainOperational == 1, "ArmoredTrainOperational milestone must trigger.");

        // Rival Consortium train halted symmetrically by sabotaging a rail tile ahead!
        world.LayRailLine(-10, 10, -34, factionId: 3);
        EntityId rTrain = world.SpawnArmoredTrain(-4, -34, -10, 10, factionId: 3, FluidType.AdditiveDiesel, isIncendiary: true);
        EntityId railTile = world.FindBuildingAtTile(0, -34, 0);
        Assert(railTile.IsValid, "Rail tile at (0,-34) must exist.");
        CombatAndDestructionSystem.CollapseBuildingIntoRuin(world, railTile);
        world.StepFixedTicks(40);
        Assert(world.ArmoredTrains.GetRef(rTrain).HaltedByBrokenRail == 1, "Consortium train must halt when rail tile collapses into Rubble/Ruined.");
        Assert(world.M5Milestones.RailSabotageHaltedTrain == 1, "RailSabotageHaltedTrain milestone must fire.");
        Assert(world.Transforms.GetRef(rTrain).CurrX < 0.2f, "Halted train must not cross broken rail tile.");

        // Common-diesel armored train also obeys Cold Crank in Severe Blizzard (-45C)!
        world.Climate.AutoScheduleEnabled = 0;
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-45f));
        world.LayRailLine(-10, 10, -40, factionId: 3);
        EntityId cTrain = world.SpawnArmoredTrain(-6, -40, -10, 10, factionId: 3, FluidType.CommonDiesel);
        world.StepFixedTicks(60);
        Assert(world.Vehicles.GetRef(cTrain).EngineState == ColdCrankState.Gelified, "Common-diesel Armored Train must gelify in Severe Blizzard.");
    }

    private static void TestM5ArtilleryBlindRadarBlipDispersionAndAmmo()
    {
        SimulationWorld world = new(0x50025002UL, enableM5: true);
        world.Climate.AutoScheduleEnabled = 0;
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-55f)); // Whiteout: optical vision collapsed to 3 tiles!
        EntityId radar = world.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingRadar, districtId: 0);
        world.DieselReservoirs.GetRef(radar).CurrentVolume = 40f;
        world.ShiftSchedules.GetRef(radar).PresentEngineers = 1;
        EntityId home = world.SpawnBuilding(0, 4, (ushort)VisualKind.BuildingHousing, districtId: 0);
        EntityId eng = world.SpawnCitizen(0f, 0f, CitizenClass.Engineer);
        world.CitizenRoutines.Add(eng, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = radar, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        EntityId art = world.SpawnArtillery(-2f, 0f, factionId: 0, fireOnRadarBlip: true);
        EntityId enemy = world.SpawnNomadRaider(18f, 0f, FluidType.AdditiveDiesel);
        float ammoBefore = world.CombatUnits.GetRef(art).Ammo;

        // Advance so Radar stamps RadarMask while enemy is far beyond optical vision (3 tiles).
        world.StepFixedTicks(20);
        VisibilityCell vc = VisibilityAndRadarSystem.GetVisibilityAt(world, 18, 0);
        Assert(vc.RadarMask > 0 && vc.OpticalMask == 0, $"Target must be Radar-only blip (radar={vc.RadarMask} opt={vc.OpticalMask}).");
        Assert(world.Artilleries.GetRef(art).TotalBlindBlipSalvos >= 1, "Artillery must blind-fire onto Radar blip.");
        Assert(world.CombatUnits.GetRef(art).Ammo <= ammoBefore - 2.9f, "Artillery salvo must consume physical Ammo (3/salvo).");
        Assert(world.M5Milestones.ArtilleryRadarSalvoFired == 1, "ArtilleryRadarSalvoFired milestone must trigger.");
        _ = enemy;
    }

    private static void TestM5AllThreeRivalsAndOutpostInterdictionCapture()
    {
        SimulationWorld world = new(0x50035003UL, enableM5: true);
        world.PopulateM5FrontierWarScenario();

        // Confirm all 3 rivals exist on map simultaneously.
        bool hasNomad = false, hasTrench = false, hasConsortium = false;
        for (int i = 0; i < world.CombatUnits.Count; i++)
        {
            byte f = world.CombatUnits.Data[i].FactionId;
            if (f == 1) hasNomad = true;
            if (f == 2) hasTrench = true;
            if (f == 3) hasConsortium = true;
        }
        Assert(hasNomad && hasTrench && hasConsortium, "All 3 rival archetypes must exist in M5 scenario.");

        // Interdict Trench Outpost by destroying its supply Oil Well, neutralizing its defending bunker, draining its reservoir & advancing friendly armor!
        EntityId outpost = world.FactionDiplomacy[2].OutpostEntity;
        Assert(outpost.IsValid && world.Buildings.GetRef(outpost).FactionId == 2, "Trench Outpost must start owned by faction 2.");
        EntityId trenchWell = world.FindBuildingAtTile(44, -18, 2);
        if (trenchWell.IsValid) CombatAndDestructionSystem.CollapseBuildingIntoRuin(world, trenchWell);
        EntityId trenchBunker = world.FindBuildingAtTile(34, -18, 2);
        if (trenchBunker.IsValid) CombatAndDestructionSystem.CollapseBuildingIntoRuin(world, trenchBunker);
        world.SpawnHalfTrack(34f, -24f, factionId: 0);
        int popBefore = world.Citizens.Count;
        world.DieselReservoirs.GetRef(outpost).CurrentVolume = 0.5f;
        world.StepFixedTicks(5);
        Assert(world.Buildings.GetRef(outpost).FactionId == 0, "Starved Trench Outpost must be captured intact (FactionId -> 0).");
        Assert(world.FactionDiplomacy[2].Status == DiplomacyStatus.Subjugated, "Trench State must become Subjugated.");
        Assert(world.Citizens.Count == popBefore + 4, "Capturing rival outpost must absorb +4 refugee Workers.");
        Assert(world.M5Milestones.RivalOutpostCapturedIntact == 1, "RivalOutpostCapturedIntact milestone must fire.");
    }

    private static void TestM5PragmaticDiplomacyPhysicalConvoyAndRivalVsRival()
    {
        SimulationWorld world = new(0x50045004UL, enableM5: true);
        world.PopulateM5FrontierWarScenario();
        world.Economy.Steel = 120f;
        world.Economy.Chemicals = 50f;
        world.Economy.CommonDieselStored = 60f;

        // Dispatch physical Consortium Trade convoy (30 Steel -> +25 Chem, +20 Oil on arrival).
        float chemBefore = world.Economy.Chemicals;
        float oilBefore = world.Economy.CrudeOil;
        world.EnqueueCommand(SimCommand.DiplomacyAction(3, 3));
        world.StepFixedTicks(2);
        Assert(world.DiplomaticConvoys.Count == 1, "Diplomacy must spawn a physical convoy (Invariant #3).");
        Assert(world.FactionDiplomacy[3].Status == DiplomacyStatus.Hostile, "Trade deal must NOT activate until convoy physically arrives.");
        world.StepFixedTicks(100);
        Assert(world.FactionDiplomacy[3].Status == DiplomacyStatus.Trade, "Consortium must switch to Trade upon physical convoy delivery.");
        Assert(world.Economy.Chemicals > chemBefore && world.Economy.CrudeOil > oilBefore, "Consortium trade convoy must deliver physical Chemicals + CrudeOil.");
        Assert(world.M5Milestones.DiplomacyDealDelivered == 1, "DiplomacyDealDelivered milestone must fire.");

        // Living world: Rival x Rival skirmish (Nomads vs Trench tank directly adjacent!).
        world.SpawnNomadRaider(60f, 60f, FluidType.AdditiveDiesel);
        world.SpawnMediumTank(64f, 60f, factionId: 2);
        world.StepFixedTicks(30);
        Assert(world.M5Milestones.RivalVsRivalSkirmishObserved == 1, "Nomads and Trench State must skirmish autonomously (living world).");
    }

    private static void TestM5FullFrontierCampaignSaveLoadParity()
    {
        SimulationWorld world = new(0x1337C01DC2A4UL, enableM5: true);
        world.PopulateM5FrontierWarScenario();
        world.EnqueueCommand(SimCommand.SetDistrictBlizzardPolicy(0, (byte)BlizzardProtocol.AutoInjectAdditive));
        world.EnqueueCommand(SimCommand.DiplomacyAction(1, 1)); // Nomad Tribute convoy
        world.StepFixedTicks(1200); // 2 real min @ 1x

        byte[] saveBytes = SimSaveSerializer.SaveToBytes(world);
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(saveBytes);
        Assert(loaded.IsM5Enabled, "Loaded M5 save must restore IsM5Enabled=true.");
        Assert(loaded.ComputeStateHash() == world.ComputeStateHash(), "M5 save/load hash must match bit-identically.");

        // Continue both worlds for 120 ticks and assert deterministic equality!
        world.StepFixedTicks(120);
        loaded.StepFixedTicks(120);
        Assert(loaded.ComputeStateHash() == world.ComputeStateHash(), "M5 post-load 120-tick continuation must stay deterministic.");

        Console.WriteLine(string.Format(
            CultureInfo.InvariantCulture,
            "M5_STATS ticks={0} trainOp={1} salvos={2} deals={3} refugees={4} rvR={5} saveKB={6}",
            world.Clock.Tick,
            world.M5Milestones.ArmoredTrainOperational,
            world.M5Milestones.TotalArtillerySalvos,
            world.M5Milestones.TotalDiplomaticDeals,
            world.M5Milestones.TotalRefugeesAbsorbed,
            world.M5Milestones.RivalVsRivalSkirmishObserved,
            saveBytes.Length / 1024));
        Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "M5_PARITY_HASH=0x{0:X16}", world.ComputeStateHash()));
    }

    private static void TestM8InfiniteChunkStreamingZoneProgressionDeterminism()
    {
        SimulationWorld w1 = new(0x80018001UL, enableM8: true);
        SimulationWorld w2 = new(0x80018001UL, enableM8: true);
        w1.PopulateM8InfiniteFrontierScenario();
        w2.PopulateM8InfiniteFrontierScenario();

        // Stream into Zone 1 Industrial Belt & Zone 2+ Deep Frontier deterministically!
        int z1 = InfiniteFrontierSystem.StreamFrontierAround(w1, 160, 0);
        int z2 = InfiniteFrontierSystem.StreamFrontierAround(w1, 340, -340);
        Assert(z1 >= 3 && z2 >= 3, $"Expected streamed frontier chunks z1={z1} z2={z2}.");
        Assert(w1.StreamedFrontierChunks >= 6, "StreamedFrontierChunks must advance across Zones 1 and 2+.");
        Assert(InfiniteFrontierSystem.StreamFrontierAround(w1, 340, -340) == 0, "Re-visiting streamed chunks must be idempotent.");

        InfiniteFrontierSystem.StreamFrontierAround(w2, 160, 0);
        InfiniteFrontierSystem.StreamFrontierAround(w2, 340, -340);
        Assert(w1.ComputeStateHash() == w2.ComputeStateHash(), "Infinite chunk streaming must be deterministic across worlds with identical seed.");
    }

    private static void TestM8VictorySandboxContinueAndNoMagicCoreDefeat()
    {
        SimulationWorld world = new(0x80028002UL, enableM8: true);
        world.PopulateM8InfiniteFrontierScenario();

        // Losing Expedition Core alone must NOT trigger defeat while citizens live (docs/09 §1.4)!
        EntityId core = world.FindBuildingAtTile(0, 0, 2);
        if (core.IsValid) CombatAndDestructionSystem.CollapseBuildingIntoRuin(world, core);
        InfiniteFrontierSystem.EvaluateMatchOutcome(world);
        Assert(world.MatchOutcome == InfiniteFrontierSystem.OutcomeOngoing, "Losing Expedition Core must NOT cause defeat while population lives.");

        // Victory triggers cleanly when Blizzard survived + Outpost captured (or 2 deals + Train operational).
        world.Milestones.SurvivedFirstBlizzard = 1;
        world.M5Milestones.RivalOutpostCapturedIntact = 1;
        InfiniteFrontierSystem.EvaluateMatchOutcome(world);
        Assert(world.MatchOutcome == InfiniteFrontierSystem.OutcomeVictory, "Expected sandbox Victory once strategic milestones complete.");

        // Accepting Endless mode clears outcome back to Ongoing cleanly!
        world.MatchOutcome = InfiniteFrontierSystem.OutcomeOngoing;
        world.EndlessContinueAccepted = 1;
        InfiniteFrontierSystem.EvaluateMatchOutcome(world);
        Assert(world.MatchOutcome == InfiniteFrontierSystem.OutcomeOngoing, "EndlessContinueAccepted must allow infinite expansion.");
    }

    private static void TestM8InfiniteFrontierSaveLoadParity()
    {
        SimulationWorld world = new(0x1337C01DC2A4UL, enableM8: true);
        world.PopulateM8InfiniteFrontierScenario();
        InfiniteFrontierSystem.StreamFrontierAround(world, 340, -340);

        // Verify starter-city spacing invariant before combat collapses adjacent linear rail tiles into ruins.
        ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
        for (int i = 0; i < bEnts.Length; i++)
        {
            ushort da = world.Buildings.GetRef(bEnts[i]).DefId;
            if (da is (ushort)VisualKind.BuildingPipe or (ushort)VisualKind.BuildingHeatedPipe or (ushort)VisualKind.BuildingValve or (ushort)VisualKind.BuildingRailTrack) continue;
            ref readonly SimTransform2D ta = ref world.Transforms.GetRef(bEnts[i]);
            for (int j = i + 1; j < bEnts.Length; j++)
            {
                ushort db = world.Buildings.GetRef(bEnts[j]).DefId;
                if (db is (ushort)VisualKind.BuildingPipe or (ushort)VisualKind.BuildingHeatedPipe or (ushort)VisualKind.BuildingValve or (ushort)VisualKind.BuildingRailTrack) continue;
                ref readonly SimTransform2D tb = ref world.Transforms.GetRef(bEnts[j]);
                int cheb = Math.Max(Math.Abs((int)ta.CurrX - (int)tb.CurrX), Math.Abs((int)ta.CurrY - (int)tb.CurrY));
                Assert(cheb >= 5, $"Buildings {bEnts[i].Raw} (def {da}) at ({ta.CurrX},{ta.CurrY}) and {bEnts[j].Raw} (def {db}) at ({tb.CurrX},{tb.CurrY}) violate 5-tile spacing (cheb={cheb}).");
            }
        }

        world.StepFixedTicks(120);

        byte[] saveBytes = SimSaveSerializer.SaveToBytes(world);
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(saveBytes);
        Assert(loaded.IsM8Enabled, "Loaded M8 save must restore IsM8Enabled=true.");
        Assert(loaded.StreamedFrontierChunks == world.StreamedFrontierChunks, "StreamedFrontierChunks must persist across save/load.");
        Assert(loaded.ComputeStateHash() == world.ComputeStateHash(), "M8 save/load hash must match bit-identically.");

        world.StepFixedTicks(60);
        loaded.StepFixedTicks(60);
        Assert(loaded.ComputeStateHash() == world.ComputeStateHash(), "M8 post-load continuation must stay deterministic.");

        Console.WriteLine(string.Format(
            CultureInfo.InvariantCulture,
            "M8_STATS chunks={0} streamed={1} outcome={2} saveKB={3}",
            world.Chunks.ChunkCount,
            world.StreamedFrontierChunks,
            world.MatchOutcome,
            saveBytes.Length / 1024));
        Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "M8_PARITY_HASH=0x{0:X16}", world.ComputeStateHash()));
    }

    private static void TestCollisionAndSquareBuildingSystem()
    {
        SimulationWorld world = new(0x2026C011UL, enableM5: true);
        world.PopulateM5FrontierWarScenario();
        world.Economy.Steel = 500f;

        // 1. Road tile rejection (Grand Boulevards y=-5..-3 and x=-1..1)
        Assert(!world.CanPlaceBuildingAt(0, -4, (ushort)VisualKind.BuildingHousing), "Must reject full building on Grand Boulevard intersection.");
        Assert(!world.CanPlaceBuildingAt(-1, 8, (ushort)VisualKind.BuildingHousing), "Must reject full building encroaching on N-S Grand Boulevard.");

        // 2. Building AABB overlap rejection
        Assert(!world.CanPlaceBuildingAt(8, -8, (ushort)VisualKind.BuildingHousing), "Must reject overlapping Boiler footprint.");
        Assert(!world.CanPlaceBuildingAt(4, -8, (ushort)VisualKind.BuildingHousing), "Must reject building within minimum clearance of Boiler.");

        // 3. Vehicle footprint overlap rejection (move Snowplow onto genuinely open lot (24, 16), verify rejection, then restore)
        EntityId plow = world.Vehicles.Entities[0];
        ref SimTransform2D pt = ref world.Transforms.GetRef(plow);
        pt.CurrX = 24.5f;
        pt.CurrY = 16.5f;
        pt.PrevX = pt.CurrX;
        pt.PrevY = pt.CurrY;
        Assert(!world.CanPlaceBuildingAt(24, 16, (ushort)VisualKind.BuildingHousing), "Must reject placing building directly on top of active vehicle.");
        pt.CurrX = 0.5f;
        pt.CurrY = -3.5f;
        pt.PrevX = pt.CurrX;
        pt.PrevY = pt.CurrY;

        // 4. Open 8x8 square lots allowed
        Assert(world.CanPlaceBuildingAt(24, 16, (ushort)VisualKind.BuildingHousing), "Open 8x8 square lot (24, 16) must be placeable.");
        Assert(world.CanPlaceBuildingAt(0, 24, (ushort)VisualKind.BuildingHousing), "Open 8x8 square lot (0, 24) must be placeable.");

        // 5. Vehicle-vs-Building push-out resolution (shove tank straight inside Boiler (8,-8) AABB!)
        EntityId tank = world.SpawnMediumTank(8.5f, -7.5f, factionId: 0);
        SpatialCollisionSystem.ResolveAll(world);
        ref readonly SimTransform2D tt = ref world.Transforms.GetRef(tank);
        SpatialCollisionSystem.GetBuildingHalfExtents((ushort)VisualKind.BuildingBoiler, out float bhw, out float bhd);
        float vr = SpatialCollisionSystem.GetVehicleRadius(world, tank);
        Assert(!SpatialCollisionSystem.CircleIntersectsAabb(tt.CurrX, tt.CurrY, vr, 8.5f, -7.5f, bhw, bhd),
            $"Vehicle-vs-Building collision must push tank cleanly outside Boiler AABB (tank=({tt.CurrX:F3},{tt.CurrY:F3}) r={vr:F3}).");

        // 6. Vehicle-vs-Vehicle separation
        EntityId tank2 = world.SpawnMediumTank(28.0f, 20.0f, factionId: 0);
        EntityId tank3 = world.SpawnMediumTank(28.2f, 20.0f, factionId: 0);
        SpatialCollisionSystem.ResolveAll(world);
        ref readonly SimTransform2D t2 = ref world.Transforms.GetRef(tank2);
        ref readonly SimTransform2D t3 = ref world.Transforms.GetRef(tank3);
        float vDist = MathF.Sqrt(((t3.CurrX - t2.CurrX) * (t3.CurrX - t2.CurrX)) + ((t3.CurrY - t2.CurrY) * (t3.CurrY - t2.CurrY)));
        float minPair = SpatialCollisionSystem.GetVehicleRadius(world, tank2) + SpatialCollisionSystem.GetVehicleRadius(world, tank3);
        Assert(vDist >= minPair - 0.02f, $"Vehicle-vs-Vehicle separation failed: dist={vDist:F3} < min={minPair:F3}");

        // 7. Outdoor citizen-vs-building & citizen-vs-vehicle separation
        EntityId cit = world.SpawnCitizen(8.5f, -7.5f, CitizenClass.Worker);
        SpatialCollisionSystem.ResolveAll(world);
        ref readonly SimTransform2D ct = ref world.Transforms.GetRef(cit);
        Assert(!SpatialCollisionSystem.CircleIntersectsAabb(ct.CurrX, ct.CurrY, SpatialCollisionSystem.CitizenRadius, 8.5f, -7.5f, bhw, bhd),
            $"Outdoor citizen must be pushed cleanly outside solid Boiler AABB (cit=({ct.CurrX:F3},{ct.CurrY:F3}) tank=({tt.CurrX:F3},{tt.CurrY:F3})).");
    }

    private static void TestSandboxMetropolisAll49AssetsParity()
    {
        const ulong seed = 0xC01DC2A45A4DB07UL;
        SimulationWorld a = new(seed, enableM8: true);
        a.PopulateSandboxMetropolisScenario();

        // 1. Verify all 28 building VisualKind IDs exist live.
        VisualKind[] requiredBuildings =
        [
            VisualKind.BuildingBoiler, VisualKind.BuildingExpeditionCore, VisualKind.BuildingOilWell, VisualKind.BuildingRefinery,
            VisualKind.BuildingPipe, VisualKind.BuildingHeatedPipe, VisualKind.BuildingValve, VisualKind.BuildingReserveTank,
            VisualKind.BuildingHousing, VisualKind.BuildingGreenhouse, VisualKind.BuildingCanteen, VisualKind.BuildingSteelFoundry,
            VisualKind.BuildingSnowplowGarage, VisualKind.BuildingChemicalPlant, VisualKind.BuildingAdditiveRefinery, VisualKind.BuildingHospital,
            VisualKind.BuildingRadar, VisualKind.BuildingTechSchool, VisualKind.BuildingDrivingCenter, VisualKind.BuildingTrainStation,
            VisualKind.BuildingRailTrack, VisualKind.BuildingRuined, VisualKind.BuildingBunker, VisualKind.BuildingBarracks,
            VisualKind.BuildingMilitiaArmory, VisualKind.BuildingAmmoFactory, VisualKind.BuildingDualFactory, VisualKind.BuildingRivalOutpost,
        ];
        bool[] seenBld = new bool[256];
        for (int i = 0; i < a.Buildings.Count; i++)
        {
            seenBld[a.Buildings.Data[i].DefId] = true;
        }
        foreach (VisualKind bk in requiredBuildings)
        {
            Assert(seenBld[(int)bk], $"Sandbox Metropolis missing building VisualKind {bk}.");
        }

        // 2. Verify all 9 vehicle/train types exist live (Snowplow, HalfTrack, RubbleTractor, NomadRaider, MediumTank, TrenchTank, Artillery, ArmoredTrain, ConsortiumTrain).
        bool hasPlow = false, hasHalf = false, hasTractor = false, hasRaider = false;
        bool hasMedTank = false, hasTrenchTank = false, hasArtillery = false, hasArmTrain = false, hasConsTrain = false;
        ReadOnlySpan<EntityId> vEnts = a.Vehicles.Entities;
        for (int i = 0; i < vEnts.Length; i++)
        {
            EntityId vid = vEnts[i];
            if (a.M5UnitKinds.Has(vid))
            {
                switch (a.M5UnitKinds.GetRef(vid).Kind)
                {
                    case VisualKind.VehicleMediumTank: hasMedTank = true; break;
                    case VisualKind.VehicleTrenchTank: hasTrenchTank = true; break;
                    case VisualKind.VehicleArtillery: hasArtillery = true; break;
                    case VisualKind.VehicleArmoredTrain: hasArmTrain = true; break;
                    case VisualKind.VehicleConsortiumTrain: hasConsTrain = true; break;
                }
            }
            else if (a.CombatUnits.Has(vid))
            {
                ref readonly CombatUnitComponent cu = ref a.CombatUnits.GetRef(vid);
                if (cu.FactionId == 1) hasRaider = true;
                else if (cu.IsMilitarySelectable != 0) hasHalf = true;
                else hasTractor = true;
            }
            else hasPlow = true;
        }
        Assert(hasPlow && hasHalf && hasTractor && hasRaider && hasMedTank && hasTrenchTank && hasArtillery && hasArmTrain && hasConsTrain,
            $"Sandbox Metropolis missing vehicle/train archetype (plow={hasPlow} half={hasHalf} trac={hasTractor} raid={hasRaider} med={hasMedTank} tr={hasTrenchTank} art={hasArtillery} armT={hasArmTrain} consT={hasConsTrain}).");

        // 3. Verify all 5 citizen roles (Worker, Engineer, Driver, Soldier, pre-mobilized Militia) & active ChemicalFire.
        bool hasWorker = false, hasEng = false, hasDriver = false, hasSoldier = false, hasMilitia = false;
        for (int i = 0; i < a.Citizens.Count; i++)
        {
            ref readonly CitizenComponent c = ref a.Citizens.Data[i];
            if (c.IsMilitia != 0) hasMilitia = true;
            else if (c.Class == CitizenClass.Worker) hasWorker = true;
            else if (c.Class == CitizenClass.Engineer) hasEng = true;
            else if (c.Class == CitizenClass.Driver) hasDriver = true;
            else if (c.Class == CitizenClass.Soldier) hasSoldier = true;
        }
        Assert(hasWorker && hasEng && hasDriver && hasSoldier && hasMilitia,
            $"Sandbox Metropolis missing citizen role (W={hasWorker} E={hasEng} D={hasDriver} S={hasSoldier} M={hasMilitia}).");
        Assert(a.ChemicalFires.Count >= 1, "Sandbox Metropolis must have at least 1 active chemical fire.");
        Assert(a.Citizens.Count >= 180, $"Expected >=180 citizens in peak metropolis, got {a.Citizens.Count}.");
        Assert(a.OilWells.Count >= 6, $"Expected >=6 oil wells, got {a.OilWells.Count}.");
        Assert(a.ChemicalPlants.Count >= 3, $"Expected >=3 chemical plants, got {a.ChemicalPlants.Count}.");
        Assert(a.Housings.Count >= 10, $"Expected >=10 housing/core blocks, got {a.Housings.Count}.");

        // 4. Deterministic 120-tick parity + portable save/load round-trip parity.
        for (int t = 0; t < 120; t++) a.StepFixedTick();
        ulong hashA = a.ComputeStateHash();

        SimulationWorld b = new(seed, enableM8: true);
        b.PopulateSandboxMetropolisScenario();
        for (int t = 0; t < 120; t++) b.StepFixedTick();
        ulong hashB = b.ComputeStateHash();
        Assert(hashA == hashB, $"Sandbox Metropolis determinism mismatch: {hashA:X16} != {hashB:X16}.");

        byte[] save = SimSaveSerializer.SaveToBytes(a);
        SimulationWorld cLoaded = SimSaveSerializer.LoadFromBytes(save);
        Assert(cLoaded.ComputeStateHash() == hashA, "Sandbox Metropolis save/load hash mismatch.");

        // 5. Real-engine 3-day sustainability proof (12,600 ticks = 3 full 24h days).
        for (int t = 120; t < 12600; t++) a.StepFixedTick();
        float dieselTot = a.Economy.CommonDieselStored + a.Economy.AdditiveDieselStored;
        float wellPctSum = 0f;
        for (int i = 0; i < a.OilWells.Count; i++)
        {
            ref readonly OilWellComponent w = ref a.OilWells.Data[i];
            wellPctSum += w.InitialRichness > 0.01f ? (w.RemainingRichness / w.InitialRichness) : 0f;
        }
        float avgWellPct = (wellPctSum / a.OilWells.Count) * 100f;
        float avgMorale = 0f;
        for (int i = 0; i < a.Citizens.Count; i++) avgMorale += a.Citizens.Data[i].Morale;
        avgMorale = a.Citizens.Count > 0 ? avgMorale / a.Citizens.Count : 0f;
        Console.WriteLine(
            $"SANDBOX_3DAY_STATS day={a.Clock.DayNumber} bld={a.Buildings.Count} cit={a.Citizens.Count} " +
            $"starved={a.Economy.StarvedBuildingsCount} gel={a.Economy.GelifiedPipesCount} diesel={dieselTot:F1} oil={a.Economy.CrudeOil:F1} " +
            $"chem={a.Economy.Chemicals:F1} addPool={a.Economy.AdditiveReservePool:F1} steel={a.Economy.Steel:F1} " +
            $"meals={a.Economy.HotMeals:F1} morale={avgMorale:F1} wellRichPct={avgWellPct:F1}");

        Assert(a.Citizens.Count >= 175, $"3-day population dropped too low: {a.Citizens.Count}.");
        Assert(a.Economy.StarvedBuildingsCount <= 2, $"3-day starved buildings exceeded 2: {a.Economy.StarvedBuildingsCount}.");
        Assert(dieselTot >= 350f, $"3-day total stored diesel too low: {dieselTot:F1}.");
        Assert(a.Economy.Steel >= 400f, $"3-day steel too low: {a.Economy.Steel:F1}.");
        Assert(a.Economy.HotMeals >= 20f, $"3-day hot meals too low: {a.Economy.HotMeals:F1}.");
        Assert(avgWellPct < 99.5f, $"Oil wells did not measurably deplete: {avgWellPct:F1}%.");
        Assert(avgMorale >= 65f, $"3-day average morale too low: {avgMorale:F1}.");

        // 6. Real-engine late-game exhaustion implosion proof: core wells & chem plants at 20% floor -> collapse!
        SimulationWorld collapse = new(seed, enableM8: true);
        collapse.PopulateSandboxMetropolisScenario();
        for (int i = 0; i < collapse.OilWells.Count; i++)
        {
            ref OilWellComponent w = ref collapse.OilWells.Data[i];
            w.RemainingRichness = w.InitialRichness * w.ResidualFloorFraction;
        }
        for (int i = 0; i < collapse.ChemicalPlants.Count; i++)
        {
            ref ChemicalPlantComponent cp = ref collapse.ChemicalPlants.Data[i];
            cp.RemainingRichness = cp.InitialRichness * cp.ResidualFloorFraction;
        }
        collapse.Economy.CrudeOil = 0f;
        for (int t = 0; t < 9000; t++) collapse.StepFixedTick();
        Console.WriteLine(
            $"SANDBOX_COLLAPSE_STATS tick={collapse.Clock.Tick} starved={collapse.Economy.StarvedBuildingsCount} " +
            $"gel={collapse.Economy.GelifiedPipesCount} diesel={(collapse.Economy.CommonDieselStored + collapse.Economy.AdditiveDieselStored):F1} oil={collapse.Economy.CrudeOil:F1}");
        Assert(collapse.Economy.StarvedBuildingsCount >= 3,
            $"Depleted city must genuinely starve >=3 buildings, got {collapse.Economy.StarvedBuildingsCount}.");
    }

    private static void TestP0CorruptAndOomSaveHardening()
    {
        static bool Rejects(byte[] payload)
        {
            try
            {
                _ = SimSaveSerializer.LoadFromBytes(payload);
                return false;
            }
            catch (InvalidDataException)
            {
                return true;
            }
        }

        // 1. Truncated / bad magic / bad version
        Assert(Rejects([]), "Empty save must be rejected.");
        Assert(Rejects(new byte[16]), "Zeroed header must be rejected.");

        SimulationWorld baseWorld = new(0xAABBCCDDEEFFUL, enableM1: true);
        baseWorld.PopulateM1StarterCity();
        byte[] valid = SimSaveSerializer.SaveToBytes(baseWorld);
        Assert(Rejects(valid[..40]), "Truncated v2 save must be rejected.");

        // 2. Huge entity cap (5M) with tiny stream must throw before allocating
        byte[] oom = (byte[])valid.Clone();
        // Header v2: magic(4) + ver(2) + feat(1) + seed(8) + tick(8) + speed(1) + acc(8) + ambient(4) + rng(8) = 44
        // EntityRegistry: nextIndex(4) + aliveCount(4) + cap(4) -> cap offset = 52
        BitConverter.GetBytes(5_000_000).CopyTo(oom, 52);
        Assert(Rejects(oom), "Huge EntityRegistry cap=5M must be rejected without OOM.");

        // 3. Non-finite ambient temp (+Inf / NaN) in header must be rejected
        byte[] infTemp = (byte[])valid.Clone();
        BitConverter.GetBytes(float.PositiveInfinity).CopyTo(infTemp, 32);
        Assert(Rejects(infTemp), "+Infinity AmbientTempC in save must be rejected.");

        byte[] nanAcc = (byte[])valid.Clone();
        BitConverter.GetBytes(double.NaN).CopyTo(nanAcc, 24);
        Assert(Rejects(nanAcc), "NaN Clock accumulator in save must be rejected.");

        // 4. Negative chunkCount must be rejected cleanly
        byte[] negChunks = (byte[])valid.Clone();
        int cap = baseWorld.Entities.Capacity;
        int chunksOff = 44 + 12 + (cap * 2) + cap + 4 + 0;
        BitConverter.GetBytes(-5).CopyTo(negChunks, chunksOff);
        Assert(Rejects(negChunks), "Negative chunkCount must be rejected.");
    }

    private static void TestP0V2CompressedSaveParityAndRatio()
    {
        SimulationWorld world = new(0x998877665544UL, enableM8: true);
        world.PopulateM8InfiniteFrontierScenario();
        // Stream ring=5 frontier (169 chunks!)
        for (int cy = -5; cy <= 5; cy++)
        {
            for (int cx = -5; cx <= 5; cx++)
            {
                world.Chunks.GetOrCreateChunk(new ChunkCoord(cx, cy));
            }
        }
        world.StepFixedTicks(30);
        int chunks = world.Chunks.ChunkCount;
        Assert(chunks >= 121, $"Expected >=121 chunks, got {chunks}.");

        byte[] bytes = SimSaveSerializer.SaveToBytes(world);
        Assert(bytes.Length < 2_000_000, $"v2 compressed save at {chunks} chunks must be < 2.0 MB, got {bytes.Length} bytes.");
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(bytes);
        Assert(loaded.ComputeStateHash() == world.ComputeStateHash(), "v2 compressed save/load hash mismatch.");
        world.StepFixedTicks(20);
        loaded.StepFixedTicks(20);
        Assert(loaded.ComputeStateHash() == world.ComputeStateHash(), "v2 post-load continuation mismatch.");
        Console.WriteLine($"V2_SAVE_COMPRESSION chunks={chunks} bytes={bytes.Length}");
    }

    private static void TestP1NumericAndCatalogValidationGuards()
    {
        SimulationWorld world = new(0x11223344UL, enableM1: true);
        world.PopulateM1StarterCity();

        float before = world.AmbientTempC;
        world.EnqueueCommand(SimCommand.SetAmbientTemp(float.PositiveInfinity));
        world.EnqueueCommand(SimCommand.SetAmbientTemp(float.NaN));
        world.StepRealTime(0.0);
        Assert(MathF.Abs(world.AmbientTempC - before) < 0.001f, "Non-finite ambient temp must be ignored.");

        world.EnqueueCommand(SimCommand.SetAmbientTemp(-999f));
        world.StepRealTime(0.0);
        Assert(world.AmbientTempC == -120f, $"Ambient temp must clamp low to -120C, got {world.AmbientTempC}.");

        world.EnqueueCommand(SimCommand.SetAmbientTemp(999f));
        world.StepRealTime(0.0);
        Assert(world.AmbientTempC == 60f, $"Ambient temp must clamp high to 60C, got {world.AmbientTempC}.");

        long tickBefore = world.Clock.Tick;
        Assert(world.Clock.ConsumeFixedTicks(double.NaN) == 0, "NaN delta must consume 0 ticks.");
        Assert(world.Clock.ConsumeFixedTicks(double.PositiveInfinity) == 0, "+Inf delta must consume 0 ticks.");
        Assert(world.Clock.Tick == tickBefore, "Clock tick must remain unchanged on non-finite delta.");

        Assert(!world.FindBuildingAtTile(-999999, 999999, 2).IsValid, "Far FindBuildingAtTile must not overflow int and hit live entity.");
        Assert(!world.FindBuildingAtTile(0, 0, -5).IsValid, "Negative searchRadius must return EntityId.None.");

        world.Economy.Steel = 999f;
        Assert(!world.CanPlaceBuildingAt(24, 16, 9999), "Invalid building defId=9999 must be rejected.");
        Assert(!world.CanPlaceBuildingAt(24, 16, (ushort)VisualKind.BuildingRuined), "BuildingRuined must not be constructible.");
        Assert(!world.CanPlaceBuildingAt(24, 16, (ushort)VisualKind.CitizenWorker), "Non-building VisualKind must be rejected.");
    }

    private static void TestP1EntityId12BitGenerationChurn()
    {
        EntityRegistry reg = new(16);
        EntityId first = reg.Create();
        ushort prevGen = first.Generation;
        Assert(prevGen == 1, "Initial generation must be 1.");

        // Destroy and re-create same slot 4094 times -> reaches MaxGeneration 4095 without premature wrap!
        EntityId cur = first;
        for (int i = 0; i < 4094; i++)
        {
            Assert(reg.Destroy(cur), $"Destroy failed at cycle {i}.");
            Assert(!reg.IsAlive(first), $"Stale handle collided early at cycle {i}.");
            cur = reg.Create();
            Assert(cur.Index == first.Index, "LIFO recycle should reuse slot 1.");
            Assert(cur.Generation == (ushort)(prevGen + 1), $"Expected gen {prevGen + 1}, got {cur.Generation}.");
            prevGen = cur.Generation;
        }
        Assert(cur.Generation == EntityId.MaxGeneration, $"Expected max generation 4095, got {cur.Generation}.");

        // Next recycle wraps cleanly to 1 (never 0) and continue through 100k churn cycles.
        reg.Destroy(cur);
        cur = reg.Create();
        Assert(cur.Generation == 1, $"Expected wrap to 1 after 4095, got {cur.Generation}.");

        for (int i = 0; i < 100_000; i++)
        {
            reg.Destroy(cur);
            cur = reg.Create();
            Assert(cur.Generation is >= 1 and <= EntityId.MaxGeneration, "Generation out of 12-bit range.");
        }
    }

    private static void TestP1SpatialHashAndPipelineO1Determinism()
    {
        static SimulationWorld BuildDense()
        {
            SimulationWorld w = new(0x71717171UL, enableM1: true);
            for (int r = 0; r < 20; r++)
            {
                for (int c = 0; c < 25; c++)
                {
                    w.SpawnBuilding(c * 4, r * 4, (ushort)VisualKind.BuildingPipe, districtId: 0);
                }
            }
            for (int i = 0; i < 500; i++)
            {
                float x = (i % 25) * 0.45f;
                int row = i / 25;
                float y = row * 0.45f;
                EntityId cid = w.SpawnCitizen(x, y, CitizenClass.Worker);
                w.CitizenRoutines.Add(cid, new CitizenRoutineComponent { Phase = RoutinePhase.CommutingToWork });
            }
            return w;
        }

        SimulationWorld a = BuildDense();
        SimulationWorld b = BuildDense();
        a.StepFixedTicks(10);
        b.StepFixedTicks(10);
        Assert(a.ComputeStateHash() == b.ComputeStateHash(), "Spatial-hashed pipes + 500 citizens must stay deterministic.");
        Assert(a.PipeNodes.Count == 500, "Expected 500 pipe nodes.");
    }

    private static void TestP1ObstacleAwareFlowFieldAndAStar()
    {
        SimulationWorld w = new(0x45454545UL, enableM3: true);
        // Build a solid wall at x=10 across y=-10..10 blocking straight path from (5,0) to (15,0).
        for (int y = -10; y <= 10; y += 2)
        {
            w.SpawnBuilding(10, y, (ushort)VisualKind.BuildingHousing, districtId: 0);
        }
        // Lay a cleared plowed road detour north around y=-14
        for (int x = 5; x <= 15; x++)
        {
            w.SetRoadTile(x, -14, 3);
        }
        // Put deep snow along direct path and southern bypass
        ChunkCoord cc0 = new(0, 0);
        WorldChunk ch0 = w.Chunks.GetOrCreateChunk(cc0);
        for (int y = 0; y <= 14; y++)
        {
            for (int x = 6; x <= 14; x++)
            {
                ch0.Surface[WorldChunk.CellIndex(x, y)].SnowDepth = 220;
            }
        }
        w.BumpNavTopologyVersion();

        // Citizen flow field must steer perpendicular around solid wall (not straight +X into x=10!)
        w.Navigation.GetCitizenMoveDirection(w, 7.5f, 0.5f, 15.5f, 0.5f, out float cdx, out float cdy);
        Assert(MathF.Abs(cdy) > 0.25f, $"FlowField citizen must detour around wall, got dir=({cdx:F2},{cdy:F2}).");

        // Vehicle A* must also detour around rubble / wall
        ch0.Surface[WorldChunk.CellIndex(10, 1)].RubbleLevel = 200;
        w.BumpNavTopologyVersion();
        w.Navigation.GetVehicleMoveDirection(w, 7.5f, 0.5f, 15.5f, 0.5f, avoidRubble: true, out float vdx, out float vdy);
        Assert(MathF.Abs(vdy) > 0.25f, $"A* vehicle must detour around wall/rubble, got dir=({vdx:F2},{vdy:F2}).");
    }

    private static void TestP1PhysicalLogisticsNoTeleportation()
    {
        // 1. Armored Train receives ZERO free +15f fuel at shuttle ends when no supply building is adjacent!
        SimulationWorld trainWorld = new(0x31313131UL, enableM5: true);
        trainWorld.LayRailLine(-8, 8, -24, factionId: 0);
        EntityId trn = trainWorld.SpawnArmoredTrain(6, -24, -8, 8, factionId: 0, FluidType.AdditiveDiesel);
        trainWorld.Vehicles.GetRef(trn).Fuel = 40f;
        trainWorld.StepFixedTicks(30); // Crosses east end (x=8) with NO station/tank/refinery nearby
        Assert(trainWorld.Vehicles.GetRef(trn).Fuel < 40f, $"Train must NOT gain free fuel without adjacent supply (got {trainWorld.Vehicles.GetRef(trn).Fuel:F2}).");

        // With an adjacent TrainStation reservoir, train draws REAL Diesel from the station!
        EntityId stn = trainWorld.SpawnBuilding(-8, -24, (ushort)VisualKind.BuildingTrainStation, districtId: 0, factionId: 0);
        trainWorld.DieselReservoirs.GetRef(stn).CurrentVolume = 60f;
        trainWorld.Transforms.GetRef(trn).CurrX = -4f;
        trainWorld.ArmoredTrains.GetRef(trn).Direction = -1;
        trainWorld.Vehicles.GetRef(trn).Fuel = 40f;
        float stnBefore = trainWorld.DieselReservoirs.GetRef(stn).CurrentVolume;
        trainWorld.StepFixedTicks(10);
        Assert(trainWorld.Vehicles.GetRef(trn).Fuel > 40f && trainWorld.DieselReservoirs.GetRef(stn).CurrentVolume < stnBefore,
            "Train must draw real Diesel from adjacent TrainStation.");

        // 2. Artillery does NOT resupply ammo when isolated far from AmmoFactory/Core/Station/HalfTrack
        SimulationWorld artWorld = new(0x32323232UL, enableM5: true);
        artWorld.Economy.Ammo = 100f;
        EntityId art = artWorld.SpawnArtillery(40f, 40f, factionId: 0, fireOnRadarBlip: true);
        artWorld.CombatUnits.GetRef(art).Ammo = 6f;
        artWorld.StepFixedTicks(20);
        Assert(MathF.Abs(artWorld.CombatUnits.GetRef(art).Ammo - 6f) < 0.01f, "Isolated artillery must NOT teleport ammo.");

        // Bringing a friendly HalfTrack nearby enables real physical resupply!
        artWorld.SpawnHalfTrack(45f, 40f, factionId: 0);
        artWorld.StepFixedTicks(20);
        Assert(artWorld.CombatUnits.GetRef(art).Ammo > 6.5f && artWorld.Economy.Ammo < 100f,
            "Artillery near friendly HalfTrack must resupply ammo physically.");

        // 3. Foundry produces into OutputBuffer (not instant global Steel), Greenhouse harvests into OutputBuffer (not global RawFood)
        SimulationWorld logWorld = new(0x33333333UL, enableM1: true);
        logWorld.Economy.Steel = 10f;
        EntityId fnd = logWorld.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingSteelFoundry, districtId: 0);
        EntityId gh = logWorld.SpawnBuilding(12, 0, (ushort)VisualKind.BuildingGreenhouse, districtId: 0);
        EntityId ctn = logWorld.SpawnBuilding(24, 0, (ushort)VisualKind.BuildingCanteen, districtId: 0);
        EntityId home = logWorld.SpawnBuilding(0, 10, (ushort)VisualKind.BuildingHousing, districtId: 0);
        logWorld.Canteens.GetRef(ctn).RawFoodBuffer = 0f;
        logWorld.Canteens.GetRef(ctn).HotMealsBuffer = 0f;
        logWorld.Economy.RawFood = 100f; // stale value must NOT teleport into canteen!
        for (int i = 0; i < 3; i++)
        {
            EntityId w1 = logWorld.SpawnCitizen(0f, 0f, CitizenClass.Worker);
            logWorld.CitizenRoutines.Add(w1, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = fnd, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        }
        for (int i = 0; i < 2; i++)
        {
            EntityId w2 = logWorld.SpawnCitizen(12f, 0f, CitizenClass.Worker);
            logWorld.CitizenRoutines.Add(w2, new CitizenRoutineComponent { HomeEntity = home, WorkplaceEntity = gh, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.Working });
        }
        logWorld.StepFixedTicks(50);
        Assert(logWorld.Buildings.GetRef(fnd).OutputBuffer > 0.5f, "Foundry must buffer Steel locally before hauling.");
        Assert(MathF.Abs(logWorld.Economy.Steel - 10f) < 0.01f, "Steel must NOT teleport instantly into global stockpile.");
        Assert(logWorld.Canteens.GetRef(ctn).HotMealsBuffer == 0f, "Canteen must NOT cook from global RawFood without physical delivery.");
        Assert(logWorld.Buildings.GetRef(gh).OutputBuffer >= 1f || logWorld.Economy.RawFood < 50f, "Greenhouse output must stay physical.");
    }

    private static void TestP2SandboxModeNoPassiveDay4Victory()
    {
        SimulationWorld sandbox = new(0xC01DC2A45A4DB07UL, enableM8: true);
        sandbox.PopulateSandboxMetropolisScenario();
        Assert(sandbox.IsSandboxMode == 1, "Sandbox Metropolis must set IsSandboxMode=1.");
        sandbox.Milestones.SurvivedFirstBlizzard = 1;
        sandbox.M5Milestones.RivalOutpostCapturedIntact = 1;
        InfiniteFrontierSystem.EvaluateMatchOutcome(sandbox);
        Assert(sandbox.MatchOutcome == InfiniteFrontierSystem.OutcomeOngoing,
            "Sandbox Metropolis must stay Ongoing and never passively trigger Victory.");

        // Ensure IsSandboxMode persists across v3 save/load!
        byte[] saved = SimSaveSerializer.SaveToBytes(sandbox);
        SimulationWorld reloaded = SimSaveSerializer.LoadFromBytes(saved);
        Assert(reloaded.IsSandboxMode == 1, "IsSandboxMode must persist across v3 save/load.");
    }

    private static void TestWave1LargeSaveMinRecordBytesAndV3Crc()
    {
        SimulationWorld w = new(0x71717171UL, enableM8: true);
        w.PopulateM5FrontierWarScenario();
        w.StepFixedTicks(20);
        w.EnqueueCommand(SimCommand.SetAmbientTemp(-37.00003f));
        w.StepRealTime(0.0);
        w.Climate.Forecast[0] = new ForecastSlot { StartShiftIndex = 2, TargetTempC = -48.5f, Tier = ThermalTier.SevereBlizzard };
        w.Climate.Forecast[1] = new ForecastSlot { StartShiftIndex = 3, TargetTempC = -62.0f, Tier = ThermalTier.Whiteout };

        byte[] saved = SimSaveSerializer.SaveToBytes(w);
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(saved);
        Assert(MathF.Abs(loaded.AmbientTempC - (-37.00003f)) < 1e-6f, $"Exact ambient temp mismatch: {loaded.AmbientTempC}");
        Assert(loaded.Climate.Forecast[0].Tier == ThermalTier.SevereBlizzard && loaded.Climate.Forecast[1].Tier == ThermalTier.Whiteout,
            "v3 Forecast slots must round-trip.");
        Assert(loaded.ComputeStateHash() == w.ComputeStateHash(),
            $"v3 round-trip hash mismatch: {w.ComputeStateHash():X16} != {loaded.ComputeStateHash():X16}");

        // Single bit-flip in payload or CRC32 trailer must be rejected cleanly.
        byte[] badPayload = (byte[])saved.Clone();
        badPayload[badPayload.Length / 2] ^= 0x01;
        bool rejectedPayload = false;
        try { SimSaveSerializer.LoadFromBytes(badPayload); } catch { rejectedPayload = true; }
        Assert(rejectedPayload, "Bit-flipped v3 payload must fail CRC32 check.");

        byte[] badCrc = (byte[])saved.Clone();
        badCrc[^1] ^= 0x80;
        bool rejectedCrc = false;
        try { SimSaveSerializer.LoadFromBytes(badCrc); } catch { rejectedCrc = true; }
        Assert(rejectedCrc, "Bit-flipped v3 CRC trailer must fail CRC32 check.");
    }

    private static void TestWave1RuinCleanupBarracksRailAndTrainSafety()
    {
        // 1. UI selection and control groups must NOT change ComputeStateHash()
        SimulationWorld w = new(0x82828282UL, enableM5: true);
        w.PopulateM5FrontierWarScenario();
        ulong h0 = w.ComputeStateHash();
        w.BoxSelectUnits(-200f, -200f, 200f, 200f, false);
        w.SaveControlGroup(1);
        ulong h1 = w.ComputeStateHash();
        Assert(h0 == h1, $"UI selection/control group must NOT alter state hash ({h0:X16} vs {h1:X16}).");

        // 2. BuildChunkDepositsSummary must NOT create new chunks
        int chunksBefore = w.Chunks.ChunkCount;
        string depSummary = w.BuildChunkDepositsSummary(512, -512);
        Assert(w.Chunks.ChunkCount == chunksBefore && depSummary.Length > 0,
            $"BuildChunkDepositsSummary created chunks ({chunksBefore} -> {w.Chunks.ChunkCount}).");

        // 3. Adjacent rail tracks & TrainStation on rail pass CanPlaceBuildingAt
        w.LayRailLine(40, 44, 40, factionId: 0);
        Assert(w.CanPlaceBuildingAt(45, 40, (ushort)VisualKind.BuildingRailTrack), "Adjacent rail track dx=1 must be allowed.");
        Assert(w.CanPlaceBuildingAt(42, 40, (ushort)VisualKind.BuildingTrainStation), "TrainStation on rail must be allowed.");

        // 4. CollapseBuildingIntoRuin strips functional pools
        EntityId ow = w.SpawnBuilding(60, 60, (ushort)VisualKind.BuildingOilWell, districtId: 0, factionId: 0);
        Assert(w.OilWells.Has(ow), "OilWell pool expected.");
        CombatAndDestructionSystem.CollapseBuildingIntoRuin(w, ow);
        Assert(!w.OilWells.Has(ow) && !w.PipeNodes.Has(ow) && !w.ShiftSchedules.Has(ow) && w.Rubbles.Has(ow),
            "CollapseBuildingIntoRuin must strip all functional pools and add Rubble.");

        // 5. Nomad Tribute must reject when player reservoirs have < 25f diesel
        SimulationWorld dipW = new(0x83838383UL, enableM5: true);
        dipW.PopulateM5FrontierWarScenario();
        for (int i = 0; i < dipW.DieselReservoirs.Count; i++)
        {
            EntityId rid = dipW.DieselReservoirs.Entities[i];
            if (dipW.Buildings.Has(rid) && dipW.Buildings.GetRef(rid).FactionId == 0)
            {
                dipW.DieselReservoirs.Data[i].CurrentVolume = 0f;
            }
        }
        dipW.Economy.CommonDieselStored = 0f;
        dipW.Economy.AdditiveDieselStored = 0f;
        dipW.Economy.AdditiveReservePool = 0f;
        bool tributeBlocked = !M5WarfareAndDiplomacySystem.IssueDiplomacyAction(dipW, 1, 1);
        Assert(tributeBlocked, "Nomad Tribute must fail when player has < 25L real diesel.");

        // 6. SimMath.QuantizeDirection8 covers all 8 directions without Atan2
        Assert(SimMath.QuantizeDirection8(1f, 0f) == 0, "East must be 0.");
        Assert(SimMath.QuantizeDirection8(1f, 1f) == 1, "SE must be 1.");
        Assert(SimMath.QuantizeDirection8(0f, 1f) == 2, "South must be 2.");
        Assert(SimMath.QuantizeDirection8(-1f, 0f) == 4, "West must be 4.");
        Assert(SimMath.QuantizeDirection8(0f, -1f) == 6, "North must be 6.");

        // 7. NavigationGrid clamped sub-goal beyond 48 tiles never throws
        w.Navigation.GetCitizenMoveDirection(w, 0.5f, 0.5f, 120.5f, 0.5f, out float ndx, out float ndy);
        Assert(float.IsFinite(ndx) && float.IsFinite(ndy) && (MathF.Abs(ndx) + MathF.Abs(ndy)) > 0.1f,
            "NavigationGrid >48-tile sub-goal must return finite direction.");

        // 8. Isolated Boiler+Valve cannot teleport Additive Diesel from global AdditiveReservePool
        SimulationWorld isoAdd = new(0x84848484UL, enableM2: true);
        isoAdd.Climate.AutoScheduleEnabled = 0;
        isoAdd.Economy.AdditiveReservePool = 50f;
        EntityId isoBoiler = isoAdd.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBoiler);
        EntityId isoValve = isoAdd.SpawnBuilding(4, 0, (ushort)VisualKind.BuildingValve);
        isoAdd.Valves.GetRef(isoValve).InjectedFluid = FluidType.AdditiveDiesel;
        isoAdd.DieselReservoirs.GetRef(isoBoiler).CurrentVolume = 10f;
        isoAdd.StepFixedTicks(10);
        Assert(MathF.Abs(isoAdd.Economy.AdditiveReservePool - 50f) < 0.01f,
            $"Isolated Boiler+Valve must NOT draw from global AdditiveReservePool (left={isoAdd.Economy.AdditiveReservePool:F2}).");
    }

    private static void TestWave3MinuteZeroExpeditionAndTierUnlocks()
    {
        SimulationWorld w = new(0x20260001UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        w.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Harsh);
        Assert(w.GameMode == GameModeKind.ExpeditionFirstWhiteout, "GameMode must be ExpeditionFirstWhiteout.");
        Assert(w.Difficulty == DifficultyMode.Harsh, "Difficulty must be Harsh.");
        Assert(w.Citizens.Count == 45, $"Expected 45 Minute-0 citizens, got {w.Citizens.Count}.");
        Assert(w.Vehicles.Count >= 2, $"Expected >=2 starting vehicles, got {w.Vehicles.Count}.");
        Assert(w.AmbientTempC <= -18f, "Harsh mode must apply colder ambient temperature offset.");

        // Tier 2 & 3 locked at Minute 0
        Assert(SpatialCollisionSystem.CheckPlacement(w, 8, 8, (ushort)VisualKind.BuildingChemicalPlant) == PlacementError.LockedTier,
            "ChemicalPlant (Tier 2) must be locked at Minute 0.");
        Assert(SpatialCollisionSystem.CheckPlacement(w, 16, 16, (ushort)VisualKind.BuildingDualFactory) == PlacementError.LockedTier,
            "DualFactory (Tier 3) must be locked at Minute 0.");

        // Deposit-bound OilWell rejects empty snow tile, accepts oil deposit tile!
        Assert(SpatialCollisionSystem.CheckPlacement(w, 8, 8, (ushort)VisualKind.BuildingOilWell) == PlacementError.RequiresOilDeposit,
            "OilWell must reject non-oil tile when EnforceDepositPlacement=1.");
        Assert(SpatialCollisionSystem.CheckPlacement(w, -16, -8, (ushort)VisualKind.BuildingOilWell) == PlacementError.Ok,
            "OilWell must accept guaranteed Zone 0 oil deposit (-16,-8).");

        // v4 save/load round-trip preserves Wave 3 state bit-exact!
        byte[] bytes = SimSaveSerializer.SaveToBytes(w);
        ulong h0 = w.ComputeStateHash();
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(bytes);
        Assert(loaded.ComputeStateHash() == h0, "Wave 3 v4 save/load hash must match bit-exact.");
        Assert(loaded.GameMode == GameModeKind.ExpeditionFirstWhiteout && loaded.Difficulty == DifficultyMode.Harsh,
            "Loaded v4 world must retain GameMode and Difficulty.");
        Assert(loaded.Chunks.HasDepositInFootprint(-16, -8, 1, 2), "Loaded v4 world must retain TerrainKind deposit patches.");
    }

    private static void TestWave3MortalityDefeatAndNoAfkVictory()
    {
        SimulationWorld w = new(0x20260002UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        w.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        w.EnqueueCommand(SimCommand.SetAmbientTemp(-45f));
        // Freeze & starve citizens outdoors to verify real mortality (zero immortal clamp!).
        ReadOnlySpan<EntityId> cEnts = w.Citizens.Entities;
        for (int i = 0; i < cEnts.Length; i++)
        {
            ref CitizenComponent cit = ref w.Citizens.GetRef(cEnts[i]);
            cit.BodyTemp = 28.0f;
            cit.Hunger = 100f;
            cit.Health = 3f;
            ref CitizenRoutineComponent rt = ref w.CitizenRoutines.GetRef(cEnts[i]);
            rt.CriticalExposureSeconds = 65f;
            rt.Phase = RoutinePhase.CommutingToWork;
            ref SimTransform2D tr = ref w.Transforms.GetRef(cEnts[i]);
            tr.CurrX = 20f;
            tr.CurrY = 20f;
            tr.PrevX = 20f;
            tr.PrevY = 20f;
        }
        w.StepFixedTicks(80);
        Assert(w.TotalCitizensDied > 0, $"Citizens must genuinely die from untreated hypothermia/starvation (died={w.TotalCitizensDied}).");
        Assert(w.MatchOutcome == InfiniteFrontierSystem.OutcomeDefeat || w.Citizens.Count < 45,
            "Population must drop or defeat when citizens die.");

        // Verify supplied Trench Outpost never AFK-surrenders without player presence!
        SimulationWorld m5 = new(0x20260003UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        m5.PopulateM5FrontierWarScenario();
        EntityId outpost = m5.FactionDiplomacy[2].OutpostEntity;
        m5.StepFixedTicks(200);
        Assert(m5.Buildings.GetRef(outpost).FactionId == 2, "Supplied Trench Outpost must NOT AFK-surrender to player.");
        Assert(m5.MatchOutcome == InfiniteFrontierSystem.OutcomeOngoing, "Match must NOT auto-win AFK.");
    }

    private static void TestWave3FleetProductionBunkerGarrisonAndColdCrank()
    {
        SimulationWorld w = new(0x20260004UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        w.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        w.EnforceTechUnlocks = 0;
        w.Economy.Steel = 400f;

        // Unmanned bunker holds fire in Expedition mode (placed away from starting Soldiers/Half-Track!)
        EntityId bunker = w.SpawnBuilding(-16, 30, (ushort)VisualKind.BuildingBunker, districtId: 0, factionId: 0);
        EntityId raider = w.SpawnNomadRaider(-12f, 30f, FluidType.AdditiveDiesel);
        float ammoBefore = w.CombatUnits.GetRef(bunker).Ammo;
        w.StepFixedTicks(20);
        Assert(w.CombatUnits.GetRef(bunker).Ammo >= ammoBefore - 0.1f,
            "Unmanned bunker in Expedition must hold fire.");

        // DualFactory player-controlled production queue builds a Medium Tank!
        EntityId df = w.SpawnBuilding(24, 16, (ushort)VisualKind.BuildingDualFactory, districtId: 0, factionId: 0);
        w.Commands.Enqueue(SimCommand.QueueVehicleProduction((int)df.Raw, (byte)VisualKind.VehicleMediumTank));
        w.StepFixedTicks(5);
        Assert(w.DualFactories.GetRef(df).QueueCount == 1 && w.DualFactories.GetRef(df).QueuedUnitKind == (byte)VisualKind.VehicleMediumTank,
            "DualFactory must accept queued MediumTank command.");

        // Combat vehicle Cold Crank: CommonDiesel vehicle shuts down and stalls at -35C!
        EntityId ht = w.SpawnHalfTrack(8f, 8f, factionId: 0);
        ref VehicleComponent htv = ref w.Vehicles.GetRef(ht);
        htv.FuelType = FluidType.CommonDiesel;
        htv.IdleWarmToggle = 0;
        w.Commands.Enqueue(SimCommand.SetAmbientTemp(-35f));
        w.StepFixedTicks(120);
        Assert(w.Vehicles.GetRef(ht).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified,
            $"Shutdown CommonDiesel Half-Track must stall at -35C (state={w.Vehicles.GetRef(ht).EngineState}).");
    }

    private static void TestWave3TwoWayFoW2DRailArmorAndRivalDoctrines()
    {
        SimulationWorld w = new(0x20260005UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        w.PopulateM5FrontierWarScenario();

        // 1. Armor class matrix
        float lightVsArmored = CombatAndDestructionSystem.GetArmorDamageMult(10f, ArmorClass.Armored);
        float heavyVsArmored = CombatAndDestructionSystem.GetArmorDamageMult(26f, ArmorClass.Armored);
        Assert(heavyVsArmored > lightVsArmored, "Heavy weapons must penetrate Armored better than light weapons.");

        // 2. 2-way FoW: rival without outpost/radar cannot see player in dense smoke/blizzard far away
        w.Commands.Enqueue(SimCommand.SetAmbientTemp(-62f));
        w.StepFixedTicks(1);
        w.Climate.CurrentTier = ThermalTier.Whiteout;
        bool rivalSees = VisibilityAndRadarSystem.IsTargetVisibleToFaction(w, 1, -40f, -40f, 10, 10);
        Assert(!rivalSees, "Rival Nomads far away in Whiteout must not see player optically.");

        // 3. 2D Rail corner turning: train turns from East (+1,0) onto North (0,-1) rail spur!
        SimulationWorld rw = new(0x20260006UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        rw.LayRailLine(0, 6, 0, factionId: 0);
        for (int y = -6; y <= -1; y++)
        {
            rw.SpawnBuilding(6, y, (ushort)VisualKind.BuildingRailTrack, districtId: 0, factionId: 0);
        }
        EntityId tr = rw.SpawnArmoredTrain(4, 0, 0, 10, factionId: 0, FluidType.AdditiveDiesel);
        rw.StepFixedTicks(20);
        Assert(rw.ArmoredTrains.GetRef(tr).DirY == -1 || rw.Transforms.GetRef(tr).CurrY < -0.1f,
            $"Armored train must turn onto perpendicular 2D rail corner (Dir=({rw.ArmoredTrains.GetRef(tr).DirX},{rw.ArmoredTrains.GetRef(tr).DirY}) Y={rw.Transforms.GetRef(tr).CurrY:F2}).");

        // 4. Diplomacy cooldown + Radio Ultimatum response
        Assert(M5WarfareAndDiplomacySystem.IssueDiplomacyAction(w, 3, 3), "First Consortium trade must succeed.");
        Assert(!M5WarfareAndDiplomacySystem.IssueDiplomacyAction(w, 3, 3), "Second immediate Consortium trade must hit 120s cooldown.");

        // 5. Climate Director procedural horizon beyond shift 12 never produces gaps
        ClimateAndForecastSystem.EnsureForecastHorizon(w.Climate, w.Seed, 14, 0f);
        float t18 = ClimateAndForecastSystem.GetTargetTempForShift(w.Climate, w.Seed, 18, 0f);
        Assert(float.IsFinite(t18) && t18 <= -10f && t18 >= -70f, $"Procedural shift temp out of range: {t18}.");
    }

    private static void TestWave5TenDayActivePlayerSoakAndWhiteoutWrap()
    {
        SimulationWorld w = new(0x20260510UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        w.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        // Zero cheats: EnforceTechUnlocks=1, default starting Steel=160, natural Climate Director weather (no SetAmbientTemp override).

        // Day-0 organic buildout within 160 starting Steel: OilWell(15) + Refinery(30) + Boiler(30) + Housing(25) + SteelFoundry(30) + Canteen(15) + 5 Pipes(10) = 155 Steel.
        w.Commands.Enqueue(SimCommand.PlaceBuilding(-16, -8, (ushort)VisualKind.BuildingOilWell));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(-8, -8, (ushort)VisualKind.BuildingRefinery));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(0, -8, (ushort)VisualKind.BuildingBoiler));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(8, -8, (ushort)VisualKind.BuildingHousing));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(-8, 0, (ushort)VisualKind.BuildingSteelFoundry));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(0, 8, (ushort)VisualKind.BuildingCanteen));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(-12, -8, (ushort)VisualKind.BuildingPipe));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(-4, -8, (ushort)VisualKind.BuildingPipe));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(-8, -4, (ushort)VisualKind.BuildingPipe));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(0, -4, (ushort)VisualKind.BuildingPipe));
        w.Commands.Enqueue(SimCommand.PlaceBuilding(0, 4, (ushort)VisualKind.BuildingPipe));
        w.StepFixedTicks(1);
        int stage = 0;
        string soakTrace = "";
        bool TryPlace(int x, int y, VisualKind kind)
        {
            int before = w.Buildings.Count;
            w.Commands.Enqueue(SimCommand.PlaceBuilding(x, y, (ushort)kind));
            w.StepFixedTicks(1);
            return w.Buildings.Count > before;
        }

        for (int day = 0; day < 10; day++)
        {
            if (w.RadioUltimatumActive != 0)
            {
                bool bunkersReady = stage >= 2;
                w.Commands.Enqueue(SimCommand.RespondRadioUltimatum(accept: !bunkersReady && w.Economy.Steel >= 15f));
            }
            if (stage == 0 && w.Economy.Steel >= 32f && TryPlace(8, 0, VisualKind.BuildingGreenhouse))
            {
                _ = TryPlace(4, 0, VisualKind.BuildingPipe);
                stage = 1;
            }
            if (stage == 1 && w.Economy.Steel >= 20f && TryPlace(-16, 0, VisualKind.BuildingBunker))
            {
                EntityId bDef = w.FindBuildingAtTile(-16, 0, 1);
                if (bDef.IsValid && w.Economy.SoldierCount > 0) _ = w.GarrisonBunkerImmediate(bDef);
                stage = 2;
            }
            if (stage == 2 && w.Economy.Steel >= 25f && TryPlace(8, 8, VisualKind.BuildingHousing))
            {
                stage = 3;
            }
            if (stage == 3 && ColdCrank.Simulation.Data.BuildingCatalog.IsBuildingUnlocked(w, (ushort)VisualKind.BuildingRadar)
                && w.Economy.Steel >= 32f && TryPlace(16, 0, VisualKind.BuildingRadar))
            {
                _ = TryPlace(12, 0, VisualKind.BuildingPipe);
                stage = 4;
            }
            if (stage == 4 && ColdCrank.Simulation.Data.BuildingCatalog.IsBuildingUnlocked(w, (ushort)VisualKind.BuildingHospital)
                && w.Economy.Steel >= 42f && TryPlace(16, 8, VisualKind.BuildingHospital))
            {
                _ = TryPlace(12, 8, VisualKind.BuildingPipe);
                stage = 5;
            }
            if (stage == 5 && w.Economy.Steel >= 32f && TryPlace(8, -16, VisualKind.BuildingGreenhouse))
            {
                _ = TryPlace(4, -12, VisualKind.BuildingPipe);
                stage = 6;
            }
            if (stage == 6 && w.Economy.Steel >= 25f && TryPlace(-8, 8, VisualKind.BuildingHousing))
            {
                stage = 7;
            }
            if (stage == 7 && w.Economy.Steel >= 22f && TryPlace(16, -8, VisualKind.BuildingReserveTank))
            {
                _ = TryPlace(12, -8, VisualKind.BuildingPipe);
                stage = 8;
            }
            if (stage == 8 && w.Economy.Steel >= 25f)
            {
                _ = TryPlace(-4, -4, VisualKind.BuildingValve);
                if (TryPlace(-16, -16, VisualKind.BuildingBunker))
                {
                    EntityId bDef2 = w.FindBuildingAtTile(-16, -16, 1);
                    if (bDef2.IsValid && w.Economy.SoldierCount > 0) _ = w.GarrisonBunkerImmediate(bDef2);
                    stage = 9;
                }
            }
            if (stage == 9 && ColdCrank.Simulation.Data.BuildingCatalog.IsBuildingUnlocked(w, (ushort)VisualKind.BuildingAmmoFactory)
                && w.Economy.Steel >= 47f && TryPlace(-16, 8, VisualKind.BuildingAmmoFactory))
            {
                _ = TryPlace(-12, 4, VisualKind.BuildingPipe);
                stage = 10;
            }
            // Keep both Bunkers garrisoned whenever an idle Soldier exists.
            EntityId bnk1 = w.FindBuildingAtTile(-16, 0, 1);
            if (bnk1.IsValid && w.CombatUnits.Has(bnk1) && w.CombatUnits.GetRef(bnk1).GarrisonCount == 0 && w.Economy.SoldierCount > 0)
                w.GarrisonBunkerImmediate(bnk1);
            EntityId bnk2 = w.FindBuildingAtTile(-16, -16, 1);
            if (bnk2.IsValid && w.CombatUnits.Has(bnk2) && w.CombatUnits.GetRef(bnk2).GarrisonCount == 0 && w.Economy.SoldierCount > 0)
                w.GarrisonBunkerImmediate(bnk2);

            w.StepFixedTicks(SimConstants.TicksPerDay);
            soakTrace += $"D{day + 1}(st={stage},c={w.Citizens.Count},t={w.AmbientTempC:F0},s={w.Economy.Steel:F0},d={w.Economy.TotalDieselProduced:F0},cr={w.Economy.CrudeOil:F0},m={w.Economy.TotalMealsServed:F0},gel={w.Economy.GelifiedPipesCount},stv={w.Economy.StarvedBuildingsCount},rad={w.Economy.ActiveRaidersCount},out={w.MatchOutcome}) ";
            Assert(float.IsFinite(w.Economy.Steel) && w.Economy.Steel >= 0f, $"Invalid Steel at day {day + 1}: {w.Economy.Steel}");
            Assert(float.IsFinite(w.Economy.CrudeOil) && w.Economy.CrudeOil >= 0f, $"Invalid CrudeOil at day {day + 1}");
            Assert(float.IsFinite(w.Economy.AvgMorale) && w.Economy.AvgMorale >= 0f && w.Economy.AvgMorale <= 100f, $"Invalid Morale at day {day + 1}");
            Assert(float.IsFinite(w.AmbientTempC), $"Non-finite AmbientTempC at day {day + 1}");
        }

        Assert(w.Clock.Tick >= 42000, $"Expected >= 42000 ticks, got {w.Clock.Tick}");
        Assert(w.MatchOutcome == InfiniteFrontierSystem.OutcomeOngoing, $"Expected ongoing match after 10-day soak, got outcome={w.MatchOutcome}. Trace: {soakTrace}");
        Assert(w.Citizens.Count >= 20, $"Expected >= 20 surviving citizens in un-cheated 10-day soak, got {w.Citizens.Count}. Trace: {soakTrace}");
        Assert(w.Economy.TotalDieselProduced > 0f, $"Expected positive diesel production, got {w.Economy.TotalDieselProduced}.");
        Assert(w.Economy.TotalMealsServed > 0f, $"Expected positive meals served, got {w.Economy.TotalMealsServed}.");

        // Wave 6B: Verify Demolish (50% Steel refund, blocks Core & enemy), Bunker Garrison/Ungarrison, and v4 QueueSlot1..3 + CriticalExposureSeconds round-trip.
        EntityId coreId = w.FindBuildingAtTile(0, 0, 1);
        Assert(!w.DemolishBuildingImmediate(coreId), "Demolish must refuse ExpeditionCore.");
        EntityId bnk = w.SpawnBuilding(-24, -16, (ushort)VisualKind.BuildingBunker, districtId: 0, factionId: 0);
        EntityId gSol = w.SpawnCitizen(-23f, -15f, CitizenClass.Soldier);
        w.CitizenRoutines.Add(gSol, new CitizenRoutineComponent { HomeEntity = coreId, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
        w.CombatUnits.Add(gSol, new CombatUnitComponent { FactionId = 0, IsMilitarySelectable = 1, MaxHp = 85f, CurrentHp = 85f, AttackDamage = 11f, AttackRange = 12f, AttackCooldown = 0.8f, Ammo = 24f, MaxAmmo = 24f, Armor = ArmorClass.Light });
        Assert(w.GarrisonBunkerImmediate(bnk), "GarrisonBunkerImmediate must succeed when a nearby Soldier exists.");
        Assert(w.CombatUnits.GetRef(bnk).GarrisonCount >= 1, "Bunker GarrisonCount must increment.");
        Assert(w.UngarrisonBunkerImmediate(bnk), "UngarrisonBunkerImmediate must succeed.");
        float stPre = w.Economy.Steel;
        Assert(w.DemolishBuildingImmediate(bnk), "Demolish must succeed on player bunker.");
        Assert(w.Economy.Steel >= stPre + 9.9f, "Demolish must refund 50% of bunker Steel (10).");

        // Seed non-zero QueueSlot1..3 and CriticalExposureSeconds for v4 persistence assertion
        EntityId dfTest = w.SpawnBuilding(24, -8, (ushort)VisualKind.BuildingDualFactory, districtId: 0, factionId: 0);
        w.DualFactories.GetRef(dfTest).QueueCount = 3;
        w.DualFactories.GetRef(dfTest).QueuedUnitKind = (byte)VisualKind.VehicleHalfTrack;
        w.DualFactories.GetRef(dfTest).QueueSlot1 = (byte)VisualKind.VehicleMediumTank;
        w.DualFactories.GetRef(dfTest).QueueSlot2 = (byte)VisualKind.VehicleArtillery;
        w.DualFactories.GetRef(dfTest).QueueSlot3 = 0;
        EntityId cit0 = w.CitizenRoutines.Entities[0];
        w.CitizenRoutines.GetRef(cit0).CriticalExposureSeconds = 42.5f;

        byte[] saveBytes = SimSaveSerializer.SaveToBytes(w);
        ulong h0 = w.ComputeStateHash();
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(saveBytes);
        Assert(loaded.ComputeStateHash() == h0, $"10-day soak v4 save/load hash mismatch at tick {w.Clock.Tick}.");
        Assert(loaded.DualFactories.GetRef(dfTest).QueueSlot1 == (byte)VisualKind.VehicleMediumTank
            && loaded.DualFactories.GetRef(dfTest).QueueSlot2 == (byte)VisualKind.VehicleArtillery,
            "v4 must preserve DualFactory QueueSlot1..3.");
        Assert(MathF.Abs(loaded.CitizenRoutines.GetRef(cit0).CriticalExposureSeconds - 42.5f) < 0.01f,
            "v4 must preserve CriticalExposureSeconds.");
        // 60-tick post-load deterministic continuation parity
        w.StepFixedTicks(60);
        loaded.StepFixedTicks(60);
        Assert(loaded.ComputeStateHash() == w.ComputeStateHash(), "10-day soak post-load 60-tick continuation diverged.");
        Console.WriteLine($"WAVE5_SOAK_10DAY ticks={w.Clock.Tick} day={w.Clock.DayNumber} bld={w.Buildings.Count} cit={w.Citizens.Count} dsl={w.Economy.TotalDieselProduced:F0} meals={w.Economy.TotalMealsServed:F0} saveKB={saveBytes.Length / 1024} hash=0x{h0:X16}");
    }

    private static uint ComputeTestCrc32(ReadOnlySpan<byte> data)
    {
        uint crc = 0xFFFFFFFFU;
        for (int i = 0; i < data.Length; i++)
        {
            crc ^= data[i];
            for (int b = 0; b < 8; b++)
            {
                uint mask = (uint)-(int)(crc & 1U);
                crc = (crc >> 1) ^ (0xEDB88320U & mask);
            }
        }
        return ~crc;
    }

    private static byte[] AppendCrc32(byte[] body)
    {
        uint crc = ComputeTestCrc32(body);
        byte[] outBuf = new byte[body.Length + 4];
        Array.Copy(body, 0, outBuf, 0, body.Length);
        outBuf[body.Length] = (byte)(crc & 0xFF);
        outBuf[body.Length + 1] = (byte)((crc >> 8) & 0xFF);
        outBuf[body.Length + 2] = (byte)((crc >> 16) & 0xFF);
        outBuf[body.Length + 3] = (byte)((crc >> 24) & 0xFF);
        return outBuf;
    }

    private static byte[] BuildLegacyV1OrV2SaveFixture(ushort version)
    {
        using MemoryStream ms = new(8192);
        using BinaryWriter bw = new(ms);
        bool isV2 = version == 2;
        const uint magic = 0x56534343U;
        bw.Write(magic);
        bw.Write(version);
        if (isV2) bw.Write((byte)0x07); // M1|M2|M3
        bw.Write(0x20260011UL); // seed
        if (!isV2) { bw.Write((byte)1); bw.Write((byte)1); bw.Write((byte)1); } // m1,m2,m3
        // Clock + ambient + rng
        bw.Write(120L); // tick
        bw.Write((byte)SimSpeed.Normal1x);
        bw.Write(0.0);
        bw.Write(-22.5f);
        bw.Write(0xABCDEF1234567890UL);
        // Minimal EntityRegistry: nextIndex=2, aliveCount=1, cap=16 (slot 1 alive, gen 1)
        bw.Write(2); bw.Write(1); bw.Write(16);
        for (int i = 0; i < 16; i++)
        {
            ushort g = i == 1 ? (ushort)1 : (ushort)0;
            if (isV2) bw.Write(g); else bw.Write((byte)g);
        }
        for (int i = 0; i < 16; i++) bw.Write(i == 1 ? (byte)1 : (byte)0);
        bw.Write(0); // freeCount
        // 1 chunk (0,0) with Oil=120, Ore=80, Chem=40
        bw.Write(1);
        bw.Write(0); bw.Write(0);
        bw.Write((ushort)120); bw.Write((ushort)80); bw.Write((ushort)40);
        if (isV2)
        {
            bw.Write((byte)0); // dirtyThermal
            bw.Write((byte)1); // isPopulated
            // RLE all-zero byte planes: 4096 = 0xFF (ushort 4096) 0x00
            for (int p = 0; p < 5; p++) { bw.Write((byte)0xFF); bw.Write((ushort)SimConstants.ChunkCellCount); bw.Write((byte)0); }
            // RLE floats: 4096 x -22.5f -> 0x01 (count=4096? WriteRleFloats: 0xFF + ushort + float)
            bw.Write((byte)0xFF); bw.Write((ushort)SimConstants.ChunkCellCount); bw.Write(-22.5f);
            for (int p = 0; p < 3; p++) { bw.Write((byte)0xFF); bw.Write((ushort)SimConstants.ChunkCellCount); bw.Write((byte)0); }
        }
        else
        {
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) { bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0); }
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bw.Write(-22.5f);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) { bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0); }
            bw.Write((byte)0); // dirtyThermal
        }
        uint ent1 = EntityId.FromParts(1, 1).Raw;
        // Transforms (1)
        bw.Write(1); bw.Write(ent1); bw.Write(0f); bw.Write(0f); bw.Write(0f); bw.Write(0f); bw.Write((byte)0);
        // Buildings (1: ExpeditionCore)
        bw.Write(1); bw.Write(ent1); bw.Write((ushort)VisualKind.BuildingExpeditionCore); bw.Write(0); bw.Write((byte)0);
        bw.Write((byte)BuildingFlags.Operational); bw.Write(500f); bw.Write(500f); bw.Write((byte)IntegrityBand.Intact);
        if (isV2) bw.Write(0f);
        // HeatEmitters, Citizens, DieselReservoirs, ShiftSchedules, GreenhouseThermals, Canteens, OilWells, Valves, PipeNodes, Housings, CitizenRoutines, Vehicles, ChemicalPlants, Hospitals, TrainingCenters, CitizenProfiles (all 0)
        for (int p = 0; p < 16; p++) bw.Write(0);
        // ClimateState
        bw.Write((byte)1); bw.Write((byte)0); bw.Write((byte)ThermalTier.ModerateCold); bw.Write(0.95f); bw.Write(0.01f);
        bw.Write(2); bw.Write((byte)0); bw.Write(36f); bw.Write((byte)0);
        // DistrictPolicies (8)
        bw.Write(8);
        for (int i = 0; i < 8; i++)
        {
            bw.Write(i); bw.Write((byte)0); bw.Write((byte)LogisticsPriority.Normal); bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0);
        }
        // CityEconomyState
        bw.Write(185f); bw.Write(60f); bw.Write(120f); bw.Write(10f); bw.Write(40f); bw.Write(25f); bw.Write(15f); bw.Write(5f);
        bw.Write(12f); bw.Write(4f); bw.Write(8f); bw.Write(2f); bw.Write(1f); bw.Write(5f); bw.Write(0); bw.Write(0); bw.Write(0); bw.Write(0); bw.Write(0);
        bw.Write(82f); bw.Write(0f);
        for (int k = 0; k < 11; k++) bw.Write(0);
        for (int k = 0; k < 4; k++) bw.Write((sbyte)0);
        if (isV2) { for (int k = 0; k < 5; k++) bw.Write(0f); }
        bw.Write(0); // AlertCount
        for (int k = 0; k < 16; k++) bw.Write(0); // ThoughtHistogram
        // Rubbles, ChemicalFires, CombatUnits, DualFactories
        for (int p = 0; p < 4; p++) bw.Write(0);
        // M3 economy tail (9 bytes) + 5 ints (20 bytes) + Milestones (5 bytes + 6 ints = 29 bytes) = 58 bytes exact
        bw.Write(20f); bw.Write(2f); bw.Write((sbyte)0);
        bw.Write(0); bw.Write(0); bw.Write(0); bw.Write(0); bw.Write(0);
        bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0); bw.Write((byte)0);
        bw.Write(0); bw.Write(0); bw.Write(0); bw.Write(0); bw.Write(0); bw.Write(0);
        return ms.ToArray();
    }

    private static void TestWave5LegacyV1V2V3SaveMigrationAndCorruptFuzz()
    {
        SimulationWorld w = new(0x20260511UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        w.PopulateM5FrontierWarScenario();
        w.StepFixedTicks(60);

        byte[] v4 = SimSaveSerializer.SaveToBytes(w);
        ulong h0 = w.ComputeStateHash();
        SimulationWorld reloaded = SimSaveSerializer.LoadFromBytes(v4);
        long v4Tick = reloaded.Clock.Tick;
        int v4BldCount = reloaded.Buildings.Count;
        Assert(reloaded.ComputeStateHash() == h0, "Mid-campaign v4 save/load hash mismatch.");
        // Continuation replay parity (60 ticks post-load must remain bit-exact!)
        w.StepFixedTicks(60);
        reloaded.StepFixedTicks(60);
        Assert(reloaded.ComputeStateHash() == w.ComputeStateHash(), "Post-load continuation replay diverged.");

        // 1. Genuine binary v1 migration fixture + 60-tick continuation parity
        byte[] v1Fix = BuildLegacyV1OrV2SaveFixture(1);
        SimulationWorld v1Loaded = SimSaveSerializer.LoadFromBytes(v1Fix);
        Assert(v1Loaded.Clock.Tick == 120 && MathF.Abs(v1Loaded.AmbientTempC - (-22.5f)) < 0.001f && v1Loaded.Buildings.Count == 1,
            "Genuine binary v1 migration failed to restore state.");
        SimulationWorld v1Ref = SimSaveSerializer.LoadFromBytes(v1Fix);
        v1Loaded.StepFixedTicks(60);
        v1Ref.StepFixedTicks(60);
        Assert(v1Loaded.ComputeStateHash() == v1Ref.ComputeStateHash(), "v1 post-load 60-tick continuation diverged.");

        // 2. Genuine binary v2 migration fixture + 60-tick continuation parity
        byte[] v2Fix = BuildLegacyV1OrV2SaveFixture(2);
        SimulationWorld v2Loaded = SimSaveSerializer.LoadFromBytes(v2Fix);
        Assert(v2Loaded.Clock.Tick == 120 && MathF.Abs(v2Loaded.Economy.Steel - 185f) < 0.01f && v2Loaded.Buildings.Count == 1,
            "Genuine binary v2 migration failed to restore state.");
        SimulationWorld v2Ref = SimSaveSerializer.LoadFromBytes(v2Fix);
        v2Loaded.StepFixedTicks(60);
        v2Ref.StepFixedTicks(60);
        Assert(v2Loaded.ComputeStateHash() == v2Ref.ComputeStateHash(), "v2 post-load 60-tick continuation diverged.");

        // 3. Genuine binary v3 migration fixture (exact v4 body sliced before CCW4 footer + patched version=3 + valid CRC32)
        int w4Pos = -1;
        for (int i = v4.Length - 8; i >= 20; i--)
        {
            if (v4[i] == (byte)'C' && v4[i + 1] == (byte)'C' && v4[i + 2] == (byte)'W' && v4[i + 3] == (byte)'4')
            {
                w4Pos = i;
                break;
            }
        }
        Assert(w4Pos > 20, "Failed to locate CCW4 tag inside v4 payload.");
        byte[] v3Body = new byte[w4Pos];
        Array.Copy(v4, 0, v3Body, 0, w4Pos);
        v3Body[4] = 3; v3Body[5] = 0;
        byte[] v3Fix = AppendCrc32(v3Body);
        SimulationWorld v3Loaded = SimSaveSerializer.LoadFromBytes(v3Fix);
        Assert(v3Loaded.Buildings.Count == v4BldCount && v3Loaded.Clock.Tick == v4Tick,
            "Genuine binary v3 migration mismatch.");
        SimulationWorld v3Ref = SimSaveSerializer.LoadFromBytes(v3Fix);
        v3Loaded.StepFixedTicks(60);
        v3Ref.StepFixedTicks(60);
        Assert(v3Loaded.ComputeStateHash() == v3Ref.ComputeStateHash(), "v3 post-load 60-tick continuation diverged.");

        // 4. Valid-CRC32 semantic corruption fuzzer (10 explicit bounds/NaN/enum/duplicate/truncation attacks)
        int semRejected = 0;
        byte[] MutateV4WithValidCrc(Action<byte[]> mut)
        {
            byte[] body = new byte[v4.Length - 4];
            Array.Copy(v4, 0, body, 0, body.Length);
            mut(body);
            return AppendCrc32(body);
        }
        static void WriteInt32LE(byte[] buf, int off, int val)
        {
            uint u = (uint)val;
            buf[off] = (byte)(u & 0xFF); buf[off + 1] = (byte)((u >> 8) & 0xFF);
            buf[off + 2] = (byte)((u >> 16) & 0xFF); buf[off + 3] = (byte)((u >> 24) & 0xFF);
        }
        static void WriteInt64LE(byte[] buf, int off, long val)
        {
            ulong u = (ulong)val;
            for (int k = 0; k < 8; k++) buf[off + k] = (byte)((u >> (k * 8)) & 0xFF);
        }
        byte[][] semCases =
        [
            MutateV4WithValidCrc(b => WriteInt64LE(b, 15, -5L)), // invalid negative clock tick
            MutateV4WithValidCrc(b => WriteInt32LE(b, 32, BitConverter.SingleToInt32Bits(float.NaN))), // NaN AmbientTempC (offset: 4+2+1+8+8+1+8 = 32)
            MutateV4WithValidCrc(b => WriteInt32LE(b, 32, BitConverter.SingleToInt32Bits(float.PositiveInfinity))), // +Inf AmbientTempC
            MutateV4WithValidCrc(b => WriteInt32LE(b, 52, 5_000_000)), // OOM EntityRegistry cap=5M (offset: 4+2+1+8+8+1+8+4+8+4+4 = 52)
            MutateV4WithValidCrc(b => { b[15 + 8] = 99; }), // Invalid SimSpeed byte = 99
            MutateV4WithValidCrc(b => { b[w4Pos + 4] = 9; }), // Invalid v4 Difficulty enum = 9
            MutateV4WithValidCrc(b => { b[w4Pos + 5] = 9; }), // Invalid v4 GameMode enum = 9
            MutateV4WithValidCrc(b => WriteInt32LE(b, w4Pos + 9, -10)), // Negative TotalCitizensDied
            AppendCrc32(v4[..(v4.Length - 16)]), // Truncated v4 CitizenRoutine/FactionDiplomacy with valid CRC32
            AppendCrc32(v3Body[..^1]), // Truncated v3 body with valid CRC32
        ];
        for (int i = 0; i < semCases.Length; i++)
        {
            bool threw = false;
            try { _ = SimSaveSerializer.LoadFromBytes(semCases[i]); }
            catch (InvalidDataException) { threw = true; }
            if (threw) semRejected++;
        }
        Assert(semRejected == semCases.Length, $"Valid-CRC semantic fuzzer must reject all {semCases.Length} cases (got {semRejected}).");

        // 5. 30-case corrupt-save framing fuzzer (bad magic, bad version, bad CRC, truncations, trailing garbage, bit flips)
        int rejected = 0;
        byte[][] badCases = new byte[30][];
        for (int i = 0; i < 30; i++)
        {
            byte[] c = (byte[])v4.Clone();
            if (i == 0) c[0] ^= 0xFF;
            else if (i == 1) c[4] = 99;
            else if (i == 2) c[c.Length - 1] ^= 0x55;
            else if (i == 3) c = c[..Math.Min(12, c.Length)];
            else if (i == 4) c = c[..(c.Length / 2)];
            else if (i == 5) c = c[..(c.Length - 1)];
            else if (i == 6) { Array.Resize(ref c, c.Length + 8); c[^1] = 0x42; }
            else if (i == 7) c = Array.Empty<byte>();
            else if (i == 8) c = new byte[] { (byte)'C', (byte)'C', (byte)'S', (byte)'V', 1, 0, 0, 0 };
            else if (i == 9) c = new byte[] { (byte)'C', (byte)'C', (byte)'S', (byte)'V', 2, 0, 0, 0 };
            else if (i == 10) c = new byte[] { (byte)'C', (byte)'C', (byte)'S', (byte)'V', 3, 0, 0, 0 };
            else
            {
                int flipIdx = Math.Min(c.Length - 1, (i * 37) % c.Length);
                c[flipIdx] ^= 0xA5;
            }
            badCases[i] = c;
        }
        for (int i = 0; i < badCases.Length; i++)
        {
            bool threw = false;
            try { _ = SimSaveSerializer.LoadFromBytes(badCases[i]); }
            catch { threw = true; }
            if (threw) rejected++;
        }
        Assert(rejected == 30, $"Corrupt save fuzzer must reject all 30/30 malformed payloads (rejected={rejected}).");
        Console.WriteLine($"WAVE5_FUZZ_OK framing={rejected}/30 semantic_crc={semRejected}/{semCases.Length} v1v2v3_migrated=ok v4_replay_hash=0x{w.ComputeStateHash():X16}");
    }

    private static void TestWave5LocalizationAllowlistAndPlatformSafety()
    {
        // Localization allowlist, control-char scrub, length cap & reset verification
        string poison = "EVIL_KEY\tInjected\nSIM_DAY_PREFIX\tX\u0001\u0002\nSIM_SHIFT_DAY\t" + new string('A', 400) + "\n";
        int applied = ColdCrank.Simulation.Data.LocalizationTable.ApplyUtf8TabSeparated(System.Text.Encoding.UTF8.GetBytes(poison));
        Assert(applied == 2, $"Allowlist must accept only 2 known keys, got {applied}.");
        Assert(ColdCrank.Simulation.Data.LocalizationTable.Get("EVIL_KEY") == "EVIL_KEY", "Unknown key must never enter override table.");
        Assert(ColdCrank.Simulation.Data.LocalizationTable.Get("SIM_DAY_PREFIX") == "X", "Control chars must be scrubbed.");
        Assert(ColdCrank.Simulation.Data.LocalizationTable.Get("SIM_SHIFT_DAY").Length == 256, "Oversized override must cap at 256 chars.");
        ColdCrank.Simulation.Data.LocalizationTable.ResetToEnglish();
        Assert(ColdCrank.Simulation.Data.LocalizationTable.Get("SIM_DAY_PREFIX") == "D", "ResetToEnglish must restore defaults.");
    }

    private static void TestWave6DHardeningRegressions()
    {
        // 1. Ironman distinct difficulty (-6C temp offset vs Standard 0C / Harsh -4C, and 0.65x starting resources)
        SimulationWorld stdW = new(20260604UL);
        stdW.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        SimulationWorld harshW = new(20260604UL);
        harshW.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Harsh);
        SimulationWorld ironW = new(20260604UL);
        ironW.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Ironman);
        Assert(ironW.Economy.Steel < harshW.Economy.Steel && harshW.Economy.Steel < stdW.Economy.Steel,
            $"Difficulty starting Steel must descend (std={stdW.Economy.Steel}, harsh={harshW.Economy.Steel}, iron={ironW.Economy.Steel}).");
        Assert(ironW.AmbientTempC < harshW.AmbientTempC - 1.5f && harshW.AmbientTempC < stdW.AmbientTempC - 3.5f,
            $"Difficulty temp offsets must descend (std={stdW.AmbientTempC}, harsh={harshW.AmbientTempC}, iron={ironW.AmbientTempC}).");

        // 2. PipelineNetworkGraph: sub-2L Additive must NOT vaporize & rival FactionId != 0 must stay isolated
        SimulationWorld pw = new(20260605UL, enableM2: true);
        EntityId addTank = pw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingReserveTank, 0, factionId: 0);
        ref DieselReservoir tRes = ref pw.DieselReservoirs.GetRef(addTank);
        tRes.Fluid = FluidType.AdditiveDiesel;
        tRes.CurrentVolume = 1.2f;
        tRes.MaxVolume = 180f;
        pw.SpawnBuilding(2, 0, (ushort)VisualKind.BuildingValve, 0, factionId: 2); // rival valve
        ColdCrank.Simulation.Networks.PipelineNetworkGraph graph = new();
        graph.RefreshTopology(pw);
        Assert(!graph.IsEntityConnectedToAnyBuildingDef(pw, addTank, (ushort)VisualKind.BuildingValve, (ushort)VisualKind.BuildingValve),
            "Rival FactionId != 0 valve must never connect to player pipe network.");
        EntityId pValve = pw.SpawnBuilding(4, 0, (ushort)VisualKind.BuildingValve, 0, factionId: 0); // player valve
        pw.Valves.GetRef(pValve).InjectedFluid = FluidType.AdditiveDiesel;
        EntityId gelPipe = pw.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingPipe, 0, factionId: 0);
        pw.PipeNodes.GetRef(gelPipe).IsGelified = 1;
        pw.PipeNodes.GetRef(gelPipe).CurrentFluid = FluidType.CommonDiesel;
        pw.DistrictPolicies[0].BlizzardProtocol = BlizzardProtocol.AutoInjectAdditive;
        pw.Commands.Enqueue(SimCommand.SetAmbientTemp(-45f));
        graph.RefreshTopology(pw);
        Assert(graph.IsEntityConnectedToAnyBuildingDef(pw, addTank, (ushort)VisualKind.BuildingValve, (ushort)VisualKind.BuildingValve),
            "Player tank and player valve within Manhattan <= 8 must connect.");
        pw.StepRealTime(0.2);
        Assert(pw.DieselReservoirs.GetRef(addTank).CurrentVolume > 1.1f && pw.PipeNodes.GetRef(gelPipe).IsGelified == 1,
            $"Sub-2L Additive reserve vaporized without purging (vol={pw.DieselReservoirs.GetRef(addTank).CurrentVolume}, gel={pw.PipeNodes.GetRef(gelPipe).IsGelified}).");
        // Positive control: 2.1L Additive DOES execute Pass 0.5 purge, spend 2.0L, and thaw the gelified pipe.
        pw.DieselReservoirs.GetRef(addTank).CurrentVolume = 2.1f;
        pw.StepRealTime(0.2);
        Assert(pw.PipeNodes.GetRef(gelPipe).IsGelified == 0 && pw.DieselReservoirs.GetRef(addTank).CurrentVolume < 0.2f,
            $"Pass 0.5 positive control failed (vol={pw.DieselReservoirs.GetRef(addTank).CurrentVolume}, gel={pw.PipeNodes.GetRef(gelPipe).IsGelified}).");

        // 3. Bunker garrison parks the REAL citizen entity (preserves HP, Class, IsMilitia — zero infinite heal/promotion)
        SimulationWorld bw = new(20260606UL, enableM3: true);
        EntityId bnk = bw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBunker, 0, factionId: 0);
        EntityId mil = bw.SpawnCitizen(2.0f, 0.0f, CitizenClass.Worker, isMilitia: true);
        bw.Citizens.GetRef(mil).Health = 42.5f;
        Assert(bw.GarrisonBunkerImmediate(bnk), "GarrisonBunkerImmediate must park nearby Militia.");
        Assert(bw.CitizenRoutines.GetRef(mil).Phase == RoutinePhase.Garrisoned, "Garrisoned citizen must enter RoutinePhase.Garrisoned.");
        Assert(bw.UngarrisonBunkerImmediate(bnk), "UngarrisonBunkerImmediate must release parked Militia.");
        Assert(bw.Citizens.GetRef(mil).IsMilitia == 1 && bw.Citizens.GetRef(mil).Class == CitizenClass.Worker,
            "Ungarrison must preserve real citizen Class and IsMilitia (no free promotion).");
        Assert(MathF.Abs(bw.Citizens.GetRef(mil).Health - 42.5f) < 0.01f,
            $"Ungarrison must preserve real citizen HP (got {bw.Citizens.GetRef(mil).Health}).");

        // 4. Dry fuel stalls vehicle engines in Severe Blizzard for ALL fuel types (incl. Additive)
        SimulationWorld fw = new(20260607UL, enableM2: true);
        EntityId ht = fw.SpawnHalfTrack(0f, 0f, factionId: 0);
        ref VehicleComponent eng = ref fw.Vehicles.GetRef(ht);
        eng.Fuel = 0.0f;
        eng.FuelType = FluidType.AdditiveDiesel;
        eng.Active = 1;
        fw.Commands.Enqueue(SimCommand.SetAmbientTemp(-45f));
        fw.StepRealTime(0.2);
        Assert(fw.Vehicles.GetRef(ht).Active == 0, "Fuel-dry engine must stall (Active == 0) in Severe Blizzard even on Additive.");

        // 5. LocalizationTable invalid UTF-8 bytes preserve previous valid override table
        ColdCrank.Simulation.Data.LocalizationTable.ResetToEnglish();
        int ok = ColdCrank.Simulation.Data.LocalizationTable.ApplyUtf8TabSeparated(System.Text.Encoding.UTF8.GetBytes("SIM_DAY_PREFIX\tZ\n"));
        Assert(ok == 1 && ColdCrank.Simulation.Data.LocalizationTable.Get("SIM_DAY_PREFIX") == "Z", "Valid override must apply.");
        int bad = ColdCrank.Simulation.Data.LocalizationTable.ApplyUtf8TabSeparated(new byte[] { 0xFF, 0xFE, 0x09, 0xFF });
        Assert(bad == 0 && ColdCrank.Simulation.Data.LocalizationTable.Get("SIM_DAY_PREFIX") == "Z",
            "Invalid UTF-8 override payload must preserve previous overrides.");
        ColdCrank.Simulation.Data.LocalizationTable.ResetToEnglish();

        // 6. Save serializer enforces 16MB cap and secondary entity ref/count bounds
        bool rejectedOversize = false;
        try { _ = SimSaveSerializer.LoadFromBytes(new byte[(16 * 1024 * 1024) + 1]); }
        catch (InvalidDataException) { rejectedOversize = true; }
        Assert(rejectedOversize, "LoadFromBytes must reject payloads exceeding 16 MB.");
        byte[] valid = SimSaveSerializer.SaveToBytes(bw);
        Assert(valid.Length < 16 * 1024 * 1024, "Test save must stay well under 16 MB.");
        bw.NomadCampEntity = new EntityId(999999u);
        byte[] deadCamp = SimSaveSerializer.SaveToBytes(bw);
        bw.NomadCampEntity = EntityId.None;
        bool rejectedDeadCamp = false;
        try { _ = SimSaveSerializer.LoadFromBytes(deadCamp); }
        catch (InvalidDataException) { rejectedDeadCamp = true; }
        Assert(rejectedDeadCamp, "LoadFromBytes must reject dead NomadCampEntity reference.");
        SimulationWorld sw = new(20260608UL);
        sw.PopulateMinuteZeroExpeditionScenario();
        sw.QueuedTrainCount = 4;
        byte[] badTrain = SimSaveSerializer.SaveToBytes(sw);
        bool threwTrain = false;
        try { _ = SimSaveSerializer.LoadFromBytes(badTrain); }
        catch (InvalidDataException) { threwTrain = true; }
        Assert(threwTrain, "LoadFromBytes must reject QueuedTrainCount > 3.");
    }

    private static void TestWave6FHardeningRegressions()
    {
        // 1. Pass 4 dual-fluid zero-vaporization: Refinery + AdditiveRefinery + ReserveTank(119L Common)
        SimulationWorld fw = new(20260610UL, enableM2: true);
        EntityId refCommon = fw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingRefinery, 0, factionId: 0);
        EntityId tank = fw.SpawnBuilding(4, 0, (ushort)VisualKind.BuildingReserveTank, 0, factionId: 0);
        EntityId refAdd = fw.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingAdditiveRefinery, 0, factionId: 0);
        fw.DieselReservoirs.GetRef(refCommon).Fluid = FluidType.CommonDiesel;
        fw.DieselReservoirs.GetRef(refCommon).CurrentVolume = 40f;
        fw.DieselReservoirs.GetRef(refCommon).MaxVolume = 180f;
        fw.DieselReservoirs.GetRef(tank).Fluid = FluidType.CommonDiesel;
        fw.DieselReservoirs.GetRef(tank).CurrentVolume = 119f;
        fw.DieselReservoirs.GetRef(tank).MaxVolume = 180f;
        fw.DieselReservoirs.GetRef(refAdd).Fluid = FluidType.AdditiveDiesel;
        fw.DieselReservoirs.GetRef(refAdd).CurrentVolume = 25f;
        fw.DieselReservoirs.GetRef(refAdd).MaxVolume = 180f;
        fw.Commands.Enqueue(SimCommand.SetAmbientTemp(-15f));
        float beforeTotal = fw.DieselReservoirs.GetRef(refCommon).CurrentVolume
            + fw.DieselReservoirs.GetRef(tank).CurrentVolume
            + fw.DieselReservoirs.GetRef(refAdd).CurrentVolume;
        fw.StepRealTime(0.4);
        float afterTotal = fw.DieselReservoirs.GetRef(refCommon).CurrentVolume
            + fw.DieselReservoirs.GetRef(tank).CurrentVolume
            + fw.DieselReservoirs.GetRef(refAdd).CurrentVolume;
        Assert(afterTotal >= beforeTotal - 0.5f,
            $"Pass 4 dual-fluid network must not vaporize mixed fluids (before={beforeTotal:F2}, after={afterTotal:F2}).");

        // 2. Bunker collapse evacuates Garrisoned citizens cleanly (alive, Phase != Garrisoned)
        SimulationWorld bw = new(20260611UL, enableM3: true);
        EntityId bnk = bw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBunker, 0, factionId: 0);
        EntityId mil = bw.SpawnCitizen(2.0f, 0.0f, CitizenClass.Soldier, isMilitia: false);
        Assert(bw.GarrisonBunkerImmediate(bnk), "GarrisonBunkerImmediate must park Soldier.");
        Assert(bw.CitizenRoutines.GetRef(mil).Phase == RoutinePhase.Garrisoned, "Soldier must be Garrisoned.");
        CombatAndDestructionSystem.CollapseBuildingIntoRuin(bw, bnk);
        Assert(bw.Entities.IsAlive(mil) && bw.CitizenRoutines.GetRef(mil).Phase != RoutinePhase.Garrisoned,
            "Collapsing a garrisoned bunker must evacuate citizens alive with Phase != Garrisoned.");

        // 3. Hospital admission, workforce assignment, and StepCombatUnits skip Garrisoned citizens
        SimulationWorld gw = new(20260612UL, enableM3: true);
        EntityId bnk2 = gw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBunker, 0, factionId: 0);
        EntityId hosp = gw.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingHospital, 0, factionId: 0);
        EntityId foundry = gw.SpawnBuilding(-8, 0, (ushort)VisualKind.BuildingSteelFoundry, 0, factionId: 0);
        EntityId garSol = gw.SpawnCitizen(2.0f, 0.0f, CitizenClass.Soldier, isMilitia: false);
        Assert(gw.GarrisonBunkerImmediate(bnk2), "Soldier must garrison bunker 2.");
        gw.Citizens.GetRef(garSol).BodyTemp = 28.0f;
        gw.Citizens.GetRef(garSol).Health = 35.0f;
        gw.CitizenRoutines.GetRef(garSol).ColdState = ColdStage.SevereHypothermia;
        gw.StepRealTime(1.0);
        Assert(gw.CitizenRoutines.GetRef(garSol).Phase == RoutinePhase.Garrisoned
            && gw.Hospitals.GetRef(hosp).OccupiedBeds == 0
            && gw.ShiftSchedules.GetRef(foundry).PresentWorkers == 0,
            $"Hospital/workforce/combat must skip Garrisoned citizen (phase={gw.CitizenRoutines.GetRef(garSol).Phase}, beds={gw.Hospitals.GetRef(hosp).OccupiedBeds}).");

        // 4. Nomad Camp collapse awards physical bounty (+45 Steel / +25 Additive into tank), clears camp, subjugates Nomads & stops ghost raids
        SimulationWorld nw = new(20260613UL, enableM3: true, enableM5: true);
        EntityId pTank = nw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingReserveTank, 0, factionId: 0);
        nw.DieselReservoirs.GetRef(pTank).CurrentVolume = 0f;
        nw.DieselReservoirs.GetRef(pTank).Fluid = FluidType.AdditiveDiesel;
        EntityId camp = nw.SpawnBuilding(20, 0, (ushort)VisualKind.BuildingRivalOutpost, 0, factionId: 1);
        nw.NomadCampEntity = camp;
        nw.FactionDiplomacy[1].OutpostEntity = camp;
        float st0 = nw.Economy.Steel;
        float tv0 = nw.DieselReservoirs.GetRef(pTank).CurrentVolume;
        CombatAndDestructionSystem.CollapseBuildingIntoRuin(nw, camp);
        Assert(!nw.NomadCampEntity.IsValid && !nw.FactionDiplomacy[1].OutpostEntity.IsValid, "Collapsing Nomad camp must clear NomadCampEntity and OutpostEntity.");
        Assert(nw.FactionDiplomacy[1].Status == DiplomacyStatus.Subjugated, "Collapsing Nomad camp must mark Nomads Subjugated.");
        Assert(nw.Economy.Steel >= st0 + 44.5f && nw.DieselReservoirs.GetRef(pTank).CurrentVolume >= tv0 + 24.5f && nw.DieselReservoirs.GetRef(pTank).Fluid == FluidType.AdditiveDiesel,
            $"Nomad camp collapse must deposit physical +25 Additive into player tank (dSteel={nw.Economy.Steel - st0:F1}, dTank={nw.DieselReservoirs.GetRef(pTank).CurrentVolume - tv0:F1}).");
        int vehBeforeGhost = nw.Vehicles.Count;
        RivalNomadAISystem.SpawnEscalatedRaidWave(nw);
        Assert(nw.Vehicles.Count == vehBeforeGhost, "Subjugated Nomads must not spawn ghost raid waves.");

        // 5. QueueVehicleProductionImmediate bool return + TrainStation 50% queued-train refund
        SimulationWorld tw = new(20260614UL, enableM5: true);
        EntityId sta = tw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingTrainStation, 0, factionId: 0);
        tw.Economy.Steel = 200f;
        Assert(!tw.QueueVehicleProductionImmediate(EntityId.None, (byte)VisualKind.VehicleArmoredTrain),
            "QueueVehicleProductionImmediate must return false for invalid entity.");
        Assert(tw.QueueVehicleProductionImmediate(sta, (byte)VisualKind.VehicleArmoredTrain),
            "QueueVehicleProductionImmediate must return true when Steel >= 120.");
        Assert(!tw.QueueVehicleProductionImmediate(sta, (byte)VisualKind.VehicleArmoredTrain),
            "QueueVehicleProductionImmediate must return false when remaining Steel (80) < 120.");
        float preDem = tw.Economy.Steel;
        Assert(tw.DemolishBuildingImmediate(sta), "Demolishing player TrainStation must succeed.");
        Assert(tw.Economy.Steel >= preDem + 60f,
            $"Demolishing TrainStation with 1 queued train must refund at least 60 Steel train refund (dSteel={tw.Economy.Steel - preDem:F1}).");
    }

    private static void TestWave6HHardeningRegressions()
    {
        // 1. Enemy-faction command rejection (valves, shift, alarm, retool, district assign, additive toggle)
        SimulationWorld fw = new(20260620UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true);
        EntityId ev = fw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingValve, districtId: 0, factionId: 2);
        EntityId edf = fw.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingDualFactory, districtId: 0, factionId: 2);
        fw.Commands.Enqueue(SimCommand.ToggleValveOpen((int)ev.Raw, false));
        fw.Commands.Enqueue(SimCommand.SetValveFluid((int)ev.Raw, 1));
        fw.Commands.Enqueue(SimCommand.SetBuildingShiftMode((int)edf.Raw, 3));
        fw.Commands.Enqueue(SimCommand.ToggleDualFactoryRetool((int)edf.Raw));
        fw.Commands.Enqueue(SimCommand.SetDistrictAlarm(0, true));
        fw.Commands.Enqueue(SimCommand.AssignBuildingDistrict((int)ev.Raw, 3));
        fw.SetDistrictAdditiveDiesel(0, true);
        fw.StepFixedTicks(1);
        Assert(fw.Valves.GetRef(ev).IsOpen == 1 && fw.Valves.GetRef(ev).InjectedFluid == FluidType.CommonDiesel, "Enemy valve must ignore player commands.");
        Assert(fw.DualFactories.GetRef(edf).IsRetooling == 0 && fw.Buildings.GetRef(ev).DistrictId == 0, "Enemy buildings must ignore player retool/district commands.");
        Assert((fw.Buildings.GetRef(ev).Flags & (BuildingFlags.UnderLocalAlarm | BuildingFlags.UsesAdditiveDiesel)) == 0, "Enemy buildings must ignore district alarm/additive flags.");

        // 2. SimSaveSerializer rejects non-citizen TraineeEntity (building EntityId)
        SimulationWorld sw = new(20260621UL, enableM2: true);
        EntityId sch = sw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingTechSchool, 0, factionId: 0);
        EntityId fakeBld = sw.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingHousing, 0, factionId: 0);
        sw.TrainingCenters.GetRef(sch).TraineeEntity = fakeBld;
        bool rejected = false;
        try
        {
            byte[] bad = SimSaveSerializer.SaveToBytes(sw);
            _ = SimSaveSerializer.LoadFromBytes(bad);
        }
        catch (InvalidDataException)
        {
            rejected = true;
        }
        Assert(rejected, "SimSaveSerializer must reject TrainingCenter.TraineeEntity pointing to a building.");

        // 3. ToggleEmergencyMilitia demob releases garrisoned militia & mob skips Hospitalized/Training/Garrisoned
        SimulationWorld mw = new(20260622UL, enableM3: true);
        EntityId bnk = mw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBunker, 0, factionId: 0);
        EntityId hosp = mw.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingHospital, 0, factionId: 0);
        EntityId wHosp = mw.SpawnCitizen(8f, 0f, CitizenClass.Worker);
        mw.CitizenRoutines.Add(wHosp, new CitizenRoutineComponent { HomeEntity = bnk, HospitalEntity = hosp, Phase = RoutinePhase.Hospitalized });
        EntityId wMob = mw.SpawnCitizen(2f, 0f, CitizenClass.Worker);
        mw.CitizenRoutines.Add(wMob, new CitizenRoutineComponent { HomeEntity = bnk, Phase = RoutinePhase.AtHome });
        mw.ToggleEmergencyMilitia();
        Assert(mw.Citizens.GetRef(wHosp).IsMilitia == 0 && mw.Citizens.GetRef(wMob).IsMilitia == 1, "Militia mobilization must skip hospitalized workers.");
        Assert(mw.GarrisonBunkerImmediate(bnk) && mw.CombatUnits.GetRef(bnk).GarrisonCount == 1, "Militia must garrison bunker.");
        mw.ToggleEmergencyMilitia();
        Assert(mw.CitizenRoutines.GetRef(wMob).Phase != RoutinePhase.Garrisoned && mw.CombatUnits.GetRef(bnk).GarrisonCount == 0,
            "Demobilizing militia must release garrisoned workers and decrement GarrisonCount.");

        // 4. Minute-0 starting 60 RawFood survives Tick 1 (stored physically in Core OutputBuffer)
        SimulationWorld m0 = new(20260623UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        m0.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        m0.StepFixedTicks(1);
        Assert(m0.Economy.RawFood >= 59.5f, $"Minute-0 starting 60 RawFood must survive Tick 1 (got {m0.Economy.RawFood:F2}).");

        // 5. IssueDiplomacyAction rejects Subjugated / ruined-outpost factions
        SimulationWorld dw = new(20260624UL, enableM5: true);
        dw.PopulateM5FrontierWarScenario();
        dw.Economy.Steel = 500f; dw.Economy.Chemicals = 200f;
        dw.FactionDiplomacy[1].Status = DiplomacyStatus.Subjugated;
        Assert(!M5WarfareAndDiplomacySystem.IssueDiplomacyAction(dw, 1, 1), "Subjugated faction must reject diplomacy deals.");
        if (dw.FactionDiplomacy[2].OutpostEntity.IsValid)
            CombatAndDestructionSystem.CollapseBuildingIntoRuin(dw, dw.FactionDiplomacy[2].OutpostEntity);
        Assert(!M5WarfareAndDiplomacySystem.IssueDiplomacyAction(dw, 2, 2), "Destroyed outpost faction must reject diplomacy deals.");

        // 6. Expedition anti-exploit: player-placed Refinery/Boiler/Canteen/SnowplowGarage start empty with 0 free Snowplows
        SimulationWorld ew = new(20260625UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        ew.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        ew.Economy.Steel = 400f;
        int vehPre = ew.Vehicles.Count;
        ew.Commands.Enqueue(SimCommand.PlaceBuilding(-8, -8, (ushort)VisualKind.BuildingRefinery));
        ew.Commands.Enqueue(SimCommand.PlaceBuilding(0, -8, (ushort)VisualKind.BuildingBoiler));
        ew.Commands.Enqueue(SimCommand.PlaceBuilding(0, 8, (ushort)VisualKind.BuildingCanteen));
        ew.Commands.Enqueue(SimCommand.PlaceBuilding(8, -8, (ushort)VisualKind.BuildingSnowplowGarage));
        ew.StepFixedTicks(1);
        EntityId pRef = ew.FindBuildingAtTile(-8, -8, 1);
        EntityId pBlr = ew.FindBuildingAtTile(0, -8, 1);
        EntityId pCnt = ew.FindBuildingAtTile(0, 8, 1);
        EntityId pGar = ew.FindBuildingAtTile(8, -8, 1);
        Assert(pRef.IsValid && ew.DieselReservoirs.GetRef(pRef).CurrentVolume <= 0.01f, "Player-placed Refinery must start with 0 Diesel.");
        Assert(pBlr.IsValid && ew.DieselReservoirs.GetRef(pBlr).CurrentVolume <= 0.01f, "Player-placed Boiler must start with 0 Diesel.");
        Assert(pCnt.IsValid && ew.Canteens.GetRef(pCnt).HotMealsBuffer <= 0.01f, "Player-placed Canteen must start with 0 Hot Meals.");
        Assert(pGar.IsValid && ew.Vehicles.Count == vehPre, "Player-placed SnowplowGarage must not print a free Snowplow in Expedition.");
    }

    private static void TestWave6JHardeningRegressions()
    {
        // 1. CommandQueue hard cap (4096) prevents unbounded growth
        CommandQueue q = new();
        for (int i = 0; i < CommandQueue.MaxQueuedCommands + 64; i++)
        {
            q.Enqueue(SimCommand.SetSpeed(SimSpeed.Normal1x));
        }
        Assert(q.Count == CommandQueue.MaxQueuedCommands, $"CommandQueue must cap at {CommandQueue.MaxQueuedCommands} (got {q.Count}).");

        // 2. Deterministic SimMath.SinCos identity & range
        for (int i = -12; i <= 12; i++)
        {
            float ang = i * 0.5235988f;
            SimMath.SinCos(ang, out float s, out float c);
            float r2 = s * s + c * c;
            Assert(MathF.Abs(r2 - 1f) < 0.002f, $"SimMath.SinCos unit circle drifted at {ang}: r2={r2:F5}");
        }

        // 3. Militia cooldown (15s) + ammo refund + HP persistence + Armory check
        SimulationWorld mw = new(20260630UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true);
        mw.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        mw.Economy.Ammo = 10f;
        mw.SpawnBuilding(0, 8, (ushort)VisualKind.BuildingMilitiaArmory, 0, factionId: 0);
        mw.ToggleEmergencyMilitia();
        int mobilized = 0;
        for (int i = 0; i < mw.Citizens.Count; i++)
        {
            EntityId ce = mw.Citizens.Entities[i];
            if (mw.Citizens.GetRef(ce).IsMilitia != 0)
            {
                mobilized++;
                if (mw.CombatUnits.Has(ce)) mw.CombatUnits.GetRef(ce).CurrentHp = mw.CombatUnits.GetRef(ce).MaxHp * 0.5f;
            }
        }
        Assert(mobilized > 0, "ToggleEmergencyMilitia with intact Armory should mobilize workers.");
        mw.ToggleEmergencyMilitia();
        Assert(mw.MilitiaCooldownSeconds >= 14.5f, $"Demob must start 15s militia cooldown (got {mw.MilitiaCooldownSeconds:F2}).");
        Assert(mw.Economy.Ammo >= 9.5f, $"Demob must refund unused militia ammo (got {mw.Economy.Ammo:F2}).");
        mw.ToggleEmergencyMilitia();
        int reMob = 0;
        for (int i = 0; i < mw.Citizens.Count; i++)
        {
            if (mw.Citizens.GetRef(mw.Citizens.Entities[i]).IsMilitia != 0) reMob++;
        }
        Assert(reMob == 0, "Militia mobilization must be blocked during cooldown.");

        // 4. DepositPhysicalAdditiveBounty never leaks into phantom Economy.AdditiveReservePool
        SimulationWorld aw = new(20260631UL, enableM1: true, enableM2: true, enableM5: true);
        aw.PopulateM2BlizzardScenario();
        Assert(aw.Economy.AdditiveReservePool == 0f, "M2 scenario must keep AdditiveReservePool at 0.");
        aw.DepositPhysicalAdditiveBounty(5000f);
        Assert(aw.Economy.AdditiveReservePool == 0f, "Overflow Additive bounty must not create phantom reserve pool.");

        // 5. QueueVehicleProductionImmediate: paid Snowplow at Garage + Tier-3 lock for Tank
        SimulationWorld vw = new(20260632UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true);
        vw.PopulateMinuteZeroExpeditionScenario(DifficultyMode.Standard);
        EntityId gar = vw.SpawnBuilding(-8, 8, (ushort)VisualKind.BuildingSnowplowGarage, 0, factionId: 0);
        vw.Economy.Steel = 200f;
        vw.SpawnCitizen(-8f, 8f, CitizenClass.Driver);
        float s0 = vw.Economy.Steel;
        Assert(vw.QueueVehicleProductionImmediate(gar, (byte)VisualKind.VehicleSnowplow), "Garage must build paid Snowplow when Driver is idle.");
        Assert(MathF.Abs((s0 - vw.Economy.Steel) - 25f) < 0.01f, "Snowplow production must cost exactly 25 Steel.");
        EntityId df = vw.SpawnBuilding(8, -8, (ushort)VisualKind.BuildingDualFactory, 0, factionId: 0);
        Assert(!vw.QueueVehicleProductionImmediate(df, (byte)VisualKind.VehicleMediumTank), "Tank production must enforce Tier 3 unlock.");

        // 6. DispatchEngineerPurge rejects rival faction target
        SimulationWorld pw = new(20260633UL, enableM1: true, enableM2: true);
        EntityId eng = pw.SpawnCitizen(0f, 0f, CitizenClass.Engineer);
        pw.CitizenRoutines.Add(eng, new CitizenRoutineComponent { Phase = RoutinePhase.AtHome });
        EntityId enemyPipe = pw.SpawnBuilding(4, 0, (ushort)VisualKind.BuildingPipe, 0, factionId: 2);
        pw.PipeNodes.GetRef(enemyPipe).IsGelified = 1;
        pw.DispatchEngineerPurge(enemyPipe);
        Assert(pw.CitizenRoutines.GetRef(eng).PurgeTargetEntity != enemyPipe, "Engineer purge must ignore rival faction pipes.");

        // 7. CaptureOutpostIntact rejects non-outpost buildings
        SimulationWorld cw = new(20260634UL, enableM5: true);
        EntityId enemyHouse = cw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing, 0, factionId: 2);
        Assert(!M5WarfareAndDiplomacySystem.CaptureOutpostIntact(cw, enemyHouse), "CaptureOutpostIntact must reject non-outpost buildings.");

        // 8. v4 save round-trip preserves Wave 6J fields & valid-CRC bad fields are rejected
        mw.BlizzardExposureObserved = 1;
        mw.MilitiaCooldownSeconds = 12.5f;
        byte[] okBytes = SimSaveSerializer.SaveToBytes(mw);
        SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(okBytes);
        Assert(loaded.BlizzardExposureObserved == 1 && MathF.Abs(loaded.MilitiaCooldownSeconds - 12.5f) < 0.001f,
            "v4 save round-trip must preserve BlizzardExposureObserved and MilitiaCooldownSeconds.");

        string[] rejectReasons = new[] { "bad_onboarding", "bad_garrison", "bad_housing_occ", "bad_heat_orphan" };
        for (int ri = 0; ri < rejectReasons.Length; ri++)
        {
            SimulationWorld badW = new(20260635UL + (ulong)ri, enableM1: true, enableM2: true, enableM3: true);
            EntityId h = badW.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing, 0, factionId: 0);
            EntityId b = badW.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingBunker, 0, factionId: 0);
            switch (ri)
            {
                case 0: badW.OnboardingStep = 9; break;
                case 1: badW.CombatUnits.GetRef(b).GarrisonCount = 9; break;
                case 2: badW.Housings.GetRef(h).Occupied = (byte)(badW.Housings.GetRef(h).Capacity + 5); break;
                case 3: badW.HeatEmitters.Add(badW.Entities.Create(), new HeatEmitterComponent { HeatOutput = 50f, RadiusTiles = 12, Active = 1 }); break;
            }
            bool threw = false;
            try
            {
                byte[] badBytes = SimSaveSerializer.SaveToBytes(badW);
                _ = SimSaveSerializer.LoadFromBytes(badBytes);
            }
            catch (InvalidDataException) { threw = true; }
            Assert(threw, $"SimSaveSerializer must reject valid-CRC corrupt save case '{rejectReasons[ri]}'.");
        }
    }

    private static void TestWave6LHardeningRegressions()
    {
        // 1. Zero free-resource place/demolish exploit across M8 & Sandbox
        SimulationWorld sb = new(20260640UL, enableM8: true);
        sb.PopulateSandboxMetropolisScenario();
        float sbSteel0 = sb.Economy.Steel;
        EntityId core = sb.FindBuildingAtTile(0, 0, 1);
        Assert(!sb.FindBuildingAtTile(48, 48, 1).IsValid, "Sandbox tile (48,48) must be empty before placement test.");
        sb.EnqueueCommand(SimCommand.PlaceBuilding(48, 48, (ushort)VisualKind.BuildingHousing, districtId: 0));
        sb.StepFixedTicks(1);
        EntityId placed = sb.FindBuildingAtTile(48, 48, 1);
        Assert(placed.IsValid && placed != core, "Sandbox player placement must create housing.");
        Assert(sb.Economy.Steel <= sbSteel0 - 24.9f, $"Sandbox player placement must deduct real Steel (before={sbSteel0:F1}, after={sb.Economy.Steel:F1}).");
        Assert(sb.DemolishBuildingImmediate(placed), "Demolish must remove placed housing.");
        Assert(sb.Economy.Steel <= sbSteel0 - 12.0f, "Place + demolish must never yield net free Steel.");

        // 2. Garrisoned citizen immunity + Bunker GarrisonCount decrement on death
        SimulationWorld gw = new(20260641UL, enableM1: true, enableM2: true, enableM5: true);
        EntityId bnk = gw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBunker, 0, factionId: 0);
        EntityId sol = gw.SpawnCitizen(0f, 0f, CitizenClass.Soldier);
        gw.CitizenRoutines.Add(sol, new CitizenRoutineComponent { Phase = RoutinePhase.Garrisoned, WorkplaceEntity = bnk, HomeEntity = bnk });
        gw.CombatUnits.Add(sol, new CombatUnitComponent { FactionId = 0, IsMilitarySelectable = 1, MaxHp = 85f, CurrentHp = 85f, AttackDamage = 11f, AttackRange = 12f, AttackCooldown = 0.8f, Ammo = 20f, MaxAmmo = 20f, Armor = ArmorClass.Light });
        gw.CombatUnits.GetRef(bnk).GarrisonCount = 1;
        EntityId fire = gw.Entities.Create();
        gw.Transforms.Add(fire, new SimTransform2D { PrevX = 0f, PrevY = 0f, CurrX = 0f, CurrY = 0f });
        gw.ChemicalFires.Add(fire, new ChemicalFireComponent { RemainingSeconds = 10f, InitialSeconds = 10f, RadiusTiles = 6, SmokeRadiusTiles = 6, HeatOutput = 40f, SourceDieselVolume = 20f });
        float hpBefore = gw.CombatUnits.GetRef(sol).CurrentHp;
        gw.StepFixedTicks(10);
        Assert(gw.CombatUnits.Has(sol) && MathF.Abs(gw.CombatUnits.GetRef(sol).CurrentHp - hpBefore) < 0.01f, "Garrisoned citizen must be immune to chemical fires.");
        gw.DestroyEntityAndComponents(sol);
        Assert(gw.CombatUnits.GetRef(bnk).GarrisonCount == 0, "Destroying garrisoned citizen must decrement Bunker GarrisonCount.");

        // 3. Artillery does not double-hit Bunkers (34f once, not 34f+28f)
        SimulationWorld aw = new(20260642UL, enableM1: true, enableM2: true, enableM5: true);
        EntityId bnkT = aw.SpawnBuilding(20, 0, (ushort)VisualKind.BuildingBunker, 0, factionId: 0);
        float bHp0 = aw.Buildings.GetRef(bnkT).CurrentHp;
        EntityId art = aw.Entities.Create();
        aw.Transforms.Add(art, new SimTransform2D { PrevX = 0f, PrevY = 0f, CurrX = 0f, CurrY = 0f });
        aw.Vehicles.Add(art, new VehicleComponent { MaxFuel = 120f, Fuel = 120f, FuelType = FluidType.AdditiveDiesel, Active = 1 });
        aw.M5UnitKinds.Add(art, new M5UnitKindComponent { Kind = VisualKind.VehicleArtillery });
        aw.CombatUnits.Add(art, new CombatUnitComponent { FactionId = 2, MaxHp = 200f, CurrentHp = 200f, AttackDamage = 28f, AttackRange = 30f, AttackCooldown = 1f, Ammo = 10f, MaxAmmo = 10f });
        aw.Artilleries.Add(art, new ArtilleryComponent { FactionId = 2, DispersionRadius = 0f, AmmoPerSalvo = 1f, SalvoCooldown = 2f, SalvoTimer = 0.01f, HasFireMission = 1, FireMissionX = 20f, FireMissionY = 0f });
        aw.StepFixedTicks(2);
        float dealt = bHp0 - aw.Buildings.GetRef(bnkT).CurrentHp;
        Assert(MathF.Abs(dealt - 28f) < 0.5f, $"Artillery must hit Bunker once (28.0 dmg, not 62.0 double-hit), got {dealt:F1}.");

        // 4. TrainingCenter Progress resets to 0 on release & Militia excluded from training
        SimulationWorld tw = new(20260643UL, enableM1: true, enableM2: true, enableM3: true);
        EntityId tcEnt = tw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingTechSchool, 0, factionId: 0);
        EntityId tr = tw.SpawnCitizen(0f, 0f, CitizenClass.Worker);
        tw.CitizenRoutines.Add(tr, new CitizenRoutineComponent { Phase = RoutinePhase.Training, WorkplaceEntity = tcEnt });
        tw.TrainingCenters.GetRef(tcEnt).TraineeEntity = tr;
        tw.TrainingCenters.GetRef(tcEnt).Progress = 42f;
        tw.DestroyEntityAndComponents(tr);
        Assert(tw.TrainingCenters.GetRef(tcEnt).Progress == 0f && !tw.TrainingCenters.GetRef(tcEnt).TraineeEntity.IsValid,
            "Destroying trainee must clear TrainingCenter TraineeEntity and reset Progress to 0.");

        // 5. Per-pipe heated thaw works below -20C ambient when local temp >= -18C
        SimulationWorld pw = new(20260644UL, enableM1: true, enableM2: true);
        pw.EnqueueCommand(SimCommand.SetAmbientTemp(-32f));
        pw.StepFixedTicks(1);
        EntityId pipe = pw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHeatedPipe, 0, factionId: 0);
        pw.PipeNodes.GetRef(pipe).IsGelified = 1;
        pw.PipeNodes.GetRef(pipe).ThawProgress = 0f;
        pw.HeatEmitters.Add(pw.SpawnBuilding(2, 0, (ushort)VisualKind.BuildingBoiler, 0, factionId: 0), new HeatEmitterComponent { HeatOutput = 60f, RadiusTiles = 16, Active = 1 });
        pw.Chunks.GetOrCreateChunk(new ChunkCoord(0, 0)).DirtyThermal = true;
        pw.StepFixedTicks(8);
        Assert(pw.PipeNodes.GetRef(pipe).ThawProgress > 0f || pw.PipeNodes.GetRef(pipe).IsGelified == 0,
            "Heated pipe near Boiler must thaw even when ambient < -20C.");

        // 6. Diplomacy truce spam blocked >180s
        SimulationWorld dw = new(20260645UL, enableM5: true);
        dw.PopulateM5FrontierWarScenario();
        dw.Economy.Chemicals = 500f; dw.Economy.Steel = 500f;
        dw.FactionDiplomacy[2].Status = DiplomacyStatus.Truce;
        dw.FactionDiplomacy[2].TruceRemainingSeconds = 220f;
        Assert(!M5WarfareAndDiplomacySystem.IssueDiplomacyAction(dw, 2, 2), "Truce spam must be rejected when TruceRemainingSeconds > 180s.");

        // 7. M8 DifficultyMode.Ironman applies cold offset / multipliers
        SimulationWorld m8s = new(20260646UL, enableM8: true);
        m8s.PopulateM8InfiniteFrontierScenario(DifficultyMode.Standard);
        SimulationWorld m8i = new(20260646UL, enableM8: true);
        m8i.PopulateM8InfiniteFrontierScenario(DifficultyMode.Ironman);
        Assert(m8i.Difficulty == DifficultyMode.Ironman && m8i.Economy.Steel < m8s.Economy.Steel && m8i.AmbientTempC < m8s.AmbientTempC,
            $"Ironman M8 must apply lower Steel & colder ambient (std={m8s.Economy.Steel:F0}/{m8s.AmbientTempC:F1}, iron={m8i.Economy.Steel:F0}/{m8i.AmbientTempC:F1}).");

        // 8. v4 rejects invalid DualFactory queue kind, Building.DefId, HP > MaxHp, AlertKind
        string[] cases = new[] { "bad_queue", "bad_defid", "bad_hp", "bad_alert" };
        for (int ci = 0; ci < cases.Length; ci++)
        {
            SimulationWorld bad = new(20260650UL + (ulong)ci, enableM1: true, enableM2: true, enableM3: true, enableM5: true);
            EntityId h = bad.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingHousing, 0, factionId: 0);
            EntityId d = bad.SpawnBuilding(8, 0, (ushort)VisualKind.BuildingDualFactory, 0, factionId: 0);
            switch (ci)
            {
                case 0: bad.DualFactories.GetRef(d).QueuedUnitKind = 99; break;
                case 1: bad.Buildings.GetRef(h).DefId = 255; break;
                case 2: bad.Buildings.GetRef(h).CurrentHp = bad.Buildings.GetRef(h).MaxHp + 50f; break;
                case 3: bad.Economy.AlertCount = 1; bad.Economy.Alerts[0] = new AlertEntry { Severity = AlertSeverity.Warning, Kind = (AlertKind)99 }; break;
            }
            bool threw = false;
            try { _ = SimSaveSerializer.LoadFromBytes(SimSaveSerializer.SaveToBytes(bad)); }
            catch (InvalidDataException) { threw = true; }
            Assert(threw, $"v4 save must reject corrupt case '{cases[ci]}'.");
        }

        // 9. ComputeStateHash sensitivity on newly hashed mutable field
        SimulationWorld hw = new(20260660UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true);
        EntityId hb = hw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBoiler, 0, factionId: 0);
        ulong hashA = hw.ComputeStateHash();
        hw.DieselReservoirs.GetRef(hb).MaxVolume += 5f;
        ulong hashB = hw.ComputeStateHash();
        Assert(hashA != hashB, "ComputeStateHash must reflect DieselReservoir MaxVolume changes.");
    }

    private static void TestAdversarialSpeedAndBoundsHardening()
    {
        // 1. ChunkCoord hash avalanche defeats adversarial (k, k*397) collision floods
        HashSet<int> hashes = new();
        for (int k = 1; k <= 256; k++)
        {
            hashes.Add(new ChunkCoord(k, k * 397).GetHashCode());
        }
        Assert(hashes.Count >= 250, $"ChunkCoord hash must resist (k, k*397) collisions (unique={hashes.Count}/256).");

        // 2. Hard 512-chunk cap prevents command/stream save-bricking
        SimulationWorld cw = new(20260701UL, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        cw.Economy.Steel = 999999f;
        for (int k = 0; k < 560; k++)
        {
            int tx = (k % 30) * 64 + 8;
            int ty = (k / 30) * 64 + 8;
            cw.EnqueueCommand(SimCommand.PlaceRoad(tx, ty, 1));
        }
        cw.StepRealTime(0.0);
        Assert(cw.Chunks.ChunkCount <= ChunkManager.MaxChunks, $"ChunkManager must enforce <= {ChunkManager.MaxChunks} chunks, got {cw.Chunks.ChunkCount}.");
        int extraStreamed = InfiniteFrontierSystem.StreamFrontierAround(cw, 9000, 9000);
        Assert(extraStreamed == 0 && cw.Chunks.ChunkCount <= ChunkManager.MaxChunks, "StreamFrontierAround must not exceed MaxChunks.");
        byte[] capSave = SimSaveSerializer.SaveToBytes(cw);
        SimulationWorld capReload = SimSaveSerializer.LoadFromBytes(capSave);
        Assert(capReload.ComputeStateHash() == cw.ComputeStateHash(), "512-chunk capped world must round-trip cleanly through save/load.");

        // 3. Adversarial 600-citizen single-tile crowd pileup resolves safely with bounded O(C) separation and zero NaN/Inf
        SimulationWorld pile = new(20260702UL, enableM1: true);
        for (int i = 0; i < 600; i++)
        {
            EntityId c = pile.SpawnCitizen(0f, 0f, CitizenClass.Worker);
            pile.CitizenRoutines.Add(c, new CitizenRoutineComponent { Phase = RoutinePhase.CommutingToWork });
        }
        pile.StepFixedTicks(3);
        ReadOnlySpan<EntityId> pileEnts = pile.Citizens.Entities;
        for (int i = 0; i < pileEnts.Length; i++)
        {
            ref readonly SimTransform2D tr = ref pile.Transforms.GetRef(pileEnts[i]);
            Assert(float.IsFinite(tr.CurrX) && float.IsFinite(tr.CurrY), "Crowd separation must never emit NaN/Inf.");
        }

        // 4. Non-solid linear infra (pipes/rails) bumps BuildingTopologyVersion without bumping SolidBuildingVersion
        SimulationWorld sw = new(20260703UL, enableM1: true);
        sw.Economy.Steel = 1000f;
        int solid0 = sw.SolidBuildingVersion;
        int topo0 = sw.BuildingTopologyVersion;
        sw.SpawnBuilding(4, 4, (ushort)VisualKind.BuildingPipe);
        sw.SpawnBuilding(6, 4, (ushort)VisualKind.BuildingRailTrack);
        Assert(sw.BuildingTopologyVersion > topo0 && sw.SolidBuildingVersion == solid0,
            "Linear infra must not invalidate SolidBuildingVersion.");
        sw.SpawnBuilding(14, 4, (ushort)VisualKind.BuildingHousing);
        Assert(sw.SolidBuildingVersion == solid0 + 1, "Solid building must increment SolidBuildingVersion.");

        // 5. Render-dirty transitions fire on Greenhouse freeze and DualFactory retool completion
        SimulationWorld rw = new(20260704UL, enableM1: true, enableM2: true, enableM3: true);
        EntityId gh = rw.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingGreenhouse);
        rw.GreenhouseThermals.GetRef(gh).InertiaSeconds = 0.05f;
        rw.EnqueueCommand(SimCommand.SetAmbientTemp(-35f));
        int revBeforeFreeze = rw.BuildingRenderVersion;
        rw.StepFixedTicks(3);
        Assert(rw.GreenhouseThermals.GetRef(gh).IsFrozen != 0 && rw.BuildingRenderVersion > revBeforeFreeze,
            "Greenhouse freeze transition must bump BuildingRenderVersion.");

        EntityId df = rw.SpawnBuilding(10, 0, (ushort)VisualKind.BuildingDualFactory);
        rw.DualFactories.GetRef(df).IsRetooling = 1;
        rw.DualFactories.GetRef(df).RetoolProgress = 99.5f;
        rw.Buildings.GetRef(df).Flags &= ~BuildingFlags.StarvedOfFuel;
        int revBeforeRetool = rw.BuildingRenderVersion;
        rw.StepFixedTicks(3);
        Assert(rw.DualFactories.GetRef(df).IsRetooling == 0 && rw.BuildingRenderVersion > revBeforeRetool,
            "DualFactory retool completion must bump BuildingRenderVersion.");

        // 6. EntityRegistry rejects corrupt alive[i >= nextIndex] flags in v4 save (with valid CRC32)
        SimulationWorld ew = new(20260705UL, enableM1: true);
        ew.SpawnBuilding(0, 0, (ushort)VisualKind.BuildingBoiler);
        byte[] validBytes = SimSaveSerializer.SaveToBytes(ew);
        Assert(SimSaveSerializer.LoadFromBytes(validBytes).ComputeStateHash() == ew.ComputeStateHash(), "Baseline v4 save must load.");
        // Header before EntityRegistry: magic(4) + ver(2) + feat(1) + seed(8) + tick(8) + speed(1) + accum(8) + ambient(4) + rng(8) = 44 bytes
        int regOff = 44;
        int regNext = BitConverter.ToInt32(validBytes, regOff);
        int regAlive = BitConverter.ToInt32(validBytes, regOff + 4);
        int regCap = BitConverter.ToInt32(validBytes, regOff + 8);
        Assert(regNext > 1 && regNext < regCap, $"Expected room past nextIndex ({regNext} < {regCap}).");
        byte[] forged = (byte[])validBytes.Clone();
        // Flip alive[regNext] = 1 and bump aliveCount so header matches actualAlive, testing the i >= nextIndex guard specifically.
        BitConverter.TryWriteBytes(forged.AsSpan(regOff + 4, 4), regAlive + 1);
        int genOff = regOff + 12;
        int aliveOff = genOff + (regCap * 2);
        BitConverter.TryWriteBytes(forged.AsSpan(genOff + (regNext * 2), 2), (ushort)1);
        forged[aliveOff + regNext] = 1;
        uint crc = 0xFFFFFFFFu;
        for (int bi = 0; bi < forged.Length - 4; bi++)
        {
            crc ^= forged[bi];
            for (int bit = 0; bit < 8; bit++) crc = (crc & 1u) != 0 ? (0xEDB88320u ^ (crc >> 1)) : (crc >> 1);
        }
        BitConverter.TryWriteBytes(forged.AsSpan(forged.Length - 4, 4), ~crc);
        bool rejectedOutOfRangeAlive = false;
        try { _ = SimSaveSerializer.LoadFromBytes(forged); }
        catch (InvalidDataException) { rejectedOutOfRangeAlive = true; }
        Assert(rejectedOutOfRangeAlive, "EntityRegistry.LoadFrom must reject alive[i >= nextIndex] even with valid CRC32.");
    }
}
