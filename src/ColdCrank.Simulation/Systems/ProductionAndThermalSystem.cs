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
            float produced = def.SteelProducePerSec * staffRatio * dt;
            world.Economy.Steel += produced;
            world.Economy.TotalSteelProduced += produced;
        }

        // 2. Heated Greenhouses (with thermal inertia before crop freezes)
        ReadOnlySpan<EntityId> gEntities = world.GreenhouseThermals.Entities;
        Span<GreenhouseThermal> greenhouses = world.GreenhouseThermals.Data;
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
                    float grown = 0.45f * staffRatio * dt;
                    gh.CropProgress += grown;
                    if (gh.CropProgress >= 1f)
                    {
                        float harvest = MathF.Floor(gh.CropProgress);
                        gh.CropProgress -= harvest;
                        world.Economy.RawFood += harvest;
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
        }

        // 3. District Canteens (Raw Food -> Hot Meals buffer)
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
            if (fueled && staffRatio > 0.01f && world.Economy.RawFood > 0f && canteen.HotMealsBuffer < canteen.MaxBuffer)
            {
                float convert = MathF.Min(world.Economy.RawFood, MathF.Min(canteen.MaxBuffer - canteen.HotMealsBuffer, 0.9f * staffRatio * dt));
                world.Economy.RawFood -= convert;
                canteen.HotMealsBuffer += convert;
            }

            totalHotMeals += canteen.HotMealsBuffer;
        }

        world.Economy.HotMeals = totalHotMeals;
    }
}
