using System.Runtime.InteropServices;

namespace ColdCrank.GdExtension.Platform;

/// <summary>
/// AOT-safe dynamic Steamworks bindings via NativeLibrary.TryLoad (zero link-time
/// libsteam_api dependency, zero Spacewar 480 shipping fallback).
/// Falls back cleanly to offline persistence when libsteam_api or a real AppID is absent.
/// </summary>
public sealed unsafe class SteamPlatformServices : IPlatformServices
{
    public static readonly SteamPlatformServices Instance = new();

    private readonly List<string> _unlocked = new();
    private readonly uint _appId;
    private readonly nint _libHandle;
    private readonly delegate* unmanaged[Cdecl]<byte> _apiInit;
    private readonly delegate* unmanaged[Cdecl]<void> _apiRunCallbacks;
    private readonly delegate* unmanaged[Cdecl]<void> _apiShutdown;
    private readonly delegate* unmanaged[Cdecl]<nint> _getUserStats;
    private readonly delegate* unmanaged[Cdecl]<nint, byte*, byte> _setAchievement;
    private readonly delegate* unmanaged[Cdecl]<nint, byte> _storeStats;
    private readonly delegate* unmanaged[Cdecl]<nint> _getRemoteStorage;
    private readonly bool _nativeActive;

    private SteamPlatformServices()
    {
        _appId = ReadConfiguredAppId();
        if (_appId == 0U || _appId == 480U)
        {
            return; // Never ship or initialize native Steamworks with missing/Spacewar 480 AppID.
        }

        string[] candidates = OperatingSystem.IsWindows()
            ? new[] { "steam_api64.dll", "steam_api.dll" }
            : OperatingSystem.IsMacOS()
                ? new[] { "libsteam_api.dylib" }
                : new[] { "libsteam_api.so" };

        for (int i = 0; i < candidates.Length; i++)
        {
            if (NativeLibrary.TryLoad(candidates[i], out _libHandle)) break;
        }
        if (_libHandle == 0) return;

        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_Init", out nint pInit))
            _apiInit = (delegate* unmanaged[Cdecl]<byte>)pInit;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_RunCallbacks", out nint pRun))
            _apiRunCallbacks = (delegate* unmanaged[Cdecl]<void>)pRun;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_Shutdown", out nint pShut))
            _apiShutdown = (delegate* unmanaged[Cdecl]<void>)pShut;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_SteamUserStats_v012", out nint pStats))
            _getUserStats = (delegate* unmanaged[Cdecl]<nint>)pStats;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_ISteamUserStats_SetAchievement", out nint pSetAch))
            _setAchievement = (delegate* unmanaged[Cdecl]<nint, byte*, byte>)pSetAch;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_ISteamUserStats_StoreStats", out nint pStore))
            _storeStats = (delegate* unmanaged[Cdecl]<nint, byte>)pStore;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_SteamRemoteStorage_v016", out nint pRs))
            _getRemoteStorage = (delegate* unmanaged[Cdecl]<nint>)pRs;

        if (_apiInit != null && _apiInit() != 0)
        {
            _nativeActive = true;
        }
    }

    public uint AppId => _appId;
    public bool HasRemoteStorage => _nativeActive && _getRemoteStorage != null && _getRemoteStorage() != 0;
    public string PlatformName => _nativeActive ? "SteamPlatformServices" : "NullPlatformServices";
    public bool IsSteamActive => _nativeActive;
    public string GetSaveDirectoryHint() => "user://saves/";

    public void RunCallbacks()
    {
        if (_nativeActive && _apiRunCallbacks != null) _apiRunCallbacks();
    }

    public void Shutdown()
    {
        if (_nativeActive && _apiShutdown != null) _apiShutdown();
    }

    public void UnlockAchievement(string achievementId)
    {
        if (string.IsNullOrEmpty(achievementId)) return;
        for (int i = 0; i < _unlocked.Count; i++)
        {
            if (string.Equals(_unlocked[i], achievementId, StringComparison.Ordinal)) return;
        }
        _unlocked.Add(achievementId);
        if (_nativeActive && _getUserStats != null && _setAchievement != null && _storeStats != null)
        {
            nint stats = _getUserStats();
            if (stats != 0)
            {
                byte[] utf8 = System.Text.Encoding.UTF8.GetBytes(achievementId + "\0");
                fixed (byte* p = utf8)
                {
                    _setAchievement(stats, p);
                }
                _storeStats(stats);
            }
        }
    }

    public string GetUnlockedAchievementsSummary()
    {
        string prefix = _nativeActive ? $"Steam({_appId}): " : "";
        if (_unlocked.Count == 0) return $"{prefix}0/6 unlocked";
        return $"{prefix}{_unlocked.Count}/6: {string.Join(", ", _unlocked)}";
    }

    public static uint ReadConfiguredAppId()
    {
        string? env = Environment.GetEnvironmentVariable("STEAM_APP_ID");
        if (!string.IsNullOrEmpty(env) && uint.TryParse(env, out uint parsed) && parsed > 0 && parsed != 480U)
        {
            return parsed;
        }
        try
        {
            if (File.Exists("steam_appid.txt"))
            {
                string txt = File.ReadAllText("steam_appid.txt").Trim();
                if (uint.TryParse(txt, out uint fileId) && fileId > 0 && fileId != 480U)
                {
                    return fileId;
                }
            }
        }
        catch
        {
            // Ignore unreadable working directory in sandboxed launches.
        }
        return 0U; // Zero = unset (never fall back to Spacewar 480!).
    }
}

internal static class PlatformResolver
{
    public static IPlatformServices SelectDefault()
    {
        string? flag = Environment.GetEnvironmentVariable("COLD_CRANK_STEAM_ENABLED");
        if (string.Equals(flag, "1", StringComparison.Ordinal))
        {
            uint appId = SteamPlatformServices.ReadConfiguredAppId();
            if (appId > 0U && SteamPlatformServices.Instance.IsSteamActive)
            {
                return SteamPlatformServices.Instance;
            }
        }
        return NullPlatformServices.Instance;
    }
}
