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
        if (flags == CitizenTraitFlags.None) return "Comum";
        string result = string.Empty;
        void Add(CitizenTraitFlags bit, string label)
        {
            if ((flags & bit) == 0) return;
            result = result.Length == 0 ? label : result + ", " + label;
        }
        Add(CitizenTraitFlags.ColdHardened, "Sangue Frio");
        Add(CitizenTraitFlags.ColdSensitive, "Friorento");
        Add(CitizenTraitFlags.IronStamina, "Fôlego de Ferro");
        Add(CitizenTraitFlags.FastMetabolism, "Apetite Forte");
        Add(CitizenTraitFlags.Methodical, "Metódico");
        Add(CitizenTraitFlags.Stoic, "Estoico");
        Add(CitizenTraitFlags.VocalCritic, "Crítico Vocal");
        Add(CitizenTraitFlags.Veteran, "Veterano");
        return result;
    }

    public static string GetThoughtText(CitizenThoughtKind kind) => kind switch
    {
        CitizenThoughtKind.WarmAndContent => "Distrito aquecido. Dá para trabalhar bem.",
        CitizenThoughtKind.SnowDelayedCommute => "Neve grossa na avenida... vou atrasar no turno!",
        CitizenThoughtKind.HotMealGrateful => "Sopa quente no refeitório salvou meu dia.",
        CitizenThoughtKind.HungryNoMeal => "Estou com fome e o refeitório está vazio.",
        CitizenThoughtKind.FreezingOutdoors => "Minhas mãos estão congelando lá fora!",
        CitizenThoughtKind.WorkplaceColdOrStarved => "Meu posto está sem diesel e gelando rápido.",
        CitizenThoughtKind.DoubleShiftExhausted => "Turno dobrado está acabando com minhas forças.",
        CitizenThoughtKind.RefusedDoubleShift => "Recusei o turno dobrado. Preciso descansar!",
        CitizenThoughtKind.HospitalizedRecovery => "O Hospital e os Engenheiros me salvaram.",
        CitizenThoughtKind.PurgingGelifiedPipe => "Purgando diesel gelificado na linha!",
        CitizenThoughtKind.BlizzardDread => "O rádio avisou nevasca severa chegando...",
        CitizenThoughtKind.PromotedSpecialist => "Concluí a instrução e fui promovido!",
        CitizenThoughtKind.PlowClearedRoad => "O limpa-neve abriu a via bem na hora.",
        CitizenThoughtKind.HousingTooCold => "Minha habitação está fria demais esta noite.",
        _ => "Sem observações recentes.",
    };

    public static string GetVoiceShortLabel(CitizenThoughtKind kind) => kind switch
    {
        CitizenThoughtKind.WarmAndContent => "Aquecido",
        CitizenThoughtKind.SnowDelayedCommute => "Atraso neve",
        CitizenThoughtKind.HotMealGrateful => "Sopa quente",
        CitizenThoughtKind.HungryNoMeal => "Sem comida",
        CitizenThoughtKind.FreezingOutdoors => "Congelando",
        CitizenThoughtKind.WorkplaceColdOrStarved => "Posto s/ diesel",
        CitizenThoughtKind.DoubleShiftExhausted => "Exausto turno",
        CitizenThoughtKind.RefusedDoubleShift => "Recusou dobra",
        CitizenThoughtKind.HospitalizedRecovery => "No hospital",
        CitizenThoughtKind.PurgingGelifiedPipe => "Purgando duto",
        CitizenThoughtKind.BlizzardDread => "Medo nevasca",
        CitizenThoughtKind.PromotedSpecialist => "Promovido",
        CitizenThoughtKind.PlowClearedRoad => "Via limpa",
        CitizenThoughtKind.HousingTooCold => "Casa fria",
        _ => "Estável",
    };
}
