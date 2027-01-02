using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

/// <summary>
/// Reusable zero-GC deterministic spatial hash grids owned per SimulationWorld.
/// Eliminates O(C²), O(V²), O(C×B), and O(V×B) collision bottlenecks with exact parity.
/// </summary>
public sealed class SpatialCollisionGrid
{
    private const int BldCellShift = 2; // 4x4 tile cells
    private const int BldTableSize = 4096;
    private const int BldTableMask = BldTableSize - 1;

    private const int VehCellShift = 2; // 4x4 tile cells (>= max rA+rB = 2.70)
    private const int VehTableSize = 1024;
    private const int VehTableMask = VehTableSize - 1;

    private const int CitTableSize = 16384; // 1x1 tile cells (>= CitizenMinPairDist = 0.52)
    private const int CitTableMask = CitTableSize - 1;

    // Solid building cache (rebuilt lazily when SolidBuildingVersion changes)
    private int _builtSolidVersion = -1;
    internal int SolidCount;
    internal EntityId[] SolidEnt = new EntityId[256];
    internal ushort[] SolidDef = new ushort[256];
    internal float[] SolidCx = new float[256];
    internal float[] SolidCz = new float[256];
    internal float[] SolidHw = new float[256];
    internal float[] SolidHd = new float[256];

    // All-building 8x8 tile spatial hash for O(1) CheckPlacement (rebuilt lazily on BuildingTopologyVersion)
    private const int AllBldCellShift = 3; // 8x8 tile cells (>= max clearance 5 & max combined half-extent 6.5)
    private const int AllBldTableSize = 2048;
    private const int AllBldTableMask = AllBldTableSize - 1;
    private int _builtAllBldVersion = -1;
    private int _builtAllBldCount = -1;
    internal readonly int[] AllBldHead = new int[AllBldTableSize];
    private readonly int[] _allBldDirty = new int[AllBldTableSize];
    private int _allBldDirtyCount;
    internal int[] AllBldNext = new int[256];
    internal int[] AllBldTileX = new int[256];
    internal int[] AllBldTileY = new int[256];
    internal ushort[] AllBldDef = new ushort[256];
    internal float[] AllBldCx = new float[256];
    internal float[] AllBldCz = new float[256];

    internal readonly int[] BldHead = new int[BldTableSize];
    private readonly int[] _bldDirty = new int[BldTableSize];
    private int _bldDirtyCount;
    internal int[] BldNodeIdx = new int[512];
    internal int[] BldNodeNext = new int[512];
    private int _bldEntryCount;
    internal int[] BldStamp = new int[256];
    internal int QueryStamp;
    private int[] _pointBldStamp = new int[256];
    private int _pointQueryStamp;

    // Vehicle grid (rebuilt each ResolveAll)
    internal readonly int[] VehHead = new int[VehTableSize];
    private readonly int[] _vehDirty = new int[VehTableSize];
    private int _vehDirtyCount;
    internal int[] VehNext = new int[64];
    internal float[] VehRadius = new float[64];
    internal byte[] VehMobile = new byte[64];

    // Citizen grid (rebuilt each ResolveAll for outdoor citizens)
    internal readonly int[] CitHead = new int[CitTableSize];
    private readonly int[] _citDirty = new int[CitTableSize];
    private int _citDirtyCount;
    internal int[] CitNext = new int[1024];
    internal byte[] CitOutdoor = new byte[1024];
    internal int[] OutdoorList = new int[1024];
    internal int OutdoorCount;

    public SpatialCollisionGrid()
    {
        Array.Fill(BldHead, -1);
        Array.Fill(AllBldHead, -1);
        Array.Fill(VehHead, -1);
        Array.Fill(CitHead, -1);
    }

    public void InvalidateBuildings()
    {
        _builtSolidVersion = -1;
        _builtAllBldVersion = -1;
        _builtAllBldCount = -1;
    }

    internal static int HashBld(int cx, int cz) => ((cx * 73856093) ^ (cz * 19349663)) & BldTableMask;
    internal static int HashAllBld(int cx, int cz) => ((cx * 73856093) ^ (cz * 19349663)) & AllBldTableMask;
    internal static int HashVeh(int cx, int cz) => ((cx * 73856093) ^ (cz * 19349663)) & VehTableMask;
    internal static int HashCit(int cx, int cz) => ((cx * 73856093) ^ (cz * 19349663)) & CitTableMask;

    internal void EnsureAllBuildings(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        if (_builtAllBldVersion == world.BuildingTopologyVersion && _builtAllBldCount == bEntities.Length)
        {
            return;
        }

        for (int i = 0; i < _allBldDirtyCount; i++)
        {
            AllBldHead[_allBldDirty[i]] = -1;
        }
        _allBldDirtyCount = 0;

        if (bEntities.Length > AllBldNext.Length)
        {
            int cap = AllBldNext.Length;
            while (cap < bEntities.Length) cap *= 2;
            AllBldNext = new int[cap];
            AllBldTileX = new int[cap];
            AllBldTileY = new int[cap];
            AllBldDef = new ushort[cap];
            AllBldCx = new float[cap];
            AllBldCz = new float[cap];
        }

        Span<BuildingComponent> bData = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bEntities[i]);
            int tx = (int)MathF.Floor(tr.CurrX);
            int ty = (int)MathF.Floor(tr.CurrY);
            AllBldTileX[i] = tx;
            AllBldTileY[i] = ty;
            AllBldDef[i] = bData[i].DefId;
            AllBldCx[i] = tr.CurrX + 0.5f;
            AllBldCz[i] = tr.CurrY + 0.5f;

