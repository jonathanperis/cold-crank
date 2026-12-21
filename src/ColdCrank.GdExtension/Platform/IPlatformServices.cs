namespace ColdCrank.GdExtension.Platform;

public interface IPlatformServices
{
    string PlatformName { get; }
    bool IsSteamActive { get; }
    string GetSaveDirectoryHint();
    void UnlockAchievement(string achievementId);
    string GetUnlockedAchievementsSummary();
}

public sealed class NullPlatformServices : IPlatformServices
{
    public static readonly NullPlatformServices Instance = new();
    private readonly List<string> _unlocked = new();

    public string PlatformName => "NullPlatformServices";
    public bool IsSteamActive => false;
    public string GetSaveDirectoryHint() => "user://saves/";

    public void UnlockAchievement(string achievementId)
    {
        if (string.IsNullOrEmpty(achievementId)) return;
        for (int i = 0; i < _unlocked.Count; i++)
        {
            if (string.Equals(_unlocked[i], achievementId, StringComparison.Ordinal)) return;
        }
        _unlocked.Add(achievementId);
    }

    public string GetUnlockedAchievementsSummary()
    {
        if (_unlocked.Count == 0) return "0/6 unlocked";
        return $"{_unlocked.Count}/6: {string.Join(", ", _unlocked)}";
    }
}
