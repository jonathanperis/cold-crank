using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Networks;

/// <summary>
/// Deterministic segment-based fluid solver split at Valve boundaries with strict
/// Critical -> Normal -> Low rationing passes and local Reserve Tank countdowns.
/// Uses a flat 8-tile spatial bucket grid (zero Dictionary/HashSet, zero per-tick GC)
/// and dirty-flagged topology + transfer-group caching for O(N) scaling at 2,000+ pipes.
/// </summary>
public sealed class PipelineNetworkGraph
{
    private const int ConnectManhattanMax = 8;
    private const int DirectBuildingManhattanMax = 5;
    internal const float FluidEps = 0.01f;
    private const int CellShift = 3; // 8x8 tile cells => 3x3 scan is mathematically exact for Manhattan <= 8.
    private const int BucketTableSize = 4096;
    private const int BucketMask = BucketTableSize - 1;

    private int[] _parent = new int[64];
    private int[] _segIdByNode = new int[64];
    private int[] _groupIdByNode = new int[64];
    private float[] _groupSupply = new float[64];
    private float[] _groupAdditiveSupply = new float[64];
    private byte[] _groupAdditive = new byte[64];
    private byte[] _groupHasAdditiveSource = new byte[64];
    private byte[] _groupHasOpenValve = new byte[64];
    private byte[] _groupHadCommon = new byte[64];
    private float[] _groupDemandPerSec = new float[64];
    private float[] _groupReserveVol = new float[64];
    private float[] _groupConsumerVol = new float[64];

    // Cached flat node metadata & spatial hash grid (reusable, zero per-tick alloc)
    private int[] _nodeX = new int[64];
    private int[] _nodeY = new int[64];
    private byte[] _nodeIsValve = new byte[64];
    private byte[] _nodeIsPipeOrValve = new byte[64];
    private byte[] _nodeFactionOk = new byte[64];
    private int[] _nodeNext = new int[64];
    private readonly int[] _bucketHead = new int[BucketTableSize];
    private readonly int[] _dirtyBuckets = new int[BucketTableSize];
    private int _dirtyBucketCount;

    // Cached per-node valve adjacency CSR for O(deg) priority lookup & O(V*deg) valve bridging
    private int[] _valveAdjStart = new int[64];
    private int[] _valveAdjCount = new int[64];
    private int[] _valveAdjList = new int[256];
    private int _valveAdjTotal;

    private int[] _nodeValveStart = new int[64];
    private int[] _nodeValveCount = new int[64];
    private int[] _nodeValveList = new int[256];
    private int _nodeValveTotal;
    private int[] _addResScratch = new int[64];

    private bool _topologyDirty = true;
    private bool _groupsDirty = true;
    public bool LastTickAdditiveDepleted { get; private set; }
    private int _cachedNodeCount = -1;
    private int _cachedValveCount = -1;
    private int _cachedDirectBuildingMax = ConnectManhattanMax;
    private ulong _cachedCoordHash;
    private ulong _cachedStateHash;

    public PipelineNetworkGraph()
    {
        Array.Fill(_bucketHead, -1);
    }

    public void MarkTopologyDirty()
    {
        _topologyDirty = true;
        _groupsDirty = true;
    }

    public void MarkGroupsDirty()
    {
        _groupsDirty = true;
    }

    private void EnsureCapacity(int count)
    {
        if (count <= _parent.Length)
        {
            return;
        }

        int cap = _parent.Length;
        while (cap < count)
        {
            cap *= 2;
        }

        _parent = new int[cap];
        _segIdByNode = new int[cap];
        _groupIdByNode = new int[cap];
        _groupSupply = new float[cap];
        _groupAdditiveSupply = new float[cap];
        _groupAdditive = new byte[cap];
        _groupHasAdditiveSource = new byte[cap];
        _groupHasOpenValve = new byte[cap];
        _groupHadCommon = new byte[cap];
        _groupDemandPerSec = new float[cap];
        _groupReserveVol = new float[cap];
        _groupConsumerVol = new float[cap];
        _nodeX = new int[cap];
        _nodeY = new int[cap];
        _nodeIsValve = new byte[cap];
        _nodeIsPipeOrValve = new byte[cap];
        _nodeFactionOk = new byte[cap];
        _nodeNext = new int[cap];
        _valveAdjStart = new int[cap];
        _valveAdjCount = new int[cap];
        _nodeValveStart = new int[cap];
        _nodeValveCount = new int[cap];
    }

    private void EnsureValveAdjCapacity(int needed)
    {
        if (needed <= _valveAdjList.Length) return;
        int cap = _valveAdjList.Length;
        while (cap < needed) cap *= 2;
        int[] grown = new int[cap];
        Array.Copy(_valveAdjList, grown, _valveAdjTotal);
        _valveAdjList = grown;
    }

    private void EnsureNodeValveCapacity(int needed)
    {
        if (needed <= _nodeValveList.Length) return;
        int cap = _nodeValveList.Length;
        while (cap < needed) cap *= 2;
        int[] grown = new int[cap];
        Array.Copy(_nodeValveList, grown, _nodeValveTotal);
        _nodeValveList = grown;
    }

    private static int HashCell(int cx, int cy)
    {
        return ((cx * 73856093) ^ (cy * 19349663)) & BucketMask;
    }

    private void ClearBuckets()
    {
        for (int i = 0; i < _dirtyBucketCount; i++)
        {
            _bucketHead[_dirtyBuckets[i]] = -1;
        }
        _dirtyBucketCount = 0;
    }

    private void InsertNodeBuckets(int n)
    {
        ClearBuckets();
        // Insert in descending order so each bucket list iterates in ascending node index order.
        for (int i = n - 1; i >= 0; i--)
        {
            if (_nodeFactionOk[i] == 0) continue;
            int h = HashCell(_nodeX[i] >> CellShift, _nodeY[i] >> CellShift);
            int head = _bucketHead[h];
            if (head == -1)
            {
                _dirtyBuckets[_dirtyBucketCount++] = h;
            }
            _nodeNext[i] = head;
            _bucketHead[h] = i;
        }
    }

    private int Find(int x)
    {
        while (_parent[x] != x)
        {
            _parent[x] = _parent[_parent[x]];
            x = _parent[x];
        }
        return x;
    }

    private void Union(int a, int b)
    {
        int ra = Find(a);
        int rb = Find(b);
        if (ra == rb)
        {
            return;
        }

        if (ra < rb)
        {
            _parent[rb] = ra;
        }
        else
        {
            _parent[ra] = rb;
        }
    }

