namespace ColdCrank.Simulation.World;

public readonly struct ChunkCoord : IEquatable<ChunkCoord>, IComparable<ChunkCoord>
{
    public readonly int X;
    public readonly int Y;

    public ChunkCoord(int x, int y)
    {
        X = x;
        Y = y;
    }

    public bool Equals(ChunkCoord other) => X == other.X && Y == other.Y;
    public override bool Equals(object? obj) => obj is ChunkCoord other && Equals(other);

    public override int GetHashCode()
    {
        unchecked
        {
            // SplitMix avalanche defeats adversarial (k, k*397) collision floods in ChunkManager._map.
            ulong u = ((ulong)(uint)X << 32) | (uint)Y;
            u ^= u >> 30;
            u *= 0xBF58476D1CE4E5B9UL;
            u ^= u >> 27;
            u *= 0x94D049BB133111EBUL;
            u ^= u >> 31;
            return (int)(u ^ (u >> 32));
        }
    }

    public int CompareTo(ChunkCoord other)
    {
        int cx = X.CompareTo(other.X);
        return cx != 0 ? cx : Y.CompareTo(other.Y);
    }

    public static bool operator ==(ChunkCoord left, ChunkCoord right) => left.Equals(right);
    public static bool operator !=(ChunkCoord left, ChunkCoord right) => !left.Equals(right);
    public override string ToString() => $"Chunk({X},{Y})";
}
