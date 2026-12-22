"""Wave 1: 8 Thermal & Core brutalist dieselpunk buildings modeled 1:1 from turnaround sheets.

Assets:
  bld_expedition_core, bld_boiler, bld_oil_well, bld_refinery,
  bld_pipe, bld_heated_pipe, bld_valve, bld_reserve_tank
"""

import math
from .geo_kit import (
    StudioMeshBuilder,
    MAT_CONC, MAT_SNOW, MAT_STEEL, MAT_GLASS, MAT_FLUID, MAT_WINDOW_LIT, MAT_BEACON,
    C_CONC, C_CONC_DARK, C_CONC_LIGHT,
    C_STEEL, C_STEEL_MID, C_STEEL_LIGHT, C_IRON_DARK,
    C_RUST, C_RUST_DARK, C_BRASS, C_AMBER, C_CYAN, C_RED, C_FURNACE, C_WARM_WIN, C_WARM_DIM,
    C_GLASS_DARK, C_SNOW, C_SNOW_SHADOW, C_WOOD,
)


def build_expedition_core():
    b = StudioMeshBuilder("bld_expedition_core")
    # Stepped octagonal armored foundation plinth + snowdrifts
    b.oct_prism((0.0, 0.0, 0.14), 2.55, 2.48, 0.28, C_CONC_DARK, MAT_CONC)
    b.oct_prism((0.0, 0.0, 0.32), 2.28, 2.22, 0.14, C_CONC, MAT_CONC)
    for a_deg in (30, 145, 210, 325):
        a = math.radians(a_deg)
        b.snow_mound(math.cos(a) * 2.15, math.sin(a) * 2.15, 0.0, 0.50, 0.36, 0.20, seed=a_deg)

    # Lower monolithic octagonal concrete citadel
    b.oct_prism((0.0, 0.0, 1.15), 2.02, 1.92, 1.62, C_CONC, MAT_CONC)
    b.oct_prism((0.0, 0.0, 2.00), 2.04, 1.96, 0.14, C_CONC_LIGHT, MAT_CONC)
    b.oct_prism((0.0, 0.0, 2.10), 1.88, 1.88, 0.06, C_SNOW, MAT_SNOW)

    # Heavy angled concrete corner buttresses
    for sx in (-1.0, 1.0):
        b.trapezoid_box((sx * 1.48, -1.05, 0.92), 0.44, 0.58, 0.30, 0.28, 1.15, C_CONC_DARK, MAT_CONC)
        b.trapezoid_box((sx * 1.48, 1.05, 0.92), 0.44, 0.58, 0.30, 0.28, 1.15, C_CONC_DARK, MAT_CONC)

    # Front reinforced armored blast door with overhang & warm doorway strip
    b.blast_door("-Y", (0.0, -1.92, 0.38), w=1.08, h=1.18, warm_spill=True)
    b.box((0.0, -2.10, 1.62), (1.02, 0.05, 0.06), C_WARM_WIN, MAT_WINDOW_LIT)

    # Side industrial recessed windows
    b.recessed_window_row("+X", (1.84, 0.0, 1.68), 2, 0.62, 0.44, 0.34, lit_seed=11, lit_ratio=1.0)
    b.recessed_window_row("-X", (-1.84, 0.0, 1.68), 2, 0.62, 0.44, 0.34, lit_seed=12, lit_ratio=0.5)

    # Deck perimeter iron railings on main roof
    b.railing_rect(0.0, 0.0, 2.08, 2.95, 2.75, h=0.34, posts_per_side=4)

    # Cantilevered upper glazed command/observation deck
    b.box((0.0, -0.10, 2.38), (1.76, 1.48, 0.52), C_CONC_DARK, MAT_CONC, bevel=0.03)
    b.trapezoid_box((0.0, -0.10, 2.86), 1.72, 1.42, 2.08, 1.72, 0.50, C_CONC, MAT_CONC)
    # Sloped wrap-around command glass slots
    b.recessed_window_row("-Y", (0.0, -0.92, 2.84), 3, 0.54, 0.42, 0.24, lit_seed=13, lit_ratio=0.66, include_snow=False)
    b.recessed_window_row("+X", (0.94, -0.10, 2.84), 2, 0.58, 0.42, 0.24, lit_seed=14, lit_ratio=0.50, include_snow=False)
    b.recessed_window_row("-X", (-0.94, -0.10, 2.84), 2, 0.58, 0.42, 0.24, lit_seed=15, lit_ratio=0.0, include_snow=False)
    # Upper roof cap, railings, hatch & radio whip antenna
    b.box((0.0, -0.10, 3.16), (2.14, 1.78, 0.14), C_CONC_LIGHT, MAT_CONC, bevel=0.03)
    b.roof_snow_cap(0.0, -0.10, 3.22, 1.92, 1.56, thickness=0.10, seed=19)
    b.railing_rect(0.0, -0.10, 3.24, 1.98, 1.62, h=0.28, posts_per_side=3)
    b.box((0.55, 0.25, 3.32), (0.42, 0.36, 0.22), C_STEEL_MID, MAT_STEEL, bevel=0.02)
    b.cyl((0.78, -0.45, 3.85), 0.025, 0.012, 1.35, 6, C_IRON_DARK, MAT_STEEL)
    b.sphere((0.78, -0.45, 4.54), 0.045, 8, 6, C_AMBER, MAT_BEACON)

    # Rear boiler annex & twin riveted tapered smokestacks + ladder
    b.box((0.0, 1.55, 0.90), (1.76, 0.90, 1.24), C_STEEL, MAT_STEEL, bevel=0.03)
    b.industrial_chimney(-0.56, 1.62, 1.48, 2.95, 0.30, 0.21, rings=4, ladder_dir=(0.0, 1.0, 0.0))
    b.industrial_chimney(0.56, 1.62, 1.48, 2.95, 0.30, 0.21, rings=4)

    # Thick curved external diesel manifold pipes wrapping both flanks + brass pressure gauge
    for sx in (-1.0, 1.0):
        b.bent_pipe_run([
            (sx * 1.98, -0.60, 0.34),
            (sx * 1.98, -0.60, 1.12),
            (sx * 1.98, 0.95, 1.12),
            (sx * 1.42, 1.48, 1.12),
        ], radius=0.14, segs=10, rgb=C_STEEL_MID, flanges=True, fluid_collar_idx=1)
        b.bent_pipe_run([
            (sx * 2.02, 0.0, 0.34),
            (sx * 2.02, 0.0, 0.72),
            (sx * 2.02, 1.15, 0.72),
            (sx * 1.35, 1.52, 0.72),
        ], radius=0.11, segs=10, rgb=C_STEEL, flanges=True)
    # Analog gauge dial on +X upper manifold
    b.cyl((2.16, 0.10, 1.20), 0.16, 0.16, 0.07, 12, C_BRASS, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((2.20, 0.10, 1.20), 0.12, 0.12, 0.03, 12, C_AMBER, MAT_FLUID, rot=(0.0, math.pi * 0.5, 0.0))

    return b.finalize_and_export(ao_dist=1.8)


def build_boiler():
    b = StudioMeshBuilder("bld_boiler")
    # Heavy stepped concrete foundation plinth + front entry steps + snowdrifts
    b.concrete_plinth(4.10, 3.60, h=0.28, snow_drifts=True, seed=21)
    # Front stepped concrete entrance stair
    b.box((0.0, -1.96, 0.07), (1.36, 0.36, 0.14), C_CONC, MAT_CONC, bevel=0.02)
    b.box((0.0, -1.84, 0.18), (1.28, 0.28, 0.16), C_CONC_LIGHT, MAT_CONC, bevel=0.02)

    # Iconic massive horizontal riveted gunmetal cylindrical boiler drum!
    b.cyl((0.0, 0.08, 1.24), 1.14, 1.14, 2.75, 22, C_STEEL_MID, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    # Domed bolted front & rear end caps
    b.sphere((0.0, -1.29, 1.24), 1.12, 20, 10, C_STEEL, MAT_STEEL, scale=(1.0, 0.26, 1.0))
    b.sphere((0.0, 1.45, 1.24), 1.12, 20, 10, C_STEEL, MAT_STEEL, scale=(1.0, 0.26, 1.0))
    # Circumferential riveted stiffener flange rings along drum
    for yy in (-1.15, -0.58, 0.0, 0.58, 1.15):
        b.cyl((0.0, yy, 1.24), 1.19, 1.19, 0.09, 22, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    # Subtle snow ridge resting on top of boiler drum
    b.roof_snow_cap(0.0, 0.08, 2.34, 1.12, 2.20, thickness=0.10, seed=24)
    # Top inspection hatch domes
    for yy in (-0.65, 0.72):
        b.cyl((0.0, yy, 2.40), 0.28, 0.24, 0.22, 12, C_IRON_DARK, MAT_STEEL)
        b.cyl((0.0, yy, 2.52), 0.31, 0.31, 0.05, 12, C_STEEL_LIGHT, MAT_STEEL)

    # Iconic front recessed glowing orange firebox grate with vertical iron bars!
    b.box((0.0, -1.52, 0.76), (1.16, 0.34, 0.92), C_IRON_DARK, MAT_STEEL, bevel=0.05)
    b.box((0.0, -1.66, 0.74), (0.86, 0.08, 0.68), C_FURNACE, MAT_BEACON)
    for bx in (-0.32, -0.19, -0.06, 0.06, 0.19, 0.32):
        b.box((bx, -1.70, 0.74), (0.045, 0.06, 0.72), C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -1.70, 0.76), (0.88, 0.05, 0.05), C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -1.58, 1.24), (1.22, 0.36, 0.08), C_SNOW, MAT_SNOW, bevel=0.02)

    # Twin side concrete maintenance bunker annexes with recessed multi-pane industrial windows & snow caps
    for sx in (-1.0, 1.0):
        b.box((sx * 1.50, 0.50, 0.80), (1.02, 1.52, 1.12), C_CONC, MAT_CONC, bevel=0.03)
        b.box((sx * 1.50, 0.50, 1.40), (1.10, 1.60, 0.10), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
        b.roof_snow_cap(sx * 1.50, 0.50, 1.44, 0.96, 1.44, thickness=0.09, seed=25 + int(sx))
        b.recessed_window_row("-Y", (sx * 1.50, -0.26, 0.88), 1, 0.6, 0.56, 0.52, lit_seed=26 + int(sx), lit_ratio=0.0)
        b.recessed_window_row("+X" if sx > 0 else "-X", (sx * 2.01, 0.52, 0.88), 2, 0.62, 0.48, 0.50, lit_seed=29 + int(sx), lit_ratio=0.5)

    # Twin rear masonry piers supporting towering tapered riveted smokestacks + ladders
    for sx in (-1.0, 1.0):
        b.box((sx * 0.68, 1.55, 0.98), (0.64, 0.64, 1.42), C_CONC_LIGHT, MAT_CONC, bevel=0.03)
        b.industrial_chimney(sx * 0.68, 1.55, 1.62, 2.75, 0.28, 0.20, rings=4, ladder_dir=(0.0, 1.0, 0.0))

    # Heavy curved external steel manifold pipes wrapping both flanks + crimson spoked hand-wheel valve!
    for sx in (-1.0, 1.0):
        b.bent_pipe_run([
            (sx * 0.52, -1.52, 0.54),
            (sx * 1.48, -1.48, 0.54),
            (sx * 1.56, -0.42, 0.54),
            (sx * 1.24, -0.42, 0.95),
            (sx * 0.98, -0.42, 1.24),
        ], radius=0.13, segs=10, rgb=C_STEEL_MID, flanges=True, fluid_collar_idx=1)
        b.bent_pipe_run([
            (sx * 0.96, 0.35, 1.85),
            (sx * 1.54, 0.35, 1.85),
            (sx * 1.54, 0.35, 1.40),
        ], radius=0.12, segs=10, rgb=C_STEEL, flanges=True)
    # Prominent crimson spoked hand-wheel valve on +X front manifold
    b.hand_wheel((1.72, -0.82, 0.66), radius=0.22, axis='X', rgb=C_RED, alpha=MAT_STEEL, spokes=5)
    b.hand_wheel((-1.72, -0.82, 0.66), radius=0.22, axis='X', rgb=C_RED, alpha=MAT_STEEL, spokes=5)

    return b.finalize_and_export(ao_dist=1.8)


def build_oil_well():
    b = StudioMeshBuilder("bld_oil_well")
    # Heavy concrete plinth + stairs + snowdrifts
    b.concrete_plinth(3.60, 2.50, h=0.30, snow_drifts=True, seed=31)
    b.box((0.0, -1.36, 0.14), (1.05, 0.30, 0.22), C_CONC, MAT_CONC, bevel=0.02)

    # Tall open dark-iron 4-leg X-truss lattice derrick centered at X=-0.10
    b.truss_tower(0.30, 3.85, 0.68, 0.30, bays=5, rgb=C_STEEL, cx=-0.10, cy=0.0)
    # Crown service platform, railings, caged ladder & amber beacon
    b.box((-0.10, 0.0, 3.88), (0.96, 0.88, 0.09), C_STEEL_LIGHT, MAT_STEEL, bevel=0.02)
    b.railing_rect(-0.10, 0.0, 3.92, 0.92, 0.84, h=0.32, posts_per_side=2)
    b.caged_ladder(-0.10, 0.34, 0.32, 3.86, face_dir="+Y")
    b.cyl((0.26, -0.26, 4.18), 0.035, 0.030, 0.42, 6, C_IRON_DARK, MAT_STEEL)
    b.sphere((0.26, -0.26, 4.42), 0.075, 10, 8, C_AMBER, MAT_BEACON)

    # Iconic 1940s walking-beam pumpjack pivoted atop derrick saddle!
    b.cyl((-0.10, 0.0, 2.65), 0.14, 0.14, 0.84, 10, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((-0.25, 0.0, 2.86), (2.40, 0.24, 0.24), C_STEEL_MID, MAT_STEEL, rot=(0.0, -0.22, 0.0), bevel=0.02)
    # Curved horsehead nose at -X side
    b.trapezoid_box((-1.36, 0.0, 2.66), 0.26, 0.30, 0.42, 0.30, 1.05, C_STEEL, MAT_STEEL, rot=(0.0, 0.22, 0.0))
    # Vertical polish rod down to wellhead
    b.cyl_between((-1.42, 0.0, 2.15), (-1.42, 0.0, 0.42), 0.024, 0.024, 6, C_STEEL_LIGHT, MAT_STEEL)
    # Pitman crank arm & massive riveted counterweight wheel at +X
    b.cyl_between((0.88, 0.24, 2.52), (0.68, 0.24, 1.05), 0.045, 0.045, 6, C_STEEL_LIGHT, MAT_STEEL)
    b.cyl_between((0.88, -0.24, 2.52), (0.68, -0.24, 1.05), 0.045, 0.045, 6, C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((0.68, 0.0, 0.90), 0.42, 0.42, 0.52, 14, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.hand_wheel((0.68, -0.28, 0.90), radius=0.38, axis='Y', rgb=C_STEEL_LIGHT, alpha=MAT_STEEL, spokes=5)

    # Flanged wellhead export pipe & shutoff valve at -X
    b.cyl((-1.42, 0.0, 0.62), 0.14, 0.14, 0.66, 10, C_STEEL_MID, MAT_STEEL)
    b.bent_pipe_run([
        (-1.42, 0.0, 0.72),
        (-1.42, -0.78, 0.72),
        (-1.42, -0.78, 0.30),
    ], radius=0.10, segs=8, rgb=C_STEEL, flanges=True, fluid_collar_idx=0)
    b.hand_wheel((-1.20, 0.0, 0.76), radius=0.18, axis='X', rgb=C_RED, alpha=MAT_STEEL, spokes=4)

    # Adjacent riveted-steel diesel drive engine shed + warm window + exhaust + crates/drums
    b.box((1.36, 0.10, 0.72), (0.86, 1.24, 0.88), C_STEEL, MAT_STEEL, bevel=0.03)
    b.box((1.36, 0.10, 1.18), (0.94, 1.32, 0.08), C_STEEL_LIGHT, MAT_STEEL, bevel=0.02)
    b.roof_snow_cap(1.36, 0.10, 1.21, 0.84, 1.20, thickness=0.07, seed=36)
    b.recessed_window_row("-Y", (1.36, -0.52, 0.78), 1, 0.4, 0.42, 0.30, lit_seed=37, lit_ratio=1.0, include_snow=False)
    b.cyl((1.56, 0.46, 1.48), 0.065, 0.055, 0.64, 8, C_IRON_DARK, MAT_STEEL)
    b.drum(1.06, -0.82, 0.30, r=0.12, h=0.36)
    b.crate(1.52, -0.82, 0.30, w=0.32, d=0.26, h=0.24)

    return b.finalize_and_export(ao_dist=1.8)


def build_refinery():
    b = StudioMeshBuilder("bld_refinery")
    # Heavy concrete slab pad banked with snowdrifts
    b.concrete_plinth(3.90, 3.55, h=0.28, snow_drifts=True, seed=41)

    # Open multi-level riveted-steel X-braced scaffolding frame & grated catwalks!
    xs = (-1.45, -0.45, 0.55, 1.35)
    ys = (-0.25, 0.95)
    for x in xs:
        for y in ys:
            b.cyl_between((x, y, 0.28), (x, y, 2.38), 0.055, 0.055, 6, C_IRON_DARK, MAT_STEEL)
    for z in (1.32, 2.32):
        b.box((-0.05, 0.35, z), (2.92, 1.30, 0.08), C_STEEL_LIGHT, MAT_STEEL, bevel=0.015)
        b.railing_rect(-0.05, 0.35, z + 0.04, 2.86, 1.24, h=0.28, posts_per_side=4)
    # Cross bracing struts
    for x0, x1 in ((-1.45, -0.45), (-0.45, 0.55), (0.55, 1.35)):
        b.cyl_between((x0, -0.25, 0.32), (x1, -0.25, 1.30), 0.025, 0.025, 5, C_STEEL_MID, MAT_STEEL)
        b.cyl_between((x1, -0.25, 0.32), (x0, -0.25, 1.30), 0.025, 0.025, 5, C_STEEL_MID, MAT_STEEL)
        b.cyl_between((x0, 0.95, 1.36), (x1, 0.95, 2.30), 0.025, 0.025, 5, C_STEEL_MID, MAT_STEEL)
    # Caged vertical iron ladder on +X frame
    b.caged_ladder(1.42, 0.35, 0.28, 2.40, face_dir="+X")

    # Three tiered cylindrical cracking/distillation towers with domed bolted caps & flange rings
    cols = [
        (-0.98, 0.35, 2.55, 0.42),
        (0.00, 0.35, 3.65, 0.48),
        (0.95, 0.35, 3.20, 0.44),
    ]
    for cx, cy, h, rad in cols:
        b.cyl((cx, cy, 0.28 + h * 0.5), rad, rad, h, 16, C_STEEL_MID, MAT_STEEL)
        b.sphere((cx, cy, 0.28 + h), rad, 14, 7, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 1.0, 0.45))
        b.snow_mound(cx, cy, 0.28 + h + rad * 0.34, rad * 0.72, rad * 0.68, 0.12, seed=int((cx + 5) * 17))
        for rf in (0.28, 0.56, 0.84):
            b.cyl((cx, cy, 0.28 + h * rf), rad * 1.12, rad * 1.12, 0.08, 16, C_STEEL_LIGHT, MAT_STEEL)

    # Curved overhead crossover pipes linking columns
    b.bent_pipe_run([
        (-0.98, 0.35, 2.98), (-0.98, 0.35, 3.30), (0.00, 0.35, 3.30),
    ], radius=0.11, segs=8, rgb=C_STEEL_LIGHT, flanges=True)
    b.bent_pipe_run([
        (0.00, 0.35, 4.10), (0.00, 0.35, 4.38), (0.95, 0.35, 4.38), (0.95, 0.35, 3.64),
    ], radius=0.12, segs=8, rgb=C_STEEL_LIGHT, flanges=True, fluid_collar_idx=1)

    # Twin horizontal pressurized steel separator tanks cradled on heavy concrete saddles at front
    for tx in (-1.02, -0.10):
        b.box((tx, -0.95, 0.46), (0.58, 0.24, 0.38), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
        b.box((tx, -1.42, 0.46), (0.58, 0.24, 0.38), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
        b.cyl((tx, -1.16, 0.88), 0.34, 0.34, 0.86, 14, C_STEEL, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
        b.sphere((tx, -1.59, 0.88), 0.34, 12, 6, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 0.35, 1.0))
        b.sphere((tx, -0.73, 0.88), 0.34, 12, 6, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 0.35, 1.0))
        b.cyl((tx, -1.69, 0.90), 0.09, 0.09, 0.06, 10, C_AMBER, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))
        b.bent_pipe_run([(tx, -0.74, 1.15), (tx, 0.05, 1.55)], radius=0.08, segs=8, rgb=C_STEEL_MID, flanges=True)

    # Small concrete pump control hut tucked at front-right corner w/ twin warm windows
    b.box((1.12, -1.06, 0.72), (1.02, 0.96, 0.88), C_CONC, MAT_CONC, bevel=0.03)
    b.box((1.12, -1.06, 1.19), (1.10, 1.04, 0.09), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
    b.roof_snow_cap(1.12, -1.06, 1.22, 0.96, 0.90, thickness=0.07, seed=48)
    b.recessed_window_row("-Y", (1.12, -1.54, 0.78), 2, 0.42, 0.32, 0.34, lit_seed=49, lit_ratio=1.0, include_snow=False)

    return b.finalize_and_export(ao_dist=1.9)


def build_pipe():
    b = StudioMeshBuilder("bld_pipe")
    # Heavy chamfered concrete footing pier half-buried in subtle shadowed snowdrifts
    b.box((0.0, 0.0, 0.16), (0.98, 0.66, 0.32), C_CONC_DARK, MAT_CONC, bevel=0.04)
    b.box((0.0, 0.0, 0.33), (1.02, 0.70, 0.05), C_CONC, MAT_CONC, bevel=0.015)
    b.snow_mound(-0.36, -0.28, 0.0, 0.24, 0.18, 0.10, seed=51)
    b.snow_mound(0.38, 0.26, 0.0, 0.22, 0.18, 0.09, seed=52)

    # Dark riveted steel A-frame X-braced trestle saddle cradle
    for sx in (-0.28, 0.28):
        b.cyl_between((sx, -0.22, 0.34), (sx, -0.14, 0.76), 0.044, 0.040, 6, C_IRON_DARK, MAT_STEEL)
        b.cyl_between((sx, 0.22, 0.34), (sx, 0.14, 0.76), 0.044, 0.040, 6, C_IRON_DARK, MAT_STEEL)
    b.cyl_between((-0.28, -0.20, 0.36), (0.28, -0.20, 0.72), 0.025, 0.025, 5, C_STEEL_MID, MAT_STEEL)
    b.cyl_between((0.28, -0.20, 0.36), (-0.28, -0.20, 0.72), 0.025, 0.025, 5, C_STEEL_MID, MAT_STEEL)
    b.cyl_between((-0.28, 0.20, 0.36), (0.28, 0.20, 0.72), 0.025, 0.025, 5, C_STEEL_MID, MAT_STEEL)
    b.cyl_between((0.28, 0.20, 0.36), (-0.28, 0.20, 0.72), 0.025, 0.025, 5, C_STEEL_MID, MAT_STEEL)

    # Thick insulated gunmetal pipe spanning full tile (-0.52..0.52) with rust jacket bands & bolted flanges
    b.cyl((0.0, 0.0, 0.86), 0.205, 0.205, 1.06, 16, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    for xx in (-0.51, -0.28, 0.28, 0.51):
        b.cyl((xx, 0.0, 0.86), 0.258, 0.258, 0.056, 16, C_IRON_DARK if abs(xx) > 0.4 else C_RUST_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Subtle patchy frost edge + machined brass pressure gauge dial
    b.box((-0.08, 0.0, 1.07), (0.42, 0.09, 0.022), C_SNOW_SHADOW, MAT_SNOW, bevel=0.008)
    b.cyl((0.06, -0.24, 0.90), 0.075, 0.075, 0.04, 12, C_BRASS, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.cyl((0.06, -0.265, 0.90), 0.055, 0.055, 0.02, 10, C_AMBER, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))

    return b.finalize_and_export(ao_dist=1.0)


def build_heated_pipe():
    b = StudioMeshBuilder("bld_heated_pipe")
    # Heavy reinforced stepped concrete double-saddle pier w/ coping cap
    b.box((0.0, 0.0, 0.12), (0.72, 0.66, 0.24), C_CONC_DARK, MAT_CONC, bevel=0.03)
    b.box((0.0, 0.0, 0.44), (0.48, 0.54, 0.48), C_CONC, MAT_CONC, bevel=0.03)
    b.box((0.0, 0.0, 0.69), (0.56, 0.58, 0.05), C_STEEL, MAT_STEEL, bevel=0.01)

    # Heavy main insulated diesel pipe
    b.cyl((0.0, 0.0, 0.84), 0.205, 0.205, 1.06, 16, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    for xx in (-0.51, -0.20, 0.20, 0.51):
        b.cyl((xx, 0.0, 0.84), 0.258, 0.258, 0.062, 16, C_BRASS if abs(xx) < 0.3 else C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))

    # Parallel slimmer lower steam-trace return pipe linked with riveted clamp collars
    b.cyl((0.0, -0.22, 0.62), 0.078, 0.078, 1.04, 12, C_RUST_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    for xx in (-0.34, 0.34):
        b.box((xx, -0.14, 0.72), (0.075, 0.24, 0.26), C_IRON_DARK, MAT_STEEL, bevel=0.012)

    # Restrained glowing warm amber thermal sight-glass pressure collar in center clamp housing!
    b.cyl((0.0, 0.0, 0.84), 0.228, 0.228, 0.14, 14, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.cyl((0.0, -0.21, 0.86), 0.095, 0.095, 0.05, 12, C_BRASS, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.cyl((0.0, -0.24, 0.86), 0.072, 0.072, 0.02, 12, C_AMBER, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))

    return b.finalize_and_export(ao_dist=1.0)


def build_valve():
    b = StudioMeshBuilder("bld_valve")
    b.concrete_plinth(1.65, 1.48, h=0.26, snow_drifts=True, seed=61)

    # Heavy chamfered concrete & riveted steel manifold housing
    b.box((0.0, 0.12, 0.84), (1.02, 0.90, 1.00), C_CONC, MAT_CONC, bevel=0.05)
    b.box((0.0, 0.12, 0.84), (0.74, 0.98, 0.88), C_STEEL, MAT_STEEL, bevel=0.03)
    b.roof_snow_cap(0.0, 0.12, 1.32, 0.96, 0.84, thickness=0.08, seed=62)

    # Prominent oversized muted crimson-rust spoked hand-wheel valve on front upper bevel hub!
    b.cyl((0.0, -0.44, 1.16), 0.24, 0.18, 0.26, 12, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring_collar((0.0, -0.39, 1.16), 0.28, 0.038, 0.06, 14, C_CYAN, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))
    b.hand_wheel((0.0, -0.60, 1.16), radius=0.40, axis='Y', rgb=C_RED, alpha=MAT_STEEL, spokes=5)

    # Twin curved heavy steel bypass loop pipes entering left & right w/ bolted flange collars
    for sx in (-1.0, 1.0):
        b.bent_pipe_run([
            (sx * 0.48, 0.12, 0.90),
            (sx * 0.88, 0.12, 0.90),
            (sx * 0.88, 0.12, 0.26),
        ], radius=0.14, segs=10, rgb=C_STEEL_MID, flanges=True)

    # Dual analog dial pressure gauges flanking the front housing
    for sx in (-1.0, 1.0):
        b.cyl((sx * 0.42, -0.38, 0.94), 0.08, 0.08, 0.04, 10, C_BRASS, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
        b.cyl((sx * 0.42, -0.405, 0.94), 0.06, 0.06, 0.02, 10, C_AMBER, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))

    # Recessed warm maintenance lantern niche + iron grated service platform w/ safety railing
    b.box((0.28, -0.37, 0.58), (0.20, 0.08, 0.24), C_IRON_DARK, MAT_STEEL)
    b.box((0.28, -0.39, 0.58), (0.12, 0.04, 0.16), C_WARM_WIN, MAT_WINDOW_LIT)
    b.box((0.0, -0.58, 0.34), (1.08, 0.46, 0.06), C_STEEL_LIGHT, MAT_STEEL, bevel=0.01)
    for sx in (-0.48, 0.48):
        b.cyl_between((sx, -0.78, 0.06), (sx, -0.78, 0.34), 0.032, 0.032, 6, C_IRON_DARK, MAT_STEEL)
    b.railing_rect(0.0, -0.58, 0.37, 1.04, 0.42, h=0.30, posts_per_side=2)

    return b.finalize_and_export(ao_dist=1.4)


def build_reserve_tank():
    b = StudioMeshBuilder("bld_reserve_tank")
    # Chamfered concrete blast-bund containment wall surrounding foundation pad + outer snowdrifts
    b.box((0.0, 0.0, 0.10), (3.85, 2.35, 0.20), C_CONC_DARK, MAT_CONC, bevel=0.04)
    # 4 perimeter bund walls
    b.box((0.0, -1.08, 0.34), (3.60, 0.20, 0.48), C_CONC, MAT_CONC, bevel=0.03)
    b.box((0.0, 1.08, 0.34), (3.60, 0.20, 0.48), C_CONC, MAT_CONC, bevel=0.03)
    b.box((-1.80, 0.0, 0.34), (0.20, 2.02, 0.48), C_CONC, MAT_CONC, bevel=0.03)
    b.box((1.80, 0.0, 0.34), (0.20, 2.02, 0.48), C_CONC, MAT_CONC, bevel=0.03)
    for sx in (-1.0, 1.0):
        b.snow_mound(sx * 1.65, -1.24, 0.0, 0.46, 0.26, 0.16, seed=71 + int(sx))
        b.snow_mound(sx * 1.65, 1.24, 0.0, 0.48, 0.28, 0.17, seed=75 + int(sx))

    # Three heavy brutalist concrete saddle cradles
    for xx in (-1.02, 0.0, 1.02):
        b.box((xx, 0.0, 0.56), (0.30, 1.18, 0.72), C_CONC_LIGHT, MAT_CONC, bevel=0.03)

    # Massive horizontal riveted cylindrical gunmetal steel diesel drum
    b.cyl((0.0, 0.0, 1.18), 0.74, 0.74, 2.66, 20, C_STEEL_MID, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    b.sphere((-1.33, 0.0, 1.18), 0.74, 18, 9, C_STEEL, MAT_STEEL, scale=(0.34, 1.0, 1.0))
    b.sphere((1.33, 0.0, 1.18), 0.74, 18, 9, C_STEEL, MAT_STEEL, scale=(0.34, 1.0, 1.0))
    for xx in (-1.18, -0.59, 0.0, 0.59, 1.18):
        b.cyl((xx, 0.0, 1.18), 0.785, 0.785, 0.075, 20, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, math.pi * 0.5, 0.0))
    # Subtle snow ridge along upper drum crest
    b.roof_snow_cap(0.0, 0.0, 1.88, 2.15, 0.56, thickness=0.08, seed=79)

    # Upper catwalk grating, safety railing, hatch dome, relief vent & side caged ladder
    b.box((0.0, 0.0, 2.02), (2.40, 0.54, 0.06), C_STEEL_LIGHT, MAT_STEEL)
    b.railing_rect(0.0, 0.0, 2.05, 2.34, 0.50, h=0.34, posts_per_side=4)
    b.cyl((-0.82, 0.0, 2.12), 0.24, 0.22, 0.16, 12, C_IRON_DARK, MAT_STEEL)
    b.cyl((0.74, 0.0, 2.30), 0.09, 0.08, 0.54, 10, C_STEEL, MAT_STEEL)
    b.cyl((0.74, 0.0, 2.58), 0.13, 0.13, 0.05, 10, C_STEEL_LIGHT, MAT_STEEL)
    b.caged_ladder(-0.34, -0.78, 0.20, 2.06, face_dir="-Y")

    # Recessed amber sight-level gauge strip on front flank + flanged outlet pipe w/ shutoff valve
    b.box((0.52, -0.76, 1.18), (0.14, 0.06, 0.62), C_IRON_DARK, MAT_STEEL)
    b.box((0.52, -0.79, 1.18), (0.07, 0.04, 0.50), C_AMBER, MAT_FLUID)
    b.bent_pipe_run([
        (0.0, -0.45, 0.52),
        (0.68, -0.78, 0.52),
        (1.08, -0.78, 0.52),
        (1.08, -0.78, 0.20),
    ], radius=0.10, segs=8, rgb=C_STEEL_MID, flanges=True, fluid_collar_idx=1)
    b.hand_wheel((0.68, -0.78, 0.69), radius=0.16, axis='Z', rgb=C_STEEL_LIGHT, alpha=MAT_STEEL, spokes=4)

    return b.finalize_and_export(ao_dist=1.6)


def build_all():
    fns = [
        build_expedition_core,
        build_boiler,
        build_oil_well,
        build_refinery,
        build_pipe,
        build_heated_pipe,
        build_valve,
        build_reserve_tank,
    ]
    total_t = 0
    total_kb = 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"WAVE1_THERMAL_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")
