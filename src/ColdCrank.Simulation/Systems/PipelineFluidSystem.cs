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
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined) continue;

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

        // 2b. M2 Chemical Plants (20% residual floor), Additive Refineries & natural slow thaw.
        if (world.IsM2Enabled)
        {
            StepChemicalsAndAdditive(world, dt);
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
        int req = sched.RequiredWorkers + sched.RequiredDrivers + (world.IsM2Enabled ? sched.RequiredEngineers : 0);
        if (req <= 0)
        {
            return 1f;
        }

        int present = sched.PresentWorkers + sched.PresentDrivers + (world.IsM2Enabled ? sched.PresentEngineers : 0);
        float ratio = (float)present / req;
        return ratio > 1f ? 1f : ratio;
    }

    private static void StepChemicalsAndAdditive(SimulationWorld world, float dt)
    {
        // Chemical Plants extract Chemicals with progressive exhaustion down to 20% residual floor.
        ReadOnlySpan<EntityId> cEntities = world.ChemicalPlants.Entities;
        Span<ChemicalPlantComponent> plants = world.ChemicalPlants.Data;
        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId id = cEntities[i];
            ref ChemicalPlantComponent plant = ref plants[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(id);
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined || (b.Flags & BuildingFlags.StarvedOfFuel) != 0)
            {
                continue;
            }

            float staffRatio = GetStaffRatio(world, id);
            bool hasEngineer = !world.ShiftSchedules.Has(id) || world.ShiftSchedules.GetRef(id).PresentEngineers >= 1;
            if (staffRatio <= 0.01f || !hasEngineer)
            {
                b.Flags |= BuildingFlags.Understaffed;
                continue;
            }

            b.Flags &= ~BuildingFlags.Understaffed;
            float richness = plant.InitialRichness > 0.01f
                ? plant.RemainingRichness / plant.InitialRichness
                : plant.ResidualFloorFraction;
            if (richness < plant.ResidualFloorFraction) richness = plant.ResidualFloorFraction;

            float produced = plant.BaseYieldPerSecond * richness * staffRatio * dt;
            world.Economy.Chemicals = MathF.Min(400f, world.Economy.Chemicals + produced);
            world.Economy.TotalChemicalsProduced += produced;
            float floorRichness = plant.InitialRichness * plant.ResidualFloorFraction;
            plant.RemainingRichness = MathF.Max(floorRichness, plant.RemainingRichness - (produced * 0.04f));
        }

        // Additive Refineries blend Chemicals + Crude/CommonDiesel -> Additive Diesel.
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        BuildingDef addDef = BuildingCatalog.Get(VisualKind.BuildingAdditiveRefinery);
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].DefId != (ushort)VisualKind.BuildingAdditiveRefinery) continue;
            EntityId id = bEntities[i];
            bool hasEngineer = !world.ShiftSchedules.Has(id) || world.ShiftSchedules.GetRef(id).PresentEngineers >= 1;
            float staffRatio = GetStaffRatio(world, id);
            if (staffRatio <= 0.01f || !hasEngineer)
            {
                buildings[i].Flags |= BuildingFlags.Understaffed;
                continue;
            }

            buildings[i].Flags &= ~BuildingFlags.Understaffed;
            float maxOut = addDef.AdditiveProducePerSec * staffRatio * dt;
            float chemNeed = maxOut * 0.45f;
            float crudeNeed = maxOut * 0.65f;
            if (chemNeed <= 0.0001f || world.Economy.Chemicals <= 0.01f || world.Economy.CrudeOil <= 0.01f)
            {
                continue;
            }

            float chemRatio = world.Economy.Chemicals >= chemNeed ? 1f : world.Economy.Chemicals / chemNeed;
            float crudeRatio = world.Economy.CrudeOil >= crudeNeed ? 1f : world.Economy.CrudeOil / crudeNeed;
            float factor = MathF.Min(chemRatio, crudeRatio);
            float produced = maxOut * factor;
            world.Economy.Chemicals -= chemNeed * factor;
            world.Economy.CrudeOil -= crudeNeed * factor;
            world.Economy.TotalAdditiveProduced += produced;
            world.Economy.TotalDieselProduced += produced;
            float spillover = produced;
            if (world.DieselReservoirs.Has(id))
            {
                ref DieselReservoir res = ref world.DieselReservoirs.GetRef(id);
                res.Fluid = FluidType.AdditiveDiesel;
                float room = MathF.Max(0f, res.MaxVolume - res.CurrentVolume);
                float localAdd = MathF.Min(room, spillover);
                res.CurrentVolume += localAdd;
                spillover -= localAdd;
            }
            if (spillover > 0f)
            {
                world.Economy.AdditiveReservePool = MathF.Min(320f, world.Economy.AdditiveReservePool + spillover);
            }
        }

        // Natural slow thaw post-blizzard (when AmbientTempC >= -20C, no eternal micro!).
        if (world.AmbientTempC >= -20f)
        {
            ReadOnlySpan<EntityId> pEntities = world.PipeNodes.Entities;
            Span<PipeNodeComponent> pNodes = world.PipeNodes.Data;
            for (int i = 0; i < pEntities.Length; i++)
            {
                if (pNodes[i].IsGelified == 0) continue;
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(pEntities[i]);
                float localTemp = world.Chunks.GetTemperatureAt((int)tr.CurrX, (int)tr.CurrY, world.AmbientTempC);
                float rate = localTemp >= 0f ? 20f : 10f;
                pNodes[i].ThawProgress += rate * dt;
                if (pNodes[i].ThawProgress >= 100f)
                {
                    pNodes[i].IsGelified = 0;
                    pNodes[i].ThawProgress = 0f;
                }
            }
        }
    }
}
