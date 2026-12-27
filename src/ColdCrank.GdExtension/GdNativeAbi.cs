using System.Runtime.InteropServices;

namespace ColdCrank.GdExtension;

internal static class GdConstants
{
    public const int InitLevelCore = 0;
    public const int InitLevelServers = 1;
    public const int InitLevelScene = 2;
    public const int InitLevelEditor = 3;

    public const int VariantNil = 0;
    public const int VariantBool = 1;
    public const int VariantInt = 2;
    public const int VariantFloat = 3;
    public const int VariantString = 4;
    public const int VariantStringName = 21;
    public const int VariantPackedByteArray = 29;
    public const int VariantPackedFloat32Array = 32;

    public const uint MethodFlagNormal = 1;
    public const int CallOk = 0;
    public const int CallErrorInvalidMethod = 1;
    public const int CallErrorInvalidArgument = 2;
    public const int CallErrorTooManyArguments = 3;
    public const int CallErrorTooFewArguments = 4;
    public const int CallErrorInstanceIsNull = 5;

    public const int ArgMetaNone = 0;
    public const int ArgMetaIntIsInt64 = 4;
    public const int ArgMetaRealIsDouble = 10;

    public const uint PropertyHintNone = 0;
    public const uint PropertyUsageDefault = 6;

    // Godot 4.3–4.7 builtin method hashes verified against Godot 4.7.2 extension_api.json.
    public const long PackedArrayResizeHash = 848867239L;
    public const long PackedArraySizeHash = 3173160232L;
}

[StructLayout(LayoutKind.Sequential)]
internal struct GdVariant
{
    public ulong _0;
    public ulong _1;
    public ulong _2;
}

[StructLayout(LayoutKind.Sequential)]
internal struct GdStringName
{
    public ulong _0;
}

[StructLayout(LayoutKind.Sequential)]
internal struct GdString
{
    public ulong _0;
}

[StructLayout(LayoutKind.Sequential)]
internal struct GdPackedByteArray
{
    public ulong _0;
    public ulong _1;
}

[StructLayout(LayoutKind.Sequential)]
internal struct GdPackedFloat32Array
{
    public ulong _0;
    public ulong _1;
}

[StructLayout(LayoutKind.Sequential)]
internal struct GdCallError
{
    public int Error;
    public int Argument;
    public int Expected;
}

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct GdPropertyInfo
{
    public int Type;
    public void* Name;
    public void* ClassName;
    public uint Hint;
    public void* HintString;
    public uint Usage;
}

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct GdClassCreationInfo3
{
    public byte IsVirtual;
    public byte IsAbstract;
    public byte IsExposed;
    public byte IsRuntime;
    public void* SetFunc;
    public void* GetFunc;
    public void* GetPropertyListFunc;
    public void* FreePropertyListFunc;
    public void* PropertyCanRevertFunc;
    public void* PropertyGetRevertFunc;
    public void* ValidatePropertyFunc;
    public void* NotificationFunc;
    public void* ToStringFunc;
    public void* ReferenceFunc;
    public void* UnreferenceFunc;
    public delegate* unmanaged[Cdecl]<void*, void*> CreateInstanceFunc;
    public delegate* unmanaged[Cdecl]<void*, void*, void> FreeInstanceFunc;
    public void* RecreateInstanceFunc;
    public void* GetVirtualFunc;
    public void* GetVirtualCallDataFunc;
    public void* CallVirtualWithDataFunc;
    public void* GetRidFunc;
    public void* ClassUserdata;
}

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct GdClassMethodInfo
{
    public void* Name;
    public void* MethodUserdata;
    public delegate* unmanaged[Cdecl]<void*, void*, void**, long, GdVariant*, GdCallError*, void> CallFunc;
    public delegate* unmanaged[Cdecl]<void*, void*, void**, void*, void> PtrCallFunc;
    public uint MethodFlags;
    public byte HasReturnValue;
    public GdPropertyInfo* ReturnValueInfo;
    public int ReturnValueMetadata;
    public uint ArgumentCount;
    public GdPropertyInfo* ArgumentsInfo;
    public int* ArgumentsMetadata;
    public uint DefaultArgumentCount;
    public void** DefaultArguments;
}

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct GdInitialization
{
    public int MinimumInitializationLevel;
    public void* Userdata;
    public delegate* unmanaged[Cdecl]<void*, int, void> Initialize;
    public delegate* unmanaged[Cdecl]<void*, int, void> Deinitialize;
}

