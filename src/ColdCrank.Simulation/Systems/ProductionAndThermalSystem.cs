using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Systems;

public static class ProductionAndThermalSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        // 1. Steel Foundries (scaled by Morale & IntegrityBand!)
        float moraleMult = CitizenRoutineSystem.GetMoraleProductionMultiplier(world);
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId != (ushort)VisualKind.BuildingSteelFoundry)
            {
                continue;
            }

            EntityId id = bEntities[i];
            if ((buildings[i].Flags & BuildingFlags.StarvedOfFuel) != 0)
            {
                continue;
            }

            float staffRatio = PipelineFluidSystem.GetStaffRatio(world, id);
            if (staffRatio <= 0.01f)
            {
                if ((buildings[i].Flags & BuildingFlags.Understaffed) == 0)
                {
                    buildings[i].Flags |= BuildingFlags.Understaffed;
                    world.MarkBuildingRenderDirty();
                }
                continue;
            }

            if ((buildings[i].Flags & BuildingFlags.Understaffed) != 0)
            {
                buildings[i].Flags &= ~BuildingFlags.Understaffed;
                world.MarkBuildingRenderDirty();
            }
            float integMult = GetBuildingIntegrityMultiplier(buildings[i].Band);
            if (integMult <= 0f) continue;
            BuildingDef def = BuildingCatalog.Get(VisualKind.BuildingSteelFoundry);
            const float foundryBufferCap = 60f;
            if (buildings[i].OutputBuffer < foundryBufferCap)
            {
                float produced = MathF.Min(foundryBufferCap - buildings[i].OutputBuffer, def.SteelProducePerSec * staffRatio * moraleMult * integMult * dt);
                buildings[i].OutputBuffer += produced;
            }
        }

        // 2. Heated Greenhouses (with thermal inertia before crop freezes -> physical OutputBuffer)
        ReadOnlySpan<EntityId> gEntities = world.GreenhouseThermals.Entities;
        Span<GreenhouseThermal> greenhouses = world.GreenhouseThermals.Data;
        float totalRawFood = 0f;
        for (int i = 0; i < gEntities.Length; i++)
        {
            EntityId id = gEntities[i];
            ref GreenhouseThermal gh = ref greenhouses[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(id);
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(id);

            bool fueled = (b.Flags & BuildingFlags.StarvedOfFuel) == 0;
            float localTemp = world.Chunks.GetTemperatureAt((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY), world.AmbientTempC);
            bool hasHeat = fueled && localTemp >= -1f;

            if (hasHeat)
            {
                gh.InertiaSeconds = MathF.Min(gh.MaxInertiaSeconds, gh.InertiaSeconds + (dt * 2f));
                if (gh.IsFrozen != 0)
                {
                    gh.IsFrozen = 0;
                    world.MarkBuildingRenderDirty();
                }

                float staffRatio = PipelineFluidSystem.GetStaffRatio(world, id);
                if (staffRatio > 0.01f)
                {
                    if ((b.Flags & BuildingFlags.Understaffed) != 0)
                    {
                        b.Flags &= ~BuildingFlags.Understaffed;
                        world.MarkBuildingRenderDirty();
                    }
                    const float ghBufferCap = 40f;
                    float ghInteg = GetBuildingIntegrityMultiplier(b.Band);
                    if (b.OutputBuffer < ghBufferCap && ghInteg > 0f)
                    {
                        float grown = 0.45f * staffRatio * moraleMult * ghInteg * dt;
                        gh.CropProgress += grown;
                        if (gh.CropProgress >= 1f)
                        {
                            float harvest = MathF.Floor(gh.CropProgress);
                            gh.CropProgress -= harvest;
                            b.OutputBuffer = MathF.Min(ghBufferCap, b.OutputBuffer + harvest);
                        }
                    }
                }
                else
                {
                    if ((b.Flags & BuildingFlags.Understaffed) == 0)
                    {
                        b.Flags |= BuildingFlags.Understaffed;
                        world.MarkBuildingRenderDirty();
                    }
                }
            }
            else
            {
                gh.InertiaSeconds = MathF.Max(0f, gh.InertiaSeconds - dt);
                if (gh.InertiaSeconds <= 0.001f)
                {
                    if (gh.IsFrozen == 0)
                    {
                        gh.IsFrozen = 1;
                        world.MarkBuildingRenderDirty();
                    }
                }

                world.Economy.PushAlert(
                    gh.IsFrozen != 0 ? AlertSeverity.Critical : AlertSeverity.Warning,
                    AlertKind.GreenhouseCooling,
                    id.Raw,
                    gh.InertiaSeconds);
            }

            totalRawFood += b.OutputBuffer;
        }

        // 2b. Include physical starter rations held in Expedition Core output buffers (prevents Tick-1 wipe!)
        ReadOnlySpan<EntityId> allBEnts = world.Buildings.Entities;
        Span<BuildingComponent> allB = world.Buildings.Data;
        for (int i = 0; i < allBEnts.Length; i++)
        {
            if (allB[i].FactionId == 0 && allB[i].DefId == (ushort)VisualKind.BuildingExpeditionCore && allB[i].OutputBuffer > 0f)
            {
                totalRawFood += allB[i].OutputBuffer;
            }
        }

        // 3. District Canteens (cook strictly from physical per-canteen RawFoodBuffer -> HotMealsBuffer)
        ReadOnlySpan<EntityId> cEntities = world.Canteens.Entities;
        Span<CanteenComponent> canteens = world.Canteens.Data;
        float totalHotMeals = 0f;

        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId id = cEntities[i];
            ref CanteenComponent canteen = ref canteens[i];
            ref BuildingComponent b = ref world.Buildings.GetRef(id);
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined) continue;

            bool fueled = (b.Flags & BuildingFlags.StarvedOfFuel) == 0;
            float staffRatio = PipelineFluidSystem.GetStaffRatio(world, id);
            float cInteg = GetBuildingIntegrityMultiplier(b.Band);
            if (fueled && staffRatio > 0.01f && cInteg > 0f && canteen.RawFoodBuffer > 0f && canteen.HotMealsBuffer < canteen.MaxBuffer)
            {
                float convert = MathF.Min(canteen.RawFoodBuffer, MathF.Min(canteen.MaxBuffer - canteen.HotMealsBuffer, 0.9f * staffRatio * moraleMult * cInteg * dt));
                canteen.RawFoodBuffer -= convert;
                canteen.HotMealsBuffer += convert;
            }

            totalRawFood += canteen.RawFoodBuffer;
            totalHotMeals += canteen.HotMealsBuffer;
        }

        // Read-only HUD telemetry sum (no global raw food pool teleportation!)
        Span<CitizenRoutineComponent> routines = world.CitizenRoutines.Data;
        for (int i = 0; i < routines.Length; i++)
        {
            totalRawFood += routines[i].CarriedRawFood;
        }

        world.Economy.RawFood = totalRawFood;
        world.Economy.HotMeals = totalHotMeals;
    }

    public static float GetBuildingIntegrityMultiplier(IntegrityBand band) => band switch
    {
        IntegrityBand.Intact => 1.0f,
        IntegrityBand.Damaged => 0.70f,
        _ => 0.0f, // Critical & Ruin halt production until repaired.
    };
}
