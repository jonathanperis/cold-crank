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

        // 1. Auto climate schedule drives ambient temperature unless manually overridden.
        if (climate.AutoScheduleEnabled != 0 && climate.ManualTempOverride == 0)
        {
            float targetTemp = climate.Forecast[slotIdx].TargetTempC;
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
            if (buildings[i].DefId != (ushort)VisualKind.BuildingRadar)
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
                int futureSlot = (slotIdx + offset) % ClimateState.SlotCount;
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

    private static void SetDistrictValvesFluid(SimulationWorld world, int districtId, FluidType fluid)
    {
        ReadOnlySpan<EntityId> vEntities = world.Valves.Entities;
        Span<ValveComponent> valves = world.Valves.Data;
        for (int i = 0; i < vEntities.Length; i++)
        {
            EntityId ve = vEntities[i];
            if (!world.Buildings.Has(ve)) continue;
            if (world.Buildings.GetRef(ve).DistrictId == districtId && valves[i].IsOpen != 0)
            {
                valves[i].InjectedFluid = fluid;
            }
        }
    }
}
