"""Phase C/D Heavy Dieselpunk Vehicles & Articulated Parts modeled 1:1 from turnaround sheets.

All vehicles face +X in Blender -> +X in Godot, grounded at Z=0.
All articulated parts keep intentional local pivots (y=6.85 dish, y=1.24 tank turret, X=[-0.5..0.5] pipe span).

Phase C Heroes (7):
  veh_snowplow, veh_halftrack, veh_medium_tank, veh_armored_train,
  part_radar_dish, part_tank_turret, part_pipe_segment
"""

import math
from .geo_kit import (
    StudioMeshBuilder,
    MAT_CONC, MAT_SNOW, MAT_STEEL, MAT_GLASS, MAT_FLUID, MAT_WINDOW_LIT, MAT_BEACON,
    C_CONC, C_CONC_DARK, C_CONC_LIGHT,
    C_STEEL, C_STEEL_MID, C_STEEL_LIGHT, C_IRON_DARK,
    C_RUST, C_RUST_DARK, C_BRASS, C_OLIVE, C_CYAN, C_AMBER,
    C_WARM_WIN, C_GLASS_DARK, C_WOOD, C_SNOW, C_SNOW_SHADOW, C_OCHRE, C_RED,
    C_TRENCH, C_CONSORTIUM, C_YELLOW_RAIDER, C_FURNACE, C_SMOKE,
)


