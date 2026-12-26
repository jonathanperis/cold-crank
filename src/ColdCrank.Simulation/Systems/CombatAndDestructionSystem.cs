using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Systems;

public static class CombatAndDestructionSystem
{
    public static void Step(SimulationWorld world, float dt)
    {
        StepAmmoAndDualFactories(world, dt);
        StepChemicalFires(world, dt);
        StepRepairsAndRuins(world, dt);
        StepCombatUnits(world, dt);
        UpdateM3Telemetry(world);
    }

    public static void ApplyBuildingDamage(SimulationWorld world, EntityId id, float damage)
    {
        if (!world.Buildings.Has(id) || damage <= 0f) return;
        ref BuildingComponent b = ref world.Buildings.GetRef(id);
        if (b.DefId == (ushort)VisualKind.BuildingRuined) return;

        b.CurrentHp = MathF.Max(0f, b.CurrentHp - damage);
        float pct = b.MaxHp > 0.01f ? b.CurrentHp / b.MaxHp : 0f;

        // Trigger Local Alarm on attacked district automatically (docs/08 §4).
        BuildingFlags prevFlags = b.Flags;
        IntegrityBand prevBand = b.Band;
        if (b.DistrictId >= 0 && b.DistrictId < world.DistrictPolicies.Length)
        {
            world.DistrictPolicies[b.DistrictId].SecurityState = DistrictSecurityState.LocalAlarm;
            b.Flags |= BuildingFlags.UnderLocalAlarm;
            world.AudioEvents.Emit(AudioCueKind.LocalAlarmSiren, world.Clock.Tick, cooldownTicks: 240);
        }

        if (b.CurrentHp <= 0.001f)
        {
            CollapseBuildingIntoRuin(world, id);
            return;
        }

        if (pct < 0.30f)
        {
            b.Band = IntegrityBand.Critical;
            b.Flags |= BuildingFlags.NeedsRepair;
            world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.BuildingCritical, id.Raw, pct * 100f);
        }
        else if (pct < 0.70f)
        {
            b.Band = IntegrityBand.Damaged;
            b.Flags |= BuildingFlags.NeedsRepair;
            world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.BuildingUnderAttack, id.Raw, pct * 100f);
        }
        if (b.Flags != prevFlags || b.Band != prevBand)
        {
            world.MarkBuildingRenderDirty();
        }
    }

    public static void CollapseBuildingIntoRuin(SimulationWorld world, EntityId id)
    {
        ref BuildingComponent b = ref world.Buildings.GetRef(id);
        ushort origDef = b.DefId;
        ref readonly SimTransform2D tr = ref world.Transforms.GetRef(id);
        int tx = (int)MathF.Floor(tr.CurrX);
        int ty = (int)MathF.Floor(tr.CurrY);

        float dieselVol = world.DieselReservoirs.Has(id) ? world.DieselReservoirs.GetRef(id).CurrentVolume : 0f;
        bool wasAmmoFactory = origDef == (ushort)VisualKind.BuildingAmmoFactory;

        b.DefId = (ushort)VisualKind.BuildingRuined;
        b.CurrentHp = 0f;
        b.Band = IntegrityBand.Ruin;
        b.Flags = BuildingFlags.IsRubble | BuildingFlags.HasBlueprint;
        b.OutputBuffer = 0f;

        if (world.HeatEmitters.Has(id))
        {
            world.Chunks.MarkThermalDirtyInRadius(tx, ty, world.HeatEmitters.GetRef(id).RadiusTiles);
            world.HeatEmitters.Remove(id);
        }

        // Strip ALL functional building pools so ruins never keep pumping, cooking, housing, conducting, or shooting.
        world.OilWells.Remove(id);
        world.PipeNodes.Remove(id);
        world.Valves.Remove(id);
        world.DieselReservoirs.Remove(id);
        world.Housings.Remove(id);
        world.Hospitals.Remove(id);
        world.TrainingCenters.Remove(id);
        world.Canteens.Remove(id);
        world.GreenhouseThermals.Remove(id);
        world.ShiftSchedules.Remove(id);
        world.ChemicalPlants.Remove(id);
        world.DualFactories.Remove(id);
        world.CombatUnits.Remove(id);

        // Write physical rubble onto SurfaceGrid (provides cover + blocks heavy vehicles!).
        (ChunkCoord coord, int lx, int ly) = ChunkManager.WorldToChunk(tx, ty);
        if (world.Chunks.TryGetChunk(coord, out WorldChunk? ch) && ch != null)
        {
            ch.Surface[WorldChunk.CellIndex(lx, ly)].RubbleLevel = 200;
            ch.DirtySurface = true;
        }

        RuinDestiny destiny = RuinDestiny.Reconstruct;
        if (b.DistrictId >= 0 && b.DistrictId < world.DistrictPolicies.Length)
        {
            destiny = world.DistrictPolicies[b.DistrictId].RuinPolicy switch
            {
                RuinPolicy.AutoFortify => RuinDestiny.FortifyBunker,
                _ => RuinDestiny.Reconstruct,
            };
        }

        float steelSalvage = MathF.Max(6f, BuildingCatalog.Get((VisualKind)origDef).SteelCost * 0.45f);
        world.Rubbles.Add(id, new RubbleComponent
        {
            OriginalDefId = origDef,
            Destiny = destiny,
            ClearProgress = 0f,
            RebuildProgress = 0f,
            SalvageSteel = steelSalvage,
            Priority = BuildingCatalog.Get((VisualKind)origDef).DefaultPriority,
        });

        world.Milestones.TotalBuildingsDestroyed++;
        world.MarkAllCachesDirty();
        world.AudioEvents.Emit(AudioCueKind.BuildingCollapse, world.Clock.Tick, tx, ty, cooldownTicks: 20);
        world.CombatVfx.Emit(CombatVfxKind.RuinCollapseDust, tr.CurrX + 0.5f, tr.CurrY + 0.5f, tr.CurrX + 0.5f, tr.CurrY + 0.5f, 2.6f);

        // Chemical fire strictly proportional to REAL stored diesel volume (anti-exploit: <8L => ZERO fire!).
        if (dieselVol >= 8f)
        {
            float dur = MathF.Min(90f, dieselVol * 0.45f);
            int fireRadius = Math.Clamp((int)MathF.Ceiling(dieselVol / 25f), 2, 6);
            EntityId fireId = world.Entities.Create();
            world.Transforms.Add(fireId, new SimTransform2D { PrevX = tx, PrevY = ty, CurrX = tx, CurrY = ty });
            world.ChemicalFires.Add(fireId, new ChemicalFireComponent
            {
                RemainingSeconds = dur,
                InitialSeconds = dur,
                RadiusTiles = fireRadius,
                SmokeRadiusTiles = fireRadius + 4,
                HeatOutput = 36f,
                SourceDieselVolume = dieselVol,
            });
            world.HeatEmitters.Add(fireId, new HeatEmitterComponent { HeatOutput = 36f, RadiusTiles = fireRadius + 2, Active = 1 });
            world.Chunks.MarkThermalDirtyInRadius(tx, ty, fireRadius + 2);
            world.Milestones.TotalChemicalFires++;
            world.AudioEvents.Emit(AudioCueKind.ChemicalExplosion, world.Clock.Tick, tx, ty, cooldownTicks: 20);
            if (world.DieselReservoirs.Has(id)) world.DieselReservoirs.GetRef(id).CurrentVolume = 0f;
        }

        // Ammo Factory secondary explosion damages nearby buildings (docs/05 §4!).
        if (wasAmmoFactory && world.Economy.Ammo >= 5f)
        {
            world.Economy.Ammo = MathF.Max(0f, world.Economy.Ammo - 12f);
            world.AudioEvents.Emit(AudioCueKind.ChemicalExplosion, world.Clock.Tick, tx, ty, cooldownTicks: 10);
            ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
            for (int i = 0; i < bEntities.Length; i++)
            {
                EntityId other = bEntities[i];
                if (other.Raw == id.Raw) continue;
                ref readonly SimTransform2D ot = ref world.Transforms.GetRef(other);
                float dSq = ((ot.CurrX - tx) * (ot.CurrX - tx)) + ((ot.CurrY - ty) * (ot.CurrY - ty));
                if (dSq <= 25f)
                {
                    ApplyBuildingDamage(world, other, 35f);
                }
            }
        }
    }

    private static void StepAmmoAndDualFactories(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;

        // Ammo Factory competes for Chemicals with Additive Refinery (Invariant #5!).
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].DefId != (ushort)VisualKind.BuildingAmmoFactory) continue;
            if ((buildings[i].Flags & BuildingFlags.StarvedOfFuel) != 0 || buildings[i].Band == IntegrityBand.Critical) continue;
            EntityId id = bEntities[i];
            bool hasEng = !world.ShiftSchedules.Has(id) || world.ShiftSchedules.GetRef(id).PresentEngineers >= 1;
            float staff = PipelineFluidSystem.GetStaffRatio(world, id);
            if (!hasEng || staff <= 0.01f)
            {
                buildings[i].Flags |= BuildingFlags.Understaffed;
                continue;
            }
            buildings[i].Flags &= ~BuildingFlags.Understaffed;
            float eff = buildings[i].Band == IntegrityBand.Damaged ? 0.7f : 1.0f;
            float wantAmmo = 0.85f * staff * eff * dt;
            float chemNeed = wantAmmo * 0.35f;
            float steelNeed = wantAmmo * 0.20f;
            if (world.Economy.Chemicals >= chemNeed && world.Economy.Steel >= steelNeed && world.Economy.Ammo < 250f)
            {
                world.Economy.Chemicals -= chemNeed;
                world.Economy.Steel -= steelNeed;
                world.Economy.Ammo += wantAmmo;
                world.Economy.TotalAmmoProduced += wantAmmo;
            }
        }

        if (world.Economy.Ammo < 8f)
        {
            world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.AmmoLow, 0, world.Economy.Ammo);
        }

        // Dual Factory Retooling & production (Civil Tractors <-> Military Half-Tracks).
        ReadOnlySpan<EntityId> dEntities = world.DualFactories.Entities;
        Span<DualFactoryComponent> factories = world.DualFactories.Data;
        for (int i = 0; i < dEntities.Length; i++)
        {
            EntityId fid = dEntities[i];
            ref DualFactoryComponent df = ref factories[i];
            ref BuildingComponent fb = ref world.Buildings.GetRef(fid);
            if (fb.DefId == (ushort)VisualKind.BuildingRuined || (fb.Flags & BuildingFlags.StarvedOfFuel) != 0) continue;

            bool hasEng = !world.ShiftSchedules.Has(fid) || world.ShiftSchedules.GetRef(fid).PresentEngineers >= 1;
            float retoolMult = hasEng ? 1.5f : 0.7f;
            if (df.IsRetooling != 0)
            {
                df.RetoolProgress += 5.0f * retoolMult * dt;
                if (df.RetoolProgress >= 100f)
                {
                    df.IsRetooling = 0;
                    df.RetoolProgress = 0f;
                    df.MilitaryMode = df.MilitaryMode == 0 ? (byte)1 : (byte)0;
                }
                continue;
            }

            if (df.MilitaryMode != 0)
            {
                int friendlyHalfTracks = CountFriendlyCombatVehicles(world, isTractor: false);
                if (friendlyHalfTracks < 3 && world.Economy.Steel >= 0.4f * dt)
                {
                    df.ProductionProgress += 3.5f * dt;
                    world.Economy.Steel -= 0.15f * dt;
                    if (df.ProductionProgress >= 100f)
                    {
                        df.ProductionProgress = 0f;
                        ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fid);
                        world.SpawnHalfTrack(tr.CurrX + 2f, tr.CurrY + 2f, factionId: 0);
                    }
                }
            }
            else
            {
                int tractors = CountFriendlyCombatVehicles(world, isTractor: true);
                if (tractors < 2 && world.Economy.Steel >= 0.3f * dt)
                {
                    df.ProductionProgress += 3.5f * dt;
                    world.Economy.Steel -= 0.10f * dt;
                    if (df.ProductionProgress >= 100f)
                    {
                        df.ProductionProgress = 0f;
                        ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fid);
                        world.SpawnRubbleTractor(tr.CurrX + 2f, tr.CurrY + 2f);
                    }
                }
            }
        }
    }

    private static int CountFriendlyCombatVehicles(SimulationWorld world, bool isTractor)
    {
        int count = 0;
        ReadOnlySpan<EntityId> entities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> data = world.CombatUnits.Data;
        for (int i = 0; i < entities.Length; i++)
        {
            if (data[i].FactionId != 0) continue;
            if (isTractor && data[i].IsMilitarySelectable == 0 && world.Vehicles.Has(entities[i])) count++;
            if (!isTractor && data[i].IsMilitarySelectable != 0 && world.Vehicles.Has(entities[i])) count++;
        }
        return count;
    }

    private static void StepChemicalFires(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> fEntities = world.ChemicalFires.Entities;
        for (int i = fEntities.Length - 1; i >= 0; i--)
        {
            EntityId fid = fEntities[i];
            ref ChemicalFireComponent fire = ref world.ChemicalFires.GetRef(fid);
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fid);
            int fx = (int)MathF.Floor(tr.CurrX);
            int fy = (int)MathF.Floor(tr.CurrY);

            fire.RemainingSeconds -= dt;
            if (fire.RemainingSeconds <= 0f)
            {
                int r = fire.RadiusTiles;
                for (int dy = -r; dy <= r; dy++)
                {
                    for (int dx = -r; dx <= r; dx++)
                    {
                        (ChunkCoord c, int lx, int ly) = ChunkManager.WorldToChunk(fx + dx, fy + dy);
                        if (world.Chunks.TryGetChunk(c, out WorldChunk? ch) && ch != null)
                        {
                            ch.Surface[WorldChunk.CellIndex(lx, ly)].FireIntensity = 0;
                            ch.DirtySurface = true;
                        }
                    }
                }
                world.Chunks.MarkThermalDirtyInRadius(fx, fy, fire.RadiusTiles + 2);
                world.DestroyEntityAndComponents(fid);
                continue;
            }

            // Melt snow & paint fire intensity onto SurfaceGrid.
            int fr = fire.RadiusTiles;
            int frSq = fr * fr;
            for (int dy = -fr; dy <= fr; dy++)
            {
                for (int dx = -fr; dx <= fr; dx++)
                {
                    if ((dx * dx) + (dy * dy) > frSq) continue;
                    (ChunkCoord c, int lx, int ly) = ChunkManager.WorldToChunk(fx + dx, fy + dy);
                    if (world.Chunks.TryGetChunk(c, out WorldChunk? ch) && ch != null)
                    {
                        int idx = WorldChunk.CellIndex(lx, ly);
                        if ((ch.Surface[idx].SnowDepth >> 4) != 0) world.BumpNavTopologyVersion();
                        ch.Surface[idx].SnowDepth = 0;
                        ch.Surface[idx].FireIntensity = 220;
                        ch.DirtySurface = true;
                    }
                }
            }

            // Collateral thermal burn to citizens inside flame core.
            ReadOnlySpan<EntityId> cEntities = world.Citizens.Entities;
            for (int c = 0; c < cEntities.Length; c++)
            {
                ref readonly SimTransform2D ct = ref world.Transforms.GetRef(cEntities[c]);
                float dSq = ((ct.CurrX - fx) * (ct.CurrX - fx)) + ((ct.CurrY - fy) * (ct.CurrY - fy));
                if (dSq <= frSq)
                {
                    ref CitizenComponent cit = ref world.Citizens.GetRef(cEntities[c]);
                    cit.Health = MathF.Max(15f, cit.Health - (1.8f * dt));
                }
            }
            world.Economy.PushAlert(AlertSeverity.Warning, AlertKind.ChemicalFireActive, fid.Raw, fire.RemainingSeconds);
        }
    }

    private static void StepRepairsAndRuins(SimulationWorld world, float dt)
    {
        // 1. Automatic repair of Damaged / Critical buildings consuming Steel.
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        bool hasEngineer = world.Economy.EngineerCount >= 1;
        for (int i = 0; i < bEntities.Length; i++)
        {
            ref BuildingComponent b = ref buildings[i];
            if (b.FactionId != 0 || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if ((b.Flags & BuildingFlags.NeedsRepair) == 0) continue;
            if (world.Economy.ActiveRaidersCount > 0 && b.Band == IntegrityBand.Damaged) continue; // Wait or focus critical under fire!
            float repairRate = hasEngineer ? 4.5f : 1.5f;
            float steelCost = 0.25f * repairRate * dt;
            if (world.Economy.Steel < steelCost) continue;

            world.Economy.Steel -= steelCost;
            b.CurrentHp = MathF.Min(b.MaxHp, b.CurrentHp + (repairRate * dt));
            float pct = b.CurrentHp / b.MaxHp;
            IntegrityBand prevB = b.Band;
            BuildingFlags prevF = b.Flags;
            if (pct >= 0.99f)
            {
                b.Band = IntegrityBand.Intact;
                b.Flags &= ~BuildingFlags.NeedsRepair;
            }
            else if (pct >= 0.70f) b.Band = IntegrityBand.Intact;
            else if (pct >= 0.30f) b.Band = IntegrityBand.Damaged;
            if (b.Band != prevB || b.Flags != prevF) world.MarkBuildingRenderDirty();
        }

        // 2. Process Ruins & Blueprints across the 3 destinies.
        ReadOnlySpan<EntityId> rEntities = world.Rubbles.Entities;
        for (int i = rEntities.Length - 1; i >= 0; i--)
        {
            EntityId rid = rEntities[i];
            if (world.Buildings.GetRef(rid).FactionId != 0) continue;
            ref RubbleComponent rub = ref world.Rubbles.GetRef(rid);
            ref readonly SimTransform2D rtr = ref world.Transforms.GetRef(rid);
            bool tractorNearby = IsTractorNear(world, rtr.CurrX, rtr.CurrY, 4.5f);
            int rtx = (int)MathF.Floor(rtr.CurrX);
            int rty = (int)MathF.Floor(rtr.CurrY);

            switch (rub.Destiny)
            {
                case RuinDestiny.Cannibalize:
                {
                    float rate = tractorNearby ? 32f : 18f;
                    rub.ClearProgress += rate * dt;
                    if (rub.ClearProgress >= 100f)
                    {
                        world.Economy.Steel += rub.SalvageSteel;
                        ClearRubbleTile(world, rtx, rty);
                        world.DestroyEntityAndComponents(rid);
                        world.MarkAllCachesDirty();
                        world.Milestones.TotalRuinsCannibalized++;
                    }
                    break;
                }
                case RuinDestiny.FortifyBunker:
                {
                    rub.RebuildProgress += 24f * dt;
                    if (rub.RebuildProgress >= 100f && world.Economy.Steel >= 10f)
                    {
                        world.Economy.Steel -= 10f;
                        ClearRubbleTile(world, rtx, rty);
                        ref BuildingComponent rb = ref world.Buildings.GetRef(rid);
                        rb.DefId = (ushort)VisualKind.BuildingBunker;
                        rb.CurrentHp = 100f;
                        rb.MaxHp = 100f;
                        rb.Band = IntegrityBand.Intact;
                        rb.Flags = BuildingFlags.Operational;
                        world.OilWells.Remove(rid);
                        world.PipeNodes.Remove(rid);
                        world.Valves.Remove(rid);
                        world.DieselReservoirs.Remove(rid);
                        world.Housings.Remove(rid);
                        world.Hospitals.Remove(rid);
                        world.TrainingCenters.Remove(rid);
                        world.Canteens.Remove(rid);
                        world.GreenhouseThermals.Remove(rid);
                        world.ShiftSchedules.Remove(rid);
                        world.ChemicalPlants.Remove(rid);
                        world.DualFactories.Remove(rid);
                        world.HeatEmitters.Remove(rid);
                        if (!world.CombatUnits.Has(rid))
                        {
                            world.CombatUnits.Add(rid, new CombatUnitComponent
                            {
                                FactionId = 0, IsMilitarySelectable = 1, MaxHp = 100f, CurrentHp = 100f,
                                AttackDamage = 14f, AttackRange = 14f, AttackCooldown = 0.8f, Ammo = 30f, MaxAmmo = 40f, InCover = 1,
                            });
                        }
                        world.Rubbles.Remove(rid);
                        world.MarkAllCachesDirty();
                        world.Milestones.TotalRuinsFortified++;
                    }
                    break;
                }
                case RuinDestiny.Reconstruct:
                default:
                {
                    if (rub.ClearProgress < 100f)
                    {
                        float clearRate = tractorNearby ? 22f : 6f;
                        rub.ClearProgress = MathF.Min(100f, rub.ClearProgress + (clearRate * dt));
                    }
                    else
                    {
                        float buildRate = hasEngineer ? 12f : 5f;
                        rub.RebuildProgress += buildRate * dt;
                        float cost = BuildingCatalog.Get((VisualKind)rub.OriginalDefId).SteelCost * 0.5f;
                        if (rub.RebuildProgress >= 100f && world.Economy.Steel >= cost)
                        {
                            world.Economy.Steel -= cost;
                            ClearRubbleTile(world, rtx, rty);
                            ref BuildingComponent rb = ref world.Buildings.GetRef(rid);
                            rb.DefId = rub.OriginalDefId;
                            rb.CurrentHp = 100f;
                            rb.MaxHp = 100f;
                            rb.Band = IntegrityBand.Intact;
                            rb.Flags = BuildingFlags.Operational;
                            world.ReattachBuildingComponentsAfterRebuild(rid, rtx, rty, (VisualKind)rub.OriginalDefId, rb.FactionId);
                            world.Rubbles.Remove(rid);
                            world.MarkAllCachesDirty();
                            world.Milestones.TotalBuildingsRebuilt++;
                            world.Milestones.RebuiltFromBlueprint = 1;
                        }
                    }
                    break;
                }
            }
        }
    }

    private static bool IsTractorNear(SimulationWorld world, float x, float y, float radius)
    {
        float rSq = radius * radius;
        ReadOnlySpan<EntityId> entities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> data = world.CombatUnits.Data;
        for (int i = 0; i < entities.Length; i++)
        {
            if (data[i].FactionId == 0 && data[i].IsMilitarySelectable == 0 && world.Vehicles.Has(entities[i]))
            {
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(entities[i]);
                if (((tr.CurrX - x) * (tr.CurrX - x)) + ((tr.CurrY - y) * (tr.CurrY - y)) <= rSq) return true;
            }
        }
        return false;
    }

    private static void ClearRubbleTile(SimulationWorld world, int tx, int ty)
    {
        (ChunkCoord c, int lx, int ly) = ChunkManager.WorldToChunk(tx, ty);
        if (world.Chunks.TryGetChunk(c, out WorldChunk? ch) && ch != null)
        {
            ch.Surface[WorldChunk.CellIndex(lx, ly)].RubbleLevel = 0;
            ch.DirtySurface = true;
            world.BumpNavTopologyVersion();
        }
    }

    private static void StepCombatUnits(SimulationWorld world, float dt)
    {
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        for (int i = uEntities.Length - 1; i >= 0; i--)
        {
            EntityId id = uEntities[i];
            ref CombatUnitComponent u = ref world.CombatUnits.GetRef(id);
            if (u.CurrentHp <= 0f) continue;
            ref SimTransform2D tr = ref world.Transforms.GetRef(id);
            u.CooldownTimer = MathF.Max(0f, u.CooldownTimer - dt);

            bool isBuilding = world.Buildings.Has(id);
            if (!isBuilding)
            {
                bool isTrain = world.ArmoredTrains.Has(id);

                // Determine rubble cover bonus (55% damage reduction!).
                SurfaceCell cell = world.Chunks.GetSurfaceAt((int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY));
                u.InCover = cell.RubbleLevel > 0 ? (byte)1 : (byte)0;

                // Physical ammo resupply when near AmmoFactory / Barracks / Bunker.
                if (u.FactionId == 0 && u.Ammo < u.MaxAmmo && world.Economy.Ammo >= 1f && IsNearSupply(world, tr.CurrX, tr.CurrY, 8f))
                {
                    float take = MathF.Min(u.MaxAmmo - u.Ammo, MathF.Min(4f * dt, world.Economy.Ammo));
                    u.Ammo += take;
                    world.Economy.Ammo -= take;
                }

                // Armored Trains are strictly rail-bound (never steered cross-country!).
                if (isTrain)
                {
                    u.HasMoveOrder = 0;
                }
                else
                {
                    // Rubble Tractor automatically clears active ruins when no manual order overrides.
                    if (u.FactionId == 0 && u.IsMilitarySelectable == 0 && world.Vehicles.Has(id) && u.HasMoveOrder == 0)
                    {
                        EntityId ruin = FindNearestRuin(world, tr.CurrX, tr.CurrY);
                        if (ruin.IsValid)
                        {
                            ref readonly SimTransform2D rt = ref world.Transforms.GetRef(ruin);
                            MoveTowardNav(world, id, ref tr, rt.CurrX, rt.CurrY, 4.5f, dt, isVehicle: true, avoidRubble: false);
                        }
                        continue;
                    }

                    // Move order for RTS units (if mobile and not gelified).
                    bool gelified = world.Vehicles.Has(id) &&
                        world.Vehicles.GetRef(id).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified;
                    if (u.HasMoveOrder != 0 && !gelified)
                    {
                        float dist = MathF.Sqrt(((u.MoveOrderX - tr.CurrX) * (u.MoveOrderX - tr.CurrX)) + ((u.MoveOrderY - tr.CurrY) * (u.MoveOrderY - tr.CurrY)));
                        if (dist > 0.6f)
                        {
                            bool isVeh = world.Vehicles.Has(id);
                            bool isTractor = isVeh && u.FactionId == 0 && u.IsMilitarySelectable == 0;
                            float spd = isVeh ? 5.2f : 3.2f;
                            MoveTowardNav(world, id, ref tr, u.MoveOrderX, u.MoveOrderY, spd, dt, isVehicle: isVeh, avoidRubble: isVeh && !isTractor);
                        }
                        else
                        {
                            u.HasMoveOrder = 0;
                        }
                    }
                }
            }
            else
            {
                // Bunkers resupply from global Ammo pool.
                if (u.FactionId == 0 && u.Ammo < u.MaxAmmo && world.Economy.Ammo >= 1f)
                {
                    float take = MathF.Min(u.MaxAmmo - u.Ammo, MathF.Min(2f * dt, world.Economy.Ammo));
                    u.Ammo += take;
                    world.Economy.Ammo -= take;
                }
            }

            if (u.AttackDamage <= 0f || u.Ammo < 1f || u.CooldownTimer > 0f)
            {
                continue;
            }

            // Acquire target within range (respects VisibilityGrid for player units!).
            EntityId target = FindCombatTarget(world, id, u.FactionId, tr.CurrX, tr.CurrY, u.AttackRange);
            if (!target.IsValid) continue;

            u.Ammo -= 1f;
            u.CooldownTimer = u.AttackCooldown;
            u.FrontFatigue = MathF.Min(100f, u.FrontFatigue + 1.2f);
            ref readonly SimTransform2D tt = ref world.Transforms.GetRef(target);
            world.AudioEvents.Emit(AudioCueKind.GunfireBurst, world.Clock.Tick, tr.CurrX, tr.CurrY, cooldownTicks: 18);
            bool isHeavy = u.AttackDamage >= 20f;
            world.CombatVfx.Emit(isHeavy ? CombatVfxKind.TankShell : CombatVfxKind.BulletTracer, tr.CurrX, tr.CurrY, tt.CurrX, tt.CurrY, isHeavy ? 1.4f : 1.0f);

            if (world.CombatUnits.Has(target))
            {
                ref CombatUnitComponent tu = ref world.CombatUnits.GetRef(target);
                if (world.IsM5Enabled && u.FactionId != 0 && tu.FactionId != 0 && u.FactionId != tu.FactionId)
                {
                    world.M5Milestones.RivalVsRivalSkirmishObserved = 1;
                }
                float dmg = u.AttackDamage * (tu.InCover != 0 ? 0.45f : 1.0f);
                tu.CurrentHp = MathF.Max(0f, tu.CurrentHp - dmg);
                if (tu.CurrentHp <= 0f && world.Buildings.Has(target))
                {
                    CollapseBuildingIntoRuin(world, target);
                }
                else if (tu.CurrentHp <= 0f && !world.Buildings.Has(target))
                {
                    if (tu.FactionId != 0)
                    {
                        world.Milestones.TotalRaidersDestroyed++;
                    }
                    else if (world.Citizens.Has(target))
                    {
                        world.Citizens.GetRef(target).Health = 45f; // Wounded -> goes to Hospital!
                        tu.CurrentHp = tu.MaxHp * 0.35f;
                        continue;
                    }
                    world.QueueDestroyEntity(target);
                }
            }
            else if (world.Buildings.Has(target))
            {
                ApplyBuildingDamage(world, target, u.AttackDamage);
            }
        }
        world.FlushPendingDestroys();
    }

    private static EntityId FindCombatTarget(SimulationWorld world, EntityId self, byte myFaction, float x, float y, float range)
    {
        float bestDistSq = range * range;
        EntityId best = EntityId.None;

        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            EntityId cand = uEntities[i];
            if (cand.Raw == self.Raw || units[i].FactionId == myFaction || units[i].CurrentHp <= 0f) continue;
            if (world.IsM5Enabled && !M5WarfareAndDiplomacySystem.AreFactionsHostile(world, myFaction, units[i].FactionId)) continue;
            ref readonly SimTransform2D ct = ref world.Transforms.GetRef(cand);
            if (myFaction == 0 && !VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(ct.CurrX), (int)MathF.Floor(ct.CurrY)))
            {
                continue;
            }
            float dSq = ((ct.CurrX - x) * (ct.CurrX - x)) + ((ct.CurrY - y) * (ct.CurrY - y));
            if (dSq <= bestDistSq)
            {
                bestDistSq = dSq;
                best = cand;
            }
        }
        if (best.IsValid) return best;

        // Raiders may target player buildings directly (and in M5, hostile factions target enemy buildings).
        if (myFaction != 0 || world.IsM5Enabled)
        {
            ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
            Span<BuildingComponent> buildings = world.Buildings.Data;
            for (int i = 0; i < bEntities.Length; i++)
            {
                if (buildings[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
                if (buildings[i].FactionId == myFaction) continue;
                if (world.IsM5Enabled)
                {
                    if (!M5WarfareAndDiplomacySystem.AreFactionsHostile(world, myFaction, buildings[i].FactionId)) continue;
                }
                else if (buildings[i].FactionId != 0)
                {
                    continue;
                }
                ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
                float dSq = ((bt.CurrX - x) * (bt.CurrX - x)) + ((bt.CurrY - y) * (bt.CurrY - y));
                if (dSq <= bestDistSq)
                {
                    bestDistSq = dSq;
                    best = bEntities[i];
                }
            }
        }
        return best;
    }

    private static bool IsNearSupply(SimulationWorld world, float x, float y, float r)
    {
        float rSq = r * r;
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].FactionId != 0 || buildings[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (buildings[i].DefId is not ((ushort)VisualKind.BuildingAmmoFactory or (ushort)VisualKind.BuildingBarracks or (ushort)VisualKind.BuildingBunker or (ushort)VisualKind.BuildingMilitiaArmory))
                continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            if (((bt.CurrX - x) * (bt.CurrX - x)) + ((bt.CurrY - y) * (bt.CurrY - y)) <= rSq) return true;
        }
        return false;
    }

    private static EntityId FindNearestRuin(SimulationWorld world, float x, float y)
    {
        EntityId best = EntityId.None;
        float bestDistSq = float.MaxValue;
        ReadOnlySpan<EntityId> rEntities = world.Rubbles.Entities;
        for (int i = 0; i < rEntities.Length; i++)
        {
            ref readonly SimTransform2D rt = ref world.Transforms.GetRef(rEntities[i]);
            float dSq = ((rt.CurrX - x) * (rt.CurrX - x)) + ((rt.CurrY - y) * (rt.CurrY - y));
            if (dSq < bestDistSq) { bestDistSq = dSq; best = rEntities[i]; }
        }
        return best;
    }

    private static void MoveTowardNav(SimulationWorld world, EntityId id, ref SimTransform2D tr, float tx, float ty, float speed, float dt, bool isVehicle, bool avoidRubble)
    {
        float dx = tx - tr.CurrX;
        float dy = ty - tr.CurrY;
        float dist = MathF.Sqrt((dx * dx) + (dy * dy));
        if (dist <= 0.1f) return;
        float step = MathF.Min(dist, speed * dt);
        float ndx, ndy;
        if (isVehicle)
        {
            world.Navigation.GetVehicleMoveDirection(world, tr.CurrX, tr.CurrY, tx, ty, avoidRubble, out ndx, out ndy);
        }
        else
        {
            world.Navigation.GetCitizenMoveDirection(world, tr.CurrX, tr.CurrY, tx, ty, out ndx, out ndy);
        }
        _ = id;
        tr.CurrX += ndx * step;
        tr.CurrY += ndy * step;
        tr.RotationStep45 = SimMath.QuantizeDirection8(ndx, ndy);
    }

    private static void UpdateM3Telemetry(SimulationWorld world)
    {
        int raiders = 0;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < units.Length; i++)
        {
            if (units[i].FactionId != 0 && units[i].CurrentHp > 0f) raiders++;
        }

        int militia = 0;
        Span<CitizenComponent> cits = world.Citizens.Data;
        for (int i = 0; i < cits.Length; i++)
        {
            if (cits[i].IsMilitia != 0) militia++;
        }

        int alarms = 0;
        for (int d = 0; d < world.DistrictPolicies.Length; d++)
        {
            if (world.DistrictPolicies[d].SecurityState == DistrictSecurityState.LocalAlarm) alarms++;
        }

        world.Economy.ActiveFiresCount = world.ChemicalFires.Count;
        world.Economy.ActiveRuinsCount = world.Rubbles.Count;
        world.Economy.ActiveRaidersCount = raiders;
        world.Economy.MilitiaCount = militia;
        world.Economy.LocalAlarmActiveCount = alarms;

        if (raiders == 0 && world.Milestones.FirstRaidSpawned != 0 && world.Milestones.RepelledFirstNomadRaid == 0)
        {
            world.Milestones.RepelledFirstNomadRaid = 1;
            for (int d = 0; d < world.DistrictPolicies.Length; d++)
            {
                world.DistrictPolicies[d].SecurityState = DistrictSecurityState.Normal;
            }
            ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
            for (int i = 0; i < bEntities.Length; i++)
            {
                world.Buildings.GetRef(bEntities[i]).Flags &= ~BuildingFlags.UnderLocalAlarm;
            }
        }
    }
}
