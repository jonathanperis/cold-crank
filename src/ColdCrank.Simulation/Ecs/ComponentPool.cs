namespace ColdCrank.Simulation.Ecs;

/// <summary>
/// AOT-safe sparse-set component store for unmanaged structs (zero reflection, contiguous dense arrays).
/// </summary>
public sealed class ComponentPool<T> where T : unmanaged
{
    private int[] _sparse;
    private EntityId[] _denseEntities;
    private T[] _denseData;
    private int _count;

    public ComponentPool(int initialSparseCapacity = 256, int initialDenseCapacity = 64)
    {
        int sparseCap = initialSparseCapacity < 16 ? 16 : initialSparseCapacity;
        int denseCap = initialDenseCapacity < 16 ? 16 : initialDenseCapacity;

        _sparse = new int[sparseCap];
        Array.Fill(_sparse, -1);
        _denseEntities = new EntityId[denseCap];
        _denseData = new T[denseCap];
    }

    public int Count => _count;
    public ReadOnlySpan<EntityId> Entities => new(_denseEntities, 0, _count);
    public Span<T> Data => new(_denseData, 0, _count);

    public bool Has(EntityId entity)
    {
        return TryGetDenseIndex(entity) >= 0;
    }

    public int TryGetDenseIndex(EntityId entity)
    {
        int index = entity.Index;
        if (index <= 0 || index >= _sparse.Length)
        {
            return -1;
        }

        int denseIdx = _sparse[index];
        return denseIdx >= 0 && denseIdx < _count && _denseEntities[denseIdx].Raw == entity.Raw ? denseIdx : -1;
    }

    public void Add(EntityId entity, in T value)
    {
        int index = entity.Index;
        if (index <= 0)
        {
            throw new ArgumentException("Cannot add component to EntityId.None.", nameof(entity));
        }

        EnsureSparseCapacity(index + 1);
        int existing = _sparse[index];
        if (existing >= 0 && existing < _count && _denseEntities[existing].Raw == entity.Raw)
        {
            _denseData[existing] = value;
            return;
        }

        if (_count == _denseEntities.Length)
        {
            GrowDense(_denseEntities.Length * 2);
        }

        int slot = _count++;
        _denseEntities[slot] = entity;
        _denseData[slot] = value;
        _sparse[index] = slot;
    }

    public bool Remove(EntityId entity)
    {
        if (!Has(entity))
        {
            return false;
        }

        int index = entity.Index;
        int removeSlot = _sparse[index];
        int lastSlot = --_count;

        if (removeSlot != lastSlot)
        {
            EntityId movedEntity = _denseEntities[lastSlot];
            _denseEntities[removeSlot] = movedEntity;
            _denseData[removeSlot] = _denseData[lastSlot];
            _sparse[movedEntity.Index] = removeSlot;
        }

        _sparse[index] = -1;
        _denseEntities[lastSlot] = EntityId.None;
        _denseData[lastSlot] = default;
        return true;
    }

    public ref T GetRef(EntityId entity)
    {
        if (!Has(entity))
        {
            throw new InvalidOperationException($"Entity {entity} does not hold component.");
        }

        return ref _denseData[_sparse[entity.Index]];
    }

    private void EnsureSparseCapacity(int required)
    {
        if (required <= _sparse.Length)
        {
            return;
        }

        int newCap = _sparse.Length;
        while (newCap < required)
        {
            newCap *= 2;
        }

        int[] grown = new int[newCap];
        Array.Fill(grown, -1);
        Array.Copy(_sparse, grown, _sparse.Length);
        _sparse = grown;
    }

    private void GrowDense(int newCap)
    {
        EntityId[] newEntities = new EntityId[newCap];
        T[] newData = new T[newCap];
        Array.Copy(_denseEntities, newEntities, _count);
        Array.Copy(_denseData, newData, _count);
        _denseEntities = newEntities;
        _denseData = newData;
    }
}
