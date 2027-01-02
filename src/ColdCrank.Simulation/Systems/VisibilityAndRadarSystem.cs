using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

public sealed class VisibilityRuntimeCache
{
    // Open-addressed dedup table for identical (bx, by) optical disc centers within a single tick.
    private const int DedupSize = 4096;
    private const int DedupMask = DedupSize - 1;
    private readonly long[] _dedupKeys = new long[DedupSize];
    private readonly int[] _dedupStamps = new int[DedupSize];
    private int _dedupStamp;

    // Cached radar/outpost entity list across all factions (rebuilt lazily on BuildingTopologyVersion change).
    internal EntityId[] SensorEntities = new EntityId[32];
    internal byte[] SensorFaction = new byte[32];
    internal int SensorCount;
    internal int SensorBldVersion = -1;
    internal int SensorBldCount = -1;

    internal void BeginOpticalDedup()
    {
        _dedupStamp++;
        if (_dedupStamp >= int.MaxValue - 2)
        {
            Array.Clear(_dedupStamps, 0, DedupSize);
            _dedupStamp = 1;
        }
    }

    internal bool TryClaimOpticalCenter(int bx, int by)
    {
        long key = ((long)bx << 32) | (uint)by;
        ulong u = (ulong)key;
        u ^= u >> 30;
        u *= 0xBF58476D1CE4E5B9UL;
        u ^= u >> 27;
        int idx = (int)(u & DedupMask);
        int stamp = _dedupStamp;
        for (int probe = 0; probe < 16; probe++)
        {
            int slot = (idx + probe) & DedupMask;
            if (_dedupStamps[slot] != stamp)
            {
                _dedupStamps[slot] = stamp;
                _dedupKeys[slot] = key;
                return true;
            }
            if (_dedupKeys[slot] == key)
            {
                return false;
            }
        }
        return true;
    }

    internal void EnsureSensorCache(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        if (SensorBldVersion == world.BuildingTopologyVersion && SensorBldCount == bEntities.Length)
        {
            return;
        }

        Span<BuildingComponent> buildings = world.Buildings.Data;
        int count = 0;
        for (int i = 0; i < bEntities.Length; i++)
        {
            ushort defId = buildings[i].DefId;
            if (defId != (ushort)VisualKind.BuildingRadar && defId != (ushort)VisualKind.BuildingRivalOutpost)
            {
                continue;
            }
            if (count == SensorEntities.Length)
            {
                int newCap = SensorEntities.Length * 2;
                Array.Resize(ref SensorEntities, newCap);
                Array.Resize(ref SensorFaction, newCap);
            }
            SensorEntities[count] = bEntities[i];
            SensorFaction[count] = buildings[i].FactionId;
            count++;
        }
        SensorCount = count;
        SensorBldVersion = world.BuildingTopologyVersion;
        SensorBldCount = bEntities.Length;
    }
}

public static class VisibilityAndRadarSystem
{
    public const int RadarRadiusTiles = 28;

