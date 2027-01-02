using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

/// <summary>
/// Milestone 8 infinite procedural frontier chunk streaming (Zones 0 -&gt; 1 -&gt; 2+) and
/// sandbox Victory / Defeat evaluation (docs/09 §1.1 &amp; §1.4).
/// Defeat occurs ONLY on total human collapse (Citizens.Count == 0), never on losing one building.
/// </summary>
public static class InfiniteFrontierSystem
{
    public const byte OutcomeOngoing = 0;
    public const byte OutcomeVictory = 1;
    public const byte OutcomeDefeat = 2;

    public static void Step(SimulationWorld world)
    {
        if (!world.IsM8Enabled) return;
        EvaluateMatchOutcome(world);
    }

    public static int StreamFrontierAround(SimulationWorld world, int centerTileX, int centerTileY)
    {
        if (!world.IsM8Enabled) return 0;

        (ChunkCoord center, _, _) = ChunkManager.WorldToChunk(centerTileX, centerTileY);
        int newlyPopulated = 0;

        for (int dy = -1; dy <= 1; dy++)
        {
            for (int dx = -1; dx <= 1; dx++)
            {
                ChunkCoord coord = new(center.X + dx, center.Y + dy);
                if (!world.Chunks.CanCreateChunk(coord)) continue;
                WorldChunk ch = world.Chunks.GetOrCreateChunk(coord);
                if (ch.IsPopulated != 0) continue;

                ch.IsPopulated = 1;
                if (ch.Zone == WorldZone.Zone0Core) continue;

                PopulateProceduralChunk(world, ch);
                world.StreamedFrontierChunks++;
                newlyPopulated++;
            }
        }

        if (newlyPopulated > 0)
        {
            world.ExportSnapshot();
        }

        return newlyPopulated;
    }

    private static void PopulateProceduralChunk(SimulationWorld world, WorldChunk ch)
    {
        FixedRng rng = new(FixedRng.HashCoords(world.Seed ^ 0xF1E2D3C4B5A69788UL, ch.Coord.X, ch.Coord.Y));
        int ox = ch.OriginTileX + 16 + rng.NextInt(0, 24);
        int oy = ch.OriginTileY + 16 + rng.NextInt(0, 24);

        if (ch.Zone == WorldZone.Zone1IndustrialBelt)
        {
            int roll = rng.NextInt(0, 3);
            if (roll == 0)
            {
                // Peripheral Nomad camp / oil deposit skirmish (skip spawning raiders once Nomads are subjugated).
                if (world.FactionDiplomacy[1].Status != DiplomacyStatus.Subjugated)
                {
                    world.SpawnNomadRaider(ox, oy, FluidType.AdditiveDiesel);
                    world.SpawnNomadRaider(ox + 3f, oy + 2f, FluidType.CommonDiesel);
                }
                world.SpawnBuilding(ox - 5, oy, (ushort)VisualKind.BuildingOilWell, districtId: 1, factionId: 1);
            }
            else if (roll == 1)
            {
                // Trench border outpost with its own Oil Well supply
                world.SpawnBuilding(ox, oy, (ushort)VisualKind.BuildingRivalOutpost, districtId: 2, factionId: 2);
                world.SpawnBuilding(ox - 5, oy, (ushort)VisualKind.BuildingOilWell, districtId: 2, factionId: 2);
                world.SpawnMediumTank(ox + 4f, oy + 4f, factionId: 2);
            }
            else
            {
                // Salvageable derelict ruin from an earlier failed expedition
                EntityId ruin = world.SpawnBuilding(ox, oy, (ushort)VisualKind.BuildingReserveTank, districtId: 0, factionId: 0);
                CombatAndDestructionSystem.CollapseBuildingIntoRuin(world, ruin);
                if (world.FactionDiplomacy[1].Status != DiplomacyStatus.Subjugated)
                {
                    world.SpawnNomadRaider(ox - 6f, oy + 4f, FluidType.CommonDiesel);
                }
            }
            return;
        }

        // Zone 2+ Deep Frontier: fortified Trench State complex OR Rail Consortium armored corridor!
        if (rng.NextInt(0, 2) == 0)
        {
            world.SpawnBuilding(ox, oy, (ushort)VisualKind.BuildingRivalOutpost, districtId: 2, factionId: 2);
            world.SpawnBuilding(ox + 6, oy - 2, (ushort)VisualKind.BuildingOilWell, districtId: 2, factionId: 2);
            world.SpawnBuilding(ox - 6, oy + 4, (ushort)VisualKind.BuildingBunker, districtId: 2, factionId: 2);
            EntityId bk = world.FindBuildingAtTile(ox - 6, oy + 4, 1);
            if (bk.IsValid && world.CombatUnits.Has(bk))
            {
                world.CombatUnits.GetRef(bk).FactionId = 2;
            }
            world.SpawnMediumTank(ox + 4f, oy + 3f, factionId: 2);
            world.SpawnMediumTank(ox - 2f, oy + 6f, factionId: 2);
        }
        else
        {
            int minX = ch.OriginTileX + 6;
            int maxX = ch.OriginTileX + 56;
            int railY = ch.OriginTileY + 30;
            world.LayRailLine(minX, maxX, railY, factionId: 3);
            world.SpawnArmoredTrain(minX + 8, railY, minX, maxX, factionId: 3, FluidType.AdditiveDiesel, isIncendiary: true);
            world.SpawnBuilding(ox, railY + 4, (ushort)VisualKind.BuildingOilWell, districtId: 3, factionId: 3);
        }
    }