internal static unsafe class GdApi
{
    public static void* Library;

    public static delegate* unmanaged[Cdecl]<void*, void*, void*, GdClassCreationInfo3*, void> ClassdbRegisterExtensionClass3;
    public static delegate* unmanaged[Cdecl]<void*, void*, void> ClassdbUnregisterExtensionClass;
    public static delegate* unmanaged[Cdecl]<void*, void*, GdClassMethodInfo*, void> ClassdbRegisterExtensionClassMethod;
    public static delegate* unmanaged[Cdecl]<void*, void*> ClassdbConstructObject;
    public static delegate* unmanaged[Cdecl]<void*, void*, void*, void> ObjectSetInstance;
    public static delegate* unmanaged[Cdecl]<void*, void*, void*, void*, void> ObjectSetInstanceBinding;
    public static delegate* unmanaged[Cdecl]<byte*, byte*, byte*, int, byte, void> PrintError;

    public static delegate* unmanaged[Cdecl]<void*, byte*, void> StringNameNewWithUtf8Chars;
    public static delegate* unmanaged[Cdecl]<void*, byte*, void> StringNewWithUtf8Chars;
    public static delegate* unmanaged[Cdecl]<void*, byte*, long, void> StringNewWithUtf8CharsAndLen;

    public static delegate* unmanaged[Cdecl]<GdVariant*, void> VariantNewNil;
    public static delegate* unmanaged[Cdecl]<GdVariant*, void> VariantDestroy;
    public static delegate* unmanaged[Cdecl]<GdVariant*, int> VariantGetType;

    public static delegate* unmanaged[Cdecl]<GdVariant*, void*, void> VariantFromBool;
    public static delegate* unmanaged[Cdecl]<GdVariant*, void*, void> VariantFromInt;
    public static delegate* unmanaged[Cdecl]<GdVariant*, void*, void> VariantFromFloat;
    public static delegate* unmanaged[Cdecl]<GdVariant*, void*, void> VariantFromString;
    public static delegate* unmanaged[Cdecl]<GdVariant*, void*, void> VariantFromPackedByteArray;
    public static delegate* unmanaged[Cdecl]<GdVariant*, void*, void> VariantFromPackedFloat32Array;

    public static delegate* unmanaged[Cdecl]<void*, GdVariant*, void> BoolFromVariant;
    public static delegate* unmanaged[Cdecl]<void*, GdVariant*, void> IntFromVariant;
    public static delegate* unmanaged[Cdecl]<void*, GdVariant*, void> FloatFromVariant;
    public static delegate* unmanaged[Cdecl]<void*, GdVariant*, void> PackedByteArrayFromVariant;

    public static delegate* unmanaged[Cdecl]<void*, void**, void> PackedByteArrayCtor;
    public static delegate* unmanaged[Cdecl]<void*, void**, void> PackedFloat32ArrayCtor;

    public static delegate* unmanaged[Cdecl]<void*, void> StringNameDtor;
    public static delegate* unmanaged[Cdecl]<void*, void> StringDtor;
    public static delegate* unmanaged[Cdecl]<void*, void> PackedByteArrayDtor;
    public static delegate* unmanaged[Cdecl]<void*, void> PackedFloat32ArrayDtor;

    public static delegate* unmanaged[Cdecl]<void*, void**, void*, int, void> PackedByteArrayResize;
    public static delegate* unmanaged[Cdecl]<void*, void**, void*, int, void> PackedByteArraySize;
    public static delegate* unmanaged[Cdecl]<void*, void**, void*, int, void> PackedFloat32ArrayResize;

    public static delegate* unmanaged[Cdecl]<void*, long, byte*> PackedByteArrayIndex;
    public static delegate* unmanaged[Cdecl]<void*, long, byte*> PackedByteArrayIndexConst;
    public static delegate* unmanaged[Cdecl]<void*, long, float*> PackedFloat32ArrayIndex;

