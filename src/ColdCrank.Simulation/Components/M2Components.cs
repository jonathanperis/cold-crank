using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Components;

public enum ThermalTier : byte
{
    ModerateCold = 1,   // -10C .. -20C
    IntenseCold = 2,    // -25C .. -39.9C
    SevereBlizzard = 3, // -40C .. -59.9C
    Whiteout = 4,       // <= -60C
}

public enum BlizzardProtocol : byte
{
    Manual = 0,
    AutoInjectAdditive = 1,
}

public enum RuinPolicy : byte
{
    Manual = 0,
    AutoRebuild = 1,
    AutoFortify = 2,
}

public enum DistrictSecurityState : byte
{
    Normal = 0,
    LocalAlarm = 1,
    Evacuate = 2,
}

public struct DistrictPolicy
{
    public int DistrictId;
    public BlizzardProtocol BlizzardProtocol;
    public LogisticsPriority DefaultLogisticsPriority;
    public RuinPolicy RuinPolicy;
    public DistrictSecurityState SecurityState;
    public byte AutoPurgeTriggered;
}

public struct ForecastSlot
{
    public int StartShiftIndex;
    public float TargetTempC;
    public ThermalTier Tier;
}

public sealed class ClimateState
{
    public const int SlotCount = 12;

    public readonly ForecastSlot[] Forecast = new ForecastSlot[SlotCount];
    public byte AutoScheduleEnabled = 1;
    public byte ManualTempOverride;
    public ThermalTier CurrentTier = ThermalTier.ModerateCold;
    public float OpticalVisibility = 1.0f;
    public float SnowfallRate = 1.0f;
    public int RevealedForecastShifts = 1;
    public byte BlizzardWarningActive;
    public int HoursUntilBlizzard = -1;
    public byte HasOperationalRadar;

    public ClimateState()
    {
        InitDefaultSchedule();
    }

    public void InitDefaultSchedule()
    {
        // 12 shifts (6 days): Moderate -> Intense -> Severe Blizzard -> Thaw -> Intense -> Whiteout -> Recovery
        float[] temps =
        [
            -15f, -20f, // D1: Moderate Cold
            -28f, -34f, // D2: Intense Cold
            -45f, -48f, // D3: Severe Blizzard
            -30f, -16f, // D4: Abating -> Natural Thaw
            -14f, -32f, // D5: Thaw -> Cold Front
            -62f, -22f, // D6: Whiteout -> Recovery
        ];
        for (int i = 0; i < SlotCount; i++)
        {
            Forecast[i] = new ForecastSlot
            {
                StartShiftIndex = i,
                TargetTempC = temps[i],
                Tier = ClassifyTemp(temps[i]),
            };
        }
    }

    public static ThermalTier ClassifyTemp(float tempC)
    {
        if (tempC <= -60f) return ThermalTier.Whiteout;
        if (tempC <= -40f) return ThermalTier.SevereBlizzard;
        if (tempC <= -25f) return ThermalTier.IntenseCold;
        return ThermalTier.ModerateCold;
    }

    public static float VisibilityForTier(ThermalTier tier) => tier switch
    {
        ThermalTier.ModerateCold => 1.00f,
        ThermalTier.IntenseCold => 0.75f,
        ThermalTier.SevereBlizzard => 0.25f,
        ThermalTier.Whiteout => 0.10f,
        _ => 1.00f,
    };

    public static float SnowfallRateForTier(ThermalTier tier) => tier switch
    {
        ThermalTier.ModerateCold => 1.0f,
        ThermalTier.IntenseCold => 1.5f,
        ThermalTier.SevereBlizzard => 2.5f,
        ThermalTier.Whiteout => 4.0f,
        _ => 1.0f,
    };

    public void MixIntoHash(ref StateHasher h)
    {
        h.MixByte(AutoScheduleEnabled);
        h.MixByte(ManualTempOverride);
        h.MixByte((byte)CurrentTier);
        h.MixFloat(OpticalVisibility);
        h.MixFloat(SnowfallRate);
        h.MixInt32(RevealedForecastShifts);
        h.MixByte(BlizzardWarningActive);
        h.MixInt32(HoursUntilBlizzard);
        h.MixByte(HasOperationalRadar);
    }
}

public struct ChemicalPlantComponent
{
    public float BaseYieldPerSecond;
    public float RemainingRichness;
    public float InitialRichness;
    public float ResidualFloorFraction;
}

public struct HospitalComponent
{
    public byte BedCapacity;
    public byte OccupiedBeds;
    public byte IsHeated;
    public int TreatedCount;
}

public struct TrainingCenterComponent
{
    public CitizenClass TargetClass;
    public float Progress;
    public float TrainDurationSeconds;
    public byte HasInstructor;
    public int TrainedCount;
    public EntityId TraineeEntity;
}

