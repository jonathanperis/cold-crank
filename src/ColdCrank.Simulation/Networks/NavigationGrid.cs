using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

/// <summary>
/// Deterministic AOT-safe grid navigation (zero reflection, zero Dictionary iteration, zero per-tick GC).
/// Provides:
///  - FlowFieldCache (128 LRU slots, 97x97 window) for citizens heading to Housing/Canteens/Workplaces/Hospitals.
///  - Bounded grid A* (512 expansions, octile heuristic) for vehicles, convoys, and raiders.
/// Respects building footprints, rubble (impassable to heavy vehicles), and snow-depth weights.
/// </summary>
public sealed class NavigationGrid
{
    public const int WindowRadius = 48;
    public const int WindowSize = (WindowRadius * 2) + 1; // 97
    public const int WindowCells = WindowSize * WindowSize; // 9409
    private const int MaxFlowFields = 512;
    private const int FlowLookupSize = 2048;
    private const int FlowLookupMask = FlowLookupSize - 1;
    private const int MaxAStarCache = 1024;
    private const int AStarCacheMask = MaxAStarCache - 1;
    private const int MaxAStarExpansions = 512;

    // 8-direction offsets (0=none, 1..8=E,NE,N,NW,W,SW,S,SE)
    private static readonly int[] DirX = [0, 1, 1, 0, -1, -1, -1, 0, 1];
    private static readonly int[] DirY = [0, 0, -1, -1, -1, 0, 1, 1, 1];
    private static readonly float[] DirNormX = [0f, 1f, 0.70710677f, 0f, -0.70710677f, -1f, -0.70710677f, 0f, 0.70710677f];
    private static readonly float[] DirNormY = [0f, 0f, -0.70710677f, -1f, -0.70710677f, 0f, 0.70710677f, 1f, 0.70710677f];

    // Open-addressed dynamically resizing tile blocker set (bit0 = solid for citizens, bit1 = solid for vehicles)
    private long[] _blockerKeys = new long[16384];
    private byte[] _blockerFlags = new byte[16384];
    private int _blockerCount;
    private int _builtSolidVersion = -1;

    // Solid building AABB list for O(SolidBuildings) window stamping into _costGrid (avoids 9,409 hash probes per flow field)
    private int[] _solidMinX = new int[256];
    private int[] _solidMaxX = new int[256];
    private int[] _solidMinY = new int[256];
    private int[] _solidMaxY = new int[256];
    private byte[] _solidMask = new byte[256];
    private int _solidRectCount;

    // Pre-sampled 97x97 tile cost scratch for Dijkstra flow field (4 chunk lookups instead of ~150k dictionary lookups!)
    private readonly short[] _costGrid = new short[WindowCells];

    private struct FlowFieldEntry
    {
        public int GoalX;
        public int GoalY;
        public long Version;
        public int LastUsed;
        public byte Valid;
        public byte[] Dirs; // length = WindowCells
    }

    private readonly FlowFieldEntry[] _flowCache = new FlowFieldEntry[MaxFlowFields];
    private readonly int[] _flowLookup = new int[FlowLookupSize]; // stores slot + 1
    private long _flowLookupVer = -1;
    private int _useClock;

    private struct AStarCacheEntry
    {
        public int Sx, Sy, Gx, Gy;
        public byte AvoidRubble;
        public long Version;
        public byte Dir;
        public byte Valid;
    }

    private readonly AStarCacheEntry[] _astarCache = new AStarCacheEntry[MaxAStarCache];

    // Reusable flat scratch buffers for Dijkstra & A*
    private readonly int[] _gScore = new int[WindowCells];
    private readonly int[] _parent = new int[WindowCells];
    private readonly int[] _openStamp = new int[WindowCells];
    private readonly int[] _closedStamp = new int[WindowCells];
    private int _stamp;

    // Indexed binary min-heap keyed by (cost, tie, cellIdx); bounded strictly to WindowCells.
    private readonly int[] _heapCost = new int[WindowCells];
    private readonly int[] _heapTie = new int[WindowCells];
    private readonly int[] _heapCell = new int[WindowCells];
    private readonly int[] _heapPos = new int[WindowCells];
    private readonly int[] _heapStamp = new int[WindowCells];
    private int _heapSize;

    // Fast packed-ulong hole-sift min-heap for GetOrBuildFlowField (key = ((ulong)cost << 32) | (uint)cell).
    private readonly ulong[] _flowHeapKey = new ulong[WindowCells];
    private int _flowHeapSize;

    public NavigationGrid()
    {
        Array.Fill(_blockerFlags, (byte)0);
    }

    public void Invalidate()
    {
        _builtSolidVersion = -1;
        for (int i = 0; i < MaxFlowFields; i++) _flowCache[i].Valid = 0;
        Array.Clear(_flowLookup, 0, FlowLookupSize);
        _flowLookupVer = -1;
        for (int i = 0; i < MaxAStarCache; i++) _astarCache[i].Valid = 0;
    }

    private static int HashTile(long key, int mask)
    {
        ulong u = (ulong)key;
        u ^= u >> 30;
        u *= 0xBF58476D1CE4E5B9UL;
        u ^= u >> 27;
        return (int)(u & (ulong)mask);
    }

