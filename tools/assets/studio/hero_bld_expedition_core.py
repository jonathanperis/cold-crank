#!/usr/bin/env python3
"""Studio Hero v2 1:1 Rebuild — Asset #2: Expedition Core (`bld_expedition_core`).

Matches docs/assets/bld_expedition_core/01_concept_alone.jpg & 03_turnaround_angles.jpg:
  - Battered octagonal poured-concrete lower bastion (Z=0.00..1.44m) w/ shadow frieze,
    cast-iron tie brackets, overhanging cornice deck slab, and 8 radial sloped buttresses
  - Front (-Y) overhanging concrete blast-door porch w/ contoured snow cap, heavy cheek
    walls, recessed armored double-leaf riveted steel blast doors, and warm amber soffit lamp
  - Cantilevered octagonal command cupola (Z=1.42..2.16m) w/ 5 panoramic recessed visor
    window bays (Front, FL, FR, Left, Right) using VisorUV warm interior tungsten pockets,
    steel mullions, rear-right maintenance door + ladder, and upper perimeter safety railings
  - Chamfered octagonal roof turret penthouse (Z=2.16..2.46m) w/ 2 angled intake louvers,
    2 bolted access hatches, cylindrical vents, twin comms whip antennas, and snow patches
  - Rear (+Y) twin beveled generator housings w/ 6-slat louvers, lower flanged collector
    pipes, central control manifold + twin U-bend crossover pipes, small dial gauges, and
    twin tall tapered open-rim riveted smokestacks w/ horizontal tie-ins & full cage ladders

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/hero_bld_expedition_core.py
"""

import math
import os
import sys
import tempfile
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from hero_bake_kit import HeroSceneBuilder, OUT_DIR, create_bunker_materials, reset_scene


