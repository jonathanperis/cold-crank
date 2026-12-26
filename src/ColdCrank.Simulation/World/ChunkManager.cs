using ColdCrank.Simulation.Core;

namespace ColdCrank.Simulation.World;

public sealed class ChunkManager
{
    private readonly ulong _worldSeed;
    private readonly Dictionary<ChunkCoord, WorldChunk> _map = new();
    private readonly List<WorldChunk> _orderedChunks = new();

    public ChunkManager(ulong worldSeed)
    {
        _worldSeed = worldSeed;
    }

    public ulong WorldSeed => _worldSeed;
    public int ChunkCount => _orderedChunks.Count;
    public IReadOnlyList<WorldChunk> OrderedChunks => _orderedChunks;

    public static WorldZone ComputeZone(ChunkCoord coord)
    {
        long ring = Math.Max(Math.Abs((long)coord.X), Math.Abs((long)coord.Y));
        if (ring <= 1)
        {
            return WorldZone.Zone0Core;
        }

        return ring <= 4 ? WorldZone.Zone1IndustrialBelt : WorldZone.Zone2DeepFrontier;
    }

    public static (ChunkCoord Chunk, int LocalX, int LocalY) WorldToChunk(int tileX, int tileY)
    {
        int cx = FloorDiv64(tileX);
        int cy = FloorDiv64(tileY);
        int lx = tileX - (cx * SimConstants.ChunkSize);
        int ly = tileY - (cy * SimConstants.ChunkSize);
        return (new ChunkCoord(cx, cy), lx, ly);
    }

    private static int FloorDiv64(int value)
    {
        // Arithmetic right shift implements floor division by 64 for two's-complement ints.
        return value >> 6;
    }

    public bool TryGetChunk(ChunkCoord coord, out WorldChunk? chunk)
    {
        return _map.TryGetValue(coord, out chunk);
    }

    public void ComputeChunkDeposits(ChunkCoord coord, out WorldZone zone, out ushort oil, out ushort ore, out ushort chem)
    {
        zone = ComputeZone(coord);
        FixedRng rng = new(FixedRng.HashCoords(_worldSeed, coord.X, coord.Y));

        oil = zone switch
        {
            WorldZone.Zone0Core => (ushort)rng.NextInt(250, 450),
            WorldZone.Zone1IndustrialBelt => (ushort)rng.NextInt(450, 750),
            _ => (ushort)rng.NextInt(750, 1200),
        };
        ore = zone switch
        {
            WorldZone.Zone0Core => (ushort)rng.NextInt(200, 400),
            WorldZone.Zone1IndustrialBelt => (ushort)rng.NextInt(400, 700),
            _ => (ushort)rng.NextInt(700, 1100),
        };
        chem = zone switch
        {
            WorldZone.Zone0Core => (ushort)rng.NextInt(0, 120),
            WorldZone.Zone1IndustrialBelt => (ushort)rng.NextInt(200, 500),
            _ => (ushort)rng.NextInt(500, 950),
        };
    }

    public WorldChunk GetOrCreateChunk(ChunkCoord coord)
    {
        if (_map.TryGetValue(coord, out WorldChunk? existing))
        {
            return existing;
        }

        ComputeChunkDeposits(coord, out WorldZone zone, out ushort oil, out ushort ore, out ushort chem);
        return CreateChunkInternal(coord, zone, oil, ore, chem);
    }

    internal WorldChunk GetOrCreateChunkWithDeposits(ChunkCoord coord, ushort oil, ushort ore, ushort chem)
    {
        if (_map.TryGetValue(coord, out WorldChunk? existing))
        {
            return existing;
        }

        WorldZone zone = ComputeZone(coord);
        return CreateChunkInternal(coord, zone, oil, ore, chem);
    }

    private WorldChunk CreateChunkInternal(ChunkCoord coord, WorldZone zone, ushort oil, ushort ore, ushort chem)
    {
        FixedRng rng = new(FixedRng.HashCoords(_worldSeed, coord.X, coord.Y));
        WorldChunk chunk = new(coord, zone, oil, ore, chem);
        for (int i = 0; i < SimConstants.ChunkCellCount; i++)
        {
            chunk.Surface[i].SnowDepth = (byte)rng.NextInt(8, 28);
            chunk.Visibility[i].OpticalMask = 255;
        }

        _map.Add(coord, chunk);
        InsertOrdered(chunk);
        return chunk;
    }

    public void MarkThermalDirtyInRadius(int tileX, int tileY, int radiusTiles)
    {
        int minCx = FloorDiv64(tileX - radiusTiles);
        int maxCx = FloorDiv64(tileX + radiusTiles);
        int minCy = FloorDiv64(tileY - radiusTiles);
        int maxCy = FloorDiv64(tileY + radiusTiles);

        for (int cy = minCy; cy <= maxCy; cy++)
        {
            for (int cx = minCx; cx <= maxCx; cx++)
            {
                WorldChunk chunk = GetOrCreateChunk(new ChunkCoord(cx, cy));
                chunk.DirtyThermal = true;
            }
        }
    }

    public void MarkAllThermalDirty()
    {
        for (int i = 0; i < _orderedChunks.Count; i++)
        {
            _orderedChunks[i].DirtyThermal = true;
        }
    }

    public float GetTemperatureAt(int tileX, int tileY, float fallbackAmbient)
    {
        (ChunkCoord coord, int lx, int ly) = WorldToChunk(tileX, tileY);
        if (_map.TryGetValue(coord, out WorldChunk? chunk))
        {
            return chunk.Thermal[WorldChunk.CellIndex(lx, ly)];
        }

        return fallbackAmbient;
    }

    public SurfaceCell GetSurfaceAt(int tileX, int tileY)
    {
        (ChunkCoord coord, int lx, int ly) = WorldToChunk(tileX, tileY);
        if (_map.TryGetValue(coord, out WorldChunk? chunk))
        {
            return chunk.Surface[WorldChunk.CellIndex(lx, ly)];
        }

        return default;
    }

    public bool HasAnyDirtyThermal()
    {
        for (int i = 0; i < _orderedChunks.Count; i++)
        {
            if (_orderedChunks[i].DirtyThermal)
            {
                return true;
            }
        }

        return false;
    }

    private void InsertOrdered(WorldChunk chunk)
    {
        int insertAt = _orderedChunks.Count;
        while (insertAt > 0 && _orderedChunks[insertAt - 1].Coord.CompareTo(chunk.Coord) > 0)
        {
            insertAt--;
        }

        _orderedChunks.Insert(insertAt, chunk);
    }
}