    public static void EvaluateMatchOutcome(SimulationWorld world)
    {
        // Defeat on total human collapse OR sustained Expedition thermal-population collapse (<5 citizens & 0 heat for 60s).
        if (world.Citizens.Count == 0)
        {
            world.MatchOutcome = OutcomeDefeat;
            return;
        }
        if (world.GameMode == GameModeKind.ExpeditionFirstWhiteout)
        {
            bool anyActiveHeat = false;
            Span<HeatEmitterComponent> heaters = world.HeatEmitters.Data;
            for (int i = 0; i < heaters.Length; i++)
            {
                if (heaters[i].Active != 0) { anyActiveHeat = true; break; }
            }
            if (world.Citizens.Count < 5 && !anyActiveHeat)
            {
                world.CoreCollapseSeconds += SimConstants.FixedDeltaSeconds;
                if (world.CoreCollapseSeconds >= 60f)
                {
                    world.MatchOutcome = OutcomeDefeat;
                    return;
                }
            }
            else
            {
                world.CoreCollapseSeconds = 0f;
            }
        }

        if (world.IsSandboxMode != 0 || world.MatchOutcome == OutcomeVictory || world.EndlessContinueAccepted != 0)
        {
            return;
        }

        bool blizzard = world.Milestones.SurvivedFirstBlizzard != 0;
        bool frontierWin = world.M5Milestones.RivalOutpostCapturedIntact != 0
            || (world.M5Milestones.TotalDiplomaticDeals >= 2 && world.M5Milestones.ArmoredTrainOperational != 0);

        if (blizzard && frontierWin)
        {
            world.MatchOutcome = OutcomeVictory;
        }
    }

    public static int ComputeVictoryProgressPct(SimulationWorld world)
    {
        int pct = 0;
        if (world.Milestones.SurvivedFirstBlizzard != 0) pct += 40;
        if (world.M5Milestones.ArmoredTrainOperational != 0) pct += 20;
        if (world.M5Milestones.RivalOutpostCapturedIntact != 0 || world.M5Milestones.TotalDiplomaticDeals >= 2) pct += 40;
        else if (world.M5Milestones.TotalDiplomaticDeals == 1) pct += 20;
        return Math.Clamp(pct, 0, 100);
    }
}
