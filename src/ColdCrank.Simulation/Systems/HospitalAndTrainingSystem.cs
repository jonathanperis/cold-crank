using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Systems;

public static class HospitalAndTrainingSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        StepHospitals(world, dt);
        StepTrainingCenters(world, dt);
    }

    private static void StepHospitals(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> hEntities = world.Hospitals.Entities;
        Span<HospitalComponent> hospitals = world.Hospitals.Data;
        if (hEntities.Length == 0)
        {
            world.Economy.HospitalizedCount = 0;
            return;
        }

        // Update hospital heated/staffed status and reset occupied counters.
        for (int i = 0; i < hEntities.Length; i++)
        {
            EntityId hid = hEntities[i];
            ref HospitalComponent h = ref hospitals[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(hid);
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined)
            {
                h.IsHeated = 0;
                h.OccupiedBeds = 0;
                continue;
            }
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(hid);

            bool fueled = (b.Flags & BuildingFlags.StarvedOfFuel) == 0;
            float localTemp = world.Chunks.GetTemperatureAt((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY), world.AmbientTempC);
            // Hospital retains slight internal furnace warmth when fueled (+22C), matching industrial buildings.
            float effectiveTemp = fueled ? localTemp + 22f : localTemp;
            h.IsHeated = (fueled && effectiveTemp >= -1f) ? (byte)1 : (byte)0;
            h.OccupiedBeds = 0;

            bool hasEngineers = !world.ShiftSchedules.Has(hid) || world.ShiftSchedules.GetRef(hid).PresentEngineers >= 1;
            if (!hasEngineers) b.Flags |= BuildingFlags.Understaffed;
            else b.Flags &= ~BuildingFlags.Understaffed;
        }

        // Count & treat already hospitalized citizens first.
        ReadOnlySpan<EntityId> cEntities = world.CitizenRoutines.Entities;
        Span<CitizenRoutineComponent> routines = world.CitizenRoutines.Data;
        int hospitalizedTotal = 0;

        for (int i = 0; i < cEntities.Length; i++)
        {
            if (routines[i].Phase != RoutinePhase.Hospitalized)
            {
                continue;
            }

            EntityId cid = cEntities[i];
            EntityId hid = routines[i].HospitalEntity;
            if (!hid.IsValid || !world.Hospitals.Has(hid))
            {
                routines[i].Phase = RoutinePhase.SeekingShelter;
                routines[i].HospitalEntity = EntityId.None;
                continue;
            }

            ref HospitalComponent h = ref world.Hospitals.GetRef(hid);
            h.OccupiedBeds++;
            hospitalizedTotal++;

            // Move physically to Hospital.
            ref readonly SimTransform2D ht = ref world.Transforms.GetRef(hid);
            ref SimTransform2D ct = ref world.Transforms.GetRef(cid);
            float dx = ht.CurrX - ct.CurrX;
            float dy = ht.CurrY - ct.CurrY;
            float dist = MathF.Sqrt((dx * dx) + (dy * dy));
            if (dist > 1.2f)
            {
                float step = MathF.Min(dist, 3.2f * dt);
                world.Navigation.GetCitizenMoveDirection(world, ct.CurrX, ct.CurrY, ht.CurrX, ht.CurrY, out float dirX, out float dirY);
                ct.CurrX += dirX * step;
                ct.CurrY += dirY * step;
                continue;
            }

            float engRatio = GetEngineerRatio(world, hid);
            if (h.IsHeated != 0 && engRatio > 0.01f)
            {
                ref CitizenComponent cit = ref world.Citizens.GetRef(cid);
                cit.BodyTemp = MathF.Min(37f, cit.BodyTemp + (1.2f * engRatio * dt));
                cit.Health = MathF.Min(100f, cit.Health + (8.0f * engRatio * dt));
                cit.Morale = MathF.Min(100f, cit.Morale + (1.0f * engRatio * dt));
                routines[i].ColdState = cit.BodyTemp >= 35.5f ? ColdStage.Comfortable
                    : cit.BodyTemp >= 33.5f ? ColdStage.Cold
                    : cit.BodyTemp >= 31.0f ? ColdStage.Freezing
                    : ColdStage.SevereHypothermia;

                if (cit.BodyTemp >= 36.5f && cit.Health >= 95f)
                {
                    routines[i].Phase = RoutinePhase.AtHome;
                    routines[i].HospitalEntity = EntityId.None;
                    h.TreatedCount++;
                    if (h.OccupiedBeds > 0) h.OccupiedBeds--;
                    hospitalizedTotal--;
                    world.Economy.TotalHospitalCures++;
                    if (world.CitizenProfiles.Has(cid))
                    {
                        ref CitizenProfileComponent prof = ref world.CitizenProfiles.GetRef(cid);
                        prof.RecoveringFromHospital = 1;
                        prof.RecoveryTimer = 180f;
                        prof.PushThought(CitizenThoughtKind.HospitalizedRecovery, world.Clock.Tick, force: true);
                    }
                }
            }
            else
            {
                // Unheated or unstaffed Hospital does NOT grant immortality: patients suffer cold/starvation decay!
                ref CitizenComponent cit = ref world.Citizens.GetRef(cid);
                if (h.IsHeated == 0)
                {
                    cit.BodyTemp = MathF.Max(26f, cit.BodyTemp - (0.35f * dt));
                    cit.Health = MathF.Max(0f, cit.Health - (0.55f * dt));
                    routines[i].ColdState = cit.BodyTemp <= 29f ? ColdStage.SevereHypothermia : ColdStage.Freezing;
                }
                else
                {
                    cit.Hunger = MathF.Min(100f, cit.Hunger + (0.04f * dt));
                }
                if (cit.Health <= 0f)
                {
                    if (h.OccupiedBeds > 0) h.OccupiedBeds--;
                    hospitalizedTotal--;
                    world.TotalCitizensDied++;
                    world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.CitizenCasualty, cid.Raw, world.TotalCitizensDied);
                    world.QueueDestroyEntity(cid);
                }
            }
        }
        world.FlushPendingDestroys();
        cEntities = world.CitizenRoutines.Entities;
        routines = world.CitizenRoutines.Data;

        // Admit new freezing/severely injured citizens into open heated Hospital beds.
        bool anyFullWarning = false;
        for (int i = 0; i < cEntities.Length; i++)
        {
            ref CitizenRoutineComponent rt = ref routines[i];
            if (rt.Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.Garrisoned)
            {
                continue;
            }

            EntityId cid = cEntities[i];
            ref CitizenComponent cit = ref world.Citizens.GetRef(cid);
            bool needsCare = rt.ColdState >= ColdStage.Freezing || cit.Health < 70f;
            if (!needsCare)
            {
                continue;
            }

            EntityId openHosp = FindOperationalHospitalWithBed(world, out bool hadOperational);
            if (openHosp.IsValid)
            {
                rt.Phase = RoutinePhase.Hospitalized;
                rt.HospitalEntity = openHosp;
                world.Hospitals.GetRef(openHosp).OccupiedBeds++;
                hospitalizedTotal++;
                if (world.CitizenProfiles.Has(cid))
                {
                    world.CitizenProfiles.GetRef(cid).PushThought(CitizenThoughtKind.HospitalizedRecovery, world.Clock.Tick);
                }
            }
            else
            {
                if (hadOperational) anyFullWarning = true;
                break; // No open heated hospital beds remain anywhere this tick.
            }
        }

        world.Economy.HospitalizedCount = hospitalizedTotal;
        if (anyFullWarning)
        {
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.HospitalFull, hEntities[0].Raw, hospitalizedTotal);
        }
    }

    private static void StepTrainingCenters(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> tEntities = world.TrainingCenters.Entities;
        Span<TrainingCenterComponent> centers = world.TrainingCenters.Data;
        bool noTraineeAvailable = false;

        for (int i = 0; i < tEntities.Length; i++)
        {
            EntityId tid = tEntities[i];
            ref TrainingCenterComponent tc = ref centers[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(tid);
            if (b.FactionId != 0)
            {
                continue;
            }

            // Release trapped trainee if building became starved or ruined.
            if (b.DefId == (ushort)VisualKind.BuildingRuined || (b.Flags & BuildingFlags.StarvedOfFuel) != 0)
            {
                if (tc.TraineeEntity.IsValid && world.CitizenRoutines.Has(tc.TraineeEntity))
                {
                    ref CitizenRoutineComponent trt = ref world.CitizenRoutines.GetRef(tc.TraineeEntity);
                    trt.WorkplaceEntity = EntityId.None;
                    trt.Phase = RoutinePhase.AtHome;
                    noTraineeAvailable = false;
                }
                tc.TraineeEntity = EntityId.None;
                tc.Progress = 0f;
                continue;
            }

            bool hasInstructor = false;
            if (world.ShiftSchedules.Has(tid))
            {
                ref readonly ShiftSchedule ws = ref world.ShiftSchedules.GetRef(tid);
                hasInstructor = tc.TargetClass == CitizenClass.Engineer
                    ? ws.PresentEngineers >= 1
                    : tc.TargetClass == CitizenClass.Soldier
                        ? ws.PresentWorkers >= 1
                        : ws.PresentDrivers >= 1;
            }
            tc.HasInstructor = hasInstructor ? (byte)1 : (byte)0;

            // Anti-softlock Invariant #10: operate at 100% with instructor OR 25% self-taught without instructor!
            float speedMult = hasInstructor ? 1.0f : 0.25f;

            // Validate or recruit a trainee Worker.
            if (!tc.TraineeEntity.IsValid || !world.Entities.IsAlive(tc.TraineeEntity) ||
                !world.Citizens.Has(tc.TraineeEntity) ||
                world.Citizens.GetRef(tc.TraineeEntity).Class != CitizenClass.Worker)
            {
                tc.TraineeEntity = EntityId.None;
                tc.Progress = 0f;

                int maxCap = tc.TargetClass == CitizenClass.Engineer ? 14 : tc.TargetClass == CitizenClass.Soldier ? 16 : 10;
                int curCount = tc.TargetClass == CitizenClass.Engineer ? world.Economy.EngineerCount
                    : tc.TargetClass == CitizenClass.Soldier ? world.Economy.SoldierCount
                    : world.Economy.DriverCount;
                if (curCount < maxCap && !noTraineeAvailable)
                {
                    tc.TraineeEntity = FindAvailableWorkerTrainee(world);
                    if (tc.TraineeEntity.IsValid)
                    {
                        ref CitizenRoutineComponent rt = ref world.CitizenRoutines.GetRef(tc.TraineeEntity);
                        rt.WorkplaceEntity = tid;
                        rt.Phase = RoutinePhase.Training;
                    }
                    else
                    {
                        noTraineeAvailable = true;
                    }
                }
            }

            if (!tc.TraineeEntity.IsValid)
            {
                continue;
            }

            // Walk trainee into training center.
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(tid);
            ref SimTransform2D ct = ref world.Transforms.GetRef(tc.TraineeEntity);
            float dx = bt.CurrX - ct.CurrX;
            float dy = bt.CurrY - ct.CurrY;
            float dist = MathF.Sqrt((dx * dx) + (dy * dy));
            if (dist > 1.8f)
            {
                float step = MathF.Min(dist, 3.0f * dt);
                world.Navigation.GetCitizenMoveDirection(world, ct.CurrX, ct.CurrY, bt.CurrX, bt.CurrY, out float dirX, out float dirY);
                ct.CurrX += dirX * step;
                ct.CurrY += dirY * step;
                continue;
            }

            // Advance training deterministically (40s Eng / 28s Drv with instructor, 4x slower self-taught).
            tc.Progress += (100f / tc.TrainDurationSeconds) * speedMult * dt;
            if (tc.Progress >= 100f)
            {
                EntityId grad = tc.TraineeEntity;
                ref CitizenComponent cit = ref world.Citizens.GetRef(grad);
                cit.Class = tc.TargetClass;
                ref CitizenRoutineComponent rt = ref world.CitizenRoutines.GetRef(grad);
                rt.WorkplaceEntity = EntityId.None;
                rt.Phase = RoutinePhase.AtHome;

                if (tc.TargetClass == CitizenClass.Soldier && !world.CombatUnits.Has(grad))
                {
                    world.CombatUnits.Add(grad, new CombatUnitComponent
                    {
                        FactionId = 0,
                        IsMilitarySelectable = 1,
                        MaxHp = 85f,
                        CurrentHp = 85f,
                        AttackDamage = 12f,
                        AttackRange = 10f,
                        AttackCooldown = 0.7f,
                        Ammo = 24f,
                        MaxAmmo = 24f,
                    });
                }

                if (world.CitizenProfiles.Has(grad))
                {
                    world.CitizenProfiles.GetRef(grad).PushThought(CitizenThoughtKind.PromotedSpecialist, world.Clock.Tick, force: true);
                }

                tc.TraineeEntity = EntityId.None;
                tc.Progress = 0f;
                tc.TrainedCount++;
                world.Economy.TotalTrainedSpecialists++;
                if (tc.TargetClass == CitizenClass.Engineer) world.Economy.EngineerCount++;
                else if (tc.TargetClass == CitizenClass.Soldier) world.Economy.SoldierCount++;
                else if (tc.TargetClass == CitizenClass.Driver) world.Economy.DriverCount++;
            }
        }
    }

    private static EntityId FindAvailableWorkerTrainee(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> entities = world.CitizenRoutines.Entities;
        Span<CitizenRoutineComponent> routines = world.CitizenRoutines.Data;
        for (int i = 0; i < entities.Length; i++)
        {
            EntityId id = entities[i];
            ref readonly CitizenComponent c = ref world.Citizens.GetRef(id);
            if (c.Class != CitizenClass.Worker || c.IsMilitia != 0) continue;
            if (routines[i].Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.Garrisoned) continue;
            if (routines[i].WorkplaceEntity.IsValid && world.Entities.IsAlive(routines[i].WorkplaceEntity)) continue;
            if (routines[i].ColdState >= ColdStage.Freezing) continue;
            return id;
        }
        return EntityId.None;
    }

    private static EntityId FindOperationalHospitalWithBed(SimulationWorld world, out bool hadOperational)
    {
        hadOperational = false;
        ReadOnlySpan<EntityId> entities = world.Hospitals.Entities;
        Span<HospitalComponent> hospitals = world.Hospitals.Data;
        for (int i = 0; i < entities.Length; i++)
        {
            EntityId hid = entities[i];
            if (!world.Buildings.Has(hid)) continue;
            ref readonly BuildingComponent hb = ref world.Buildings.GetRef(hid);
            if (hb.FactionId != 0 || hb.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (hospitals[i].IsHeated == 0) continue;
            if (GetEngineerRatio(world, hid) <= 0.01f) continue;
            hadOperational = true;
            if (hospitals[i].OccupiedBeds < hospitals[i].BedCapacity)
            {
                return hid;
            }
        }
        return EntityId.None;
    }

    private static float GetEngineerRatio(SimulationWorld world, EntityId building)
    {
        if (!world.ShiftSchedules.Has(building)) return 1f;
        ref readonly ShiftSchedule sched = ref world.ShiftSchedules.GetRef(building);
        if (sched.RequiredEngineers == 0) return 1f;
        float ratio = (float)sched.PresentEngineers / sched.RequiredEngineers;
        return ratio > 1f ? 1f : ratio;
    }
}