def _add_visor_pane(b: HeroSceneBuilder, name: str, angle_deg: float, apothem_bot: float,
                    apothem_top: float, z_bot: float, z_top: float, width_frac: float, mat,
                    uv_weight: float = 3.2):
    """Creates a sloped panoramic visor glazing quad aligned to an octagon facet with VisorUV."""
    ang = math.radians(angle_deg)
    fn = Vector((math.cos(ang), math.sin(ang), 0.0))
    right = Vector((-math.sin(ang), math.cos(ang), 0.0))
    hw_bot = apothem_bot * math.tan(math.pi / 8.0) * width_frac
    hw_top = apothem_top * math.tan(math.pi / 8.0) * width_frac

    c_bot = fn * apothem_bot + Vector((0.0, 0.0, z_bot))
    c_top = fn * apothem_top + Vector((0.0, 0.0, z_top))
    p0 = c_bot - right * hw_bot
    p1 = c_bot + right * hw_bot
    p2 = c_top + right * hw_top
    p3 = c_top - right * hw_top

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("VisorUV")
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bm.normal_update()
    f.normal_update()
    if f.normal.dot(fn) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=[f])
    f.smooth = False

    mesh = bpy.data.meshes.new(f"{b.name}_{name}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    b.parts.append((obj, True, uv_weight))
    return obj


def _add_radial_buttress(b: HeroSceneBuilder, name: str, angle_deg: float, mat_conc, mat_snow,
                         z_top: float = 1.48, w_bot: float = 0.34, w_top: float = 0.24,
                         r_bot_in: float = 1.48, r_bot_out: float = 2.06,
                         r_top_in: float = 1.38, r_top_out: float = 1.72, seed: int = 1):
    """Massive sloped radial poured-concrete corner buttress with top snow cap."""
    ang = math.radians(angle_deg)
    rad = Vector((math.cos(ang), math.sin(ang), 0.0))
    tan = Vector((-math.sin(ang), math.cos(ang), 0.0))
    hb, ht = w_bot * 0.5, w_top * 0.5

    bm = bmesh.new()
    pts = [
        rad * r_bot_in - tan * hb,
        rad * r_bot_out - tan * hb,
        rad * r_bot_out + tan * hb,
        rad * r_bot_in + tan * hb,
        rad * r_top_in - tan * ht + Vector((0, 0, z_top)),
        rad * r_top_out - tan * ht + Vector((0, 0, z_top)),
        rad * r_top_out + tan * ht + Vector((0, 0, z_top)),
        rad * r_top_in + tan * ht + Vector((0, 0, z_top)),
    ]
    vs = [bm.verts.new(p) for p in pts]
    faces = [
        (vs[0], vs[3], vs[2], vs[1]),
        (vs[4], vs[5], vs[6], vs[7]),
        (vs[0], vs[1], vs[5], vs[4]),
        (vs[1], vs[2], vs[6], vs[5]),
        (vs[2], vs[3], vs[7], vs[6]),
        (vs[3], vs[0], vs[4], vs[7]),
    ]
    for fverts in faces:
        bm.faces.new(fverts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.020, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_conc, smooth_angle_deg=35.0, uv_weight=1.25)

    # Subtle wind-packed snow pillow atop sloped buttress head
    c_top = rad * (0.5 * (r_top_in + r_top_out)) + Vector((0.0, 0.0, z_top + 0.008))
    b.add_contoured_snow_pad(
        f"{name}_snow", c_top, ((r_top_out - r_top_in) * 0.88, w_top * 0.88),
        0.032, mat_snow, seed=seed, rot_z=ang, uv_weight=0.45,
    )


def _add_open_stack_rim(b: HeroSceneBuilder, name: str, cx: float, cy: float, z_bot: float,
                        z_top: float, r_outer: float, r_inner: float, segs: int, mat_rim, mat_soot):
    """Hollow flared riveted chimney crown rim + dark inner soot bore (open top matching concept!)."""
    bm = bmesh.new()
    v_bo, v_to, v_ti, v_bi = [], [], [], []
    z_bore_bot = z_top - 0.34
    for i in range(segs):
        a = 2.0 * math.pi * (i / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        v_bo.append(bm.verts.new((cx + ca * r_outer * 0.94, cy + sa * r_outer * 0.94, z_bot)))
        v_to.append(bm.verts.new((cx + ca * r_outer, cy + sa * r_outer, z_top)))
        v_ti.append(bm.verts.new((cx + ca * r_inner, cy + sa * r_inner, z_top)))
        v_bi.append(bm.verts.new((cx + ca * r_inner * 0.92, cy + sa * r_inner * 0.92, z_bore_bot)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((v_bo[i], v_bo[ni], v_to[ni], v_to[i]))
        bm.faces.new((v_to[i], v_to[ni], v_ti[ni], v_ti[i]))
        bm.faces.new((v_ti[i], v_ti[ni], v_bi[ni], v_bi[i]))
    bm.faces.new(list(reversed(v_bi)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v.co.z > z_top - 0.01 for v in e.verts)],
                    offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    b._finish_bm(name, bm, mat_rim, smooth_angle_deg=48.0, uv_weight=0.75)

    # Dark charred soot plug at bottom of visible bore so zero sky leaks inside
    b.add_cylinder(f"{name}_soot", (cx, cy, z_bore_bot + 0.02), r_inner * 0.90, r_inner * 0.90, 0.04, 18, mat_soot, uv_weight=0.35)


def build_hero_expedition_core():
    reset_scene()
    tmp_dir = tempfile.mkdtemp(prefix="coldcrank_exp_core_v2_")
    mats = create_bunker_materials(tmp_dir)
    soot_bore = bpy.data.materials.new("Mat_ExpCore_SootBore")
    soot_bore.use_nodes = True
    _bsdf_b = next(n for n in soot_bore.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    _bsdf_b.inputs["Base Color"].default_value = (0.006, 0.006, 0.006, 1.0)
    _bsdf_b.inputs["Roughness"].default_value = 0.96
    _bsdf_b.inputs["Metallic"].default_value = 0.02
    b = HeroSceneBuilder("bld_expedition_core")

    # ------------------------------------------------------------------
    # 1. Grounded Battered Octagonal Lower Bastion + Frieze + Deck Slab
    # ------------------------------------------------------------------
    b.add_octagonal_frustum("bastion_core", (0.0, 0.0), 0.00, 1.36, 1.78, 1.54, mats["concrete"], bevel=0.022, uv_weight=1.45)
    # Recessed horizontal dark concrete/iron shadow frieze below upper parapet cornice
    b.add_octagonal_frustum("bastion_frieze", (0.0, 0.0), 1.18, 1.31, 1.59, 1.58, mats["iron"], bevel=0.008, uv_weight=0.9)
    # Cast-iron tie brackets studding the horizontal frieze band on every facet
    for k in range(8):
        ang_deg = k * 45.0
        ang = math.radians(ang_deg)
        fn = Vector((math.cos(ang), math.sin(ang), 0.0))
        rt = Vector((-math.sin(ang), math.cos(ang), 0.0))
        for off_t in (-0.36, 0.0, 0.36):
            if k == 6 and abs(off_t) < 0.1:
                continue  # clear front porch lintel center
            pos = fn * 1.60 + rt * off_t + Vector((0.0, 0.0, 1.245))
            b.add_box(f"frieze_br_{k}_{off_t:.2f}", pos, (0.06, 0.055, 0.12), mats["pipe"], rot=(0.0, 0.0, ang), bevel=0.006, uv_weight=0.35)

    # Lower deck overhanging cornice parapet slab
    b.add_octagonal_frustum("bastion_deck", (0.0, 0.0), 1.32, 1.44, 1.58, 1.62, mats["concrete"], bevel=0.018, uv_weight=1.35)
    # Subtle snow drifts tucked on outer rim of lower concrete deck
    for k, ang_deg in enumerate((270.0, 225.0, 315.0, 180.0, 0.0, 135.0, 45.0)):
        ang = math.radians(ang_deg)
        c = Vector((math.cos(ang) * 1.40, math.sin(ang) * 1.40, 1.445))
        b.add_contoured_snow_pad(f"deck_snow_{k}", c, (0.28, 0.56), 0.026, mats["snow"], seed=10 + k * 7, rot_z=ang, uv_weight=0.38)

    # 8 Radial Massive Sloped Corner Buttresses seated flush on octagon vertices
    for k in range(8):
        _add_radial_buttress(b, f"buttress_{k}", 22.5 + k * 45.0, mats["concrete"], mats["snow"], seed=20 + k * 11)

    # Symmetrical standardized Cold Crank Y=0.880m 12-bolt pipe sockets on open -X / +X octagon bays
    b.add_trapezoid("pier_socket_L", (-1.76, 0.00, 0.34), (0.36, 0.44), (0.30, 0.36), 0.68, mats["concrete"], shift_top_xy=(0.03, 0.0), bevel=0.016, uv_weight=1.05)
    b.add_trapezoid("pier_socket_R", (1.76, 0.00, 0.34), (0.36, 0.44), (0.30, 0.36), 0.68, mats["concrete"], shift_top_xy=(-0.03, 0.0), bevel=0.016, uv_weight=1.05)
    b.add_standard_pipe_socket("pipe_socket_L", (-1.50, 0.00, 0.880), (-1.0, 0.0, 0.0), 0.480, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)
    b.add_standard_pipe_socket("pipe_socket_R", (1.50, 0.00, 0.880), (1.0, 0.0, 0.0), 0.480, mats["pipe"], mats["iron"], mats["pipe"], soot_bore)

    # Lower deck perimeter safety railings (open cleanly across rear twin smokestacks)
    b.add_octagonal_railing("rail_lower", (0.0, 0.0), 1.44, 1.53, 0.21, mats["iron"], skip_back_half_x=0.86, uv_weight=0.30)

    # ------------------------------------------------------------------
    # 2. Front (-Y) Overhanging Concrete Blast-Door Porch & Armored Doors
    # ------------------------------------------------------------------
    # Ground threshold concrete apron pad
    b.add_box("porch_pad", (0.0, -1.86, 0.03), (1.28, 0.44, 0.06), mats["concrete"], bevel=0.012, uv_weight=1.0)
    # Cheek side walls framing the recessed blast-door alcove
    for sx in (-1.0, 1.0):
        b.add_trapezoid(
            f"porch_cheek_{'L' if sx < 0 else 'R'}",
            (sx * 0.62, -1.82, 0.50),
            (0.16, 0.52), (0.15, 0.44), 1.00,
            mats["concrete"], shift_top_xy=(0.0, 0.04), bevel=0.016, uv_weight=1.15,
        )
    # Thick overhanging concrete lintel brow slab + snow blanket
    b.add_box("porch_lintel", (0.0, -1.81, 1.06), (1.44, 0.56, 0.20), mats["concrete"], bevel=0.020, uv_weight=1.35)
    b.add_contoured_snow_pad("porch_snow", (0.0, -1.82, 1.168), (1.18, 0.42), 0.034, mats["snow"], seed=91, uv_weight=0.55)

    # Recessed dark steel door jamb + warm amber threshold lamp under soffit
    b.add_box("door_frame_top", (0.0, -1.69, 0.92), (1.08, 0.14, 0.08), mats["iron"], bevel=0.008, uv_weight=0.8)
    for sx in (-1.0, 1.0):
        b.add_box(f"door_frame_side_{'L' if sx < 0 else 'R'}", (sx * 0.50, -1.69, 0.48), (0.09, 0.14, 0.88), mats["iron"], bevel=0.008, uv_weight=0.8)
    b.add_box("door_lintel_lamp", (0.0, -1.80, 0.952), (0.58, 0.08, 0.028), mats["lintel_light"], bevel=0.003, uv_weight=1.8)

    # Double-leaf riveted armored steel blast doors recessed cleanly at Y=-1.68
    b.add_box("blast_door_back", (0.0, -1.64, 0.47), (0.94, 0.08, 0.84), mats["iron"], bevel=0.006, uv_weight=1.4)
    for sx in (-1.0, 1.0):
        tag = "L" if sx < 0 else "R"
        b.add_box(f"blast_leaf_{tag}", (sx * 0.228, -1.685, 0.47), (0.435, 0.045, 0.80), mats["pipe"], bevel=0.008, uv_weight=1.65)
        # Upper & lower recessed reinforcement coffer frames
        for pz in (0.64, 0.29):
            b.add_box(f"blast_coffer_{tag}_{pz:.2f}", (sx * 0.228, -1.706, pz), (0.31, 0.024, 0.24), mats["steel"], bevel=0.005, uv_weight=1.2)
            # Small corner rivet studs
            for rx in (-0.12, 0.12):
                for rz in (-0.09, 0.09):
                    b.add_cylinder(
                        f"door_riv_{tag}_{pz:.2f}_{rx:.2f}_{rz:.2f}",
                        (sx * 0.228 + rx, -1.718, pz + rz), 0.011, 0.011, 0.016, 6, mats["iron"],
                        rot=(math.pi * 0.5, 0.0, 0.0), uv_weight=0.14,
                    )
        # Vertical armored latch bar near center seam
        b.add_box(f"blast_latch_{tag}", (sx * 0.055, -1.720, 0.47), (0.032, 0.026, 0.20), mats["iron"], bevel=0.004, uv_weight=0.5)

    # ------------------------------------------------------------------
    # 3. Cantilevered Octagonal Command Cupola + 5 Panoramic Visor Bays
    # ------------------------------------------------------------------
    b.add_octagonal_frustum("cupola_base", (0.0, 0.0), 1.42, 1.69, 1.18, 1.16, mats["concrete"], bevel=0.016, uv_weight=1.35)
    # Recessed inner glazing core drum + solid rear armor backing
    b.add_octagonal_frustum("cupola_glass_core", (0.0, 0.0), 1.68, 1.98, 1.10, 1.22, mats["iron"], bevel=0.006, uv_weight=1.0)
    # Sloped upper armored visor brow & overhanging concrete roof cornice
    b.add_octagonal_frustum("cupola_brow", (0.0, 0.0), 1.96, 2.06, 1.24, 1.33, mats["concrete"], bevel=0.016, uv_weight=1.35)
    b.add_octagonal_frustum("cupola_roof", (0.0, 0.0), 2.04, 2.16, 1.36, 1.35, mats["concrete"], bevel=0.018, uv_weight=1.55)

    # 5 Panoramic recessed visor window bays (Front 270°, FL 225°, FR 315°, Left 180°, Right 0°)
    # Keep Rear 45°/90°/135° armored solid concrete with exhaust duct tie-ins!
    visor_facets = [
        ("visor_front", 270.0, mats["visor_lit"]),
        ("visor_FL", 225.0, mats["visor_dim"]),
        ("visor_FR", 315.0, mats["visor_lit"]),
        ("visor_L", 180.0, mats["visor_dark"]),
        ("visor_R", 0.0, mats["visor_dark"]),
    ]
    for vname, ang_deg, vmat in visor_facets:
        _add_visor_pane(b, vname, ang_deg, 1.135, 1.245, 1.71, 1.94, 0.84, vmat, uv_weight=3.2)
        # Angled heavy steel corner & mid mullions framing each bay cleanly
        ang = math.radians(ang_deg)
        fn = Vector((math.cos(ang), math.sin(ang), 0.0))
        rt = Vector((-math.sin(ang), math.cos(ang), 0.0))
        for m_frac in (-0.42, 0.0, 0.42):
            off = m_frac * 1.18 * math.tan(math.pi / 8.0) * 2.0
            p0 = fn * 1.145 + rt * off + Vector((0.0, 0.0, 1.69))
            p1 = fn * 1.260 + rt * off + Vector((0.0, 0.0, 1.97))
            b.add_cyl_between(f"{vname}_mul_{m_frac:.2f}", p0, p1, 0.026, 0.026, 6, mats["iron"], uv_weight=0.45)

    # Heavy concrete corner piers framing all 8 upper cupola vertices flush along miter seams
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        fn = Vector((math.cos(ang), math.sin(ang), 0.0))
        p0 = fn * 1.19 + Vector((0.0, 0.0, 1.66))
        p1 = fn * 1.32 + Vector((0.0, 0.0, 2.02))
        b.add_cyl_between(f"cupola_pier_{k}", p0, p1, 0.056, 0.066, 6, mats["concrete"], uv_weight=0.65)

    # Rear-right side steel maintenance hatch door + ladder onto cupola deck
    rr_ang = math.radians(45.0)
    rr_n = Vector((math.cos(rr_ang), math.sin(rr_ang), 0.0))
    rr_p = rr_n * 1.19 + Vector((0.0, 0.0, 1.72))
    b.add_box("cupola_side_door", rr_p, (0.09, 0.34, 0.56), mats["pipe"], rot=(0.0, 0.0, rr_ang), bevel=0.010, uv_weight=1.35)
    b.add_ladder("cupola_access_ladder", Vector((1.21, 0.42, 1.44)), 0.72, 0.22, (1.0, 0.0, 0.0), mats["iron"], rung_step=0.18, uv_weight=0.40)

    # Upper deck perimeter safety railings (skip narrow rear duct band)
    b.add_octagonal_railing("rail_upper", (0.0, 0.0), 2.16, 1.29, 0.20, mats["iron"], skip_back_half_x=0.72, uv_weight=0.30)

    # ------------------------------------------------------------------
    # 4. Chamfered Roof Turret Penthouse + Louvers, Hatches, Whip Antennas
    # ------------------------------------------------------------------
    b.add_octagonal_frustum("roof_turret", (0.0, 0.0), 2.14, 2.46, 0.88, 0.74, mats["concrete"], bevel=0.022, uv_weight=1.6)
    # Two slanted iron air-intake louver vents on front-left & front-right turret faces
    for tag, ang_deg in (("FL", 225.0), ("FR", 315.0)):
        ang = math.radians(ang_deg)
        fn = Vector((math.cos(ang), math.sin(ang), 0.0))
        vc = fn * 0.81 + Vector((0.0, 0.0, 2.30))
        b.add_louver_panel(f"turret_vent_{tag}", vc, 0.30, 0.19, 4, (fn.x, fn.y, 0.34), mats["iron"], mats["pipe"], uv_weight=1.9)
    # Large bolted steel roof access hatch + secondary hatch + 2 cylindrical vent caps
    b.add_box("roof_hatch_R", (0.34, 0.16, 2.49), (0.34, 0.32, 0.07), mats["pipe"], bevel=0.010, uv_weight=1.2)
    b.add_box("roof_hatch_C", (-0.12, -0.02, 2.48), (0.28, 0.26, 0.05), mats["steel"], bevel=0.008, uv_weight=1.0)
    b.add_cylinder("roof_vent_1", (-0.36, -0.22, 2.50), 0.085, 0.075, 0.09, 12, mats["iron"], bevel=0.006, uv_weight=0.7)
    b.add_cylinder("roof_vent_2", (-0.42, 0.20, 2.49), 0.068, 0.062, 0.07, 12, mats["pipe"], bevel=0.006, uv_weight=0.6)
    # Comms antenna mast plinth + twin slender vertical whip antennas
    b.add_box("antenna_base", (0.08, 0.38, 2.49), (0.20, 0.16, 0.07), mats["iron"], bevel=0.008, uv_weight=0.7)
    b.add_cyl_between("antenna_whip_1", (0.05, 0.38, 2.52), (0.05, 0.38, 2.94), 0.010, 0.005, 6, mats["iron"], uv_weight=0.25)
    b.add_cyl_between("antenna_whip_2", (0.14, 0.40, 2.52), (0.14, 0.40, 2.82), 0.009, 0.005, 6, mats["iron"], uv_weight=0.25)
    # Clean chamfered turret & upper concrete deck (snow painted organically as wispy drifts in paint_top.jpg)

    # ------------------------------------------------------------------
    # 5. Rear (+Y) Twin Generator Housings & Tall Open-Rim Smokestacks
    # ------------------------------------------------------------------
    # Central recessed manifold control box + twin U-bend crossover pipes
    b.add_box("rear_manifold_box", (0.0, 1.72, 0.36), (0.48, 0.38, 0.58), mats["steel"], bevel=0.018, uv_weight=1.15)
    for side, sx in (("L", -0.56), ("R", 0.56)):
        # Beveled armored generator base housing + plinth skirt + top cap collar
        b.add_box(f"gen_skirt_{side}", (sx, 1.76, 0.08), (0.64, 0.62, 0.16), mats["concrete"], bevel=0.016, uv_weight=0.95)
        b.add_box(f"gen_box_{side}", (sx, 1.76, 0.49), (0.56, 0.56, 0.72), mats["steel"], bevel=0.022, uv_weight=1.45)
        b.add_box(f"gen_cap_{side}", (sx, 1.76, 0.88), (0.60, 0.60, 0.08), mats["iron"], bevel=0.012, uv_weight=1.0)
        b.add_louver_panel(f"gen_louver_{side}", (sx, 2.045, 0.48), 0.38, 0.40, 6, (0.0, 1.0, 0.0), mats["iron"], mats["pipe"], uv_weight=2.1)

        # Tall tapered gunmetal-soot smokestack shaft (open top bore matching concept!)
        b.add_cylinder(f"stack_shaft_{side}", (sx, 1.76, 1.88), 0.215, 0.165, 1.98, 26, mats["stack"], uv_weight=1.4)
        for fz, fr in ((0.96, 0.238), (1.46, 0.218), (1.98, 0.200), (2.48, 0.188)):
            b.add_cylinder(f"stack_ring_{side}_{fz:.2f}", (sx, 1.76, fz), fr, fr, 0.055, 26, mats["iron"], bevel=0.008, uv_weight=0.6)
        _add_open_stack_rim(b, f"stack_rim_{side}", sx, 1.76, 2.86, 3.02, 0.205, 0.135, 26, mats["iron"], mats["stack"])

        # Horizontal upper flue duct tying each smokestack directly into cupola rear wall
        b.add_swept_pipe(
            f"stack_tie_in_{side}",
            [(sx, 1.72, 1.74), (sx, 1.12, 1.74)],
            radius=0.105, segs=12, mat=mats["pipe"], flange_mat=mats["iron"], flanges=True, uv_weight=0.95,
        )
        # Side intake pipe elbows + tiny analog side gauge
        sgn = -1.0 if sx < 0 else 1.0
        b.add_swept_pipe(
            f"gen_elbow_{side}",
            [(sx + sgn * 0.34, 1.76, 0.10), (sx + sgn * 0.34, 1.76, 1.08), (sx, 1.76, 1.16)],
            radius=0.068, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.9,
        )
        b.add_pressure_gauge(f"gen_gauge_{side}", (sx + sgn * 0.30, 1.88, 0.62), 0.062, (0.0, 1.0, 0.0), mats["brass"], mats["gauge_dial"], uv_weight=3.2)

        # Full-height safety-cage ladder along outer rear face of each stack
        b.add_cage_ladder(f"stack_cage_{side}", (sx + sgn * 0.26, 1.90, 0.90), 1.98, 0.21, (sgn * 0.35, 0.94, 0.0), mats["iron"], rung_step=0.21, cage_start_h=0.45, uv_weight=0.35)

    # Twin vertical U-bend crossover pipes linking rear manifold into twin generator housings
    for sx in (-0.18, 0.18):
        b.add_swept_pipe(
            f"rear_ubend_{sx:.2f}",
            [(sx, 1.90, 0.56), (sx, 1.90, 1.24), (sx * 2.55, 1.90, 1.24), (sx * 2.55, 1.76, 1.24)],
            radius=0.072, segs=10, mat=mats["pipe"], flange_mat=mats["iron"], bend_radius=0.10, flanges=True, flange_every_bend=False, uv_weight=0.9,
        )
    # Cross-bracing tying both twin smokestacks together
    b.add_cyl_between("stack_brace_mid", (-0.56, 1.76, 1.74), (0.56, 1.76, 1.74), 0.022, 0.022, 8, mats["iron"], uv_weight=0.3)
    b.add_cyl_between("stack_brace_hi", (-0.56, 1.76, 2.38), (0.56, 1.76, 2.38), 0.022, 0.022, 8, mats["iron"], uv_weight=0.3)

    # ------------------------------------------------------------------
    # 6. Tight Ground-Hugging Perimeter Snow Aprons (nestled flush between buttresses)
    # ------------------------------------------------------------------
    for k, ang_deg in enumerate((0.0, 45.0, 135.0, 180.0, 225.0, 315.0)):
        ang = math.radians(ang_deg)
        c = Vector((math.cos(ang) * 1.72, math.sin(ang) * 1.72, 0.008))
        b.add_contoured_snow_pad(f"base_apron_{k}", c, (0.30, 0.62), 0.044, mats["snow"], seed=140 + k * 13, rot_z=ang, uv_weight=0.45, round_corners=True)

    out_glb = b.finalize_and_bake(
        stem="bld_expedition_core",
        out_dir=OUT_DIR,
        albedo_res=3072,
        aux_res=1024,
        normal_res=1024,
        ao_samples=4,
        ao_distance=0.72,
        mat_cls=1.0,
        tmp_dir=tmp_dir,
    )
    return out_glb


if __name__ == "__main__":
    build_hero_expedition_core()
