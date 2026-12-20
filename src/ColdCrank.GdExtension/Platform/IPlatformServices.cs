namespace ColdCrank.GdExtension.Platform;

public interface IPlatformServices
{
    string PlatformName { get; }
    bool IsSteamActive { get; }
    string GetSaveDirectoryHint();
    void UnlockAchievement(string achievementId);
}

public sealed class NullPlatformServices : IPlatformServices
{
    public static readonly NullPlatformServices Instance = new();

    public string PlatformName => "NullPlatformServices";
    public bool IsSteamActive => false;
    public string GetSaveDirectoryHint() => "user://saves/";

    public void UnlockAchievement(string achievementId)
    {
        // No-op in headless/dev builds; SteamPlatformServices replaces this for Steam depots.
    }
}
