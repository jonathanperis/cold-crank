namespace ColdCrank.Simulation.Core;

public static class SimConstants
{
    public const int TicksPerSecond = 10;
    public const float FixedDeltaSeconds = 0.1f;
    public const double FixedDeltaSecondsDouble = 1.0 / TicksPerSecond;

    public const int ChunkSize = 64;
    public const int ChunkCellCount = ChunkSize * ChunkSize;

    // 12h shift = 3.5 min real @ 1x; full 24h day = 4200 ticks = 7 min real @ 1x (docs/04 & docs/09).
    public const int TicksPerShift = 2100;
    public const int TicksPerDay = TicksPerShift * 2;

    public const int MaxTicksPerFrame = 8;

    // Active test world bounds for bouncing citizens across negative & positive chunk coordinates.
    public const float TestWorldMin = -64f;
    public const float TestWorldMax = 128f;
}
