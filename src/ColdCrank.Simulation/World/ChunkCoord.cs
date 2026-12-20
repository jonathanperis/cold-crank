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
            return (X * 397) ^ Y;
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
