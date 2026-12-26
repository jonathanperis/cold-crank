namespace ColdCrank.Simulation.Core;

public enum SimCommandKind : byte
{
    SetSpeed = 1,
    PlaceBuilding = 2,
    SetValvePriority = 3,
    SetRuinDestiny = 4,
    SetDistrictAlarm = 5,
    SpawnCitizen = 6,
    SetAmbientTemp = 7,
    PlaceRoad = 8,
    ToggleValveOpen = 9,
    SetBuildingShiftMode = 10,
    SetValveFluid = 11,
    SetDistrictBlizzardPolicy = 12,
    TriggerEngineerPurge = 13,
    SetClimateAutoSchedule = 14,
    OrderUnitMoveAttack = 15,
    ToggleMilitia = 16,
    ToggleDualFactoryRetool = 17,
    SpawnNomadRaid = 18,
    SetDistrictRuinPolicy = 19,
    DiplomacyAction = 20,
    ToggleArtilleryFireOnBlip = 21,
    CaptureRivalOutpost = 22,
    QueueVehicleProduction = 23,
    ToggleVehicleIdleWarm = 24,
    SetUnitStance = 25,
    OrderUnitFocusTarget = 26,
    OrderArtilleryFireMission = 27,
    RespondRadioUltimatum = 28,
    AssignBuildingDistrict = 29,
    SetDistrictLogisticsPriority = 30,
    SetDistrictEvacuate = 31,
    DemolishBuilding = 32,
    GarrisonBunker = 33,
    UngarrisonBunker = 34,
}

