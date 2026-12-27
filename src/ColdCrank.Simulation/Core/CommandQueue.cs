namespace ColdCrank.Simulation.Core;

public sealed class CommandQueue
{
    private SimCommand[] _items;
    private int _count;

    public CommandQueue(int initialCapacity = 64)
    {
        _items = new SimCommand[initialCapacity < 8 ? 8 : initialCapacity];
    }

    public int Count => _count;

    public const int MaxQueuedCommands = 4096;

    public void Enqueue(in SimCommand command)
    {
        if (_count >= MaxQueuedCommands)
        {
            return;
        }
        if (_count == _items.Length)
        {
            int newLen = Math.Min(MaxQueuedCommands, _items.Length * 2);
            SimCommand[] grown = new SimCommand[newLen];
            Array.Copy(_items, grown, _count);
            _items = grown;
        }

        _items[_count++] = command;
    }

    public ReadOnlySpan<SimCommand> AsSpan() => new(_items, 0, _count);

    public void Clear()
    {
        _count = 0;
    }
}
