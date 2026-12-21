namespace ColdCrank.Simulation.Ecs;

public sealed class EntityRegistry
{
    private byte[] _generations;
    private bool[] _alive;
    private int[] _freeIndices;
    private int _freeCount;
    private int _nextIndex;

    public int AliveCount { get; private set; }
    public int Capacity => _generations.Length;

    public EntityRegistry(int initialCapacity = 256)
    {
        int cap = initialCapacity < 16 ? 16 : initialCapacity;
        _generations = new byte[cap];
        _alive = new bool[cap];
        _freeIndices = new int[cap];
        _nextIndex = 1; // Reserve index 0 for EntityId.None.
    }

    public EntityId Create()
    {
        int index;
        if (_freeCount > 0)
        {
            index = _freeIndices[--_freeCount];
        }
        else
        {
            index = _nextIndex++;
            if (index >= _generations.Length)
            {
                Grow(_generations.Length * 2);
            }

            if (_generations[index] == 0)
            {
                _generations[index] = 1;
            }
        }

        _alive[index] = true;
        AliveCount++;
        return EntityId.FromParts(index, _generations[index]);
    }

    public bool Destroy(EntityId entity)
    {
        if (!IsAlive(entity))
        {
            return false;
        }

        int index = entity.Index;
        _alive[index] = false;
        byte nextGen = (byte)(_generations[index] + 1);
        if (nextGen == 0)
        {
            nextGen = 1; // Never wrap back to generation 0.
        }
        _generations[index] = nextGen;

        if (_freeCount == _freeIndices.Length)
        {
            int[] grownFree = new int[_freeIndices.Length * 2];
            Array.Copy(_freeIndices, grownFree, _freeCount);
            _freeIndices = grownFree;
        }
        _freeIndices[_freeCount++] = index;
        AliveCount--;
        return true;
    }

    public bool IsAlive(EntityId entity)
    {
        int index = entity.Index;
        if (index <= 0 || index >= _nextIndex)
        {
            return false;
        }

        return _alive[index] && _generations[index] == entity.Generation;
    }

    private void Grow(int newCapacity)
    {
        byte[] newGen = new byte[newCapacity];
        bool[] newAlive = new bool[newCapacity];
        Array.Copy(_generations, newGen, _generations.Length);
        Array.Copy(_alive, newAlive, _alive.Length);
        _generations = newGen;
        _alive = newAlive;
    }

    internal void SaveTo(BinaryWriter w)
    {
        w.Write(_nextIndex);
        w.Write(AliveCount);
        w.Write(_generations.Length);
        w.Write(_generations);
        for (int i = 0; i < _alive.Length; i++)
        {
            w.Write(_alive[i] ? (byte)1 : (byte)0);
        }
        w.Write(_freeCount);
        for (int i = 0; i < _freeCount; i++)
        {
            w.Write(_freeIndices[i]);
        }
    }

    internal void LoadFrom(BinaryReader r)
    {
        _nextIndex = r.ReadInt32();
        AliveCount = r.ReadInt32();
        int cap = r.ReadInt32();
        _generations = r.ReadBytes(cap);
        _alive = new bool[cap];
        for (int i = 0; i < cap; i++)
        {
            _alive[i] = r.ReadByte() != 0;
        }
        _freeCount = r.ReadInt32();
        _freeIndices = new int[Math.Max(cap, _freeCount + 16)];
        for (int i = 0; i < _freeCount; i++)
        {
            _freeIndices[i] = r.ReadInt32();
        }
    }
}
