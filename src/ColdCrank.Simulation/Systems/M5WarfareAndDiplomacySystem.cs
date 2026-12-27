using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

/// <summary>
/// Milestone 5 Tier 3 warfare, Armored Trains &amp; rail sabotage symmetry, Artillery blind
/// Radar-blip barrage, all 3 Rival archetypes, outpost interdiction capture, pragmatic physical
/// diplomacy convoys, and Rival x Rival living-world skirmishes (docs/06 &amp; docs/09).
/// Only runs when world.IsM5Enabled is true so M0a-M3 parity hashes stay bit-exact.
/// </summary>
public static class M5WarfareAndDiplomacySystem
{
    public static bool AreFactionsHostile(SimulationWorld world, byte a, byte b)
    {
        if (a == b) return false;
        if (!world.IsM5Enabled) return true;

        if (a == 0 && b is >= 1 and <= 3)
        {
            DiplomacyStatus st = world.FactionDiplomacy[b].Status;
            return st == DiplomacyStatus.Hostile;
        }
        if (b == 0 && a is >= 1 and <= 3)
        {
            DiplomacyStatus st = world.FactionDiplomacy[a].Status;
            return st == DiplomacyStatus.Hostile;
        }
        // Rivals remain mutually hostile (living world: Nomads vs Trench vs Consortium!).
        return true;
    }

    public static void Step(SimulationWorld world, float dt)
    {
        StepDiplomacyTimers(world, dt);
        StepArmoredTrains(world, dt);
        StepArtillery(world, dt);
        StepDiplomaticConvoys(world, dt);
        StepRivalOutposts(world, dt);
    }

    private static void StepDiplomacyTimers(SimulationWorld world, float dt)
    {
        for (int f = 1; f <= 3; f++)
        {
            ref FactionDiplomacyState d = ref world.FactionDiplomacy[f];
            if (d.CooldownSeconds > 0f)
            {
                d.CooldownSeconds = MathF.Max(0f, d.CooldownSeconds - dt);
            }
            if (d.Status is DiplomacyStatus.Truce or DiplomacyStatus.Trade)
            {
                d.TruceRemainingSeconds = MathF.Max(0f, d.TruceRemainingSeconds - dt);
                if (d.TruceRemainingSeconds <= 0f)
                {
                    d.Status = DiplomacyStatus.Hostile;
                }
            }
        }
    }

    private static bool IsOperationalRailAt(SimulationWorld world, int tileX, int tileY)
    {
        return world.IsOperationalRailAt(tileX, tileY);
    }

