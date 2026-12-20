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

            Console.WriteLine("ALL_TESTS_PASSED (5/5)");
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
}
