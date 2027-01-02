using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.World;

namespace ColdCrank.Simulation.Core;

/// <summary>
/// Portable cross-OS binary save/load serializer (explicit little-endian, zero reflection, AOT-safe).
/// Format v2 uses a single header featureMask (eliminating v1 retry parses) and pure-C# deterministic
/// plane-separated RLE for chunks (>90% smaller at 169 chunks, zero zlib/OS drift, dotnet == csharpc).
/// Legacy v1 saves remain readable through hardened bounds- and finiteness-checked paths.
/// </summary>
public static class SimSaveSerializer
{
    private const uint Magic = 0x56534343U; // "CCSV" little-endian
    private const uint M5Tag = 0x354D4343U; // "CCM5" trailing footer
    private const uint M8Tag = 0x384D4343U; // "CCM8" trailing footer
    private const uint W4Tag = 0x34574343U; // "CCW4" Wave 3 state extension
    private const ushort FormatVersionV1 = 1;
    private const ushort FormatVersionV2 = 2;
    private const ushort FormatVersionV3 = 3;
    private const ushort FormatVersionV4 = 4;

    private const byte FeatM1 = 1 << 0;
    private const byte FeatM2 = 1 << 1;
    private const byte FeatM3 = 1 << 2;
    private const byte FeatM5 = 1 << 3;
    private const byte FeatM8 = 1 << 4;
    private const byte FeatSandbox = 1 << 5;

    private const int MaxChunks = 512;
    private const int MaxPoolCount = EntityRegistry.MaxEntityCap;
    private const int MaxDistrictPolicies = 8;
    private const int MaxAlerts = 64;
    [ThreadStatic]
    private static long s_activeBodyEnd;

    public static byte[] SaveToBytes(SimulationWorld world)
    {
        using MemoryStream ms = new(65536);
        using BinaryWriter w = new(ms);

        byte featureMask = 0;
        if (world.IsM1Enabled) featureMask |= FeatM1;
        if (world.IsM2Enabled) featureMask |= FeatM2;
        if (world.IsM3Enabled) featureMask |= FeatM3;
        if (world.IsM5Enabled) featureMask |= FeatM5;
        if (world.IsM8Enabled) featureMask |= FeatM8;
        if (world.IsSandboxMode != 0) featureMask |= FeatSandbox;

        w.Write(Magic);
        w.Write(FormatVersionV4);
        w.Write(featureMask);
        w.Write(world.Seed);

        // Clock, climate scalar, RNG state
        w.Write(world.Clock.Tick);
        w.Write((byte)world.Clock.Speed);
        w.Write(world.Clock.AccumulatorSeconds);
        w.Write(world.AmbientTempC);
        w.Write(world.SimRng.State);

        // Entities (v2/v3 12-bit ushort generations)
        world.Entities.SaveTo(w);

        // Chunks (ordered deterministically, plane-separated RLE)
        IReadOnlyList<WorldChunk> chunks = world.Chunks.OrderedChunks;
        w.Write(chunks.Count);
        byte[] bytePlane = new byte[SimConstants.ChunkCellCount];
        float[] floatPlane = new float[SimConstants.ChunkCellCount];
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk ch = chunks[c];
            w.Write(ch.Coord.X);
            w.Write(ch.Coord.Y);
            w.Write(ch.OilDepositRichness);
            w.Write(ch.OreDepositRichness);
            w.Write(ch.ChemicalDepositRichness);
            w.Write(ch.DirtyThermal ? (byte)1 : (byte)0);
            w.Write(ch.IsPopulated);
            w.Write(ch.IsDormant ? (byte)1 : (byte)0);

            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Surface[i].SnowDepth;
            WriteRleBytes(w, bytePlane);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Surface[i].RubbleLevel;
            WriteRleBytes(w, bytePlane);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Surface[i].SpilledDiesel;
            WriteRleBytes(w, bytePlane);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Surface[i].FireIntensity;
            WriteRleBytes(w, bytePlane);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Surface[i].RoadTier;
            WriteRleBytes(w, bytePlane);

            Array.Copy(ch.Thermal, floatPlane, SimConstants.ChunkCellCount);
            WriteRleFloats(w, floatPlane);

            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Visibility[i].OpticalMask;
            WriteRleBytes(w, bytePlane);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Visibility[i].RadarMask;
            WriteRleBytes(w, bytePlane);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Visibility[i].SmokeDensity;
            WriteRleBytes(w, bytePlane);
        }

        WriteCoreAndM1ToM3Body(w, world, isV2: true);

        // v3 forecast schedule persistence
        w.Write(world.Climate.Forecast.Length);
        for (int i = 0; i < world.Climate.Forecast.Length; i++)
        {
            ForecastSlot fs = world.Climate.Forecast[i];
            w.Write(fs.StartShiftIndex);
            w.Write(fs.TargetTempC);
            w.Write((byte)fs.Tier);
        }

        if (world.IsM5Enabled)
        {
            WriteM5Section(w, world);
        }

        if (world.IsM8Enabled)
        {
            w.Write(M8Tag);
            w.Write(world.MatchOutcome);
            w.Write(world.EndlessContinueAccepted);
            w.Write(world.StreamedFrontierChunks);
        }

        // v4 Wave 3 state extension block (lossless persistence of TerrainKind, game mode, queues, stances, diplomacy cooldowns, etc.)
        w.Write(W4Tag);
        w.Write((byte)world.Difficulty);
        w.Write((byte)world.GameMode);
        w.Write(world.EnforceTechUnlocks);
        w.Write(world.EnforceDepositPlacement);
        w.Write(world.OnboardingStep);
        w.Write(world.TotalCitizensDied);
        w.Write(world.TotalTrainCargoDelivered);
        w.Write(world.PopulationGrowthTimerTicks);
        w.Write(world.RefugeeConvoyTimerTicks);
        w.Write(world.WaveDirectorTimerTicks);
        w.Write(world.EscalationLevel);
        w.Write(world.NomadAppeasementCount);
        w.Write(world.NomadCampEntity.Raw);
        w.Write(world.RadioUltimatumActive);
        w.Write(world.RadioUltimatumFaction);
        w.Write(world.RadioUltimatumSecondsLeft);
        w.Write(world.CoreCollapseSeconds);
        w.Write(world.QueuedTrainCount);
        w.Write(world.QueuedTrainStationEntity.Raw);
        w.Write(world.TrainBuildProgress);
        w.Write(world.BlizzardExposureObserved);
        w.Write(world.MilitiaCooldownSeconds);
        w.Write(world.Economy.PrevAdditive);
        w.Write(world.Economy.TrendAdditive);
        for (int c = 0; c < chunks.Count; c++)
        {
            WorldChunk ch = chunks[c];
            for (int i = 0; i < SimConstants.ChunkCellCount; i++) bytePlane[i] = ch.Surface[i].TerrainKind;
            WriteRleBytes(w, bytePlane);
        }
        w.Write(world.Vehicles.Count);
        for (int i = 0; i < world.Vehicles.Count; i++)
        {
            ref readonly VehicleComponent v = ref world.Vehicles.Data[i];
            w.Write(v.IdleWarmToggle);
            w.Write(v.VehicleRole);
            w.Write(v.PurgeGraceSeconds);
            w.Write(v.CarriedCrude);
            w.Write(v.CarriedChemicals);
        }
        w.Write(world.CombatUnits.Count);
        for (int i = 0; i < world.CombatUnits.Count; i++)
        {
            ref readonly CombatUnitComponent cu = ref world.CombatUnits.Data[i];
            w.Write((byte)cu.Armor);
            w.Write((byte)cu.Stance);
            w.Write(cu.GarrisonCount);
        }
        w.Write(world.DualFactories.Count);
        for (int i = 0; i < world.DualFactories.Count; i++)
        {
            ref readonly DualFactoryComponent df = ref world.DualFactories.Data[i];
            w.Write(df.QueuedUnitKind);
            w.Write(df.QueueCount);
            w.Write(df.QueueSlot1);
            w.Write(df.QueueSlot2);
            w.Write(df.QueueSlot3);
        }
        w.Write(world.ArmoredTrains.Count);
        for (int i = 0; i < world.ArmoredTrains.Count; i++)
        {
            ref readonly ArmoredTrainComponent tr = ref world.ArmoredTrains.Data[i];
            w.Write(tr.DirX);
            w.Write(tr.DirY);
        }
        w.Write(world.Artilleries.Count);
        for (int i = 0; i < world.Artilleries.Count; i++)
        {
            ref readonly ArtilleryComponent ar = ref world.Artilleries.Data[i];
            w.Write(ar.FireMissionX);
            w.Write(ar.FireMissionY);
            w.Write(ar.HasFireMission);
        }
        for (int f = 1; f <= 3; f++)
        {
            w.Write(world.FactionDiplomacy[f].CooldownSeconds);
            w.Write(world.FactionDiplomacy[f].TradeDealsCount);
        }
        // v4 CriticalExposureSeconds persistence (zero save-scum mortality reset!)
        w.Write(world.CitizenRoutines.Count);
        for (int i = 0; i < world.CitizenRoutines.Count; i++)
        {
            w.Write(world.CitizenRoutines.Data[i].CriticalExposureSeconds);
        }