[Flags]
public enum CitizenTraitFlags : ushort
{
    None = 0,
    ColdHardened = 1 << 0,   // Sangue Frio: menos perda térmica
    ColdSensitive = 1 << 1,  // Friorento: perde calor mais rápido, busca abrigo antes
    IronStamina = 1 << 2,    // Fôlego de Ferro: acumula menos fadiga
    FastMetabolism = 1 << 3, // Apetite Forte: sente fome mais rápido
    Methodical = 1 << 4,     // Metódico: purga Cold Crank 20% mais rápido
    Stoic = 1 << 5,          // Estoico: tolera moral mais baixa antes de recusar turno
    VocalCritic = 1 << 6,    // Crítico Vocal: exige moral mais alta para turno dobrado
    Veteran = 1 << 7,        // Veterano: resistência leve ao frio e fadiga
}

public enum CitizenThoughtKind : byte
{
    None = 0,
    WarmAndContent = 1,
    SnowDelayedCommute = 2,
    HotMealGrateful = 3,
    HungryNoMeal = 4,
    FreezingOutdoors = 5,
    WorkplaceColdOrStarved = 6,
    DoubleShiftExhausted = 7,
    RefusedDoubleShift = 8,
    HospitalizedRecovery = 9,
    PurgingGelifiedPipe = 10,
    BlizzardDread = 11,
    PromotedSpecialist = 12,
    PlowClearedRoad = 13,
    HousingTooCold = 14,
}

/// <summary>
/// Unmanaged RCT-inspired individual NPC profile (zero GC allocations, AOT-safe for csharpc).
/// Stores procedural identity, gameplay-affecting traits/thresholds, history, and 4-slot thought ring buffer.
/// </summary>
public struct CitizenProfileComponent
{
    public const int ThoughtCooldownTicks = 150;

    public uint NameSeed;
    public byte AgeYears;
    public CitizenTraitFlags Traits;
    public float ColdToleranceMult;   // > 1.0 chills faster, < 1.0 resists cold better
    public float HungerRateMult;
    public float FatigueRateMult;
    public float MoraleRefusalFloor;
    public byte RefusingDoubleShift;
    public byte RecoveringFromHospital;
    public float RecoveryTimer;

    public int ShiftsCompleted;
    public int MealsEaten;
    public int HypothermiaEpisodes;
    public int PurgesCompleted;

    public CitizenThoughtKind Thought0;
    public CitizenThoughtKind Thought1;
    public CitizenThoughtKind Thought2;
    public CitizenThoughtKind Thought3;
    public long ThoughtTick0;
    public long ThoughtTick1;
    public long ThoughtTick2;
    public long ThoughtTick3;
    public byte ThoughtCursor;
    public long LastThoughtTick;

    public void PushThought(CitizenThoughtKind kind, long tick, bool force = false)
    {
        if (kind == CitizenThoughtKind.None)
        {
            return;
        }

        if (!force && LastThoughtTick > 0)
        {
            // Avoid spamming identical or rapid thoughts inside cooldown window.
            CitizenThoughtKind latest = GetThoughtFromNewest(0);
            if (latest == kind && (tick - LastThoughtTick) < ThoughtCooldownTicks * 2)
            {
                return;
            }
            if ((tick - LastThoughtTick) < ThoughtCooldownTicks)
            {
                return;
            }
        }

        int slot = ThoughtCursor & 3;
        switch (slot)
        {
            case 0: Thought0 = kind; ThoughtTick0 = tick; break;
            case 1: Thought1 = kind; ThoughtTick1 = tick; break;
            case 2: Thought2 = kind; ThoughtTick2 = tick; break;
            default: Thought3 = kind; ThoughtTick3 = tick; break;
        }
        ThoughtCursor = (byte)((slot + 1) & 3);
        LastThoughtTick = tick;
    }

    public readonly CitizenThoughtKind GetThoughtFromNewest(int ageIndex)
    {
        if (ageIndex < 0 || ageIndex >= 4) return CitizenThoughtKind.None;
        int slot = ((ThoughtCursor - 1 - ageIndex) + 8) & 3;
        return slot switch
        {
            0 => Thought0,
            1 => Thought1,
            2 => Thought2,
            _ => Thought3,
        };
    }

    public readonly long GetThoughtTickFromNewest(int ageIndex)
    {
        if (ageIndex < 0 || ageIndex >= 4) return 0;
        int slot = ((ThoughtCursor - 1 - ageIndex) + 8) & 3;
        return slot switch
        {
            0 => ThoughtTick0,
            1 => ThoughtTick1,
            2 => ThoughtTick2,
            _ => ThoughtTick3,
        };
    }
}
