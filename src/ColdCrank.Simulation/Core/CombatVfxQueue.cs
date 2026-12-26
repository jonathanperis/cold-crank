namespace ColdCrank.Simulation.Core;

public enum CombatVfxKind : byte
{
    None = 0,
    BulletTracer = 1,
    TankShell = 2,
    ArtilleryExplosion = 3,
    IncendiaryBurst = 4,
    RuinCollapseDust = 5,
}

public struct CombatVfxEvent
{
    public CombatVfxKind Kind;
    public float X0;
    public float Y0;
    public float X1;
    public float Y1;
    public float Scale;
}

/// <summary>
/// Transient non-hashed ring buffer of visual tracers &amp; blast rings exported to Godot.
/// Never mixed into ComputeStateHash() or SimSaveSerializer so determinism stays bit-exact.
/// </summary>
public sealed class CombatVfxQueue
{
    public const int Capacity = 48;
    private readonly CombatVfxEvent[] _buffer = new CombatVfxEvent[Capacity];
    private int _count;

    public int Count => _count;

    public void Emit(CombatVfxKind kind, float x0, float y0, float x1, float y1, float scale = 1f)
    {
        if (kind == CombatVfxKind.None || _count >= Capacity) return;
        _buffer[_count++] = new CombatVfxEvent
        {
            Kind = kind,
            X0 = x0,
            Y0 = y0,
            X1 = x1,
            Y1 = y1,
            Scale = scale,
        };
    }

    public ReadOnlySpan<CombatVfxEvent> AsSpan() => new(_buffer, 0, _count);

    public void Clear()
    {
        _count = 0;
    }
}
