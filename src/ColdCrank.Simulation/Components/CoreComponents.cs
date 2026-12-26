namespace ColdCrank.Simulation.Components;

public enum IntegrityBand : byte
{
    Ruin = 0,
    Critical = 1,
    Damaged = 2,
    Intact = 3,
}

public enum FluidType : byte
{
    CommonDiesel = 0,
    AdditiveDiesel = 1,
}

public enum LogisticsPriority : byte
{
    Low = 0,
    Normal = 1,
    Critical = 2,
}

public enum CitizenClass : byte
{
    Worker = 0,
    Engineer = 1,
    Driver = 2,
    Soldier = 3,
}

public enum ColdCrankState : byte
{
    Running = 0,
    IdlingWarm = 1,
    ColdCrankStalled = 2,
    Gelified = 3,
}

public enum DifficultyMode : byte
{
    Standard = 0,
    Harsh = 1,
    Ironman = 2,
}

public enum GameModeKind : byte
{
    SkirmishFrontier = 0,
    ExpeditionFirstWhiteout = 1,
    SandboxMetropolis = 2,
}

public enum DepositKind : byte
{
    None = 0,
    Oil = 1,
    Ore = 2,
    Chemical = 3,
}

public enum ArmorClass : byte
{
    Light = 0,
    Armored = 1,
    Fortified = 2,
}

public enum UnitStance : byte
{
    AttackMove = 0,
    HoldPosition = 1,
    Retreat = 2,
}

public enum PlacementError : byte
{
    Ok = 0,
    NeedSteel = 1,
    BlockedSpace = 2,
    LockedTier = 3,
    RequiresOilDeposit = 4,
    RequiresChemDeposit = 5,
    ImpassableRidge = 6,
    InvalidBuilding = 7,
}

[Flags]
public enum BuildingFlags : byte
{
    None = 0,
    Operational = 1 << 0,
    NeedsRepair = 1 << 1,
    IsRubble = 1 << 2,
    HasBlueprint = 1 << 3,
    UnderLocalAlarm = 1 << 4,
    UsesAdditiveDiesel = 1 << 5,
    StarvedOfFuel = 1 << 6,
    Understaffed = 1 << 7,
}

public enum VisualKind : byte
{
    BuildingBoiler = 1,
    BuildingHousing = 2,
    BuildingRefinery = 3,
    BuildingGreenhouse = 4,
    BuildingHospital = 5,
    BuildingRadar = 6,
    BuildingBunker = 7,
    CitizenWorker = 10,
    CitizenEngineer = 11,
    CitizenDriver = 12,
    CitizenSoldier = 13,
    BuildingExpeditionCore = 20,
    BuildingOilWell = 21,
    BuildingPipe = 22,
    BuildingValve = 23,
    BuildingReserveTank = 24,
    BuildingCanteen = 25,
    BuildingSteelFoundry = 26,
    BuildingSnowplowGarage = 27,
    BuildingChemicalPlant = 28,
    BuildingAdditiveRefinery = 29,
    VehicleSnowplow = 30,
    BuildingHeatedPipe = 31,
    BuildingTechSchool = 32,
    BuildingDrivingCenter = 33,
    BuildingBarracks = 34,
    BuildingMilitiaArmory = 35,
    BuildingAmmoFactory = 36,
    BuildingDualFactory = 37,
    BuildingRuined = 38,
    VehicleHalfTrack = 39,
    VehicleNomadRaider = 40,
    VehicleRubbleTractor = 41,
    EffectChemicalFire = 42,
    BuildingTrainStation = 43,
    BuildingRailTrack = 44,
    BuildingRivalOutpost = 45,
    VehicleMediumTank = 46,
    VehicleArtillery = 47,
    VehicleArmoredTrain = 48,
    VehicleTrenchTank = 49,
    VehicleConsortiumTrain = 50,
}

public struct SimTransform2D
{
    public float PrevX;
    public float PrevY;
    public float CurrX;
    public float CurrY;
    public byte RotationStep45;
}

public struct BuildingComponent
{
    public ushort DefId;
    public int DistrictId;
    public byte FactionId;
    public BuildingFlags Flags;
    public float CurrentHp;
    public float MaxHp;
    public IntegrityBand Band;
    public float OutputBuffer;
}

public struct HeatEmitterComponent
{
    public float HeatOutput;
    public int RadiusTiles;
    public byte Active;
}

public struct CitizenComponent
{
    public CitizenClass Class;
    public byte IsMilitia;
    public float BodyTemp;
    public float Hunger;
    public float Health;
    public float Morale;
    public float VelX;
    public float VelY;
}