/// <summary>
/// Unmanaged blittable command record crossing the Godot/GDExtension C-ABI boundary.
/// </summary>
public readonly struct SimCommand
{
    public readonly SimCommandKind Kind;
    public readonly byte Flag0;
    public readonly int Arg0;
    public readonly int Arg1;
    public readonly int Arg2;
    public readonly float Float0;

    public SimCommand(SimCommandKind kind, int arg0 = 0, int arg1 = 0, int arg2 = 0, byte flag0 = 0, float float0 = 0f)
    {
        Kind = kind;
        Arg0 = arg0;
        Arg1 = arg1;
        Arg2 = arg2;
        Flag0 = flag0;
        Float0 = float0;
    }

    public static SimCommand SetSpeed(SimSpeed speed) =>
        new(SimCommandKind.SetSpeed, flag0: (byte)speed);

    public static SimCommand PlaceBuilding(int tileX, int tileY, ushort defId, int districtId = 0, byte rotationStep45 = 0, byte factionId = 0) =>
        new(SimCommandKind.PlaceBuilding, arg0: tileX, arg1: tileY, arg2: districtId | (factionId << 16), flag0: rotationStep45, float0: defId);

    public static SimCommand SetValvePriority(int valveEntityRaw, byte priority) =>
        new(SimCommandKind.SetValvePriority, arg0: valveEntityRaw, flag0: priority);

    public static SimCommand SetRuinDestiny(int buildingEntityRaw, byte destiny) =>
        new(SimCommandKind.SetRuinDestiny, arg0: buildingEntityRaw, flag0: destiny);

    public static SimCommand SetDistrictAlarm(int districtId, bool enabled) =>
        new(SimCommandKind.SetDistrictAlarm, arg0: districtId, flag0: enabled ? (byte)1 : (byte)0);

    public static SimCommand SpawnCitizen(float x, float y, byte citizenClass, int districtId = 0, bool isMilitia = false) =>
        new(SimCommandKind.SpawnCitizen, arg0: BitConverter.SingleToInt32Bits(x), arg1: BitConverter.SingleToInt32Bits(y), arg2: districtId, flag0: (byte)(citizenClass | (isMilitia ? 0x80 : 0)));

    public static SimCommand SetAmbientTemp(float tempCelsius) =>
        new(SimCommandKind.SetAmbientTemp, float0: tempCelsius);

    public static SimCommand PlaceRoad(int tileX, int tileY, byte roadTier) =>
        new(SimCommandKind.PlaceRoad, arg0: tileX, arg1: tileY, flag0: roadTier);

    public static SimCommand ToggleValveOpen(int valveEntityRaw, bool isOpen) =>
        new(SimCommandKind.ToggleValveOpen, arg0: valveEntityRaw, flag0: isOpen ? (byte)1 : (byte)0);

    public static SimCommand SetBuildingShiftMode(int buildingEntityRaw, byte shiftMode) =>
        new(SimCommandKind.SetBuildingShiftMode, arg0: buildingEntityRaw, flag0: shiftMode);

    public static SimCommand SetValveFluid(int valveEntityRaw, byte fluidType) =>
        new(SimCommandKind.SetValveFluid, arg0: valveEntityRaw, flag0: fluidType);

    public static SimCommand SetDistrictBlizzardPolicy(int districtId, byte protocol) =>
        new(SimCommandKind.SetDistrictBlizzardPolicy, arg0: districtId, flag0: protocol);

    public static SimCommand TriggerEngineerPurge(int targetEntityRaw = 0) =>
        new(SimCommandKind.TriggerEngineerPurge, arg0: targetEntityRaw);

    public static SimCommand SetClimateAutoSchedule(bool autoEnabled) =>
        new(SimCommandKind.SetClimateAutoSchedule, flag0: autoEnabled ? (byte)1 : (byte)0);

    public static SimCommand OrderUnitMoveAttack(float wx, float wz) =>
        new(SimCommandKind.OrderUnitMoveAttack, arg0: BitConverter.SingleToInt32Bits(wx), arg1: BitConverter.SingleToInt32Bits(wz));

    public static SimCommand ToggleMilitia() =>
        new(SimCommandKind.ToggleMilitia);

    public static SimCommand ToggleDualFactoryRetool(int factoryEntityRaw) =>
        new(SimCommandKind.ToggleDualFactoryRetool, arg0: factoryEntityRaw);

    public static SimCommand SpawnNomadRaid() =>
        new(SimCommandKind.SpawnNomadRaid);

    public static SimCommand SetDistrictRuinPolicy(int districtId, byte ruinPolicy) =>
        new(SimCommandKind.SetDistrictRuinPolicy, arg0: districtId, flag0: ruinPolicy);

    public static SimCommand DiplomacyAction(byte factionId, byte actionKind) =>
        new(SimCommandKind.DiplomacyAction, arg0: factionId, flag0: actionKind);

    public static SimCommand ToggleArtilleryFireOnBlip(int entityRaw, bool enabled) =>
        new(SimCommandKind.ToggleArtilleryFireOnBlip, arg0: entityRaw, flag0: enabled ? (byte)1 : (byte)0);

    public static SimCommand CaptureRivalOutpost(int outpostEntityRaw) =>
        new(SimCommandKind.CaptureRivalOutpost, arg0: outpostEntityRaw);

    public static SimCommand QueueVehicleProduction(int buildingEntityRaw, byte unitKind) =>
        new(SimCommandKind.QueueVehicleProduction, arg0: buildingEntityRaw, flag0: unitKind);

    public static SimCommand ToggleVehicleIdleWarm(int vehicleEntityRaw, bool warm) =>
        new(SimCommandKind.ToggleVehicleIdleWarm, arg0: vehicleEntityRaw, flag0: warm ? (byte)1 : (byte)0);

    public static SimCommand SetUnitStance(byte stance) =>
        new(SimCommandKind.SetUnitStance, flag0: stance);

    public static SimCommand OrderUnitFocusTarget(int targetEntityRaw) =>
        new(SimCommandKind.OrderUnitFocusTarget, arg0: targetEntityRaw);

    public static SimCommand OrderArtilleryFireMission(float wx, float wz) =>
        new(SimCommandKind.OrderArtilleryFireMission, arg0: BitConverter.SingleToInt32Bits(wx), arg1: BitConverter.SingleToInt32Bits(wz));

    public static SimCommand RespondRadioUltimatum(bool accept) =>
        new(SimCommandKind.RespondRadioUltimatum, flag0: accept ? (byte)1 : (byte)0);

    public static SimCommand AssignBuildingDistrict(int buildingEntityRaw, int districtId) =>
        new(SimCommandKind.AssignBuildingDistrict, arg0: buildingEntityRaw, arg1: districtId);

    public static SimCommand SetDistrictLogisticsPriority(int districtId, byte priority) =>
        new(SimCommandKind.SetDistrictLogisticsPriority, arg0: districtId, flag0: priority);

    public static SimCommand SetDistrictEvacuate(int districtId, bool evacuate) =>
        new(SimCommandKind.SetDistrictEvacuate, arg0: districtId, flag0: evacuate ? (byte)1 : (byte)0);

    public static SimCommand DemolishBuilding(int buildingEntityRaw) =>
        new(SimCommandKind.DemolishBuilding, arg0: buildingEntityRaw);

    public static SimCommand GarrisonBunker(int bunkerEntityRaw) =>
        new(SimCommandKind.GarrisonBunker, arg0: bunkerEntityRaw);

    public static SimCommand UngarrisonBunker(int bunkerEntityRaw) =>
        new(SimCommandKind.UngarrisonBunker, arg0: bunkerEntityRaw);
}
