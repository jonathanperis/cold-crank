namespace ColdCrank.GdExtension.Platform;

/// <summary>
/// AOT-safe Steamworks adapter scaffold implementing <see cref="IPlatformServices"/>.
/// Selected only when COLD_CRANK_STEAM_ENABLED=1 so dev/CI runs stay on NullPlatformServices
/// without requiring Valve's proprietary libsteam_api binary at link time.
/// </summary>
public sealed class SteamPlatformServices : IPlatformServices
{
    public static readonly SteamPlatformServices Instance = new();

    private readonly List<string> _unlocked = new();
    private readonly uint _appId;

    private SteamPlatformServices()
    {
        _appId = ReadConfiguredAppId();
    }

    public uint AppId => _appId;
    public string PlatformName => "SteamPlatformServices";
    public bool IsSteamActive => true;
    public string GetSaveDirectoryHint() => "user://saves/";

    public void UnlockAchievement(string achievementId)
    {
        if (string.IsNullOrEmpty(achievementId)) return;
        for (int i = 0; i < _unlocked.Count; i++)
        {
            if (string.Equals(_unlocked[i], achievementId, StringComparison.Ordinal)) return;
        }
        _unlocked.Add(achievementId);
        // Native Steamworks hook point (enable with libsteam_api DirectPInvoke / DllImport):
        // SteamAPI_ISteamUserStats_SetAchievement(userStats, achievementId);
        // SteamAPI_ISteamUserStats_StoreStats(userStats);
    }

    public string GetUnlockedAchievementsSummary()
    {
        if (_unlocked.Count == 0) return $"Steam({_appId}): 0/6 unlocked";
        return $"Steam({_appId}): {_unlocked.Count}/6: {string.Join(", ", _unlocked)}";
    }

    private static uint ReadConfiguredAppId()
    {
        string? env = Environment.GetEnvironmentVariable("STEAM_APP_ID");
        if (!string.IsNullOrEmpty(env) && uint.TryParse(env, out uint parsed) && parsed > 0)
        {
            return parsed;
        }

        try
        {
            if (File.Exists("steam_appid.txt"))
            {
                string txt = File.ReadAllText("steam_appid.txt").Trim();
                if (uint.TryParse(txt, out uint fileId) && fileId > 0)
                {
                    return fileId;
                }
            }
        }
        catch
        {
            // Ignore unreadable working directory in sandboxed launches.
        }

        return 480U; // Spacewar default test AppID until final Steamworks AppID is assigned.
    }
}

internal static class PlatformResolver
{
    public static IPlatformServices SelectDefault()
    {
        string? flag = Environment.GetEnvironmentVariable("COLD_CRANK_STEAM_ENABLED");
        return string.Equals(flag, "1", StringComparison.Ordinal)
            ? SteamPlatformServices.Instance
            : NullPlatformServices.Instance;
    }
}
