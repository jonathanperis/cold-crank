namespace ColdCrank.Simulation.Core;

public enum SimSpeed : byte
{
    Paused = 0,
    Normal1x = 1,
    Fast2x = 2,
    Ultra4x = 4,
}

public enum ShiftPhase : byte
{
    Day = 0,
    Night = 1,
}

public sealed class SimClock
{
    public long Tick { get; private set; }
    public SimSpeed Speed { get; set; } = SimSpeed.Normal1x;
    public double AccumulatorSeconds { get; private set; }

    public int DayNumber => (int)(Tick / SimConstants.TicksPerDay) + 1;

    public ShiftPhase CurrentShift =>
        (Tick % SimConstants.TicksPerDay) < SimConstants.TicksPerShift
            ? ShiftPhase.Day
            : ShiftPhase.Night;

    public int TickInShift => (int)(Tick % SimConstants.TicksPerShift);

    // Day shift starts at 06:00, Night shift starts at 18:00 (2x12h schedule).
    public int HourOfDay
    {
        get
        {
            int totalMinutes = (int)(((Tick % SimConstants.TicksPerDay) * 1440L) / SimConstants.TicksPerDay);
            int shiftedMinutes = (totalMinutes + 360) % 1440;
            return shiftedMinutes / 60;
        }
    }

    public int MinuteOfHour
    {
        get
        {
            int totalMinutes = (int)(((Tick % SimConstants.TicksPerDay) * 1440L) / SimConstants.TicksPerDay);
            int shiftedMinutes = (totalMinutes + 360) % 1440;
            return shiftedMinutes % 60;
        }
    }

    public float InterpolationAlpha
    {
        get
        {
            if (Speed == SimSpeed.Paused)
            {
                return 1f;
            }

            double a = AccumulatorSeconds / SimConstants.FixedDeltaSecondsDouble;
            return a < 0.0 ? 0f : a > 1.0 ? 1f : (float)a;
        }
    }

    public int ConsumeFixedTicks(double realDeltaSeconds)
    {
        if (Speed == SimSpeed.Paused || !double.IsFinite(realDeltaSeconds))
        {
            return 0;
        }

        if (realDeltaSeconds > 0.0)
        {
            AccumulatorSeconds += realDeltaSeconds * (int)Speed;
        }

        int ticks = 0;
        const double step = SimConstants.FixedDeltaSecondsDouble;
        while (AccumulatorSeconds + 1e-9 >= step && ticks < SimConstants.MaxTicksPerFrame)
        {
            AccumulatorSeconds -= step;
            if (AccumulatorSeconds < 0.0)
            {
                AccumulatorSeconds = 0.0;
            }
            ticks++;
        }

        return ticks;
    }

    public void AdvanceOneTick()
    {
        Tick++;
    }

    internal void Restore(long tick, SimSpeed speed, double accumulatorSeconds)
    {
        Tick = tick;
        Speed = speed;
        AccumulatorSeconds = accumulatorSeconds;
    }
}
