using ColdCrank.Simulation.Core;

namespace ColdCrank.Simulation.Snapshots;

public sealed class SimSnapshot
{
    private RenderInstance[] _buffer;

    public SimSnapshot(int initialCapacity = 1280)
    {
        _buffer = new RenderInstance[initialCapacity < 64 ? 64 : initialCapacity];
    }

    public long Tick { get; set; }
    public SimSpeed Speed { get; set; }
    public ShiftPhase Shift { get; set; }
    public int DayNumber { get; set; }
    public float AmbientTempC { get; set; }
    public int AliveEntities { get; set; }
    public int ActiveChunkCount { get; set; }
    public int RenderCount { get; private set; }

    public ReadOnlySpan<RenderInstance> Instances => new(_buffer, 0, RenderCount);

    public void BeginWrite(int requiredCapacity)
    {
        if (requiredCapacity > _buffer.Length)
        {
            int newCap = _buffer.Length;
            while (newCap < requiredCapacity)
            {
                newCap *= 2;
            }
            _buffer = new RenderInstance[newCap];
        }

        RenderCount = 0;
    }

    public void Write(in RenderInstance instance)
    {
        if (RenderCount == _buffer.Length)
        {
            RenderInstance[] grown = new RenderInstance[_buffer.Length * 2];
            Array.Copy(_buffer, grown, RenderCount);
            _buffer = grown;
        }

        _buffer[RenderCount++] = instance;
    }
}
