using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

public static class PipelineFluidSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        float moraleMult = CitizenRoutineSystem.GetMoraleProductionMultiplier(world);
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
            float integMult = ProductionAndThermalSystem.GetBuildingIntegrityMultiplier(b.Band);
            if (integMult <= 0f) continue;
            float richnessRatio = well.InitialRichness > 0.01f
                ? well.RemainingRichness / well.InitialRichness
                : well.ResidualFloorFraction;
            if (richnessRatio < well.ResidualFloorFraction)
            {
                richnessRatio = well.ResidualFloorFraction;
            }

            float yield = well.BaseYieldPerSecond * richnessRatio * staffRatio * moraleMult * integMult * dt;
            if (world.EnforceDepositPlacement != 0)
            {
                b.OutputBuffer = MathF.Min(40f, b.OutputBuffer + yield);
                // Strictly physical: push into global crude ONLY when connected via pipes to a Refinery/AdditiveRefinery;
                // otherwise Cargo Half-Tracks haul b.OutputBuffer physically via CarriedCrude!
                if ((world.Clock.Tick % 5) == 0 && b.OutputBuffer > 0.01f &&
                    world.PipelineGraph.IsEntityConnectedToAnyBuildingDef(world, id, (ushort)VisualKind.BuildingRefinery, (ushort)VisualKind.BuildingAdditiveRefinery))
                {
                    float room = MathF.Max(0f, 800f - world.Economy.CrudeOil);
                    float move = MathF.Min(room, b.OutputBuffer);
                    world.Economy.CrudeOil += move;
                    b.OutputBuffer -= move;
                }
            }
            else
            {
                world.Economy.CrudeOil = MathF.Min(800f, world.Economy.CrudeOil + yield);
            }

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
            if (buildings[i].FactionId != 0 || buildings[i].DefId != (ushort)VisualKind.BuildingRefinery)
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
            float refInteg = ProductionAndThermalSystem.GetBuildingIntegrityMultiplier(buildings[i].Band);
            if (refInteg <= 0f) continue;
            BuildingDef def = BuildingCatalog.Get(VisualKind.BuildingRefinery);
            float space = res.MaxVolume - res.CurrentVolume;
            float maxOut = MathF.Min(space, def.DieselProducePerSec * staffRatio * moraleMult * refInteg * dt);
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
                ref DieselReservoir res = ref world.DieselReservoirs.GetRef(id);
                // Structural Integrity leak penalty (Damaged: 0.05 L/s, Critical: 0.15 L/s) — logged to TotalDieselConsumed + SpilledDiesel!
                float leak = 0f;
                if (b.Band == IntegrityBand.Damaged && res.CurrentVolume > 0f)
                {
                    leak = MathF.Min(res.CurrentVolume, 0.05f * dt);
                }
                else if (b.Band == IntegrityBand.Critical && res.CurrentVolume > 0f)
                {
                    leak = MathF.Min(res.CurrentVolume, 0.15f * dt);
                }
                if (leak > 0f)
                {
                    res.CurrentVolume -= leak;
                    world.Economy.TotalDieselConsumed += leak;
                    ref readonly SimTransform2D ltr = ref world.Transforms.GetRef(id);
                    (ChunkCoord lcc, int llx, int lly) = ChunkManager.WorldToChunk((int)MathF.Floor(ltr.CurrX), (int)MathF.Floor(ltr.CurrY));
                    if (world.Chunks.TryGetChunk(lcc, out WorldChunk? lch) && lch != null)
                    {
                        int lIdx = WorldChunk.CellIndex(llx, lly);
                        if (lch.Surface[lIdx].SpilledDiesel < 250) lch.Surface[lIdx].SpilledDiesel++;
                        lch.DirtySurface = true;
                    }
                }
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
                    world.Chunks.MarkThermalDirtyInRadius((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY), emitter.RadiusTiles);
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

            float chInteg = ProductionAndThermalSystem.GetBuildingIntegrityMultiplier(b.Band);
            if (chInteg <= 0f) continue;
            float produced = plant.BaseYieldPerSecond * richness * staffRatio * CitizenRoutineSystem.GetMoraleProductionMultiplier(world) * chInteg * dt;
            if (world.EnforceDepositPlacement != 0)
            {
                b.OutputBuffer = MathF.Min(40f, b.OutputBuffer + produced);
                if ((world.Clock.Tick % 5) == 0 && b.OutputBuffer > 0.01f &&
                    world.PipelineGraph.IsEntityConnectedToAnyBuildingDef(world, id, (ushort)VisualKind.BuildingAdditiveRefinery, (ushort)VisualKind.BuildingAmmoFactory))
                {
                    float room = MathF.Max(0f, 400f - world.Economy.Chemicals);
                    float move = MathF.Min(room, b.OutputBuffer);
                    world.Economy.Chemicals += move;
                    b.OutputBuffer -= move;
                }
            }
            else
            {
                world.Economy.Chemicals = MathF.Min(400f, world.Economy.Chemicals + produced);
            }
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
            if (buildings[i].FactionId != 0 || buildings[i].DefId != (ushort)VisualKind.BuildingAdditiveRefinery) continue;
            EntityId id = bEntities[i];
            bool hasEngineer = !world.ShiftSchedules.Has(id) || world.ShiftSchedules.GetRef(id).PresentEngineers >= 1;
            float staffRatio = GetStaffRatio(world, id);
            if (staffRatio <= 0.01f || !hasEngineer)
            {
                buildings[i].Flags |= BuildingFlags.Understaffed;
                continue;
            }

            buildings[i].Flags &= ~BuildingFlags.Understaffed;
            float addInteg = ProductionAndThermalSystem.GetBuildingIntegrityMultiplier(buildings[i].Band);
            if (addInteg <= 0f) continue;
            float maxOut = addDef.AdditiveProducePerSec * staffRatio * CitizenRoutineSystem.GetMoraleProductionMultiplier(world) * addInteg * dt;
            if (world.DieselReservoirs.Has(id))
            {
                ref readonly DieselReservoir chkRes = ref world.DieselReservoirs.GetRef(id);
                float room = MathF.Max(0f, chkRes.MaxVolume - chkRes.CurrentVolume);
                if (room <= 0.001f) continue;
                maxOut = MathF.Min(maxOut, room);
            }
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
            if (world.DieselReservoirs.Has(id))
            {
                ref DieselReservoir res = ref world.DieselReservoirs.GetRef(id);
                res.Fluid = FluidType.AdditiveDiesel;
                res.CurrentVolume = MathF.Min(res.MaxVolume, res.CurrentVolume + produced);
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
                float localTemp = world.Chunks.GetTemperatureAt((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY), world.AmbientTempC);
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

    private static bool HasFluidCarrierNear(SimulationWorld world, EntityId buildingId, float radius)
    {
        if (!world.Transforms.Has(buildingId)) return false;
        ref readonly SimTransform2D bt = ref world.Transforms.GetRef(buildingId);
        float rSq = radius * radius;
        ReadOnlySpan<EntityId> vEnts = world.Vehicles.Entities;
        Span<VehicleComponent> vehs = world.Vehicles.Data;
        for (int i = 0; i < vEnts.Length; i++)
        {
            EntityId vid = vEnts[i];
            if (vehs[i].VehicleRole is not (1 or 2) && !world.ArmoredTrains.Has(vid)) continue;
            if (world.CombatUnits.Has(vid) && world.CombatUnits.GetRef(vid).FactionId != 0) continue;
            if (!world.Transforms.Has(vid)) continue;
            ref readonly SimTransform2D vt = ref world.Transforms.GetRef(vid);
            float dx = vt.CurrX - bt.CurrX;
            float dy = vt.CurrY - bt.CurrY;
            if ((dx * dx) + (dy * dy) <= rSq) return true;
        }
        return false;
    }
}
