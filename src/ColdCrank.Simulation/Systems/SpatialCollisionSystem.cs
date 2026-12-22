using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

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
        if (world.IsM1Enabled)
        {
            float cost = BuildingCatalog.Get((VisualKind)defId).SteelCost;
            if (world.Economy.Steel < cost)
            {
                return false;
            }
        }

        bool aLin = IsLinearInfra(defId);
        GetBuildingHalfExtents(defId, out float hwA, out float hdA);
        float cxA = tileX + 0.5f;
        float czA = tileY + 0.5f;

        // 1. Building-vs-Building Square AABB + minimum grid clearance check
        ReadOnlySpan<EntityId> entities = world.Buildings.Entities;
        Span<BuildingComponent> bData = world.Buildings.Data;
        for (int i = 0; i < entities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(entities[i]);
            ushort otherDef = bData[i].DefId;
            bool bLin = IsLinearInfra(otherDef);
            int minClearance = (aLin && bLin) ? 1 : (aLin || bLin) ? 2 : 5;
            int dx = Math.Abs((int)tr.CurrX - tileX);
            int dy = Math.Abs((int)tr.CurrY - tileY);
            if (Math.Max(dx, dy) <= minClearance)
            {
                return false;
            }

            if (!aLin && !bLin && otherDef != (ushort)VisualKind.BuildingRailTrack)
            {
                GetBuildingHalfExtents(otherDef, out float hwB, out float hdB);
                float bx = tr.CurrX + 0.5f;
                float bz = tr.CurrY + 0.5f;
                if (MathF.Abs(bx - cxA) < (hwA + hwB + 0.50f) && MathF.Abs(bz - czA) < (hdA + hdB + 0.50f))
                {
                    return false;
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
                            return false;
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
                    return false;
                }
            }
        }

        return true;
    }

    public static void ResolveAll(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> bData = world.Buildings.Data;
        ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
        Span<VehicleComponent> vData = world.Vehicles.Data;

        // Pass 1: Vehicle-vs-Building Circle-vs-AABB resolution + deterministic wall sliding
        for (int vi = 0; vi < vEntities.Length; vi++)
        {
            EntityId vid = vEntities[vi];
            if (IsRailOrStaticVehicle(world, vid)) continue;
            ref SimTransform2D vt = ref world.Transforms.GetRef(vid);
            float vr = GetVehicleRadius(world, vid);

            for (int bi = 0; bi < bEntities.Length; bi++)
            {
                ushort defId = bData[bi].DefId;
                if (defId == (ushort)VisualKind.BuildingRailTrack
                    || defId == (ushort)VisualKind.BuildingTrainStation
                    || defId == (ushort)VisualKind.BuildingPipe
                    || defId == (ushort)VisualKind.BuildingHeatedPipe
                    || defId == (ushort)VisualKind.BuildingValve
                    || defId == (ushort)VisualKind.BuildingRuined)
                {
                    continue;
                }

                GetBuildingHalfExtents(defId, out float hw, out float hd);
                if (hw <= 0.01f || hd <= 0.01f) continue;

                EntityId bid = bEntities[bi];
                if (bid == vData[vi].HomeGarage) continue; // Allow Snowplow to drive cleanly out of its own garage bay!
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bid);
                float bx = bt.CurrX + 0.5f;
                float bz = bt.CurrY + 0.5f;

                if (ResolveCircleVsAabb(world, ref vt.CurrX, ref vt.CurrY, vr, bx, bz, hw, hd, out float nx, out float nz))
                {
                    // Gentle deterministic tangential wall-slide toward target so Snowplows & Tanks glide around corners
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

        // Pass 2: Vehicle-vs-Vehicle Circle-vs-Circle (2 symmetric relaxation passes)
        for (int pass = 0; pass < 2; pass++)
        {
            for (int i = 0; i < vEntities.Length; i++)
            {
                EntityId idA = vEntities[i];
                if (IsRailOrStaticVehicle(world, idA)) continue;
                ref SimTransform2D trA = ref world.Transforms.GetRef(idA);
                float rA = GetVehicleRadius(world, idA);

                for (int j = i + 1; j < vEntities.Length; j++)
                {
                    EntityId idB = vEntities[j];
                    if (IsRailOrStaticVehicle(world, idB)) continue;
                    ref SimTransform2D trB = ref world.Transforms.GetRef(idB);
                    float rB = GetVehicleRadius(world, idB);

                    float dx = trB.CurrX - trA.CurrX;
                    float dz = trB.CurrY - trA.CurrY;
                    float minDist = rA + rB;
                    float distSq = (dx * dx) + (dz * dz);
                    if (distSq >= minDist * minDist) continue;

                    float nx, nz, overlap;
                    if (distSq > 0.0001f)
                    {
                        float dist = MathF.Sqrt(distSq);
                        nx = dx / dist;
                        nz = dz / dist;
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
        }

        // Pass 2b: Lightweight solid-building clamp (no wall-slide) so Pass 2 never pushes a vehicle back inside a building AABB
        for (int vi = 0; vi < vEntities.Length; vi++)
        {
            EntityId vid = vEntities[vi];
            if (IsRailOrStaticVehicle(world, vid)) continue;
            ref SimTransform2D vt = ref world.Transforms.GetRef(vid);
            float vr = GetVehicleRadius(world, vid);

            for (int bi = 0; bi < bEntities.Length; bi++)
            {
                ushort defId = bData[bi].DefId;
                if (defId == (ushort)VisualKind.BuildingRailTrack
                    || defId == (ushort)VisualKind.BuildingTrainStation
                    || defId == (ushort)VisualKind.BuildingPipe
                    || defId == (ushort)VisualKind.BuildingHeatedPipe
                    || defId == (ushort)VisualKind.BuildingValve
                    || defId == (ushort)VisualKind.BuildingRuined)
                {
                    continue;
                }

                GetBuildingHalfExtents(defId, out float hw, out float hd);
                if (hw <= 0.01f || hd <= 0.01f) continue;

                EntityId bid = bEntities[bi];
                if (bid == vData[vi].HomeGarage) continue;
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bid);
                ResolveCircleVsAabb(world, ref vt.CurrX, ref vt.CurrY, vr, bt.CurrX + 0.5f, bt.CurrY + 0.5f, hw, hd, out _, out _);
            }
        }

        // Pass 3: Citizen-vs-Building (doorway-exempt), Citizen-vs-Vehicle, & gentle crowd separation
        ReadOnlySpan<EntityId> cEntities = world.Citizens.Entities;
        for (int ci = 0; ci < cEntities.Length; ci++)
        {
            EntityId cid = cEntities[ci];
            EntityId homeEnt = EntityId.None;
            EntityId workEnt = EntityId.None;
            EntityId hospEnt = EntityId.None;
            EntityId purgeEnt = EntityId.None;
            EntityId goalEnt = EntityId.None;
            if (world.CitizenRoutines.Has(cid))
            {
                ref readonly CitizenRoutineComponent rc = ref world.CitizenRoutines.GetRef(cid);
                if (rc.Phase is RoutinePhase.AtHome or RoutinePhase.Working or RoutinePhase.Hospitalized)
                {
                    continue;
                }
                homeEnt = rc.HomeEntity;
                workEnt = rc.WorkplaceEntity;
                hospEnt = rc.HospitalEntity;
                purgeEnt = rc.PurgeTargetEntity;
                goalEnt = rc.Phase switch
                {
                    RoutinePhase.CommutingToWork => workEnt,
                    RoutinePhase.CommutingHome or RoutinePhase.SeekingShelter => homeEnt,
                    RoutinePhase.PurgingColdCrank => purgeEnt,
                    _ => EntityId.None,
                };
            }

            ref SimTransform2D ct = ref world.Transforms.GetRef(cid);

            // 3a. Solid building AABBs (doorway-exempt for citizen's destinations + deterministic goal-directed wall-slide!)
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

                EntityId bid = bEntities[bi];
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bid);
                float bx = bt.CurrX + 0.5f;
                float bz = bt.CurrY + 0.5f;

                if (bid == homeEnt || bid == workEnt || bid == hospEnt || bid == purgeEnt || defId == (ushort)VisualKind.BuildingCanteen)
                {
                    float hdx = ct.CurrX - bx;
                    float hdz = ct.CurrY - bz;
                    if ((hdx * hdx) + (hdz * hdz) <= DoorwayExemptDist * DoorwayExemptDist)
                    {
                        continue;
                    }
                }

                GetBuildingHalfExtents(defId, out float hw, out float hd);
                if (hw <= 0.01f || hd <= 0.01f) continue;
                float mvx = ct.CurrX - ct.PrevX;
                float mvz = ct.CurrY - ct.PrevY;
                if (ResolveCircleVsAabb(world, ref ct.CurrX, ref ct.CurrY, CitizenRadius, bx, bz, hw, hd, out float nx, out float nz))
                {
                    float mvLen = MathF.Sqrt((mvx * mvx) + (mvz * mvz));
                    if (mvLen <= 0.0001f) continue;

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
                        float posX = bx + (tx * (hw + 0.5f));
                        float posZ = bz + (tz * (hd + 0.5f));
                        float negX = bx - (tx * (hw + 0.5f));
                        float negZ = bz - (tz * (hd + 0.5f));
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

            // 3b. Vehicles displace outdoor citizens cleanly out of tread path (tangential fallback if blocked by a building wall!)
            for (int vi = 0; vi < vEntities.Length; vi++)
            {
                EntityId vid = vEntities[vi];
                if (IsRailOrStaticVehicle(world, vid)) continue;
                ref readonly SimTransform2D vt = ref world.Transforms.GetRef(vid);
                float minDist = CitizenRadius + GetVehicleRadius(world, vid);
                float dx = ct.CurrX - vt.CurrX;
                float dz = ct.CurrY - vt.CurrY;
                float distSq = (dx * dx) + (dz * dz);
                if (distSq >= minDist * minDist) continue;
                float nx = 1f, nz = 0f;
                if (distSq > 0.0001f)
                {
                    float dist = MathF.Sqrt(distSq);
                    nx = dx / dist;
                    nz = dz / dist;
                }
                float candX = vt.CurrX + nx * minDist;
                float candZ = vt.CurrY + nz * minDist;
                if (IsPointBlockedByBuilding(world, candX, candZ, CitizenRadius))
                {
                    float tx = -nz, tz = nx;
                    float sideAX = vt.CurrX + tx * minDist;
                    float sideAZ = vt.CurrY + tz * minDist;
                    float sideBX = vt.CurrX - tx * minDist;
                    float sideBZ = vt.CurrY - tz * minDist;
                    if (!IsPointBlockedByBuilding(world, sideAX, sideAZ, CitizenRadius)) { candX = sideAX; candZ = sideAZ; }
                    else if (!IsPointBlockedByBuilding(world, sideBX, sideBZ, CitizenRadius)) { candX = sideBX; candZ = sideBZ; }
                }
                ct.CurrX = candX;
                ct.CurrY = candZ;
            }
        }

        // 3c. Gentle deterministic outdoor citizen crowd separation
        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId idA = cEntities[i];
            if (world.CitizenRoutines.Has(idA)
                && world.CitizenRoutines.GetRef(idA).Phase is RoutinePhase.AtHome or RoutinePhase.Working or RoutinePhase.Hospitalized)
            {
                continue;
            }
            ref SimTransform2D trA = ref world.Transforms.GetRef(idA);

            for (int j = i + 1; j < cEntities.Length; j++)
            {
                EntityId idB = cEntities[j];
                if (world.CitizenRoutines.Has(idB)
                    && world.CitizenRoutines.GetRef(idB).Phase is RoutinePhase.AtHome or RoutinePhase.Working or RoutinePhase.Hospitalized)
                {
                    continue;
                }
                ref SimTransform2D trB = ref world.Transforms.GetRef(idB);
                float dx = trB.CurrX - trA.CurrX;
                float dz = trB.CurrY - trA.CurrY;
                float distSq = (dx * dx) + (dz * dz);
                if (distSq >= CitizenMinPairDist * CitizenMinPairDist) continue;

                float nx, nz, overlap;
                if (distSq > 0.0001f)
                {
                    float dist = MathF.Sqrt(distSq);
                    nx = dx / dist;
                    nz = dz / dist;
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
    }

    public static bool IsPointBlockedByBuilding(SimulationWorld world, float x, float z, float radius = 0.25f)
    {
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> bData = world.Buildings.Data;
        for (int bi = 0; bi < bEntities.Length; bi++)
        {
            ushort defId = bData[bi].DefId;
            if (defId == (ushort)VisualKind.BuildingRailTrack
                || defId == (ushort)VisualKind.BuildingTrainStation
                || defId == (ushort)VisualKind.BuildingPipe
                || defId == (ushort)VisualKind.BuildingHeatedPipe
                || defId == (ushort)VisualKind.BuildingValve
                || defId == (ushort)VisualKind.BuildingRuined)
            {
                continue;
            }

            GetBuildingHalfExtents(defId, out float hw, out float hd);
            if (hw <= 0.01f || hd <= 0.01f) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[bi]);
            if (CircleIntersectsAabb(x, z, radius, bt.CurrX + 0.5f, bt.CurrY + 0.5f, hw, hd))
            {
                return true;
            }
        }
        return false;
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
        SimulationWorld world,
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

        // Circle center lies inside AABB: prefer the shallowest exit that is not wedged inside a neighboring building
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
            bool clear = !IsPointBlockedByBuilding(world, tx, tz, r);
            if (clear && !foundClear || (clear == foundClear && pen < bestPen))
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
