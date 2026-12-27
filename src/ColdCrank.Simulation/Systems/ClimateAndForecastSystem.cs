using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Systems;

public static class ClimateAndForecastSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        ClimateState climate = world.Climate;
        int currentShiftIndex = (int)(world.Clock.Tick / SimConstants.TicksPerShift);
        int slotIdx = currentShiftIndex % ClimateState.SlotCount;

        // Seeded Escalating Climate Director: keep shifts 0..11 authentic, dynamically generate shifts >= 12 ahead.
        float diffOffset = world.Difficulty switch
        {
            DifficultyMode.Standard => 0f,
            DifficultyMode.Harsh => -4f,
            _ => -6f, // Ironman: harsher cold curve + single-autosave lock.
        };
        EnsureForecastHorizon(climate, world.Seed, currentShiftIndex, diffOffset);

        // 1. Auto climate schedule drives ambient temperature unless manually overridden.
        if (climate.AutoScheduleEnabled != 0 && climate.ManualTempOverride == 0)
        {
            float targetTemp = GetTargetTempForShift(climate, world.Seed, currentShiftIndex, diffOffset);
            if (MathF.Abs(world.AmbientTempC - targetTemp) > 0.01f)
            {
                world.SetAmbientTempInternal(targetTemp);
            }
        }

        // 2. Determine whether at least one Radio/Radar Tower is operational (Engineers + Diesel).
        bool hasRadar = false;
        EntityId radarEntity = EntityId.None;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId != (ushort)VisualKind.BuildingRadar)
            {
                continue;
            }

            EntityId id = bEntities[i];
            bool fueled = (buildings[i].Flags & BuildingFlags.StarvedOfFuel) == 0;
            bool staffed = !world.ShiftSchedules.Has(id) || world.ShiftSchedules.GetRef(id).PresentEngineers >= 1;
            if (fueled && staffed)
            {
                hasRadar = true;
                radarEntity = id;
                buildings[i].Flags &= ~BuildingFlags.Understaffed;
                break;
            }
            else if (!staffed)
            {
                buildings[i].Flags |= BuildingFlags.Understaffed;
            }
        }

        climate.HasOperationalRadar = hasRadar ? (byte)1 : (byte)0;
        climate.RevealedForecastShifts = hasRadar ? 4 : 1; // 48h with Radar vs 12h without Radar.

        // 3. Classify current thermal tier & visual/gameplay visibility parameters.
        ThermalTier tier = ClimateState.ClassifyTemp(world.AmbientTempC);
        climate.CurrentTier = tier;
        climate.OpticalVisibility = ClimateState.VisibilityForTier(tier);
        climate.SnowfallRate = ClimateState.SnowfallRateForTier(tier);

        // 4. Scan revealed forecast window for upcoming Severe Blizzard / Whiteout (<= 36h alert).
        int ticksIntoShift = world.Clock.TickInShift;
        float hoursLeftInShift = 12f * (1f - ((float)ticksIntoShift / SimConstants.TicksPerShift));
        int hoursUntilBlizzard = -1;
        bool warningActive = false;

        if (tier >= ThermalTier.SevereBlizzard)
        {
            hoursUntilBlizzard = 0;
            warningActive = true;
        }
        else
        {
            for (int offset = 1; offset <= climate.RevealedForecastShifts; offset++)
            {
                int futureShift = currentShiftIndex + offset;
                int futureSlot = futureShift % ClimateState.SlotCount;
                if (climate.Forecast[futureSlot].Tier >= ThermalTier.SevereBlizzard)
                {
                    int hrs = (int)MathF.Ceiling(hoursLeftInShift + ((offset - 1) * 12f));
                    hoursUntilBlizzard = hrs;
                    if (hrs <= 36)
                    {
                        warningActive = true;
                    }
                    break;
                }
            }
        }

        climate.HoursUntilBlizzard = hoursUntilBlizzard;
        climate.BlizzardWarningActive = warningActive ? (byte)1 : (byte)0;

        if (warningActive && hoursUntilBlizzard >= 0)
        {
            world.AudioEvents.Emit(AudioCueKind.BlizzardMorseWarning, world.Clock.Tick, cooldownTicks: 600);
            world.Economy.PushAlert(
                hoursUntilBlizzard == 0 ? AlertSeverity.Critical : AlertSeverity.Warning,
                AlertKind.BlizzardForecast36h,
                radarEntity.Raw,
                hoursUntilBlizzard);
        }

        // 5. Evaluate District Blizzard Policies (AutoInjectAdditive purges valves proactively!).
        bool hasAdditiveAvailable = (world.Economy.AdditiveReservePool + world.Economy.AdditiveDieselStored) >= 5f;
        for (int d = 0; d < world.DistrictPolicies.Length; d++)
        {
            ref DistrictPolicy pol = ref world.DistrictPolicies[d];
            if (pol.BlizzardProtocol != BlizzardProtocol.AutoInjectAdditive)
            {
                pol.AutoPurgeTriggered = 0;
                continue;
            }

            if (warningActive && hasAdditiveAvailable)
            {
                if (pol.AutoPurgeTriggered == 0)
                {
                    SetDistrictValvesFluid(world, d, FluidType.AdditiveDiesel);
                    pol.AutoPurgeTriggered = 1;
                }
            }
            else if (!warningActive && tier == ThermalTier.ModerateCold && pol.AutoPurgeTriggered != 0)
            {
                SetDistrictValvesFluid(world, d, FluidType.CommonDiesel);
                pol.AutoPurgeTriggered = 0;
            }
        }

        // 6. Spread BlizzardDread thought organically during active warning (every 40 ticks).
        if (warningActive && (world.Clock.Tick % 40) == 0)
        {
            ReadOnlySpan<EntityId> pEntities = world.CitizenProfiles.Entities;
            Span<CitizenProfileComponent> profiles = world.CitizenProfiles.Data;
            for (int i = 0; i < pEntities.Length; i++)
            {
                if ((i % 3) == 0)
                {
                    profiles[i].PushThought(CitizenThoughtKind.BlizzardDread, world.Clock.Tick);
                }
            }
        }
    }

    public static void EnsureForecastHorizon(ClimateState climate, ulong seed, int currentShift, float difficultyOffsetC)
    {
        for (int offset = 0; offset <= 6; offset++)
        {
            int sh = currentShift + offset;
            if (sh < ClimateState.SlotCount) continue;
            int slot = sh % ClimateState.SlotCount;
            if (climate.Forecast[slot].StartShiftIndex == sh) continue;
            float temp = ComputeProceduralShiftTemp(seed, sh, difficultyOffsetC);
            climate.Forecast[slot] = new ForecastSlot
            {
                StartShiftIndex = sh,
                TargetTempC = temp,
                Tier = ClimateState.ClassifyTemp(temp),
            };
        }
    }

    public static float GetTargetTempForShift(ClimateState climate, ulong seed, int shiftIndex, float difficultyOffsetC)
    {
        if (shiftIndex < ClimateState.SlotCount)
        {
            return MathF.Max(-70f, climate.Forecast[shiftIndex].TargetTempC + difficultyOffsetC);
        }
        int slot = shiftIndex % ClimateState.SlotCount;
        if (climate.Forecast[slot].StartShiftIndex == shiftIndex)
        {
            return climate.Forecast[slot].TargetTempC;
        }
        return ComputeProceduralShiftTemp(seed, shiftIndex, difficultyOffsetC);
    }

    private static float ComputeProceduralShiftTemp(ulong seed, int shiftIndex, float difficultyOffsetC)
    {
        FixedRng rng = new(FixedRng.HashCoords(seed ^ 0xC11A7E12345678UL, shiftIndex, 77));
        int phase = shiftIndex % 12;
        float baseT = phase switch
        {
            0 or 1 => -18f,
            2 or 3 => -31f,
            4 or 5 => -46f,
            6 or 7 => -24f,
            8 => -16f,
            9 => -34f,
            10 => -62f,
            _ => -26f,
        };
        int weekStep = shiftIndex / 14;
        float escalation = MathF.Min(12f, weekStep * 1.5f);
        float jitter = (rng.NextFloat01() * 6f) - 3f;
        return MathF.Max(-70f, MathF.Round(baseT - escalation + jitter + difficultyOffsetC));
    }

    private static void SetDistrictValvesFluid(SimulationWorld world, int districtId, FluidType fluid)
    {
        ReadOnlySpan<EntityId> vEntities = world.Valves.Entities;
        Span<ValveComponent> valves = world.Valves.Data;
        for (int i = 0; i < vEntities.Length; i++)
        {
            EntityId ve = vEntities[i];
            if (!world.Buildings.Has(ve)) continue;
            ref readonly BuildingComponent vb = ref world.Buildings.GetRef(ve);
            if (vb.FactionId == 0 && vb.DistrictId == districtId && valves[i].IsOpen != 0)
            {
                valves[i].InjectedFluid = fluid;
            }
        }
    }
}
