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
        if (b.FactionId == 0 && b.DistrictId >= 0 && b.DistrictId < world.DistrictPolicies.Length)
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
        bool wasHousing = origDef == (ushort)VisualKind.BuildingHousing || origDef == (ushort)VisualKind.BuildingExpeditionCore;
        if (wasHousing)
        {
            // Collapsing occupied housing inflicts real damage on citizens inside!
            ReadOnlySpan<EntityId> cEnts = world.Citizens.Entities;
            for (int ci = 0; ci < cEnts.Length; ci++)
            {
                EntityId cid = cEnts[ci];
                if (!world.CitizenRoutines.Has(cid)) continue;
                ref readonly CitizenRoutineComponent crt = ref world.CitizenRoutines.GetRef(cid);
                if (crt.HomeEntity.Raw == id.Raw && crt.Phase == RoutinePhase.AtHome)
                {
                    ref CitizenComponent cit = ref world.Citizens.GetRef(cid);
                    cit.Health = MathF.Max(0f, cit.Health - 40f);
                }
            }
        }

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

        // Release any parked bunker garrison (35% wounded HP evac) and trapped trainee before stripping pools.
        if (world.CombatUnits.Has(id) && origDef == (ushort)VisualKind.BuildingBunker)
        {
            ReadOnlySpan<EntityId> gEnts = world.CitizenRoutines.Entities;
            for (int gi = 0; gi < gEnts.Length; gi++)
            {
                ref CitizenRoutineComponent grt = ref world.CitizenRoutines.GetRef(gEnts[gi]);
                if (grt.Phase == RoutinePhase.Garrisoned && grt.WorkplaceEntity == id)
                {
                    grt.Phase = RoutinePhase.AtHome;
                    grt.WorkplaceEntity = EntityId.None;
                    if (world.Transforms.Has(gEnts[gi]))
                    {
                        ref SimTransform2D gtr = ref world.Transforms.GetRef(gEnts[gi]);
                        gtr.CurrX += 2.2f;
                        gtr.PrevX = gtr.CurrX;
                    }
                    if (world.Citizens.Has(gEnts[gi]))
                    {
                        ref CitizenComponent gc = ref world.Citizens.GetRef(gEnts[gi]);
                        gc.Health = MathF.Min(gc.Health, 35f);
                    }
                    if (world.CombatUnits.Has(gEnts[gi]))
                    {
                        ref CombatUnitComponent gcu = ref world.CombatUnits.GetRef(gEnts[gi]);
                        gcu.CurrentHp = MathF.Min(gcu.CurrentHp, gcu.MaxHp * 0.35f);
                    }
                }
            }
        }
        if (world.TrainingCenters.Has(id))
        {
            EntityId te = world.TrainingCenters.GetRef(id).TraineeEntity;
            if (te.IsValid && world.CitizenRoutines.Has(te))
            {
                ref CitizenRoutineComponent trt = ref world.CitizenRoutines.GetRef(te);
                trt.Phase = RoutinePhase.AtHome;
                trt.WorkplaceEntity = EntityId.None;
            }
        }
        if (world.DualFactories.Has(id) && b.FactionId == 0 && world.IsM1Enabled)
        {
            ref readonly DualFactoryComponent dfc = ref world.DualFactories.GetRef(id);
            float qRefund = 0f;
            if (dfc.QueueCount > 0 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueuedUnitKind, out float s0, out _, out _)) qRefund += s0 * 0.5f;
            if (dfc.QueueCount > 1 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueueSlot1, out float s1, out _, out _)) qRefund += s1 * 0.5f;
            if (dfc.QueueCount > 2 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueueSlot2, out float s2, out _, out _)) qRefund += s2 * 0.5f;
            if (dfc.QueueCount > 3 && BuildingCatalog.GetVehicleProductionSpec(dfc.QueueSlot3, out float s3, out _, out _)) qRefund += s3 * 0.5f;
            world.Economy.Steel += qRefund;
        }
        if (world.QueuedTrainStationEntity.IsValid && world.QueuedTrainStationEntity.Raw == id.Raw && world.QueuedTrainCount > 0)
        {
            if (b.FactionId == 0) world.Economy.Steel += world.QueuedTrainCount * 60f; // 50% of 120 Steel per queued train
            world.QueuedTrainCount = 0;
            world.QueuedTrainStationEntity = EntityId.None;
            world.TrainBuildProgress = 0f;
        }
        if (world.NomadCampEntity.IsValid && world.NomadCampEntity.Raw == id.Raw)
        {
            world.Economy.Steel += 45f;
            world.DepositPhysicalAdditiveBounty(25f);
            world.NomadCampEntity = EntityId.None;
            world.FactionDiplomacy[1].OutpostEntity = EntityId.None;
            world.FactionDiplomacy[1].Status = DiplomacyStatus.Subjugated;
        }
        for (int f = 0; f < world.FactionDiplomacy.Length; f++)
        {
            if (world.FactionDiplomacy[f].OutpostEntity.Raw == id.Raw)
            {
                world.FactionDiplomacy[f].OutpostEntity = EntityId.None;
            }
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

        float steelSalvage = origDef is (ushort)VisualKind.BuildingPipe or (ushort)VisualKind.BuildingHeatedPipe
            ? MathF.Max(1f, BuildingCatalog.Get((VisualKind)origDef).SteelCost * 0.5f)
            : MathF.Max(4f, BuildingCatalog.Get((VisualKind)origDef).SteelCost * 0.45f);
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

        // Dual Factory Retooling & Player-Controlled Production Queue (plus TrainStation queue).
        StepTrainStationProduction(world, dt);
        ReadOnlySpan<EntityId> dEntities = world.DualFactories.Entities;
        Span<DualFactoryComponent> factories = world.DualFactories.Data;
        float moraleMult = CitizenRoutineSystem.GetMoraleProductionMultiplier(world);
        for (int i = 0; i < dEntities.Length; i++)
        {
            EntityId fid = dEntities[i];
            ref DualFactoryComponent df = ref factories[i];
            ref BuildingComponent fb = ref world.Buildings.GetRef(fid);
            if (fb.DefId == (ushort)VisualKind.BuildingRuined || (fb.Flags & BuildingFlags.StarvedOfFuel) != 0) continue;
            float fInteg = ProductionAndThermalSystem.GetBuildingIntegrityMultiplier(fb.Band);
            if (fInteg <= 0f) continue;

            bool hasEng = !world.ShiftSchedules.Has(fid) || world.ShiftSchedules.GetRef(fid).PresentEngineers >= 1;
            float retoolMult = hasEng ? 1.5f : 0.7f;
            if (df.IsRetooling != 0)
            {
                df.RetoolProgress += 5.0f * retoolMult * moraleMult * dt;
                if (df.RetoolProgress >= 100f)
                {
                    df.IsRetooling = 0;
                    df.RetoolProgress = 0f;
                    df.MilitaryMode = df.MilitaryMode == 0 ? (byte)1 : (byte)0;
                }
                continue;
            }

            if (df.QueueCount > 0 && df.QueuedUnitKind != 0)
            {
                if (BuildingCatalog.GetVehicleProductionSpec(df.QueuedUnitKind, out float steelCost, out bool reqMil, out bool isTrain) && !isTrain)
                {
                    if (reqMil != (df.MilitaryMode != 0))
                    {
                        df.IsRetooling = 1;
                        df.RetoolProgress = 0f;
                        continue;
                    }
                    df.ProductionProgress += (reqMil ? 4.2f : 5.5f) * retoolMult * moraleMult * fInteg * dt;
                    if (df.ProductionProgress >= 100f)
                    {
                        byte builtKind = df.PopFront();
                        df.ProductionProgress = 0f;
                        ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fid);
                        EntityId spawned = SpawnQueuedVehicle(world, (VisualKind)builtKind, tr.CurrX + 2.5f, tr.CurrY + 2.5f, fid);
                        // Steel was already reserved/deducted at enqueue time (compat guard if zeroed externally).
                        _ = steelCost;
                        _ = spawned;
                    }
                    continue;
                }
            }

            // Disable near-free auto-spawn when EnforceDepositPlacement != 0 (Expedition uses explicit paid queues).
            if (world.EnforceDepositPlacement != 0) continue;

            if (df.MilitaryMode != 0)
            {
                int friendlyHalfTracks = CountFriendlyCombatVehicles(world, isTractor: false);
                if (friendlyHalfTracks < 3 && world.Economy.Steel >= 0.4f * dt)
                {
                    df.ProductionProgress += 3.5f * moraleMult * fInteg * dt;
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
                    df.ProductionProgress += 3.5f * moraleMult * fInteg * dt;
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

    private static EntityId SpawnQueuedVehicle(SimulationWorld world, VisualKind kind, float x, float y, EntityId homeGarage)
    {
        EntityId id = kind switch
        {
            VisualKind.VehicleSnowplow => world.SpawnSnowplow(homeGarage, (int)x, (int)y),
            VisualKind.VehicleRubbleTractor => world.SpawnRubbleTractor(x, y),
            VisualKind.VehicleMediumTank => world.SpawnMediumTank(x, y, factionId: 0),
            VisualKind.VehicleArtillery => world.SpawnArtillery(x, y, factionId: 0, fireOnRadarBlip: true),
            _ => world.SpawnHalfTrack(x, y, factionId: 0),
        };
        if (world.Vehicles.Has(id))
        {
            ref VehicleComponent v = ref world.Vehicles.GetRef(id);
            BindAvailableDriver(world, ref v);
        }
        return id;
    }

    private static void BindAvailableDriver(SimulationWorld world, ref VehicleComponent v)
    {
        if (v.DriverEntity.IsValid && world.Entities.IsAlive(v.DriverEntity)) return;
        ReadOnlySpan<EntityId> cEnts = world.Citizens.Entities;
        for (int i = 0; i < cEnts.Length; i++)
        {
            if (world.Citizens.GetRef(cEnts[i]).Class != CitizenClass.Driver) continue;
            if (world.CitizenRoutines.Has(cEnts[i]))
            {
                ref readonly CitizenRoutineComponent drt = ref world.CitizenRoutines.GetRef(cEnts[i]);
                if (drt.WorkplaceEntity.IsValid || drt.Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.Garrisoned || drt.ColdState >= ColdStage.Freezing) continue;
            }
            bool taken = false;
            Span<VehicleComponent> vehs = world.Vehicles.Data;
            for (int vi = 0; vi < vehs.Length; vi++)
            {
                if (vehs[vi].DriverEntity.Raw == cEnts[i].Raw) { taken = true; break; }
            }
            if (!taken)
            {
                v.DriverEntity = cEnts[i];
                return;
            }
        }
    }

    private static void StepTrainStationProduction(SimulationWorld world, float dt)
    {
        if (world.QueuedTrainCount <= 0 || !world.QueuedTrainStationEntity.IsValid) return;
        EntityId sid = world.QueuedTrainStationEntity;
        if (!world.Buildings.Has(sid) || world.Buildings.GetRef(sid).DefId == (ushort)VisualKind.BuildingRuined)
        {
            world.QueuedTrainCount = 0;
            world.QueuedTrainStationEntity = EntityId.None;
            return;
        }
        ref readonly BuildingComponent sb = ref world.Buildings.GetRef(sid);
        if ((sb.Flags & BuildingFlags.StarvedOfFuel) != 0) return;
        float integ = ProductionAndThermalSystem.GetBuildingIntegrityMultiplier(sb.Band);
        if (integ <= 0f) return;
        float staff = PipelineFluidSystem.GetStaffRatio(world, sid);
        if (staff <= 0.01f) return;
        float moraleMult = CitizenRoutineSystem.GetMoraleProductionMultiplier(world);
        world.TrainBuildProgress += 3.0f * staff * integ * moraleMult * dt;
        if (world.TrainBuildProgress >= 100f)
        {
            world.TrainBuildProgress = 0f;
            world.QueuedTrainCount--;
            ref readonly SimTransform2D st = ref world.Transforms.GetRef(sid);
            int sx = (int)MathF.Floor(st.CurrX);
            int sy = (int)MathF.Floor(st.CurrY);
            // Measure actual connected horizontal rail bounds instead of hardcoding [sx-12, sx+12].
            int minRx = sx;
            int maxRx = sx;
            while (minRx > sx - 64 && world.IsOperationalRailAt(minRx - 1, sy)) minRx--;
            while (maxRx < sx + 64 && world.IsOperationalRailAt(maxRx + 1, sy)) maxRx++;
            world.SpawnArmoredTrain(sx, sy, minRx, maxRx, factionId: 0, FluidType.CommonDiesel, isIncendiary: false);
            if (world.QueuedTrainCount == 0) world.QueuedTrainStationEntity = EntityId.None;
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
                    cit.Health = MathF.Max(0f, cit.Health - (6.0f * dt));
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
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEntities[i]);
            bool physicalRepairer = HasFriendlyRepairUnitNear(world, bt.CurrX, bt.CurrY, 6.5f);
            if (!physicalRepairer)
            {
                DispatchIdleRepairerToward(world, bt.CurrX, bt.CurrY);
                if (world.GameMode == GameModeKind.ExpeditionFirstWhiteout) continue; // Strict physical repair in Expedition!
            }
            float repairRate = physicalRepairer ? (hasEngineer ? 4.5f : 2.5f) : (hasEngineer ? 2.5f : 1.0f);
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
                    float rate = tractorNearby ? 32f : (world.GameMode == GameModeKind.ExpeditionFirstWhiteout ? 0f : 18f);
                    if (rate <= 0f && !HasFriendlyRepairUnitNear(world, rtr.CurrX, rtr.CurrY, 6.5f))
                    {
                        DispatchIdleRepairerToward(world, rtr.CurrX, rtr.CurrY);
                        break;
                    }
                    if (rate <= 0f) rate = 14f;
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
                    if (world.GameMode == GameModeKind.ExpeditionFirstWhiteout && !tractorNearby && !HasFriendlyRepairUnitNear(world, rtr.CurrX, rtr.CurrY, 6.5f))
                    {
                        DispatchIdleRepairerToward(world, rtr.CurrX, rtr.CurrY);
                        break;
                    }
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
                        if (world.GameMode == GameModeKind.ExpeditionFirstWhiteout && !tractorNearby && !HasFriendlyRepairUnitNear(world, rtr.CurrX, rtr.CurrY, 6.5f))
                        {
                            DispatchIdleRepairerToward(world, rtr.CurrX, rtr.CurrY);
                            break;
                        }
                        float clearRate = tractorNearby ? 22f : 6f;
                        rub.ClearProgress = MathF.Min(100f, rub.ClearProgress + (clearRate * dt));
                    }
                    else
                    {
                        if (world.GameMode == GameModeKind.ExpeditionFirstWhiteout && !tractorNearby && !HasFriendlyRepairUnitNear(world, rtr.CurrX, rtr.CurrY, 6.5f))
                        {
                            DispatchIdleRepairerToward(world, rtr.CurrX, rtr.CurrY);
                            break;
                        }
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
            if (world.CitizenRoutines.Has(id) && world.CitizenRoutines.GetRef(id).Phase == RoutinePhase.Garrisoned) continue;
            if (world.Buildings.Has(id) && (world.Buildings.GetRef(id).DefId == (ushort)VisualKind.BuildingRuined || world.Buildings.GetRef(id).CurrentHp <= 0f)) continue;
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
                    // Universal Cold Crank + Fuel Burn + IdleWarm/Shutdown + PurgeGrace on ALL combat/support vehicles!
                    bool vehGelified = false;
                    if (world.Vehicles.Has(id))
                    {
                        ref VehicleComponent v = ref world.Vehicles.GetRef(id);
                        v.PurgeGraceSeconds = MathF.Max(0f, v.PurgeGraceSeconds - dt);
                        if ((world.Clock.Tick % 5) == 0)
                        {
                            TryRefuelCombatVehicleNearby(world, u.FactionId, tr.CurrX, tr.CurrY, ref v, dt * 5f);
                        }
                        if (world.IsM2Enabled && u.FactionId == 0 && v.PurgeGraceSeconds <= 0f)
                        {
                            ThermalTier cTier = ClimateState.ClassifyTemp(world.AmbientTempC);
                            if (v.FuelType == FluidType.AdditiveDiesel || world.AmbientTempC >= -20f)
                            {
                                if (v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)
                                {
                                    v.ThawProgress += 12f * dt;
                                    if (v.ThawProgress >= 100f)
                                    {
                                        v.EngineState = ColdCrankState.Running;
                                        v.ThawProgress = 0f;
                                        v.IdleSeconds = 0f;
                                    }
                                }
                            }
                            else if ((v.IdleWarmToggle == 0 && cTier >= ThermalTier.IntenseCold) ||
                                     (v.IdleWarmToggle != 0 && cTier >= ThermalTier.SevereBlizzard))
                            {
                                v.IdleSeconds += dt;
                                if (v.IdleSeconds >= 8f)
                                {
                                    v.EngineState = cTier >= ThermalTier.SevereBlizzard ? ColdCrankState.Gelified : ColdCrankState.ColdCrankStalled;
                                    v.Active = 0;
                                    v.ThawProgress = 0f;
                                }
                            }
                            else
                            {
                                v.IdleSeconds = MathF.Max(0f, v.IdleSeconds - dt);
                            }
                            if (v.IdleWarmToggle != 0 && world.AmbientTempC < -20f && v.FuelType == FluidType.CommonDiesel && v.HasTarget == 0 && u.HasMoveOrder == 0 && v.EngineState == ColdCrankState.Running)
                            {
                                v.Fuel = MathF.Max(0f, v.Fuel - (0.04f * dt));
                            }
                        }
                        bool hasCrew = world.EnforceDepositPlacement == 0 || (v.DriverEntity.IsValid && world.Entities.IsAlive(v.DriverEntity));
                        if (!hasCrew) BindAvailableDriver(world, ref v);
                        hasCrew = world.EnforceDepositPlacement == 0 || (v.DriverEntity.IsValid && world.Entities.IsAlive(v.DriverEntity));
                        vehGelified = !hasCrew || v.EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified || v.Fuel <= 0.05f;
                    }

                    // Physical Cargo/Tanker Half-Track haul loop (VehicleRole 1 or 2) when idle without manual move order.
                    if (u.FactionId == 0 && world.EnforceDepositPlacement != 0 && world.Vehicles.Has(id) && u.HasMoveOrder == 0 && !vehGelified)
                    {
                        ref VehicleComponent cv = ref world.Vehicles.GetRef(id);
                        if (cv.VehicleRole is 1 or 2)
                        {
                            StepCargoHaulVehicle(world, ref tr, ref cv, dt);
                        }
                    }

                    // Rubble Tractor automatically clears active ruins when no manual order overrides.
                    if (u.FactionId == 0 && u.IsMilitarySelectable == 0 && world.Vehicles.Has(id) && u.HasMoveOrder == 0)
                    {
                        if (!vehGelified)
                        {
                            EntityId ruin = FindNearestRuin(world, tr.CurrX, tr.CurrY);
                            if (ruin.IsValid)
                            {
                                ref readonly SimTransform2D rt = ref world.Transforms.GetRef(ruin);
                                MoveTowardNav(world, id, ref tr, rt.CurrX, rt.CurrY, 4.5f, dt, isVehicle: true, avoidRubble: false);
                                world.Vehicles.GetRef(id).Fuel = MathF.Max(0f, world.Vehicles.GetRef(id).Fuel - (0.08f * dt));
                            }
                        }
                        continue;
                    }

                    // Move order for RTS units (if mobile and not gelified); Retreat stance pulls back toward Core/home!
                    if (u.Stance == UnitStance.Retreat && u.HasMoveOrder == 0 && !vehGelified)
                    {
                        u.MoveOrderX = 0f;
                        u.MoveOrderY = 0f;
                        u.HasMoveOrder = 1;
                    }
                    if (u.HasMoveOrder != 0 && !vehGelified && u.Stance != UnitStance.HoldPosition)
                    {
                        float dist = MathF.Sqrt(((u.MoveOrderX - tr.CurrX) * (u.MoveOrderX - tr.CurrX)) + ((u.MoveOrderY - tr.CurrY) * (u.MoveOrderY - tr.CurrY)));
                        if (dist > 0.6f)
                        {
                            bool isVeh = world.Vehicles.Has(id);
                            bool isTractor = isVeh && u.FactionId == 0 && u.IsMilitarySelectable == 0;
                            float spd = isVeh ? 5.2f : 3.2f;
                            MoveTowardNav(world, id, ref tr, u.MoveOrderX, u.MoveOrderY, spd, dt, isVehicle: isVeh, avoidRubble: isVeh && !isTractor);
                            if (isVeh)
                            {
                                ref VehicleComponent mv = ref world.Vehicles.GetRef(id);
                                mv.Fuel = MathF.Max(0f, mv.Fuel - (0.08f * dt));
                            }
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
                // Bunkers require real Soldier/Militia garrison (or nearby friendly infantry) in all modes.
                if (u.FactionId == 0 && world.Buildings.GetRef(id).DefId == (ushort)VisualKind.BuildingBunker)
                {
                    bool garrisoned = u.GarrisonCount > 0 || HasFriendlyInfantryNear(world, tr.CurrX, tr.CurrY, 6.0f);
                    if (!garrisoned)
                    {
                        continue;
                    }
                }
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
                float armorMult = GetArmorDamageMult(u.AttackDamage, tu.Armor);
                float dmg = u.AttackDamage * armorMult * (tu.InCover != 0 ? 0.45f : 1.0f);
                tu.CurrentHp = MathF.Max(0f, tu.CurrentHp - dmg);
                if (tu.CurrentHp <= 0f && world.Buildings.Has(target))
                {
                    world.QueueCollapseBuilding(target);
                }
                else if (tu.CurrentHp <= 0f && !world.Buildings.Has(target))
                {
                    if (tu.FactionId != 0)
                    {
                        world.Milestones.TotalRaidersDestroyed++;
                    }
                    else if (world.Citizens.Has(target))
                    {
                        // Real Hospital-bed evac ONLY (zero in-place revive without a bed!).
                        EntityId evacHosp = FindOperationalHospitalBed(world);
                        if (evacHosp.IsValid && world.SimRng.NextFloat01() < 0.65f)
                        {
                            world.Citizens.GetRef(target).Health = 45f;
                            tu.CurrentHp = tu.MaxHp * 0.35f;
                            if (world.CitizenRoutines.Has(target))
                            {
                                ref CitizenRoutineComponent crt = ref world.CitizenRoutines.GetRef(target);
                                if (crt.Phase == RoutinePhase.Training && crt.WorkplaceEntity.IsValid && world.TrainingCenters.Has(crt.WorkplaceEntity))
                                {
                                    ref TrainingCenterComponent tc = ref world.TrainingCenters.GetRef(crt.WorkplaceEntity);
                                    if (tc.TraineeEntity == target) { tc.TraineeEntity = EntityId.None; tc.Progress = 0f; }
                                }
                                crt.Phase = RoutinePhase.Hospitalized;
                                crt.HospitalEntity = evacHosp;
                                world.Hospitals.GetRef(evacHosp).OccupiedBeds++;
                            }
                            continue;
                        }
                        world.TotalCitizensDied++;
                        world.Economy.PushAlert(AlertSeverity.Critical, AlertKind.CitizenCasualty, target.Raw, world.TotalCitizensDied);
                    }
                    world.QueueDestroyEntity(target);
                }
            }
            else if (world.Buildings.Has(target))
            {
                ApplyBuildingDamage(world, target, u.AttackDamage);
            }
        }
        world.FlushPendingCollapses();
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
            if (!VisibilityAndRadarSystem.IsTargetVisibleToFaction(world, myFaction, x, y, (int)MathF.Floor(ct.CurrX), (int)MathF.Floor(ct.CurrY)))
            {
                continue;
            }
            if (!HasDirectFireLos(world, x, y, ct.CurrX, ct.CurrY))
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
                if (!VisibilityAndRadarSystem.IsTargetVisibleToFaction(world, myFaction, x, y, (int)MathF.Floor(bt.CurrX), (int)MathF.Floor(bt.CurrY)))
                {
                    continue;
                }
                if (!HasDirectFireLos(world, x, y, bt.CurrX, bt.CurrY))
                {
                    continue;
                }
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

    public static float GetArmorDamageMult(float baseDamage, ArmorClass armor)
    {
        bool heavy = baseDamage >= 15f;
        return armor switch
        {
            ArmorClass.Armored => heavy ? 1.0f : 0.45f,
            ArmorClass.Fortified => heavy ? 0.85f : 0.35f,
            _ => heavy ? 1.15f : 1.0f,
        };
    }

    private static bool HasDirectFireLos(SimulationWorld world, float x0, float y0, float x1, float y1)
    {
        float dx = x1 - x0;
        float dy = y1 - y0;
        if ((dx * dx) + (dy * dy) <= 16f) return true;
        for (int s = 1; s <= 3; s++)
        {
            float t = s * 0.25f;
            float sx = x0 + dx * t;
            float sy = y0 + dy * t;
            if (SpatialCollisionSystem.IsPointBlockedByBuilding(world, sx, sy, 0.05f))
            {
                return false;
            }
        }
        return true;
    }

    private static void DispatchIdleRepairerToward(SimulationWorld world, float tx, float ty)
    {
        ReadOnlySpan<EntityId> cEnts = world.Citizens.Entities;
        for (int i = 0; i < cEnts.Length; i++)
        {
            EntityId cid = cEnts[i];
            if (!world.CitizenRoutines.Has(cid)) continue;
            ref readonly CitizenComponent c = ref world.Citizens.GetRef(cid);
            if (c.Class is not (CitizenClass.Engineer or CitizenClass.Worker)) continue;
            ref CitizenRoutineComponent rt = ref world.CitizenRoutines.GetRef(cid);
            if (rt.WorkplaceEntity.IsValid || rt.Phase is RoutinePhase.Hospitalized or RoutinePhase.Training or RoutinePhase.Garrisoned) continue;
            ref SimTransform2D tr = ref world.Transforms.GetRef(cid);
            float dx = tx - tr.CurrX;
            float dy = ty - tr.CurrY;
            float dist = MathF.Sqrt((dx * dx) + (dy * dy));
            if (dist > 3.5f && dist <= 40f)
            {
                float step = MathF.Min(dist, 3.2f * SimConstants.FixedDeltaSeconds);
                world.Navigation.GetCitizenMoveDirection(world, tr.CurrX, tr.CurrY, tx, ty, out float ndx, out float ndy);
                tr.CurrX += ndx * step;
                tr.CurrY += ndy * step;
                return;
            }
        }
    }

    internal static EntityId FindOperationalHospitalBed(SimulationWorld world)
    {
        ReadOnlySpan<EntityId> hEnts = world.Hospitals.Entities;
        Span<HospitalComponent> hosps = world.Hospitals.Data;
        for (int i = 0; i < hEnts.Length; i++)
        {
            if (hosps[i].IsHeated != 0 && hosps[i].OccupiedBeds < hosps[i].BedCapacity)
                return hEnts[i];
        }
        return EntityId.None;
    }

    private static void StepCargoHaulVehicle(SimulationWorld world, ref SimTransform2D tr, ref VehicleComponent v, float dt)
    {
        const float maxCargo = 24f;
        const float interactSq = 6.5f * 6.5f;
        bool hasCargo = v.CarriedCrude >= 0.5f || v.CarriedChemicals >= 0.5f;
        EntityId target = EntityId.None;
        float bestSq = float.MaxValue;
        ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
        Span<BuildingComponent> bData = world.Buildings.Data;
        for (int i = 0; i < bEnts.Length; i++)
        {
            if (bData[i].FactionId != 0 || bData[i].DefId == (ushort)VisualKind.BuildingRuined) continue;
            VisualKind k = (VisualKind)bData[i].DefId;
            if (!hasCargo)
            {
                if (k is not (VisualKind.BuildingOilWell or VisualKind.BuildingChemicalPlant) || bData[i].OutputBuffer < 2f) continue;
            }
            else if (v.CarriedCrude >= 0.5f)
            {
                if (k is not (VisualKind.BuildingRefinery or VisualKind.BuildingAdditiveRefinery)) continue;
            }
            else
            {
                if (k is not (VisualKind.BuildingAdditiveRefinery or VisualKind.BuildingAmmoFactory)) continue;
            }
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEnts[i]);
            float dSq = ((bt.CurrX - tr.CurrX) * (bt.CurrX - tr.CurrX)) + ((bt.CurrY - tr.CurrY) * (bt.CurrY - tr.CurrY));
            if (dSq < bestSq) { bestSq = dSq; target = bEnts[i]; }
        }
        if (!target.IsValid) return;
        ref readonly SimTransform2D tt = ref world.Transforms.GetRef(target);
        if (bestSq > interactSq)
        {
            float dist = MathF.Sqrt(bestSq);
            float step = MathF.Min(dist, 5.2f * dt);
            world.Navigation.GetVehicleMoveDirection(world, tr.CurrX, tr.CurrY, tt.CurrX, tt.CurrY, avoidRubble: true, out float ndx, out float ndy);
            tr.CurrX += ndx * step;
            tr.CurrY += ndy * step;
            tr.RotationStep45 = SimMath.QuantizeDirection8(ndx, ndy);
            v.Fuel = MathF.Max(0f, v.Fuel - (0.06f * dt));
            return;
        }
        ref BuildingComponent tb = ref world.Buildings.GetRef(target);
        if (!hasCargo)
        {
            if (tb.DefId == (ushort)VisualKind.BuildingOilWell)
            {
                float take = MathF.Min(maxCargo - v.CarriedCrude, tb.OutputBuffer);
                v.CarriedCrude += take; tb.OutputBuffer -= take;
            }
            else
            {
                float take = MathF.Min(maxCargo - v.CarriedChemicals, tb.OutputBuffer);
                v.CarriedChemicals += take; tb.OutputBuffer -= take;
            }
        }
        else if (v.CarriedCrude >= 0.5f)
        {
            float room = MathF.Max(0f, 800f - world.Economy.CrudeOil);
            float drop = MathF.Min(room, v.CarriedCrude);
            world.Economy.CrudeOil += drop; v.CarriedCrude -= drop;
        }
        else
        {
            float room = MathF.Max(0f, 400f - world.Economy.Chemicals);
            float drop = MathF.Min(room, v.CarriedChemicals);
            world.Economy.Chemicals += drop; v.CarriedChemicals -= drop;
        }
    }

    private static bool HasFriendlyRepairUnitNear(SimulationWorld world, float x, float y, float r)
    {
        float rSq = r * r;
        ReadOnlySpan<EntityId> cEnts = world.Citizens.Entities;
        for (int i = 0; i < cEnts.Length; i++)
        {
            ref readonly CitizenComponent c = ref world.Citizens.GetRef(cEnts[i]);
            if (c.Class is not (CitizenClass.Engineer or CitizenClass.Worker)) continue;
            if (world.CitizenRoutines.Has(cEnts[i]) && world.CitizenRoutines.GetRef(cEnts[i]).Phase == RoutinePhase.Garrisoned) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(cEnts[i]);
            if (((tr.CurrX - x) * (tr.CurrX - x)) + ((tr.CurrY - y) * (tr.CurrY - y)) <= rSq) return true;
        }
        return IsTractorNear(world, x, y, r);
    }

    private static bool HasFriendlyInfantryNear(SimulationWorld world, float x, float y, float r)
    {
        float rSq = r * r;
        ReadOnlySpan<EntityId> cEnts = world.Citizens.Entities;
        for (int i = 0; i < cEnts.Length; i++)
        {
            ref readonly CitizenComponent c = ref world.Citizens.GetRef(cEnts[i]);
            if (c.Class != CitizenClass.Soldier && c.IsMilitia == 0) continue;
            if (world.CitizenRoutines.Has(cEnts[i]) && world.CitizenRoutines.GetRef(cEnts[i]).Phase == RoutinePhase.Garrisoned) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(cEnts[i]);
            if (((tr.CurrX - x) * (tr.CurrX - x)) + ((tr.CurrY - y) * (tr.CurrY - y)) <= rSq) return true;
        }
        return false;
    }

    private static void TryRefuelCombatVehicleNearby(SimulationWorld world, byte factionId, float vx, float vy, ref VehicleComponent v, float dt)
    {
        if (v.Fuel >= v.MaxFuel - 0.01f) return;
        const float maxSq = 5.5f * 5.5f;
        ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
        for (int i = 0; i < bEnts.Length && v.Fuel < v.MaxFuel - 0.01f; i++)
        {
            ref readonly BuildingComponent b = ref world.Buildings.GetRef(bEnts[i]);
            if (b.FactionId != factionId || b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (!world.DieselReservoirs.Has(bEnts[i])) continue;
            ref readonly SimTransform2D bt = ref world.Transforms.GetRef(bEnts[i]);
            float dx = bt.CurrX - vx;
            float dy = bt.CurrY - vy;
            if ((dx * dx) + (dy * dy) > maxSq) continue;
            ref DieselReservoir res = ref world.DieselReservoirs.GetRef(bEnts[i]);
            if (res.CurrentVolume <= 0.1f) continue;
            float take = MathF.Min(v.MaxFuel - v.Fuel, MathF.Min(res.CurrentVolume, 8f * dt));
            v.Fuel += take;
            res.CurrentVolume -= take;
            v.FuelType = res.Fluid;
        }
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
        int prevRaiders = world.Economy.ActiveRaidersCount;
        int raiders = 0;
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            byte faction = units[i].FactionId;
            if (faction == 0 || units[i].CurrentHp <= 0f) continue;
            EntityId uid = uEntities[i];
            if (world.Buildings.Has(uid) || world.ArmoredTrains.Has(uid)) continue;
            if (world.IsM5Enabled && !M5WarfareAndDiplomacySystem.AreFactionsHostile(world, faction, 0)) continue;
            if (faction == 1)
            {
                raiders++;
            }
            else if (world.Transforms.Has(uid))
            {
                ref readonly SimTransform2D ut = ref world.Transforms.GetRef(uid);
                if (RivalNomadAISystem.IsAnyPlayerBuildingWithin(world, ut.CurrX, ut.CurrY, 28f))
                {
                    raiders++;
                }
            }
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

        bool firstRepelledNow = raiders == 0 && world.Milestones.FirstRaidSpawned != 0 && world.Milestones.RepelledFirstNomadRaid == 0;
        if (firstRepelledNow)
        {
            world.Milestones.RepelledFirstNomadRaid = 1;
        }
        if ((prevRaiders > 0 && raiders == 0) || firstRepelledNow)
        {
            bool anyClr = false;
            for (int d = 0; d < world.DistrictPolicies.Length; d++)
            {
                if (world.DistrictPolicies[d].SecurityState == DistrictSecurityState.LocalAlarm)
                {
                    world.DistrictPolicies[d].SecurityState = DistrictSecurityState.Normal;
                }
            }
            ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
            for (int i = 0; i < bEntities.Length; i++)
            {
                ref BuildingComponent bc = ref world.Buildings.GetRef(bEntities[i]);
                if ((bc.Flags & BuildingFlags.UnderLocalAlarm) != 0)
                {
                    bc.Flags &= ~BuildingFlags.UnderLocalAlarm;
                    anyClr = true;
                }
            }
            if (anyClr) world.MarkBuildingRenderDirty();
            world.Economy.LocalAlarmActiveCount = 0;
        }
    }
}
