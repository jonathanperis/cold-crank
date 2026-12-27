using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

public static class VisibilityAndRadarSystem
{
    public const int RadarRadiusTiles = 28;

    public static void Step(SimulationWorld world, float dt)
    {
        _ = dt;
        IReadOnlyList<WorldChunk> chunks = world.Chunks.OrderedChunks;
        for (int c = 0; c < chunks.Count; c++)
        {
            VisibilityCell[] vis = chunks[c].Visibility;
            for (int i = 0; i < vis.Length; i++)
            {
                vis[i].OpticalMask = 0;
                vis[i].RadarMask = 0;
                vis[i].SmokeDensity = 0;
            }
        }

        // 1. Stamp opaque smoke from active Chemical Fires.
        ReadOnlySpan<EntityId> fireEntities = world.ChemicalFires.Entities;
        Span<ChemicalFireComponent> fires = world.ChemicalFires.Data;
        for (int i = 0; i < fireEntities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fireEntities[i]);
            StampSmoke(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY), fires[i].SmokeRadiusTiles);
        }

        // 2. Optical vision scaled by climate tier (blocked by heavy smoke!).
        int opticalRadius = world.Climate.CurrentTier switch
        {
            ThermalTier.ModerateCold => 14,
            ThermalTier.IntenseCold => 10,
            ThermalTier.SevereBlizzard => 6,
            ThermalTier.Whiteout => 3,
            _ => 12,
        };
        byte opticalVal = (byte)Math.Clamp((int)MathF.Round(255f * world.Climate.OpticalVisibility), 25, 255);

        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId == (ushort)VisualKind.BuildingRuined)
            {
                continue;
            }
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bEntities[i]);
            int bx = (int)MathF.Floor(tr.CurrX);
            int by = (int)MathF.Floor(tr.CurrY);
            StampOptical(world, bx, by, opticalRadius, opticalVal);

            // 3. Operational Radar Towers pierce blizzard & smoke!
            if (buildings[i].DefId == (ushort)VisualKind.BuildingRadar)
            {
                bool fueled = (buildings[i].Flags & BuildingFlags.StarvedOfFuel) == 0;
                bool staffed = !world.ShiftSchedules.Has(bEntities[i]) || world.ShiftSchedules.GetRef(bEntities[i]).PresentEngineers >= 1;
                if (fueled && staffed)
                {
                    StampRadar(world, bx, by, RadarRadiusTiles);
                }
            }
        }

        // Friendly combat units also grant optical vision.
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            if (units[i].FactionId != 0 || units[i].CurrentHp <= 0f) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uEntities[i]);
            StampOptical(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY), opticalRadius, opticalVal);
        }

        // 4. Detect hostile units inside Radar coverage and alert player.
        bool contactAlerted = false;
        for (int i = 0; i < uEntities.Length; i++)
        {
            if (units[i].FactionId == 0 || units[i].CurrentHp <= 0f) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uEntities[i]);
            VisibilityCell cell = GetVisibilityAt(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY));
            if (cell.RadarMask > 0 && !contactAlerted)
            {
                world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.RadarContact, uEntities[i].Raw, 1f);
                world.AudioEvents.Emit(AudioCueKind.RadarPing, world.Clock.Tick, tr.CurrX, tr.CurrY, cooldownTicks: 160);
                contactAlerted = true;
            }
        }
    }

    public static VisibilityCell GetVisibilityAt(SimulationWorld world, int tileX, int tileY)
    {
        (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(tileX, tileY);
        if (world.Chunks.TryGetChunk(coord, out WorldChunk? ch) && ch != null)
        {
            return ch.Visibility[WorldChunk.CellIndex(lx, ly)];
        }

        // Unloaded chunk fallback: operational player Radar Towers still detect contacts across chunk seams.
        const long rSq = (long)RadarRadiusTiles * RadarRadiusTiles;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId != (ushort)VisualKind.BuildingRadar)
            {
                continue;
            }
            bool fueled = (buildings[i].Flags & BuildingFlags.StarvedOfFuel) == 0;
            bool staffed = !world.ShiftSchedules.Has(bEntities[i]) || world.ShiftSchedules.GetRef(bEntities[i]).PresentEngineers >= 1;
            if (!fueled || !staffed)
            {
                continue;
            }
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bEntities[i]);
            long dx = (long)(int)MathF.Floor(tr.CurrX) - tileX;
            long dy = (long)(int)MathF.Floor(tr.CurrY) - tileY;
            if ((dx * dx) + (dy * dy) <= rSq)
            {
                return new VisibilityCell { RadarMask = 255 };
            }
        }
        return default;
    }

    public static bool IsTargetVisibleToPlayer(SimulationWorld world, int tileX, int tileY)
    {
        VisibilityCell v = GetVisibilityAt(world, tileX, tileY);
        return v.RadarMask > 0 || (v.OpticalMask > 0 && v.SmokeDensity <= 128);
    }

    public static bool IsTargetVisibleToFaction(SimulationWorld world, byte observerFaction, float obsX, float obsY, int targetX, int targetY)
    {
        if (observerFaction == 0)
        {
            return IsTargetVisibleToPlayer(world, targetX, targetY);
        }

        // Symmetrical 2-way Fog of War: rivals share the exact climate optical range & smoke occlusion,
        // pierced only by their own operational Outpost/Radar sensors (28-tile radius).
        int opticalRadius = world.Climate.CurrentTier switch
        {
            ThermalTier.ModerateCold => 14,
            ThermalTier.IntenseCold => 10,
            ThermalTier.SevereBlizzard => 6,
            ThermalTier.Whiteout => 3,
            _ => 12,
        };
        float dx = targetX - obsX;
        float dy = targetY - obsY;
        VisibilityCell tc = GetVisibilityAt(world, targetX, targetY);
        float opticalRadiusSq = (float)opticalRadius * opticalRadius;
        if ((dx * dx) + (dy * dy) <= opticalRadiusSq && tc.SmokeDensity <= 128)
        {
            return true;
        }

        const float radarSq = RadarRadiusTiles * RadarRadiusTiles;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != observerFaction || buildings[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (buildings[i].DefId is not ((ushort)VisualKind.BuildingRivalOutpost or (ushort)VisualKind.BuildingRadar)) continue;
            if ((buildings[i].Flags & BuildingFlags.StarvedOfFuel) != 0) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            float rdx = bt.CurrX - targetX;
            float rdy = bt.CurrY - targetY;
            if ((rdx * rdx) + (rdy * rdy) <= radarSq) return true;
        }
        return false;
    }

    private static void StampSmoke(SimulationWorld world, int cx, int cy, int r)
    {
        int rSq = r * r;
        for (int dy = -r; dy <= r; dy++)
        {
            for (int dx = -r; dx <= r; dx++)
            {
                if ((dx * dx) + (dy * dy) > rSq) continue;
                (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(cx + dx, cy + dy);
                if (world.Chunks.TryGetChunk(coord, out WorldChunk? ch) && ch != null)
                {
                    ch.Visibility[WorldChunk.CellIndex(lx, ly)].SmokeDensity = 255;
                }
            }
        }
    }

    private static void StampOptical(SimulationWorld world, int cx, int cy, int r, byte val)
    {
        int rSq = r * r;
        for (int dy = -r; dy <= r; dy++)
        {
            for (int dx = -r; dx <= r; dx++)
            {
                if ((dx * dx) + (dy * dy) > rSq) continue;
                (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(cx + dx, cy + dy);
                if (world.Chunks.TryGetChunk(coord, out WorldChunk? ch) && ch != null)
                {
                    int idx = WorldChunk.CellIndex(lx, ly);
                    if (ch.Visibility[idx].SmokeDensity <= 128 && ch.Visibility[idx].OpticalMask < val)
                    {
                        ch.Visibility[idx].OpticalMask = val;
                    }
                }
            }
        }
    }

    private static void StampRadar(SimulationWorld world, int cx, int cy, int r)
    {
        int rSq = r * r;
        for (int dy = -r; dy <= r; dy++)
        {
            for (int dx = -r; dx <= r; dx++)
            {
                if ((dx * dx) + (dy * dy) > rSq) continue;
                (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(cx + dx, cy + dy);
                if (world.Chunks.TryGetChunk(coord, out WorldChunk? ch) && ch != null)
                {
                    ch.Visibility[WorldChunk.CellIndex(lx, ly)].RadarMask = 255;
                }
            }
        }
    }
}