        w.Flush();
        int bodyLen = (int)ms.Length;
        byte[] rawBuf = ms.GetBuffer();
        uint crc = ComputeCrc32(rawBuf.AsSpan(0, bodyLen));
        w.Write(crc);
        w.Flush();
        return ms.ToArray();
    }

    public static SimulationWorld LoadFromBytes(byte[] data)
    {
        if (data == null || data.Length < 16)
        {
            throw new InvalidDataException("Save payload is too short.");
        }
        if (data.Length > 16 * 1024 * 1024)
        {
            throw new InvalidDataException($"Save payload exceeds 16 MB limit ({data.Length} bytes).");
        }

        using MemoryStream ms = new(data, writable: false);
        using BinaryReader r = new(ms);

        uint magic = r.ReadUInt32();
        if (magic != Magic) throw new InvalidDataException("Invalid Cold Crank save magic.");
        ushort ver = r.ReadUInt16();

        if (ver == FormatVersionV3 || ver == FormatVersionV4)
        {
            if (data.Length < 20)
            {
                throw new InvalidDataException("Save v3/v4 payload is too short.");
            }
            int bodyLen = data.Length - 4;
            uint storedCrc = (uint)data[bodyLen]
                           | ((uint)data[bodyLen + 1] << 8)
                           | ((uint)data[bodyLen + 2] << 16)
                           | ((uint)data[bodyLen + 3] << 24);
            uint computedCrc = ComputeCrc32(data.AsSpan(0, bodyLen));
            if (storedCrc != computedCrc)
            {
                throw new InvalidDataException($"Save CRC32 mismatch: expected 0x{storedCrc:X8}, computed 0x{computedCrc:X8}.");
            }
            try
            {
                s_activeBodyEnd = bodyLen;
                return LoadV2OrV3(r, isV3: true, bodyEndPos: bodyLen, isV4: ver == FormatVersionV4);
            }
            finally
            {
                s_activeBodyEnd = 0;
            }
        }
        if (ver == FormatVersionV2)
        {
            return LoadV2OrV3(r, isV3: false, bodyEndPos: data.Length);
        }
        if (ver == FormatVersionV1)
        {
            return LoadV1(r, data);
        }

        throw new InvalidDataException($"Unsupported save version {ver}.");
    }

    private static readonly uint[] Crc32Table = BuildCrc32Table();

    private static uint[] BuildCrc32Table()
    {
        uint[] table = new uint[256];
        for (uint i = 0; i < 256; i++)
        {
            uint c = i;
            for (int b = 0; b < 8; b++)
            {
                c = (c & 1u) != 0 ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
            }
            table[i] = c;
        }
        return table;
    }

    private static uint ComputeCrc32(ReadOnlySpan<byte> data)
    {
        uint crc = 0xFFFFFFFFU;
        uint[] table = Crc32Table;
        for (int i = 0; i < data.Length; i++)
        {
            crc = table[(crc ^ data[i]) & 0xFFu] ^ (crc >> 8);
        }
        return ~crc;
    }

    private static SimulationWorld LoadV2OrV3(BinaryReader r, bool isV3, long bodyEndPos, bool isV4 = false)
    {
        EnsureRemainingBytes(r, 1 + 8 + 8 + 1 + 8 + 4 + 8);
        byte featureMask = r.ReadByte();
        bool m1 = (featureMask & FeatM1) != 0;
        bool m2 = (featureMask & FeatM2) != 0;
        bool m3 = (featureMask & FeatM3) != 0;
        bool m5 = (featureMask & FeatM5) != 0;
        bool m8 = (featureMask & FeatM8) != 0;
        bool sandbox = (featureMask & FeatSandbox) != 0;
        ulong seed = r.ReadUInt64();

        // Pre-validate clock/ambient scalars and EntityRegistry header BEFORE allocating SimulationWorld (0 KB on corrupt headers/OOM caps).
        long tick = r.ReadInt64();
        if (tick < 0) throw new InvalidDataException($"Invalid negative tick {tick}.");
        SimSpeed speed = (SimSpeed)r.ReadByte();
        if (speed is not (SimSpeed.Paused or SimSpeed.Normal1x or SimSpeed.Fast2x or SimSpeed.Ultra4x))
        {
            throw new InvalidDataException($"Invalid speed byte {(byte)speed}.");
        }
        double acc = ReadFiniteDouble(r);
        if (acc < 0.0 || acc >= 10.0)
        {
            throw new InvalidDataException($"Invalid clock accumulator {acc}.");
        }
        float ambient = ReadFiniteFloat(r);
        if (ambient < -120f || ambient > 60f)
        {
            throw new InvalidDataException($"AmbientTempC out of bounds: {ambient}.");
        }
        ulong rngState = r.ReadUInt64();

        long entStart = r.BaseStream.Position;
        EnsureRemainingBytes(r, 16);
        int nextIndex = r.ReadInt32();
        int aliveCount = r.ReadInt32();
        int cap = r.ReadInt32();
        if (cap < 1 || cap > EntityRegistry.MaxEntityCap + 1)
        {
            throw new InvalidDataException($"Invalid EntityRegistry capacity: {cap}.");
        }
        if (nextIndex < 1 || nextIndex > cap)
        {
            throw new InvalidDataException($"Invalid EntityRegistry nextIndex: {nextIndex} (cap={cap}).");
        }
        if (aliveCount < 0 || aliveCount >= nextIndex)
        {
            throw new InvalidDataException($"Invalid EntityRegistry aliveCount: {aliveCount} (nextIndex={nextIndex}).");
        }
        long minEntPayload = (cap * 2L) + cap + 4L;
        if (r.BaseStream.Length - r.BaseStream.Position < minEntPayload)
        {
            throw new InvalidDataException($"Truncated EntityRegistry arrays for cap={cap}.");
        }
        r.BaseStream.Position = entStart;

        SimulationWorld world = new(seed, enableM1: m1, enableM2: m2, enableM3: m3, enableM5: m5, enableM8: m8);
        world.IsSandboxMode = sandbox ? (byte)1 : (byte)0;
        world.Clock.Restore(tick, speed, acc);
        world.RestoreAmbientTempExact(ambient);
        world.SimRng = new FixedRng(rngState);
        world.Entities.LoadFrom(r, v2Generations: true, bodyEndPos: bodyEndPos);

        EnsureRemainingBytes(r, 4);
        int chunkCount = r.ReadInt32();
        if (chunkCount < 0 || chunkCount > MaxChunks)
        {
            throw new InvalidDataException($"Invalid chunkCount {chunkCount}.");
        }

        byte[] pSnow = new byte[SimConstants.ChunkCellCount];
        byte[] pRubble = new byte[SimConstants.ChunkCellCount];
        byte[] pDiesel = new byte[SimConstants.ChunkCellCount];
        byte[] pFire = new byte[SimConstants.ChunkCellCount];
        byte[] pRoad = new byte[SimConstants.ChunkCellCount];
        byte[] pOpt = new byte[SimConstants.ChunkCellCount];
        byte[] pRad = new byte[SimConstants.ChunkCellCount];
        byte[] pSmoke = new byte[SimConstants.ChunkCellCount];

        for (int c = 0; c < chunkCount; c++)
        {
            EnsureRemainingBytes(r, isV3 ? 17 : 16);
            int cx = r.ReadInt32();
            int cy = r.ReadInt32();
            if (cx == int.MinValue || cy == int.MinValue || Math.Abs((long)cx) > 16384 || Math.Abs((long)cy) > 16384)
            {
                throw new InvalidDataException($"ChunkCoord out of range: ({cx},{cy}).");
            }
            ushort oil = r.ReadUInt16();
            ushort ore = r.ReadUInt16();
            ushort chem = r.ReadUInt16();
            byte dirtyThermal = r.ReadByte();
            byte isPopulated = r.ReadByte();
            byte isDormant = isV3 ? r.ReadByte() : (byte)0;
            if (dirtyThermal > 1 || isPopulated > 1 || isDormant > 1)
            {
                throw new InvalidDataException("Invalid chunk boolean flag.");
            }

            WorldChunk ch = world.Chunks.GetOrCreateChunkWithDeposits(new ChunkCoord(cx, cy), oil, ore, chem);
            ch.DirtyThermal = dirtyThermal != 0;
            ch.IsPopulated = isPopulated;
            ch.IsDormant = isDormant != 0;

            ReadRleBytes(r, pSnow);
            ReadRleBytes(r, pRubble);
            ReadRleBytes(r, pDiesel);
            ReadRleBytes(r, pFire);
            ReadRleBytes(r, pRoad);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                if (pRoad[i] > 3) throw new InvalidDataException($"Invalid RoadTier {pRoad[i]}.");
                ch.Surface[i] = new SurfaceCell
                {
                    SnowDepth = pSnow[i],
                    RubbleLevel = pRubble[i],
                    SpilledDiesel = pDiesel[i],
                    FireIntensity = pFire[i],
                    RoadTier = pRoad[i],
                };
            }

            ReadRleFloats(r, ch.Thermal);

            ReadRleBytes(r, pOpt);
            ReadRleBytes(r, pRad);
            ReadRleBytes(r, pSmoke);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                ch.Visibility[i] = new VisibilityCell
                {
                    OpticalMask = pOpt[i],
                    RadarMask = pRad[i],
                    SmokeDensity = pSmoke[i],
                };
            }
        }

        ReadCoreAndM1ToM3Body(r, world, isV2: true);

        if (isV3)
        {
            EnsureRemainingBytes(r, 4);
            int fLen = r.ReadInt32();
            if (fLen < 0 || fLen > 12)
            {
                throw new InvalidDataException($"Invalid Forecast length {fLen}.");
            }
            EnsureRemainingBytes(r, (long)fLen * 9L);
            for (int i = 0; i < fLen; i++)
            {
                int startShift = r.ReadInt32();
                float targetTemp = Math.Clamp(ReadFiniteFloat(r), -120f, 60f);
                byte tierRaw = r.ReadByte();
                if (tierRaw > (byte)ThermalTier.Whiteout)
                {
                    throw new InvalidDataException($"Invalid ForecastSlot ThermalTier {tierRaw}.");
                }
                if (i < world.Climate.Forecast.Length)
                {
                    world.Climate.Forecast[i] = new ForecastSlot
                    {
                        StartShiftIndex = startShift,
                        TargetTempC = targetTemp,
                        Tier = (ThermalTier)tierRaw,
                    };
                }
            }
        }

        if (world.IsM5Enabled)
        {
            ReadM5Section(r, world);
        }

        if (world.IsM8Enabled)
        {
            EnsureRemainingBytes(r, 4 + 1 + 1 + 4);
            uint tag = r.ReadUInt32();
            if (tag != M8Tag) throw new InvalidDataException("Missing CCM8 footer tag in save.");
            byte outcome = r.ReadByte();
            byte endless = r.ReadByte();
            if (outcome > 2 || endless > 1) throw new InvalidDataException("Invalid M8 match outcome/endless flag.");
            world.MatchOutcome = outcome;
            world.EndlessContinueAccepted = endless;
            world.StreamedFrontierChunks = r.ReadInt32();
        }

        if (isV4)
        {
            EnsureRemainingBytes(r, 4);
            uint w4 = r.ReadUInt32();
            if (w4 != W4Tag) throw new InvalidDataException("Missing CCW4 footer tag in v4 save.");
            EnsureRemainingBytes(r, 66);
            byte diffRaw = r.ReadByte();
            byte modeRaw = r.ReadByte();
            if (diffRaw > (byte)DifficultyMode.Ironman || modeRaw > (byte)GameModeKind.SandboxMetropolis)
                throw new InvalidDataException($"Invalid v4 Difficulty ({diffRaw}) or GameMode ({modeRaw}).");
            world.Difficulty = (DifficultyMode)diffRaw;
            world.GameMode = (GameModeKind)modeRaw;
            world.EnforceTechUnlocks = ReadBoolByte(r, "EnforceTechUnlocks");
            world.EnforceDepositPlacement = ReadBoolByte(r, "EnforceDepositPlacement");
            world.OnboardingStep = r.ReadByte();
            if (world.OnboardingStep > 4) throw new InvalidDataException($"Invalid OnboardingStep {world.OnboardingStep}.");
            world.TotalCitizensDied = r.ReadInt32();
            if (world.TotalCitizensDied < 0) throw new InvalidDataException("Negative TotalCitizensDied.");
            world.TotalTrainCargoDelivered = ReadNonNegFloat(r, "TotalTrainCargoDelivered");
            world.PopulationGrowthTimerTicks = r.ReadInt32();
            world.RefugeeConvoyTimerTicks = r.ReadInt32();
            world.WaveDirectorTimerTicks = r.ReadInt32();
            world.EscalationLevel = r.ReadInt32();
            world.NomadAppeasementCount = r.ReadInt32();
            if (world.PopulationGrowthTimerTicks < 0 || world.RefugeeConvoyTimerTicks < 0 ||
                world.WaveDirectorTimerTicks < 0 || world.EscalationLevel < 0 || world.NomadAppeasementCount < 0)
                throw new InvalidDataException("Negative v4 director timer/counter.");
            world.NomadCampEntity = new EntityId(r.ReadUInt32());
            world.RadioUltimatumActive = ReadBoolByte(r, "RadioUltimatumActive");
            world.RadioUltimatumFaction = r.ReadByte();
            if (world.RadioUltimatumFaction > 3) throw new InvalidDataException($"Invalid RadioUltimatumFaction {world.RadioUltimatumFaction}.");
            world.RadioUltimatumSecondsLeft = ReadNonNegFloat(r, "RadioUltimatumSecondsLeft");
            world.CoreCollapseSeconds = ReadNonNegFloat(r, "CoreCollapseSeconds");
            world.QueuedTrainCount = r.ReadByte();
            world.QueuedTrainStationEntity = new EntityId(r.ReadUInt32());
            world.TrainBuildProgress = ReadNonNegFloat(r, "TrainBuildProgress");
            world.BlizzardExposureObserved = ReadBoolByte(r, "BlizzardExposureObserved");
            world.MilitiaCooldownSeconds = ReadNonNegFloat(r, "MilitiaCooldownSeconds");
            world.Economy.PrevAdditive = ReadNonNegFloat(r, "PrevAdditive");
            sbyte trendAdd = r.ReadSByte();
            if (trendAdd < -1 || trendAdd > 1) throw new InvalidDataException($"Invalid TrendAdditive {trendAdd}.");
            world.Economy.TrendAdditive = trendAdd;

            IReadOnlyList<WorldChunk> loadedChunks = world.Chunks.OrderedChunks;
            byte[] tPlane = new byte[SimConstants.ChunkCellCount];
            for (int c = 0; c < loadedChunks.Count; c++)
            {
                ReadRleBytes(r, tPlane);
                WorldChunk ch = loadedChunks[c];
                for (int i = 0; i < SimConstants.ChunkCellCount; i++)
                {
                    if (tPlane[i] > 4) throw new InvalidDataException($"Invalid TerrainKind {tPlane[i]}.");
                    ch.Surface[i].TerrainKind = tPlane[i];
                }
            }
            EnsureRemainingBytes(r, 4);
            int vc = r.ReadInt32();
            if (vc != world.Vehicles.Count) throw new InvalidDataException("v4 Vehicle count mismatch.");
            EnsureRemainingBytes(r, (long)vc * 14L);
            for (int i = 0; i < vc; i++)
            {
                ref VehicleComponent v = ref world.Vehicles.Data[i];
                v.IdleWarmToggle = ReadBoolByte(r, "IdleWarmToggle");
                v.VehicleRole = r.ReadByte();
                if (v.VehicleRole > 2) throw new InvalidDataException($"Invalid VehicleRole {v.VehicleRole}.");
                v.PurgeGraceSeconds = ReadNonNegFloat(r, "PurgeGraceSeconds");
                v.CarriedCrude = ReadNonNegFloat(r, "CarriedCrude");
                v.CarriedChemicals = ReadNonNegFloat(r, "CarriedChemicals");
            }
            EnsureRemainingBytes(r, 4);
            int cc = r.ReadInt32();
            if (cc != world.CombatUnits.Count) throw new InvalidDataException("v4 CombatUnit count mismatch.");
            EnsureRemainingBytes(r, (long)cc * 3L);
            for (int i = 0; i < cc; i++)
            {
                ref CombatUnitComponent cu = ref world.CombatUnits.Data[i];
                byte ar = r.ReadByte();
                byte st = r.ReadByte();
                if (ar > (byte)ArmorClass.Fortified || st > (byte)UnitStance.Retreat)
                    throw new InvalidDataException($"Invalid Armor ({ar}) or Stance ({st}).");
                cu.Armor = (ArmorClass)ar;
                cu.Stance = (UnitStance)st;
                cu.GarrisonCount = r.ReadByte();
                if (cu.GarrisonCount > 4) throw new InvalidDataException($"Invalid GarrisonCount {cu.GarrisonCount}.");
            }
            EnsureRemainingBytes(r, 4);
            int dfc = r.ReadInt32();
            if (dfc != world.DualFactories.Count) throw new InvalidDataException("v4 DualFactory count mismatch.");
            EnsureRemainingBytes(r, (long)dfc * 5L);
            for (int i = 0; i < dfc; i++)
            {
                ref DualFactoryComponent df = ref world.DualFactories.Data[i];
                df.QueuedUnitKind = r.ReadByte();
                df.QueueCount = r.ReadByte();
                if (df.QueueCount > 4) throw new InvalidDataException($"Invalid DualFactory QueueCount {df.QueueCount}.");
                df.QueueSlot1 = r.ReadByte();
                df.QueueSlot2 = r.ReadByte();
                df.QueueSlot3 = r.ReadByte();
                static bool ValidQ(byte k) => k is 0 or 30 or 39 or 41 or 46 or 47;
                if (!ValidQ(df.QueuedUnitKind) || !ValidQ(df.QueueSlot1) || !ValidQ(df.QueueSlot2) || !ValidQ(df.QueueSlot3))
                    throw new InvalidDataException($"Invalid DualFactory queue unit kind ({df.QueuedUnitKind},{df.QueueSlot1},{df.QueueSlot2},{df.QueueSlot3}).");
            }
            EnsureRemainingBytes(r, 4);
            int trc = r.ReadInt32();
            if (trc != world.ArmoredTrains.Count) throw new InvalidDataException("v4 ArmoredTrain count mismatch.");
            EnsureRemainingBytes(r, (long)trc * 2L);
            for (int i = 0; i < trc; i++)
            {
                ref ArmoredTrainComponent tr = ref world.ArmoredTrains.Data[i];
                sbyte dx = r.ReadSByte();
                sbyte dy = r.ReadSByte();
                if (dx < -1 || dx > 1 || dy < -1 || dy > 1)
                    throw new InvalidDataException($"Invalid ArmoredTrain Dir ({dx},{dy}).");
                tr.DirX = dx;
                tr.DirY = dy;
            }
            EnsureRemainingBytes(r, 4);
            int arc = r.ReadInt32();
            if (arc != world.Artilleries.Count) throw new InvalidDataException("v4 Artillery count mismatch.");
            EnsureRemainingBytes(r, (long)arc * 9L);
            for (int i = 0; i < arc; i++)
            {
                ref ArtilleryComponent ar = ref world.Artilleries.Data[i];
                ar.FireMissionX = ReadFiniteCoord(r);
                ar.FireMissionY = ReadFiniteCoord(r);
                ar.HasFireMission = ReadBoolByte(r, "HasFireMission");
            }
            EnsureRemainingBytes(r, 24);
            for (int f = 1; f <= 3; f++)
            {
                world.FactionDiplomacy[f].CooldownSeconds = ReadNonNegFloat(r, "CooldownSeconds");
                int td = r.ReadInt32();
                if (td < 0) throw new InvalidDataException($"Negative TradeDealsCount {td}.");
                world.FactionDiplomacy[f].TradeDealsCount = td;
            }
            EnsureRemainingBytes(r, 4);
            int crc = r.ReadInt32();
            if (crc != world.CitizenRoutines.Count) throw new InvalidDataException("v4 CitizenRoutine count mismatch.");
            EnsureRemainingBytes(r, (long)crc * 4L);
            for (int i = 0; i < crc; i++)
            {
                world.CitizenRoutines.Data[i].CriticalExposureSeconds = MathF.Max(0f, ReadFiniteFloat(r));
            }
        }

        if (r.BaseStream.Position != bodyEndPos)
        {
            throw new InvalidDataException($"Trailing unexpected bytes in save: pos={r.BaseStream.Position}, end={bodyEndPos}.");
        }

        ValidateCrossPoolInvariants(world);
        world.MarkAllCachesDirty();
        world.ExportSnapshot();
        return world;
    }

    private static SimulationWorld LoadV1(BinaryReader r, byte[] data)
    {
        EnsureRemainingBytes(r, 8 + 3);
        ulong seed = r.ReadUInt64();
        bool m1 = r.ReadByte() != 0;
        bool m2 = r.ReadByte() != 0;
        bool m3 = r.ReadByte() != 0;

        SimulationWorld probe = LoadV1Internal(data, seed, m1, m2, m3, enableM5: false, enableM8: false, out bool hasM5, out _);
        if (!hasM5)
        {
            return probe;
        }

        SimulationWorld m5World = LoadV1Internal(data, seed, m1, m2, m3, enableM5: true, enableM8: false, out _, out bool hasM8);
        if (!hasM8)
        {
            return m5World;
        }

        return LoadV1Internal(data, seed, m1, m2, m3, enableM5: true, enableM8: true, out _, out _);
    }

    private static SimulationWorld LoadV1Internal(
        byte[] data, ulong seed, bool m1, bool m2, bool m3,
        bool enableM5, bool enableM8, out bool foundM5, out bool foundM8)
    {
        foundM5 = false;
        foundM8 = false;

        using MemoryStream ms = new(data, writable: false);
        using BinaryReader r = new(ms);
        _ = r.ReadUInt32(); // Magic
        _ = r.ReadUInt16(); // Version
        _ = r.ReadUInt64(); // Seed
        _ = r.ReadByte();   // m1
        _ = r.ReadByte();   // m2
        _ = r.ReadByte();   // m3

        SimulationWorld world = new(seed, enableM1: m1, enableM2: m2, enableM3: m3, enableM5: enableM5, enableM8: enableM8);
        ReadClockAndHeader(r, world);
        world.Entities.LoadFrom(r, v2Generations: false);

        EnsureRemainingBytes(r, 4);
        int chunkCount = r.ReadInt32();
        if (chunkCount < 0 || chunkCount > MaxChunks)
        {
            throw new InvalidDataException($"Invalid v1 chunkCount {chunkCount}.");
        }
        const long v1ChunkBytes = 8 + 6 + (SimConstants.ChunkCellCount * (5L + 4L + 3L)) + 1;
        EnsureRemainingBytes(r, (long)chunkCount * v1ChunkBytes);

        for (int c = 0; c < chunkCount; c++)
        {
            int cx = r.ReadInt32();
            int cy = r.ReadInt32();
            if (cx == int.MinValue || cy == int.MinValue || Math.Abs((long)cx) > 16384 || Math.Abs((long)cy) > 16384)
            {
                throw new InvalidDataException($"Invalid v1 ChunkCoord ({cx},{cy}).");
            }
            ushort oil = r.ReadUInt16();
            ushort ore = r.ReadUInt16();
            ushort chem = r.ReadUInt16();
            WorldChunk ch = world.Chunks.GetOrCreateChunkWithDeposits(new ChunkCoord(cx, cy), oil, ore, chem);
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                byte sSnow = r.ReadByte(), sRub = r.ReadByte(), sDsl = r.ReadByte(), sFire = r.ReadByte(), sRoad = r.ReadByte();
                if (sRoad > 3) throw new InvalidDataException($"Invalid v1 RoadTier {sRoad}.");
                ch.Surface[i] = new SurfaceCell
                {
                    SnowDepth = sSnow,
                    RubbleLevel = sRub,
                    SpilledDiesel = sDsl,
                    FireIntensity = sFire,
                    RoadTier = sRoad,
                };
            }
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                ch.Thermal[i] = ReadFiniteFloat(r);
            }
            for (int i = 0; i < SimConstants.ChunkCellCount; i++)
            {
                ch.Visibility[i] = new VisibilityCell
                {
                    OpticalMask = r.ReadByte(),
                    RadarMask = r.ReadByte(),
                    SmokeDensity = r.ReadByte(),
                };
            }
            byte dirty = r.ReadByte();
            if (dirty > 1) throw new InvalidDataException("Invalid v1 chunk DirtyThermal flag.");
            ch.DirtyThermal = dirty != 0;
        }

        ReadCoreAndM1ToM3Body(r, world, isV2: false);

        if (r.BaseStream.Length - r.BaseStream.Position >= 4)
        {
            long pos = r.BaseStream.Position;
            uint tag = r.ReadUInt32();
            if (tag == M5Tag)
            {
                foundM5 = true;
                if (!enableM5)
                {
                    return world;
                }
                r.BaseStream.Position = pos;
                ReadM5Section(r, world);

                if (r.BaseStream.Length - r.BaseStream.Position >= 4)
                {
                    long m8Pos = r.BaseStream.Position;
                    uint m8Tag = r.ReadUInt32();
                    if (m8Tag == M8Tag)
                    {
                        foundM8 = true;
                        if (!enableM8)
                        {
                            return world;
                        }
                        EnsureRemainingBytes(r, 1 + 1 + 4 + 4);
                        byte v1Out = r.ReadByte();
                        byte v1End = r.ReadByte();
                        if (v1Out > 2 || v1End > 1) throw new InvalidDataException("Invalid v1 M8 outcome/endless flag.");
                        world.MatchOutcome = v1Out;
                        world.EndlessContinueAccepted = v1End;
                        world.StreamedFrontierChunks = r.ReadInt32();
                        int popCount = r.ReadInt32();
                        if (popCount < 0 || popCount > MaxChunks)
                        {
                            throw new InvalidDataException($"Invalid v1 popCount {popCount}.");
                        }
                        EnsureRemainingBytes(r, (long)popCount * 9L);
                        for (int c = 0; c < popCount; c++)
                        {
                            int cx = r.ReadInt32();
                            int cy = r.ReadInt32();
                            byte pop = r.ReadByte();
                            if (world.Chunks.TryGetChunk(new ChunkCoord(cx, cy), out WorldChunk? ch) && ch != null)
                            {
                                ch.IsPopulated = pop;
                            }
                        }
                    }
                    else
                    {
                        r.BaseStream.Position = m8Pos;
                    }
                }
            }
            else
            {
                r.BaseStream.Position = pos;
            }
        }

        if (r.BaseStream.Position != r.BaseStream.Length)
        {
            throw new InvalidDataException($"Trailing unexpected bytes in v1 save: pos={r.BaseStream.Position}, len={r.BaseStream.Length}.");
        }
        ValidateCrossPoolInvariants(world);
        world.MarkAllCachesDirty();
        world.ExportSnapshot();
        return world;
    }

    private static void ReadClockAndHeader(BinaryReader r, SimulationWorld world)
    {
        EnsureRemainingBytes(r, 8 + 1 + 8 + 4 + 8);
        long tick = r.ReadInt64();
        if (tick < 0) throw new InvalidDataException($"Invalid negative tick {tick}.");
        SimSpeed speed = (SimSpeed)r.ReadByte();
        if (speed is not (SimSpeed.Paused or SimSpeed.Normal1x or SimSpeed.Fast2x or SimSpeed.Ultra4x))
        {
            throw new InvalidDataException($"Invalid speed byte {(byte)speed}.");
        }
        double acc = ReadFiniteDouble(r);
        if (acc < 0.0 || acc >= 10.0)
        {
            throw new InvalidDataException($"Invalid clock accumulator {acc}.");
        }
        float ambient = ReadFiniteFloat(r);
        if (ambient < -120f || ambient > 60f)
        {
            throw new InvalidDataException($"AmbientTempC out of bounds: {ambient}.");
        }
        world.Clock.Restore(tick, speed, acc);
        world.RestoreAmbientTempExact(ambient);
        world.SimRng = new FixedRng(r.ReadUInt64());
    }

    private static void WriteCoreAndM1ToM3Body(BinaryWriter w, SimulationWorld world, bool isV2)
    {
        WritePool(w, world.Transforms, static (BinaryWriter bw, ref readonly SimTransform2D x) =>
        {
            bw.Write(x.PrevX); bw.Write(x.PrevY); bw.Write(x.CurrX); bw.Write(x.CurrY); bw.Write(x.RotationStep45);
        });
        if (isV2)
        {
            WritePool(w, world.Buildings, static (BinaryWriter bw, ref readonly BuildingComponent x) =>
            {
                bw.Write(x.DefId); bw.Write(x.DistrictId); bw.Write(x.FactionId); bw.Write((byte)x.Flags);
                bw.Write(x.CurrentHp); bw.Write(x.MaxHp); bw.Write((byte)x.Band); bw.Write(x.OutputBuffer);
            });
        }
        else
        {
            WritePool(w, world.Buildings, static (BinaryWriter bw, ref readonly BuildingComponent x) =>
            {
                bw.Write(x.DefId); bw.Write(x.DistrictId); bw.Write(x.FactionId); bw.Write((byte)x.Flags);
                bw.Write(x.CurrentHp); bw.Write(x.MaxHp); bw.Write((byte)x.Band);
            });
        }
        WritePool(w, world.HeatEmitters, static (BinaryWriter bw, ref readonly HeatEmitterComponent x) =>
        {
            bw.Write(x.HeatOutput); bw.Write(x.RadiusTiles); bw.Write(x.Active);
        });
        WritePool(w, world.Citizens, static (BinaryWriter bw, ref readonly CitizenComponent x) =>
        {
            bw.Write((byte)x.Class); bw.Write(x.IsMilitia); bw.Write(x.BodyTemp); bw.Write(x.Hunger);
            bw.Write(x.Health); bw.Write(x.Morale); bw.Write(x.VelX); bw.Write(x.VelY);
        });

        WritePool(w, world.DieselReservoirs, static (BinaryWriter bw, ref readonly DieselReservoir x) =>
        {
            bw.Write(x.CurrentVolume); bw.Write(x.MaxVolume); bw.Write((byte)x.Fluid);
            bw.Write(x.ConsumptionPerSecond); bw.Write(x.CountdownSeconds);
        });
        WritePool(w, world.ShiftSchedules, static (BinaryWriter bw, ref readonly ShiftSchedule x) =>
        {
            bw.Write((byte)x.Mode); bw.Write(x.RequiredWorkers); bw.Write(x.RequiredDrivers); bw.Write(x.RequiredEngineers);
            bw.Write(x.PresentWorkers); bw.Write(x.PresentDrivers); bw.Write(x.PresentEngineers);
            bw.Write(x.DelayedArrivals); bw.Write(x.FatigueAccumulator);
        });
        WritePool(w, world.GreenhouseThermals, static (BinaryWriter bw, ref readonly GreenhouseThermal x) =>
        {
            bw.Write(x.InertiaSeconds); bw.Write(x.MaxInertiaSeconds); bw.Write(x.CropProgress); bw.Write(x.IsFrozen);
        });
        WritePool(w, world.Canteens, static (BinaryWriter bw, ref readonly CanteenComponent x) =>
        {
            bw.Write(x.RawFoodBuffer); bw.Write(x.HotMealsBuffer); bw.Write(x.MaxBuffer);
        });
        WritePool(w, world.OilWells, static (BinaryWriter bw, ref readonly OilWellComponent x) =>
        {
            bw.Write(x.BaseYieldPerSecond); bw.Write(x.RemainingRichness); bw.Write(x.InitialRichness); bw.Write(x.ResidualFloorFraction);
        });
        WritePool(w, world.Valves, static (BinaryWriter bw, ref readonly ValveComponent x) =>
        {
            bw.Write((byte)x.Priority); bw.Write(x.IsOpen); bw.Write((byte)x.InjectedFluid); bw.Write(x.SegmentId);
        });
        WritePool(w, world.PipeNodes, static (BinaryWriter bw, ref readonly PipeNodeComponent x) =>
        {
            bw.Write(x.SegmentId); bw.Write((byte)x.CurrentFluid); bw.Write(x.IsHeated); bw.Write(x.IsGelified);
            bw.Write(x.FlowReduced); bw.Write(x.ThawProgress);
        });
        WritePool(w, world.Housings, static (BinaryWriter bw, ref readonly HousingComponent x) =>
        {
            bw.Write(x.Capacity); bw.Write(x.Occupied);
        });
        if (isV2)
        {
            WritePool(w, world.CitizenRoutines, static (BinaryWriter bw, ref readonly CitizenRoutineComponent x) =>
            {
                bw.Write(x.HomeEntity.Raw); bw.Write(x.WorkplaceEntity.Raw); bw.Write(x.HospitalEntity.Raw);
                bw.Write(x.PurgeTargetEntity.Raw); bw.Write(x.HaulTargetEntity.Raw);
                bw.Write((byte)x.AssignedShift); bw.Write((byte)x.Phase); bw.Write((byte)x.ColdState);
                bw.Write(x.ColdResistanceTimer); bw.Write(x.ShiftFatigue); bw.Write(x.PurgeProgress);
                bw.Write(x.CarriedSteel); bw.Write(x.CarriedRawFood); bw.Write(x.DelayedTicksThisShift);
            });
        }
        else
        {
            WritePool(w, world.CitizenRoutines, static (BinaryWriter bw, ref readonly CitizenRoutineComponent x) =>
            {
                bw.Write(x.HomeEntity.Raw); bw.Write(x.WorkplaceEntity.Raw); bw.Write(x.HospitalEntity.Raw); bw.Write(x.PurgeTargetEntity.Raw);
                bw.Write((byte)x.AssignedShift); bw.Write((byte)x.Phase); bw.Write((byte)x.ColdState);
                bw.Write(x.ColdResistanceTimer); bw.Write(x.ShiftFatigue); bw.Write(x.PurgeProgress); bw.Write(x.DelayedTicksThisShift);
            });
        }
        WritePool(w, world.Vehicles, static (BinaryWriter bw, ref readonly VehicleComponent x) =>
        {
            bw.Write(x.HomeGarage.Raw); bw.Write(x.DriverEntity.Raw); bw.Write(x.Fuel); bw.Write(x.MaxFuel);
            bw.Write((byte)x.FuelType); bw.Write(x.TargetX); bw.Write(x.TargetY); bw.Write(x.HasTarget);
            bw.Write(x.Active); bw.Write(x.TilesCleared); bw.Write(x.Speed);
            bw.Write((byte)x.EngineState); bw.Write(x.IdleSeconds); bw.Write(x.ThawProgress);
        });

        WritePool(w, world.ChemicalPlants, static (BinaryWriter bw, ref readonly ChemicalPlantComponent x) =>
        {
            bw.Write(x.BaseYieldPerSecond); bw.Write(x.RemainingRichness); bw.Write(x.InitialRichness); bw.Write(x.ResidualFloorFraction);
        });
        WritePool(w, world.Hospitals, static (BinaryWriter bw, ref readonly HospitalComponent x) =>
        {
            bw.Write(x.BedCapacity); bw.Write(x.OccupiedBeds); bw.Write(x.IsHeated); bw.Write(x.TreatedCount);
        });
        WritePool(w, world.TrainingCenters, static (BinaryWriter bw, ref readonly TrainingCenterComponent x) =>
        {
            bw.Write((byte)x.TargetClass); bw.Write(x.Progress); bw.Write(x.TrainDurationSeconds);
            bw.Write(x.HasInstructor); bw.Write(x.TrainedCount); bw.Write(x.TraineeEntity.Raw);
        });
        WritePool(w, world.CitizenProfiles, static (BinaryWriter bw, ref readonly CitizenProfileComponent x) =>
        {
            bw.Write(x.NameSeed); bw.Write(x.AgeYears); bw.Write((ushort)x.Traits);
            bw.Write(x.ColdToleranceMult); bw.Write(x.HungerRateMult); bw.Write(x.FatigueRateMult); bw.Write(x.MoraleRefusalFloor);
            bw.Write(x.RefusingDoubleShift); bw.Write(x.RecoveringFromHospital); bw.Write(x.RecoveryTimer);
            bw.Write(x.ShiftsCompleted); bw.Write(x.MealsEaten); bw.Write(x.HypothermiaEpisodes); bw.Write(x.PurgesCompleted);
            bw.Write((byte)x.Thought0); bw.Write((byte)x.Thought1); bw.Write((byte)x.Thought2); bw.Write((byte)x.Thought3);
            bw.Write(x.ThoughtTick0); bw.Write(x.ThoughtTick1); bw.Write(x.ThoughtTick2); bw.Write(x.ThoughtTick3);
            bw.Write(x.ThoughtCursor); bw.Write(x.LastThoughtTick);
        });

        ClimateState cl = world.Climate;
        w.Write(cl.AutoScheduleEnabled);
        w.Write(cl.ManualTempOverride);
        w.Write((byte)cl.CurrentTier);
        w.Write(cl.OpticalVisibility);
        w.Write(cl.SnowfallRate);
        w.Write(cl.RevealedForecastShifts);
        w.Write(cl.BlizzardWarningActive);
        w.Write(cl.HoursUntilBlizzard);
        w.Write(cl.HasOperationalRadar);

        w.Write(world.DistrictPolicies.Length);
        for (int i = 0; i < world.DistrictPolicies.Length; i++)
        {
            ref readonly DistrictPolicy p = ref world.DistrictPolicies[i];
            w.Write(p.DistrictId);
            w.Write((byte)p.BlizzardProtocol);
            w.Write((byte)p.DefaultLogisticsPriority);
            w.Write((byte)p.RuinPolicy);
            w.Write((byte)p.SecurityState);
            w.Write(p.AutoPurgeTriggered);
        }

        CityEconomyState e = world.Economy;
        w.Write(e.Steel); w.Write(e.CrudeOil); w.Write(e.CommonDieselStored); w.Write(e.AdditiveDieselStored);
        w.Write(e.RawFood); w.Write(e.HotMeals); w.Write(e.Chemicals); w.Write(e.AdditiveReservePool);
        w.Write(e.TotalDieselProduced); w.Write(e.TotalDieselConsumed); w.Write(e.TotalSteelProduced);
        w.Write(e.TotalChemicalsProduced); w.Write(e.TotalAdditiveProduced);
        w.Write(e.TotalMealsServed); w.Write(e.TotalTilesPlowed); w.Write(e.TotalDelayedShiftEvents);
        w.Write(e.TotalHospitalCures); w.Write(e.TotalEngineerPurges); w.Write(e.TotalTrainedSpecialists);
        w.Write(e.AvgMorale); w.Write(e.AvgRoadSnowDepth);
        w.Write(e.HypothermiaCount); w.Write(e.StarvedBuildingsCount); w.Write(e.ActiveSnowplows);
        w.Write(e.GelifiedPipesCount); w.Write(e.GelifiedVehiclesCount); w.Write(e.HospitalizedCount); w.Write(e.DoubleShiftRefusalsCount);
        w.Write(e.WorkerCount); w.Write(e.EngineerCount); w.Write(e.DriverCount); w.Write(e.SoldierCount);
        w.Write((sbyte)e.TrendSteel); w.Write((sbyte)e.TrendDiesel); w.Write((sbyte)e.TrendFood); w.Write((sbyte)e.TrendChemicals);
        if (isV2)
        {
            w.Write(e.PrevSteel); w.Write(e.PrevDiesel); w.Write(e.PrevFood); w.Write(e.PrevChemicals); w.Write(e.PrevAmmo);
        }
        w.Write(e.AlertCount);
        for (int i = 0; i < e.AlertCount; i++)
        {
            w.Write((byte)e.Alerts[i].Severity);
            w.Write((byte)e.Alerts[i].Kind);
            w.Write(e.Alerts[i].TargetEntityRaw);
            w.Write(e.Alerts[i].Value);
        }
        for (int i = 0; i < e.ThoughtHistogram.Length; i++)
        {
            w.Write(e.ThoughtHistogram[i]);
        }

        WritePool(w, world.Rubbles, static (BinaryWriter bw, ref readonly RubbleComponent x) =>
        {
            bw.Write(x.OriginalDefId); bw.Write((byte)x.Destiny); bw.Write(x.ClearProgress);
            bw.Write(x.RebuildProgress); bw.Write(x.SalvageSteel); bw.Write((byte)x.Priority);
        });
        WritePool(w, world.ChemicalFires, static (BinaryWriter bw, ref readonly ChemicalFireComponent x) =>
        {
            bw.Write(x.RemainingSeconds); bw.Write(x.InitialSeconds); bw.Write(x.RadiusTiles);
            bw.Write(x.SmokeRadiusTiles); bw.Write(x.HeatOutput); bw.Write(x.SourceDieselVolume);
        });
        WritePool(w, world.CombatUnits, static (BinaryWriter bw, ref readonly CombatUnitComponent x) =>
        {
            bw.Write(x.FactionId); bw.Write(x.IsMilitarySelectable); bw.Write(x.ControlGroupMask);
            bw.Write(x.MaxHp); bw.Write(x.CurrentHp); bw.Write(x.AttackDamage); bw.Write(x.AttackRange);
            bw.Write(x.AttackCooldown); bw.Write(x.CooldownTimer); bw.Write(x.Ammo); bw.Write(x.MaxAmmo);
            bw.Write(x.FrontFatigue); bw.Write(x.MoveOrderX); bw.Write(x.MoveOrderY); bw.Write(x.HasMoveOrder);
            bw.Write(x.TargetEntity.Raw); bw.Write(x.InCover); bw.Write(x.IsSelected);
            bw.Write(x.IsRaiderLooting); bw.Write(x.LootedDiesel); bw.Write(x.LootedSteel);
        });
        WritePool(w, world.DualFactories, static (BinaryWriter bw, ref readonly DualFactoryComponent x) =>
        {
            bw.Write(x.MilitaryMode); bw.Write(x.IsRetooling); bw.Write(x.RetoolProgress); bw.Write(x.ProductionProgress);
        });
        w.Write(e.Ammo); w.Write(e.TotalAmmoProduced); w.Write((sbyte)e.TrendAmmo);
        w.Write(e.ActiveFiresCount); w.Write(e.ActiveRuinsCount); w.Write(e.ActiveRaidersCount);
        w.Write(e.MilitiaCount); w.Write(e.LocalAlarmActiveCount);
        w.Write(world.Milestones.SurvivedFirstBlizzard);
        w.Write(world.Milestones.RepelledFirstNomadRaid);
        w.Write(world.Milestones.RebuiltFromBlueprint);
        w.Write(world.Milestones.ZeroSoftlockVerified);
        w.Write(world.Milestones.FirstRaidSpawned);
        w.Write(world.Milestones.TotalRaidersDestroyed);
        w.Write(world.Milestones.TotalBuildingsDestroyed);
        w.Write(world.Milestones.TotalBuildingsRebuilt);
        w.Write(world.Milestones.TotalRuinsCannibalized);
        w.Write(world.Milestones.TotalRuinsFortified);
        w.Write(world.Milestones.TotalChemicalFires);
    }

    private static void ReadCoreAndM1ToM3Body(BinaryReader r, SimulationWorld world, bool isV2)
    {
        ReadPool(r, world, world.Transforms, 17, static br =>
        {
            float px = ReadFiniteCoord(br);
            float py = ReadFiniteCoord(br);
            float cx = ReadFiniteCoord(br);
            float cy = ReadFiniteCoord(br);
            return new SimTransform2D { PrevX = px, PrevY = py, CurrX = cx, CurrY = cy, RotationStep45 = br.ReadByte() };
        });

        if (isV2)
        {
            ReadPool(r, world, world.Buildings, 21, static br =>
            {
                ushort defId = br.ReadUInt16();
                if (defId != (ushort)VisualKind.BuildingRuined && defId != (ushort)VisualKind.BuildingExpeditionCore && defId != (ushort)VisualKind.BuildingRivalOutpost && !BuildingCatalog.IsValidBuildingKind(defId))
                    throw new InvalidDataException($"Invalid Building.DefId {defId}.");
                int dist = br.ReadInt32();
                byte fac = br.ReadByte();
                if (dist < 0 || dist >= 8) throw new InvalidDataException($"Invalid building DistrictId {dist}.");
                if (fac > 3) throw new InvalidDataException($"Invalid building FactionId {fac}.");
                BuildingFlags flags = (BuildingFlags)br.ReadByte();
                float curHp = ReadNonNegFloat(br, "Building.CurrentHp");
                float maxHp = ReadNonNegFloat(br, "Building.MaxHp");
                if (curHp > maxHp + 0.01f) throw new InvalidDataException($"Invalid Building HP {curHp}>{maxHp}.");
                byte band = br.ReadByte();
                if (band > (byte)IntegrityBand.Intact) throw new InvalidDataException($"Invalid Building.Band {band}.");
                return new BuildingComponent
                {
                    DefId = defId, DistrictId = dist, FactionId = fac, Flags = flags,
                    CurrentHp = curHp, MaxHp = maxHp, Band = (IntegrityBand)band,
                    OutputBuffer = ReadNonNegFloat(br, "Building.OutputBuffer"),
                };
            });
        }
        else
        {
            ReadPool(r, world, world.Buildings, 17, static br =>
            {
                ushort defId = br.ReadUInt16();
                if (defId != (ushort)VisualKind.BuildingRuined && defId != (ushort)VisualKind.BuildingExpeditionCore && defId != (ushort)VisualKind.BuildingRivalOutpost && !BuildingCatalog.IsValidBuildingKind(defId))
                    throw new InvalidDataException($"Invalid v1 Building.DefId {defId}.");
                int dist = br.ReadInt32();
                byte fac = br.ReadByte();
                if (dist < 0 || dist >= 8) throw new InvalidDataException($"Invalid building DistrictId {dist}.");
                if (fac > 3) throw new InvalidDataException($"Invalid building FactionId {fac}.");
                BuildingFlags flags = (BuildingFlags)br.ReadByte();
                float curHp = ReadNonNegFloat(br, "Building.CurrentHp");
                float maxHp = ReadNonNegFloat(br, "Building.MaxHp");
                byte band = br.ReadByte();
                if (curHp > maxHp + 0.01f || band > (byte)IntegrityBand.Intact) throw new InvalidDataException($"Invalid v1 Building HP/band.");
                return new BuildingComponent
                {
                    DefId = defId, DistrictId = dist, FactionId = fac, Flags = flags,
                    CurrentHp = curHp, MaxHp = maxHp, Band = (IntegrityBand)band,
                };
            });
        }

        ReadPool(r, world, world.HeatEmitters, 9, static br =>
        {
            float heat = ReadNonNegFloat(br, "HeatEmitter.HeatOutput");
            int rad = br.ReadInt32();
            byte act = br.ReadByte();
            if (rad < 0 || rad > 64 || act > 1) throw new InvalidDataException($"Invalid HeatEmitter r={rad} act={act}.");
            return new HeatEmitterComponent { HeatOutput = heat, RadiusTiles = rad, Active = act };
        });
        ReadPool(r, world, world.Citizens, 26, static br =>
        {
            byte cls = br.ReadByte();
            byte mil = br.ReadByte();
            if (cls > (byte)CitizenClass.Soldier || mil > 1) throw new InvalidDataException($"Invalid Citizen cls={cls} mil={mil}.");
            return new CitizenComponent
            {
                Class = (CitizenClass)cls, IsMilitia = mil,
                BodyTemp = ReadFiniteFloat(br), Hunger = ReadNonNegFloat(br, "Citizen.Hunger"),
                Health = ReadNonNegFloat(br, "Citizen.Health"), Morale = ReadNonNegFloat(br, "Citizen.Morale"),
                VelX = ReadFiniteFloat(br), VelY = ReadFiniteFloat(br),
            };
        });

        ReadPool(r, world, world.DieselReservoirs, 17, static br =>
        {
            float cur = ReadFiniteFloat(br);
            float max = ReadFiniteFloat(br);
            byte fld = br.ReadByte();
            float cps = ReadFiniteFloat(br);
            float cd = ReadFiniteFloat(br);
            if (cur < 0f || max < 0f || cur > max + 0.01f || cps < 0f || cd < 0f || fld > (byte)FluidType.AdditiveDiesel)
                throw new InvalidDataException($"Invalid DieselReservoir cur={cur} max={max} fld={fld}.");
            return new DieselReservoir
            {
                CurrentVolume = cur, MaxVolume = max, Fluid = (FluidType)fld,
                ConsumptionPerSecond = cps, CountdownSeconds = cd,
            };
        });
        ReadPool(r, world, world.ShiftSchedules, 12, static br =>
        {
            byte mode = br.ReadByte();
            if (mode is < (byte)ShiftMode.OneShift12h or > (byte)ShiftMode.DoubleShiftEmergency)
                throw new InvalidDataException($"Invalid ShiftMode {mode}.");
            return new ShiftSchedule
            {
                Mode = (ShiftMode)mode, RequiredWorkers = br.ReadByte(), RequiredDrivers = br.ReadByte(), RequiredEngineers = br.ReadByte(),
                PresentWorkers = br.ReadByte(), PresentDrivers = br.ReadByte(), PresentEngineers = br.ReadByte(),
                DelayedArrivals = br.ReadByte(), FatigueAccumulator = ReadFiniteFloat(br),
            };
        });
        ReadPool(r, world, world.GreenhouseThermals, 13, static br => new GreenhouseThermal
        {
            InertiaSeconds = ReadNonNegFloat(br, "InertiaSeconds"), MaxInertiaSeconds = ReadNonNegFloat(br, "MaxInertiaSeconds"),
            CropProgress = ReadNonNegFloat(br, "CropProgress"), IsFrozen = ReadBoolByte(br, "IsFrozen"),
        });
        ReadPool(r, world, world.Canteens, 12, static br => new CanteenComponent
        {
            RawFoodBuffer = ReadNonNegFloat(br, "RawFoodBuffer"), HotMealsBuffer = ReadNonNegFloat(br, "HotMealsBuffer"), MaxBuffer = ReadNonNegFloat(br, "MaxBuffer"),
        });
        ReadPool(r, world, world.OilWells, 16, static br => new OilWellComponent
        {
            BaseYieldPerSecond = ReadNonNegFloat(br, "OilWell.BaseYield"), RemainingRichness = ReadNonNegFloat(br, "OilWell.Remaining"),
            InitialRichness = ReadNonNegFloat(br, "OilWell.Initial"), ResidualFloorFraction = ReadNonNegFloat(br, "OilWell.Floor"),
        });
        ReadPool(r, world, world.Valves, 7, static br =>
        {
            byte pr = br.ReadByte();
            byte op = br.ReadByte();
            byte fl = br.ReadByte();
            if (pr > (byte)LogisticsPriority.Critical || op > 1 || fl > (byte)FluidType.AdditiveDiesel)
                throw new InvalidDataException($"Invalid Valve ({pr},{op},{fl}).");
            return new ValveComponent { Priority = (LogisticsPriority)pr, IsOpen = op, InjectedFluid = (FluidType)fl, SegmentId = br.ReadInt32() };
        });
        ReadPool(r, world, world.PipeNodes, 12, static br =>
        {
            int seg = br.ReadInt32();
            byte fl = br.ReadByte();
            byte ht = br.ReadByte();
            byte gel = br.ReadByte();
            byte fr = br.ReadByte();
            if (fl > (byte)FluidType.AdditiveDiesel || ht > 1 || gel > 1 || fr > 1)
                throw new InvalidDataException($"Invalid PipeNode ({fl},{ht},{gel},{fr}).");
            float thaw = ReadNonNegFloat(br, "PipeNode.ThawProgress");
            if (thaw > 100.01f) throw new InvalidDataException($"Invalid PipeNode ThawProgress {thaw}.");
            return new PipeNodeComponent { SegmentId = seg, CurrentFluid = (FluidType)fl, IsHeated = ht, IsGelified = gel, FlowReduced = fr, ThawProgress = thaw };
        });
        ReadPool(r, world, world.Housings, 2, static br =>
        {
            byte cap = br.ReadByte();
            byte occ = br.ReadByte();
            if (occ > cap) throw new InvalidDataException($"Housing occupied {occ} > capacity {cap}.");
            return new HousingComponent { Capacity = cap, Occupied = occ };
        });

        if (isV2)
        {
            ReadPool(r, world, world.CitizenRoutines, 47, static br => new CitizenRoutineComponent
            {
                HomeEntity = new EntityId(br.ReadUInt32()), WorkplaceEntity = new EntityId(br.ReadUInt32()),
                HospitalEntity = new EntityId(br.ReadUInt32()), PurgeTargetEntity = new EntityId(br.ReadUInt32()),
                HaulTargetEntity = new EntityId(br.ReadUInt32()),
                AssignedShift = (ShiftPhase)br.ReadByte(), Phase = (RoutinePhase)br.ReadByte(), ColdState = (ColdStage)br.ReadByte(),
                ColdResistanceTimer = ReadFiniteFloat(br), ShiftFatigue = ReadFiniteFloat(br), PurgeProgress = ReadFiniteFloat(br),
                CarriedSteel = ReadFiniteFloat(br), CarriedRawFood = ReadFiniteFloat(br), DelayedTicksThisShift = br.ReadInt32(),
            });
        }
        else
        {
            ReadPool(r, world, world.CitizenRoutines, 35, static br => new CitizenRoutineComponent
            {
                HomeEntity = new EntityId(br.ReadUInt32()), WorkplaceEntity = new EntityId(br.ReadUInt32()),
                HospitalEntity = new EntityId(br.ReadUInt32()), PurgeTargetEntity = new EntityId(br.ReadUInt32()),
                AssignedShift = (ShiftPhase)br.ReadByte(), Phase = (RoutinePhase)br.ReadByte(), ColdState = (ColdStage)br.ReadByte(),
                ColdResistanceTimer = ReadFiniteFloat(br), ShiftFatigue = ReadFiniteFloat(br), PurgeProgress = ReadFiniteFloat(br),
                DelayedTicksThisShift = br.ReadInt32(),
            });
        }

        ReadPool(r, world, world.Vehicles, 44, static br =>
        {
            EntityId hg = new(br.ReadUInt32());
            EntityId drv = new(br.ReadUInt32());
            float fuel = ReadNonNegFloat(br, "Vehicle.Fuel");
            float maxF = ReadNonNegFloat(br, "Vehicle.MaxFuel");
            if (fuel > maxF + 0.01f) throw new InvalidDataException($"Invalid Vehicle Fuel {fuel}>{maxF}.");
            return new VehicleComponent
            {
                HomeGarage = hg, DriverEntity = drv,
                Fuel = fuel, MaxFuel = maxF, FuelType = ReadEnumByte(br, (byte)FluidType.AdditiveDiesel, "Vehicle.FuelType") switch { 0 => FluidType.CommonDiesel, _ => FluidType.AdditiveDiesel },
                TargetX = ReadFiniteCoord(br), TargetY = ReadFiniteCoord(br), HasTarget = ReadBoolByte(br, "Vehicle.HasTarget"),
                Active = ReadBoolByte(br, "Vehicle.Active"), TilesCleared = ReadNonNegFloat(br, "TilesCleared"), Speed = ReadNonNegFloat(br, "Vehicle.Speed"),
                EngineState = (ColdCrankState)ReadEnumByte(br, (byte)ColdCrankState.Gelified, "EngineState"), IdleSeconds = ReadNonNegFloat(br, "IdleSeconds"), ThawProgress = ReadNonNegFloat(br, "ThawProgress"),
            };
        });

        ReadPool(r, world, world.ChemicalPlants, 16, static br => new ChemicalPlantComponent
        {
            BaseYieldPerSecond = ReadNonNegFloat(br, "ChemPlant.BaseYield"), RemainingRichness = ReadNonNegFloat(br, "ChemPlant.Remaining"),
            InitialRichness = ReadNonNegFloat(br, "ChemPlant.Initial"), ResidualFloorFraction = ReadNonNegFloat(br, "ChemPlant.Floor"),
        });
        ReadPool(r, world, world.Hospitals, 7, static br =>
        {
            byte cap = br.ReadByte();
            byte occ = br.ReadByte();
            byte heated = ReadBoolByte(br, "Hospital.IsHeated");
            int tc = br.ReadInt32();
            if (occ > cap || tc < 0) throw new InvalidDataException($"Invalid Hospital occ={occ} cap={cap} treated={tc}.");
            return new HospitalComponent { BedCapacity = cap, OccupiedBeds = occ, IsHeated = heated, TreatedCount = tc };
        });
        ReadPool(r, world, world.TrainingCenters, 18, static br =>
        {
            byte clsRaw = br.ReadByte();
            float prog = ReadFiniteFloat(br);
            float dur = ReadFiniteFloat(br);
            byte hi = br.ReadByte();
            if (clsRaw > (byte)CitizenClass.Soldier || hi > 1 || dur <= 0.01f || dur > 10_000f || prog < 0f)
                throw new InvalidDataException($"Invalid TrainingCenter cls={clsRaw} dur={dur}.");
            return new TrainingCenterComponent
            {
                TargetClass = (CitizenClass)clsRaw, Progress = prog, TrainDurationSeconds = dur,
                HasInstructor = hi, TrainedCount = br.ReadInt32(), TraineeEntity = new EntityId(br.ReadUInt32()),
            };
        });
        ReadPool(r, world, world.CitizenProfiles, 90, static br => new CitizenProfileComponent
        {
            NameSeed = br.ReadUInt32(), AgeYears = br.ReadByte(), Traits = (CitizenTraitFlags)br.ReadUInt16(),
            ColdToleranceMult = ReadFiniteFloat(br), HungerRateMult = ReadFiniteFloat(br),
            FatigueRateMult = ReadFiniteFloat(br), MoraleRefusalFloor = ReadFiniteFloat(br),
            RefusingDoubleShift = br.ReadByte(), RecoveringFromHospital = br.ReadByte(), RecoveryTimer = ReadFiniteFloat(br),
            ShiftsCompleted = br.ReadInt32(), MealsEaten = br.ReadInt32(), HypothermiaEpisodes = br.ReadInt32(), PurgesCompleted = br.ReadInt32(),
            Thought0 = (CitizenThoughtKind)br.ReadByte(), Thought1 = (CitizenThoughtKind)br.ReadByte(),
            Thought2 = (CitizenThoughtKind)br.ReadByte(), Thought3 = (CitizenThoughtKind)br.ReadByte(),
            ThoughtTick0 = br.ReadInt64(), ThoughtTick1 = br.ReadInt64(), ThoughtTick2 = br.ReadInt64(), ThoughtTick3 = br.ReadInt64(),
            ThoughtCursor = br.ReadByte(), LastThoughtTick = br.ReadInt64(),
        });

        EnsureRemainingBytes(r, 21 + 4);
        ClimateState cl = world.Climate;
        cl.AutoScheduleEnabled = ReadBoolByte(r, "AutoScheduleEnabled");
        cl.ManualTempOverride = ReadBoolByte(r, "ManualTempOverride");
        cl.CurrentTier = (ThermalTier)ReadEnumByte(r, (byte)ThermalTier.Whiteout, "CurrentTier");
        cl.OpticalVisibility = ReadNonNegFloat(r, "OpticalVisibility");
        cl.SnowfallRate = ReadNonNegFloat(r, "SnowfallRate");
        cl.RevealedForecastShifts = r.ReadInt32();
        cl.BlizzardWarningActive = ReadBoolByte(r, "BlizzardWarningActive");
        cl.HoursUntilBlizzard = r.ReadInt32();
        cl.HasOperationalRadar = ReadBoolByte(r, "HasOperationalRadar");

        int pLen = r.ReadInt32();
        if (pLen < 0 || pLen > world.DistrictPolicies.Length)
        {
            throw new InvalidDataException($"Invalid DistrictPolicies length {pLen}.");
        }
        EnsureRemainingBytes(r, (long)pLen * 9L);
        for (int i = 0; i < pLen; i++)
        {
            int distId = r.ReadInt32();
            if (distId < 0 || distId >= 8)
            {
                throw new InvalidDataException($"Invalid DistrictPolicy DistrictId {distId}.");
            }
            byte bp = r.ReadByte();
            byte lp = r.ReadByte();
            byte rp = r.ReadByte();
            byte ss = r.ReadByte();
            byte ap = r.ReadByte();
            if (bp > (byte)BlizzardProtocol.AutoInjectAdditive || lp > (byte)LogisticsPriority.Critical ||
                rp > (byte)RuinPolicy.AutoFortify || ss > (byte)DistrictSecurityState.Evacuate)
            {
                throw new InvalidDataException($"Invalid DistrictPolicy enum bytes ({bp},{lp},{rp},{ss}).");
            }
            DistrictPolicy p = new()
            {
                DistrictId = distId,
                BlizzardProtocol = (BlizzardProtocol)bp,
                DefaultLogisticsPriority = (LogisticsPriority)lp,
                RuinPolicy = (RuinPolicy)rp,
                SecurityState = (DistrictSecurityState)ss,
                AutoPurgeTriggered = ap,
            };
            if (i < world.DistrictPolicies.Length)
            {
                world.DistrictPolicies[i] = p;
            }
        }

        EnsureRemainingBytes(r, (13 * 4) + (6 * 4) + (2 * 4) + (11 * 4) + 4 + 4);
        CityEconomyState e = world.Economy;
        e.Steel = ReadFiniteFloat(r); e.CrudeOil = ReadFiniteFloat(r);
        e.CommonDieselStored = ReadNonNegFloat(r, "CommonDieselStored"); e.AdditiveDieselStored = ReadNonNegFloat(r, "AdditiveDieselStored");
        e.RawFood = ReadNonNegFloat(r, "RawFood"); e.HotMeals = ReadNonNegFloat(r, "HotMeals");
        e.Chemicals = ReadNonNegFloat(r, "Chemicals"); e.AdditiveReservePool = ReadNonNegFloat(r, "AdditiveReservePool");
        if (e.Steel < 0f || e.CrudeOil < 0f)
            throw new InvalidDataException("Negative economy stockpile in save.");
        e.TotalDieselProduced = ReadFiniteFloat(r); e.TotalDieselConsumed = ReadFiniteFloat(r);
        e.TotalSteelProduced = ReadFiniteFloat(r); e.TotalChemicalsProduced = ReadFiniteFloat(r);
        e.TotalAdditiveProduced = ReadFiniteFloat(r);
        e.TotalMealsServed = r.ReadInt32(); e.TotalTilesPlowed = r.ReadInt32(); e.TotalDelayedShiftEvents = r.ReadInt32();
        e.TotalHospitalCures = r.ReadInt32(); e.TotalEngineerPurges = r.ReadInt32(); e.TotalTrainedSpecialists = r.ReadInt32();
        e.AvgMorale = ReadFiniteFloat(r); e.AvgRoadSnowDepth = ReadFiniteFloat(r);
        e.HypothermiaCount = r.ReadInt32(); e.StarvedBuildingsCount = r.ReadInt32(); e.ActiveSnowplows = r.ReadInt32();
        e.GelifiedPipesCount = r.ReadInt32(); e.GelifiedVehiclesCount = r.ReadInt32(); e.HospitalizedCount = r.ReadInt32();
        e.DoubleShiftRefusalsCount = r.ReadInt32(); e.WorkerCount = r.ReadInt32(); e.EngineerCount = r.ReadInt32();
        e.DriverCount = r.ReadInt32(); e.SoldierCount = r.ReadInt32();
        e.TrendSteel = r.ReadSByte(); e.TrendDiesel = r.ReadSByte(); e.TrendFood = r.ReadSByte(); e.TrendChemicals = r.ReadSByte();
        if (isV2)
        {
            EnsureRemainingBytes(r, 20 + 4);
            e.PrevSteel = ReadFiniteFloat(r); e.PrevDiesel = ReadFiniteFloat(r);
            e.PrevFood = ReadFiniteFloat(r); e.PrevChemicals = ReadFiniteFloat(r);
            e.PrevAmmo = ReadFiniteFloat(r);
        }
        e.PrevAdditive = e.AdditiveDieselStored;
        e.TrendAdditive = 0;

        int alertCount = r.ReadInt32();
        if (alertCount < 0 || alertCount > MaxAlerts || alertCount > e.Alerts.Length)
        {
            throw new InvalidDataException($"Invalid AlertCount {alertCount}.");
        }
        EnsureRemainingBytes(r, (long)alertCount * 10L + (long)e.ThoughtHistogram.Length * 4L);
        e.AlertCount = alertCount;
        for (int i = 0; i < alertCount; i++)
        {
            byte sev = ReadEnumByte(r, (byte)AlertSeverity.Critical, "Alert.Severity");
            byte kind = ReadEnumByte(r, (byte)AlertKind.WorkerStrike, "Alert.Kind");
            e.Alerts[i] = new AlertEntry
            {
                Severity = (AlertSeverity)sev,
                Kind = (AlertKind)kind,
                TargetEntityRaw = r.ReadUInt32(),
                Value = ReadFiniteFloat(r),
            };
        }
        for (int i = 0; i < e.ThoughtHistogram.Length; i++)
        {
            e.ThoughtHistogram[i] = r.ReadInt32();
        }

        ReadPool(r, world, world.Rubbles, 16, static br => new RubbleComponent
        {
            OriginalDefId = br.ReadUInt16(), Destiny = (RuinDestiny)br.ReadByte(), ClearProgress = ReadFiniteFloat(br),
            RebuildProgress = ReadFiniteFloat(br), SalvageSteel = ReadFiniteFloat(br), Priority = (LogisticsPriority)br.ReadByte(),
        });
        ReadPool(r, world, world.ChemicalFires, 24, static br =>
        {
            float rem = ReadFiniteFloat(br);
            float init = ReadFiniteFloat(br);
            int rad = br.ReadInt32();
            int smokeRad = br.ReadInt32();
            if (rad < 0 || rad > 32 || smokeRad < 0 || smokeRad > 32)
            {
                throw new InvalidDataException($"Invalid ChemicalFire radius r={rad} smoke={smokeRad}.");
            }
            return new ChemicalFireComponent
            {
                RemainingSeconds = rem, InitialSeconds = init, RadiusTiles = rad,
                SmokeRadiusTiles = smokeRad, HeatOutput = ReadFiniteFloat(br), SourceDieselVolume = ReadFiniteFloat(br),
            };
        });
        ReadPool(r, world, world.CombatUnits, 64, static br =>
        {
            byte fac = br.ReadByte();
            if (fac > 3) throw new InvalidDataException($"Invalid CombatUnit FactionId {fac}.");
            return new CombatUnitComponent
            {
                FactionId = fac, IsMilitarySelectable = br.ReadByte(), ControlGroupMask = br.ReadUInt16(),
                MaxHp = ReadFiniteFloat(br), CurrentHp = ReadFiniteFloat(br), AttackDamage = ReadFiniteFloat(br),
                AttackRange = ReadFiniteFloat(br), AttackCooldown = ReadFiniteFloat(br), CooldownTimer = ReadFiniteFloat(br),
                Ammo = ReadFiniteFloat(br), MaxAmmo = ReadFiniteFloat(br), FrontFatigue = ReadFiniteFloat(br),
                MoveOrderX = ReadFiniteFloat(br), MoveOrderY = ReadFiniteFloat(br), HasMoveOrder = br.ReadByte(),
                TargetEntity = new EntityId(br.ReadUInt32()), InCover = br.ReadByte(), IsSelected = br.ReadByte(),
                IsRaiderLooting = br.ReadByte(), LootedDiesel = ReadFiniteFloat(br), LootedSteel = ReadFiniteFloat(br),
            };
        });
        ReadPool(r, world, world.DualFactories, 10, static br => new DualFactoryComponent
        {
            MilitaryMode = ReadBoolByte(br, "DualFactory.MilitaryMode"), IsRetooling = ReadBoolByte(br, "DualFactory.IsRetooling"),
            RetoolProgress = ReadNonNegFloat(br, "RetoolProgress"), ProductionProgress = ReadNonNegFloat(br, "ProductionProgress"),
        });

        EnsureRemainingBytes(r, 9 + 20 + 29);
        e.Ammo = ReadNonNegFloat(r, "Ammo"); e.TotalAmmoProduced = ReadNonNegFloat(r, "TotalAmmoProduced"); e.TrendAmmo = r.ReadSByte();
        e.ActiveFiresCount = r.ReadInt32(); e.ActiveRuinsCount = r.ReadInt32(); e.ActiveRaidersCount = r.ReadInt32();
        e.MilitiaCount = r.ReadInt32(); e.LocalAlarmActiveCount = r.ReadInt32();
        world.Milestones = new StrategicMilestonesState
        {
            SurvivedFirstBlizzard = r.ReadByte(),
            RepelledFirstNomadRaid = r.ReadByte(),
            RebuiltFromBlueprint = r.ReadByte(),
            ZeroSoftlockVerified = r.ReadByte(),
            FirstRaidSpawned = r.ReadByte(),
            TotalRaidersDestroyed = r.ReadInt32(),
            TotalBuildingsDestroyed = r.ReadInt32(),
            TotalBuildingsRebuilt = r.ReadInt32(),
            TotalRuinsCannibalized = r.ReadInt32(),
            TotalRuinsFortified = r.ReadInt32(),
            TotalChemicalFires = r.ReadInt32(),
        };
    }

    private static void WriteM5Section(BinaryWriter w, SimulationWorld world)
    {
        w.Write(M5Tag);
        w.Write(world.M5Milestones.ArmoredTrainOperational);
        w.Write(world.M5Milestones.RailSabotageHaltedTrain);
        w.Write(world.M5Milestones.ArtilleryRadarSalvoFired);
        w.Write(world.M5Milestones.DiplomacyDealDelivered);
        w.Write(world.M5Milestones.RivalOutpostCapturedIntact);
        w.Write(world.M5Milestones.RivalVsRivalSkirmishObserved);
        w.Write(world.M5Milestones.TotalRefugeesAbsorbed);
        w.Write(world.M5Milestones.TotalDiplomaticDeals);
        w.Write(world.M5Milestones.TotalArtillerySalvos);
        w.Write(world.M5Milestones.TotalTrainsHalted);
        for (int f = 0; f < 4; f++)
        {
            ref readonly FactionDiplomacyState fd = ref world.FactionDiplomacy[f];
            w.Write((byte)fd.Faction); w.Write((byte)fd.Status); w.Write(fd.TruceRemainingSeconds);
            w.Write(fd.DealsCompleted); w.Write(fd.Standing); w.Write(fd.OutpostEntity.Raw);
        }
        WritePool(w, world.M5UnitKinds, static (BinaryWriter bw, ref readonly M5UnitKindComponent x) =>
        {
            bw.Write((ushort)x.Kind); bw.Write((byte)x.Faction);
        });
        WritePool(w, world.ArmoredTrains, static (BinaryWriter bw, ref readonly ArmoredTrainComponent x) =>
        {
            bw.Write(x.FactionId); bw.Write(x.RailMinX); bw.Write(x.RailMaxX); bw.Write(x.RailY);
            bw.Write((sbyte)x.Direction); bw.Write(x.HaltedByBrokenRail); bw.Write(x.HaltedRailTileX);
            bw.Write(x.CargoSteel); bw.Write(x.CargoDiesel); bw.Write(x.IsIncendiary);
        });
        WritePool(w, world.Artilleries, static (BinaryWriter bw, ref readonly ArtilleryComponent x) =>
        {
            bw.Write(x.FactionId); bw.Write(x.FireOnRadarBlip); bw.Write(x.DispersionRadius);
            bw.Write(x.AmmoPerSalvo); bw.Write(x.SalvoCooldown); bw.Write(x.SalvoTimer);
            bw.Write(x.TotalSalvosFired); bw.Write(x.TotalBlindBlipSalvos);
        });
        WritePool(w, world.DiplomaticConvoys, static (BinaryWriter bw, ref readonly DiplomaticConvoyComponent x) =>
        {
            bw.Write((byte)x.TargetFaction); bw.Write(x.ActionKind); bw.Write(x.PayloadSteel);
            bw.Write(x.PayloadDiesel); bw.Write(x.PayloadChemicals); bw.Write(x.TargetX);
            bw.Write(x.TargetY); bw.Write(x.Delivered);
        });
    }

    private static void ReadM5Section(BinaryReader r, SimulationWorld world)
    {
        EnsureRemainingBytes(r, 4 + 22 + (4 * 18));
        uint tag = r.ReadUInt32();
        if (tag != M5Tag) throw new InvalidDataException("Missing CCM5 footer tag.");

        world.M5Milestones = new M5MilestonesState
        {
            ArmoredTrainOperational = r.ReadByte(),
            RailSabotageHaltedTrain = r.ReadByte(),
            ArtilleryRadarSalvoFired = r.ReadByte(),
            DiplomacyDealDelivered = r.ReadByte(),
            RivalOutpostCapturedIntact = r.ReadByte(),
            RivalVsRivalSkirmishObserved = r.ReadByte(),
            TotalRefugeesAbsorbed = r.ReadInt32(),
            TotalDiplomaticDeals = r.ReadInt32(),
            TotalArtillerySalvos = r.ReadInt32(),
            TotalTrainsHalted = r.ReadInt32(),
        };
        for (int f = 0; f < 4; f++)
        {
            byte fac = r.ReadByte();
            byte st = r.ReadByte();
            if (fac > 3 || st > (byte)DiplomacyStatus.Subjugated)
                throw new InvalidDataException($"Invalid FactionDiplomacy ({fac},{st}).");
            world.FactionDiplomacy[f] = new FactionDiplomacyState
            {
                Faction = (RivalFactionId)fac,
                Status = (DiplomacyStatus)st,
                TruceRemainingSeconds = ReadFiniteFloat(r),
                DealsCompleted = r.ReadInt32(),
                Standing = r.ReadInt32(),
                OutpostEntity = new EntityId(r.ReadUInt32()),
            };
        }
        ReadPool(r, world, world.M5UnitKinds, 3, static br =>
        {
            ushort kind = br.ReadUInt16();
            byte fac = br.ReadByte();
            if (fac > 3) throw new InvalidDataException($"Invalid M5UnitKind Faction {fac}.");
            return new M5UnitKindComponent { Kind = (VisualKind)kind, Faction = (RivalFactionId)fac };
        });
        ReadPool(r, world, world.ArmoredTrains, 28, static br =>
        {
            byte fac = br.ReadByte();
            if (fac > 3) throw new InvalidDataException($"Invalid ArmoredTrain FactionId {fac}.");
            float rMin = ReadFiniteCoord(br);
            float rMax = ReadFiniteCoord(br);
            if (rMin > rMax) throw new InvalidDataException($"Invalid ArmoredTrain rail bounds {rMin}>{rMax}.");
            int railY = br.ReadInt32();
            sbyte dir = br.ReadSByte();
            if (dir < -1 || dir > 1) throw new InvalidDataException($"Invalid ArmoredTrain Direction {dir}.");
            byte halted = ReadBoolByte(br, "ArmoredTrain.Halted");
            int haltedX = br.ReadInt32();
            float cSteel = ReadNonNegFloat(br, "ArmoredTrain.CargoSteel");
            float cDiesel = ReadNonNegFloat(br, "ArmoredTrain.CargoDiesel");
            byte inc = ReadBoolByte(br, "ArmoredTrain.IsIncendiary");
            return new ArmoredTrainComponent
            {
                FactionId = fac, RailMinX = rMin, RailMaxX = rMax, RailY = railY,
                Direction = dir, HaltedByBrokenRail = halted, HaltedRailTileX = haltedX,
                CargoSteel = cSteel, CargoDiesel = cDiesel, IsIncendiary = inc,
            };
        });
        ReadPool(r, world, world.Artilleries, 26, static br =>
        {
            byte fac = br.ReadByte();
            if (fac > 3) throw new InvalidDataException($"Invalid Artillery FactionId {fac}.");
            return new ArtilleryComponent
            {
                FactionId = fac, FireOnRadarBlip = ReadBoolByte(br, "Artillery.FireOnRadarBlip"), DispersionRadius = ReadNonNegFloat(br, "Artillery.Dispersion"),
                AmmoPerSalvo = ReadNonNegFloat(br, "Artillery.AmmoPerSalvo"), SalvoCooldown = ReadNonNegFloat(br, "Artillery.SalvoCooldown"), SalvoTimer = ReadNonNegFloat(br, "Artillery.SalvoTimer"),
                TotalSalvosFired = br.ReadInt32(), TotalBlindBlipSalvos = br.ReadInt32(),
            };
        });
        ReadPool(r, world, world.DiplomaticConvoys, 23, static br =>
        {
            byte tf = br.ReadByte();
            if (tf > 3) throw new InvalidDataException($"Invalid DiplomaticConvoy TargetFaction {tf}.");
            byte act = br.ReadByte();
            if (act > 3) throw new InvalidDataException($"Invalid DiplomaticConvoy ActionKind {act}.");
            return new DiplomaticConvoyComponent
            {
                TargetFaction = (RivalFactionId)tf, ActionKind = act, PayloadSteel = ReadNonNegFloat(br, "PayloadSteel"),
                PayloadDiesel = ReadNonNegFloat(br, "PayloadDiesel"), PayloadChemicals = ReadNonNegFloat(br, "PayloadChemicals"),
                TargetX = ReadFiniteCoord(br), TargetY = ReadFiniteCoord(br), Delivered = ReadBoolByte(br, "Convoy.Delivered"),
            };
        });
    }

    private static void WriteRleBytes(BinaryWriter w, ReadOnlySpan<byte> src)
    {
        int i = 0;
        int len = src.Length;
        while (i < len)
        {
            byte v = src[i];
            int run = 1;
            while (i + run < len && src[i + run] == v && run < 65535)
            {
                run++;
            }

            if (run >= 3)
            {
                if (run <= 129)
                {
                    w.Write((byte)(0x80 + (run - 3)));
                    w.Write(v);
                }
                else
                {
                    w.Write((byte)0xFF);
                    w.Write((ushort)run);
                    w.Write(v);
                }
                i += run;
                continue;
            }

            int lit = 0;
            while (i + lit < len && lit < 128)
            {
                if (i + lit + 2 < len && src[i + lit] == src[i + lit + 1] && src[i + lit] == src[i + lit + 2])
                {
                    break;
                }
                lit++;
            }
            w.Write((byte)(lit - 1));
            w.Write(src.Slice(i, lit));
            i += lit;
        }
    }

    private static void ReadRleBytes(BinaryReader r, Span<byte> dst)
    {
        int pos = 0;
        int len = dst.Length;
        while (pos < len)
        {
            EnsureRemainingBytes(r, 1);
            byte tag = r.ReadByte();
            if (tag <= 0x7F)
            {
                int count = tag + 1;
                if (pos + count > len) throw new InvalidDataException("RLE byte literal overflow.");
                EnsureRemainingBytes(r, count);
                int read = r.Read(dst.Slice(pos, count));
                if (read != count) throw new InvalidDataException("RLE byte literal EOF.");
                pos += count;
            }
            else if (tag <= 0xFE)
            {
                int count = (tag - 0x80) + 3;
                if (pos + count > len) throw new InvalidDataException("RLE byte short-repeat overflow.");
                EnsureRemainingBytes(r, 1);
                byte val = r.ReadByte();
                dst.Slice(pos, count).Fill(val);
                pos += count;
            }
            else
            {
                EnsureRemainingBytes(r, 3);
                ushort count = r.ReadUInt16();
                byte val = r.ReadByte();
                if (count == 0 || pos + count > len) throw new InvalidDataException("RLE byte long-repeat overflow.");
                dst.Slice(pos, count).Fill(val);
                pos += count;
            }
        }
    }

    private static void WriteRleFloats(BinaryWriter w, ReadOnlySpan<float> src)
    {
        int i = 0;
        int len = src.Length;
        while (i < len)
        {
            float v = src[i];
            int bits = BitConverter.SingleToInt32Bits(v);
            int run = 1;
            while (i + run < len && BitConverter.SingleToInt32Bits(src[i + run]) == bits && run < 65535)
            {
                run++;
            }

            if (run >= 2)
            {
                if (run <= 128)
                {
                    w.Write((byte)(0x80 + (run - 2)));
                    w.Write(v);
                }
                else
                {
                    w.Write((byte)0xFF);
                    w.Write((ushort)run);
                    w.Write(v);
                }
                i += run;
                continue;
            }

            int lit = 0;
            while (i + lit < len && lit < 128)
            {
                if (i + lit + 1 < len && BitConverter.SingleToInt32Bits(src[i + lit]) == BitConverter.SingleToInt32Bits(src[i + lit + 1]))
                {
                    break;
                }
                lit++;
            }
            w.Write((byte)(lit - 1));
            for (int k = 0; k < lit; k++)
            {
                w.Write(src[i + k]);
            }
            i += lit;
        }
    }

    private static void ReadRleFloats(BinaryReader r, Span<float> dst)
    {
        int pos = 0;
        int len = dst.Length;
        while (pos < len)
        {
            EnsureRemainingBytes(r, 1);
            byte tag = r.ReadByte();
            if (tag <= 0x7F)
            {
                int count = tag + 1;
                if (pos + count > len) throw new InvalidDataException("RLE float literal overflow.");
                EnsureRemainingBytes(r, (long)count * 4L);
                for (int k = 0; k < count; k++)
                {
                    dst[pos + k] = ReadFiniteFloat(r);
                }
                pos += count;
            }
            else if (tag <= 0xFE)
            {
                int count = (tag - 0x80) + 2;
                if (pos + count > len) throw new InvalidDataException("RLE float short-repeat overflow.");
                EnsureRemainingBytes(r, 4);
                float val = ReadFiniteFloat(r);
                dst.Slice(pos, count).Fill(val);
                pos += count;
            }
            else
            {
                EnsureRemainingBytes(r, 6);
                ushort count = r.ReadUInt16();
                float val = ReadFiniteFloat(r);
                if (count == 0 || pos + count > len) throw new InvalidDataException("RLE float long-repeat overflow.");
                dst.Slice(pos, count).Fill(val);
                pos += count;
            }
        }
    }

    private static void EnsureRemainingBytes(BinaryReader r, long bytes)
    {
        long limit = s_activeBodyEnd > 0 ? Math.Min(r.BaseStream.Length, s_activeBodyEnd) : r.BaseStream.Length;
        long remaining = limit - r.BaseStream.Position;
        if (bytes < 0 || remaining < bytes)
        {
            throw new InvalidDataException($"Truncated save stream (need {bytes} bytes, have {remaining}).");
        }
    }

    private static byte ReadBoolByte(BinaryReader r, string name)
    {
        byte v = r.ReadByte();
        if (v > 1) throw new InvalidDataException($"Invalid bool byte {name}={v}.");
        return v;
    }

    private static byte ReadEnumByte(BinaryReader r, byte maxVal, string name)
    {
        byte v = r.ReadByte();
        if (v > maxVal) throw new InvalidDataException($"Invalid enum byte {name}={v} (max {maxVal}).");
        return v;
    }

    private static float ReadNonNegFloat(BinaryReader r, string name)
    {
        float v = ReadFiniteFloat(r);
        if (v < 0f) throw new InvalidDataException($"Negative float {name}={v}.");
        return v;
    }

    private static float ReadFiniteFloat(BinaryReader r)
    {
        float v = r.ReadSingle();
        if (!float.IsFinite(v))
        {
            throw new InvalidDataException($"Non-finite float in save payload: {v}.");
        }
        return v;
    }

    private static double ReadFiniteDouble(BinaryReader r)
    {
        double v = r.ReadDouble();
        if (!double.IsFinite(v))
        {
            throw new InvalidDataException($"Non-finite double in save payload: {v}.");
        }
        return v;
    }

    private delegate void WriteItem<T>(BinaryWriter w, ref readonly T item);
    private delegate T ReadItem<T>(BinaryReader r);

    private static void WritePool<T>(BinaryWriter w, ComponentPool<T> pool, WriteItem<T> write) where T : unmanaged
    {
        ReadOnlySpan<EntityId> entities = pool.Entities;
        Span<T> data = pool.Data;
        w.Write(entities.Length);
        for (int i = 0; i < entities.Length; i++)
        {
            w.Write(entities[i].Raw);
            write(w, in data[i]);
        }
    }

    private static float ReadFiniteCoord(BinaryReader r)
    {
        float v = ReadFiniteFloat(r);
        if (MathF.Abs(v) > 500_000f)
        {
            throw new InvalidDataException($"Coordinate out of bounds: {v}.");
        }
        return v;
    }

    private static void ValidateCrossPoolInvariants(SimulationWorld world)
    {
        static void RequireTransform<T>(SimulationWorld w, ComponentPool<T> pool, string name) where T : unmanaged
        {
            ReadOnlySpan<EntityId> ents = pool.Entities;
            for (int i = 0; i < ents.Length; i++)
            {
                if (!w.Transforms.Has(ents[i]))
                {
                    throw new InvalidDataException($"Pool {name} entity {ents[i]} missing SimTransform2D.");
                }
            }
        }
        static void RequireBuilding<T>(SimulationWorld w, ComponentPool<T> pool, string name) where T : unmanaged
        {
            ReadOnlySpan<EntityId> ents = pool.Entities;
            for (int i = 0; i < ents.Length; i++)
            {
                if (!w.Buildings.Has(ents[i]))
                {
                    throw new InvalidDataException($"Pool {name} entity {ents[i]} missing BuildingComponent.");
                }
            }
        }

        RequireTransform(world, world.Buildings, "Buildings");
        RequireTransform(world, world.HeatEmitters, "HeatEmitters");
        RequireTransform(world, world.Citizens, "Citizens");
        RequireTransform(world, world.Vehicles, "Vehicles");
        RequireTransform(world, world.Rubbles, "Rubbles");
        RequireTransform(world, world.ChemicalFires, "ChemicalFires");
        RequireTransform(world, world.CombatUnits, "CombatUnits");
        RequireTransform(world, world.CitizenRoutines, "CitizenRoutines");
        RequireTransform(world, world.ArmoredTrains, "ArmoredTrains");
        RequireTransform(world, world.Artilleries, "Artilleries");
        RequireTransform(world, world.DiplomaticConvoys, "DiplomaticConvoys");

        static void RequireCitizen<T>(SimulationWorld w, ComponentPool<T> pool, string name) where T : unmanaged
        {
            ReadOnlySpan<EntityId> ents = pool.Entities;
            for (int i = 0; i < ents.Length; i++)
            {
                if (!w.Citizens.Has(ents[i]))
                    throw new InvalidDataException($"Pool {name} entity {ents[i]} missing CitizenComponent.");
            }
        }
        RequireCitizen(world, world.CitizenRoutines, "CitizenRoutines");
        RequireCitizen(world, world.CitizenProfiles, "CitizenProfiles");

        static void RequirePoolMember<T, U>(ComponentPool<T> pool, ComponentPool<U> req, string name, string reqName) where T : unmanaged where U : unmanaged
        {
            ReadOnlySpan<EntityId> ents = pool.Entities;
            for (int i = 0; i < ents.Length; i++)
            {
                if (!req.Has(ents[i]))
                    throw new InvalidDataException($"Pool {name} entity {ents[i]} missing {reqName}.");
            }
        }
        RequirePoolMember(world.Valves, world.PipeNodes, "Valves", "PipeNodes");
        RequirePoolMember(world.ArmoredTrains, world.Vehicles, "ArmoredTrains", "Vehicles");
        RequirePoolMember(world.Artilleries, world.Vehicles, "Artilleries", "Vehicles");
        RequirePoolMember(world.DiplomaticConvoys, world.Vehicles, "DiplomaticConvoys", "Vehicles");
        RequirePoolMember(world.ArmoredTrains, world.CombatUnits, "ArmoredTrains", "CombatUnits");
        RequirePoolMember(world.Artilleries, world.CombatUnits, "Artilleries", "CombatUnits");
        RequirePoolMember(world.DiplomaticConvoys, world.CombatUnits, "DiplomaticConvoys", "CombatUnits");

        RequireBuilding(world, world.OilWells, "OilWells");
        RequireBuilding(world, world.PipeNodes, "PipeNodes");
        RequireBuilding(world, world.Valves, "Valves");
        RequireBuilding(world, world.DieselReservoirs, "DieselReservoirs");
        RequireBuilding(world, world.Housings, "Housings");
        RequireBuilding(world, world.Hospitals, "Hospitals");
        RequireBuilding(world, world.TrainingCenters, "TrainingCenters");
        RequireBuilding(world, world.Canteens, "Canteens");
        RequireBuilding(world, world.GreenhouseThermals, "GreenhouseThermals");
        RequireBuilding(world, world.ShiftSchedules, "ShiftSchedules");
        RequireBuilding(world, world.ChemicalPlants, "ChemicalPlants");
        RequireBuilding(world, world.DualFactories, "DualFactories");
        RequireBuilding(world, world.Rubbles, "Rubbles");
        RequireTransform(world, world.CitizenProfiles, "CitizenProfiles");
        RequireTransform(world, world.M5UnitKinds, "M5UnitKinds");

        // Validate cross-entity target references & pool membership (either None or alive in expected pool).
        if (world.NomadCampEntity.IsValid && (!world.Entities.IsAlive(world.NomadCampEntity) || !world.Buildings.Has(world.NomadCampEntity)))
            throw new InvalidDataException($"Invalid NomadCampEntity {world.NomadCampEntity}.");
        if (world.QueuedTrainStationEntity.IsValid)
        {
            if (!world.Entities.IsAlive(world.QueuedTrainStationEntity) || !world.Buildings.Has(world.QueuedTrainStationEntity) ||
                world.Buildings.GetRef(world.QueuedTrainStationEntity).DefId != (ushort)VisualKind.BuildingTrainStation ||
                world.Buildings.GetRef(world.QueuedTrainStationEntity).FactionId != 0)
                throw new InvalidDataException($"Invalid QueuedTrainStationEntity {world.QueuedTrainStationEntity}.");
        }
        if (world.QueuedTrainCount > 3 || (world.QueuedTrainCount > 0 && !world.QueuedTrainStationEntity.IsValid))
            throw new InvalidDataException($"Invalid QueuedTrainCount {world.QueuedTrainCount}.");
        if (!float.IsFinite(world.TrainBuildProgress) || world.TrainBuildProgress < 0f)
            throw new InvalidDataException($"Invalid TrainBuildProgress {world.TrainBuildProgress}.");
        for (int f = 0; f < world.FactionDiplomacy.Length; f++)
        {
            EntityId oe = world.FactionDiplomacy[f].OutpostEntity;
            if (oe.IsValid && (!world.Entities.IsAlive(oe) || !world.Buildings.Has(oe)))
                throw new InvalidDataException($"FactionDiplomacy[{f}] invalid OutpostEntity {oe}.");
        }
        ReadOnlySpan<EntityId> rtEnts = world.CitizenRoutines.Entities;
        for (int i = 0; i < rtEnts.Length; i++)
        {
            ref readonly CitizenRoutineComponent rt = ref world.CitizenRoutines.GetRef(rtEnts[i]);
            if (rt.Phase > RoutinePhase.Garrisoned)
                throw new InvalidDataException($"CitizenRoutine {rtEnts[i]} invalid Phase {rt.Phase}.");
            if (rt.HomeEntity.IsValid && (!world.Entities.IsAlive(rt.HomeEntity) || !world.Buildings.Has(rt.HomeEntity)))
                throw new InvalidDataException($"CitizenRoutine {rtEnts[i]} invalid HomeEntity {rt.HomeEntity}.");
            if (rt.WorkplaceEntity.IsValid && (!world.Entities.IsAlive(rt.WorkplaceEntity) || !world.Buildings.Has(rt.WorkplaceEntity)))
                throw new InvalidDataException($"CitizenRoutine {rtEnts[i]} invalid WorkplaceEntity {rt.WorkplaceEntity}.");
            if (rt.HospitalEntity.IsValid && (!world.Entities.IsAlive(rt.HospitalEntity) || !world.Buildings.Has(rt.HospitalEntity)))
                throw new InvalidDataException($"CitizenRoutine {rtEnts[i]} invalid HospitalEntity {rt.HospitalEntity}.");
            if (rt.PurgeTargetEntity.IsValid && (!world.Entities.IsAlive(rt.PurgeTargetEntity) || (!world.PipeNodes.Has(rt.PurgeTargetEntity) && !world.Vehicles.Has(rt.PurgeTargetEntity)) || !world.Transforms.Has(rt.PurgeTargetEntity)))
                throw new InvalidDataException($"CitizenRoutine {rtEnts[i]} invalid PurgeTargetEntity {rt.PurgeTargetEntity}.");
            if (rt.HaulTargetEntity.IsValid && (!world.Entities.IsAlive(rt.HaulTargetEntity) || !world.Buildings.Has(rt.HaulTargetEntity) || !world.Transforms.Has(rt.HaulTargetEntity)))
                throw new InvalidDataException($"CitizenRoutine {rtEnts[i]} invalid HaulTargetEntity {rt.HaulTargetEntity}.");
        }
        ReadOnlySpan<EntityId> vEnts = world.Vehicles.Entities;
        for (int i = 0; i < vEnts.Length; i++)
        {
            ref readonly VehicleComponent v = ref world.Vehicles.GetRef(vEnts[i]);
            if (v.DriverEntity.IsValid && (!world.Entities.IsAlive(v.DriverEntity) || !world.Citizens.Has(v.DriverEntity)))
                throw new InvalidDataException($"Vehicle {vEnts[i]} invalid DriverEntity {v.DriverEntity}.");
            if (v.HomeGarage.IsValid && (!world.Entities.IsAlive(v.HomeGarage) || !world.Buildings.Has(v.HomeGarage)))
                throw new InvalidDataException($"Vehicle {vEnts[i]} invalid HomeGarage {v.HomeGarage}.");
        }
        ReadOnlySpan<EntityId> tcEnts = world.TrainingCenters.Entities;
        for (int i = 0; i < tcEnts.Length; i++)
        {
            EntityId te = world.TrainingCenters.GetRef(tcEnts[i]).TraineeEntity;
            if (te.IsValid && (!world.Entities.IsAlive(te) || !world.Citizens.Has(te)))
                throw new InvalidDataException($"TrainingCenter {tcEnts[i]} invalid TraineeEntity {te}.");
        }
        ReadOnlySpan<EntityId> cuEnts = world.CombatUnits.Entities;
        for (int i = 0; i < cuEnts.Length; i++)
        {
            ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(cuEnts[i]);
            if (cu.TargetEntity.IsValid && (!world.Entities.IsAlive(cu.TargetEntity) || !world.Transforms.Has(cu.TargetEntity)))
                throw new InvalidDataException($"CombatUnit {cuEnts[i]} invalid TargetEntity {cu.TargetEntity}.");
        }
    }

    private static void ReadPool<T>(BinaryReader r, SimulationWorld world, ComponentPool<T> pool, int minRecordBytes, ReadItem<T> read) where T : unmanaged
    {
        EnsureRemainingBytes(r, 4);
        int count = r.ReadInt32();
        if (count < 0 || count > MaxPoolCount)
        {
            throw new InvalidDataException($"Invalid pool count {count}.");
        }
        EnsureRemainingBytes(r, (long)count * (4L + minRecordBytes));
        for (int i = 0; i < count; i++)
        {
            EntityId id = new(r.ReadUInt32());
            if (!world.Entities.IsAlive(id))
            {
                throw new InvalidDataException($"Pool entry references non-alive EntityId {id}.");
            }
            if (pool.Has(id))
            {
                throw new InvalidDataException($"Duplicate EntityId {id} in pool.");
            }
            T val = read(r);
            pool.Add(id, in val);
        }
    }
}
