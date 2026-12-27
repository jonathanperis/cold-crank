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

    private readonly object _unlockLock = new();
    private readonly List<string> _unlocked = new();
    private readonly uint _appId;
    private readonly nint _libHandle;
    private readonly delegate* unmanaged[Cdecl]<byte> _apiInit;
    private readonly delegate* unmanaged[Cdecl]<void*, int> _apiInitFlat;
    private readonly delegate* unmanaged[Cdecl]<void> _apiRunCallbacks;
    private readonly delegate* unmanaged[Cdecl]<void> _apiShutdown;
    private readonly delegate* unmanaged[Cdecl]<nint> _getUserStats;
    private readonly delegate* unmanaged[Cdecl]<nint, byte*, byte> _setAchievement;
    private readonly delegate* unmanaged[Cdecl]<nint, byte> _storeStats;
    private readonly delegate* unmanaged[Cdecl]<nint> _getRemoteStorage;
    private volatile bool _nativeActive;
    private bool _shutdownDone;
    private readonly object _lifecycleLock = new();

    private SteamPlatformServices()
    {
        _appId = ReadConfiguredAppId();
        if (_appId == 0U || _appId == 480U)
        {
            return; // Never ship or initialize native Steamworks with missing/Spacewar 480 AppID.
        }

        Environment.SetEnvironmentVariable("SteamAppId", _appId.ToString());
        string baseDir = AppContext.BaseDirectory;
        string[] probeDirs = new[] { baseDir, Path.Combine(baseDir, "bin") };
        string[] names = OperatingSystem.IsWindows()
            ? new[] { "steam_api64.dll", "steam_api.dll" }
            : OperatingSystem.IsMacOS()
                ? new[] { "libsteam_api.dylib" }
                : new[] { "libsteam_api.so" };

        for (int i = 0; i < names.Length && _libHandle == 0; i++)
        {
            for (int d = 0; d < probeDirs.Length; d++)
            {
                string localPath = Path.Combine(probeDirs[d], names[i]);
                if (File.Exists(localPath) && NativeLibrary.TryLoad(localPath, out _libHandle)) break;
            }
            if (!OperatingSystem.IsWindows() && _libHandle == 0 && NativeLibrary.TryLoad(names[i], out _libHandle)) break;
        }
        if (_libHandle == 0) return;

        // Support Steamworks SDK 1.59+ SteamAPI_InitFlat first, falling back to legacy SteamAPI_Init.
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_InitFlat", out nint pInitFlat))
            _apiInitFlat = (delegate* unmanaged[Cdecl]<void*, int>)pInitFlat;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_Init", out nint pInit))
            _apiInit = (delegate* unmanaged[Cdecl]<byte>)pInit;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_RunCallbacks", out nint pRun))
            _apiRunCallbacks = (delegate* unmanaged[Cdecl]<void>)pRun;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_Shutdown", out nint pShut))
            _apiShutdown = (delegate* unmanaged[Cdecl]<void>)pShut;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_SteamUserStats_v013", out nint pStats13))
            _getUserStats = (delegate* unmanaged[Cdecl]<nint>)pStats13;
        else if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_SteamUserStats_v012", out nint pStats12))
            _getUserStats = (delegate* unmanaged[Cdecl]<nint>)pStats12;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_ISteamUserStats_SetAchievement", out nint pSetAch))
            _setAchievement = (delegate* unmanaged[Cdecl]<nint, byte*, byte>)pSetAch;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_ISteamUserStats_StoreStats", out nint pStore))
            _storeStats = (delegate* unmanaged[Cdecl]<nint, byte>)pStore;
        if (NativeLibrary.TryGetExport(_libHandle, "SteamAPI_SteamRemoteStorage_v016", out nint pRs))
            _getRemoteStorage = (delegate* unmanaged[Cdecl]<nint>)pRs;

        if (_apiInitFlat != null)
        {
            byte* errBuf = stackalloc byte[1024];
            errBuf[0] = 0;
            _nativeActive = _apiInitFlat(errBuf) == 0;
        }
        else if (_apiInit != null)
        {
            _nativeActive = _apiInit() != 0;
        }

        if (!_nativeActive && _libHandle != 0)
        {
            NativeLibrary.Free(_libHandle);
            _libHandle = 0;
        }
        else if (_nativeActive)
        {
            _libHandleOwned = _libHandle;
        }
    }

    public uint AppId => _appId;
    public bool HasRemoteStorage
    {
        get
        {
            lock (_lifecycleLock)
            {
                return _nativeActive && _getRemoteStorage != null && _getRemoteStorage() != 0;
            }
        }
    }
    public string PlatformName => _nativeActive ? "SteamPlatformServices" : "NullPlatformServices";
    public bool IsSteamActive => _nativeActive;
    public string GetSaveDirectoryHint() => "user://saves/";

    public void RunCallbacks()
    {
        lock (_lifecycleLock)
        {
            if (_nativeActive && _apiRunCallbacks != null) _apiRunCallbacks();
        }
    }

    private nint _libHandleOwned;

    public void Shutdown()
    {
        lock (_lifecycleLock)
        {
            if (_shutdownDone) return;
            _shutdownDone = true;
            bool wasActive = _nativeActive;
            _nativeActive = false;
            try { if (wasActive && _apiShutdown != null) _apiShutdown(); } catch { }
            nint h = _libHandleOwned;
            _libHandleOwned = 0;
            if (h != 0)
            {
                try { NativeLibrary.Free(h); } catch { }
            }
        }
    }

    public void UnlockAchievement(string achievementId)
    {
        if (!NullPlatformServices.IsValidAchievementId(achievementId)) return;
        lock (_unlockLock)
        {
            if (_unlocked.Count >= 32) return;
            for (int i = 0; i < _unlocked.Count; i++)
            {
                if (string.Equals(_unlocked[i], achievementId, StringComparison.Ordinal)) return;
            }
            lock (_lifecycleLock)
            {
                if (_nativeActive && _getUserStats != null && _setAchievement != null && _storeStats != null)
                {
                    nint stats = _getUserStats();
                    if (stats == 0) return;
                    byte[] utf8 = System.Text.Encoding.UTF8.GetBytes(achievementId + "\0");
                    bool ok;
                    fixed (byte* p = utf8)
                    {
                        ok = _setAchievement(stats, p) != 0;
                    }
                    if (!ok || _storeStats(stats) == 0) return;
                }
            }
            _unlocked.Add(achievementId);
        }
    }

    public string GetUnlockedAchievementsSummary()
    {
        lock (_unlockLock)
        {
            string prefix = _nativeActive ? $"Steam({_appId}): " : "";
            if (_unlocked.Count == 0) return $"{prefix}0/6 unlocked";
            return $"{prefix}{_unlocked.Count}/6: {string.Join(", ", _unlocked)}";
        }
    }

    public static uint ReadConfiguredAppId()
    {
        if (!string.Equals(Environment.GetEnvironmentVariable("COLD_CRANK_STEAM_ENABLED"), "1", StringComparison.Ordinal))
        {
            return 0U;
        }
        string? env = Environment.GetEnvironmentVariable("STEAM_APP_ID");
        if (!string.IsNullOrEmpty(env) && uint.TryParse(env, System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out uint parsed) && parsed > 0 && parsed != 480U)
        {
            return parsed;
        }
        try
        {
            string baseAppId = Path.Combine(AppContext.BaseDirectory, "steam_appid.txt");
            if (File.Exists(baseAppId))
            {
                using FileStream fs = File.OpenRead(baseAppId);
                if (fs.Length > 0 && fs.Length <= 64)
                {
                    byte[] buf = new byte[(int)fs.Length];
                    int total = 0;
                    while (total < buf.Length)
                    {
                        int n = fs.Read(buf, total, buf.Length - total);
                        if (n <= 0) break;
                        total += n;
                    }
                    string txt = System.Text.Encoding.UTF8.GetString(buf, 0, total).Trim();
                    if (uint.TryParse(txt, System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out uint fileId) && fileId > 0 && fileId != 480U)
                    {
                        return fileId;
                    }
                }
            }
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"[SteamPlatformServices] steam_appid.txt read skipped: {ex.GetType().Name}");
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
