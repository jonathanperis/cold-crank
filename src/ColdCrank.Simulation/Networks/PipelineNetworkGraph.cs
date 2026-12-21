using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Networks;

/// <summary>
/// Deterministic segment-based fluid solver split at Valve boundaries with strict
/// Critical -> Normal -> Low rationing passes and local Reserve Tank countdowns.
/// </summary>
public sealed class PipelineNetworkGraph
{
    private const int ConnectManhattanMax = 6;

    private int[] _parent = new int[64];
    private int[] _segIdByNode = new int[64];
    private int[] _groupIdByNode = new int[64];
    private float[] _groupSupply = new float[64];
    private float[] _groupAdditiveSupply = new float[64];
    private byte[] _groupAdditive = new byte[64];
    private float[] _groupDemandPerSec = new float[64];
    private float[] _groupReserveVol = new float[64];
    private float[] _groupConsumerVol = new float[64];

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
        _groupDemandPerSec = new float[cap];
        _groupReserveVol = new float[cap];
        _groupConsumerVol = new float[cap];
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

    public void RefreshTopology(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> pipeEntities = world.PipeNodes.Entities;
        Span<PipeNodeComponent> pipeNodes = world.PipeNodes.Data;
        int n = pipeEntities.Length;
        if (n == 0)
        {
            return;
        }

        EnsureCapacity(n);
        for (int i = 0; i < n; i++)
        {
            _parent[i] = i;
        }

        for (int i = 0; i < n; i++)
        {
            if (world.Valves.Has(pipeEntities[i]))
            {
                continue;
            }

            ref readonly SimTransform2D ti = ref world.Transforms.GetRef(pipeEntities[i]);
            int ix = (int)ti.CurrX;
            int iy = (int)ti.CurrY;

            for (int j = i + 1; j < n; j++)
            {
                if (world.Valves.Has(pipeEntities[j]))
                {
                    continue;
                }

                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                int dist = Math.Abs(ix - (int)tj.CurrX) + Math.Abs(iy - (int)tj.CurrY);
                if (dist <= ConnectManhattanMax)
                {
                    Union(i, j);
                }
            }
        }

        for (int i = 0; i < n; i++)
        {
            int seg = Find(i) + 1;
            _segIdByNode[i] = seg;
            pipeNodes[i].SegmentId = seg;
        }

        for (int i = 0; i < n; i++)
        {
            EntityId ve = pipeEntities[i];
            if (world.Valves.Has(ve))
            {
                world.Valves.GetRef(ve).SegmentId = _segIdByNode[i];
            }
        }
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

        EnsureCapacity(n);

        // Pass 0: Build static physical Segments between non-valve nodes.
        for (int i = 0; i < n; i++)
        {
            _parent[i] = i;
        }

        for (int i = 0; i < n; i++)
        {
            if (world.Valves.Has(pipeEntities[i]))
            {
                continue;
            }

            ref readonly SimTransform2D ti = ref world.Transforms.GetRef(pipeEntities[i]);
            int ix = (int)ti.CurrX;
            int iy = (int)ti.CurrY;

            for (int j = i + 1; j < n; j++)
            {
                if (world.Valves.Has(pipeEntities[j]))
                {
                    continue;
                }

                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                int dist = Math.Abs(ix - (int)tj.CurrX) + Math.Abs(iy - (int)tj.CurrY);
                if (dist <= ConnectManhattanMax)
                {
                    Union(i, j);
                }
            }
        }

        for (int i = 0; i < n; i++)
        {
            int seg = Find(i) + 1;
            _segIdByNode[i] = seg;
            pipeNodes[i].SegmentId = seg;
        }

        // Pass 1: Merge Segments bridged by Open Valves into logical transfer groups.
        for (int i = 0; i < n; i++)
        {
            _parent[i] = i;
        }

        for (int i = 0; i < n; i++)
        {
            EntityId ve = pipeEntities[i];
            if (!world.Valves.Has(ve))
            {
                continue;
            }

            ref ValveComponent valve = ref world.Valves.GetRef(ve);
            valve.SegmentId = _segIdByNode[i];
            if (valve.IsOpen == 0)
            {
                continue;
            }

            ref readonly SimTransform2D tv = ref world.Transforms.GetRef(ve);
            int vx = (int)tv.CurrX;
            int vy = (int)tv.CurrY;

            for (int j = 0; j < n; j++)
            {
                if (i == j)
                {
                    continue;
                }

                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                int dist = Math.Abs(vx - (int)tj.CurrX) + Math.Abs(vy - (int)tj.CurrY);
                if (dist <= ConnectManhattanMax)
                {
                    Union(i, j);
                }
            }
        }

        // Also re-merge non-valve neighbors in the transfer group.
        for (int i = 0; i < n; i++)
        {
            if (world.Valves.Has(pipeEntities[i]))
            {
                continue;
            }

            ref readonly SimTransform2D ti = ref world.Transforms.GetRef(pipeEntities[i]);
            int ix = (int)ti.CurrX;
            int iy = (int)ti.CurrY;

            for (int j = i + 1; j < n; j++)
            {
                if (world.Valves.Has(pipeEntities[j]))
                {
                    continue;
                }

                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                int dist = Math.Abs(ix - (int)tj.CurrX) + Math.Abs(iy - (int)tj.CurrY);
                if (dist <= ConnectManhattanMax)
                {
                    Union(i, j);
                }
            }
        }

        for (int i = 0; i < n; i++)
        {
            _groupIdByNode[i] = Find(i);
            _groupSupply[i] = 0f;
            _groupAdditive[i] = 0;
            _groupDemandPerSec[i] = 0f;
            _groupReserveVol[i] = 0f;
            _groupConsumerVol[i] = 0f;
        }

        // Pass 2: Gather available fuel from producers (Refineries) and Reserve Tanks per group,
        // and detect whether an open Valve or district flag injects Additive Diesel.
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if ((b.Flags & BuildingFlags.UsesAdditiveDiesel) != 0)
            {
                _groupAdditive[g] = 1;
            }

            if (world.Valves.Has(e))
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

            if (defId == (ushort)VisualKind.BuildingRefinery)
            {
                _groupSupply[g] += res.CurrentVolume;
                res.CurrentVolume = 0f;
            }
            else if (defId == (ushort)VisualKind.BuildingReserveTank)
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
        // Top off consumers in each priority tier before moving to lower priorities.
        for (int prio = (int)LogisticsPriority.Critical; prio >= (int)LogisticsPriority.Low; prio--)
        {
            for (int i = 0; i < n; i++)
            {
                EntityId e = pipeEntities[i];
                if (world.Valves.Has(e) || !world.DieselReservoirs.Has(e))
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

        // Sum total consumer buffered volume per group so ReserveTank countdown reflects true district autonomy.
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            if (world.Valves.Has(e) || !world.DieselReservoirs.Has(e))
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
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            FluidType fluid = _groupAdditive[g] != 0 ? FluidType.AdditiveDiesel : FluidType.CommonDiesel;
            pipeNodes[i].CurrentFluid = fluid;
            pipeNodes[i].IsGelified = (freezingWeather && fluid == FluidType.CommonDiesel && pipeNodes[i].IsHeated == 0)
                ? (byte)1
                : (byte)0;

            ref BuildingComponent b = ref world.Buildings.GetRef(e);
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
                continue;
            }

            if (b.DefId == (ushort)VisualKind.BuildingRefinery)
            {
                res.CountdownSeconds = 999f;
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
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
        }
    }

    private LogisticsPriority GetEffectivePriority(
        SimulationWorld world,
        int nodeIndex,
        ReadOnlySpan<EntityId> pipeEntities,
        ushort defId)
    {
        // Nearest adjacent valve inside the same segment overrides default building priority.
        int myGroup = _groupIdByNode[nodeIndex];
        ref readonly SimTransform2D tr = ref world.Transforms.GetRef(pipeEntities[nodeIndex]);
        int nx = (int)tr.CurrX;
        int ny = (int)tr.CurrY;
        int bestDist = int.MaxValue;
        bool hasValveOverride = false;
        LogisticsPriority valvePrio = LogisticsPriority.Normal;

        for (int v = 0; v < pipeEntities.Length; v++)
        {
            if (_groupIdByNode[v] != myGroup || !world.Valves.Has(pipeEntities[v]))
            {
                continue;
            }

            ref readonly ValveComponent valve = ref world.Valves.GetRef(pipeEntities[v]);
            if (valve.IsOpen == 0)
            {
                continue;
            }

            ref readonly SimTransform2D tv = ref world.Transforms.GetRef(pipeEntities[v]);
            int dist = Math.Abs(nx - (int)tv.CurrX) + Math.Abs(ny - (int)tv.CurrY);
            if (dist <= ConnectManhattanMax && dist < bestDist)
            {
                bestDist = dist;
                hasValveOverride = true;
                valvePrio = valve.Priority;
            }
        }

        return hasValveOverride ? valvePrio : Data.BuildingCatalog.Get((VisualKind)defId).DefaultPriority;
    }

    private void SolveStepM2(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> pipeEntities = world.PipeNodes.Entities;
        Span<PipeNodeComponent> pipeNodes = world.PipeNodes.Data;
        int n = pipeEntities.Length;
        if (n == 0)
        {
            world.Economy.GelifiedPipesCount = 0;
            return;
        }

        EnsureCapacity(n);

        // Pass 0: Physical Segments split at Valves.
        for (int i = 0; i < n; i++) _parent[i] = i;
        for (int i = 0; i < n; i++)
        {
            if (world.Valves.Has(pipeEntities[i])) continue;
            ref readonly SimTransform2D ti = ref world.Transforms.GetRef(pipeEntities[i]);
            int ix = (int)ti.CurrX;
            int iy = (int)ti.CurrY;
            for (int j = i + 1; j < n; j++)
            {
                if (world.Valves.Has(pipeEntities[j])) continue;
                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                if (Math.Abs(ix - (int)tj.CurrX) + Math.Abs(iy - (int)tj.CurrY) <= ConnectManhattanMax)
                {
                    Union(i, j);
                }
            }
        }
        for (int i = 0; i < n; i++)
        {
            int seg = Find(i) + 1;
            _segIdByNode[i] = seg;
            pipeNodes[i].SegmentId = seg;
        }

        // Pass 0.5: Open Additive Valves actively purge adjacent gelified nodes when Additive stock exists.
        bool additiveDepleted = false;
        for (int i = 0; i < n; i++)
        {
            EntityId ve = pipeEntities[i];
            if (!world.Valves.Has(ve)) continue;
            ref ValveComponent valve = ref world.Valves.GetRef(ve);
            valve.SegmentId = _segIdByNode[i];
            if (valve.IsOpen == 0 || valve.InjectedFluid != FluidType.AdditiveDiesel) continue;

            ref readonly SimTransform2D tv = ref world.Transforms.GetRef(ve);
            int vx = (int)tv.CurrX;
            int vy = (int)tv.CurrY;
            for (int j = 0; j < n; j++)
            {
                if (pipeNodes[j].IsGelified == 0) continue;
                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                if (Math.Abs(vx - (int)tj.CurrX) + Math.Abs(vy - (int)tj.CurrY) > ConnectManhattanMax) continue;

                if (world.Economy.AdditiveReservePool >= 2.0f)
                {
                    world.Economy.AdditiveReservePool -= 2.0f;
                    pipeNodes[j].IsGelified = 0;
                    pipeNodes[j].ThawProgress = 0f;
                    pipeNodes[j].CurrentFluid = FluidType.AdditiveDiesel;
                }
                else
                {
                    additiveDepleted = true;
                }
            }
        }

        // Pass 1: Build logical transfer groups (gelified nodes DO NOT conduct flow — real isolation!).
        for (int i = 0; i < n; i++) _parent[i] = i;

        for (int i = 0; i < n; i++)
        {
            EntityId ve = pipeEntities[i];
            if (!world.Valves.Has(ve)) continue;
            ref readonly ValveComponent valve = ref world.Valves.GetRef(ve);
            if (valve.IsOpen == 0) continue;

            ref readonly SimTransform2D tv = ref world.Transforms.GetRef(ve);
            int vx = (int)tv.CurrX;
            int vy = (int)tv.CurrY;
            for (int j = 0; j < n; j++)
            {
                if (i == j || pipeNodes[j].IsGelified != 0) continue;
                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                if (Math.Abs(vx - (int)tj.CurrX) + Math.Abs(vy - (int)tj.CurrY) <= ConnectManhattanMax)
                {
                    Union(i, j);
                }
            }
        }

        for (int i = 0; i < n; i++)
        {
            if (world.Valves.Has(pipeEntities[i]) || pipeNodes[i].IsGelified != 0) continue;
            ref readonly SimTransform2D ti = ref world.Transforms.GetRef(pipeEntities[i]);
            int ix = (int)ti.CurrX;
            int iy = (int)ti.CurrY;
            for (int j = i + 1; j < n; j++)
            {
                if (world.Valves.Has(pipeEntities[j]) || pipeNodes[j].IsGelified != 0) continue;
                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pipeEntities[j]);
                if (Math.Abs(ix - (int)tj.CurrX) + Math.Abs(iy - (int)tj.CurrY) <= ConnectManhattanMax)
                {
                    Union(i, j);
                }
            }
        }

        for (int i = 0; i < n; i++)
        {
            _groupIdByNode[i] = Find(i);
            _groupSupply[i] = 0f;
            _groupAdditiveSupply[i] = 0f;
            _groupAdditive[i] = 0;
            _groupDemandPerSec[i] = 0f;
            _groupReserveVol[i] = 0f;
            _groupConsumerVol[i] = 0f;
        }

        // Pass 2: Gather fuel supplies & detect Additive injection intent.
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if ((b.Flags & BuildingFlags.UsesAdditiveDiesel) != 0)
            {
                _groupAdditive[g] = 1;
            }
            if (world.Valves.Has(e))
            {
                ref readonly ValveComponent valve = ref world.Valves.GetRef(e);
                if (valve.IsOpen != 0 && valve.InjectedFluid == FluidType.AdditiveDiesel)
                {
                    _groupAdditive[g] = 1;
                }
                continue;
            }
            if (!world.DieselReservoirs.Has(e)) continue;

            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            ushort defId = b.DefId;
            if (defId == (ushort)VisualKind.BuildingAdditiveRefinery)
            {
                _groupAdditiveSupply[g] += res.CurrentVolume;
                res.CurrentVolume = 0f;
                _groupAdditive[g] = 1;
            }
            else if (defId == (ushort)VisualKind.BuildingRefinery || defId == (ushort)VisualKind.BuildingReserveTank)
            {
                if (res.Fluid == FluidType.AdditiveDiesel)
                    _groupAdditiveSupply[g] += res.CurrentVolume;
                else
                    _groupSupply[g] += res.CurrentVolume;
                res.CurrentVolume = 0f;
            }
            else
            {
                _groupDemandPerSec[g] += res.ConsumptionPerSecond;
            }
        }

