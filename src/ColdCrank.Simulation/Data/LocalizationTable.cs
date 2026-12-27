using System.Text;

namespace ColdCrank.Simulation.Data;

/// <summary>
/// AOT-safe key-value localization table (zero reflection, zero Godot dependency).
/// Ships with English defaults; Godot pushes active TranslationServer values via
/// ApplyUtf8TabSeparated at runtime so adding languages requires no C# rebuild.
/// Never mixed into ComputeStateHash().
/// </summary>
public static class LocalizationTable
{
    private static readonly Dictionary<string, string> s_defaults = new(StringComparer.Ordinal)
    {
        // Clock, Forecast & Voices
        ["SIM_DAY_PREFIX"] = "D",
        ["SIM_SHIFT_DAY"] = "DAY",
        ["SIM_SHIFT_NIGHT"] = "NIGHT",
        ["SIM_FORECAST_PREFIX"] = "Forecast",
        ["SIM_VOICES_PREFIX"] = "Voices",

        // Citizen classes
        ["SIM_CLASS_WORKER"] = "Worker",
        ["SIM_CLASS_ENGINEER"] = "Engineer",
        ["SIM_CLASS_DRIVER"] = "Driver",
        ["SIM_CLASS_SOLDIER"] = "Soldier",
        ["SIM_CITIZEN_GENERIC"] = "Citizen",

        // RCT Traits
        ["SIM_TRAIT_COMMON"] = "Standard",
        ["SIM_TRAIT_COLD_HARDENED"] = "Cold-Hardened",
        ["SIM_TRAIT_COLD_SENSITIVE"] = "Cold-Sensitive",
        ["SIM_TRAIT_IRON_STAMINA"] = "Iron Stamina",
        ["SIM_TRAIT_FAST_METABOLISM"] = "High Appetite",
        ["SIM_TRAIT_METHODICAL"] = "Methodical",
        ["SIM_TRAIT_STOIC"] = "Stoic",
        ["SIM_TRAIT_VOCAL_CRITIC"] = "Vocal Critic",
        ["SIM_TRAIT_VETERAN"] = "Veteran",

        // Routine phases
        ["SIM_PHASE_WORKING"] = "Working",
        ["SIM_PHASE_COMMUTE_WORK"] = "Heading to work",
        ["SIM_PHASE_COMMUTE_CANTEEN"] = "Heading to canteen",
        ["SIM_PHASE_EATING"] = "Eating",
        ["SIM_PHASE_COMMUTE_HOME"] = "Heading home",
        ["SIM_PHASE_SHELTER"] = "Seeking shelter",
        ["SIM_PHASE_HOSPITAL"] = "Hospitalized",
        ["SIM_PHASE_PURGING"] = "Purging gelled line",
        ["SIM_PHASE_TRAINING"] = "In training",
        ["SIM_PHASE_HOME"] = "At home",

        // RCT Thoughts
        ["SIM_THOUGHT_WARM"] = "Warm district. Good conditions to work.",
        ["SIM_THOUGHT_SNOW_DELAY"] = "Deep snow on the avenue... going to miss shift!",
        ["SIM_THOUGHT_HOT_MEAL"] = "Hot soup at the canteen saved my day.",
        ["SIM_THOUGHT_HUNGRY"] = "I'm hungry and the canteen is empty.",
        ["SIM_THOUGHT_FREEZING"] = "My hands are freezing out here!",
        ["SIM_THOUGHT_WORKPLACE_COLD"] = "My station is out of diesel and freezing fast.",
        ["SIM_THOUGHT_DOUBLE_EXHAUSTED"] = "Double shifts are wearing me down.",
        ["SIM_THOUGHT_REFUSED_DOUBLE"] = "I refused the double shift. I need rest!",
        ["SIM_THOUGHT_HOSPITAL"] = "The Hospital and Engineers saved my life.",
        ["SIM_THOUGHT_PURGING"] = "Purging gelled diesel from the pipeline!",
        ["SIM_THOUGHT_BLIZZARD"] = "Radio warns a severe blizzard is closing in...",
        ["SIM_THOUGHT_PROMOTED"] = "Finished training and got promoted!",
        ["SIM_THOUGHT_PLOW_CLEARED"] = "Snowplow cleared the avenue right on time.",
        ["SIM_THOUGHT_HOUSING_COLD"] = "My housing block is far too cold tonight.",
        ["SIM_THOUGHT_DEFAULT"] = "No recent notes.",

        // RCT Voice short labels
        ["SIM_VOICE_WARM"] = "Warm",
        ["SIM_VOICE_SNOW_DELAY"] = "Snow delay",
        ["SIM_VOICE_HOT_MEAL"] = "Hot soup",
        ["SIM_VOICE_HUNGRY"] = "No food",
        ["SIM_VOICE_FREEZING"] = "Freezing",
        ["SIM_VOICE_WORKPLACE_COLD"] = "No diesel",
        ["SIM_VOICE_DOUBLE_EXHAUSTED"] = "Exhausted",
        ["SIM_VOICE_REFUSED_DOUBLE"] = "Refused shift",
        ["SIM_VOICE_HOSPITAL"] = "Hospitalized",
        ["SIM_VOICE_PURGING"] = "Purging pipe",
        ["SIM_VOICE_BLIZZARD"] = "Blizzard dread",
        ["SIM_VOICE_PROMOTED"] = "Promoted",
        ["SIM_VOICE_PLOW_CLEARED"] = "Road cleared",
        ["SIM_VOICE_HOUSING_COLD"] = "Cold housing",
        ["SIM_VOICE_DEFAULT"] = "Steady",

        // Buildings
        ["SIM_BLD_EXPEDITION_CORE"] = "Expedition Core",
        ["SIM_BLD_OIL_WELL"] = "Oil Well",
        ["SIM_BLD_REFINERY"] = "Basic Refinery",
        ["SIM_BLD_PIPE"] = "Pipeline",
        ["SIM_BLD_HEATED_PIPE"] = "Heated Pipeline",
        ["SIM_BLD_VALVE"] = "Isolation Valve",
        ["SIM_BLD_RESERVE_TANK"] = "Reserve Tank",
        ["SIM_BLD_BOILER"] = "District Boiler",
        ["SIM_BLD_HOUSING"] = "Housing Block",
        ["SIM_BLD_GREENHOUSE"] = "Heated Greenhouse",
        ["SIM_BLD_CANTEEN"] = "Canteen",
        ["SIM_BLD_STEEL_FOUNDRY"] = "Steel Foundry",
        ["SIM_BLD_SNOWPLOW_GARAGE"] = "Snowplow Garage",
        ["SIM_BLD_CHEMICAL_PLANT"] = "Chemical Plant",
        ["SIM_BLD_ADDITIVE_REFINERY"] = "Additive Refinery",
        ["SIM_BLD_HOSPITAL"] = "Hospital",
        ["SIM_BLD_RADAR"] = "Radio/Radar Tower",
        ["SIM_BLD_TECH_SCHOOL"] = "Tech School",
        ["SIM_BLD_DRIVING_CENTER"] = "Driving Center",
        ["SIM_BLD_BUNKER"] = "Bunker",
        ["SIM_BLD_BARRACKS"] = "Barracks",
        ["SIM_BLD_MILITIA_ARMORY"] = "Militia Armory",
        ["SIM_BLD_AMMO_FACTORY"] = "Ammo Factory",
        ["SIM_BLD_DUAL_FACTORY"] = "Dual Factory",
        ["SIM_BLD_RUIN"] = "Ruin",
        ["SIM_BLD_GENERIC"] = "Structure",

        // Vehicles & Cold Crank states
        ["SIM_VEH_SNOWPLOW"] = "Snowplow",
        ["SIM_VEH_HALFTRACK"] = "Armored Half-Track",
        ["SIM_VEH_TRACTOR"] = "Rubble Tractor",
        ["SIM_VEH_RAIDER"] = "Nomad Raider",
        ["SIM_ENG_RUNNING"] = "Running",
        ["SIM_ENG_IDLING"] = "Warm Idling",
        ["SIM_ENG_STALLED"] = "COLD CRANK STALLED",
        ["SIM_ENG_GELIFIED"] = "GELLED",

        // Fluids, priorities, shift modes, ruins & policies
        ["SIM_FLUID_COMMON"] = "Common",
        ["SIM_FLUID_ADDITIVE"] = "Additive",
        ["SIM_VALVE_OPEN"] = "OPEN",
        ["SIM_VALVE_CLOSED"] = "CLOSED",
        ["SIM_PRIO_LOW"] = "Low",
        ["SIM_PRIO_NORMAL"] = "Normal",
        ["SIM_PRIO_CRITICAL"] = "Critical",
        ["SIM_SHIFT_1X12"] = "1x12h",
        ["SIM_SHIFT_2X12"] = "2x12h",
        ["SIM_SHIFT_DOUBLE"] = "Double!",
        ["SIM_RUIN_RECONSTRUCT"] = "Reconstruct",
        ["SIM_RUIN_CANNIBALIZE"] = "Cannibalize",
        ["SIM_RUIN_FORTIFY"] = "Fortify (Bunker)",
        ["SIM_POLICY_MANUAL"] = "Manual",
        ["SIM_POLICY_AUTO_REBUILD"] = "Auto-Rebuild",
        ["SIM_POLICY_AUTO_FORTIFY"] = "Auto-Fortify",

        // Inspector field labels & tags
        ["SIM_LBL_TRAITS"] = "Traits",
        ["SIM_LBL_STATUS"] = "Status",
        ["SIM_LBL_THOUGHTS"] = "Thoughts",
        ["SIM_LBL_HISTORY"] = "Log",
        ["SIM_LBL_TEMP"] = "Temp",
        ["SIM_LBL_HUNGER"] = "Hunger",
        ["SIM_LBL_HEALTH"] = "Health",
        ["SIM_LBL_MORALE"] = "Morale",
        ["SIM_LBL_FATIGUE"] = "Fatigue",
        ["SIM_LBL_SHIFTS_UNIT"] = "shifts",
        ["SIM_LBL_SOUPS_UNIT"] = "soups",
        ["SIM_LBL_HYPO_UNIT"] = "hypo",
        ["SIM_LBL_PURGES_UNIT"] = "purges",
        ["SIM_LBL_YRS_UNIT"] = "y",
        ["SIM_LBL_RECOVERING"] = "[Recovering]",
        ["SIM_LBL_REFUSING_DOUBLE"] = "[REFUSES DOUBLE]",
        ["SIM_LBL_NO_DIESEL"] = "[NO DIESEL]",
        ["SIM_LBL_UNDERSTAFFED"] = "[UNDERSTAFFED]",
        ["SIM_LBL_GELIFIED"] = "GELLED",
        ["SIM_LBL_CRITICAL"] = "CRITICAL",
        ["SIM_LBL_DAMAGED"] = "DAMAGED",
        ["SIM_LBL_FROZEN"] = "FROZEN",
        ["SIM_LBL_COVER"] = "[COVER]",
        ["SIM_LBL_BEDS"] = "Beds",
        ["SIM_LBL_CURES"] = "Cures",
        ["SIM_LBL_INSTRUCTOR_OK"] = "Instructor 100%",
        ["SIM_LBL_INSTRUCTOR_NONE"] = "Instructor 0 (25% Self-Taught)",
        ["SIM_LBL_TRAINED"] = "Trained",
        ["SIM_LBL_MEALS"] = "Meals",
        ["SIM_LBL_DEPOSIT"] = "Deposit",
        ["SIM_LBL_INERTIA"] = "Inertia",
        ["SIM_LBL_RANGE"] = "Range",
        ["SIM_LBL_MODE"] = "Mode",
        ["SIM_LBL_MODE_MIL"] = "Military (Half-Track)",
        ["SIM_LBL_MODE_CIV"] = "Civil (Tractors)",
        ["SIM_LBL_RETOOLING"] = "RETOOLING",
        ["SIM_LBL_DESTINY"] = "Destiny",
        ["SIM_LBL_CLEAR"] = "Clear",
        ["SIM_LBL_BUILD"] = "Build",
        ["SIM_LBL_SCRAP"] = "Scrap",
        ["SIM_LBL_STEEL_UNIT"] = "steel",
        ["SIM_LBL_TILES_CLEARED"] = "Cleared tiles",
        ["SIM_LBL_LOOT"] = "Loot",
        ["SIM_LBL_CIVIL_MODE"] = "Civil Mode",
        ["SIM_LBL_SHIFT"] = "Shift",
        ["SIM_LBL_PRIO"] = "Prio",
        ["SIM_LBL_FLUID"] = "Fluid",
        ["SIM_LBL_SEG"] = "Seg",
        ["SIM_LBL_AMMO"] = "Ammo",
        ["SIM_LBL_CLS_W"] = "W",
        ["SIM_LBL_CLS_D"] = "D",
        ["SIM_LBL_CLS_E"] = "E",

        // Alerts
        ["SIM_ALERT_BOILER_LOW"] = "Boiler reserve",
        ["SIM_ALERT_GREENHOUSE_COOL"] = "Greenhouse cooling",
        ["SIM_ALERT_HYPOTHERMIA"] = "Hypothermia",
        ["SIM_ALERT_ROADS_SNOW"] = "Snow-blocked roads",
        ["SIM_ALERT_SHIFT_DELAY"] = "Shift delayed",
        ["SIM_ALERT_OIL_LOW"] = "Oil well residual",
        ["SIM_ALERT_STARVED"] = "Building out of diesel",
        ["SIM_ALERT_BLIZZARD_ACTIVE"] = "SEVERE BLIZZARD ACTIVE",
        ["SIM_ALERT_BLIZZARD_ETA"] = "Blizzard in",
        ["SIM_ALERT_PIPE_GEL"] = "Gelled pipe",
        ["SIM_ALERT_VEH_COLDCRANK"] = "Vehicle Cold Crank",
        ["SIM_ALERT_HOSP_FULL"] = "Hospital full",
        ["SIM_ALERT_ADD_EMPTY"] = "Additive depleted!",
        ["SIM_ALERT_DOUBLE_REFUSE"] = "Double shift refusal",
        ["SIM_ALERT_RADAR_CONTACT"] = "Radar contact",
        ["SIM_ALERT_UNDER_ATTACK"] = "Under attack",
        ["SIM_ALERT_CRITICAL_BLD"] = "CRITICAL STRUCTURE",
        ["SIM_ALERT_CHEM_FIRE"] = "Chemical fire",
        ["SIM_ALERT_AMMO_LOW"] = "Low ammo",
        ["SIM_ALERT_NOMAD_RAID"] = "NOMAD RAID",
        ["SIM_ALERT_CASUALTY"] = "Citizen casualty",
        ["SIM_ALERT_ULTIMATUM"] = "Radio ultimatum",
        ["SIM_ALERT_REFUGEES"] = "Refugee convoy arrived",
        ["SIM_ALERT_STRIKE"] = "Worker strike!",
        ["SIM_ALERT_GENERIC"] = "Alert",

        // Milestones
        ["SIM_MS_TITLE"] = "STRATEGIC MILESTONES",
        ["SIM_MS_BLIZZARD"] = "Survived 1st Severe Blizzard",
        ["SIM_MS_RAID_SEEN"] = "1st Nomad Raid detected",
        ["SIM_MS_RAID_REPELLED"] = "Raid repelled",
        ["SIM_MS_KILLS"] = "destroyed",
        ["SIM_MS_BLUEPRINT"] = "Blueprint rebuild",
        ["SIM_MS_REB_SHORT"] = "reb",
        ["SIM_MS_CAN_SHORT"] = "sal",
        ["SIM_MS_FRT_SHORT"] = "frt",
        ["SIM_MS_FIRES"] = "Chemical fires",
        ["SIM_MS_RUINS"] = "Ruins created",
        ["SIM_MS_RUIN_POLICY"] = "Ruin Policy (D0)",
        ["SIM_MS_SANDBOX_FREEPLAY"] = "Sandbox Freeplay — No win/loss timers",

        // M5 Frontier, Trains, Rivals & Diplomacy
        ["SIM_BLD_TRAIN_STATION"] = "Train Station",
        ["SIM_BLD_RAIL_TRACK"] = "Armored Rail",
        ["SIM_BLD_RIVAL_OUTPOST"] = "Rival Outpost",
        ["SIM_VEH_MEDIUM_TANK"] = "Medium Tank",
        ["SIM_VEH_ARTILLERY"] = "Artillery SPG",
        ["SIM_VEH_ARMORED_TRAIN"] = "Armored Train",
        ["SIM_VEH_TRENCH_TANK"] = "Trench Tank",
        ["SIM_VEH_CONSORTIUM_TRAIN"] = "Consortium Train",
        ["SIM_FAC_NOMADS"] = "Nomads",
        ["SIM_FAC_TRENCH"] = "Trench State",
        ["SIM_FAC_CONSORTIUM"] = "Rail Consortium",
        ["SIM_FAC_PLAYER"] = "Expedition",
        ["SIM_DIP_HOSTILE"] = "HOSTILE",
        ["SIM_DIP_TRUCE"] = "TRUCE",
        ["SIM_DIP_TRADE"] = "TRADE",
        ["SIM_DIP_SUBJUGATED"] = "SUBJUGATED",
        ["SIM_DIP_DEALS"] = "Deals",
        ["SIM_M5_CONVOYS"] = "Convoys",
        ["SIM_M5_REFUGEES"] = "Refugees",
        ["SIM_M5_SALVOS"] = "Salvos",
        ["SIM_ALERT_TRAIN_HALTED"] = "Train halted (rail break)",
        ["SIM_ALERT_TRENCH_BOMBARD"] = "Trench bombardment",
        ["SIM_ALERT_CONSORTIUM_TRAIN"] = "Consortium train",
        ["SIM_ALERT_OUTPOST_CAPTURE"] = "Outpost captured",
        ["SIM_ALERT_CONVOY_ARRIVED"] = "Convoy delivered",
        ["SIM_ZONE_CORE"] = "Zone 0 · Core",
        ["SIM_ZONE_BELT"] = "Zone 1 · Industrial Belt",
        ["SIM_ZONE_FRONTIER"] = "Zone 2+ · Deep Frontier",
        ["SIM_DEP_OIL"] = "Oil",
        ["SIM_DEP_ORE"] = "Ore",
        ["SIM_DEP_CHEM"] = "Chem",
        ["SIM_DIST_BLD"] = "bld",
        ["SIM_DIST_PRIO"] = "Prio",
        ["SIM_DIST_RUIN"] = "Ruin",
        ["SIM_DIST_BLIZZ"] = "Blizz",
        ["SIM_DIST_SEC"] = "Sec",
        ["SIM_ALERT_CRIT"] = "[CRIT]",
        ["SIM_ALERT_WARN"] = "[WARN]",
        ["SIM_PHASE_GARRISONED"] = "Garrisoned",
        ["SIM_LBL_TANK"] = "Tank",
        ["SIM_LBL_QUEUE"] = "Queue",
        ["SIM_LBL_GARRISON"] = "Garrison",
        ["SIM_BLIZZ_MANUAL"] = "Manual",
        ["SIM_BLIZZ_AUTO"] = "Auto-Inject",
        ["SIM_SEC_NORMAL"] = "Normal",
        ["SIM_SEC_ALARM"] = "Alarm",
        ["SIM_SEC_EVAC"] = "Evacuate",
        ["SIM_SQ_SQUAD"] = "Squad",
        ["SIM_SQ_HP"] = "HP",
        ["SIM_SQ_AMMO"] = "Ammo",
        ["SIM_SQ_FUEL"] = "Fuel",
        ["SIM_SQ_WARM"] = "WARM",
        ["SIM_SQ_OFF"] = "OFF",
        ["SIM_MS_VICTORY"] = "Frontier Victory Progress",
        ["SIM_MS_TRAIN"] = "Armored Train",
        ["SIM_MS_DEALS"] = "Deals",
        ["SIM_MS_OUTPOST"] = "Outpost",
        ["SIM_STANCE_ATK"] = "Atk-Move",
        ["SIM_STANCE_HOLD"] = "Hold",
        ["SIM_STANCE_RETREAT"] = "Retreat",
        ["SIM_UNIT_PLOW"] = "Snowplow",
        ["SIM_UNIT_TRACTOR"] = "Tractor",
        ["SIM_UNIT_HT"] = "Half-Track",
        ["SIM_UNIT_TANK"] = "Tank",
        ["SIM_UNIT_ARTY"] = "Artillery",
        ["SIM_UNIT_TRAIN"] = "Train",
    };

