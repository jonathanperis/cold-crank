using ColdCrank.Simulation.Components;

namespace ColdCrank.Simulation.Data;

public readonly struct BuildingDef
{
    public readonly VisualKind Kind;
    public readonly float SteelCost;
    public readonly byte RequiredWorkers;
    public readonly byte RequiredDrivers;
    public readonly ShiftMode DefaultShiftMode;
    public readonly float DieselConsumePerSec;
    public readonly float DieselProducePerSec;
    public readonly float CrudeProducePerSec;
    public readonly float SteelProducePerSec;
    public readonly float HeatOutput;
    public readonly int HeatRadius;
    public readonly byte HousingCapacity;
    public readonly float TankCapacity;
    public readonly LogisticsPriority DefaultPriority;
    public readonly bool IsPipelineNode;

    public BuildingDef(
        VisualKind kind,
        float steelCost,
        byte requiredWorkers = 0,
        byte requiredDrivers = 0,
        ShiftMode defaultShiftMode = ShiftMode.TwoShifts24h,
        float dieselConsumePerSec = 0f,
        float dieselProducePerSec = 0f,
        float crudeProducePerSec = 0f,
        float steelProducePerSec = 0f,
        float heatOutput = 0f,
        int heatRadius = 0,
        byte housingCapacity = 0,
        float tankCapacity = 0f,
        LogisticsPriority defaultPriority = LogisticsPriority.Normal,
        bool isPipelineNode = false)
    {
        Kind = kind;
        SteelCost = steelCost;
        RequiredWorkers = requiredWorkers;
        RequiredDrivers = requiredDrivers;
        DefaultShiftMode = defaultShiftMode;
        DieselConsumePerSec = dieselConsumePerSec;
        DieselProducePerSec = dieselProducePerSec;
        CrudeProducePerSec = crudeProducePerSec;
        SteelProducePerSec = steelProducePerSec;
        HeatOutput = heatOutput;
        HeatRadius = heatRadius;
        HousingCapacity = housingCapacity;
        TankCapacity = tankCapacity;
        DefaultPriority = defaultPriority;
        IsPipelineNode = isPipelineNode;
    }
}

public static class BuildingCatalog
{
    public static BuildingDef Get(VisualKind kind) => kind switch
    {
        VisualKind.BuildingBoiler => new(
            kind, steelCost: 30f, requiredWorkers: 2, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.45f, heatOutput: 52f, heatRadius: 15,
            tankCapacity: 45f, defaultPriority: LogisticsPriority.Critical, isPipelineNode: true),

        VisualKind.BuildingHousing => new(
            kind, steelCost: 25f, defaultShiftMode: ShiftMode.TwoShifts24h,
            housingCapacity: 18, defaultPriority: LogisticsPriority.Critical),

        VisualKind.BuildingRefinery => new(
            kind, steelCost: 30f, requiredWorkers: 3, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselProducePerSec: 2.4f, tankCapacity: 40f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true),

        VisualKind.BuildingGreenhouse => new(
            kind, steelCost: 30f, requiredWorkers: 2, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.20f, tankCapacity: 24f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true),

        VisualKind.BuildingHospital => new(
            kind, steelCost: 40f, requiredWorkers: 0, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.18f, tankCapacity: 25f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true),

        VisualKind.BuildingRadar => new(
            kind, steelCost: 30f, requiredWorkers: 0, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.15f, tankCapacity: 20f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true),

        VisualKind.BuildingBunker => new(
            kind, steelCost: 20f, requiredWorkers: 0, defaultShiftMode: ShiftMode.TwoShifts24h,
            defaultPriority: LogisticsPriority.Normal),

        VisualKind.BuildingExpeditionCore => new(
            kind, steelCost: 0f, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.12f, heatOutput: 28f, heatRadius: 7,
            housingCapacity: 16, tankCapacity: 60f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true),

        VisualKind.BuildingOilWell => new(
            kind, steelCost: 15f, requiredWorkers: 2, defaultShiftMode: ShiftMode.TwoShifts24h,
            crudeProducePerSec: 3.2f, tankCapacity: 30f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true),

        VisualKind.BuildingPipe => new(
            kind, steelCost: 2f, defaultShiftMode: ShiftMode.TwoShifts24h,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true),

        VisualKind.BuildingValve => new(
            kind, steelCost: 5f, defaultShiftMode: ShiftMode.TwoShifts24h,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true),

        VisualKind.BuildingReserveTank => new(
            kind, steelCost: 20f, defaultShiftMode: ShiftMode.TwoShifts24h,
            tankCapacity: 180f, defaultPriority: LogisticsPriority.Normal, isPipelineNode: true),

        VisualKind.BuildingCanteen => new(
            kind, steelCost: 15f, requiredWorkers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.08f, tankCapacity: 15f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true),

        VisualKind.BuildingSteelFoundry => new(
            kind, steelCost: 30f, requiredWorkers: 3, defaultShiftMode: ShiftMode.OneShift12h,
            dieselConsumePerSec: 0.30f, steelProducePerSec: 0.55f, tankCapacity: 15f,
            defaultPriority: LogisticsPriority.Low, isPipelineNode: true),

        VisualKind.BuildingSnowplowGarage => new(
            kind, steelCost: 30f, requiredWorkers: 1, requiredDrivers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.15f, tankCapacity: 50f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true),

        _ => new(kind, steelCost: 15f),
    };

    public static float GetRoadSteelCost(byte roadTier) => roadTier switch
    {
        1 => 1f, // Compacted
        2 => 3f, // Concrete
        3 => 6f, // Heated corridor
        _ => 0f,
    };
}