            int h = HashAllBld(tx >> AllBldCellShift, ty >> AllBldCellShift);
            int head = AllBldHead[h];
            if (head == -1) _allBldDirty[_allBldDirtyCount++] = h;
            AllBldNext[i] = head;
            AllBldHead[h] = i;
        }

        _builtAllBldVersion = world.BuildingTopologyVersion;
        _builtAllBldCount = bEntities.Length;
    }

    internal void EnsureSolidBuildings(SimulationWorld world)
    {
        if (_builtSolidVersion == world.SolidBuildingVersion)
        {
            return;
        }
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;

        for (int i = 0; i < _bldDirtyCount; i++)
        {
            BldHead[_bldDirty[i]] = -1;
        }
        _bldDirtyCount = 0;
        _bldEntryCount = 0;

        if (bEntities.Length > SolidEnt.Length)
        {
            int cap = SolidEnt.Length;
            while (cap < bEntities.Length) cap *= 2;
            SolidEnt = new EntityId[cap];
            SolidDef = new ushort[cap];
            SolidCx = new float[cap];
            SolidCz = new float[cap];
            SolidHw = new float[cap];
            SolidHd = new float[cap];
            BldStamp = new int[cap];
            _pointBldStamp = new int[cap];
        }

        Span<BuildingComponent> bData = world.Buildings.Data;
        int sc = 0;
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

            EntityId bid = bEntities[bi];
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bid);
            float bx = bt.CurrX + 0.5f;
            float bz = bt.CurrY + 0.5f;

            SolidEnt[sc] = bid;
            SolidDef[sc] = defId;
            SolidCx[sc] = bx;
            SolidCz[sc] = bz;
            SolidHw[sc] = hw;
            SolidHd[sc] = hd;

            int minCx = (int)MathF.Floor(bx - hw) >> BldCellShift;
            int maxCx = (int)MathF.Floor(bx + hw) >> BldCellShift;
            int minCz = (int)MathF.Floor(bz - hd) >> BldCellShift;
            int maxCz = (int)MathF.Floor(bz + hd) >> BldCellShift;
            for (int cz = minCz; cz <= maxCz; cz++)
            {
                for (int cx = minCx; cx <= maxCx; cx++)
                {
                    int entry = _bldEntryCount++;
                    if (entry >= BldNodeIdx.Length)
                    {
                        int ncap = BldNodeIdx.Length * 2;
                        Array.Resize(ref BldNodeIdx, ncap);
                        Array.Resize(ref BldNodeNext, ncap);
                    }
                    int h = HashBld(cx, cz);
                    int head = BldHead[h];
                    if (head == -1) _bldDirty[_bldDirtyCount++] = h;
                    BldNodeIdx[entry] = sc;
                    BldNodeNext[entry] = head;
                    BldHead[h] = entry;
                }
            }
            sc++;
        }

        SolidCount = sc;
        _builtSolidVersion = world.SolidBuildingVersion;
    }

    internal void RebuildVehicles(SimulationWorld world, ReadOnlySpan<EntityId> vEntities)
    {
        for (int i = 0; i < _vehDirtyCount; i++) VehHead[_vehDirty[i]] = -1;
        _vehDirtyCount = 0;

        int vn = vEntities.Length;
        if (vn > VehNext.Length)
        {
            int cap = VehNext.Length;
            while (cap < vn) cap *= 2;
            VehNext = new int[cap];
            VehRadius = new float[cap];
            VehMobile = new byte[cap];
        }

        for (int i = vn - 1; i >= 0; i--)
        {
            EntityId vid = vEntities[i];
            if (SpatialCollisionSystem.IsRailOrStaticVehicle(world, vid))
            {
                VehMobile[i] = 0;
                continue;
            }
            VehMobile[i] = 1;
            VehRadius[i] = SpatialCollisionSystem.GetVehicleRadius(world, vid);
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
            int h = HashVeh((int)MathF.Floor(tr.CurrX) >> VehCellShift, (int)MathF.Floor(tr.CurrY) >> VehCellShift);
            int head = VehHead[h];
            if (head == -1) _vehDirty[_vehDirtyCount++] = h;
            VehNext[i] = head;
            VehHead[h] = i;
        }
    }

    internal void RebuildCitizens(SimulationWorld world, ReadOnlySpan<EntityId> cEntities)
    {
        for (int i = 0; i < _citDirtyCount; i++) CitHead[_citDirty[i]] = -1;
        _citDirtyCount = 0;
        OutdoorCount = 0;

        int cn = cEntities.Length;
        if (cn > CitNext.Length)
        {
            int cap = CitNext.Length;
            while (cap < cn) cap *= 2;
            CitNext = new int[cap];
            CitOutdoor = new byte[cap];
            OutdoorList = new int[cap];
        }

        for (int i = 0; i < cn; i++)
        {
            EntityId cid = cEntities[i];
            bool indoor = false;
            if (world.CitizenRoutines.Has(cid))
            {
                ref readonly CitizenRoutineComponent rt = ref world.CitizenRoutines.GetRef(cid);
                if (rt.Phase == RoutinePhase.Garrisoned)
                {
                    CitOutdoor[i] = 0;
                    continue;
                }
                EntityId anchor = rt.Phase switch
                {
                    RoutinePhase.AtHome => rt.HomeEntity,
                    RoutinePhase.Working or RoutinePhase.Training => rt.WorkplaceEntity,
                    RoutinePhase.Hospitalized => rt.HospitalEntity,
                    _ => EntityId.None,
                };
                if (anchor.IsValid && world.Transforms.Has(anchor))
                {
                    ref readonly SimTransform2D at = ref world.Transforms.GetRef(anchor);
                    ref readonly SimTransform2D ct = ref world.Transforms.GetRef(cid);
                    float adx = ct.CurrX - at.CurrX;
                    float ady = ct.CurrY - at.CurrY;
                    indoor = ((adx * adx) + (ady * ady)) <= 16f;
                }
            }
            if (indoor)
            {
                CitOutdoor[i] = 0;
                continue;
            }
            CitOutdoor[i] = 1;
            OutdoorList[OutdoorCount++] = i;
        }

        // Insert descending so bucket lists iterate in ascending index order.
        for (int k = OutdoorCount - 1; k >= 0; k--)
        {
            int idx = OutdoorList[k];
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(cEntities[idx]);
            int h = HashCit((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY));
            int head = CitHead[h];
            if (head == -1) _citDirty[_citDirtyCount++] = h;
            CitNext[idx] = head;
            CitHead[h] = idx;
        }
    }

    internal int NextStamp()
    {
        QueryStamp++;
        if (QueryStamp == int.MaxValue)
        {
            Array.Clear(BldStamp, 0, BldStamp.Length);
            QueryStamp = 1;
        }
        return QueryStamp;
    }

    internal int NextPointStamp()
    {
        _pointQueryStamp++;
        if (_pointQueryStamp == int.MaxValue)
        {
            Array.Clear(_pointBldStamp, 0, _pointBldStamp.Length);
            _pointQueryStamp = 1;
        }
        return _pointQueryStamp;
    }

    internal bool IsPointBlocked(float x, float z, float radius)
    {
        int minCx = (int)MathF.Floor(x - radius) >> BldCellShift;
        int maxCx = (int)MathF.Floor(x + radius) >> BldCellShift;
        int minCz = (int)MathF.Floor(z - radius) >> BldCellShift;
        int maxCz = (int)MathF.Floor(z + radius) >> BldCellShift;
        int stamp = NextPointStamp();

        for (int cz = minCz; cz <= maxCz; cz++)
        {
            for (int cx = minCx; cx <= maxCx; cx++)
            {
                int entry = BldHead[HashBld(cx, cz)];
                while (entry != -1)
                {
                    int si = BldNodeIdx[entry];
                    if (_pointBldStamp[si] != stamp)
                    {
                        _pointBldStamp[si] = stamp;
                        if (SolidDef[si] != (ushort)VisualKind.BuildingTrainStation &&
                            SpatialCollisionSystem.CircleIntersectsAabb(x, z, radius, SolidCx[si], SolidCz[si], SolidHw[si], SolidHd[si]))
                        {
                            return true;
                        }
                    }
                    entry = BldNodeNext[entry];
                }
            }
        }
        return false;
    }
}