    public static bool Load(nint getProcAddressPtr, nint libraryPtr)
    {
        if (getProcAddressPtr == 0 || libraryPtr == 0)
        {
            return false;
        }

        Library = (void*)libraryPtr;
        delegate* unmanaged[Cdecl]<byte*, void*> getProc = (delegate* unmanaged[Cdecl]<byte*, void*>)getProcAddressPtr;

        ClassdbRegisterExtensionClass3 = (delegate* unmanaged[Cdecl]<void*, void*, void*, GdClassCreationInfo3*, void>)Proc(getProc, "classdb_register_extension_class3\0"u8);
        ClassdbUnregisterExtensionClass = (delegate* unmanaged[Cdecl]<void*, void*, void>)Proc(getProc, "classdb_unregister_extension_class\0"u8);
        ClassdbRegisterExtensionClassMethod = (delegate* unmanaged[Cdecl]<void*, void*, GdClassMethodInfo*, void>)Proc(getProc, "classdb_register_extension_class_method\0"u8);
        // Prefer classdb_construct_object2 (Godot 4.4+) and fall back to classdb_construct_object for 4.3 compatibility.
        ClassdbConstructObject = (delegate* unmanaged[Cdecl]<void*, void*>)Proc(getProc, "classdb_construct_object2\0"u8);
        if (ClassdbConstructObject == null)
        {
            ClassdbConstructObject = (delegate* unmanaged[Cdecl]<void*, void*>)Proc(getProc, "classdb_construct_object\0"u8);
        }
        ObjectSetInstance = (delegate* unmanaged[Cdecl]<void*, void*, void*, void>)Proc(getProc, "object_set_instance\0"u8);
        ObjectSetInstanceBinding = (delegate* unmanaged[Cdecl]<void*, void*, void*, void*, void>)Proc(getProc, "object_set_instance_binding\0"u8);
        PrintError = (delegate* unmanaged[Cdecl]<byte*, byte*, byte*, int, byte, void>)Proc(getProc, "print_error\0"u8);

        StringNameNewWithUtf8Chars = (delegate* unmanaged[Cdecl]<void*, byte*, void>)Proc(getProc, "string_name_new_with_utf8_chars\0"u8);
        StringNewWithUtf8Chars = (delegate* unmanaged[Cdecl]<void*, byte*, void>)Proc(getProc, "string_new_with_utf8_chars\0"u8);
        StringNewWithUtf8CharsAndLen = (delegate* unmanaged[Cdecl]<void*, byte*, long, void>)Proc(getProc, "string_new_with_utf8_chars_and_len\0"u8);

        VariantNewNil = (delegate* unmanaged[Cdecl]<GdVariant*, void>)Proc(getProc, "variant_new_nil\0"u8);
        VariantDestroy = (delegate* unmanaged[Cdecl]<GdVariant*, void>)Proc(getProc, "variant_destroy\0"u8);
        VariantGetType = (delegate* unmanaged[Cdecl]<GdVariant*, int>)Proc(getProc, "variant_get_type\0"u8);

        var getVarFrom = (delegate* unmanaged[Cdecl]<int, delegate* unmanaged[Cdecl]<GdVariant*, void*, void>>)Proc(getProc, "get_variant_from_type_constructor\0"u8);
        var getVarTo = (delegate* unmanaged[Cdecl]<int, delegate* unmanaged[Cdecl]<void*, GdVariant*, void>>)Proc(getProc, "get_variant_to_type_constructor\0"u8);
        var getPtrCtor = (delegate* unmanaged[Cdecl]<int, int, delegate* unmanaged[Cdecl]<void*, void**, void>>)Proc(getProc, "variant_get_ptr_constructor\0"u8);
        var getPtrDtor = (delegate* unmanaged[Cdecl]<int, delegate* unmanaged[Cdecl]<void*, void>>)Proc(getProc, "variant_get_ptr_destructor\0"u8);
        var getBuiltin = (delegate* unmanaged[Cdecl]<int, void*, long, delegate* unmanaged[Cdecl]<void*, void**, void*, int, void>>)Proc(getProc, "variant_get_ptr_builtin_method\0"u8);

        if (getVarFrom == null || getVarTo == null || getPtrCtor == null || getPtrDtor == null || getBuiltin == null
            || StringNameNewWithUtf8Chars == null || (StringNewWithUtf8Chars == null && StringNewWithUtf8CharsAndLen == null)
            || VariantNewNil == null || VariantDestroy == null || VariantGetType == null
            || ClassdbRegisterExtensionClass3 == null || ClassdbUnregisterExtensionClass == null
            || ClassdbRegisterExtensionClassMethod == null || ClassdbConstructObject == null || ObjectSetInstance == null)
        {
            ClearLoadedPointers();
            return false;
        }

        VariantFromBool = getVarFrom(GdConstants.VariantBool);
        VariantFromInt = getVarFrom(GdConstants.VariantInt);
        VariantFromFloat = getVarFrom(GdConstants.VariantFloat);
        VariantFromString = getVarFrom(GdConstants.VariantString);
        VariantFromPackedByteArray = getVarFrom(GdConstants.VariantPackedByteArray);
        VariantFromPackedFloat32Array = getVarFrom(GdConstants.VariantPackedFloat32Array);

        BoolFromVariant = getVarTo(GdConstants.VariantBool);
        IntFromVariant = getVarTo(GdConstants.VariantInt);
        FloatFromVariant = getVarTo(GdConstants.VariantFloat);
        PackedByteArrayFromVariant = getVarTo(GdConstants.VariantPackedByteArray);

        PackedByteArrayCtor = getPtrCtor(GdConstants.VariantPackedByteArray, 0);
        PackedFloat32ArrayCtor = getPtrCtor(GdConstants.VariantPackedFloat32Array, 0);

        StringNameDtor = getPtrDtor(GdConstants.VariantStringName);
        StringDtor = getPtrDtor(GdConstants.VariantString);
        PackedByteArrayDtor = getPtrDtor(GdConstants.VariantPackedByteArray);
        PackedFloat32ArrayDtor = getPtrDtor(GdConstants.VariantPackedFloat32Array);

        if (StringNameDtor == null || StringDtor == null || PackedByteArrayDtor == null || PackedFloat32ArrayDtor == null
            || PackedByteArrayCtor == null || PackedFloat32ArrayCtor == null
            || VariantFromBool == null || VariantFromInt == null || VariantFromFloat == null || VariantFromString == null
            || VariantFromPackedByteArray == null || VariantFromPackedFloat32Array == null
            || BoolFromVariant == null || IntFromVariant == null || FloatFromVariant == null || PackedByteArrayFromVariant == null)
        {
            ClearLoadedPointers();
            return false;
        }

        GdStringName resizeName = default;
        NewStringName(&resizeName, "resize\0"u8);
        PackedByteArrayResize = getBuiltin(GdConstants.VariantPackedByteArray, &resizeName, GdConstants.PackedArrayResizeHash);
        PackedFloat32ArrayResize = getBuiltin(GdConstants.VariantPackedFloat32Array, &resizeName, GdConstants.PackedArrayResizeHash);
        DestroyStringName(&resizeName);

        GdStringName sizeName = default;
        NewStringName(&sizeName, "size\0"u8);
        PackedByteArraySize = getBuiltin(GdConstants.VariantPackedByteArray, &sizeName, GdConstants.PackedArraySizeHash);
        DestroyStringName(&sizeName);

        PackedByteArrayIndex = (delegate* unmanaged[Cdecl]<void*, long, byte*>)Proc(getProc, "packed_byte_array_operator_index\0"u8);
        PackedByteArrayIndexConst = (delegate* unmanaged[Cdecl]<void*, long, byte*>)Proc(getProc, "packed_byte_array_operator_index_const\0"u8);
        PackedFloat32ArrayIndex = (delegate* unmanaged[Cdecl]<void*, long, float*>)Proc(getProc, "packed_float32_array_operator_index\0"u8);

        bool ok = PackedByteArrayResize != null
            && PackedByteArraySize != null
            && PackedFloat32ArrayResize != null
            && PackedByteArrayIndex != null
            && PackedByteArrayIndexConst != null
            && PackedFloat32ArrayIndex != null;
        if (!ok)
        {
            ClearLoadedPointers();
        }
        return ok;
    }

