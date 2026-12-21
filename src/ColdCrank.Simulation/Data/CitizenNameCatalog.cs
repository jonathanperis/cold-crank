using ColdCrank.Simulation.Components;

namespace ColdCrank.Simulation.Data;

/// <summary>
/// Zero-reflection static name, trait, and RCT-style thought catalogs (1,024 deterministic dieselpunk identities).
/// </summary>
public static class CitizenNameCatalog
{
    private static readonly string[] FirstNames =
    [
        "Aleksei", "Marta", "Henrik", "Clara", "Viktor", "Helena", "Tomas", "Olga",
        "Bruno", "Nadia", "Karel", "Sofia", "Lukas", "Irene", "Otto", "Vera",
        "Matias", "Dora", "Emil", "Lidia", "Josef", "Greta", "Sandro", "Alma",
        "Boris", "Freya", "Roman", "Klara", "Marek", "Tereza", "Stefan", "Hanna",
    ];

    private static readonly string[] LastNames =
    [
        "Kovacs", "Brenner", "Volkov", "Mendes", "Schaefer", "Novak", "Richter", "Silva",
        "Orlov", "Berger", "Petrov", "Ferreira", "Weber", "Dvorak", "Ziegler", "Moreira",
        "Keller", "Sokolov", "Hofmann", "Costa", "Lindner", "Morozov", "Bauer", "Almeida",
        "Varga", "Toman", "Seidel", "Barros", "Popov", "Krause", "Hasek", "Ribeiro",
    ];

    public static string GetFullName(uint nameSeed)
    {
        int first = (int)(nameSeed & 31U);
        int last = (int)((nameSeed >> 5) & 31U);
        return FirstNames[first] + " " + LastNames[last];
    }

    public static string GetTraitShortList(CitizenTraitFlags flags)
    {
        if (flags == CitizenTraitFlags.None) return LocalizationTable.Get("SIM_TRAIT_COMMON");
        string result = string.Empty;
        void Add(CitizenTraitFlags bit, string key)
        {
            if ((flags & bit) == 0) return;
            string label = LocalizationTable.Get(key);
            result = result.Length == 0 ? label : result + ", " + label;
        }
        Add(CitizenTraitFlags.ColdHardened, "SIM_TRAIT_COLD_HARDENED");
        Add(CitizenTraitFlags.ColdSensitive, "SIM_TRAIT_COLD_SENSITIVE");
        Add(CitizenTraitFlags.IronStamina, "SIM_TRAIT_IRON_STAMINA");
        Add(CitizenTraitFlags.FastMetabolism, "SIM_TRAIT_FAST_METABOLISM");
        Add(CitizenTraitFlags.Methodical, "SIM_TRAIT_METHODICAL");
        Add(CitizenTraitFlags.Stoic, "SIM_TRAIT_STOIC");
        Add(CitizenTraitFlags.VocalCritic, "SIM_TRAIT_VOCAL_CRITIC");
        Add(CitizenTraitFlags.Veteran, "SIM_TRAIT_VETERAN");
        return result;
    }

    public static string GetThoughtText(CitizenThoughtKind kind) => LocalizationTable.Get(kind switch
    {
        CitizenThoughtKind.WarmAndContent => "SIM_THOUGHT_WARM",
        CitizenThoughtKind.SnowDelayedCommute => "SIM_THOUGHT_SNOW_DELAY",
        CitizenThoughtKind.HotMealGrateful => "SIM_THOUGHT_HOT_MEAL",
        CitizenThoughtKind.HungryNoMeal => "SIM_THOUGHT_HUNGRY",
        CitizenThoughtKind.FreezingOutdoors => "SIM_THOUGHT_FREEZING",
        CitizenThoughtKind.WorkplaceColdOrStarved => "SIM_THOUGHT_WORKPLACE_COLD",
        CitizenThoughtKind.DoubleShiftExhausted => "SIM_THOUGHT_DOUBLE_EXHAUSTED",
        CitizenThoughtKind.RefusedDoubleShift => "SIM_THOUGHT_REFUSED_DOUBLE",
        CitizenThoughtKind.HospitalizedRecovery => "SIM_THOUGHT_HOSPITAL",
        CitizenThoughtKind.PurgingGelifiedPipe => "SIM_THOUGHT_PURGING",
        CitizenThoughtKind.BlizzardDread => "SIM_THOUGHT_BLIZZARD",
        CitizenThoughtKind.PromotedSpecialist => "SIM_THOUGHT_PROMOTED",
        CitizenThoughtKind.PlowClearedRoad => "SIM_THOUGHT_PLOW_CLEARED",
        CitizenThoughtKind.HousingTooCold => "SIM_THOUGHT_HOUSING_COLD",
        _ => "SIM_THOUGHT_DEFAULT",
    });

    public static string GetVoiceShortLabel(CitizenThoughtKind kind) => LocalizationTable.Get(kind switch
    {
        CitizenThoughtKind.WarmAndContent => "SIM_VOICE_WARM",
        CitizenThoughtKind.SnowDelayedCommute => "SIM_VOICE_SNOW_DELAY",
        CitizenThoughtKind.HotMealGrateful => "SIM_VOICE_HOT_MEAL",
        CitizenThoughtKind.HungryNoMeal => "SIM_VOICE_HUNGRY",
        CitizenThoughtKind.FreezingOutdoors => "SIM_VOICE_FREEZING",
        CitizenThoughtKind.WorkplaceColdOrStarved => "SIM_VOICE_WORKPLACE_COLD",
        CitizenThoughtKind.DoubleShiftExhausted => "SIM_VOICE_DOUBLE_EXHAUSTED",
        CitizenThoughtKind.RefusedDoubleShift => "SIM_VOICE_REFUSED_DOUBLE",
        CitizenThoughtKind.HospitalizedRecovery => "SIM_VOICE_HOSPITAL",
        CitizenThoughtKind.PurgingGelifiedPipe => "SIM_VOICE_PURGING",
        CitizenThoughtKind.BlizzardDread => "SIM_VOICE_BLIZZARD",
        CitizenThoughtKind.PromotedSpecialist => "SIM_VOICE_PROMOTED",
        CitizenThoughtKind.PlowClearedRoad => "SIM_VOICE_PLOW_CLEARED",
        CitizenThoughtKind.HousingTooCold => "SIM_VOICE_HOUSING_COLD",
        _ => "SIM_VOICE_DEFAULT",
    });
}
