namespace ColdCrank.Simulation.Ecs;

public sealed class EntityRegistry
{
    public const int MaxEntityCap = (int)EntityId.IndexMask;

    private ushort[] _generations;
    private bool[] _alive;
    private int[] _freeIndices;
    private int _freeCount;
    private int _nextIndex;

    public int AliveCount { get; private set; }
    public int Capacity => _generations.Length;

    public EntityRegistry(int initialCapacity = 256)
    {
        int cap = initialCapacity < 16 ? 16 : initialCapacity > MaxEntityCap ? MaxEntityCap : initialCapacity;
        _generations = new ushort[cap];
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
            if (_nextIndex > MaxEntityCap)
            {
                throw new InvalidOperationException($"EntityRegistry exhausted 20-bit index space ({MaxEntityCap}).");
            }
            index = _nextIndex++;
            if (index >= _generations.Length)
            {
                int grown = _generations.Length * 2;
                if (grown > MaxEntityCap + 1) grown = MaxEntityCap + 1;
                Grow(grown);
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
        ushort nextGen = (ushort)(_generations[index] + 1);
        if (nextGen == 0 || nextGen > EntityId.MaxGeneration)
        {
            nextGen = 1; // Never wrap back to generation 0 or exceed 12 bits.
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
        ushort[] newGen = new ushort[newCapacity];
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
        for (int i = 0; i < _generations.Length; i++)
        {
            w.Write(_generations[i]);
        }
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

    internal void LoadFrom(BinaryReader r, bool v2Generations = true, long bodyEndPos = -1)
    {
        long endPos = bodyEndPos >= 0 ? bodyEndPos : r.BaseStream.Length;
        long remaining = endPos - r.BaseStream.Position;
        if (remaining < 16)
        {
            throw new InvalidDataException("Truncated EntityRegistry header.");
        }

        int nextIndex = r.ReadInt32();
        int aliveCount = r.ReadInt32();
        int cap = r.ReadInt32();

        if (cap < 1 || cap > MaxEntityCap + 1)
        {
            throw new InvalidDataException($"Invalid EntityRegistry capacity: {cap}.");
        }
        if (nextIndex < 1 || nextIndex > cap)
        {
            throw new InvalidDataException($"Invalid EntityRegistry nextIndex: {nextIndex} (cap={cap}).");
        }
        if (aliveCount < 0 || aliveCount >= nextIndex)
        {
            throw new InvalidDataException($"Invalid EntityRegistry aliveCount: {aliveCount} (nextIndex={nextIndex}).");
        }

        long genBytes = cap * (v2Generations ? 2L : 1L);
        long aliveBytes = cap * 1L;
        if (endPos - r.BaseStream.Position < genBytes + aliveBytes + 4L)
        {
            throw new InvalidDataException($"Truncated EntityRegistry arrays for cap={cap}.");
        }

        ushort[] generations = new ushort[cap];
        if (v2Generations)
        {
            for (int i = 0; i < cap; i++)
            {
                ushort g = r.ReadUInt16();
                if (g > EntityId.MaxGeneration)
                {
                    throw new InvalidDataException($"Invalid entity generation {g} at index {i}.");
                }
                generations[i] = g;
            }
        }
        else
        {
            for (int i = 0; i < cap; i++)
            {
                generations[i] = r.ReadByte();
            }
        }

        bool[] alive = new bool[cap];
        int actualAlive = 0;
        for (int i = 0; i < cap; i++)
        {
            byte flag = r.ReadByte();
            if (flag > 1)
            {
                throw new InvalidDataException($"Invalid alive flag {flag} at index {i}.");
            }
            alive[i] = flag != 0;
            if (alive[i])
            {
                if (i == 0 || i >= nextIndex)
                {
                    throw new InvalidDataException($"Entity slot {i} cannot be alive (nextIndex={nextIndex}).");
                }
                if (generations[i] < 1)
                {
                    throw new InvalidDataException($"Alive entity index {i} has generation 0.");
                }
                actualAlive++;
            }
        }
        if (actualAlive != aliveCount)
        {
            throw new InvalidDataException($"EntityRegistry aliveCount mismatch: header={aliveCount}, actual={actualAlive}.");
        }

        int freeCount = r.ReadInt32();
        if (freeCount < 0 || freeCount > cap)
        {
            throw new InvalidDataException($"Invalid EntityRegistry freeCount: {freeCount} (cap={cap}).");
        }
        if (endPos - r.BaseStream.Position < (long)freeCount * 4L)
        {
            throw new InvalidDataException($"Truncated EntityRegistry free list for freeCount={freeCount}.");
        }

        bool[] seenFree = new bool[nextIndex];
        int[] freeIndices = new int[Math.Max(cap, freeCount + 16)];
        for (int i = 0; i < freeCount; i++)
        {
            int idx = r.ReadInt32();
            if (idx < 1 || idx >= nextIndex)
            {
                throw new InvalidDataException($"Invalid free entity index {idx} (nextIndex={nextIndex}).");
            }
            if (alive[idx])
            {
                throw new InvalidDataException($"Free list contains alive entity index {idx}.");
            }
            if (seenFree[idx])
            {
                throw new InvalidDataException($"Free list contains duplicate entity index {idx}.");
            }
            seenFree[idx] = true;
            freeIndices[i] = idx;
        }

        _nextIndex = nextIndex;
        AliveCount = aliveCount;
        _generations = generations;
        _alive = alive;
        _freeCount = freeCount;
        _freeIndices = freeIndices;
    }
}
