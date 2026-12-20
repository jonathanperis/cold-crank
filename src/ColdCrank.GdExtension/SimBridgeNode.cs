using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using ColdCrank.GdExtension.Platform;
using ColdCrank.Simulation.Components;
using ColdCrank.Simulation.Core;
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

        RegisterMethod(&className, "toggle_district_alarm\0"u8, MethodToggleDistrictAlarm, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "district_id\0"u8,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "enabled\0"u8);

        RegisterMethod(&className, "toggle_additive_diesel\0"u8, MethodToggleAdditiveDiesel, false, GdConstants.VariantNil, GdConstants.ArgMetaNone,
            GdConstants.VariantBool, GdConstants.ArgMetaNone, "enabled\0"u8);

        RegisterMethod(&className, "get_tick\0"u8, MethodGetTick, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_speed\0"u8, MethodGetSpeed, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_day_number\0"u8, MethodGetDayNumber, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_shift_phase\0"u8, MethodGetShiftPhase, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_ambient_temp\0"u8, MethodGetAmbientTemp, true, GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble);
        RegisterMethod(&className, "get_alive_entities\0"u8, MethodGetAliveEntities, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_building_count\0"u8, MethodGetBuildingCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_citizen_count\0"u8, MethodGetCitizenCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_active_chunk_count\0"u8, MethodGetActiveChunkCount, true, GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64);
        RegisterMethod(&className, "get_interpolation_alpha\0"u8, MethodGetInterpolationAlpha, true, GdConstants.VariantFloat, GdConstants.ArgMetaRealIsDouble);
        RegisterMethod(&className, "get_state_hash_hex\0"u8, MethodGetStateHashHex, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_platform_name\0"u8, MethodGetPlatformName, true, GdConstants.VariantString, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_building_multimesh_buffer\0"u8, MethodGetBuildingMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);
        RegisterMethod(&className, "get_citizen_multimesh_buffer\0"u8, MethodGetCitizenMultiMeshBuffer, true, GdConstants.VariantPackedFloat32Array, GdConstants.ArgMetaNone);

        RegisterMethod(&className, "get_overlay_rgba8\0"u8, MethodGetOverlayRgba8, true, GdConstants.VariantPackedByteArray, GdConstants.ArgMetaNone,
            GdConstants.VariantInt, GdConstants.ArgMetaIntIsInt64, "overlay_mode\0"u8,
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

            case MethodGetTick:
                GdApi.SetReturnInt(rReturn, state.World.Clock.Tick);
                break;
            case MethodGetSpeed:
                GdApi.SetReturnInt(rReturn, (long)state.World.Clock.Speed);
                break;
            case MethodGetDayNumber:
                GdApi.SetReturnInt(rReturn, state.World.Clock.DayNumber);
                break;
            case MethodGetShiftPhase:
                GdApi.SetReturnInt(rReturn, (long)state.World.Clock.CurrentShift);
                break;
            case MethodGetAmbientTemp:
                GdApi.SetReturnFloat(rReturn, state.World.AmbientTempC);
                break;
            case MethodGetAliveEntities:
                GdApi.SetReturnInt(rReturn, state.World.Entities.AliveCount);
                break;
            case MethodGetBuildingCount:
                GdApi.SetReturnInt(rReturn, state.World.Buildings.Count);
                break;
            case MethodGetCitizenCount:
                GdApi.SetReturnInt(rReturn, state.World.Citizens.Count);
                break;
            case MethodGetActiveChunkCount:
                GdApi.SetReturnInt(rReturn, state.World.Chunks.ChunkCount);
                break;
            case MethodGetInterpolationAlpha:
                GdApi.SetReturnFloat(rReturn, state.World.Clock.InterpolationAlpha);
                break;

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
            case MethodToggleDistrictAlarm:
                state.World.EnqueueCommand(SimCommand.SetDistrictAlarm((int)(*(long*)args[0]), (*(byte*)args[1]) != 0));
                state.World.StepRealTime(0.0);
                break;
            case MethodToggleAdditiveDiesel:
                state.World.SetDistrictAdditiveDiesel(-1, (*(byte*)args[0]) != 0);
                break;

            case MethodGetTick: *(long*)rRet = state.World.Clock.Tick; break;
            case MethodGetSpeed: *(long*)rRet = (long)state.World.Clock.Speed; break;
            case MethodGetDayNumber: *(long*)rRet = state.World.Clock.DayNumber; break;
            case MethodGetShiftPhase: *(long*)rRet = (long)state.World.Clock.CurrentShift; break;
            case MethodGetAmbientTemp: *(double*)rRet = state.World.AmbientTempC; break;
            case MethodGetAliveEntities: *(long*)rRet = state.World.Entities.AliveCount; break;
            case MethodGetBuildingCount: *(long*)rRet = state.World.Buildings.Count; break;
            case MethodGetCitizenCount: *(long*)rRet = state.World.Citizens.Count; break;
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
            case MethodGetBuildingMultiMeshBuffer:
                FillBuildingMultiMesh(state, (GdPackedFloat32Array*)rRet);
                break;
            case MethodGetCitizenMultiMeshBuffer:
                FillCitizenMultiMesh(state, (GdPackedFloat32Array*)rRet);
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
            if (ri.VisualKind >= (byte)VisualKind.CitizenWorker)
            {
                continue;
            }

            bool alarm = written < buildings.Length && (buildings[written].Flags & BuildingFlags.UnderLocalAlarm) != 0;
            bool additive = written < buildings.Length && (buildings[written].Flags & BuildingFlags.UsesAdditiveDiesel) != 0;

            (float sx, float sy, float sz, float r, float g, float b) = (VisualKind)ri.VisualKind switch
            {
                VisualKind.BuildingBoiler => additive
                    ? (3.6f, 5.4f, 3.6f, 0.247f, 0.820f, 0.910f) // #3FD1E8 Additive cyan
                    : (3.6f, 5.4f, 3.6f, 0.949f, 0.624f, 0.239f), // #F29F3D Boiler amber
                VisualKind.BuildingHousing => (4.2f, 4.0f, 2.8f, 0.290f, 0.314f, 0.337f), // #4A5056 Concrete
                VisualKind.BuildingRefinery => additive
                    ? (4.4f, 4.6f, 3.4f, 0.114f, 0.557f, 0.659f) // #1D8EA8 Chemical blue
                    : (4.4f, 4.6f, 3.4f, 0.361f, 0.231f, 0.157f), // #5C3B28 Oil rust
                VisualKind.BuildingGreenhouse => (4.0f, 2.4f, 3.2f, 0.427f, 0.565f, 0.514f), // Muted industrial glass
                VisualKind.BuildingHospital => (3.8f, 3.2f, 3.2f, 0.720f, 0.760f, 0.790f), // Light concrete
                VisualKind.BuildingRadar => (2.0f, 7.2f, 2.0f, 0.247f, 0.820f, 0.910f), // #3FD1E8 Radar accent
                VisualKind.BuildingBunker => (2.8f, 1.8f, 2.8f, 0.169f, 0.188f, 0.212f), // #2B3036 Lead steel
                _ => (3.0f, 3.0f, 3.0f, 0.290f, 0.314f, 0.337f),
            };

            if (alarm)
            {
                r = 0.851f; g = 0.220f; b = 0.161f; // #D93829 Alarm red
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
            if (ri.VisualKind < (byte)VisualKind.CitizenWorker)
            {
                continue;
            }

            float px = ri.PrevX + ((ri.CurrX - ri.PrevX) * alpha);
            float pz = ri.PrevY + ((ri.CurrY - ri.PrevY) * alpha);

            // Diorama scale: ~1.6x oversized silhouettes for crisp visibility at tactical/district zoom (docs/10).
            (float r, float g, float b) = (VisualKind)ri.VisualKind switch
            {
                VisualKind.CitizenWorker => (0.76f, 0.62f, 0.32f),   // Ochre helmet
                VisualKind.CitizenEngineer => (0.247f, 0.820f, 0.910f), // #3FD1E8 Cyan tech
                VisualKind.CitizenDriver => (0.949f, 0.624f, 0.239f),   // #F29F3D Amber headlight
                VisualKind.CitizenSoldier => (0.29f, 0.36f, 0.30f),     // Steel olive coat
                _ => (0.75f, 0.75f, 0.75f),
            };

            if (ri.StateColorCode == 3)
            {
                r = 0.851f; g = 0.220f; b = 0.161f; // #D93829 Hypothermia/Militia alert
            }

            WriteTransformAndColor(dst + (written * 16), px, 0.72f, pz, 1.35f, 1.60f, 1.35f, 0f, r, g, b, 1f);
            written++;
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
            // F1: Thermal Heatmap (-55C deep blue -> +30C boiler amber)
            for (int y = 0; y < height; y++)
            {
                int ty = minTileY + y;
                int row = y * width * 4;
                for (int x = 0; x < width; x++)
                {
                    int tx = minTileX + x;
                    float temp = world.Chunks.GetTemperatureAt(tx, ty, ambient);
                    int idx = row + (x * 4);
                    WriteThermalColor(temp, ambient, dst + idx);
                }
            }
            return;
        }

        if (overlayMode == 2)
        {
            // F2: Diesel & Gelification network (#F29F3D common, #B8E6FF gelified <= -40C, #3FD1E8 additive)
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

            const int supplyRadiusSq = 100; // 10-tile supply ring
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
                        dst[idx] = 24;
                        dst[idx + 1] = 34;
                        dst[idx + 2] = 46;
                        dst[idx + 3] = 95;
                    }
                    else if (additive)
                    {
                        dst[idx] = 63;   // #3FD1E8 Additive cyan
                        dst[idx + 1] = 209;
                        dst[idx + 2] = 232;
                        dst[idx + 3] = 225;
                    }
                    else if (gelifiedWeather)
                    {
                        bool stripe = ((tx + ty) & 1) == 0;
                        dst[idx] = stripe ? (byte)184 : (byte)120; // #B8E6FF Gelified frost
                        dst[idx + 1] = stripe ? (byte)230 : (byte)176;
                        dst[idx + 2] = 255;
                        dst[idx + 3] = 235;
                    }
                    else
                    {
                        dst[idx] = 242;  // #F29F3D Common diesel amber
                        dst[idx + 1] = 159;
                        dst[idx + 2] = 61;
                        dst[idx + 3] = 215;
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
        float t = (temp + 55f) / 85f; // -55C -> 0, +30C -> 1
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