    internal static void ClearLoadedPointers()
    {
        Library = null;
        PrintError = null;
        StringNameNewWithUtf8Chars = null;
        StringNewWithUtf8Chars = null;
        StringNewWithUtf8CharsAndLen = null;
        StringNameDtor = null;
        StringDtor = null;
        VariantNewNil = null;
        VariantDestroy = null;
        VariantGetType = null;
        VariantFromBool = null;
        VariantFromInt = null;
        VariantFromFloat = null;
        VariantFromString = null;
        VariantFromPackedByteArray = null;
        VariantFromPackedFloat32Array = null;
        BoolFromVariant = null;
        IntFromVariant = null;
        FloatFromVariant = null;
        PackedByteArrayFromVariant = null;
        PackedByteArrayCtor = null;
        PackedByteArrayDtor = null;
        PackedFloat32ArrayCtor = null;
        PackedFloat32ArrayDtor = null;
        PackedByteArrayResize = null;
        PackedByteArraySize = null;
        PackedFloat32ArrayResize = null;
        PackedByteArrayIndex = null;
        PackedByteArrayIndexConst = null;
        PackedFloat32ArrayIndex = null;
        ClassdbRegisterExtensionClass3 = null;
        ClassdbRegisterExtensionClassMethod = null;
        ClassdbUnregisterExtensionClass = null;
        ClassdbConstructObject = null;
        ObjectSetInstance = null;
        ObjectSetInstanceBinding = null;
    }

