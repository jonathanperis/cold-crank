namespace ColdCrank.Simulation.Core;

/// <summary>
/// Deterministic SplitMix64 pseudo-random number generator (100% unmanaged, AOT-safe).
/// </summary>
public struct FixedRng
{
    private ulong _state;

    public ulong State
    {
        readonly get => _state;
        set => _state = value;
    }

    public FixedRng(ulong seed)
    {
        _state = seed;
    }

    public static ulong SplitMix64(ulong x)
    {
        x += 0x9E3779B97F4A7C15UL;
        x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9UL;
        x = (x ^ (x >> 27)) * 0x94D049BB133111EBUL;
        return x ^ (x >> 31);
    }

    public static ulong HashCoords(ulong seed, int x, int y)
    {
        ulong h = SplitMix64(seed);
        h = SplitMix64(h ^ (uint)x);
        h = SplitMix64(h ^ ((ulong)(uint)y << 32));
        return h;
    }

    public ulong NextUInt64()
    {
        _state += 0x9E3779B97F4A7C15UL;
        ulong z = _state;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
        return z ^ (z >> 31);
    }

    public int NextInt(int minInclusive, int maxExclusive)
    {
        if (maxExclusive <= minInclusive)
        {
            return minInclusive;
        }

        ulong range = (ulong)(uint)(maxExclusive - minInclusive);
        return minInclusive + (int)(NextUInt64() % range);
    }

    public float NextFloat01()
    {
        // 24 bits of mantissa precision -> exact uniform float in [0, 1).
        const float Inv2Pow24 = 1f / 16777216f;
        return (NextUInt64() >> 40) * Inv2Pow24;
    }
}