        // Confirm real Additive availability per group (else fall back to CommonDiesel & warn).
        for (int i = 0; i < n; i++)
        {
            if (_groupIdByNode[i] != i || _groupAdditive[i] == 0) continue;
            if (_groupAdditiveSupply[i] <= 0.01f && world.Economy.AdditiveReservePool <= 0.01f)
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
                EntityId e = pipeEntities[i];
                if (world.Valves.Has(e) || !world.DieselReservoirs.Has(e)) continue;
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

                if (_groupAdditive[g] != 0)
                {
                    if (_groupAdditiveSupply[g] > 0f)
                    {
                        float takeAdd = MathF.Min(deficit, _groupAdditiveSupply[g]);
                        res.CurrentVolume += takeAdd;
                        _groupAdditiveSupply[g] -= takeAdd;
                        deficit -= takeAdd;
                    }
                    if (deficit > 0f && world.Economy.AdditiveReservePool > 0f)
                    {
                        float takePool = MathF.Min(deficit, world.Economy.AdditiveReservePool);
                        res.CurrentVolume += takePool;
                        world.Economy.AdditiveReservePool -= takePool;
                        deficit -= takePool;
                    }
                }
                if (deficit > 0f && _groupSupply[g] > 0f)
                {
                    float transfer = MathF.Min(deficit, _groupSupply[g]);
                    res.CurrentVolume += transfer;
                    _groupSupply[g] -= transfer;
                }
            }
        }

        // Pass 4: Return surplus fuel to Reserve Tanks and Refineries.
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (b.DefId != (ushort)VisualKind.BuildingReserveTank || !world.DieselReservoirs.Has(e)) continue;
            int g = _groupIdByNode[i];
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            float space = res.MaxVolume - res.CurrentVolume;
            if (_groupAdditiveSupply[g] > 0f && space > 0f)
            {
                float store = MathF.Min(space, _groupAdditiveSupply[g]);
                res.CurrentVolume += store;
                _groupAdditiveSupply[g] -= store;
                res.Fluid = FluidType.AdditiveDiesel;
                space -= store;
            }
            if (_groupSupply[g] > 0f && space > 0f)
            {
                float store = MathF.Min(space, _groupSupply[g]);
                res.CurrentVolume += store;
                _groupSupply[g] -= store;
                if (_groupAdditive[g] == 0) res.Fluid = FluidType.CommonDiesel;
            }
            _groupReserveVol[g] += res.CurrentVolume;
        }

        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(e);
            if (!world.DieselReservoirs.Has(e)) continue;
            int g = _groupIdByNode[i];
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            if (b.DefId == (ushort)VisualKind.BuildingAdditiveRefinery && _groupAdditiveSupply[g] > 0f)
            {
                float store = MathF.Min(res.MaxVolume - res.CurrentVolume, _groupAdditiveSupply[g]);
                res.CurrentVolume += store;
                _groupAdditiveSupply[g] -= store;
                // Spill surplus directly into global Additive Reserve Pool so district Valves can draw cleanly.
                if (_groupAdditiveSupply[g] > 0f)
                {
                    world.Economy.AdditiveReservePool = MathF.Min(320f, world.Economy.AdditiveReservePool + _groupAdditiveSupply[g]);
                    _groupAdditiveSupply[g] = 0f;
                }
            }
            else if (b.DefId == (ushort)VisualKind.BuildingRefinery && _groupSupply[g] > 0f)
            {
                float store = MathF.Min(res.MaxVolume - res.CurrentVolume, _groupSupply[g]);
                res.CurrentVolume += store;
                _groupSupply[g] -= store;
            }
        }

        // Sum consumer buffers per group.
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            if (world.Valves.Has(e) || !world.DieselReservoirs.Has(e)) continue;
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
        for (int i = 0; i < n; i++)
        {
            EntityId e = pipeEntities[i];
            int g = _groupIdByNode[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(e);
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(e);
            FluidType fluid = _groupAdditive[g] != 0 ? FluidType.AdditiveDiesel : FluidType.CommonDiesel;
            pipeNodes[i].CurrentFluid = fluid;

            float tileTemp = world.Chunks.GetTemperatureAt((int)tr.CurrX, (int)tr.CurrY, world.AmbientTempC);
            bool isHeatedProtected = pipeNodes[i].IsHeated != 0 &&
                (tier < ThermalTier.Whiteout || (b.Flags & BuildingFlags.StarvedOfFuel) == 0) &&
                (b.Flags & BuildingFlags.StarvedOfFuel) == 0;

            bool shouldGelify = fluid == FluidType.CommonDiesel && !isHeatedProtected &&
                (tier >= ThermalTier.Whiteout || (tier >= ThermalTier.SevereBlizzard && tileTemp <= -35f));

            if (shouldGelify && !world.Valves.Has(e))
            {
                pipeNodes[i].IsGelified = 1;
                pipeNodes[i].ThawProgress = 0f;
            }

            if (pipeNodes[i].IsGelified != 0)
            {
                gelifiedCount++;
                if (firstGelifiedRaw == 0) firstGelifiedRaw = e.Raw;
            }

            if (!world.DieselReservoirs.Has(e)) continue;
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(e);
            res.Fluid = fluid;

            if (b.DefId == (ushort)VisualKind.BuildingReserveTank)
            {
                float groupDemand = _groupDemandPerSec[g];
                float totalGroupFuel = _groupReserveVol[g] + _groupConsumerVol[g];
                res.CountdownSeconds = groupDemand > 0.001f ? totalGroupFuel / groupDemand : 999f;
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
                continue;
            }

            if (b.DefId == (ushort)VisualKind.BuildingRefinery || b.DefId == (ushort)VisualKind.BuildingAdditiveRefinery)
            {
                res.CountdownSeconds = 999f;
                b.Flags &= ~BuildingFlags.StarvedOfFuel;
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

            if (res.CurrentVolume <= 0.001f) b.Flags |= BuildingFlags.StarvedOfFuel;
            else b.Flags &= ~BuildingFlags.StarvedOfFuel;
        }

        world.Economy.GelifiedPipesCount = gelifiedCount;
        if (gelifiedCount > 0)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.PipeGelified, firstGelifiedRaw, gelifiedCount);
        }
        if (additiveDepleted)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.AdditiveDepleted, 0, world.Economy.AdditiveReservePool);
        }
    }
}