    private static int HashFlowKey(int gx, int gy)
    {
        ulong u = (ulong)(((long)gx << 32) | (uint)gy);
        u ^= u >> 30;
        u *= 0xBF58476D1CE4E5B9UL;
        u ^= u >> 27;
        return (int)(u & FlowLookupMask);
    }

    private void GrowBlockerTable()
    {
        int newSize = _blockerKeys.Length * 2;
        int newMask = newSize - 1;
        long[] newKeys = new long[newSize];
        byte[] newFlags = new byte[newSize];
        for (int i = 0; i < _blockerKeys.Length; i++)
        {
            if (_blockerFlags[i] == 0) continue;
            long key = _blockerKeys[i];
            int idx = HashTile(key, newMask);
            for (int probe = 0; probe < newSize; probe++)
            {
                int slot = (idx + probe) & newMask;
                if (newFlags[slot] == 0)
                {
                    newKeys[slot] = key;
                    newFlags[slot] = _blockerFlags[i];
                    break;
                }
            }
        }
        _blockerKeys = newKeys;
        _blockerFlags = newFlags;
    }

    private void EnsureBlockers(SimulationWorld world)
    {
        if (_builtSolidVersion == world.SolidBuildingVersion)
        {
            return;
        }

        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Array.Clear(_blockerFlags, 0, _blockerFlags.Length);
        _blockerCount = 0;
        _solidRectCount = 0;
        Span<BuildingComponent> bData = world.Buildings.Data;

        for (int bi = 0; bi < bEntities.Length; bi++)
        {
            ushort defId = bData[bi].DefId;
            if (defId == (ushort)VisualKind.BuildingRailTrack
                || defId == (ushort)VisualKind.BuildingPipe
                || defId == (ushort)VisualKind.BuildingHeatedPipe
                || defId == (ushort)VisualKind.BuildingValve
                || defId == (ushort)VisualKind.BuildingRuined)
            {
                continue;
            }

            SpatialCollisionSystem.GetBuildingHalfExtents(defId, out float hw, out float hd);
            if (hw <= 0.01f || hd <= 0.01f) continue;

            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bEntities[bi]);
            float bx = tr.CurrX + 0.5f;
            float bz = tr.CurrY + 0.5f;
            int minX = (int)MathF.Floor(bx - hw + 0.15f);
            int maxX = (int)MathF.Floor(bx + hw - 0.15f);
            int minY = (int)MathF.Floor(bz - hd + 0.15f);
            int maxY = (int)MathF.Floor(bz + hd - 0.15f);
            byte mask = defId == (ushort)VisualKind.BuildingTrainStation ? (byte)1 : (byte)3;

            if (_solidRectCount == _solidMinX.Length)
            {
                int newCap = _solidMinX.Length * 2;
                Array.Resize(ref _solidMinX, newCap);
                Array.Resize(ref _solidMaxX, newCap);
                Array.Resize(ref _solidMinY, newCap);
                Array.Resize(ref _solidMaxY, newCap);
                Array.Resize(ref _solidMask, newCap);
            }
            _solidMinX[_solidRectCount] = minX;
            _solidMaxX[_solidRectCount] = maxX;
            _solidMinY[_solidRectCount] = minY;
            _solidMaxY[_solidRectCount] = maxY;
            _solidMask[_solidRectCount] = mask;
            _solidRectCount++;

            for (int y = minY; y <= maxY; y++)
            {
                for (int x = minX; x <= maxX; x++)
                {
                    SetBlockerFlag(x, y, mask);
                }
            }
        }

