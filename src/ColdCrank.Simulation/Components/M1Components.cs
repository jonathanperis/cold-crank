using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Components;

public enum ShiftMode : byte
{
    OneShift12h = 1,
    TwoShifts24h = 2,
    DoubleShiftEmergency = 3,
}

public enum RoutinePhase : byte
{
    AtHome = 0,
    CommutingToWork = 1,
    Working = 2,
    CommutingToCanteen = 3,
    Eating = 4,
    CommutingHome = 5,
    SeekingShelter = 6,
    Incapacitated = 7,
    Hospitalized = 8,
    PurgingColdCrank = 9,
    Training = 10,
    HaulingCargo = 11,
    Garrisoned = 12,
}

public enum ColdStage : byte
{
    Comfortable = 0,
    Cold = 1,
    Freezing = 2,
    SevereHypothermia = 3,
}

public struct DieselReservoir
{
    public float CurrentVolume;
    public float MaxVolume;
    public FluidType Fluid;
    public float ConsumptionPerSecond;
    public float CountdownSeconds;
}

public struct ShiftSchedule
{
    public ShiftMode Mode;
    public byte RequiredWorkers;
    public byte RequiredDrivers;
    public byte RequiredEngineers;
    public byte PresentWorkers;
    public byte PresentDrivers;
    public byte PresentEngineers;
    public byte DelayedArrivals;
    public float FatigueAccumulator;
}

public struct GreenhouseThermal
{
    public float InertiaSeconds;
    public float MaxInertiaSeconds;
    public float CropProgress;
    public byte IsFrozen;
}

public struct CanteenComponent
{
    public float RawFoodBuffer;
    public float HotMealsBuffer;
    public float MaxBuffer;
}

public struct OilWellComponent
{
    public float BaseYieldPerSecond;
    public float RemainingRichness;
    public float InitialRichness;
    public float ResidualFloorFraction;
}

public struct ValveComponent
{
    public LogisticsPriority Priority;
    public byte IsOpen;
    public FluidType InjectedFluid;
    public int SegmentId;
}

public struct PipeNodeComponent
{
    public int SegmentId;
    public FluidType CurrentFluid;
    public byte IsHeated;
    public byte IsGelified;
    public byte FlowReduced;
    public float ThawProgress;
}

public struct HousingComponent
{
    public byte Capacity;
    public byte Occupied;
}

public struct CitizenRoutineComponent
{
    public EntityId HomeEntity;
    public EntityId WorkplaceEntity;
    public EntityId HospitalEntity;
    public EntityId PurgeTargetEntity;
    public EntityId HaulTargetEntity;
    public ShiftPhase AssignedShift;
    public RoutinePhase Phase;
    public ColdStage ColdState;
    public float ColdResistanceTimer;
    public float ShiftFatigue;
    public float PurgeProgress;
    public float CarriedSteel;
    public float CarriedRawFood;
    public float CriticalExposureSeconds;
    public int DelayedTicksThisShift;
}

public struct VehicleComponent
{
    public EntityId HomeGarage;
    public EntityId DriverEntity;
    public float Fuel;
    public float MaxFuel;
    public FluidType FuelType;
    public float TargetX;
    public float TargetY;
    public byte HasTarget;
    public byte Active;
    public float TilesCleared;
    public float Speed;
    public ColdCrankState EngineState;
    public float IdleSeconds;
    public float ThawProgress;
    public byte IdleWarmToggle;    // 0=Shutdown (saves fuel, gels at -25C), 1=IdleWarm (burns fuel, resists +1 tier)
    public byte VehicleRole;       // 0=Default, 1=CargoHauler, 2=FuelTanker
    public float PurgeGraceSeconds;
    public float CarriedCrude;
    public float CarriedChemicals;
}
