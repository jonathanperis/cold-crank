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
    private const int MaxAStarCache = 64;
    private const int MaxAStarExpansions = 512;

    // 8-direction offsets (0=none, 1..8=E,NE,N,NW,W,SW,S,SE)
    private static readonly int[] DirX = [0, 1, 1, 0, -1, -1, -1, 0, 1];
    private static readonly int[] DirY = [0, 0, -1, -1, -1, 0, 1, 1, 1];
    private static readonly float[] DirNormX = [0f, 1f, 0.70710677f, 0f, -0.70710677f, -1f, -0.70710677f, 0f, 0.70710677f];
    private static readonly float[] DirNormY = [0f, 0f, -0.70710677f, -1f, -0.70710677f, 0f, 0.70710677f, 1f, 0.70710677f];

    // Open-addressed tile blocker set (bit0 = solid for citizens, bit1 = solid for vehicles)
    private const int BlockerTableSize = 16384;
    private const int BlockerTableMask = BlockerTableSize - 1;
    private readonly long[] _blockerKeys = new long[BlockerTableSize];
    private readonly byte[] _blockerFlags = new byte[BlockerTableSize];
    private int _builtNavVersion = -1;
    private int _builtBldCount = -1;

    private struct FlowFieldEntry
    {
        public int GoalX;
        public int GoalY;
        public int Version;
        public int LastUsed;
        public byte Valid;
        public byte[] Dirs; // length = WindowCells
    }

    private readonly FlowFieldEntry[] _flowCache = new FlowFieldEntry[MaxFlowFields];
    private readonly int[] _flowLookup = new int[FlowLookupSize]; // stores slot + 1
    private int _flowLookupVer = -1;
    private int _useClock;

    private struct AStarCacheEntry
    {
        public int Sx, Sy, Gx, Gy;
        public byte AvoidRubble;
        public int Version;
        public byte Dir;
        public byte Valid;
    }

    private readonly AStarCacheEntry[] _astarCache = new AStarCacheEntry[MaxAStarCache];
    private int _astarCursor;

    // Reusable flat scratch buffers for Dijkstra & A*
    private readonly int[] _gScore = new int[WindowCells];
    private readonly int[] _parent = new int[WindowCells];
    private readonly int[] _openStamp = new int[WindowCells];
    private readonly int[] _closedStamp = new int[WindowCells];
    private int _stamp;

    // Binary min-heap keyed by (cost, tie, cellIdx)
    private readonly int[] _heapCost = new int[WindowCells * 2];
    private readonly int[] _heapTie = new int[WindowCells * 2];
    private readonly int[] _heapCell = new int[WindowCells * 2];
    private int _heapSize;

    public NavigationGrid()
    {
        Array.Fill(_blockerFlags, (byte)0);
    }

    public void Invalidate()
    {
        _builtNavVersion = -1;
        _builtBldCount = -1;
        for (int i = 0; i < MaxFlowFields; i++) _flowCache[i].Valid = 0;
        Array.Clear(_flowLookup, 0, FlowLookupSize);
        _flowLookupVer = -1;
        for (int i = 0; i < MaxAStarCache; i++) _astarCache[i].Valid = 0;
    }

    private static int HashFlowKey(int gx, int gy)
    {
        ulong u = (ulong)(((long)gx << 32) | (uint)gy);
        u ^= u >> 30;
        u *= 0xBF58476D1CE4E5B9UL;
        u ^= u >> 27;
        return (int)(u & FlowLookupMask);
    }

    private static int HashTile(long key)
    {
        ulong u = (ulong)key;
        u ^= u >> 30;
        u *= 0xBF58476D1CE4E5B9UL;
        u ^= u >> 27;
        return (int)(u & BlockerTableMask);
    }

    private void EnsureBlockers(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        if (_builtNavVersion == world.NavTopologyVersion && _builtBldCount == bEntities.Length)
        {
            return;
        }

        Array.Clear(_blockerFlags, 0, BlockerTableSize);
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

            for (int y = minY; y <= maxY; y++)
            {
                for (int x = minX; x <= maxX; x++)
                {
                    SetBlockerFlag(x, y, mask);
                }
            }
        }

        _builtNavVersion = world.NavTopologyVersion;
        _builtBldCount = bEntities.Length;
    }

    private void SetBlockerFlag(int x, int y, byte mask)
    {
        long key = ((long)x << 32) | (uint)y;
        int idx = HashTile(key);
        for (int probe = 0; probe < BlockerTableSize; probe++)
        {
            int slot = (idx + probe) & BlockerTableMask;
            if (_blockerFlags[slot] == 0)
            {
                _blockerKeys[slot] = key;
                _blockerFlags[slot] = mask;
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
        long key = ((long)x << 32) | (uint)y;
        int idx = HashTile(key);
        for (int probe = 0; probe < BlockerTableSize; probe++)
        {
            int slot = (idx + probe) & BlockerTableMask;
            byte f = _blockerFlags[slot];
            if (f == 0) return 0;
            if (_blockerKeys[slot] == key) return f;
        }
        return 0;
    }

    private int GetTileMoveCost(SimulationWorld world, int tx, int ty, bool isVehicle, bool avoidRubble, int goalX, int goalY, int startX = int.MinValue, int startY = int.MinValue)
    {
        // Allow stepping out of start / into goal building footprints.
        bool isStartOrGoal = (Math.Abs(tx - goalX) <= 1 && Math.Abs(ty - goalY) <= 1) ||
                             (startX != int.MinValue && Math.Abs(tx - startX) <= 1 && Math.Abs(ty - startY) <= 1);
        if (!isStartOrGoal)
        {
            byte bf = GetBlockerFlag(tx, ty);
            if ((bf & (isVehicle ? 2 : 1)) != 0)
            {
                return -1;
            }
        }

        SurfaceCell cell = world.Chunks.GetSurfaceAt(tx, ty);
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
            _stamp = 1;
        }
        return _stamp;
    }

    private void HeapPush(int cost, int tie, int cell)
    {
        int i = _heapSize++;
        while (i > 0)
        {
            int p = (i - 1) >> 1;
            if (_heapCost[p] < cost || (_heapCost[p] == cost && (_heapTie[p] < tie || (_heapTie[p] == tie && _heapCell[p] <= cell))))
            {
                break;
            }
            _heapCost[i] = _heapCost[p];
            _heapTie[i] = _heapTie[p];
            _heapCell[i] = _heapCell[p];
            i = p;
        }
        _heapCost[i] = cost;
        _heapTie[i] = tie;
        _heapCell[i] = cell;
    }

    private void HeapPop(out int cost, out int tie, out int cell)
    {
        cost = _heapCost[0];
        tie = _heapTie[0];
        cell = _heapCell[0];
        int last = --_heapSize;
        if (last <= 0) return;

        int lc = _heapCost[last];
        int lt = _heapTie[last];
        int li = _heapCell[last];
        int i = 0;
        while (true)
        {
            int l = (i << 1) + 1;
            if (l >= last) break;
            int r = l + 1;
            int best = l;
            if (r < last)
            {
                if (_heapCost[r] < _heapCost[l] ||
                    (_heapCost[r] == _heapCost[l] && (_heapTie[r] < _heapTie[l] ||
                    (_heapTie[r] == _heapTie[l] && _heapCell[r] < _heapCell[l]))))
                {
                    best = r;
                }
            }
            if (lc < _heapCost[best] || (lc == _heapCost[best] && (lt < _heapTie[best] || (lt == _heapTie[best] && li <= _heapCell[best]))))
            {
                break;
            }
            _heapCost[i] = _heapCost[best];
            _heapTie[i] = _heapTie[best];
            _heapCell[i] = _heapCell[best];
            i = best;
        }
        _heapCost[i] = lc;
        _heapTie[i] = lt;
        _heapCell[i] = li;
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
        int lx = fx - gx + WindowRadius;
        int ly = fy - gy + WindowRadius;
        if ((uint)lx >= WindowSize || (uint)ly >= WindowSize)
        {
            dirX = dx / dist;
            dirY = dy / dist;
            return;
        }

        EnsureBlockers(world);
        int slot = GetOrBuildFlowField(world, gx, gy);
        byte dir = _flowCache[slot].Dirs[(ly * WindowSize) + lx];
        if (dir is >= 1 and <= 8)
        {
            // Steer toward center of the next tile along the flow field for smooth lane centering.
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

    private int GetOrBuildFlowField(SimulationWorld world, int gx, int gy)
    {
        int ver = world.NavTopologyVersion;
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

        int stamp = NextStamp();
        _heapSize = 0;
        int goalLocal = (WindowRadius * WindowSize) + WindowRadius;
        _gScore[goalLocal] = 0;
        _openStamp[goalLocal] = stamp;
        HeapPush(0, goalLocal, goalLocal);

        int ox = gx - WindowRadius;
        int oy = gy - WindowRadius;

        while (_heapSize > 0)
        {
            HeapPop(out int curCost, out _, out int curIdx);
            if (_closedStamp[curIdx] == stamp) continue;
            _closedStamp[curIdx] = stamp;

            int cy = curIdx / WindowSize;
            int cx = curIdx - (cy * WindowSize);
            int wx = ox + cx;
            int wy = oy + cy;

            for (int d = 1; d <= 8; d++)
            {
                int nx = cx + DirX[d];
                int ny = cy + DirY[d];
                if ((uint)nx >= WindowSize || (uint)ny >= WindowSize) continue;

                int nIdx = (ny * WindowSize) + nx;
                if (_closedStamp[nIdx] == stamp) continue;

                int nwx = ox + nx;
                int nwy = oy + ny;
                int stepCost = GetTileMoveCost(world, nwx, nwy, isVehicle: false, avoidRubble: false, gx, gy);
                if (stepCost < 0) continue;

                // Prevent diagonal corner-cutting through solid building walls.
                if (DirX[d] != 0 && DirY[d] != 0)
                {
                    int c1 = GetTileMoveCost(world, nwx, wy, isVehicle: false, avoidRubble: false, gx, gy);
                    int c2 = GetTileMoveCost(world, wx, nwy, isVehicle: false, avoidRubble: false, gx, gy);
                    if (c1 < 0 || c2 < 0) continue;
                    stepCost = (stepCost * 14) / 10;
                }

                int newCost = curCost + stepCost;
                if (_openStamp[nIdx] != stamp || newCost < _gScore[nIdx])
                {
                    _openStamp[nIdx] = stamp;
                    _gScore[nIdx] = newCost;
                    // Flow direction points FROM neighbor BACK TO current cell (towards goal).
                    byte backDir = d switch
                    {
                        1 => 5, 2 => 6, 3 => 7, 4 => 8,
                        5 => 1, 6 => 2, 7 => 3, _ => 4,
                    };
                    dirs[nIdx] = backDir;
                    HeapPush(newCost, nIdx, nIdx);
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
        int glx = gx - sx + WindowRadius;
        int gly = gy - sy + WindowRadius;
        if ((uint)glx >= WindowSize || (uint)gly >= WindowSize)
        {
            dirX = dx / dist;
            dirY = dy / dist;
            return;
        }

        EnsureBlockers(world);
        int ver = world.NavTopologyVersion;
        byte ar = avoidRubble ? (byte)1 : (byte)0;

        for (int i = 0; i < MaxAStarCache; i++)
        {
            ref readonly AStarCacheEntry ce = ref _astarCache[i];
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
        }

        byte bestDir = RunBoundedAStar(world, sx, sy, gx, gy, avoidRubble);
        _astarCache[_astarCursor] = new AStarCacheEntry
        {
            Sx = sx, Sy = sy, Gx = gx, Gy = gy,
            AvoidRubble = ar, Version = ver, Dir = bestDir, Valid = 1,
        };
        _astarCursor = (_astarCursor + 1) % MaxAStarCache;

        if (bestDir is >= 1 and <= 8)
        {
            dirX = DirNormX[bestDir];
            dirY = DirNormY[bestDir];
            return;
        }

        dirX = dx / dist;
        dirY = dy / dist;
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
        HeapPush(startH, startH, startIdx);

        int bestVisited = startIdx;
        int bestH = startH;
        int expansions = 0;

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
                int stepCost = GetTileMoveCost(world, nwx, nwy, isVehicle: true, avoidRubble: avoidRubble, gx, gy, sx, sy);
                if (stepCost < 0) continue;

                if (DirX[d] != 0 && DirY[d] != 0)
                {
                    int c1 = GetTileMoveCost(world, nwx, wy, isVehicle: true, avoidRubble: avoidRubble, gx, gy, sx, sy);
                    int c2 = GetTileMoveCost(world, wx, nwy, isVehicle: true, avoidRubble: avoidRubble, gx, gy, sx, sy);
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
                    HeapPush(newG + h, h, nIdx);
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