def build_snowplow():
    """Heavy arctic tracked bulldozer snowplow w/ V-blade, hydraulic rams, louvered diesel hood, cab, winch & ripper."""
    b = StudioMeshBuilder("veh_snowplow")
    # Heavy twin crawler track pods with 5 bogie road wheels, sprockets & grouser lugs
    for sy in (-0.82, 0.82):
        b.crawler_track_unit(sy, x_min=-1.26, x_max=0.92, z_bot=0.0, height=0.70, width=0.46, wheels=5, skirt=True)
    # Armored belly pan & drive chassis
    b.box((-0.16, 0.0, 0.56), (1.96, 1.18, 0.44), C_IRON_DARK, MAT_STEEL, bevel=0.03)

    # Armored diesel engine hood with vertical slatted radiator grille (+X) & exposed side engine manifold pipes
    b.box((0.36, 0.0, 1.00), (1.28, 0.96, 0.68), C_STEEL_MID, MAT_STEEL, bevel=0.04)
    b.box((1.01, 0.0, 0.98), (0.06, 0.72, 0.52), C_IRON_DARK, MAT_STEEL)
    for gz in (0.80, 0.89, 0.98, 1.07, 1.16):
        b.box((1.04, 0.0, gz), (0.04, 0.64, 0.03), C_STEEL_LIGHT, MAT_STEEL)
    # Exposed side engine block & exhaust manifold + tall curved vertical stack
    for sy in (-1.0, 1.0):
        b.box((0.32, sy * 0.52, 0.94), (0.84, 0.14, 0.42), C_STEEL, MAT_STEEL)
        b.cyl((0.32, sy * 0.60, 0.96), 0.055, 0.055, 0.72, 8, C_RUST_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.68, 0.46, 1.56), 0.072, 0.062, 0.76, 10, C_IRON_DARK, MAT_STEEL)
    b.cyl((0.72, 0.46, 1.94), 0.082, 0.072, 0.14, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, 0.35, 0.0))

    # Boxy armored operator cab with recessed glazed windshield/doors & roof beacon lamps
    b.box((-0.62, 0.0, 1.38), (0.98, 1.16, 0.98), C_STEEL, MAT_STEEL, bevel=0.04)
    b.box((-0.62, 0.0, 1.89), (1.06, 1.24, 0.08), C_STEEL_LIGHT, MAT_STEEL, bevel=0.02)
    b.box((-0.62, 0.0, 1.95), (0.86, 1.02, 0.045), C_SNOW, MAT_SNOW, bevel=0.015)
    # Recessed twin split windshield panes (+X) + rear viewport + side door windows
    for wy in (-0.28, 0.28):
        b.box((-0.12, wy, 1.54), (0.06, 0.40, 0.34), C_GLASS_DARK, MAT_GLASS)
        b.box((-0.11, wy, 1.54), (0.04, 0.44, 0.04), C_IRON_DARK, MAT_STEEL)
    b.box((-1.12, 0.0, 1.56), (0.06, 0.52, 0.28), C_GLASS_DARK, MAT_GLASS)
    for sy in (-1.0, 1.0):
        b.box((-0.58, sy * 0.59, 1.54), (0.42, 0.05, 0.34), C_GLASS_DARK, MAT_GLASS)
    # Twin warm radiator headlights + twin roof amber work floodlights!
    for hy in (-0.36, 0.36):
        b.cyl((1.03, hy, 1.16), 0.085, 0.085, 0.08, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((1.07, hy, 1.16), 0.065, 0.065, 0.03, 10, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
        b.box((-0.18, hy * 1.15, 1.98), (0.14, 0.18, 0.12), C_IRON_DARK, MAT_STEEL)
        b.box((-0.10, hy * 1.15, 1.98), (0.04, 0.14, 0.09), C_WARM_WIN, MAT_BEACON)

    # Massive curved front V-blade snowplow + steel push beams + twin angled hydraulic rams!
    for sy in (-1.0, 1.0):
        # Curved plow wing built as upper/lower tilted steel moldboard panels
        b.box((1.52, sy * 0.58, 0.44), (0.14, 1.24, 0.52), C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, -0.28, -sy * 0.26), bevel=0.02)
        b.box((1.44, sy * 0.58, 0.88), (0.14, 1.24, 0.46), C_STEEL_MID, MAT_STEEL, rot=(0.0, 0.24, -sy * 0.26), bevel=0.02)
        # Scraper cutting edge at bottom
        b.box((1.62, sy * 0.58, 0.14), (0.10, 1.26, 0.14), C_RUST, MAT_STEEL, rot=(0.0, -0.35, -sy * 0.26))
        # Push frame beams & hydraulic pistons
        b.cyl_between((0.18, sy * 0.86, 0.42), (1.36, sy * 0.72, 0.34), 0.075, 0.075, 8, C_STEEL, MAT_STEEL)
        b.cyl_between((0.62, sy * 0.48, 1.26), (1.32, sy * 0.54, 0.62), 0.068, 0.048, 8, C_IRON_DARK, MAT_STEEL)
    # Central plow gusset wedge spine
    b.box((1.68, 0.0, 0.64), (0.14, 0.18, 0.94), C_IRON_DARK, MAT_STEEL, rot=(0.0, -0.10, 0.0))

    # Rear cylindrical auxiliary diesel drum, heavy cable winch & curved ripper tooth claw!
    b.cyl((-1.26, 0.0, 1.02), 0.24, 0.24, 0.78, 12, C_STEEL_MID, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.cyl((-1.32, 0.0, 0.64), 0.19, 0.19, 0.54, 12, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    for sy in (-0.42, 0.42):
        b.box((-1.36, sy, 0.68), (0.48, 0.10, 0.42), C_IRON_DARK, MAT_STEEL, bevel=0.02)
    b.cyl_between((-1.52, -0.22, 0.72), (-1.78, -0.22, 0.22), 0.065, 0.032, 6, C_STEEL_MID, MAT_STEEL)
    b.cyl_between((-1.52, 0.22, 0.72), (-1.78, 0.22, 0.22), 0.065, 0.032, 6, C_STEEL_MID, MAT_STEEL)
    b.box((-1.50, 0.0, 0.72), (0.18, 0.92, 0.16), C_STEEL, MAT_STEEL)

    return b.finalize_and_export(ao_dist=1.2)


def build_halftrack():
    """Armored diesel halftrack: lugged front wheels, rear crawler track pods, slatted grille, armored cab & turret-ready flatbed."""
    b = StudioMeshBuilder("veh_halftrack")
    # Heavy front rubber lugged steering wheels + axle + bumper w/ tow hooks
    b.wheel_pair(1.06, half_track=0.78, radius=0.40, width=0.28, tread_lugs=10)
    b.cyl((1.06, 0.0, 0.40), 0.085, 0.085, 1.48, 8, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((1.50, 0.0, 0.48), (0.16, 1.62, 0.18), C_STEEL_LIGHT, MAT_STEEL, bevel=0.02)
    for ty in (-0.42, 0.42):
        b.box((1.60, ty, 0.48), (0.10, 0.08, 0.14), C_IRON_DARK, MAT_STEEL)

    # Rear twin crawler track units w/ road wheels, idlers & mudguard skirts
    for sy in (-0.76, 0.76):
        b.crawler_track_unit(sy, x_min=-1.36, x_max=0.14, z_bot=0.0, height=0.66, width=0.40, wheels=4, skirt=False)
    # Main heavy steel ladder chassis frame
    b.box((-0.10, 0.0, 0.56), (2.78, 1.12, 0.24), C_IRON_DARK, MAT_STEEL)

    # Sloped armored engine hood, flared front wheel fenders, vertical slatted radiator grille & twin headlights
    b.box((0.92, 0.0, 0.94), (1.06, 0.88, 0.62), C_STEEL_MID, MAT_STEEL, bevel=0.04)
    for sy in (-1.0, 1.0):
        b.box((1.02, sy * 0.66, 0.84), (0.76, 0.46, 0.12), C_STEEL, MAT_STEEL, bevel=0.02)
        b.box((1.42, sy * 0.56, 0.88), (0.12, 0.18, 0.18), C_IRON_DARK, MAT_STEEL)
        b.cyl((1.49, sy * 0.56, 0.88), 0.072, 0.072, 0.04, 10, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
    b.box((1.46, 0.0, 0.92), (0.06, 0.72, 0.48), C_IRON_DARK, MAT_STEEL)
    for gy in (-0.28, -0.18, -0.09, 0.0, 0.09, 0.18, 0.28):
        b.box((1.50, gy, 0.92), (0.04, 0.032, 0.42), C_STEEL_LIGHT, MAT_STEEL)

    # Angled armored cab with narrow hinged slit viewports
    b.trapezoid_box((0.28, 0.0, 1.24), 0.78, 1.38, 0.64, 1.24, 0.72, C_STEEL_MID, MAT_STEEL)
    for wy in (-0.28, 0.28):
        b.box((0.63, wy, 1.36), (0.08, 0.36, 0.14), C_IRON_DARK, MAT_STEEL)
        b.box((0.66, wy, 1.36), (0.03, 0.28, 0.06), C_GLASS_DARK, MAT_GLASS)
    for sy in (-1.0, 1.0):
        b.box((0.28, sy * 0.68, 1.32), (0.36, 0.06, 0.22), C_IRON_DARK, MAT_STEEL)

    # Rear armored open-top cargo troop/weapon flatbed + slatted steel sideboards + stowage crates/drums
    b.box((-0.78, 0.0, 0.78), (1.48, 1.62, 0.14), C_STEEL, MAT_STEEL, bevel=0.02)
    for sy in (-1.0, 1.0):
        b.box((-0.78, sy * 0.78, 1.08), (1.48, 0.08, 0.50), C_STEEL_MID, MAT_STEEL, bevel=0.015)
        for rx in (-1.36, -0.96, -0.56, -0.18):
            b.box((rx, sy * 0.83, 1.08), (0.06, 0.05, 0.52), C_IRON_DARK, MAT_STEEL)
    # Tailgate + cyan additive indicator bar matching legacy rig readability
    b.box((-1.50, 0.0, 1.08), (0.08, 1.56, 0.50), C_STEEL_MID, MAT_STEEL)
    b.box((-1.55, 0.0, 1.06), (0.04, 0.86, 0.11), C_CYAN, MAT_FLUID)
    # Cargo crates & drums tucked cleanly away from central turret ring (-0.42, 0, 1.42)
    b.crate(-1.12, -0.44, 0.86, w=0.42, d=0.34, h=0.32, rgb=C_OLIVE)
    b.drum(-1.14, 0.44, 0.86, r=0.14, h=0.42, rgb=C_RUST_DARK)
    b.drum(-0.82, 0.50, 0.86, r=0.14, h=0.42, rgb=C_STEEL)

    # Turret ring collar matching SimBridgeNode.cs exact mount (-0.42, 0, 1.42..1.52!)
    b.cyl((-0.42, 0.0, 1.24), 0.52, 0.52, 0.42, 16, C_STEEL, MAT_STEEL)
    b.cyl((-0.42, 0.0, 1.48), 0.56, 0.52, 0.10, 16, C_IRON_DARK, MAT_STEEL)

    return b.finalize_and_export(ao_dist=1.2)


def build_medium_tank():
    """Heavy winter medium tank hull matching SimBridgeNode.cs turret ring at (0, 0, 1.24) — 5-wheel bogies, glacis, fuel drum & exhausts."""
    b = StudioMeshBuilder("veh_medium_tank")
    # Heavy twin crawler tracks with 5 road wheels, sprockets, return rollers & armored mudguard fenders
    for sy in (-0.98, 0.98):
        b.crawler_track_unit(sy, x_min=-1.56, x_max=1.56, z_bot=0.0, height=0.76, width=0.52, wheels=5, skirt=True)
        # Side stowage boxes along track fenders
        b.box((0.05, sy * 0.98, 0.92), (1.02, 0.34, 0.20), C_STEEL_LIGHT, MAT_STEEL, bevel=0.02)
        b.box((-0.82, sy * 0.98, 0.90), (0.52, 0.32, 0.18), C_STEEL, MAT_STEEL, bevel=0.02)

    # Heavy sloped welded olive-gunmetal armored hull
    b.trapezoid_box((0.0, 0.0, 0.88), 2.86, 1.56, 2.52, 1.46, 0.62, C_OLIVE, MAT_STEEL)
    # Iconic steeply sloped front glacis plate + driver slit + tow shackles + twin headlights!
    b.box((1.38, 0.0, 0.72), (0.64, 1.46, 0.42), C_OLIVE, MAT_STEEL, rot=(0.0, 0.52, 0.0), bevel=0.03)
    b.box((1.06, 0.34, 1.06), (0.16, 0.36, 0.14), C_IRON_DARK, MAT_STEEL)
    b.box((1.62, -0.44, 0.60), (0.16, 0.08, 0.16), C_IRON_DARK, MAT_STEEL)
    b.box((1.62, 0.44, 0.60), (0.16, 0.08, 0.16), C_IRON_DARK, MAT_STEEL)
    for hy in (-0.52, 0.52):
        b.cyl((1.38, hy, 0.96), 0.075, 0.075, 0.08, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((1.42, hy, 0.96), 0.056, 0.056, 0.03, 10, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))

    # Recessed central geared turret race ring at z=1.24 (exact mount point for part_tank_turret.glb!)
    b.ring_collar((0.06, 0.0, 1.22), 0.66, 0.10, 0.12, 20, C_IRON_DARK, MAT_STEEL)
    b.cyl((0.06, 0.0, 1.18), 0.54, 0.54, 0.08, 18, (0.07, 0.08, 0.09), MAT_STEEL)

    # Rear engine louver grilles, external cylindrical auxiliary fuel drum & twin upturned exhaust stacks!
    b.box((-0.94, 0.0, 1.21), (0.78, 1.18, 0.09), C_IRON_DARK, MAT_STEEL)
    for gx in (-1.18, -1.04, -0.90, -0.76):
        b.box((gx, 0.0, 1.26), (0.05, 1.06, 0.03), C_STEEL_LIGHT, MAT_STEEL)
    # External rear strapped fuel drum
    b.cyl((-1.32, 0.0, 1.44), 0.22, 0.22, 0.72, 12, C_STEEL_MID, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    for sy in (-0.22, 0.22):
        b.cyl((-1.32, sy, 1.44), 0.235, 0.235, 0.04, 12, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    # Twin side armored exhaust pipes bending upward at stern
    for sy in (-1.0, 1.0):
        b.bent_pipe_run([(-1.02, sy * 0.68, 1.16), (-1.42, sy * 0.68, 1.16), (-1.42, sy * 0.68, 1.62)], radius=0.068, segs=8, rgb=C_STEEL_MID, flanges=False)

    # Faction ID cyan fluid collar strips on rear hull corners
    for sy in (-0.79, 0.79):
        b.box((0.28, sy, 1.06), (1.42, 0.04, 0.10), C_CYAN, MAT_FLUID)

    return b.finalize_and_export(ao_dist=1.3)


def _build_rail_bogie(b: StudioMeshBuilder, cx: float):
    """Twin-axle riveted steel railway bogie sitting accurately atop bld_rail_track railhead Z=0.28!"""
    z_rail = 0.28
    w_r = 0.24
    for dx in (-0.54, 0.54):
        wx = cx + dx
        for sy in (-0.42, 0.42):
            b.cyl((wx, sy, z_rail + w_r), w_r, w_r, 0.09, 14, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
            b.cyl((wx, sy + (0.04 if sy > 0 else -0.04), z_rail + w_r), w_r * 0.55, w_r * 0.55, 0.07, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
        b.cyl((wx, 0.0, z_rail + w_r), 0.065, 0.065, 0.90, 8, C_STEEL, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    for sy in (-0.56, 0.56):
        b.box((cx, sy, z_rail + w_r + 0.04), (1.42, 0.10, 0.22), C_STEEL, MAT_STEEL, bevel=0.02)
    b.box((cx, 0.0, z_rail + w_r + 0.12), (1.16, 1.08, 0.14), C_IRON_DARK, MAT_STEEL)


def build_armored_train():
    """Hero long dieselpunk armored locomotive w/ massive V-snowplow + coupled rear armored gun-car tender (facing +X)."""
    b = StudioMeshBuilder("veh_armored_train")
    # Locomotive occupies X=[-0.75..+3.55]; Gun-car tender coupled at X=[-3.55..-1.05] (total ~7.1m matching SimBridgeNode len=7.0!)

    # ── LOCOMOTIVE CHASSIS & BOGIES ──
    _build_rail_bogie(b, 0.35)
    _build_rail_bogie(b, 2.35)
    b.box((1.35, 0.0, 0.88), (4.20, 1.48, 0.26), C_IRON_DARK, MAT_STEEL, bevel=0.03)
    # Underbody cylindrical diesel belly tank between bogies
    b.cyl((1.35, 0.0, 0.58), 0.30, 0.30, 1.15, 12, C_STEEL, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Side walkways & full iron handrails running along locomotive hood
    for sy in (-0.80, 0.80):
        b.box((1.35, sy, 0.98), (4.10, 0.16, 0.06), C_STEEL_LIGHT, MAT_STEEL)
        b.cyl_between((-0.62, sy, 1.46), (2.98, sy, 1.46), 0.020, 0.020, 5, C_STEEL_LIGHT, MAT_STEEL)
        for hx in (-0.60, 0.25, 1.10, 1.95, 2.80):
            b.cyl_between((hx, sy, 1.00), (hx, sy, 1.46), 0.018, 0.018, 5, C_IRON_DARK, MAT_STEEL)

    # Heavy swept steel V-snowplow cowcatcher seated tightly on +X nose!
    for sy in (-1.0, 1.0):
        b.box((3.56, sy * 0.40, 0.56), (0.64, 0.94, 0.76), C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, -0.32, -sy * 0.46), bevel=0.03)
    b.box((3.88, 0.0, 0.50), (0.14, 0.14, 0.72), C_IRON_DARK, MAT_STEEL, rot=(0.0, -0.30, 0.0))
    b.snow_mound(3.52, 0.0, 0.18, 0.24, 0.46, 0.10, seed=701)

    # Low front armored nose hood + twin warm lower ditch headlights!
    b.box((2.98, 0.0, 1.38), (0.98, 1.24, 0.76), C_STEEL_MID, MAT_STEEL, bevel=0.05)
    for hy in (-0.42, 0.42):
        b.cyl((3.48, hy, 1.24), 0.095, 0.095, 0.08, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((3.52, hy, 1.24), 0.072, 0.072, 0.03, 10, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))

    # Forward raised armored cab with angled twin windshields & high central cyclops headlight!
    b.box((2.12, 0.0, 1.80), (0.96, 1.48, 1.42), C_STEEL, MAT_STEEL, bevel=0.05)
    b.box((2.12, 0.0, 2.54), (1.04, 1.56, 0.10), C_STEEL_LIGHT, MAT_STEEL, bevel=0.02)
    b.box((2.12, 0.0, 2.60), (0.86, 1.34, 0.05), C_SNOW, MAT_SNOW, bevel=0.015)
    for wy in (-0.34, 0.34):
        b.box((2.61, wy, 2.12), (0.06, 0.46, 0.26), C_IRON_DARK, MAT_STEEL)
        b.box((2.63, wy, 2.12), (0.03, 0.38, 0.18), C_GLASS_DARK, MAT_GLASS)
    b.cyl((2.63, 0.0, 2.40), 0.11, 0.11, 0.10, 12, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((2.68, 0.0, 2.40), 0.084, 0.084, 0.03, 12, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
    for sy in (-1.0, 1.0):
        b.box((2.12, sy * 0.75, 2.10), (0.42, 0.04, 0.28), C_WARM_WIN, MAT_WINDOW_LIT)

    # Long riveted diesel engine hood behind cab w/ radiator louver grilles, exhaust stack & faction cyan stripe
    b.box((0.50, 0.0, 1.66), (2.34, 1.32, 1.34), C_STEEL_MID, MAT_STEEL, bevel=0.05)
    b.roof_snow_cap(0.50, 0.0, 2.33, 2.10, 1.06, thickness=0.07, seed=704)
    for sy in (-1.0, 1.0):
        b.box((0.02, sy * 0.67, 1.78), (0.98, 0.04, 0.56), C_IRON_DARK, MAT_STEEL)
        for gz in (1.58, 1.68, 1.78, 1.88, 1.98):
            b.box((0.02, sy * 0.695, gz), (0.90, 0.03, 0.03), C_STEEL_LIGHT, MAT_STEEL)
        b.box((0.58, sy * 0.68, 1.24), (2.10, 0.04, 0.07), C_CYAN, MAT_FLUID)
    # Heavy flared roof exhaust smokestack behind cab
    b.cyl((1.24, 0.0, 2.54), 0.20, 0.22, 0.52, 12, C_IRON_DARK, MAT_STEEL)
    b.cyl((1.24, 0.0, 2.82), 0.25, 0.25, 0.08, 12, C_STEEL_LIGHT, MAT_STEEL)

    # Heavy knuckle coupler bar linking locomotive to gun-car tender!
    b.box((-0.90, 0.0, 0.78), (0.48, 0.26, 0.16), C_IRON_DARK, MAT_STEEL)

    # ── COUPLED REAR ARMORED GUN-CAR TENDER ──
    _build_rail_bogie(b, -2.30)
    b.box((-2.30, 0.0, 0.88), (2.52, 1.48, 0.26), C_IRON_DARK, MAT_STEEL, bevel=0.03)
    b.trapezoid_box((-2.30, 0.0, 1.46), 2.44, 1.48, 2.02, 1.26, 0.96, C_STEEL_MID, MAT_STEEL)
    for sy in (-1.0, 1.0):
        b.box((-2.30, sy * 0.74, 1.32), (1.88, 0.04, 0.07), C_CYAN, MAT_FLUID)
        b.box((-2.30, sy * 0.69, 1.48), (0.46, 0.06, 0.56), C_STEEL, MAT_STEEL)
    # Rear twin armored buffers & ladder
    for sy in (-0.48, 0.48):
        b.cyl((-3.62, sy, 0.88), 0.12, 0.12, 0.18, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Integrated rear gun-car rotary turret cupola with long cannon pointing aft (-X)
    b.cyl((-2.30, 0.0, 2.02), 0.58, 0.54, 0.16, 16, C_IRON_DARK, MAT_STEEL)
    b.trapezoid_box((-2.30, 0.0, 2.26), 1.02, 0.92, 0.82, 0.74, 0.36, C_STEEL, MAT_STEEL)
    b.cyl((-3.26, 0.0, 2.26), 0.075, 0.062, 1.28, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((-3.88, 0.0, 2.26), 0.095, 0.095, 0.16, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))

    return b.finalize_and_export(ao_dist=1.5)


def build_part_radar_dish():
    """Articulated riveted slatted parabolic radar dish pivoted at (0,0,0) -> mounts atop bld_radar at y=6.85."""
    b = StudioMeshBuilder("part_radar_dish")
    # Heavy bolted base flange & azimuth yoke collar
    b.cyl((0.0, 0.0, 0.08), 0.38, 0.34, 0.16, 16, C_IRON_DARK, MAT_STEEL)
    b.cyl((0.0, 0.0, 0.24), 0.32, 0.28, 0.18, 14, C_STEEL, MAT_STEEL)
    for sy in (-0.28, 0.28):
        b.box((0.0, sy, 0.66), (0.28, 0.10, 0.76), C_STEEL_MID, MAT_STEEL, bevel=0.02)
    b.cyl((0.0, 0.0, 0.96), 0.14, 0.14, 0.74, 12, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    # Geared curved elevation quadrant sector rack behind dish
    for i in range(6):
        a = -0.75 + i * 0.28
        b.box((-0.34 * math.cos(a), 0.0, 0.88 + 0.34 * math.sin(a)), (0.12, 0.10, 0.10), C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, -a, 0.0))

    # Continuous smooth parabolic steel reflector shell tilted upward +20° toward +X (NO gapped slats!)
    from mathutils import Vector
    tilt = -0.34
    ct, st = math.cos(tilt), math.sin(tilt)
    cx, cz = 0.24, 1.06
    nu, nv = 12, 6
    span_w, half_h = 2.68, 0.64
    thick = 0.065

    def dish_pt(u, v, x_off=0.0):
        ly = u * (span_w * 0.5)
        h_scale = 1.0 - 0.24 * (u * u)
        lz = v * half_h * h_scale
        lx = 0.40 * (u * u) + 0.14 * (v * v) + x_off
        return Vector((cx + lx * ct + lz * st, ly, cz - lx * st + lz * ct))

    front_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    back_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    for i in range(nu + 1):
        u = (i / nu) * 2.0 - 1.0
        for j in range(nv + 1):
            v = (j / nv) * 2.0 - 1.0
            front_grid[i][j] = b.bm.verts.new(dish_pt(u, v, 0.0))
            back_grid[i][j] = b.bm.verts.new(dish_pt(u, v, -thick))

    shell_faces = []
    for i in range(nu):
        for j in range(nv):
            shell_faces.append(b.bm.faces.new((front_grid[i][j], front_grid[i + 1][j], front_grid[i + 1][j + 1], front_grid[i][j + 1])))
            shell_faces.append(b.bm.faces.new((back_grid[i][j], back_grid[i][j + 1], back_grid[i + 1][j + 1], back_grid[i + 1][j])))
    # Perimeter rim edges
    for i in range(nu):
        shell_faces.append(b.bm.faces.new((front_grid[i][0], back_grid[i][0], back_grid[i + 1][0], front_grid[i + 1][0])))
        shell_faces.append(b.bm.faces.new((front_grid[i][nv], front_grid[i + 1][nv], back_grid[i + 1][nv], back_grid[i][nv])))
    for j in range(nv):
        shell_faces.append(b.bm.faces.new((front_grid[0][j], front_grid[0][j + 1], back_grid[0][j + 1], back_grid[0][j])))
        shell_faces.append(b.bm.faces.new((front_grid[nu][j], back_grid[nu][j], back_grid[nu][j + 1], front_grid[nu][j + 1])))
    b._paint_faces(shell_faces, C_STEEL_MID, MAT_STEEL)

    # Backing structural steel truss ribs & rim frame
    for i in (0, 3, 6, 9, 12):
        u = (i / nu) * 2.0 - 1.0
        b.cyl_between(dish_pt(u, -0.98, -0.09), dish_pt(u, 0.98, -0.09), 0.036, 0.036, 6, C_IRON_DARK, MAT_STEEL)
    for v_bar in (-0.98, -0.34, 0.34, 0.98):
        for i in range(nu):
            u0 = (i / nu) * 2.0 - 1.0
            u1 = ((i + 1) / nu) * 2.0 - 1.0
            b.cyl_between(dish_pt(u0, v_bar, -0.09), dish_pt(u1, v_bar, -0.09), 0.030, 0.030, 5, C_IRON_DARK, MAT_STEEL)

    # Tripod feed-horn struts & glowing faint cyan emitter cone!
    horn = dish_pt(0.0, 0.0, 1.18)
    for uu, vv in ((-0.56, -0.58), (0.56, -0.58), (0.0, 0.86)):
        b.cyl_between(dish_pt(uu, vv, 0.02), horn, 0.030, 0.022, 6, C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((horn.x - 0.08, 0.0, horn.z - 0.03), 0.13, 0.065, 0.22, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5 + tilt, 0.0))
    b.sphere((horn.x + 0.06, 0.0, horn.z + 0.02), 0.075, 8, 6, C_CYAN, MAT_BEACON)

    return b.finalize_and_export(ground_zero=False, ao_dist=1.0)


def build_part_tank_turret():
    """Sloped hexagonal welded winter medium tank turret pointing +X, base at Z=0 -> mounts on tank hull y=1.24."""
    b = StudioMeshBuilder("part_tank_turret")
    # Heavy bolted turret race ring collar (12 perimeter bolts)
    b.cyl((0.0, 0.0, 0.05), 0.58, 0.56, 0.10, 20, C_IRON_DARK, MAT_STEEL)
    for bi in range(12):
        ba = (bi / 12.0) * math.tau
        b.box((math.cos(ba) * 0.56, math.sin(ba) * 0.56, 0.095), (0.04, 0.04, 0.03), C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, 0.0, ba))
    # Sloped hexagonal welded weathered winter gunmetal-steel turret body (matches veh_medium_tank hull!)
    C_TURRET_HULL = (0.48, 0.51, 0.53)
    C_TURRET_TRIM = (0.36, 0.39, 0.42)
    b.trapezoid_box((-0.08, 0.0, 0.34), 1.38, 1.18, 1.06, 0.92, 0.48, C_TURRET_HULL, MAT_STEEL)
    # Welded cheek applique armor plates & frost-dusted roof cap
    for sy in (-1.0, 1.0):
        b.box((0.18, sy * 0.52, 0.32), (0.62, 0.06, 0.28), C_TURRET_TRIM, MAT_STEEL, rot=(sy * 0.22, 0.0, -sy * 0.10), bevel=0.015)
        # Spare steel track links bolted along turret sides
        for lx in (-0.28, -0.10):
            b.box((lx, sy * 0.54, 0.34), (0.14, 0.05, 0.18), C_RUST_DARK, MAT_STEEL, bevel=0.008)
    b.box((-0.10, 0.0, 0.59), (0.86, 0.72, 0.035), C_SNOW_SHADOW, MAT_SNOW, bevel=0.012)
    # Rear bustle stowage locker + bolted iron straps + flanking rusted jerrycans
    b.box((-0.82, 0.0, 0.34), (0.36, 0.80, 0.36), C_TURRET_TRIM, MAT_STEEL, bevel=0.025)
    for sy in (-0.24, 0.24):
        b.box((-0.82, sy, 0.35), (0.38, 0.04, 0.38), C_IRON_DARK, MAT_STEEL)
    for sy in (-0.46, 0.46):
        b.box((-0.78, sy, 0.34), (0.24, 0.15, 0.28), C_RUST_DARK, MAT_STEEL, bevel=0.018)
        b.box((-0.78, sy, 0.49), (0.08, 0.06, 0.03), C_STEEL_LIGHT, MAT_STEEL)

    # Heavy cast front gun mantlet + bolt flange + coaxial MG + long 76mm barrel w/ thermal sleeve & slotted brake!
    b.box((0.58, 0.0, 0.34), (0.28, 0.64, 0.34), C_STEEL, MAT_STEEL, bevel=0.05)
    for mz in (-0.11, 0.11):
        for my in (-0.24, 0.24):
            b.box((0.72, my, 0.34 + mz), (0.04, 0.04, 0.04), C_IRON_DARK, MAT_STEEL)
    b.cyl((0.78, -0.20, 0.34), 0.028, 0.022, 0.34, 6, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.92, 0.0, 0.34), 0.098, 0.094, 0.42, 12, C_RUST_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((1.42, 0.0, 0.34), 0.082, 0.064, 1.48, 12, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((1.58, 0.0, 0.34), 0.092, 0.092, 0.16, 12, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((2.18, 0.0, 0.34), 0.116, 0.116, 0.24, 12, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.box((2.18, 0.0, 0.34), (0.09, 0.26, 0.08), C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((2.31, 0.0, 0.34), 0.052, 0.052, 0.04, 10, (0.04, 0.04, 0.05), MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))

    # Raised commander cupola w/ periscope vision blocks, lifting eyes, grab rails & spring whip antenna!
    b.cyl((-0.26, 0.26, 0.64), 0.23, 0.21, 0.17, 14, C_STEEL, MAT_STEEL)
    b.ring_collar((-0.26, 0.26, 0.66), 0.22, 0.025, 0.05, 14, C_IRON_DARK, MAT_STEEL)
    b.cyl((-0.26, -0.24, 0.61), 0.19, 0.19, 0.08, 12, C_STEEL_MID, MAT_STEEL)
    b.box((0.20, -0.22, 0.63), (0.16, 0.15, 0.12), C_IRON_DARK, MAT_STEEL)
    b.box((0.28, -0.22, 0.64), (0.04, 0.11, 0.05), C_GLASS_DARK, MAT_GLASS)
    for sy in (-1.0, 1.0):
        b.cyl_between((-0.38, sy * 0.59, 0.38), (0.28, sy * 0.56, 0.38), 0.018, 0.018, 5, C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((-0.52, -0.34, 0.62), 0.050, 0.036, 0.10, 8, C_IRON_DARK, MAT_STEEL)
    b.cyl((-0.52, -0.34, 1.06), 0.016, 0.008, 0.88, 5, C_IRON_DARK, MAT_STEEL)

    return b.finalize_and_export(ground_zero=False, ao_dist=0.9)


def build_part_pipe_segment():
    """Unit-length X=[-0.5..+0.5] weathered twin-conduit riveted steel pipe gallery span centered at Z=0 (mounts at Y=2.28m in Godot)."""
    b = StudioMeshBuilder("part_pipe_segment")
    # Twin parallel heavy gunmetal steel conduits (main + return) with subtle weathered rust seam bands — NO white zebra stripe!
    b.cyl((0.0, -0.145, 0.025), 0.132, 0.132, 1.00, 16, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.0, 0.145, 0.005), 0.108, 0.108, 1.00, 14, C_STEEL, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Subtle localized dark-rust weather expansion bands & welded sheet-metal seam jackets (01-metropolis-blizzard.jpg!)
    for bx in (-0.24, 0.24):
        b.cyl((bx, -0.145, 0.025), 0.140, 0.140, 0.065, 14, C_RUST_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((bx, 0.145, 0.005), 0.116, 0.116, 0.055, 12, C_RUST_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Heavy bolted steel flange collars at x=+-0.46 + center stiffening jacket ring w/ bolt lugs
    for fx in (-0.46, 0.46):
        b.cyl((fx, -0.145, 0.025), 0.178, 0.178, 0.058, 16, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((fx, 0.145, 0.005), 0.150, 0.150, 0.052, 14, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.0, -0.145, 0.025), 0.152, 0.152, 0.048, 14, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.0, 0.145, 0.005), 0.130, 0.130, 0.042, 12, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Subtle patchy frost rime edge (thin, broken, shadowed blue-white — never a solid bright block!)
    b.box((-0.18, -0.145, 0.156), (0.34, 0.08, 0.018), C_SNOW_SHADOW, MAT_SNOW, bevel=0.006)
    b.box((0.20, 0.145, 0.116), (0.28, 0.06, 0.016), C_SNOW_SHADOW, MAT_SNOW, bevel=0.005)
    # Riveted cross-braced I-beam cradle & longitudinal steel gantry truss underneath
    for cy in (-0.23, 0.23):
        b.box((0.0, cy, -0.165), (1.00, 0.065, 0.065), C_IRON_DARK, MAT_STEEL, bevel=0.008)
    for cx in (-0.42, 0.0, 0.42):
        b.box((cx, 0.0, -0.195), (0.095, 0.54, 0.072), C_STEEL, MAT_STEEL, bevel=0.010)
    b.cyl_between((-0.44, -0.21, -0.17), (0.44, 0.21, -0.17), 0.024, 0.024, 6, C_STEEL_MID, MAT_STEEL)
    b.cyl_between((-0.44, 0.21, -0.17), (0.44, -0.21, -0.17), 0.024, 0.024, 6, C_STEEL_MID, MAT_STEEL)
    # Machined brass pressure dial gauge collar on side of main conduit
    b.cyl((0.0, -0.292, 0.025), 0.056, 0.056, 0.032, 12, C_BRASS, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.cyl((0.0, -0.312, 0.025), 0.038, 0.038, 0.014, 10, C_AMBER, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))

    return b.finalize_and_export(ground_zero=False, ao_dist=0.8)


def build_rubble_tractor():
    """Heavy demolition crawler tractor: 5-bogie tracks, toothed dozer blade, ochre hood, roll-cage cab & rear ripper."""
    b = StudioMeshBuilder("veh_rubble_tractor")
    for sy in (-0.86, 0.86):
        b.crawler_track_unit(sy, x_min=-1.24, x_max=0.96, z_bot=0.0, height=0.70, width=0.48, wheels=5, skirt=True)
    b.box((-0.14, 0.0, 0.56), (2.02, 1.24, 0.42), C_IRON_DARK, MAT_STEEL)
    # Weathered ochre armored diesel hood + slatted radiator + twin warm headlights + exhaust stack
    b.box((0.36, 0.0, 0.98), (1.30, 1.02, 0.66), C_OCHRE, MAT_STEEL, bevel=0.04)
    b.box((1.02, 0.0, 0.98), (0.06, 0.72, 0.48), C_IRON_DARK, MAT_STEEL)
    for gz in (0.80, 0.90, 1.00, 1.10):
        b.box((1.05, 0.0, gz), (0.04, 0.64, 0.03), C_STEEL_LIGHT, MAT_STEEL)
    for hy in (-0.36, 0.36):
        b.cyl((1.06, hy, 1.16), 0.075, 0.075, 0.06, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((1.10, hy, 1.16), 0.056, 0.056, 0.03, 10, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.68, 0.48, 1.56), 0.070, 0.060, 0.74, 10, C_IRON_DARK, MAT_STEEL)

    # Open welded steel roll-cage cab, canopy roof & amber warning beacon!
    for cx, cy in ((-0.98, -0.52), (-0.98, 0.52), (-0.18, -0.52), (-0.18, 0.52)):
        b.cyl_between((cx, cy, 0.82), (cx, cy, 1.94), 0.048, 0.048, 6, C_IRON_DARK, MAT_STEEL)
    b.box((-0.58, 0.0, 1.96), (0.98, 1.22, 0.10), C_OCHRE, MAT_STEEL, bevel=0.02)
    b.cyl((-0.58, 0.0, 2.09), 0.095, 0.085, 0.16, 10, C_AMBER, MAT_BEACON)
    # Operator seat & controls inside cage
    b.box((-0.66, 0.0, 1.06), (0.42, 0.46, 0.38), C_STEEL, MAT_STEEL)

    # Wide heavy toothed front demolition dozer blade + hydraulic rams + push arms
    b.box((1.52, 0.0, 0.56), (0.20, 2.48, 0.92), C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, -0.22, 0.0), bevel=0.02)
    b.box((1.62, 0.0, 0.14), (0.14, 2.50, 0.14), C_RUST, MAT_STEEL, rot=(0.0, -0.25, 0.0))
    for ty in (-1.08, -0.72, -0.36, 0.0, 0.36, 0.72, 1.08):
        b.box((1.72, ty, 0.10), (0.24, 0.09, 0.10), C_STEEL_LIGHT, MAT_STEEL)
    for sy in (-0.86, 0.86):
        b.cyl_between((0.18, sy, 0.42), (1.42, sy * 0.92, 0.36), 0.075, 0.075, 8, C_STEEL, MAT_STEEL)
        b.cyl_between((0.68, sy * 0.55, 1.26), (1.40, sy * 0.65, 0.72), 0.064, 0.046, 8, C_IRON_DARK, MAT_STEEL)

    # Heavy curved rear concrete-ripper claw
    b.box((-1.42, 0.0, 0.64), (0.22, 1.06, 0.18), C_STEEL, MAT_STEEL)
    for ry in (-0.34, 0.0, 0.34):
        b.cyl_between((-1.44, ry, 0.66), (-1.78, ry, 0.18), 0.068, 0.032, 6, C_IRON_DARK, MAT_STEEL)
    return b.finalize_and_export(ao_dist=1.2)


def build_nomad_raider():
    """Scavenged Nomad Raider gun-truck halftrack: front wheels, rear tracks, serrated ram, yellow headlights & empty turret ring."""
    b = StudioMeshBuilder("veh_nomad_raider")
    b.wheel_pair(0.96, half_track=0.76, radius=0.38, width=0.28, tread_lugs=9)
    for sy in (-0.74, 0.74):
        b.crawler_track_unit(sy, x_min=-1.28, x_max=0.06, z_bot=0.0, height=0.62, width=0.38, wheels=4, skirt=False)
    b.box((-0.12, 0.0, 0.54), (2.56, 1.12, 0.24), C_RUST_DARK, MAT_STEEL)

    # Jagged serrated steel front ram bumper!
    b.box((1.38, 0.0, 0.52), (0.18, 1.72, 0.44), C_RUST, MAT_STEEL, rot=(0.0, 0.28, 0.0))
    for sy in (-0.68, -0.34, 0.0, 0.34, 0.68):
        b.cyl_between((1.44, sy, 0.42), (1.76, sy, 0.34), 0.075, 0.018, 5, C_STEEL_LIGHT, MAT_STEEL)

    # Welded rusted scrap hood, slatted grille, twin aggressive pale-yellow headlights & slit-visor armored cab
    b.box((0.84, 0.0, 0.90), (0.98, 0.88, 0.58), C_RUST, MAT_STEEL, bevel=0.03)
    b.box((1.34, 0.0, 0.88), (0.06, 0.68, 0.44), C_IRON_DARK, MAT_STEEL)
    for gy in (-0.24, -0.12, 0.0, 0.12, 0.24):
        b.box((1.38, gy, 0.88), (0.04, 0.032, 0.40), C_STEEL, MAT_STEEL)
    for hy in (-0.54, 0.54):
        b.cyl((1.32, hy, 0.92), 0.11, 0.11, 0.09, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.sphere((1.38, hy, 0.92), 0.092, 8, 6, C_YELLOW_RAIDER, MAT_BEACON)
    b.trapezoid_box((0.26, 0.0, 1.18), 0.72, 1.32, 0.60, 1.18, 0.66, C_RUST_DARK, MAT_STEEL)
    for wy in (-0.26, 0.26):
        b.box((0.58, wy, 1.30), (0.06, 0.34, 0.11), C_IRON_DARK, MAT_STEEL)
    b.cyl((-0.14, 0.72, 1.24), 0.060, 0.055, 0.96, 8, C_IRON_DARK, MAT_STEEL)

    # Open rear scrap-plate weapon deck w/ empty turret collar at (0, 0, 1.18) matching SimBridgeNode partKind==3!
    b.box((-0.72, 0.0, 0.76), (1.36, 1.54, 0.14), C_RUST_DARK, MAT_STEEL)
    for sy in (-1.0, 1.0):
        b.box((-0.72, sy * 0.74, 1.02), (1.36, 0.08, 0.44), C_RUST, MAT_STEEL)
    b.box((-1.38, 0.0, 1.02), (0.08, 1.50, 0.44), C_RUST, MAT_STEEL)
    b.cyl((0.0, 0.0, 1.02), 0.46, 0.46, 0.32, 14, C_IRON_DARK, MAT_STEEL)
    b.drum(-1.04, -0.44, 0.84, r=0.14, h=0.40, rgb=C_RUST_DARK)
    b.drum(-1.04, 0.44, 0.84, r=0.14, h=0.40, rgb=C_RUST)
    return b.finalize_and_export(ao_dist=1.2)


def build_trench_tank():
    """Trench State heavy winter tank hull (NO turret — uses part_tank_turret at y=1.24) w/ muted crimson stripes."""
    b = StudioMeshBuilder("veh_trench_tank")
    for sy in (-0.98, 0.98):
        b.crawler_track_unit(sy, x_min=-1.56, x_max=1.56, z_bot=0.0, height=0.76, width=0.52, wheels=5, skirt=True)
        b.box((0.05, sy * 0.98, 0.92), (1.02, 0.34, 0.20), C_STEEL, MAT_STEEL, bevel=0.02)
        b.box((-0.82, sy * 0.98, 0.90), (0.52, 0.32, 0.18), C_IRON_DARK, MAT_STEEL, bevel=0.02)
    b.trapezoid_box((0.0, 0.0, 0.88), 2.86, 1.56, 2.52, 1.46, 0.62, C_TRENCH, MAT_STEEL)
    b.box((1.38, 0.0, 0.72), (0.64, 1.46, 0.42), C_TRENCH, MAT_STEEL, rot=(0.0, 0.52, 0.0), bevel=0.03)
    b.box((1.06, 0.34, 1.06), (0.16, 0.36, 0.14), C_IRON_DARK, MAT_STEEL)
    for hy in (-0.52, 0.52):
        b.cyl((1.38, hy, 0.96), 0.075, 0.075, 0.08, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((1.42, hy, 0.96), 0.056, 0.056, 0.03, 10, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
    # Muted crimson Trench State heraldic side stripes & front glacis chevron stripe
    for sy in (-0.79, 0.79):
        b.box((0.28, sy, 1.04), (1.62, 0.04, 0.13), C_RED, MAT_BEACON)
    b.box((1.22, 0.0, 0.94), (0.20, 1.18, 0.06), C_RED, MAT_BEACON)
    # Recessed turret ring collar at z=1.24 + rear engine louvers + fuel drum + upturned exhausts
    b.ring_collar((0.06, 0.0, 1.22), 0.66, 0.10, 0.12, 20, C_IRON_DARK, MAT_STEEL)
    b.cyl((0.06, 0.0, 1.18), 0.54, 0.54, 0.08, 18, (0.07, 0.08, 0.09), MAT_STEEL)
    b.box((-0.94, 0.0, 1.21), (0.78, 1.18, 0.09), C_IRON_DARK, MAT_STEEL)
    b.cyl((-1.32, 0.0, 1.44), 0.22, 0.22, 0.72, 12, C_STEEL_MID, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    for sy in (-1.0, 1.0):
        b.bent_pipe_run([(-1.02, sy * 0.68, 1.16), (-1.42, sy * 0.68, 1.16), (-1.42, sy * 0.68, 1.62)], radius=0.068, segs=8, rgb=C_STEEL_MID, flanges=False)
    return b.finalize_and_export(ao_dist=1.3)


def build_artillery():
    """Self-propelled tracked arctic howitzer SPG: 5-bogie hull, deployed recoil spades, sloped casemate & elevated cannon."""
    b = StudioMeshBuilder("veh_artillery")
    for sy in (-0.98, 0.98):
        b.crawler_track_unit(sy, x_min=-1.64, x_max=1.64, z_bot=0.0, height=0.78, width=0.52, wheels=5, skirt=True)
        # Deployed twin rear steel recoil spades dug into snow behind hull!
        b.box((-1.92, sy * 0.68, 0.34), (0.58, 0.28, 0.44), C_IRON_DARK, MAT_STEEL, rot=(0.0, 0.48, 0.0))
        b.box((-2.16, sy * 0.68, 0.14), (0.14, 0.46, 0.28), C_STEEL_MID, MAT_STEEL, rot=(0.0, -0.35, 0.0))
    b.trapezoid_box((0.0, 0.0, 0.88), 3.04, 1.56, 2.72, 1.46, 0.62, C_OLIVE, MAT_STEEL)
    b.box((1.42, 0.0, 0.72), (0.62, 1.46, 0.40), C_OLIVE, MAT_STEEL, rot=(0.0, 0.50, 0.0))
    for hy in (-0.52, 0.52):
        b.cyl((1.40, hy, 0.96), 0.075, 0.075, 0.08, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((1.44, hy, 0.96), 0.056, 0.056, 0.03, 10, C_WARM_WIN, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))

    # Sloped armored open-back casemate gun shield housing elevated howitzer (~30 deg!)
    b.trapezoid_box((-0.05, 0.0, 1.56), 1.66, 1.48, 1.24, 1.22, 0.84, C_OLIVE, MAT_STEEL)
    b.box((-0.78, 0.0, 1.52), (0.28, 1.18, 0.72), (0.10, 0.11, 0.12), MAT_STEEL)
    # Heavy elevated rifled howitzer barrel, twin recoil recuperators & slotted muzzle brake!
    elev = -0.52  # tilts +X nose upward ~30 deg!
    b.cyl((0.92, 0.0, 2.16), 0.125, 0.095, 2.68, 12, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5 + elev, 0.0))
    b.cyl((2.16, 0.0, 2.86), 0.165, 0.165, 0.28, 12, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5 + elev, 0.0))
    for rz in (-0.18, 0.18):
        b.cyl((0.52, rz, 2.02), 0.058, 0.058, 0.92, 8, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, math.pi * 0.5 + elev, 0.0))
    # Rear armored ammo bustle locker w/ subtle amber stencil band
    b.box((-1.26, 0.0, 1.38), (0.72, 1.26, 0.48), C_STEEL, MAT_STEEL, bevel=0.02)
    b.box((-1.63, 0.0, 1.40), (0.04, 0.82, 0.14), C_AMBER, MAT_FLUID)
    for sy in (-1.0, 1.0):
        b.bent_pipe_run([(-0.82, sy * 0.78, 1.14), (-1.42, sy * 0.78, 1.14)], radius=0.068, segs=8, rgb=C_RUST_DARK, flanges=False)
    return b.finalize_and_export(ao_dist=1.3)


def build_consortium_train():
    """Consortium incendiary heavy armored diesel train matching veh_armored_train rail height Z=0.28."""
    b = StudioMeshBuilder("veh_consortium_train")
    _build_rail_bogie(b, 0.35)
    _build_rail_bogie(b, 2.35)
    b.box((1.35, 0.0, 0.88), (4.20, 1.48, 0.26), C_IRON_DARK, MAT_STEEL, bevel=0.03)
    b.cyl((1.35, 0.0, 0.58), 0.28, 0.28, 1.12, 12, C_CONSORTIUM, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Flanking pressurized incendiary orange-brown chemical fuel tanks w/ yellow hazard bands!
    for sy in (-1.0, 1.0):
        b.cyl((0.88, sy * 0.90, 1.10), 0.24, 0.24, 1.96, 12, C_RUST, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((0.88, sy * 0.90, 1.10), 0.26, 0.26, 0.14, 12, C_YELLOW_RAIDER, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
        b.cyl((0.18, sy * 0.90, 1.10), 0.26, 0.26, 0.10, 12, C_FURNACE, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
        b.box((1.35, sy * 0.80, 1.38), (3.92, 0.04, 0.10), C_YELLOW_RAIDER, MAT_BEACON)
    # V-snowplow + blackened diesel nose + triple warm-yellow headlights!
    for sy in (-1.0, 1.0):
        b.box((3.56, sy * 0.40, 0.56), (0.64, 0.94, 0.76), C_STEEL, MAT_STEEL, rot=(0.0, -0.32, -sy * 0.46), bevel=0.03)
    b.box((2.98, 0.0, 1.38), (0.98, 1.24, 0.76), C_CONSORTIUM, MAT_STEEL, bevel=0.05)
    for hy in (-0.42, 0.42):
        b.cyl((3.50, hy, 1.24), 0.085, 0.085, 0.06, 10, C_YELLOW_RAIDER, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
    # Armored cab + twin stub smokestacks + hood
    b.box((2.12, 0.0, 1.80), (0.96, 1.48, 1.42), C_IRON_DARK, MAT_STEEL, bevel=0.05)
    b.cyl((2.64, 0.0, 2.40), 0.095, 0.095, 0.06, 12, C_YELLOW_RAIDER, MAT_BEACON, rot=(0.0, math.pi * 0.5, 0.0))
    for wy in (-0.34, 0.34):
        b.box((2.62, wy, 2.12), (0.04, 0.42, 0.20), C_FURNACE, MAT_WINDOW_LIT)
    b.box((0.50, 0.0, 1.66), (2.34, 1.32, 1.34), C_CONSORTIUM, MAT_STEEL, bevel=0.05)
    for sx in (0.48, 1.18):
        b.cyl((sx, 0.0, 2.54), 0.19, 0.21, 0.50, 12, C_IRON_DARK, MAT_STEEL)
    # Coupler + rear escort armored gun-car tender
    b.box((-0.90, 0.0, 0.78), (0.48, 0.26, 0.16), C_IRON_DARK, MAT_STEEL)
    _build_rail_bogie(b, -2.30)
    b.box((-2.30, 0.0, 0.88), (2.52, 1.48, 0.26), C_IRON_DARK, MAT_STEEL, bevel=0.03)
    b.trapezoid_box((-2.30, 0.0, 1.46), 2.44, 1.48, 2.02, 1.26, 0.96, C_CONSORTIUM, MAT_STEEL)
    for sy in (-1.0, 1.0):
        b.box((-2.30, sy * 0.74, 1.32), (1.88, 0.04, 0.10), C_YELLOW_RAIDER, MAT_BEACON)
    b.cyl((-2.30, 0.0, 2.02), 0.56, 0.52, 0.16, 16, C_IRON_DARK, MAT_STEEL)
    b.trapezoid_box((-2.30, 0.0, 2.26), 1.00, 0.90, 0.80, 0.72, 0.36, C_STEEL, MAT_STEEL)
    b.cyl((-3.24, 0.0, 2.26), 0.072, 0.060, 1.24, 10, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    return b.finalize_and_export(ao_dist=1.5)


def build_part_halftrack_turret():
    """Octagonal low-profile welded 20mm autocannon turret (base at Z=0, mounts on halftrack at y=1.52)."""
    b = StudioMeshBuilder("part_halftrack_turret")
    b.cyl((0.0, 0.0, 0.05), 0.52, 0.50, 0.10, 18, C_IRON_DARK, MAT_STEEL)
    for bi in range(10):
        ba = (bi / 10.0) * math.tau
        b.box((math.cos(ba) * 0.49, math.sin(ba) * 0.49, 0.09), (0.035, 0.035, 0.028), C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, 0.0, ba))
    b.oct_prism((-0.04, 0.0, 0.28), 0.56, 0.44, 0.40, C_OLIVE, MAT_STEEL)
    b.box((0.46, 0.0, 0.28), (0.24, 0.46, 0.26), C_STEEL, MAT_STEEL, bevel=0.025)
    # Finned 20mm autocannon barrel + cooling jacket + flash hider pointing +X
    b.cyl((1.06, 0.0, 0.28), 0.062, 0.044, 1.28, 12, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (0.64, 0.72, 0.80, 0.88, 0.96):
        b.cyl((rx, 0.0, 0.28), 0.078, 0.078, 0.030, 12, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((1.72, 0.0, 0.28), 0.068, 0.056, 0.14, 12, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Top hatch w/ restrained cyan status collar + periscope + rear bolted ammo box + rust hinge trim
    b.cyl((-0.10, 0.0, 0.52), 0.22, 0.20, 0.08, 12, C_STEEL_MID, MAT_STEEL)
    b.cyl((-0.10, 0.0, 0.52), 0.236, 0.236, 0.036, 12, C_CYAN, MAT_FLUID)
    b.box((0.18, 0.18, 0.51), (0.11, 0.11, 0.08), C_IRON_DARK, MAT_STEEL)
    b.box((-0.56, 0.0, 0.26), (0.26, 0.44, 0.26), C_RUST_DARK, MAT_STEEL, bevel=0.018)
    for sy in (-1.0, 1.0):
        b.cyl_between((-0.30, sy * 0.52, 0.32), (0.22, sy * 0.48, 0.32), 0.016, 0.016, 5, C_STEEL_LIGHT, MAT_STEEL)
    return b.finalize_and_export(ground_zero=False, ao_dist=0.7)


def build_part_raider_turret():
    """Rusted bolted scrap-armor Nomad Raider gun turret (base at Z=0, mounts on nomad raider at y=1.18)."""
    b = StudioMeshBuilder("part_raider_turret")
    b.cyl((0.0, 0.0, 0.05), 0.46, 0.44, 0.10, 14, C_IRON_DARK, MAT_STEEL)
    b.trapezoid_box((-0.04, 0.0, 0.26), 0.78, 0.82, 0.62, 0.66, 0.42, C_RUST_DARK, MAT_STEEL)
    # Bolted welded scrap applique armor plates & steel corner gussets
    for sy in (-1.0, 1.0):
        b.box((-0.04, sy * 0.40, 0.26), (0.56, 0.05, 0.26), C_RUST, MAT_STEEL, rot=(sy * 0.18, 0.0, 0.0), bevel=0.01)
    b.box((0.36, 0.0, 0.26), (0.16, 0.44, 0.32), C_IRON_DARK, MAT_STEEL, bevel=0.015)
    # Perforated-shroud HMG/autocannon barrel pointing +X + side ammo drum feed + iron sight
    b.cyl((0.88, 0.0, 0.28), 0.068, 0.056, 1.08, 12, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.72, 0.0, 0.28), 0.086, 0.086, 0.48, 12, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (0.56, 0.72, 0.88):
        b.cyl((rx, 0.0, 0.28), 0.094, 0.094, 0.025, 10, C_RUST, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.0, 0.46, 0.28), 0.16, 0.16, 0.14, 12, C_STEEL, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((-0.08, 0.0, 0.54), (0.34, 0.38, 0.045), C_RUST, MAT_STEEL, rot=(0.0, -0.58, 0.0))
    b.cyl((-0.34, 0.24, 0.68), 0.014, 0.008, 0.56, 5, C_IRON_DARK, MAT_STEEL)
    return b.finalize_and_export(ground_zero=False, ao_dist=0.7)


def build_part_fire_plume():
    """Organic swirling multi-tongue chemical diesel fire plume core (grounded at Z=0, fallback for vfx_fire shader)."""
    b = StudioMeshBuilder("part_fire_plume")
    tongues = [
        (0.0, 0.0, 0.82, 0.42, 0.04, 1.64, C_FURNACE, 0.14),
        (0.22, -0.10, 0.64, 0.28, 0.04, 1.28, C_YELLOW_RAIDER, -0.22),
        (-0.20, 0.14, 0.58, 0.26, 0.04, 1.16, C_FURNACE, 0.28),
        (0.10, 0.22, 0.44, 0.22, 0.04, 0.90, C_RED, -0.32),
        (-0.14, -0.20, 0.42, 0.22, 0.04, 0.84, C_YELLOW_RAIDER, 0.18),
        (0.32, 0.08, 0.48, 0.16, 0.02, 0.72, C_FURNACE, -0.38),
    ]
    for cx, cy, cz, rb, rt, h, col, tilt in tongues:
        b.cyl((cx, cy, cz), rb, rt, h, 9, col, MAT_BEACON, rot=(cy * 0.30, tilt, 0.0))
    b.sphere((0.0, 0.0, 0.26), 0.42, 10, 7, C_YELLOW_RAIDER, MAT_BEACON, scale=(1.1, 0.95, 0.62))
    return b.finalize_and_export(ground_zero=False, ao_dist=0.8)


def build_part_smoke_puff():
    """Organic wind-sheared turbulent soot smoke cluster centered at (0,0,0) (fallback for vfx_smoke shader)."""
    b = StudioMeshBuilder("part_smoke_puff")
    lobes = [
        ((0.0, 0.0, 0.0), 0.44, (1.28, 0.88, 0.78)),
        ((0.36, 0.14, 0.14), 0.34, (1.18, 0.92, 0.80)),
        ((-0.34, -0.12, 0.08), 0.32, (1.15, 0.86, 0.76)),
        ((0.18, -0.24, 0.20), 0.26, (1.12, 0.88, 0.82)),
        ((-0.12, 0.22, -0.12), 0.28, (1.20, 0.84, 0.74)),
        ((0.52, 0.06, 0.26), 0.24, (1.25, 0.82, 0.72)),
    ]
    for pos, r, sc in lobes:
        b.sphere(pos, r, 9, 6, C_SMOKE, MAT_CONC, scale=sc)
    return b.finalize_and_export(ground_zero=False, ao_dist=0.8)


def build_phase_c_heroes():
    fns = [
        build_snowplow,
        build_halftrack,
        build_medium_tank,
        build_armored_train,
        build_part_radar_dish,
        build_part_tank_turret,
        build_part_pipe_segment,
    ]
    total_t, total_kb = 0, 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"PHASE_C_VEH_PARTS_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")


def build_wave_d3():
    fns = [
        build_rubble_tractor,
        build_nomad_raider,
        build_trench_tank,
        build_artillery,
        build_consortium_train,
        build_part_halftrack_turret,
        build_part_raider_turret,
        build_part_fire_plume,
        build_part_smoke_puff,
    ]
    total_t, total_kb = 0, 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"WAVE_D3_VEH_PARTS_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")
