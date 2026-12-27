namespace ColdCrank.GdExtension.Platform;

public interface IPlatformServices
{
    string PlatformName { get; }
    bool IsSteamActive { get; }
    string GetSaveDirectoryHint();
    void UnlockAchievement(string achievementId);
    string GetUnlockedAchievementsSummary();
    void RunCallbacks();
    void Shutdown();
}

public sealed class NullPlatformServices : IPlatformServices
{
    public static readonly NullPlatformServices Instance = new();
    private const int MaxUnlocked = 32;
    private readonly object _lock = new();
    private readonly List<string> _unlocked = new();

    internal static bool IsValidAchievementId(string? id)
    {
        if (string.IsNullOrEmpty(id) || id.Length > 64) return false;
        for (int i = 0; i < id.Length; i++)
        {
            char c = id[i];
            if (c == '\0' || c < 0x20) return false;
        }
        return id is "ACH_FIRST_BLIZZARD" or "ACH_RAID_REPELLED" or "ACH_BLUEPRINT_REBUILT"
            or "ACH_RAIL_SABOTAGE" or "ACH_OUTPOST_INTERDICTED" or "ACH_DIPLOMACY_CONVOY"
            or "ACH_FRONTIER_VICTORY";
    }

    public string PlatformName => "NullPlatformServices";
    public bool IsSteamActive => false;
    public string GetSaveDirectoryHint() => "user://saves/";

    public void RunCallbacks() { }
    public void Shutdown() { }

    public void UnlockAchievement(string achievementId)
    {
        if (!IsValidAchievementId(achievementId)) return;
        lock (_lock)
        {
            if (_unlocked.Count >= MaxUnlocked) return;
            for (int i = 0; i < _unlocked.Count; i++)
            {
                if (string.Equals(_unlocked[i], achievementId, StringComparison.Ordinal)) return;
            }
            _unlocked.Add(achievementId);
        }
    }

    public string GetUnlockedAchievementsSummary()
    {
        lock (_lock)
        {
            if (_unlocked.Count == 0) return "0/6 unlocked";
            return $"{_unlocked.Count}/6: {string.Join(", ", _unlocked)}";
        }
    }
}
