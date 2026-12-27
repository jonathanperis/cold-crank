using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

public static class CitizenRoutineSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        // Periodically assign idle citizens to new homes and understaffed workplaces (deterministic).
        if ((world.Clock.Tick % 10) == 1)
        {
            AssignIdleWorkforce(world);
        }

        // 1. Reset shift presence counters before evaluating physical positions.
        Span<ShiftSchedule> schedules = world.ShiftSchedules.Data;
        for (int i = 0; i < schedules.Length; i++)
        {
            schedules[i].PresentWorkers = 0;
            schedules[i].PresentDrivers = 0;
            schedules[i].PresentEngineers = 0;
            schedules[i].DelayedArrivals = 0;
        }

        ReadOnlySpan<EntityId> entities = world.CitizenRoutines.Entities;
        Span<CitizenRoutineComponent> routines = world.CitizenRoutines.Data;

        int workers = 0, engineers = 0, drivers = 0, soldiers = 0;
        int hypothermiaCount = 0;
        int delayedCount = 0;
        int refusalCount = 0;
        float moraleSum = 0f;
        bool isM2 = world.IsM2Enabled;

        // Pre-scan ready player producers and gelified targets ONCE per tick (avoids O(C*B) / O(E*P) scans at 5k citizens).
        Span<int> readyProducers = stackalloc int[64];
        int readyCount = 0;
        bool readyOverflow = false;
        {
            ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
            Span<BuildingComponent> bData = world.Buildings.Data;
            for (int bi = 0; bi < bEnts.Length; bi++)
            {
                ref readonly BuildingComponent b = ref bData[bi];
                if (b.FactionId != 0) continue;
                bool ready = (b.DefId == (ushort)VisualKind.BuildingSteelFoundry && b.OutputBuffer >= 6f)
                          || ((b.DefId == (ushort)VisualKind.BuildingGreenhouse || b.DefId == (ushort)VisualKind.BuildingExpeditionCore) && b.OutputBuffer >= 2f);
                if (!ready) continue;
                if (readyCount < readyProducers.Length)
                {
                    readyProducers[readyCount++] = bi;
                }
                else
                {
                    readyOverflow = true;
                    break;
                }
            }
        }

        bool anyGelifiedTarget = false;
        if (isM2)
        {
            Span<PipeNodeComponent> pNodes = world.PipeNodes.Data;
            for (int pi = 0; pi < pNodes.Length; pi++)
            {
                if (pNodes[pi].IsGelified != 0)
                {
                    anyGelifiedTarget = true;
                    break;
                }
            }
            if (!anyGelifiedTarget)
            {
                Span<VehicleComponent> vehs = world.Vehicles.Data;
                for (int vi = 0; vi < vehs.Length; vi++)
                {
                    if (vehs[vi].EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)
                    {
                        anyGelifiedTarget = true;
                        break;
                    }
                }
            }
        }

        for (int i = 0; i < entities.Length; i++)
        {
            EntityId id = entities[i];
            ref CitizenRoutineComponent rt = ref routines[i];
            ref CitizenComponent cit = ref world.Citizens.GetRef(id);
            ref SimTransform2D tr = ref world.Transforms.GetRef(id);

            switch (cit.Class)
            {
                case CitizenClass.Worker: workers++; break;
                case CitizenClass.Engineer: engineers++; break;
                case CitizenClass.Driver: drivers++; break;
                case CitizenClass.Soldier: soldiers++; break;
            }

            if (rt.ColdResistanceTimer > 0f)
            {
                rt.ColdResistanceTimer = MathF.Max(0f, rt.ColdResistanceTimer - dt);
            }

            bool hasProfile = isM2 && world.CitizenProfiles.Has(id);
            float coldMult = 1f;
            float hungerMultTrait = 1f;
            float fatigueMultTrait = 1f;
            float refusalFloor = 42f;
            bool isColdSensitive = false;
            bool isMethodical = false;

            if (hasProfile)
            {
                ref CitizenProfileComponent prof = ref world.CitizenProfiles.GetRef(id);
                coldMult = prof.ColdToleranceMult;
                hungerMultTrait = prof.HungerRateMult;
                fatigueMultTrait = prof.FatigueRateMult;
                refusalFloor = prof.MoraleRefusalFloor;
                isColdSensitive = (prof.Traits & CitizenTraitFlags.ColdSensitive) != 0;
                isMethodical = (prof.Traits & CitizenTraitFlags.Methodical) != 0;
                if (prof.RecoveringFromHospital != 0)
                {
                    coldMult *= 1.20f;
                    prof.RecoveryTimer = MathF.Max(0f, prof.RecoveryTimer - dt);
                    if (prof.RecoveryTimer <= 0.01f) prof.RecoveringFromHospital = 0;
                }
                if (world.Clock.Tick > 0 && (world.Clock.Tick % SimConstants.TicksPerShift) == 0 && rt.Phase == RoutinePhase.Working)
                {
                    prof.ShiftsCompleted++;
                }
            }

            // Skip normal routine for citizens currently hospitalized, training, or garrisoned inside a bunker.
            if (rt.Phase == RoutinePhase.Garrisoned)
            {
                cit.BodyTemp = MathF.Min(37f, cit.BodyTemp + (0.12f * dt));
                cit.Hunger = MathF.Min(90f, cit.Hunger + (0.025f * dt));
                rt.ColdState = cit.BodyTemp >= 35.5f ? ColdStage.Comfortable : ColdStage.Cold;
                moraleSum += cit.Morale;
                continue;
            }
            if (isM2 && rt.Phase is RoutinePhase.Hospitalized or RoutinePhase.Training)
            {
                if (rt.ColdState >= ColdStage.Freezing) hypothermiaCount++;
                moraleSum += cit.Morale;
                continue;
            }

            // Sample local surface, road tier, snow depth, and temperature.
            int tx = (int)MathF.Floor(tr.CurrX);
            int ty = (int)MathF.Floor(tr.CurrY);
            SurfaceCell cell = world.Chunks.GetSurfaceAt(tx, ty);
            float localTemp = world.Chunks.GetTemperatureAt(tx, ty, world.AmbientTempC);
            if (cell.RoadTier == 3) // Heated corridor protects walking citizens.
            {
                localTemp += 14f;
            }

            // Active Engineer purge of gelified pipes / Cold-Crank-stalled vehicles (M2) — still falls through to thermal/hunger/morale vitals!
            bool skipNormalRoutine = false;
            if (isM2 && cit.Class == CitizenClass.Engineer)
            {
                skipNormalRoutine = TryStepEngineerPurge(world, id, ref rt, ref cit, ref tr, dt, hasProfile, isMethodical, anyGelifiedTarget);
            }

            // Determine target entity & phase (ColdSensitive seeks shelter earlier!).
            // Local Alarm shelters non-combatant civilians while keeping Boiler/Hospital/Radar running (docs/08 §4!).
            bool doubleShiftActive = false;
            bool oneShiftOnly = false;
            bool refusedDouble = false;
            bool isMyShift = false;
            if (!skipNormalRoutine)
            {
                if (rt.WorkplaceEntity.IsValid && world.ShiftSchedules.Has(rt.WorkplaceEntity))
                {
                    ref readonly ShiftSchedule ws = ref world.ShiftSchedules.GetRef(rt.WorkplaceEntity);
                    doubleShiftActive = ws.Mode == ShiftMode.DoubleShiftEmergency;
                    oneShiftOnly = ws.Mode == ShiftMode.OneShift12h;
                }
                if (hasProfile)
                {
                    ref CitizenProfileComponent prof = ref world.CitizenProfiles.GetRef(id);
                    if (doubleShiftActive && world.Clock.CurrentShift != rt.AssignedShift &&
                        (cit.Morale < refusalFloor || rt.ShiftFatigue >= 65f))
                    {
                        prof.RefusingDoubleShift = 1;
                        refusedDouble = true;
                        refusalCount++;
                        prof.PushThought(CitizenThoughtKind.RefusedDoubleShift, world.Clock.Tick);
                    }
                    else
                    {
                        prof.RefusingDoubleShift = 0;
                    }
                }
                isMyShift = (doubleShiftActive && !refusedDouble) ||
                    (oneShiftOnly ? world.Clock.CurrentShift == ShiftPhase.Day && rt.AssignedShift == ShiftPhase.Day
                                  : world.Clock.CurrentShift == rt.AssignedShift);
                if (cit.Class == CitizenClass.Worker && TryStepCargoHaul(world, ref rt, ref cit, ref tr, cell, dt, readyProducers, readyCount, readyOverflow))
                {
                    skipNormalRoutine = true;
                }
            }

            if (!skipNormalRoutine)
            {
            bool localAlarmShelter = false;
            bool evacuating = false;
            if (world.IsM3Enabled && cit.IsMilitia == 0 && cit.Class != CitizenClass.Soldier && rt.HomeEntity.IsValid)
            {
                int distId = world.Buildings.Has(rt.HomeEntity) ? world.Buildings.GetRef(rt.HomeEntity).DistrictId : 0;
                if (distId >= 0 && distId < world.DistrictPolicies.Length)
                {
                    DistrictSecurityState sec = world.DistrictPolicies[distId].SecurityState;
                    if (sec == DistrictSecurityState.Evacuate)
                    {
                        evacuating = true;
                    }
                    else if (sec == DistrictSecurityState.LocalAlarm)
                    {
                        bool vitalJob = rt.WorkplaceEntity.IsValid && world.Buildings.Has(rt.WorkplaceEntity) &&
                            world.Buildings.GetRef(rt.WorkplaceEntity).DefId is
                                (ushort)VisualKind.BuildingBoiler or
                                (ushort)VisualKind.BuildingOilWell or
                                (ushort)VisualKind.BuildingRefinery or
                                (ushort)VisualKind.BuildingChemicalPlant or
                                (ushort)VisualKind.BuildingAdditiveRefinery or
                                (ushort)VisualKind.BuildingHospital or
                                (ushort)VisualKind.BuildingRadar;
                        localAlarmShelter = !vitalJob;
                    }
                }
            }

            EntityId evacSafeTarget = evacuating ? FindEvacuationDestination(world, world.Buildings.Has(rt.HomeEntity) ? world.Buildings.GetRef(rt.HomeEntity).DistrictId : 0) : EntityId.None;
            bool needsUrgentShelter = rt.ColdState == ColdStage.SevereHypothermia ||
                (hasProfile && isColdSensitive && cit.BodyTemp < 33.2f) ||
                localAlarmShelter;
            EntityId target = rt.HomeEntity;
            if (evacSafeTarget.IsValid)
            {
                rt.Phase = RoutinePhase.SeekingShelter;
                target = evacSafeTarget;
            }
            else if (needsUrgentShelter && rt.HomeEntity.IsValid)
            {
                rt.Phase = RoutinePhase.SeekingShelter;
                target = rt.HomeEntity;
            }
            else if (isMyShift && rt.WorkplaceEntity.IsValid && world.Entities.IsAlive(rt.WorkplaceEntity))
            {
                target = rt.WorkplaceEntity;
                ref readonly SimTransform2D wt = ref world.Transforms.GetRef(target);
                float dist = Distance(tr.CurrX, tr.CurrY, wt.CurrX, wt.CurrY);
                if (dist <= 2.1f)
                {
                    rt.Phase = RoutinePhase.Working;
                    if (world.ShiftSchedules.Has(target))
                    {
                        ref ShiftSchedule ws = ref world.ShiftSchedules.GetRef(target);
                        if (cit.Class == CitizenClass.Driver)
                        {
                            ws.PresentDrivers++;
                        }
                        else if (isM2 && cit.Class == CitizenClass.Engineer)
                        {
                            ws.PresentEngineers++;
                        }
                        else
                        {
                            ws.PresentWorkers++;
                        }

                        if (doubleShiftActive && world.Clock.CurrentShift != rt.AssignedShift)
                        {
                            rt.ShiftFatigue = MathF.Min(100f, rt.ShiftFatigue + (0.28f * fatigueMultTrait * dt));
                            ws.FatigueAccumulator = MathF.Min(100f, ws.FatigueAccumulator + (0.08f * dt));
                            cit.Morale = MathF.Max(0f, cit.Morale - (0.14f * fatigueMultTrait * dt));
                            if (hasProfile)
                            {
                                world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.DoubleShiftExhausted, world.Clock.Tick);
                            }
                        }
                    }

                    if (hasProfile && world.Buildings.Has(target))
                    {
                        bool starvedWp = (world.Buildings.GetRef(target).Flags & BuildingFlags.StarvedOfFuel) != 0;
                        if (starvedWp)
                        {
                            world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.WorkplaceColdOrStarved, world.Clock.Tick);
                        }
                    }
                }
                else
                {
                    rt.Phase = RoutinePhase.CommutingToWork;
                    rt.DelayedTicksThisShift++;
                    if (world.ShiftSchedules.Has(target))
                    {
                        world.ShiftSchedules.GetRef(target).DelayedArrivals = 1;
                    }
                    if (rt.DelayedTicksThisShift == 25)
                    {
                        world.Economy.TotalDelayedShiftEvents++;
                        if (hasProfile && cell.SnowDepth >= 40)
                        {
                            world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.SnowDelayedCommute, world.Clock.Tick);
                        }
                    }
                    if (hasProfile && cell.RoadTier > 0 && cell.SnowDepth < 12 && rt.DelayedTicksThisShift < 12)
                    {
                        world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.PlowClearedRoad, world.Clock.Tick);
                    }
                    delayedCount++;
                }
            }
            else
            {
                rt.DelayedTicksThisShift = 0;
                float hungerThreshold = hasProfile && (world.CitizenProfiles.GetRef(id).Traits & CitizenTraitFlags.FastMetabolism) != 0 ? 22f : 28f;
                EntityId canteenTarget = cit.Hunger >= hungerThreshold ? FindNearestStockedCanteen(world, tr.CurrX, tr.CurrY) : EntityId.None;
                if (canteenTarget.IsValid)
                {
                    target = canteenTarget;
                    ref readonly SimTransform2D ct = ref world.Transforms.GetRef(target);
                    if (Distance(tr.CurrX, tr.CurrY, ct.CurrX, ct.CurrY) <= 2.1f)
                    {
                        rt.Phase = RoutinePhase.Eating;
                        ref CanteenComponent canteen = ref world.Canteens.GetRef(target);
                        canteen.HotMealsBuffer -= 1f;
                        cit.Hunger = MathF.Max(0f, cit.Hunger - 60f);
                        float mealCap = (isM2 && world.Climate.CurrentTier >= ThermalTier.SevereBlizzard) ? 88f : 100f;
                        cit.Morale = MathF.Min(mealCap, MathF.Max(cit.Morale, MathF.Min(mealCap, cit.Morale + 12f)));
                        rt.ColdResistanceTimer = 90f; // Hot meal grants cold resistance!
                        world.Economy.TotalMealsServed++;
                        if (hasProfile)
                        {
                            ref CitizenProfileComponent prof = ref world.CitizenProfiles.GetRef(id);
                            prof.MealsEaten++;
                            prof.PushThought(CitizenThoughtKind.HotMealGrateful, world.Clock.Tick);
                        }
                    }
                    else
                    {
                        rt.Phase = RoutinePhase.CommutingToCanteen;
                    }
                }
                else if (rt.HomeEntity.IsValid && world.Entities.IsAlive(rt.HomeEntity))
                {
                    if (hasProfile && cit.Hunger >= 65f)
                    {
                        world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.HungryNoMeal, world.Clock.Tick);
                    }
                    target = rt.HomeEntity;
                    ref readonly SimTransform2D ht = ref world.Transforms.GetRef(target);
                    if (Distance(tr.CurrX, tr.CurrY, ht.CurrX, ht.CurrY) <= 2.1f)
                    {
                        rt.Phase = RoutinePhase.AtHome;
                        rt.ShiftFatigue = MathF.Max(0f, rt.ShiftFatigue - (0.30f * dt));
                        if (hasProfile)
                        {
                            if (localTemp < -2f)
                                world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.HousingTooCold, world.Clock.Tick);
                            else if (cit.Morale >= 75f)
                                world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.WarmAndContent, world.Clock.Tick);
                        }
                    }
                    else
                    {
                        rt.Phase = RoutinePhase.CommutingHome;
                    }
                }
            }

            // Move physically with RoadTier, SnowDepth, Cold, and Hunger speed modifiers.
            if (target.IsValid && world.Entities.IsAlive(target) &&
                rt.Phase is RoutinePhase.CommutingToWork or RoutinePhase.CommutingToCanteen or RoutinePhase.CommutingHome or RoutinePhase.SeekingShelter)
            {
                ref readonly SimTransform2D tgt = ref world.Transforms.GetRef(target);
                float dx = tgt.CurrX - tr.CurrX;
                float dy = tgt.CurrY - tr.CurrY;
                float dist = MathF.Sqrt((dx * dx) + (dy * dy));
                if (dist > 0.05f)
                {
                    float baseSpeed = cell.RoadTier switch
                    {
                        3 => 3.8f,
                        2 => 3.6f,
                        1 => 2.8f,
                        _ => 2.0f,
                    };
                    float snowPenalty = 1f - ((cell.SnowDepth / 255f) * 0.68f);
                    if (snowPenalty < 0.28f) snowPenalty = 0.28f;
                    float coldPenalty = rt.ColdState switch
                    {
                        ColdStage.Cold => 0.78f,
                        ColdStage.Freezing => 0.55f,
                        ColdStage.SevereHypothermia => 0.35f,
                        _ => 1f,
                    };
                    float hungerPenalty = cit.Hunger > 70f ? 0.80f : 1f;
                    float speed = baseSpeed * snowPenalty * coldPenalty * hungerPenalty;
                    float step = MathF.Min(dist, speed * dt);
                    world.Navigation.GetCitizenMoveDirection(world, tr.CurrX, tr.CurrY, tgt.CurrX, tgt.CurrY, out float dirX, out float dirY);
                    tr.CurrX += dirX * step;
                    tr.CurrY += dirY * step;
                }
            }
            } // end if (!skipNormalRoutine)

            // Thermal vitals: indoors shelter warmth ONLY when physically inside (never SeekingShelter outdoors!).
            float effectiveTemp = localTemp;
            if (isM2 && rt.Phase is RoutinePhase.AtHome or RoutinePhase.Eating && localTemp > world.AmbientTempC + 6f)
            {
                // Brutalist concrete walls retain Boiler warmth inside the district thermal umbrella.
                effectiveTemp += 16f;
            }
            if (rt.Phase == RoutinePhase.Working && rt.WorkplaceEntity.IsValid && world.Buildings.Has(rt.WorkplaceEntity))
            {
                ref readonly BuildingComponent wb = ref world.Buildings.GetRef(rt.WorkplaceEntity);
                bool fueledWorkplace = (wb.Flags & BuildingFlags.StarvedOfFuel) == 0;
                if (fueledWorkplace && wb.DefId is
                    (ushort)VisualKind.BuildingBoiler or
                    (ushort)VisualKind.BuildingRefinery or
                    (ushort)VisualKind.BuildingOilWell or
                    (ushort)VisualKind.BuildingSteelFoundry or
                    (ushort)VisualKind.BuildingSnowplowGarage or
                    (ushort)VisualKind.BuildingCanteen or
                    (ushort)VisualKind.BuildingGreenhouse)
                {
                    effectiveTemp = MathF.Max(effectiveTemp + 22f, -1f); // Active industrial combustion/shelter warmth (Housing still relies on Boiler).
                }
                else if (isM2 && fueledWorkplace && wb.DefId is
                    (ushort)VisualKind.BuildingChemicalPlant or
                    (ushort)VisualKind.BuildingAdditiveRefinery or
                    (ushort)VisualKind.BuildingHospital or
                    (ushort)VisualKind.BuildingRadar or
                    (ushort)VisualKind.BuildingTechSchool or
                    (ushort)VisualKind.BuildingDrivingCenter)
                {
                    effectiveTemp = MathF.Max(effectiveTemp + 22f, -1f);
                }
                else if (world.IsM3Enabled && fueledWorkplace && wb.DefId is
                    (ushort)VisualKind.BuildingAmmoFactory or
                    (ushort)VisualKind.BuildingDualFactory or
                    (ushort)VisualKind.BuildingBarracks or
                    (ushort)VisualKind.BuildingMilitiaArmory or
                    (ushort)VisualKind.BuildingBunker or
                    (ushort)VisualKind.BuildingTrainStation or
                    (ushort)VisualKind.BuildingRivalOutpost)
                {
                    effectiveTemp = MathF.Max(effectiveTemp + 22f, -1f);
                }
            }

            ColdStage prevCold = rt.ColdState;
            bool indoorsWarm = (rt.Phase is RoutinePhase.AtHome or RoutinePhase.Working or RoutinePhase.Eating) && effectiveTemp >= -4f;
            if (indoorsWarm || effectiveTemp >= 2f)
            {
                cit.BodyTemp = MathF.Min(37f, cit.BodyTemp + (0.22f * dt));
            }
            else if (effectiveTemp < -2f)
            {
                float hungerMult = cit.Hunger > 65f ? 1.45f : 1f;
                float mealMult = rt.ColdResistanceTimer > 0f ? 0.55f : 1f;
                float chill = ((-effectiveTemp) * 0.0045f) * hungerMult * mealMult * coldMult * dt;
                cit.BodyTemp = MathF.Max(28f, cit.BodyTemp - chill);
            }

            rt.ColdState = cit.BodyTemp >= 35.5f ? ColdStage.Comfortable
                : cit.BodyTemp >= 33.5f ? ColdStage.Cold
                : cit.BodyTemp >= 31.0f ? ColdStage.Freezing
                : ColdStage.SevereHypothermia;

            if (rt.ColdState >= ColdStage.Freezing)
            {
                hypothermiaCount++;
                if (hasProfile && prevCold < ColdStage.Freezing)
                {
                    ref CitizenProfileComponent prof = ref world.CitizenProfiles.GetRef(id);
                    prof.HypothermiaEpisodes++;
                    prof.PushThought(CitizenThoughtKind.FreezingOutdoors, world.Clock.Tick);
                }
            }

            // Hunger & Morale dynamics.
            float hungerRate = (rt.Phase == RoutinePhase.Working ? 0.14f : 0.06f) * hungerMultTrait;
            cit.Hunger = MathF.Min(100f, cit.Hunger + (hungerRate * dt));
            if (rt.ColdState >= ColdStage.Freezing || cit.Hunger > 75f)
            {
                cit.Morale = MathF.Max(0f, cit.Morale - (0.25f * dt));
            }
            else if (isM2 && world.Climate.CurrentTier >= ThermalTier.SevereBlizzard)
            {
                bool isStoic = hasProfile && (world.CitizenProfiles.GetRef(id).Traits & CitizenTraitFlags.Stoic) != 0;
                float stormStress = (rt.Phase == RoutinePhase.AtHome && localTemp >= -2f) ? 0.03f : 0.09f;
                if (isStoic) stormStress *= 0.5f;
                cit.Morale = MathF.Max(0f, cit.Morale - (stormStress * dt));
            }
            else if (rt.Phase == RoutinePhase.AtHome && localTemp >= -2f && cit.Hunger < 55f)
            {
                float maxHomeMorale = (isM2 && world.Climate.CurrentTier >= ThermalTier.IntenseCold) ? 88f : 100f;
                if (cit.Morale < maxHomeMorale)
                {
                    cit.Morale = MathF.Min(maxHomeMorale, cit.Morale + (0.16f * dt));
                }
            }

            // Real mortality from sustained untreated Severe Hypothermia or Starvation (60s rescue grace window!).
            if (cit.BodyTemp <= 29.0f)
            {
                rt.CriticalExposureSeconds += dt;
                if (rt.CriticalExposureSeconds >= 60f)
                {
                    cit.Health = MathF.Max(0f, cit.Health - (0.65f * dt));
                }
            }
            else if (cit.Hunger >= 99.0f)
            {
                rt.CriticalExposureSeconds += dt;
                if (rt.CriticalExposureSeconds >= 60f)
                {
                    cit.Health = MathF.Max(0f, cit.Health - (0.55f * dt));
                }
            }
            else
            {
                rt.CriticalExposureSeconds = MathF.Max(0f, rt.CriticalExposureSeconds - (dt * 0.5f));
            }

            if (cit.Health <= 0f)
            {
                world.TotalCitizensDied++;
                world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.CitizenCasualty, id.Raw, world.TotalCitizensDied);
                ClearVehicleDriverReference(world, id);
                world.QueueDestroyEntity(id);
                continue;
            }

            moraleSum += cit.Morale;
        }
        world.FlushPendingDestroys();

        world.Economy.WorkerCount = workers;
        world.Economy.EngineerCount = engineers;
        world.Economy.DriverCount = drivers;
        world.Economy.SoldierCount = soldiers;
        world.Economy.HypothermiaCount = hypothermiaCount;
        world.Economy.AvgMorale = entities.Length > 0 ? moraleSum / entities.Length : 80f;

        if (world.Economy.AvgMorale < 30f)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.WorkerStrike, 0, world.Economy.AvgMorale);
        }

        if (world.IsM8Enabled && world.IsSandboxMode == 0)
        {
            StepOrganicPopulationGrowthAndRefugees(world);
        }

        if (isM2)
        {
            world.Economy.DoubleShiftRefusalsCount = refusalCount;
            if (refusalCount >= 2)
            {
                world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.DoubleShiftRefusals, 0, refusalCount);
            }
            if ((world.Clock.Tick % 10) == 0)
            {
                UpdateThoughtHistogram(world);
            }
        }

        if (hypothermiaCount > 0)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.CitizenHypothermia, 0, hypothermiaCount);
        }
        if (delayedCount > 4)
        {
            world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.ShiftDelayed, 0, delayedCount);
        }
    }

    public static float GetMoraleProductionMultiplier(SimulationWorld world)
    {
        float m = world.Economy.AvgMorale;
        if (m >= 75f) return 1.10f;
        if (m >= 50f) return 1.00f;
        if (m >= 30f) return 0.75f;
        return 0.45f; // Active slowdown / strike warning.
    }

    private static void ClearVehicleDriverReference(SimulationWorld world, EntityId deadCitizen)
    {
        Span<VehicleComponent> vehs = world.Vehicles.Data;
        for (int i = 0; i < vehs.Length; i++)
        {
            if (vehs[i].DriverEntity.Raw == deadCitizen.Raw)
            {
                vehs[i].DriverEntity = EntityId.None;
            }
        }
    }

    private static EntityId FindEvacuationDestination(SimulationWorld world, int fromDistrict)
    {
        ReadOnlySpan<EntityId> hEnts = world.Housings.Entities;
        for (int i = 0; i < hEnts.Length; i++)
        {
            EntityId hid = hEnts[i];
            if (!world.Buildings.Has(hid)) continue;
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(hid);
            if (b.FactionId != 0 || b.DistrictId == fromDistrict || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (world.Housings.GetRef(hid).Occupied < world.Housings.GetRef(hid).Capacity) return hid;
        }
        ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
        for (int i = 0; i < bEnts.Length; i++)
        {
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(bEnts[i]);
            if (b.FactionId == 0 && b.DistrictId != fromDistrict && b.DefId == (ushort)VisualKind.BuildingExpeditionCore)
            {
                return bEnts[i];
            }
        }
        return EntityId.None;
    }

    private static void StepOrganicPopulationGrowthAndRefugees(SimulationWorld world)
    {
        int totalCap = 0, totalOcc = 0;
        Span<HousingComponent> housings = world.Housings.Data;
        for (int i = 0; i < housings.Length; i++)
        {
            totalCap += housings[i].Capacity;
            totalOcc += housings[i].Occupied;
        }
        int spareBeds = totalCap - totalOcc;
        if (spareBeds >= 2 && world.Economy.AvgMorale >= 60f && world.Economy.HotMeals >= 4f && world.Economy.HypothermiaCount == 0)
        {
            world.PopulationGrowthTimerTicks++;
            if (world.PopulationGrowthTimerTicks >= 450) // ~45s
            {
                world.PopulationGrowthTimerTicks = 0;
                EntityId home = world.Housings.Count > 0 ? world.Housings.Entities[0] : EntityId.None;
                float sx = 0f, sy = 0f;
                if (home.IsValid && world.Transforms.Has(home))
                {
                    sx = world.Transforms.GetRef(home).CurrX + 1.5f;
                    sy = world.Transforms.GetRef(home).CurrY + 1.5f;
                }
                EntityId cid = world.SpawnCitizen(sx, sy, CitizenClass.Worker);
                world.CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = home, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.AtHome });
            }
        }

        world.RefugeeConvoyTimerTicks++;
        if (world.RefugeeConvoyTimerTicks >= SimConstants.TicksPerShift * 2 && world.Citizens.Count < 4800)
        {
            world.RefugeeConvoyTimerTicks = 0;
            int arrive = 3 + world.SimRng.NextInt(0, 3); // 3..5 refugees
            EntityId core = EntityId.None;
            for (int i = 0; i < world.Buildings.Count; i++)
            {
                if (world.Buildings.Data[i].FactionId == 0 && world.Buildings.Data[i].DefId == (ushort)VisualKind.BuildingExpeditionCore)
                {
                    core = world.Buildings.Entities[i];
                    break;
                }
            }
            for (int r = 0; r < arrive; r++)
            {
                float rx = -38f + (r * 1.4f);
                float ry = 22f + ((r % 2) * 1.2f);
                EntityId cid = world.SpawnCitizen(rx, ry, r == 0 ? CitizenClass.Engineer : CitizenClass.Worker);
                world.Citizens.GetRef(cid).Morale = 52f;
                world.CitizenRoutines.Add(cid, new CitizenRoutineComponent { HomeEntity = core, AssignedShift = ShiftPhase.Day, Phase = RoutinePhase.CommutingHome });
            }
            world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.RefugeeConvoyArrived, 0, arrive);
        }
    }

    private static void AssignIdleWorkforce(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> cEntities = world.CitizenRoutines.Entities;
        Span<CitizenRoutineComponent> routines = world.CitizenRoutines.Data;

        // 1. Recompute housing occupancy & assign homeless citizens.
        Span<HousingComponent> housings = world.Housings.Data;
        for (int h = 0; h < housings.Length; h++)
        {
            housings[h].Occupied = 0;
        }
        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId home = routines[i].HomeEntity;
            if (home.IsValid && world.Housings.Has(home))
            {
                ref HousingComponent hc = ref world.Housings.GetRef(home);
                if (hc.Occupied < hc.Capacity) hc.Occupied++;
            }
        }
        int nextHousing = 0;
        ReadOnlySpan<EntityId> hEntities = world.Housings.Entities;
        for (int i = 0; i < cEntities.Length; i++)
        {
            if (routines[i].HomeEntity.IsValid && world.Entities.IsAlive(routines[i].HomeEntity))
            {
                continue;
            }
            while (nextHousing < hEntities.Length &&
                   (housings[nextHousing].Occupied >= housings[nextHousing].Capacity ||
                    !world.Buildings.Has(hEntities[nextHousing]) ||
                    world.Buildings.GetRef(hEntities[nextHousing]).FactionId != 0 ||
                    world.Buildings.GetRef(hEntities[nextHousing]).DefId == (ushort)VisualKind.BuildingRuined))
            {
                nextHousing++;
            }
            if (nextHousing < hEntities.Length)
            {
                routines[i].HomeEntity = hEntities[nextHousing];
                housings[nextHousing].Occupied++;
            }
        }

        // 2. Count assigned Day/Night Workers and Drivers per workplace, then fill vacancies.
        ReadOnlySpan<EntityId> sEntities = world.ShiftSchedules.Entities;
        Span<ShiftSchedule> schedules = world.ShiftSchedules.Data;
        int sCount = sEntities.Length;
        if (sCount == 0)
        {
            return;
        }

        Span<byte> dayW = sCount <= 128 ? stackalloc byte[sCount] : new byte[sCount];
        Span<byte> nightW = sCount <= 128 ? stackalloc byte[sCount] : new byte[sCount];
        Span<byte> dayD = sCount <= 128 ? stackalloc byte[sCount] : new byte[sCount];
        Span<byte> nightD = sCount <= 128 ? stackalloc byte[sCount] : new byte[sCount];
        Span<byte> dayE = sCount <= 128 ? stackalloc byte[sCount] : new byte[sCount];
        Span<byte> nightE = sCount <= 128 ? stackalloc byte[sCount] : new byte[sCount];

        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId wp = routines[i].WorkplaceEntity;
            if (!wp.IsValid || !world.ShiftSchedules.Has(wp))
            {
                continue;
            }

            int idx = world.ShiftSchedules.TryGetDenseIndex(wp);
            if (idx < 0) continue;

            CitizenClass cls = world.Citizens.GetRef(cEntities[i]).Class;
            bool isDay = routines[i].AssignedShift == ShiftPhase.Day;
            if (cls == CitizenClass.Driver)
            {
                if (isDay) dayD[idx]++; else nightD[idx]++;
            }
            else if (world.IsM2Enabled && cls == CitizenClass.Engineer)
            {
                if (isDay) dayE[idx]++; else nightE[idx]++;
            }
            else if (cls == CitizenClass.Worker)
            {
                if (isDay) dayW[idx]++; else nightW[idx]++;
            }
        }

        // Assign idle reserve citizens: Day shifts first, then Night shifts (skip Night if OneShift12h).
        // Use monotonic per-class cursors so total assignment across all workplaces stays O(C + S) while preserving exact ascending index order.
        for (int pass = 0; pass < 2; pass++)
        {
            ShiftPhase targetShift = pass == 0 ? ShiftPhase.Day : ShiftPhase.Night;
            int nextW = 0, nextD = 0, nextE = 0;
            for (int w = 0; w < sCount; w++)
            {
                if (targetShift == ShiftPhase.Night && schedules[w].Mode == ShiftMode.OneShift12h)
                {
                    continue;
                }
                if (!world.Buildings.Has(sEntities[w]) ||
                    world.Buildings.GetRef(sEntities[w]).FactionId != 0 ||
                    world.Buildings.GetRef(sEntities[w]).DefId == (ushort)VisualKind.BuildingRuined)
                {
                    continue;
                }

                byte needW = schedules[w].RequiredWorkers;
                byte haveW = targetShift == ShiftPhase.Day ? dayW[w] : nightW[w];
                byte needD = schedules[w].RequiredDrivers;
                byte haveD = targetShift == ShiftPhase.Day ? dayD[w] : nightD[w];
                byte needE = world.IsM2Enabled ? schedules[w].RequiredEngineers : (byte)0;
                byte haveE = targetShift == ShiftPhase.Day ? dayE[w] : nightE[w];

                while (haveW < needW && nextW < cEntities.Length)
                {
                    int i = nextW++;
                    if (routines[i].WorkplaceEntity.IsValid && world.Entities.IsAlive(routines[i].WorkplaceEntity)) continue;
                    if (routines[i].Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.PurgingColdCrank or RoutinePhase.Garrisoned) continue;
                    ref readonly CitizenComponent cc = ref world.Citizens.GetRef(cEntities[i]);
                    if (cc.Class != CitizenClass.Worker || cc.Hunger >= 40f || routines[i].ColdState >= ColdStage.Freezing) continue;
                    routines[i].WorkplaceEntity = sEntities[w];
                    routines[i].AssignedShift = targetShift;
                    routines[i].Phase = RoutinePhase.CommutingToWork;
                    haveW++;
                    if (targetShift == ShiftPhase.Day) dayW[w] = haveW; else nightW[w] = haveW;
                }
                while (haveD < needD && nextD < cEntities.Length)
                {
                    int i = nextD++;
                    if (routines[i].WorkplaceEntity.IsValid && world.Entities.IsAlive(routines[i].WorkplaceEntity)) continue;
                    if (routines[i].Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.PurgingColdCrank or RoutinePhase.Garrisoned) continue;
                    ref readonly CitizenComponent cc = ref world.Citizens.GetRef(cEntities[i]);
                    if (cc.Class != CitizenClass.Driver || cc.Hunger >= 40f || routines[i].ColdState >= ColdStage.Freezing) continue;
                    bool drivesVehicle = false;
                    Span<VehicleComponent> allVehs = world.Vehicles.Data;
                    for (int vi = 0; vi < allVehs.Length; vi++)
                    {
                        if (allVehs[vi].DriverEntity.Raw == cEntities[i].Raw) { drivesVehicle = true; break; }
                    }
                    if (drivesVehicle) continue;
                    routines[i].WorkplaceEntity = sEntities[w];
                    routines[i].AssignedShift = targetShift;
                    routines[i].Phase = RoutinePhase.CommutingToWork;
                    haveD++;
                    if (targetShift == ShiftPhase.Day) dayD[w] = haveD; else nightD[w] = haveD;
                }
                while (haveE < needE && nextE < cEntities.Length)
                {
                    int i = nextE++;
                    if (routines[i].WorkplaceEntity.IsValid && world.Entities.IsAlive(routines[i].WorkplaceEntity)) continue;
                    if (routines[i].Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.PurgingColdCrank or RoutinePhase.Garrisoned) continue;
                    ref readonly CitizenComponent cc = ref world.Citizens.GetRef(cEntities[i]);
                    if (cc.Class != CitizenClass.Engineer || cc.Hunger >= 40f || routines[i].ColdState >= ColdStage.Freezing) continue;
                    routines[i].WorkplaceEntity = sEntities[w];
                    routines[i].AssignedShift = targetShift;
                    routines[i].Phase = RoutinePhase.CommutingToWork;
                    haveE++;
                    if (targetShift == ShiftPhase.Day) dayE[w] = haveE; else nightE[w] = haveE;
                }
            }
        }
    }

    private static bool TryStepCargoHaul(
        SimulationWorld world,
        ref CitizenRoutineComponent rt,
        ref CitizenComponent cit,
        ref SimTransform2D tr,
        SurfaceCell cell,
        float dt,
        ReadOnlySpan<int> readyProducers,
        int readyCount,
        bool readyOverflow)
    {
        // Don't interrupt severe hypothermia or hospital recovery.
        if (rt.ColdState == ColdStage.SevereHypothermia)
        {
            return false;
        }

        // Already carrying physical cargo -> deliver to HaulTargetEntity.
        if (rt.CarriedSteel > 0.01f || rt.CarriedRawFood > 0.01f)
        {
            bool carryingSteel = rt.CarriedSteel > 0.01f;
            EntityId dst = rt.HaulTargetEntity;
            if (!dst.IsValid || !world.Entities.IsAlive(dst) || !world.Buildings.Has(dst)
                || world.Buildings.GetRef(dst).DefId == (ushort)VisualKind.BuildingRuined)
            {
                dst = carryingSteel
                    ? FindNearestSteelDropoff(world, tr.CurrX, tr.CurrY, rt.HomeEntity)
                    : FindNearestCanteenWithSpace(world, tr.CurrX, tr.CurrY);
                rt.HaulTargetEntity = dst;
            }
            if (!dst.IsValid)
            {
                return false;
            }

            rt.Phase = RoutinePhase.HaulingCargo;
            ref readonly SimTransform2D dtTr = ref world.Transforms.GetRef(dst);
            float dist = Distance(tr.CurrX, tr.CurrY, dtTr.CurrX, dtTr.CurrY);
            if (dist <= 3.5f)
            {
                if (carryingSteel)
                {
                    world.Economy.Steel += rt.CarriedSteel;
                    world.Economy.TotalSteelProduced += rt.CarriedSteel;
                    rt.CarriedSteel = 0f;
                }
                else if (world.Canteens.Has(dst))
                {
                    ref CanteenComponent c = ref world.Canteens.GetRef(dst);
                    float space = MathF.Max(0f, c.MaxBuffer - c.RawFoodBuffer);
                    float deposit = MathF.Min(rt.CarriedRawFood, space);
                    c.RawFoodBuffer += deposit;
                    rt.CarriedRawFood -= deposit;
                    if (rt.CarriedRawFood > 0.01f)
                    {
                        EntityId alt = FindNearestCanteenWithSpace(world, tr.CurrX, tr.CurrY);
                        if (alt.IsValid && alt != dst)
                        {
                            rt.HaulTargetEntity = alt;
                            return true;
                        }
                        // All canteens full: hold remainder or drop safely next tick.
                        rt.CarriedRawFood = 0f;
                    }
                }
                else
                {
                    rt.CarriedRawFood = 0f;
                }

                rt.HaulTargetEntity = EntityId.None;
                rt.Phase = rt.WorkplaceEntity.IsValid ? RoutinePhase.CommutingToWork : RoutinePhase.AtHome;
                return true;
            }

            float baseSpeed = cell.RoadTier switch
            {
                3 => 3.8f,
                2 => 3.6f,
                1 => 2.8f,
                _ => 2.0f,
            };
            float snowPenalty = MathF.Max(0.28f, 1f - ((cell.SnowDepth / 255f) * 0.68f));
            float step = MathF.Min(dist, baseSpeed * snowPenalty * dt);
            world.Navigation.GetCitizenMoveDirection(world, tr.CurrX, tr.CurrY, dtTr.CurrX, dtTr.CurrY, out float dirX, out float dirY);
            tr.CurrX += dirX * step;
            tr.CurrY += dirY * step;
            return true;
        }

        // Already walking to pick up cargo from a producer building.
        if (rt.Phase == RoutinePhase.HaulingCargo && rt.HaulTargetEntity.IsValid)
        {
            EntityId src = rt.HaulTargetEntity;
            if (!world.Entities.IsAlive(src) || !world.Buildings.Has(src))
            {
                rt.HaulTargetEntity = EntityId.None;
                rt.Phase = RoutinePhase.AtHome;
                return false;
            }
            ref BuildingComponent sb = ref world.Buildings.GetRef(src);
            bool isFoundry = sb.DefId == (ushort)VisualKind.BuildingSteelFoundry;
            bool isGh = sb.DefId == (ushort)VisualKind.BuildingGreenhouse || sb.DefId == (ushort)VisualKind.BuildingExpeditionCore;
            float threshold = isFoundry ? 6f : 2f;
            if ((!isFoundry && !isGh) || sb.OutputBuffer < threshold)
            {
                rt.HaulTargetEntity = EntityId.None;
                rt.Phase = RoutinePhase.AtHome;
                return false;
            }

            ref readonly SimTransform2D stTr = ref world.Transforms.GetRef(src);
            float dist = Distance(tr.CurrX, tr.CurrY, stTr.CurrX, stTr.CurrY);
            if (dist <= 3.5f)
            {
                if (isFoundry)
                {
                    EntityId drop = FindNearestSteelDropoff(world, stTr.CurrX, stTr.CurrY, rt.HomeEntity);
                    if (drop.IsValid)
                    {
                        float take = MathF.Min(12f, sb.OutputBuffer);
                        sb.OutputBuffer -= take;
                        rt.CarriedSteel = take;
                        rt.HaulTargetEntity = drop;
                        return true;
                    }
                }
                else
                {
                    EntityId canteen = FindNearestCanteenWithSpace(world, stTr.CurrX, stTr.CurrY);
                    if (canteen.IsValid)
                    {
                        float take = MathF.Min(10f, sb.OutputBuffer);
                        sb.OutputBuffer -= take;
                        rt.CarriedRawFood = take;
                        rt.HaulTargetEntity = canteen;
                        return true;
                    }
                }
                rt.HaulTargetEntity = EntityId.None;
                rt.Phase = RoutinePhase.AtHome;
                return false;
            }

            float baseSpeed = cell.RoadTier switch { 3 => 3.8f, 2 => 3.6f, 1 => 2.8f, _ => 2.0f };
            float snowPenalty = MathF.Max(0.28f, 1f - ((cell.SnowDepth / 255f) * 0.68f));
            float step = MathF.Min(dist, baseSpeed * snowPenalty * dt);
            world.Navigation.GetCitizenMoveDirection(world, tr.CurrX, tr.CurrY, stTr.CurrX, stTr.CurrY, out float dirX, out float dirY);
            tr.CurrX += dirX * step;
            tr.CurrY += dirY * step;
            return true;
        }

        // Assigned Foundry / Greenhouse worker picks up output buffer directly when ready (keeps shift simple).
        if (rt.Phase == RoutinePhase.Working && rt.WorkplaceEntity.IsValid && world.Buildings.Has(rt.WorkplaceEntity))
        {
            ref BuildingComponent wb = ref world.Buildings.GetRef(rt.WorkplaceEntity);
            if (wb.DefId == (ushort)VisualKind.BuildingSteelFoundry && wb.OutputBuffer >= 6f)
            {
                EntityId drop = FindNearestSteelDropoff(world, tr.CurrX, tr.CurrY, rt.HomeEntity);
                if (drop.IsValid)
                {
                    float take = MathF.Min(12f, wb.OutputBuffer);
                    wb.OutputBuffer -= take;
                    rt.CarriedSteel = take;
                    rt.HaulTargetEntity = drop;
                    rt.Phase = RoutinePhase.HaulingCargo;
                    return true;
                }
            }
            else if (wb.DefId == (ushort)VisualKind.BuildingGreenhouse && wb.OutputBuffer >= 2f)
            {
                EntityId canteen = FindNearestCanteenWithSpace(world, tr.CurrX, tr.CurrY);
                if (canteen.IsValid)
                {
                    float take = MathF.Min(10f, wb.OutputBuffer);
                    wb.OutputBuffer -= take;
                    rt.CarriedRawFood = take;
                    rt.HaulTargetEntity = canteen;
                    rt.Phase = RoutinePhase.HaulingCargo;
                    return true;
                }
            }
        }

        // Unassigned reserve workers help haul from the nearest ready Foundry or Greenhouse!
        if ((!rt.WorkplaceEntity.IsValid || !world.Entities.IsAlive(rt.WorkplaceEntity)) && cit.Hunger < 70f)
        {
            EntityId producer = FindNearestReadyProducer(world, tr.CurrX, tr.CurrY, readyProducers, readyCount, readyOverflow);
            if (producer.IsValid)
            {
                rt.HaulTargetEntity = producer;
                rt.Phase = RoutinePhase.HaulingCargo;
                return true;
            }
        }

        return false;
    }

    private static EntityId FindNearestReadyProducer(
        SimulationWorld world,
        float x,
        float y,
        ReadOnlySpan<int> readyProducers,
        int readyCount,
        bool readyOverflow)
    {
        if (readyCount == 0 && !readyOverflow)
        {
            return EntityId.None;
        }

        EntityId best = EntityId.None;
        float bestDistSq = float.MaxValue;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;

        if (!readyOverflow)
        {
            for (int ri = 0; ri < readyCount; ri++)
            {
                int i = readyProducers[ri];
                ref readonly BuildingComponent b = ref buildings[i];
                bool ready = (b.DefId == (ushort)VisualKind.BuildingSteelFoundry && b.OutputBuffer >= 6f)
                          || ((b.DefId == (ushort)VisualKind.BuildingGreenhouse || b.DefId == (ushort)VisualKind.BuildingExpeditionCore) && b.OutputBuffer >= 2f);
                if (!ready) continue;
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
                float dSq = ((bt.CurrX - x) * (bt.CurrX - x)) + ((bt.CurrY - y) * (bt.CurrY - y));
                if (dSq < bestDistSq) { bestDistSq = dSq; best = bEntities[i]; }
            }
            return best;
        }

        for (int i = 0; i < bEntities.Length; i++)
        {
            ref readonly BuildingComponent b = ref buildings[i];
            if (b.FactionId != 0) continue;
            bool ready = (b.DefId == (ushort)VisualKind.BuildingSteelFoundry && b.OutputBuffer >= 6f)
                      || (b.DefId is (ushort)VisualKind.BuildingGreenhouse or (ushort)VisualKind.BuildingExpeditionCore && b.OutputBuffer >= 2f);
            if (!ready) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            float dSq = ((bt.CurrX - x) * (bt.CurrX - x)) + ((bt.CurrY - y) * (bt.CurrY - y));
            if (dSq < bestDistSq) { bestDistSq = dSq; best = bEntities[i]; }
        }
        return best;
    }

    private static EntityId FindNearestSteelDropoff(SimulationWorld world, float x, float y, EntityId fallbackHome)
    {
        EntityId best = EntityId.None;
        float bestDistSq = float.MaxValue;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            ref readonly BuildingComponent b = ref buildings[i];
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (b.DefId is not (
                (ushort)VisualKind.BuildingExpeditionCore or
                (ushort)VisualKind.BuildingTrainStation or
                (ushort)VisualKind.BuildingAmmoFactory or
                (ushort)VisualKind.BuildingDualFactory))
            {
                continue;
            }
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            float dSq = ((bt.CurrX - x) * (bt.CurrX - x)) + ((bt.CurrY - y) * (bt.CurrY - y));
            if (dSq < bestDistSq) { bestDistSq = dSq; best = bEntities[i]; }
        }
        return best.IsValid ? best : fallbackHome;
    }

    private static EntityId FindNearestCanteenWithSpace(SimulationWorld world, float x, float y)
    {
        EntityId best = EntityId.None;
        float bestDistSq = float.MaxValue;
        ReadOnlySpan<EntityId> cEntities = world.Canteens.Entities;
        Span<CanteenComponent> canteens = world.Canteens.Data;
        for (int i = 0; i < cEntities.Length; i++)
        {
            if (canteens[i].RawFoodBuffer >= canteens[i].MaxBuffer - 0.5f) continue;
            EntityId cid = cEntities[i];
            if (world.Buildings.Has(cid) && (world.Buildings.GetRef(cid).FactionId != 0 || world.Buildings.GetRef(cid).DefId == (ushort)VisualKind.BuildingRuined)) continue;
            ref readonly SimTransform2D ct = ref world.Transforms.GetRef(cid);
            float dSq = ((ct.CurrX - x) * (ct.CurrX - x)) + ((ct.CurrY - y) * (ct.CurrY - y));
            if (dSq < bestDistSq) { bestDistSq = dSq; best = cid; }
        }
        return best;
    }

    private static bool TryStepEngineerPurge(
        SimulationWorld world,
        EntityId id,
        ref CitizenRoutineComponent rt,
        ref CitizenComponent cit,
        ref SimTransform2D tr,
        float dt,
        bool hasProfile,
        bool isMethodical,
        bool anyGelifiedTarget)
    {
        // Validate existing purge target.
        if (rt.PurgeTargetEntity.IsValid)
        {
            EntityId tgt = rt.PurgeTargetEntity;
            bool stillGelified = world.Entities.IsAlive(tgt) &&
                ((world.PipeNodes.Has(tgt) && world.PipeNodes.GetRef(tgt).IsGelified != 0) ||
                 (world.Vehicles.Has(tgt) && world.Vehicles.GetRef(tgt).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified));
            if (!stillGelified)
            {
                rt.PurgeTargetEntity = EntityId.None;
                rt.PurgeProgress = 0f;
                rt.Phase = RoutinePhase.AtHome;
                return false;
            }
        }
        else
        {
            // Idle/reserve Engineers automatically seek the nearest gelified pipe or stalled vehicle.
            if (!anyGelifiedTarget)
            {
                return false;
            }
            bool isReserve = !rt.WorkplaceEntity.IsValid || !world.Entities.IsAlive(rt.WorkplaceEntity);
            if (!isReserve)
            {
                return false;
            }

            EntityId found = FindNearestGelifiedTarget(world, tr.CurrX, tr.CurrY);
            if (!found.IsValid)
            {
                return false;
            }

            rt.PurgeTargetEntity = found;
            rt.PurgeProgress = 0f;
            rt.Phase = RoutinePhase.PurgingColdCrank;
            if (hasProfile)
            {
                world.CitizenProfiles.GetRef(id).PushThought(CitizenThoughtKind.PurgingGelifiedPipe, world.Clock.Tick);
            }
        }

        rt.Phase = RoutinePhase.PurgingColdCrank;
        ref readonly SimTransform2D targetTr = ref world.Transforms.GetRef(rt.PurgeTargetEntity);
        float dx = targetTr.CurrX - tr.CurrX;
        float dy = targetTr.CurrY - tr.CurrY;
        float dist = MathF.Sqrt((dx * dx) + (dy * dy));
        if (dist > 2.2f)
        {
            float step = MathF.Min(dist, 3.6f * dt);
            world.Navigation.GetCitizenMoveDirection(world, tr.CurrX, tr.CurrY, targetTr.CurrX, targetTr.CurrY, out float dirX, out float dirY);
            tr.CurrX += dirX * step;
            tr.CurrY += dirY * step;
            return true;
        }

        float purgeDuration = isMethodical ? 2.4f : 3.0f;
        rt.PurgeProgress += (100f / purgeDuration) * dt;
        if (rt.PurgeProgress >= 100f)
        {
            EntityId tgt = rt.PurgeTargetEntity;
            if (world.PipeNodes.Has(tgt))
            {
                ref PipeNodeComponent pn = ref world.PipeNodes.GetRef(tgt);
                pn.IsGelified = 0;
                pn.ThawProgress = 100f; // Thermal purge grace window prevents same-tick instant re-gelification.
                world.PipelineGraph.MarkGroupsDirty();
            }
            if (world.Vehicles.Has(tgt))
            {
                ref VehicleComponent v = ref world.Vehicles.GetRef(tgt);
                v.EngineState = ColdCrankState.Running;
                v.IdleSeconds = 0f;
                v.ThawProgress = 0f;
                v.PurgeGraceSeconds = 30f; // Post-purge thermal grace window before re-gelifying!
            }
            world.Economy.TotalEngineerPurges++;
            if (hasProfile)
            {
                world.CitizenProfiles.GetRef(id).PurgesCompleted++;
            }
            rt.PurgeTargetEntity = EntityId.None;
            rt.PurgeProgress = 0f;
            rt.Phase = RoutinePhase.AtHome;
        }
        return true;
    }

    public static EntityId FindNearestGelifiedTarget(SimulationWorld world, float fromX, float fromY)
    {
        EntityId best = EntityId.None;
        float bestDistSq = float.MaxValue;

        ReadOnlySpan<EntityId> pEntities = world.PipeNodes.Entities;
        Span<PipeNodeComponent> pNodes = world.PipeNodes.Data;
        for (int i = 0; i < pEntities.Length; i++)
        {
            if (pNodes[i].IsGelified == 0) continue;
            if (world.Buildings.Has(pEntities[i]) && world.Buildings.GetRef(pEntities[i]).FactionId != 0) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(pEntities[i]);
            float dSq = ((tr.CurrX - fromX) * (tr.CurrX - fromX)) + ((tr.CurrY - fromY) * (tr.CurrY - fromY));
            if (dSq < bestDistSq) { bestDistSq = dSq; best = pEntities[i]; }
        }

        ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
        Span<VehicleComponent> vehicles = world.Vehicles.Data;
        for (int i = 0; i < vEntities.Length; i++)
        {
            if (vehicles[i].EngineState is not (ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)) continue;
            if (world.CombatUnits.Has(vEntities[i]) && world.CombatUnits.GetRef(vEntities[i]).FactionId != 0) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vEntities[i]);
            float dSq = ((tr.CurrX - fromX) * (tr.CurrX - fromX)) + ((tr.CurrY - fromY) * (tr.CurrY - fromY));
            if (dSq < bestDistSq) { bestDistSq = dSq; best = vEntities[i]; }
        }

        return best;
    }

    private static void UpdateThoughtHistogram(SimulationWorld world)
    {
        int[] hist = world.Economy.ThoughtHistogram;
        Array.Clear(hist, 0, hist.Length);
        Span<CitizenProfileComponent> profiles = world.CitizenProfiles.Data;
        for (int i = 0; i < profiles.Length; i++)
        {
            CitizenThoughtKind latest = profiles[i].GetThoughtFromNewest(0);
            int idx = (int)latest;
            if (idx > 0 && idx < hist.Length)
            {
                hist[idx]++;
            }
        }
    }

    private static int IndexOfEntity(ReadOnlySpan<EntityId> entities, EntityId target)
    {
        for (int i = 0; i < entities.Length; i++)
        {
            if (entities[i].Raw == target.Raw)
            {
                return i;
            }
        }
        return -1;
    }

    private static EntityId FindNearestStockedCanteen(SimulationWorld world, float x, float y)
    {
        ReadOnlySpan<EntityId> entities = world.Canteens.Entities;
        Span<CanteenComponent> canteens = world.Canteens.Data;
        float bestDistSq = float.MaxValue;
        EntityId best = EntityId.None;

        for (int i = 0; i < entities.Length; i++)
        {
            if (canteens[i].HotMealsBuffer < 1f)
            {
                continue;
            }
            if (world.Buildings.Has(entities[i]) && (world.Buildings.GetRef(entities[i]).FactionId != 0 || world.Buildings.GetRef(entities[i]).DefId == (ushort)VisualKind.BuildingRuined))
            {
                continue;
            }

            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(entities[i]);
            float dx = tr.CurrX - x;
            float dy = tr.CurrY - y;
            float dSq = (dx * dx) + (dy * dy);
            if (dSq < bestDistSq)
            {
                bestDistSq = dSq;
                best = entities[i];
            }
        }

        return best;
    }

    private static float Distance(float ax, float ay, float bx, float by)
    {
        float dx = bx - ax;
        float dy = by - ay;
        return MathF.Sqrt((dx * dx) + (dy * dy));
    }
}
