namespace ColdCrank.Simulation.Ecs;

/// <summary>
/// Generational 32-bit entity handle: 20-bit index (max 1,048,575) + 12-bit generation (1..4095).
/// Index 0 is reserved as invalid so EntityId.None == 0.
/// </summary>
public readonly struct EntityId : IEquatable<EntityId>
{
    public const uint IndexMask = 0x000F_FFFFu;
    public const int GenerationShift = 20;
    public const uint GenerationMask = 0x0FFFu;
    public const ushort MaxGeneration = 4095;
    public static readonly EntityId None = new(0u);

    public readonly uint Raw;

    public EntityId(uint raw)
    {
        Raw = raw;
    }

    public EntityId(int index, ushort generation)
    {
        Raw = (((uint)(generation & GenerationMask)) << GenerationShift) | ((uint)index & IndexMask);
    }

    public static EntityId FromParts(int index, ushort generation)
    {
        return new EntityId(index, generation);
    }

    public int Index => (int)(Raw & IndexMask);
    public ushort Generation => (ushort)((Raw >> GenerationShift) & GenerationMask);
    public bool IsNone => Raw == 0u;
    public bool IsValid => Raw != 0u;

    public bool Equals(EntityId other) => Raw == other.Raw;
    public override bool Equals(object? obj) => obj is EntityId other && Equals(other);
    public override int GetHashCode() => (int)Raw;
    public static bool operator ==(EntityId left, EntityId right) => left.Raw == right.Raw;
    public static bool operator !=(EntityId left, EntityId right) => left.Raw != right.Raw;
    public override string ToString() => $"E({Index}:g{Generation})";
}
