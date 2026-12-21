namespace ColdCrank.Simulation.Core;

public enum AudioCueKind : byte
{
    None = 0,
    ShiftWhistleDay = 1,
    ShiftWhistleNight = 2,
    BlizzardMorseWarning = 3,
    ColdCrankStall = 4,
    RadarPing = 5,
    LocalAlarmSiren = 6,
    GunfireBurst = 7,
    BuildingCollapse = 8,
    ChemicalExplosion = 9,
    UiClick = 10,
    ArtilleryBoom = 11,
    TrainHorn = 12,
}

public struct AudioEvent
{
    public AudioCueKind Kind;
    public float WorldX;
    public float WorldY;
    public float Intensity;
}

/// <summary>
/// Bounded AOT-safe ring buffer of mechanical/radio audio cues emitted by simulation systems (docs/12).
/// Includes per-cue cooldown anti-spam so massive cities never flood Godot audio channels.
/// </summary>
public sealed class AudioEventQueue
{
    public const int Capacity = 32;
    private readonly AudioEvent[] _buffer = new AudioEvent[Capacity];
    private readonly long[] _lastEmitTick = new long[16];
    private int _count;

    public int Count => _count;

    public void Emit(AudioCueKind kind, long currentTick, float worldX = 0f, float worldY = 0f, float intensity = 1f, int cooldownTicks = 15)
    {
        int k = (int)kind;
        if (k <= 0 || k >= _lastEmitTick.Length)
        {
            return;
        }

        if (_lastEmitTick[k] > 0 && (currentTick - _lastEmitTick[k]) < cooldownTicks)
        {
            return;
        }

        if (_count >= Capacity)
        {
            return;
        }

        _lastEmitTick[k] = currentTick > 0 ? currentTick : 1;
        _buffer[_count++] = new AudioEvent
        {
            Kind = kind,
            WorldX = worldX,
            WorldY = worldY,
            Intensity = intensity,
        };
    }

    public ReadOnlySpan<AudioEvent> AsSpan() => new(_buffer, 0, _count);

    public void Clear()
    {
        _count = 0;
    }

    public void ResetCooldowns()
    {
        Array.Clear(_lastEmitTick, 0, _lastEmitTick.Length);
        _count = 0;
    }
}