    private static void* Proc(delegate* unmanaged[Cdecl]<byte*, void*> getProc, ReadOnlySpan<byte> utf8NullTerm)
    {
        fixed (byte* p = utf8NullTerm)
        {
            return getProc(p);
        }
    }

    public static void NewStringName(GdStringName* dest, ReadOnlySpan<byte> utf8NullTerm)
    {
        if (dest == null || StringNameNewWithUtf8Chars == null) return;
        fixed (byte* p = utf8NullTerm)
        {
            StringNameNewWithUtf8Chars(dest, p);
        }
    }

    public static void LogErrorLiteral(ReadOnlySpan<byte> asciiNullTerm)
    {
        if (PrintError == null) return;
        try
        {
            fixed (byte* pMsg = asciiNullTerm)
            fixed (byte* pFn = "ColdCrankSimBridge\0"u8)
            fixed (byte* pFile = "SimBridgeNode.cs\0"u8)
            {
                PrintError(pMsg, pFn, pFile, 0, 1);
            }
        }
        catch
        {
        }
    }

    public static void LogErrorSafeException(ReadOnlySpan<byte> fallbackAsciiNullTerm, Exception ex)
    {
        if (PrintError == null) return;
        try
        {
            string safe = $"{ex.GetType().Name}: {ex.Message}";
            LogErrorSafe(safe, fallbackAsciiNullTerm);
        }
        catch
        {
            LogErrorLiteral(fallbackAsciiNullTerm);
        }
    }

    public static void LogErrorSafe(string? message, ReadOnlySpan<byte> fallbackAsciiNullTerm)
    {
        if (PrintError == null) return;
        try
        {
            string safe = (message ?? "unknown error").Replace('\0', ' ');
            int n = System.Text.Encoding.UTF8.GetByteCount(safe);
            byte[] buf = new byte[n + 1];
            System.Text.Encoding.UTF8.GetBytes(safe, buf);
            buf[n] = 0;
            fixed (byte* pMsg = buf)
            fixed (byte* pFn = "ColdCrankSimBridge\0"u8)
            fixed (byte* pFile = "SimBridgeNode.cs\0"u8)
            {
                PrintError(pMsg, pFn, pFile, 0, 1);
            }
        }
        catch
        {
            // Zero-alloc ASCII literal fallback so no exception can ever escape [UnmanagedCallersOnly].
            try
            {
                fixed (byte* pMsg = fallbackAsciiNullTerm)
                fixed (byte* pFn = "ColdCrankSimBridge\0"u8)
                fixed (byte* pFile = "SimBridgeNode.cs\0"u8)
                {
                    PrintError(pMsg, pFn, pFile, 0, 1);
                }
            }
            catch
            {
            }
        }
    }

