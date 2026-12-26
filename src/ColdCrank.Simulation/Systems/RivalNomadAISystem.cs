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
            && (!world.IsM5Enabled || M5WarfareAndDiplomacySystem.AreFactionsHostile(world, 1, 0)))
        {
            SpawnRaidWave(world, -32f, -6f);
        }

        // Escalating Wave Director & timed Nomad Radio Ultimatums (Expedition / M8).
        if (world.IsM8Enabled && world.IsSandboxMode == 0)
        {
            StepWaveDirectorAndUltimatum(world, dt, currentShift);
        }

        // Record SurvivedFirstBlizzard milestone once weather recovers after Severe Blizzard.
        if (currentShift >= 7 && world.Milestones.SurvivedFirstBlizzard == 0)
        {
            world.Milestones.SurvivedFirstBlizzard = 1;
        }

        // Move active raiders toward exposed player targets while obeying Cold Crank physics!
        ThermalTier tier = ClimateState.ClassifyTemp(world.AmbientTempC);
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        uint firstHostileRaw = 0;
        int hostileCount = 0;
        for (int i = 0; i < uEntities.Length; i++)
        {
            if (units[i].FactionId == 0 || units[i].CurrentHp <= 0f) continue;
            if (world.IsM5Enabled && !M5WarfareAndDiplomacySystem.AreFactionsHostile(world, units[i].FactionId, 0)) continue;
            EntityId rid = uEntities[i];
            if (world.ArmoredTrains.Has(rid)) continue; // Rail-bound trains never use off-road Nomad AI.
            ref SimTransform2D tr = ref world.Transforms.GetRef(rid);

            if (world.Vehicles.Has(rid))
            {
                ref VehicleComponent v = ref world.Vehicles.GetRef(rid);
                // Symmetrical Cold Crank: Common Diesel raiders gelify in Severe Blizzard (-40C)!
                if (v.FuelType == FluidType.CommonDiesel && tier >= ThermalTier.SevereBlizzard)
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
                    if (v.Fuel > 0.05f) v.Active = 1;
                }

                if (v.Active != 0 && v.Fuel > 0.05f && units[i].HasMoveOrder == 0)
                {
                    // Retreat to Nomad Camp once carrying substantial looted diesel or heavily damaged!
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
                    }
                }
            }

            if (firstHostileRaw == 0) firstHostileRaw = rid.Raw;
            hostileCount++;
        }

        if (hostileCount > 0)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.NomadRaidIncoming, firstHostileRaw, hostileCount);
        }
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
        if (currentShift >= 2 && world.WaveDirectorTimerTicks >= SimConstants.TicksPerShift * 3)
        {
            world.WaveDirectorTimerTicks = 0;
            world.EscalationLevel = Math.Min(6, world.EscalationLevel + 1);
            if (M5WarfareAndDiplomacySystem.AreFactionsHostile(world, 1, 0))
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
            // Consortium rail spur expansion when hostile (pushes toward deposits!).
            if (world.IsM5Enabled && M5WarfareAndDiplomacySystem.AreFactionsHostile(world, 3, 0))
            {
                int spurX = 27 + world.EscalationLevel * 2;
                if (!world.IsOperationalRailAt(spurX, -34))
                {
                    world.SpawnBuilding(spurX, -34, (ushort)VisualKind.BuildingRailTrack, districtId: 3, factionId: 3);
                }
            }
        }
    }

    public static void SpawnEscalatedRaidWave(SimulationWorld world)
    {
        float ox = -36f, oz = -10f;
        if (world.NomadCampEntity.IsValid && world.Transforms.Has(world.NomadCampEntity))
        {
            ref readonly SimTransform2D ct = ref world.Transforms.GetRef(world.NomadCampEntity);
            ox = ct.CurrX + 2f;
            oz = ct.CurrY;
        }
        int total = Math.Clamp(2 + world.EscalationLevel + world.NomadAppeasementCount, 2, 6);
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
        // 1 lead Raider with looted Additive Diesel + 2 flankers on Common Diesel (vulnerable to Cold Crank!).
        world.SpawnNomadRaider(originX, originZ, FluidType.AdditiveDiesel);
        world.SpawnNomadRaider(originX - 2f, originZ - 4f, FluidType.CommonDiesel);
        world.SpawnNomadRaider(originX - 2f, originZ + 4f, FluidType.CommonDiesel);
        world.Milestones.FirstRaidSpawned = 1;
        world.AudioEvents.Emit(AudioCueKind.LocalAlarmSiren, world.Clock.Tick, originX, originZ, cooldownTicks: 60);
    }

    private static EntityId FindPriorityRaiderTarget(SimulationWorld world, float rx, float ry)
    {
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
            float d = MathF.Sqrt(((bt.CurrX - rx) * (bt.CurrX - rx)) + ((bt.CurrY - ry) * (bt.CurrY - ry)));
            float weight = k == VisualKind.BuildingOilWell ? 0.65f : k == VisualKind.BuildingRadar ? 0.75f : 1.0f;
            float score = d * weight;
            if (score < bestScore) { bestScore = score; best = bEntities[i]; }
        }
        return best;
    }
}
