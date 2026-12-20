using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.Snapshots;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Core;

/// <summary>
/// Deterministic 10 Hz headless simulation world (zero Godot dependency, 100% AOT-safe for csharpc).
/// </summary>
public sealed class SimulationWorld
{
    public readonly SimClock Clock = new();
    public readonly CommandQueue Commands = new();
    public readonly EntityRegistry Entities = new();

    public readonly ComponentPool<SimTransform2D> Transforms = new(2048, 1280);
    public readonly ComponentPool<BuildingComponent> Buildings = new(512, 128);
    public readonly ComponentPool<HeatEmitterComponent> HeatEmitters = new(512, 128);
    public readonly ComponentPool<CitizenComponent> Citizens = new(2048, 1024);

    public readonly ChunkManager Chunks;
    public readonly SimSnapshot Snapshot = new(1280);

    private FixedRng _simRng;
    public float AmbientTempC { get; private set; } = -15f;

    public SimulationWorld(ulong seed)
    {
        Chunks = new ChunkManager(seed);
        _simRng = new FixedRng(FixedRng.SplitMix64(seed ^ 0xA5A55A5A3C3CC3C3UL));
    }

    public void EnqueueCommand(in SimCommand command)
    {
        Commands.Enqueue(command);
    }

    public void StepRealTime(double realDeltaSeconds)
    {
        // Always apply planning/configuration commands immediately (works in Tactical Pause 0x).
        ProcessPendingCommands();
        if (Chunks.HasAnyDirtyThermal())
        {
            UpdateThermalGrids();
        }

        int ticks = Clock.ConsumeFixedTicks(realDeltaSeconds);
        for (int i = 0; i < ticks; i++)
        {
            StepFixedTick();
        }

        ExportSnapshot();
    }

    public void StepFixedTicks(int count)
    {
        for (int i = 0; i < count; i++)
        {
            StepFixedTick();
        }
    }

    public void StepFixedTick()
    {
        ProcessPendingCommands();
        Clock.AdvanceOneTick();
        UpdateClimateAndSnow();
        UpdateThermalGrids();
        UpdateCitizens();
        ExportSnapshot();
    }

    private void ProcessPendingCommands()
    {
        ReadOnlySpan<SimCommand> cmds = Commands.AsSpan();
        for (int i = 0; i < cmds.Length; i++)
        {
            ref readonly SimCommand cmd = ref cmds[i];
            switch (cmd.Kind)
            {
                case SimCommandKind.SetSpeed:
                    Clock.Speed = cmd.Flag0 switch
                    {
                        0 => SimSpeed.Paused,
                        1 => SimSpeed.Normal1x,
                        2 => SimSpeed.Fast2x,
                        4 => SimSpeed.Ultra4x,
                        _ => Clock.Speed,
                    };
                    break;

                case SimCommandKind.PlaceBuilding:
                {
                    ushort defId = (ushort)cmd.Float0;
                    int districtId = cmd.Arg2 & 0xFFFF;
                    byte factionId = (byte)((cmd.Arg2 >> 16) & 0xFF);
                    SpawnBuilding(cmd.Arg0, cmd.Arg1, defId, districtId, cmd.Flag0, factionId);
                    break;
                }

                case SimCommandKind.SpawnCitizen:
                {
                    float x = BitConverter.Int32BitsToSingle(cmd.Arg0);
                    float y = BitConverter.Int32BitsToSingle(cmd.Arg1);
                    CitizenClass cls = (CitizenClass)(cmd.Flag0 & 0x03);
                    bool isMilitia = (cmd.Flag0 & 0x80) != 0;
                    SpawnCitizen(x, y, cls, isMilitia);
                    break;
                }

                case SimCommandKind.SetAmbientTemp:
                    if (MathF.Abs(AmbientTempC - cmd.Float0) > 0.0001f)
                    {
                        AmbientTempC = cmd.Float0;
                        Chunks.MarkAllThermalDirty();
                    }
                    break;

                case SimCommandKind.SetDistrictAlarm:
                {
                    int districtId = cmd.Arg0;
                    bool enabled = cmd.Flag0 != 0;
                    Span<BuildingComponent> buildings = Buildings.Data;
                    for (int b = 0; b < buildings.Length; b++)
                    {
                        if (buildings[b].DistrictId == districtId)
                        {
                            if (enabled)
                            {
                                buildings[b].Flags |= BuildingFlags.UnderLocalAlarm;
                            }
                            else
                            {
                                buildings[b].Flags &= ~BuildingFlags.UnderLocalAlarm;
                            }
                        }
                    }
                    break;
                }

                case SimCommandKind.SetValvePriority:
                case SimCommandKind.SetRuinDestiny:
                    // Reserved for M1/M2 pipeline valve solver and ruin destiny systems.
                    break;
            }
        }

        Commands.Clear();
    }

