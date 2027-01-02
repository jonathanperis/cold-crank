using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Text;
using ColdCrank.GdExtension.Platform;
using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Data;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.Snapshots;
using ColdCrank.Simulation.Systems;
using ColdCrank.Simulation.World;

namespace ColdCrank.GdExtension;

internal struct CachedPipeEdge
{
    public EntityId EntA;
    public EntityId EntB;
    public int X0, Z0, Ex, Ez, X1, Z1;
    public byte TrimStart, TrimEnd;
}

internal sealed class SimBridgeState
{
    public SimulationWorld World = new(0xC01DCAFE12345678UL);
    public IPlatformServices Platform = PlatformResolver.SelectDefault();
    public float[] DetailScratch = new float[16 * 256];
    public byte[] PipeVisited = new byte[256];
    public int[] PipeParent = new int[256];
    public int[] PipeBestDist = new int[256];
    public bool Faulted;
    public float LastFrameDt = 1f / 60f;
    public int FrameCounter;
    public bool ColorblindMode;

    // Cached Prim's MST pipe geometry (client-only, rebuilt only on topology / render-rev change)
    public readonly List<CachedPipeEdge> PipeEdges = new(128);
    public int PipeEdgeTopoVer = -1;
    public int PipeEdgeNodeCount = -1;
    public float[] PipeBufCache = [];
    public int PipeBufCount;
    public int PipeBufTopoVer = -1;
    public int PipeBufRenderVer = -1;
    public int PipeBufNodeCount = -1;

    // Reusable FFI scratch buffers (zero per-call heap allocations in hot bridge methods)
    public byte[] SelectableScratch = new byte[512 * 12];
    public readonly float[] RadarScratch = new float[256 * 4];
    public readonly float[] StatusBarScratch = new float[256 * 7];
    public readonly float[] DepositX = new float[32];
    public readonly float[] DepositY = new float[32];
    public readonly float[] DepositKind = new float[32];
    public int DepositCount;
    public int DepositChunkCount = -1;
    public ulong DepositWorldSeed;

    // Building VisualKind count histogram (rebuilt only on BuildingRenderVersion / count change)
    public readonly int[] BldKindCounts = new int[64];
    public int BldKindRev = -1;
    public int BldKindTotal = -1;

    // Smooth visual yaw/walk caches as flat EntityId.Index-indexed generation-tagged arrays (zero Dictionary hashing/pruning)
    public uint[] EntityYawRaw = new uint[2048];
    public float[] EntityYawVal = new float[2048];
    public uint[] EntityAmpRaw = new uint[2048];
    public float[] EntityAmpVal = new float[2048];
    public uint[] TurretYawRaw = new uint[2048];
    public float[] TurretYawVal = new float[2048];

    public void EnsureVisualCacheCapacity(int idx)
    {
        if (idx < EntityYawRaw.Length) return;
        int cap = EntityYawRaw.Length;
        while (cap <= idx) cap *= 2;
        Array.Resize(ref EntityYawRaw, cap);
        Array.Resize(ref EntityYawVal, cap);
        Array.Resize(ref EntityAmpRaw, cap);
        Array.Resize(ref EntityAmpVal, cap);
        Array.Resize(ref TurretYawRaw, cap);
        Array.Resize(ref TurretYawVal, cap);
    }

    public void EnsureBldKindCounts(SimulationWorld world)
    {
        int total = world.Buildings.Count;
        int rev = world.BuildingRenderVersion;
        if (BldKindRev == rev && BldKindTotal == total) return;
        Array.Clear(BldKindCounts, 0, BldKindCounts.Length);
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < total; i++)
        {
            ushort def = buildings[i].DefId;
            if (def < (ushort)BldKindCounts.Length) BldKindCounts[def]++;
        }
        BldKindRev = rev;
        BldKindTotal = total;
    }

    public void ClearClientVisualCaches()
    {
        PipeEdges.Clear();
        PipeEdgeTopoVer = -1;
        PipeEdgeNodeCount = -1;
        PipeBufCount = 0;
        PipeBufTopoVer = -1;
        PipeBufRenderVer = -1;
        PipeBufNodeCount = -1;
        DepositChunkCount = -1;
        BldKindRev = -1;
        BldKindTotal = -1;
        Array.Clear(EntityYawRaw, 0, EntityYawRaw.Length);
        Array.Clear(EntityAmpRaw, 0, EntityAmpRaw.Length);
        Array.Clear(TurretYawRaw, 0, TurretYawRaw.Length);
    }
}

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct GdInstanceBindingCallbacks
{
    public delegate* unmanaged[Cdecl]<void*, void*, void*> CreateCallback;
    public delegate* unmanaged[Cdecl]<void*, void*, void*, void> FreeCallback;
    public delegate* unmanaged[Cdecl]<void*, void*, byte, byte> ReferenceCallback;
}

internal static unsafe class SimBridgeNode
{
    private const int MaxInstances = 64;
    private const int MaxTextureDim = 1024;
    private static readonly object s_slotsLock = new();
    private static readonly SimBridgeState?[] s_slots = new SimBridgeState?[MaxInstances];
    private static readonly uint[] s_slotGen = new uint[MaxInstances];
    private static GdInstanceBindingCallbacks* s_bindingCallbacks;
    private static bool s_registered;
    private static IPlatformServices? s_platformInstance;

    private const int MethodInitDemoWorld = 1;
    private const int MethodInitM0aParityScenario = 2;
    private const int MethodStepRealTime = 3;
    private const int MethodSetSpeed = 4;
    private const int MethodSetAmbientTemp = 5;
    private const int MethodPlaceBuilding = 6;
    private const int MethodToggleDistrictAlarm = 7;
    private const int MethodToggleAdditiveDiesel = 8;
    private const int MethodGetTick = 9;
    private const int MethodGetSpeed = 10;
    private const int MethodGetDayNumber = 11;
    private const int MethodGetShiftPhase = 12;
    private const int MethodGetAmbientTemp = 13;
    private const int MethodGetAliveEntities = 14;
    private const int MethodGetBuildingCount = 15;
    private const int MethodGetCitizenCount = 16;
    private const int MethodGetActiveChunkCount = 17;
    private const int MethodGetInterpolationAlpha = 18;
    private const int MethodGetStateHashHex = 19;
    private const int MethodGetPlatformName = 20;
    private const int MethodGetBuildingMultiMeshBuffer = 21;
    private const int MethodGetCitizenMultiMeshBuffer = 22;
    private const int MethodGetOverlayRgba8 = 23;

    // M1 methods
    private const int MethodInitM1StarterCity = 24;
    private const int MethodPlaceRoad = 25;
    private const int MethodToggleValveOpen = 26;
    private const int MethodCycleValvePriority = 27;
    private const int MethodCycleBuildingShiftMode = 28;
    private const int MethodGetEntityAtTile = 29;
    private const int MethodGetEconomySnapshot = 30;
    private const int MethodGetAlertSummary = 31;
    private const int MethodGetSelectedInspectorText = 32;
    private const int MethodGetClockString = 33;
    private const int MethodGetVehicleMultiMeshBuffer = 34;
    private const int MethodGetSurfaceRgba8 = 35;
    private const int MethodGetVehicleCount = 36;
    private const int MethodCycleValveFluid = 37;
    private const int MethodCanPlaceBuilding = 38;
    private const int MethodGetDetailMultiMeshBuffer = 39;
    private const int MethodGetAlertTargetTile = 40;

    // M2 + RCT individual NPC methods
    private const int MethodInitM2BlizzardCity = 41;
    private const int MethodGetForecastString = 42;
    private const int MethodGetClimateTier = 43;
    private const int MethodGetOpticalVisibility = 44;
    private const int MethodToggleDistrictBlizzardPolicy = 45;
    private const int MethodGetDistrictBlizzardPolicy = 46;
    private const int MethodTriggerEngineerPurge = 47;
    private const int MethodGetSelectableEntityAtWorld = 48;
    private const int MethodGetEntityWorldPos = 49;
    private const int MethodGetCityVoicesSummary = 50;
    private const int MethodFindCitizenWithTopThought = 51;

    // M3 RTS combat, ruins, chemical fires, dual factories, audio & portable save/load
    private const int MethodInitM3SliceCity = 52;
    private const int MethodBoxSelectUnits = 53;
    private const int MethodIssueRtsOrder = 54;
    private const int MethodSetRuinDestiny = 55;
    private const int MethodToggleMilitiaMobilization = 56;
    private const int MethodToggleDualFactoryRetool = 57;
    private const int MethodSpawnNomadRaid = 58;
    private const int MethodCycleDistrictRuinPolicy = 59;
    private const int MethodGetMilestonesSummary = 60;
    private const int MethodDrainAudioEvents = 61;
    private const int MethodSavePortableBytes = 62;
    private const int MethodLoadPortableBytes = 63;
    private const int MethodSaveControlGroup = 64;
    private const int MethodRecallControlGroup = 65;
    private const int MethodGetSelectedCombatCount = 66;
    private const int MethodGetActiveFirePositions = 67;
    private const int MethodApplyLocalizationUtf8 = 68;
    private const int MethodGetEntityKind = 69;

    // M4 Archetype .glb & Articulated MultiMesh buffers
    private const int MethodGetArchetypeMultiMeshBuffer = 70;
    private const int MethodGetArticulatedMultiMeshBuffer = 71;

    // M5 Frontier Warfare, Diplomacy & M6 Platform Achievements
    private const int MethodInitM5FrontierCity = 72;
    private const int MethodIssueDiplomacyAction = 73;
    private const int MethodGetDiplomacySummary = 74;
    private const int MethodGetM5StatusSnapshot = 75;
    private const int MethodGetAchievementsUnlocked = 76;

    // M7 Transient Combat VFX (non-hashed tracers & explosions)
    private const int MethodDrainCombatVfx = 77;

    // M8 Infinite Procedural Frontier & Game Flow
    private const int MethodInitM8InfiniteFrontier = 78;
    private const int MethodStreamFrontierAround = 79;
    private const int MethodGetMatchStatus = 80;
    private const int MethodGetActiveDepositsSummary = 81;
    private const int MethodAcceptEndlessContinue = 82;
    private const int MethodInitSandboxMetropolis = 83;

    // Wave 2A dirty render revisions, raw numeric citizen vitals & screen-space RTS selection
    private const int MethodGetRenderRevisions = 84;
    private const int MethodGetCitizenVitals = 85;
    private const int MethodClearCombatSelection = 86;
    private const int MethodGetSelectableUnitsPacked = 87;
    private const int MethodSelectUnitsPacked = 88;
    // Wave 3 game loop, progression, fleet queues, FoW radar, 3D status pips & districts
    private const int MethodInitExpeditionFirstWhiteout = 89;
    private const int MethodGetPlacementError = 90;
    private const int MethodIsBuildingUnlocked = 91;
    private const int MethodGetOnboardingStatus = 92;
    private const int MethodQueueVehicleProduction = 93;
    private const int MethodToggleVehicleIdleWarm = 94;
    private const int MethodSetSelectedUnitsStance = 95;
    private const int MethodOrderArtilleryFireMission = 96;
    private const int MethodRespondRadioUltimatum = 97;
    private const int MethodSetBuildingDistrict = 98;
    private const int MethodCycleDistrictLogisticsPriority = 99;
    private const int MethodToggleDistrictEvacuate = 100;
    private const int MethodGetDistrictSummary = 101;
    private const int MethodGetRadarContactsPacked = 102;
    private const int MethodGetUnitStatusBarsPacked = 103;
    private const int MethodGetSelectedUnitsSummary = 104;
    // Wave 4 numeric alerts/voices (zero English substring checks) & live catalog cost lookup
    private const int MethodGetAlertEntriesPacked = 105;
    private const int MethodGetBuildingCatalogCost = 106;
    private const int MethodGetTopVoiceCode = 107;
    // Wave 6B hardening, Demolish, Bunker Garrisons, Platform Lifecycle & Colorblind Mode
    private const int MethodIsFaulted = 108;
    private const int MethodGetSeed = 109;
    private const int MethodDemolishBuilding = 110;
    private const int MethodGarrisonBunker = 111;
    private const int MethodUngarrisonBunker = 112;
    private const int MethodTickPlatformCallbacks = 113;
    private const int MethodSyncAchievementUnlocked = 114;
    private const int MethodSetColorblindMode = 115;
    private const int MethodGetSelectedBuildingDefId = 116;
    private const int MethodGetDifficulty = 117;

    private static bool HasPtrArgs(void** args, int count)
    {
        if (args == null) return false;
        for (int i = 0; i < count; i++)
        {
            if (args[i] == null) return false;
        }
        return true;
    }

    private static void StepZeroIfHealthy(SimBridgeState state)
    {
        if (!state.Faulted) state.World.StepRealTime(0.0);
    }

    private static void StepRealTimeInternal(SimBridgeState state, double stepDt)
    {
        if (state.Faulted || !double.IsFinite(stepDt)) return;
        state.LastFrameDt = Math.Clamp((float)stepDt, 1f / 240f, 0.1f);
        state.FrameCounter++;
        state.World.StepRealTime(stepDt);
    }