    private ulong ComputeTopologyFingerprint(SimulationWorld world, ReadOnlySpan<EntityId> pipeEntities, out int valveCount)
    {
        int directMax = world.EnforceDepositPlacement != 0 ? DirectBuildingManhattanMax : ConnectManhattanMax;
        ulong h = 14695981039346656037UL ^ (ulong)(uint)directMax;
        valveCount = 0;
        for (int i = 0; i < pipeEntities.Length; i++)
        {
            EntityId e = pipeEntities[i];
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(e);
            h ^= e.Raw; h *= 1099511628211UL;
            h ^= (uint)(int)MathF.Floor(tr.CurrX); h *= 1099511628211UL;
            h ^= (uint)(int)MathF.Floor(tr.CurrY); h *= 1099511628211UL;
            bool isValve = world.Valves.Has(e);
            ref readonly BuildingComponent tb = ref world.Buildings.GetRef(e);
            ushort defId = tb.DefId;
            if (tb.FactionId != 0 || defId == (ushort)VisualKind.BuildingRuined)
            {
                h ^= 0xDEAD0001u; h *= 1099511628211UL;
                continue;
            }
            if (isValve || defId is (ushort)VisualKind.BuildingPipe or (ushort)VisualKind.BuildingHeatedPipe)
            {
                h ^= 0x517CC1B7u; h *= 1099511628211UL;
            }
            if (isValve)
            {
                valveCount++;
                h ^= 0x9E3779B9u; h *= 1099511628211UL;
            }
        }
        return h;
    }

    private ulong ComputeDynamicStateFingerprint(SimulationWorld world, ReadOnlySpan<EntityId> pipeEntities, Span<PipeNodeComponent> pipeNodes)
    {
        ulong h = 14695981039346656037UL;
        for (int i = 0; i < pipeEntities.Length; i++)
        {
            if (pipeNodes[i].IsGelified != 0)
            {
                h ^= (uint)(i * 2 + 1);
                h *= 1099511628211UL;
            }
            if (_nodeIsValve[i] != 0)
            {
                ref readonly ValveComponent v = ref world.Valves.GetRef(pipeEntities[i]);
                h ^= (uint)((i << 8) | (v.IsOpen << 4) | ((byte)v.InjectedFluid << 2) | (byte)v.Priority);
                h *= 1099511628211UL;
            }
        }
        return h;
    }

    public void RefreshTopology(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> pipeEntities = world.PipeNodes.Entities;
        Span<PipeNodeComponent> pipeNodes = world.PipeNodes.Data;
        int n = pipeEntities.Length;
        if (n == 0)
        {
            _cachedNodeCount = 0;
            _cachedValveCount = 0;
            _topologyDirty = false;
            _groupsDirty = true;
            return;
        }

        EnsureCapacity(n);

        int directMax = world.EnforceDepositPlacement != 0 ? DirectBuildingManhattanMax : ConnectManhattanMax;
        _cachedDirectBuildingMax = directMax;
        int valveCount = 0;
        ulong coordHash = 14695981039346656037UL ^ (ulong)(uint)directMax;
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            ref readonly SimTransform2D ti = ref world.Transforms.GetRef(e);
            int ix = (int)MathF.Floor(ti.CurrX);
            int iy = (int)MathF.Floor(ti.CurrY);
            _nodeX[i] = ix;
            _nodeY[i] = iy;
            bool isValve = world.Valves.Has(e);
            ref readonly BuildingComponent nb = ref world.Buildings.GetRef(e);
            ushort defId = nb.DefId;
            bool factionOk = nb.FactionId == 0 && defId != (ushort)VisualKind.BuildingRuined;
            bool isPipeOrValve = isValve || defId is (ushort)VisualKind.BuildingPipe or (ushort)VisualKind.BuildingHeatedPipe;
            _nodeFactionOk[i] = factionOk ? (byte)1 : (byte)0;
            _nodeIsValve[i] = (factionOk && isValve) ? (byte)1 : (byte)0;
            _nodeIsPipeOrValve[i] = (factionOk && isPipeOrValve) ? (byte)1 : (byte)0;
            _parent[i] = i;

            coordHash ^= e.Raw; coordHash *= 1099511628211UL;
            coordHash ^= (uint)ix; coordHash *= 1099511628211UL;
            coordHash ^= (uint)iy; coordHash *= 1099511628211UL;
            if (!factionOk)
            {
                coordHash ^= 0xDEAD0001u; coordHash *= 1099511628211UL;
                continue;
            }
            if (isPipeOrValve)
            {
                coordHash ^= 0x517CC1B7u; coordHash *= 1099511628211UL;
            }
            if (isValve)
            {
                valveCount++;
                coordHash ^= 0x9E3779B9u; coordHash *= 1099511628211UL;
            }
        }

        InsertNodeBuckets(n);

