using System.Globalization;
using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

internal static class Program
{
    private static int Main()
    {
        try
        {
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

            Console.WriteLine("ALL_TESTS_PASSED (10/10)");
            return 0;
        }
        catch (Exception ex)
        {
            Console.WriteLine("TEST_FAILURE: " + ex.Message);
            return 1;
        }
    }

    private static void RunTest(string name, Action test)
    {
        test();
        Console.WriteLine("PASS " + name);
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
        Assert(recycled.Generation == (byte)(stale9.Generation + 1), "Recycled entity must increment generation.");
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
            var chunk = w.Chunks.GetOrCreateChunk(new ChunkCoord(0, 0));
            for (int x = 0; x <= 20; x++) chunk.Surface[WorldChunk.CellIndex(x, 0)].SnowDepth = 220;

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

        unplowed.StepFixedTicks(50);
        plowed.StepFixedTicks(50);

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

        // Overlap rejection on occupied Boiler tile (6, -6).
        Assert(!world.CanPlaceBuildingAt(6, -6, (ushort)VisualKind.BuildingHousing), "Must reject overlapping placement.");
        Assert(world.CanPlaceBuildingAt(-1, 5, (ushort)VisualKind.BuildingSteelFoundry), "Open tile with enough Steel must be placeable.");

        // Insufficient Steel rejection.
        float savedSteel = world.Economy.Steel;
        world.Economy.Steel = 5f;
        Assert(!world.CanPlaceBuildingAt(-1, 5, (ushort)VisualKind.BuildingSteelFoundry), "Must reject placement when Steel is insufficient.");
        world.Economy.Steel = savedSteel;

        // Place new SteelFoundry connected to pipe network near (-4, 0); idle reserve Workers should auto-assign!
        float steelBefore = world.Economy.Steel;
        world.EnqueueCommand(SimCommand.PlaceBuilding(-4, 5, (ushort)VisualKind.BuildingSteelFoundry));
        world.StepFixedTicks(120); // 12s: auto-assign + commute + smelt!

        Assert(world.Economy.Steel < steelBefore || world.Economy.TotalSteelProduced > 0.5f, "New foundry must deduct Steel and begin smelting.");
        EntityId newFoundry = world.FindBuildingAtTile(-4, 5, 1);
        Assert(newFoundry.IsValid, "Placed SteelFoundry must exist at (-4, 5).");
        Assert(world.ShiftSchedules.GetRef(newFoundry).PresentWorkers >= 1, "Idle reserve Workers must automatically assign to newly placed SteelFoundry.");
    }
}