/// <summary>
/// Deterministic spatial collision & square-footprint placement validator.
/// Zero HashSet, zero RNG, strictly indexed iteration for bit-identical cross-OS replays.
/// </summary>
public static class SpatialCollisionSystem
{
    public const float CitizenRadius = 0.36f;
    public const float CitizenMinPairDist = 0.52f;
    public const float DoorwayExemptDist = 3.8f;

    public static bool IsLinearInfra(ushort defId) =>
        defId == (ushort)VisualKind.BuildingPipe
        || defId == (ushort)VisualKind.BuildingValve
        || defId == (ushort)VisualKind.BuildingHeatedPipe
        || defId == (ushort)VisualKind.BuildingRailTrack;

    public static void GetBuildingHalfExtents(ushort defId, out float halfW, out float halfD)
    {
        switch ((VisualKind)defId)
        {
            case VisualKind.BuildingRailTrack:
                halfW = 0f;
                halfD = 0f;
                return;
            case VisualKind.BuildingPipe:
            case VisualKind.BuildingHeatedPipe:
                halfW = 0.52f;
                halfD = 0.45f;
                return;
            case VisualKind.BuildingValve:
                halfW = 0.78f;
                halfD = 0.65f;
                return;
            case VisualKind.BuildingTrainStation:
                halfW = 2.75f;
                halfD = 1.75f;
                return;
            case VisualKind.BuildingBunker:
                halfW = 2.35f;
                halfD = 2.35f;
                return;
            default:
                halfW = 2.15f;
                halfD = 2.15f;
                return;
        }
    }

    public static float GetVehicleRadius(SimulationWorld world, EntityId vid)
    {
        if (world.IsM5Enabled && world.M5UnitKinds.Has(vid))
        {
            VisualKind k = world.M5UnitKinds.GetRef(vid).Kind;
            if (k is VisualKind.VehicleMediumTank or VisualKind.VehicleTrenchTank or VisualKind.VehicleArtillery)
            {
                return 1.35f;
            }
        }
        return 1.20f;
    }

    public static bool IsRailOrStaticVehicle(SimulationWorld world, EntityId vid)
    {
        return world.IsM5Enabled && world.ArmoredTrains.Has(vid);
    }

    public static bool CanPlaceBuildingAt(SimulationWorld world, int tileX, int tileY, ushort defId)
    {
        return CheckPlacement(world, tileX, tileY, defId) == PlacementError.Ok;
    }

