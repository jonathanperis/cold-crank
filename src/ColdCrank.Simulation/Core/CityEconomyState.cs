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
    BlizzardForecast36h = 8,
    PipeGelified = 9,
    VehicleColdCrank = 10,
    HospitalFull = 11,
    AdditiveDepleted = 12,
    DoubleShiftRefusals = 13,
    RadarContact = 14,
    BuildingUnderAttack = 15,
    BuildingCritical = 16,
    ChemicalFireActive = 17,
    AmmoLow = 18,
    NomadRaidIncoming = 19,
    ArmoredTrainHalted = 20,
    TrenchBombardment = 21,
    ConsortiumTrainInbound = 22,
    OutpostInterdicted = 23,
    DiplomaticConvoyArrived = 24,
    CitizenCasualty = 25,
    RadioUltimatum = 26,
    RefugeeConvoyArrived = 27,
    WorkerStrike = 28,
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
    public float Chemicals;
    public float AdditiveReservePool;
    public float Ammo;

    public float TotalDieselProduced;
    public float TotalDieselConsumed;
    public float TotalSteelProduced;
    public float TotalChemicalsProduced;
    public float TotalAdditiveProduced;
    public float TotalAmmoProduced;
    public int TotalMealsServed;
    public int TotalTilesPlowed;
    public int TotalDelayedShiftEvents;
    public int TotalHospitalCures;
    public int TotalEngineerPurges;
    public int TotalTrainedSpecialists;

    public float AvgMorale = 80f;
    public float AvgRoadSnowDepth;
    public int HypothermiaCount;
    public int StarvedBuildingsCount;
    public int ActiveSnowplows;
    public int GelifiedPipesCount;
    public int GelifiedVehiclesCount;
    public int HospitalizedCount;
    public int DoubleShiftRefusalsCount;
    public int ActiveFiresCount;
    public int ActiveRuinsCount;
    public int ActiveRaidersCount;
    public int MilitiaCount;
    public int LocalAlarmActiveCount;

    public int WorkerCount;
    public int EngineerCount;
    public int DriverCount;
    public int SoldierCount;

    public sbyte TrendSteel;
    public sbyte TrendDiesel;
    public sbyte TrendFood;
    public sbyte TrendChemicals;
    public sbyte TrendAmmo;
    public sbyte TrendAdditive;

    internal float PrevSteel;
    internal float PrevDiesel;
    internal float PrevFood;
    internal float PrevChemicals;
    internal float PrevAmmo;
    internal float PrevAdditive;

    public readonly int[] ThoughtHistogram = new int[16];
    public readonly AlertEntry[] Alerts = new AlertEntry[MaxAlerts];
    public int AlertCount;

    public void SeedTrendBaselines()
    {
        PrevSteel = Steel;
        PrevDiesel = CommonDieselStored + AdditiveDieselStored + AdditiveReservePool;
        PrevFood = RawFood + HotMeals;
        PrevChemicals = Chemicals;
        PrevAmmo = Ammo;
        PrevAdditive = AdditiveDieselStored;
        TrendSteel = 0;
        TrendDiesel = 0;
        TrendFood = 0;
        TrendChemicals = 0;
        TrendAmmo = 0;
        TrendAdditive = 0;
    }

    public void UpdateTrends()
    {
        float dieselNow = CommonDieselStored + AdditiveDieselStored + AdditiveReservePool;
        float foodNow = RawFood + HotMeals;

        TrendSteel = ComputeTrend(Steel, PrevSteel, 0.05f);
        TrendDiesel = ComputeTrend(dieselNow, PrevDiesel, 0.1f);
        TrendFood = ComputeTrend(foodNow, PrevFood, 0.05f);
        TrendChemicals = ComputeTrend(Chemicals, PrevChemicals, 0.05f);
        TrendAmmo = ComputeTrend(Ammo, PrevAmmo, 0.05f);
        TrendAdditive = ComputeTrend(AdditiveDieselStored, PrevAdditive, 0.05f);

        PrevSteel = Steel;
        PrevDiesel = dieselNow;
        PrevFood = foodNow;
        PrevChemicals = Chemicals;
        PrevAmmo = Ammo;
        PrevAdditive = AdditiveDieselStored;
    }

    private static sbyte ComputeTrend(float now, float prev, float eps)
    {
        float delta = now - prev;
        if (delta > eps) return 1;
        if (delta < -eps) return -1;
        return 0;
    }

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
        h.MixByte((byte)TrendSteel);
        h.MixByte((byte)TrendDiesel);
        h.MixByte((byte)TrendFood);
        h.MixInt32(AlertCount);
        for (int i = 0; i < AlertCount; i++)
        {
            h.MixByte((byte)Alerts[i].Severity);
            h.MixByte((byte)Alerts[i].Kind);
            h.MixUInt32(Alerts[i].TargetEntityRaw);
            h.MixFloat(Alerts[i].Value);
        }
    }

    public void MixM2IntoHash(ref StateHasher h)
    {
        h.MixFloat(Chemicals);
        h.MixFloat(AdditiveReservePool);
        h.MixFloat(TotalChemicalsProduced);
        h.MixFloat(TotalAdditiveProduced);
        h.MixInt32(TotalHospitalCures);
        h.MixInt32(TotalEngineerPurges);
        h.MixInt32(TotalTrainedSpecialists);
        h.MixInt32(GelifiedPipesCount);
        h.MixInt32(GelifiedVehiclesCount);
        h.MixInt32(HospitalizedCount);
        h.MixInt32(DoubleShiftRefusalsCount);
        h.MixByte((byte)TrendChemicals);
        for (int i = 0; i < ThoughtHistogram.Length; i++)
        {
            h.MixInt32(ThoughtHistogram[i]);
        }
    }

    public void MixM3IntoHash(ref StateHasher h)
    {
        h.MixFloat(Ammo);
        h.MixFloat(TotalAmmoProduced);
        h.MixByte((byte)TrendAmmo);
        h.MixInt32(ActiveFiresCount);
        h.MixInt32(ActiveRuinsCount);
        h.MixInt32(ActiveRaidersCount);
        h.MixInt32(MilitiaCount);
        h.MixInt32(LocalAlarmActiveCount);
    }
}
