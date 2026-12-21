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
            schedules[i].DelayedArrivals = 0;
        }

        ReadOnlySpan<EntityId> entities = world.CitizenRoutines.Entities;
        Span<CitizenRoutineComponent> routines = world.CitizenRoutines.Data;

        int workers = 0, engineers = 0, drivers = 0, soldiers = 0;
        int hypothermiaCount = 0;
        int delayedCount = 0;
        float moraleSum = 0f;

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

            // Determine active shift duty (including Double Shift Emergency override).
            bool doubleShiftActive = false;
            bool oneShiftOnly = false;
            if (rt.WorkplaceEntity.IsValid && world.ShiftSchedules.Has(rt.WorkplaceEntity))
            {
                ref readonly ShiftSchedule ws = ref world.ShiftSchedules.GetRef(rt.WorkplaceEntity);
                doubleShiftActive = ws.Mode == ShiftMode.DoubleShiftEmergency;
                oneShiftOnly = ws.Mode == ShiftMode.OneShift12h;
            }

            bool isMyShift = doubleShiftActive ||
                (oneShiftOnly ? world.Clock.CurrentShift == ShiftPhase.Day && rt.AssignedShift == ShiftPhase.Day
                              : world.Clock.CurrentShift == rt.AssignedShift);

            // Sample local surface, road tier, snow depth, and temperature.
            int tx = (int)MathF.Floor(tr.CurrX);
            int ty = (int)MathF.Floor(tr.CurrY);
            SurfaceCell cell = world.Chunks.GetSurfaceAt(tx, ty);
            float localTemp = world.Chunks.GetTemperatureAt(tx, ty, world.AmbientTempC);
            if (cell.RoadTier == 3) // Heated corridor protects walking citizens.
            {
                localTemp += 14f;
            }

            // Determine target entity & phase.
            EntityId target = rt.HomeEntity;
            if (rt.ColdState == ColdStage.SevereHypothermia && rt.HomeEntity.IsValid)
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
                        else
                        {
                            ws.PresentWorkers++;
                        }

                        if (doubleShiftActive && world.Clock.CurrentShift != rt.AssignedShift)
                        {
                            rt.ShiftFatigue = MathF.Min(100f, rt.ShiftFatigue + (0.28f * dt));
                            ws.FatigueAccumulator = MathF.Min(100f, ws.FatigueAccumulator + (0.08f * dt));
                            cit.Morale = MathF.Max(0f, cit.Morale - (0.14f * dt));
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
                    }
                    delayedCount++;
                }
            }
            else
            {
                rt.DelayedTicksThisShift = 0;
                EntityId canteenTarget = cit.Hunger >= 28f ? FindNearestStockedCanteen(world, tr.CurrX, tr.CurrY) : EntityId.None;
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
                        cit.Morale = MathF.Min(100f, cit.Morale + 12f);
                        rt.ColdResistanceTimer = 90f; // Hot meal grants cold resistance!
                        world.Economy.TotalMealsServed++;
                    }
                    else
                    {
                        rt.Phase = RoutinePhase.CommutingToCanteen;
                    }
                }
                else if (rt.HomeEntity.IsValid && world.Entities.IsAlive(rt.HomeEntity))
                {
                    target = rt.HomeEntity;
                    ref readonly SimTransform2D ht = ref world.Transforms.GetRef(target);
                    if (Distance(tr.CurrX, tr.CurrY, ht.CurrX, ht.CurrY) <= 2.1f)
                    {
                        rt.Phase = RoutinePhase.AtHome;
                        rt.ShiftFatigue = MathF.Max(0f, rt.ShiftFatigue - (0.30f * dt));
                    }
                    else
                    {
                        rt.Phase = RoutinePhase.CommutingHome;
                    }
                }
            }

            // Move physically with RoadTier, SnowDepth, Cold, and Hunger speed modifiers.
            tr.PrevX = tr.CurrX;
            tr.PrevY = tr.CurrY;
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
                    tr.CurrX += (dx / dist) * step;
                    tr.CurrY += (dy / dist) * step;
                }
            }

            // Thermal vitals: indoors shelter warmth + fueled industrial heat + hunger coupling + hot meal resistance.
            float effectiveTemp = localTemp;
            if (rt.Phase == RoutinePhase.Working && rt.WorkplaceEntity.IsValid && world.Buildings.Has(rt.WorkplaceEntity))
            {
                ref readonly BuildingComponent wb = ref world.Buildings.GetRef(rt.WorkplaceEntity);
                bool fueledWorkplace = (wb.Flags & BuildingFlags.StarvedOfFuel) == 0;
                if (fueledWorkplace && wb.DefId is
                    (ushort)VisualKind.BuildingRefinery or
                    (ushort)VisualKind.BuildingOilWell or
                    (ushort)VisualKind.BuildingSteelFoundry or
                    (ushort)VisualKind.BuildingSnowplowGarage or
                    (ushort)VisualKind.BuildingCanteen or
                    (ushort)VisualKind.BuildingGreenhouse)
                {
                    effectiveTemp += 22f; // Active industrial combustion/shelter warmth (Housing still relies on Boiler).
                }
            }

            bool indoorsWarm = (rt.Phase is RoutinePhase.AtHome or RoutinePhase.Working or RoutinePhase.Eating or RoutinePhase.SeekingShelter) && effectiveTemp >= -4f;
            if (indoorsWarm || effectiveTemp >= 2f)
            {
                cit.BodyTemp = MathF.Min(37f, cit.BodyTemp + (0.22f * dt));
            }
            else if (effectiveTemp < -2f)
            {
                float hungerMult = cit.Hunger > 65f ? 1.45f : 1f;
                float mealMult = rt.ColdResistanceTimer > 0f ? 0.55f : 1f;
                float chill = ((-effectiveTemp) * 0.0045f) * hungerMult * mealMult * dt;
                cit.BodyTemp = MathF.Max(28f, cit.BodyTemp - chill);
            }

            rt.ColdState = cit.BodyTemp >= 35.5f ? ColdStage.Comfortable
                : cit.BodyTemp >= 33.5f ? ColdStage.Cold
                : cit.BodyTemp >= 31.0f ? ColdStage.Freezing
                : ColdStage.SevereHypothermia;

            if (rt.ColdState >= ColdStage.Freezing)
            {
                hypothermiaCount++;
            }

            // Hunger & Morale dynamics.
            float hungerRate = rt.Phase == RoutinePhase.Working ? 0.14f : 0.06f;
            cit.Hunger = MathF.Min(100f, cit.Hunger + (hungerRate * dt));
            if (rt.ColdState >= ColdStage.Freezing || cit.Hunger > 75f)
            {
                cit.Morale = MathF.Max(0f, cit.Morale - (0.25f * dt));
            }
            else if (rt.Phase == RoutinePhase.AtHome && localTemp >= -2f && cit.Hunger < 55f)
            {
                cit.Morale = MathF.Min(100f, cit.Morale + (0.16f * dt));
            }

            moraleSum += cit.Morale;
        }

        world.Economy.WorkerCount = workers;
        world.Economy.EngineerCount = engineers;
        world.Economy.DriverCount = drivers;
        world.Economy.SoldierCount = soldiers;
        world.Economy.HypothermiaCount = hypothermiaCount;
        world.Economy.AvgMorale = entities.Length > 0 ? moraleSum / entities.Length : 80f;

        if (hypothermiaCount > 0)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.CitizenHypothermia, 0, hypothermiaCount);
        }
        if (delayedCount > 4)
        {
            world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.ShiftDelayed, 0, delayedCount);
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
        for (int i = 0; i < cEntities.Length; i++)
        {
            if (routines[i].HomeEntity.IsValid && world.Entities.IsAlive(routines[i].HomeEntity))
            {
                continue;
            }
            ReadOnlySpan<EntityId> hEntities = world.Housings.Entities;
            for (int h = 0; h < hEntities.Length; h++)
            {
                if (housings[h].Occupied < housings[h].Capacity)
                {
                    routines[i].HomeEntity = hEntities[h];
                    housings[h].Occupied++;
                    break;
                }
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

        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId wp = routines[i].WorkplaceEntity;
            if (!wp.IsValid || !world.ShiftSchedules.Has(wp))
            {
                continue;
            }

            int idx = IndexOfEntity(sEntities, wp);
            if (idx < 0) continue;

            CitizenClass cls = world.Citizens.GetRef(cEntities[i]).Class;
            bool isDay = routines[i].AssignedShift == ShiftPhase.Day;
            if (cls == CitizenClass.Driver)
            {
                if (isDay) dayD[idx]++; else nightD[idx]++;
            }
            else if (cls == CitizenClass.Worker)
            {
                if (isDay) dayW[idx]++; else nightW[idx]++;
            }
        }

        // Assign idle reserve citizens: Day shifts first, then Night shifts (skip Night if OneShift12h).
        for (int pass = 0; pass < 2; pass++)
        {
            ShiftPhase targetShift = pass == 0 ? ShiftPhase.Day : ShiftPhase.Night;
            for (int w = 0; w < sCount; w++)
            {
                if (targetShift == ShiftPhase.Night && schedules[w].Mode == ShiftMode.OneShift12h)
                {
                    continue;
                }

                byte needW = schedules[w].RequiredWorkers;
                byte haveW = targetShift == ShiftPhase.Day ? dayW[w] : nightW[w];
                byte needD = schedules[w].RequiredDrivers;
                byte haveD = targetShift == ShiftPhase.Day ? dayD[w] : nightD[w];

                if (haveW >= needW && haveD >= needD)
                {
                    continue;
                }

                for (int i = 0; i < cEntities.Length && (haveW < needW || haveD < needD); i++)
                {
                    if (routines[i].WorkplaceEntity.IsValid && world.Entities.IsAlive(routines[i].WorkplaceEntity))
                    {
                        continue;
                    }

                    // Do not draft hungry or freezing citizens onto a new shift before they recover.
                    if (world.Citizens.GetRef(cEntities[i]).Hunger >= 40f || routines[i].ColdState >= ColdStage.Freezing)
                    {
                        continue;
                    }

                    CitizenClass cls = world.Citizens.GetRef(cEntities[i]).Class;
                    if (cls == CitizenClass.Worker && haveW < needW)
                    {
                        routines[i].WorkplaceEntity = sEntities[w];
                        routines[i].AssignedShift = targetShift;
                        routines[i].Phase = RoutinePhase.CommutingToWork;
                        haveW++;
                        if (targetShift == ShiftPhase.Day) dayW[w] = haveW; else nightW[w] = haveW;
                    }
                    else if (cls == CitizenClass.Driver && haveD < needD)
                    {
                        routines[i].WorkplaceEntity = sEntities[w];
                        routines[i].AssignedShift = targetShift;
                        routines[i].Phase = RoutinePhase.CommutingToWork;
                        haveD++;
                        if (targetShift == ShiftPhase.Day) dayD[w] = haveD; else nightD[w] = haveD;
                    }
                }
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