    public static void NewString(GdString* dest, ReadOnlySpan<byte> utf8NullTerm)
    {
        if (dest == null || (StringNewWithUtf8CharsAndLen == null && StringNewWithUtf8Chars == null)) return;
        fixed (byte* p = utf8NullTerm)
        {
            if (StringNewWithUtf8CharsAndLen != null)
            {
                long len = utf8NullTerm.Length > 0 && utf8NullTerm[^1] == 0 ? utf8NullTerm.Length - 1 : utf8NullTerm.Length;
                StringNewWithUtf8CharsAndLen(dest, p, len);
            }
            else
            {
                StringNewWithUtf8Chars(dest, p);
            }
        }
    }

    public static void DestroyStringName(GdStringName* value)
    {
        if (value != null && StringNameDtor != null) StringNameDtor(value);
    }

    public static void DestroyString(GdString* value)
    {
        if (value != null && StringDtor != null) StringDtor(value);
    }

    public static bool ResizePackedByte(GdPackedByteArray* arr, long count)
    {
        if (arr == null || count < 0 || count > 256L * 1024L * 1024L) return false;
        long sizeArg = count;
        void* arg0 = &sizeArg;
        long ret = 0;
        PackedByteArrayResize(arr, &arg0, &ret, 1);
        return ret == 0;
    }

    public static bool ResizePackedFloat32(GdPackedFloat32Array* arr, long count)
    {
        if (arr == null || count < 0 || count > 64L * 1024L * 1024L) return false;
        long sizeArg = count;
        void* arg0 = &sizeArg;
        long ret = 0;
        PackedFloat32ArrayResize(arr, &arg0, &ret, 1);
        return ret == 0;
    }

    public static void SetReturnNil(GdVariant* rReturn)
    {
        if (rReturn == null) return;
        VariantDestroy(rReturn);
        VariantNewNil(rReturn);
    }

    public static void SetReturnBool(GdVariant* rReturn, bool value)
    {
        if (rReturn == null) return;
        VariantDestroy(rReturn);
        byte v = value ? (byte)1 : (byte)0;
        VariantFromBool(rReturn, &v);
    }

    public static void SetReturnInt(GdVariant* rReturn, long value)
    {
        if (rReturn == null) return;
        VariantDestroy(rReturn);
        long v = value;
        VariantFromInt(rReturn, &v);
    }

    public static void SetReturnFloat(GdVariant* rReturn, double value)
    {
        if (rReturn == null) return;
        VariantDestroy(rReturn);
        double v = value;
        VariantFromFloat(rReturn, &v);
    }

    public static void SetReturnStringUtf8(GdVariant* rReturn, ReadOnlySpan<byte> utf8NullTerm)
    {
        if (rReturn == null) return;
        VariantDestroy(rReturn);
        GdString str = default;
        NewString(&str, utf8NullTerm);
        VariantFromString(rReturn, &str);
        DestroyString(&str);
    }

    public static void SetReturnStringPtrUtf8(GdString* rRet, ReadOnlySpan<byte> utf8NullTerm)
    {
        if (rRet == null) return;
        DestroyString(rRet);
        NewString(rRet, utf8NullTerm);
    }

    public static void SetReturnManagedString(GdVariant* rReturn, string? value)
    {
        string safe = value ?? string.Empty;
        int byteLen = System.Text.Encoding.UTF8.GetByteCount(safe);
        if (byteLen < 512)
        {
            Span<byte> buf = stackalloc byte[byteLen + 1];
            System.Text.Encoding.UTF8.GetBytes(safe, buf);
            buf[byteLen] = 0;
            SetReturnStringUtf8(rReturn, buf);
            return;
        }

        byte[] heap = new byte[byteLen + 1];
        System.Text.Encoding.UTF8.GetBytes(safe, heap);
        heap[byteLen] = 0;
        SetReturnStringUtf8(rReturn, heap);
    }

    public static void SetReturnManagedStringPtr(GdString* rRet, string? value)
    {
        if (rRet == null) return;
        string safe = value ?? string.Empty;
        int byteLen = System.Text.Encoding.UTF8.GetByteCount(safe);
        if (byteLen < 512)
        {
            Span<byte> buf = stackalloc byte[byteLen + 1];
            System.Text.Encoding.UTF8.GetBytes(safe, buf);
            buf[byteLen] = 0;
            SetReturnStringPtrUtf8(rRet, buf);
            return;
        }

        byte[] heap = new byte[byteLen + 1];
        System.Text.Encoding.UTF8.GetBytes(safe, heap);
        heap[byteLen] = 0;
        SetReturnStringPtrUtf8(rRet, heap);
    }

