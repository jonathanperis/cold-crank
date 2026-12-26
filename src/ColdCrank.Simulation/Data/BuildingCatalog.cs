using ColdCrank.Simulation.Components;

namespace ColdCrank.Simulation.Data;

public readonly struct BuildingDef
{
    public readonly VisualKind Kind;
    public readonly float SteelCost;
    public readonly byte RequiredWorkers;
    public readonly byte RequiredDrivers;
    public readonly byte RequiredEngineers;
    public readonly ShiftMode DefaultShiftMode;
    public readonly float DieselConsumePerSec;
    public readonly float DieselProducePerSec;
    public readonly float CrudeProducePerSec;
    public readonly float SteelProducePerSec;
    public readonly float ChemicalsProducePerSec;
    public readonly float AdditiveProducePerSec;
    public readonly float HeatOutput;
    public readonly int HeatRadius;
    public readonly byte HousingCapacity;
    public readonly float TankCapacity;
    public readonly LogisticsPriority DefaultPriority;
    public readonly bool IsPipelineNode;
    public readonly byte TechTier;
    public readonly DepositKind RequiredDeposit;

    public BuildingDef(
        VisualKind kind,
        float steelCost,
        byte requiredWorkers = 0,
        byte requiredDrivers = 0,
        byte requiredEngineers = 0,
        ShiftMode defaultShiftMode = ShiftMode.TwoShifts24h,
        float dieselConsumePerSec = 0f,
        float dieselProducePerSec = 0f,
        float crudeProducePerSec = 0f,
        float steelProducePerSec = 0f,
        float chemicalsProducePerSec = 0f,
        float additiveProducePerSec = 0f,
        float heatOutput = 0f,
        int heatRadius = 0,
        byte housingCapacity = 0,
        float tankCapacity = 0f,
        LogisticsPriority defaultPriority = LogisticsPriority.Normal,
        bool isPipelineNode = false,
        byte techTier = 1,
        DepositKind requiredDeposit = DepositKind.None)
    {
        Kind = kind;
        SteelCost = steelCost;
        RequiredWorkers = requiredWorkers;
        RequiredDrivers = requiredDrivers;
        RequiredEngineers = requiredEngineers;
        DefaultShiftMode = defaultShiftMode;
        DieselConsumePerSec = dieselConsumePerSec;
        DieselProducePerSec = dieselProducePerSec;
        CrudeProducePerSec = crudeProducePerSec;
        SteelProducePerSec = steelProducePerSec;
        ChemicalsProducePerSec = chemicalsProducePerSec;
        AdditiveProducePerSec = additiveProducePerSec;
        HeatOutput = heatOutput;
        HeatRadius = heatRadius;
        HousingCapacity = housingCapacity;
        TankCapacity = tankCapacity;
        DefaultPriority = defaultPriority;
        IsPipelineNode = isPipelineNode;
        TechTier = techTier;
        RequiredDeposit = requiredDeposit;
    }
}

