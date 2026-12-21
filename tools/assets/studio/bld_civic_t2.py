"""Phase C/D Civic & Tier-2 industrial brutalist dieselpunk buildings modeled 1:1 from turnaround sheets.

Phase C Heroes (5):
  bld_housing, bld_greenhouse, bld_steel_foundry, bld_hospital, bld_radar
"""

import math
import random
from .geo_kit import (
    StudioMeshBuilder,
    MAT_CONC, MAT_SNOW, MAT_STEEL, MAT_GLASS, MAT_FLUID, MAT_WINDOW_LIT, MAT_BEACON,
    C_CONC, C_CONC_DARK, C_CONC_LIGHT,
    C_STEEL, C_STEEL_MID, C_STEEL_LIGHT, C_IRON_DARK,
    C_RUST, C_RUST_DARK, C_BRASS, C_AMBER, C_CYAN, C_RED, C_FURNACE,
    C_WARM_WIN, C_WARM_DIM, C_GLASS_DARK, C_GLASS_GREEN,
    C_SNOW, C_WOOD, C_SANDBAG, C_PLANT_GREEN, C_SOIL, C_OLIVE,
)


def build_housing():
    """5-story brutalist slab apartment block with cantilevered balconies, central stairwell, roof penthouse & ladder."""
    b = StudioMeshBuilder("bld_housing")
    b.concrete_plinth(4.10, 2.85, h=0.28, snow_drifts=True, seed=101)

    # Main 5-story monolithic poured-concrete core
    b.box((0.0, 0.0, 2.38), (3.55, 2.15, 4.20), C_CONC, MAT_CONC, bevel=0.05)
    # Central vertical stairwell core rib protruding slightly on front & back
    b.box((0.0, 0.0, 2.48), (0.86, 2.30, 4.38), C_CONC_LIGHT, MAT_CONC, bevel=0.04)
    # Corner concrete vertical pilasters
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.box((sx * 1.72, sy * 1.02, 2.38), (0.26, 0.26, 4.22), C_CONC_DARK, MAT_CONC, bevel=0.03)

    # Roof parapet curb + snow caps
    for py in (-1.06, 1.06):
        b.box((0.0, py, 4.54), (3.65, 0.16, 0.24), C_CONC_DARK, MAT_CONC, bevel=0.02)
    for px in (-1.75, 1.75):
        b.box((px, 0.0, 4.54), (0.16, 2.24, 0.24), C_CONC_DARK, MAT_CONC, bevel=0.02)
    b.roof_snow_cap(-0.95, 0.0, 4.48, 1.42, 1.85, thickness=0.11, seed=104)
    b.roof_snow_cap(0.95, 0.0, 4.48, 1.42, 1.85, thickness=0.11, seed=105)

    # 4 upper floors of recessed cantilevered balconies flanking central stairwell (front & back!)
    front_lit = {(0, -1): True, (0, 1): False, (1, -1): False, (1, 1): True, (2, -1): True, (2, 1): True, (3, -1): False, (3, 1): False}
    back_lit = {(0, -1): True, (0, 1): False, (1, -1): False, (1, 1): False, (2, -1): True, (2, 1): True, (3, -1): True, (3, 1): True}
    for fl, z in enumerate((1.12, 1.96, 2.80, 3.64)):
        for bx in (-1.12, 1.12):
            side_k = -1 if bx < 0 else 1
            b.balcony_bay("-Y", (bx, -1.075, z), w=1.08, depth=0.44, height=0.72, lit=front_lit[(fl, side_k)])
            b.balcony_bay("+Y", (bx, 1.075, z), w=1.08, depth=0.44, height=0.72, lit=back_lit[(fl, side_k)])
        # Central stairwell paired windows above ground floor (lit every other floor)
        b.recessed_window_row("-Y", (0.0, -1.15, z + 0.36), 2, 0.34, 0.24, 0.42, lit_seed=110 + fl, lit_ratio=(1.0 if fl % 2 == 0 else 0.0), include_snow=False)
        b.recessed_window_row("+Y", (0.0, 1.15, z + 0.36), 2, 0.34, 0.24, 0.42, lit_seed=120 + fl, lit_ratio=(0.5 if fl == 1 else 0.0), include_snow=False)

    # Ground floor recessed entrance portico + canopy + steps + flanking ground windows
    b.box((0.0, -1.32, 0.16), (1.06, 0.42, 0.20), C_CONC, MAT_CONC, bevel=0.02)
    b.blast_door("-Y", (0.0, -1.15, 0.28), w=0.72, h=0.78, warm_spill=True)
    b.box((0.0, -1.36, 1.04), (1.12, 0.46, 0.10), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
    b.box((0.0, -1.38, 1.11), (1.02, 0.36, 0.05), C_SNOW, MAT_SNOW, bevel=0.015)
    b.recessed_window_row("-Y", (-1.12, -1.08, 0.72), 2, 0.48, 0.32, 0.34, lit_seed=131, lit_ratio=0.5)
    b.recessed_window_row("-Y", (1.12, -1.08, 0.72), 2, 0.48, 0.32, 0.34, lit_seed=132, lit_ratio=0.5)
    # Rear service door
    b.blast_door("+Y", (0.0, 1.15, 0.28), w=0.64, h=0.76, warm_spill=False)

    # Side gable facades: vertical window stacks + caged maintenance ladder (+X) + downspout pipe (-X)
    for sx, fdir in ((-1.0, "-X"), (1.0, "+X")):
        for fl, z in enumerate((0.76, 1.54, 2.38, 3.22, 4.02)):
            lit_a = 1.0 if ((fl + (1 if sx > 0 else 0)) % 3 == 0) else 0.0
            lit_b = 1.0 if ((fl * 2 + (0 if sx > 0 else 1)) % 4 == 0) else 0.0
            b.recessed_window_row(fdir, (sx * 1.78, -0.40, z), 1, 0.5, 0.34, 0.40, lit_seed=140 + fl, lit_ratio=lit_a, include_snow=False)
            b.recessed_window_row(fdir, (sx * 1.78, 0.40, z), 1, 0.5, 0.34, 0.40, lit_seed=160 + fl, lit_ratio=lit_b, include_snow=False)
    b.caged_ladder(1.80, 0.0, 0.30, 4.48, face_dir="+X")
    b.bent_pipe_run([(-1.82, -0.78, 0.28), (-1.82, -0.78, 4.58), (-1.52, -0.78, 4.58)], radius=0.05, segs=8, rgb=C_STEEL_MID, flanges=False)

    # Rooftop mechanical stairwell penthouse, twin vent pipes, HVAC box & snow
    b.box((0.05, 0.12, 4.92), (1.28, 1.12, 0.88), C_CONC_DARK, MAT_CONC, bevel=0.03)
    b.box((0.05, 0.12, 5.40), (1.36, 1.20, 0.10), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
    b.roof_snow_cap(0.05, 0.12, 5.44, 1.20, 1.04, thickness=0.09, seed=177)
    b.cyl((-1.32, 0.58, 4.86), 0.11, 0.10, 0.78, 10, C_IRON_DARK, MAT_STEEL)
    b.cyl((1.35, -0.45, 4.82), 0.12, 0.11, 0.70, 10, C_STEEL_MID, MAT_STEEL)
    b.cyl((0.52, -0.58, 4.70), 0.16, 0.16, 0.42, 10, C_STEEL, MAT_STEEL)
    b.cyl((-0.32, 0.22, 5.62), 0.09, 0.08, 0.42, 8, C_IRON_DARK, MAT_STEEL)

    return b.finalize_and_export(ao_dist=2.0)


def build_greenhouse():
    """Arched steel-ribbed hydroponic greenhouse: concrete dwarf walls, glowing amber interior, crop beds & steam pipes."""
    b = StudioMeshBuilder("bld_greenhouse")
    b.concrete_plinth(4.00, 3.05, h=0.28, snow_drifts=True, seed=201)

    # Concrete sloped buttressed dwarf walls along sides & ends
    for sy in (-1.0, 1.0):
        b.trapezoid_box((0.0, sy * 1.28, 0.62), 3.82, 0.46, 3.74, 0.28, 0.68, C_CONC, MAT_CONC)
        b.box((0.0, sy * 1.28, 0.98), (3.88, 0.34, 0.08), C_CONC_LIGHT, MAT_CONC, bevel=0.015)
        b.box((0.0, sy * 1.38, 1.04), (3.70, 0.16, 0.05), C_SNOW, MAT_SNOW, bevel=0.015)
    for sx in (-1.0, 1.0):
        b.trapezoid_box((sx * 1.80, 0.0, 0.62), 0.42, 2.72, 0.28, 2.66, 0.68, C_CONC, MAT_CONC)

    # Corner angled masonry piers
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.trapezoid_box((sx * 1.72, sy * 1.36, 0.66), 0.38, 0.48, 0.24, 0.26, 0.78, C_CONC_DARK, MAT_CONC)

    # Warm lit interior floor, raised soil hydroponic crop beds & lush green foliage rows!
    b.box((0.0, 0.0, 0.34), (3.30, 2.15, 0.12), C_CONC_DARK, MAT_CONC)
    for by in (-0.64, 0.64):
        b.box((0.0, by, 0.56), (2.96, 0.64, 0.34), C_SOIL, MAT_CONC, bevel=0.02)
        for kx in range(-3, 4):
            cx = kx * 0.40
            b.sphere((cx, by, 0.80), 0.19, 8, 5, C_PLANT_GREEN, MAT_CONC, scale=(1.15, 1.05, 0.72))
            b.sphere((cx + 0.12, by + 0.10, 0.88), 0.13, 7, 4, (0.34, 0.56, 0.27), MAT_CONC)
    # Interior warm overhead grow-lamp rail & glowing amber lamps + heating pipe loop
    b.cyl((0.0, 0.0, 1.92), 0.065, 0.065, 3.30, 8, C_RUST, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    for lx in (-1.05, 0.0, 1.05):
        b.box((lx, 0.0, 1.80), (0.36, 0.36, 0.08), C_IRON_DARK, MAT_STEEL)
        b.sphere((lx, 0.0, 1.72), 0.15, 8, 6, C_WARM_WIN, MAT_WINDOW_LIT, scale=(1.1, 1.1, 0.65))
        # Subtle warm interior light floor bounce strip
        b.box((lx, 0.0, 0.42), (0.55, 0.48, 0.02), C_WARM_DIM, MAT_WINDOW_LIT)

    # Faceted arched steel greenhouse vault ribs + glazing panels (glass + mullions!)
    # Vault profile: vertical sides from z=0.98..1.62, chamfered shoulder up to z=2.36 ridge!
    profile = [
        (-1.26, 0.98),
        (-1.26, 1.66),
        (-0.98, 2.12),
        (-0.46, 2.40),
        (0.46, 2.40),
        (0.98, 2.12),
        (1.26, 1.66),
        (1.26, 0.98),
    ]
    # Heavy riveted steel arch portal frames at 4 bays
    for rx in (-1.78, -0.59, 0.59, 1.78):
        for i in range(len(profile) - 1):
            y0, z0 = profile[i]
            y1, z1 = profile[i + 1]
            b.cyl_between((rx, y0, z0), (rx, y1, z1), 0.085, 0.085, 8, C_IRON_DARK, MAT_STEEL)
            b.sphere((rx, y1, z1), 0.09, 6, 5, C_STEEL_LIGHT, MAT_STEEL)
    # Longitudinal purlins
    for y_p, z_p in profile[1:-1]:
        b.cyl_between((-1.80, y_p, z_p), (1.80, y_p, z_p), 0.055, 0.055, 8, C_STEEL_MID, MAT_STEEL)
    # Translucent frosted greenish glass panes spanning between arch ribs!
    for seg_x in (-1.185, 0.0, 1.185):
        for i in range(len(profile) - 1):
            y0, z0 = profile[i]
            y1, z1 = profile[i + 1]
            mid_y, mid_z = (y0 + y1) * 0.5, (z0 + z1) * 0.5
            dy, dz = y1 - y0, z1 - z0
            seg_len = math.hypot(dy, dz)
            ang_x = math.atan2(dz, dy)
            # Outer glazing: dark frosted green glass across entire vault (warm grow lamps glow softly inside!)
            b.box((seg_x, mid_y, mid_z), (1.10, seg_len - 0.06, 0.032), C_GLASS_GREEN, MAT_GLASS, rot=(ang_x, 0.0, 0.0))
            # Thin mid-bay mullion
            b.cyl_between((seg_x, y0, z0), (seg_x, y1, z1), 0.022, 0.022, 5, C_IRON_DARK, MAT_STEEL)
        # Subtle warm amber interior louver band visible under center arch apex (no opaque yellow slab!)
        b.box((seg_x, 0.0, 2.30), (0.82, 0.36, 0.02), C_WARM_DIM, MAT_WINDOW_LIT)
        # Thin snow drifts resting along lower eaves & roof edges
        b.box((seg_x, -0.88, 2.22), (0.86, 0.30, 0.045), C_SNOW, MAT_SNOW, rot=(0.55, 0.0, 0.0), bevel=0.015)
        b.box((seg_x, 0.88, 2.22), (0.86, 0.30, 0.045), C_SNOW, MAT_SNOW, rot=(-0.55, 0.0, 0.0), bevel=0.015)

    # End-wall vertical mullions & glazed gables
    for sx in (-1.0, 1.0):
        ex = sx * 1.78
        for my in (-0.64, 0.0, 0.64):
            b.cyl_between((ex, my, 0.98), (ex, my, 2.30 - abs(my) * 0.25), 0.032, 0.032, 6, C_IRON_DARK, MAT_STEEL)
        b.box((ex - sx * 0.02, 0.0, 1.66), (0.03, 2.22, 1.24), C_GLASS_GREEN, MAT_GLASS)

    # Front double armored airlock door (-X side facing camera-friendly front; add matching door on +X for clear readability)
    b.blast_door("-X", (-1.82, 0.0, 0.28), w=0.88, h=1.08, warm_spill=True)
    # Rear insulated steam heat-exchanger box & flanged pipe elbow (+X)
    b.box((1.96, 0.0, 0.86), (0.48, 0.96, 0.94), C_STEEL, MAT_STEEL, bevel=0.04)
    b.box((2.18, 0.0, 0.86), (0.10, 0.72, 0.72), C_STEEL_LIGHT, MAT_STEEL, bevel=0.02)
    b.bent_pipe_run([(2.05, 0.38, 1.20), (2.28, 0.38, 1.20), (2.28, 0.38, 0.28)], radius=0.07, segs=8, rgb=C_STEEL_MID, flanges=True, fluid_collar_idx=1)
    b.bent_pipe_run([(2.05, -0.38, 0.95), (2.24, -0.38, 0.95), (2.24, -0.38, 0.28)], radius=0.06, segs=8, rgb=C_STEEL_MID, flanges=True)

    # Twin rooftop steam louver vent stacks
    for vx in (-0.88, 0.88):
        b.box((vx, 0.0, 2.50), (0.44, 0.54, 0.26), C_STEEL_MID, MAT_STEEL, bevel=0.02)
        b.box((vx, 0.0, 2.64), (0.48, 0.58, 0.05), C_SNOW, MAT_SNOW, bevel=0.015)

    return b.finalize_and_export(ao_dist=1.7)


def build_steel_foundry():
    """Iconic 3-bay sawtooth foundry w/ roaring molten forge bay, massive chimney+duct & exterior X-braced gantry crane."""
    b = StudioMeshBuilder("bld_steel_foundry")
    b.concrete_plinth(4.90, 3.60, h=0.28, snow_drifts=True, seed=301)

    # Main corrugated gunmetal/concrete industrial hall offset to +X=0.45 so gantry crane dominates -X yard!
    b.box((0.45, 0.15, 1.38), (3.30, 2.85, 2.20), C_CONC_DARK, MAT_CONC, bevel=0.04)
    # Wall steel ribs & lower masonry dado band
    for wx in (-0.95, 0.05, 1.05, 1.95):
        b.box((wx, -1.29, 1.38), (0.14, 0.12, 2.20), C_IRON_DARK, MAT_STEEL)
        b.box((wx, 1.59, 1.38), (0.14, 0.12, 2.20), C_IRON_DARK, MAT_STEEL)
    b.box((0.45, 0.15, 0.56), (3.38, 2.92, 0.56), C_CONC, MAT_CONC, bevel=0.02)

    # 3-bay sawtooth roof with north-light glass strips & snow patches!
    b.sawtooth_roof(0.45, 0.15, 2.48, 3.30, 2.88, bays=3, peak_h=0.68)

    # Front wide assembly bays: LEFT bay recessed workroom, RIGHT bay roaring glowing molten forge hearth!
    for bx, molten in ((-0.32, False), (1.18, True)):
        # Frame + overhead open bi-fold steel doors swung outward
        b.box((bx, -1.28, 0.96), (1.18, 0.18, 1.36), C_IRON_DARK, MAT_STEEL)
        b.box((bx, -1.32, 0.92), (0.98, 0.12, 1.18), C_FURNACE if molten else (0.09, 0.10, 0.12), MAT_BEACON if molten else MAT_STEEL)
        if molten:
            # Lower crucible hearth & glowing spilled amber floor apron
            b.box((bx, -1.42, 0.34), (0.92, 0.30, 0.12), C_WARM_WIN, MAT_WINDOW_LIT)
            b.box((bx, -1.52, 0.52), (0.34, 0.22, 0.38), C_STEEL, MAT_STEEL)
        else:
            b.crate(bx - 0.18, -1.42, 0.28, w=0.28, d=0.22, h=0.22)
        # Swung-open armored doors
        b.box((bx - 0.58, -1.48, 0.92), (0.06, 0.42, 1.18), C_STEEL_MID, MAT_STEEL, rot=(0.0, 0.0, -0.35))
        b.box((bx + 0.58, -1.48, 0.92), (0.06, 0.42, 1.18), C_STEEL_MID, MAT_STEEL, rot=(0.0, 0.0, 0.35))
        # High transom industrial windows above bay doors
        b.recessed_window_row("-Y", (bx, -1.28, 1.98), 2, 0.46, 0.38, 0.34, lit_seed=310 + int(bx * 10), lit_ratio=0.5, include_snow=False)

    # Side & rear multi-pane industrial windows + rear service door + shed lean-to
    b.recessed_window_row("+X", (2.11, -0.45, 1.38), 2, 0.72, 0.52, 0.62, lit_seed=315, lit_ratio=0.5)
    b.recessed_window_row("+Y", (0.20, 1.58, 1.52), 3, 0.68, 0.46, 0.46, lit_seed=316, lit_ratio=0.33)
    b.blast_door("+Y", (1.35, 1.58, 0.28), w=0.66, h=0.88, warm_spill=False)
    b.box((2.32, 0.68, 0.72), (0.64, 1.15, 0.88), C_STEEL_MID, MAT_STEEL, bevel=0.02)
    b.roof_snow_cap(2.32, 0.68, 1.16, 0.58, 1.08, thickness=0.08, seed=318)

    # Towering riveted blast-furnace brick/rusted-iron chimney + sweeping bent exhaust ducts
    b.box((1.55, 1.15, 1.45), (0.98, 0.98, 2.35), C_CONC_DARK, MAT_CONC, bevel=0.04)
    b.industrial_chimney(1.55, 1.15, 2.58, 3.20, 0.46, 0.33, rings=5, ladder_dir=(0.0, 1.0, 0.0))
    # Big rear bent flue duct running from hall roof into chimney base
    b.bent_pipe_run([
        (0.55, 1.15, 2.15), (0.55, 1.72, 2.15), (1.55, 1.72, 2.15), (1.55, 1.45, 2.15)
    ], radius=0.22, segs=12, rgb=C_STEEL_MID, flanges=True)
    # Two gooseneck roof vents
    for vx in (-0.82, 0.92):
        b.bent_pipe_run([(vx, -0.78, 2.95), (vx, -0.78, 3.40), (vx, -0.96, 3.48)], radius=0.11, segs=8, rgb=C_STEEL_LIGHT, flanges=False)

    # Dramatic exterior X-braced steel overhead gantry crane spanning -X foundry yard!
    b.gantry_crane(-1.72, -0.15, 0.28, span_x=1.22, span_y=2.45, height=3.15)
    # Stacked steel I-beams & coal/fuel drums in crane yard
    for iz in (0.34, 0.44):
        b.box((-1.72, -0.75, iz), (1.10, 0.14, 0.08), C_STEEL_LIGHT, MAT_STEEL)
        b.box((-1.72, -0.52, iz), (1.10, 0.14, 0.08), C_STEEL_LIGHT, MAT_STEEL)
    b.drum(-1.38, 0.65, 0.28, rgb=C_RUST)
    b.drum(-1.68, 0.72, 0.28, rgb=C_STEEL)
    b.drum(-1.42, 0.96, 0.28, rgb=C_RUST_DARK)

    return b.finalize_and_export(ao_dist=2.0)


def build_hospital():
    """Stepped 3-wing brutalist medical shelter — GOLDEN-AMBER industrial cross emblem (NO Red Cross!)."""
    b = StudioMeshBuilder("bld_hospital")
    b.concrete_plinth(4.30, 3.10, h=0.28, snow_drifts=True, seed=401)

    # Wing 1: Left 3-story ward block
    b.box((-1.15, 0.15, 1.72), (1.58, 2.25, 2.90), C_CONC_LIGHT, MAT_CONC, bevel=0.04)
    # Wing 2: Taller central elevator/stair core with bold amber cross parapet plate!
    b.box((0.05, 0.15, 2.02), (1.18, 2.40, 3.48), C_CONC, MAT_CONC, bevel=0.04)
    # Wing 3: Right 2-story clinic block lifted over covered ambulance bay drive-through!
    b.box((1.28, 0.25, 2.12), (1.35, 2.15, 1.62), C_CONC_LIGHT, MAT_CONC, bevel=0.04)
    # Heavy concrete piers holding right wing open portico above drive-through bay
    b.box((1.88, -0.74, 0.80), (0.24, 0.24, 1.06), C_CONC_DARK, MAT_CONC)
    b.box((1.88, 1.24, 0.80), (0.24, 0.24, 1.06), C_CONC_DARK, MAT_CONC)
    b.box((0.68, -0.74, 0.80), (0.22, 0.24, 1.06), C_CONC_DARK, MAT_CONC)

    # Forward low reception lobby & entrance steps
    b.box((0.05, -1.16, 0.92), (1.34, 0.66, 1.28), C_CONC_LIGHT, MAT_CONC, bevel=0.03)
    b.box((0.05, -1.56, 0.14), (0.98, 0.34, 0.18), C_CONC, MAT_CONC, bevel=0.02)
    b.blast_door("-Y", (0.05, -1.50, 0.28), w=0.72, h=0.80, warm_spill=True)
    b.recessed_window_row("-Y", (0.05, -1.50, 1.32), 3, 0.36, 0.28, 0.28, lit_seed=405, lit_ratio=1.0, include_snow=False)
    b.roof_snow_cap(0.05, -1.16, 1.56, 1.22, 0.56, thickness=0.07, seed=406)

    # ORIGINAL GENEVA-SAFE GOLDEN-AMBER INDUSTRIAL CROSS ON DARK STEEL PLATES (front parapet + flat roof!)
    # Front parapet plate
    b.box((0.05, -1.07, 3.04), (0.96, 0.08, 0.96), C_STEEL, MAT_STEEL, bevel=0.02)
    b.box((0.05, -1.12, 3.04), (0.68, 0.05, 0.22), C_AMBER, MAT_BEACON)
    b.box((0.05, -1.12, 3.04), (0.22, 0.05, 0.68), C_AMBER, MAT_BEACON)
    # Rooftop helipad/beacon plate
    b.box((0.05, 0.15, 3.79), (1.02, 1.12, 0.08), C_STEEL, MAT_STEEL, bevel=0.02)
    b.box((0.05, 0.15, 3.85), (0.76, 0.24, 0.05), C_AMBER, MAT_BEACON)
    b.box((0.05, 0.15, 3.85), (0.24, 0.76, 0.05), C_AMBER, MAT_BEACON)

    # Roof parapets, snow caps & exhaust vents
    b.roof_snow_cap(-1.15, 0.15, 3.16, 1.40, 2.02, thickness=0.09, seed=408)
    b.roof_snow_cap(1.28, 0.25, 2.93, 1.18, 1.92, thickness=0.09, seed=409)
    b.box((-1.32, 0.45, 3.30), (0.36, 0.34, 0.24), C_STEEL_MID, MAT_STEEL)
    b.box((1.35, 0.55, 3.08), (0.34, 0.32, 0.24), C_STEEL_MID, MAT_STEEL)
    b.caged_ladder(0.64, 0.90, 2.86, 3.78, face_dir="+Y")

    # Ward recessed windows across front, back & side walls (deterministic warm mix!)
    for fl, z in enumerate((0.92, 1.72, 2.52)):
        b.recessed_window_row("-Y", (-1.15, -0.98, z), 2, 0.62, 0.40, 0.46, lit_seed=410 + fl, lit_ratio=(1.0 if fl == 1 else 0.50), include_snow=False)
        b.recessed_window_row("+Y", (-1.15, 1.28, z), 2, 0.62, 0.40, 0.46, lit_seed=420 + fl, lit_ratio=(0.50 if fl == 0 else 0.0), include_snow=False)
    for fl, z in enumerate((1.78, 2.52)):
        b.recessed_window_row("-Y", (1.28, -0.83, z), 2, 0.58, 0.38, 0.42, lit_seed=430 + fl, lit_ratio=(1.0 if fl == 0 else 0.0), include_snow=False)
        b.recessed_window_row("+Y", (1.28, 1.33, z), 2, 0.58, 0.38, 0.42, lit_seed=440 + fl, lit_ratio=(0.50 if fl == 1 else 0.0), include_snow=False)
    b.recessed_window_row("+X", (1.96, 0.25, 2.15), 2, 0.80, 0.40, 0.44, lit_seed=450, lit_ratio=0.5, include_snow=False)
    b.recessed_window_row("-X", (-1.94, 0.15, 1.72), 2, 0.80, 0.40, 0.44, lit_seed=452, lit_ratio=1.0, include_snow=False)
    # Rear heavy square galvanized ventilation duct & service door
    b.box((0.05, 1.48, 2.12), (0.38, 0.30, 2.38), C_STEEL_MID, MAT_STEEL, bevel=0.02)
    b.blast_door("+Y", (0.28, 1.35, 0.28), w=0.58, h=0.78)

    # Side low perimeter wire fence, medical crates & sandbag guard corner
    b.barbed_wire_fence((-2.10, -1.42), (-2.10, 0.30), 0.28, posts=3)
    b.sandbag_wall((-2.10, -1.42), (-1.45, -1.42), 0.28, rows=2, bag_len=0.28, bag_r=0.08)
    b.crate(-1.68, -1.16, 0.28, w=0.34, d=0.26, h=0.26, rgb=C_OLIVE)
    b.crate(-1.32, -1.20, 0.28, w=0.26, d=0.24, h=0.22, rgb=C_WOOD)

    return b.finalize_and_export(ao_dist=1.8)


def build_radar():
    """Octagonal reinforced concrete bunker + tall open X-braced steel lattice mast reaching y=6.85 mount for part_radar_dish!"""
    b = StudioMeshBuilder("bld_radar")
    # Heavy octagonal chamfered foundation & concrete bunker base
    b.oct_prism((0.0, 0.0, 0.16), 2.15, 2.08, 0.32, C_CONC_DARK, MAT_CONC)
    b.oct_prism((0.0, 0.0, 0.92), 1.88, 1.72, 1.24, C_CONC, MAT_CONC)
    b.oct_prism((0.0, 0.0, 1.56), 1.82, 1.78, 0.14, C_CONC_LIGHT, MAT_CONC)
    b.oct_prism((0.0, 0.0, 1.65), 1.62, 1.62, 0.06, C_SNOW, MAT_SNOW)

    # Angled corner buttresses around bunker perimeter
    for a_deg in (22, 68, 112, 158, 202, 248, 292, 338):
        a = math.radians(a_deg)
        r = 1.74
        b.box((math.cos(a) * r, math.sin(a) * r, 0.72), (0.36, 0.26, 0.96), C_CONC_DARK, MAT_CONC, rot=(0.0, 0.0, a), bevel=0.03)
    for a_deg in (40, 135, 220, 315):
        a = math.radians(a_deg)
        b.snow_mound(math.cos(a) * 1.98, math.sin(a) * 1.98, 0.0, 0.42, 0.30, 0.16, seed=a_deg + 500)

    # Armored front blast door + side louvered exhaust grilles + deck perimeter iron railings
    b.blast_door("-Y", (0.0, -1.78, 0.30), w=0.82, h=0.92, warm_spill=False)
    for sx, fdir in ((-1.0, "-X"), (1.0, "+X")):
        b.box((sx * 1.76, 0.0, 0.98), (0.08, 0.78, 0.36), C_IRON_DARK, MAT_STEEL)
        for gz in (0.90, 0.98, 1.06):
            b.box((sx * 1.80, 0.0, gz), (0.05, 0.70, 0.03), C_STEEL_LIGHT, MAT_STEEL)
    b.railing_rect(0.0, 0.0, 1.64, 2.38, 2.38, h=0.32, posts_per_side=4)

    # Tall open 4-leg X-braced steel lattice mast climbing to upper gallery at z=5.82!
    b.truss_tower(1.62, 5.82, 0.82, 0.46, bays=4, rgb=C_STEEL_MID, cx=0.0, cy=0.0)
    b.caged_ladder(0.0, -0.66, 1.62, 5.82, face_dir="-Y")

    # Upper circular maintenance catwalk gallery deck & safety railing
    b.cyl((0.0, 0.0, 5.86), 1.06, 1.06, 0.12, 16, C_STEEL_LIGHT, MAT_STEEL)
    for i in range(16):
        a0 = (i / 16.0) * math.tau
        a1 = ((i + 1) / 16.0) * math.tau
        p0 = (math.cos(a0) * 1.02, math.sin(a0) * 1.02, 5.92)
        p1 = (math.cos(a1) * 1.02, math.sin(a1) * 1.02, 5.92)
        b.cyl_between(p0, (p0[0], p0[1], 6.26), 0.022, 0.022, 5, C_IRON_DARK, MAT_STEEL)
        b.cyl_between((p0[0], p0[1], 6.26), (p1[0], p1[1], 6.26), 0.022, 0.022, 5, C_IRON_DARK, MAT_STEEL)
        b.cyl_between((p0[0], p0[1], 6.08), (p1[0], p1[1], 6.08), 0.015, 0.015, 5, C_STEEL_LIGHT, MAT_STEEL)

    # 4 corner vertical dipole/VHF sensor fins around gallery + tall cyan tip mast
    for a_deg in (30, 150, 210, 330):
        a = math.radians(a_deg)
        b.box((math.cos(a) * 1.12, math.sin(a) * 1.12, 6.20), (0.08, 0.08, 0.72), C_STEEL, MAT_STEEL)
    b.cyl((0.84, 0.56, 6.72), 0.022, 0.012, 1.48, 6, C_IRON_DARK, MAT_STEEL)
    b.sphere((0.84, 0.56, 7.48), 0.055, 8, 6, C_CYAN, MAT_BEACON)

    # Centered azimuth turret collar pedestal terminating at z=6.85 (matches SimBridgeNode.cs radar dish mount y=6.85!)
    b.cyl((0.0, 0.0, 6.28), 0.56, 0.48, 0.72, 16, C_STEEL, MAT_STEEL)
    b.cyl((0.0, 0.0, 6.70), 0.52, 0.44, 0.24, 16, C_IRON_DARK, MAT_STEEL)
    b.cyl((0.0, 0.0, 6.84), 0.36, 0.36, 0.06, 14, C_STEEL_LIGHT, MAT_STEEL)

    return b.finalize_and_export(ao_dist=2.2)


def build_canteen():
    """Brutalist mess hall: pitched corrugated roof w/ snow, warm serving windows under awning, double door, chimney & lean-to."""
    b = StudioMeshBuilder("bld_canteen")
    b.concrete_plinth(4.00, 2.95, h=0.28, snow_drifts=True, seed=801)
    b.box((0.0, 0.0, 1.02), (3.55, 2.25, 1.48), C_CONC, MAT_CONC, bevel=0.04)
    # Corner pilasters & battered side piers
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.trapezoid_box((sx * 1.68, sy * 1.08, 0.96), 0.34, 0.38, 0.24, 0.24, 1.38, C_CONC_DARK, MAT_CONC)
    # Low pitched corrugated steel gable roof + snow drifts
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.62, 1.98), (3.76, 1.32, 0.12), C_STEEL_MID, MAT_STEEL, rot=(-sy * 0.26, 0.0, 0.0), bevel=0.02)
        b.box((0.0, sy * 0.72, 2.04), (3.52, 0.96, 0.05), C_SNOW, MAT_SNOW, rot=(-sy * 0.26, 0.0, 0.0))
    b.box((0.0, 0.0, 2.16), (3.78, 0.22, 0.14), C_IRON_DARK, MAT_STEEL)
    # Front armored double door + steps + side warm serving window row under corrugated awning canopy!
    b.box((-1.02, -1.36, 0.16), (1.02, 0.44, 0.20), C_CONC, MAT_CONC, bevel=0.02)
    b.blast_door("-Y", (-1.02, -1.13, 0.28), w=0.78, h=0.92, warm_spill=False)
    b.recessed_window_row("-Y", (0.58, -1.13, 1.00), 4, 0.44, 0.36, 0.48, lit_seed=806, lit_ratio=1.0, include_snow=False)
    b.box((0.58, -1.42, 1.42), (1.96, 0.56, 0.08), C_STEEL_MID, MAT_STEEL, rot=(0.24, 0.0, 0.0))
    b.box((0.58, -1.44, 1.48), (1.88, 0.44, 0.04), C_SNOW, MAT_SNOW, rot=(0.24, 0.0, 0.0))
    # Side warm windows & exterior manifold pipes + tall steel kitchen chimney w/ cowl!
    b.recessed_window_row("+X", (1.78, 0.0, 1.02), 2, 0.78, 0.48, 0.52, lit_seed=808, lit_ratio=0.5, include_snow=False)
    b.recessed_window_row("-X", (-1.78, 0.0, 1.02), 2, 0.78, 0.48, 0.52, lit_seed=809, lit_ratio=0.5, include_snow=False)
    b.industrial_chimney(0.92, 0.88, 1.76, 1.78, 0.22, 0.15, rings=3)
    b.cyl((0.92, 0.88, 3.66), 0.26, 0.08, 0.12, 10, C_IRON_DARK, MAT_STEEL)
    b.cyl((-1.08, -0.18, 2.26), 0.11, 0.09, 0.42, 8, C_STEEL_MID, MAT_STEEL)
    b.cyl((-1.08, -0.18, 2.52), 0.18, 0.05, 0.10, 8, C_IRON_DARK, MAT_STEEL)
    # Rear coal/supply lean-to shed + crates & steel drums
    b.box((0.36, 1.46, 0.72), (1.92, 0.68, 0.88), C_STEEL, MAT_STEEL, bevel=0.02)
    b.box((0.36, 1.48, 1.20), (2.00, 0.76, 0.08), C_SNOW, MAT_SNOW, rot=(-0.18, 0.0, 0.0))
    b.crate(-0.92, 1.38, 0.28, w=0.38, d=0.30, h=0.28)
    b.drum(-1.38, 1.34, 0.28, rgb=C_RUST)
    b.drum(-1.62, 1.26, 0.28, rgb=C_STEEL)
    b.crate(1.52, 1.32, 0.28, w=0.36, d=0.28, h=0.26)
    return b.finalize_and_export(ao_dist=1.6)


def build_snowplow_garage():
    """Wide brutalist motorpool depot: twin ribbed sectional garage doors (one ajar amber glow), floodlights & fuel drum rack."""
    b = StudioMeshBuilder("bld_snowplow_garage")
    b.concrete_plinth(4.40, 3.35, h=0.26, snow_drifts=True, seed=821)
    b.box((0.0, 0.12, 1.16), (3.85, 2.56, 1.82), C_CONC, MAT_CONC, bevel=0.04)
    # Corner battered piers & central divider pier
    for px in (-1.86, 0.0, 1.86):
        b.trapezoid_box((px, -1.16, 1.06), 0.34, 0.42, 0.26, 0.28, 1.62, C_CONC_DARK, MAT_CONC)
    # Flat riveted steel parapet cornice + rooftop snow + exhaust stacks + louvered vents
    b.box((0.0, 0.12, 2.14), (4.02, 2.74, 0.22), C_STEEL_MID, MAT_STEEL, bevel=0.03)
    b.roof_snow_cap(0.0, 0.12, 2.25, 3.74, 2.46, thickness=0.10, seed=824)
    for vx, vy in ((-1.10, 0.40), (0.88, -0.22), (0.98, 0.72)):
        b.box((vx, vy, 2.38), (0.58, 0.48, 0.24), C_STEEL, MAT_STEEL, bevel=0.02)
    b.cyl((1.35, 0.92, 2.66), 0.11, 0.10, 0.78, 10, C_IRON_DARK, MAT_STEEL)
    b.cyl((1.06, 0.92, 2.60), 0.10, 0.09, 0.66, 10, C_STEEL_MID, MAT_STEEL)

    # Twin vehicle concrete ramp aprons
    for bx in (-0.94, 0.94):
        b.box((bx, -1.52, 0.13), (1.36, 0.56, 0.18), C_CONC_LIGHT, MAT_CONC, rot=(-0.22, 0.0, 0.0))
    # Left door CLOSED ribbed steel; Right door HALF-OPEN revealing warm amber bay interior!
    b.box((-0.94, -1.17, 1.00), (1.34, 0.12, 1.44), C_STEEL_LIGHT, MAT_STEEL)
    for rz in (0.48, 0.72, 0.96, 1.20, 1.44):
        b.box((-0.94, -1.24, rz), (1.28, 0.04, 0.05), C_IRON_DARK, MAT_STEEL)
    b.box((0.94, -1.16, 1.38), (1.34, 0.12, 0.68), C_STEEL_LIGHT, MAT_STEEL)
    b.box((0.94, -1.12, 0.72), (1.24, 0.10, 0.88), C_IRON_DARK, MAT_STEEL)
    b.box((0.94, -1.16, 0.96), (1.10, 0.04, 0.14), C_WARM_WIN, MAT_WINDOW_LIT)
    b.box((0.94, -1.18, 0.34), (1.18, 0.24, 0.06), C_WARM_DIM, MAT_WINDOW_LIT)
    b.box((0.94, -1.18, 1.04), (1.32, 0.05, 0.06), C_IRON_DARK, MAT_STEEL)
    # Overhead floodlight bars above both bay doors
    for bx in (-0.94, 0.94):
        b.box((bx, -1.32, 1.84), (1.38, 0.14, 0.10), C_IRON_DARK, MAT_STEEL)
        for lx in (-0.42, 0.0, 0.42):
            b.box((bx + lx, -1.32, 1.78), (0.14, 0.10, 0.06), C_AMBER, MAT_BEACON)

    # Side high clerestory windows, diesel drum rack, tool crates & flanged exterior pump pipe w/ red handwheel!
    b.recessed_window_row("+X", (1.94, 0.12, 1.56), 3, 0.62, 0.46, 0.34, lit_seed=826, lit_ratio=0.0, include_snow=False)
    b.recessed_window_row("-X", (-1.94, 0.12, 1.56), 3, 0.62, 0.46, 0.34, lit_seed=827, lit_ratio=0.33, include_snow=False)
    b.blast_door("+Y", (0.85, 1.40, 0.26), w=0.68, h=0.88, warm_spill=False)
    for dy in (-0.28, 0.02, 0.32):
        b.drum(2.08, dy, 0.26, r=0.12, h=0.38, rgb=C_RUST_DARK if dy < 0 else C_STEEL)
    b.crate(2.06, 0.84, 0.26, w=0.34, d=0.28, h=0.26, rgb=C_OLIVE)
    b.bent_pipe_run([(1.92, -0.78, 0.92), (2.14, -0.78, 0.92), (2.14, -0.78, 0.26)], radius=0.065, segs=8, rgb=C_STEEL_MID, flanges=True)
    b.hand_wheel((2.16, -0.78, 0.66), radius=0.15, axis='X', rgb=C_RED, alpha=MAT_STEEL, spokes=4)
    return b.finalize_and_export(ao_dist=1.7)


def build_chemical_plant():
    """Twin pressurized spherical reaction vessels (muted teal + dark iron), catwalk, scrubber tower & lab shack."""
    b = StudioMeshBuilder("bld_chemical_plant")
    b.concrete_plinth(4.10, 3.20, h=0.28, snow_drifts=True, seed=841)
    # Left muted teal pressurized sphere + bolted equator flange + subtle cyan gauge collar!
    b.sphere((-0.98, -0.34, 1.24), 0.78, 18, 12, (0.24, 0.38, 0.42), MAT_STEEL)
    b.cyl((-0.98, -0.34, 1.24), 0.83, 0.83, 0.10, 18, C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((-0.98, -0.34, 1.48), 0.78, 0.78, 0.08, 18, C_CYAN, MAT_FLUID)
    for a_deg in (45, 135, 225, 315):
        a = math.radians(a_deg)
        b.cyl_between((-0.98 + math.cos(a) * 0.52, -0.34 + math.sin(a) * 0.52, 0.28), (-0.98 + math.cos(a) * 0.44, -0.34 + math.sin(a) * 0.44, 0.82), 0.065, 0.065, 6, C_IRON_DARK, MAT_STEEL)
    # Right dark oiled-iron pressurized sphere
    b.sphere((0.76, -0.34, 1.12), 0.68, 16, 12, C_STEEL, MAT_STEEL)
    b.cyl((0.76, -0.34, 1.12), 0.73, 0.73, 0.09, 16, C_STEEL_LIGHT, MAT_STEEL)
    for a_deg in (45, 135, 225, 315):
        a = math.radians(a_deg)
        b.cyl_between((0.76 + math.cos(a) * 0.46, -0.34 + math.sin(a) * 0.46, 0.28), (0.76 + math.cos(a) * 0.38, -0.34 + math.sin(a) * 0.38, 0.74), 0.06, 0.06, 6, C_IRON_DARK, MAT_STEEL)

    # Tall rear vertical cylindrical chemical scrubber tower w/ dome, snow & flanged rings
    b.cyl((-0.88, 0.82, 2.02), 0.50, 0.46, 3.48, 16, C_STEEL_MID, MAT_STEEL)
    b.sphere((-0.88, 0.82, 3.76), 0.46, 14, 7, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 1.0, 0.48))
    b.snow_mound(-0.88, 0.82, 3.92, 0.34, 0.34, 0.09, seed=845)
    for rz in (1.28, 2.24, 3.16):
        b.cyl((-0.88, 0.82, rz), 0.54, 0.54, 0.08, 16, C_IRON_DARK, MAT_STEEL)

    # Elevated steel catwalk bridge, railings & caged access ladder linking vessels & tower
    b.box((-0.12, -0.34, 2.12), (1.92, 0.46, 0.07), C_STEEL_LIGHT, MAT_STEEL)
    b.railing_rect(-0.12, -0.34, 2.16, 1.88, 0.42, h=0.30, posts_per_side=4)
    b.caged_ladder(-0.12, 0.06, 0.28, 2.16, face_dir="+Y")
    b.bent_pipe_run([(-0.88, 0.82, 3.98), (-0.88, 0.82, 4.22), (-0.88, -0.34, 4.22), (-0.88, -0.34, 2.02)], radius=0.095, segs=8, rgb=C_STEEL_LIGHT, flanges=True)
    b.bent_pipe_run([(0.76, -0.34, 1.80), (0.76, -0.34, 2.52), (-0.36, -0.34, 2.52)], radius=0.08, segs=8, rgb=C_STEEL_MID, flanges=True, fluid_collar_idx=1)

    # Rear compact concrete pump/lab shack w/ warm windows & blast door
    b.box((1.06, 0.82, 0.90), (1.36, 1.18, 1.24), C_CONC, MAT_CONC, bevel=0.03)
    b.box((1.06, 0.82, 1.56), (1.44, 1.26, 0.09), C_CONC_LIGHT, MAT_CONC)
    b.roof_snow_cap(1.06, 0.82, 1.60, 1.28, 1.10, thickness=0.08, seed=848)
    b.recessed_window_row("+Y", (1.06, 1.42, 1.00), 1, 0.4, 0.46, 0.42, lit_seed=849, lit_ratio=1.0, include_snow=False)
    b.blast_door("+X", (1.74, 0.82, 0.28), w=0.58, h=0.86)
    b.hand_wheel((-0.14, -1.06, 0.78), radius=0.17, axis='Y', rgb=C_RED, alpha=MAT_STEEL, spokes=4)
    return b.finalize_and_export(ao_dist=1.8)


def build_additive_refinery():
    """Anti-gel additive blending plant: tall dark-teal cracking column, twin horizontal blend drums, scaffold & control booth."""
    b = StudioMeshBuilder("bld_additive_refinery")
    b.concrete_plinth(4.20, 3.25, h=0.28, snow_drifts=True, seed=861)
    # Tall dark-teal cracking column + secondary column on open X-braced steel scaffold!
    for tx, ty, h, rad, col in ((-0.74, 0.56, 3.65, 0.48, (0.20, 0.34, 0.38)), (0.64, 0.56, 2.55, 0.40, C_STEEL_MID)):
        b.cyl((tx, ty, 0.28 + h * 0.5), rad, rad * 0.94, h, 16, col, MAT_STEEL)
        b.sphere((tx, ty, 0.28 + h), rad * 0.94, 14, 7, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 1.0, 0.46))
        for rf in (0.30, 0.60, 0.86):
            c_ring = C_CYAN if rf == 0.60 else C_STEEL_LIGHT
            m_ring = MAT_FLUID if rf == 0.60 else MAT_STEEL
            b.cyl((tx, ty, 0.28 + h * rf), rad * 1.09, rad * 1.09, 0.085, 16, c_ring, m_ring)
    # Elevated pipe bridge & scaffold deck with railings & ladder
    b.box((-0.05, 0.56, 1.98), (2.78, 1.38, 0.08), C_STEEL_LIGHT, MAT_STEEL)
    b.railing_rect(-0.05, 0.56, 2.02, 2.72, 1.32, h=0.30, posts_per_side=4)
    for sx in (-1.38, -0.05, 1.28):
        for sy in (-0.08, 1.20):
            b.cyl_between((sx, sy, 0.28), (sx, sy, 1.98), 0.055, 0.055, 6, C_IRON_DARK, MAT_STEEL)
    b.caged_ladder(-1.38, 0.56, 0.28, 3.12, face_dir="-X")
    b.bent_pipe_run([(-0.74, 0.56, 4.02), (-0.74, 0.56, 4.24), (0.64, 0.56, 4.24), (0.64, 0.56, 2.98)], radius=0.095, segs=8, rgb=C_STEEL_LIGHT, flanges=True)

    # Twin horizontal cylindrical steel blending drums on concrete saddles w/ brass gauges & muted cyan sight collars!
    for dx in (0.34, 1.22):
        b.box((dx, -0.84, 0.48), (0.56, 0.24, 0.40), C_CONC_LIGHT, MAT_CONC)
        b.box((dx, -1.28, 0.48), (0.56, 0.24, 0.40), C_CONC_LIGHT, MAT_CONC)
        b.cyl((dx, -1.06, 0.90), 0.34, 0.34, 0.88, 14, C_STEEL_MID, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
        b.sphere((dx, -1.50, 0.90), 0.34, 12, 6, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 0.35, 1.0))
        b.sphere((dx, -0.62, 0.90), 0.34, 12, 6, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 0.35, 1.0))
        b.cyl((dx, -1.06, 0.90), 0.365, 0.365, 0.09, 14, C_CYAN, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))
        b.cyl((dx, -1.59, 0.94), 0.075, 0.075, 0.04, 10, C_BRASS, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))

    # Front-left compact concrete operator booth w/ warm amber windows & steps
    b.box((-1.26, -0.96, 0.78), (1.18, 1.04, 1.00), C_CONC, MAT_CONC, bevel=0.03)
    b.box((-1.26, -0.96, 1.32), (1.26, 1.12, 0.09), C_CONC_LIGHT, MAT_CONC)
    b.roof_snow_cap(-1.26, -0.96, 1.36, 1.12, 0.98, thickness=0.08, seed=869)
    b.blast_door("-Y", (-1.26, -1.49, 0.28), w=0.48, h=0.72, warm_spill=True)
    b.recessed_window_row("-Y", (-1.62, -1.49, 0.94), 1, 0.3, 0.28, 0.30, lit_seed=870, lit_ratio=1.0, include_snow=False)
    b.recessed_window_row("-Y", (-0.90, -1.49, 0.94), 1, 0.3, 0.28, 0.30, lit_seed=871, lit_ratio=1.0, include_snow=False)
    return b.finalize_and_export(ao_dist=1.8)