    public static PlacementError CheckPlacement(SimulationWorld world, int tileX, int tileY, ushort defId)
    {
        if (!BuildingCatalog.IsPlayerBuildable(defId))
        {
            return PlacementError.InvalidBuilding;
        }

        if (!BuildingCatalog.IsBuildingUnlocked(world, defId))
        {
            return PlacementError.LockedTier;
        }

        BuildingDef def = BuildingCatalog.Get((VisualKind)defId);
        if (world.IsM1Enabled)
        {
            if (world.Economy.Steel < def.SteelCost)
            {
                return PlacementError.NeedSteel;
            }
        }

        bool aLin = IsLinearInfra(defId);
        GetBuildingHalfExtents(defId, out float hwA, out float hdA);
        float cxA = tileX + 0.5f;
        float czA = tileY + 0.5f;

        // Tactical ice ridges block structures and linear infra (5x5 buildings check radius 2; TrainStation checks radius 3).
        int ridgeRadius = aLin ? 0 : (defId == (ushort)VisualKind.BuildingTrainStation ? 3 : 2);
        for (int oz = -ridgeRadius; oz <= ridgeRadius; oz++)
        {
            for (int ox = -ridgeRadius; ox <= ridgeRadius; ox++)
            {
                if (world.Chunks.GetSurfaceAt(tileX + ox, tileY + oz).TerrainKind == 1)
                {
                    return PlacementError.ImpassableRidge;
                }
            }
        }

        // Deposit binding for Oil Wells & Chemical Plants when enforced (Minute-0 Expedition).
        if (world.EnforceDepositPlacement != 0 && def.RequiredDeposit != DepositKind.None)
        {
            byte needTk = def.RequiredDeposit switch
            {
                DepositKind.Oil => 2,
                DepositKind.Ore => 3,
                DepositKind.Chemical => 4,
                _ => 0,
            };
            if (needTk != 0 && !world.Chunks.HasDepositInFootprint(tileX, tileY, 2, needTk))
            {
                return def.RequiredDeposit == DepositKind.Oil
                    ? PlacementError.RequiresOilDeposit
                    : PlacementError.RequiresChemDeposit;
            }
        }

        // 1. Building-vs-Building Square AABB + minimum grid clearance check (O(1) via 8x8 spatial hash)
        SpatialCollisionGrid grid = world.CollisionGrid;
        grid.EnsureAllBuildings(world);
        int cellX = tileX >> 3;
        int cellY = tileY >> 3;
        for (int oz = -1; oz <= 1; oz++)
        {
            for (int ox = -1; ox <= 1; ox++)
            {
                int idx = grid.AllBldHead[SpatialCollisionGrid.HashAllBld(cellX + ox, cellY + oz)];
                while (idx != -1)
                {
                    ushort otherDef = grid.AllBldDef[idx];
                    bool bLin = IsLinearInfra(otherDef);
                    bool railPair = (defId == (ushort)VisualKind.BuildingRailTrack || otherDef == (ushort)VisualKind.BuildingRailTrack)
                        && (defId is (ushort)VisualKind.BuildingRailTrack or (ushort)VisualKind.BuildingTrainStation)
                        && (otherDef is (ushort)VisualKind.BuildingRailTrack or (ushort)VisualKind.BuildingTrainStation);
                    long dx = Math.Abs((long)grid.AllBldTileX[idx] - tileX);
                    long dy = Math.Abs((long)grid.AllBldTileY[idx] - tileY);
                    if (railPair)
                    {
                        if (defId == otherDef && dx == 0 && dy == 0) return PlacementError.BlockedSpace;
                    }
                    else
                    {
                        int minClearance = (aLin && bLin) ? 1 : (aLin || bLin) ? 2 : 5;
                        if (Math.Max(dx, dy) <= minClearance)
                        {
                            return PlacementError.BlockedSpace;
                        }

                        if (!aLin && !bLin && otherDef != (ushort)VisualKind.BuildingRailTrack)
                        {
                            GetBuildingHalfExtents(otherDef, out float hwB, out float hdB);
                            if (MathF.Abs(grid.AllBldCx[idx] - cxA) < (hwA + hwB + 0.50f) && MathF.Abs(grid.AllBldCz[idx] - czA) < (hdA + hdB + 0.50f))
                            {
                                return PlacementError.BlockedSpace;
                            }
                        }
                    }
                    idx = grid.AllBldNext[idx];
                }
            }
        }

        // 2. Full Building-vs-Road Tile collision (3x3 core square must remain clear of paved streets!)
        if (!aLin && defId != (ushort)VisualKind.BuildingTrainStation)
        {
            for (int oz = -1; oz <= 1; oz++)
            {
                for (int ox = -1; ox <= 1; ox++)
                {
                    (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(tileX + ox, tileY + oz);
                    if (world.Chunks.TryGetChunk(coord, out WorldChunk? ch) && ch != null)
                    {
                        if (ch.Surface[WorldChunk.CellIndex(lx, ly)].RoadTier > 0)
                        {
                            return PlacementError.BlockedSpace;
                        }
                    }
                }
            }

            // 3. Full Building-vs-Vehicle footprint overlap rejection
            ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
            for (int i = 0; i < vEntities.Length; i++)
            {
                EntityId vid = vEntities[i];
                if (IsRailOrStaticVehicle(world, vid)) continue;
                ref readonly SimTransform2D vt = ref world.Transforms.GetRef(vid);
                float vr = GetVehicleRadius(world, vid);
                if (CircleIntersectsAabb(vt.CurrX, vt.CurrY, vr, cxA, czA, hwA, hdA))
                {
                    return PlacementError.BlockedSpace;
                }
            }
        }

        return PlacementError.Ok;
    }

    public static void ResolveAll(SimulationWorld world)
    {
        SpatialCollisionGrid grid = world.CollisionGrid;
        grid.EnsureSolidBuildings(world);

        ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
        Span<VehicleComponent> vData = world.Vehicles.Data;
        grid.RebuildVehicles(world, vEntities);

        // Pass 1: Vehicle-vs-Building Circle-vs-AABB resolution + deterministic wall sliding (spatial hash)
        for (int vi = 0; vi < vEntities.Length; vi++)
        {
            if (grid.VehMobile[vi] == 0) continue;
            EntityId vid = vEntities[vi];
            ref SimTransform2D vt = ref world.Transforms.GetRef(vid);
            float vr = grid.VehRadius[vi];

            int minCx = (int)MathF.Floor(vt.CurrX - vr) >> 2;
            int maxCx = (int)MathF.Floor(vt.CurrX + vr) >> 2;
            int minCz = (int)MathF.Floor(vt.CurrY - vr) >> 2;
            int maxCz = (int)MathF.Floor(vt.CurrY + vr) >> 2;
            int stamp = grid.NextStamp();

            for (int cz = minCz; cz <= maxCz; cz++)
            {
                for (int cx = minCx; cx <= maxCx; cx++)
                {
                    int entry = grid.BldHead[SpatialCollisionGrid.HashBld(cx, cz)];
                    while (entry != -1)
                    {
                        int si = grid.BldNodeIdx[entry];
                        if (grid.BldStamp[si] != stamp)
                        {
                            grid.BldStamp[si] = stamp;
                            if (grid.SolidDef[si] != (ushort)VisualKind.BuildingTrainStation &&
                                grid.SolidEnt[si] != vData[vi].HomeGarage)
                            {
                                float bx = grid.SolidCx[si];
                                float bz = grid.SolidCz[si];
                                if (ResolveCircleVsAabb(grid, ref vt.CurrX, ref vt.CurrY, vr, bx, bz, grid.SolidHw[si], grid.SolidHd[si], out float nx, out float nz))
                                {
                                    float goalX = bx;
                                    float goalZ = bz;
                                    bool hasGoal = false;
                                    if (vData[vi].HasTarget != 0)
                                    {
                                        goalX = vData[vi].TargetX;
                                        goalZ = vData[vi].TargetY;
                                        hasGoal = true;
                                    }
                                    else if (world.IsM3Enabled && world.CombatUnits.Has(vid))
                                    {
                                        ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(vid);
                                        if (cu.HasMoveOrder != 0)
                                        {
                                            goalX = cu.MoveOrderX;
                                            goalZ = cu.MoveOrderY;
                                            hasGoal = true;
                                        }
                                    }

                                    if (hasGoal)
                                    {
                                        float tx = -nz;
                                        float tz = nx;
                                        float gdx = goalX - vt.CurrX;
                                        float gdz = goalZ - vt.CurrY;
                                        float dot = (gdx * tx) + (gdz * tz);
                                        float slideDir;
                                        if (MathF.Abs(dot) < 2.0f)
                                        {
                                            float side = ((vt.CurrX - bx) * tx) + ((vt.CurrY - bz) * tz);
                                            slideDir = side >= -0.05f ? 1f : -1f;
                                        }
                                        else
                                        {
                                            slideDir = dot >= 0f ? 1f : -1f;
                                        }
                                        float slideStep = MathF.Max(0.24f, vData[vi].Speed * SimConstants.FixedDeltaSeconds * 0.95f);
                                        vt.CurrX += tx * slideDir * slideStep;
                                        vt.CurrY += tz * slideDir * slideStep;
                                    }
                                }
                            }
                        }
                        entry = grid.BldNodeNext[entry];
                    }
                }
            }
            // Clamp mobile vehicles out of impassable TerrainKind == 1 ice ridges via exact integer tile sweep (zero center blind spot).
            bool ridgeHit = false;
            int rtx0 = (int)MathF.Floor(vt.CurrX - vr);
            int rtx1 = (int)MathF.Floor(vt.CurrX + vr);
            int rtz0 = (int)MathF.Floor(vt.CurrY - vr);
            int rtz1 = (int)MathF.Floor(vt.CurrY + vr);
            for (int vtz = rtz0; vtz <= rtz1; vtz++)
            {
                for (int vtx = rtx0; vtx <= rtx1; vtx++)
                {
                    if (world.Chunks.GetSurfaceAt(vtx, vtz).TerrainKind == 1)
                    {
                        ResolveCircleVsAabb(grid, ref vt.CurrX, ref vt.CurrY, vr, vtx + 0.5f, vtz + 0.5f, 0.5f, 0.5f, out _, out _);
                        ridgeHit = true;
                    }
                }
            }
            if (ridgeHit)
            {
                int rMinCx = (int)MathF.Floor(vt.CurrX - vr) >> 2;
                int rMaxCx = (int)MathF.Floor(vt.CurrX + vr) >> 2;
                int rMinCz = (int)MathF.Floor(vt.CurrY - vr) >> 2;
                int rMaxCz = (int)MathF.Floor(vt.CurrY + vr) >> 2;
                int rStamp = grid.NextStamp();
                for (int cz = rMinCz; cz <= rMaxCz; cz++)
                {
                    for (int cx = rMinCx; cx <= rMaxCx; cx++)
                    {
                        int entry = grid.BldHead[SpatialCollisionGrid.HashBld(cx, cz)];
                        while (entry != -1)
                        {
                            int si = grid.BldNodeIdx[entry];
                            if (grid.BldStamp[si] != rStamp)
                            {
                                grid.BldStamp[si] = rStamp;
                                if (grid.SolidDef[si] != (ushort)VisualKind.BuildingTrainStation && grid.SolidEnt[si] != vData[vi].HomeGarage)
                                {
                                    ResolveCircleVsAabb(grid, ref vt.CurrX, ref vt.CurrY, vr, grid.SolidCx[si], grid.SolidCz[si], grid.SolidHw[si], grid.SolidHd[si], out _, out _);
                                }
                            }
                            entry = grid.BldNodeNext[entry];
                        }
                    }
                }
            }
        }

        // Pass 2: Vehicle-vs-Vehicle Circle-vs-Circle (2 symmetric relaxation passes via spatial hash)
        for (int pass = 0; pass < 2; pass++)
        {
            if (pass > 0) grid.RebuildVehicles(world, vEntities);
            bool anyOverlap = false;
            for (int i = 0; i < vEntities.Length; i++)
            {
                if (grid.VehMobile[i] == 0) continue;
                ref SimTransform2D trA = ref world.Transforms.GetRef(vEntities[i]);
                float rA = grid.VehRadius[i];
                int cx = (int)MathF.Floor(trA.CurrX) >> 2;
                int cz = (int)MathF.Floor(trA.CurrY) >> 2;

                for (int dz = -1; dz <= 1; dz++)
                {
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        int j = grid.VehHead[SpatialCollisionGrid.HashVeh(cx + dx, cz + dz)];
                        while (j != -1)
                        {
                            if (j > i && grid.VehMobile[j] != 0)
                            {
                                ref SimTransform2D trB = ref world.Transforms.GetRef(vEntities[j]);
                                float rB = grid.VehRadius[j];
                                float ddx = trB.CurrX - trA.CurrX;
                                float ddz = trB.CurrY - trA.CurrY;
                                float minDist = rA + rB;
                                float distSq = (ddx * ddx) + (ddz * ddz);
                                if (distSq < minDist * minDist)
                                {
                                    anyOverlap = true;
                                    float nx, nz, overlap;
                                    if (distSq > 0.0001f)
                                    {
                                        float dist = MathF.Sqrt(distSq);
                                        nx = ddx / dist;
                                        nz = ddz / dist;
                                        overlap = minDist - dist;
                                    }
                                    else
                                    {
                                        nx = 1f;
                                        nz = 0f;
                                        overlap = minDist;
                                    }
                                    float half = overlap * 0.5f;
                                    trA.CurrX -= nx * half;
                                    trA.CurrY -= nz * half;
                                    trB.CurrX += nx * half;
                                    trB.CurrY += nz * half;
                                }
                            }
                            j = grid.VehNext[j];
                        }
                    }
                }
            }
            if (!anyOverlap) break;
        }

        // Pass 2b: Lightweight solid-building clamp so Pass 2 never pushes a vehicle back inside a building AABB
        for (int vi = 0; vi < vEntities.Length; vi++)
        {
            if (grid.VehMobile[vi] == 0) continue;
            ref SimTransform2D vt = ref world.Transforms.GetRef(vEntities[vi]);
            float vr = grid.VehRadius[vi];
            int minCx = (int)MathF.Floor(vt.CurrX - vr) >> 2;
            int maxCx = (int)MathF.Floor(vt.CurrX + vr) >> 2;
            int minCz = (int)MathF.Floor(vt.CurrY - vr) >> 2;
            int maxCz = (int)MathF.Floor(vt.CurrY + vr) >> 2;
            int stamp = grid.NextStamp();

            for (int cz = minCz; cz <= maxCz; cz++)
            {
                for (int cx = minCx; cx <= maxCx; cx++)
                {
                    int entry = grid.BldHead[SpatialCollisionGrid.HashBld(cx, cz)];
                    while (entry != -1)
                    {
                        int si = grid.BldNodeIdx[entry];
                        if (grid.BldStamp[si] != stamp)
                        {
                            grid.BldStamp[si] = stamp;
                            if (grid.SolidDef[si] != (ushort)VisualKind.BuildingTrainStation &&
                                grid.SolidEnt[si] != vData[vi].HomeGarage)
                            {
                                ResolveCircleVsAabb(grid, ref vt.CurrX, ref vt.CurrY, vr, grid.SolidCx[si], grid.SolidCz[si], grid.SolidHw[si], grid.SolidHd[si], out _, out _);
                            }
                        }
                        entry = grid.BldNodeNext[entry];
                    }
                }
            }
            // Clamp mobile vehicles out of impassable TerrainKind == 1 ice ridges via exact integer tile sweep (zero center blind spot).
            bool ridgeHit = false;
            int rtx0 = (int)MathF.Floor(vt.CurrX - vr);
            int rtx1 = (int)MathF.Floor(vt.CurrX + vr);
            int rtz0 = (int)MathF.Floor(vt.CurrY - vr);
            int rtz1 = (int)MathF.Floor(vt.CurrY + vr);
            for (int vtz = rtz0; vtz <= rtz1; vtz++)
            {
                for (int vtx = rtx0; vtx <= rtx1; vtx++)
                {
                    if (world.Chunks.GetSurfaceAt(vtx, vtz).TerrainKind == 1)
                    {
                        ResolveCircleVsAabb(grid, ref vt.CurrX, ref vt.CurrY, vr, vtx + 0.5f, vtz + 0.5f, 0.5f, 0.5f, out _, out _);
                        ridgeHit = true;
                    }
                }
            }
            if (ridgeHit)
            {
                int rMinCx = (int)MathF.Floor(vt.CurrX - vr) >> 2;
                int rMaxCx = (int)MathF.Floor(vt.CurrX + vr) >> 2;
                int rMinCz = (int)MathF.Floor(vt.CurrY - vr) >> 2;
                int rMaxCz = (int)MathF.Floor(vt.CurrY + vr) >> 2;
                int rStamp = grid.NextStamp();
                for (int cz = rMinCz; cz <= rMaxCz; cz++)
                {
                    for (int cx = rMinCx; cx <= rMaxCx; cx++)
                    {
                        int entry = grid.BldHead[SpatialCollisionGrid.HashBld(cx, cz)];
                        while (entry != -1)
                        {
                            int si = grid.BldNodeIdx[entry];
                            if (grid.BldStamp[si] != rStamp)
                            {
                                grid.BldStamp[si] = rStamp;
                                if (grid.SolidDef[si] != (ushort)VisualKind.BuildingTrainStation && grid.SolidEnt[si] != vData[vi].HomeGarage)
                                {
                                    ResolveCircleVsAabb(grid, ref vt.CurrX, ref vt.CurrY, vr, grid.SolidCx[si], grid.SolidCz[si], grid.SolidHw[si], grid.SolidHd[si], out _, out _);
                                }
                            }
                            entry = grid.BldNodeNext[entry];
                        }
                    }
                }
            }
        }

        // Rebuild vehicle grid with final vehicle positions for Pass 3b citizen deflection.
        grid.RebuildVehicles(world, vEntities);

        // Pass 3: Citizen-vs-Building (doorway-exempt), Citizen-vs-Vehicle, & deterministic spatial-hashed crowd separation
        ReadOnlySpan<EntityId> cEntities = world.Citizens.Entities;
        grid.RebuildCitizens(world, cEntities);

        const float minPairSq = CitizenMinPairDist * CitizenMinPairDist;
        const float doorSq = DoorwayExemptDist * DoorwayExemptDist;

        for (int ok = 0; ok < grid.OutdoorCount; ok++)
        {
            int ci = grid.OutdoorList[ok];
            EntityId cid = cEntities[ci];
            EntityId homeEnt = EntityId.None;
            EntityId workEnt = EntityId.None;
            EntityId hospEnt = EntityId.None;
            EntityId purgeEnt = EntityId.None;
            EntityId haulEnt = EntityId.None;
            EntityId goalEnt = EntityId.None;
            if (world.CitizenRoutines.Has(cid))
            {
                ref readonly CitizenRoutineComponent rc = ref world.CitizenRoutines.GetRef(cid);
                homeEnt = rc.HomeEntity;
                workEnt = rc.WorkplaceEntity;
                hospEnt = rc.HospitalEntity;
                purgeEnt = rc.PurgeTargetEntity;
                haulEnt = rc.HaulTargetEntity;
                goalEnt = rc.Phase switch
                {
                    RoutinePhase.CommutingToWork => workEnt,
                    RoutinePhase.CommutingHome or RoutinePhase.SeekingShelter => homeEnt,
                    RoutinePhase.PurgingColdCrank => purgeEnt,
                    RoutinePhase.HaulingCargo => haulEnt,
                    _ => EntityId.None,
                };
            }

            ref SimTransform2D ct = ref world.Transforms.GetRef(cid);

            // 3a. Solid building AABBs via spatial hash (doorway-exempt)
            int bMinCx = (int)MathF.Floor(ct.CurrX - CitizenRadius) >> 2;
            int bMaxCx = (int)MathF.Floor(ct.CurrX + CitizenRadius) >> 2;
            int bMinCz = (int)MathF.Floor(ct.CurrY - CitizenRadius) >> 2;
            int bMaxCz = (int)MathF.Floor(ct.CurrY + CitizenRadius) >> 2;
            int stamp = grid.NextStamp();

            for (int cz = bMinCz; cz <= bMaxCz; cz++)
            {
                for (int cx = bMinCx; cx <= bMaxCx; cx++)
                {
                    int entry = grid.BldHead[SpatialCollisionGrid.HashBld(cx, cz)];
                    while (entry != -1)
                    {
                        int si = grid.BldNodeIdx[entry];
                        if (grid.BldStamp[si] != stamp)
                        {
                            grid.BldStamp[si] = stamp;
                            EntityId bid = grid.SolidEnt[si];
                            float bx = grid.SolidCx[si];
                            float bz = grid.SolidCz[si];
                            if (bid == homeEnt || bid == workEnt || bid == hospEnt || bid == purgeEnt || bid == haulEnt ||
                                grid.SolidDef[si] == (ushort)VisualKind.BuildingCanteen ||
                                grid.SolidDef[si] == (ushort)VisualKind.BuildingTrainStation)
                            {
                                float hdx = ct.CurrX - bx;
                                float hdz = ct.CurrY - bz;
                                if ((hdx * hdx) + (hdz * hdz) <= doorSq)
                                {
                                    entry = grid.BldNodeNext[entry];
                                    continue;
                                }
                            }

                            float mvx = ct.CurrX - ct.PrevX;
                            float mvz = ct.CurrY - ct.PrevY;
                            if (ResolveCircleVsAabb(grid, ref ct.CurrX, ref ct.CurrY, CitizenRadius, bx, bz, grid.SolidHw[si], grid.SolidHd[si], out float nx, out float nz))
                            {
                                float mvLen = MathF.Sqrt((mvx * mvx) + (mvz * mvz));
                                if (mvLen > 0.0001f)
                                {
                                    float gx = mvx / mvLen;
                                    float gz = mvz / mvLen;
                                    bool hasGoal = goalEnt.IsValid && world.Transforms.Has(goalEnt);
                                    float goalX = 0f, goalZ = 0f;
                                    if (hasGoal)
                                    {
                                        ref readonly SimTransform2D goalTr = ref world.Transforms.GetRef(goalEnt);
                                        goalX = goalTr.CurrX;
                                        goalZ = goalTr.CurrY;
                                        float gdx = goalX - ct.CurrX;
                                        float gdz = goalZ - ct.CurrY;
                                        float gLen = MathF.Sqrt((gdx * gdx) + (gdz * gdz));
                                        if (gLen > 0.01f)
                                        {
                                            gx = gdx / gLen;
                                            gz = gdz / gLen;
                                        }
                                    }

                                    float tx = -nz;
                                    float tz = nx;
                                    float cosDot = (gx * tx) + (gz * tz);
                                    float slideDir;
                                    if (MathF.Abs(cosDot) >= 0.12f)
                                    {
                                        slideDir = cosDot >= 0f ? 1f : -1f;
                                    }
                                    else if (hasGoal)
                                    {
                                        float posX = bx + (tx * (grid.SolidHw[si] + 0.5f));
                                        float posZ = bz + (tz * (grid.SolidHd[si] + 0.5f));
                                        float negX = bx - (tx * (grid.SolidHw[si] + 0.5f));
                                        float negZ = bz - (tz * (grid.SolidHd[si] + 0.5f));
                                        float dPos = ((goalX - posX) * (goalX - posX)) + ((goalZ - posZ) * (goalZ - posZ));
                                        float dNeg = ((goalX - negX) * (goalX - negX)) + ((goalZ - negZ) * (goalZ - negZ));
                                        slideDir = dPos <= dNeg ? 1f : -1f;
                                    }
                                    else
                                    {
                                        float side = ((ct.CurrX - bx) * tx) + ((ct.CurrY - bz) * tz);
                                        slideDir = side >= 0f ? 1f : -1f;
                                    }

                                    float slideStep = MathF.Max(0.18f, mvLen * 0.95f);
                                    ct.CurrX += tx * slideDir * slideStep;
                                    ct.CurrY += tz * slideDir * slideStep;
                                }
                            }
                        }
                        entry = grid.BldNodeNext[entry];
                    }
                }
            }

            // 3b. Vehicles displace outdoor citizens via spatial hash
            int vcx = (int)MathF.Floor(ct.CurrX) >> 2;
            int vcz = (int)MathF.Floor(ct.CurrY) >> 2;
            for (int dz = -1; dz <= 1; dz++)
            {
                for (int dx = -1; dx <= 1; dx++)
                {
                    int vi = grid.VehHead[SpatialCollisionGrid.HashVeh(vcx + dx, vcz + dz)];
                    while (vi != -1)
                    {
                        if (grid.VehMobile[vi] != 0)
                        {
                            ref readonly SimTransform2D vt = ref world.Transforms.GetRef(vEntities[vi]);
                            float minDist = CitizenRadius + grid.VehRadius[vi];
                            float ddx = ct.CurrX - vt.CurrX;
                            float ddz = ct.CurrY - vt.CurrY;
                            float distSq = (ddx * ddx) + (ddz * ddz);
                            if (distSq < minDist * minDist)
                            {
                                float nx = 1f, nz = 0f;
                                if (distSq > 0.0001f)
                                {
                                    float dist = MathF.Sqrt(distSq);
                                    nx = ddx / dist;
                                    nz = ddz / dist;
                                }
                                float candX = vt.CurrX + nx * minDist;
                                float candZ = vt.CurrY + nz * minDist;
                                if (grid.IsPointBlocked(candX, candZ, CitizenRadius))
                                {
                                    float tx = -nz, tz = nx;
                                    float sideAX = vt.CurrX + tx * minDist;
                                    float sideAZ = vt.CurrY + tz * minDist;
                                    float sideBX = vt.CurrX - tx * minDist;
                                    float sideBZ = vt.CurrY - tz * minDist;
                                    if (!grid.IsPointBlocked(sideAX, sideAZ, CitizenRadius)) { candX = sideAX; candZ = sideAZ; }
                                    else if (!grid.IsPointBlocked(sideBX, sideBZ, CitizenRadius)) { candX = sideBX; candZ = sideBZ; }
                                }
                                ct.CurrX = candX;
                                ct.CurrY = candZ;
                            }
                        }
                        vi = grid.VehNext[vi];
                    }
                }
            }
        }

        // Rebuild citizen buckets after building/vehicle deflection, then 3c outdoor crowd separation in O(C)!
        // Hard per-citizen neighbor check cap (32) bounds adversarial single-tile crowd pileups to O(C).
        const int maxCrowdChecksPerCitizen = 32;
        grid.RebuildCitizens(world, cEntities);
        for (int ok = 0; ok < grid.OutdoorCount; ok++)
        {
            int i = grid.OutdoorList[ok];
            ref SimTransform2D trA = ref world.Transforms.GetRef(cEntities[i]);
            int cx = (int)MathF.Floor(trA.CurrX);
            int cz = (int)MathF.Floor(trA.CurrY);
            int checkedNeighbors = 0;

            for (int dz = -1; dz <= 1 && checkedNeighbors < maxCrowdChecksPerCitizen; dz++)
            {
                for (int dx = -1; dx <= 1 && checkedNeighbors < maxCrowdChecksPerCitizen; dx++)
                {
                    int j = grid.CitHead[SpatialCollisionGrid.HashCit(cx + dx, cz + dz)];
                    while (j != -1 && checkedNeighbors < maxCrowdChecksPerCitizen)
                    {
                        if (j > i)
                        {
                            checkedNeighbors++;
                            ref SimTransform2D trB = ref world.Transforms.GetRef(cEntities[j]);
                            float ddx = trB.CurrX - trA.CurrX;
                            float ddz = trB.CurrY - trA.CurrY;
                            float distSq = (ddx * ddx) + (ddz * ddz);
                            if (distSq < minPairSq)
                            {
                                float nx, nz, overlap;
                                if (distSq > 0.0001f)
                                {
                                    float dist = MathF.Sqrt(distSq);
                                    nx = ddx / dist;
                                    nz = ddz / dist;
                                    overlap = CitizenMinPairDist - dist;
                                }
                                else
                                {
                                    nx = 1f;
                                    nz = 0f;
                                    overlap = CitizenMinPairDist;
                                }

                                float push = overlap * 0.35f;
                                trA.CurrX -= nx * push;
                                trA.CurrY -= nz * push;
                                trB.CurrX += nx * push;
                                trB.CurrY += nz * push;
                            }
                        }
                        j = grid.CitNext[j];
                    }
                }
            }
        }

        // Final solid-building clamp so crowd separation never shoves citizens through unrelated walls,
        // while keeping the same doorway exemption as Pass 3a so workers/engineers/trainees can enter targets.
        for (int ok = 0; ok < grid.OutdoorCount; ok++)
        {
            int ci = grid.OutdoorList[ok];
            EntityId cid = cEntities[ci];
            EntityId homeEnt = EntityId.None;
            EntityId workEnt = EntityId.None;
            EntityId hospEnt = EntityId.None;
            EntityId purgeEnt = EntityId.None;
            EntityId haulEnt = EntityId.None;
            if (world.CitizenRoutines.Has(cid))
            {
                ref readonly CitizenRoutineComponent rc = ref world.CitizenRoutines.GetRef(cid);
                homeEnt = rc.HomeEntity;
                workEnt = rc.WorkplaceEntity;
                hospEnt = rc.HospitalEntity;
                purgeEnt = rc.PurgeTargetEntity;
                haulEnt = rc.HaulTargetEntity;
            }
            ref SimTransform2D ct = ref world.Transforms.GetRef(cid);
            int bMinCx = (int)MathF.Floor(ct.CurrX - CitizenRadius) >> 2;
            int bMaxCx = (int)MathF.Floor(ct.CurrX + CitizenRadius) >> 2;
            int bMinCz = (int)MathF.Floor(ct.CurrY - CitizenRadius) >> 2;
            int bMaxCz = (int)MathF.Floor(ct.CurrY + CitizenRadius) >> 2;
            int stamp = grid.NextStamp();
            for (int cz = bMinCz; cz <= bMaxCz; cz++)
            {
                for (int cx = bMinCx; cx <= bMaxCx; cx++)
                {
                    int entry = grid.BldHead[SpatialCollisionGrid.HashBld(cx, cz)];
                    while (entry != -1)
                    {
                        int si = grid.BldNodeIdx[entry];
                        if (grid.BldStamp[si] != stamp)
                        {
                            grid.BldStamp[si] = stamp;
                            EntityId bid = grid.SolidEnt[si];
                            float bx = grid.SolidCx[si];
                            float bz = grid.SolidCz[si];
                            if (grid.SolidDef[si] == (ushort)VisualKind.BuildingTrainStation ||
                                grid.SolidDef[si] == (ushort)VisualKind.BuildingCanteen)
                            {
                                float hdx = ct.CurrX - bx;
                                float hdz = ct.CurrY - bz;
                                if ((hdx * hdx) + (hdz * hdz) <= doorSq)
                                {
                                    entry = grid.BldNodeNext[entry];
                                    continue;
                                }
                            }
                            if (bid == homeEnt || bid == workEnt || bid == hospEnt || bid == purgeEnt || bid == haulEnt)
                            {
                                float hdx = ct.CurrX - bx;
                                float hdz = ct.CurrY - bz;
                                if ((hdx * hdx) + (hdz * hdz) <= doorSq)
                                {
                                    entry = grid.BldNodeNext[entry];
                                    continue;
                                }
                            }
                            ResolveCircleVsAabb(grid, ref ct.CurrX, ref ct.CurrY, CitizenRadius, bx, bz, grid.SolidHw[si], grid.SolidHd[si], out _, out _);
                        }
                        entry = grid.BldNodeNext[entry];
                    }
                }
            }
            // Clamp outdoor citizens out of impassable ice ridges (TerrainKind == 1).
            if (world.Chunks.GetSurfaceAt((int)MathF.Floor(ct.CurrX), (int)MathF.Floor(ct.CurrY)).TerrainKind == 1 &&
                world.Chunks.GetSurfaceAt((int)MathF.Floor(ct.PrevX), (int)MathF.Floor(ct.PrevY)).TerrainKind != 1)
            {
                ct.CurrX = ct.PrevX;
                ct.CurrY = ct.PrevY;
            }
        }
    }