    public static bool TryReadVariantInt(void* argPtr, out long value)
    {
        value = 0;
        if (argPtr == null) return false;
        int t = VariantGetType((GdVariant*)argPtr);
        if (t == GdConstants.VariantInt)
        {
            long v = 0;
            IntFromVariant(&v, (GdVariant*)argPtr);
            value = v;
            return true;
        }
        return false;
    }

    public static bool TryReadVariantFloat(void* argPtr, out double value)
    {
        value = 0;
        if (argPtr == null) return false;
        int t = VariantGetType((GdVariant*)argPtr);
        if (t == GdConstants.VariantFloat)
        {
            double v = 0;
            FloatFromVariant(&v, (GdVariant*)argPtr);
            value = v;
            return true;
        }
        if (t == GdConstants.VariantInt)
        {
            long lv = 0;
            IntFromVariant(&lv, (GdVariant*)argPtr);
            value = lv;
            return true;
        }
        return false;
    }

    public static bool TryReadVariantBool(void* argPtr, out bool value)
    {
        value = false;
        if (argPtr == null) return false;
        int t = VariantGetType((GdVariant*)argPtr);
        if (t == GdConstants.VariantBool)
        {
            byte v = 0;
            BoolFromVariant(&v, (GdVariant*)argPtr);
            value = v != 0;
            return true;
        }
        return false;
    }

    public static bool TryReadVariantPackedByteArray(void* argPtr, out byte[] bytes, long maxBytes = 16L * 1024L * 1024L)
    {
        bytes = [];
        if (argPtr == null || maxBytes <= 0 || maxBytes > int.MaxValue) return false;
        if (VariantGetType((GdVariant*)argPtr) != GdConstants.VariantPackedByteArray) return false;
        GdPackedByteArray temp = default;
        PackedByteArrayFromVariant(&temp, (GdVariant*)argPtr);
        try
        {
            long len = GetPackedByteArraySize(&temp);
            if (len < 0 || len > maxBytes)
            {
                return false;
            }
            bytes = ReadManagedBytesFromPackedWithLen(&temp, len);
            return true;
        }
        finally
        {
            PackedByteArrayDtor(&temp);
        }
    }

    public static long ReadVariantInt(void* argPtr)
    {
        return TryReadVariantInt(argPtr, out long v) ? v : 0;
    }

    public static double ReadVariantFloat(void* argPtr)
    {
        return TryReadVariantFloat(argPtr, out double v) ? v : 0.0;
    }

    public static bool ReadVariantBool(void* argPtr)
    {
        return TryReadVariantBool(argPtr, out bool v) && v;
    }

    public static long GetPackedByteArraySize(GdPackedByteArray* arr)
    {
        if (arr == null) return 0;
        long ret = 0;
        PackedByteArraySize(arr, null, &ret, 0);
        return ret;
    }

    private static byte[] ReadManagedBytesFromPackedWithLen(GdPackedByteArray* arr, long len)
    {
        if (len <= 0) return [];
        byte* src = PackedByteArrayIndexConst(arr, 0);
        if (src == null) return [];
        byte[] copy = new byte[(int)len];
        fixed (byte* dst = copy)
        {
            Buffer.MemoryCopy(src, dst, len, len);
        }
        return copy;
    }

    public static byte[] ReadManagedBytesFromPacked(GdPackedByteArray* arr, long maxBytes = 16L * 1024L * 1024L)
    {
        if (arr == null || maxBytes <= 0 || maxBytes > int.MaxValue) return [];
        long len = GetPackedByteArraySize(arr);
        if (len <= 0 || len > maxBytes)
        {
            return [];
        }
        return ReadManagedBytesFromPackedWithLen(arr, len);
    }

    public static byte[] ReadVariantPackedByteArray(void* argPtr)
    {
        return TryReadVariantPackedByteArray(argPtr, out byte[] bytes) ? bytes : [];
    }
}
