namespace ColdCrank.Simulation.Core;

/// <summary>
/// Cross-platform bit-exact simulation math helpers (zero libm transcendental calls).
/// </summary>
public static class SimMath
{
    // tan(22.5 degrees) = sqrt(2) - 1
    private const float Tan22_5 = 0.41421356f;

    /// <summary>
    /// Quantizes a 2D direction vector into 8 compass steps (0=+X, 1=+X+Y, 2=+Y, ..., 7=+X-Y)
    /// matching round(atan2(dy, dx) / (pi/4)) mod 8 without calling OS libm atan2f.
    /// </summary>
    public static byte QuantizeDirection8(float dx, float dy)
    {
        float ax = MathF.Abs(dx);
        float ay = MathF.Abs(dy);
        if (ax < 1e-6f && ay < 1e-6f)
        {
            return 0;
        }

        if (ay <= ax * Tan22_5)
        {
            return dx >= 0f ? (byte)0 : (byte)4;
        }
        if (ax <= ay * Tan22_5)
        {
            return dy >= 0f ? (byte)2 : (byte)6;
        }
        if (dx >= 0f)
        {
            return dy >= 0f ? (byte)1 : (byte)7;
        }
        return dy >= 0f ? (byte)3 : (byte)5;
    }

    public static bool IsFiniteCoord(float v, float maxAbs = 500_000f) =>
        float.IsFinite(v) && MathF.Abs(v) <= maxAbs;
}
