using ColdCrank.Simulation.Core;
using ColdCrank.Simulation.Ecs;

namespace ColdCrank.Simulation.Components;

public enum RivalFactionId : byte
{
    Player = 0,
    Nomads = 1,
    TrenchState = 2,
    RailConsortium = 3,
}

public enum DiplomacyStatus : byte
{
    Hostile = 0,
    Truce = 1,
    Trade = 2,
    Subjugated = 3,
}

public struct FactionDiplomacyState
{
    public RivalFactionId Faction;
    public DiplomacyStatus Status;
    public float TruceRemainingSeconds;
    public int DealsCompleted;
    public int Standing;
    public EntityId OutpostEntity;
    public float CooldownSeconds;
    public int TradeDealsCount;

    public void MixIntoHash(ref StateHasher h)
    {
        h.MixByte((byte)Faction);
        h.MixByte((byte)Status);
        h.MixFloat(TruceRemainingSeconds);
        h.MixInt32(DealsCompleted);
        h.MixInt32(Standing);
        h.MixUInt32(OutpostEntity.Raw);
        h.MixFloat(CooldownSeconds);
        h.MixInt32(TradeDealsCount);
    }
}

public struct M5UnitKindComponent
{
    public VisualKind Kind;
    public RivalFactionId Faction;
}

public struct ArmoredTrainComponent
{
    public byte FactionId;
    public float RailMinX;
    public float RailMaxX;
    public int RailY;
    public sbyte Direction;            // +1 east, -1 west
    public byte HaltedByBrokenRail;
    public int HaltedRailTileX;
    public float CargoSteel;
    public float CargoDiesel;
    public byte IsIncendiary;          // 1 for Rail Consortium armored trains
    public sbyte DirX;                 // 2D rail unit step X (-1, 0, +1)
    public sbyte DirY;                 // 2D rail unit step Y (-1, 0, +1)
}

public struct ArtilleryComponent
{
    public byte FactionId;
    public byte FireOnRadarBlip;
    public float DispersionRadius;
    public float AmmoPerSalvo;
    public float SalvoCooldown;
    public float SalvoTimer;
    public int TotalSalvosFired;
    public int TotalBlindBlipSalvos;
    public float FireMissionX;
    public float FireMissionY;
    public byte HasFireMission;
}

public struct DiplomaticConvoyComponent
{
    public RivalFactionId TargetFaction;
    public byte ActionKind;            // 1=Nomad Tribute, 2=Trench Truce, 3=Consortium Trade
    public float PayloadSteel;
    public float PayloadDiesel;
    public float PayloadChemicals;
    public float TargetX;
    public float TargetY;
    public byte Delivered;
}

public struct M5MilestonesState
{
    public byte ArmoredTrainOperational;
    public byte RailSabotageHaltedTrain;
    public byte ArtilleryRadarSalvoFired;
    public byte DiplomacyDealDelivered;
    public byte RivalOutpostCapturedIntact;
    public byte RivalVsRivalSkirmishObserved;
    public int TotalRefugeesAbsorbed;
    public int TotalDiplomaticDeals;
    public int TotalArtillerySalvos;
    public int TotalTrainsHalted;

    public void MixIntoHash(ref StateHasher h)
    {
        h.MixByte(ArmoredTrainOperational);
        h.MixByte(RailSabotageHaltedTrain);
        h.MixByte(ArtilleryRadarSalvoFired);
        h.MixByte(DiplomacyDealDelivered);
        h.MixByte(RivalOutpostCapturedIntact);
        h.MixByte(RivalVsRivalSkirmishObserved);
        h.MixInt32(TotalRefugeesAbsorbed);
        h.MixInt32(TotalDiplomaticDeals);
        h.MixInt32(TotalArtillerySalvos);
        h.MixInt32(TotalTrainsHalted);
    }
}