    public static void RegisterClass()
    {
        lock (s_slotsLock)
        {
            if (s_registered)
            {
                return;
            }
        }

        GdStringName className = default;
        GdStringName parentName = default;
        GdApi.NewStringName(&className, "ColdCrankSimBridge\0"u8);
        GdApi.NewStringName(&parentName, "Node\0"u8);

        GdClassCreationInfo3 info = default;
        info.IsVirtual = 0;
        info.IsAbstract = 0;
        info.IsExposed = 1;
        info.IsRuntime = 1;
        info.CreateInstanceFunc = &CreateInstance;
        info.FreeInstanceFunc = &FreeInstance;

        GdApi.ClassdbRegisterExtensionClass3(GdApi.Library, &className, &parentName, &info);
        GdApi.DestroyStringName(&parentName);
        lock (s_slotsLock) { s_registered = true; }

        RegisterMethod(&className, "init_demo_world\0"u8, MethodInitDemoWorld, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "citizen_count\0"u8);

        RegisterMethod(&className, "init_m0a_parity_scenario\0"u8, MethodInitM0aParityScenario, false, GdConstants.VariantNil, GdConstants.ArgMetaNone);

        RegisterMethod(&className, "init_m1_starter_city\0"u8, MethodInitM1StarterCity, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8);

        RegisterMethod(&className, "init_m2_blizzard_city\0"u8, MethodInitM2BlizzardCity, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8);

        RegisterMethod(&className, "init_m3_slice_city\0"u8, MethodInitM3SliceCity, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8);

        RegisterMethod(&className, "box_select_units\0"u8, MethodBoxSelectUnits, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "x0\0"u8,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "z0\0"u8,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "x1\0"u8,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "z1\0"u8,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "civil_mode\0"u8);

        RegisterMethod(&className, "issue_rts_order\0"u8, MethodIssueRtsOrder, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "wx\0"u8,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "wz\0"u8);

        RegisterMethod(&className, "set_ruin_destiny\0"u8, MethodSetRuinDestiny, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "destiny\0"u8);

        RegisterMethod(&className, "toggle_militia_mobilization\0"u8, MethodToggleMilitiaMobilization, false, GdConstants.VariantNil, GdConstants.ArgMetaNone);

        RegisterMethod(&className, "toggle_dual_factory_retool\0"u8, MethodToggleDualFactoryRetool, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);

        RegisterMethod(&className, "spawn_nomad_raid\0"u8, MethodSpawnNomadRaid, false, GdConstants.VariantNil, GdConstants.ArgMetaNone);

        RegisterMethod(&className, "cycle_district_ruin_policy\0"u8, MethodCycleDistrictRuinPolicy, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8);

        RegisterMethod(&className, "get_milestones_summary\0"u8, MethodGetMilestonesSummary, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "drain_audio_events\0"u8, MethodDrainAudioEvents, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "save_portable_bytes\0"u8, MethodSavePortableBytes, true, GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "load_portable_bytes\0"u8, MethodLoadPortableBytes, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone, "data\0"u8);
        RegisterMethod(&className, "save_control_group\0"u8, MethodSaveControlGroup, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "group_idx\0"u8);
        RegisterMethod(&className, "recall_control_group\0"u8, MethodRecallControlGroup, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "group_idx\0"u8);
        RegisterMethod(&className, "get_selected_combat_count\0"u8, MethodGetSelectedCombatCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_active_fire_positions\0"u8, MethodGetActiveFirePositions, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "apply_localization_utf8\0"u8, MethodApplyLocalizationUtf8, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone, "utf8_tsv\0"u8);
        RegisterMethod(&className, "get_entity_kind\0"u8, MethodGetEntityKind, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);
        RegisterMethod(&className, "get_archetype_multimesh_buffer\0"u8, MethodGetArchetypeMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "visual_kind\0"u8);
        RegisterMethod(&className, "get_articulated_multimesh_buffer\0"u8, MethodGetArticulatedMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "part_kind\0"u8);

        RegisterMethod(&className, "init_m5_frontier_city\0"u8, MethodInitM5FrontierCity, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8);
        RegisterMethod(&className, "issue_diplomacy_action\0"u8, MethodIssueDiplomacyAction, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "faction_id\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "action_kind\0"u8);
        RegisterMethod(&className, "get_diplomacy_summary\0"u8, MethodGetDiplomacySummary, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_m5_status_snapshot\0"u8, MethodGetM5StatusSnapshot, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_achievements_unlocked\0"u8, MethodGetAchievementsUnlocked, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "drain_combat_vfx\0"u8, MethodDrainCombatVfx, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);

        RegisterMethodWithDefaultLastInt(&className, "init_m8_infinite_frontier\0"u8, MethodInitM8InfiniteFrontier, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "difficulty\0"u8, 0L);
        RegisterMethod(&className, "stream_frontier_around\0"u8, MethodStreamFrontierAround, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_y\0"u8);
        RegisterMethod(&className, "get_match_status\0"u8, MethodGetMatchStatus, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_active_deposits_summary\0"u8, MethodGetActiveDepositsSummary, true, GdConstants.VariantString, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_y\0"u8);
        RegisterMethod(&className, "accept_endless_continue\0"u8, MethodAcceptEndlessContinue, false, GdConstants.VariantNil, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "init_sandbox_metropolis\0"u8, MethodInitSandboxMetropolis, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8);

        RegisterMethod(&className, "get_forecast_string\0"u8, MethodGetForecastString, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_climate_tier\0"u8, MethodGetClimateTier, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_optical_visibility\0"u8, MethodGetOpticalVisibility, true, GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble);
        RegisterMethod(&className, "toggle_district_blizzard_policy\0"u8, MethodToggleDistrictBlizzardPolicy, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8);
        RegisterMethod(&className, "get_district_blizzard_policy\0"u8, MethodGetDistrictBlizzardPolicy, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8);
        RegisterMethod(&className, "trigger_engineer_purge\0"u8, MethodTriggerEngineerPurge, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);
        RegisterMethod(&className, "get_selectable_entity_at_world\0"u8, MethodGetSelectableEntityAtWorld, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "wx\0"u8,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "wz\0"u8);
        RegisterMethod(&className, "get_entity_world_pos\0"u8, MethodGetEntityWorldPos, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);
        RegisterMethod(&className, "get_city_voices_summary\0"u8, MethodGetCityVoicesSummary, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "find_citizen_with_top_thought\0"u8, MethodFindCitizenWithTopThought, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "rank\0"u8);

        RegisterMethod(&className, "step_real_time\0"u8, MethodStepRealTime, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "delta\0"u8);

        RegisterMethod(&className, "set_speed\0"u8, MethodSetSpeed, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "speed_code\0"u8);

        RegisterMethod(&className, "set_ambient_temp\0"u8, MethodSetAmbientTemp, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "temp_c\0"u8);

        RegisterMethod(&className, "place_building\0"u8, MethodPlaceBuilding, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_y\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "visual_kind\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "rotation_step_45\0"u8);

        RegisterMethod(&className, "place_road\0"u8, MethodPlaceRoad, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_y\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "road_tier\0"u8);

        RegisterMethod(&className, "toggle_district_alarm\0"u8, MethodToggleDistrictAlarm, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "enabled\0"u8);

        RegisterMethod(&className, "toggle_additive_diesel\0"u8, MethodToggleAdditiveDiesel, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "enabled\0"u8);

        RegisterMethod(&className, "toggle_valve_open\0"u8, MethodToggleValveOpen, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);

        RegisterMethod(&className, "cycle_valve_priority\0"u8, MethodCycleValvePriority, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);

        RegisterMethod(&className, "cycle_valve_fluid\0"u8, MethodCycleValveFluid, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);

        RegisterMethod(&className, "cycle_building_shift_mode\0"u8, MethodCycleBuildingShiftMode, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);

        RegisterMethod(&className, "get_entity_at_tile\0"u8, MethodGetEntityAtTile, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_y\0"u8);

        RegisterMethod(&className, "get_tick\0"u8, MethodGetTick, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_speed\0"u8, MethodGetSpeed, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_day_number\0"u8, MethodGetDayNumber, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_shift_phase\0"u8, MethodGetShiftPhase, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_ambient_temp\0"u8, MethodGetAmbientTemp, true, GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble);
        RegisterMethod(&className, "get_alive_entities\0"u8, MethodGetAliveEntities, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_building_count\0"u8, MethodGetBuildingCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_citizen_count\0"u8, MethodGetCitizenCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_vehicle_count\0"u8, MethodGetVehicleCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_active_chunk_count\0"u8, MethodGetActiveChunkCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_interpolation_alpha\0"u8, MethodGetInterpolationAlpha, true, GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble);
        RegisterMethod(&className, "get_state_hash_hex\0"u8, MethodGetStateHashHex, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_platform_name\0"u8, MethodGetPlatformName, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_clock_string\0"u8, MethodGetClockString, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_alert_summary\0"u8, MethodGetAlertSummary, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_selected_inspector_text\0"u8, MethodGetSelectedInspectorText, true, GdConstants.VariantString, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);

        RegisterMethod(&className, "can_place_building\0"u8, MethodCanPlaceBuilding, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_y\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "visual_kind\0"u8);

        RegisterMethod(&className, "get_detail_multimesh_buffer\0"u8, MethodGetDetailMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);

        RegisterMethod(&className, "get_alert_target_tile\0"u8, MethodGetAlertTargetTile, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "index\0"u8);

        RegisterMethod(&className, "get_economy_snapshot\0"u8, MethodGetEconomySnapshot, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_building_multimesh_buffer\0"u8, MethodGetBuildingMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_citizen_multimesh_buffer\0"u8, MethodGetCitizenMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_vehicle_multimesh_buffer\0"u8, MethodGetVehicleMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);

        RegisterMethod(&className, "get_overlay_rgba8\0"u8, MethodGetOverlayRgba8, true, GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "overlay_mode\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "min_tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "min_tile_y\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "width\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "height\0"u8);

        RegisterMethod(&className, "get_surface_rgba8\0"u8, MethodGetSurfaceRgba8, true, GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "min_tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "min_tile_y\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "width\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "height\0"u8);

        RegisterMethod(&className, "get_render_revisions\0"u8, MethodGetRenderRevisions, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_citizen_vitals\0"u8, MethodGetCitizenVitals, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);
        RegisterMethod(&className, "clear_combat_selection\0"u8, MethodClearCombatSelection, false, GdConstants.VariantNil, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_selectable_units_packed\0"u8, MethodGetSelectableUnitsPacked, true, GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "civil_mode\0"u8);
        RegisterMethod(&className, "select_units_packed\0"u8, MethodSelectUnitsPacked, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone, "raw_ids\0"u8);
        RegisterMethod(&className, "init_expedition_first_whiteout\0"u8, MethodInitExpeditionFirstWhiteout, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "difficulty\0"u8);
        RegisterMethod(&className, "get_placement_error\0"u8, MethodGetPlacementError, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_x\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "tile_y\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "kind\0"u8);
        RegisterMethod(&className, "is_building_unlocked\0"u8, MethodIsBuildingUnlocked, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "kind\0"u8);
        RegisterMethod(&className, "get_onboarding_status\0"u8, MethodGetOnboardingStatus, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "queue_vehicle_production\0"u8, MethodQueueVehicleProduction, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "building_raw\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "unit_kind\0"u8);
        RegisterMethod(&className, "toggle_vehicle_idle_warm\0"u8, MethodToggleVehicleIdleWarm, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);
        RegisterMethod(&className, "set_selected_units_stance\0"u8, MethodSetSelectedUnitsStance, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "stance\0"u8);
        RegisterMethod(&className, "order_artillery_fire_mission\0"u8, MethodOrderArtilleryFireMission, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "wx\0"u8,
            GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble, "wz\0"u8);
        RegisterMethod(&className, "respond_radio_ultimatum\0"u8, MethodRespondRadioUltimatum, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "accept\0"u8);
        RegisterMethod(&className, "set_building_district\0"u8, MethodSetBuildingDistrict, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8);
        RegisterMethod(&className, "cycle_district_logistics_priority\0"u8, MethodCycleDistrictLogisticsPriority, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8);
        RegisterMethod(&className, "toggle_district_evacuate\0"u8, MethodToggleDistrictEvacuate, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8);
        RegisterMethod(&className, "get_district_summary\0"u8, MethodGetDistrictSummary, true, GdConstants.VariantString, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8);
        RegisterMethod(&className, "get_radar_contacts_packed\0"u8, MethodGetRadarContactsPacked, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_unit_status_bars_packed\0"u8, MethodGetUnitStatusBarsPacked, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_selected_units_summary\0"u8, MethodGetSelectedUnitsSummary, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_alert_entries_packed\0"u8, MethodGetAlertEntriesPacked, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_building_catalog_cost\0"u8, MethodGetBuildingCatalogCost, true, GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "kind\0"u8);
        RegisterMethod(&className, "get_top_voice_code\0"u8, MethodGetTopVoiceCode, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "is_faulted\0"u8, MethodIsFaulted, true, GdConstants.VariantBool, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_seed\0"u8, MethodGetSeed, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "demolish_building\0"u8, MethodDemolishBuilding, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);
        RegisterMethod(&className, "garrison_bunker\0"u8, MethodGarrisonBunker, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "bunker_raw\0"u8);
        RegisterMethod(&className, "ungarrison_bunker\0"u8, MethodUngarrisonBunker, true, GdConstants.VariantBool, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "bunker_raw\0"u8);
        RegisterMethod(&className, "tick_platform_callbacks\0"u8, MethodTickPlatformCallbacks, false, GdConstants.VariantNil, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "sync_achievement_unlocked\0"u8, MethodSyncAchievementUnlocked, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone, "achievement_utf8\0"u8);
        RegisterMethod(&className, "set_colorblind_mode\0"u8, MethodSetColorblindMode, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "enabled\0"u8);
        RegisterMethod(&className, "get_selected_building_def_id\0"u8, MethodGetSelectedBuildingDefId, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "entity_raw\0"u8);
        RegisterMethod(&className, "get_difficulty\0"u8, MethodGetDifficulty, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);

        GdApi.DestroyStringName(&className);
    }

    public static void UnregisterClass()
    {
        lock (s_slotsLock)
        {
            if (!s_registered)
            {
                return;
            }
        }

        GdStringName className = default;
        GdApi.NewStringName(&className, "ColdCrankSimBridge\0"u8);
        GdApi.ClassdbUnregisterExtensionClass(GdApi.Library, &className);
        GdApi.DestroyStringName(&className);

        IPlatformServices? platToShutdown = null;
        lock (s_slotsLock)
        {
            platToShutdown = s_platformInstance;
            s_platformInstance = null;
            for (int i = 0; i < MaxInstances; i++)
            {
                if (s_slots[i] != null)
                {
                    platToShutdown ??= s_slots[i]!.Platform;
                    s_slots[i] = null;
                }
                uint next = (s_slotGen[i] + 1u) & 0x7FFFFFu;
                s_slotGen[i] = next == 0 ? 1u : next;
            }
            if (s_bindingCallbacks != null)
            {
                NativeMemory.Free(s_bindingCallbacks);
                s_bindingCallbacks = null;
            }
            s_registered = false;
        }
        try { platToShutdown?.Shutdown(); } catch { }
    }

    private static void RegisterMethod(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta)
    {
        RegisterMethodCore(className, methodNameUtf8, methodId, hasReturn, returnType, returnMeta, 0, null, null);
    }

    private static void RegisterMethod(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta,
        int a0Type, int a0Meta, ReadOnlySpan<byte> a0Name)
    {
        GdStringName n0 = default, emptySn = default;
        GdString emptyStr = default;
        GdApi.NewStringName(&emptySn, "\0"u8);
        GdApi.NewString(&emptyStr, "\0"u8);
        GdApi.NewStringName(&n0, a0Name);
        GdPropertyInfo* infos = stackalloc GdPropertyInfo[1];
        int* metas = stackalloc int[1];
        infos[0] = MakeProp(a0Type, &n0, &emptySn, &emptyStr);
        metas[0] = a0Meta;
        RegisterMethodCore(className, methodNameUtf8, methodId, hasReturn, returnType, returnMeta, 1, infos, metas);
        GdApi.DestroyStringName(&n0);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    private static void RegisterMethod(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta,
        int a0Type, int a0Meta, ReadOnlySpan<byte> a0Name,
        int a1Type, int a1Meta, ReadOnlySpan<byte> a1Name)
    {
        GdStringName n0 = default, n1 = default, emptySn = default;
        GdString emptyStr = default;
        GdApi.NewStringName(&emptySn, "\0"u8);
        GdApi.NewString(&emptyStr, "\0"u8);
        GdApi.NewStringName(&n0, a0Name);
        GdApi.NewStringName(&n1, a1Name);
        GdPropertyInfo* infos = stackalloc GdPropertyInfo[2];
        int* metas = stackalloc int[2];
        infos[0] = MakeProp(a0Type, &n0, &emptySn, &emptyStr);
        infos[1] = MakeProp(a1Type, &n1, &emptySn, &emptyStr);
        metas[0] = a0Meta;
        metas[1] = a1Meta;
        RegisterMethodCore(className, methodNameUtf8, methodId, hasReturn, returnType, returnMeta, 2, infos, metas);
        GdApi.DestroyStringName(&n0);
        GdApi.DestroyStringName(&n1);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    private static void RegisterMethod(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta,
        int a0Type, int a0Meta, ReadOnlySpan<byte> a0Name,
        int a1Type, int a1Meta, ReadOnlySpan<byte> a1Name,
        int a2Type, int a2Meta, ReadOnlySpan<byte> a2Name)
    {
        GdStringName n0 = default, n1 = default, n2 = default, emptySn = default;
        GdString emptyStr = default;
        GdApi.NewStringName(&emptySn, "\0"u8);
        GdApi.NewString(&emptyStr, "\0"u8);
        GdApi.NewStringName(&n0, a0Name);
        GdApi.NewStringName(&n1, a1Name);
        GdApi.NewStringName(&n2, a2Name);
        GdPropertyInfo* infos = stackalloc GdPropertyInfo[3];
        int* metas = stackalloc int[3];
        infos[0] = MakeProp(a0Type, &n0, &emptySn, &emptyStr);
        infos[1] = MakeProp(a1Type, &n1, &emptySn, &emptyStr);
        infos[2] = MakeProp(a2Type, &n2, &emptySn, &emptyStr);
        metas[0] = a0Meta;
        metas[1] = a1Meta;
        metas[2] = a2Meta;
        RegisterMethodCore(className, methodNameUtf8, methodId, hasReturn, returnType, returnMeta, 3, infos, metas);
        GdApi.DestroyStringName(&n0);
        GdApi.DestroyStringName(&n1);
        GdApi.DestroyStringName(&n2);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    private static void RegisterMethod(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta,
        int a0Type, int a0Meta, ReadOnlySpan<byte> a0Name,
        int a1Type, int a1Meta, ReadOnlySpan<byte> a1Name,
        int a2Type, int a2Meta, ReadOnlySpan<byte> a2Name,
        int a3Type, int a3Meta, ReadOnlySpan<byte> a3Name)
    {
        GdStringName n0 = default, n1 = default, n2 = default, n3 = default, emptySn = default;
        GdString emptyStr = default;
        GdApi.NewStringName(&emptySn, "\0"u8);
        GdApi.NewString(&emptyStr, "\0"u8);
        GdApi.NewStringName(&n0, a0Name);
        GdApi.NewStringName(&n1, a1Name);
        GdApi.NewStringName(&n2, a2Name);
        GdApi.NewStringName(&n3, a3Name);
        GdPropertyInfo* infos = stackalloc GdPropertyInfo[4];
        int* metas = stackalloc int[4];
        infos[0] = MakeProp(a0Type, &n0, &emptySn, &emptyStr);
        infos[1] = MakeProp(a1Type, &n1, &emptySn, &emptyStr);
        infos[2] = MakeProp(a2Type, &n2, &emptySn, &emptyStr);
        infos[3] = MakeProp(a3Type, &n3, &emptySn, &emptyStr);
        metas[0] = a0Meta;
        metas[1] = a1Meta;
        metas[2] = a2Meta;
        metas[3] = a3Meta;
        RegisterMethodCore(className, methodNameUtf8, methodId, hasReturn, returnType, returnMeta, 4, infos, metas);
        GdApi.DestroyStringName(&n0);
        GdApi.DestroyStringName(&n1);
        GdApi.DestroyStringName(&n2);
        GdApi.DestroyStringName(&n3);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    private static void RegisterMethod(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta,
        int a0Type, int a0Meta, ReadOnlySpan<byte> a0Name,
        int a1Type, int a1Meta, ReadOnlySpan<byte> a1Name,
        int a2Type, int a2Meta, ReadOnlySpan<byte> a2Name,
        int a3Type, int a3Meta, ReadOnlySpan<byte> a3Name,
        int a4Type, int a4Meta, ReadOnlySpan<byte> a4Name)
    {
        GdStringName n0 = default, n1 = default, n2 = default, n3 = default, n4 = default, emptySn = default;
        GdString emptyStr = default;
        GdApi.NewStringName(&emptySn, "\0"u8);
        GdApi.NewString(&emptyStr, "\0"u8);
        GdApi.NewStringName(&n0, a0Name);
        GdApi.NewStringName(&n1, a1Name);
        GdApi.NewStringName(&n2, a2Name);
        GdApi.NewStringName(&n3, a3Name);
        GdApi.NewStringName(&n4, a4Name);
        GdPropertyInfo* infos = stackalloc GdPropertyInfo[5];
        int* metas = stackalloc int[5];
        infos[0] = MakeProp(a0Type, &n0, &emptySn, &emptyStr);
        infos[1] = MakeProp(a1Type, &n1, &emptySn, &emptyStr);
        infos[2] = MakeProp(a2Type, &n2, &emptySn, &emptyStr);
        infos[3] = MakeProp(a3Type, &n3, &emptySn, &emptyStr);
        infos[4] = MakeProp(a4Type, &n4, &emptySn, &emptyStr);
        metas[0] = a0Meta;
        metas[1] = a1Meta;
        metas[2] = a2Meta;
        metas[3] = a3Meta;
        metas[4] = a4Meta;
        RegisterMethodCore(className, methodNameUtf8, methodId, hasReturn, returnType, returnMeta, 5, infos, metas);
        GdApi.DestroyStringName(&n0);
        GdApi.DestroyStringName(&n1);
        GdApi.DestroyStringName(&n2);
        GdApi.DestroyStringName(&n3);
        GdApi.DestroyStringName(&n4);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    private static void RegisterMethodWithDefaultLastInt(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta,
        int a0Type, int a0Meta, ReadOnlySpan<byte> a0Name,
        int a1Type, int a1Meta, ReadOnlySpan<byte> a1Name,
        long defaultLastInt)
    {
        GdStringName n0 = default, n1 = default, emptySn = default;
        GdString emptyStr = default;
        GdApi.NewStringName(&emptySn, "\0"u8);
        GdApi.NewString(&emptyStr, "\0"u8);
        GdApi.NewStringName(&n0, a0Name);
        GdApi.NewStringName(&n1, a1Name);
        GdPropertyInfo* infos = stackalloc GdPropertyInfo[2];
        int* metas = stackalloc int[2];
        infos[0] = MakeProp(a0Type, &n0, &emptySn, &emptyStr);
        infos[1] = MakeProp(a1Type, &n1, &emptySn, &emptyStr);
        metas[0] = a0Meta;
        metas[1] = a1Meta;
        GdVariant defVar = default;
        long dv = defaultLastInt;
        GdApi.VariantFromInt(&defVar, &dv);
        void** defArgs = stackalloc void*[1];
        defArgs[0] = &defVar;
        RegisterMethodCore(className, methodNameUtf8, methodId, hasReturn, returnType, returnMeta, 2, infos, metas, 1, defArgs);
        GdApi.VariantDestroy(&defVar);
        GdApi.DestroyStringName(&n0);
        GdApi.DestroyStringName(&n1);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    private static GdPropertyInfo MakeProp(int type, GdStringName* name, GdStringName* emptySn, GdString* emptyStr)
    {
        return new GdPropertyInfo
        {
            Type = type,
            Name = name,
            ClassName = emptySn,
            Hint = GdConstants.PropertyHintNone,
            HintString = emptyStr,
            Usage = GdConstants.PropertyUsageDefault,
        };
    }

    private static void RegisterMethodCore(
        GdStringName* className,
        ReadOnlySpan<byte> methodNameUtf8,
        int methodId,
        bool hasReturn,
        int returnType,
        int returnMeta,
        uint argCount,
        GdPropertyInfo* argInfos,
        int* argMetas,
        uint defaultArgCount = 0,
        void** defaultArgs = null)
    {
        GdStringName methodName = default;
        GdStringName emptySn = default;
        GdString emptyStr = default;
        GdApi.NewStringName(&methodName, methodNameUtf8);
        GdApi.NewStringName(&emptySn, "\0"u8);
        GdApi.NewString(&emptyStr, "\0"u8);

        GdPropertyInfo retInfo = MakeProp(returnType, &emptySn, &emptySn, &emptyStr);

        GdClassMethodInfo info = default;
        info.Name = &methodName;
        info.MethodUserdata = (void*)(nint)methodId;
        info.CallFunc = &CallMethod;
        info.PtrCallFunc = &PtrCallMethod;
        info.MethodFlags = GdConstants.MethodFlagNormal;
        info.HasReturnValue = hasReturn ? (byte)1 : (byte)0;
        info.ReturnValueInfo = hasReturn ? &retInfo : null;
        info.ReturnValueMetadata = hasReturn ? returnMeta : GdConstants.ArgMetaNone;
        info.ArgumentCount = argCount;
        info.ArgumentsInfo = argInfos;
        info.ArgumentsMetadata = argMetas;
        info.DefaultArgumentCount = defaultArgCount;
        info.DefaultArguments = defaultArgs;

        GdApi.ClassdbRegisterExtensionClassMethod(GdApi.Library, className, &info);

        GdApi.DestroyStringName(&methodName);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void* BindingCreate(void* token, void* instance) => null;

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void BindingFree(void* token, void* instance, void* binding) { }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static byte BindingReference(void* token, void* binding, byte reference) => 1;

    private static void EnsureBindingCallbacks()
    {
        lock (s_slotsLock)
        {
            if (s_bindingCallbacks != null) return;
            GdInstanceBindingCallbacks* cb = (GdInstanceBindingCallbacks*)NativeMemory.AllocZeroed((nuint)sizeof(GdInstanceBindingCallbacks));
            cb->CreateCallback = &BindingCreate;
            cb->FreeCallback = &BindingFree;
            cb->ReferenceCallback = &BindingReference;
            s_bindingCallbacks = cb;
        }
    }

    private static nint PackHandle(int slot, uint gen)
    {
        return (nint)(((uint)(slot + 1) & 0xFFu) | ((gen & 0x7FFFFFu) << 8));
    }

    private static bool UnpackHandle(void* instance, out int slot, out uint gen)
    {
        nint raw = (nint)instance;
        if (raw <= 0 || (raw & ~0x7FFFFFFFL) != 0)
        {
            slot = -1;
            gen = 0;
            return false;
        }
        slot = (int)((raw & 0xFF) - 1);
        gen = (uint)(raw >> 8);
        return slot >= 0 && slot < MaxInstances && gen != 0;
    }

    private static void ReleaseSlot(int slot, uint gen)
    {
        lock (s_slotsLock)
        {
            if (slot >= 0 && slot < MaxInstances && s_slotGen[slot] == gen)
            {
                uint next = (s_slotGen[slot] + 1u) & 0x7FFFFFu;
                Volatile.Write(ref s_slotGen[slot], next == 0 ? 1u : next);
                Volatile.Write(ref s_slots[slot], null);
            }
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void* CreateInstance(void* userdata)
    {
        int slot = -1;
        uint gen = 0;
        try
        {
            lock (s_slotsLock)
            {
                for (int i = 0; i < MaxInstances; i++)
                {
                    if (s_slots[i] == null)
                    {
                        slot = i;
                        if (s_slotGen[i] == 0) s_slotGen[i] = 1u;
                        gen = s_slotGen[i];
                        break;
                    }
                }
            }

            if (slot < 0)
            {
                GdApi.LogErrorLiteral("ColdCrankSimBridge: instance slot pool exhausted (MaxInstances=64).\0"u8);
                return null;
            }

            if (GdApi.ObjectSetInstanceBinding != null)
            {
                EnsureBindingCallbacks();
            }

            SimBridgeState created = new();
            lock (s_slotsLock)
            {
                if (s_slots[slot] != null || s_slotGen[slot] != gen)
                {
                    slot = -1;
                    for (int i = 0; i < MaxInstances; i++)
                    {
                        if (s_slots[i] == null)
                        {
                            slot = i;
                            if (s_slotGen[i] == 0) s_slotGen[i] = 1u;
                            gen = s_slotGen[i];
                            break;
                        }
                    }
                }
                if (slot < 0)
                {
                    GdApi.LogErrorLiteral("ColdCrankSimBridge: instance slot pool exhausted (MaxInstances=64).\0"u8);
                    return null;
                }
                Volatile.Write(ref s_slots[slot], created);
                Volatile.Write(ref s_slotGen[slot], gen);
                if (created.Platform.IsSteamActive) s_platformInstance ??= created.Platform;
            }

            GdStringName parentName = default;
            GdApi.NewStringName(&parentName, "Node\0"u8);
            void* obj = GdApi.ClassdbConstructObject(&parentName);
            GdApi.DestroyStringName(&parentName);
            if (obj == null)
            {
                ReleaseSlot(slot, gen);
                GdApi.LogErrorLiteral("ColdCrankSimBridge: ClassdbConstructObject returned null.\0"u8);
                return null;
            }

            GdStringName className = default;
            GdApi.NewStringName(&className, "ColdCrankSimBridge\0"u8);
            void* handle = (void*)PackHandle(slot, gen);
            GdApi.ObjectSetInstance(obj, &className, handle);
            GdApi.DestroyStringName(&className);

            if (GdApi.ObjectSetInstanceBinding != null)
            {
                GdInstanceBindingCallbacks* cbCopy;
                lock (s_slotsLock) { cbCopy = s_bindingCallbacks; }
                if (cbCopy != null)
                {
                    GdApi.ObjectSetInstanceBinding(obj, GdApi.Library, handle, cbCopy);
                }
            }

            return obj;
        }
        catch (Exception ex)
        {
            if (slot >= 0) ReleaseSlot(slot, gen);
            GdApi.LogErrorSafeException("ColdCrank CreateInstance failed\0"u8, ex);
            return null;
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void FreeInstance(void* userdata, void* instance)
    {
        try
        {
            if (UnpackHandle(instance, out int slot, out uint gen))
            {
                ReleaseSlot(slot, gen);
            }
        }
        catch (Exception ex)
        {
            GdApi.LogErrorSafeException("ColdCrank FreeInstance failed\0"u8, ex);
        }
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    private static SimBridgeState? GetState(void* instance)
    {
        if (!UnpackHandle(instance, out int slot, out uint gen)) return null;
        if (Volatile.Read(ref s_slotGen[slot]) != gen) return null;
        SimBridgeState? st = Volatile.Read(ref s_slots[slot]);
        return Volatile.Read(ref s_slotGen[slot]) == gen ? st : null;
    }

    private static bool RequireInt(void** args, long argCount, int idx, GdCallError* rError, out long value)
    {
        if (idx >= argCount || args == null)
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = idx + 1; }
            value = 0;
            return false;
        }
        if (!GdApi.TryReadVariantInt(args[idx], out value))
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorInvalidArgument; rError->Argument = idx; rError->Expected = GdConstants.VariantInt; }
            return false;
        }
        return true;
    }

    private static bool RequireFloat(void** args, long argCount, int idx, GdCallError* rError, out double value)
    {
        if (idx >= argCount || args == null)
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = idx + 1; }
            value = 0.0;
            return false;
        }
        if (!GdApi.TryReadVariantFloat(args[idx], out value))
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorInvalidArgument; rError->Argument = idx; rError->Expected = GdConstants.VariantFloat; }
            return false;
        }
        return true;
    }

    private static bool RequireBool(void** args, long argCount, int idx, GdCallError* rError, out bool value)
    {
        if (idx >= argCount || args == null)
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = idx + 1; }
            value = false;
            return false;
        }
        if (!GdApi.TryReadVariantBool(args[idx], out value))
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorInvalidArgument; rError->Argument = idx; rError->Expected = GdConstants.VariantBool; }
            return false;
        }
        return true;
    }

    private static bool RequireBytes(void** args, long argCount, int idx, GdCallError* rError, out byte[] value, long maxBytes = 16L * 1024L * 1024L)
    {
        if (idx >= argCount || args == null)
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = idx + 1; }
            value = [];
            return false;
        }
        if (!GdApi.TryReadVariantPackedByteArray(args[idx], out value, maxBytes))
        {
            if (rError != null) { rError->Error = GdConstants.CallErrorInvalidArgument; rError->Argument = idx; rError->Expected = GdConstants.VariantPackedByteArray; }
            return false;
        }
        return true;
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void CallMethod(
        void* methodUserdata,
        void* instance,
        void** args,
        long argCount,
        GdVariant* rReturn,
        GdCallError* rError)
    {
        if (rError != null)
        {
            rError->Error = GdConstants.CallOk;
            rError->Argument = 0;
            rError->Expected = 0;
        }
        if (rReturn == null)
        {
            if (rError != null) rError->Error = GdConstants.CallErrorInvalidMethod;
            return;
        }

        SimBridgeState? state = GetState(instance);
        if (state == null)
        {
            GdApi.SetReturnNil(rReturn);
            if (rError != null) rError->Error = GdConstants.CallErrorInstanceIsNull;
            return;
        }

        int methodId = (int)(nint)methodUserdata;
        try
        {
        switch (methodId)
        {
            case MethodInitDemoWorld:
                if (!RequireInt(args, argCount, 0, rError, out long dSeed) || !RequireInt(args, argCount, 1, rError, out long dCit)) return;
                InitDemoWorld(state, (ulong)dSeed, (int)Math.Clamp(dCit, 0L, 20_000L));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodInitM0aParityScenario:
                InitM0aParityScenario(state);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodInitM1StarterCity:
                if (!RequireInt(args, argCount, 0, rError, out long m1Seed)) return;
                InitM1StarterCity(state, (ulong)m1Seed);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodInitM2BlizzardCity:
                if (!RequireInt(args, argCount, 0, rError, out long m2Seed)) return;
                InitM2BlizzardCity(state, (ulong)m2Seed);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodInitM3SliceCity:
                if (!RequireInt(args, argCount, 0, rError, out long m3Seed)) return;
                InitM3SliceCity(state, (ulong)m3Seed);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodBoxSelectUnits:
                if (!RequireFloat(args, argCount, 0, rError, out double bx0)
                    || !RequireFloat(args, argCount, 1, rError, out double bz0)
                    || !RequireFloat(args, argCount, 2, rError, out double bx1)
                    || !RequireFloat(args, argCount, 3, rError, out double bz1)
                    || !RequireBool(args, argCount, 4, rError, out bool civilMode)) return;
                if (state.Faulted || !double.IsFinite(bx0) || !double.IsFinite(bz0) || !double.IsFinite(bx1) || !double.IsFinite(bz1))
                {
                    GdApi.SetReturnInt(rReturn, 0);
                    break;
                }
                GdApi.SetReturnInt(rReturn, state.World.BoxSelectUnits((float)bx0, (float)bz0, (float)bx1, (float)bz1, civilMode));
                break;

            case MethodIssueRtsOrder:
                if (!RequireFloat(args, argCount, 0, rError, out double rx) || !RequireFloat(args, argCount, 1, rError, out double rz)) return;
                if (!state.Faulted && double.IsFinite(rx) && double.IsFinite(rz))
                {
                    state.World.EnqueueCommand(SimCommand.OrderUnitMoveAttack((float)rx, (float)rz));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodSetRuinDestiny:
                if (!RequireInt(args, argCount, 0, rError, out long rdEnt) || !RequireInt(args, argCount, 1, rError, out long rdDst)) return;
                if (!state.Faulted && rdEnt > 0 && rdEnt <= uint.MaxValue && rdDst >= 0 && rdDst <= byte.MaxValue)
                {
                    state.World.EnqueueCommand(SimCommand.SetRuinDestiny((int)rdEnt, (byte)rdDst));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleMilitiaMobilization:
                if (!state.Faulted)
                {
                    state.World.EnqueueCommand(SimCommand.ToggleMilitia());
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleDualFactoryRetool:
                if (!RequireInt(args, argCount, 0, rError, out long dfEnt)) return;
                if (!state.Faulted && dfEnt > 0 && dfEnt <= uint.MaxValue)
                {
                    state.World.EnqueueCommand(SimCommand.ToggleDualFactoryRetool((int)dfEnt));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodSpawnNomadRaid:
                if (!state.Faulted)
                {
                    state.World.EnqueueCommand(SimCommand.SpawnNomadRaid());
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodCycleDistrictRuinPolicy:
                if (!RequireInt(args, argCount, 0, rError, out long drpId)) return;
                if (!state.Faulted && drpId >= 0 && drpId < 8) CycleDistrictRuinPolicy(state, (int)drpId);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodGetMilestonesSummary:
                GdApi.SetReturnManagedString(rReturn, BuildMilestonesSummary(state.World));
                break;

            case MethodDrainAudioEvents:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillAndDrainAudioEvents(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodSavePortableBytes:
            {
                GdPackedByteArray arr = default;
                GdApi.PackedByteArrayCtor(&arr, null);
                try { FillPortableSaveBytes(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedByteArray(rReturn, &arr); }
                finally { GdApi.PackedByteArrayDtor(&arr); }
                break;
            }

            case MethodLoadPortableBytes:
                if (!RequireBytes(args, argCount, 0, rError, out byte[] loadBytes)) return;
                GdApi.SetReturnBool(rReturn, TryLoadPortableBytes(state, loadBytes));
                break;

            case MethodSaveControlGroup:
                if (!RequireInt(args, argCount, 0, rError, out long cgSave)) return;
                if (!state.Faulted) state.World.SaveControlGroup((int)Math.Clamp(cgSave, int.MinValue, int.MaxValue));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodRecallControlGroup:
                if (!RequireInt(args, argCount, 0, rError, out long cgRec)) return;
                GdApi.SetReturnInt(rReturn, state.Faulted ? 0 : state.World.RecallControlGroup((int)Math.Clamp(cgRec, int.MinValue, int.MaxValue)));
                break;

            case MethodGetSelectedCombatCount:
                GdApi.SetReturnInt(rReturn, CountSelectedCombatUnits(state.World));
                break;

            case MethodGetActiveFirePositions:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillActiveFirePositions(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodApplyLocalizationUtf8:
                if (!RequireBytes(args, argCount, 0, rError, out byte[] locBytes, maxBytes: 131_072)) return;
                GdApi.SetReturnInt(rReturn, LocalizationTable.ApplyUtf8TabSeparated(locBytes));
                break;

            case MethodGetEntityKind:
                if (!RequireInt(args, argCount, 0, rError, out long ekRaw)) return;
                GdApi.SetReturnInt(rReturn, (ekRaw >= 0 && ekRaw <= uint.MaxValue) ? GetEntityKind(state.World, (uint)ekRaw) : 0);
                break;

            case MethodGetArchetypeMultiMeshBuffer:
            {
                if (!RequireInt(args, argCount, 0, rError, out long archKind)) return;
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillArchetypeMultiMesh(state, (int)archKind, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodGetArticulatedMultiMeshBuffer:
            {
                if (!RequireInt(args, argCount, 0, rError, out long partKind)) return;
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillArticulatedMultiMesh(state, (int)partKind, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodInitM5FrontierCity:
            {
                ulong seed = 0x1337C01DC2A4UL;
                if (argCount >= 1)
                {
                    if (!RequireInt(args, argCount, 0, rError, out long s)) return;
                    seed = (ulong)s;
                }
                SimulationWorld nextW = new(seed, enableM5: true);
                nextW.PopulateM5FrontierWarScenario();
                state.World = nextW;
                state.ClearClientVisualCaches();
                state.Faulted = false;
                GdApi.SetReturnNil(rReturn);
                break;
            }

            case MethodIssueDiplomacyAction:
                if (!RequireInt(args, argCount, 0, rError, out long dipFac) || !RequireInt(args, argCount, 1, rError, out long dipAct)) return;
                if (state.Faulted || dipFac < 1 || dipFac > 3 || dipAct < 1 || dipAct > 3) { GdApi.SetReturnBool(rReturn, false); break; }
                GdApi.SetReturnBool(rReturn, M5WarfareAndDiplomacySystem.IssueDiplomacyAction(state.World, (byte)dipFac, (byte)dipAct));
                break;

            case MethodGetDiplomacySummary:
                GdApi.SetReturnManagedString(rReturn, state.World.BuildDiplomacySummary());
                break;

            case MethodGetM5StatusSnapshot:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillM5StatusSnapshot(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodGetAchievementsUnlocked:
                SyncPlatformAchievements(state);
                GdApi.SetReturnManagedString(rReturn, state.Platform.GetUnlockedAchievementsSummary());
                break;

            case MethodDrainCombatVfx:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillAndDrainCombatVfx(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodInitM8InfiniteFrontier:
            {
                ulong seed = 0x1337C01DC2A4UL;
                int diff = 0;
                if (argCount >= 1)
                {
                    if (!RequireInt(args, argCount, 0, rError, out long s)) return;
                    seed = (ulong)s;
                }
                if (argCount >= 2)
                {
                    if (!RequireInt(args, argCount, 1, rError, out long dv)) return;
                    diff = (int)Math.Clamp(dv, 0L, 2L);
                }
                SimulationWorld nextW = new(seed, enableM8: true);
                nextW.PopulateM8InfiniteFrontierScenario((DifficultyMode)diff);
                state.World = nextW;
                state.ClearClientVisualCaches();
                state.Faulted = false;
                GdApi.SetReturnNil(rReturn);
                break;
            }

            case MethodStreamFrontierAround:
                if (!RequireInt(args, argCount, 0, rError, out long sfX) || !RequireInt(args, argCount, 1, rError, out long sfY)) return;
                if (state.Faulted || sfX < int.MinValue || sfX > int.MaxValue || sfY < int.MinValue || sfY > int.MaxValue)
                {
                    GdApi.SetReturnInt(rReturn, 0);
                    break;
                }
                GdApi.SetReturnInt(rReturn, InfiniteFrontierSystem.StreamFrontierAround(state.World, (int)sfX, (int)sfY));
                break;

            case MethodGetMatchStatus:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillMatchStatus(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodGetActiveDepositsSummary:
                if (!RequireInt(args, argCount, 0, rError, out long depX) || !RequireInt(args, argCount, 1, rError, out long depY)) return;
                if (depX < int.MinValue || depX > int.MaxValue || depY < int.MinValue || depY > int.MaxValue)
                {
                    GdApi.SetReturnManagedString(rReturn, string.Empty);
                    break;
                }
                GdApi.SetReturnManagedString(rReturn, state.World.BuildChunkDepositsSummary((int)depX, (int)depY));
                break;

            case MethodAcceptEndlessContinue:
                if (!state.Faulted)
                {
                    state.World.EndlessContinueAccepted = 1;
                    state.World.MatchOutcome = InfiniteFrontierSystem.OutcomeOngoing;
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodInitSandboxMetropolis:
            {
                ulong seed = 0xC01DC2A45A4DB07UL;
                if (argCount >= 1)
                {
                    if (!RequireInt(args, argCount, 0, rError, out long s)) return;
                    seed = (ulong)s;
                }
                SimulationWorld nextW = new(seed, enableM8: true);
                nextW.PopulateSandboxMetropolisScenario();
                state.World = nextW;
                state.ClearClientVisualCaches();
                state.Faulted = false;
                GdApi.SetReturnNil(rReturn);
                break;
            }

            case MethodGetForecastString:
                GdApi.SetReturnManagedString(rReturn, BuildForecastString(state.World));
                break;

            case MethodGetClimateTier:
                GdApi.SetReturnInt(rReturn, (long)state.World.Climate.CurrentTier);
                break;

            case MethodGetOpticalVisibility:
                GdApi.SetReturnFloat(rReturn, state.World.Climate.OpticalVisibility);
                break;

            case MethodToggleDistrictBlizzardPolicy:
                if (!RequireInt(args, argCount, 0, rError, out long dbpId)) return;
                if (!state.Faulted && dbpId >= 0 && dbpId < 8) ToggleDistrictBlizzardPolicy(state, (int)dbpId);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodGetDistrictBlizzardPolicy:
                if (!RequireInt(args, argCount, 0, rError, out long gdbpId)) return;
                GdApi.SetReturnInt(rReturn, (gdbpId >= 0 && gdbpId < 8) ? GetDistrictBlizzardPolicy(state, (int)gdbpId) : 0);
                break;

            case MethodTriggerEngineerPurge:
                if (!RequireInt(args, argCount, 0, rError, out long epId)) return;
                if (!state.Faulted && epId > 0 && epId <= uint.MaxValue)
                {
                    state.World.EnqueueCommand(SimCommand.TriggerEngineerPurge((int)epId));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodGetSelectableEntityAtWorld:
                if (!RequireFloat(args, argCount, 0, rError, out double swx) || !RequireFloat(args, argCount, 1, rError, out double swz)) return;
                GdApi.SetReturnInt(rReturn, (!double.IsFinite(swx) || !double.IsFinite(swz)) ? 0L : state.World.FindSelectableEntityAtWorld((float)swx, (float)swz).Raw);
                break;

            case MethodGetEntityWorldPos:
            {
                if (!RequireInt(args, argCount, 0, rError, out long ewRaw)) return;
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillEntityWorldPos(state, (uint)ewRaw, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodGetCityVoicesSummary:
                GdApi.SetReturnManagedString(rReturn, BuildCityVoicesSummary(state.World));
                break;

            case MethodFindCitizenWithTopThought:
                if (!RequireInt(args, argCount, 0, rError, out long ttIdx)) return;
                GdApi.SetReturnInt(rReturn, FindCitizenWithTopThought(state.World, (int)ttIdx).Raw);
                break;

            case MethodStepRealTime:
                if (!RequireFloat(args, argCount, 0, rError, out double stepDt)) return;
                StepRealTimeInternal(state, stepDt);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodSetSpeed:
                if (!RequireInt(args, argCount, 0, rError, out long spdCode)) return;
                if (!state.Faulted) SetSpeed(state, (int)Math.Clamp(spdCode, 0L, 4L));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodSetAmbientTemp:
                if (!RequireFloat(args, argCount, 0, rError, out double ambTemp)) return;
                if (!state.Faulted && double.IsFinite(ambTemp))
                {
                    state.World.EnqueueCommand(SimCommand.SetAmbientTemp((float)ambTemp));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodPlaceBuilding:
                if (!RequireInt(args, argCount, 0, rError, out long pbX)
                    || !RequireInt(args, argCount, 1, rError, out long pbY)
                    || !RequireInt(args, argCount, 2, rError, out long pbDef)
                    || !RequireInt(args, argCount, 3, rError, out long pbRot)) return;
                if (!state.Faulted && pbX >= int.MinValue && pbX <= int.MaxValue && pbY >= int.MinValue && pbY <= int.MaxValue)
                {
                    state.World.EnqueueCommand(SimCommand.PlaceBuilding(
                        (int)pbX,
                        (int)pbY,
                        pbDef >= 0 && pbDef <= ushort.MaxValue ? (ushort)pbDef : (ushort)0,
                        districtId: 0,
                        rotationStep45: (byte)(pbRot & 7)));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodPlaceRoad:
                if (!RequireInt(args, argCount, 0, rError, out long prX)
                    || !RequireInt(args, argCount, 1, rError, out long prY)
                    || !RequireInt(args, argCount, 2, rError, out long prTier)) return;
                if (!state.Faulted && prX >= int.MinValue && prX <= int.MaxValue && prY >= int.MinValue && prY <= int.MaxValue && prTier >= 0 && prTier <= byte.MaxValue)
                {
                    state.World.EnqueueCommand(SimCommand.PlaceRoad((int)prX, (int)prY, (byte)prTier));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleDistrictAlarm:
                if (!RequireInt(args, argCount, 0, rError, out long daId) || !RequireBool(args, argCount, 1, rError, out bool daOn)) return;
                if (!state.Faulted && daId >= 0 && daId < 8)
                {
                    state.World.EnqueueCommand(SimCommand.SetDistrictAlarm((int)daId, daOn));
                    StepZeroIfHealthy(state);
                }
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleAdditiveDiesel:
                if (!RequireBool(args, argCount, 0, rError, out bool addOn)) return;
                if (!state.Faulted) state.World.SetDistrictAdditiveDiesel(-1, addOn);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleValveOpen:
                if (!RequireInt(args, argCount, 0, rError, out long voId)) return;
                if (!state.Faulted && voId > 0 && voId <= uint.MaxValue) ToggleValveOpen(state, (uint)voId);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodCycleValvePriority:
                if (!RequireInt(args, argCount, 0, rError, out long vpId)) return;
                if (!state.Faulted && vpId > 0 && vpId <= uint.MaxValue) CycleValvePriority(state, (uint)vpId);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodCycleValveFluid:
                if (!RequireInt(args, argCount, 0, rError, out long vfId)) return;
                if (!state.Faulted && vfId > 0 && vfId <= uint.MaxValue) CycleValveFluid(state, (uint)vfId);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodCycleBuildingShiftMode:
                if (!RequireInt(args, argCount, 0, rError, out long bsId)) return;
                if (!state.Faulted && bsId > 0 && bsId <= uint.MaxValue) CycleBuildingShiftMode(state, (uint)bsId);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodGetEntityAtTile:
                if (!RequireInt(args, argCount, 0, rError, out long etX) || !RequireInt(args, argCount, 1, rError, out long etY)) return;
                GdApi.SetReturnInt(rReturn, state.World.FindBuildingAtTile((int)etX, (int)etY, 2).Raw);
                break;

            case MethodGetTick: GdApi.SetReturnInt(rReturn, state.World.Clock.Tick); break;
            case MethodGetSpeed: GdApi.SetReturnInt(rReturn, (long)state.World.Clock.Speed); break;
            case MethodGetDayNumber: GdApi.SetReturnInt(rReturn, state.World.Clock.DayNumber); break;
            case MethodGetShiftPhase: GdApi.SetReturnInt(rReturn, (long)state.World.Clock.CurrentShift); break;
            case MethodGetAmbientTemp: GdApi.SetReturnFloat(rReturn, state.World.AmbientTempC); break;
            case MethodGetAliveEntities: GdApi.SetReturnInt(rReturn, state.World.Entities.AliveCount); break;
            case MethodGetBuildingCount: GdApi.SetReturnInt(rReturn, state.World.Buildings.Count); break;
            case MethodGetCitizenCount: GdApi.SetReturnInt(rReturn, state.World.Citizens.Count); break;
            case MethodGetVehicleCount: GdApi.SetReturnInt(rReturn, state.World.Vehicles.Count); break;
            case MethodGetActiveChunkCount: GdApi.SetReturnInt(rReturn, state.World.Chunks.ChunkCount); break;
            case MethodGetInterpolationAlpha: GdApi.SetReturnFloat(rReturn, state.World.Clock.InterpolationAlpha); break;

            case MethodGetStateHashHex:
            {
                byte* hex = stackalloc byte[19];
                FormatHex64(state.World.ComputeStateHash(), hex);
                GdApi.SetReturnStringUtf8(rReturn, new ReadOnlySpan<byte>(hex, 19));
                break;
            }
            case MethodGetPlatformName:
                GdApi.SetReturnManagedString(rReturn, state.Platform.PlatformName);
                break;
            case MethodGetClockString:
                GdApi.SetReturnManagedString(rReturn, BuildClockString(state.World));
                break;
            case MethodGetAlertSummary:
                GdApi.SetReturnManagedString(rReturn, BuildAlertSummary(state.World));
                break;
            case MethodGetSelectedInspectorText:
                if (!RequireInt(args, argCount, 0, rError, out long inspId)) return;
                GdApi.SetReturnManagedString(rReturn, BuildInspectorText(state.World, (uint)inspId));
                break;

            case MethodCanPlaceBuilding:
            {
                if (!RequireInt(args, argCount, 0, rError, out long cpX)
                    || !RequireInt(args, argCount, 1, rError, out long cpY)
                    || !RequireInt(args, argCount, 2, rError, out long defRaw)) return;
                bool canPlace = defRaw >= 0 && defRaw <= ushort.MaxValue && state.World.CanPlaceBuildingAt((int)cpX, (int)cpY, (ushort)defRaw);
                GdApi.SetReturnBool(rReturn, canPlace);
                break;
            }

            case MethodGetDetailMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillDetailMultiMesh(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodGetAlertTargetTile:
            {
                if (!RequireInt(args, argCount, 0, rError, out long atIdx)) return;
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillAlertTargetTile(state, (int)atIdx, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }

            case MethodGetEconomySnapshot:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillEconomySnapshot(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetBuildingMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillBuildingMultiMesh(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetCitizenMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillCitizenMultiMesh(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetVehicleMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillVehicleMultiMesh(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetOverlayRgba8:
            {
                if (!RequireInt(args, argCount, 0, rError, out long ovMode)
                    || !RequireInt(args, argCount, 1, rError, out long ovX)
                    || !RequireInt(args, argCount, 2, rError, out long ovY)
                    || !RequireInt(args, argCount, 3, rError, out long ovW)
                    || !RequireInt(args, argCount, 4, rError, out long ovH)) return;
                GdPackedByteArray arr = default;
                GdApi.PackedByteArrayCtor(&arr, null);
                try { FillOverlayRgba8(state, (int)ovMode, (int)ovX, (int)ovY, (int)ovW, (int)ovH, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedByteArray(rReturn, &arr); }
                finally { GdApi.PackedByteArrayDtor(&arr); }
                break;
            }
            case MethodGetSurfaceRgba8:
            {
                if (!RequireInt(args, argCount, 0, rError, out long sfMinX)
                    || !RequireInt(args, argCount, 1, rError, out long sfMinY)
                    || !RequireInt(args, argCount, 2, rError, out long sfW)
                    || !RequireInt(args, argCount, 3, rError, out long sfH)) return;
                GdPackedByteArray arr = default;
                GdApi.PackedByteArrayCtor(&arr, null);
                try { FillSurfaceRgba8(state, (int)sfMinX, (int)sfMinY, (int)sfW, (int)sfH, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedByteArray(rReturn, &arr); }
                finally { GdApi.PackedByteArrayDtor(&arr); }
                break;
            }

            case MethodGetRenderRevisions:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillRenderRevisions(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetCitizenVitals:
            {
                if (!RequireInt(args, argCount, 0, rError, out long cvRaw)) return;
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillCitizenVitals(state, (uint)cvRaw, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodClearCombatSelection:
                if (!state.Faulted) ClearCombatSelection(state.World);
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodGetSelectableUnitsPacked:
            {
                if (!RequireBool(args, argCount, 0, rError, out bool suCiv)) return;
                GdPackedByteArray arr = default;
                GdApi.PackedByteArrayCtor(&arr, null);
                try { FillSelectableUnitsPacked(state, suCiv, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedByteArray(rReturn, &arr); }
                finally { GdApi.PackedByteArrayDtor(&arr); }
                break;
            }
            case MethodSelectUnitsPacked:
                if (!RequireBytes(args, argCount, 0, rError, out byte[] selBytes, maxBytes: 65_536)) return;
                GdApi.SetReturnInt(rReturn, state.Faulted ? 0 : SelectUnitsPacked(state.World, selBytes));
                break;
            case MethodInitExpeditionFirstWhiteout:
                if (!RequireInt(args, argCount, 0, rError, out long fwSeed) || !RequireInt(args, argCount, 1, rError, out long fwDiff)) return;
                InitExpeditionFirstWhiteout(state, (ulong)fwSeed, (int)fwDiff);
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodGetPlacementError:
                if (!RequireInt(args, argCount, 0, rError, out long peX) || !RequireInt(args, argCount, 1, rError, out long peY) || !RequireInt(args, argCount, 2, rError, out long peK)) return;
                if (peK < 0 || peK > ushort.MaxValue) { GdApi.SetReturnInt(rReturn, (long)PlacementError.InvalidBuilding); break; }
                GdApi.SetReturnInt(rReturn, (long)SpatialCollisionSystem.CheckPlacement(state.World, (int)peX, (int)peY, (ushort)peK));
                break;
            case MethodIsBuildingUnlocked:
                if (!RequireInt(args, argCount, 0, rError, out long ulK)) return;
                GdApi.SetReturnBool(rReturn, ulK >= 0 && ulK <= ushort.MaxValue && BuildingCatalog.IsBuildingUnlocked(state.World, (ushort)ulK));
                break;
            case MethodGetOnboardingStatus:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillOnboardingStatus(state.World, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodQueueVehicleProduction:
                if (!RequireInt(args, argCount, 0, rError, out long qB) || !RequireInt(args, argCount, 1, rError, out long qU)) return;
                bool qOk = !state.Faulted && qB > 0 && qB <= uint.MaxValue && qU >= 0 && qU <= byte.MaxValue
                    && state.World.QueueVehicleProductionImmediate(new EntityId((uint)qB), (byte)qU);
                GdApi.SetReturnBool(rReturn, qOk);
                break;
            case MethodToggleVehicleIdleWarm:
                if (!RequireInt(args, argCount, 0, rError, out long iwE)) return;
                if (!state.Faulted && iwE > 0 && iwE <= uint.MaxValue) ToggleVehicleIdleWarm(state, (uint)iwE);
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodSetSelectedUnitsStance:
                if (!RequireInt(args, argCount, 0, rError, out long stV)) return;
                if (!state.Faulted && stV >= 0 && stV <= (long)UnitStance.Retreat) { state.World.EnqueueCommand(SimCommand.SetUnitStance((byte)stV)); StepZeroIfHealthy(state); }
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodOrderArtilleryFireMission:
                if (!RequireFloat(args, argCount, 0, rError, out double fmX) || !RequireFloat(args, argCount, 1, rError, out double fmZ)) return;
                if (!state.Faulted && double.IsFinite(fmX) && double.IsFinite(fmZ)) { state.World.EnqueueCommand(SimCommand.OrderArtilleryFireMission((float)fmX, (float)fmZ)); StepZeroIfHealthy(state); }
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodRespondRadioUltimatum:
            {
                if (!RequireBool(args, argCount, 0, rError, out bool ruA)) return;
                bool okRu = false;
                if (!state.Faulted && state.World.RadioUltimatumActive != 0)
                {
                    byte ultF = state.World.RadioUltimatumFaction is >= 1 and <= 3 ? state.World.RadioUltimatumFaction : (byte)1;
                    if (ruA)
                    {
                        if (M5WarfareAndDiplomacySystem.IssueDiplomacyAction(state.World, ultF, 1))
                        {
                            state.World.RadioUltimatumActive = 0;
                            state.World.RadioUltimatumSecondsLeft = 0f;
                            state.World.NomadAppeasementCount++;
                            okRu = true;
                        }
                    }
                    else
                    {
                        state.World.RadioUltimatumActive = 0;
                        state.World.RadioUltimatumSecondsLeft = 0f;
                        RivalNomadAISystem.SpawnEscalatedRaidWave(state.World);
                        okRu = true;
                    }
                }
                GdApi.SetReturnBool(rReturn, okRu);
                break;
            }
            case MethodSetBuildingDistrict:
                if (!RequireInt(args, argCount, 0, rError, out long bdE) || !RequireInt(args, argCount, 1, rError, out long bdD)) return;
                if (!state.Faulted && bdE > 0 && bdE <= uint.MaxValue && bdD >= 0 && bdD < 8) { state.World.EnqueueCommand(SimCommand.AssignBuildingDistrict((int)bdE, (int)bdD)); StepZeroIfHealthy(state); }
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodCycleDistrictLogisticsPriority:
                if (!RequireInt(args, argCount, 0, rError, out long dpD)) return;
                if (!state.Faulted) CycleDistrictLogisticsPriority(state, (int)dpD);
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodToggleDistrictEvacuate:
                if (!RequireInt(args, argCount, 0, rError, out long evD)) return;
                if (!state.Faulted) ToggleDistrictEvacuate(state, (int)evD);
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodGetDistrictSummary:
                if (!RequireInt(args, argCount, 0, rError, out long dsD)) return;
                GdApi.SetReturnManagedString(rReturn, BuildDistrictSummary(state.World, (int)dsD));
                break;
            case MethodGetRadarContactsPacked:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillRadarContactsPacked(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetUnitStatusBarsPacked:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillUnitStatusBarsPacked(state, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetSelectedUnitsSummary:
                GdApi.SetReturnManagedString(rReturn, BuildSelectedUnitsSummary(state.World));
                break;
            case MethodGetAlertEntriesPacked:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                try { FillAlertEntriesPacked(state.World, &arr); GdApi.VariantDestroy(rReturn); GdApi.VariantFromPackedFloat32Array(rReturn, &arr); }
                finally { GdApi.PackedFloat32ArrayDtor(&arr); }
                break;
            }
            case MethodGetBuildingCatalogCost:
                if (!RequireInt(args, argCount, 0, rError, out long costKind)) return;
                GdApi.SetReturnFloat(rReturn, (costKind >= 0 && costKind <= ushort.MaxValue && BuildingCatalog.IsValidBuildingKind((ushort)costKind))
                    ? BuildingCatalog.Get((VisualKind)costKind).SteelCost : 0.0);
                break;
            case MethodGetTopVoiceCode:
                GetTopThoughts(state.World, out var topThought, out _, out _, out _, out _, out _);
                GdApi.SetReturnInt(rReturn, (long)topThought);
                break;
            case MethodIsFaulted:
                GdApi.SetReturnBool(rReturn, state.Faulted);
                break;
            case MethodGetSeed:
                GdApi.SetReturnInt(rReturn, (long)state.World.Seed);
                break;
            case MethodDemolishBuilding:
                if (!RequireInt(args, argCount, 0, rError, out long dmRaw)) return;
                GdApi.SetReturnBool(rReturn, !state.Faulted && dmRaw > 0 && dmRaw <= uint.MaxValue && state.World.DemolishBuildingImmediate(new EntityId((uint)dmRaw)));
                break;
            case MethodGarrisonBunker:
                if (!RequireInt(args, argCount, 0, rError, out long gbRaw)) return;
                GdApi.SetReturnBool(rReturn, !state.Faulted && gbRaw > 0 && gbRaw <= uint.MaxValue && state.World.GarrisonBunkerImmediate(new EntityId((uint)gbRaw)));
                break;
            case MethodUngarrisonBunker:
                if (!RequireInt(args, argCount, 0, rError, out long ubRaw)) return;
                GdApi.SetReturnBool(rReturn, !state.Faulted && ubRaw > 0 && ubRaw <= uint.MaxValue && state.World.UngarrisonBunkerImmediate(new EntityId((uint)ubRaw)));
                break;
            case MethodTickPlatformCallbacks:
                state.Platform.RunCallbacks();
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodSyncAchievementUnlocked:
                if (!RequireBytes(args, argCount, 0, rError, out byte[] achBytes, maxBytes: 64)) return;
                if (!state.Faulted && achBytes.Length > 0)
                    state.Platform.UnlockAchievement(Encoding.UTF8.GetString(achBytes));
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodSetColorblindMode:
                if (!RequireBool(args, argCount, 0, rError, out bool cbEn)) return;
                if (!state.Faulted) state.ColorblindMode = cbEn;
                GdApi.SetReturnNil(rReturn);
                break;
            case MethodGetSelectedBuildingDefId:
                if (!RequireInt(args, argCount, 0, rError, out long selRaw)) return;
                if (selRaw < 0 || selRaw > uint.MaxValue)
                {
                    GdApi.SetReturnInt(rReturn, 0L);
                    break;
                }
                EntityId selEnt = new((uint)selRaw);
                GdApi.SetReturnInt(rReturn, state.World.Buildings.Has(selEnt) ? state.World.Buildings.GetRef(selEnt).DefId : 0L);
                break;
            case MethodGetDifficulty:
                GdApi.SetReturnInt(rReturn, (long)state.World.Difficulty);
                break;

            default:
                if (rError != null) rError->Error = GdConstants.CallErrorInvalidMethod;
                break;
        }
        }
        catch (Exception ex)
        {
            state.Faulted = true;
            GdApi.LogErrorSafeException("ColdCrank CallMethod failed\0"u8, ex);
            GdApi.SetReturnNil(rReturn);
            if (rError != null) rError->Error = GdConstants.CallErrorInvalidMethod;
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void PtrCallMethod(void* methodUserdata, void* instance, void** args, void* rRet)
    {
        SimBridgeState? state = GetState(instance);
        if (state == null)
        {
            return;
        }

        int methodId = (int)(nint)methodUserdata;
        try
        {
        switch (methodId)
        {
            case MethodInitDemoWorld:
                if (!HasPtrArgs(args, 2)) return;
                InitDemoWorld(state, (ulong)(*(long*)args[0]), (int)Math.Clamp(*(long*)args[1], 0L, 20_000L));
                break;
            case MethodInitM0aParityScenario:
                InitM0aParityScenario(state);
                break;
            case MethodInitM1StarterCity:
                if (!HasPtrArgs(args, 1)) return;
                InitM1StarterCity(state, (ulong)(*(long*)args[0]));
                break;
            case MethodInitM2BlizzardCity:
                if (!HasPtrArgs(args, 1)) return;
                InitM2BlizzardCity(state, (ulong)(*(long*)args[0]));
                break;
            case MethodInitM3SliceCity:
                if (!HasPtrArgs(args, 1)) return;
                InitM3SliceCity(state, (ulong)(*(long*)args[0]));
                break;
            case MethodBoxSelectUnits:
                if (!HasPtrArgs(args, 5) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    double bx0 = *(double*)args[0], bz0 = *(double*)args[1], bx1 = *(double*)args[2], bz1 = *(double*)args[3];
                    *(long*)rRet = (state.Faulted || !double.IsFinite(bx0) || !double.IsFinite(bz0) || !double.IsFinite(bx1) || !double.IsFinite(bz1))
                        ? 0L
                        : state.World.BoxSelectUnits((float)bx0, (float)bz0, (float)bx1, (float)bz1, (*(byte*)args[4]) != 0);
                }
                break;
            case MethodIssueRtsOrder:
                if (!HasPtrArgs(args, 2)) return;
                {
                    double rx = *(double*)args[0], rz = *(double*)args[1];
                    if (!state.Faulted && double.IsFinite(rx) && double.IsFinite(rz))
                    {
                        state.World.EnqueueCommand(SimCommand.OrderUnitMoveAttack((float)rx, (float)rz));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodSetRuinDestiny:
                if (!HasPtrArgs(args, 2)) return;
                {
                    long rde = *(long*)args[0], rdd = *(long*)args[1];
                    if (!state.Faulted && rde > 0 && rde <= uint.MaxValue && rdd >= 0 && rdd <= byte.MaxValue)
                    {
                        state.World.EnqueueCommand(SimCommand.SetRuinDestiny((int)rde, (byte)rdd));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodToggleMilitiaMobilization:
                if (!state.Faulted)
                {
                    state.World.EnqueueCommand(SimCommand.ToggleMilitia());
                    StepZeroIfHealthy(state);
                }
                break;
            case MethodToggleDualFactoryRetool:
                if (!HasPtrArgs(args, 1)) return;
                {
                    long dfe = *(long*)args[0];
                    if (!state.Faulted && dfe > 0 && dfe <= uint.MaxValue)
                    {
                        state.World.EnqueueCommand(SimCommand.ToggleDualFactoryRetool((int)dfe));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodSpawnNomadRaid:
                if (!state.Faulted)
                {
                    state.World.EnqueueCommand(SimCommand.SpawnNomadRaid());
                    StepZeroIfHealthy(state);
                }
                break;
            case MethodCycleDistrictRuinPolicy:
                if (!HasPtrArgs(args, 1)) return;
                {
                    long drp = *(long*)args[0];
                    if (!state.Faulted && drp >= 0 && drp < 8) CycleDistrictRuinPolicy(state, (int)drp);
                }
                break;
            case MethodGetMilestonesSummary:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildMilestonesSummary(state.World));
                break;
            case MethodDrainAudioEvents:
                if (rRet == null) return;
                FillAndDrainAudioEvents(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodSavePortableBytes:
                if (rRet == null) return;
                FillPortableSaveBytes(state, (GdPackedByteArray*)rRet);
                break;
            case MethodLoadPortableBytes:
            {
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                byte[] bytes = GdApi.ReadManagedBytesFromPacked((GdPackedByteArray*)args[0]);
                *(byte*)rRet = TryLoadPortableBytes(state, bytes) ? (byte)1 : (byte)0;
                break;
            }
            case MethodSaveControlGroup:
                if (!HasPtrArgs(args, 1)) return;
                if (!state.Faulted) state.World.SaveControlGroup((int)Math.Clamp(*(long*)args[0], int.MinValue, int.MaxValue));
                break;
            case MethodRecallControlGroup:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                *(long*)rRet = state.Faulted ? 0L : state.World.RecallControlGroup((int)Math.Clamp(*(long*)args[0], int.MinValue, int.MaxValue));
                break;
            case MethodGetSelectedCombatCount:
                if (rRet == null) return;
                *(long*)rRet = CountSelectedCombatUnits(state.World);
                break;
            case MethodGetActiveFirePositions:
                if (rRet == null) return;
                FillActiveFirePositions(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodApplyLocalizationUtf8:
            {
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                byte[] bytes = GdApi.ReadManagedBytesFromPacked((GdPackedByteArray*)args[0], maxBytes: 131_072);
                *(long*)rRet = bytes.Length == 0 ? 0 : LocalizationTable.ApplyUtf8TabSeparated(bytes);
                break;
            }
            case MethodGetEntityKind:
            {
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                long ekRaw = *(long*)args[0];
                *(long*)rRet = (ekRaw >= 0 && ekRaw <= uint.MaxValue) ? GetEntityKind(state.World, (uint)ekRaw) : 0;
                break;
            }
            case MethodGetArchetypeMultiMeshBuffer:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillArchetypeMultiMesh(state, (int)(*(long*)args[0]), (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetArticulatedMultiMeshBuffer:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillArticulatedMultiMesh(state, (int)(*(long*)args[0]), (GdPackedFloat32Array*)rRet);
                break;
            case MethodInitM5FrontierCity:
            {
                ulong seed = HasPtrArgs(args, 1) ? (ulong)(*(long*)args[0]) : 0x1337C01DC2A4UL;
                SimulationWorld nextW = new(seed, enableM5: true);
                nextW.PopulateM5FrontierWarScenario();
                state.World = nextW;
                state.ClearClientVisualCaches();
                state.Faulted = false;
                break;
            }
            case MethodIssueDiplomacyAction:
            {
                if (!HasPtrArgs(args, 2) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                long dipFac = *(long*)args[0];
                long dipAct = *(long*)args[1];
                if (state.Faulted || dipFac < 1 || dipFac > 3 || dipAct < 1 || dipAct > 3)
                {
                    *(byte*)rRet = 0;
                    break;
                }
                *(byte*)rRet = M5WarfareAndDiplomacySystem.IssueDiplomacyAction(
                    state.World, (byte)dipFac, (byte)dipAct) ? (byte)1 : (byte)0;
                break;
            }
            case MethodGetDiplomacySummary:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, state.World.BuildDiplomacySummary());
                break;
            case MethodGetM5StatusSnapshot:
                if (rRet == null) return;
                FillM5StatusSnapshot(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetAchievementsUnlocked:
                if (rRet == null) return;
                SyncPlatformAchievements(state);
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, state.Platform.GetUnlockedAchievementsSummary());
                break;
            case MethodDrainCombatVfx:
                if (rRet == null) return;
                FillAndDrainCombatVfx(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodInitM8InfiniteFrontier:
            {
                ulong seed = HasPtrArgs(args, 1) ? (ulong)(*(long*)args[0]) : 0x1337C01DC2A4UL;
                int diff = HasPtrArgs(args, 2) ? (int)Math.Clamp(*(long*)args[1], 0L, 2L) : 0;
                SimulationWorld nextW = new(seed, enableM8: true);
                nextW.PopulateM8InfiniteFrontierScenario((DifficultyMode)diff);
                state.World = nextW;
                state.ClearClientVisualCaches();
                state.Faulted = false;
                break;
            }
            case MethodStreamFrontierAround:
                if (!HasPtrArgs(args, 2) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    long sfx = *(long*)args[0], sfy = *(long*)args[1];
                    *(long*)rRet = (state.Faulted || sfx < int.MinValue || sfx > int.MaxValue || sfy < int.MinValue || sfy > int.MaxValue)
                        ? 0L
                        : InfiniteFrontierSystem.StreamFrontierAround(state.World, (int)sfx, (int)sfy);
                }
                break;
            case MethodGetMatchStatus:
                if (rRet == null) return;
                FillMatchStatus(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetActiveDepositsSummary:
                if (!HasPtrArgs(args, 2) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    long dx = *(long*)args[0], dy = *(long*)args[1];
                    GdApi.SetReturnManagedStringPtr((GdString*)rRet, (dx < int.MinValue || dx > int.MaxValue || dy < int.MinValue || dy > int.MaxValue)
                        ? string.Empty : state.World.BuildChunkDepositsSummary((int)dx, (int)dy));
                }
                break;
            case MethodAcceptEndlessContinue:
                if (!state.Faulted)
                {
                    state.World.EndlessContinueAccepted = 1;
                    state.World.MatchOutcome = InfiniteFrontierSystem.OutcomeOngoing;
                }
                break;
            case MethodInitSandboxMetropolis:
            {
                ulong seed = HasPtrArgs(args, 1) ? (ulong)(*(long*)args[0]) : 0xC01DC2A45A4DB07UL;
                SimulationWorld nextW = new(seed, enableM8: true);
                nextW.PopulateSandboxMetropolisScenario();
                state.World = nextW;
                state.ClearClientVisualCaches();
                state.Faulted = false;
                break;
            }
            case MethodGetForecastString:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildForecastString(state.World));
                break;
            case MethodGetClimateTier:
                if (rRet == null) return;
                *(long*)rRet = (long)state.World.Climate.CurrentTier;
                break;
            case MethodGetOpticalVisibility:
                if (rRet == null) return;
                *(double*)rRet = state.World.Climate.OpticalVisibility;
                break;
            case MethodToggleDistrictBlizzardPolicy:
                if (!HasPtrArgs(args, 1)) return;
                { long dbp = *(long*)args[0]; if (!state.Faulted && dbp >= 0 && dbp < 8) ToggleDistrictBlizzardPolicy(state, (int)dbp); }
                break;
            case MethodGetDistrictBlizzardPolicy:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                { long gdbp = *(long*)args[0]; *(long*)rRet = (gdbp >= 0 && gdbp < 8) ? GetDistrictBlizzardPolicy(state, (int)gdbp) : 0L; }
                break;
            case MethodTriggerEngineerPurge:
                if (!HasPtrArgs(args, 1)) return;
                {
                    long ep = *(long*)args[0];
                    if (!state.Faulted && ep > 0 && ep <= uint.MaxValue)
                    {
                        state.World.EnqueueCommand(SimCommand.TriggerEngineerPurge((int)ep));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodGetSelectableEntityAtWorld:
                if (!HasPtrArgs(args, 2) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    double swx = *(double*)args[0], swz = *(double*)args[1];
                    *(long*)rRet = (!double.IsFinite(swx) || !double.IsFinite(swz)) ? 0L : state.World.FindSelectableEntityAtWorld((float)swx, (float)swz).Raw;
                }
                break;
            case MethodGetEntityWorldPos:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillEntityWorldPos(state, (uint)(*(long*)args[0]), (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetCityVoicesSummary:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildCityVoicesSummary(state.World));
                break;
            case MethodFindCitizenWithTopThought:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                *(long*)rRet = FindCitizenWithTopThought(state.World, (int)(*(long*)args[0])).Raw;
                break;
            case MethodStepRealTime:
                if (!HasPtrArgs(args, 1)) return;
                StepRealTimeInternal(state, *(double*)args[0]);
                break;
            case MethodSetSpeed:
                if (!HasPtrArgs(args, 1)) return;
                if (!state.Faulted) SetSpeed(state, (int)Math.Clamp(*(long*)args[0], 0L, 4L));
                break;
            case MethodSetAmbientTemp:
                if (!HasPtrArgs(args, 1)) return;
                {
                    double at = *(double*)args[0];
                    if (!state.Faulted && double.IsFinite(at))
                    {
                        state.World.EnqueueCommand(SimCommand.SetAmbientTemp((float)at));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodPlaceBuilding:
                if (!HasPtrArgs(args, 4)) return;
                {
                    long bx = *(long*)args[0], by = *(long*)args[1], bd = *(long*)args[2], br = *(long*)args[3];
                    if (!state.Faulted && bx >= int.MinValue && bx <= int.MaxValue && by >= int.MinValue && by <= int.MaxValue)
                    {
                        state.World.EnqueueCommand(SimCommand.PlaceBuilding(
                            (int)bx, (int)by, bd >= 0 && bd <= ushort.MaxValue ? (ushort)bd : (ushort)0,
                            districtId: 0, rotationStep45: (byte)(br & 7)));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodPlaceRoad:
                if (!HasPtrArgs(args, 3)) return;
                {
                    long rx = *(long*)args[0], ry = *(long*)args[1], rt = *(long*)args[2];
                    if (!state.Faulted && rx >= int.MinValue && rx <= int.MaxValue && ry >= int.MinValue && ry <= int.MaxValue && rt >= 0 && rt <= byte.MaxValue)
                    {
                        state.World.EnqueueCommand(SimCommand.PlaceRoad((int)rx, (int)ry, (byte)rt));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodToggleDistrictAlarm:
                if (!HasPtrArgs(args, 2)) return;
                {
                    long da = *(long*)args[0];
                    if (!state.Faulted && da >= 0 && da < 8)
                    {
                        state.World.EnqueueCommand(SimCommand.SetDistrictAlarm((int)da, (*(byte*)args[1]) != 0));
                        StepZeroIfHealthy(state);
                    }
                }
                break;
            case MethodToggleAdditiveDiesel:
                if (!HasPtrArgs(args, 1)) return;
                if (!state.Faulted) state.World.SetDistrictAdditiveDiesel(-1, (*(byte*)args[0]) != 0);
                break;
            case MethodToggleValveOpen:
                if (!HasPtrArgs(args, 1)) return;
                { long vo = *(long*)args[0]; if (!state.Faulted && vo > 0 && vo <= uint.MaxValue) ToggleValveOpen(state, (uint)vo); }
                break;
            case MethodCycleValvePriority:
                if (!HasPtrArgs(args, 1)) return;
                { long vp = *(long*)args[0]; if (!state.Faulted && vp > 0 && vp <= uint.MaxValue) CycleValvePriority(state, (uint)vp); }
                break;
            case MethodCycleValveFluid:
                if (!HasPtrArgs(args, 1)) return;
                { long vf = *(long*)args[0]; if (!state.Faulted && vf > 0 && vf <= uint.MaxValue) CycleValveFluid(state, (uint)vf); }
                break;
            case MethodCycleBuildingShiftMode:
                if (!HasPtrArgs(args, 1)) return;
                { long bs = *(long*)args[0]; if (!state.Faulted && bs > 0 && bs <= uint.MaxValue) CycleBuildingShiftMode(state, (uint)bs); }
                break;
            case MethodGetEntityAtTile:
                if (!HasPtrArgs(args, 2) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                *(long*)rRet = state.World.FindBuildingAtTile((int)(*(long*)args[0]), (int)(*(long*)args[1]), 2).Raw;
                break;

            case MethodGetTick: if (rRet == null) return; *(long*)rRet = state.World.Clock.Tick; break;
            case MethodGetSpeed: if (rRet == null) return; *(long*)rRet = (long)state.World.Clock.Speed; break;
            case MethodGetDayNumber: if (rRet == null) return; *(long*)rRet = state.World.Clock.DayNumber; break;
            case MethodGetShiftPhase: if (rRet == null) return; *(long*)rRet = (long)state.World.Clock.CurrentShift; break;
            case MethodGetAmbientTemp: if (rRet == null) return; *(double*)rRet = state.World.AmbientTempC; break;
            case MethodGetAliveEntities: if (rRet == null) return; *(long*)rRet = state.World.Entities.AliveCount; break;
            case MethodGetBuildingCount: if (rRet == null) return; *(long*)rRet = state.World.Buildings.Count; break;
            case MethodGetCitizenCount: if (rRet == null) return; *(long*)rRet = state.World.Citizens.Count; break;
            case MethodGetVehicleCount: if (rRet == null) return; *(long*)rRet = state.World.Vehicles.Count; break;
            case MethodGetActiveChunkCount: if (rRet == null) return; *(long*)rRet = state.World.Chunks.ChunkCount; break;
            case MethodGetInterpolationAlpha: if (rRet == null) return; *(double*)rRet = state.World.Clock.InterpolationAlpha; break;

            case MethodGetStateHashHex:
            {
                if (rRet == null) return;
                byte* hex = stackalloc byte[19];
                FormatHex64(state.World.ComputeStateHash(), hex);
                GdApi.SetReturnStringPtrUtf8((GdString*)rRet, new ReadOnlySpan<byte>(hex, 19));
                break;
            }
            case MethodGetPlatformName:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, state.Platform.PlatformName);
                break;
            case MethodGetClockString:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildClockString(state.World));
                break;
            case MethodGetAlertSummary:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildAlertSummary(state.World));
                break;
            case MethodGetSelectedInspectorText:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildInspectorText(state.World, (uint)(*(long*)args[0])));
                break;
            case MethodCanPlaceBuilding:
            {
                if (!HasPtrArgs(args, 3) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                long defRaw = *(long*)args[2];
                *(byte*)rRet = (defRaw >= 0 && defRaw <= ushort.MaxValue && state.World.CanPlaceBuildingAt(
                    (int)(*(long*)args[0]),
                    (int)(*(long*)args[1]),
                    (ushort)defRaw)) ? (byte)1 : (byte)0;
                break;
            }
            case MethodGetDetailMultiMeshBuffer:
                if (rRet == null) return;
                FillDetailMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetAlertTargetTile:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillAlertTargetTile(state, (int)(*(long*)args[0]), (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetEconomySnapshot:
                if (rRet == null) return;
                FillEconomySnapshot(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetBuildingMultiMeshBuffer:
                if (rRet == null) return;
                FillBuildingMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetCitizenMultiMeshBuffer:
                if (rRet == null) return;
                FillCitizenMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetVehicleMultiMeshBuffer:
                if (rRet == null) return;
                FillVehicleMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetOverlayRgba8:
                if (!HasPtrArgs(args, 5) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillOverlayRgba8(
                    state,
                    (int)(*(long*)args[0]),
                    (int)(*(long*)args[1]),
                    (int)(*(long*)args[2]),
                    (int)(*(long*)args[3]),
                    (int)(*(long*)args[4]),
                    (GdPackedByteArray*)rRet);
                break;
            case MethodGetSurfaceRgba8:
                if (!HasPtrArgs(args, 4) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillSurfaceRgba8(
                    state,
                    (int)(*(long*)args[0]),
                    (int)(*(long*)args[1]),
                    (int)(*(long*)args[2]),
                    (int)(*(long*)args[3]),
                    (GdPackedByteArray*)rRet);
                break;
            case MethodGetRenderRevisions:
                if (rRet == null) return;
                FillRenderRevisions(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetCitizenVitals:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillCitizenVitals(state, (uint)(*(long*)args[0]), (GdPackedFloat32Array*)rRet);
                break;
            case MethodClearCombatSelection:
                if (!state.Faulted) ClearCombatSelection(state.World);
                break;
            case MethodGetSelectableUnitsPacked:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                FillSelectableUnitsPacked(state, (*(byte*)args[0]) != 0, (GdPackedByteArray*)rRet);
                break;
            case MethodSelectUnitsPacked:
            {
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                byte[] selBytes = GdApi.ReadManagedBytesFromPacked((GdPackedByteArray*)args[0], maxBytes: 65_536);
                *(long*)rRet = state.Faulted ? 0L : SelectUnitsPacked(state.World, selBytes);
                break;
            }
            case MethodInitExpeditionFirstWhiteout:
                if (!HasPtrArgs(args, 2)) return;
                InitExpeditionFirstWhiteout(state, (ulong)(*(long*)args[0]), (int)(*(long*)args[1]));
                break;
            case MethodGetPlacementError:
                if (!HasPtrArgs(args, 3) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    long kVal = *(long*)args[2];
                    *(long*)rRet = (kVal < 0 || kVal > ushort.MaxValue) ? (long)PlacementError.InvalidBuilding : (long)SpatialCollisionSystem.CheckPlacement(state.World, (int)(*(long*)args[0]), (int)(*(long*)args[1]), (ushort)kVal);
                }
                break;
            case MethodIsBuildingUnlocked:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    long ulVal = *(long*)args[0];
                    *(byte*)rRet = (ulVal >= 0 && ulVal <= ushort.MaxValue && BuildingCatalog.IsBuildingUnlocked(state.World, (ushort)ulVal)) ? (byte)1 : (byte)0;
                }
                break;
            case MethodGetOnboardingStatus:
                if (rRet == null) return;
                FillOnboardingStatus(state.World, (GdPackedFloat32Array*)rRet);
                break;
            case MethodQueueVehicleProduction:
                if (!HasPtrArgs(args, 2)) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    long pqB = *(long*)args[0];
                    long pqU = *(long*)args[1];
                    bool pqOk = !state.Faulted && pqB > 0 && pqB <= uint.MaxValue && pqU >= 0 && pqU <= byte.MaxValue
                        && state.World.QueueVehicleProductionImmediate(new EntityId((uint)pqB), (byte)pqU);
                    if (rRet != null) *(byte*)rRet = pqOk ? (byte)1 : (byte)0;
                }
                break;
            case MethodToggleVehicleIdleWarm:
                if (!HasPtrArgs(args, 1)) return;
                { long pIw = *(long*)args[0]; if (!state.Faulted && pIw > 0 && pIw <= uint.MaxValue) ToggleVehicleIdleWarm(state, (uint)pIw); }
                break;
            case MethodSetSelectedUnitsStance:
                if (!HasPtrArgs(args, 1)) return;
                { long pSt = *(long*)args[0]; if (!state.Faulted && pSt >= 0 && pSt <= (long)UnitStance.Retreat) { state.World.EnqueueCommand(SimCommand.SetUnitStance((byte)pSt)); StepZeroIfHealthy(state); } }
                break;
            case MethodOrderArtilleryFireMission:
                if (!HasPtrArgs(args, 2)) return;
                { double pfx = *(double*)args[0], pfz = *(double*)args[1]; if (!state.Faulted && double.IsFinite(pfx) && double.IsFinite(pfz)) { state.World.EnqueueCommand(SimCommand.OrderArtilleryFireMission((float)pfx, (float)pfz)); StepZeroIfHealthy(state); } }
                break;
            case MethodRespondRadioUltimatum:
                if (!HasPtrArgs(args, 1)) { if (rRet != null) *(byte*)rRet = 0; return; }
                {
                    bool ruA = (*(byte*)args[0]) != 0;
                    bool okRu = false;
                    if (!state.Faulted && state.World.RadioUltimatumActive != 0)
                    {
                        byte ultF = state.World.RadioUltimatumFaction is >= 1 and <= 3 ? state.World.RadioUltimatumFaction : (byte)1;
                        if (ruA)
                        {
                            if (M5WarfareAndDiplomacySystem.IssueDiplomacyAction(state.World, ultF, 1))
                            {
                                state.World.RadioUltimatumActive = 0;
                                state.World.RadioUltimatumSecondsLeft = 0f;
                                state.World.NomadAppeasementCount++;
                                okRu = true;
                            }
                        }
                        else
                        {
                            state.World.RadioUltimatumActive = 0;
                            state.World.RadioUltimatumSecondsLeft = 0f;
                            RivalNomadAISystem.SpawnEscalatedRaidWave(state.World);
                            okRu = true;
                        }
                    }
                    if (rRet != null) *(byte*)rRet = okRu ? (byte)1 : (byte)0;
                }
                break;
            case MethodSetBuildingDistrict:
                if (!HasPtrArgs(args, 2)) return;
                { long pBe = *(long*)args[0], pBd = *(long*)args[1]; if (!state.Faulted && pBe > 0 && pBe <= uint.MaxValue && pBd >= 0 && pBd < 8) { state.World.EnqueueCommand(SimCommand.AssignBuildingDistrict((int)pBe, (int)pBd)); StepZeroIfHealthy(state); } }
                break;
            case MethodCycleDistrictLogisticsPriority:
                if (!HasPtrArgs(args, 1)) return;
                if (!state.Faulted) CycleDistrictLogisticsPriority(state, (int)(*(long*)args[0]));
                break;
            case MethodToggleDistrictEvacuate:
                if (!HasPtrArgs(args, 1)) return;
                if (!state.Faulted) ToggleDistrictEvacuate(state, (int)(*(long*)args[0]));
                break;
            case MethodGetDistrictSummary:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildDistrictSummary(state.World, (int)(*(long*)args[0])));
                break;
            case MethodGetRadarContactsPacked:
                if (rRet == null) return;
                FillRadarContactsPacked(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetUnitStatusBarsPacked:
                if (rRet == null) return;
                FillUnitStatusBarsPacked(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetSelectedUnitsSummary:
                if (rRet == null) return;
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildSelectedUnitsSummary(state.World));
                break;
            case MethodGetAlertEntriesPacked:
                if (rRet == null) return;
                FillAlertEntriesPacked(state.World, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetBuildingCatalogCost:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    long ck = *(long*)args[0];
                    *(double*)rRet = (ck >= 0 && ck <= ushort.MaxValue && BuildingCatalog.IsValidBuildingKind((ushort)ck))
                        ? BuildingCatalog.Get((VisualKind)ck).SteelCost : 0.0;
                }
                break;
            case MethodGetTopVoiceCode:
                if (rRet == null) return;
                GetTopThoughts(state.World, out var topVoice, out _, out _, out _, out _, out _);
                *(long*)rRet = (long)topVoice;
                break;
            case MethodIsFaulted:
                if (rRet == null) return;
                *(byte*)rRet = state.Faulted ? (byte)1 : (byte)0;
                break;
            case MethodGetSeed:
                if (rRet == null) return;
                *(long*)rRet = unchecked((long)state.World.Seed);
                break;
            case MethodDemolishBuilding:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                { long pv = *(long*)args[0]; *(byte*)rRet = (!state.Faulted && pv > 0 && pv <= uint.MaxValue && state.World.DemolishBuildingImmediate(new EntityId((uint)pv))) ? (byte)1 : (byte)0; }
                break;
            case MethodGarrisonBunker:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                { long pv = *(long*)args[0]; *(byte*)rRet = (!state.Faulted && pv > 0 && pv <= uint.MaxValue && state.World.GarrisonBunkerImmediate(new EntityId((uint)pv))) ? (byte)1 : (byte)0; }
                break;
            case MethodUngarrisonBunker:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                { long pv = *(long*)args[0]; *(byte*)rRet = (!state.Faulted && pv > 0 && pv <= uint.MaxValue && state.World.UngarrisonBunkerImmediate(new EntityId((uint)pv))) ? (byte)1 : (byte)0; }
                break;
            case MethodTickPlatformCallbacks:
                state.Platform.RunCallbacks();
                break;
            case MethodSyncAchievementUnlocked:
                if (!state.Faulted && HasPtrArgs(args, 1))
                {
                    byte[] achBytes = GdApi.ReadManagedBytesFromPacked((GdPackedByteArray*)args[0], maxBytes: 64);
                    if (achBytes.Length > 0)
                        state.Platform.UnlockAchievement(Encoding.UTF8.GetString(achBytes));
                }
                break;
            case MethodSetColorblindMode:
                if (!HasPtrArgs(args, 1)) return;
                if (!state.Faulted) state.ColorblindMode = (*(byte*)args[0]) != 0;
                break;
            case MethodGetSelectedBuildingDefId:
                if (!HasPtrArgs(args, 1) || rRet == null) { WriteSafeDefaultPtrReturn(methodId, rRet); return; }
                {
                    long rawSel = *(long*)args[0];
                    if (rawSel < 0 || rawSel > uint.MaxValue) { *(long*)rRet = 0L; break; }
                    EntityId selEnt = new((uint)rawSel);
                    *(long*)rRet = state.World.Buildings.Has(selEnt) ? state.World.Buildings.GetRef(selEnt).DefId : 0L;
                }
                break;
            case MethodGetDifficulty:
                if (rRet == null) return;
                *(long*)rRet = (long)state.World.Difficulty;
                break;
        }
        }
        catch (Exception ex)
        {
            state.Faulted = true;
            GdApi.LogErrorSafeException("ColdCrank PtrCallMethod failed\0"u8, ex);
            try { WriteSafeDefaultPtrReturn(methodId, rRet); } catch { }
        }
    }

    private static void WriteSafeDefaultPtrReturn(int methodId, void* rRet)
    {
        if (rRet == null) return;
        switch (methodId)
        {
            case MethodBoxSelectUnits:
            case MethodRecallControlGroup:
            case MethodGetSelectedCombatCount:
            case MethodApplyLocalizationUtf8:
            case MethodGetEntityKind:
            case MethodStreamFrontierAround:
            case MethodGetClimateTier:
            case MethodGetDistrictBlizzardPolicy:
            case MethodGetSelectableEntityAtWorld:
            case MethodFindCitizenWithTopThought:
            case MethodGetEntityAtTile:
            case MethodGetTick:
            case MethodGetSpeed:
            case MethodGetDayNumber:
            case MethodGetShiftPhase:
            case MethodGetAliveEntities:
            case MethodGetBuildingCount:
            case MethodGetCitizenCount:
            case MethodGetVehicleCount:
            case MethodGetActiveChunkCount:
                *(long*)rRet = 0L;
                break;
            case MethodLoadPortableBytes:
            case MethodIssueDiplomacyAction:
            case MethodCanPlaceBuilding:
                *(byte*)rRet = 0;
                break;
            case MethodGetOpticalVisibility:
            case MethodGetAmbientTemp:
            case MethodGetInterpolationAlpha:
                *(double*)rRet = 0.0;
                break;
            case MethodGetMilestonesSummary:
            case MethodGetDiplomacySummary:
            case MethodGetAchievementsUnlocked:
            case MethodGetActiveDepositsSummary:
            case MethodGetForecastString:
            case MethodGetCityVoicesSummary:
            case MethodGetStateHashHex:
            case MethodGetPlatformName:
            case MethodGetClockString:
            case MethodGetAlertSummary:
            case MethodGetSelectedInspectorText:
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, string.Empty);
                break;
            case MethodDrainAudioEvents:
            case MethodGetActiveFirePositions:
            case MethodGetArchetypeMultiMeshBuffer:
            case MethodGetArticulatedMultiMeshBuffer:
            case MethodGetM5StatusSnapshot:
            case MethodDrainCombatVfx:
            case MethodGetMatchStatus:
            case MethodGetEntityWorldPos:
            case MethodGetDetailMultiMeshBuffer:
            case MethodGetAlertTargetTile:
            case MethodGetEconomySnapshot:
            case MethodGetBuildingMultiMeshBuffer:
            case MethodGetCitizenMultiMeshBuffer:
            case MethodGetVehicleMultiMeshBuffer:
            case MethodGetRenderRevisions:
            case MethodGetCitizenVitals:
                GdApi.ResizePackedFloat32((GdPackedFloat32Array*)rRet, 0);
                break;
            case MethodSavePortableBytes:
            case MethodGetOverlayRgba8:
            case MethodGetSurfaceRgba8:
            case MethodGetSelectableUnitsPacked:
                GdApi.ResizePackedByte((GdPackedByteArray*)rRet, 0);
                break;
            case MethodSelectUnitsPacked:
            case MethodGetPlacementError:
                *(long*)rRet = 0L;
                break;
            case MethodIsBuildingUnlocked:
                *(byte*)rRet = 0;
                break;
            case MethodGetOnboardingStatus:
            case MethodGetRadarContactsPacked:
            case MethodGetUnitStatusBarsPacked:
                GdApi.ResizePackedFloat32((GdPackedFloat32Array*)rRet, 0);
                break;
            case MethodGetDistrictSummary:
            case MethodGetSelectedUnitsSummary:
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, string.Empty);
                break;
            case MethodGetAlertEntriesPacked:
                GdApi.ResizePackedFloat32((GdPackedFloat32Array*)rRet, 0);
                break;
            case MethodGetBuildingCatalogCost:
                *(double*)rRet = 0.0;
                break;
            case MethodGetTopVoiceCode:
            case MethodGetSeed:
            case MethodGetSelectedBuildingDefId:
            case MethodGetDifficulty:
                *(long*)rRet = 0L;
                break;
            case MethodIsFaulted:
                *(byte*)rRet = 1;
                break;
            case MethodQueueVehicleProduction:
            case MethodRespondRadioUltimatum:
            case MethodDemolishBuilding:
            case MethodGarrisonBunker:
            case MethodUngarrisonBunker:
                *(byte*)rRet = 0;
                break;
            default:
                break;
        }
    }

    private static void SetSpeed(SimBridgeState state, int speedCode)
    {
        SimSpeed spd = speedCode switch
        {
            0 => SimSpeed.Paused,
            1 => SimSpeed.Normal1x,
            2 => SimSpeed.Fast2x,
            4 => SimSpeed.Ultra4x,
            _ => state.World.Clock.Speed,
        };
        state.World.EnqueueCommand(SimCommand.SetSpeed(spd));
        StepZeroIfHealthy(state);
    }

    private static void ToggleValveOpen(SimBridgeState state, uint entityRaw)
    {
        EntityId id = new(entityRaw);
        if (!state.World.Valves.Has(id))
        {
            return;
        }

        bool nextOpen = state.World.Valves.GetRef(id).IsOpen == 0;
        state.World.EnqueueCommand(SimCommand.ToggleValveOpen((int)entityRaw, nextOpen));
        StepZeroIfHealthy(state);
    }

    private static void CycleValvePriority(SimBridgeState state, uint entityRaw)
    {
        EntityId id = new(entityRaw);
        if (!state.World.Valves.Has(id))
        {
            return;
        }

        LogisticsPriority cur = state.World.Valves.GetRef(id).Priority;
        byte next = (byte)(((int)cur + 1) % 3);
        state.World.EnqueueCommand(SimCommand.SetValvePriority((int)entityRaw, next));
        StepZeroIfHealthy(state);
    }

    private static void CycleValveFluid(SimBridgeState state, uint entityRaw)
    {
        EntityId id = new(entityRaw);
        if (!state.World.Valves.Has(id))
        {
            return;
        }

        FluidType cur = state.World.Valves.GetRef(id).InjectedFluid;
        byte next = cur == FluidType.CommonDiesel ? (byte)FluidType.AdditiveDiesel : (byte)FluidType.CommonDiesel;
        state.World.EnqueueCommand(SimCommand.SetValveFluid((int)entityRaw, next));
        StepZeroIfHealthy(state);
    }

    private static void CycleBuildingShiftMode(SimBridgeState state, uint entityRaw)
    {
        EntityId id = new(entityRaw);
        if (!state.World.ShiftSchedules.Has(id))
        {
            return;
        }

        ShiftMode cur = state.World.ShiftSchedules.GetRef(id).Mode;
        byte next = cur switch
        {
            ShiftMode.OneShift12h => (byte)ShiftMode.TwoShifts24h,
            ShiftMode.TwoShifts24h => (byte)ShiftMode.DoubleShiftEmergency,
            _ => (byte)ShiftMode.OneShift12h,
        };
        state.World.EnqueueCommand(SimCommand.SetBuildingShiftMode((int)entityRaw, next));
        StepZeroIfHealthy(state);
    }

    private static void InitDemoWorld(SimBridgeState state, ulong seed, int citizenCount)
    {
        SimulationWorld world = new(seed);
        FixedRng rng = new(FixedRng.SplitMix64(seed ^ 0xD3AD5EEDUL));

        VisualKind[] kinds =
        [
            VisualKind.BuildingBoiler,
            VisualKind.BuildingHousing,
            VisualKind.BuildingRefinery,
            VisualKind.BuildingGreenhouse,
            VisualKind.BuildingHospital,
            VisualKind.BuildingRadar,
            VisualKind.BuildingBunker,
        ];

        for (int i = 0; i < 20; i++)
        {
            int bx = -44 + ((i % 5) * 22);
            int by = -42 + ((i / 5) * 26);
            VisualKind kind = i < 4 ? VisualKind.BuildingBoiler : kinds[i % kinds.Length];
            byte rot = (byte)(i % 8);
            world.EnqueueCommand(SimCommand.PlaceBuilding(bx, by, (ushort)kind, districtId: i % 4, rotationStep45: rot));
        }

        int count = Math.Clamp(citizenCount, 0, 20_000);
        for (int i = 0; i < count; i++)
        {
            float cx = -54f + (rng.NextFloat01() * 108f);
            float cy = -54f + (rng.NextFloat01() * 108f);
            byte cls = (byte)(i % 4);
            bool militia = cls == 0 && (i % 16 == 0);
            world.EnqueueCommand(SimCommand.SpawnCitizen(cx, cy, cls, districtId: i % 4, isMilitia: militia));
        }

        world.StepRealTime(0.0);
        world.ExportSnapshot();
        state.World = world;
        state.ClearClientVisualCaches();
        state.Faulted = false;
    }

    private static void InitM0aParityScenario(SimBridgeState state)
    {
        SimulationWorld world = new(0x1337C01DC2A4UL);
        FixedRng rng = new(0xF00DBA5E12345678UL);

        for (int i = 0; i < 20; i++)
        {
            int bx = -50 + ((i % 5) * 30);
            int by = -50 + ((i / 5) * 36);
            world.EnqueueCommand(SimCommand.PlaceBuilding(bx, by, (ushort)VisualKind.BuildingBoiler, districtId: i % 4));
        }

        for (int i = 0; i < 1000; i++)
        {
            float cx = -56f + (rng.NextFloat01() * 176f);
            float cy = -56f + (rng.NextFloat01() * 176f);
            byte cls = (byte)(i % 4);
            bool militia = cls == 0 && (i % 16 == 0);
            world.EnqueueCommand(SimCommand.SpawnCitizen(cx, cy, cls, districtId: i % 4, isMilitia: militia));
        }

        world.StepFixedTicks(300);
        world.EnqueueCommand(SimCommand.SetAmbientTemp(-42f));
        world.EnqueueCommand(SimCommand.SetDistrictAlarm(districtId: 1, enabled: true));
        world.StepFixedTicks(300);

        state.World = world;
        state.ClearClientVisualCaches();
        state.Faulted = false;
    }

    private static void InitM1StarterCity(SimBridgeState state, ulong seed)
    {
        SimulationWorld world = new(seed, enableM1: true);
        world.PopulateM1StarterCity();
        state.World = world;
        state.ClearClientVisualCaches();
        state.Faulted = false;
    }

    private static void InitM2BlizzardCity(SimBridgeState state, ulong seed)
    {
        SimulationWorld world = new(seed, enableM2: true);
        world.PopulateM2BlizzardScenario();
        state.World = world;
        state.ClearClientVisualCaches();
        state.Faulted = false;
    }

    private static void InitM3SliceCity(SimBridgeState state, ulong seed)
    {
        SimulationWorld world = new(seed, enableM3: true);
        world.PopulateM3FullSliceScenario();
        state.World = world;
        state.ClearClientVisualCaches();
        state.Faulted = false;
    }

    private static void CycleDistrictRuinPolicy(SimBridgeState state, int districtId)
    {
        if (districtId < 0 || districtId >= state.World.DistrictPolicies.Length) return;
        byte next = (byte)(((int)state.World.DistrictPolicies[districtId].RuinPolicy + 1) % 3);
        state.World.EnqueueCommand(SimCommand.SetDistrictRuinPolicy(districtId, next));
        StepZeroIfHealthy(state);
    }

    private static long GetEntityKind(SimulationWorld world, uint entityRaw)
    {
        EntityId id = new(entityRaw);
        if (entityRaw == 0 || !world.Entities.IsAlive(id)) return 0;
        if (world.Citizens.Has(id)) return 1;
        if (world.Vehicles.Has(id)) return 2;
        if (world.Rubbles.Has(id)) return 3;
        if (world.DualFactories.Has(id)) return 4;
        if (world.Valves.Has(id)) return 5;
        if (world.Buildings.Has(id)) return 6;
        return 0;
    }

    private static string BuildMilestonesSummary(SimulationWorld world)
    {
        StrategicMilestonesState m = world.Milestones;
        string s1 = m.SurvivedFirstBlizzard != 0 ? "✓" : "○";
        string s2 = m.RepelledFirstNomadRaid != 0 ? "✓" : "○";
        string s3 = m.RebuiltFromBlueprint != 0 ? "✓" : "○";
        string s4 = m.FirstRaidSpawned != 0 ? "✓" : "○";
        string rp = LocalizationTable.Get(world.DistrictPolicies[0].RuinPolicy switch
        {
            RuinPolicy.AutoRebuild => "SIM_POLICY_AUTO_REBUILD",
            RuinPolicy.AutoFortify => "SIM_POLICY_AUTO_FORTIFY",
            _ => "SIM_POLICY_MANUAL",
        });
        float vicPct = InfiniteFrontierSystem.ComputeVictoryProgressPct(world);
        string vt = world.M5Milestones.ArmoredTrainOperational != 0 ? "✓" : "○";
        string vd = world.M5Milestones.TotalDiplomaticDeals >= 2 ? "✓" : "○";
        string vo = world.M5Milestones.RivalOutpostCapturedIntact != 0 ? "✓" : "○";
        if (world.IsSandboxMode != 0)
        {
            return $"{LocalizationTable.Get("SIM_MS_TITLE")}\n"
                 + $"{LocalizationTable.Get("SIM_MS_SANDBOX_FREEPLAY")}\n"
                 + $"{s1} {LocalizationTable.Get("SIM_MS_BLIZZARD")}\n"
                 + $"{s4} {LocalizationTable.Get("SIM_MS_RAID_SEEN")}\n"
                 + $"{s2} {LocalizationTable.Get("SIM_MS_RAID_REPELLED")} ({m.TotalRaidersDestroyed} {LocalizationTable.Get("SIM_MS_KILLS")})\n"
                 + $"{s3} {LocalizationTable.Get("SIM_MS_BLUEPRINT")} ({m.TotalBuildingsRebuilt} {LocalizationTable.Get("SIM_MS_REB_SHORT")} · {m.TotalRuinsCannibalized} {LocalizationTable.Get("SIM_MS_CAN_SHORT")} · {m.TotalRuinsFortified} {LocalizationTable.Get("SIM_MS_FRT_SHORT")})\n"
                 + $"{LocalizationTable.Get("SIM_MS_FIRES")}: {m.TotalChemicalFires} | {LocalizationTable.Get("SIM_MS_RUINS")}: {m.TotalBuildingsDestroyed}\n"
                 + $"{LocalizationTable.Get("SIM_MS_RUIN_POLICY")}: {rp}";
        }
        return $"{LocalizationTable.Get("SIM_MS_TITLE")}\n"
             + $"{LocalizationTable.Get("SIM_MS_VICTORY")}: {vicPct:F0}%\n"
             + $"{vt} {LocalizationTable.Get("SIM_MS_TRAIN")} · {vd} {LocalizationTable.Get("SIM_MS_DEALS")} ({world.M5Milestones.TotalDiplomaticDeals}/2) · {vo} {LocalizationTable.Get("SIM_MS_OUTPOST")}\n"
             + $"{s1} {LocalizationTable.Get("SIM_MS_BLIZZARD")}\n"
             + $"{s4} {LocalizationTable.Get("SIM_MS_RAID_SEEN")}\n"
             + $"{s2} {LocalizationTable.Get("SIM_MS_RAID_REPELLED")} ({m.TotalRaidersDestroyed} {LocalizationTable.Get("SIM_MS_KILLS")})\n"
             + $"{s3} {LocalizationTable.Get("SIM_MS_BLUEPRINT")} ({m.TotalBuildingsRebuilt} {LocalizationTable.Get("SIM_MS_REB_SHORT")} · {m.TotalRuinsCannibalized} {LocalizationTable.Get("SIM_MS_CAN_SHORT")} · {m.TotalRuinsFortified} {LocalizationTable.Get("SIM_MS_FRT_SHORT")})\n"
             + $"{LocalizationTable.Get("SIM_MS_FIRES")}: {m.TotalChemicalFires} | {LocalizationTable.Get("SIM_MS_RUINS")}: {m.TotalBuildingsDestroyed}\n"
             + $"{LocalizationTable.Get("SIM_MS_RUIN_POLICY")}: {rp}";
    }

    private static void FillAndDrainAudioEvents(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        ReadOnlySpan<AudioEvent> evs = state.World.AudioEvents.AsSpan();
        int count = evs.Length;
        if (!GdApi.ResizePackedFloat32(arr, (long)count * 4L)) return;
        if (count > 0)
        {
            float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
            if (dst == null) return;
            for (int i = 0; i < count; i++)
            {
                int o = i * 4;
                dst[o] = (float)evs[i].Kind;
                dst[o + 1] = evs[i].WorldX;
                dst[o + 2] = evs[i].WorldY;
                dst[o + 3] = evs[i].Intensity;
            }
            state.World.AudioEvents.Clear();
        }
    }

    private static void FillPortableSaveBytes(SimBridgeState state, GdPackedByteArray* arr)
    {
        if (state.Faulted)
        {
            GdApi.ResizePackedByte(arr, 0);
            return;
        }
        byte[] bytes = SimSaveSerializer.SaveToBytes(state.World);
        if (!GdApi.ResizePackedByte(arr, bytes.Length)) return;
        if (bytes.Length == 0) return;
        byte* dst = GdApi.PackedByteArrayIndex(arr, 0);
        if (dst == null) return;
        fixed (byte* src = bytes)
        {
            Buffer.MemoryCopy(src, dst, bytes.Length, bytes.Length);
        }
    }

    private static bool TryLoadPortableBytes(SimBridgeState state, byte[] bytes)
    {
        if (bytes.Length < 16) return false;
        try
        {
            SimulationWorld loaded = SimSaveSerializer.LoadFromBytes(bytes);
            loaded.ExportSnapshot();
            state.World = loaded;
            state.ClearClientVisualCaches();
            state.Faulted = false;
            return true;
        }
        catch (Exception ex)
        {
            GdApi.LogErrorSafeException("TryLoadPortableBytes rejected\0"u8, ex);
            return false;
        }
    }

    private static long CountSelectedCombatUnits(SimulationWorld world)
    {
        int count = 0;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < units.Length; i++)
        {
            if (units[i].FactionId == 0 && units[i].IsSelected != 0) count++;
        }
        return count;
    }

    private static void FillActiveFirePositions(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int n = world.ChemicalFires.Count;
        if (n > 2) n = 2;
        if (!GdApi.ResizePackedFloat32(arr, n * 3)) return;
        if (n == 0) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        ReadOnlySpan<EntityId> entities = world.ChemicalFires.Entities;
        for (int i = 0; i < n; i++)
        {
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(entities[i]);
            ref readonly ChemicalFireComponent fc = ref world.ChemicalFires.GetRef(entities[i]);
            float intensity = fc.InitialSeconds > 0.01f ? Math.Clamp(fc.RemainingSeconds / fc.InitialSeconds, 0.25f, 1.0f) : 0.7f;
            int o = i * 3;
            dst[o] = tr.CurrX + 0.5f;
            dst[o + 1] = tr.CurrY + 0.5f;
            dst[o + 2] = intensity;
        }
    }

    private static void ToggleDistrictBlizzardPolicy(SimBridgeState state, int districtId)
    {
        if (districtId < 0 || districtId >= state.World.DistrictPolicies.Length) return;
        byte next = state.World.DistrictPolicies[districtId].BlizzardProtocol == BlizzardProtocol.Manual
            ? (byte)BlizzardProtocol.AutoInjectAdditive
            : (byte)BlizzardProtocol.Manual;
        state.World.EnqueueCommand(SimCommand.SetDistrictBlizzardPolicy(districtId, next));
        StepZeroIfHealthy(state);
    }

    private static long GetDistrictBlizzardPolicy(SimBridgeState state, int districtId)
    {
        if (districtId < 0 || districtId >= state.World.DistrictPolicies.Length) return 0;
        return (long)state.World.DistrictPolicies[districtId].BlizzardProtocol;
    }

    private static void FillEntityWorldPos(SimBridgeState state, uint entityRaw, GdPackedFloat32Array* arr)
    {
        EntityId id = new(entityRaw);
        if (entityRaw == 0 || !state.World.Entities.IsAlive(id) || !state.World.Transforms.Has(id))
        {
            GdApi.ResizePackedFloat32(arr, 0);
            return;
        }
        ref readonly SimTransform2D tr = ref state.World.Transforms.GetRef(id);
        float alpha = state.World.Clock.InterpolationAlpha;
        bool isBuilding = state.World.Buildings.Has(id);
        if (!GdApi.ResizePackedFloat32(arr, 2)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        dst[0] = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha) + (isBuilding ? 0.5f : 0f);
        dst[1] = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha) + (isBuilding ? 0.5f : 0f);
    }

    private static string BuildForecastString(SimulationWorld world)
    {
        ClimateState cl = world.Climate;
        int curShift = (int)(world.Clock.Tick / SimConstants.TicksPerShift);
        int horizonHours = cl.RevealedForecastShifts * 12;
        float diffOff = world.Difficulty == DifficultyMode.Standard ? 0f : -4f;
        StringBuilder sb = new(96);
        sb.Append($"{LocalizationTable.Get("SIM_FORECAST_PREFIX")} ({horizonHours}h):");
        for (int offset = 1; offset <= cl.RevealedForecastShifts; offset++)
        {
            float t = ClimateAndForecastSystem.GetTargetTempForShift(cl, world.Seed, curShift + offset, diffOff);
            sb.Append($" {t:F0}°");
        }
        return sb.ToString();
    }

    private static void GetTopThoughts(SimulationWorld world, out CitizenThoughtKind t0, out int c0, out CitizenThoughtKind t1, out int c1, out CitizenThoughtKind t2, out int c2)
    {
        t0 = t1 = t2 = CitizenThoughtKind.None;
        c0 = c1 = c2 = 0;
        int[] hist = world.Economy.ThoughtHistogram;
        for (int i = 1; i < hist.Length; i++)
        {
            int count = hist[i];
            if (count <= 0) continue;
            CitizenThoughtKind k = (CitizenThoughtKind)i;
            if (count > c0)
            {
                t2 = t1; c2 = c1;
                t1 = t0; c1 = c0;
                t0 = k; c0 = count;
            }
            else if (count > c1)
            {
                t2 = t1; c2 = c1;
                t1 = k; c1 = count;
            }
            else if (count > c2)
            {
                t2 = k; c2 = count;
            }
        }
    }

    private static string BuildCityVoicesSummary(SimulationWorld world)
    {
        if (!world.IsM2Enabled) return string.Empty;
        GetTopThoughts(world, out var t0, out int c0, out var t1, out int c1, out _, out _);
        if (c0 == 0) return string.Empty;
        string s = $"{LocalizationTable.Get("SIM_VOICES_PREFIX")}: \"{CitizenNameCatalog.GetVoiceShortLabel(t0)}\" ({c0})";
        if (c1 > 0) s += $" · \"{CitizenNameCatalog.GetVoiceShortLabel(t1)}\" ({c1})";
        return s;
    }

    private static EntityId FindCitizenWithTopThought(SimulationWorld world, int rank)
    {
        GetTopThoughts(world, out var t0, out int c0, out var t1, out int c1, out var t2, out int c2);
        CitizenThoughtKind target = rank switch
        {
            1 => t1,
            2 => t2,
            _ => t0,
        };
        int count = rank switch { 1 => c1, 2 => c2, _ => c0 };
        if (count == 0 || target == CitizenThoughtKind.None)
        {
            return world.CitizenProfiles.Count > 0 ? world.CitizenProfiles.Entities[0] : EntityId.None;
        }
        return world.FindCitizenWithThought(target);
    }

    private static string BuildClockString(SimulationWorld world)
    {
        string shift = LocalizationTable.Get(world.Clock.CurrentShift == ShiftPhase.Day ? "SIM_SHIFT_DAY" : "SIM_SHIFT_NIGHT");
        int hh = world.Clock.HourOfDay;
        int mm = world.Clock.MinuteOfHour;
        string hStr = hh < 10 ? "0" + hh : hh.ToString();
        string mStr = mm < 10 ? "0" + mm : mm.ToString();
        return $"{LocalizationTable.Get("SIM_DAY_PREFIX")}{world.Clock.DayNumber} {hStr}:{mStr} {shift}";
    }

    private static string BuildAlertSummary(SimulationWorld world)
    {
        CityEconomyState eco = world.Economy;
        if (eco.AlertCount == 0)
        {
            return string.Empty;
        }

        StringBuilder sb = new(256);
        int shown = 0;
        uint seenKinds = 0;
        int alertCap = Math.Min(eco.AlertCount, CityEconomyState.MaxAlerts);
        for (int i = 0; i < alertCap && shown < CityEconomyState.MaxAlerts; i++)
        {
            ref readonly AlertEntry a = ref eco.Alerts[i];
            int kBit = (int)a.Kind;
            if (kBit > 0 && kBit < 32)
            {
                uint mask = 1u << kBit;
                if ((seenKinds & mask) != 0) continue;
                seenKinds |= mask;
            }
            if (shown > 0) sb.Append('\n');
            shown++;
            sb.Append(a.Severity == AlertSeverity.Critical ? $"{LocalizationTable.Get("SIM_ALERT_CRIT")} " : $"{LocalizationTable.Get("SIM_ALERT_WARN")} ");
            sb.Append(a.Kind switch
            {
                AlertKind.BoilerLowReserve => $"{LocalizationTable.Get("SIM_ALERT_BOILER_LOW")} {a.Value:F0}s",
                AlertKind.GreenhouseCooling => $"{LocalizationTable.Get("SIM_ALERT_GREENHOUSE_COOL")} {a.Value:F0}s",
                AlertKind.CitizenHypothermia => $"{LocalizationTable.Get("SIM_ALERT_HYPOTHERMIA")} ({a.Value:F0})",
                AlertKind.RoadsSnowBlocked => $"{LocalizationTable.Get("SIM_ALERT_ROADS_SNOW")} ({a.Value:F0})",
                AlertKind.ShiftDelayed => $"{LocalizationTable.Get("SIM_ALERT_SHIFT_DELAY")} ({a.Value:F0})",
                AlertKind.OilWellExhausting => $"{LocalizationTable.Get("SIM_ALERT_OIL_LOW")} ({a.Value:F0}%)",
                AlertKind.BuildingStarved => LocalizationTable.Get("SIM_ALERT_STARVED"),
                AlertKind.BlizzardForecast36h => a.Value <= 0f ? LocalizationTable.Get("SIM_ALERT_BLIZZARD_ACTIVE") : $"{LocalizationTable.Get("SIM_ALERT_BLIZZARD_ETA")} {a.Value:F0}h",
                AlertKind.PipeGelified => $"{LocalizationTable.Get("SIM_ALERT_PIPE_GEL")} ({a.Value:F0})",
                AlertKind.VehicleColdCrank => $"{LocalizationTable.Get("SIM_ALERT_VEH_COLDCRANK")} ({a.Value:F0})",
                AlertKind.HospitalFull => $"{LocalizationTable.Get("SIM_ALERT_HOSP_FULL")} ({a.Value:F0})",
                AlertKind.AdditiveDepleted => $"{LocalizationTable.Get("SIM_ALERT_ADD_EMPTY")} ({a.Value:F0}L)",
                AlertKind.DoubleShiftRefusals => $"{LocalizationTable.Get("SIM_ALERT_DOUBLE_REFUSE")} ({a.Value:F0})",
                AlertKind.RadarContact => $"{LocalizationTable.Get("SIM_ALERT_RADAR_CONTACT")} ({a.Value:F0})",
                AlertKind.BuildingUnderAttack => $"{LocalizationTable.Get("SIM_ALERT_UNDER_ATTACK")} ({a.Value:F0}%)",
                AlertKind.BuildingCritical => $"{LocalizationTable.Get("SIM_ALERT_CRITICAL_BLD")} ({a.Value:F0}%)",
                AlertKind.ChemicalFireActive => $"{LocalizationTable.Get("SIM_ALERT_CHEM_FIRE")} ({a.Value:F0}s)",
                AlertKind.AmmoLow => $"{LocalizationTable.Get("SIM_ALERT_AMMO_LOW")} ({a.Value:F0})",
                AlertKind.NomadRaidIncoming => $"{LocalizationTable.Get("SIM_ALERT_NOMAD_RAID")} ({a.Value:F0})",
                AlertKind.ArmoredTrainHalted => $"{LocalizationTable.Get("SIM_ALERT_TRAIN_HALTED")} (x={a.Value:F0})",
                AlertKind.TrenchBombardment => $"{LocalizationTable.Get("SIM_ALERT_TRENCH_BOMBARD")} ({a.Value:F0})",
                AlertKind.ConsortiumTrainInbound => LocalizationTable.Get("SIM_ALERT_CONSORTIUM_TRAIN"),
                AlertKind.OutpostInterdicted => $"{LocalizationTable.Get("SIM_ALERT_OUTPOST_CAPTURE")} (+{a.Value:F0})",
                AlertKind.DiplomaticConvoyArrived => LocalizationTable.Get("SIM_ALERT_CONVOY_ARRIVED"),
                AlertKind.CitizenCasualty => $"{LocalizationTable.Get("SIM_ALERT_CASUALTY")} ({a.Value:F0})",
                AlertKind.RadioUltimatum => $"{LocalizationTable.Get("SIM_ALERT_ULTIMATUM")} ({a.Value:F0}s)",
                AlertKind.RefugeeConvoyArrived => $"{LocalizationTable.Get("SIM_ALERT_REFUGEES")} ({a.Value:F0})",
                AlertKind.WorkerStrike => $"{LocalizationTable.Get("SIM_ALERT_STRIKE")} ({a.Value:F0}%)",
                _ => LocalizationTable.Get("SIM_ALERT_GENERIC"),
            });
        }
        return sb.ToString();
    }

    private static string BuildInspectorText(SimulationWorld world, uint entityRaw)
    {
        EntityId id = new(entityRaw);
        if (!world.Entities.IsAlive(id))
        {
            return string.Empty;
        }

        // 1. RCT-style Individual Citizen Inspector
        if (world.Citizens.Has(id))
        {
            ref readonly CitizenComponent cit = ref world.Citizens.GetRef(id);
            string clsTxt = LocalizationTable.Get(cit.Class switch
            {
                CitizenClass.Engineer => "SIM_CLASS_ENGINEER",
                CitizenClass.Driver => "SIM_CLASS_DRIVER",
                CitizenClass.Soldier => "SIM_CLASS_SOLDIER",
                _ => "SIM_CLASS_WORKER",
            });
            StringBuilder csb = new(320);
            if (world.CitizenProfiles.Has(id))
            {
                ref readonly CitizenProfileComponent p = ref world.CitizenProfiles.GetRef(id);
                csb.Append($"{CitizenNameCatalog.GetFullName(p.NameSeed)} ({p.AgeYears}{LocalizationTable.Get("SIM_LBL_YRS_UNIT")}) · {clsTxt}\n");
                csb.Append($"{LocalizationTable.Get("SIM_LBL_TRAITS")}: {CitizenNameCatalog.GetTraitShortList(p.Traits)}");
                if (p.RecoveringFromHospital != 0) csb.Append($" {LocalizationTable.Get("SIM_LBL_RECOVERING")}");
                if (p.RefusingDoubleShift != 0) csb.Append($" {LocalizationTable.Get("SIM_LBL_REFUSING_DOUBLE")}");
                csb.Append('\n');
            }
            else
            {
                csb.Append($"{LocalizationTable.Get("SIM_CITIZEN_GENERIC")} #{id.Index} · {clsTxt}\n");
            }

            if (world.CitizenRoutines.Has(id))
            {
                ref readonly CitizenRoutineComponent rt = ref world.CitizenRoutines.GetRef(id);
                string phaseTxt = LocalizationTable.Get(rt.Phase switch
                {
                    RoutinePhase.Working => "SIM_PHASE_WORKING",
                    RoutinePhase.CommutingToWork => "SIM_PHASE_COMMUTE_WORK",
                    RoutinePhase.CommutingToCanteen => "SIM_PHASE_COMMUTE_CANTEEN",
                    RoutinePhase.Eating => "SIM_PHASE_EATING",
                    RoutinePhase.CommutingHome => "SIM_PHASE_COMMUTE_HOME",
                    RoutinePhase.SeekingShelter => "SIM_PHASE_SHELTER",
                    RoutinePhase.Hospitalized => "SIM_PHASE_HOSPITAL",
                    RoutinePhase.PurgingColdCrank => "SIM_PHASE_PURGING",
                    RoutinePhase.Training => "SIM_PHASE_TRAINING",
                    RoutinePhase.Garrisoned => "SIM_PHASE_GARRISONED",
                    _ => "SIM_PHASE_HOME",
                });
                csb.Append($"{LocalizationTable.Get("SIM_LBL_STATUS")}: {phaseTxt} | {LocalizationTable.Get("SIM_LBL_TEMP")} {cit.BodyTemp:F1}°C · {LocalizationTable.Get("SIM_LBL_HUNGER")} {cit.Hunger:F0}% · {LocalizationTable.Get("SIM_LBL_HEALTH")} {cit.Health:F0}% · {LocalizationTable.Get("SIM_LBL_MORALE")} {cit.Morale:F0}% · {LocalizationTable.Get("SIM_LBL_FATIGUE")} {rt.ShiftFatigue:F0}%\n");
            }

            if (world.CitizenProfiles.Has(id))
            {
                ref readonly CitizenProfileComponent p = ref world.CitizenProfiles.GetRef(id);
                csb.Append($"{LocalizationTable.Get("SIM_LBL_HISTORY")}: {p.ShiftsCompleted} {LocalizationTable.Get("SIM_LBL_SHIFTS_UNIT")} · {p.MealsEaten} {LocalizationTable.Get("SIM_LBL_SOUPS_UNIT")} · {p.HypothermiaEpisodes} {LocalizationTable.Get("SIM_LBL_HYPO_UNIT")} · {p.PurgesCompleted} {LocalizationTable.Get("SIM_LBL_PURGES_UNIT")}\n");
                csb.Append($"{LocalizationTable.Get("SIM_LBL_THOUGHTS")}:\n");
                for (int i = 0; i < 4; i++)
                {
                    CitizenThoughtKind tk = p.GetThoughtFromNewest(i);
                    if (tk == CitizenThoughtKind.None) break;
                    long tick = p.GetThoughtTickFromNewest(i);
                    int day = (int)(tick / SimConstants.TicksPerDay) + 1;
                    int mins = (int)(((tick % SimConstants.TicksPerDay) * 1440L) / SimConstants.TicksPerDay);
                    int shifted = (mins + 360) % 1440;
                    csb.Append($"• [{LocalizationTable.Get("SIM_DAY_PREFIX")}{day} {shifted / 60:D2}:{shifted % 60:D2}] \"{CitizenNameCatalog.GetThoughtText(tk)}\"");
                    if (i < 3) csb.Append('\n');
                }
            }
            return csb.ToString().TrimEnd('\n');
        }

        // 2. Vehicle (Snowplow / Half-Track / Rubble Tractor / Nomad Raider) Inspector
        if (world.Vehicles.Has(id))
        {
            ref readonly VehicleComponent v = ref world.Vehicles.GetRef(id);
            string engTxt = LocalizationTable.Get(v.EngineState switch
            {
                ColdCrankState.IdlingWarm => "SIM_ENG_IDLING",
                ColdCrankState.ColdCrankStalled => "SIM_ENG_STALLED",
                ColdCrankState.Gelified => "SIM_ENG_GELIFIED",
                _ => "SIM_ENG_RUNNING",
            });
            string fl = LocalizationTable.Get(v.FuelType == FluidType.AdditiveDiesel ? "SIM_FLUID_ADDITIVE" : "SIM_FLUID_COMMON");
            if (world.CombatUnits.Has(id))
            {
                ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(id);
                string vName;
                if (world.M5UnitKinds.Has(id))
                {
                    vName = LocalizationTable.Get(world.M5UnitKinds.GetRef(id).Kind switch
                    {
                        VisualKind.VehicleMediumTank => "SIM_VEH_MEDIUM_TANK",
                        VisualKind.VehicleTrenchTank => "SIM_VEH_TRENCH_TANK",
                        VisualKind.VehicleArtillery => "SIM_VEH_ARTILLERY",
                        VisualKind.VehicleArmoredTrain => "SIM_VEH_ARMORED_TRAIN",
                        VisualKind.VehicleConsortiumTrain => "SIM_VEH_CONSORTIUM_TRAIN",
                        _ => "SIM_VEH_HALFTRACK",
                    });
                }
                else
                {
                    vName = LocalizationTable.Get(cu.FactionId != 0 ? "SIM_VEH_RAIDER" : (cu.IsMilitarySelectable != 0 ? "SIM_VEH_HALFTRACK" : "SIM_VEH_TRACTOR"));
                }
                string extra = cu.FactionId != 0
                    ? $" | {LocalizationTable.Get("SIM_LBL_LOOT")}: {cu.LootedDiesel:F0}L"
                    : (cu.IsMilitarySelectable != 0 ? $" | {LocalizationTable.Get("SIM_LBL_AMMO")} {cu.Ammo:F0}/{cu.MaxAmmo:F0}" : $" | {LocalizationTable.Get("SIM_LBL_CIVIL_MODE")}");
                return $"{vName} | {LocalizationTable.Get("SIM_SQ_HP")} {cu.CurrentHp:F0}/{cu.MaxHp:F0} | {engTxt} | {fl} {v.Fuel:F0}/{v.MaxFuel:F0}L{extra}";
            }
            return $"{LocalizationTable.Get("SIM_VEH_SNOWPLOW")} | {engTxt} | {fl} {v.Fuel:F0}/{v.MaxFuel:F0}L | {LocalizationTable.Get("SIM_LBL_TILES_CLEARED")}: {v.TilesCleared:F0}";
        }

        if (!world.Buildings.Has(id))
        {
            return string.Empty;
        }

        ref readonly BuildingComponent b = ref world.Buildings.GetRef(id);
        string name = GetBuildingName((VisualKind)b.DefId);

        StringBuilder sb = new(240);
        sb.Append(name);
        if (world.Rubbles.Has(id))
        {
            ref readonly RubbleComponent rb = ref world.Rubbles.GetRef(id);
            string origName = GetBuildingName((VisualKind)rb.OriginalDefId);
            string destTxt = LocalizationTable.Get(rb.Destiny switch
            {
                RuinDestiny.Cannibalize => "SIM_RUIN_CANNIBALIZE",
                RuinDestiny.FortifyBunker => "SIM_RUIN_FORTIFY",
                _ => "SIM_RUIN_RECONSTRUCT",
            });
            sb.Append($" ({origName}) | {LocalizationTable.Get("SIM_LBL_DESTINY")}: {destTxt} | {LocalizationTable.Get("SIM_LBL_CLEAR")} {rb.ClearProgress:F0}% · {LocalizationTable.Get("SIM_LBL_BUILD")} {rb.RebuildProgress:F0}% | {LocalizationTable.Get("SIM_LBL_SCRAP")} {rb.SalvageSteel:F0} {LocalizationTable.Get("SIM_LBL_STEEL_UNIT")}");
            return sb.ToString();
        }
        if (b.Band == IntegrityBand.Critical) sb.Append($" [{LocalizationTable.Get("SIM_LBL_CRITICAL")} {b.CurrentHp:F0}/{b.MaxHp:F0}]");
        else if (b.Band == IntegrityBand.Damaged) sb.Append($" [{LocalizationTable.Get("SIM_LBL_DAMAGED")} {b.CurrentHp:F0}/{b.MaxHp:F0}]");
        if ((b.Flags & BuildingFlags.StarvedOfFuel) != 0) sb.Append($" {LocalizationTable.Get("SIM_LBL_NO_DIESEL")}");
        else if ((b.Flags & BuildingFlags.Understaffed) != 0) sb.Append($" {LocalizationTable.Get("SIM_LBL_UNDERSTAFFED")}");

        if (world.PipeNodes.Has(id) && world.PipeNodes.GetRef(id).IsGelified != 0)
        {
            sb.Append($" [{LocalizationTable.Get("SIM_LBL_GELIFIED")} {world.PipeNodes.GetRef(id).ThawProgress:F0}%]");
        }

        if (world.Valves.Has(id))
        {
            ref readonly ValveComponent v = ref world.Valves.GetRef(id);
            string openTxt = LocalizationTable.Get(v.IsOpen != 0 ? "SIM_VALVE_OPEN" : "SIM_VALVE_CLOSED");
            string prioTxt = LocalizationTable.Get(v.Priority switch
            {
                LogisticsPriority.Critical => "SIM_PRIO_CRITICAL",
                LogisticsPriority.Low => "SIM_PRIO_LOW",
                _ => "SIM_PRIO_NORMAL",
            });
            string fl = LocalizationTable.Get(v.InjectedFluid == FluidType.AdditiveDiesel ? "SIM_FLUID_ADDITIVE" : "SIM_FLUID_COMMON");
            sb.Append($" | {openTxt} | {LocalizationTable.Get("SIM_LBL_PRIO")}: {prioTxt} | {LocalizationTable.Get("SIM_LBL_FLUID")}: {fl} | {LocalizationTable.Get("SIM_LBL_SEG")} #{v.SegmentId}");
        }

        if (world.DieselReservoirs.Has(id))
        {
            ref readonly DieselReservoir r = ref world.DieselReservoirs.GetRef(id);
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_TANK")} {r.CurrentVolume:F0}/{r.MaxVolume:F0}L");
            if (r.CountdownSeconds < 900f) sb.Append($" ({r.CountdownSeconds:F0}s)");
        }

        if (world.ShiftSchedules.Has(id))
        {
            ref readonly ShiftSchedule s = ref world.ShiftSchedules.GetRef(id);
            string modeTxt = LocalizationTable.Get(s.Mode switch
            {
                ShiftMode.OneShift12h => "SIM_SHIFT_1X12",
                ShiftMode.DoubleShiftEmergency => "SIM_SHIFT_DOUBLE",
                _ => "SIM_SHIFT_2X12",
            });
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_SHIFT")} {modeTxt} (");
            if (s.RequiredWorkers > 0) sb.Append($"{LocalizationTable.Get("SIM_LBL_CLS_W")} {s.PresentWorkers}/{s.RequiredWorkers}");
            if (s.RequiredDrivers > 0) sb.Append($"{(s.RequiredWorkers > 0 ? " · " : "")}{LocalizationTable.Get("SIM_LBL_CLS_D")} {s.PresentDrivers}/{s.RequiredDrivers}");
            if (s.RequiredEngineers > 0) sb.Append($"{((s.RequiredWorkers > 0 || s.RequiredDrivers > 0) ? " · " : "")}{LocalizationTable.Get("SIM_LBL_CLS_E")} {s.PresentEngineers}/{s.RequiredEngineers}");
            sb.Append(')');
        }

        if (world.GreenhouseThermals.Has(id))
        {
            ref readonly GreenhouseThermal g = ref world.GreenhouseThermals.GetRef(id);
            sb.Append(g.IsFrozen != 0 ? $" | {LocalizationTable.Get("SIM_LBL_FROZEN")}" : $" | {LocalizationTable.Get("SIM_LBL_INERTIA")} {g.InertiaSeconds:F0}s");
        }

        if (world.OilWells.Has(id))
        {
            ref readonly OilWellComponent w = ref world.OilWells.GetRef(id);
            float pct = w.InitialRichness > 0.01f ? (w.RemainingRichness / w.InitialRichness) * 100f : 20f;
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_DEPOSIT")} {pct:F0}%");
        }

        if (world.ChemicalPlants.Has(id))
        {
            ref readonly ChemicalPlantComponent cp = ref world.ChemicalPlants.GetRef(id);
            float pct = cp.InitialRichness > 0.01f ? (cp.RemainingRichness / cp.InitialRichness) * 100f : 20f;
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_DEPOSIT")} {pct:F0}%");
        }

        if (world.Hospitals.Has(id))
        {
            ref readonly HospitalComponent h = ref world.Hospitals.GetRef(id);
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_BEDS")} {h.OccupiedBeds}/{h.BedCapacity} · {LocalizationTable.Get("SIM_LBL_CURES")}: {h.TreatedCount}");
        }

        if (world.TrainingCenters.Has(id))
        {
            ref readonly TrainingCenterComponent tc = ref world.TrainingCenters.GetRef(id);
            string inst = LocalizationTable.Get(tc.HasInstructor != 0 ? "SIM_LBL_INSTRUCTOR_OK" : "SIM_LBL_INSTRUCTOR_NONE");
            sb.Append($" | {inst} · {tc.Progress:F0}% · {LocalizationTable.Get("SIM_LBL_TRAINED")}: {tc.TrainedCount}");
        }

        if ((VisualKind)b.DefId == VisualKind.BuildingRadar)
        {
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_RANGE")} {world.Climate.RevealedForecastShifts * 12}h");
        }

        if (world.Canteens.Has(id))
        {
            ref readonly CanteenComponent c = ref world.Canteens.GetRef(id);
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_MEALS")} {c.HotMealsBuffer:F0}/{c.MaxBuffer:F0}");
        }

        if (world.DualFactories.Has(id))
        {
            ref readonly DualFactoryComponent df = ref world.DualFactories.GetRef(id);
            string modeTxt = LocalizationTable.Get(df.MilitaryMode != 0 ? "SIM_LBL_MODE_MIL" : "SIM_LBL_MODE_CIV");
            if (df.IsRetooling != 0) sb.Append($" | {LocalizationTable.Get("SIM_LBL_RETOOLING")} {df.RetoolProgress:F0}%");
            else sb.Append($" | {LocalizationTable.Get("SIM_LBL_MODE")}: {modeTxt} · {df.ProductionProgress:F0}%");
            if (df.QueueCount > 0)
            {
                static string QUnitName(byte kind) => (VisualKind)kind switch
                {
                    VisualKind.VehicleSnowplow => LocalizationTable.Get("SIM_UNIT_PLOW"),
                    VisualKind.VehicleRubbleTractor => LocalizationTable.Get("SIM_UNIT_TRACTOR"),
                    VisualKind.VehicleHalfTrack => LocalizationTable.Get("SIM_UNIT_HT"),
                    VisualKind.VehicleMediumTank => LocalizationTable.Get("SIM_UNIT_TANK"),
                    VisualKind.VehicleArtillery => LocalizationTable.Get("SIM_UNIT_ARTY"),
                    VisualKind.VehicleArmoredTrain => LocalizationTable.Get("SIM_UNIT_TRAIN"),
                    _ => kind.ToString(),
                };
                sb.Append($" · {LocalizationTable.Get("SIM_LBL_QUEUE")} {df.QueueCount}/4 [");
                sb.Append(QUnitName(df.QueuedUnitKind));
                if (df.QueueCount > 1) sb.Append(", ").Append(QUnitName(df.QueueSlot1));
                if (df.QueueCount > 2) sb.Append(", ").Append(QUnitName(df.QueueSlot2));
                if (df.QueueCount > 3) sb.Append(", ").Append(QUnitName(df.QueueSlot3));
                sb.Append(']');
            }
        }

        if ((VisualKind)b.DefId == VisualKind.BuildingTrainStation && world.QueuedTrainStationEntity.Raw == id.Raw && world.QueuedTrainCount > 0)
        {
            sb.Append($" | {LocalizationTable.Get("SIM_LBL_QUEUE")} {world.QueuedTrainCount}/3 · {world.TrainBuildProgress:F0}%");
        }

        if (world.CombatUnits.Has(id))
        {
            ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(id);
            sb.Append($" | {LocalizationTable.Get("SIM_SQ_HP")} {cu.CurrentHp:F0}/{cu.MaxHp:F0} · {LocalizationTable.Get("SIM_LBL_AMMO")} {cu.Ammo:F0}/{cu.MaxAmmo:F0}");
            if ((VisualKind)b.DefId == VisualKind.BuildingBunker) sb.Append($" · {LocalizationTable.Get("SIM_LBL_GARRISON")} {cu.GarrisonCount}/4");
            if (cu.InCover != 0) sb.Append($" {LocalizationTable.Get("SIM_LBL_COVER")}");
        }

        return sb.ToString();
    }

    private static string GetBuildingName(VisualKind kind) => LocalizationTable.Get(kind switch
    {
        VisualKind.BuildingExpeditionCore => "SIM_BLD_EXPEDITION_CORE",
        VisualKind.BuildingOilWell => "SIM_BLD_OIL_WELL",
        VisualKind.BuildingRefinery => "SIM_BLD_REFINERY",
        VisualKind.BuildingPipe => "SIM_BLD_PIPE",
        VisualKind.BuildingHeatedPipe => "SIM_BLD_HEATED_PIPE",
        VisualKind.BuildingValve => "SIM_BLD_VALVE",
        VisualKind.BuildingReserveTank => "SIM_BLD_RESERVE_TANK",
        VisualKind.BuildingBoiler => "SIM_BLD_BOILER",
        VisualKind.BuildingHousing => "SIM_BLD_HOUSING",
        VisualKind.BuildingGreenhouse => "SIM_BLD_GREENHOUSE",
        VisualKind.BuildingCanteen => "SIM_BLD_CANTEEN",
        VisualKind.BuildingSteelFoundry => "SIM_BLD_STEEL_FOUNDRY",
        VisualKind.BuildingSnowplowGarage => "SIM_BLD_SNOWPLOW_GARAGE",
        VisualKind.BuildingChemicalPlant => "SIM_BLD_CHEMICAL_PLANT",
        VisualKind.BuildingAdditiveRefinery => "SIM_BLD_ADDITIVE_REFINERY",
        VisualKind.BuildingHospital => "SIM_BLD_HOSPITAL",
        VisualKind.BuildingRadar => "SIM_BLD_RADAR",
        VisualKind.BuildingTechSchool => "SIM_BLD_TECH_SCHOOL",
        VisualKind.BuildingDrivingCenter => "SIM_BLD_DRIVING_CENTER",
        VisualKind.BuildingBunker => "SIM_BLD_BUNKER",
        VisualKind.BuildingBarracks => "SIM_BLD_BARRACKS",
        VisualKind.BuildingMilitiaArmory => "SIM_BLD_MILITIA_ARMORY",
        VisualKind.BuildingAmmoFactory => "SIM_BLD_AMMO_FACTORY",
        VisualKind.BuildingDualFactory => "SIM_BLD_DUAL_FACTORY",
        VisualKind.BuildingTrainStation => "SIM_BLD_TRAIN_STATION",
        VisualKind.BuildingRailTrack => "SIM_BLD_RAIL_TRACK",
        VisualKind.BuildingRivalOutpost => "SIM_BLD_RIVAL_OUTPOST",
        VisualKind.BuildingRuined => "SIM_BLD_RUIN",
        _ => "SIM_BLD_GENERIC",
    });

    private static void FillEconomySnapshot(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        if (!GdApi.ResizePackedFloat32(arr, 32)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        CityEconomyState e = state.World.Economy;
        dst[0] = e.Steel;
        dst[1] = e.CrudeOil;
        dst[2] = e.CommonDieselStored;
        dst[3] = e.AdditiveDieselStored;
        dst[4] = e.RawFood;
        dst[5] = e.HotMeals;
        dst[6] = e.AvgMorale;
        dst[7] = e.WorkerCount;
        dst[8] = e.EngineerCount;
        dst[9] = e.DriverCount;
        dst[10] = e.SoldierCount;
        dst[11] = e.ActiveSnowplows;
        dst[12] = e.AvgRoadSnowDepth;
        dst[13] = e.TotalDelayedShiftEvents;
        dst[14] = e.HypothermiaCount;
        dst[15] = e.AlertCount;
        dst[16] = e.TrendSteel;
        dst[17] = e.TrendDiesel;
        dst[18] = e.TrendFood;
        dst[19] = e.Chemicals;
        dst[20] = e.TrendChemicals;
        dst[21] = e.GelifiedPipesCount;
        dst[22] = e.GelifiedVehiclesCount;
        dst[23] = e.HospitalizedCount;
        dst[24] = e.AdditiveReservePool;
        dst[25] = e.Ammo;
        dst[26] = e.TrendAmmo;
        dst[27] = e.ActiveFiresCount;
        dst[28] = e.ActiveRuinsCount;
        dst[29] = e.ActiveRaidersCount;
        dst[30] = e.MilitiaCount;
        dst[31] = e.TrendAdditive;
    }

    private static void FillAlertTargetTile(SimBridgeState state, int alertIndex, GdPackedFloat32Array* arr)
    {
        CityEconomyState eco = state.World.Economy;
        if (alertIndex < 0 || alertIndex >= eco.AlertCount)
        {
            GdApi.ResizePackedFloat32(arr, 0);
            return;
        }

        uint raw = eco.Alerts[alertIndex].TargetEntityRaw;
        EntityId id = new(raw);
        if (raw == 0 || !state.World.Entities.IsAlive(id) || !state.World.Transforms.Has(id))
        {
            if (!GdApi.ResizePackedFloat32(arr, 2)) return;
            float* d0 = GdApi.PackedFloat32ArrayIndex(arr, 0);
            if (d0 == null) return;
            d0[0] = 2f; d0[1] = -2f;
            return;
        }

        ref readonly SimTransform2D tr = ref state.World.Transforms.GetRef(id);
        if (!GdApi.ResizePackedFloat32(arr, 2)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        dst[0] = tr.CurrX;
        dst[1] = tr.CurrY;
    }

    private static void EmitDetail(SimBridgeState state, ref int count, float x, float y, float z, float sx, float sy, float sz, float rotRad, float r, float g, float b, float a)
    {
        long needed = ((long)count + 1L) * 16L;
        if (needed > state.DetailScratch.Length)
        {
            long newCap = Math.Min(Math.Max((long)state.DetailScratch.Length * 2L, needed), 64L * 1024L * 1024L);
            if (needed > newCap) return;
            float[] grown = new float[(int)newCap];
            Array.Copy(state.DetailScratch, grown, count * 16);
            state.DetailScratch = grown;
        }

        fixed (float* p = state.DetailScratch)
        {
            WriteTransformAndColor(p + (count * 16), x, y, z, sx, sy, sz, rotRad, r, g, b, a);
        }
        count++;
    }

    private static void EmitLocalDetail(SimBridgeState state, ref int count, float ox, float oz, float rotRad, float lx, float ly, float lz, float sx, float sy, float sz, float r, float g, float b, float a)
    {
        float c = MathF.Cos(rotRad);
        float s = MathF.Sin(rotRad);
        float wx = ox + (c * lx) + (s * lz);
        float wz = oz - (s * lx) + (c * lz);
        EmitDetail(state, ref count, wx, ly, wz, sx, sy, sz, rotRad, r, g, b, a);
    }

    private static void FillDetailMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int count = 0;

        // 1. Elevated pipeline runs connecting nearby PipeNodes (Manhattan <= 8)
        ReadOnlySpan<EntityId> pEntities = world.PipeNodes.Entities;
        Span<PipeNodeComponent> pNodes = world.PipeNodes.Data;
        for (int i = 0; i < pEntities.Length; i++)
        {
            ref readonly SimTransform2D ti = ref world.Transforms.GetRef(pEntities[i]);
            int ix = (int)ti.CurrX;
            int iy = (int)ti.CurrY;
            bool iValveClosed = world.Valves.Has(pEntities[i]) && world.Valves.GetRef(pEntities[i]).IsOpen == 0;

            for (int j = i + 1; j < pEntities.Length; j++)
            {
                ref readonly SimTransform2D tj = ref world.Transforms.GetRef(pEntities[j]);
                int distM = Math.Abs(ix - (int)tj.CurrX) + Math.Abs(iy - (int)tj.CurrY);
                if (distM > 8 || distM == 0)
                {
                    continue;
                }

                bool jValveClosed = world.Valves.Has(pEntities[j]) && world.Valves.GetRef(pEntities[j]).IsOpen == 0;
                float x0 = ti.CurrX + 0.5f, z0 = ti.CurrY + 0.5f;
                float x1 = tj.CurrX + 0.5f, z1 = tj.CurrY + 0.5f;
                float dx = x1 - x0, dz = z1 - z0;
                float len = MathF.Sqrt((dx * dx) + (dz * dz));
                float angle = -MathF.Atan2(dz, dx);

                float pr = 0.36f, pg = 0.25f, pb = 0.16f, pa = 1.0f;
                if (iValveClosed || jValveClosed) { pr = 0.851f; pg = 0.220f; pb = 0.161f; pa = 0.80f; }
                else if (pNodes[i].IsGelified != 0 || pNodes[j].IsGelified != 0) { pr = 0.722f; pg = 0.902f; pb = 1.0f; pa = 0.80f; }
                else if (pNodes[i].CurrentFluid == FluidType.AdditiveDiesel || pNodes[j].CurrentFluid == FluidType.AdditiveDiesel) { pr = 0.247f; pg = 0.820f; pb = 0.910f; pa = 0.80f; }

                EmitDetail(state, ref count, (x0 + x1) * 0.5f, 1.05f, (z0 + z1) * 0.5f, len, 0.38f, 0.42f, angle, pr, pg, pb, pa);
            }
        }

        // 2. Architectural silhouettes & diegetic emissive accents per building
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            EntityId id = bEntities[i];
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(id);
            float ox = tr.CurrX + 0.5f;
            float oz = tr.CurrY + 0.5f;
            float rot = tr.RotationStep45 * (MathF.PI / 4f);
            bool starved = (buildings[i].Flags & BuildingFlags.StarvedOfFuel) != 0;
            bool additive = (buildings[i].Flags & BuildingFlags.UsesAdditiveDiesel) != 0;
            float tileTemp = world.Chunks.GetTemperatureAt((int)tr.CurrX, (int)tr.CurrY, world.AmbientTempC);

            switch ((VisualKind)buildings[i].DefId)
            {
                case VisualKind.BuildingBoiler:
                    EmitLocalDetail(state, ref count, ox, oz, rot, -0.95f, 7.6f, -0.85f, 1.05f, 4.6f, 1.05f, 0.13f, 0.15f, 0.17f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0.95f, 6.8f, -0.85f, 0.85f, 3.2f, 0.85f, 0.16f, 0.18f, 0.20f, 1f);
                    if (!starved)
                    {
                        float fr = additive ? 0.247f : 0.949f, fg = additive ? 0.820f : 0.624f, fb = additive ? 0.910f : 0.239f;
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.85f, 1.82f, 2.2f, 1.1f, 0.22f, fr, fg, fb, 0.80f);
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.85f, -1.82f, 2.2f, 1.1f, 0.22f, fr, fg, fb, 0.80f);
                    }
                    break;

                case VisualKind.BuildingExpeditionCore:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 5.2f, 0f, 2.2f, 1.8f, 2.2f, 0.18f, 0.21f, 0.24f, 1f);
                    if (!starved)
                    {
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.4f, 2.02f, 1.8f, 1.0f, 0.2f, 0.949f, 0.624f, 0.239f, 0.80f);
                    }
                    break;

                case VisualKind.BuildingOilWell:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 7.6f, 0f, 1.15f, 5.0f, 1.15f, 0.11f, 0.12f, 0.14f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 9.8f, 0f, 2.6f, 0.45f, 0.7f, 0.22f, 0.18f, 0.16f, 1f);
                    break;

                case VisualKind.BuildingRefinery:
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.2f, 6.2f, -0.4f, 1.3f, 3.6f, 1.3f, 0.17f, 0.19f, 0.22f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.1f, 5.6f, 0.3f, 1.15f, 2.8f, 1.15f, 0.24f, 0.18f, 0.14f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 5.2f, 0f, 2.4f, 0.4f, 0.5f, 0.38f, 0.27f, 0.18f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.0f, 1.72f, 2.4f, 0.55f, 0.18f, 0.949f, 0.624f, 0.239f, 0.80f);
                    break;

                case VisualKind.BuildingReserveTank:
                {
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 4.15f, 0f, 3.45f, 0.48f, 3.45f, 0.15f, 0.17f, 0.19f, 1f);
                    bool lowRes = world.DieselReservoirs.Has(id) && world.DieselReservoirs.GetRef(id).CountdownSeconds < 40f;
                    float br = lowRes ? 0.851f : additive ? 0.247f : 0.949f;
                    float bg = lowRes ? 0.220f : additive ? 0.820f : 0.624f;
                    float bb = lowRes ? 0.161f : additive ? 0.910f : 0.239f;
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.4f, 0f, 3.32f, 0.38f, 3.32f, br, bg, bb, 0.80f);
                    break;
                }

                case VisualKind.BuildingValve:
                    if (world.Valves.Has(id))
                    {
                        ref readonly ValveComponent v = ref world.Valves.GetRef(id);
                        float vr = 0.62f, vg = 0.68f, vb = 0.74f;
                        if (v.IsOpen == 0) { vr = 0.851f; vg = 0.220f; vb = 0.161f; }
                        else if (v.InjectedFluid == FluidType.AdditiveDiesel || additive) { vr = 0.247f; vg = 0.820f; vb = 0.910f; }
                        else if (v.Priority == LogisticsPriority.Critical) { vr = 0.949f; vg = 0.624f; vb = 0.239f; }
                        else if (v.Priority == LogisticsPriority.Low) { vr = 0.427f; vg = 0.502f; vb = 0.569f; }
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.1f, 0f, 0.85f, 0.85f, 0.85f, vr, vg, vb, 0.80f);
                    }
                    break;

                case VisualKind.BuildingHeatedPipe:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.35f, 0f, 1.75f, 0.35f, 1.75f, 0.949f, 0.624f, 0.239f, 0.80f);
                    break;

                case VisualKind.BuildingChemicalPlant:
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.0f, 4.4f, 0.2f, 1.4f, 2.8f, 1.4f, 0.114f, 0.557f, 0.659f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0.9f, 4.4f, 0.2f, 1.4f, 2.8f, 1.4f, 0.247f, 0.820f, 0.910f, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 6.2f, -0.9f, 0.9f, 3.4f, 0.9f, 0.14f, 0.16f, 0.19f, 1f);
                    break;

                case VisualKind.BuildingAdditiveRefinery:
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.1f, 5.8f, 0f, 1.2f, 3.4f, 1.2f, 0.114f, 0.557f, 0.659f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.1f, 5.2f, 0f, 1.0f, 2.6f, 1.0f, 0.17f, 0.20f, 0.24f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.2f, 1.72f, 2.8f, 0.65f, 0.20f, 0.247f, 0.820f, 0.910f, 0.80f);
                    break;

                case VisualKind.BuildingHospital:
                    // Original industrial medical emblem (white/amber bars on dark slate plate — NO Red Cross, Geneva compliance!)
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.55f, 0f, 2.1f, 0.42f, 2.1f, 0.15f, 0.18f, 0.21f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.82f, 0f, 1.4f, 0.20f, 0.42f, 0.949f, 0.624f, 0.239f, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.82f, 0f, 0.42f, 0.20f, 1.4f, 0.949f, 0.624f, 0.239f, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.4f, 1.62f, 2.6f, 0.7f, 0.16f, 1.0f, 0.824f, 0.490f, 0.80f);
                    break;

                case VisualKind.BuildingTechSchool:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.8f, 0f, 3.6f, 0.45f, 2.6f, 0.114f, 0.557f, 0.659f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.6f, 1.52f, 2.8f, 0.55f, 0.16f, 0.247f, 0.820f, 0.910f, 0.80f);
                    break;

                case VisualKind.BuildingDrivingCenter:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.3f, 0f, 3.8f, 0.45f, 2.8f, 0.24f, 0.20f, 0.16f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.35f, 1.62f, 2.8f, 0.55f, 0.16f, 0.949f, 0.624f, 0.239f, 0.80f);
                    break;

                case VisualKind.BuildingHousing:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 4.18f, 0f, 4.4f, 0.35f, 3.0f, 0.16f, 0.18f, 0.21f, 1f);
                    if (tileTemp >= -2f)
                    {
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.55f, 1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.85f, 1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.55f, -1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.85f, -1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                    }
                    break;

                case VisualKind.BuildingGreenhouse:
                {
                    bool frozen = world.GreenhouseThermals.Has(id) && world.GreenhouseThermals.GetRef(id).IsFrozen != 0;
                    float gr = frozen ? 0.722f : 0.949f, gg = frozen ? 0.902f : 0.74f, gb = frozen ? 1.0f : 0.36f;
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.65f, 0f, 4.1f, 0.35f, 0.45f, 0.18f, 0.21f, 0.23f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.25f, 1.62f, 3.1f, 0.8f, 0.16f, gr, gg, gb, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.25f, -1.62f, 3.1f, 0.8f, 0.16f, gr, gg, gb, 0.80f);
                    break;
                }

                case VisualKind.BuildingCanteen:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0.9f, 3.6f, 0f, 0.65f, 2.2f, 0.65f, 0.18f, 0.20f, 0.22f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.15f, 1.43f, 2.2f, 0.65f, 0.16f, 1.0f, 0.824f, 0.490f, 0.80f);
                    break;

                case VisualKind.BuildingSteelFoundry:
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.1f, 4.45f, 0f, 1.5f, 1.25f, 3.6f, 0.15f, 0.17f, 0.19f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.1f, 4.45f, 0f, 1.5f, 1.25f, 3.6f, 0.15f, 0.17f, 0.19f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.3f, 6.2f, -1.1f, 0.95f, 3.0f, 0.95f, 0.12f, 0.13f, 0.15f, 1f);
                    if (!starved)
                    {
                        EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.15f, 1.82f, 1.8f, 1.05f, 0.18f, 1.0f, 0.42f, 0.10f, 0.80f);
                    }
                    break;

                case VisualKind.BuildingSnowplowGarage:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.35f, 0f, 4.4f, 0.55f, 3.6f, 0.16f, 0.18f, 0.20f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.45f, 1.72f, 2.6f, 0.35f, 0.18f, 1.0f, 0.824f, 0.490f, 0.80f);
                    break;

                case VisualKind.BuildingRadar:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 7.6f, 0f, 5.2f, 0.55f, 0.42f, 0.247f, 0.820f, 0.910f, 0.80f);
                    break;

                case VisualKind.BuildingBunker:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.05f, 0f, 3.1f, 0.42f, 3.1f, 0.14f, 0.16f, 0.18f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.35f, -1.42f, 2.1f, 0.28f, 0.24f, 0.949f, 0.624f, 0.239f, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.7f, 0.45f, 0f, 0.55f, 0.72f, 2.9f, 0.36f, 0.33f, 0.27f, 1f);
                    break;

                case VisualKind.BuildingBarracks:
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.1f, 3.9f, 0f, 1.1f, 1.4f, 2.4f, 0.16f, 0.19f, 0.17f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.6f, 5.4f, 1.0f, 0.22f, 3.8f, 0.22f, 0.28f, 0.31f, 0.34f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 1.4f, 1.62f, 2.6f, 0.55f, 0.16f, 0.949f, 0.624f, 0.239f, 0.80f);
                    break;

                case VisualKind.BuildingMilitiaArmory:
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.25f, 0f, 3.6f, 0.45f, 2.8f, 0.15f, 0.16f, 0.18f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.55f, 1.45f, 3.0f, 0.32f, 0.18f, 0.851f, 0.220f, 0.161f, 0.80f);
                    break;

                case VisualKind.BuildingAmmoFactory:
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.2f, 4.3f, 0f, 1.5f, 2.2f, 3.1f, 0.14f, 0.16f, 0.18f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.2f, 6.2f, -0.9f, 0.85f, 3.6f, 0.85f, 0.12f, 0.13f, 0.15f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0.3f, 1.8f, 1.72f, 2.2f, 0.85f, 0.20f, 0.949f, 0.624f, 0.239f, 0.80f);
                    break;

                case VisualKind.BuildingDualFactory:
                {
                    bool mil = !world.DualFactories.Has(id) || world.DualFactories.GetRef(id).MilitaryMode != 0;
                    float dr = mil ? 0.851f : 0.949f, dg = mil ? 0.29f : 0.624f, db = mil ? 0.20f : 0.239f;
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.25f, 4.0f, 0f, 1.6f, 1.2f, 3.6f, 0.16f, 0.18f, 0.20f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.25f, 4.0f, 0f, 1.6f, 1.2f, 3.6f, 0.16f, 0.18f, 0.20f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 2.65f, 1.85f, 3.6f, 0.38f, 0.20f, dr, dg, db, 0.80f);
                    break;
                }

                case VisualKind.BuildingRuined:
                {
                    // Jagged dark rubble chunks + glowing Blueprint hologram outline matching RuinDestiny.
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.0f, 0.95f, -0.6f, 1.5f, 1.8f, 1.4f, 0.20f, 0.19f, 0.18f, 1f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.1f, 0.65f, 0.8f, 1.4f, 1.2f, 1.2f, 0.26f, 0.24f, 0.22f, 1f);
                    float br = 0.247f, bg = 0.820f, bb = 0.910f; // Reconstruct = Cyan
                    if (world.Rubbles.Has(id))
                    {
                        RuinDestiny ruinDest = world.Rubbles.GetRef(id).Destiny;
                        if (ruinDest == RuinDestiny.Cannibalize) { br = 0.949f; bg = 0.624f; bb = 0.239f; }
                        else if (ruinDest == RuinDestiny.FortifyBunker) { br = 0.45f; bg = 0.72f; bb = 0.38f; }
                    }
                    // Hologram corner posts + top perimeter ring
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.75f, 1.6f, -1.45f, 0.16f, 2.8f, 0.16f, br, bg, bb, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.75f, 1.6f, -1.45f, 0.16f, 2.8f, 0.16f, br, bg, bb, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, -1.75f, 1.6f, 1.45f, 0.16f, 2.8f, 0.16f, br, bg, bb, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 1.75f, 1.6f, 1.45f, 0.16f, 2.8f, 0.16f, br, bg, bb, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.0f, -1.45f, 3.65f, 0.16f, 0.16f, br, bg, bb, 0.80f);
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0f, 3.0f, 1.45f, 3.65f, 0.16f, 0.16f, br, bg, bb, 0.80f);
                    break;
                }
            }

            // Damage/Critical structural scorch + rising dark damage plume
            if (buildings[i].DefId != (ushort)VisualKind.BuildingRuined && buildings[i].Band is IntegrityBand.Damaged or IntegrityBand.Critical)
            {
                EmitLocalDetail(state, ref count, ox, oz, rot, 0.4f, 4.9f, 0.2f, 1.1f, 1.1f, 1.1f, 0.10f, 0.10f, 0.11f, 1f);
                if (buildings[i].Band == IntegrityBand.Critical)
                {
                    EmitLocalDetail(state, ref count, ox, oz, rot, 0.55f, 6.4f, 0.1f, 1.4f, 1.5f, 1.4f, 0.949f, 0.40f, 0.10f, 0.80f);
                }
            }
        }

        // 3. Vehicle attachments (Snowplow, Half-Track, Rubble Tractor, Nomad Raider)
        ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
        Span<VehicleComponent> vehicles = world.Vehicles.Data;
        float alpha = world.Clock.InterpolationAlpha;
        for (int i = 0; i < vEntities.Length; i++)
        {
            EntityId vid = vEntities[i];
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
            float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
            float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
            float rot = tr.RotationStep45 * (MathF.PI / 4f);
            bool active = vehicles[i].Active != 0;

            if (world.IsM3Enabled && world.CombatUnits.Has(vid))
            {
                ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(vid);
                if (cu.FactionId != 0)
                {
                    // Nomad Raider: spiked steel bumper + bright yellow twin headlights!
                    EmitLocalDetail(state, ref count, px, pz, rot, 1.42f, 0.55f, 0f, 0.55f, 0.65f, 1.95f, 0.18f, 0.14f, 0.12f, 1f);
                    EmitLocalDetail(state, ref count, px, pz, rot, -0.35f, 1.75f, 0f, 0.95f, 0.55f, 1.1f, 0.30f, 0.18f, 0.13f, 1f);
                    if (active)
                    {
                        EmitLocalDetail(state, ref count, px, pz, rot, 1.35f, 0.95f, -0.55f, 0.28f, 0.28f, 0.28f, 0.98f, 0.85f, 0.22f, 0.80f);
                        EmitLocalDetail(state, ref count, px, pz, rot, 1.35f, 0.95f, 0.55f, 0.28f, 0.28f, 0.28f, 0.98f, 0.85f, 0.22f, 0.80f);
                    }
                }
                else if (cu.IsMilitarySelectable != 0)
                {
                    // Half-Track: armored turret, main barrel & cyan beacon
                    EmitLocalDetail(state, ref count, px, pz, rot, -0.1f, 1.85f, 0f, 1.35f, 0.72f, 1.25f, 0.16f, 0.19f, 0.22f, 1f);
                    EmitLocalDetail(state, ref count, px, pz, rot, 1.25f, 1.92f, 0f, 1.8f, 0.22f, 0.22f, 0.12f, 0.14f, 0.16f, 1f);
                    EmitLocalDetail(state, ref count, px, pz, rot, -0.2f, 2.35f, 0f, 0.55f, 0.22f, 0.55f, 0.247f, 0.820f, 0.910f, 0.80f);
                }
                else
                {
                    // Rubble Tractor: wide industrial dozer blade & warm amber cabin beacon
                    EmitLocalDetail(state, ref count, px, pz, rot, 1.45f, 0.65f, 0f, 0.55f, 1.1f, 2.65f, 0.22f, 0.20f, 0.16f, 1f);
                    EmitLocalDetail(state, ref count, px, pz, rot, 0f, 2.0f, 0f, 0.65f, 0.28f, 0.65f, 0.949f, 0.624f, 0.239f, 0.80f);
                }
            }
            else
            {
                EmitLocalDetail(state, ref count, px, pz, rot, 1.35f, 0.62f, 0f, 0.65f, 1.05f, 2.35f, 0.18f, 0.20f, 0.22f, 1f);
                if (active)
                {
                    EmitLocalDetail(state, ref count, px, pz, rot, 1.25f, 1.15f, -0.5f, 0.25f, 0.28f, 0.28f, 1.0f, 0.824f, 0.490f, 0.80f);
                    EmitLocalDetail(state, ref count, px, pz, rot, 1.25f, 1.15f, 0.5f, 0.25f, 0.28f, 0.28f, 1.0f, 0.824f, 0.490f, 0.80f);
                }
            }
        }

        // 4. Chemical Fires: incandescent orange flame core + tall dark charcoal smoke plume!
        ReadOnlySpan<EntityId> fireEntities = world.ChemicalFires.Entities;
        Span<ChemicalFireComponent> fires = world.ChemicalFires.Data;
        for (int i = 0; i < fireEntities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fireEntities[i]);
            float fx = tr.CurrX + 0.5f;
            float fz = tr.CurrY + 0.5f;
            float pulse = 0.85f + 0.25f * MathF.Sin((world.Clock.Tick * 0.6f) + i);
            float rad = Math.Clamp(fires[i].RadiusTiles * 0.62f, 1.2f, 3.2f) * pulse;
            EmitDetail(state, ref count, fx, 1.25f, fz, rad, 2.5f * pulse, rad, 0.35f, 0.98f, 0.45f, 0.10f, 0.80f);
            EmitDetail(state, ref count, fx + 0.25f, 2.6f, fz - 0.15f, rad * 0.65f, 2.2f, rad * 0.65f, 0.9f, 1.0f, 0.78f, 0.22f, 0.80f);
            // Rising charcoal smoke column
            EmitDetail(state, ref count, fx + 0.4f, 4.4f, fz - 0.2f, rad * 1.1f, 2.1f, rad * 1.1f, 0.2f, 0.12f, 0.12f, 0.13f, 1f);
            EmitDetail(state, ref count, fx + 1.0f, 6.8f, fz - 0.5f, rad * 1.45f, 2.4f, rad * 1.45f, 0.6f, 0.15f, 0.15f, 0.17f, 1f);
            EmitDetail(state, ref count, fx + 1.9f, 9.4f, fz - 0.9f, rad * 1.85f, 2.6f, rad * 1.85f, 1.1f, 0.20f, 0.21f, 0.23f, 1f);
        }

        // 5. Hollow RTS selection frame brackets under selected friendly CombatUnits (Cyan=military, Amber=civil)
        ReadOnlySpan<EntityId> cuEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> cuData = world.CombatUnits.Data;
        for (int i = 0; i < cuEntities.Length; i++)
        {
            if (cuData[i].FactionId != 0 || cuData[i].IsSelected == 0) continue;
            EntityId uid = cuEntities[i];
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uid);
            float ux = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha) + (world.Buildings.Has(uid) ? 0.5f : 0f);
            float uz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha) + (world.Buildings.Has(uid) ? 0.5f : 0f);
            float sr = cuData[i].IsMilitarySelectable != 0 ? 0.247f : 0.949f;
            float sg = cuData[i].IsMilitarySelectable != 0 ? 0.820f : 0.624f;
            float sb = cuData[i].IsMilitarySelectable != 0 ? 0.910f : 0.239f;
            float half = world.Buildings.Has(uid) ? 1.95f : world.Vehicles.Has(uid) ? 1.65f : 1.05f;
            float thick = 0.16f;
            float span = half * 2f;
            EmitDetail(state, ref count, ux, 0.16f, uz - half, span, 0.12f, thick, 0f, sr, sg, sb, 0.80f);
            EmitDetail(state, ref count, ux, 0.16f, uz + half, span, 0.12f, thick, 0f, sr, sg, sb, 0.80f);
            EmitDetail(state, ref count, ux - half, 0.16f, uz, thick, 0.12f, span, 0f, sr, sg, sb, 0.80f);
            EmitDetail(state, ref count, ux + half, 0.16f, uz, thick, 0.12f, span, 0f, sr, sg, sb, 0.80f);
        }

        long totalFloats = (long)count * 16L;
        if (!GdApi.ResizePackedFloat32(arr, totalFloats) || totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        fixed (float* src = state.DetailScratch)
        {
            Buffer.MemoryCopy(src, dst, totalFloats * sizeof(float), totalFloats * sizeof(float));
        }
    }

    private static void FillBuildingMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        world.EnsureSnapshotCurrent();
        int count = world.Buildings.Count;
        long totalFloats = (long)count * 16L;
        if (!GdApi.ResizePackedFloat32(arr, totalFloats) || totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        ReadOnlySpan<RenderInstance> instances = world.Snapshot.Instances;
        Span<BuildingComponent> buildings = world.Buildings.Data;

        int written = 0;
        for (int i = 0; i < instances.Length && written < count; i++)
        {
            ref readonly RenderInstance ri = ref instances[i];
            EntityId entityId = new(ri.EntityRawId);
            if (!world.Buildings.Has(entityId))
            {
                continue;
            }

            BuildingComponent bc = world.Buildings.GetRef(entityId);
            BuildingFlags bFlags = bc.Flags;
            bool alarm = (bFlags & BuildingFlags.UnderLocalAlarm) != 0 || (bFlags & BuildingFlags.StarvedOfFuel) != 0;
            bool additive = (bFlags & BuildingFlags.UsesAdditiveDiesel) != 0;

            (float sx, float sy, float sz, float r, float g, float b) = (VisualKind)ri.VisualKind switch
            {
                VisualKind.BuildingBoiler => additive
                    ? (3.6f, 5.4f, 3.6f, 0.14f, 0.34f, 0.40f)
                    : (3.6f, 5.4f, 3.6f, 0.25f, 0.23f, 0.21f),
                VisualKind.BuildingExpeditionCore => (4.0f, 4.4f, 4.0f, 0.26f, 0.28f, 0.30f),
                VisualKind.BuildingOilWell => (3.0f, 5.2f, 3.0f, 0.18f, 0.16f, 0.15f),
                VisualKind.BuildingRefinery => additive
                    ? (4.4f, 4.6f, 3.4f, 0.14f, 0.28f, 0.33f)
                    : (4.4f, 4.6f, 3.4f, 0.32f, 0.22f, 0.16f),
                VisualKind.BuildingPipe => (1.5f, 1.3f, 1.5f, 0.26f, 0.24f, 0.22f),
                VisualKind.BuildingHeatedPipe => (1.7f, 1.4f, 1.7f, 0.34f, 0.25f, 0.17f),
                VisualKind.BuildingValve => (1.9f, 2.5f, 1.9f, 0.22f, 0.25f, 0.28f),
                VisualKind.BuildingReserveTank => additive
                    ? (3.2f, 3.9f, 3.2f, 0.16f, 0.30f, 0.36f)
                    : (3.2f, 3.9f, 3.2f, 0.34f, 0.22f, 0.15f),
                VisualKind.BuildingHousing => (4.2f, 4.0f, 2.8f, 0.290f, 0.314f, 0.337f),
                VisualKind.BuildingGreenhouse => (4.0f, 2.5f, 3.2f, 0.26f, 0.36f, 0.32f),
                VisualKind.BuildingCanteen => (3.4f, 2.5f, 2.8f, 0.33f, 0.28f, 0.23f),
                VisualKind.BuildingSteelFoundry => (4.4f, 3.8f, 3.6f, 0.20f, 0.22f, 0.25f),
                VisualKind.BuildingSnowplowGarage => (4.2f, 3.1f, 3.4f, 0.28f, 0.27f, 0.24f),
                VisualKind.BuildingChemicalPlant => (4.2f, 4.0f, 3.4f, 0.16f, 0.28f, 0.34f),
                VisualKind.BuildingAdditiveRefinery => (4.4f, 4.4f, 3.4f, 0.13f, 0.31f, 0.39f),
                VisualKind.BuildingTechSchool => (3.8f, 3.4f, 2.8f, 0.21f, 0.29f, 0.34f),
                VisualKind.BuildingDrivingCenter => (4.0f, 2.9f, 3.0f, 0.29f, 0.25f, 0.20f),
                VisualKind.BuildingHospital => (3.8f, 3.2f, 3.2f, 0.44f, 0.49f, 0.53f),
                VisualKind.BuildingRadar => (2.0f, 7.2f, 2.0f, 0.20f, 0.24f, 0.27f),
                VisualKind.BuildingBunker => (2.8f, 1.8f, 2.8f, 0.169f, 0.188f, 0.212f),
                VisualKind.BuildingBarracks => (4.0f, 3.1f, 3.0f, 0.22f, 0.25f, 0.21f),
                VisualKind.BuildingMilitiaArmory => (3.4f, 2.8f, 2.6f, 0.23f, 0.21f, 0.22f),
                VisualKind.BuildingAmmoFactory => (4.2f, 3.4f, 3.2f, 0.25f, 0.22f, 0.19f),
                VisualKind.BuildingDualFactory => (4.6f, 3.5f, 3.6f, 0.23f, 0.26f, 0.28f),
                VisualKind.BuildingRuined => (3.6f, 1.05f, 3.0f, 0.16f, 0.15f, 0.14f),
                _ => (3.0f, 3.0f, 3.0f, 0.290f, 0.314f, 0.337f),
            };

            if (bc.DefId != (ushort)VisualKind.BuildingRuined && bc.Band == IntegrityBand.Damaged)
            {
                r *= 0.78f; g *= 0.74f; b *= 0.70f;
            }
            else if (bc.DefId != (ushort)VisualKind.BuildingRuined && bc.Band == IntegrityBand.Critical)
            {
                r *= 0.55f; g *= 0.42f; b *= 0.38f;
            }

            if ((VisualKind)ri.VisualKind == VisualKind.BuildingValve && world.Valves.Has(entityId))
            {
                ref readonly ValveComponent v = ref world.Valves.GetRef(entityId);
                if (v.IsOpen == 0) { r = 0.851f; g = 0.220f; b = 0.161f; }
                else if (v.InjectedFluid == FluidType.AdditiveDiesel || additive) { r = 0.247f; g = 0.820f; b = 0.910f; }
                else if (v.Priority == LogisticsPriority.Critical) { r = 0.949f; g = 0.624f; b = 0.239f; }
                else if (v.Priority == LogisticsPriority.Low) { r = 0.427f; g = 0.502f; b = 0.569f; }
            }
            else if (((VisualKind)ri.VisualKind == VisualKind.BuildingPipe || (VisualKind)ri.VisualKind == VisualKind.BuildingHeatedPipe) && world.PipeNodes.Has(entityId))
            {
                ref readonly PipeNodeComponent pn = ref world.PipeNodes.GetRef(entityId);
                if (pn.IsGelified != 0) { r = 0.722f; g = 0.902f; b = 1.0f; }
                else if (pn.CurrentFluid == FluidType.AdditiveDiesel) { r = 0.247f; g = 0.820f; b = 0.910f; }
            }
            else if (alarm)
            {
                r = 0.851f; g = 0.220f; b = 0.161f;
            }

            float rotRad = ri.RotationStep45 * (MathF.PI / 4f);
            WriteTransformAndColor(dst + (written * 16), ri.CurrX + 0.5f, sy * 0.5f, ri.CurrY + 0.5f, sx, sy, sz, rotRad, r, g, b, 1f);
            written++;
        }
        if (written < count) GdApi.ResizePackedFloat32(arr, (long)written * 16L);
    }

    private static void FillCitizenMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        world.EnsureSnapshotCurrent();
        int count = world.Citizens.Count;
        long totalFloats = (long)count * 16L;
        if (!GdApi.ResizePackedFloat32(arr, totalFloats) || totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        ReadOnlySpan<RenderInstance> instances = world.Snapshot.Instances;
        float alpha = world.Clock.InterpolationAlpha;

        int written = 0;
        for (int i = 0; i < instances.Length && written < count; i++)
        {
            ref readonly RenderInstance ri = ref instances[i];
            if (ri.VisualKind < (byte)VisualKind.CitizenWorker || ri.VisualKind > (byte)VisualKind.CitizenSoldier)
            {
                continue;
            }

            float px = ri.PrevX + ((ri.CurrX - ri.PrevX) * alpha);
            float pz = ri.PrevY + ((ri.CurrY - ri.PrevY) * alpha);

            (float r, float g, float b) = (VisualKind)ri.VisualKind switch
            {
                VisualKind.CitizenWorker => (0.76f, 0.62f, 0.32f),
                VisualKind.CitizenEngineer => (0.247f, 0.820f, 0.910f),
                VisualKind.CitizenDriver => (0.949f, 0.624f, 0.239f),
                VisualKind.CitizenSoldier => (0.29f, 0.36f, 0.30f),
                _ => (0.75f, 0.75f, 0.75f),
            };

            EntityId cid = new(ri.EntityRawId);
            if (world.CitizenRoutines.Has(cid) && world.CitizenRoutines.GetRef(cid).Phase == RoutinePhase.Garrisoned) continue;
            if (world.Citizens.Has(cid) && world.Citizens.GetRef(cid).IsMilitia != 0)
            {
                r = 0.78f; g = 0.28f; b = 0.22f;
            }
            else if (ri.StateColorCode == 3)
            {
                r = 0.851f; g = 0.220f; b = 0.161f;
            }

            WriteTransformAndColor(dst + (written * 16), px, 0.72f, pz, 1.35f, 1.60f, 1.35f, 0f, r, g, b, 1f);
            written++;
        }
        if (written < count) GdApi.ResizePackedFloat32(arr, (long)written * 16L);
    }

    private static void FillVehicleMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        world.EnsureSnapshotCurrent();
        int count = world.Vehicles.Count;
        long totalFloats = (long)count * 16L;
        if (!GdApi.ResizePackedFloat32(arr, totalFloats) || totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        ReadOnlySpan<RenderInstance> instances = world.Snapshot.Instances;
        float alpha = world.Clock.InterpolationAlpha;

        int written = 0;
        for (int i = 0; i < instances.Length && written < count; i++)
        {
            ref readonly RenderInstance ri = ref instances[i];
            EntityId entityId = new(ri.EntityRawId);
            if (!world.Vehicles.Has(entityId))
            {
                continue;
            }

            float px = ri.PrevX + ((ri.CurrX - ri.PrevX) * alpha);
            float pz = ri.PrevY + ((ri.CurrY - ri.PrevY) * alpha);
            float rotRad = ri.RotationStep45 * (MathF.PI / 4f);
            bool gelified = world.Vehicles.GetRef(entityId).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified;

            (float sx, float sy, float sz, float r, float g, float b) = (VisualKind)ri.VisualKind switch
            {
                VisualKind.VehicleHalfTrack => (2.6f, 1.55f, 1.85f, 0.28f, 0.34f, 0.39f),
                VisualKind.VehicleRubbleTractor => (2.5f, 1.65f, 2.0f, 0.76f, 0.56f, 0.22f),
                VisualKind.VehicleNomadRaider => gelified
                    ? (2.4f, 1.4f, 1.65f, 0.722f, 0.902f, 1.0f)
                    : (2.4f, 1.4f, 1.65f, 0.478f, 0.251f, 0.161f), // #7A4029 rust brown
                _ => ri.StateColorCode switch
                {
                    2 => (2.3f, 1.5f, 1.6f, 0.247f, 0.820f, 0.910f), // Additive cyan
                    3 => (2.3f, 1.5f, 1.6f, 0.851f, 0.220f, 0.161f), // Stopped / Cold Crank
                    _ => (2.3f, 1.5f, 1.6f, 1.0f, 0.824f, 0.490f),   // #FFD27D warm headlight amber snowplow
                },
            };

            if ((VisualKind)ri.VisualKind == VisualKind.VehicleHalfTrack && gelified)
            {
                r = 0.722f; g = 0.902f; b = 1.0f;
            }

            WriteTransformAndColor(dst + (written * 16), px, sy * 0.55f, pz, sx, sy, sz, rotRad, r, g, b, 1f);
            written++;
        }
        if (written < count) GdApi.ResizePackedFloat32(arr, (long)written * 16L);
    }

    private static void FillSurfaceRgba8(
        SimBridgeState state,
        int minTileX,
        int minTileY,
        int width,
        int height,
        GdPackedByteArray* arr)
    {
        if (width <= 0 || height <= 0 || width > MaxTextureDim || height > MaxTextureDim)
        {
            GdApi.ResizePackedByte(arr, 0);
            return;
        }

        long totalBytes = (long)width * height * 4L;
        if (!GdApi.ResizePackedByte(arr, totalBytes)) return;
        byte* dst = GdApi.PackedByteArrayIndex(arr, 0);
        if (dst == null) return;

        SimulationWorld world = state.World;
        float ambient = world.AmbientTempC;
        int normAmb = (int)(((ambient + 40f) / 70f) * 255f);
        byte ambByte = (byte)(normAmb < 0 ? 0 : normAmb > 255 ? 255 : normAmb);

        // Chunk-span horizontal sweep: 1 Dictionary lookup per 64 pixels instead of 2 per pixel (~128x fewer lookups!)
        int y = 0;
        while (y < height)
        {
            int ty0 = minTileY + y;
            int chy = ty0 >> 6;
            int oy = chy * SimConstants.ChunkSize;
            int ly0 = ty0 - oy;
            int spanY = Math.Min(height - y, SimConstants.ChunkSize - ly0);

            int x = 0;
            while (x < width)
            {
                int tx0 = minTileX + x;
                int chx = tx0 >> 6;
                int ox = chx * SimConstants.ChunkSize;
                int lx0 = tx0 - ox;
                int spanX = Math.Min(width - x, SimConstants.ChunkSize - lx0);

                if (world.Chunks.TryGetChunk(new ChunkCoord(chx, chy), out WorldChunk? ch) && ch != null)
                {
                    SurfaceCell[] surf = ch.Surface;
                    float[] therm = ch.Thermal;
                    for (int dy = 0; dy < spanY; dy++)
                    {
                        int cRow = (ly0 + dy) * SimConstants.ChunkSize + lx0;
                        nint dRow = ((nint)(y + dy) * width + x) * 4;
                        for (int dx = 0; dx < spanX; dx++)
                        {
                            int cIdx = cRow + dx;
                            SurfaceCell cell = surf[cIdx];
                            float temp = therm[cIdx];
                            nint idx = dRow + ((nint)dx * 4);
                            dst[idx] = cell.SnowDepth;
                            dst[idx + 1] = (byte)(cell.RoadTier > 3 ? 255 : cell.RoadTier * 85);
                            int normT = (int)(((temp + 40f) / 70f) * 255f);
                            dst[idx + 2] = (byte)(normT < 0 ? 0 : normT > 255 ? 255 : normT);
                            dst[idx + 3] = cell.FireIntensity > 0 ? (byte)255
                                : cell.RubbleLevel > 0 ? (byte)140
                                : cell.TerrainKind switch { 1 => (byte)18, 2 => (byte)22, 3 => (byte)38, 4 => (byte)52, _ => (byte)0 };
                        }
                    }
                }
                else
                {
                    for (int dy = 0; dy < spanY; dy++)
                    {
                        nint dRow = ((nint)(y + dy) * width + x) * 4;
                        for (int dx = 0; dx < spanX; dx++)
                        {
                            nint idx = dRow + ((nint)dx * 4);
                            dst[idx] = 0;
                            dst[idx + 1] = 0;
                            dst[idx + 2] = ambByte;
                            dst[idx + 3] = 0;
                        }
                    }
                }
                x += spanX;
            }
            y += spanY;
        }
    }

    private static void FillOverlayRgba8(
        SimBridgeState state,
        int overlayMode,
        int minTileX,
        int minTileY,
        int width,
        int height,
        GdPackedByteArray* arr)
    {
        if (width <= 0 || height <= 0 || width > MaxTextureDim || height > MaxTextureDim)
        {
            GdApi.ResizePackedByte(arr, 0);
            return;
        }

        long totalBytes = (long)width * height * 4L;
        if (!GdApi.ResizePackedByte(arr, totalBytes)) return;
        byte* dst = GdApi.PackedByteArrayIndex(arr, 0);
        if (dst == null) return;

        SimulationWorld world = state.World;
        float ambient = world.AmbientTempC;
        bool gelifiedWeather = ambient <= -40f;
        bool cb = state.ColorblindMode;

        if (overlayMode == 1)
        {
            byte* ambRgba = stackalloc byte[4];
            WriteThermalColor(ambient, ambient, cb, ambRgba);
            uint ambPacked = *(uint*)ambRgba;
            int y = 0;
            while (y < height)
            {
                int ty0 = minTileY + y;
                int chy = ty0 >> 6;
                int ly0 = ty0 - (chy * SimConstants.ChunkSize);
                int spanY = Math.Min(height - y, SimConstants.ChunkSize - ly0);
                int x = 0;
                while (x < width)
                {
                    int tx0 = minTileX + x;
                    int chx = tx0 >> 6;
                    int lx0 = tx0 - (chx * SimConstants.ChunkSize);
                    int spanX = Math.Min(width - x, SimConstants.ChunkSize - lx0);
                    if (world.Chunks.TryGetChunk(new ChunkCoord(chx, chy), out WorldChunk? ch) && ch != null)
                    {
                        float[] therm = ch.Thermal;
                        for (int dy = 0; dy < spanY; dy++)
                        {
                            int cRow = (ly0 + dy) * SimConstants.ChunkSize + lx0;
                            nint dRow = ((nint)(y + dy) * width + x) * 4;
                            for (int dx = 0; dx < spanX; dx++)
                            {
                                WriteThermalColor(therm[cRow + dx], ambient, cb, dst + dRow + ((nint)dx * 4));
                            }
                        }
                    }
                    else
                    {
                        for (int dy = 0; dy < spanY; dy++)
                        {
                            uint* dRow32 = (uint*)(dst + (((nint)(y + dy) * width + x) * 4));
                            for (int dx = 0; dx < spanX; dx++) dRow32[dx] = ambPacked;
                        }
                    }
                    x += spanX;
                }
                y += spanY;
            }
            return;
        }

        if (overlayMode == 2)
        {
            int bCount = world.Buildings.Count;
            Span<BuildingComponent> buildings = world.Buildings.Data;
            int* emitterX = stackalloc int[bCount < 64 ? bCount : 64];
            int* emitterY = stackalloc int[bCount < 64 ? bCount : 64];
            byte* emitterAdd = stackalloc byte[bCount < 64 ? bCount : 64];
            int emitterCount = 0;

            for (int i = 0; i < bCount && emitterCount < 64; i++)
            {
                ushort def = buildings[i].DefId;
                if (def != (ushort)VisualKind.BuildingBoiler && def != (ushort)VisualKind.BuildingRefinery && def != (ushort)VisualKind.BuildingAdditiveRefinery)
                {
                    continue;
                }

                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(world.Buildings.Entities[i]);
                emitterX[emitterCount] = (int)tr.CurrX;
                emitterY[emitterCount] = (int)tr.CurrY;
                bool isAdd = def == (ushort)VisualKind.BuildingAdditiveRefinery ||
                    (buildings[i].Flags & BuildingFlags.UsesAdditiveDiesel) != 0 ||
                    (world.PipeNodes.Has(world.Buildings.Entities[i]) && world.PipeNodes.GetRef(world.Buildings.Entities[i]).CurrentFluid == FluidType.AdditiveDiesel);
                emitterAdd[emitterCount] = isAdd ? (byte)1 : (byte)0;
                emitterCount++;
            }

            const int supplyRadiusSq = 100;
            for (int y = 0; y < height; y++)
            {
                int ty = minTileY + y;
                int row = y * width * 4;
                for (int x = 0; x < width; x++)
                {
                    int tx = minTileX + x;
                    int idx = row + (x * 4);
                    bool covered = false;
                    bool additive = false;
                    for (int e = 0; e < emitterCount; e++)
                    {
                        int dx = tx - emitterX[e];
                        int dy = ty - emitterY[e];
                        if ((dx * dx) + (dy * dy) <= supplyRadiusSq)
                        {
                            covered = true;
                            if (emitterAdd[e] != 0)
                            {
                                additive = true;
                                break;
                            }
                        }
                    }

                    if (!covered)
                    {
                        dst[idx] = 16; dst[idx + 1] = 24; dst[idx + 2] = 36; dst[idx + 3] = 88;
                    }
                    else if (additive)
                    {
                        if (cb) { dst[idx] = 86; dst[idx + 1] = 180; dst[idx + 2] = 233; dst[idx + 3] = 215; }
                        else { dst[idx] = 63; dst[idx + 1] = 209; dst[idx + 2] = 232; dst[idx + 3] = 215; }
                    }
                    else if (gelifiedWeather)
                    {
                        bool stripe = ((tx + ty) & 1) == 0;
                        dst[idx] = stripe ? (byte)184 : (byte)120;
                        dst[idx + 1] = stripe ? (byte)230 : (byte)176;
                        dst[idx + 2] = 255;
                        dst[idx + 3] = 230;
                    }
                    else
                    {
                        if (cb) { dst[idx] = 230; dst[idx + 1] = 159; dst[idx + 2] = 0; dst[idx + 3] = 195; }
                        else { dst[idx] = 242; dst[idx + 1] = 159; dst[idx + 2] = 61; dst[idx + 3] = 195; }
                    }
                }
            }

            // Stamp crisp 3x3 highlights over actual pipeline nodes/valves/reserve tanks.
            ReadOnlySpan<EntityId> pEntities = world.PipeNodes.Entities;
            Span<PipeNodeComponent> pNodes = world.PipeNodes.Data;
            for (int i = 0; i < pEntities.Length; i++)
            {
                EntityId pe = pEntities[i];
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(pe);
                int cx = (int)tr.CurrX - minTileX;
                int cy = (int)tr.CurrY - minTileY;
                bool closedValve = world.Valves.Has(pe) && world.Valves.GetRef(pe).IsOpen == 0;
                bool starved = (world.Buildings.GetRef(pe).Flags & BuildingFlags.StarvedOfFuel) != 0;
                byte rr = cb ? (byte)230 : (byte)242, gg = (byte)159, bb = cb ? (byte)0 : (byte)61;
                if (closedValve || starved) { rr = cb ? (byte)213 : (byte)217; gg = cb ? (byte)94 : (byte)56; bb = cb ? (byte)0 : (byte)41; }
                else if (pNodes[i].IsGelified != 0) { rr = 184; gg = 230; bb = 255; }
                else if (pNodes[i].CurrentFluid == FluidType.AdditiveDiesel) { rr = cb ? (byte)86 : (byte)63; gg = cb ? (byte)180 : (byte)209; bb = cb ? (byte)233 : (byte)232; }

                for (int oy = -1; oy <= 1; oy++)
                {
                    int py = cy + oy;
                    if (py < 0 || py >= height) continue;
                    for (int ox = -1; ox <= 1; ox++)
                    {
                        int px = cx + ox;
                        if (px < 0 || px >= width) continue;
                        int idx = ((py * width) + px) * 4;
                        dst[idx] = rr; dst[idx + 1] = gg; dst[idx + 2] = bb; dst[idx + 3] = 250;
                    }
                }
            }
            return;
        }

        if (overlayMode == 3)
        {
            // F3: Mobility, Snow & Snowplow routes (chunk-span sweep)
            uint offRoadPacked = (uint)16 | ((uint)24 << 8) | ((uint)36 << 16) | ((uint)95 << 24);
            int y = 0;
            while (y < height)
            {
                int ty0 = minTileY + y;
                int chy = ty0 >> 6;
                int ly0 = ty0 - (chy * SimConstants.ChunkSize);
                int spanY = Math.Min(height - y, SimConstants.ChunkSize - ly0);
                int x = 0;
                while (x < width)
                {
                    int tx0 = minTileX + x;
                    int chx = tx0 >> 6;
                    int lx0 = tx0 - (chx * SimConstants.ChunkSize);
                    int spanX = Math.Min(width - x, SimConstants.ChunkSize - lx0);
                    if (world.Chunks.TryGetChunk(new ChunkCoord(chx, chy), out WorldChunk? ch) && ch != null)
                    {
                        SurfaceCell[] surf = ch.Surface;
                        for (int dy = 0; dy < spanY; dy++)
                        {
                            int cRow = (ly0 + dy) * SimConstants.ChunkSize + lx0;
                            nint dRow = ((nint)(y + dy) * width + x) * 4;
                            for (int dx = 0; dx < spanX; dx++)
                            {
                                SurfaceCell cell = surf[cRow + dx];
                                nint idx = dRow + ((nint)dx * 4);
                                if (cell.RoadTier == 0)
                                {
                                    *(uint*)(dst + idx) = offRoadPacked;
                                }
                                else if (cell.RoadTier == 3)
                                {
                                    if (cb) { dst[idx] = 86; dst[idx + 1] = 180; dst[idx + 2] = 233; dst[idx + 3] = 225; }
                                    else { dst[idx] = 63; dst[idx + 1] = 209; dst[idx + 2] = 232; dst[idx + 3] = 225; }
                                }
                                else if (cell.SnowDepth < 20)
                                {
                                    if (cb) { dst[idx] = 0; dst[idx + 1] = 158; dst[idx + 2] = 115; dst[idx + 3] = 225; }
                                    else { dst[idx] = 74; dst[idx + 1] = 196; dst[idx + 2] = 128; dst[idx + 3] = 225; }
                                }
                                else if (cell.SnowDepth < 90)
                                {
                                    if (cb) { dst[idx] = 230; dst[idx + 1] = 159; dst[idx + 2] = 0; dst[idx + 3] = 230; }
                                    else { dst[idx] = 242; dst[idx + 1] = 185; dst[idx + 2] = 61; dst[idx + 3] = 230; }
                                }
                                else
                                {
                                    if (cb) { dst[idx] = 213; dst[idx + 1] = 94; dst[idx + 2] = 0; dst[idx + 3] = 235; }
                                    else { dst[idx] = 217; dst[idx + 1] = 56; dst[idx + 2] = 41; dst[idx + 3] = 235; }
                                }
                            }
                        }
                    }
                    else
                    {
                        for (int dy = 0; dy < spanY; dy++)
                        {
                            uint* dRow32 = (uint*)(dst + (((nint)(y + dy) * width + x) * 4));
                            for (int dx = 0; dx < spanX; dx++) dRow32[dx] = offRoadPacked;
                        }
                    }
                    x += spanX;
                }
                y += spanY;
            }

            // Highlight snowplow vehicles
            ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
            for (int i = 0; i < vEntities.Length; i++)
            {
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vEntities[i]);
                int cx = (int)MathF.Floor(tr.CurrX) - minTileX;
                int cy = (int)MathF.Floor(tr.CurrY) - minTileY;
                for (int oy = -1; oy <= 1; oy++)
                {
                    int py = cy + oy;
                    if (py < 0 || py >= height) continue;
                    for (int ox = -1; ox <= 1; ox++)
                    {
                        int px = cx + ox;
                        if (px < 0 || px >= width) continue;
                        int idx = ((py * width) + px) * 4;
                        dst[idx] = 255; dst[idx + 1] = 210; dst[idx + 2] = 125; dst[idx + 3] = 255;
                    }
                }
            }
            return;
        }

        if (overlayMode == 4)
        {
            // F4: Optical Vision, Radar Coverage & Chemical Smoke (chunk-span sweep)
            int y = 0;
            while (y < height)
            {
                int ty0 = minTileY + y;
                int chy = ty0 >> 6;
                int ly0 = ty0 - (chy * SimConstants.ChunkSize);
                int spanY = Math.Min(height - y, SimConstants.ChunkSize - ly0);
                int x = 0;
                while (x < width)
                {
                    int tx0 = minTileX + x;
                    int chx = tx0 >> 6;
                    int lx0 = tx0 - (chx * SimConstants.ChunkSize);
                    int spanX = Math.Min(width - x, SimConstants.ChunkSize - lx0);
                    if (world.Chunks.TryGetChunk(new ChunkCoord(chx, chy), out WorldChunk? ch) && ch != null)
                    {
                        VisibilityCell[] vis = ch.Visibility;
                        for (int dy = 0; dy < spanY; dy++)
                        {
                            int ty = ty0 + dy;
                            int cRow = (ly0 + dy) * SimConstants.ChunkSize + lx0;
                            nint dRow = ((nint)(y + dy) * width + x) * 4;
                            for (int dx = 0; dx < spanX; dx++)
                            {
                                int tx = tx0 + dx;
                                VisibilityCell vc = vis[cRow + dx];
                                nint idx = dRow + ((nint)dx * 4);
                                if (vc.SmokeDensity > 128)
                                {
                                    bool radarDot = vc.RadarMask > 0 && ((tx + ty) & 1) == 0;
                                    dst[idx] = radarDot ? (cb ? (byte)86 : (byte)63) : (byte)28;
                                    dst[idx + 1] = radarDot ? (cb ? (byte)180 : (byte)209) : (byte)24;
                                    dst[idx + 2] = radarDot ? (cb ? (byte)233 : (byte)232) : (byte)20;
                                    dst[idx + 3] = 235;
                                }
                                else if (vc.RadarMask > 0 && vc.OpticalMask > 0)
                                {
                                    if (cb) { dst[idx] = 86; dst[idx + 1] = 180; dst[idx + 2] = 233; dst[idx + 3] = 170; }
                                    else { dst[idx] = 63; dst[idx + 1] = 209; dst[idx + 2] = 232; dst[idx + 3] = 170; }
                                }
                                else if (vc.RadarMask > 0)
                                {
                                    dst[idx] = 32; dst[idx + 1] = 132; dst[idx + 2] = 186; dst[idx + 3] = 185;
                                }
                                else if (vc.OpticalMask > 0)
                                {
                                    if (cb) { dst[idx] = 0; dst[idx + 1] = 158; dst[idx + 2] = 115; dst[idx + 3] = 130; }
                                    else { dst[idx] = 110; dst[idx + 1] = 196; dst[idx + 2] = 148; dst[idx + 3] = 130; }
                                }
                                else
                                {
                                    dst[idx] = 12; dst[idx + 1] = 16; dst[idx + 2] = 24; dst[idx + 3] = 205;
                                }
                            }
                        }
                    }
                    else
                    {
                        for (int dy = 0; dy < spanY; dy++)
                        {
                            int ty = ty0 + dy;
                            nint dRow = ((nint)(y + dy) * width + x) * 4;
                            for (int dx = 0; dx < spanX; dx++)
                            {
                                int tx = tx0 + dx;
                                VisibilityCell vc = VisibilityAndRadarSystem.GetVisibilityAt(world, tx, ty);
                                nint idx = dRow + ((nint)dx * 4);
                                if (vc.RadarMask > 0)
                                {
                                    dst[idx] = 32; dst[idx + 1] = 132; dst[idx + 2] = 186; dst[idx + 3] = 185;
                                }
                                else
                                {
                                    dst[idx] = 12; dst[idx + 1] = 16; dst[idx + 2] = 24; dst[idx + 3] = 205;
                                }
                            }
                        }
                    }
                    x += spanX;
                }
                y += spanY;
            }

            // Stamp crimson / vermilion blips for active hostile units
            ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
            Span<CombatUnitComponent> uData = world.CombatUnits.Data;
            for (int i = 0; i < uEntities.Length; i++)
            {
                if (uData[i].FactionId == 0 || uData[i].CurrentHp <= 0f) continue;
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uEntities[i]);
                StampOverlayRect(dst, width, height, (int)MathF.Floor(tr.CurrX) - minTileX, (int)MathF.Floor(tr.CurrY) - minTileY, 1,
                    cb ? (byte)213 : (byte)217, cb ? (byte)94 : (byte)56, cb ? (byte)0 : (byte)41, 255);
            }
            return;
        }

        if (overlayMode == 5)
        {
            // F5: Districts, Local Alarm, Ruins, Bunkers & Chemical Fires
            bool alarmActive = world.DistrictPolicies[0].SecurityState == DistrictSecurityState.LocalAlarm || world.Economy.LocalAlarmActiveCount > 0;
            if (!alarmActive)
            {
                ReadOnlySpan<EntityId> bCheck = world.Buildings.Entities;
                for (int i = 0; i < bCheck.Length; i++)
                {
                    if ((world.Buildings.GetRef(bCheck[i]).Flags & BuildingFlags.UnderLocalAlarm) != 0)
                    {
                        alarmActive = true;
                        break;
                    }
                }
            }

            for (int y = 0; y < height; y++)
            {
                int ty = minTileY + y;
                int row = y * width * 4;
                for (int x = 0; x < width; x++)
                {
                    int tx = minTileX + x;
                    int idx = row + (x * 4);
                    bool border = (Math.Abs(tx) % 16 == 0) || (Math.Abs(ty) % 16 == 0);
                    if (alarmActive)
                    {
                        // Low-luminance slate-violet wash keeps bright amber Chemical Fires unmistakably legible!
                        dst[idx] = border ? (byte)148 : (byte)92;
                        dst[idx + 1] = border ? (byte)112 : (byte)68;
                        dst[idx + 2] = border ? (byte)196 : (byte)128;
                        dst[idx + 3] = border ? (byte)235 : (byte)120;
                    }
                    else
                    {
                        dst[idx] = border ? (byte)102 : (byte)16;
                        dst[idx + 1] = border ? (byte)138 : (byte)24;
                        dst[idx + 2] = border ? (byte)162 : (byte)36;
                        dst[idx + 3] = border ? (byte)220 : (byte)115;
                    }
                }
            }

            // Stamp Bunkers (steel-blue cover), Ruins (5x5 by destiny), and Active Fires (5x5 orange-red)
            ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
            for (int i = 0; i < bEntities.Length; i++)
            {
                EntityId bid = bEntities[i];
                ref readonly BuildingComponent bc = ref world.Buildings.GetRef(bid);
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bid);
                int cx = (int)tr.CurrX - minTileX;
                int cy = (int)tr.CurrY - minTileY;
                if (bc.DefId == (ushort)VisualKind.BuildingBunker)
                {
                    StampOverlayRect(dst, width, height, cx, cy, 1, cb ? (byte)86 : (byte)108, cb ? (byte)180 : (byte)168, cb ? (byte)233 : (byte)224, 240);
                }
                else if (world.Rubbles.Has(bid))
                {
                    RuinDestiny rd = world.Rubbles.GetRef(bid).Destiny;
                    byte rr = rd == RuinDestiny.Cannibalize ? (cb ? (byte)230 : (byte)242) : rd == RuinDestiny.FortifyBunker ? (cb ? (byte)0 : (byte)116) : (cb ? (byte)86 : (byte)63);
                    byte gg = rd == RuinDestiny.Cannibalize ? (byte)159 : rd == RuinDestiny.FortifyBunker ? (cb ? (byte)158 : (byte)184) : (cb ? (byte)180 : (byte)209);
                    byte bb = rd == RuinDestiny.Cannibalize ? (cb ? (byte)0 : (byte)61) : rd == RuinDestiny.FortifyBunker ? (cb ? (byte)115 : (byte)96) : (cb ? (byte)233 : (byte)232);
                    StampOverlayRect(dst, width, height, cx, cy, 2, rr, gg, bb, 245);
                }
            }

            ReadOnlySpan<EntityId> fEntities = world.ChemicalFires.Entities;
            for (int i = 0; i < fEntities.Length; i++)
            {
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fEntities[i]);
                StampOverlayRect(dst, width, height, (int)tr.CurrX - minTileX, (int)tr.CurrY - minTileY, 2,
                    cb ? (byte)213 : (byte)255, cb ? (byte)94 : (byte)196, cb ? (byte)0 : (byte)42, 250);
            }
            return;
        }

        for (long i = 0; i < totalBytes; i++)
        {
            dst[i] = 0;
        }
    }

    private static void StampOverlayRect(byte* dst, int width, int height, int cx, int cy, int half, byte r, byte g, byte b, byte a)
    {
        for (int oy = -half; oy <= half; oy++)
        {
            int py = cy + oy;
            if (py < 0 || py >= height) continue;
            for (int ox = -half; ox <= half; ox++)
            {
                int px = cx + ox;
                if (px < 0 || px >= width) continue;
                int idx = ((py * width) + px) * 4;
                dst[idx] = r; dst[idx + 1] = g; dst[idx + 2] = b; dst[idx + 3] = a;
            }
        }
    }

    private static void WriteThermalColor(float temp, float ambient, bool colorblind, byte* dst)
    {
        float t = (temp + 55f) / 85f;
        if (t < 0f) t = 0f;
        else if (t > 1f) t = 1f;

        if (colorblind)
        {
            if (t < 0.5f)
            {
                float k = t * 2f;
                dst[0] = (byte)(16 + (k * 70f));
                dst[1] = (byte)(24 + (k * 156f));
                dst[2] = (byte)(36 + (k * 197f));
            }
            else
            {
                float k = (t - 0.5f) * 2f;
                dst[0] = (byte)(86 + (k * 144f));
                dst[1] = (byte)(180 - (k * 21f));
                dst[2] = (byte)(233 - (k * 233f));
            }
            dst[3] = temp > ambient + 2f ? (byte)168 : (byte)68;
            return;
        }

        if (t < 0.38f)
        {
            float k = t / 0.38f;
            dst[0] = (byte)(16 + (k * 20f));
            dst[1] = (byte)(36 + (k * 42f));
            dst[2] = (byte)(68 + (k * 48f));
        }
        else if (t < 0.68f)
        {
            float k = (t - 0.38f) / 0.30f;
            dst[0] = (byte)(36 + (k * 116f));
            dst[1] = (byte)(78 + (k * 24f));
            dst[2] = (byte)(116 - (k * 64f));
        }
        else
        {
            float k = (t - 0.68f) / 0.32f;
            dst[0] = (byte)(152 + (k * 66f));
            dst[1] = (byte)(102 + (k * 20f));
            dst[2] = (byte)(52 - (k * 8f));
        }

        dst[3] = temp > ambient + 2f ? (byte)168 : (byte)68;
    }

    private static void WriteTransformAndColor(
        float* dst,
        float x, float y, float z,
        float sx, float sy, float sz,
        float rotRad,
        float r, float g, float b, float a)
    {
        float c = MathF.Cos(rotRad);
        float s = MathF.Sin(rotRad);

        dst[0] = c * sx;
        dst[1] = 0f;
        dst[2] = s * sz;
        dst[3] = x;

        dst[4] = 0f;
        dst[5] = sy;
        dst[6] = 0f;
        dst[7] = y;

        dst[8] = -s * sx;
        dst[9] = 0f;
        dst[10] = c * sz;
        dst[11] = z;

        dst[12] = r;
        dst[13] = g;
        dst[14] = b;
        dst[15] = a;
    }

    private static void FormatHex64(ulong value, byte* dst)
    {
        ReadOnlySpan<byte> digits = "0123456789ABCDEF"u8;
        dst[0] = (byte)'0';
        dst[1] = (byte)'x';
        for (int i = 0; i < 16; i++)
        {
            int shift = (15 - i) * 4;
            dst[2 + i] = digits[(int)((value >> shift) & 0xFUL)];
        }
        dst[18] = 0;
    }

    private static void CopyScratchToPacked(SimBridgeState state, int count, GdPackedFloat32Array* arr)
    {
        long totalFloats = (long)count * 16L;
        if (!GdApi.ResizePackedFloat32(arr, totalFloats) || totalFloats == 0)
        {
            return;
        }
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        fixed (float* src = state.DetailScratch)
        {
            Buffer.MemoryCopy(src, dst, totalFloats * sizeof(float), totalFloats * sizeof(float));
        }
    }

    private static float GetBuildingStateCode(SimulationWorld world, EntityId id, in BuildingComponent bc)
    {
        if (world.PipeNodes.Has(id) && world.PipeNodes.GetRef(id).IsGelified != 0) return 0.75f;
        if (world.Valves.Has(id))
        {
            ref readonly ValveComponent v = ref world.Valves.GetRef(id);
            if (v.IsOpen == 0) return 1.0f;
            if (v.InjectedFluid == FluidType.AdditiveDiesel) return 0.25f;
        }
        if ((bc.Flags & BuildingFlags.UnderLocalAlarm) != 0 || bc.Band == IntegrityBand.Critical) return 1.0f;
        if ((bc.Flags & BuildingFlags.StarvedOfFuel) != 0) return 0.50f;
        if (world.GreenhouseThermals.Has(id) && world.GreenhouseThermals.GetRef(id).IsFrozen != 0) return 0.50f;
        if ((bc.Flags & BuildingFlags.UsesAdditiveDiesel) != 0) return 0.25f;
        if (world.PipeNodes.Has(id) && world.PipeNodes.GetRef(id).CurrentFluid == FluidType.AdditiveDiesel) return 0.25f;
        if (world.DualFactories.Has(id) && world.DualFactories.GetRef(id).MilitaryMode != 0) return 1.0f;
        return 0.0f;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    private static float SmoothAngleIndexed(SimBridgeState state, uint[] rawArr, float[] valArr, EntityId id, float targetRad, float radPerSec = 10f, float dt = 1f / 60f)
    {
        int idx = id.Index;
        if (idx >= rawArr.Length)
        {
            bool isTurret = ReferenceEquals(rawArr, state.TurretYawRaw);
            state.EnsureVisualCacheCapacity(idx);
            rawArr = isTurret ? state.TurretYawRaw : state.EntityYawRaw;
            valArr = isTurret ? state.TurretYawVal : state.EntityYawVal;
        }
        if (rawArr[idx] != id.Raw)
        {
            rawArr[idx] = id.Raw;
            valArr[idx] = targetRad;
            return targetRad;
        }
        float cur = valArr[idx];
        float diff = targetRad - cur;
        while (diff > MathF.PI) diff -= MathF.PI * 2f;
        while (diff < -MathF.PI) diff += MathF.PI * 2f;
        float maxStep = radPerSec * dt;
        float next = MathF.Abs(diff) <= maxStep ? targetRad : cur + MathF.Sign(diff) * maxStep;
        valArr[idx] = next;
        return next;
    }

    private static void FillRenderRevisions(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        if (!GdApi.ResizePackedFloat32(arr, 5)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        SimulationWorld w = state.World;
        dst[0] = w.BuildingRenderVersion;
        dst[1] = w.PipeRenderVersion;
        dst[2] = w.SurfaceRenderVersion;
        dst[3] = (float)w.Clock.Tick;
        dst[4] = (float)w.Clock.Speed;
    }

    private static void FillCitizenVitals(SimBridgeState state, uint entityRaw, GdPackedFloat32Array* arr)
    {
        EntityId id = new(entityRaw);
        if (entityRaw == 0 || !state.World.Entities.IsAlive(id) || !state.World.Citizens.Has(id))
        {
            GdApi.ResizePackedFloat32(arr, 0);
            return;
        }
        if (!GdApi.ResizePackedFloat32(arr, 7)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        ref readonly CitizenComponent c = ref state.World.Citizens.GetRef(id);
        float fatigue = 0f;
        int coldStage = 0;
        int phase = 0;
        if (state.World.CitizenRoutines.Has(id))
        {
            ref readonly CitizenRoutineComponent rt = ref state.World.CitizenRoutines.GetRef(id);
            fatigue = rt.ShiftFatigue;
            coldStage = (int)rt.ColdState;
            phase = (int)rt.Phase;
        }
        dst[0] = c.BodyTemp;
        dst[1] = c.Health;
        dst[2] = c.Hunger;
        dst[3] = c.Morale;
        dst[4] = fatigue;
        dst[5] = coldStage;
        dst[6] = phase;
    }

    private static void ClearCombatSelection(SimulationWorld world)
    {
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < units.Length; i++)
        {
            if (units[i].FactionId == 0) units[i].IsSelected = 0;
        }
    }

    private static void FillSelectableUnitsPacked(SimBridgeState state, bool civilMode, GdPackedByteArray* arr)
    {
        SimulationWorld world = state.World;
        int cap = world.CombatUnits.Count;
        if (cap <= 0)
        {
            GdApi.ResizePackedByte(arr, 0);
            return;
        }
        int needBytes = cap * 12;
        if (state.SelectableScratch.Length < needBytes)
        {
            int newCap = state.SelectableScratch.Length;
            while (newCap < needBytes) newCap *= 2;
            state.SelectableScratch = new byte[newCap];
        }
        byte[] tmp = state.SelectableScratch;
        int n = 0;
        float alpha = world.Clock.InterpolationAlpha;
        ReadOnlySpan<EntityId> ents = world.CombatUnits.Entities;
        Span<CombatUnitComponent> units = world.CombatUnits.Data;
        for (int i = 0; i < ents.Length; i++)
        {
            if (units[i].FactionId != 0 || units[i].CurrentHp <= 0f || world.Buildings.Has(ents[i])) continue;
            if (world.CitizenRoutines.Has(ents[i]) && world.CitizenRoutines.GetRef(ents[i]).Phase == RoutinePhase.Garrisoned) continue;
            bool matchClass = civilMode ? units[i].IsMilitarySelectable == 0 : units[i].IsMilitarySelectable != 0;
            if (!matchClass) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(ents[i]);
            float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
            float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
            int o = n * 12;
            BitConverter.TryWriteBytes(tmp.AsSpan(o, 4), ents[i].Raw);
            BitConverter.TryWriteBytes(tmp.AsSpan(o + 4, 4), px);
            BitConverter.TryWriteBytes(tmp.AsSpan(o + 8, 4), pz);
            n++;
        }
        int totalBytes = n * 12;
        if (!GdApi.ResizePackedByte(arr, totalBytes) || totalBytes == 0) return;
        byte* dst = GdApi.PackedByteArrayIndex(arr, 0);
        if (dst == null) return;
        fixed (byte* src = tmp)
        {
            Buffer.MemoryCopy(src, dst, totalBytes, totalBytes);
        }
    }

    private static long SelectUnitsPacked(SimulationWorld world, byte[] rawIds)
    {
        ClearCombatSelection(world);
        if (rawIds.Length < 4) return 0;
        int count = rawIds.Length / 4;
        long selected = 0;
        for (int i = 0; i < count; i++)
        {
            uint raw = BitConverter.ToUInt32(rawIds, i * 4);
            EntityId id = new(raw);
            if (!world.Entities.IsAlive(id) || !world.CombatUnits.Has(id)) continue;
            ref CombatUnitComponent cu = ref world.CombatUnits.GetRef(id);
            if (cu.FactionId == 0 && cu.CurrentHp > 0f)
            {
                if (cu.IsSelected == 0)
                {
                    cu.IsSelected = 1;
                    selected++;
                }
            }
        }
        return selected;
    }

    private static void FillArchetypeMultiMesh(SimBridgeState state, int visualKind, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int count = 0;
        float alpha = world.Clock.InterpolationAlpha;

        // 1. Sculpted Citizen Archetypes (10..13 non-militia, 14 = Militia!)
        if (visualKind is >= 10 and <= 14)
        {
            ReadOnlySpan<EntityId> cEntities = world.Citizens.Entities;
            Span<CitizenComponent> cits = world.Citizens.Data;
            float ampBlend = 1f - MathF.Exp(-14f * state.LastFrameDt);
            for (int i = 0; i < cEntities.Length; i++)
            {
                EntityId cid = cEntities[i];
                if (world.CitizenRoutines.Has(cid) && world.CitizenRoutines.GetRef(cid).Phase == RoutinePhase.Garrisoned) continue;
                bool isMil = cits[i].IsMilitia != 0;
                if (visualKind == 14)
                {
                    if (!isMil) continue;
                }
                else
                {
                    if (isMil || ((int)VisualKind.CitizenWorker + (int)cits[i].Class) != visualKind) continue;
                }
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(cid);
                float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
                float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
                float dx = tr.CurrX - tr.PrevX;
                float dz = tr.CurrY - tr.PrevY;
                float moveSq = (dx * dx) + (dz * dz);
                int cidx = cid.Index;
                state.EnsureVisualCacheCapacity(cidx);
                float targetYaw = state.EntityYawRaw[cidx] == cid.Raw ? state.EntityYawVal[cidx] : 0f;
                if (moveSq > 0.0001f)
                {
                    targetYaw = MathF.Atan2(dx, dz); // citizens face +Z; keep last heading when stopped!
                }
                float rotRad = SmoothAngleIndexed(state, state.EntityYawRaw, state.EntityYawVal, cid, targetYaw, 14f, state.LastFrameDt);
                float targetAmp = moveSq > 0.0001f ? Math.Clamp(MathF.Sqrt(moveSq) / 0.35f, 0.25f, 1.0f) : 0.0f;
                float prevAmp = state.EntityAmpRaw[cidx] == cid.Raw ? state.EntityAmpVal[cidx] : targetAmp;
                float moving = prevAmp + ((targetAmp - prevAmp) * ampBlend);
                state.EntityAmpRaw[cidx] = cid.Raw;
                state.EntityAmpVal[cidx] = moving;
                float stateCode = cits[i].BodyTemp < 33f ? 1.0f : (cits[i].Class == CitizenClass.Engineer ? 0.25f : 0.0f);
                float varSeed = (((uint)cid.Index * 2654435761u) & 255u) / 255f;
                EmitDetail(state, ref count, px, 0.0f, pz, 0.88f, 0.88f, 0.88f, rotRad, stateCode, 0f, varSeed, moving);
            }
            CopyScratchToPacked(state, count, arr);
            return;
        }

        // 2. Sculpted Vehicles (30=Snowplow, 39=HalfTrack, 40=NomadRaider, 41=RubbleTractor, 46..50=M5 armor/trains)
        if (visualKind is 30 or 39 or 40 or 41 or 46 or 47 or 48 or 49 or 50)
        {
            ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
            Span<VehicleComponent> vehs = world.Vehicles.Data;
            for (int i = 0; i < vEntities.Length; i++)
            {
                EntityId vid = vEntities[i];
                int kind = (int)VisualKind.VehicleSnowplow;
                if (world.IsM5Enabled && world.M5UnitKinds.Has(vid))
                {
                    kind = (int)world.M5UnitKinds.GetRef(vid).Kind;
                }
                else if (world.IsM3Enabled && world.CombatUnits.Has(vid))
                {
                    ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(vid);
                    kind = cu.FactionId != 0
                        ? (int)VisualKind.VehicleNomadRaider
                        : (cu.IsMilitarySelectable != 0 ? (int)VisualKind.VehicleHalfTrack : (int)VisualKind.VehicleRubbleTractor);
                }
                if (kind != visualKind) continue;

                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
                // True 2-way FoW 3D hiding across all non-sandbox M3+ modes: unspotted enemy vehicles vanish from 3D world!
                if (world.IsSandboxMode == 0 && world.IsM3Enabled && world.CombatUnits.Has(vid) && world.CombatUnits.GetRef(vid).FactionId != 0)
                {
                    if (!VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY)))
                    {
                        continue;
                    }
                }
                float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
                float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
                float targetRot = -tr.RotationStep45 * (MathF.PI / 4f);
                float rotRad = SmoothAngleIndexed(state, state.EntityYawRaw, state.EntityYawVal, vid, targetRot, 8f, state.LastFrameDt);
                bool gel = vehs[i].EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified;
                float stateCode = gel ? 0.75f : (vehs[i].Active == 0 ? 0.50f : (vehs[i].FuelType == FluidType.AdditiveDiesel ? 0.25f : 0.0f));
                float varSeed = (((uint)vid.Index * 2654435761u) & 255u) / 255f;
                float py = kind is (int)VisualKind.VehicleArmoredTrain or (int)VisualKind.VehicleConsortiumTrain ? 0.226f : 0.0f;
                byte vFac = world.CombatUnits.Has(vid) ? world.CombatUnits.GetRef(vid).FactionId : (byte)0;
                float vFacCode = vFac switch { 1 => 0.33f, 2 => 0.66f, 3 => 1.0f, _ => 0.0f };
                EmitDetail(state, ref count, px, py, pz, 1f, 1f, 1f, rotRad, stateCode, 0f, varSeed, vFacCode);
            }
            CopyScratchToPacked(state, count, arr);
            return;
        }

        // 3. Sculpted Buildings (O(1) empty-kind skip via cached histogram; custom.a encodes faction ID for roof markings!)
        if ((uint)visualKind < (uint)state.BldKindCounts.Length)
        {
            state.EnsureBldKindCounts(world);
            if (state.BldKindCounts[visualKind] == 0)
            {
                GdApi.ResizePackedFloat32(arr, 0);
                return;
            }
        }
        ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
        Span<BuildingComponent> buildings = world.Buildings.Data;
        for (int i = 0; i < bEntities.Length; i++)
        {
            if (buildings[i].DefId != (ushort)visualKind) continue;
            EntityId bid = bEntities[i];
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bid);
            float rotRad = -tr.RotationStep45 * (MathF.PI / 4f);
            float stateCode = GetBuildingStateCode(world, bid, in buildings[i]);
            float dmg = buildings[i].Band switch
            {
                IntegrityBand.Critical => 1.0f,
                IntegrityBand.Damaged => 0.5f,
                _ => 0.0f,
            };
            float varSeed = (((uint)bid.Index * 2654435761u) & 255u) / 255f;
            float factionCode = buildings[i].FactionId switch
            {
                1 => 0.33f, // Nomads
                2 => 0.66f, // Trench States
                3 => 1.0f,  // Rail Consortium
                _ => 0.0f,  // Player
            };
            EmitDetail(state, ref count, tr.CurrX + 0.5f, 0.0f, tr.CurrY + 0.5f, 1f, 1f, 1f, rotRad, stateCode, dmg, varSeed, factionCode);
        }
        CopyScratchToPacked(state, count, arr);
    }

    private static float AimAngleToNearestHostile(SimulationWorld world, float ox, float oz, byte myFaction, float fallbackRad)
    {
        float bestDistSq = 32f * 32f;
        bool found = false;
        float aim = fallbackRad;
        ReadOnlySpan<EntityId> uEntities = world.CombatUnits.Entities;
        Span<CombatUnitComponent> uData = world.CombatUnits.Data;
        for (int i = 0; i < uEntities.Length; i++)
        {
            if (uData[i].FactionId == myFaction || uData[i].CurrentHp <= 0f) continue;
            if (world.IsM5Enabled && !M5WarfareAndDiplomacySystem.AreFactionsHostile(world, myFaction, uData[i].FactionId)) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uEntities[i]);
            float dx = tr.CurrX - ox;
            float dz = tr.CurrY - oz;
            float dSq = (dx * dx) + (dz * dz);
            if (dSq < bestDistSq && dSq > 0.2f)
            {
                bestDistSq = dSq;
                aim = -MathF.Atan2(dz, dx);
                found = true;
            }
        }
        return found ? aim : fallbackRad;
    }

    private static bool IsPipeOrValveDef(ushort defId)
    {
        return defId == (ushort)VisualKind.BuildingPipe
            || defId == (ushort)VisualKind.BuildingHeatedPipe
            || defId == (ushort)VisualKind.BuildingValve;
    }

    private static void EmitOrthogonalPipeRun(SimBridgeState state, ref int count, int x0, int z0, int x1, int z1, float sc, bool trimStart = false, bool trimEnd = false)
    {
        if (x0 != x1)
        {
            int dir = x1 > x0 ? 1 : -1;
            int steps = Math.Abs(x1 - x0);
            if (steps <= 0) return;
            int sBegin = (trimStart && steps >= 4) ? (steps >= 6 ? 2 : 1) : 0;
            int sEnd = (trimEnd && (steps - sBegin) >= 4) ? ((steps - sBegin) >= 6 ? steps - 2 : steps - 1) : steps;
            for (int s = sBegin; s < sEnd; s++)
            {
                float cx = x0 + 0.5f + dir * (s + 0.5f);
                // saddle grounded at Y=0, pipe centerline at +0.232m -> 2.280m coaxial with risers/elbows
                EmitDetail(state, ref count, cx, 2.048f, z0 + 0.5f, 1.0f, 1.0f, 1.0f, 0f, sc, 0f, 0.5f, 0.0f);
            }
        }
        else if (z0 != z1)
        {
            int dir = z1 > z0 ? 1 : -1;
            int steps = Math.Abs(z1 - z0);
            if (steps <= 0) return;
            int sBegin = (trimStart && steps >= 4) ? (steps >= 6 ? 2 : 1) : 0;
            int sEnd = (trimEnd && (steps - sBegin) >= 4) ? ((steps - sBegin) >= 6 ? steps - 2 : steps - 1) : steps;
            for (int s = sBegin; s < sEnd; s++)
            {
                float cz = z0 + 0.5f + dir * (s + 0.5f);
                // saddle grounded at Y=0, pipe centerline at +0.232m -> 2.280m coaxial with risers/elbows
                EmitDetail(state, ref count, x0 + 0.5f, 2.048f, cz, 1.0f, 1.0f, 1.0f, MathF.PI * 0.5f, sc, 0f, 0.5f, 0.0f);
            }
        }
    }

    private static void FillArticulatedMultiMesh(SimBridgeState state, int partKind, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int count = 0;
        float alpha = world.Clock.InterpolationAlpha;

        switch (partKind)
        {
            case 1: // Rotating Radar Dish (on top of bld_radar az_base at y=3.218)
            {
                ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
                Span<BuildingComponent> buildings = world.Buildings.Data;
                for (int i = 0; i < bEntities.Length; i++)
                {
                    if (buildings[i].DefId != (ushort)VisualKind.BuildingRadar) continue;
                    EntityId bid = bEntities[i];
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bid);
                    bool active = (buildings[i].Flags & BuildingFlags.StarvedOfFuel) == 0 && (buildings[i].Flags & BuildingFlags.Understaffed) == 0;
                    float ang = active ? ((world.Clock.Tick + alpha) * 0.14f) : -tr.RotationStep45 * (MathF.PI / 4f);
                    EmitDetail(state, ref count, tr.CurrX + 0.5f, 3.218f, tr.CurrY + 0.5f, 1f, 1f, 1f, ang, active ? 0.25f : 0.50f, 0f, 0.5f, 0.0f);
                }
                break;
            }

            case 2: // Half-Track Turret (rotates & tracks even when vehicle is gelified — docs/07!)
            case 3: // Nomad Raider Turret
            {
                byte wantFaction = partKind == 2 ? (byte)0 : (byte)1;
                ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
                for (int i = 0; i < vEntities.Length; i++)
                {
                    EntityId vid = vEntities[i];
                    if (!world.CombatUnits.Has(vid)) continue;
                    if (world.M5UnitKinds.Has(vid) || world.ArmoredTrains.Has(vid) || world.Buildings.Has(vid)) continue;
                    ref readonly CombatUnitComponent cu = ref world.CombatUnits.GetRef(vid);
                    if (cu.FactionId != wantFaction) continue;
                    if (wantFaction == 0 && cu.IsMilitarySelectable == 0) continue;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
                // True 2-way FoW 3D hiding across all non-sandbox M3+ modes: unspotted enemy vehicles vanish from 3D world!
                if (world.IsSandboxMode == 0 && world.IsM3Enabled && world.CombatUnits.Has(vid) && world.CombatUnits.GetRef(vid).FactionId != 0)
                {
                    if (!VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY)))
                    {
                        continue;
                    }
                }
                    float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
                    float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
                    float baseRot = -tr.RotationStep45 * (MathF.PI / 4f);
                    float aimTarget = AimAngleToNearestHostile(world, px, pz, wantFaction, baseRot);
                    float aim = SmoothAngleIndexed(state, state.TurretYawRaw, state.TurretYawVal, vid, aimTarget, 7f, state.LastFrameDt);
                    float ty = partKind == 2 ? 0.88f : 0.90f;
                    float tsc = 0.78f;
                    float aftOffset = partKind == 2 ? -0.58f : -0.64f;
                    float ox = MathF.Cos(baseRot) * aftOffset;
                    float oz = -MathF.Sin(baseRot) * aftOffset;
                    bool gel = world.Vehicles.GetRef(vid).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified;
                    float tFacCode = wantFaction switch { 1 => 0.33f, 2 => 0.66f, 3 => 1.0f, _ => 0.0f };
                    EmitDetail(state, ref count, px + ox, ty, pz + oz, tsc, tsc, tsc, aim, gel ? 0.75f : (wantFaction == 0 ? 0.25f : 0.0f), 0f, 0.3f, tFacCode);
                }
                break;
            }

            case 4: // Orthogonal 90-degree Grounded Pipe Trestles (cached Prim MST, rebuilt ONLY on topology/render-rev change!)
            {
                ReadOnlySpan<EntityId> pEntities = world.PipeNodes.Entities;
                int n = pEntities.Length;
                if (n < 2) break;

                if (state.PipeBufTopoVer == world.BuildingTopologyVersion
                    && state.PipeBufRenderVer == world.PipeRenderVersion
                    && state.PipeBufNodeCount == n)
                {
                    long cachedFloats = (long)state.PipeBufCount * 16L;
                    if (cachedFloats < 0 || cachedFloats > 64L * 1024L * 1024L || !GdApi.ResizePackedFloat32(arr, cachedFloats) || cachedFloats == 0) return;
                    float* dstCached = GdApi.PackedFloat32ArrayIndex(arr, 0);
                    if (dstCached == null) return;
                    fixed (float* srcCached = state.PipeBufCache)
                    {
                        Buffer.MemoryCopy(srcCached, dstCached, cachedFloats * sizeof(float), cachedFloats * sizeof(float));
                    }
                    return;
                }

                if (state.PipeEdgeTopoVer != world.BuildingTopologyVersion || state.PipeEdgeNodeCount != n)
                {
                    state.PipeEdges.Clear();
                    if (state.PipeVisited.Length < n)
                    {
                        state.PipeVisited = new byte[n * 2];
                        state.PipeParent = new int[n * 2];
                        state.PipeBestDist = new int[n * 2];
                    }
                    for (int i = 0; i < n; i++)
                    {
                        state.PipeVisited[i] = 0;
                        state.PipeParent[i] = -1;
                        state.PipeBestDist[i] = int.MaxValue;
                    }

                    ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
                    for (int iter = 0; iter < n; iter++)
                    {
                        int u = -1;
                        int best = int.MaxValue;
                        for (int i = 0; i < n; i++)
                        {
                            if (state.PipeVisited[i] == 0 && state.PipeBestDist[i] < best)
                            {
                                best = state.PipeBestDist[i];
                                u = i;
                            }
                        }
                        if (u < 0)
                        {
                            for (int i = 0; i < n; i++)
                            {
                                if (state.PipeVisited[i] == 0) { u = i; break; }
                            }
                            if (u < 0) break;
                        }
                        state.PipeVisited[u] = 1;
                        ref readonly SimTransform2D tu = ref world.Transforms.GetRef(pEntities[u]);
                        int ux = (int)tu.CurrX, uy = (int)tu.CurrY;

                        int pIdx = state.PipeParent[u];
                        if (pIdx >= 0)
                        {
                            ref readonly SimTransform2D tp = ref world.Transforms.GetRef(pEntities[pIdx]);
                            int x0 = (int)tp.CurrX, z0 = (int)tp.CurrY;
                            int x1 = ux, z1 = uy;
                            bool xFirst = true;
                            if (x0 != x1 && z0 != z1)
                            {
                                int hitsA = 0, hitsB = 0;
                                float minA = float.MaxValue, minB = float.MaxValue;
                                for (int bi = 0; bi < bEntities.Length; bi++)
                                {
                                    EntityId bid = bEntities[bi];
                                    if (bid == pEntities[pIdx] || bid == pEntities[u]) continue;
                                    if (world.PipeNodes.Has(bid)) continue;
                                    ushort bDef = world.Buildings.GetRef(bid).DefId;
                                    if (bDef == (ushort)VisualKind.BuildingRailTrack || bDef == (ushort)VisualKind.BuildingRuined) continue;
                                    SpatialCollisionSystem.GetBuildingHalfExtents(bDef, out float hw, out float hd);
                                    if (hw <= 0f || hd <= 0f) continue;
                                    ref readonly SimTransform2D tb = ref world.Transforms.GetRef(bid);
                                    float bminX = tb.CurrX + 0.5f - hw - 0.35f, bmaxX = tb.CurrX + 0.5f + hw + 0.35f;
                                    float bminZ = tb.CurrY + 0.5f - hd - 0.35f, bmaxZ = tb.CurrY + 0.5f + hd + 0.35f;
                                    float px0 = x0 + 0.5f, pz0 = z0 + 0.5f, px1 = x1 + 0.5f, pz1 = z1 + 0.5f;
                                    // Option A: (x0,z0)->(x1,z0)->(x1,z1)
                                    bool hitA1 = pz0 >= bminZ && pz0 <= bmaxZ && MathF.Max(px0, px1) >= bminX && MathF.Min(px0, px1) <= bmaxX;
                                    bool hitA2 = px1 >= bminX && px1 <= bmaxX && MathF.Max(pz0, pz1) >= bminZ && MathF.Min(pz0, pz1) <= bmaxZ;
                                    if (hitA1 || hitA2) hitsA++;
                                    // Option B: (x0,z0)->(x0,z1)->(x1,z1)
                                    bool hitB1 = px0 >= bminX && px0 <= bmaxX && MathF.Max(pz0, pz1) >= bminZ && MathF.Min(pz0, pz1) <= bmaxZ;
                                    bool hitB2 = pz1 >= bminZ && pz1 <= bmaxZ && MathF.Max(px0, px1) >= bminX && MathF.Min(px0, px1) <= bmaxX;
                                    if (hitB1 || hitB2) hitsB++;
                                    float bx = tb.CurrX, bz = tb.CurrY;
                                    float da = ((x1 - bx) * (x1 - bx)) + ((z0 - bz) * (z0 - bz));
                                    float db = ((x0 - bx) * (x0 - bx)) + ((z1 - bz) * (z1 - bz));
                                    if (da < minA) minA = da;
                                    if (db < minB) minB = db;
                                }
                                xFirst = (hitsA != hitsB) ? (hitsA < hitsB) : (minA >= minB);
                            }

                            int ex = xFirst ? x1 : x0;
                            int ez = xFirst ? z0 : z1;
                            byte trimStart = (world.Buildings.Has(pEntities[pIdx]) && !IsPipeOrValveDef(world.Buildings.GetRef(pEntities[pIdx]).DefId)) ? (byte)1 : (byte)0;
                            byte trimEnd = (world.Buildings.Has(pEntities[u]) && !IsPipeOrValveDef(world.Buildings.GetRef(pEntities[u]).DefId)) ? (byte)1 : (byte)0;
                            state.PipeEdges.Add(new CachedPipeEdge
                            {
                                EntA = pEntities[pIdx], EntB = pEntities[u],
                                X0 = x0, Z0 = z0, Ex = ex, Ez = ez, X1 = x1, Z1 = z1,
                                TrimStart = trimStart, TrimEnd = trimEnd,
                            });
                        }

                        for (int v = 0; v < n; v++)
                        {
                            if (state.PipeVisited[v] != 0) continue;
                            ref readonly SimTransform2D tv = ref world.Transforms.GetRef(pEntities[v]);
                            int distM = Math.Abs(ux - (int)tv.CurrX) + Math.Abs(uy - (int)tv.CurrY);
                            if (distM > 0 && distM <= 8 && distM < state.PipeBestDist[v])
                            {
                                state.PipeBestDist[v] = distM;
                                state.PipeParent[v] = u;
                            }
                        }
                    }

                    state.PipeEdgeTopoVer = world.BuildingTopologyVersion;
                    state.PipeEdgeNodeCount = n;
                }

                for (int ei = 0; ei < state.PipeEdges.Count; ei++)
                {
                    CachedPipeEdge edge = state.PipeEdges[ei];
                    if (!world.PipeNodes.Has(edge.EntA) || !world.PipeNodes.Has(edge.EntB)) continue;
                    ref readonly PipeNodeComponent pnA = ref world.PipeNodes.GetRef(edge.EntA);
                    ref readonly PipeNodeComponent pnB = ref world.PipeNodes.GetRef(edge.EntB);
                    bool closedA = world.Valves.Has(edge.EntA) && world.Valves.GetRef(edge.EntA).IsOpen == 0;
                    bool closedB = world.Valves.Has(edge.EntB) && world.Valves.GetRef(edge.EntB).IsOpen == 0;
                    float sc = (closedA || closedB) ? 1.0f
                        : (pnA.IsGelified != 0 || pnB.IsGelified != 0) ? 0.75f
                        : (pnA.CurrentFluid == FluidType.AdditiveDiesel || pnB.CurrentFluid == FluidType.AdditiveDiesel) ? 0.25f : 0.0f;
                    bool seg1 = (edge.X0 != edge.Ex || edge.Z0 != edge.Ez);
                    bool seg2 = (edge.Ex != edge.X1 || edge.Ez != edge.Z1);
                    if (seg1 && seg2)
                    {
                        EmitOrthogonalPipeRun(state, ref count, edge.X0, edge.Z0, edge.Ex, edge.Ez, sc, trimStart: edge.TrimStart != 0, trimEnd: false);
                        EmitOrthogonalPipeRun(state, ref count, edge.Ex, edge.Ez, edge.X1, edge.Z1, sc, trimStart: false, trimEnd: edge.TrimEnd != 0);
                    }
                    else if (seg1)
                    {
                        EmitOrthogonalPipeRun(state, ref count, edge.X0, edge.Z0, edge.Ex, edge.Ez, sc, trimStart: edge.TrimStart != 0, trimEnd: edge.TrimEnd != 0);
                    }
                    else
                    {
                        EmitOrthogonalPipeRun(state, ref count, edge.Ex, edge.Ez, edge.X1, edge.Z1, sc, trimStart: edge.TrimStart != 0, trimEnd: edge.TrimEnd != 0);
                    }
                }

                long totalFloats = (long)count * 16L;
                if (totalFloats < 0 || totalFloats > 64L * 1024L * 1024L) break;
                if (state.PipeBufCache.Length < totalFloats)
                {
                    state.PipeBufCache = new float[Math.Max((int)totalFloats, 1024)];
                }
                if (totalFloats > 0)
                {
                    Array.Copy(state.DetailScratch, state.PipeBufCache, (int)totalFloats);
                }
                state.PipeBufCount = count;
                state.PipeBufTopoVer = world.BuildingTopologyVersion;
                state.PipeBufRenderVer = world.PipeRenderVersion;
                state.PipeBufNodeCount = n;
                break;
            }

            case 5: // Subtle ground-hugging surveyor stakes & thin perimeter markers (NO giant white debug boxes!)
            {
                ReadOnlySpan<EntityId> rEntities = world.Rubbles.Entities;
                for (int i = 0; i < rEntities.Length; i++)
                {
                    EntityId rid = rEntities[i];
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(rid);
                    float ox = tr.CurrX + 0.5f, oz = tr.CurrY + 0.5f;
                    RuinDestiny rd = world.Rubbles.GetRef(rid).Destiny;
                    float br = rd == RuinDestiny.Cannibalize ? 0.82f : rd == RuinDestiny.FortifyBunker ? 0.36f : 0.18f;
                    float bg = rd == RuinDestiny.Cannibalize ? 0.52f : rd == RuinDestiny.FortifyBunker ? 0.62f : 0.58f;
                    float bb = rd == RuinDestiny.Cannibalize ? 0.18f : rd == RuinDestiny.FortifyBunker ? 0.30f : 0.68f;
                    // Low 0.52m corner surveyor stakes + thin ground ribbons
                    EmitDetail(state, ref count, ox - 1.65f, 0.26f, oz - 1.40f, 0.07f, 0.52f, 0.07f, 0f, br, bg, bb, 0.62f);
                    EmitDetail(state, ref count, ox + 1.65f, 0.26f, oz - 1.40f, 0.07f, 0.52f, 0.07f, 0f, br, bg, bb, 0.62f);
                    EmitDetail(state, ref count, ox - 1.65f, 0.26f, oz + 1.40f, 0.07f, 0.52f, 0.07f, 0f, br, bg, bb, 0.62f);
                    EmitDetail(state, ref count, ox + 1.65f, 0.26f, oz + 1.40f, 0.07f, 0.52f, 0.07f, 0f, br, bg, bb, 0.62f);
                    EmitDetail(state, ref count, ox, 0.08f, oz - 1.40f, 3.34f, 0.05f, 0.05f, 0f, br, bg, bb, 0.45f);
                    EmitDetail(state, ref count, ox, 0.08f, oz + 1.40f, 3.34f, 0.05f, 0.05f, 0f, br, bg, bb, 0.45f);
                    EmitDetail(state, ref count, ox - 1.65f, 0.08f, oz, 0.05f, 0.05f, 2.84f, 0f, br, bg, bb, 0.45f);
                    EmitDetail(state, ref count, ox + 1.65f, 0.08f, oz, 0.05f, 0.05f, 2.84f, 0f, br, bg, bb, 0.45f);
                }
                break;
            }

            case 6: // Hollow RTS Selection Brackets (use_colors=true)
            {
                ReadOnlySpan<EntityId> cuEntities = world.CombatUnits.Entities;
                Span<CombatUnitComponent> cuData = world.CombatUnits.Data;
                for (int i = 0; i < cuEntities.Length; i++)
                {
                    if (cuData[i].FactionId != 0 || cuData[i].IsSelected == 0) continue;
                    EntityId uid = cuEntities[i];
                    if (world.CitizenRoutines.Has(uid) && world.CitizenRoutines.GetRef(uid).Phase == RoutinePhase.Garrisoned) continue;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uid);
                    float ux = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha) + (world.Buildings.Has(uid) ? 0.5f : 0f);
                    float uz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha) + (world.Buildings.Has(uid) ? 0.5f : 0f);
                    float sr = cuData[i].IsMilitarySelectable != 0 ? 0.247f : 0.949f;
                    float sg = cuData[i].IsMilitarySelectable != 0 ? 0.820f : 0.624f;
                    float sb = cuData[i].IsMilitarySelectable != 0 ? 0.910f : 0.239f;
                    float half = world.Buildings.Has(uid) ? 2.05f : world.Vehicles.Has(uid) ? 1.75f : 0.44f;
                    float thick = world.Buildings.Has(uid) ? 0.14f : world.Vehicles.Has(uid) ? 0.11f : 0.06f;
                    float span = half * 2f;
                    EmitDetail(state, ref count, ux, 0.14f, uz - half, span, 0.08f, thick, 0f, sr, sg, sb, 0.80f);
                    EmitDetail(state, ref count, ux, 0.14f, uz + half, span, 0.08f, thick, 0f, sr, sg, sb, 0.80f);
                    EmitDetail(state, ref count, ux - half, 0.14f, uz, thick, 0.08f, span, 0f, sr, sg, sb, 0.80f);
                    EmitDetail(state, ref count, ux + half, 0.14f, uz, thick, 0.08f, span, 0f, sr, sg, sb, 0.80f);
                }
                break;
            }

            case 7: // Volumetric Chemical Fire Billboards (vfx_fire.gdshader)
            {
                ReadOnlySpan<EntityId> fireEntities = world.ChemicalFires.Entities;
                Span<ChemicalFireComponent> fires = world.ChemicalFires.Data;
                for (int i = 0; i < fireEntities.Length; i++)
                {
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fireEntities[i]);
                    float s = Math.Clamp(fires[i].RadiusTiles * 0.85f, 1.35f, 3.0f);
                    float seed = ((i * 73) & 255) / 255f;
                    EmitDetail(state, ref count, tr.CurrX + 0.5f, s * 0.72f, tr.CurrY + 0.5f, s * 1.15f, s * 1.45f, s, 0f, 0f, 0.2f, seed, 1.15f);
                    EmitDetail(state, ref count, tr.CurrX + 0.95f, s * 0.45f, tr.CurrY + 0.35f, s * 0.72f, s * 0.95f, s, 0f, 0f, 0.5f, (seed + 0.37f) % 1.0f, 0.95f);
                }
                break;
            }

            case 8: // Dense Jet-Black Coal Smoke, Blazing Chimney-Mouth Ember Glow & Delicate White-Blue Steam Wisps!
            {
                float t = (world.Clock.Tick + alpha) * 0.09f;
                ReadOnlySpan<EntityId> fireEntities = world.ChemicalFires.Entities;
                for (int i = 0; i < fireEntities.Length; i++)
                {
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fireEntities[i]);
                    for (int k = 0; k < 7; k++)
                    {
                        float p = (t * 0.42f + k * (1f / 7f) + i * 0.13f) % 1.0f;
                        float s = 0.90f + p * 2.25f;
                        float fade = MathF.Min(1f, p / 0.07f) * MathF.Min(1f, (1f - p) / 0.28f);
                        float seed = ((i * 31 + k * 67) & 255) / 255f;
                        EmitDetail(state, ref count, tr.CurrX + 0.5f + p * 5.2f, 1.55f + p * 6.8f, tr.CurrY + 0.5f - p * 1.8f, s, s, s, 0f, p < 0.22f ? 0.9f : 0f, 0.95f, seed, fade);
                    }
                }
                ReadOnlySpan<EntityId> bEntities = world.Buildings.Entities;
                Span<BuildingComponent> buildings = world.Buildings.Data;
                for (int i = 0; i < bEntities.Length; i++)
                {
                    ushort defId = buildings[i].DefId;
                    bool starved = (buildings[i].Flags & BuildingFlags.StarvedOfFuel) != 0;
                    bool boiler = defId == (ushort)VisualKind.BuildingBoiler && !starved;
                    bool refinery = defId == (ushort)VisualKind.BuildingRefinery && !starved;
                    bool foundry = defId == (ushort)VisualKind.BuildingSteelFoundry && !starved;
                    bool dual = defId == (ushort)VisualKind.BuildingDualFactory && !starved;
                    bool ammo = defId == (ushort)VisualKind.BuildingAmmoFactory && !starved;
                    bool addRef = defId == (ushort)VisualKind.BuildingAdditiveRefinery && !starved;
                    bool core = defId == (ushort)VisualKind.BuildingExpeditionCore && !starved;
                    bool canteen = defId == (ushort)VisualKind.BuildingCanteen && !starved;
                    bool greenhouse = defId == (ushort)VisualKind.BuildingGreenhouse && !starved;
                    bool crit = defId != (ushort)VisualKind.BuildingRuined && buildings[i].Band == IntegrityBand.Critical;
                    if (!boiler && !refinery && !foundry && !dual && !ammo && !addRef && !core && !canteen && !greenhouse && !crit) continue;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bEntities[i]);
                    float rotRad = -tr.RotationStep45 * (MathF.PI / 4f);
                    float cRot = MathF.Cos(rotRad);
                    float sRot = MathF.Sin(rotRad);

                    if (boiler || refinery || foundry || dual || ammo || addRef || core || crit)
                    {
                        float baseY = boiler ? 3.05f : refinery ? 4.60f : foundry ? 2.68f : dual ? 2.75f : ammo ? 3.05f : addRef ? 4.05f : core ? 2.90f : 2.35f;
                        int puffs = (boiler || refinery) ? 12 : 8;
                        bool hasEmber = boiler || foundry || dual || refinery;
                        int stacks = boiler ? 2 : 1;
                        for (int st = 0; st < stacks; st++)
                        {
                            float lx = boiler ? (st == 0 ? -0.45f : 0.45f) : 0f;
                            float lz = boiler ? -1.62f : -0.15f;
                            float sx0 = tr.CurrX + 0.5f + (lx * cRot + lz * sRot);
                            float sz0 = tr.CurrY + 0.5f + (-lx * sRot + lz * cRot);
                            for (int k = 0; k < puffs; k++)
                            {
                                float p = (t * 0.28f + k * (1f / puffs) + i * 0.17f + st * 0.09f) % 1.0f;
                                float s = 0.28f + p * 1.15f;
                                float fade = MathF.Min(1f, p / 0.06f) * MathF.Min(1f, (1f - p) / 0.30f) * (crit ? 0.96f : 0.94f);
                                float seed = ((i * 19 + k * 89 + st * 47) & 255) / 255f;
                                float ember = (hasEmber && p < 0.12f) ? 1.0f : 0.0f;
                                float darkTint = crit ? 0.97f : (boiler || foundry || dual) ? 0.94f : 0.84f;
                                EmitDetail(state, ref count, sx0 + p * 6.4f, baseY + p * 3.8f, sz0 - p * 2.1f, s, s, s, 0f, ember, darkTint, seed, fade);
                            }
                        }
                    }

                    // Delicate white-blue exhaust steam wisps on Boiler manifolds, Canteens, Greenhouses, and Refineries!
                    if (boiler || canteen || greenhouse || refinery)
                    {
                        float lx = boiler ? 0.95f : (refinery ? -0.82f : 0.22f);
                        float lz = boiler ? 0.20f : 0.0f;
                        float baseY = boiler ? 2.05f : canteen ? 2.15f : greenhouse ? 2.25f : 2.85f;
                        float sx0 = tr.CurrX + 0.5f + (lx * cRot + lz * sRot);
                        float sz0 = tr.CurrY + 0.5f + (-lx * sRot + lz * cRot);
                        for (int k = 0; k < 3; k++)
                        {
                            float p = (t * 0.36f + k * (1f / 3f) + i * 0.29f) % 1.0f;
                            float s = 0.28f + p * 0.65f;
                            float fade = MathF.Min(1f, p / 0.12f) * MathF.Min(1f, (1f - p) / 0.35f) * 0.45f;
                            float seed = ((i * 53 + k * 37) & 255) / 255f;
                            EmitDetail(state, ref count, sx0 + p * 2.1f, baseY + p * 2.2f, sz0 - p * 0.8f, s, s, s, 0f, 0f, 0.18f, seed, fade);
                        }
                    }
                }
                ReadOnlySpan<EntityId> trEntities = world.ArmoredTrains.Entities;
                for (int i = 0; i < trEntities.Length; i++)
                {
                    EntityId tid = trEntities[i];
                    if (!world.Transforms.Has(tid) || !world.Vehicles.Has(tid)) continue;
                    if (world.Vehicles.GetRef(tid).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified) continue;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(tid);
                    float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
                    float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
                    float rot = -tr.RotationStep45 * (MathF.PI / 4f);
                    float aftX = -MathF.Cos(rot), aftZ = MathF.Sin(rot);
                    bool isCons = world.M5UnitKinds.Has(tid) && world.M5UnitKinds.GetRef(tid).Kind == VisualKind.VehicleConsortiumTrain;
                    float baseY = isCons ? 2.58f : 2.16f;
                    for (int k = 0; k < 6; k++)
                    {
                        float p = (t * 0.44f + k * (1f / 6f) + i * 0.23f) % 1.0f;
                        float s = 0.42f + p * 1.25f;
                        float fade = MathF.Min(1f, p / 0.08f) * MathF.Min(1f, (1f - p) / 0.30f) * 0.88f;
                        float seed = ((i * 41 + k * 53) & 255) / 255f;
                        EmitDetail(state, ref count, px + aftX * (1.1f + p * 3.4f) + p * 2.2f, baseY + p * 4.2f, pz + aftZ * (1.1f + p * 3.4f) - p * 1.0f, s, s, s, 0f, p < 0.22f ? 0.75f : 0f, 0.88f, seed, fade);
                    }
                }
                // Snowplow snow-spray plumes, active diesel exhaust wisps, and Cold Crank sputtering cough puffs.
                ReadOnlySpan<EntityId> vehEntities = world.Vehicles.Entities;
                Span<VehicleComponent> vehData = world.Vehicles.Data;
                for (int i = 0; i < vehEntities.Length; i++)
                {
                    EntityId vid = vehEntities[i];
                    if (world.ArmoredTrains.Has(vid) || !world.Transforms.Has(vid)) continue;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
                // True 2-way FoW 3D hiding across all non-sandbox M3+ modes: unspotted enemy vehicles vanish from 3D world!
                if (world.IsSandboxMode == 0 && world.IsM3Enabled && world.CombatUnits.Has(vid) && world.CombatUnits.GetRef(vid).FactionId != 0)
                {
                    if (!VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY)))
                    {
                        continue;
                    }
                }
                    float dx = tr.CurrX - tr.PrevX;
                    float dy = tr.CurrY - tr.PrevY;
                    bool moving = (dx * dx + dy * dy) > 0.0001f;
                    float px = tr.PrevX + (dx * alpha);
                    float pz = tr.PrevY + (dy * alpha);
                    float rot = -tr.RotationStep45 * (MathF.PI / 4f);
                    float fwdX = MathF.Cos(rot), fwdZ = -MathF.Sin(rot);
                    float rightX = -fwdZ, rightZ = fwdX;
                    ColdCrankState eng = vehData[i].EngineState;
                    bool isPlow = !world.M5UnitKinds.Has(vid) && !world.CombatUnits.Has(vid);

                    if (eng is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified)
                    {
                        for (int k = 0; k < 2; k++)
                        {
                            float p = (t * 0.52f + k * 0.5f + i * 0.31f) % 1.0f;
                            float pulse = (p < 0.32f || (p > 0.55f && p < 0.78f)) ? 1f : 0.25f;
                            float s = 0.24f + p * 0.55f;
                            float fade = MathF.Min(1f, p / 0.12f) * MathF.Min(1f, (1f - p) / 0.32f) * 0.68f * pulse;
                            float seed = ((i * 59 + k * 97) & 255) / 255f;
                            EmitDetail(state, ref count, px - fwdX * 0.65f + p * 0.9f, 1.05f + p * 1.45f, pz - fwdZ * 0.65f - p * 0.3f, s, s, s, 0f, 0f, 0.74f, seed, fade);
                        }
                    }
                    else
                    {
                        if (vehData[i].Active != 0 || moving)
                        {
                            float p = (t * 0.60f + i * 0.19f) % 1.0f;
                            float s = 0.20f + p * 0.42f;
                            float fade = MathF.Min(1f, p / 0.15f) * MathF.Min(1f, (1f - p) / 0.35f) * 0.34f;
                            float seed = ((i * 29 + 11) & 255) / 255f;
                            EmitDetail(state, ref count, px - fwdX * 0.78f + p * 1.1f, 1.15f + p * 1.35f, pz - fwdZ * 0.78f - p * 0.4f, s, s, s, 0f, 0f, 0.56f, seed, fade);
                        }
                        if (isPlow && moving)
                        {
                            for (int side = -1; side <= 1; side += 2)
                            {
                                float p = (t * 1.05f + (side > 0 ? 0.5f : 0f) + i * 0.17f) % 1.0f;
                                float s = 0.36f + p * 0.68f;
                                float fade = MathF.Min(1f, p / 0.10f) * MathF.Min(1f, (1f - p) / 0.35f) * 0.55f;
                                float seed = ((i * 61 + (side + 2) * 19) & 255) / 255f;
                                float sx = px + fwdX * 1.15f + rightX * side * (0.72f + p * 0.95f);
                                float sz = pz + fwdZ * 1.15f + rightZ * side * (0.72f + p * 0.95f);
                                EmitDetail(state, ref count, sx, 0.32f + p * 0.92f, sz, s, s * 0.85f, s, 0f, 0f, 0.08f, seed, fade);
                            }
                        }
                    }
                }
                break;
            }

            case 9: // Articulated Tank Turrets (part_tank_turret.glb on MediumTank & TrenchTank)
            {
                if (!world.IsM5Enabled) break;
                ReadOnlySpan<EntityId> mkEntities = world.M5UnitKinds.Entities;
                Span<M5UnitKindComponent> mkData = world.M5UnitKinds.Data;
                for (int i = 0; i < mkEntities.Length; i++)
                {
                    if (mkData[i].Kind is not (VisualKind.VehicleMediumTank or VisualKind.VehicleTrenchTank)) continue;
                    EntityId vid = mkEntities[i];
                    if (!world.Transforms.Has(vid) || !world.Vehicles.Has(vid)) continue;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
                // True 2-way FoW 3D hiding across all non-sandbox M3+ modes: unspotted enemy vehicles vanish from 3D world!
                if (world.IsSandboxMode == 0 && world.IsM3Enabled && world.CombatUnits.Has(vid) && world.CombatUnits.GetRef(vid).FactionId != 0)
                {
                    if (!VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY)))
                    {
                        continue;
                    }
                }
                    float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
                    float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
                    float baseRot = -tr.RotationStep45 * (MathF.PI / 4f);
                    byte fId = (byte)mkData[i].Faction;
                    float aimTarget = AimAngleToNearestHostile(world, px, pz, fId, baseRot);
                    float aim = SmoothAngleIndexed(state, state.TurretYawRaw, state.TurretYawVal, vid, aimTarget, 6f, state.LastFrameDt);
                    bool gel = world.Vehicles.GetRef(vid).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified;
                    float ty = mkData[i].Kind == VisualKind.VehicleMediumTank ? 0.87f : 0.84f;
                    float mFacCode = fId switch { 1 => 0.33f, 2 => 0.66f, 3 => 1.0f, _ => 0.0f };
                    EmitDetail(state, ref count, px, ty, pz, 0.82f, 0.82f, 0.82f, aim, gel ? 0.75f : (fId == 0 ? 0.25f : 1.0f), 0f, 0.4f, mFacCode);
                }
                break;
            }

            case 10: // Ground Headlight Light Pools cast onto snow ahead of active vehicles!
            {
                ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
                Span<VehicleComponent> vehs = world.Vehicles.Data;
                for (int i = 0; i < vEntities.Length; i++)
                {
                    EntityId vid = vEntities[i];
                    if (vehs[i].EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified) continue;
                    ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
                // True 2-way FoW 3D hiding across all non-sandbox M3+ modes: unspotted enemy vehicles vanish from 3D world!
                if (world.IsSandboxMode == 0 && world.IsM3Enabled && world.CombatUnits.Has(vid) && world.CombatUnits.GetRef(vid).FactionId != 0)
                {
                    if (!VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY)))
                    {
                        continue;
                    }
                }
                    float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
                    float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
                    int vidx = vid.Index;
                    float rot = (vidx < state.EntityYawRaw.Length && state.EntityYawRaw[vidx] == vid.Raw) ? state.EntityYawVal[vidx] : -tr.RotationStep45 * (MathF.PI / 4f);
                    float fx = MathF.Cos(rot);
                    float fz = -MathF.Sin(rot);
                    bool isRaider = world.CombatUnits.Has(vid) && world.CombatUnits.GetRef(vid).FactionId == 1;
                    bool isTrain = world.ArmoredTrains.Has(vid);
                    float len = isTrain ? 9.0f : 6.4f;
                    float wid = isTrain ? 4.2f : 3.3f;
                    float off = isTrain ? 5.6f : 3.8f;
                    float poolY = isTrain ? 0.36f : 0.15f;
                    EmitDetail(state, ref count, px + fx * off, poolY, pz + fz * off, len, 1f, wid, rot, isRaider ? 1.0f : 0.0f, 0f, 0f, vehs[i].Active != 0 ? 1.0f : 0.62f);
                }
                break;
            }
        }

        CopyScratchToPacked(state, count, arr);
    }

    private static void FillAndDrainCombatVfx(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        ReadOnlySpan<CombatVfxEvent> evs = state.World.CombatVfx.AsSpan();
        int n = evs.Length;
        if (!GdApi.ResizePackedFloat32(arr, n * 6L)) return;
        if (n > 0)
        {
            float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
            if (dst == null) return;
            for (int i = 0; i < n; i++)
            {
                int o = i * 6;
                dst[o] = (float)evs[i].Kind;
                dst[o + 1] = evs[i].X0;
                dst[o + 2] = evs[i].Y0;
                dst[o + 3] = evs[i].X1;
                dst[o + 4] = evs[i].Y1;
                dst[o + 5] = evs[i].Scale;
            }
            state.World.CombatVfx.Clear();
        }
    }

    private static void FillMatchStatus(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld w = state.World;
        if (!GdApi.ResizePackedFloat32(arr, 5)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        int maxZone = 0;
        IReadOnlyList<WorldChunk> chunks = w.Chunks.OrderedChunks;
        for (int i = 0; i < chunks.Count; i++)
        {
            if ((int)chunks[i].Zone > maxZone) maxZone = (int)chunks[i].Zone;
        }
        dst[0] = w.MatchOutcome;
        dst[1] = w.StreamedFrontierChunks;
        dst[2] = maxZone;
        dst[3] = w.Citizens.Count;
        dst[4] = InfiniteFrontierSystem.ComputeVictoryProgressPct(w);
    }

    private static void FillM5StatusSnapshot(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        if (!GdApi.ResizePackedFloat32(arr, 15)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        SimulationWorld w = state.World;
        dst[0] = w.M5Milestones.ArmoredTrainOperational;
        dst[1] = w.M5Milestones.RailSabotageHaltedTrain;
        dst[2] = w.M5Milestones.ArtilleryRadarSalvoFired;
        dst[3] = w.M5Milestones.TotalDiplomaticDeals;
        dst[4] = w.M5Milestones.RivalOutpostCapturedIntact;
        dst[5] = w.M5Milestones.RivalVsRivalSkirmishObserved;
        dst[6] = w.M5Milestones.TotalRefugeesAbsorbed;
        dst[7] = w.M5Milestones.TotalTrainsHalted;
        dst[8] = w.DiplomaticConvoys.Count;
        dst[9] = (float)w.FactionDiplomacy[2].Status;
        dst[10] = (float)w.FactionDiplomacy[3].Status;
        dst[11] = (float)w.FactionDiplomacy[1].Status;
        dst[12] = w.FactionDiplomacy[1].CooldownSeconds;
        dst[13] = w.FactionDiplomacy[2].CooldownSeconds;
        dst[14] = w.FactionDiplomacy[3].CooldownSeconds;
    }

    private static void SyncPlatformAchievements(SimBridgeState state)
    {
        SimulationWorld w = state.World;
        if (w.Milestones.SurvivedFirstBlizzard != 0) state.Platform.UnlockAchievement("ACH_FIRST_BLIZZARD");
        if (w.Milestones.RepelledFirstNomadRaid != 0) state.Platform.UnlockAchievement("ACH_RAID_REPELLED");
        if (w.Milestones.RebuiltFromBlueprint != 0) state.Platform.UnlockAchievement("ACH_BLUEPRINT_REBUILT");
        if (w.M5Milestones.RailSabotageHaltedTrain != 0) state.Platform.UnlockAchievement("ACH_RAIL_SABOTAGE");
        if (w.M5Milestones.DiplomacyDealDelivered != 0) state.Platform.UnlockAchievement("ACH_DIPLOMACY_CONVOY");
        if (w.M5Milestones.RivalOutpostCapturedIntact != 0) state.Platform.UnlockAchievement("ACH_OUTPOST_INTERDICTED");
    }

    private static void InitExpeditionFirstWhiteout(SimBridgeState state, ulong seed, int difficulty)
    {
        DifficultyMode diff = difficulty switch { 1 => DifficultyMode.Harsh, 2 => DifficultyMode.Ironman, _ => DifficultyMode.Standard };
        SimulationWorld nextW = new(seed, enableM1: true, enableM2: true, enableM3: true, enableM5: true, enableM8: true);
        nextW.PopulateMinuteZeroExpeditionScenario(diff);
        nextW.Clock.Speed = SimSpeed.Normal1x;
        state.World = nextW;
        state.ClearClientVisualCaches();
        state.Faulted = false;
        SyncPlatformAchievements(state);
    }

    private static void FillOnboardingStatus(SimulationWorld world, GdPackedFloat32Array* arr)
    {
        if (!GdApi.ResizePackedFloat32(arr, 7)) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        dst[0] = world.OnboardingStep;
        dst[1] = (float)world.GameMode;
        dst[2] = (float)world.Difficulty;
        dst[3] = world.RadioUltimatumActive;
        dst[4] = world.RadioUltimatumFaction;
        dst[5] = world.RadioUltimatumSecondsLeft;
        dst[6] = world.TotalCitizensDied;
    }

    private static void ToggleVehicleIdleWarm(SimBridgeState state, uint raw)
    {
        EntityId id = new(raw);
        if (!state.World.Vehicles.Has(id)) return;
        bool next = state.World.Vehicles.GetRef(id).IdleWarmToggle == 0;
        state.World.EnqueueCommand(SimCommand.ToggleVehicleIdleWarm((int)raw, next));
        StepZeroIfHealthy(state);
    }

    private static void CycleDistrictLogisticsPriority(SimBridgeState state, int districtId)
    {
        if (districtId < 0 || districtId >= state.World.DistrictPolicies.Length) return;
        byte next = (byte)(((int)state.World.DistrictPolicies[districtId].DefaultLogisticsPriority + 1) % 3);
        state.World.EnqueueCommand(SimCommand.SetDistrictLogisticsPriority(districtId, next));
        StepZeroIfHealthy(state);
    }

    private static void ToggleDistrictEvacuate(SimBridgeState state, int districtId)
    {
        if (districtId < 0 || districtId >= state.World.DistrictPolicies.Length) return;
        bool next = state.World.DistrictPolicies[districtId].SecurityState != DistrictSecurityState.Evacuate;
        state.World.EnqueueCommand(SimCommand.SetDistrictEvacuate(districtId, next));
        StepZeroIfHealthy(state);
    }

    private static string BuildDistrictSummary(SimulationWorld world, int districtId)
    {
        if (districtId < 0 || districtId >= world.DistrictPolicies.Length) return "";
        ref readonly DistrictPolicy pol = ref world.DistrictPolicies[districtId];
        int bCount = 0;
        Span<BuildingComponent> bData = world.Buildings.Data;
        for (int i = 0; i < bData.Length; i++)
        {
            if (bData[i].FactionId == 0 && bData[i].DistrictId == districtId) bCount++;
        }
        string prioStr = LocalizationTable.Get(pol.DefaultLogisticsPriority switch
        {
            LogisticsPriority.Critical => "SIM_PRIO_CRITICAL",
            LogisticsPriority.Low => "SIM_PRIO_LOW",
            _ => "SIM_PRIO_NORMAL",
        });
        string ruinStr = LocalizationTable.Get(pol.RuinPolicy switch
        {
            RuinPolicy.AutoRebuild => "SIM_RUIN_RECONSTRUCT",
            RuinPolicy.AutoFortify => "SIM_RUIN_FORTIFY",
            _ => "SIM_BLIZZ_MANUAL",
        });
        string blizzStr = LocalizationTable.Get(pol.BlizzardProtocol == BlizzardProtocol.AutoInjectAdditive ? "SIM_BLIZZ_AUTO" : "SIM_BLIZZ_MANUAL");
        string secStr = LocalizationTable.Get(pol.SecurityState switch
        {
            DistrictSecurityState.LocalAlarm => "SIM_SEC_ALARM",
            DistrictSecurityState.Evacuate => "SIM_SEC_EVAC",
            _ => "SIM_SEC_NORMAL",
        });
        return $"D{districtId} ({bCount} {LocalizationTable.Get("SIM_DIST_BLD")}) | {LocalizationTable.Get("SIM_DIST_PRIO")}: {prioStr} | {LocalizationTable.Get("SIM_DIST_RUIN")}: {ruinStr} | {LocalizationTable.Get("SIM_DIST_BLIZZ")}: {blizzStr} | {LocalizationTable.Get("SIM_DIST_SEC")}: {secStr}";
    }

    private static void FillRadarContactsPacked(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        // Stride 4: [x, z, kind_code (0=friendly bld, 1=hostile, 2=fire, 3=player train), spotted_optically]
        SimulationWorld world = state.World;
        const int maxContacts = 256;
        const int maxDeposits = 32;
        const int maxEntityContacts = maxContacts - maxDeposits;
        float[] tmp = state.RadarScratch;
        int n = 0;
        ReadOnlySpan<EntityId> bEnts = world.Buildings.Entities;
        Span<BuildingComponent> bData = world.Buildings.Data;
        for (int i = 0; i < bEnts.Length && n < maxEntityContacts; i++)
        {
            ref readonly BuildingComponent b = ref bData[i];
            if (b.DefId == (ushort)VisualKind.BuildingRuined) continue;
            if (b.DefId is not ((ushort)VisualKind.BuildingBoiler or (ushort)VisualKind.BuildingHousing or (ushort)VisualKind.BuildingRefinery or (ushort)VisualKind.BuildingGreenhouse or (ushort)VisualKind.BuildingHospital or (ushort)VisualKind.BuildingExpeditionCore or (ushort)VisualKind.BuildingOilWell or (ushort)VisualKind.BuildingSteelFoundry or (ushort)VisualKind.BuildingTrainStation or (ushort)VisualKind.BuildingRivalOutpost))
                continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(bEnts[i]);
            int tx = (int)MathF.Floor(tr.CurrX);
            int ty = (int)MathF.Floor(tr.CurrY);
            VisibilityCell vc = VisibilityAndRadarSystem.GetVisibilityAt(world, tx, ty);
            if (b.FactionId != 0 && !(vc.RadarMask > 0 || (vc.OpticalMask > 0 && vc.SmokeDensity <= 128)))
                continue;
            int o = n * 4;
            tmp[o] = tr.CurrX; tmp[o + 1] = tr.CurrY; tmp[o + 2] = b.FactionId != 0 ? 1f : 0f;
            tmp[o + 3] = (vc.OpticalMask > 0 && vc.SmokeDensity <= 128) ? 1f : 0f;
            n++;
        }
        ReadOnlySpan<EntityId> uEnts = world.CombatUnits.Entities;
        Span<CombatUnitComponent> uData = world.CombatUnits.Data;
        for (int i = 0; i < uEnts.Length && n < maxEntityContacts; i++)
        {
            EntityId uid = uEnts[i];
            if (world.Buildings.Has(uid) || uData[i].CurrentHp <= 0f) continue;
            if (world.CitizenRoutines.Has(uid) && world.CitizenRoutines.GetRef(uid).Phase == RoutinePhase.Garrisoned) continue;
            bool hostile = uData[i].FactionId != 0;
            bool isTrain = !hostile && world.ArmoredTrains.Has(uid);
            if (!hostile && !isTrain) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uid);
            int tx = (int)MathF.Floor(tr.CurrX);
            int ty = (int)MathF.Floor(tr.CurrY);
            VisibilityCell vc = VisibilityAndRadarSystem.GetVisibilityAt(world, tx, ty);
            if (hostile && !(vc.RadarMask > 0 || (vc.OpticalMask > 0 && vc.SmokeDensity <= 128)))
                continue;
            int o = n * 4;
            tmp[o] = tr.CurrX; tmp[o + 1] = tr.CurrY; tmp[o + 2] = isTrain ? 3f : 1f;
            tmp[o + 3] = (vc.OpticalMask > 0 && vc.SmokeDensity <= 128) ? 1f : 0f;
            n++;
        }
        ReadOnlySpan<EntityId> fEnts = world.ChemicalFires.Entities;
        for (int i = 0; i < fEnts.Length && n < maxEntityContacts; i++)
        {
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(fEnts[i]);
            int o = n * 4;
            tmp[o] = tr.CurrX; tmp[o + 1] = tr.CurrY; tmp[o + 2] = 2f; tmp[o + 3] = 1f;
            n++;
        }
        // Resource deposit markers cached by chunk count + seed (terrain deposits never move once generated).
        IReadOnlyList<WorldChunk> chunks = world.Chunks.OrderedChunks;
        if (state.DepositChunkCount != chunks.Count || state.DepositWorldSeed != world.Seed)
        {
            int depAdded = 0;
            int* sumX = stackalloc int[3];
            int* sumY = stackalloc int[3];
            int* sumN = stackalloc int[3];
            for (int ci = 0; ci < chunks.Count && depAdded < maxDeposits; ci++)
            {
                WorldChunk ch = chunks[ci];
                sumX[0] = sumX[1] = sumX[2] = 0;
                sumY[0] = sumY[1] = sumY[2] = 0;
                sumN[0] = sumN[1] = sumN[2] = 0;
                SurfaceCell[] surf = ch.Surface;
                int ox = ch.Coord.X * SimConstants.ChunkSize;
                int oy = ch.Coord.Y * SimConstants.ChunkSize;
                for (int ly = 0; ly < SimConstants.ChunkSize; ly += 4)
                {
                    int row = ly * SimConstants.ChunkSize;
                    for (int lx = 0; lx < SimConstants.ChunkSize; lx += 4)
                    {
                        byte tk = surf[row + lx].TerrainKind;
                        if (tk is 2 or 3 or 4)
                        {
                            int bi = tk - 2;
                            sumX[bi] += ox + lx;
                            sumY[bi] += oy + ly;
                            sumN[bi]++;
                        }
                    }
                }
                for (int bi = 0; bi < 3 && depAdded < maxDeposits; bi++)
                {
                    if (sumN[bi] == 0) continue;
                    state.DepositX[depAdded] = (float)sumX[bi] / sumN[bi];
                    state.DepositY[depAdded] = (float)sumY[bi] / sumN[bi];
                    state.DepositKind[depAdded] = 5f + bi;
                    depAdded++;
                }
            }
            state.DepositCount = depAdded;
            state.DepositChunkCount = chunks.Count;
            state.DepositWorldSeed = world.Seed;
        }
        for (int di = 0; di < state.DepositCount && n < maxContacts; di++)
        {
            int o = n * 4;
            tmp[o] = state.DepositX[di];
            tmp[o + 1] = state.DepositY[di];
            tmp[o + 2] = state.DepositKind[di];
            tmp[o + 3] = 0f;
            n++;
        }
        if (!GdApi.ResizePackedFloat32(arr, n * 4)) return;
        if (n == 0) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        fixed (float* src = tmp)
        {
            Buffer.MemoryCopy(src, dst, (long)n * 4L * sizeof(float), (long)n * 4L * sizeof(float));
        }
    }

    private static void FillUnitStatusBarsPacked(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        // Stride 7: [x, y, z, hp_frac, ammo_frac, fuel_frac, flags (bit0=selected, bit1=hostile, bit2=gelified)]
        SimulationWorld world = state.World;
        const int maxBars = 256;
        float[] tmp = state.StatusBarScratch;
        int n = 0;
        ReadOnlySpan<EntityId> uEnts = world.CombatUnits.Entities;
        Span<CombatUnitComponent> uData = world.CombatUnits.Data;
        for (int i = 0; i < uEnts.Length && n < maxBars; i++)
        {
            EntityId uid = uEnts[i];
            if (world.Buildings.Has(uid) || uData[i].CurrentHp <= 0f) continue;
            if (world.CitizenRoutines.Has(uid) && world.CitizenRoutines.GetRef(uid).Phase == RoutinePhase.Garrisoned) continue;
            bool hostile = uData[i].FactionId != 0;
            bool hasVeh = world.Vehicles.Has(uid);
            bool damaged = uData[i].CurrentHp < uData[i].MaxHp * 0.99f;
            bool selected = uData[i].IsSelected != 0;
            bool gel = hasVeh && world.Vehicles.GetRef(uid).EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified;
            bool fuelLow = hasVeh && world.Vehicles.GetRef(uid).MaxFuel > 0.01f
                && world.Vehicles.GetRef(uid).Fuel < world.Vehicles.GetRef(uid).MaxFuel * 0.50f;
            if (!selected && !damaged && !gel && !fuelLow) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(uid);
            if (hostile && world.IsSandboxMode == 0 && world.IsM3Enabled &&
                !VisibilityAndRadarSystem.IsTargetVisibleToPlayer(world, (int)MathF.Floor(tr.CurrX), (int)MathF.Floor(tr.CurrY)))
                continue;
            float hpF = uData[i].MaxHp > 0.01f ? Math.Clamp(uData[i].CurrentHp / uData[i].MaxHp, 0f, 1f) : 1f;
            float ammoF = uData[i].MaxAmmo > 0.01f ? Math.Clamp(uData[i].Ammo / uData[i].MaxAmmo, 0f, 1f) : 1f;
            float fuelF = 1f;
            if (hasVeh)
            {
                ref readonly VehicleComponent v = ref world.Vehicles.GetRef(uid);
                fuelF = v.MaxFuel > 0.01f ? Math.Clamp(v.Fuel / v.MaxFuel, 0f, 1f) : 0f;
            }
            float flags = (selected ? 1f : 0f) + (hostile ? 2f : 0f) + (gel ? 4f : 0f);
            int o = n * 7;
            tmp[o] = tr.CurrX; tmp[o + 1] = hasVeh ? 2.1f : 1.4f; tmp[o + 2] = tr.CurrY;
            tmp[o + 3] = hpF; tmp[o + 4] = ammoF; tmp[o + 5] = fuelF; tmp[o + 6] = flags;
            n++;
        }
        // Also surface gelified / low-fuel utility Snowplows & haulers that have no CombatUnitComponent.
        ReadOnlySpan<EntityId> vEnts = world.Vehicles.Entities;
        Span<VehicleComponent> vData = world.Vehicles.Data;
        for (int i = 0; i < vEnts.Length && n < maxBars; i++)
        {
            EntityId vid = vEnts[i];
            if (world.CombatUnits.Has(vid) || !world.Transforms.Has(vid)) continue;
            bool gel = vData[i].EngineState is ColdCrankState.ColdCrankStalled or ColdCrankState.Gelified;
            bool fuelLow = vData[i].MaxFuel > 0.01f && vData[i].Fuel < vData[i].MaxFuel * 0.50f;
            if (!gel && !fuelLow) continue;
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vid);
            float fuelF = vData[i].MaxFuel > 0.01f ? Math.Clamp(vData[i].Fuel / vData[i].MaxFuel, 0f, 1f) : 0f;
            int o = n * 7;
            tmp[o] = tr.CurrX; tmp[o + 1] = 2.0f; tmp[o + 2] = tr.CurrY;
            tmp[o + 3] = 1f; tmp[o + 4] = 1f; tmp[o + 5] = fuelF; tmp[o + 6] = gel ? 4f : 0f;
            n++;
        }
        if (!GdApi.ResizePackedFloat32(arr, n * 7)) return;
        if (n == 0) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        fixed (float* src = tmp)
        {
            Buffer.MemoryCopy(src, dst, (long)n * 7L * sizeof(float), (long)n * 7L * sizeof(float));
        }
    }

    private static string BuildSelectedUnitsSummary(SimulationWorld world)
    {
        int count = 0;
        int vehCount = 0;
        int warmCount = 0;
        float hpSum = 0f, hpMax = 0f, ammoSum = 0f, fuelSum = 0f, fuelMax = 0f;
        UnitStance stance = UnitStance.AttackMove;
        ReadOnlySpan<EntityId> uEnts = world.CombatUnits.Entities;
        Span<CombatUnitComponent> uData = world.CombatUnits.Data;
        for (int i = 0; i < uEnts.Length; i++)
        {
            if (uData[i].FactionId != 0 || uData[i].IsSelected == 0 || world.Buildings.Has(uEnts[i])) continue;
            if (count == 0) stance = uData[i].Stance;
            count++;
            hpSum += uData[i].CurrentHp;
            hpMax += uData[i].MaxHp;
            ammoSum += uData[i].Ammo;
            if (world.Vehicles.Has(uEnts[i]))
            {
                vehCount++;
                ref readonly VehicleComponent v = ref world.Vehicles.GetRef(uEnts[i]);
                fuelSum += v.Fuel;
                fuelMax += v.MaxFuel;
                if (v.IdleWarmToggle != 0) warmCount++;
            }
        }
        if (count == 0) return "";
        string stanceTxt = stance switch
        {
            UnitStance.HoldPosition => LocalizationTable.Get("SIM_STANCE_HOLD"),
            UnitStance.Retreat => LocalizationTable.Get("SIM_STANCE_RETREAT"),
            _ => LocalizationTable.Get("SIM_STANCE_ATK"),
        };
        string warmLbl = warmCount > 0 ? LocalizationTable.Get("SIM_SQ_WARM") : LocalizationTable.Get("SIM_SQ_OFF");
        string vehInfo = vehCount > 0 ? $" · {LocalizationTable.Get("SIM_SQ_FUEL")} {fuelSum:F0}/{fuelMax:F0}L ({warmLbl})" : "";
        return $"{LocalizationTable.Get("SIM_SQ_SQUAD")}: {count} ({stanceTxt}) · {LocalizationTable.Get("SIM_SQ_HP")} {hpSum:F0}/{hpMax:F0} · {LocalizationTable.Get("SIM_SQ_AMMO")} {ammoSum:F0}{vehInfo}";
    }

    private static void FillAlertEntriesPacked(SimulationWorld world, GdPackedFloat32Array* arr)
    {
        CityEconomyState eco = world.Economy;
        // Deduplicate by AlertKind in exact 1:1 order with BuildAlertSummary!
        int cap = Math.Min(eco.AlertCount, CityEconomyState.MaxAlerts);
        int* kept = stackalloc int[CityEconomyState.MaxAlerts];
        int n = 0;
        uint seenKinds = 0;
        for (int i = 0; i < cap; i++)
        {
            int kBit = (int)eco.Alerts[i].Kind;
            if (kBit > 0 && kBit < 32)
            {
                uint mask = 1u << kBit;
                if ((seenKinds & mask) != 0) continue;
                seenKinds |= mask;
            }
            kept[n++] = i;
        }
        if (!GdApi.ResizePackedFloat32(arr, n * 4)) return;
        if (n == 0) return;
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        if (dst == null) return;
        for (int i = 0; i < n; i++)
        {
            ref readonly AlertEntry a = ref eco.Alerts[kept[i]];
            float tx = 0f, tz = 0f;
            EntityId id = new(a.TargetEntityRaw);
            if (a.TargetEntityRaw != 0 && world.Entities.IsAlive(id) && world.Transforms.Has(id))
            {
                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(id);
                tx = tr.CurrX;
                tz = tr.CurrY;
            }
            int o = i * 4;
            dst[o] = (float)a.Kind;
            dst[o + 1] = (float)a.Severity;
            dst[o + 2] = tx;
            dst[o + 3] = tz;
        }
    }
}
