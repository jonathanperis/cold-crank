using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Systems;

public static class PipelineFluidSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        // 1. Oil Wells extract Crude Oil with progressive exhaustion down to ResidualFloorFraction (20%).
        ReadOnlySpan<EntityId> oilEntities = world.OilWells.Entities;
        Span<OilWellComponent> wells = world.OilWells.Data;
        for (int i = 0; i < oilEntities.Length; i++)
        {
            EntityId id = oilEntities[i];
            ref OilWellComponent well = ref wells[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(id);

            float staffRatio = GetStaffRatio(world, id);
            if (staffRatio <= 0.01f)
            {
                b.Flags |= BuildingFlags.Understaffed;
                continue;
            }

            b.Flags &= ~BuildingFlags.Understaffed;
            float richnessRatio = well.InitialRichness > 0.01f
                ? well.RemainingRichness / well.InitialRichness
                : well.ResidualFloorFraction;
            if (richnessRatio < well.ResidualFloorFraction)
            {
                richnessRatio = well.ResidualFloorFraction;
            }

            float yield = well.BaseYieldPerSecond * richnessRatio * staffRatio * dt;
            world.Economy.CrudeOil = MathF.Min(800f, world.Economy.CrudeOil + yield);

            float floorRichness = well.InitialRichness * well.ResidualFloorFraction;
            well.RemainingRichness = MathF.Max(floorRichness, well.RemainingRichness - (yield * 0.03f));

            if (richnessRatio <= well.ResidualFloorFraction + 0.05f)
            {
                world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.OilWellExhausting, id.Raw, richnessRatio * 100f);
            }
        }

        // 2. Refineries convert Crude Oil -> Diesel into their local DieselReservoir.
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].DefId != (ushort)VisualKind.BuildingRefinery)
            {
                continue;
            }

            EntityId id = bEntities[i];
            float staffRatio = GetStaffRatio(world, id);
            if (staffRatio <= 0.01f)
            {
                buildings[i].Flags |= BuildingFlags.Understaffed;
                continue;
            }

            buildings[i].Flags &= ~BuildingFlags.Understaffed;
            if (!world.DieselReservoirs.Has(id))
            {
                continue;
            }

            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(id);
            BuildingDef def = BuildingCatalog.Get(VisualKind.BuildingRefinery);
            float space = res.MaxVolume - res.CurrentVolume;
            float maxOut = MathF.Min(space, def.DieselProducePerSec * staffRatio * dt);
            float crudeNeeded = maxOut * 1.04f;
            if (crudeNeeded > 0f && world.Economy.CrudeOil > 0f)
            {
                float ratio = world.Economy.CrudeOil >= crudeNeeded ? 1f : (world.Economy.CrudeOil / crudeNeeded);
                world.Economy.CrudeOil -= crudeNeeded * ratio;
                float produced = maxOut * ratio;
                res.CurrentVolume += produced;
                world.Economy.TotalDieselProduced += produced;
            }
        }

        // 3. Solve segment-based pipeline distribution (Critical -> Normal -> Low).
        world.PipelineGraph.SolveStep(world, dt);

        // 4. Sync HeatEmitters with fuel state & aggregate global stored diesel + alerts.
        float commonStored = 0f;
        float additiveStored = 0f;
        int starvedCount = 0;

        for (int i = 0; i < bEntities.Length; i++)
        {
            EntityId id = bEntities[i];
            ref BuildingComponent b = ref buildings[i];
            bool starved = (b.Flags & BuildingFlags.StarvedOfFuel) != 0;
            if (starved)
            {
                starvedCount++;
            }

            if (world.DieselReservoirs.Has(id))
            {
                ref readonly DieselReservoir res = ref world.DieselReservoirs.GetRef(id);
                if (res.Fluid == FluidType.AdditiveDiesel)
                {
                    additiveStored += res.CurrentVolume;
                }
                else
                {
                    commonStored += res.CurrentVolume;
                }

                if (b.DefId == (ushort)VisualKind.BuildingBoiler && (res.CountdownSeconds < 40f || starved))
                {
                    world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.BoilerLowReserve, id.Raw, res.CountdownSeconds);
                }
                else if (starved && b.DefId != (ushort)VisualKind.BuildingReserveTank)
                {
                    world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.BuildingStarved, id.Raw, 0f);
                }
            }

            if (world.HeatEmitters.Has(id) && world.DieselReservoirs.Has(id))
            {
                ref HeatEmitterComponent emitter = ref world.HeatEmitters.GetRef(id);
                byte shouldBeActive = starved ? (byte)0 : (byte)1;
                if (emitter.Active != shouldBeActive)
                {
                    emitter.Active = shouldBeActive;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(id);
                    world.Chunks.MarkThermalDirtyInRadius((int)tr.CurrX, (int)tr.CurrY, emitter.RadiusTiles);
                }
            }
        }

        world.Economy.CommonDieselStored = commonStored;
        world.Economy.AdditiveDieselStored = additiveStored;
        world.Economy.StarvedBuildingsCount = starvedCount;
    }

    public static float GetStaffRatio(SimulationWorld world, EntityId building)
    {
        if (!world.ShiftSchedules.Has(building))
        {
            return 1f;
        }

        ref readonly ShiftSchedule sched = ref world.ShiftSchedules.GetRef(building);
        int req = sched.RequiredWorkers + sched.RequiredDrivers;
        if (req <= 0)
        {
            return 1f;
        }

        int present = sched.PresentWorkers + sched.PresentDrivers;
        float ratio = (float)present / req;
        return ratio > 1f ? 1f : ratio;
    }
}
