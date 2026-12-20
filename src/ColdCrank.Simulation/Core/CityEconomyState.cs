namespace ColdCrank.Simulation.Core;

public enum AlertSeverity : byte
{
    Warning = 1,
    Critical = 2,
}

public enum AlertKind : byte
{
    None = 0,
    BoilerLowReserve = 1,
    GreenhouseCooling = 2,
    CitizenHypothermia = 3,
    RoadsSnowBlocked = 4,
    ShiftDelayed = 5,
    OilWellExhausting = 6,
    BuildingStarved = 7,
}

public struct AlertEntry
{
    public AlertSeverity Severity;
    public AlertKind Kind;
    public uint TargetEntityRaw;
    public float Value;
}

public sealed class CityEconomyState
{
    public const int MaxAlerts = 12;

    public float Steel;
    public float CrudeOil;
    public float CommonDieselStored;
    public float AdditiveDieselStored;
    public float RawFood;
    public float HotMeals;

    public float TotalDieselProduced;
    public float TotalDieselConsumed;
    public float TotalSteelProduced;
    public int TotalMealsServed;
    public int TotalTilesPlowed;
    public int TotalDelayedShiftEvents;

    public float AvgMorale = 80f;
    public float AvgRoadSnowDepth;
    public int HypothermiaCount;
    public int StarvedBuildingsCount;
    public int ActiveSnowplows;

    public int WorkerCount;
    public int EngineerCount;
    public int DriverCount;
    public int SoldierCount;

    public readonly AlertEntry[] Alerts = new AlertEntry[MaxAlerts];
    public int AlertCount;

    public void ClearAlerts()
    {
        AlertCount = 0;
    }

    public void PushAlert(AlertSeverity severity, AlertKind kind, uint targetEntityRaw, float value)
    {
        if (AlertCount >= MaxAlerts)
        {
            return;
        }

        Alerts[AlertCount++] = new AlertEntry
        {
            Severity = severity,
            Kind = kind,
            TargetEntityRaw = targetEntityRaw,
            Value = value,
        };
    }

    public void MixIntoHash(ref StateHasher h)
    {
        h.MixFloat(Steel);
        h.MixFloat(CrudeOil);
        h.MixFloat(CommonDieselStored);
        h.MixFloat(AdditiveDieselStored);
        h.MixFloat(RawFood);
        h.MixFloat(HotMeals);
        h.MixFloat(TotalDieselProduced);
        h.MixFloat(TotalDieselConsumed);
        h.MixFloat(TotalSteelProduced);
        h.MixInt32(TotalMealsServed);
        h.MixInt32(TotalTilesPlowed);
        h.MixInt32(TotalDelayedShiftEvents);
        h.MixFloat(AvgMorale);
        h.MixFloat(AvgRoadSnowDepth);
        h.MixInt32(HypothermiaCount);
        h.MixInt32(StarvedBuildingsCount);
        h.MixInt32(ActiveSnowplows);
        h.MixInt32(AlertCount);
        for (int i = 0; i < AlertCount; i++)
        {
            h.MixByte((byte)Alerts[i].Severity);
            h.MixByte((byte)Alerts[i].Kind);
            h.MixUInt32(Alerts[i].TargetEntityRaw);
            h.MixFloat(Alerts[i].Value);
        }
    }
}
