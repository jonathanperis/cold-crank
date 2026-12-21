using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Text;
using ColdCrank.GdExtension.Platform;
using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;
using ColdCrank.Simulation.Snapshots;
using ColdCrank.Simulation.World;

namespace ColdCrank.GdExtension;

internal sealed class SimBridgeState
{
    public SimulationWorld World = new(0xC01DCAFE12345678UL);
    public IPlatformServices Platform = NullPlatformServices.Instance;
}

internal static unsafe class SimBridgeNode
{
    private const int MaxInstances = 64;
    private static readonly SimBridgeState?[] s_slots = new SimBridgeState?[MaxInstances];
    private static bool s_registered;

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

    private static float[] s_detailScratch = new float[16 * 128];

    public static void RegisterClass()
    {
        if (s_registered)
        {
            return;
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

        RegisterMethod(&className, "init_demo_world\0"u8, MethodInitDemoWorld, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "citizen_count\0"u8);

        RegisterMethod(&className, "init_m0a_parity_scenario\0"u8, MethodInitM0aParityScenario, false, GdConstants.VariantNil, GdConstants.ArgMetaNone);

        RegisterMethod(&className, "init_m1_starter_city\0"u8, MethodInitM1StarterCity, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "seed\0"u8);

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

        GdApi.DestroyStringName(&className);
        s_registered = true;
    }

    public static void UnregisterClass()
    {
        if (!s_registered)
        {
            return;
        }

        GdStringName className = default;
        GdApi.NewStringName(&className, "ColdCrankSimBridge\0"u8);
        GdApi.ClassdbUnregisterExtensionClass(GdApi.Library, &className);
        GdApi.DestroyStringName(&className);

        for (int i = 0; i < MaxInstances; i++)
        {
            s_slots[i] = null;
        }

        s_registered = false;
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
        int* argMetas)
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

        GdApi.ClassdbRegisterExtensionClassMethod(GdApi.Library, className, &info);

        GdApi.DestroyStringName(&methodName);
        GdApi.DestroyStringName(&emptySn);
        GdApi.DestroyString(&emptyStr);
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void* CreateInstance(void* userdata)
    {
        int slot = -1;
        for (int i = 0; i < MaxInstances; i++)
        {
            if (s_slots[i] == null)
            {
                slot = i;
                break;
            }
        }

        if (slot < 0)
        {
            return null;
        }

        s_slots[slot] = new SimBridgeState();

        GdStringName parentName = default;
        GdApi.NewStringName(&parentName, "Node\0"u8);
        void* obj = GdApi.ClassdbConstructObject(&parentName);
        GdApi.DestroyStringName(&parentName);

        GdStringName className = default;
        GdApi.NewStringName(&className, "ColdCrankSimBridge\0"u8);
        void* handle = (void*)(nint)(slot + 1);
        GdApi.ObjectSetInstance(obj, &className, handle);
        GdApi.DestroyStringName(&className);

        return obj;
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void FreeInstance(void* userdata, void* instance)
    {
        int slot = (int)(nint)instance - 1;
        if (slot >= 0 && slot < MaxInstances)
        {
            s_slots[slot] = null;
        }
    }

    private static SimBridgeState? GetState(void* instance)
    {
        int slot = (int)(nint)instance - 1;
        return slot >= 0 && slot < MaxInstances ? s_slots[slot] : null;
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
        rError->Error = GdConstants.CallOk;
        rError->Argument = 0;
        rError->Expected = 0;

        SimBridgeState? state = GetState(instance);
        if (state == null)
        {
            rError->Error = GdConstants.CallErrorInstanceIsNull;
            return;
        }

        int methodId = (int)(nint)methodUserdata;
        switch (methodId)
        {
            case MethodInitDemoWorld:
                if (argCount < 2) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 2; return; }
                InitDemoWorld(state, (ulong)GdApi.ReadVariantInt(args[0]), (int)GdApi.ReadVariantInt(args[1]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodInitM0aParityScenario:
                InitM0aParityScenario(state);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodInitM1StarterCity:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                InitM1StarterCity(state, (ulong)GdApi.ReadVariantInt(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodStepRealTime:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                state.World.StepRealTime(GdApi.ReadVariantFloat(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodSetSpeed:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                SetSpeed(state, (int)GdApi.ReadVariantInt(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodSetAmbientTemp:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                state.World.EnqueueCommand(SimCommand.SetAmbientTemp((float)GdApi.ReadVariantFloat(args[0])));
                state.World.StepRealTime(0.0);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodPlaceBuilding:
                if (argCount < 4) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 4; return; }
                state.World.EnqueueCommand(SimCommand.PlaceBuilding(
                    (int)GdApi.ReadVariantInt(args[0]),
                    (int)GdApi.ReadVariantInt(args[1]),
                    (ushort)GdApi.ReadVariantInt(args[2]),
                    districtId: 0,
                    rotationStep45: (byte)(GdApi.ReadVariantInt(args[3]) & 7)));
                state.World.StepRealTime(0.0);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodPlaceRoad:
                if (argCount < 3) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 3; return; }
                state.World.EnqueueCommand(SimCommand.PlaceRoad(
                    (int)GdApi.ReadVariantInt(args[0]),
                    (int)GdApi.ReadVariantInt(args[1]),
                    (byte)GdApi.ReadVariantInt(args[2])));
                state.World.StepRealTime(0.0);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleDistrictAlarm:
                if (argCount < 2) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 2; return; }
                state.World.EnqueueCommand(SimCommand.SetDistrictAlarm((int)GdApi.ReadVariantInt(args[0]), GdApi.ReadVariantBool(args[1])));
                state.World.StepRealTime(0.0);
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleAdditiveDiesel:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                state.World.SetDistrictAdditiveDiesel(-1, GdApi.ReadVariantBool(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodToggleValveOpen:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                ToggleValveOpen(state, (uint)GdApi.ReadVariantInt(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodCycleValvePriority:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                CycleValvePriority(state, (uint)GdApi.ReadVariantInt(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodCycleValveFluid:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                CycleValveFluid(state, (uint)GdApi.ReadVariantInt(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodCycleBuildingShiftMode:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                CycleBuildingShiftMode(state, (uint)GdApi.ReadVariantInt(args[0]));
                GdApi.SetReturnNil(rReturn);
                break;

            case MethodGetEntityAtTile:
                if (argCount < 2) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 2; return; }
                GdApi.SetReturnInt(rReturn, state.World.FindBuildingAtTile((int)GdApi.ReadVariantInt(args[0]), (int)GdApi.ReadVariantInt(args[1]), 2).Raw);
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
                GdApi.SetReturnStringUtf8(rReturn, "NullPlatformServices\0"u8);
                break;
            case MethodGetClockString:
                GdApi.SetReturnManagedString(rReturn, BuildClockString(state.World));
                break;
            case MethodGetAlertSummary:
                GdApi.SetReturnManagedString(rReturn, BuildAlertSummary(state.World));
                break;
            case MethodGetSelectedInspectorText:
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                GdApi.SetReturnManagedString(rReturn, BuildInspectorText(state.World, (uint)GdApi.ReadVariantInt(args[0])));
                break;

            case MethodCanPlaceBuilding:
                if (argCount < 3) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 3; return; }
                GdApi.SetReturnBool(rReturn, state.World.CanPlaceBuildingAt(
                    (int)GdApi.ReadVariantInt(args[0]),
                    (int)GdApi.ReadVariantInt(args[1]),
                    (ushort)GdApi.ReadVariantInt(args[2])));
                break;

            case MethodGetDetailMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                FillDetailMultiMesh(state, &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedFloat32Array(rReturn, &arr);
                GdApi.PackedFloat32ArrayDtor(&arr);
                break;
            }

            case MethodGetAlertTargetTile:
            {
                if (argCount < 1) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 1; return; }
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                FillAlertTargetTile(state, (int)GdApi.ReadVariantInt(args[0]), &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedFloat32Array(rReturn, &arr);
                GdApi.PackedFloat32ArrayDtor(&arr);
                break;
            }

            case MethodGetEconomySnapshot:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                FillEconomySnapshot(state, &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedFloat32Array(rReturn, &arr);
                GdApi.PackedFloat32ArrayDtor(&arr);
                break;
            }
            case MethodGetBuildingMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                FillBuildingMultiMesh(state, &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedFloat32Array(rReturn, &arr);
                GdApi.PackedFloat32ArrayDtor(&arr);
                break;
            }
            case MethodGetCitizenMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                FillCitizenMultiMesh(state, &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedFloat32Array(rReturn, &arr);
                GdApi.PackedFloat32ArrayDtor(&arr);
                break;
            }
            case MethodGetVehicleMultiMeshBuffer:
            {
                GdPackedFloat32Array arr = default;
                GdApi.PackedFloat32ArrayCtor(&arr, null);
                FillVehicleMultiMesh(state, &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedFloat32Array(rReturn, &arr);
                GdApi.PackedFloat32ArrayDtor(&arr);
                break;
            }
            case MethodGetOverlayRgba8:
            {
                if (argCount < 5) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 5; return; }
                GdPackedByteArray arr = default;
                GdApi.PackedByteArrayCtor(&arr, null);
                FillOverlayRgba8(
                    state,
                    (int)GdApi.ReadVariantInt(args[0]),
                    (int)GdApi.ReadVariantInt(args[1]),
                    (int)GdApi.ReadVariantInt(args[2]),
                    (int)GdApi.ReadVariantInt(args[3]),
                    (int)GdApi.ReadVariantInt(args[4]),
                    &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedByteArray(rReturn, &arr);
                GdApi.PackedByteArrayDtor(&arr);
                break;
            }
            case MethodGetSurfaceRgba8:
            {
                if (argCount < 4) { rError->Error = GdConstants.CallErrorTooFewArguments; rError->Expected = 4; return; }
                GdPackedByteArray arr = default;
                GdApi.PackedByteArrayCtor(&arr, null);
                FillSurfaceRgba8(
                    state,
                    (int)GdApi.ReadVariantInt(args[0]),
                    (int)GdApi.ReadVariantInt(args[1]),
                    (int)GdApi.ReadVariantInt(args[2]),
                    (int)GdApi.ReadVariantInt(args[3]),
                    &arr);
                GdApi.VariantDestroy(rReturn);
                GdApi.VariantFromPackedByteArray(rReturn, &arr);
                GdApi.PackedByteArrayDtor(&arr);
                break;
            }

            default:
                rError->Error = GdConstants.CallErrorInvalidMethod;
                break;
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
        switch (methodId)
        {
            case MethodInitDemoWorld:
                InitDemoWorld(state, (ulong)(*(long*)args[0]), (int)(*(long*)args[1]));
                break;
            case MethodInitM0aParityScenario:
                InitM0aParityScenario(state);
                break;
            case MethodInitM1StarterCity:
                InitM1StarterCity(state, (ulong)(*(long*)args[0]));
                break;
            case MethodStepRealTime:
                state.World.StepRealTime(*(double*)args[0]);
                break;
            case MethodSetSpeed:
                SetSpeed(state, (int)(*(long*)args[0]));
                break;
            case MethodSetAmbientTemp:
                state.World.EnqueueCommand(SimCommand.SetAmbientTemp((float)(*(double*)args[0])));
                state.World.StepRealTime(0.0);
                break;
            case MethodPlaceBuilding:
                state.World.EnqueueCommand(SimCommand.PlaceBuilding(
                    (int)(*(long*)args[0]),
                    (int)(*(long*)args[1]),
                    (ushort)(*(long*)args[2]),
                    districtId: 0,
                    rotationStep45: (byte)((*(long*)args[3]) & 7)));
                state.World.StepRealTime(0.0);
                break;
            case MethodPlaceRoad:
                state.World.EnqueueCommand(SimCommand.PlaceRoad(
                    (int)(*(long*)args[0]),
                    (int)(*(long*)args[1]),
                    (byte)(*(long*)args[2])));
                state.World.StepRealTime(0.0);
                break;
            case MethodToggleDistrictAlarm:
                state.World.EnqueueCommand(SimCommand.SetDistrictAlarm((int)(*(long*)args[0]), (*(byte*)args[1]) != 0));
                state.World.StepRealTime(0.0);
                break;
            case MethodToggleAdditiveDiesel:
                state.World.SetDistrictAdditiveDiesel(-1, (*(byte*)args[0]) != 0);
                break;
            case MethodToggleValveOpen:
                ToggleValveOpen(state, (uint)(*(long*)args[0]));
                break;
            case MethodCycleValvePriority:
                CycleValvePriority(state, (uint)(*(long*)args[0]));
                break;
            case MethodCycleValveFluid:
                CycleValveFluid(state, (uint)(*(long*)args[0]));
                break;
            case MethodCycleBuildingShiftMode:
                CycleBuildingShiftMode(state, (uint)(*(long*)args[0]));
                break;
            case MethodGetEntityAtTile:
                *(long*)rRet = state.World.FindBuildingAtTile((int)(*(long*)args[0]), (int)(*(long*)args[1]), 2).Raw;
                break;

            case MethodGetTick: *(long*)rRet = state.World.Clock.Tick; break;
            case MethodGetSpeed: *(long*)rRet = (long)state.World.Clock.Speed; break;
            case MethodGetDayNumber: *(long*)rRet = state.World.Clock.DayNumber; break;
            case MethodGetShiftPhase: *(long*)rRet = (long)state.World.Clock.CurrentShift; break;
            case MethodGetAmbientTemp: *(double*)rRet = state.World.AmbientTempC; break;
            case MethodGetAliveEntities: *(long*)rRet = state.World.Entities.AliveCount; break;
            case MethodGetBuildingCount: *(long*)rRet = state.World.Buildings.Count; break;
            case MethodGetCitizenCount: *(long*)rRet = state.World.Citizens.Count; break;
            case MethodGetVehicleCount: *(long*)rRet = state.World.Vehicles.Count; break;
            case MethodGetActiveChunkCount: *(long*)rRet = state.World.Chunks.ChunkCount; break;
            case MethodGetInterpolationAlpha: *(double*)rRet = state.World.Clock.InterpolationAlpha; break;

            case MethodGetStateHashHex:
            {
                byte* hex = stackalloc byte[19];
                FormatHex64(state.World.ComputeStateHash(), hex);
                GdApi.SetReturnStringPtrUtf8((GdString*)rRet, new ReadOnlySpan<byte>(hex, 19));
                break;
            }
            case MethodGetPlatformName:
                GdApi.SetReturnStringPtrUtf8((GdString*)rRet, "NullPlatformServices\0"u8);
                break;
            case MethodGetClockString:
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildClockString(state.World));
                break;
            case MethodGetAlertSummary:
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildAlertSummary(state.World));
                break;
            case MethodGetSelectedInspectorText:
                GdApi.SetReturnManagedStringPtr((GdString*)rRet, BuildInspectorText(state.World, (uint)(*(long*)args[0])));
                break;
            case MethodCanPlaceBuilding:
                *(byte*)rRet = state.World.CanPlaceBuildingAt(
                    (int)(*(long*)args[0]),
                    (int)(*(long*)args[1]),
                    (ushort)(*(long*)args[2])) ? (byte)1 : (byte)0;
                break;
            case MethodGetDetailMultiMeshBuffer:
                FillDetailMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetAlertTargetTile:
                FillAlertTargetTile(state, (int)(*(long*)args[0]), (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetEconomySnapshot:
                FillEconomySnapshot(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetBuildingMultiMeshBuffer:
                FillBuildingMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetCitizenMultiMeshBuffer:
                FillCitizenMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetVehicleMultiMeshBuffer:
                FillVehicleMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetOverlayRgba8:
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
                FillSurfaceRgba8(
                    state,
                    (int)(*(long*)args[0]),
                    (int)(*(long*)args[1]),
                    (int)(*(long*)args[2]),
                    (int)(*(long*)args[3]),
                    (GdPackedByteArray*)rRet);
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
        state.World.StepRealTime(0.0);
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
        state.World.StepRealTime(0.0);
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
        state.World.StepRealTime(0.0);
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
        state.World.StepRealTime(0.0);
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
        state.World.StepRealTime(0.0);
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

        int count = citizenCount < 0 ? 0 : citizenCount;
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
    }

    private static void InitM1StarterCity(SimBridgeState state, ulong seed)
    {
        SimulationWorld world = new(seed, enableM1: true);
        world.PopulateM1StarterCity();
        state.World = world;
    }

    private static string BuildClockString(SimulationWorld world)
    {
        string shift = world.Clock.CurrentShift == ShiftPhase.Day ? "DIA" : "NOITE";
        int hh = world.Clock.HourOfDay;
        int mm = world.Clock.MinuteOfHour;
        string hStr = hh < 10 ? "0" + hh : hh.ToString();
        string mStr = mm < 10 ? "0" + mm : mm.ToString();
        return $"D{world.Clock.DayNumber} {hStr}:{mStr} {shift}";
    }

    private static string BuildAlertSummary(SimulationWorld world)
    {
        CityEconomyState eco = world.Economy;
        if (eco.AlertCount == 0)
        {
            return string.Empty;
        }

        StringBuilder sb = new(256);
        int shown = eco.AlertCount < 5 ? eco.AlertCount : 5;
        for (int i = 0; i < shown; i++)
        {
            if (i > 0) sb.Append('\n');
            ref readonly AlertEntry a = ref eco.Alerts[i];
            sb.Append(a.Severity == AlertSeverity.Critical ? "[CRIT] " : "[WARN] ");
            sb.Append(a.Kind switch
            {
                AlertKind.BoilerLowReserve => $"Caldeira reserva {a.Value:F0}s",
                AlertKind.GreenhouseCooling => $"Estufa esfriando {a.Value:F0}s",
                AlertKind.CitizenHypothermia => $"Hipotermia ({a.Value:F0})",
                AlertKind.RoadsSnowBlocked => $"Vias cobertas ({a.Value:F0})",
                AlertKind.ShiftDelayed => $"Atraso de turno ({a.Value:F0})",
                AlertKind.OilWellExhausting => $"Poço residual ({a.Value:F0}%)",
                AlertKind.BuildingStarved => "Prédio sem diesel",
                _ => "Alerta",
            });
        }
        return sb.ToString();
    }

    private static string BuildInspectorText(SimulationWorld world, uint entityRaw)
    {
        EntityId id = new(entityRaw);
        if (!world.Entities.IsAlive(id) || !world.Buildings.Has(id))
        {
            return string.Empty;
        }

        ref readonly BuildingComponent b = ref world.Buildings.GetRef(id);
        string name = (VisualKind)b.DefId switch
        {
            VisualKind.BuildingExpeditionCore => "Núcleo Expedição",
            VisualKind.BuildingOilWell => "Poço de Petróleo",
            VisualKind.BuildingRefinery => "Refinaria Básica",
            VisualKind.BuildingPipe => "Oleoduto",
            VisualKind.BuildingValve => "Válvula de Isolamento",
            VisualKind.BuildingReserveTank => "Tanque de Reserva",
            VisualKind.BuildingBoiler => "Caldeira de Distrito",
            VisualKind.BuildingHousing => "Bloco Habitacional",
            VisualKind.BuildingGreenhouse => "Estufa Aquecida",
            VisualKind.BuildingCanteen => "Refeitório",
            VisualKind.BuildingSteelFoundry => "Fundição de Aço",
            VisualKind.BuildingSnowplowGarage => "Garagem Limpa-Neve",
            VisualKind.BuildingHospital => "Hospital",
            VisualKind.BuildingRadar => "Torre Rádio/Radar",
            VisualKind.BuildingBunker => "Bunker",
            _ => "Estrutura",
        };

        StringBuilder sb = new(160);
        sb.Append(name);
        if ((b.Flags & BuildingFlags.StarvedOfFuel) != 0) sb.Append(" [SEM DIESEL]");
        else if ((b.Flags & BuildingFlags.Understaffed) != 0) sb.Append(" [SEM EQUIPE]");

        if (world.Valves.Has(id))
        {
            ref readonly ValveComponent v = ref world.Valves.GetRef(id);
            string openTxt = v.IsOpen != 0 ? "ABERTA" : "FECHADA";
            string prioTxt = v.Priority switch
            {
                LogisticsPriority.Critical => "Crítico",
                LogisticsPriority.Low => "Baixo",
                _ => "Normal",
            };
            string fl = v.InjectedFluid == FluidType.AdditiveDiesel ? "Aditivado" : "Comum";
            sb.Append($" | {openTxt} | Prio: {prioTxt} | Fluido: {fl} | Seg #{v.SegmentId}");
        }

        if (world.DieselReservoirs.Has(id))
        {
            ref readonly DieselReservoir r = ref world.DieselReservoirs.GetRef(id);
            sb.Append($" | Tank {r.CurrentVolume:F0}/{r.MaxVolume:F0}L");
            if (r.CountdownSeconds < 900f) sb.Append($" ({r.CountdownSeconds:F0}s)");
        }

        if (world.ShiftSchedules.Has(id))
        {
            ref readonly ShiftSchedule s = ref world.ShiftSchedules.GetRef(id);
            string modeTxt = s.Mode switch
            {
                ShiftMode.OneShift12h => "1x12h",
                ShiftMode.DoubleShiftEmergency => "Dobrado!",
                _ => "2x12h",
            };
            if (s.RequiredDrivers > 0)
            {
                sb.Append($" | Turno {modeTxt} (Op {s.PresentWorkers}/{s.RequiredWorkers} · Mot {s.PresentDrivers}/{s.RequiredDrivers})");
            }
            else
            {
                sb.Append($" | Turno {modeTxt} ({s.PresentWorkers}/{s.RequiredWorkers})");
            }
        }

        if (world.GreenhouseThermals.Has(id))
        {
            ref readonly GreenhouseThermal g = ref world.GreenhouseThermals.GetRef(id);
            sb.Append(g.IsFrozen != 0 ? " | CONGELADA" : $" | Inércia {g.InertiaSeconds:F0}s");
        }

        if (world.OilWells.Has(id))
        {
            ref readonly OilWellComponent w = ref world.OilWells.GetRef(id);
            float pct = w.InitialRichness > 0.01f ? (w.RemainingRichness / w.InitialRichness) * 100f : 20f;
            sb.Append($" | Jazida {pct:F0}%");
        }

        if (world.Canteens.Has(id))
        {
            ref readonly CanteenComponent c = ref world.Canteens.GetRef(id);
            sb.Append($" | Refeições {c.HotMealsBuffer:F0}/{c.MaxBuffer:F0}");
        }

        return sb.ToString();
    }

    private static void FillEconomySnapshot(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        GdApi.ResizePackedFloat32(arr, 19);
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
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
            GdApi.ResizePackedFloat32(arr, 2);
            float* d0 = GdApi.PackedFloat32ArrayIndex(arr, 0);
            d0[0] = 2f; d0[1] = -2f;
            return;
        }

        ref readonly SimTransform2D tr = ref state.World.Transforms.GetRef(id);
        GdApi.ResizePackedFloat32(arr, 2);
        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        dst[0] = tr.CurrX;
        dst[1] = tr.CurrY;
    }

    private static void EmitDetail(ref int count, float x, float y, float z, float sx, float sy, float sz, float rotRad, float r, float g, float b, float a)
    {
        int needed = (count + 1) * 16;
        if (needed > s_detailScratch.Length)
        {
            float[] grown = new float[s_detailScratch.Length * 2];
            Array.Copy(s_detailScratch, grown, count * 16);
            s_detailScratch = grown;
        }

        fixed (float* p = s_detailScratch)
        {
            WriteTransformAndColor(p + (count * 16), x, y, z, sx, sy, sz, rotRad, r, g, b, a);
        }
        count++;
    }

    private static void EmitLocalDetail(ref int count, float ox, float oz, float rotRad, float lx, float ly, float lz, float sx, float sy, float sz, float r, float g, float b, float a)
    {
        float c = MathF.Cos(rotRad);
        float s = MathF.Sin(rotRad);
        float wx = ox + (c * lx) + (s * lz);
        float wz = oz - (s * lx) + (c * lz);
        EmitDetail(ref count, wx, ly, wz, sx, sy, sz, rotRad, r, g, b, a);
    }

    private static void FillDetailMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int count = 0;

        // 1. Elevated pipeline runs connecting nearby PipeNodes (Manhattan <= 6)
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
                if (distM > 6 || distM == 0)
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

                EmitDetail(ref count, (x0 + x1) * 0.5f, 1.05f, (z0 + z1) * 0.5f, len, 0.38f, 0.42f, angle, pr, pg, pb, pa);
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
                    EmitLocalDetail(ref count, ox, oz, rot, -0.95f, 7.6f, -0.85f, 1.05f, 4.6f, 1.05f, 0.13f, 0.15f, 0.17f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0.95f, 6.8f, -0.85f, 0.85f, 3.2f, 0.85f, 0.16f, 0.18f, 0.20f, 1f);
                    if (!starved)
                    {
                        float fr = additive ? 0.247f : 0.949f, fg = additive ? 0.820f : 0.624f, fb = additive ? 0.910f : 0.239f;
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.85f, 1.82f, 2.2f, 1.1f, 0.22f, fr, fg, fb, 0.80f);
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.85f, -1.82f, 2.2f, 1.1f, 0.22f, fr, fg, fb, 0.80f);
                    }
                    break;

                case VisualKind.BuildingExpeditionCore:
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 5.2f, 0f, 2.2f, 1.8f, 2.2f, 0.18f, 0.21f, 0.24f, 1f);
                    if (!starved)
                    {
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.4f, 2.02f, 1.8f, 1.0f, 0.2f, 0.949f, 0.624f, 0.239f, 0.80f);
                    }
                    break;

                case VisualKind.BuildingOilWell:
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 7.6f, 0f, 1.15f, 5.0f, 1.15f, 0.11f, 0.12f, 0.14f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 9.8f, 0f, 2.6f, 0.45f, 0.7f, 0.22f, 0.18f, 0.16f, 1f);
                    break;

                case VisualKind.BuildingRefinery:
                    EmitLocalDetail(ref count, ox, oz, rot, -1.2f, 6.2f, -0.4f, 1.3f, 3.6f, 1.3f, 0.17f, 0.19f, 0.22f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 1.1f, 5.6f, 0.3f, 1.15f, 2.8f, 1.15f, 0.24f, 0.18f, 0.14f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 5.2f, 0f, 2.4f, 0.4f, 0.5f, 0.38f, 0.27f, 0.18f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 2.0f, 1.72f, 2.4f, 0.55f, 0.18f, 0.949f, 0.624f, 0.239f, 0.80f);
                    break;

                case VisualKind.BuildingReserveTank:
                {
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 4.15f, 0f, 3.45f, 0.48f, 3.45f, 0.15f, 0.17f, 0.19f, 1f);
                    bool lowRes = world.DieselReservoirs.Has(id) && world.DieselReservoirs.GetRef(id).CountdownSeconds < 40f;
                    float br = lowRes ? 0.851f : additive ? 0.247f : 0.949f;
                    float bg = lowRes ? 0.220f : additive ? 0.820f : 0.624f;
                    float bb = lowRes ? 0.161f : additive ? 0.910f : 0.239f;
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 2.4f, 0f, 3.32f, 0.38f, 3.32f, br, bg, bb, 0.80f);
                    break;
                }

                case VisualKind.BuildingValve:
                    if (world.Valves.Has(id))
                    {
                        ref readonly ValveComponent v = ref world.Valves.GetRef(id);
                        float vr = 0.80f, vg = 0.84f, vb = 0.88f;
                        if (v.IsOpen == 0) { vr = 0.851f; vg = 0.220f; vb = 0.161f; }
                        else if (v.InjectedFluid == FluidType.AdditiveDiesel || additive) { vr = 0.247f; vg = 0.820f; vb = 0.910f; }
                        else if (v.Priority == LogisticsPriority.Critical) { vr = 0.949f; vg = 0.624f; vb = 0.239f; }
                        else if (v.Priority == LogisticsPriority.Low) { vr = 0.427f; vg = 0.502f; vb = 0.569f; }
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 3.1f, 0f, 0.85f, 0.85f, 0.85f, vr, vg, vb, 0.80f);
                    }
                    break;

                case VisualKind.BuildingHousing:
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 4.18f, 0f, 4.4f, 0.35f, 3.0f, 0.16f, 0.18f, 0.21f, 1f);
                    if (tileTemp >= -2f)
                    {
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.55f, 1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 2.85f, 1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.55f, -1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 2.85f, -1.43f, 3.2f, 0.48f, 0.14f, 1.0f, 0.824f, 0.490f, 0.80f);
                    }
                    break;

                case VisualKind.BuildingGreenhouse:
                {
                    bool frozen = world.GreenhouseThermals.Has(id) && world.GreenhouseThermals.GetRef(id).IsFrozen != 0;
                    float gr = frozen ? 0.722f : 0.949f, gg = frozen ? 0.902f : 0.74f, gb = frozen ? 1.0f : 0.36f;
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 2.65f, 0f, 4.1f, 0.35f, 0.45f, 0.18f, 0.21f, 0.23f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.25f, 1.62f, 3.1f, 0.8f, 0.16f, gr, gg, gb, 0.80f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.25f, -1.62f, 3.1f, 0.8f, 0.16f, gr, gg, gb, 0.80f);
                    break;
                }

                case VisualKind.BuildingCanteen:
                    EmitLocalDetail(ref count, ox, oz, rot, 0.9f, 3.6f, 0f, 0.65f, 2.2f, 0.65f, 0.18f, 0.20f, 0.22f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.15f, 1.43f, 2.2f, 0.65f, 0.16f, 1.0f, 0.824f, 0.490f, 0.80f);
                    break;

                case VisualKind.BuildingSteelFoundry:
                    EmitLocalDetail(ref count, ox, oz, rot, -1.1f, 4.45f, 0f, 1.5f, 1.25f, 3.6f, 0.15f, 0.17f, 0.19f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 1.1f, 4.45f, 0f, 1.5f, 1.25f, 3.6f, 0.15f, 0.17f, 0.19f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 1.3f, 6.2f, -1.1f, 0.95f, 3.0f, 0.95f, 0.12f, 0.13f, 0.15f, 1f);
                    if (!starved)
                    {
                        EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.15f, 1.82f, 1.8f, 1.05f, 0.18f, 1.0f, 0.42f, 0.10f, 0.80f);
                    }
                    break;

                case VisualKind.BuildingSnowplowGarage:
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 3.35f, 0f, 4.4f, 0.55f, 3.6f, 0.16f, 0.18f, 0.20f, 1f);
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 1.45f, 1.72f, 2.6f, 0.35f, 0.18f, 1.0f, 0.824f, 0.490f, 0.80f);
                    break;

                case VisualKind.BuildingRadar:
                    EmitLocalDetail(ref count, ox, oz, rot, 0f, 7.6f, 0f, 5.2f, 0.55f, 0.42f, 0.247f, 0.820f, 0.910f, 0.80f);
                    break;
            }
        }

        // 3. Snowplow V-blade & warm amber headlights
        ReadOnlySpan<EntityId> vEntities = world.Vehicles.Entities;
        Span<VehicleComponent> vehicles = world.Vehicles.Data;
        float alpha = world.Clock.InterpolationAlpha;
        for (int i = 0; i < vEntities.Length; i++)
        {
            ref readonly SimTransform2D tr = ref world.Transforms.GetRef(vEntities[i]);
            float px = tr.PrevX + ((tr.CurrX - tr.PrevX) * alpha);
            float pz = tr.PrevY + ((tr.CurrY - tr.PrevY) * alpha);
            float rot = tr.RotationStep45 * (MathF.PI / 4f);
            bool active = vehicles[i].Active != 0;

            EmitLocalDetail(ref count, px, pz, rot, 1.35f, 0.62f, 0f, 0.65f, 1.05f, 2.35f, 0.18f, 0.20f, 0.22f, 1f);
            if (active)
            {
                EmitLocalDetail(ref count, px, pz, rot, 1.25f, 1.15f, -0.5f, 0.25f, 0.28f, 0.28f, 1.0f, 0.824f, 0.490f, 0.80f);
                EmitLocalDetail(ref count, px, pz, rot, 1.25f, 1.15f, 0.5f, 0.25f, 0.28f, 0.28f, 1.0f, 0.824f, 0.490f, 0.80f);
            }
        }

        int totalFloats = count * 16;
        GdApi.ResizePackedFloat32(arr, totalFloats);
        if (totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        fixed (float* src = s_detailScratch)
        {
            Buffer.MemoryCopy(src, dst, (long)totalFloats * sizeof(float), (long)totalFloats * sizeof(float));
        }
    }

    private static void FillBuildingMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int count = world.Buildings.Count;
        int totalFloats = count * 16;
        GdApi.ResizePackedFloat32(arr, totalFloats);
        if (totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        ReadOnlySpan<RenderInstance> instances = world.Snapshot.Instances;
        Span<BuildingComponent> buildings = world.Buildings.Data;

        int written = 0;
        for (int i = 0; i < instances.Length && written < count; i++)
        {
            ref readonly RenderInstance ri = ref instances[i];
            if (ri.VisualKind >= (byte)VisualKind.CitizenWorker && ri.VisualKind <= (byte)VisualKind.CitizenSoldier)
            {
                continue;
            }
            if (ri.VisualKind == (byte)VisualKind.VehicleSnowplow)
            {
                continue;
            }

            EntityId entityId = new(ri.EntityRawId);
            BuildingFlags bFlags = world.Buildings.Has(entityId) ? world.Buildings.GetRef(entityId).Flags : BuildingFlags.None;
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
                VisualKind.BuildingValve => (1.9f, 2.5f, 1.9f, 0.22f, 0.25f, 0.28f),
                VisualKind.BuildingReserveTank => additive
                    ? (3.2f, 3.9f, 3.2f, 0.16f, 0.30f, 0.36f)
                    : (3.2f, 3.9f, 3.2f, 0.34f, 0.22f, 0.15f),
                VisualKind.BuildingHousing => (4.2f, 4.0f, 2.8f, 0.290f, 0.314f, 0.337f),
                VisualKind.BuildingGreenhouse => (4.0f, 2.5f, 3.2f, 0.26f, 0.36f, 0.32f),
                VisualKind.BuildingCanteen => (3.4f, 2.5f, 2.8f, 0.33f, 0.28f, 0.23f),
                VisualKind.BuildingSteelFoundry => (4.4f, 3.8f, 3.6f, 0.20f, 0.22f, 0.25f),
                VisualKind.BuildingSnowplowGarage => (4.2f, 3.1f, 3.4f, 0.28f, 0.27f, 0.24f),
                VisualKind.BuildingHospital => (3.8f, 3.2f, 3.2f, 0.52f, 0.56f, 0.60f),
                VisualKind.BuildingRadar => (2.0f, 7.2f, 2.0f, 0.20f, 0.24f, 0.27f),
                VisualKind.BuildingBunker => (2.8f, 1.8f, 2.8f, 0.169f, 0.188f, 0.212f),
                _ => (3.0f, 3.0f, 3.0f, 0.290f, 0.314f, 0.337f),
            };

            if ((VisualKind)ri.VisualKind == VisualKind.BuildingValve && world.Valves.Has(entityId))
            {
                ref readonly ValveComponent v = ref world.Valves.GetRef(entityId);
                if (v.IsOpen == 0) { r = 0.851f; g = 0.220f; b = 0.161f; }
                else if (v.InjectedFluid == FluidType.AdditiveDiesel || additive) { r = 0.247f; g = 0.820f; b = 0.910f; }
                else if (v.Priority == LogisticsPriority.Critical) { r = 0.949f; g = 0.624f; b = 0.239f; }
                else if (v.Priority == LogisticsPriority.Low) { r = 0.427f; g = 0.502f; b = 0.569f; }
            }
            else if ((VisualKind)ri.VisualKind == VisualKind.BuildingPipe && world.PipeNodes.Has(entityId))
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
    }

    private static void FillCitizenMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int count = world.Citizens.Count;
        int totalFloats = count * 16;
        GdApi.ResizePackedFloat32(arr, totalFloats);
        if (totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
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

            if (ri.StateColorCode == 3)
            {
                r = 0.851f; g = 0.220f; b = 0.161f;
            }

            WriteTransformAndColor(dst + (written * 16), px, 0.72f, pz, 1.35f, 1.60f, 1.35f, 0f, r, g, b, 1f);
            written++;
        }
    }

    private static void FillVehicleMultiMesh(SimBridgeState state, GdPackedFloat32Array* arr)
    {
        SimulationWorld world = state.World;
        int count = world.Vehicles.Count;
        int totalFloats = count * 16;
        GdApi.ResizePackedFloat32(arr, totalFloats);
        if (totalFloats == 0)
        {
            return;
        }

        float* dst = GdApi.PackedFloat32ArrayIndex(arr, 0);
        ReadOnlySpan<RenderInstance> instances = world.Snapshot.Instances;
        float alpha = world.Clock.InterpolationAlpha;

        int written = 0;
        for (int i = 0; i < instances.Length && written < count; i++)
        {
            ref readonly RenderInstance ri = ref instances[i];
            if (ri.VisualKind != (byte)VisualKind.VehicleSnowplow)
            {
                continue;
            }

            float px = ri.PrevX + ((ri.CurrX - ri.PrevX) * alpha);
            float pz = ri.PrevY + ((ri.CurrY - ri.PrevY) * alpha);
            float rotRad = ri.RotationStep45 * (MathF.PI / 4f);

            (float r, float g, float b) = ri.StateColorCode switch
            {
                2 => (0.247f, 0.820f, 0.910f), // Additive cyan
                3 => (0.851f, 0.220f, 0.161f), // Stopped / no driver
                _ => (1.0f, 0.824f, 0.490f),   // #FFD27D warm headlight amber snowplow
            };

            WriteTransformAndColor(dst + (written * 16), px, 0.85f, pz, 2.3f, 1.5f, 1.6f, rotRad, r, g, b, 1f);
            written++;
        }
    }

    private static void FillSurfaceRgba8(
        SimBridgeState state,
        int minTileX,
        int minTileY,
        int width,
        int height,
        GdPackedByteArray* arr)
    {
        if (width <= 0 || height <= 0)
        {
            GdApi.ResizePackedByte(arr, 0);
            return;
        }

        long totalBytes = (long)width * height * 4L;
        GdApi.ResizePackedByte(arr, totalBytes);
        byte* dst = GdApi.PackedByteArrayIndex(arr, 0);

        SimulationWorld world = state.World;
        float ambient = world.AmbientTempC;
        for (int y = 0; y < height; y++)
        {
            int ty = minTileY + y;
            int row = y * width * 4;
            for (int x = 0; x < width; x++)
            {
                int tx = minTileX + x;
                SurfaceCell cell = world.Chunks.GetSurfaceAt(tx, ty);
                float temp = world.Chunks.GetTemperatureAt(tx, ty, ambient);
                int idx = row + (x * 4);
                dst[idx] = cell.SnowDepth;
                dst[idx + 1] = (byte)(cell.RoadTier > 3 ? 255 : cell.RoadTier * 85);
                int normT = (int)(((temp + 40f) / 70f) * 255f);
                dst[idx + 2] = (byte)(normT < 0 ? 0 : normT > 255 ? 255 : normT);
                dst[idx + 3] = 255;
            }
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
        if (width <= 0 || height <= 0)
        {
            GdApi.ResizePackedByte(arr, 0);
            return;
        }

        long totalBytes = (long)width * height * 4L;
        GdApi.ResizePackedByte(arr, totalBytes);
        byte* dst = GdApi.PackedByteArrayIndex(arr, 0);

        SimulationWorld world = state.World;
        float ambient = world.AmbientTempC;
        bool gelifiedWeather = ambient <= -40f;

        if (overlayMode == 1)
        {
            for (int y = 0; y < height; y++)
            {
                int ty = minTileY + y;
                int row = y * width * 4;
                for (int x = 0; x < width; x++)
                {
                    int tx = minTileX + x;
                    float temp = world.Chunks.GetTemperatureAt(tx, ty, ambient);
                    WriteThermalColor(temp, ambient, dst + row + (x * 4));
                }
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
                if (def != (ushort)VisualKind.BuildingBoiler && def != (ushort)VisualKind.BuildingRefinery)
                {
                    continue;
                }

                ref readonly SimTransform2D tr = ref world.Transforms.GetRef(world.Buildings.Entities[i]);
                emitterX[emitterCount] = (int)tr.CurrX;
                emitterY[emitterCount] = (int)tr.CurrY;
                emitterAdd[emitterCount] = (buildings[i].Flags & BuildingFlags.UsesAdditiveDiesel) != 0 ? (byte)1 : (byte)0;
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
                        dst[idx] = 24; dst[idx + 1] = 34; dst[idx + 2] = 46; dst[idx + 3] = 88;
                    }
                    else if (additive)
                    {
                        dst[idx] = 63; dst[idx + 1] = 209; dst[idx + 2] = 232; dst[idx + 3] = 215;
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
                        dst[idx] = 242; dst[idx + 1] = 159; dst[idx + 2] = 61; dst[idx + 3] = 195;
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
                byte rr = 242, gg = 159, bb = 61;
                if (closedValve || starved) { rr = 217; gg = 56; bb = 41; }
                else if (pNodes[i].IsGelified != 0) { rr = 184; gg = 230; bb = 255; }
                else if (pNodes[i].CurrentFluid == FluidType.AdditiveDiesel) { rr = 63; gg = 209; bb = 232; }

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
            // F3: Mobility, Snow & Snowplow routes
            for (int y = 0; y < height; y++)
            {
                int ty = minTileY + y;
                int row = y * width * 4;
                for (int x = 0; x < width; x++)
                {
                    int tx = minTileX + x;
                    SurfaceCell cell = world.Chunks.GetSurfaceAt(tx, ty);
                    int idx = row + (x * 4);
                    if (cell.RoadTier == 0)
                    {
                        dst[idx] = 20; dst[idx + 1] = 28; dst[idx + 2] = 38; dst[idx + 3] = 95;
                    }
                    else if (cell.RoadTier == 3)
                    {
                        dst[idx] = 63; dst[idx + 1] = 209; dst[idx + 2] = 232; dst[idx + 3] = 225;
                    }
                    else if (cell.SnowDepth < 20)
                    {
                        dst[idx] = 74; dst[idx + 1] = 196; dst[idx + 2] = 128; dst[idx + 3] = 225;
                    }
                    else if (cell.SnowDepth < 90)
                    {
                        dst[idx] = 242; dst[idx + 1] = 185; dst[idx + 2] = 61; dst[idx + 3] = 230;
                    }
                    else
                    {
                        dst[idx] = 217; dst[idx + 1] = 56; dst[idx + 2] = 41; dst[idx + 3] = 235;
                    }
                }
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

        for (long i = 0; i < totalBytes; i++)
        {
            dst[i] = 0;
        }
    }

    private static void WriteThermalColor(float temp, float ambient, byte* dst)
    {
        float t = (temp + 55f) / 85f;
        if (t < 0f) t = 0f;
        else if (t > 1f) t = 1f;

        if (t < 0.35f)
        {
            float k = t / 0.35f;
            dst[0] = (byte)(27 + (k * 35f));
            dst[1] = (byte)(48 + (k * 64f));
            dst[2] = (byte)(86 + (k * 64f));
        }
        else if (t < 0.65f)
        {
            float k = (t - 0.35f) / 0.30f;
            dst[0] = (byte)(62 + (k * 128f));
            dst[1] = (byte)(112 + (k * 48f));
            dst[2] = (byte)(150 - (k * 65f));
        }
        else
        {
            float k = (t - 0.65f) / 0.35f;
            dst[0] = (byte)(190 + (k * 65f));
            dst[1] = (byte)(160 + (k * 50f));
            dst[2] = (byte)(85 + (k * 40f));
        }

        dst[3] = temp > ambient + 1f ? (byte)205 : (byte)155;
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
}
