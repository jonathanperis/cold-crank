using System.Runtime.CompilerServices;
using ColdCrank.Simulation.Core;

namespace ColdCrank.Simulation.World;

public readonly struct PlowableRoadTile
{
    public readonly int ChunkIndex;
    public readonly int CellIndex;
    public readonly int WorldX;
    public readonly int WorldY;

    public PlowableRoadTile(int chunkIndex, int cellIndex, int worldX, int worldY)
    {
        ChunkIndex = chunkIndex;
        CellIndex = cellIndex;
        WorldX = worldX;
        WorldY = worldY;
    }
}

public sealed class ChunkManager
{
    public const int MaxChunks = 512;
    private readonly ulong _worldSeed;
    private readonly Dictionary<ChunkCoord, WorldChunk> _map = new();
    private readonly List<WorldChunk> _orderedChunks = new();
    private PlowableRoadTile[] _plowableRoads = [];
    private int _plowableRoadCount;
    private bool _roadIndexDirty = true;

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

    public bool CanCreateChunk(ChunkCoord coord)
    {
        return _map.ContainsKey(coord) || _orderedChunks.Count < MaxChunks;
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
        if (_map.ContainsKey(coord))
        {
            throw new InvalidDataException($"Duplicate chunk coordinate in save: ({coord.X},{coord.Y}).");
        }

        WorldZone zone = ComputeZone(coord);
        WorldChunk chunk = new(coord, zone, oil, ore, chem);
        _map.Add(coord, chunk);
        InsertOrdered(chunk);
        return chunk;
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

        StampProceduralTerrainFeatures(chunk, rng);

        _map.Add(coord, chunk);
        InsertOrdered(chunk);
        return chunk;
    }

    private static void StampProceduralTerrainFeatures(WorldChunk chunk, FixedRng rng)
    {
        // Zone 1 / Zone 2+: deterministic deposit patches & tactical ice ridges (leaving chunk borders open for roads/rails).
        if (chunk.Zone != WorldZone.Zone0Core)
        {
            int ridgeCount = chunk.Zone == WorldZone.Zone1IndustrialBelt ? 1 : 2;
            for (int r = 0; r < ridgeCount; r++)
            {
                int rx = rng.NextInt(8, SimConstants.ChunkSize - 12);
                int ry = rng.NextInt(8, SimConstants.ChunkSize - 12);
                int len = rng.NextInt(4, 8);
                bool horiz = rng.NextInt(0, 2) == 0;
                for (int k = 0; k < len; k++)
                {
                    int px = horiz ? rx + k : rx;
                    int py = horiz ? ry : ry + k;
                    if (px is >= 6 and < SimConstants.ChunkSize - 6 && py is >= 6 and < SimConstants.ChunkSize - 6)
                    {
                        chunk.Surface[WorldChunk.CellIndex(px, py)].TerrainKind = 1;
                    }
                }
            }
        }

        // Stamp deposit patch markers inside every chunk with matching richness (skip central [-44..44] in Zone0 only if core already occupied? No, Oil/Ore/Chem=2/3/4 are passable & buildable!).
        if (chunk.OilDepositRichness >= 200)
        {
            int ox = rng.NextInt(10, SimConstants.ChunkSize - 10);
            int oy = rng.NextInt(10, SimConstants.ChunkSize - 10);
            StampDepositPatchLocal(chunk, ox, oy, 2, 2);
        }
        if (chunk.OreDepositRichness >= 200)
        {
            int sx = rng.NextInt(10, SimConstants.ChunkSize - 10);
            int sy = rng.NextInt(10, SimConstants.ChunkSize - 10);
            StampDepositPatchLocal(chunk, sx, sy, 2, 3);
        }
        if (chunk.ChemicalDepositRichness >= 120)
        {
            int cx = rng.NextInt(10, SimConstants.ChunkSize - 10);
            int cy = rng.NextInt(10, SimConstants.ChunkSize - 10);
            StampDepositPatchLocal(chunk, cx, cy, 2, 4);
        }
    }

    private static void StampDepositPatchLocal(WorldChunk chunk, int cx, int cy, int r, byte terrainKind)
    {
        int rSq = r * r;
        for (int dy = -r; dy <= r; dy++)
        {
            for (int dx = -r; dx <= r; dx++)
            {
                if ((dx * dx) + (dy * dy) > rSq) continue;
                int px = cx + dx;
                int py = cy + dy;
                if (px < 0 || py < 0 || px >= SimConstants.ChunkSize || py >= SimConstants.ChunkSize) continue;
                int idx = WorldChunk.CellIndex(px, py);
                if (chunk.Surface[idx].TerrainKind != 1)
                {
                    chunk.Surface[idx].TerrainKind = terrainKind;
                }
            }
        }
    }