    private static void TryRefuelTrainFromAdjacentSupply(
        SimulationWorld world, byte factionId, float tx, float ty, ref VehicleComponent v, float dt)
    {
        if (v.Fuel >= v.MaxFuel - 0.01f) return;
        const float maxRangeSq = 4.5f * 4.5f;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length && v.Fuel < v.MaxFuel - 0.01f; i++)
        {
            ref readonly BuildingComponent b = ref buildings[i];
            if (b.FactionId != factionId || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (b.DefId is not (
                (ushort)VisualKind.BuildingTrainStation or
                (ushort)VisualKind.BuildingReserveTank or
                (ushort)VisualKind.BuildingRefinery or
                (ushort)VisualKind.BuildingAdditiveRefinery))
            {
                continue;
            }
            EntityId bid = bEntities[i];
            if (!world.DieselReservoirs.Has(bid)) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bid);
            float dx = bt.CurrX - tx;
            float dy = bt.CurrY - ty;
            if ((dx * dx) + (dy * dy) > maxRangeSq) continue;

            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(bid);
            if (res.CurrentVolume <= 0.1f) continue;
            float prevFuel = v.Fuel;
            float take = MathF.Min(v.MaxFuel - v.Fuel, MathF.Min(res.CurrentVolume, 12f * dt));
            v.Fuel += take;
            res.CurrentVolume -= take;
            if (prevFuel <= 0.05f || take >= prevFuel)
            {
                v.FuelType = res.Fluid;
            }
        }
    }

    private static void TransferTrainSteelCargo(SimulationWorld world, ref ArmoredTrainComponent train, float tx, float ty)
    {
        if (train.FactionId != 0) return;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        const float loadRangeSq = 12f * 12f;
        const float unloadRangeSq = 6f * 6f;

        for (int i = 0; i < bEntities.Length; i++)
        {
            ref BuildingComponent b = ref buildings[i];
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (b.DefId == (ushort)VisualKind.BuildingSteelFoundry && b.OutputBuffer > 0.01f && train.CargoSteel < 40f)
            {
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
                float dx = bt.CurrX - tx;
                float dy = bt.CurrY - ty;
                if ((dx * dx) + (dy * dy) <= loadRangeSq)
                {
                    float take = MathF.Min(40f - train.CargoSteel, b.OutputBuffer);
                    b.OutputBuffer -= take;
                    train.CargoSteel += take;
                }
            }
            else if (b.DefId == (ushort)VisualKind.BuildingTrainStation && train.CargoSteel > 0.01f)
            {
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
                float dx = bt.CurrX - tx;
                float dy = bt.CurrY - ty;
                if ((dx * dx) + (dy * dy) <= unloadRangeSq)
                {
                    world.Economy.Steel += train.CargoSteel;
                    world.Economy.TotalSteelProduced += train.CargoSteel;
                    world.TotalTrainCargoDelivered += train.CargoSteel;
                    train.CargoSteel = 0f;
                }
            }
        }
    }

    private static bool IsNearPhysicalAmmoSupply(SimulationWorld world, byte factionId, float ax, float ay, float radius)
    {
        float rSq = radius * radius;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            ref readonly BuildingComponent b = ref buildings[i];
            if (b.FactionId != factionId || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (b.DefId is not (
                (ushort)VisualKind.BuildingAmmoFactory or
                (ushort)VisualKind.BuildingExpeditionCore or
                (ushort)VisualKind.BuildingTrainStation))
            {
                continue;
            }
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            float dx = bt.CurrX - ax;
            float dy = bt.CurrY - ay;
            if ((dx * dx) + (dy * dy) <= rSq) return true;
        }

        ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
        Span<VehicleComponent> vehs = world.Vehicles.Data;
        for (int i = 0; i < vEntities.Length; i++)
        {
            EntityId vid = vEntities[i];
            if (vehs[i].EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified) continue;
            if (!world.CombatUnits.Has(vid)) continue;
            ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(vid);
            if (cu.FactionId != factionId || cu.CurrentHp <= 0f || cu.IsMilitarySelectable == 0) continue;
            if (world.ArmoredTrains.Has(vid) || world.Artilleries.Has(vid)) continue;
            if (world.M5UnitKinds.Has(vid) && world.M5UnitKinds.GetRef(vid).Kind != VisualKind.VehicleHalfTrack) continue;
            ref readonly SimTransform2D vt = ref world.Transforms.GetRef(vid);
            float dx = vt.CurrX - ax;
            float dy = vt.CurrY - ay;
            if ((dx * dx) + (dy * dy) <= rSq) return true;
        }
        return false;
    }

    private static void StepArmoredTrains(SimulationWorld world, float dt)
    {
        ThermalTier tier = ClimateState.ClassifyTemp(world.AmbientTempC);
        ReadOnlySpan<EntityId> entities = world.ArmoredTrains.Entities;
        Span<ArmoredTrainComponent> trains = world.ArmoredTrains.Data;

        for (int i = 0; i < entities.Length; i++)
        {
            EntityId tid = entities[i];
            ref ArmoredTrainComponent train = ref trains[i];
            if (!world.Transforms.Has(tid) || !world.Vehicles.Has(tid)) continue;
            if (world.CombatUnits.Has(tid) && world.CombatUnits.GetRef(tid).CurrentHp <= 0f) continue;

            ref SimTransform2D tr = ref world.Transforms.GetRef(tid);
            ref VehicleComponent v = ref world.Vehicles.GetRef(tid);

            // Symmetrical Cold Crank check with IdleWarmToggle & PurgeGraceSeconds respected!
            v.PurgeGraceSeconds = MathF.Max(0f, v.PurgeGraceSeconds - dt);
            if (v.FuelType == FluidType.CommonDiesel && v.PurgeGraceSeconds <= 0f)
            {
                bool gelCond = (v.IdleWarmToggle == 0 && tier >= ThermalTier.IntenseCold && world.AmbientTempC <= -25f) ||
                               (v.IdleWarmToggle != 0 && tier >= ThermalTier.SevereBlizzard);
                if (gelCond)
                {
                    v.IdleSeconds += dt;
                    if (v.IdleSeconds >= 5f)
                    {
                        v.EngineState = ColdCrankState.Gelified;
                        v.Active = 0;
                        continue;
                    }
                }
                else
                {
                    v.IdleSeconds = MathF.Max(0f, v.IdleSeconds - dt);
                    if (v.Fuel > 0.1f) { v.EngineState = ColdCrankState.Running; v.Active = 1; }
                }
            }
            else if (v.Fuel > 0.1f)
            {
                v.EngineState = ColdCrankState.Running;
                v.Active = 1;
            }

            if (v.Fuel <= 0.05f || v.Active == 0) continue;

            float dirX = train.DirX;
            float dirY = train.DirY;
            if (dirX == 0 && dirY == 0)
            {
                dirX = train.Direction >= 0 ? 1f : -1f;
                dirY = 0f;
            }
            float nextX = tr.CurrX + dirX * v.Speed * dt;
            float nextY = tr.CurrY + dirY * v.Speed * dt;
            int curTx = (int)MathF.Floor(tr.CurrX + 0.01f);
            int curTy = (int)MathF.Floor(tr.CurrY + 0.01f);
            int checkTileX = (int)MathF.Floor(nextX + (dirX * 0.65f));
            int checkTileY = (int)MathF.Floor(nextY + (dirY * 0.65f));
            int railY = train.RailY;

            // 2D rail graph: follow straight corridor, turn smoothly on intact corners/junctions, reverse at dead-ends!
            if (dirY == 0 && ((dirX > 0f && nextX >= train.RailMaxX - 0.5f && IsOperationalRailAt(world, (int)MathF.Floor(train.RailMaxX), railY))
                || (dirX < 0f && nextX <= train.RailMinX + 0.5f && IsOperationalRailAt(world, (int)MathF.Floor(train.RailMinX), railY))))
            {
                dirX = -dirX;
                train.DirX = (sbyte)dirX;
                train.DirY = 0;
                train.Direction = (sbyte)dirX;
                nextX = tr.CurrX + dirX * v.Speed * dt;
                checkTileX = (int)MathF.Floor(nextX + (dirX * 0.65f));
                world.AudioEvents.Emit(AudioCueKind.TrainHorn, world.Clock.Tick, tr.CurrX, tr.CurrY, cooldownTicks: 120);
            }

            if (!IsOperationalRailAt(world, checkTileX, checkTileY))
            {
                // Probe perpendicular corner/junction rail tiles at BOTH current tile and tile immediately ahead!
                int pxA = -(int)dirY, pyA = (int)dirX;
                int pxB = (int)dirY, pyB = -(int)dirX;
                int aheadX = checkTileX - (int)dirX;
                int aheadY = checkTileY - (int)dirY;
                if (IsOperationalRailAt(world, aheadX + pxA, aheadY + pyA))
                {
                    tr.CurrX = aheadX; tr.CurrY = aheadY;
                    train.DirX = (sbyte)pxA; train.DirY = (sbyte)pyA;
                    dirX = pxA; dirY = pyA;
                    nextX = aheadX + dirX * v.Speed * dt;
                    nextY = aheadY + dirY * v.Speed * dt;
                    checkTileX = aheadX + pxA; checkTileY = aheadY + pyA;
                }
                else if (IsOperationalRailAt(world, aheadX + pxB, aheadY + pyB))
                {
                    tr.CurrX = aheadX; tr.CurrY = aheadY;
                    train.DirX = (sbyte)pxB; train.DirY = (sbyte)pyB;
                    dirX = pxB; dirY = pyB;
                    nextX = aheadX + dirX * v.Speed * dt;
                    nextY = aheadY + dirY * v.Speed * dt;
                    checkTileX = aheadX + pxB; checkTileY = aheadY + pyB;
                }
                else if (IsOperationalRailAt(world, curTx + pxA, curTy + pyA))
                {
                    train.DirX = (sbyte)pxA; train.DirY = (sbyte)pyA;
                    dirX = pxA; dirY = pyA;
                    nextX = curTx + dirX * v.Speed * dt;
                    nextY = curTy + dirY * v.Speed * dt;
                    checkTileX = curTx + pxA; checkTileY = curTy + pyA;
                }
                else if (IsOperationalRailAt(world, curTx + pxB, curTy + pyB))
                {
                    train.DirX = (sbyte)pxB; train.DirY = (sbyte)pyB;
                    dirX = pxB; dirY = pyB;
                    nextX = curTx + dirX * v.Speed * dt;
                    nextY = curTy + dirY * v.Speed * dt;
                    checkTileX = curTx + pxB; checkTileY = curTy + pyB;
                }
            }

            // If at a vertical dead-end (no intact rail ahead and none behind-corner), auto-reverse cleanly instead of falsely flagging sabotage!
            if (!IsOperationalRailAt(world, checkTileX, checkTileY) && dirY != 0)
            {
                int oppY = -(int)dirY;
                if (IsOperationalRailAt(world, curTx, curTy + oppY))
                {
                    train.DirX = 0;
                    train.DirY = (sbyte)oppY;
                    dirX = 0f;
                    dirY = oppY;
                    nextY = tr.CurrY + dirY * v.Speed * dt;
                    checkTileX = curTx;
                    checkTileY = (int)MathF.Floor(nextY + (dirY * 0.65f));
                }
            }

            // Check rail continuity BEFORE advancing (both player and Consortium trains halt on broken rails!).
            if (!IsOperationalRailAt(world, checkTileX, checkTileY))
            {
                if (train.HaltedByBrokenRail == 0)
                {
                    train.HaltedByBrokenRail = 1;
                    train.HaltedRailTileX = checkTileX;
                    world.M5Milestones.TotalTrainsHalted++;
                    if (train.FactionId != 0)
                    {
                        world.M5Milestones.RailSabotageHaltedTrain = 1;
                    }
                    world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.ArmoredTrainHalted, tid.Raw, checkTileX);
                    world.AudioEvents.Emit(AudioCueKind.TrainHorn, world.Clock.Tick, tr.CurrX, tr.CurrY, cooldownTicks: 90);
                }
                if (MathF.Abs(tr.CurrY - railY) <= 1f)
                {
                    TryRefuelTrainFromAdjacentSupply(world, train.FactionId, tr.CurrX, tr.CurrY, ref v, dt);
                    TransferTrainSteelCargo(world, ref train, tr.CurrX, tr.CurrY);
                }
                continue;
            }

            train.HaltedByBrokenRail = 0;
            tr.CurrX = nextX;
            tr.CurrY = nextY; // Never snap parallel horizontal branches back to initial RailY!
            if (dirX != 0f) train.Direction = dirX > 0f ? (sbyte)1 : (sbyte)-1;
            tr.RotationStep45 = SimMath.QuantizeDirection8(dirX, dirY);
            v.Fuel = MathF.Max(0f, v.Fuel - (0.06f * dt));

            // Physical supply refuel while passing/docked at operational same-faction Station/Tank/Refinery
            TryRefuelTrainFromAdjacentSupply(world, train.FactionId, tr.CurrX, tr.CurrY, ref v, dt);
            TransferTrainSteelCargo(world, ref train, tr.CurrX, tr.CurrY);

            if (train.FactionId == 0)
            {
                world.M5Milestones.ArmoredTrainOperational = 1;
            }
            else
            {
                if (VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY)))
                {
                    world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.ConsortiumTrainInbound, tid.Raw, tr.CurrX);
                }
                // Consortium incendiary weapon occasionally ignites a small Chemical Fire near hostile targets!
                if (train.IsIncendiary != 0 && world.ChemicalFires.Count < 8 && (world.Clock.Tick % 120) == 0)
                {
                    if (HasHostileNear(world, train.FactionId, tr.CurrX, tr.CurrY, 16f))
                    {
                        SpawnIncendiaryFire(world, (int)MathF.Floor(tr.CurrX + 2f), (int)MathF.Floor(tr.CurrY) + 2);
                    }
                }
            }

            // Reverse shuttle direction cleanly at corridor ends (sync both Direction and DirX).
            if (dirY == 0 && tr.CurrX >= train.RailMaxX - 0.5f)
            {
                train.Direction = -1;
                train.DirX = -1;
                world.AudioEvents.Emit(AudioCueKind.TrainHorn, world.Clock.Tick, tr.CurrX, tr.CurrY, cooldownTicks: 120);
            }
            else if (dirY == 0 && tr.CurrX <= train.RailMinX + 0.5f)
            {
                train.Direction = 1;
                train.DirX = 1;
                world.AudioEvents.Emit(AudioCueKind.TrainHorn, world.Clock.Tick, tr.CurrX, tr.CurrY, cooldownTicks: 120);
            }
        }
    }

    private static bool HasHostileNear(SimulationWorld world, byte myFaction, float x, float y, float range)
    {
        float rSq = range * range;
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            if (units[i].CurrentHp <= 0f || !AreFactionsHostile(world, myFaction, units[i].FactionId)) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uEntities[i]);
            float dSq = ((tr.CurrX - x) * (tr.CurrX - x)) + ((tr.CurrY - y) * (tr.CurrY - y));
            if (dSq <= rSq) return true;
        }
        return false;
    }

    private static void SpawnIncendiaryFire(SimulationWorld world, int tx, int ty)
    {
        EntityId fireId = world.Entities.Create();
        world.Transforms.Add(fireId, new SimTransform2D { PrevX = tx, PrevY = ty, CurrX = tx, CurrY = ty });
        world.ChemicalFires.Add(fireId, new ChemicalFireComponent
        {
            RemainingSeconds = 12f,
            InitialSeconds = 12f,
            RadiusTiles = 2,
            SmokeRadiusTiles = 5,
            HeatOutput = 28f,
            SourceDieselVolume = 10f,
        });
        world.HeatEmitters.Add(fireId, new HeatEmitterComponent { HeatOutput = 28f, RadiusTiles = 4, Active = 1 });
        world.Chunks.MarkThermalDirtyInRadius(tx, ty, 4);
        world.Milestones.TotalChemicalFires++;
        world.AudioEvents.Emit(AudioCueKind.ChemicalExplosion, world.Clock.Tick, tx, ty, cooldownTicks: 60);
        world.CombatVfx.Emit(CombatVfxKind.IncendiaryBurst, tx, ty, tx, ty, 2.2f);
    }

    private static void StepArtillery(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> aEntities = world.Artilleries.Entities;
        Span<ArtilleryComponent> arts = world.Artilleries.Data;

        for (int i = 0; i < aEntities.Length; i++)
        {
            EntityId aid = aEntities[i];
            ref ArtilleryComponent art = ref arts[i];
            if (!world.CombatUnits.Has(aid) || !world.Transforms.Has(aid)) continue;

            ref CombatUnitComponent cu = ref world.CombatUnits.GetRef(aid);
            if (cu.CurrentHp <= 0f) continue;
            if (world.Vehicles.Has(aid) && world.Vehicles.GetRef(aid).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(aid);
            art.SalvoTimer = MathF.Max(0f, art.SalvoTimer - dt);

            // Physical ammo resupply for player artillery strictly within supply radius of AmmoFactory/Core/Station/HalfTrack.
            if (art.FactionId == 0 && cu.Ammo < cu.MaxAmmo && world.Economy.Ammo >= art.AmmoPerSalvo
                && IsNearPhysicalAmmoSupply(world, art.FactionId, tr.CurrX, tr.CurrY, 14f))
            {
                float take = MathF.Min(cu.MaxAmmo - cu.Ammo, 1.5f * dt);
                cu.Ammo += take;
                world.Economy.Ammo -= take;
            }

            if (art.SalvoTimer > 0f || cu.Ammo < art.AmmoPerSalvo) continue;

            float hitX, hitY;
            bool blindBlip = false;
            if (art.HasFireMission != 0)
            {
                float fdx = art.FireMissionX - tr.CurrX;
                float fdy = art.FireMissionY - tr.CurrY;
                if ((fdx * fdx) + (fdy * fdy) > 32f * 32f) continue;
                hitX = art.FireMissionX + ((world.SimRng.NextFloat01() * 2f - 1f) * art.DispersionRadius);
                hitY = art.FireMissionY + ((world.SimRng.NextFloat01() * 2f - 1f) * art.DispersionRadius);
                art.HasFireMission = 0;
                blindBlip = true;
            }
            else
            {
                EntityId target = FindArtilleryTarget(world, aid, art.FactionId, tr.CurrX, tr.CurrY, 32f, art.FireOnRadarBlip != 0, out blindBlip);
                if (!target.IsValid) continue;
                ref readonly SimTransform2D tt = ref world.Transforms.GetRef(target);
                float disp = blindBlip ? art.DispersionRadius : 0.5f;
                hitX = tt.CurrX + ((world.SimRng.NextFloat01() * 2f - 1f) * disp);
                hitY = tt.CurrY + ((world.SimRng.NextFloat01() * 2f - 1f) * disp);
                if (art.FactionId != 0)
                {
                    world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.TrenchBombardment, target.Raw, art.TotalSalvosFired + 1);
                }
            }

            cu.Ammo -= art.AmmoPerSalvo;
            art.SalvoTimer = art.SalvoCooldown;
            art.TotalSalvosFired++;
            world.M5Milestones.TotalArtillerySalvos++;
            if (blindBlip)
            {
                art.TotalBlindBlipSalvos++;
                world.M5Milestones.ArtilleryRadarSalvoFired = 1;
            }

            world.AudioEvents.Emit(AudioCueKind.ArtilleryBoom, world.Clock.Tick, hitX, hitY, cooldownTicks: 30);
            world.CombatVfx.Emit(CombatVfxKind.ArtilleryExplosion, tr.CurrX, tr.CurrY, hitX, hitY, 3.0f);

            // Blast radius 2.5 tiles damages hostile units and structures (and can break rail tiles!).
            const float blastSq = 2.5f * 2.5f;
            ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
            for (int u = uEntities.Length - 1; u >= 0; u--)
            {
                EntityId ue = uEntities[u];
                if (world.Buildings.Has(ue)) continue; // Handled uniformly by Buildings blast loop below (zero double-damage).
                if (world.CitizenRoutines.Has(ue) && world.CitizenRoutines.GetRef(ue).Phase == RoutinePhase.Garrisoned) continue;
                ref CombatUnitComponent tu = ref world.CombatUnits.GetRef(ue);
                if (tu.CurrentHp <= 0f || !AreFactionsHostile(world, art.FactionId, tu.FactionId)) continue;
                ref readonly SimTransform2D ut = ref world.Transforms.GetRef(ue);
                float dSq = ((ut.CurrX - hitX) * (ut.CurrX - hitX)) + ((ut.CurrY - hitY) * (ut.CurrY - hitY));
                if (dSq <= blastSq)
                {
                    if (art.FactionId != 0 && tu.FactionId != 0 && art.FactionId != tu.FactionId)
                    {
                        world.M5Milestones.RivalVsRivalSkirmishObserved = 1;
                    }
                    tu.CurrentHp = MathF.Max(0f, tu.CurrentHp - (tu.InCover != 0 ? 18f : 34f));
                    if (tu.CurrentHp <= 0f && world.Buildings.Has(ue))
                    {
                        world.QueueCollapseBuilding(ue);
                    }
                    else if (tu.CurrentHp <= 0f && !world.Buildings.Has(ue))
                    {
                        if (tu.FactionId != 0)
                        {
                            world.Milestones.TotalRaidersDestroyed++;
                        }
                        else if (world.Citizens.Has(ue))
                        {
                            EntityId evacHosp = CombatAndDestructionSystem.FindOperationalHospitalBed(world);
                            if (evacHosp.IsValid && world.SimRng.NextFloat01() < 0.65f)
                            {
                                world.Citizens.GetRef(ue).Health = 45f;
                                tu.CurrentHp = tu.MaxHp * 0.35f;
                                if (world.CitizenRoutines.Has(ue))
                                {
                                    ref CitizenRoutineComponent crt = ref world.CitizenRoutines.GetRef(ue);
                                    if (crt.Phase == RoutinePhase.Training && crt.WorkplaceEntity.IsValid && world.TrainingCenters.Has(crt.WorkplaceEntity))
                                    {
                                        ref TrainingCenterComponent tc = ref world.TrainingCenters.GetRef(crt.WorkplaceEntity);
                                        if (tc.TraineeEntity == ue) { tc.TraineeEntity = EntityId.None; tc.Progress = 0f; }
                                    }
                                    crt.Phase = RoutinePhase.Hospitalized;
                                    crt.HospitalEntity = evacHosp;
                                    world.Hospitals.GetRef(evacHosp).OccupiedBeds++;
                                }
                                continue;
                            }
                            world.TotalCitizensDied++;
                            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.CitizenCasualty, ue.Raw, world.TotalCitizensDied);
                        }
                        world.QueueDestroyEntity(ue);
                    }
                }
            }

            ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
            for (int b = 0; b < bEntities.Length; b++)
            {
                EntityId be = bEntities[b];
                ref BuildingComponent bc = ref world.Buildings.GetRef(be);
                if (bc.DefId == (ushort)VisualKind.BuildingRuined) continue;
                if (bc.FactionId == art.FactionId) continue;
                if (!AreFactionsHostile(world, art.FactionId, bc.FactionId)) continue;
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(be);
                float dSq = ((bt.CurrX - hitX) * (bt.CurrX - hitX)) + ((bt.CurrY - hitY) * (bt.CurrY - hitY));
                if (dSq <= blastSq)
                {
                    CombatAndDestructionSystem.ApplyBuildingDamage(world, be, 28f, deferCollapse: true);
                }
            }
        }
        world.FlushPendingCollapses();
        world.FlushPendingDestroys();
    }

    private static EntityId FindArtilleryTarget(
        SimulationWorld world, EntityId self, byte myFaction, float x, float y, float range, bool allowRadarBlip, out bool isBlindBlip)
    {
        isBlindBlip = false;
        float rangeSq = range * range;
        EntityId bestOpt = EntityId.None;
        float bestOptDist = float.MaxValue;
        EntityId bestRadar = EntityId.None;
        float bestRadarDist = float.MaxValue;

        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            EntityId cand = uEntities[i];
            if (cand.Raw == self.Raw || units[i].CurrentHp <= 0f) continue;
            if (world.CitizenRoutines.Has(cand) && world.CitizenRoutines.GetRef(cand).Phase == RoutinePhase.Garrisoned) continue;
            if (!AreFactionsHostile(world, myFaction, units[i].FactionId)) continue;
            ref readonly SimTransform2D ct = ref world.Transforms.GetRef(cand);
            float dSq = ((ct.CurrX - x) * (ct.CurrX - x)) + ((ct.CurrY - y) * (ct.CurrY - y));
            if (dSq > rangeSq) continue;

            if (myFaction != 0)
            {
                if (VisibilityAndRadarSystem.IsTargetVisibleToFaction(world, myFaction, x, y, (int)MathF.Floor(ct.CurrX), (int)MathF.Floor(ct.CurrY)) && dSq < bestOptDist)
                {
                    bestOptDist = dSq; bestOpt = cand;
                }
                continue;
            }

            VisibilityCell vc = VisibilityAndRadarSystem.GetVisibilityAt(world, (int)MathF.Floor(ct.CurrX), (int)MathF.Floor(ct.CurrY));
            bool opticalClear = vc.OpticalMask > 0 && vc.SmokeDensity <= 128;
            if (opticalClear)
            {
                if (dSq < bestOptDist) { bestOptDist = dSq; bestOpt = cand; }
            }
            else if (allowRadarBlip && vc.RadarMask > 0)
            {
                if (dSq < bestRadarDist) { bestRadarDist = dSq; bestRadar = cand; }
            }
        }

        if (bestOpt.IsValid)
        {
            isBlindBlip = false;
            return bestOpt;
        }
        if (bestRadar.IsValid)
        {
            isBlindBlip = true;
            return bestRadar;
        }
        return EntityId.None;
    }

    public static bool IssueDiplomacyAction(SimulationWorld world, byte factionId, byte actionKind)
    {
        if (!world.IsM5Enabled || factionId is < 1 or > 3) return false;
        ref readonly FactionDiplomacyState fd = ref world.FactionDiplomacy[factionId];
        if (fd.Status == DiplomacyStatus.Subjugated || fd.CooldownSeconds > 0f) return false;
        if (actionKind is 1 or 2 && fd.Status == DiplomacyStatus.Truce && fd.TruceRemainingSeconds > 180f) return false;
        if (factionId is 1 or 2)
        {
            EntityId op = fd.OutpostEntity.IsValid ? fd.OutpostEntity : (factionId == 1 ? world.NomadCampEntity : EntityId.None);
            if (!op.IsValid || !world.Buildings.Has(op)) return false;
            ref readonly BuildingComponent ob = ref world.Buildings.GetRef(op);
            if (ob.DefId == (ushort)VisualKind.BuildingRuined || ob.FactionId != factionId) return false;
        }
        else if (factionId == 3)
        {
            bool hasRailInfra = false;
            ReadOnlySpan<EntityId> bChk = world.Buildings.Entities;
            for (int bi = 0; bi < bChk.Length; bi++)
            {
                ref readonly BuildingComponent bc = ref world.Buildings.GetRef(bChk[bi]);
                if (bc.FactionId == 3 && bc.DefId is (ushort)VisualKind.BuildingTrainStation or (ushort)VisualKind.BuildingRailTrack)
                {
                    hasRailInfra = true;
                    break;
                }
            }
            if (!hasRailInfra) return false;
        }
        switch (actionKind)
        {
            case 1: // Nomad Tribute: escalating real reservoir Diesel (25 -> 35 -> 45L) + 15 Steel -> physical convoy
            {
                float needDsl = MathF.Min(45f, 25f + (world.FactionDiplomacy[1].DealsCompleted * 10f));
                if (world.Economy.Steel < 15f) return false;
                float resAvail = 0f;
                ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
                for (int i = 0; i < bEnts.Length; i++)
                {
                    ref readonly BuildingComponent bc = ref world.Buildings.GetRef(bEnts[i]);
                    if (bc.FactionId != 0 || bc.DefId == (ushort)VisualKind.BuildingRuined) continue;
                    if (bc.DefId is not ((ushort)VisualKind.BuildingReserveTank or (ushort)VisualKind.BuildingRefinery or (ushort)VisualKind.BuildingAdditiveRefinery or (ushort)VisualKind.BuildingExpeditionCore)) continue;
                    if (world.DieselReservoirs.Has(bEnts[i])) resAvail += world.DieselReservoirs.GetRef(bEnts[i]).CurrentVolume;
                }
                if (resAvail < needDsl) return false;
                world.Economy.Steel -= 15f;
                float origNeed = needDsl;
                // Drain CommonDiesel BEFORE precious AdditiveDiesel!
                for (int pass = 0; pass < 2 && needDsl > 0.001f; pass++)
                {
                    FluidType wantFluid = pass == 0 ? FluidType.CommonDiesel : FluidType.AdditiveDiesel;
                    for (int i = 0; i < bEnts.Length && needDsl > 0.001f; i++)
                    {
                        ref readonly BuildingComponent bc = ref world.Buildings.GetRef(bEnts[i]);
                        if (bc.FactionId != 0 || bc.DefId == (ushort)VisualKind.BuildingRuined) continue;
                        if (bc.DefId is not ((ushort)VisualKind.BuildingReserveTank or (ushort)VisualKind.BuildingRefinery or (ushort)VisualKind.BuildingAdditiveRefinery or (ushort)VisualKind.BuildingExpeditionCore)) continue;
                        if (!world.DieselReservoirs.Has(bEnts[i])) continue;
                        ref DieselReservoir dr = ref world.DieselReservoirs.GetRef(bEnts[i]);
                        if (dr.Fluid != wantFluid || dr.CurrentVolume <= 0.01f) continue;
                        float take = MathF.Min(needDsl, dr.CurrentVolume);
                        dr.CurrentVolume -= take;
                        needDsl -= take;
                    }
                }
                float ntx = -40f, nty = -10f;
                EntityId nomadOp = world.FactionDiplomacy[1].OutpostEntity.IsValid ? world.FactionDiplomacy[1].OutpostEntity : world.NomadCampEntity;
                if (nomadOp.IsValid && world.Transforms.Has(nomadOp))
                {
                    ntx = world.Transforms.GetRef(nomadOp).CurrX;
                    nty = world.Transforms.GetRef(nomadOp).CurrY;
                }
                SpawnDiplomaticConvoy(world, RivalFactionId.Nomads, 1, 15f, origNeed, 0f, ntx, nty);
                world.FactionDiplomacy[1].CooldownSeconds = 120f;
                return true;
            }
            case 2: // Trench Winter Truce: 20 Chemicals + 20 Steel -> physical convoy (diminishing truce 180->135->90s)
            {
                if (world.Economy.Chemicals < 20f || world.Economy.Steel < 20f) return false;
                world.Economy.Chemicals -= 20f;
                world.Economy.Steel -= 20f;
                float tx = 36f, ty = -18f;
                EntityId op = world.FactionDiplomacy[2].OutpostEntity;
                if (op.IsValid && world.Transforms.Has(op))
                {
                    tx = world.Transforms.GetRef(op).CurrX;
                    ty = world.Transforms.GetRef(op).CurrY;
                }
                SpawnDiplomaticConvoy(world, RivalFactionId.TrenchState, 2, 20f, 0f, 20f, tx, ty);
                world.FactionDiplomacy[2].CooldownSeconds = 120f;
                return true;
            }
            case 3: // Consortium Rail Trade: 30 Steel -> physical convoy to nearest faction-3 Station/Rail
            {
                if (world.Economy.Steel < 30f) return false;
                world.Economy.Steel -= 30f;
                float ctx = -4f, cty = -34f;
                float bestSq = float.MaxValue;
                ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
                for (int i = 0; i < bEnts.Length; i++)
                {
                    ref readonly BuildingComponent bc = ref world.Buildings.GetRef(bEnts[i]);
                    if (bc.FactionId != 3 || bc.DefId is not ((ushort)VisualKind.BuildingTrainStation or (ushort)VisualKind.BuildingRailTrack)) continue;
                    ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEnts[i]);
                    float dSq = (bt.CurrX * bt.CurrX) + ((bt.CurrY + 10f) * (bt.CurrY + 10f));
                    if (dSq < bestSq) { bestSq = dSq; ctx = bt.CurrX; cty = bt.CurrY; }
                }
                SpawnDiplomaticConvoy(world, RivalFactionId.RailConsortium, 3, 30f, 0f, 0f, ctx, cty);
                world.FactionDiplomacy[3].CooldownSeconds = 120f;
                return true;
            }
            default:
                return false;
        }
    }

    private static EntityId SpawnDiplomaticConvoy(
        SimulationWorld world, RivalFactionId target, byte actionKind,
        float steel, float diesel, float chem, float tx, float ty)
    {
        EntityId id = world.Entities.Create();
        float sx = 0f, sy = -10f;
        world.Transforms.Add(id, new SimTransform2D { PrevX = sx, PrevY = sy, CurrX = sx, CurrY = sy });
        world.Vehicles.Add(id, new VehicleComponent
        {
            Fuel = 45f, MaxFuel = 45f, FuelType = FluidType.AdditiveDiesel, Active = 1, Speed = 7.5f, EngineState = ColdCrankState.Running,
        });
        world.M5UnitKinds.Add(id, new M5UnitKindComponent { Kind = VisualKind.VehicleHalfTrack, Faction = RivalFactionId.Player });
        world.CombatUnits.Add(id, new CombatUnitComponent
        {
            FactionId = 0, IsMilitarySelectable = 0, MaxHp = 90f, CurrentHp = 90f, Armor = ArmorClass.Armored,
        });
        world.DiplomaticConvoys.Add(id, new DiplomaticConvoyComponent
        {
            TargetFaction = target,
            ActionKind = actionKind,
            PayloadSteel = steel,
            PayloadDiesel = diesel,
            PayloadChemicals = chem,
            TargetX = tx,
            TargetY = ty,
            Delivered = 0,
        });
        (ChunkCoord cc, _, _) = ChunkManager.WorldToChunk((int)sx, (int)sy);
        ChunksEnsure(world, cc);
        return id;
    }

    private static void ChunksEnsure(SimulationWorld world, ChunkCoord cc)
    {
        world.Chunks.GetOrCreateChunk(cc);
    }

    private static void StepDiplomaticConvoys(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> cEntities = world.DiplomaticConvoys.Entities;
        for (int i = cEntities.Length - 1; i >= 0; i--)
        {
            EntityId cid = cEntities[i];
            ref DiplomaticConvoyComponent conv = ref world.DiplomaticConvoys.GetRef(cid);
            if (!world.Transforms.Has(cid) || !world.Vehicles.Has(cid)) continue;
            if (world.CombatUnits.Has(cid) && world.CombatUnits.GetRef(cid).CurrentHp <= 0f)
            {
                world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.OutpostInterdicted, cid.Raw, (float)conv.TargetFaction);
                world.DestroyEntityAndComponents(cid);
                continue;
            }

            ref SimTransform2D tr = ref world.Transforms.GetRef(cid);
            ref VehicleComponent v = ref world.Vehicles.GetRef(cid);
            float dx = conv.TargetX - tr.CurrX;
            float dy = conv.TargetY - tr.CurrY;
            float dist = MathF.Sqrt((dx * dx) + (dy * dy));
            if (dist > 1.2f)
            {
                float step = MathF.Min(dist, v.Speed * dt);
                world.Navigation.GetVehicleMoveDirection(world, tr.CurrX, tr.CurrY, conv.TargetX, conv.TargetY, avoidRubble: true, out float ndx, out float ndy);
                tr.CurrX += ndx * step;
                tr.CurrY += ndy * step;
                tr.RotationStep45 = SimMath.QuantizeDirection8(ndx, ndy);
                continue;
            }

            // Physical delivery complete! Never overwrite Subjugated status or shrink an active longer truce.
            conv.Delivered = 1;
            int fi = (int)conv.TargetFaction;
            ref FactionDiplomacyState d = ref world.FactionDiplomacy[fi];
            if (d.Status != DiplomacyStatus.Subjugated)
            {
                d.DealsCompleted++;
                d.Standing += 25;
                float newTruce = conv.ActionKind == 2 ? MathF.Max(90f, 180f - ((d.DealsCompleted - 1) * 45f)) : 180f;
                d.TruceRemainingSeconds = MathF.Max(d.TruceRemainingSeconds, newTruce);
                d.Status = conv.ActionKind == 3 ? DiplomacyStatus.Trade : DiplomacyStatus.Truce;
            }
            if (conv.ActionKind == 3)
            {
                // Diminishing Consortium trade yields (25 -> 18 -> 12).
                float chemGain = d.TradeDealsCount == 0 ? 25f : (d.TradeDealsCount == 1 ? 18f : 12f);
                float oilGain = d.TradeDealsCount == 0 ? 20f : (d.TradeDealsCount == 1 ? 14f : 10f);
                d.TradeDealsCount++;
                world.Economy.Chemicals += chemGain;
                world.Economy.CrudeOil += oilGain;
            }
            world.M5Milestones.DiplomacyDealDelivered = 1;
            world.M5Milestones.TotalDiplomaticDeals++;
            world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.DiplomaticConvoyArrived, cid.Raw, fi);

            world.DestroyEntityAndComponents(cid);
        }
    }

    private static void StepRivalOutposts(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].DefId != (ushort)VisualKind.BuildingRivalOutpost || buildings[i].FactionId == 0) continue;
            EntityId opId = bEntities[i];
            if (world.DieselReservoirs.Has(opId))
            {
                ref DieselReservoir dr = ref world.DieselReservoirs.GetRef(opId);
                // Active rival supply: Trench Outpost refuels (+0.35 L/s) while an intact same-faction Oil Well exists within 28 tiles!
                ref readonly SimTransform2D ot = ref world.Transforms.GetRef(opId);
                if ((world.Clock.Tick % 5) == 0 && HasSuppliedFactionOilWellNear(world, buildings[i].FactionId, ot.CurrX, ot.CurrY, 24f))
                {
                    dr.CurrentVolume = MathF.Min(dr.MaxVolume, dr.CurrentVolume + (0.35f * dt * 5f));
                }
                dr.CurrentVolume = MathF.Max(0f, dr.CurrentVolume - (0.20f * dt));
                bool starved = dr.CurrentVolume <= 1.0f;
                bool weakened = buildings[i].CurrentHp <= buildings[i].MaxHp * 0.35f;
                if ((starved || weakened) &&
                    AreFactionsHostile(world, 0, buildings[i].FactionId) &&
                    HasFriendlyCombatNear(world, opId, 12f) &&
                    !HasHostileDefendersNear(world, buildings[i].FactionId, opId, 14f))
                {
                    CaptureOutpostIntact(world, opId);
                }
            }
        }
    }

    private static bool HasSuppliedFactionOilWellNear(SimulationWorld world, byte factionId, float x, float y, float radius)
    {
        float rSq = radius * radius;
        ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEnts.Length; i++)
        {
            if (buildings[i].FactionId != factionId || buildings[i].DefId != (ushort)VisualKind.BuildingOilWell) continue;
            if (buildings[i].CurrentHp <= buildings[i].MaxHp * 0.30f || (buildings[i].Flags & BuildingFlags.StarvedOfFuel) != 0) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEnts[i]);
            if (((bt.CurrX - x) * (bt.CurrX - x)) + ((bt.CurrY - y) * (bt.CurrY - y)) <= rSq) return true;
        }
        return false;
    }

    private static bool HasHostileDefendersNear(SimulationWorld world, byte factionId, EntityId opId, float range)
    {
        ref readonly SimTransform2D ot = ref world.Transforms.GetRef(opId);
        float rSq = range * range;
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            if (uEntities[i].Raw == opId.Raw) continue;
            if (units[i].FactionId != factionId || units[i].CurrentHp <= 0f) continue;
            ref readonly SimTransform2D ut = ref world.Transforms.GetRef(uEntities[i]);
            float dSq = ((ut.CurrX - ot.CurrX) * (ut.CurrX - ot.CurrX)) + ((ut.CurrY - ot.CurrY) * (ut.CurrY - ot.CurrY));
            if (dSq <= rSq) return true;
        }
        return false;
    }

    private static bool HasFriendlyCombatNear(SimulationWorld world, EntityId opId, float range)
    {
        ref readonly SimTransform2D ot = ref world.Transforms.GetRef(opId);
        float rSq = range * range;
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            if (units[i].FactionId != 0 || units[i].CurrentHp <= 0f) continue;
            ref readonly SimTransform2D ut = ref world.Transforms.GetRef(uEntities[i]);
            float dSq = ((ut.CurrX - ot.CurrX) * (ut.CurrX - ot.CurrX)) + ((ut.CurrY - ot.CurrY) * (ut.CurrY - ot.CurrY));
            if (dSq <= rSq) return true;
        }
        return false;
    }

    public static bool CanPlayerCaptureOutpost(SimulationWorld world, EntityId outpostId)
    {
        if (!world.Buildings.Has(outpostId)) return false;
        ref readonly BuildingComponent ob = ref world.Buildings.GetRef(outpostId);
        if (ob.FactionId == 0 || ob.DefId != (ushort)VisualKind.BuildingRivalOutpost) return false;
        if (!AreFactionsHostile(world, 0, ob.FactionId)) return false;
        bool starved = world.DieselReservoirs.Has(outpostId) && world.DieselReservoirs.GetRef(outpostId).CurrentVolume <= 1.0f;
        bool weakened = ob.CurrentHp <= ob.MaxHp * 0.35f;
        return (starved || weakened)
            && HasFriendlyCombatNear(world, outpostId, 12f)
            && !HasHostileDefendersNear(world, ob.FactionId, outpostId, 14f);
    }

    public static bool CaptureOutpostIntact(SimulationWorld world, EntityId outpostId)
    {
        if (!world.Buildings.Has(outpostId)) return false;
        ref BuildingComponent ob = ref world.Buildings.GetRef(outpostId);
        byte oldFaction = ob.FactionId;
        if (oldFaction == 0 || ob.DefId != (ushort)VisualKind.BuildingRivalOutpost) return false;

        ref readonly SimTransform2D ot = ref world.Transforms.GetRef(outpostId);
        if (world.NomadCampEntity.IsValid && outpostId.Raw == world.NomadCampEntity.Raw)
        {
            world.Economy.Steel += 45f;
            world.DepositPhysicalAdditiveBounty(25f);
            world.NomadCampEntity = EntityId.None;
        }
        for (int f = 0; f < world.FactionDiplomacy.Length; f++)
        {
            if (world.FactionDiplomacy[f].OutpostEntity.Raw == outpostId.Raw)
            {
                world.FactionDiplomacy[f].OutpostEntity = EntityId.None;
            }
        }
        ob.FactionId = 0;
        ob.DistrictId = 0;
        ob.Flags &= ~BuildingFlags.StarvedOfFuel;
        if (world.DieselReservoirs.Has(outpostId))
        {
            world.DieselReservoirs.GetRef(outpostId).CurrentVolume = MathF.Max(15f, world.DieselReservoirs.GetRef(outpostId).CurrentVolume);
        }

        // Convert nearby intact buildings of the same rival faction (interdiction reward!).
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        for (int i = 0; i < bEntities.Length; i++)
        {
            ref BuildingComponent b = ref world.Buildings.GetRef(bEntities[i]);
            if (b.FactionId != oldFaction || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            float dSq = ((bt.CurrX - ot.CurrX) * (bt.CurrX - ot.CurrX)) + ((bt.CurrY - ot.CurrY) * (bt.CurrY - ot.CurrY));
            if (dSq <= 16f * 16f)
            {
                b.FactionId = 0;
                b.DistrictId = 0;
                if (world.CombatUnits.Has(bEntities[i]))
                {
                    world.CombatUnits.GetRef(bEntities[i]).FactionId = 0;
                }
            }
        }

        if (oldFaction is >= 1 and <= 3)
        {
            bool anyOutpostLeft = false;
            for (int i = 0; i < bEntities.Length; i++)
            {
                ref readonly BuildingComponent bc2 = ref world.Buildings.GetRef(bEntities[i]);
                if (bc2.FactionId == oldFaction && bc2.DefId == (ushort)VisualKind.BuildingRivalOutpost)
                {
                    anyOutpostLeft = true;
                    break;
                }
            }
            if (!anyOutpostLeft)
            {
                world.FactionDiplomacy[oldFaction].Status = DiplomacyStatus.Subjugated;
                world.FactionDiplomacy[oldFaction].Standing = 100;
            }
        }

        // Absorb +4 survivor refugees with low initial morale (docs/06 §6.2!) assigned to nearest operational player Housing/Core.
        EntityId home = EntityId.None;
        float bestHomeSq = float.MaxValue;
        for (int hi = 0; hi < bEntities.Length; hi++)
        {
            ref readonly BuildingComponent hb = ref world.Buildings.GetRef(bEntities[hi]);
            if (hb.FactionId != 0 || hb.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (hb.DefId is not ((ushort)VisualKind.BuildingHousing or (ushort)VisualKind.BuildingExpeditionCore)) continue;
            ref readonly SimTransform2D ht = ref world.Transforms.GetRef(bEntities[hi]);
            float dSq = ((ht.CurrX - ot.CurrX) * (ht.CurrX - ot.CurrX)) + ((ht.CurrY - ot.CurrY) * (ht.CurrY - ot.CurrY));
            if (dSq < bestHomeSq) { bestHomeSq = dSq; home = bEntities[hi]; }
        }
        for (int r = 0; r < 4; r++)
        {
            float rx = ot.CurrX - 1f + r;
            float ry = ot.CurrY + 2f;
            if (world.Chunks.GetSurfaceAt((int)MathF.Floor(rx), (int)MathF.Floor(ry)).TerrainKind == 1)
            {
                rx = ot.CurrX;
                ry = ot.CurrY;
            }
            EntityId cid = world.SpawnCitizen(rx, ry, CitizenClass.Worker);
            world.Citizens.GetRef(cid).Morale = 42f;
            world.CitizenRoutines.Add(cid, new CitizenRoutineComponent
            {
                HomeEntity = home.IsValid ? home : outpostId,
                WorkplaceEntity = EntityId.None,
                AssignedShift = ShiftPhase.Day,
                Phase = RoutinePhase.AtHome,
            });
        }

        world.M5Milestones.RivalOutpostCapturedIntact = 1;
        world.M5Milestones.TotalRefugeesAbsorbed += 4;
        world.MarkBuildingRenderDirty();
        world.MarkAllCachesDirty();
        world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.OutpostInterdicted, outpostId.Raw, 4f);
        return true;
    }
}