    public void SetDistrictAdditiveDiesel(int districtId, bool additive)
    {
        Span<BuildingComponent> buildings = Buildings.Data;
        for (int b = 0; b < buildings.Length; b++)
        {
            if (districtId < 0 || buildings[b].DistrictId == districtId)
            {
                if (additive)
                {
                    buildings[b].Flags |= BuildingFlags.UsesAdditiveDiesel;
                }
                else
                {
                    buildings[b].Flags &= ~BuildingFlags.UsesAdditiveDiesel;
                }
            }
        }

        ExportSnapshot();
    }

    public EntityId SpawnBuilding(int tileX, int tileY, ushort defId, int districtId = 0, byte rotationStep45 = 0, byte factionId = 0)
    {
        EntityId id = Entities.Create();

        SimTransform2D transform = new()
        {
            PrevX = tileX,
            PrevY = tileY,
            CurrX = tileX,
            CurrY = tileY,
            RotationStep45 = rotationStep45,
        };
        Transforms.Add(id, transform);

        BuildingComponent building = new()
        {
            DefId = defId,
            DistrictId = districtId,
            FactionId = factionId,
            Flags = BuildingFlags.Operational,
            CurrentHp = 100f,
            MaxHp = 100f,
            Band = IntegrityBand.Intact,
        };
        Buildings.Add(id, building);

        (ChunkCoord chunkCoord, _, _) = ChunkManager.WorldToChunk(tileX, tileY);
        Chunks.GetOrCreateChunk(chunkCoord);

        if (defId == (ushort)VisualKind.BuildingBoiler)
        {
            HeatEmitterComponent emitter = new()
            {
                HeatOutput = 45f,
                RadiusTiles = 10,
                Active = 1,
            };
            HeatEmitters.Add(id, emitter);
            Chunks.MarkThermalDirtyInRadius(tileX, tileY, emitter.RadiusTiles);
        }

        return id;
    }

    public EntityId SpawnCitizen(float x, float y, CitizenClass citizenClass, bool isMilitia = false)
    {
        EntityId id = Entities.Create();

        SimTransform2D transform = new()
        {
            PrevX = x,
            PrevY = y,
            CurrX = x,
            CurrY = y,
            RotationStep45 = 0,
        };
        Transforms.Add(id, transform);

        float vx = (_simRng.NextFloat01() * 2f - 1f) * 3.5f;
        float vy = (_simRng.NextFloat01() * 2f - 1f) * 3.5f;
        if (MathF.Abs(vx) < 0.4f)
        {
            vx = vx >= 0f ? 0.8f : -0.8f;
        }
        if (MathF.Abs(vy) < 0.4f)
        {
            vy = vy >= 0f ? 0.8f : -0.8f;
        }

        CitizenComponent citizen = new()
        {
            Class = citizenClass,
            IsMilitia = isMilitia ? (byte)1 : (byte)0,
            BodyTemp = 37f,
            Hunger = 0f,
            Health = 100f,
            Morale = 80f,
            VelX = vx,
            VelY = vy,
        };
        Citizens.Add(id, citizen);

        (ChunkCoord chunkCoord, _, _) = ChunkManager.WorldToChunk((int)MathF.Floor(x), (int)MathF.Floor(y));
        Chunks.GetOrCreateChunk(chunkCoord);
        return id;
    }

