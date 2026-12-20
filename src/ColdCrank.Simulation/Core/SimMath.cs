namespace ColdCrank.Simulation.Core;

/// <summary>
/// Deterministic pure-C# single-precision math helpers compatible with csharpc v0.1.0-alpha AOT.
/// </summary>
public static class SimMath
{
    public static float Abs(float value) =>
        value < 0f ? -value : (value == 0f ? 0f : value);

    public static float Min(float a, float b) => a <= b ? a : b;

    public static float Max(float a, float b) => a >= b ? a : b;

    public static float Clamp(float value, float min, float max) =>
        value < min ? min : (value > max ? max : value);

    public static int FloorToInt(float value)
    {
        int i = (int)value;
        return value < i ? i - 1 : i;
    }
}
