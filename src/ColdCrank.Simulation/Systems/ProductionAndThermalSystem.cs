using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Systems;

public static class ProductionAndThermalSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        // 1. Steel Foundries
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].DefId != (ushort)VisualKind.BuildingSteelFoundry)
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
                buildings[i].Flags |= BuildingFlags.Understaffed;
                continue;
            }

            buildings[i].Flags &= ~BuildingFlags.Understaffed;
            BuildingDef def = BuildingCatalog.Get(VisualKind.BuildingSteelFoundry);
            const float foundryBufferCap = 60f;
            if (buildings[i].OutputBuffer < foundryBufferCap)
            {
                float produced = MathF.Min(foundryBufferCap - buildings[i].OutputBuffer, def.SteelProducePerSec * staffRatio * dt);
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
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(id);

            bool fueled = (b.Flags & BuildingFlags.StarvedOfFuel) == 0;
            float localTemp = world.Chunks.GetTemperatureAt((int)tr.CurrX, (int)tr.CurrY, world.AmbientTempC);
            bool hasHeat = fueled && localTemp >= -1f;

            if (hasHeat)
            {
                gh.InertiaSeconds = MathF.Min(gh.MaxInertiaSeconds, gh.InertiaSeconds + (dt * 2f));
                gh.IsFrozen = 0;

                float staffRatio = PipelineFluidSystem.GetStaffRatio(world, id);
                if (staffRatio > 0.01f)
                {
                    b.Flags &= ~BuildingFlags.Understaffed;
                    const float ghBufferCap = 40f;
                    if (b.OutputBuffer < ghBufferCap)
                    {
                        float grown = 0.45f * staffRatio * dt;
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
                    b.Flags |= BuildingFlags.Understaffed;
                }
            }
            else
            {
                gh.InertiaSeconds = MathF.Max(0f, gh.InertiaSeconds - dt);
                if (gh.InertiaSeconds <= 0.001f)
                {
                    gh.IsFrozen = 1;
                }

                world.Economy.PushAlert(
                    gh.IsFrozen != 0 ? AlertSeverity.Critical : AlertSeverity.Warning,
                    AlertKind.GreenhouseCooling,
                    id.Raw,
                    gh.InertiaSeconds);
            }

            totalRawFood += b.OutputBuffer;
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

            bool fueled = (b.Flags & BuildingFlags.StarvedOfFuel) == 0;
            float staffRatio = PipelineFluidSystem.GetStaffRatio(world, id);
            if (fueled && staffRatio > 0.01f && canteen.RawFoodBuffer > 0f && canteen.HotMealsBuffer < canteen.MaxBuffer)
            {
                float convert = MathF.Min(canteen.RawFoodBuffer, MathF.Min(canteen.MaxBuffer - canteen.HotMealsBuffer, 0.9f * staffRatio * dt));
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
}
