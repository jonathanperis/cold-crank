using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Components;

public enum RuinDestiny : byte
{
    Reconstruct = 0,
    Cannibalize = 1,
    FortifyBunker = 2,
}

public struct RubbleComponent
{
    public ushort OriginalDefId;
    public RuinDestiny Destiny;
    public float ClearProgress;    // 0..100 (Workers slow T1, Tractors fast T2)
    public float RebuildProgress;  // 0..100 (Engineers + Steel)
    public float SalvageSteel;
    public LogisticsPriority Priority;
}

public struct ChemicalFireComponent
{
    public float RemainingSeconds;
    public float InitialSeconds;
    public int RadiusTiles;
    public int SmokeRadiusTiles;
    public float HeatOutput;
    public float SourceDieselVolume;
}

public struct CombatUnitComponent
{
    public byte FactionId;             // 0 = Player, 1 = Nomads
    public byte IsMilitarySelectable;  // 1 = LMB box select; 0 = Alt+LMB civil/support
    public ushort ControlGroupMask;    // bits 1..9
    public float MaxHp;
    public float CurrentHp;
    public float AttackDamage;
    public float AttackRange;
    public float AttackCooldown;
    public float CooldownTimer;
    public float Ammo;
    public float MaxAmmo;
    public float FrontFatigue;
    public float MoveOrderX;
    public float MoveOrderY;
    public byte HasMoveOrder;
    public EntityId TargetEntity;
    public byte InCover;
    public byte IsSelected;
    public byte IsRaiderLooting;
    public float LootedDiesel;
    public float LootedSteel;
    public ArmorClass Armor;
    public UnitStance Stance;
    public byte GarrisonCount;
}

public struct DualFactoryComponent
{
    public byte MilitaryMode;      // 0 = Civil (Tractors/Snowplows), 1 = Military (Half-Tracks)
    public byte IsRetooling;
    public float RetoolProgress;   // 0..100
    public float ProductionProgress;
    public byte QueuedUnitKind;    // Front of queue (compat mirror of QueueSlot0)
    public byte QueueCount;        // 0..4
    public byte QueueSlot1;
    public byte QueueSlot2;
    public byte QueueSlot3;

    public bool TryEnqueue(byte unitKind)
    {
        if (QueueCount >= 4) return false;
        switch (QueueCount)
        {
            case 0: QueuedUnitKind = unitKind; break;
            case 1: QueueSlot1 = unitKind; break;
            case 2: QueueSlot2 = unitKind; break;
            case 3: QueueSlot3 = unitKind; break;
        }
        QueueCount++;
        return true;
    }

    public byte PopFront()
    {
        if (QueueCount == 0) return 0;
        byte front = QueuedUnitKind;
        QueuedUnitKind = QueueSlot1;
        QueueSlot1 = QueueSlot2;
        QueueSlot2 = QueueSlot3;
        QueueSlot3 = 0;
        QueueCount--;
        if (QueueCount == 0) QueuedUnitKind = 0;
        return front;
    }
}

public struct StrategicMilestonesState
{
    public byte SurvivedFirstBlizzard;
    public byte RepelledFirstNomadRaid;
    public byte RebuiltFromBlueprint;
    public byte ZeroSoftlockVerified;
    public byte FirstRaidSpawned;
    public int TotalRaidersDestroyed;
    public int TotalBuildingsDestroyed;
    public int TotalBuildingsRebuilt;
    public int TotalRuinsCannibalized;
    public int TotalRuinsFortified;
    public int TotalChemicalFires;

    public void MixIntoHash(ref StateHasher h)
    {
        h.MixByte(SurvivedFirstBlizzard);
        h.MixByte(RepelledFirstNomadRaid);
        h.MixByte(RebuiltFromBlueprint);
        h.MixByte(ZeroSoftlockVerified);
        h.MixByte(FirstRaidSpawned);
        h.MixInt32(TotalRaidersDestroyed);
        h.MixInt32(TotalBuildingsDestroyed);
        h.MixInt32(TotalBuildingsRebuilt);
        h.MixInt32(TotalRuinsCannibalized);
        h.MixInt32(TotalRuinsFortified);
        h.MixInt32(TotalChemicalFires);
    }
}