    public static void Step(SimulationWorld world, float dt)
    {
        _ = dt;
        IReadOnlyList<WorldChunk> chunks = world.Chunks.OrderedChunks;
        for (int c = 0; c < chunks.Count; c++)
        {
            Array.Clear(chunks[c].Visibility, 0, chunks[c].Visibility.Length);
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

        VisibilityRuntimeCache cache = world.VisibilityCache;
        cache.BeginOpticalDedup();
        cache.EnsureSensorCache(world);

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
            if (cache.TryClaimOpticalCenter(bx, by))
            {
                StampOptical(world, bx, by, opticalRadius, opticalVal);
            }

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
            int ux = (int)MathF.Floor(tr.CurrX);
            int uy = (int)MathF.Floor(tr.CurrY);
            if (cache.TryClaimOpticalCenter(ux, uy))
            {
                StampOptical(world, ux, uy, opticalRadius, opticalVal);
            }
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
        VisibilityRuntimeCache cache = world.VisibilityCache;
        cache.EnsureSensorCache(world);
        const long rSq = (long)RadarRadiusTiles * RadarRadiusTiles;
        for (int i = 0; i < cache.SensorCount; i++)
        {
            if (cache.SensorFaction[i] != 0) continue;
            EntityId bid = cache.SensorEntities[i];
            if (!world.Buildings.Has(bid)) continue;
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(bid);
            if (b.FactionId != 0 || b.DefId != (ushort)VisualKind.BuildingRadar) continue;
            bool fueled = (b.Flags & BuildingFlags.StarvedOfFuel) == 0;
            bool staffed = !world.ShiftSchedules.Has(bid) || world.ShiftSchedules.GetRef(bid).PresentEngineers >= 1;
            if (!fueled || !staffed)
            {
                continue;
            }
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bid);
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
        float opticalRadiusSq = (float)opticalRadius * opticalRadius;
        if ((dx * dx) + (dy * dy) <= opticalRadiusSq)
        {
            VisibilityCell tc = GetVisibilityAt(world, targetX, targetY);
            if (tc.SmokeDensity <= 128)
            {
                return true;
            }
        }

        const float radarSq = RadarRadiusTiles * RadarRadiusTiles;
        VisibilityRuntimeCache cache = world.VisibilityCache;
        cache.EnsureSensorCache(world);
        for (int i = 0; i < cache.SensorCount; i++)
        {
            if (cache.SensorFaction[i] != observerFaction) continue;
            EntityId bid = cache.SensorEntities[i];
            if (!world.Buildings.Has(bid)) continue;
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(bid);
            if (b.FactionId != observerFaction || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (b.DefId is not ((ushort)VisualKind.BuildingRivalOutpost or (ushort)VisualKind.BuildingRadar)) continue;
            if ((b.Flags & BuildingFlags.StarvedOfFuel) != 0) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bid);
            float rdx = bt.CurrX - targetX;
            float rdy = bt.CurrY - targetY;
            if ((rdx * rdx) + (rdy * rdy) <= radarSq) return true;
        }
        return false;
    }

    private static void StampSmoke(SimulationWorld world, int cx, int cy, int r)
    {
        if (r < 0) return;
        int rSq = r * r;
        int minChunkX = (cx - r) >> 6;
        int maxChunkX = (cx + r) >> 6;
        int minChunkY = (cy - r) >> 6;
        int maxChunkY = (cy + r) >> 6;

        for (int chy = minChunkY; chy <= maxChunkY; chy++)
        {
            int oy = chy * SimConstants.ChunkSize;
            int yStart = Math.Max(cy - r, oy);
            int yEnd = Math.Min(cy + r, oy + SimConstants.ChunkSize - 1);
            for (int chx = minChunkX; chx <= maxChunkX; chx++)
            {
                if (!world.Chunks.TryGetChunk(new ChunkCoord(chx, chy), out WorldChunk? ch) || ch == null)
                {
                    continue;
                }
                int ox = chx * SimConstants.ChunkSize;
                int xStart = Math.Max(cx - r, ox);
                int xEnd = Math.Min(cx + r, ox + SimConstants.ChunkSize - 1);
                VisibilityCell[] vis = ch.Visibility;
                for (int wy = yStart; wy <= yEnd; wy++)
                {
                    int dy = wy - cy;
                    int remSq = rSq - (dy * dy);
                    if (remSq < 0) continue;
                    int maxDx = (int)MathF.Sqrt(remSq);
                    while ((maxDx + 1) * (maxDx + 1) <= remSq) maxDx++;
                    while (maxDx * maxDx > remSq) maxDx--;
                    int rx0 = Math.Max(xStart, cx - maxDx);
                    int rx1 = Math.Min(xEnd, cx + maxDx);
                    int row = (wy - oy) * SimConstants.ChunkSize;
                    for (int wx = rx0; wx <= rx1; wx++)
                    {
                        vis[row + (wx - ox)].SmokeDensity = 255;
                    }
                }
            }
        }
    }

    private static void StampOptical(SimulationWorld world, int cx, int cy, int r, byte val)
    {
        if (r < 0) return;
        int rSq = r * r;
        int minChunkX = (cx - r) >> 6;
        int maxChunkX = (cx + r) >> 6;
        int minChunkY = (cy - r) >> 6;
        int maxChunkY = (cy + r) >> 6;

        for (int chy = minChunkY; chy <= maxChunkY; chy++)
        {
            int oy = chy * SimConstants.ChunkSize;
            int yStart = Math.Max(cy - r, oy);
            int yEnd = Math.Min(cy + r, oy + SimConstants.ChunkSize - 1);
            for (int chx = minChunkX; chx <= maxChunkX; chx++)
            {
                if (!world.Chunks.TryGetChunk(new ChunkCoord(chx, chy), out WorldChunk? ch) || ch == null)
                {
                    continue;
                }
                int ox = chx * SimConstants.ChunkSize;
                int xStart = Math.Max(cx - r, ox);
                int xEnd = Math.Min(cx + r, ox + SimConstants.ChunkSize - 1);
                VisibilityCell[] vis = ch.Visibility;
                for (int wy = yStart; wy <= yEnd; wy++)
                {
                    int dy = wy - cy;
                    int remSq = rSq - (dy * dy);
                    if (remSq < 0) continue;
                    int maxDx = (int)MathF.Sqrt(remSq);
                    while ((maxDx + 1) * (maxDx + 1) <= remSq) maxDx++;
                    while (maxDx * maxDx > remSq) maxDx--;
                    int rx0 = Math.Max(xStart, cx - maxDx);
                    int rx1 = Math.Min(xEnd, cx + maxDx);
                    int row = (wy - oy) * SimConstants.ChunkSize;
                    for (int wx = rx0; wx <= rx1; wx++)
                    {
                        ref VisibilityCell cell = ref vis[row + (wx - ox)];
                        if (cell.SmokeDensity <= 128 && cell.OpticalMask < val)
                        {
                            cell.OpticalMask = val;
                        }
                    }
                }
            }
        }
    }

    private static void StampRadar(SimulationWorld world, int cx, int cy, int r)
    {
        if (r < 0) return;
        int rSq = r * r;
        int minChunkX = (cx - r) >> 6;
        int maxChunkX = (cx + r) >> 6;
        int minChunkY = (cy - r) >> 6;
        int maxChunkY = (cy + r) >> 6;

        for (int chy = minChunkY; chy <= maxChunkY; chy++)
        {
            int oy = chy * SimConstants.ChunkSize;
            int yStart = Math.Max(cy - r, oy);
            int yEnd = Math.Min(cy + r, oy + SimConstants.ChunkSize - 1);
            for (int chx = minChunkX; chx <= maxChunkX; chx++)
            {
                if (!world.Chunks.TryGetChunk(new ChunkCoord(chx, chy), out WorldChunk? ch) || ch == null)
                {
                    continue;
                }
                int ox = chx * SimConstants.ChunkSize;
                int xStart = Math.Max(cx - r, ox);
                int xEnd = Math.Min(cx + r, ox + SimConstants.ChunkSize - 1);
                VisibilityCell[] vis = ch.Visibility;
                for (int wy = yStart; wy <= yEnd; wy++)
                {
                    int dy = wy - cy;
                    int remSq = rSq - (dy * dy);
                    if (remSq < 0) continue;
                    int maxDx = (int)MathF.Sqrt(remSq);
                    while ((maxDx + 1) * (maxDx + 1) <= remSq) maxDx++;
                    while (maxDx * maxDx > remSq) maxDx--;
                    int rx0 = Math.Max(xStart, cx - maxDx);
                    int rx1 = Math.Min(xEnd, cx + maxDx);
                    int row = (wy - oy) * SimConstants.ChunkSize;
                    for (int wx = rx0; wx <= rx1; wx++)
                    {
                        vis[row + (wx - ox)].RadarMask = 255;
                    }
                }
            }
        }
    }
}