    public void StampDepositPatchWorld(int centerX, int centerY, int radius, byte terrainKind)
    {
        int rSq = radius * radius;
        for (int dy = -radius; dy <= radius; dy++)
        {
            for (int dx = -radius; dx <= radius; dx++)
            {
                if ((dx * dx) + (dy * dy) > rSq) continue;
                (ChunkCoord c, int lx, int ly) = WorldToChunk(centerX + dx, centerY + dy);
                WorldChunk ch = GetOrCreateChunk(c);
                int idx = WorldChunk.CellIndex(lx, ly);
                ch.Surface[idx].TerrainKind = terrainKind;
                ch.DirtySurface = true;
            }
        }
    }

    public bool HasDepositInFootprint(int tileX, int tileY, int radius, byte depositTerrainKind)
    {
        for (int dy = -radius; dy <= radius; dy++)
        {
            for (int dx = -radius; dx <= radius; dx++)
            {
                if (GetSurfaceAt(tileX + dx, tileY + dy).TerrainKind == depositTerrainKind)
                {
                    return true;
                }
            }
        }
        return false;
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
                ChunkCoord coord = new(cx, cy);
                if (TryGetChunk(coord, out WorldChunk? existing) && existing != null)
                {
                    existing.DirtyThermal = true;
                }
                else if (CanCreateChunk(coord))
                {
                    GetOrCreateChunk(coord).DirtyThermal = true;
                }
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

    public void MarkRoadIndexDirty()
    {
        _roadIndexDirty = true;
    }

    public ReadOnlySpan<PlowableRoadTile> GetPlowableRoadTiles()
    {
        if (_roadIndexDirty)
        {
            RebuildPlowableRoadIndex();
        }
        return new ReadOnlySpan<PlowableRoadTile>(_plowableRoads, 0, _plowableRoadCount);
    }

    private void RebuildPlowableRoadIndex()
    {
        int count = 0;
        for (int c = 0; c < _orderedChunks.Count; c++)
        {
            WorldChunk chunk = _orderedChunks[c];
            int ox = chunk.OriginTileX;
            int oy = chunk.OriginTileY;
            SurfaceCell[] surface = chunk.Surface;
            for (int ly = 0; ly < SimConstants.ChunkSize; ly++)
            {
                int row = ly * SimConstants.ChunkSize;
                for (int lx = 0; lx < SimConstants.ChunkSize; lx++)
                {
                    byte rt = surface[row + lx].RoadTier;
                    if (rt == 0 || rt == 3) continue;
                    if (count == _plowableRoads.Length)
                    {
                        int nextCap = _plowableRoads.Length == 0 ? 256 : _plowableRoads.Length * 2;
                        Array.Resize(ref _plowableRoads, nextCap);
                    }
                    _plowableRoads[count++] = new PlowableRoadTile(c, row + lx, ox + lx, oy + ly);
                }
            }
        }
        _plowableRoadCount = count;
        _roadIndexDirty = false;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public float GetTemperatureAt(int tileX, int tileY, float fallbackAmbient)
    {
        (ChunkCoord coord, int lx, int ly) = WorldToChunk(tileX, tileY);
        if (_map.TryGetValue(coord, out WorldChunk? chunk))
        {
            return chunk.Thermal[WorldChunk.CellIndex(lx, ly)];
        }

        return fallbackAmbient;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public SurfaceCell GetSurfaceAt(int tileX, int tileY)
    {
        (ChunkCoord coord, int lx, int ly) = WorldToChunk(tileX, tileY);
        if (_map.TryGetValue(coord, out WorldChunk? chunk))
        {
            return chunk.Surface[WorldChunk.CellIndex(lx, ly)];
        }

        return default;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public void GetSurfaceAndTempAt(int tileX, int tileY, float fallbackAmbient, out SurfaceCell cell, out float temp)
    {
        (ChunkCoord coord, int lx, int ly) = WorldToChunk(tileX, tileY);
        if (_map.TryGetValue(coord, out WorldChunk? chunk))
        {
            int idx = WorldChunk.CellIndex(lx, ly);
            cell = chunk.Surface[idx];
            temp = chunk.Thermal[idx];
            return;
        }

        cell = default;
        temp = fallbackAmbient;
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
        int lo = 0;
        int hi = _orderedChunks.Count;
        while (lo < hi)
        {
            int mid = lo + ((hi - lo) >> 1);
            if (_orderedChunks[mid].Coord.CompareTo(chunk.Coord) < 0)
            {
                lo = mid + 1;
            }
            else
            {
                hi = mid;
            }
        }

        _orderedChunks.Insert(lo, chunk);
        _roadIndexDirty = true;
    }
}