    public static bool IsPointBlockedByBuilding(SimulationWorld world, float x, float z, float radius = 0.25f)
    {
        world.CollisionGrid.EnsureSolidBuildings(world);
        return world.CollisionGrid.IsPointBlocked(x, z, radius);
    }

    public static bool CircleIntersectsAabb(float cx, float cz, float r, float bx, float bz, float hw, float hd)
    {
        float clampedX = Math.Clamp(cx, bx - hw, bx + hw);
        float clampedZ = Math.Clamp(cz, bz - hd, bz + hd);
        float dx = cx - clampedX;
        float dz = cz - clampedZ;
        return ((dx * dx) + (dz * dz)) < (r * r);
    }

    private static bool ResolveCircleVsAabb(
        SpatialCollisionGrid grid,
        ref float cx,
        ref float cz,
        float r,
        float bx,
        float bz,
        float hw,
        float hd,
        out float nx,
        out float nz)
    {
        float clampedX = Math.Clamp(cx, bx - hw, bx + hw);
        float clampedZ = Math.Clamp(cz, bz - hd, bz + hd);
        float dx = cx - clampedX;
        float dz = cz - clampedZ;
        float distSq = (dx * dx) + (dz * dz);

        if (distSq >= r * r)
        {
            nx = 0f;
            nz = 0f;
            return false;
        }

        if (distSq > 0.00001f)
        {
            float dist = MathF.Sqrt(distSq);
            nx = dx / dist;
            nz = dz / dist;
            float push = (r + 0.002f) - dist;
            cx += nx * push;
            cz += nz * push;
            return true;
        }

        float penLeft = MathF.Abs(cx - (bx - hw));
        float penRight = MathF.Abs((bx + hw) - cx);
        float penTop = MathF.Abs(cz - (bz - hd));
        float penBot = MathF.Abs((bz + hd) - cz);

        float exLeft = bx - hw - r - 0.002f;
        float exRight = bx + hw + r + 0.002f;
        float exTop = bz - hd - r - 0.002f;
        float exBot = bz + hd + r + 0.002f;

        float bestPen = float.MaxValue;
        float bestX = exLeft;
        float bestZ = cz;
        float bestNx = -1f;
        float bestNz = 0f;
        bool foundClear = false;

        void TryExit(float pen, float tx, float tz, float tnx, float tnz)
        {
            bool clear = !grid.IsPointBlocked(tx, tz, r);
            if ((clear && !foundClear) || (clear == foundClear && pen < bestPen))
            {
                foundClear = clear;
                bestPen = pen;
                bestX = tx;
                bestZ = tz;
                bestNx = tnx;
                bestNz = tnz;
            }
        }

        TryExit(penLeft, exLeft, cz, -1f, 0f);
        TryExit(penRight, exRight, cz, 1f, 0f);
        TryExit(penTop, cx, exTop, 0f, -1f);
        TryExit(penBot, cx, exBot, 0f, 1f);

        cx = bestX;
        cz = bestZ;
        nx = bestNx;
        nz = bestNz;
        return true;
    }
}
