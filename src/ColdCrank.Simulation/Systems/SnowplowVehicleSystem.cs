using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

public static class SnowplowVehicleSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
        Span<VehicleComponent> vehicles = world.Vehicles.Data;
        int activeCount = 0;
        int gelifiedVehicles = 0;
        uint firstStalledVehicleRaw = 0;
        ThermalTier tier = ClimateState.ClassifyTemp(world.AmbientTempC);

        for (int i = 0; i < vEntities.Length; i++)
        {
            EntityId id = vEntities[i];
            if ((world.IsM3Enabled && world.CombatUnits.Has(id)) || (world.IsM5Enabled && (world.DiplomaticConvoys.Has(id) || world.ArmoredTrains.Has(id))))
            {
                continue; // Combat/support vehicles, trains & diplomatic convoys are handled by M3/M5 systems.
            }
            ref VehicleComponent v = ref vehicles[i];
            ref SimTransform2D tr = ref world.Transforms.GetRef(id);

            // Check home garage driver staffing & fuel resupply.
            bool hasDriver = true;
            if (v.HomeGarage.IsValid && world.Entities.IsAlive(v.HomeGarage))
            {
                if (world.ShiftSchedules.Has(v.HomeGarage))
                {
                    hasDriver = world.ShiftSchedules.GetRef(v.HomeGarage).PresentDrivers >= 1;
                }

                ref readonly SimTransform2D gt = ref world.Transforms.GetRef(v.HomeGarage);
                float distHome = MathF.Sqrt(((gt.CurrX - tr.CurrX) * (gt.CurrX - tr.CurrX)) + ((gt.CurrY - tr.CurrY) * (gt.CurrY - tr.CurrY)));
                if (distHome <= 4.4f && world.DieselReservoirs.Has(v.HomeGarage) && v.Fuel < v.MaxFuel)
                {
                    ref DieselReservoir gRes = ref world.DieselReservoirs.GetRef(v.HomeGarage);
                    float prevFuel = v.Fuel;
                    float take = MathF.Min(v.MaxFuel - v.Fuel, gRes.CurrentVolume);
                    v.Fuel += take;
                    gRes.CurrentVolume -= take;
                    if (prevFuel <= 0.05f || take >= prevFuel)
                    {
                        v.FuelType = gRes.Fluid;
                    }
                }
            }

            if (!hasDriver || v.Fuel <= 0.01f)
            {
                v.Active = 0;
                if (world.IsM2Enabled && v.FuelType == FluidType.CommonDiesel && tier >= ThermalTier.IntenseCold)
                {
                    v.IdleSeconds += dt;
                    if (v.IdleSeconds >= 5f)
                    {
                        v.EngineState = tier >= ThermalTier.SevereBlizzard ? ColdCrankState.Gelified : ColdCrankState.ColdCrankStalled;
                        v.ThawProgress = 0f;
                    }
                }
                if (world.IsM2Enabled && v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)
                {
                    if (world.AmbientTempC >= -20f)
                    {
                        v.ThawProgress += 10f * dt;
                        if (v.ThawProgress >= 100f)
                        {
                            v.EngineState = ColdCrankState.Running;
                            v.IdleSeconds = 0f;
                            v.ThawProgress = 0f;
                        }
                    }
                    if (v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)
                    {
                        gelifiedVehicles++;
                        if (firstStalledVehicleRaw == 0) firstStalledVehicleRaw = id.Raw;
                    }
                }
                continue;
            }

            if (world.IsM2Enabled)
            {
                v.PurgeGraceSeconds = MathF.Max(0f, v.PurgeGraceSeconds - dt);
                // Natural slow thaw when weather returns to Moderate Cold.
                if (v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)
                {
                    if (world.AmbientTempC >= -20f)
                    {
                        v.ThawProgress += 10f * dt;
                        if (v.ThawProgress >= 100f)
                        {
                            v.EngineState = ColdCrankState.Running;
                            v.IdleSeconds = 0f;
                            v.ThawProgress = 0f;
                        }
                    }
                    if (v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)
                    {
                        v.Active = 0;
                        gelifiedVehicles++;
                        if (firstStalledVehicleRaw == 0) firstStalledVehicleRaw = id.Raw;
                        continue;
                    }
                }

                // Additive Diesel or Engineer purge grace protects against Cold Crank across all tiers.
                if (v.FuelType == FluidType.AdditiveDiesel || v.PurgeGraceSeconds > 0f)
                {
                    v.EngineState = ColdCrankState.Running;
                    v.IdleSeconds = 0f;
                }
                else
                {
                    float tileTemp = world.Chunks.GetTemperatureAt((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY), world.AmbientTempC);
                    bool shouldStall = (v.IdleWarmToggle == 0 && tier >= ThermalTier.IntenseCold && tileTemp <= -25f) ||
                                       (v.IdleWarmToggle != 0 && tier >= ThermalTier.SevereBlizzard && tileTemp <= -35f);
                    if (shouldStall)
                    {
                        v.IdleSeconds += dt;
                        if (v.IdleSeconds >= 6f)
                        {
                            v.EngineState = tier >= ThermalTier.SevereBlizzard ? ColdCrankState.Gelified : ColdCrankState.ColdCrankStalled;
                            v.Active = 0;
                            v.ThawProgress = 0f;
                            world.AudioEvents.Emit(AudioCueKind.ColdCrankStall, world.Clock.Tick, tr.CurrX, tr.CurrY, cooldownTicks: 120);
                            gelifiedVehicles++;
                            if (firstStalledVehicleRaw == 0) firstStalledVehicleRaw = id.Raw;
                            continue;
                        }
                    }
                    else
                    {
                        v.IdleSeconds = MathF.Max(0f, v.IdleSeconds - dt);
                    }
                }
            }

            v.Active = 1;
            activeCount++;

            // Return to garage if fuel drops below 20%.
            if (v.Fuel < v.MaxFuel * 0.20f && v.HomeGarage.IsValid && world.Entities.IsAlive(v.HomeGarage) && world.Transforms.Has(v.HomeGarage))
            {
                ref readonly SimTransform2D gt = ref world.Transforms.GetRef(v.HomeGarage);
                v.TargetX = gt.CurrX;
                v.TargetY = gt.CurrY;
                v.HasTarget = 1;
            }
            else if (v.HasTarget == 0 || GetSnowAt(world, v.TargetX, v.TargetY) < 8)
            {
                if (TryFindSnowiestRoad(world, tr.CurrX, tr.CurrY, out int tx, out int ty))
                {
                    v.TargetX = tx + 0.5f;
                    v.TargetY = ty + 0.5f;
                    v.HasTarget = 1;
                }
                else
                {
                    v.HasTarget = 0;
                }
            }

            if (world.IsM2Enabled && v.HasTarget == 0 && v.IdleWarmToggle != 0 && world.AmbientTempC < -20f && v.FuelType == FluidType.CommonDiesel)
            {
                // Active idle resists +1 thermal tier at continuous diesel cost (only when cold & on Common Diesel).
                v.EngineState = ColdCrankState.IdlingWarm;
                v.Fuel = MathF.Max(0f, v.Fuel - (0.04f * dt));
            }
            else if (world.IsM2Enabled && v.HasTarget != 0)
            {
                v.EngineState = ColdCrankState.Running;
            }

            if (v.HasTarget != 0)
            {
                float dx = v.TargetX - tr.CurrX;
                float dy = v.TargetY - tr.CurrY;
                float dist = MathF.Sqrt((dx * dx) + (dy * dy));
                if (dist > 0.2f)
                {
                    float step = MathF.Min(dist, v.Speed * dt);
                    world.Navigation.GetVehicleMoveDirection(world, tr.CurrX, tr.CurrY, v.TargetX, v.TargetY, avoidRubble: true, out float ndx, out float ndy);
                    tr.CurrX += ndx * step;
                    tr.CurrY += ndy * step;
                    tr.RotationStep45 = ComputeRotationStep45(ndx, ndy);
                    v.Fuel = MathF.Max(0f, v.Fuel - (0.08f * dt));

                    int cleared = ClearSnowSwath(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY));
                    v.TilesCleared += cleared;
                    world.Economy.TotalTilesPlowed += cleared;
                }
                else
                {
                    int cleared = ClearSnowSwath(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY));
                    v.TilesCleared += cleared;
                    world.Economy.TotalTilesPlowed += cleared;
                    v.HasTarget = 0;
                }
            }
        }

        world.Economy.ActiveSnowplows = activeCount;
        if (world.IsM2Enabled)
        {
            world.Economy.GelifiedVehiclesCount = gelifiedVehicles;
            if (gelifiedVehicles > 0)
            {
                world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.VehicleColdCrank, firstStalledVehicleRaw, gelifiedVehicles);
            }
        }

        // Recompute average road snow depth deterministically every 5 ticks.
        if ((world.Clock.Tick % 5) == 0)
        {
            float sum = 0f;
            int roadTiles = 0;
            IReadOnlyList<WorldChunk> chunks = world.Chunks.OrderedChunks;
            for (int c = 0; c < chunks.Count; c++)
            {
                SurfaceCell[] surface = chunks[c].Surface;
                for (int i = 0; i < surface.Length; i++)
                {
                    if (surface[i].RoadTier > 0 && surface[i].RoadTier < 3)
                    {
                        sum += surface[i].SnowDepth;
                        roadTiles++;
                    }
                }
            }

            world.Economy.AvgRoadSnowDepth = roadTiles > 0 ? sum / roadTiles : 0f;
            if (world.Economy.AvgRoadSnowDepth >= 90f)
            {
                world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.RoadsSnowBlocked, 0, world.Economy.AvgRoadSnowDepth);
            }
        }
    }

    private static byte GetSnowAt(SimulationWorld world, float x, float y)
    {
        return world.Chunks.GetSurfaceAt((int)MathF.Floor(x), (int)MathF.Floor(y)).SnowDepth;
    }

    private static bool TryFindSnowiestRoad(SimulationWorld world, float fromX, float fromY, out int bestX, out int bestY)
    {
        bestX = 0;
        bestY = 0;
        float bestScore = -1f;

        IReadOnlyList<WorldChunk> chunks = world.Chunks.OrderedChunks;
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            int ox = chunk.OriginTileX;
            int oy = chunk.OriginTileY;
            SurfaceCell[] surface = chunk.Surface;

            for (int ly = 0; ly < SimConstants.ChunkSize; ly++)
            {
                int row = ly * SimConstants.ChunkSize;
                for (int lx = 0; lx < SimConstants.ChunkSize; lx++)
                {
                    SurfaceCell cell = surface[row + lx];
                    if (cell.RoadTier == 0 || cell.RoadTier == 3 || cell.SnowDepth < 16)
                    {
                        continue;
                    }

                    int wx = ox + lx;
                    int wy = oy + ly;
                    if (SpatialCollisionSystem.IsPointBlockedByBuilding(world, wx + 0.5f, wy + 0.5f, 0.30f))
                    {
                        continue;
                    }
                    float dx = wx - fromX;
                    float dy = wy - fromY;
                    float dist = MathF.Sqrt((dx * dx) + (dy * dy));
                    float score = cell.SnowDepth - (dist * 0.65f);
                    if (score > bestScore)
                    {
                        bestScore = score;
                        bestX = wx;
                        bestY = wy;
                    }
                }
            }
        }

        return bestScore >= 0f;
    }

    private static int ClearSnowSwath(SimulationWorld world, int centerX, int centerY)
    {
        int cleared = 0;
        for (int dy = -1; dy <= 1; dy++)
        {
            for (int dx = -1; dx <= 1; dx++)
            {
                (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(centerX + dx, centerY + dy);
                if (!world.Chunks.TryGetChunk(coord, out WorldChunk? chunk) || chunk == null)
                {
                    continue;
                }

                int idx = WorldChunk.CellIndex(lx, ly);
                byte depth = chunk.Surface[idx].SnowDepth;
                if (depth > 0)
                {
                    chunk.Surface[idx].SnowDepth = 0;
                    chunk.DirtySurface = true;
                    if ((depth >> 4) != 0)
                    {
                        world.MarkSnowNavDirty();
                    }
                    if (depth >= 6)
                    {
                        cleared++;
                    }
                }
            }
        }

        return cleared;
    }

    private static byte ComputeRotationStep45(float dx, float dy)
    {
        return SimMath.QuantizeDirection8(dx, dy);
    }
}