        // Pass 0: Union non-valve neighbors within exact Manhattan <= 8 via 3x3 spatial buckets.
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0 || _nodeIsValve[i] != 0) continue;
            int ix = _nodeX[i];
            int iy = _nodeY[i];
            int cx = ix >> CellShift;
            int cy = iy >> CellShift;

            for (int dy = -1; dy <= 1; dy++)
            {
                for (int dx = -1; dx <= 1; dx++)
                {
                    int j = _bucketHead[HashCell(cx + dx, cy + dy)];
                    while (j != -1)
                    {
                        if (j > i && _nodeIsValve[j] == 0)
                        {
                            int maxDist = (_nodeIsPipeOrValve[i] != 0 || _nodeIsPipeOrValve[j] != 0) ? ConnectManhattanMax : _cachedDirectBuildingMax;
                            int dist = Math.Abs(ix - _nodeX[j]) + Math.Abs(iy - _nodeY[j]);
                            if (dist <= maxDist)
                            {
                                Union(i, j);
                            }
                        }
                        j = _nodeNext[j];
                    }
                }
            }
        }

        for (int i = 0; i < n; i++)
        {
            int seg = Find(i) + 1;
            _segIdByNode[i] = seg;
            pipeNodes[i].SegmentId = seg;
        }

        // Cache valve -> adjacent node CSR and node -> adjacent valve CSR.
        _valveAdjTotal = 0;
        _nodeValveTotal = 0;
        for (int i = 0; i < n; i++)
        {
            _valveAdjStart[i] = _valveAdjTotal;
            _valveAdjCount[i] = 0;
            _nodeValveStart[i] = _nodeValveTotal;
            _nodeValveCount[i] = 0;

            int ix = _nodeX[i];
            int iy = _nodeY[i];
            int cx = ix >> CellShift;
            int cy = iy >> CellShift;

            if (_nodeIsValve[i] != 0)
            {
                world.Valves.GetRef(pipeEntities[i]).SegmentId = _segIdByNode[i];
                for (int dy = -1; dy <= 1; dy++)
                {
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        int j = _bucketHead[HashCell(cx + dx, cy + dy)];
                        while (j != -1)
                        {
                            if (j != i)
                            {
                                int dist = Math.Abs(ix - _nodeX[j]) + Math.Abs(iy - _nodeY[j]);
                                if (dist <= ConnectManhattanMax)
                                {
                                    EnsureValveAdjCapacity(_valveAdjTotal + 1);
                                    _valveAdjList[_valveAdjTotal++] = j;
                                    _valveAdjCount[i]++;
                                }
                            }
                            j = _nodeNext[j];
                        }
                    }
                }
            }
            else if (valveCount > 0)
            {
                for (int dy = -1; dy <= 1; dy++)
                {
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        int j = _bucketHead[HashCell(cx + dx, cy + dy)];
                        while (j != -1)
                        {
                            if (_nodeIsValve[j] != 0)
                            {
                                int dist = Math.Abs(ix - _nodeX[j]) + Math.Abs(iy - _nodeY[j]);
                                if (dist <= ConnectManhattanMax)
                                {
                                    EnsureNodeValveCapacity(_nodeValveTotal + 1);
                                    _nodeValveList[_nodeValveTotal++] = j;
                                    _nodeValveCount[i]++;
                                }
                            }
                            j = _nodeNext[j];
                        }
                    }
                }
            }
        }

        _cachedNodeCount = n;
        _cachedValveCount = valveCount;
        _cachedCoordHash = coordHash;
        _topologyDirty = false;
        _groupsDirty = true;
    }

    private void EnsureTopology(SimulationWorld world, ReadOnlySpan<EntityId> pipeEntities)
    {
        if (!_topologyDirty && pipeEntities.Length == _cachedNodeCount)
        {
            ulong coordHash = ComputeTopologyFingerprint(world, pipeEntities, out int vc);
            if (coordHash == _cachedCoordHash && vc == _cachedValveCount)
            {
                return;
            }
        }
        RefreshTopology(world);
    }

    private void RebuildGroups(SimulationWorld world, ReadOnlySpan<EntityId> pipeEntities, Span<PipeNodeComponent> pipeNodes, bool respectGelified)
    {
        int n = pipeEntities.Length;
        for (int i = 0; i < n; i++)
        {
            _parent[i] = i;
        }

        // Bridge adjacent non-gelified nodes through open non-gelified valves via cached valve adjacency CSR.
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0 || _nodeIsValve[i] == 0) continue;
            if (respectGelified && pipeNodes[i].IsGelified != 0) continue;
            EntityId ve = pipeEntities[i];
            ref ValveComponent valve = ref world.Valves.GetRef(ve);
            valve.SegmentId = _segIdByNode[i];
            if (valve.IsOpen == 0) continue;

            int start = _valveAdjStart[i];
            int end = start + _valveAdjCount[i];
            for (int a = start; a < end; a++)
            {
                int j = _valveAdjList[a];
                if (_nodeFactionOk[j] == 0) continue;
                if (respectGelified && pipeNodes[j].IsGelified != 0) continue;
                Union(i, j);
            }
        }

        // Union non-valve, non-gelified neighbors via 3x3 spatial buckets.
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0 || _nodeIsValve[i] != 0 || (respectGelified && pipeNodes[i].IsGelified != 0)) continue;
            int ix = _nodeX[i];
            int iy = _nodeY[i];
            int cx = ix >> CellShift;
            int cy = iy >> CellShift;

            for (int dy = -1; dy <= 1; dy++)
            {
                for (int dx = -1; dx <= 1; dx++)
                {
                    int j = _bucketHead[HashCell(cx + dx, cy + dy)];
                    while (j != -1)
                    {
                        if (j > i && _nodeIsValve[j] == 0 && (!respectGelified || pipeNodes[j].IsGelified == 0))
                        {
                            int maxDist = (_nodeIsPipeOrValve[i] != 0 || _nodeIsPipeOrValve[j] != 0) ? ConnectManhattanMax : _cachedDirectBuildingMax;
                            int dist = Math.Abs(ix - _nodeX[j]) + Math.Abs(iy - _nodeY[j]);
                            if (dist <= maxDist)
                            {
                                Union(i, j);
                            }
                        }
                        j = _nodeNext[j];
                    }
                }
            }
        }

        for (int i = 0; i < n; i++)
        {
            _groupIdByNode[i] = Find(i);
        }

        _cachedStateHash = ComputeDynamicStateFingerprint(world, pipeEntities, pipeNodes);
        _groupsDirty = false;
    }

    public void SolveStep(SimulationWorld world, float dt)
    {
        if (world.IsM2Enabled)
        {
            SolveStepM2(world, dt);
            return;
        }

        ReadOnlySpan<EntityId> pipeEntities = world.PipeNodes.Entities;
        Span<PipeNodeComponent> pipeNodes = world.PipeNodes.Data;
        int n = pipeEntities.Length;
        if (n == 0)
        {
            return;
        }

        EnsureTopology(world, pipeEntities);

        ulong stateHash = ComputeDynamicStateFingerprint(world, pipeEntities, pipeNodes);
        if (_groupsDirty || stateHash != _cachedStateHash)
        {
            RebuildGroups(world, pipeEntities, pipeNodes, respectGelified: false);
        }

        for (int i = 0; i < n; i++)
        {
            _groupSupply[i] = 0f;
            _groupAdditive[i] = 0;
            _groupHadCommon[i] = 0;
            _groupDemandPerSec[i] = 0f;
            _groupReserveVol[i] = 0f;
            _groupConsumerVol[i] = 0f;
        }

        // Pass 2: Gather available fuel from player producers (Refineries) and Reserve Tanks per group,
        // and detect whether an open Valve or district flag injects Additive Diesel.
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if ((b.Flags & BuildingFlags.UsesAdditiveDiesel) != 0)
            {
                _groupAdditive[g] = 1;
            }

            if (_nodeIsValve[i] != 0)
            {
                ref readonly ValveComponent valve = ref world.Valves.GetRef(e);
                if (valve.IsOpen != 0 && valve.InjectedFluid == FluidType.AdditiveDiesel)
                {
                    _groupAdditive[g] = 1;
                }
                continue;
            }

            if (!world.DieselReservoirs.Has(e))
            {
                continue;
            }

            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            ushort defId = b.DefId;

            if (defId == (ushort)VisualKind.BuildingRefinery || defId == (ushort)VisualKind.BuildingReserveTank)
            {
                _groupSupply[g] += res.CurrentVolume;
                res.CurrentVolume = 0f;
            }
            else
            {
                _groupDemandPerSec[g] += res.ConsumptionPerSecond;
            }
        }

        // Pass 3: Strict 3-priority rationing (Critical = 2 -> Normal = 1 -> Low = 0).
        for (int prio = (int)LogisticsPriority.Critical; prio >= (int)LogisticsPriority.Low; prio--)
        {
            for (int i = 0; i < n; i++)
            {
                if (_nodeFactionOk[i] == 0) continue;
                EntityId e = pipeEntities[i];
                if (_nodeIsValve[i] != 0 || !world.DieselReservoirs.Has(e))
                {
                    continue;
                }

                ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
                if (b.DefId == (ushort)VisualKind.BuildingRefinery || b.DefId == (ushort)VisualKind.BuildingReserveTank)
                {
                    continue;
                }

                LogisticsPriority nodePrio = GetEffectivePriority(world, i, pipeEntities, b.DefId);
                if ((int)nodePrio != prio)
                {
                    continue;
                }

                int g = _groupIdByNode[i];
                ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
                float deficit = res.MaxVolume - res.CurrentVolume;
                if (deficit > 0f && _groupSupply[g] > 0f)
                {
                    float transfer = MathF.Min(deficit, _groupSupply[g]);
                    res.CurrentVolume += transfer;
                    _groupSupply[g] -= transfer;
                }
            }
        }

        // Pass 4: Return remaining group surplus to Reserve Tanks first, then Refinery buffers.
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (b.DefId != (ushort)VisualKind.BuildingReserveTank || !world.DieselReservoirs.Has(e))
            {
                continue;
            }

            int g = _groupIdByNode[i];
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            float space = res.MaxVolume - res.CurrentVolume;
            if (space > 0f && _groupSupply[g] > 0f)
            {
                float store = MathF.Min(space, _groupSupply[g]);
                res.CurrentVolume += store;
                _groupSupply[g] -= store;
            }
            _groupReserveVol[g] += res.CurrentVolume;
        }

        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (b.DefId != (ushort)VisualKind.BuildingRefinery || !world.DieselReservoirs.Has(e))
            {
                continue;
            }

            int g = _groupIdByNode[i];
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            float space = res.MaxVolume - res.CurrentVolume;
            if (space > 0f && _groupSupply[g] > 0f)
            {
                float store = MathF.Min(space, _groupSupply[g]);
                res.CurrentVolume += store;
                _groupSupply[g] -= store;
            }
        }

        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            if (_nodeIsValve[i] != 0 || !world.DieselReservoirs.Has(e))
            {
                continue;
            }

            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (b.DefId == (ushort)VisualKind.BuildingRefinery || b.DefId == (ushort)VisualKind.BuildingReserveTank)
            {
                continue;
            }

            _groupConsumerVol[_groupIdByNode[i]] += world.DieselReservoirs.GetRef(e).CurrentVolume;
        }

        // Pass 5: Burn fuel per consumer, compute CountdownSeconds, and mark Fluid / Gelification / Starvation.
        bool freezingWeather = world.AmbientTempC <= -40f;
        bool anyPipeVisM1 = false;
        bool anyBldVisM1 = false;
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(e);
            FluidType prevFluid = pipeNodes[i].CurrentFluid;
            byte prevGel = pipeNodes[i].IsGelified;
            BuildingFlags prevFlags = b.Flags;
            FluidType fluid = _groupAdditive[g] != 0 ? FluidType.AdditiveDiesel : FluidType.CommonDiesel;
            pipeNodes[i].CurrentFluid = fluid;
            bool m1HeatedProtected = pipeNodes[i].IsHeated != 0 && (b.Flags & BuildingFlags.StarvedOfFuel) == 0;
            byte nextGel = (freezingWeather && fluid == FluidType.CommonDiesel && !m1HeatedProtected)
                ? (byte)1
                : (byte)0;
            pipeNodes[i].IsGelified = nextGel;
            if (fluid != prevFluid || nextGel != prevGel)
            {
                anyPipeVisM1 = true;
                anyBldVisM1 = true;
            }

            if (!world.DieselReservoirs.Has(e))
            {
                continue;
            }

            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            res.Fluid = fluid;

            if (b.DefId == (ushort)VisualKind.BuildingReserveTank)
            {
                float groupDemand = _groupDemandPerSec[g];
                float totalGroupFuel = _groupReserveVol[g] + _groupConsumerVol[g];
                res.CountdownSeconds = groupDemand > 0.001f ? totalGroupFuel / groupDemand : 999f;
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
                if (b.Flags != prevFlags) anyBldVisM1 = true;
                continue;
            }

            if (b.DefId == (ushort)VisualKind.BuildingRefinery)
            {
                res.CountdownSeconds = 999f;
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
                if (b.Flags != prevFlags) anyBldVisM1 = true;
                continue;
            }

            if (res.ConsumptionPerSecond > 0f)
            {
                float burn = res.ConsumptionPerSecond * dt;
                float burned = MathF.Min(res.CurrentVolume, burn);
                res.CurrentVolume -= burned;
                world.Economy.TotalDieselConsumed += burned;

                float totalAvail = res.CurrentVolume + _groupReserveVol[g];
                res.CountdownSeconds = totalAvail / res.ConsumptionPerSecond;
            }

            if (res.CurrentVolume <= 0.001f)
            {
                b.Flags |= BuildingFlags.StarvedOfFuel;
            }
            else
            {
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
            }
            if (b.Flags != prevFlags) anyBldVisM1 = true;
        }
        if (anyPipeVisM1) world.MarkPipeRenderDirty();
        if (anyBldVisM1) world.MarkBuildingRenderDirty();
    }

    private LogisticsPriority GetEffectivePriority(
        SimulationWorld world,
        int nodeIndex,
        ReadOnlySpan<EntityId> pipeEntities,
        ushort defId)
    {
        int myGroup = _groupIdByNode[nodeIndex];
        int nx = _nodeX[nodeIndex];
        int ny = _nodeY[nodeIndex];
        int bestDist = int.MaxValue;
        int bestValveIdx = int.MaxValue;
        bool hasValveOverride = false;
        LogisticsPriority valvePrio = LogisticsPriority.Normal;

        int start = _nodeValveStart[nodeIndex];
        int end = start + _nodeValveCount[nodeIndex];
        for (int a = start; a < end; a++)
        {
            int v = _nodeValveList[a];
            if (_groupIdByNode[v] != myGroup) continue;

            ref readonly ValveComponent valve = ref world.Valves.GetRef(pipeEntities[v]);
            if (valve.IsOpen == 0) continue;

            int dist = Math.Abs(nx - _nodeX[v]) + Math.Abs(ny - _nodeY[v]);
            if (dist <= ConnectManhattanMax && (dist < bestDist || (dist == bestDist && v < bestValveIdx)))
            {
                bestDist = dist;
                bestValveIdx = v;
                hasValveOverride = true;
                valvePrio = valve.Priority;
            }
        }

        if (hasValveOverride) return valvePrio;
        int distId = world.Buildings.GetRef(pipeEntities[nodeIndex]).DistrictId;
        if (distId >= 0 && distId < world.DistrictPolicies.Length)
        {
            LogisticsPriority distPrio = world.DistrictPolicies[distId].DefaultLogisticsPriority;
            if (distPrio != LogisticsPriority.Normal) return distPrio;
        }
        return Data.BuildingCatalog.Get((VisualKind)defId).DefaultPriority;
    }

    private void SolveStepM2(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> pipeEntities = world.PipeNodes.Entities;
        Span<PipeNodeComponent> pipeNodes = world.PipeNodes.Data;
        int n = pipeEntities.Length;
        if (n == 0)
        {
            world.Economy.GelifiedPipesCount = 0;
            LastTickAdditiveDepleted = false;
            return;
        }

        EnsureTopology(world, pipeEntities);

        // Pass 1a: Rebuild transfer groups FIRST so Pass 0.5 never reads stale or zero-initialized _groupIdByNode!
        ulong stateHash = ComputeDynamicStateFingerprint(world, pipeEntities, pipeNodes);
        if (_groupsDirty || stateHash != _cachedStateHash)
        {
            RebuildGroups(world, pipeEntities, pipeNodes, respectGelified: true);
        }

        // Pre-index player Additive reservoirs once in ascending node order (eliminates O(V * deg * N) scans in Pass 0.5a/0.5).
        if (_addResScratch.Length < n)
        {
            int cap = _addResScratch.Length;
            while (cap < n) cap *= 2;
            _addResScratch = new int[cap];
        }
        int[] addRes = _addResScratch;
        int addResCount = 0;
        for (int s = 0; s < n; s++)
        {
            if (_nodeFactionOk[s] == 0) continue;
            EntityId se = pipeEntities[s];
            if (!world.DieselReservoirs.Has(se)) continue;
            ref readonly DieselReservoir sr = ref world.DieselReservoirs.GetRef(se);
            if (sr.Fluid != FluidType.AdditiveDiesel || sr.CurrentVolume <= FluidEps) continue;
            addRes[addResCount++] = s;
        }

        // Pass 0.5a: Gelified open Additive valves self-purge when an adjacent non-gelified neighbor group
        // holds >= 2.0L physical AdditiveDiesel (prevents deadlock when a valve freezes before auto-injection).
        bool anyValveSelfPurged = false;
        if (addResCount > 0)
        {
            for (int i = 0; i < n; i++)
            {
                if (_nodeFactionOk[i] == 0 || _nodeIsValve[i] == 0 || pipeNodes[i].IsGelified == 0) continue;
                EntityId ve = pipeEntities[i];
                ref ValveComponent valve = ref world.Valves.GetRef(ve);
                valve.SegmentId = _segIdByNode[i];
                if (valve.IsOpen == 0 || valve.InjectedFluid != FluidType.AdditiveDiesel) continue;

                int start = _valveAdjStart[i];
                int end = start + _valveAdjCount[i];
                for (int a = start; a < end; a++)
                {
                    int j = _valveAdjList[a];
                    if (_nodeFactionOk[j] == 0 || pipeNodes[j].IsGelified != 0) continue;
                    int nGroup = _groupIdByNode[j];
                    float avail = 0f;
                    for (int k = 0; k < addResCount && avail < 2.0f; k++)
                    {
                        int s = addRes[k];
                        if (_groupIdByNode[s] != nGroup) continue;
                        ref readonly DieselReservoir sr = ref world.DieselReservoirs.GetRef(pipeEntities[s]);
                        if (sr.CurrentVolume <= FluidEps) continue;
                        avail += sr.CurrentVolume;
                    }
                    if (avail >= 2.0f - FluidEps)
                    {
                        float remaining = 2.0f;
                        for (int k = 0; k < addResCount && remaining > 0.0001f; k++)
                        {
                            int s = addRes[k];
                            if (_groupIdByNode[s] != nGroup) continue;
                            ref DieselReservoir sr = ref world.DieselReservoirs.GetRef(pipeEntities[s]);
                            if (sr.CurrentVolume <= FluidEps) continue;
                            float pull = MathF.Min(remaining, sr.CurrentVolume);
                            sr.CurrentVolume -= pull;
                            remaining -= pull;
                        }
                        world.Economy.TotalDieselConsumed += (2.0f - remaining);
                        pipeNodes[i].IsGelified = 0;
                        pipeNodes[i].ThawProgress = 0f;
                        pipeNodes[i].CurrentFluid = FluidType.AdditiveDiesel;
                        world.MarkPipeRenderDirty();
                        world.MarkBuildingRenderDirty();
                        anyValveSelfPurged = true;
                        break;
                    }
                }
            }
        }
        if (anyValveSelfPurged)
        {
            RebuildGroups(world, pipeEntities, pipeNodes, respectGelified: true);
        }

        // Pass 0.5: Open non-gelified Additive Valves purge adjacent gelified nodes strictly when connected same-group
        // Additive tanks/refineries hold >= 2.0L (zero sub-2L vaporization and zero cross-network teleport!).
        bool additiveDepleted = false;
        bool anyPurged = false;
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0 || _nodeIsValve[i] == 0 || pipeNodes[i].IsGelified != 0) continue;
            EntityId ve = pipeEntities[i];
            ref ValveComponent valve = ref world.Valves.GetRef(ve);
            valve.SegmentId = _segIdByNode[i];
            if (valve.IsOpen == 0 || valve.InjectedFluid != FluidType.AdditiveDiesel) continue;

            int vGroup = _groupIdByNode[i];
            int start = _valveAdjStart[i];
            int end = start + _valveAdjCount[i];
            for (int a = start; a < end; a++)
            {
                int j = _valveAdjList[a];
                if (_nodeFactionOk[j] == 0 || pipeNodes[j].IsGelified == 0) continue;

                // Pre-sum connected Additive availability before mutating any tank!
                float avail = 0f;
                for (int k = 0; k < addResCount && avail < 2.0f; k++)
                {
                    int s = addRes[k];
                    if (_groupIdByNode[s] != vGroup && _segIdByNode[s] != valve.SegmentId) continue;
                    ref readonly DieselReservoir sr = ref world.DieselReservoirs.GetRef(pipeEntities[s]);
                    if (sr.CurrentVolume <= FluidEps) continue;
                    avail += sr.CurrentVolume;
                }
                if (avail >= 2.0f - FluidEps)
                {
                    float remaining = 2.0f;
                    for (int k = 0; k < addResCount && remaining > 0.0001f; k++)
                    {
                        int s = addRes[k];
                        if (_groupIdByNode[s] != vGroup && _segIdByNode[s] != valve.SegmentId) continue;
                        ref DieselReservoir sr = ref world.DieselReservoirs.GetRef(pipeEntities[s]);
                        if (sr.CurrentVolume <= FluidEps) continue;
                        float pull = MathF.Min(remaining, sr.CurrentVolume);
                        sr.CurrentVolume -= pull;
                        remaining -= pull;
                    }
                    world.Economy.TotalDieselConsumed += (2.0f - remaining);
                    pipeNodes[j].IsGelified = 0;
                    pipeNodes[j].ThawProgress = 0f;
                    pipeNodes[j].CurrentFluid = FluidType.AdditiveDiesel;
                    world.MarkPipeRenderDirty();
                    world.MarkBuildingRenderDirty();
                    anyPurged = true;
                }
                else
                {
                    additiveDepleted = true;
                }
            }
        }

        if (anyPurged)
        {
            _groupsDirty = true;
        }

        // Pass 1b: Refresh transfer groups if any node was purged.
        if (_groupsDirty)
        {
            RebuildGroups(world, pipeEntities, pipeNodes, respectGelified: true);
        }

        for (int i = 0; i < n; i++)
        {
            _groupSupply[i] = 0f;
            _groupAdditiveSupply[i] = 0f;
            _groupAdditive[i] = 0;
            _groupHasAdditiveSource[i] = 0;
            _groupHasOpenValve[i] = 0;
            _groupHadCommon[i] = 0;
            _groupDemandPerSec[i] = 0f;
            _groupReserveVol[i] = 0f;
            _groupConsumerVol[i] = 0f;
        }

        // Pass 2a: Detect open valves & explicit Additive injection intent (player faction only).
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if ((b.Flags & BuildingFlags.UsesAdditiveDiesel) != 0)
            {
                _groupAdditive[g] = 1;
            }
            if (_nodeIsValve[i] != 0)
            {
                ref readonly ValveComponent valve = ref world.Valves.GetRef(e);
                if (valve.IsOpen != 0)
                {
                    _groupHasOpenValve[g] = 1;
                    if (valve.InjectedFluid == FluidType.AdditiveDiesel)
                    {
                        _groupAdditive[g] = 1;
                    }
                }
            }
            else if ((b.DefId == (ushort)VisualKind.BuildingRefinery &&
                 world.DieselReservoirs.Has(e) &&
                 world.DieselReservoirs.GetRef(e).CurrentVolume > FluidEps) ||
                (b.DefId == (ushort)VisualKind.BuildingReserveTank &&
                 world.DieselReservoirs.Has(e) &&
                 world.DieselReservoirs.GetRef(e).Fluid == FluidType.CommonDiesel &&
                 world.DieselReservoirs.GetRef(e).CurrentVolume > FluidEps))
            {
                _groupHadCommon[g] = 1;
            }
        }

        // Pass 2b: Gather fuel supplies (stockpile Additive when open valves remain on CommonDiesel).
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0 || _nodeIsValve[i] != 0) continue;
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (!world.DieselReservoirs.Has(e)) continue;

            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            ushort defId = b.DefId;
            bool releaseAdditive = _groupAdditive[g] != 0 || _groupHasOpenValve[g] == 0 || _groupHadCommon[g] == 0;
            if (defId == (ushort)VisualKind.BuildingAdditiveRefinery)
            {
                if (res.CurrentVolume > 0.01f)
                {
                    _groupHasAdditiveSource[g] = 1;
                    if (releaseAdditive)
                    {
                        _groupAdditiveSupply[g] += res.CurrentVolume;
                        res.CurrentVolume = 0f;
                        _groupAdditive[g] = 1;
                    }
                }
            }
            else if (defId == (ushort)VisualKind.BuildingRefinery)
            {
                res.Fluid = FluidType.CommonDiesel;
                _groupSupply[g] += res.CurrentVolume;
                res.CurrentVolume = 0f;
            }
            else if (defId == (ushort)VisualKind.BuildingReserveTank)
            {
                if (res.Fluid == FluidType.AdditiveDiesel && res.CurrentVolume > 0.01f)
                {
                    _groupHasAdditiveSource[g] = 1;
                    if (releaseAdditive)
                    {
                        _groupAdditiveSupply[g] += res.CurrentVolume;
                        res.CurrentVolume = 0f;
                        _groupAdditive[g] = 1;
                    }
                }
                else if (res.Fluid == FluidType.CommonDiesel)
                {
                    _groupSupply[g] += res.CurrentVolume;
                    res.CurrentVolume = 0f;
                }
            }
            else
            {
                _groupDemandPerSec[g] += res.ConsumptionPerSecond;
            }
        }

        // Confirm real local Additive availability per group (zero wireless global pool fallback!).
        for (int i = 0; i < n; i++)
        {
            if (_groupIdByNode[i] != i) continue;
            _groupHadCommon[i] = _groupSupply[i] > 0.01f ? (byte)1 : (byte)0;
            if (_groupAdditive[i] == 0) continue;
            if (_groupAdditiveSupply[i] <= 0.01f)
            {
                _groupAdditive[i] = 0;
                additiveDepleted = true;
            }
        }

        // Pass 3: Strict priority rationing (Critical -> Normal -> Low), with Tier 2 viscosity cap on unheated Common.
        ThermalTier tier = ClimateState.ClassifyTemp(world.AmbientTempC);
        for (int prio = (int)LogisticsPriority.Critical; prio >= (int)LogisticsPriority.Low; prio--)
        {
            for (int i = 0; i < n; i++)
            {
                if (_nodeFactionOk[i] == 0) continue;
                EntityId e = pipeEntities[i];
                if (_nodeIsValve[i] != 0 || !world.DieselReservoirs.Has(e)) continue;
                ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
                if (b.DefId == (ushort)VisualKind.BuildingRefinery ||
                    b.DefId == (ushort)VisualKind.BuildingAdditiveRefinery ||
                    b.DefId == (ushort)VisualKind.BuildingReserveTank)
                {
                    continue;
                }

                LogisticsPriority nodePrio = GetEffectivePriority(world, i, pipeEntities, b.DefId);
                if ((int)nodePrio != prio) continue;

                int g = _groupIdByNode[i];
                ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
                float deficit = res.MaxVolume - res.CurrentVolume;
                if (deficit <= 0f) continue;

                bool reducedFlow = tier >= ThermalTier.IntenseCold && _groupAdditive[g] == 0 && pipeNodes[i].IsHeated == 0;
                pipeNodes[i].FlowReduced = reducedFlow ? (byte)1 : (byte)0;
                if (reducedFlow)
                {
                    deficit = MathF.Min(deficit, MathF.Max(res.ConsumptionPerSecond * dt * 1.1f, deficit * 0.65f));
                }

                float prevVol = res.CurrentVolume;
                float takeAdd = 0f;
                float transfer = 0f;
                if (_groupAdditive[g] != 0 && _groupAdditiveSupply[g] > 0.01f)
                {
                    takeAdd = MathF.Min(deficit, _groupAdditiveSupply[g]);
                    res.CurrentVolume += takeAdd;
                    _groupAdditiveSupply[g] -= takeAdd;
                    deficit -= takeAdd;
                }
                if (deficit > 0f && _groupSupply[g] > 0.01f)
                {
                    transfer = MathF.Min(deficit, _groupSupply[g]);
                    res.CurrentVolume += transfer;
                    _groupSupply[g] -= transfer;
                }
                if (takeAdd > FluidEps && takeAdd >= transfer && (prevVol <= FluidEps || res.Fluid == FluidType.AdditiveDiesel || takeAdd >= prevVol + transfer))
                {
                    res.Fluid = FluidType.AdditiveDiesel;
                }
                else if (transfer > FluidEps && (prevVol <= FluidEps || (res.Fluid == FluidType.CommonDiesel && takeAdd < prevVol) || transfer > prevVol + takeAdd))
                {
                    res.Fluid = FluidType.CommonDiesel;
                }
            }
        }

        // Pass 4a: Return surplus to Reserve Tanks matching their existing fluid tag FIRST
        // (do NOT require CurrentVolume > 0.001f because Pass 2b drained them while keeping res.Fluid).
        // Keeping Refineries empty prevents PipelineFluidSystem from choking production.
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (b.DefId != (ushort)VisualKind.BuildingReserveTank || !world.DieselReservoirs.Has(e)) continue;
            int g = _groupIdByNode[i];
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            float space = MathF.Max(0f, res.MaxVolume - res.CurrentVolume);
            if (space <= 0f) continue;
            if (res.Fluid == FluidType.AdditiveDiesel && _groupAdditiveSupply[g] > 0f)
            {
                float storeAdd = MathF.Min(space, _groupAdditiveSupply[g]);
                res.CurrentVolume += storeAdd;
                _groupAdditiveSupply[g] -= storeAdd;
            }
            else if (res.Fluid == FluidType.CommonDiesel && _groupSupply[g] > 0f)
            {
                float storeCommon = MathF.Min(space, _groupSupply[g]);
                res.CurrentVolume += storeCommon;
                _groupSupply[g] -= storeCommon;
            }
        }

        // Pass 4b: Store remaining overflow in dedicated Refineries & Additive Refineries
        // (prevents mixed-fluid vaporization when e.g. a Common tank shares a group with an AdditiveRefinery).
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            if (!world.DieselReservoirs.Has(e)) continue;
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            int g = _groupIdByNode[i];
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            if (b.DefId == (ushort)VisualKind.BuildingAdditiveRefinery && _groupAdditiveSupply[g] > 0f)
            {
                res.Fluid = FluidType.AdditiveDiesel;
                float store = MathF.Min(MathF.Max(0f, res.MaxVolume - res.CurrentVolume), _groupAdditiveSupply[g]);
                res.CurrentVolume += store;
                _groupAdditiveSupply[g] -= store;
            }
            else if (b.DefId == (ushort)VisualKind.BuildingRefinery && _groupSupply[g] > 0f)
            {
                res.Fluid = FluidType.CommonDiesel;
                float store = MathF.Min(MathF.Max(0f, res.MaxVolume - res.CurrentVolume), _groupSupply[g]);
                res.CurrentVolume += store;
                _groupSupply[g] -= store;
            }
        }

        // Pass 4c: Assign leftover surplus to empty Reserve Tanks and tally group reserve volume.
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (b.DefId != (ushort)VisualKind.BuildingReserveTank || !world.DieselReservoirs.Has(e)) continue;
            int g = _groupIdByNode[i];
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            float space = MathF.Max(0f, res.MaxVolume - res.CurrentVolume);
            if (space > 0f && res.CurrentVolume <= 0.01f)
            {
                if (_groupAdditiveSupply[g] >= _groupSupply[g] && _groupAdditiveSupply[g] > 0.01f)
                {
                    float storeAdd = MathF.Min(space, _groupAdditiveSupply[g]);
                    res.CurrentVolume += storeAdd;
                    _groupAdditiveSupply[g] -= storeAdd;
                    res.Fluid = FluidType.AdditiveDiesel;
                }
                else if (_groupSupply[g] > 0.01f)
                {
                    float storeCommon = MathF.Min(space, _groupSupply[g]);
                    res.CurrentVolume += storeCommon;
                    _groupSupply[g] -= storeCommon;
                    res.Fluid = FluidType.CommonDiesel;
                }
            }
            _groupReserveVol[g] += res.CurrentVolume;
        }

        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            if (_nodeIsValve[i] != 0 || !world.DieselReservoirs.Has(e)) continue;
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (b.DefId == (ushort)VisualKind.BuildingRefinery ||
                b.DefId == (ushort)VisualKind.BuildingAdditiveRefinery ||
                b.DefId == (ushort)VisualKind.BuildingReserveTank)
            {
                continue;
            }
            _groupConsumerVol[_groupIdByNode[i]] += world.DieselReservoirs.GetRef(e).CurrentVolume;
        }

        // Pass 5: Burn fuel, update gelification using local tile temperature & pipe insulation, update alerts.
        int gelifiedCount = 0;
        uint firstGelifiedRaw = 0;
        bool anyGelChanged = false;
        bool anyPipeVisChanged = false;
        bool anyBldVisChanged = false;
        int lastTempCx = int.MinValue, lastTempCy = int.MinValue;
        WorldChunk? lastTempChunk = null;
        float ambientC = world.AmbientTempC;
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0) continue;
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(e);
            FluidType prevFluid = pipeNodes[i].CurrentFluid;
            BuildingFlags prevFlags = b.Flags;
            FluidType fluid = _groupAdditive[g] != 0 ? FluidType.AdditiveDiesel : FluidType.CommonDiesel;
            bool hasRes = world.DieselReservoirs.Has(e);
            bool hasAdditiveRes = hasRes
                && world.DieselReservoirs.GetRef(e).Fluid == FluidType.AdditiveDiesel
                && world.DieselReservoirs.GetRef(e).CurrentVolume > 0.01f;
            if (fluid == FluidType.CommonDiesel && _groupHadCommon[g] == 0 && hasAdditiveRes)
            {
                fluid = FluidType.AdditiveDiesel;
            }
            pipeNodes[i].CurrentFluid = fluid;
            if (fluid != prevFluid)
            {
                anyPipeVisChanged = true;
                anyBldVisChanged = true;
            }

            int nx = _nodeX[i];
            int ny = _nodeY[i];
            int tcx = nx >> 6;
            int tcy = ny >> 6;
            if (tcx != lastTempCx || tcy != lastTempCy)
            {
                lastTempCx = tcx;
                lastTempCy = tcy;
                world.Chunks.TryGetChunk(new ChunkCoord(tcx, tcy), out lastTempChunk);
            }
            float tileTemp = lastTempChunk != null
                ? lastTempChunk.Thermal[((ny - (tcy * SimConstants.ChunkSize)) * SimConstants.ChunkSize) + (nx - (tcx * SimConstants.ChunkSize))]
                : ambientC;
            bool isFurnaceProtected = b.DefId is (ushort)VisualKind.BuildingBoiler
                or (ushort)VisualKind.BuildingRefinery
                or (ushort)VisualKind.BuildingAdditiveRefinery
                or (ushort)VisualKind.BuildingExpeditionCore;
            bool isHeatedProtected = isFurnaceProtected ||
                (pipeNodes[i].IsHeated != 0 &&
                 tier < ThermalTier.Whiteout &&
                 (b.Flags & BuildingFlags.StarvedOfFuel) == 0);

            bool shouldGelify = fluid == FluidType.CommonDiesel && !isHeatedProtected &&
                (tier >= ThermalTier.Whiteout || (tier >= ThermalTier.SevereBlizzard && tileTemp <= -35f));

            if (shouldGelify)
            {
                if (pipeNodes[i].IsGelified == 0 && pipeNodes[i].ThawProgress > 0f)
                {
                    // Engineer purge thermal grace window prevents same-tick instant re-gelification.
                    pipeNodes[i].ThawProgress = MathF.Max(0f, pipeNodes[i].ThawProgress - (3.5f * dt));
                }
                else
                {
                    if (pipeNodes[i].IsGelified == 0)
                    {
                        pipeNodes[i].IsGelified = 1;
                        anyGelChanged = true;
                    }
                    pipeNodes[i].ThawProgress = 0f;
                }
            }
            else if (pipeNodes[i].IsGelified != 0 && tileTemp > -22f)
            {
                // Natural thaw handled exclusively in PipelineFluidSystem.StepChemicalsAndAdditive (avoid double thawing).
            }

            if (pipeNodes[i].IsGelified != 0)
            {
                gelifiedCount++;
                if (firstGelifiedRaw == 0) firstGelifiedRaw = e.Raw;
            }

            if (!hasRes) continue;
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            if (b.DefId == (ushort)VisualKind.BuildingRefinery)
            {
                res.Fluid = FluidType.CommonDiesel;
            }
            else if (b.DefId == (ushort)VisualKind.BuildingAdditiveRefinery)
            {
                res.Fluid = FluidType.AdditiveDiesel;
            }
            else if (res.CurrentVolume <= 0.01f)
            {
                res.Fluid = fluid;
            }

            if (b.DefId == (ushort)VisualKind.BuildingReserveTank)
            {
                float groupDemand = _groupDemandPerSec[g];
                float totalGroupFuel = _groupReserveVol[g] + _groupConsumerVol[g];
                res.CountdownSeconds = groupDemand > 0.001f ? totalGroupFuel / groupDemand : 999f;
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
                if (b.Flags != prevFlags) anyBldVisChanged = true;
                continue;
            }

            if (b.DefId == (ushort)VisualKind.BuildingRefinery || b.DefId == (ushort)VisualKind.BuildingAdditiveRefinery)
            {
                res.CountdownSeconds = 999f;
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
                if (b.Flags != prevFlags) anyBldVisChanged = true;
                continue;
            }

            if (res.ConsumptionPerSecond > 0f)
            {
                float burn = res.ConsumptionPerSecond * dt;
                float burned = MathF.Min(res.CurrentVolume, burn);
                res.CurrentVolume -= burned;
                world.Economy.TotalDieselConsumed += burned;
                float totalAvail = res.CurrentVolume + _groupReserveVol[g];
                res.CountdownSeconds = totalAvail / res.ConsumptionPerSecond;
            }

            if (res.CurrentVolume <= FluidEps) b.Flags |= BuildingFlags.StarvedOfFuel;
            else b.Flags &= ~BuildingFlags.StarvedOfFuel;
            if (b.Flags != prevFlags) anyBldVisChanged = true;
        }

        if (anyGelChanged)
        {
            _groupsDirty = true;
            anyPipeVisChanged = true;
            anyBldVisChanged = true;
        }
        if (anyPipeVisChanged) world.MarkPipeRenderDirty();
        if (anyBldVisChanged) world.MarkBuildingRenderDirty();

        world.Economy.GelifiedPipesCount = gelifiedCount;
        LastTickAdditiveDepleted = additiveDepleted;
        if (gelifiedCount > 0)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.PipeGelified, firstGelifiedRaw, gelifiedCount);
        }
    }

    public bool IsEntityConnectedToAnyBuildingDef(SimulationWorld world, EntityId src, ushort defA, ushort defB)
    {
        ReadOnlySpan<EntityId> pipeEntities = world.PipeNodes.Entities;
        int n = pipeEntities.Length;
        if (n == 0) return false;
        EnsureTopology(world, pipeEntities);
        ulong stateHash = ComputeDynamicStateFingerprint(world, pipeEntities, world.PipeNodes.Data);
        if (_groupsDirty || stateHash != _cachedStateHash)
        {
            RebuildGroups(world, pipeEntities, world.PipeNodes.Data, respectGelified: world.IsM2Enabled);
            _cachedStateHash = stateHash;
        }
        int srcIdx = world.PipeNodes.TryGetDenseIndex(src);
        if (srcIdx < 0 || _nodeFactionOk[srcIdx] == 0) return false;
        int srcGroup = _groupIdByNode[srcIdx];
        for (int i = 0; i < n; i++)
        {
            if (_nodeFactionOk[i] == 0 || _groupIdByNode[i] != srcGroup || i == srcIdx) continue;
            EntityId e = pipeEntities[i];
            if (!world.Buildings.Has(e)) continue;
            ushort d = world.Buildings.GetRef(e).DefId;
            if (d == defA || d == defB) return true;
        }
        return false;
    }
}
