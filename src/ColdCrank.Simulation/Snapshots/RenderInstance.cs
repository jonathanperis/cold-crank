namespace ColdCrank.Simulation.Snapshots;

/// <summary>
/// Unmanaged blittable instance record exported read-only to Godot MultiMeshInstance3D.
/// </summary>
public struct RenderInstance
{
    public uint EntityRawId;
    public float PrevX;
    public float PrevY;
    public float CurrX;
    public float CurrY;
    public byte RotationStep45;
    public byte VisualKind;
    public byte StateColorCode; // 0 = neutral, 1 = amber warm/active, 2 = cyan tech/engineer, 3 = red alert/cold
    public byte FactionId;
}