    private void UpdateClimateAndSnow()
    {
        if (AmbientTempC > -10f || (Clock.Tick % 10) != 0)
        {
            return;
        }

        byte increment = AmbientTempC <= -40f ? (byte)2 : (byte)1;
        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            if (chunk.IsDormant)
            {
                continue;
            }

            SurfaceCell[] surface = chunk.Surface;
            for (int i = 0; i < surface.Length; i++)
            {
                int next = surface[i].SnowDepth + increment;
                surface[i].SnowDepth = next > 255 ? (byte)255 : (byte)next;
            }
            chunk.DirtySurface = true;
        }
    }

    private void UpdateThermalGrids()
    {
        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        ReadOnlySpan<EntityId> emitterEntities = HeatEmitters.Entities;
        Span<HeatEmitterComponent> emitters = HeatEmitters.Data;

        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            if (!chunk.DirtyThermal)
            {
                continue;
            }

            float[] thermal = chunk.Thermal;
            float ambient = AmbientTempC;
            for (int i = 0; i < thermal.Length; i++)
            {
                thermal[i] = ambient;
            }

            int originX = chunk.OriginTileX;
            int originY = chunk.OriginTileY;
            int maxTileX = originX + SimConstants.ChunkSize - 1;
            int maxTileY = originY + SimConstants.ChunkSize - 1;

            for (int e = 0; e < emitterEntities.Length; e++)
            {
                ref readonly HeatEmitterComponent emitter = ref emitters[e];
                if (emitter.Active == 0 || emitter.RadiusTiles <= 0)
                {
                    continue;
                }

                ref readonly SimTransform2D tr = ref Transforms.GetRef(emitterEntities[e]);
                int ex = (int)tr.CurrX;
                int ey = (int)tr.CurrY;
                int r = emitter.RadiusTiles;

                int minX = Math.Max(originX, ex - r);
                int maxX = Math.Min(maxTileX, ex + r);
                int minY = Math.Max(originY, ey - r);
                int maxY = Math.Min(maxTileY, ey + r);

                if (minX > maxX || minY > maxY)
                {
                    continue;
                }

                int rSq = r * r;
                float invRSq = 1f / rSq;
                for (int ty = minY; ty <= maxY; ty++)
                {
                    int dy = ty - ey;
                    int dySq = dy * dy;
                    int rowOffset = (ty - originY) * SimConstants.ChunkSize;
                    for (int tx = minX; tx <= maxX; tx++)
                    {
                        int dx = tx - ex;
                        int distSq = (dx * dx) + dySq;
                        if (distSq >= rSq)
                        {
                            continue;
                        }

                        float factor = 1f - (distSq * invRSq);
                        thermal[rowOffset + (tx - originX)] += emitter.HeatOutput * factor;
                    }
                }
            }

            chunk.DirtyThermal = false;
        }
    }

    private void UpdateCitizens()
    {
        ReadOnlySpan<EntityId> entities = Citizens.Entities;
        Span<CitizenComponent> citizens = Citizens.Data;
        const float dt = SimConstants.FixedDeltaSeconds;

        for (int i = 0; i < entities.Length; i++)
        {
            EntityId id = entities[i];
            ref SimTransform2D tr = ref Transforms.GetRef(id);
            ref CitizenComponent citizen = ref citizens[i];

            tr.PrevX = tr.CurrX;
            tr.PrevY = tr.CurrY;

            float nx = tr.CurrX + (citizen.VelX * dt);
            float ny = tr.CurrY + (citizen.VelY * dt);

            if (nx < SimConstants.TestWorldMin)
            {
                nx = SimConstants.TestWorldMin;
                citizen.VelX = MathF.Abs(citizen.VelX);
            }
            else if (nx > SimConstants.TestWorldMax)
            {
                nx = SimConstants.TestWorldMax;
                citizen.VelX = -MathF.Abs(citizen.VelX);
            }

            if (ny < SimConstants.TestWorldMin)
            {
                ny = SimConstants.TestWorldMin;
                citizen.VelY = MathF.Abs(citizen.VelY);
            }
            else if (ny > SimConstants.TestWorldMax)
            {
                ny = SimConstants.TestWorldMax;
                citizen.VelY = -MathF.Abs(citizen.VelY);
            }

            tr.CurrX = nx;
            tr.CurrY = ny;

            int tileX = (int)MathF.Floor(nx);
            int tileY = (int)MathF.Floor(ny);
            float localTemp = Chunks.GetTemperatureAt(tileX, tileY, AmbientTempC);

            if (localTemp < 0f)
            {
                float chillRate = (-localTemp) * 0.0005f;
                citizen.BodyTemp = MathF.Max(28f, citizen.BodyTemp - chillRate);
            }
            else
            {
                citizen.BodyTemp = MathF.Min(37f, citizen.BodyTemp + 0.02f);
            }

            citizen.Hunger = MathF.Min(100f, citizen.Hunger + 0.01f);
            if (citizen.BodyTemp < 33f || citizen.Hunger > 70f)
            {
                citizen.Morale = MathF.Max(0f, citizen.Morale - 0.03f);
            }
            else
            {
                citizen.Morale = MathF.Min(100f, citizen.Morale + 0.005f);
            }
        }
    }

    public void ExportSnapshot()
    {
        ReadOnlySpan<EntityId> bEntities = Buildings.Entities;
        Span<BuildingComponent> buildings = Buildings.Data;
        ReadOnlySpan<EntityId> cEntities = Citizens.Entities;
        Span<CitizenComponent> citizens = Citizens.Data;

        Snapshot.Tick = Clock.Tick;
        Snapshot.Speed = Clock.Speed;
        Snapshot.Shift = Clock.CurrentShift;
        Snapshot.DayNumber = Clock.DayNumber;
        Snapshot.AmbientTempC = AmbientTempC;
        Snapshot.AliveEntities = Entities.AliveCount;
        Snapshot.ActiveChunkCount = Chunks.ChunkCount;
        Snapshot.BeginWrite(bEntities.Length + cEntities.Length);

        for (int i = 0; i < bEntities.Length; i++)
        {
            EntityId id = bEntities[i];
            ref readonly SimTransform2D tr = ref Transforms.GetRef(id);
            ref readonly BuildingComponent b = ref buildings[i];
            byte colorCode = (b.Flags & BuildingFlags.UnderLocalAlarm) != 0
                ? (byte)3
                : b.DefId == (ushort)VisualKind.BuildingBoiler ? (byte)1 : (byte)0;

            Snapshot.Write(new RenderInstance
            {
                EntityRawId = id.Raw,
                PrevX = tr.PrevX,
                PrevY = tr.PrevY,
                CurrX = tr.CurrX,
                CurrY = tr.CurrY,
                RotationStep45 = tr.RotationStep45,
                VisualKind = (byte)b.DefId,
                StateColorCode = colorCode,
                FactionId = b.FactionId,
            });
        }

        for (int i = 0; i < cEntities.Length; i++)
        {
            EntityId id = cEntities[i];
            ref readonly SimTransform2D tr = ref Transforms.GetRef(id);
            ref readonly CitizenComponent c = ref citizens[i];
            byte colorCode = c.BodyTemp < 33f
                ? (byte)3
                : c.Class == CitizenClass.Engineer ? (byte)2
                : c.IsMilitia != 0 ? (byte)3 : (byte)1;

            Snapshot.Write(new RenderInstance
            {
                EntityRawId = id.Raw,
                PrevX = tr.PrevX,
                PrevY = tr.PrevY,
                CurrX = tr.CurrX,
                CurrY = tr.CurrY,
                RotationStep45 = tr.RotationStep45,
                VisualKind = (byte)((int)VisualKind.CitizenWorker + (int)c.Class),
                StateColorCode = colorCode,
                FactionId = 0,
            });
        }
    }

    public ulong ComputeStateHash()
    {
        StateHasher h = StateHasher.Create();
        h.MixInt64(Clock.Tick);
        h.MixByte((byte)Clock.Speed);
        h.MixByte((byte)Clock.CurrentShift);
        h.MixFloat(AmbientTempC);
        h.MixInt32(Entities.AliveCount);

        IReadOnlyList<WorldChunk> chunks = Chunks.OrderedChunks;
        h.MixInt32(chunks.Count);
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk chunk = chunks[c];
            h.MixInt32(chunk.Coord.X);
            h.MixInt32(chunk.Coord.Y);
            h.MixByte((byte)chunk.Zone);
            h.MixUInt16(chunk.OilDepositRichness);
            h.MixUInt16(chunk.OreDepositRichness);
            h.MixUInt16(chunk.ChemicalDepositRichness);

            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                SurfaceCell s = chunk.Surface[i];
                h.MixByte(s.SnowDepth);
                h.MixByte(s.RubbleLevel);
                h.MixByte(s.SpilledDiesel);
                h.MixByte(s.FireIntensity);
                h.MixByte(s.RoadTier);

                h.MixFloat(chunk.Thermal[i]);

                VisibilityCell v = chunk.Visibility[i];
                h.MixByte(v.OpticalMask);
                h.MixByte(v.RadarMask);
                h.MixByte(v.SmokeDensity);
            }
        }

        h.MixInt32(Transforms.Count);
        for (int i = 0; i < Transforms.Count; i++)
        {
            h.MixUInt32(Transforms.Entities[i].Raw);
            ref readonly SimTransform2D tr = ref Transforms.Data[i];
            h.MixFloat(tr.PrevX);
            h.MixFloat(tr.PrevY);
            h.MixFloat(tr.CurrX);
            h.MixFloat(tr.CurrY);
            h.MixByte(tr.RotationStep45);
        }

        h.MixInt32(Buildings.Count);
        for (int i = 0; i < Buildings.Count; i++)
        {
            h.MixUInt32(Buildings.Entities[i].Raw);
            ref readonly BuildingComponent b = ref Buildings.Data[i];
            h.MixUInt16(b.DefId);
            h.MixInt32(b.DistrictId);
            h.MixByte(b.FactionId);
            h.MixByte((byte)b.Flags);
            h.MixFloat(b.CurrentHp);
            h.MixFloat(b.MaxHp);
            h.MixByte((byte)b.Band);
        }

        h.MixInt32(HeatEmitters.Count);
        for (int i = 0; i < HeatEmitters.Count; i++)
        {
            h.MixUInt32(HeatEmitters.Entities[i].Raw);
            ref readonly HeatEmitterComponent e = ref HeatEmitters.Data[i];
            h.MixFloat(e.HeatOutput);
            h.MixInt32(e.RadiusTiles);
            h.MixByte(e.Active);
        }

        h.MixInt32(Citizens.Count);
        for (int i = 0; i < Citizens.Count; i++)
        {
            h.MixUInt32(Citizens.Entities[i].Raw);
            ref readonly CitizenComponent c = ref Citizens.Data[i];
            h.MixByte((byte)c.Class);
            h.MixByte(c.IsMilitia);
            h.MixFloat(c.BodyTemp);
            h.MixFloat(c.Hunger);
            h.MixFloat(c.Health);
            h.MixFloat(c.Morale);
            h.MixFloat(c.VelX);
            h.MixFloat(c.VelY);
        }

        h.MixInt32(Snapshot.RenderCount);
        ReadOnlySpan<RenderInstance> instances = Snapshot.Instances;
        for (int i = 0; i < instances.Length; i++)
        {
            ref readonly RenderInstance ri = ref instances[i];
            h.MixUInt32(ri.EntityRawId);
            h.MixFloat(ri.PrevX);
            h.MixFloat(ri.PrevY);
            h.MixFloat(ri.CurrX);
            h.MixFloat(ri.CurrY);
            h.MixByte(ri.RotationStep45);
            h.MixByte(ri.VisualKind);
            h.MixByte(ri.StateColorCode);
            h.MixByte(ri.FactionId);
        }

        return h.Value;
    }
}