public static class BuildingCatalog
{
    public static bool IsBuildingUnlocked(Core.SimulationWorld world, ushort defId)
    {
        if (world.EnforceTechUnlocks == 0 || world.IsSandboxMode != 0)
        {
            return true;
        }
        BuildingDef def = Get((VisualKind)defId);
        if (def.TechTier <= 1) return true;

        bool hasRefinery = false, hasBoiler = false, hasFoundry = false, hasChem = false, hasSchool = false, hasAdditiveRef = false, hasDualFactory = false;
        ReadOnlySpan<Ecs.EntityId> bEnts = world.Buildings.Entities;
        Span<BuildingComponent> bData = world.Buildings.Data;
        for (int i = 0; i < bEnts.Length; i++)
        {
            if (bData[i].FactionId != 0 || bData[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            if ((bData[i].Flags & BuildingFlags.StarvedOfFuel) != 0) continue;
            switch ((VisualKind)bData[i].DefId)
            {
                case VisualKind.BuildingRefinery: hasRefinery = true; break;
                case VisualKind.BuildingBoiler: hasBoiler = true; break;
                case VisualKind.BuildingSteelFoundry: hasFoundry = true; break;
                case VisualKind.BuildingChemicalPlant: hasChem = true; break;
                case VisualKind.BuildingAdditiveRefinery: hasAdditiveRef = true; break;
                case VisualKind.BuildingDualFactory: hasDualFactory = true; break;
                case VisualKind.BuildingTechSchool:
                case VisualKind.BuildingDrivingCenter:
                case VisualKind.BuildingBarracks:
                    hasSchool = true;
                    break;
            }
        }
        if (def.TechTier == 2)
        {
            return hasRefinery && hasBoiler && hasFoundry;
        }
        return hasChem && hasAdditiveRef && hasDualFactory && hasSchool;
    }

    public static bool IsPlayerBuildable(ushort defId) =>
        IsValidBuildingKind(defId) &&
        (VisualKind)defId != VisualKind.BuildingRivalOutpost &&
        (VisualKind)defId != VisualKind.BuildingExpeditionCore;

    public static bool GetVehicleProductionSpec(byte unitKind, out float steelCost, out bool requiresMilMode, out bool isTrain)
    {
        switch ((VisualKind)unitKind)
        {
            case VisualKind.VehicleSnowplow:
                steelCost = 25f; requiresMilMode = false; isTrain = false; return true;
            case VisualKind.VehicleRubbleTractor:
                steelCost = 35f; requiresMilMode = false; isTrain = false; return true;
            case VisualKind.VehicleHalfTrack:
                steelCost = 45f; requiresMilMode = false; isTrain = false; return true;
            case VisualKind.VehicleMediumTank:
                steelCost = 85f; requiresMilMode = true; isTrain = false; return true;
            case VisualKind.VehicleArtillery:
                steelCost = 95f; requiresMilMode = true; isTrain = false; return true;
            case VisualKind.VehicleArmoredTrain:
                steelCost = 120f; requiresMilMode = false; isTrain = true; return true;
            default:
                steelCost = 0f; requiresMilMode = false; isTrain = false; return false;
        }
    }
    public static bool IsValidBuildingKind(ushort defId) => (VisualKind)defId is
        VisualKind.BuildingBoiler or
        VisualKind.BuildingHousing or
        VisualKind.BuildingRefinery or
        VisualKind.BuildingGreenhouse or
        VisualKind.BuildingHospital or
        VisualKind.BuildingRadar or
        VisualKind.BuildingBunker or
        VisualKind.BuildingExpeditionCore or
        VisualKind.BuildingOilWell or
        VisualKind.BuildingPipe or
        VisualKind.BuildingValve or
        VisualKind.BuildingReserveTank or
        VisualKind.BuildingCanteen or
        VisualKind.BuildingSteelFoundry or
        VisualKind.BuildingSnowplowGarage or
        VisualKind.BuildingChemicalPlant or
        VisualKind.BuildingAdditiveRefinery or
        VisualKind.BuildingHeatedPipe or
        VisualKind.BuildingTechSchool or
        VisualKind.BuildingDrivingCenter or
        VisualKind.BuildingBarracks or
        VisualKind.BuildingMilitiaArmory or
        VisualKind.BuildingAmmoFactory or
        VisualKind.BuildingDualFactory or
        VisualKind.BuildingTrainStation or
        VisualKind.BuildingRailTrack or
        VisualKind.BuildingRivalOutpost;

    public static BuildingDef Get(VisualKind kind) => kind switch
    {
        VisualKind.BuildingBoiler => new(
            kind, steelCost: 30f, requiredWorkers: 2, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.45f, heatOutput: 52f, heatRadius: 21,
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
            kind, steelCost: 40f, requiredEngineers: 2, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.18f, tankCapacity: 25f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingRadar => new(
            kind, steelCost: 30f, requiredEngineers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.15f, tankCapacity: 20f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true, techTier: 2),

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
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true, techTier: 1, requiredDeposit: DepositKind.Oil),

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

        VisualKind.BuildingChemicalPlant => new(
            kind, steelCost: 45f, requiredWorkers: 2, requiredEngineers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.28f, chemicalsProducePerSec: 1.4f, tankCapacity: 30f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true, techTier: 2, requiredDeposit: DepositKind.Chemical),

        VisualKind.BuildingAdditiveRefinery => new(
            kind, steelCost: 50f, requiredWorkers: 2, requiredEngineers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.20f, additiveProducePerSec: 2.2f, tankCapacity: 60f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingHeatedPipe => new(
            kind, steelCost: 6f, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.02f, tankCapacity: 4f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingTechSchool => new(
            kind, steelCost: 35f, requiredEngineers: 1, defaultShiftMode: ShiftMode.OneShift12h,
            dieselConsumePerSec: 0.10f, tankCapacity: 15f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingDrivingCenter => new(
            kind, steelCost: 35f, requiredDrivers: 1, defaultShiftMode: ShiftMode.OneShift12h,
            dieselConsumePerSec: 0.14f, tankCapacity: 20f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingBarracks => new(
            kind, steelCost: 35f, requiredWorkers: 1, defaultShiftMode: ShiftMode.OneShift12h,
            dieselConsumePerSec: 0.10f, tankCapacity: 20f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingMilitiaArmory => new(
            kind, steelCost: 20f, defaultShiftMode: ShiftMode.TwoShifts24h,
            defaultPriority: LogisticsPriority.Normal, techTier: 1),

        VisualKind.BuildingAmmoFactory => new(
            kind, steelCost: 45f, requiredWorkers: 2, requiredEngineers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.22f, tankCapacity: 25f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingDualFactory => new(
            kind, steelCost: 50f, requiredWorkers: 2, requiredEngineers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.28f, tankCapacity: 35f,
            defaultPriority: LogisticsPriority.Normal, isPipelineNode: true, techTier: 2),

        VisualKind.BuildingTrainStation => new(
            kind, steelCost: 65f, requiredWorkers: 2, requiredDrivers: 1, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.30f, tankCapacity: 80f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true, techTier: 3),

        VisualKind.BuildingRailTrack => new(
            kind, steelCost: 8f, defaultShiftMode: ShiftMode.TwoShifts24h,
            defaultPriority: LogisticsPriority.Normal, techTier: 3),

        VisualKind.BuildingRivalOutpost => new(
            kind, steelCost: 80f, defaultShiftMode: ShiftMode.TwoShifts24h,
            dieselConsumePerSec: 0.25f, tankCapacity: 40f,
            defaultPriority: LogisticsPriority.Critical, isPipelineNode: true, techTier: 3),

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
