namespace ColdCrank.Simulation.Ecs;

/// <summary>
/// Generational 32-bit entity handle: 24-bit index + 8-bit generation.
/// Index 0 is reserved as invalid so EntityId.None == 0.
/// </summary>
public readonly struct EntityId : IEquatable<EntityId>
{
    public const uint IndexMask = 0x00FF_FFFFu;
    public static readonly EntityId None = new(0u);

    public readonly uint Raw;

    public EntityId(uint raw)
    {
        Raw = raw;
    }

    public static EntityId FromParts(int index, byte generation)
    {
        return new EntityId(((uint)generation << 24) | ((uint)index & IndexMask));
    }

    public int Index => (int)(Raw & IndexMask);
    public byte Generation => (byte)(Raw >> 24);
    public bool IsNone => Raw == 0u;
    public bool IsValid => Raw != 0u;

    public bool Equals(EntityId other) => Raw == other.Raw;
    public override bool Equals(object? obj) => obj is EntityId other && Equals(other);
    public override int GetHashCode() => (int)Raw;
    public static bool operator ==(EntityId left, EntityId right) => left.Raw == right.Raw;
    public static bool operator !=(EntityId left, EntityId right) => left.Raw != right.Raw;
    public override string ToString() => $"E({Index}:g{Generation})";
}
