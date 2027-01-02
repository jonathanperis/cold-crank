using System.Runtime.CompilerServices;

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

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    private ulong EnsureInit()
    {
        if (!_initialized)
        {
            _hash = OffsetBasis;
            _initialized = true;
        }
        return _hash;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public void MixByte(byte value)
    {
        ulong h = EnsureInit();
        h ^= value;
        h *= Prime;
        _hash = h;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public void MixUInt16(ushort value)
    {
        ulong h = EnsureInit();
        h = (h ^ (byte)value) * Prime;
        h = (h ^ (byte)(value >> 8)) * Prime;
        _hash = h;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public void MixInt32(int value)
    {
        MixUInt32((uint)value);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public void MixUInt32(uint value)
    {
        ulong h = EnsureInit();
        h = (h ^ (byte)value) * Prime;
        h = (h ^ (byte)(value >> 8)) * Prime;
        h = (h ^ (byte)(value >> 16)) * Prime;
        h = (h ^ (byte)(value >> 24)) * Prime;
        _hash = h;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public void MixInt64(long value)
    {
        MixUInt64((ulong)value);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public void MixUInt64(ulong value)
    {
        ulong h = EnsureInit();
        h = (h ^ (byte)value) * Prime;
        h = (h ^ (byte)(value >> 8)) * Prime;
        h = (h ^ (byte)(value >> 16)) * Prime;
        h = (h ^ (byte)(value >> 24)) * Prime;
        h = (h ^ (byte)(value >> 32)) * Prime;
        h = (h ^ (byte)(value >> 40)) * Prime;
        h = (h ^ (byte)(value >> 48)) * Prime;
        h = (h ^ (byte)(value >> 56)) * Prime;
        _hash = h;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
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