def build_tech_school():
    """2-story brutalist diesel engineering academy: drafting ribbon windows, twin sawtooth workshop wing & anemometer mast."""
    b = StudioMeshBuilder("bld_tech_school")
    b.concrete_plinth(4.15, 3.15, h=0.28, snow_drifts=True, seed=881)
    # Front 2-story concrete academy block
    b.box((0.0, -0.58, 1.24), (3.72, 1.56, 1.92), C_CONC, MAT_CONC, bevel=0.04)
    b.box((0.0, -0.58, 2.24), (3.84, 1.66, 0.14), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
    b.roof_snow_cap(0.0, -0.58, 2.30, 3.55, 1.38, thickness=0.09, seed=884)
    # Upper drafting-studio ribbon window band w/ subtle cyan/warm mix!
    b.recessed_window_row("-Y", (-0.72, -1.36, 1.72), 3, 0.56, 0.46, 0.42, lit_seed=885, lit_ratio=0.66, include_snow=False)
    b.box((0.92, -1.37, 1.72), (1.36, 0.05, 0.42), (0.20, 0.46, 0.50), MAT_GLASS)
    b.box((0.92, -1.38, 1.72), (0.04, 0.06, 0.46), C_IRON_DARK, MAT_STEEL)
    # Ground floor recessed double entrance w/ concrete canopy + steps + flanking windows
    b.box((-0.72, -1.56, 0.14), (1.06, 0.42, 0.18), C_CONC, MAT_CONC, bevel=0.02)
    b.blast_door("-Y", (-0.72, -1.36, 0.28), w=0.76, h=0.84, warm_spill=True)
    b.box((-0.72, -1.58, 1.18), (1.16, 0.46, 0.10), C_CONC_LIGHT, MAT_CONC)
    b.box((-0.72, -1.60, 1.24), (1.06, 0.36, 0.05), C_SNOW, MAT_SNOW)
    b.recessed_window_row("-Y", (0.92, -1.36, 0.88), 2, 0.72, 0.56, 0.48, lit_seed=887, lit_ratio=0.5, include_snow=False)

    # Rear lower twin-bay north-light sawtooth workshop wing
    b.box((0.0, 0.78, 0.96), (3.56, 1.24, 1.36), C_CONC_DARK, MAT_CONC, bevel=0.03)
    b.sawtooth_roof(0.0, 0.78, 1.64, 3.56, 1.22, bays=2, peak_h=0.58)
    b.recessed_window_row("+Y", (0.0, 1.40, 0.96), 2, 1.48, 0.68, 0.48, lit_seed=888, lit_ratio=0.5, include_snow=False)

    # Rooftop mechanical penthouse, anemometer spinning mast, radio whip & exterior exhaust pipe
    b.box((-1.08, -0.58, 2.52), (0.92, 0.84, 0.48), C_CONC_DARK, MAT_CONC, bevel=0.02)
    b.cyl((-1.18, -0.58, 3.06), 0.028, 0.022, 0.64, 6, C_IRON_DARK, MAT_STEEL)
    b.box((-1.18, -0.58, 3.32), (0.34, 0.04, 0.04), C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((-0.82, -0.48, 3.12), 0.018, 0.010, 0.78, 5, C_IRON_DARK, MAT_STEEL)
    b.bent_pipe_run([(1.74, -0.18, 0.28), (1.96, -0.18, 0.28), (1.96, -0.18, 2.28), (1.76, -0.18, 2.28)], radius=0.068, segs=8, rgb=C_STEEL_MID, flanges=True)
    b.crate(1.52, 1.38, 0.28, w=0.38, d=0.28, h=0.26)
    b.crate(1.16, 1.42, 0.28, w=0.28, d=0.24, h=0.22)
    return b.finalize_and_export(ao_dist=1.7)


def build_driving_center():
    """Heavy maintenance-instruction hangar: huge bay door, exterior rusted A-frame hoist gantry, classroom strip & spare tracks."""
    b = StudioMeshBuilder("bld_driving_center")
    b.concrete_plinth(4.25, 3.25, h=0.26, snow_drifts=True, seed=901)
    # Main hangar concrete shell pushed slightly back to accommodate front hoist apron
    b.box((0.0, 0.34, 1.28), (3.55, 2.22, 2.04), C_CONC, MAT_CONC, bevel=0.04)
    # Battered concrete frame piers flanking front oversized bay door
    for sx in (-1.0, 1.0):
        b.trapezoid_box((sx * 1.48, -0.82, 1.20), 0.56, 0.44, 0.40, 0.28, 1.88, C_CONC_DARK, MAT_CONC)
    b.box((0.0, 0.34, 2.34), (3.68, 2.36, 0.16), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
    b.roof_snow_cap(0.0, 0.34, 2.42, 3.38, 2.02, thickness=0.10, seed=904)
    # Recessed oversized ribbed steel bay door + warm amber overhead floodlight
    b.box((0.0, -0.78, 1.04), (1.92, 0.12, 1.56), C_STEEL_LIGHT, MAT_STEEL)
    for rz in (0.48, 0.72, 0.96, 1.20, 1.44, 1.68):
        b.box((0.0, -0.85, rz), (1.84, 0.04, 0.05), C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -0.94, 1.98), (0.34, 0.16, 0.08), C_AMBER, MAT_BEACON)

    # Exterior rusted-steel overhead A-frame engine hoist gantry straddling front apron!
    for sx in (-1.0, 1.0):
        b.cyl_between((sx * 1.32, -1.52, 0.26), (sx * 1.32, -1.26, 2.22), 0.068, 0.058, 6, C_RUST_DARK, MAT_STEEL)
        b.cyl_between((sx * 1.32, -1.00, 0.26), (sx * 1.32, -1.26, 2.22), 0.068, 0.058, 6, C_RUST_DARK, MAT_STEEL)
        b.cyl_between((sx * 1.32, -1.42, 1.08), (sx * 1.32, -1.10, 1.08), 0.04, 0.04, 5, C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -1.26, 2.24), (2.92, 0.22, 0.20), C_RUST, MAT_STEEL, bevel=0.02)
    b.cyl_between((0.35, -1.26, 2.16), (0.35, -1.26, 1.42), 0.022, 0.022, 5, C_IRON_DARK, MAT_STEEL)
    b.box((0.35, -1.26, 1.36), (0.18, 0.16, 0.18), C_STEEL_LIGHT, MAT_STEEL)

    # Upper side cantilevered glass observation classroom strip glowing warm amber!
    b.box((1.92, 0.34, 1.82), (0.44, 1.92, 0.62), C_STEEL_MID, MAT_STEEL, bevel=0.02)
    b.recessed_window_row("+X", (2.14, 0.34, 1.82), 3, 0.56, 0.44, 0.42, lit_seed=906, lit_ratio=0.66, include_snow=False)
    # Rooftop exhaust cowls, rear blast door, side fuel drum rack & spare track links leaning on wall!
    b.bent_pipe_run([(-0.88, 0.55, 2.40), (-0.88, 0.55, 2.74), (-0.52, 0.55, 2.82)], radius=0.12, segs=8, rgb=C_STEEL_MID, flanges=False)
    b.box((0.76, 0.42, 2.58), (0.64, 0.54, 0.32), C_STEEL, MAT_STEEL, bevel=0.02)
    b.blast_door("+Y", (-0.85, 1.46, 0.26), w=0.66, h=0.86)
    for dy in (-0.36, -0.06, 0.24):
        b.drum(1.94, dy, 0.26, r=0.12, h=0.38, rgb=C_RUST_DARK if dy < 0 else C_STEEL)
    # Leaning spare crawler track belt slab
    b.box((1.96, 0.96, 0.54), (0.16, 0.92, 0.44), C_IRON_DARK, MAT_STEEL, rot=(0.0, -0.45, 0.0))
    return b.finalize_and_export(ao_dist=1.7)


def build_phase_c_heroes():
    fns = [
        build_housing,
        build_greenhouse,
        build_steel_foundry,
        build_hospital,
        build_radar,
    ]
    total_t, total_kb = 0, 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"PHASE_C_CIVIC_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")


def build_wave_d1():
    fns = [
        build_canteen,
        build_snowplow_garage,
        build_chemical_plant,
        build_additive_refinery,
        build_tech_school,
        build_driving_center,
    ]
    total_t, total_kb = 0, 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"WAVE_D1_CIVIC_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")