        _builtSolidVersion = world.SolidBuildingVersion;
    }

    private void SetBlockerFlag(int x, int y, byte mask)
    {
        if (_blockerCount * 2 >= _blockerKeys.Length)
        {
            GrowBlockerTable();
        }
        int tableMask = _blockerKeys.Length - 1;
        long key = ((long)x << 32) | (uint)y;
        int idx = HashTile(key, tableMask);
        for (int probe = 0; probe < _blockerKeys.Length; probe++)
        {
            int slot = (idx + probe) & tableMask;
            if (_blockerFlags[slot] == 0)
            {
                _blockerKeys[slot] = key;
                _blockerFlags[slot] = mask;
                _blockerCount++;
                return;
            }
            if (_blockerKeys[slot] == key)
            {
                _blockerFlags[slot] |= mask;
                return;
            }
        }
    }

    private byte GetBlockerFlag(int x, int y)
    {
        int tableMask = _blockerKeys.Length - 1;
        long key = ((long)x << 32) | (uint)y;
        int idx = HashTile(key, tableMask);
        for (int probe = 0; probe < _blockerKeys.Length; probe++)
        {
            int slot = (idx + probe) & tableMask;
            byte f = _blockerFlags[slot];
            if (f == 0) return 0;
            if (_blockerKeys[slot] == key) return f;
        }
        return 0;
    }

    private int GetTileMoveCost(SimulationWorld world, int tx, int ty, bool isVehicle, bool avoidRubble, int goalX, int goalY, int startX = int.MinValue, int startY = int.MinValue)
    {
        // Allow stepping out of multi-tile start / into multi-tile goal building footprints (max half-extent ~2.3 tiles).
        bool isStartOrGoal = (Math.Abs(tx - goalX) <= 2 && Math.Abs(ty - goalY) <= 2) ||
                             (startX != int.MinValue && Math.Abs(tx - startX) <= 2 && Math.Abs(ty - startY) <= 2);
        if (!isStartOrGoal)
        {
            byte bf = GetBlockerFlag(tx, ty);
            if ((bf & (isVehicle ? 2 : 1)) != 0)
            {
                return -1;
            }
        }

        SurfaceCell cell = world.Chunks.GetSurfaceAt(tx, ty);
        if (cell.TerrainKind == 1)
        {
            return -1;
        }
        if (avoidRubble && cell.RubbleLevel >= 120 && !isStartOrGoal)
        {
            return -1;
        }

        int cost = cell.RoadTier switch
        {
            3 => 6,
            2 => 11,
            1 => 14,
            _ => 22,
        };
        cost += (cell.SnowDepth >> 4) * 2;
        if (!avoidRubble && cell.RubbleLevel >= 120)
        {
            cost += 18;
        }
        return cost;
    }

    private int NextStamp()
    {
        _stamp++;
        if (_stamp >= int.MaxValue - 2)
        {
            Array.Clear(_openStamp, 0, WindowCells);
            Array.Clear(_closedStamp, 0, WindowCells);
            Array.Clear(_heapStamp, 0, WindowCells);
            _stamp = 1;
        }
        return _stamp;
    }

    private void HeapSwap(int a, int b)
    {
        int ca = _heapCost[a], ta = _heapTie[a], ida = _heapCell[a];
        int cb = _heapCost[b], tb = _heapTie[b], idb = _heapCell[b];
        _heapCost[a] = cb; _heapTie[a] = tb; _heapCell[a] = idb; _heapPos[idb] = a;
        _heapCost[b] = ca; _heapTie[b] = ta; _heapCell[b] = ida; _heapPos[ida] = b;
    }

    private bool HeapLess(int costA, int tieA, int cellA, int costB, int tieB, int cellB)
    {
        return costA < costB || (costA == costB && (tieA < tieB || (tieA == tieB && cellA < cellB)));
    }

    private void HeapPushOrDecrease(int cost, int tie, int cell, int stamp)
    {
        if (_heapStamp[cell] == stamp && _heapPos[cell] >= 0)
        {
            int pos = _heapPos[cell];
            if (HeapLess(cost, tie, cell, _heapCost[pos], _heapTie[pos], cell))
            {
                _heapCost[pos] = cost;
                _heapTie[pos] = tie;
                while (pos > 0)
                {
                    int p = (pos - 1) >> 1;
                    if (!HeapLess(_heapCost[pos], _heapTie[pos], _heapCell[pos], _heapCost[p], _heapTie[p], _heapCell[p]))
                        break;
                    HeapSwap(pos, p);
                    pos = p;
                }
            }
            return;
        }

        int i = _heapSize++;
        _heapCost[i] = cost;
        _heapTie[i] = tie;
        _heapCell[i] = cell;
        _heapPos[cell] = i;
        _heapStamp[cell] = stamp;
        while (i > 0)
        {
            int p = (i - 1) >> 1;
            if (!HeapLess(_heapCost[i], _heapTie[i], _heapCell[i], _heapCost[p], _heapTie[p], _heapCell[p]))
                break;
            HeapSwap(i, p);
            i = p;
        }
    }

    private void HeapPop(out int cost, out int tie, out int cell)
    {
        cost = _heapCost[0];
        tie = _heapTie[0];
        cell = _heapCell[0];
        _heapPos[cell] = -1;
        int last = --_heapSize;
        if (last <= 0) return;

        int lc = _heapCost[last];
        int lt = _heapTie[last];
        int li = _heapCell[last];
        _heapCost[0] = lc;
        _heapTie[0] = lt;
        _heapCell[0] = li;
        _heapPos[li] = 0;

        int i = 0;
        while (true)
        {
            int l = (i << 1) + 1;
            if (l >= last) break;
            int r = l + 1;
            int best = l;
            if (r < last && HeapLess(_heapCost[r], _heapTie[r], _heapCell[r], _heapCost[l], _heapTie[l], _heapCell[l]))
            {
                best = r;
            }
            if (!HeapLess(_heapCost[best], _heapTie[best], _heapCell[best], _heapCost[i], _heapTie[i], _heapCell[i]))
            {
                break;
            }
            HeapSwap(i, best);
            i = best;
        }
    }

    private void ProjectSubGoal(SimulationWorld world, int fx, int fy, ref int gx, ref int gy, bool isVehicle)
    {
        int dx = gx - fx;
        int dy = gy - fy;
        int maxComp = Math.Max(Math.Abs(dx), Math.Abs(dy));
        if (maxComp <= WindowRadius - 2) return;
        float scale = (float)(WindowRadius - 4) / maxComp;
        // Quantize projected sub-goals to 4-tile grid so moving citizens share LRU flow slots instead of thrashing.
        int sgx = (fx + (int)MathF.Round(dx * scale)) & ~3;
        int sgy = (fy + (int)MathF.Round(dy * scale)) & ~3;
        byte blockBit = isVehicle ? (byte)2 : (byte)1;
        bool IsSubGoalBlocked(int px, int py)
        {
            if ((GetBlockerFlag(px, py) & blockBit) != 0) return true;
            var s = world.Chunks.GetSurfaceAt(px, py);
            return s.TerrainKind == 1 || (isVehicle && s.RubbleLevel >= 120);
        }
        if (IsSubGoalBlocked(sgx, sgy))
        {
            for (int r = 1; r <= 3; r++)
            {
                for (int oy = -r; oy <= r; oy++)
                {
                    for (int ox = -r; ox <= r; ox++)
                    {
                        if (!IsSubGoalBlocked(sgx + ox, sgy + oy))
                        {
                            gx = sgx + ox;
                            gy = sgy + oy;
                            return;
                        }
                    }
                }
            }
        }
        gx = sgx;
        gy = sgy;
    }

    public void GetCitizenMoveDirection(
        SimulationWorld world,
        float fromX, float fromY,
        float tgtX, float tgtY,
        out float dirX, out float dirY)
    {
        float dx = tgtX - fromX;
        float dy = tgtY - fromY;
        float dist = MathF.Sqrt((dx * dx) + (dy * dy));
        if (dist <= 1.6f)
        {
            if (dist > 0.0001f) { dirX = dx / dist; dirY = dy / dist; }
            else { dirX = 0f; dirY = 0f; }
            return;
        }

        int fx = (int)MathF.Floor(fromX);
        int fy = (int)MathF.Floor(fromY);
        int gx = (int)MathF.Floor(tgtX);
        int gy = (int)MathF.Floor(tgtY);
        EnsureBlockers(world);
        ProjectSubGoal(world, fx, fy, ref gx, ref gy, isVehicle: false);
        int lx = fx - gx + WindowRadius;
        int ly = fy - gy + WindowRadius;
        if ((uint)lx >= WindowSize || (uint)ly >= WindowSize)
        {
            dirX = dx / dist;
            dirY = dy / dist;
            return;
        }

        int slot = GetOrBuildFlowField(world, gx, gy);
        byte[] dirs = _flowCache[slot].Dirs;
        byte dir = dirs[(ly * WindowSize) + lx];
        if (dir == 0)
        {
            // Adjacent-cell fallback (r=1..3) when standing inside a standard 5x5 building footprint:
            // pick the valid exit cell closest to the goal (never blindly picking NW backwards!).
            int bestOx = 0, bestOy = 0;
            int bestDistSq = int.MaxValue;
            for (int r = 1; r <= 3 && bestDistSq == int.MaxValue; r++)
            {
                for (int oy = -r; oy <= r; oy++)
                {
                    for (int ox = -r; ox <= r; ox++)
                    {
                        if (Math.Max(Math.Abs(ox), Math.Abs(oy)) != r) continue;
                        int nx = lx + ox;
                        int ny = ly + oy;
                        if ((uint)nx < WindowSize && (uint)ny < WindowSize && dirs[(ny * WindowSize) + nx] is >= 1 and <= 8)
                        {
                            int dgx = (fx + ox) - gx;
                            int dgy = (fy + oy) - gy;
                            int dSq = (dgx * dgx) + (dgy * dgy);
                            if (dSq < bestDistSq)
                            {
                                bestDistSq = dSq;
                                bestOx = ox;
                                bestOy = oy;
                            }
                        }
                    }
                }
            }
            if (bestDistSq != int.MaxValue)
            {
                float nextCx = fx + bestOx + 0.5f;
                float nextCy = fy + bestOy + 0.5f;
                float ndx = nextCx - fromX;
                float ndy = nextCy - fromY;
                float nLen = MathF.Sqrt((ndx * ndx) + (ndy * ndy));
                if (nLen > 0.05f)
                {
                    dirX = ndx / nLen;
                    dirY = ndy / nLen;
                    return;
                }
            }
        }
        if (dir is >= 1 and <= 8)
        {
            float nextCx = fx + DirX[dir] + 0.5f;
            float nextCy = fy + DirY[dir] + 0.5f;
            float ndx = nextCx - fromX;
            float ndy = nextCy - fromY;
            float nLen = MathF.Sqrt((ndx * ndx) + (ndy * ndy));
            if (nLen > 0.05f)
            {
                dirX = ndx / nLen;
                dirY = ndy / nLen;
                return;
            }
            dirX = DirNormX[dir];
            dirY = DirNormY[dir];
            return;
        }

        dirX = dx / dist;
        dirY = dy / dist;
    }

    private void PopulateCitizenCostGrid(SimulationWorld world, int ox, int oy, int gx, int gy)
    {
        // Default cost for unloaded chunks: RoadTier=0, SnowDepth=0, RubbleLevel=0 -> 22.
        Array.Fill(_costGrid, (short)22);

        int maxWx = ox + WindowSize - 1;
        int maxWy = oy + WindowSize - 1;
        int minCx = ox >> 6;
        int maxCx = maxWx >> 6;
        int minCy = oy >> 6;
        int maxCy = maxWy >> 6;

        for (int cy = minCy; cy <= maxCy; cy++)
        {
            int cOy = cy * SimConstants.ChunkSize;
            int yStart = Math.Max(oy, cOy);
            int yEnd = Math.Min(maxWy, cOy + SimConstants.ChunkSize - 1);
            for (int cx = minCx; cx <= maxCx; cx++)
            {
                if (!world.Chunks.TryGetChunk(new ChunkCoord(cx, cy), out WorldChunk? ch) || ch == null)
                {
                    continue;
                }
                int cOx = cx * SimConstants.ChunkSize;
                int xStart = Math.Max(ox, cOx);
                int xEnd = Math.Min(maxWx, cOx + SimConstants.ChunkSize - 1);
                SurfaceCell[] surface = ch.Surface;

                for (int wy = yStart; wy <= yEnd; wy++)
                {
                    int cRow = (wy - cOy) * SimConstants.ChunkSize;
                    int gRow = (wy - oy) * WindowSize;
                    for (int wx = xStart; wx <= xEnd; wx++)
                    {
                        SurfaceCell cell = surface[cRow + (wx - cOx)];
                        if (cell.TerrainKind == 1)
                        {
                            _costGrid[gRow + (wx - ox)] = -1;
                            continue;
                        }
                        int cost = cell.RoadTier switch
                        {
                            3 => 6,
                            2 => 11,
                            1 => 14,
                            _ => 22,
                        };
                        cost += (cell.SnowDepth >> 4) * 2;
                        if (cell.RubbleLevel >= 120)
                        {
                            cost += 18;
                        }
                        _costGrid[gRow + (wx - ox)] = (short)cost;
                    }
                }
            }
        }

        // Stamp citizen-blocking solid building footprints (bit 1), skipping the 5x5 goal exemption zone.
        int gMinX = gx - 2, gMaxX = gx + 2;
        int gMinY = gy - 2, gMaxY = gy + 2;
        for (int i = 0; i < _solidRectCount; i++)
        {
            if ((_solidMask[i] & 1) == 0) continue;
            int bx0 = _solidMinX[i];
            int bx1 = _solidMaxX[i];
            if (bx1 < ox || bx0 > maxWx) continue;
            int by0 = _solidMinY[i];
            int by1 = _solidMaxY[i];
            if (by1 < oy || by0 > maxWy) continue;

            if (bx0 < ox) bx0 = ox;
            if (bx1 > maxWx) bx1 = maxWx;
            if (by0 < oy) by0 = oy;
            if (by1 > maxWy) by1 = maxWy;

            for (int wy = by0; wy <= by1; wy++)
            {
                bool yInGoal = wy >= gMinY && wy <= gMaxY;
                int gRow = (wy - oy) * WindowSize;
                for (int wx = bx0; wx <= bx1; wx++)
                {
                    if (yInGoal && wx >= gMinX && wx <= gMaxX) continue;
                    _costGrid[gRow + (wx - ox)] = -1;
                }
            }
        }
    }

    private void FlowHeapInsert(int cost, int cell)
    {
        ulong key = ((ulong)(uint)cost << 32) | (uint)cell;
        int[] heapPos = _heapPos;
        ulong[] heapKey = _flowHeapKey;
        int pos = _flowHeapSize++;
        while (pos > 0)
        {
            int p = (pos - 1) >> 1;
            ulong pKey = heapKey[p];
            if (key >= pKey) break;
            heapKey[pos] = pKey;
            heapPos[(int)(uint)pKey] = pos;
            pos = p;
        }
        heapKey[pos] = key;
        heapPos[cell] = pos;
    }

    private void FlowHeapDecreaseKey(int cost, int cell)
    {
        ulong key = ((ulong)(uint)cost << 32) | (uint)cell;
        int[] heapPos = _heapPos;
        ulong[] heapKey = _flowHeapKey;
        int pos = heapPos[cell];
        while (pos > 0)
        {
            int p = (pos - 1) >> 1;
            ulong pKey = heapKey[p];
            if (key >= pKey) break;
            heapKey[pos] = pKey;
            heapPos[(int)(uint)pKey] = pos;
            pos = p;
        }
        heapKey[pos] = key;
        heapPos[cell] = pos;
    }

    private ulong FlowHeapPop()
    {
        ulong[] heapKey = _flowHeapKey;
        int[] heapPos = _heapPos;
        ulong top = heapKey[0];
        heapPos[(int)(uint)top] = -1;
        int last = --_flowHeapSize;
        if (last <= 0) return top;

        ulong lastKey = heapKey[last];
        int i = 0;
        int half = last >> 1;
        while (i < half)
        {
            int l = (i << 1) + 1;
            int r = l + 1;
            int best = (r < last && heapKey[r] < heapKey[l]) ? r : l;
            ulong bestKey = heapKey[best];
            if (lastKey <= bestKey) break;
            heapKey[i] = bestKey;
            heapPos[(int)(uint)bestKey] = i;
            i = best;
        }
        heapKey[i] = lastKey;
        heapPos[(int)(uint)lastKey] = i;
        return top;
    }

    private int GetOrBuildFlowField(SimulationWorld world, int gx, int gy)
    {
        long ver = ((long)world.SolidBuildingVersion << 32) | (uint)world.SurfaceCostVersion;
        if (_flowLookupVer != ver)
        {
            Array.Clear(_flowLookup, 0, FlowLookupSize);
            _flowLookupVer = ver;
        }

        int h = HashFlowKey(gx, gy);
        for (int probe = 0; probe < FlowLookupSize; probe++)
        {
            int val = _flowLookup[(h + probe) & FlowLookupMask];
            if (val == 0) break;
            int s = val - 1;
            if (_flowCache[s].Valid != 0 && _flowCache[s].Version == ver && _flowCache[s].GoalX == gx && _flowCache[s].GoalY == gy)
            {
                _flowCache[s].LastUsed = ++_useClock;
                return s;
            }
        }

        int oldestSlot = 0;
        int oldestTick = int.MaxValue;
        for (int i = 0; i < MaxFlowFields; i++)
        {
            if (_flowCache[i].Valid == 0 || _flowCache[i].Version != ver)
            {
                oldestSlot = i;
                oldestTick = -1;
                break;
            }
            if (_flowCache[i].LastUsed < oldestTick)
            {
                oldestTick = _flowCache[i].LastUsed;
                oldestSlot = i;
            }
        }
        bool evictedSameVer = _flowCache[oldestSlot].Valid != 0 && _flowCache[oldestSlot].Version == ver;

        if (_flowCache[oldestSlot].Dirs == null)
        {
            _flowCache[oldestSlot].Dirs = new byte[WindowCells];
        }
        byte[] dirs = _flowCache[oldestSlot].Dirs;
        Array.Clear(dirs, 0, WindowCells);

        int ox = gx - WindowRadius;
        int oy = gy - WindowRadius;
        PopulateCitizenCostGrid(world, ox, oy, gx, gy);

        int stamp = NextStamp();
        _flowHeapSize = 0;
        int goalLocal = (WindowRadius * WindowSize) + WindowRadius;
        int[] gScore = _gScore;
        int[] openStamp = _openStamp;
        int[] closedStamp = _closedStamp;
        gScore[goalLocal] = 0;
        openStamp[goalLocal] = stamp;
        FlowHeapInsert(0, goalLocal);

        short[] costGrid = _costGrid;
        while (_flowHeapSize > 0)
        {
            ulong top = FlowHeapPop();
            int curCost = (int)(top >> 32);
            int curIdx = (int)(uint)top;
            closedStamp[curIdx] = stamp;

            int cy = curIdx / WindowSize;
            int cx = curIdx - (cy * WindowSize);

            // Exact d=1..8 order (E, NE, N, NW, W, SW, S, SE) unrolled with split Insert/DecreaseKey (zero _heapStamp traffic).
            bool canE = cx + 1 < WindowSize;
            bool canW = cx > 0;
            bool canN = cy > 0;
            bool canS = cy + 1 < WindowSize;

            int costE = canE ? costGrid[curIdx + 1] : -1;
            int costN = canN ? costGrid[curIdx - WindowSize] : -1;
            int costW = canW ? costGrid[curIdx - 1] : -1;
            int costS = canS ? costGrid[curIdx + WindowSize] : -1;

            // d=1: E (+1, 0), backDir=5
            if (costE >= 0)
            {
                int nIdx = curIdx + 1;
                if (closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + costE;
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 5; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 5; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
            // d=2: NE (+1, -1), backDir=6
            if (costE >= 0 && costN >= 0)
            {
                int nIdx = curIdx - WindowSize + 1;
                int sc = costGrid[nIdx];
                if (sc >= 0 && closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + ((sc * 14) / 10);
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 6; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 6; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
            // d=3: N (0, -1), backDir=7
            if (costN >= 0)
            {
                int nIdx = curIdx - WindowSize;
                if (closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + costN;
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 7; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 7; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
            // d=4: NW (-1, -1), backDir=8
            if (costW >= 0 && costN >= 0)
            {
                int nIdx = curIdx - WindowSize - 1;
                int sc = costGrid[nIdx];
                if (sc >= 0 && closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + ((sc * 14) / 10);
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 8; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 8; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
            // d=5: W (-1, 0), backDir=1
            if (costW >= 0)
            {
                int nIdx = curIdx - 1;
                if (closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + costW;
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 1; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 1; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
            // d=6: SW (-1, +1), backDir=2
            if (costW >= 0 && costS >= 0)
            {
                int nIdx = curIdx + WindowSize - 1;
                int sc = costGrid[nIdx];
                if (sc >= 0 && closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + ((sc * 14) / 10);
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 2; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 2; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
            // d=7: S (0, +1), backDir=3
            if (costS >= 0)
            {
                int nIdx = curIdx + WindowSize;
                if (closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + costS;
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 3; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 3; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
            // d=8: SE (+1, +1), backDir=4
            if (costE >= 0 && costS >= 0)
            {
                int nIdx = curIdx + WindowSize + 1;
                int sc = costGrid[nIdx];
                if (sc >= 0 && closedStamp[nIdx] != stamp)
                {
                    int nc = curCost + ((sc * 14) / 10);
                    if (openStamp[nIdx] != stamp) { openStamp[nIdx] = stamp; gScore[nIdx] = nc; dirs[nIdx] = 4; FlowHeapInsert(nc, nIdx); }
                    else if (nc < gScore[nIdx]) { gScore[nIdx] = nc; dirs[nIdx] = 4; FlowHeapDecreaseKey(nc, nIdx); }
                }
            }
        }

        _flowCache[oldestSlot].GoalX = gx;
        _flowCache[oldestSlot].GoalY = gy;
        _flowCache[oldestSlot].Version = ver;
        _flowCache[oldestSlot].LastUsed = ++_useClock;
        _flowCache[oldestSlot].Valid = 1;

        if (evictedSameVer)
        {
            Array.Clear(_flowLookup, 0, FlowLookupSize);
            for (int i = 0; i < MaxFlowFields; i++)
            {
                if (_flowCache[i].Valid != 0 && _flowCache[i].Version == ver)
                {
                    InsertFlowLookup(i, _flowCache[i].GoalX, _flowCache[i].GoalY);
                }
            }
        }
        else
        {
            InsertFlowLookup(oldestSlot, gx, gy);
        }
        return oldestSlot;
    }

    private void InsertFlowLookup(int slot, int gx, int gy)
    {
        int h = HashFlowKey(gx, gy);
        for (int probe = 0; probe < FlowLookupSize; probe++)
        {
            int idx = (h + probe) & FlowLookupMask;
            if (_flowLookup[idx] == 0)
            {
                _flowLookup[idx] = slot + 1;
                return;
            }
        }
    }

    public void GetVehicleMoveDirection(
        SimulationWorld world,
        float fromX, float fromY,
        float tgtX, float tgtY,
        bool avoidRubble,
        out float dirX, out float dirY)
    {
        float dx = tgtX - fromX;
        float dy = tgtY - fromY;
        float dist = MathF.Sqrt((dx * dx) + (dy * dy));
        if (dist <= 1.6f)
        {
            if (dist > 0.0001f) { dirX = dx / dist; dirY = dy / dist; }
            else { dirX = 0f; dirY = 0f; }
            return;
        }

        int sx = (int)MathF.Floor(fromX);
        int sy = (int)MathF.Floor(fromY);
        int gx = (int)MathF.Floor(tgtX);
        int gy = (int)MathF.Floor(tgtY);
        EnsureBlockers(world);
        ProjectSubGoal(world, sx, sy, ref gx, ref gy, isVehicle: true);
        int glx = gx - sx + WindowRadius;
        int gly = gy - sy + WindowRadius;
        if ((uint)glx >= WindowSize || (uint)gly >= WindowSize)
        {
            dirX = dx / dist;
            dirY = dy / dist;
            return;
        }

        long ver = ((long)world.SolidBuildingVersion << 32) | (uint)world.SurfaceCostVersion;
        byte ar = avoidRubble ? (byte)1 : (byte)0;

        ulong ah = ((ulong)(uint)sx * 0x9E3779B185EBCA87UL)
                 ^ ((ulong)(uint)sy * 0xC2B2AE3D27D4EB4FUL)
                 ^ ((ulong)(uint)gx * 0x165667B19E3779F9UL)
                 ^ ((ulong)(uint)gy * 0x85EBCA77C2B2AE63UL)
                 ^ ar;
        ah ^= ah >> 33;
        int aSlot = (int)(ah & AStarCacheMask);

        ref AStarCacheEntry ce = ref _astarCache[aSlot];
        if (ce.Valid != 0 && ce.Sx == sx && ce.Sy == sy && ce.Gx == gx && ce.Gy == gy && ce.AvoidRubble == ar && ce.Version == ver)
        {
            if (ce.Dir is >= 1 and <= 8)
            {
                dirX = DirNormX[ce.Dir];
                dirY = DirNormY[ce.Dir];
                return;
            }
            dirX = dx / dist;
            dirY = dy / dist;
            return;
        }

        byte bestDir = RunBoundedAStar(world, sx, sy, gx, gy, avoidRubble);
        ce = new AStarCacheEntry
        {
            Sx = sx, Sy = sy, Gx = gx, Gy = gy,
            AvoidRubble = ar, Version = ver, Dir = bestDir, Valid = 1,
        };

        if (bestDir is >= 1 and <= 8)
        {
            dirX = DirNormX[bestDir];
            dirY = DirNormY[bestDir];
            return;
        }

        dirX = dx / dist;
        dirY = dy / dist;
    }

    private int GetVehicleTileMoveCostCached(
        SimulationWorld world, int tx, int ty, bool avoidRubble, int goalX, int goalY, int startX, int startY,
        ref int lastCx, ref int lastCy, ref WorldChunk? lastChunk)
    {
        bool isStartOrGoal = (Math.Abs(tx - goalX) <= 2 && Math.Abs(ty - goalY) <= 2) ||
                             (Math.Abs(tx - startX) <= 2 && Math.Abs(ty - startY) <= 2);
        if (!isStartOrGoal)
        {
            if ((GetBlockerFlag(tx, ty) & 2) != 0)
            {
                return -1;
            }
        }

        int cx = tx >> 6;
        int cy = ty >> 6;
        if (cx != lastCx || cy != lastCy)
        {
            lastCx = cx;
            lastCy = cy;
            world.Chunks.TryGetChunk(new ChunkCoord(cx, cy), out lastChunk);
        }
        SurfaceCell cell = lastChunk != null
            ? lastChunk.Surface[((ty - (cy * SimConstants.ChunkSize)) * SimConstants.ChunkSize) + (tx - (cx * SimConstants.ChunkSize))]
            : default;
        if (cell.TerrainKind == 1)
        {
            return -1;
        }
        if (avoidRubble && cell.RubbleLevel >= 120 && !isStartOrGoal)
        {
            return -1;
        }

        int cost = cell.RoadTier switch
        {
            3 => 6,
            2 => 11,
            1 => 14,
            _ => 22,
        };
        cost += (cell.SnowDepth >> 4) * 2;
        if (!avoidRubble && cell.RubbleLevel >= 120)
        {
            cost += 18;
        }
        return cost;
    }

    private byte RunBoundedAStar(SimulationWorld world, int sx, int sy, int gx, int gy, bool avoidRubble)
    {
        int ox = sx - WindowRadius;
        int oy = sy - WindowRadius;
        int startIdx = (WindowRadius * WindowSize) + WindowRadius;
        int goalIdx = ((gy - oy) * WindowSize) + (gx - ox);

        int stamp = NextStamp();
        _heapSize = 0;
        _gScore[startIdx] = 0;
        _parent[startIdx] = -1;
        _openStamp[startIdx] = stamp;

        int startH = OctileH(sx, sy, gx, gy);
        HeapPushOrDecrease(startH, startH, startIdx, stamp);

        int bestVisited = startIdx;
        int bestH = startH;
        int expansions = 0;
        int lastCx = int.MinValue;
        int lastCy = int.MinValue;
        WorldChunk? lastChunk = null;

        while (_heapSize > 0 && expansions < MaxAStarExpansions)
        {
            HeapPop(out _, out int curH, out int curIdx);
            if (_closedStamp[curIdx] == stamp) continue;
            _closedStamp[curIdx] = stamp;
            expansions++;

            if (curIdx == goalIdx)
            {
                bestVisited = curIdx;
                break;
            }
            if (curH < bestH)
            {
                bestH = curH;
                bestVisited = curIdx;
            }

            int cy = curIdx / WindowSize;
            int cx = curIdx - (cy * WindowSize);
            int wx = ox + cx;
            int wy = oy + cy;
            int baseG = _gScore[curIdx];

            for (int d = 1; d <= 8; d++)
            {
                int nx = cx + DirX[d];
                int ny = cy + DirY[d];
                if ((uint)nx >= WindowSize || (uint)ny >= WindowSize) continue;

                int nIdx = (ny * WindowSize) + nx;
                if (_closedStamp[nIdx] == stamp) continue;

                int nwx = ox + nx;
                int nwy = oy + ny;
                int stepCost = GetVehicleTileMoveCostCached(world, nwx, nwy, avoidRubble, gx, gy, sx, sy, ref lastCx, ref lastCy, ref lastChunk);
                if (stepCost < 0) continue;

                if (DirX[d] != 0 && DirY[d] != 0)
                {
                    int c1 = GetVehicleTileMoveCostCached(world, nwx, wy, avoidRubble, gx, gy, sx, sy, ref lastCx, ref lastCy, ref lastChunk);
                    int c2 = GetVehicleTileMoveCostCached(world, wx, nwy, avoidRubble, gx, gy, sx, sy, ref lastCx, ref lastCy, ref lastChunk);
                    if (c1 < 0 || c2 < 0) continue;
                    stepCost = (stepCost * 14) / 10;
                }

                int newG = baseG + stepCost;
                if (_openStamp[nIdx] != stamp || newG < _gScore[nIdx])
                {
                    _openStamp[nIdx] = stamp;
                    _gScore[nIdx] = newG;
                    _parent[nIdx] = curIdx;
                    int h = OctileH(nwx, nwy, gx, gy);
                    HeapPushOrDecrease(newG + h, h, nIdx, stamp);
                }
            }
        }

        if (bestVisited == startIdx) return 0;

        int node = bestVisited;
        while (_parent[node] != -1 && _parent[node] != startIdx)
        {
            node = _parent[node];
        }
        int ny0 = node / WindowSize;
        int nx0 = node - (ny0 * WindowSize);
        int sdx = nx0 - WindowRadius;
        int sdy = ny0 - WindowRadius;
        for (int d = 1; d <= 8; d++)
        {
            if (DirX[d] == sdx && DirY[d] == sdy) return (byte)d;
        }
        return 0;
    }

    private static int OctileH(int ax, int ay, int bx, int by)
    {
        int dx = Math.Abs(ax - bx);
        int dy = Math.Abs(ay - by);
        int min = dx < dy ? dx : dy;
        int max = dx > dy ? dx : dy;
        return (10 * max) + (4 * min);
    }
}
