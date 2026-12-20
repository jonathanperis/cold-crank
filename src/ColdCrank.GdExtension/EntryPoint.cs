using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace ColdCrank.GdExtension;

public static unsafe class EntryPoint
{
    [UnmanagedCallersOnly(EntryPoint = "coldcrank_gdextension_init", CallConvs = new[] { typeof(CallConvCdecl) })]
    public static byte Init(nint getProcAddress, nint library, void* initialization)
    {
        if (initialization == null || !GdApi.Load(getProcAddress, library))
        {
            return 0;
        }

        GdInitialization* init = (GdInitialization*)initialization;
        init->MinimumInitializationLevel = GdConstants.InitLevelScene;
        init->Userdata = null;
        init->Initialize = &OnInitialize;
        init->Deinitialize = &OnDeinitialize;
        return 1;
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void OnInitialize(void* userdata, int level)
    {
        if (level == GdConstants.InitLevelScene)
        {
            SimBridgeNode.RegisterClass();
        }
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]
    private static void OnDeinitialize(void* userdata, int level)
    {
        if (level == GdConstants.InitLevelScene)
        {
            SimBridgeNode.UnregisterClass();
        }
    }
}