    private static readonly Dictionary<string, string> s_overrides = new(StringComparer.Ordinal);

    public static string Get(string key)
    {
        if (s_overrides.TryGetValue(key, out string? ov) && ov.Length > 0)
        {
            return ov;
        }
        return s_defaults.TryGetValue(key, out string? def) ? def : key;
    }

    public static void ResetToEnglish()
    {
        s_overrides.Clear();
    }

    public static int ApplyUtf8TabSeparated(ReadOnlySpan<byte> utf8Bytes)
    {
        if (utf8Bytes.IsEmpty || utf8Bytes.Length > 131072)
        {
            return 0;
        }

        string text;
        try
        {
            text = new UTF8Encoding(encoderShouldEmitUTF8Identifier: false, throwOnInvalidBytes: true).GetString(utf8Bytes);
        }
        catch (DecoderFallbackException)
        {
            return 0;
        }

        Dictionary<string, string> staged = new(StringComparer.Ordinal);
        int applied = 0;
        int start = 0;
        while (start < text.Length && applied < s_defaults.Count)
        {
            int nl = text.IndexOf('\n', start);
            int end = nl >= 0 ? nl : text.Length;
            int lineLen = end - start;
            if (lineLen > 0 && text[start + lineLen - 1] == '\r')
            {
                lineLen--;
            }

            if (lineLen > 0)
            {
                int tab = text.IndexOf('\t', start, lineLen);
                if (tab > start)
                {
                    string key = text.Substring(start, tab - start);
                    if (s_defaults.ContainsKey(key))
                    {
                        int valStart = tab + 1;
                        int rawLen = (start + lineLen) - valStart;
                        if (rawLen > 0)
                        {
                            string rawVal = text.Substring(valStart, Math.Min(1024, rawLen));
                            StringBuilder clean = new(Math.Min(256, rawVal.Length));
                            int ci = 0;
                            while (ci < rawVal.Length && clean.Length < 256)
                            {
                                char ch = rawVal[ci];
                                // Drop C0 (0x00..0x1F), DEL (0x7F), C1 (0x80..0x9F), and Unicode bidi override/isolate controls.
                                if (ch < 0x20 || ch == 0x7F || (ch >= 0x80 && ch <= 0x9F) ||
                                    (ch >= '\u202A' && ch <= '\u202E') || (ch >= '\u2066' && ch <= '\u2069'))
                                {
                                    ci++;
                                    continue;
                                }
                                if (char.IsHighSurrogate(ch))
                                {
                                    if (ci + 1 < rawVal.Length && char.IsLowSurrogate(rawVal[ci + 1]) && clean.Length + 2 <= 256)
                                    {
                                        clean.Append(ch);
                                        clean.Append(rawVal[ci + 1]);
                                    }
                                    ci += 2;
                                    continue;
                                }
                                if (char.IsLowSurrogate(ch))
                                {
                                    ci++;
                                    continue;
                                }
                                clean.Append(ch);
                                ci++;
                            }
                            if (clean.Length > 0)
                            {
                                bool isNew = !staged.ContainsKey(key);
                                staged[key] = clean.ToString();
                                if (isNew) applied++;
                            }
                        }
                    }
                }
            }

            start = nl >= 0 ? nl + 1 : text.Length;
        }

        if (staged.Count > 0)
        {
            s_overrides.Clear();
            foreach (KeyValuePair<string, string> kv in staged)
            {
                s_overrides[kv.Key] = kv.Value;
            }
        }
        return applied;
    }
}
