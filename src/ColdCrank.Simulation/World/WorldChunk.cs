using ColdCrank.Simulation.Core;

namespace ColdCrank.Simulation.World;

public enum WorldZone : byte
{
    Zone0Core = 0,
    Zone1IndustrialBelt = 1,
    Zone2DeepFrontier = 2,
}

public struct SurfaceCell
{
    public byte SnowDepth;
    public byte RubbleLevel;
    public byte SpilledDiesel;
    public byte FireIntensity;
    public byte RoadTier;
    public byte TerrainKind; // 0=Open, 1=IceRidgeImpassable, 2=OilDeposit, 3=OreDeposit, 4=ChemicalDeposit
}

public struct VisibilityCell
{
    public byte OpticalMask;
    public byte RadarMask;
    public byte SmokeDensity;
}

public sealed class WorldChunk
{
    public readonly ChunkCoord Coord;
    public readonly WorldZone Zone;
    public bool IsDormant;
    public bool DirtyThermal;
    public bool DirtySurface;
    public bool DirtyVisibility;
    public byte IsPopulated;

    public readonly ushort OilDepositRichness;
    public readonly ushort OreDepositRichness;
    public readonly ushort ChemicalDepositRichness;

    public readonly SurfaceCell[] Surface;
    public readonly float[] Thermal;
    public readonly VisibilityCell[] Visibility;

    public WorldChunk(
        ChunkCoord coord,
        WorldZone zone,
        ushort oilRichness,
        ushort oreRichness,
        ushort chemicalRichness)
    {
        Coord = coord;
        Zone = zone;
        OilDepositRichness = oilRichness;
        OreDepositRichness = oreRichness;
        ChemicalDepositRichness = chemicalRichness;
        DirtyThermal = true;
        DirtySurface = true;
        DirtyVisibility = true;

        Surface = new SurfaceCell[SimConstants.ChunkCellCount];
        Thermal = new float[SimConstants.ChunkCellCount];
        Visibility = new VisibilityCell[SimConstants.ChunkCellCount];
    }

    public int OriginTileX => Coord.X * SimConstants.ChunkSize;
    public int OriginTileY => Coord.Y * SimConstants.ChunkSize;

    public static int CellIndex(int localX, int localY) => (localY * SimConstants.ChunkSize) + localX;
}
