namespace ColdCrank.Simulation.Core;

/// <summary>
/// Deterministic 64-bit FNV-1a state hasher for byte-for-byte parity verification across runtimes.
/// </summary>
public struct StateHasher
{
    private const ulong OffsetBasis = 14695981039346656037UL;
    private const ulong Prime = 1099511628211UL;

    private ulong _hash;
    private bool _initialized;

    public static StateHasher Create()
    {
        return new StateHasher
        {
            _hash = OffsetBasis,
            _initialized = true,
        };
    }

    public ulong Value => _initialized ? _hash : OffsetBasis;

    public void MixByte(byte value)
    {
        if (!_initialized)
        {
            _hash = OffsetBasis;
            _initialized = true;
        }

        _hash ^= value;
        _hash *= Prime;
    }

    public void MixUInt16(ushort value)
    {
        MixByte((byte)value);
        MixByte((byte)(value >> 8));
    }

    public void MixInt32(int value)
    {
        MixUInt32((uint)value);
    }

    public void MixUInt32(uint value)
    {
        MixByte((byte)value);
        MixByte((byte)(value >> 8));
        MixByte((byte)(value >> 16));
        MixByte((byte)(value >> 24));
    }

    public void MixInt64(long value)
    {
        MixUInt64((ulong)value);
    }

    public void MixUInt64(ulong value)
    {
        MixUInt32((uint)value);
        MixUInt32((uint)(value >> 32));
    }

    public void MixFloat(float value)
    {
        // Canonicalize -0.0f to +0.0f and avoid NaN payload divergence.
        if (float.IsNaN(value))
        {
            MixUInt32(0x7FC00000u);
            return;
        }

        float normalized = value == 0f ? 0f : value;
        MixInt32(BitConverter.SingleToInt32Bits(normalized));
    }
}
