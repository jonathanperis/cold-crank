using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Systems;

/// <summary>
/// Symmetrical Nomad Raider AI (Invariant #9): raiders carry real Diesel (Common raiders suffer
/// Cold Crank & gelify at -40C!) and finite physical Ammo, attacking peripheral wells/tanks/radars.
/// </summary>
public static class RivalNomadAISystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        // Trigger 1st Nomad Raid automatically when Severe Blizzard hits (Shift 4).
        int currentShift = (int)(world.Clock.Tick / SimConstants.TicksPerShift);
        if (currentShift >= 4 && world.Milestones.FirstRaidSpawned == 0 && world.Economy.ActiveRaidersCount == 0
            && world.FactionDiplomacy[1].Status != DiplomacyStatus.Subjugated
            && (!world.IsM5Enabled || M5WarfareAndDiplomacySystem.AreFactionsHostile(world, 1, 0)))
        {
            float ox = -32f, oz = -6f;
            if (world.NomadCampEntity.IsValid && world.Buildings.Has(world.NomadCampEntity) &&
                world.Buildings.GetRef(world.NomadCampEntity).DefId != (ushort)VisualKind.BuildingRuined &&
                world.Buildings.GetRef(world.NomadCampEntity).FactionId == 1 &&
                world.Transforms.Has(world.NomadCampEntity))
            {
                ref readonly SimTransform2D ct = ref world.Transforms.GetRef(world.NomadCampEntity);
                ox = ct.CurrX + 2f;
                oz = ct.CurrY;
                SpawnRaidWave(world, ox, oz);
            }
            else if (!world.NomadCampEntity.IsValid)
            {
                SpawnRaidWave(world, ox, oz);
            }
        }

        // Escalating Wave Director & timed Nomad Radio Ultimatums (Expedition / M8).
        if (world.IsM8Enabled && world.IsSandboxMode == 0)
        {
            StepWaveDirectorAndUltimatum(world, dt, currentShift);
        }

        // Record SurvivedFirstBlizzard milestone once weather recovers after real blizzard exposure with >=1 operational Boiler/Core.
        if (world.AmbientTempC <= -38f)
        {
            world.BlizzardExposureObserved = 1;
        }
        if (currentShift >= 7 && world.BlizzardExposureObserved != 0 && world.Milestones.SurvivedFirstBlizzard == 0 && world.Citizens.Count >= 15)
        {
            int fueledCount = 0;
            int starvedFueledCount = 0;
            bool hasOperationalHeatAnchor = false;
            ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
            for (int bi = 0; bi < bEnts.Length; bi++)
            {
                EntityId be = bEnts[bi];
                ref readonly BuildingComponent bb = ref world.Buildings.GetRef(be);
                if (bb.FactionId != 0 || bb.DefId == (ushort)VisualKind.BuildingRuined || !world.DieselReservoirs.Has(be)) continue;
                if (world.DieselReservoirs.GetRef(be).ConsumptionPerSecond > 0f)
                {
                    fueledCount++;
                    if ((bb.Flags & BuildingFlags.StarvedOfFuel) != 0) starvedFueledCount++;
                    else if (bb.DefId is (ushort)VisualKind.BuildingBoiler or (ushort)VisualKind.BuildingExpeditionCore) hasOperationalHeatAnchor = true;
                }
            }
            if (hasOperationalHeatAnchor && fueledCount > 0 && starvedFueledCount * 2 < fueledCount)
            {
                world.Milestones.SurvivedFirstBlizzard = 1;
            }
        }

        // Move active raiders toward exposed player targets while obeying Cold Crank physics!
        ThermalTier tier = ClimateState.ClassifyTemp(world.AmbientTempC);
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        uint firstHostileRaw = 0;
        int hostileCount = 0;
        for (int i = 0; i < uEntities.Length; i++)
        {
            byte faction = units[i].FactionId;
            if (faction == 0 || units[i].CurrentHp <= 0f) continue;
            if (world.IsM5Enabled && !M5WarfareAndDiplomacySystem.AreFactionsHostile(world, faction, 0)) continue;
            EntityId rid = uEntities[i];
            if (world.Buildings.Has(rid) || world.ArmoredTrains.Has(rid)) continue; // Static buildings & rail-bound trains never use off-road AI.
            ref SimTransform2D tr = ref world.Transforms.GetRef(rid);

            if (world.Vehicles.Has(rid))
            {
                ref VehicleComponent v = ref world.Vehicles.GetRef(rid);
                // Symmetrical Cold Crank: Common Diesel gelifies in Severe Blizzard; dry engines stall and freeze regardless of fuel type!
                if (v.Fuel <= 0.05f)
                {
                    v.Active = 0;
                    if (tier >= ThermalTier.SevereBlizzard) v.IdleSeconds += dt;
                }
                else if (v.FuelType == FluidType.CommonDiesel && tier >= ThermalTier.SevereBlizzard)
                {
                    v.IdleSeconds += dt;
                    if (v.IdleSeconds >= 6f)
                    {
                        v.EngineState = ColdCrankState.Gelified;
                        v.Active = 0;
                    }
                }
                else if (v.FuelType == FluidType.AdditiveDiesel || world.AmbientTempC >= -20f)
                {
                    v.EngineState = ColdCrankState.Running;
                    v.Active = 1;
                }

                // Symmetrical Arctic attrition for stranded gelified/fuel-dry rival vehicles (all rival factions!).
                if ((v.EngineState == ColdCrankState.Gelified || v.Fuel <= 0.05f) &&
                    tier >= ThermalTier.SevereBlizzard && v.IdleSeconds >= 45f)
                {
                    bool farFromHome = true;
                    EntityId homeRef = faction == 1 ? world.NomadCampEntity : world.FactionDiplomacy[faction].OutpostEntity;
                    if (homeRef.IsValid && world.Transforms.Has(homeRef))
                    {
                        ref readonly SimTransform2D campTr = ref world.Transforms.GetRef(homeRef);
                        float cdx = tr.CurrX - campTr.CurrX;
                        float cdy = tr.CurrY - campTr.CurrY;
                        farFromHome = ((cdx * cdx) + (cdy * cdy)) > 144f;
                    }
                    if (farFromHome)
                    {
                        units[i].CurrentHp = MathF.Max(0f, units[i].CurrentHp - (4.0f * dt));
                        if (units[i].CurrentHp <= 0.001f)
                        {
                            world.Milestones.TotalRaidersDestroyed++;
                            world.QueueDestroyEntity(rid);
                            continue;
                        }
                    }
                }

                if (faction == 1)
                {
                    // Deposit looted Diesel at Nomad Camp on return (fuels & lightly repairs camp).
                    if (units[i].LootedDiesel > 0.01f && world.NomadCampEntity.IsValid && world.Buildings.Has(world.NomadCampEntity) &&
                        world.Buildings.GetRef(world.NomadCampEntity).DefId != (ushort)VisualKind.BuildingRuined &&
                        world.Transforms.Has(world.NomadCampEntity))
                    {
                        ref readonly SimTransform2D campTr = ref world.Transforms.GetRef(world.NomadCampEntity);
                        float ldx = tr.CurrX - campTr.CurrX;
                        float ldy = tr.CurrY - campTr.CurrY;
                        if ((ldx * ldx) + (ldy * ldy) <= 100f)
                        {
                            float loot = units[i].LootedDiesel;
                            units[i].LootedDiesel = 0f;
                            v.Fuel = MathF.Min(v.MaxFuel, v.Fuel + loot * 0.5f);
                            ref BuildingComponent campB = ref world.Buildings.GetRef(world.NomadCampEntity);
                            campB.CurrentHp = MathF.Min(campB.MaxHp, campB.CurrentHp + loot * 0.4f);
                        }
                    }

                    // Nomad doctrine: raid peripheral wells/tanks/radars, siphon diesel, retreat when laden/damaged.
                    if (v.Active != 0 && v.Fuel > 0.05f && units[i].HasMoveOrder == 0)
                    {
                        bool shouldRetreat = units[i].LootedDiesel >= 15f || units[i].CurrentHp < units[i].MaxHp * 0.35f;
                        if (shouldRetreat && world.NomadCampEntity.IsValid && world.Transforms.Has(world.NomadCampEntity))
                        {
                            ref readonly SimTransform2D ct = ref world.Transforms.GetRef(world.NomadCampEntity);
                            units[i].MoveOrderX = ct.CurrX;
                            units[i].MoveOrderY = ct.CurrY;
                            units[i].HasMoveOrder = 1;
                            v.Fuel = MathF.Max(0f, v.Fuel - (0.08f * dt));
                        }
                        else
                        {
                            EntityId tgt = FindPriorityRaiderTarget(world, tr.CurrX, tr.CurrY);
                            if (tgt.IsValid)
                            {
                                ref readonly SimTransform2D tt = ref world.Transforms.GetRef(tgt);
                                float dSq = ((tt.CurrX - tr.CurrX) * (tt.CurrX - tr.CurrX)) + ((tt.CurrY - tr.CurrY) * (tt.CurrY - tr.CurrY));
                                if (dSq > 64f)
                                {
                                    units[i].MoveOrderX = tt.CurrX - 5f;
                                    units[i].MoveOrderY = tt.CurrY;
                                    units[i].HasMoveOrder = 1;
                                    v.Fuel = MathF.Max(0f, v.Fuel - (0.08f * dt));
                                }
                                else if (dSq <= 36f && world.DieselReservoirs.Has(tgt))
                                {
                                    // Physical raiding: siphon a small amount of Diesel!
                                    ref DieselReservoir dr = ref world.DieselReservoirs.GetRef(tgt);
                                    float steal = MathF.Min(dr.CurrentVolume, 1.0f * dt);
                                    dr.CurrentVolume -= steal;
                                    units[i].LootedDiesel += steal;
                                }
                            }
                            else
                            {
                                // No player building inside blizzard sight yet: advance blind toward the settlement center (0, 0).
                                units[i].MoveOrderX = 0f;
                                units[i].MoveOrderY = 0f;
                                units[i].HasMoveOrder = 1;
                                v.Fuel = MathF.Max(0f, v.Fuel - (0.08f * dt));
                            }
                        }
                    }
                    if (firstHostileRaw == 0) firstHostileRaw = rid.Raw;
                    hostileCount++;
                }
                else if (faction == 2)
                {
                    // Trench State doctrine: defend outpost perimeter unless escalated (>= 3) or player closes within 24 tiles.
                    bool playerNear = IsAnyPlayerEntityWithin(world, tr.CurrX, tr.CurrY, 24f);
                    bool bldWithinAlert = IsAnyPlayerBuildingWithin(world, tr.CurrX, tr.CurrY, 28f);
                    if (v.Active != 0 && v.Fuel > 0.05f && units[i].HasMoveOrder == 0)
                    {
                        if (world.EscalationLevel >= 3 || playerNear)
                        {
                            EntityId tgt = FindPriorityTrenchTarget(world, tr.CurrX, tr.CurrY);
                            if (tgt.IsValid)
                            {
                                ref readonly SimTransform2D tt = ref world.Transforms.GetRef(tgt);
                                float dSq = ((tt.CurrX - tr.CurrX) * (tt.CurrX - tr.CurrX)) + ((tt.CurrY - tr.CurrY) * (tt.CurrY - tr.CurrY));
                                if (dSq > 100f)
                                {
                                    units[i].MoveOrderX = tt.CurrX + 6f;
                                    units[i].MoveOrderY = tt.CurrY;
                                    units[i].HasMoveOrder = 1;
                                    v.Fuel = MathF.Max(0f, v.Fuel - (0.08f * dt));
                                }
                            }
                        }
                        else if (world.FactionDiplomacy[2].OutpostEntity.IsValid && world.Transforms.Has(world.FactionDiplomacy[2].OutpostEntity))
                        {
                            ref readonly SimTransform2D ot = ref world.Transforms.GetRef(world.FactionDiplomacy[2].OutpostEntity);
                            float dx = tr.CurrX - ot.CurrX;
                            float dy = tr.CurrY - ot.CurrY;
                            if ((dx * dx) + (dy * dy) > 100f) // Keep within 10 tiles of Trench Outpost.
                            {
                                units[i].MoveOrderX = ot.CurrX - 4f;
                                units[i].MoveOrderY = ot.CurrY + 4f;
                                units[i].HasMoveOrder = 1;
                                v.Fuel = MathF.Max(0f, v.Fuel - (0.06f * dt));
                            }
                        }
                    }
                    if (bldWithinAlert)
                    {
                        if (firstHostileRaw == 0) firstHostileRaw = rid.Raw;
                        hostileCount++;
                    }
                }
            }
            else if (faction == 1 || IsAnyPlayerBuildingWithin(world, tr.CurrX, tr.CurrY, 28f))
            {
                if (firstHostileRaw == 0) firstHostileRaw = rid.Raw;
                hostileCount++;
            }
        }

        if (hostileCount > 0)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.NomadRaidIncoming, firstHostileRaw, hostileCount);
        }
        world.FlushPendingDestroys();
    }

    internal static bool IsAnyPlayerBuildingWithin(SimulationWorld world, float x, float y, float radius)
    {
        float rSq = radius * radius;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            float dx = bt.CurrX - x;
            float dy = bt.CurrY - y;
            if ((dx * dx) + (dy * dy) <= rSq) return true;
        }
        return false;
    }

    private static bool IsAnyPlayerEntityWithin(SimulationWorld world, float x, float y, float radius)
    {
        if (IsAnyPlayerBuildingWithin(world, x, y, radius)) return true;
        float rSq = radius * radius;
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            EntityId ue = uEntities[i];
            if (units[i].FactionId != 0 || units[i].CurrentHp <= 0f) continue;
            if (world.CitizenRoutines.Has(ue) && world.CitizenRoutines.GetRef(ue).Phase == RoutinePhase.Garrisoned) continue;
            ref readonly SimTransform2D ut = ref world.Transforms.GetRef(ue);
            float dx = ut.CurrX - x;
            float dy = ut.CurrY - y;
            if ((dx * dx) + (dy * dy) <= rSq) return true;
        }
        return false;
    }

    private static EntityId FindPriorityTrenchTarget(SimulationWorld world, float rx, float ry)
    {
        EntityId best = EntityId.None;
        float bestDistSq = float.MaxValue;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            float dSq = ((bt.CurrX - rx) * (bt.CurrX - rx)) + ((bt.CurrY - ry) * (bt.CurrY - ry));
            if (dSq < bestDistSq) { bestDistSq = dSq; best = bEntities[i]; }
        }
        return best;
    }

    private static void StepWaveDirectorAndUltimatum(SimulationWorld world, float dt, int currentShift)
    {
        if (world.RadioUltimatumActive != 0)
        {
            world.RadioUltimatumSecondsLeft -= dt;
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.RadioUltimatum, 0, world.RadioUltimatumSecondsLeft);
            if (world.RadioUltimatumSecondsLeft <= 0f)
            {
                world.RadioUltimatumActive = 0;
                world.RadioUltimatumSecondsLeft = 0f;
                SpawnEscalatedRaidWave(world);
            }
            return;
        }

        world.WaveDirectorTimerTicks++;
        if (currentShift >= 2 && world.WaveDirectorTimerTicks >= SimConstants.TicksPerShift * 4)
        {
            world.WaveDirectorTimerTicks = 0;
            world.EscalationLevel = Math.Min(6, world.EscalationLevel + 1);
            if (M5WarfareAndDiplomacySystem.AreFactionsHostile(world, 1, 0) && world.Economy.ActiveRaidersCount < 5)
            {
                if ((world.EscalationLevel % 2) == 1 && world.Economy.Steel >= 15f)
                {
                    world.RadioUltimatumActive = 1;
                    world.RadioUltimatumFaction = 1;
                    world.RadioUltimatumSecondsLeft = 60f;
                    world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.RadioUltimatum, 0, 60f);
                }
                else
                {
                    SpawnEscalatedRaidWave(world);
                }
            }
            // Consortium contiguous rail spur expansion aligned to the Consortium train's real RailY!
            if (world.IsM5Enabled && M5WarfareAndDiplomacySystem.AreFactionsHostile(world, 3, 0))
            {
                int spurY = -36;
                int trainIdx = -1;
                for (int ti = 0; ti < world.ArmoredTrains.Count; ti++)
                {
                    if (world.ArmoredTrains.Data[ti].FactionId == 3)
                    {
                        spurY = world.ArmoredTrains.Data[ti].RailY;
                        trainIdx = ti;
                        break;
                    }
                }
                int curMax = trainIdx >= 0 ? (int)MathF.Floor(world.ArmoredTrains.Data[trainIdx].RailMaxX) : 24;
                int targetEndX = 24 + (world.EscalationLevel * 2);
                int startRx = Math.Max(25, curMax + 1);
                for (int rx = startRx; rx <= targetEndX; rx++)
                {
                    if (!world.IsOperationalRailAt(rx, spurY))
                    {
                        world.SpawnBuilding(rx, spurY, (ushort)VisualKind.BuildingRailTrack, districtId: 3, factionId: 3);
                    }
                }
                if (trainIdx >= 0 && world.ArmoredTrains.Data[trainIdx].RailMaxX < targetEndX)
                {
                    world.ArmoredTrains.Data[trainIdx].RailMaxX = targetEndX;
                }
            }
        }
    }

    public static void SpawnEscalatedRaidWave(SimulationWorld world)
    {
        if (world.FactionDiplomacy[1].Status == DiplomacyStatus.Subjugated) return;
        float ox = -36f, oz = -10f;
        if (world.NomadCampEntity.IsValid && world.Buildings.Has(world.NomadCampEntity))
        {
            ref readonly BuildingComponent cb = ref world.Buildings.GetRef(world.NomadCampEntity);
            if (cb.DefId == (ushort)VisualKind.BuildingRuined || cb.FactionId != 1) return;
            if (world.Transforms.Has(world.NomadCampEntity))
            {
                ref readonly SimTransform2D ct = ref world.Transforms.GetRef(world.NomadCampEntity);
                ox = ct.CurrX + 2f;
                oz = ct.CurrY;
            }
        }
        else if (world.NomadCampEntity.IsValid)
        {
            return;
        }
        int total = Math.Clamp(2 + (world.EscalationLevel / 2) + world.NomadAppeasementCount, 2, 5);
        for (int r = 0; r < total; r++)
        {
            FluidType fuel = r < 1 + (world.NomadAppeasementCount / 2) ? FluidType.AdditiveDiesel : FluidType.CommonDiesel;
            world.SpawnNomadRaider(ox - (r % 2) * 2.5f, oz + ((r - total * 0.5f) * 3.0f), fuel);
        }
        world.Milestones.FirstRaidSpawned = 1;
        world.AudioEvents.Emit(AudioCueKind.LocalAlarmSiren, world.Clock.Tick, ox, oz, cooldownTicks: 60);
    }

    public static void SpawnRaidWave(SimulationWorld world, float originX, float originZ)
    {
        if (world.FactionDiplomacy[1].Status == DiplomacyStatus.Subjugated) return;
        // 1 lead Raider with looted Additive Diesel + 2 flankers on Common Diesel (vulnerable to Cold Crank!).
        world.SpawnNomadRaider(originX, originZ, FluidType.AdditiveDiesel);
        world.SpawnNomadRaider(originX - 2f, originZ - 4f, FluidType.CommonDiesel);
        world.SpawnNomadRaider(originX - 2f, originZ + 4f, FluidType.CommonDiesel);
        world.Milestones.FirstRaidSpawned = 1;
        world.AudioEvents.Emit(AudioCueKind.LocalAlarmSiren, world.Clock.Tick, originX, originZ, cooldownTicks: 60);
    }

    private static EntityId FindPriorityRaiderTarget(SimulationWorld world, float rx, float ry)
    {
        // Symmetrical FoW: raiders only lock onto buildings within rival visibility/radar range (never omnisciently across map).
        EntityId best = EntityId.None;
        float bestScore = float.MaxValue;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            VisualKind k = (VisualKind)buildings[i].DefId;
            if (k is not (VisualKind.BuildingOilWell or VisualKind.BuildingReserveTank or VisualKind.BuildingRadar or VisualKind.BuildingBunker or VisualKind.BuildingBoiler))
                continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            if (!VisibilityAndRadarSystem.IsTargetVisibleToFaction(world, 1, rx, ry, (int)MathF.Floor(bt.CurrX), (int)MathF.Floor(bt.CurrY)))
                continue;
            float d = MathF.Sqrt(((bt.CurrX - rx) * (bt.CurrX - rx)) + ((bt.CurrY - ry) * (bt.CurrY - ry)));
            float weight = k == VisualKind.BuildingOilWell ? 0.65f : k == VisualKind.BuildingRadar ? 0.75f : 1.0f;
            float score = d * weight;
            if (score < bestScore) { bestScore = score; best = bEntities[i]; }
        }
        return best;
    }
}
