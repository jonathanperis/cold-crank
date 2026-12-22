"""Phase C/D Military, Ruin & Rail brutalist dieselpunk buildings modeled 1:1 from turnaround sheets.

Phase C Heroes (4):
  bld_bunker, bld_ruined, bld_train_station, bld_rail_track
"""

import math
import random
from .geo_kit import (
    StudioMeshBuilder,
    MAT_CONC, MAT_SNOW, MAT_STEEL, MAT_GLASS, MAT_FLUID, MAT_WINDOW_LIT, MAT_BEACON,
    C_CONC, C_CONC_DARK, C_CONC_LIGHT,
    C_STEEL, C_STEEL_MID, C_STEEL_LIGHT, C_IRON_DARK,
    C_RUST, C_RUST_DARK, C_AMBER, C_RED, C_WARM_WIN, C_WARM_DIM, C_FURNACE,
    C_GLASS_DARK, C_SNOW, C_SNOW_SHADOW, C_WOOD, C_SANDBAG, C_OLIVE, C_RUBBLE,
)


def build_bunker():
    """Battered concrete pillbox: recessed horizontal firing slit, corner buttresses, blast door, sandbags & barbed wire."""
    b = StudioMeshBuilder("bld_bunker")
    b.concrete_plinth(3.55, 3.00, h=0.22, snow_drifts=True, seed=601)

    # Battered monolithic concrete lower casemate
    b.trapezoid_box((0.0, 0.0, 0.86), 3.10, 2.38, 2.66, 2.02, 1.32, C_CONC, MAT_CONC)
    # Heavy angled corner concrete buttresses
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.trapezoid_box((sx * 1.32, sy * 0.96, 0.80), 0.56, 0.58, 0.34, 0.34, 1.24, C_CONC_DARK, MAT_CONC)

    # Recessed overhanging armored upper firing cupola band with glowing amber slit!
    b.box((0.0, 0.0, 1.62), (2.42, 1.84, 0.24), C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -0.92, 1.62), (2.10, 0.08, 0.12), C_AMBER, MAT_WINDOW_LIT)
    b.box((0.0, 0.92, 1.62), (1.80, 0.08, 0.10), C_WARM_WIN, MAT_WINDOW_LIT)
    # Thick vertical steel blast pillars dividing firing slit
    for px in (-0.82, -0.28, 0.28, 0.82):
        b.box((px, -0.94, 1.62), (0.09, 0.12, 0.26), C_CONC_DARK, MAT_CONC)
        b.box((px, 0.94, 1.62), (0.09, 0.12, 0.26), C_CONC_DARK, MAT_CONC)

    # Thick overhanging chamfered armored pillbox roof slab + snow + hatch + twin whip antennas!
    b.trapezoid_box((0.0, 0.0, 1.92), 2.74, 2.12, 2.52, 1.92, 0.42, C_CONC_LIGHT, MAT_CONC)
    b.roof_snow_cap(0.0, 0.0, 2.12, 2.28, 1.70, thickness=0.11, seed=605)
    b.box((0.68, 0.34, 2.22), (0.48, 0.42, 0.20), C_STEEL, MAT_STEEL, bevel=0.02)
    b.cyl((-0.78, 0.42, 2.66), 0.022, 0.012, 1.16, 6, C_IRON_DARK, MAT_STEEL)
    b.cyl((-0.62, 0.56, 2.52), 0.018, 0.010, 0.88, 6, C_IRON_DARK, MAT_STEEL)

    # Three lower front loophole gun slits
    for lx in (-0.66, 0.0, 0.66):
        b.box((lx, -1.16, 0.92), (0.28, 0.14, 0.14), C_IRON_DARK, MAT_STEEL)

    # Rear reinforced steel blast door flanked by stacked sandbag bastions!
    b.blast_door("+Y", (0.0, 1.12, 0.22), w=0.84, h=0.90, warm_spill=False)
    b.sandbag_wall((-1.15, 1.32), (-0.48, 1.32), 0.22, rows=3, bag_len=0.28, bag_r=0.085)
    b.sandbag_wall((0.48, 1.32), (1.15, 1.32), 0.22, rows=3, bag_len=0.28, bag_r=0.085)

    # Front barbed-wire perimeter fence & corner olive ammo crate stacks
    b.barbed_wire_fence((-1.12, -1.48), (1.12, -1.48), 0.22, posts=4)
    for sx in (-1.0, 1.0):
        b.crate(sx * 1.48, -1.24, 0.22, w=0.38, d=0.28, h=0.24, rgb=C_OLIVE)
        b.crate(sx * 1.48, -1.22, 0.46, w=0.30, d=0.24, h=0.22, rgb=C_OLIVE, rot_z=0.14)
        b.crate(sx * 1.56, 1.08, 0.22, w=0.36, d=0.26, h=0.24, rgb=C_WOOD)

    return b.finalize_and_export(ao_dist=1.7)


def build_ruined():
    """Collapsed brutalist concrete bunker ruin: jagged broken walls, diagonal fallen girder, bent rebar & rubble."""
    b = StudioMeshBuilder("bld_ruined")
    rng = random.Random(621)
    # Low irregular concrete/rubble scatter base pad dusted with snow
    b.box((0.0, 0.0, 0.08), (3.10, 2.75, 0.16), C_RUBBLE, MAT_CONC, bevel=0.04)
    b.snow_mound(-1.12, -1.05, 0.0, 0.58, 0.42, 0.16, seed=622)
    b.snow_mound(1.08, -0.96, 0.0, 0.52, 0.36, 0.14, seed=623)
    b.snow_mound(-0.98, 1.12, 0.0, 0.62, 0.40, 0.18, seed=624)
    b.snow_mound(1.15, 0.92, 0.0, 0.48, 0.42, 0.15, seed=625)

    # Standing jagged left & back broken concrete corner walls
    b.box((-1.05, 0.18, 0.86), (0.34, 1.72, 1.56), C_CONC, MAT_CONC, bevel=0.03)
    b.box((-1.02, 0.72, 1.62), (0.32, 0.66, 0.36), C_CONC_DARK, MAT_CONC, rot=(0.06, -0.05, 0.04))
    b.box((-0.18, 0.96, 0.82), (1.76, 0.32, 1.48), C_CONC, MAT_CONC, bevel=0.03)
    # Exterior vertical pilasters, blasted breach frame & soot band so BACK view reads ruined!
    b.box((-0.88, 1.12, 0.78), (0.28, 0.16, 1.38), C_CONC_DARK, MAT_CONC, bevel=0.02)
    b.box((0.52, 1.12, 0.58), (0.26, 0.16, 0.96), C_CONC_DARK, MAT_CONC, bevel=0.02)
    b.box((-0.16, 1.11, 0.92), (0.76, 0.08, 0.46), C_RUBBLE, MAT_CONC, rot=(0.0, 0.08, 0.0))
    b.box((0.88, 0.96, 0.52), (0.64, 0.30, 0.88), C_CONC_DARK, MAT_CONC, rot=(0.0, 0.14, 0.05))
    # Lower shattered right front wall stub
    b.box((0.92, -0.58, 0.42), (0.34, 0.96, 0.68), C_CONC, MAT_CONC, rot=(-0.06, 0.08, 0.08))
    b.box((-0.38, -0.92, 0.32), (1.05, 0.28, 0.48), C_CONC_DARK, MAT_CONC, rot=(0.05, -0.06, -0.04))

    # Dramatic diagonal fallen cracked concrete roof girder spanning the ruin interior!
    b.box((0.12, -0.06, 0.88), (2.25, 0.72, 0.34), C_CONC_LIGHT, MAT_CONC, rot=(0.14, -0.58, 0.28), bevel=0.03)
    b.box((-0.24, 0.28, 1.32), (0.98, 0.56, 0.26), C_CONC_DARK, MAT_CONC, rot=(-0.10, 0.24, -0.18), bevel=0.02)

    # Exposed twisted rusted rebar spikes protruding from broken slabs!
    rebar_spots = [
        (-1.05, 0.82, 1.72, 0.12, -0.15), (-1.05, 0.64, 1.66, -0.18, 0.12),
        (-1.02, -0.45, 1.48, 0.22, -0.18), (-0.72, 0.96, 1.54, 0.14, 0.22),
        (0.58, 0.96, 1.04, -0.15, 0.28), (0.86, 0.18, 1.46, 0.26, 0.34),
        (0.95, 0.32, 1.40, 0.12, 0.42), (0.92, -0.45, 0.74, -0.18, -0.25),
    ]
    for rx, ry, rz, ax, ay in rebar_spots:
        p0 = (rx, ry, rz - 0.18)
        p1 = (rx + math.sin(ay) * 0.44, ry + math.sin(ax) * 0.44, rz + 0.32)
        b.cyl_between(p0, p1, 0.022, 0.018, 5, C_RUST_DARK, MAT_STEEL)

    # Scattered angular broken concrete chunks & soot piles
    for i in range(18):
        cx = rng.uniform(-1.35, 1.35)
        cy = rng.uniform(-1.18, 1.18)
        sx = rng.uniform(0.18, 0.56)
        sy = rng.uniform(0.16, 0.44)
        sz = rng.uniform(0.14, 0.32)
        col = C_CONC_DARK if i % 3 == 0 else (C_RUBBLE if i % 3 == 1 else C_CONC_LIGHT)
        b.box((cx, cy, 0.12 + sz * 0.42), (sx, sy, sz), col, MAT_CONC, rot=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, 3.14)), bevel=0.015)

    return b.finalize_and_export(ao_dist=1.4)


def build_train_station():
    """Arched steel-shed brutalist rail depot spanning X-axis rails w/ elevated control tower, water crane & platforms."""
    b = StudioMeshBuilder("bld_train_station")
    # Crushed ballast base + seamless steel rails along X-axis at y=±0.42 (matching bld_rail_track!)
    b.box((0.0, 0.0, 0.08), (4.30, 3.40, 0.16), C_CONC_DARK, MAT_CONC, bevel=0.03)
    for sx in (-1.8, -1.35, -0.9, -0.45, 0.0, 0.45, 0.9, 1.35, 1.8):
        b.box((sx, 0.0, 0.17), (0.14, 1.30, 0.06), C_WOOD, MAT_CONC)
    for ry in (-0.42, 0.42):
        b.box((0.0, ry, 0.24), (4.32, 0.12, 0.12), C_STEEL_LIGHT, MAT_STEEL)

    # Raised twin concrete boarding platforms flanking corridor + railings + snow edges
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 1.24, 0.28), (4.24, 0.98, 0.30), C_CONC, MAT_CONC, bevel=0.03)
        b.box((0.0, sy * 0.78, 0.44), (4.26, 0.14, 0.05), C_CONC_LIGHT, MAT_CONC)
        b.snow_mound(-1.68, sy * 1.48, 0.42, 0.42, 0.22, 0.08, seed=650 + int(sy))
        b.snow_mound(1.62, sy * 1.48, 0.42, 0.44, 0.22, 0.08, seed=654 + int(sy))
        b.railing_rect(-1.82, sy * 1.56, 0.43, 0.52, 0.26, h=0.28, posts_per_side=2)
        b.railing_rect(1.82, sy * 1.56, 0.43, 0.52, 0.26, h=0.28, posts_per_side=2)

    # Heavy battered concrete buttress piers supporting arched steel shed ribs!
    for px in (-1.52, -0.50, 0.50, 1.52):
        for sy in (-1.0, 1.0):
            b.trapezoid_box((px, sy * 1.48, 1.48), 0.36, 0.48, 0.28, 0.32, 2.15, C_CONC, MAT_CONC)

    # 4 iconic arched dark-iron truss ribs straddling rail corridor!
    arch_pts = [
        (-1.42, 2.38),
        (-1.12, 2.94),
        (-0.56, 3.28),
        (0.56, 3.28),
        (1.12, 2.94),
        (1.42, 2.38),
    ]
    for rx in (-1.52, -0.50, 0.50, 1.52):
        for i in range(len(arch_pts) - 1):
            y0, z0 = arch_pts[i]
            y1, z1 = arch_pts[i + 1]
            b.cyl_between((rx, y0, z0), (rx, y1, z1), 0.10, 0.10, 8, C_IRON_DARK, MAT_STEEL)
    # Curved corrugated roof deck + raised central clerestory monitor skylight + snow!
    for i in range(len(arch_pts) - 1):
        y0, z0 = arch_pts[i]
        y1, z1 = arch_pts[i + 1]
        my, mz = (y0 + y1) * 0.5, (z0 + z1) * 0.5 + 0.08
        ang = math.atan2(z1 - z0, y1 - y0)
        seg_l = math.hypot(y1 - y0, z1 - z0) + 0.04
        b.box((0.0, my, mz), (3.30, seg_l, 0.09), C_STEEL_MID, MAT_STEEL, rot=(ang, 0.0, 0.0))
        if i in (0, 1, 3, 4):
            b.box((0.0, my, mz + 0.06), (3.02, seg_l * 0.80, 0.05), C_SNOW, MAT_SNOW, rot=(ang, 0.0, 0.0), bevel=0.015)
    # Central monitor vent ridge
    b.box((0.0, 0.0, 3.52), (2.92, 0.72, 0.34), C_STEEL, MAT_STEEL, bevel=0.02)
    b.box((0.0, 0.0, 3.72), (3.02, 0.86, 0.09), C_SNOW, MAT_SNOW, bevel=0.02)
    b.box((0.0, -0.37, 3.52), (2.56, 0.04, 0.18), C_WARM_WIN, MAT_WINDOW_LIT)
    b.box((0.0, 0.37, 3.52), (2.56, 0.04, 0.18), C_WARM_WIN, MAT_WINDOW_LIT)

    # Tall cantilevered signal/control tower cab on (-X, +Y) corner with wrap-around warm windows!
    b.box((-1.32, 1.56, 2.02), (0.98, 0.96, 3.22), C_CONC, MAT_CONC, bevel=0.03)
    b.blast_door("+Y", (-1.32, 2.05, 0.42), w=0.52, h=0.78)
    b.trapezoid_box((-1.32, 1.56, 3.96), 0.96, 0.94, 1.32, 1.24, 0.74, C_CONC_DARK, MAT_CONC)
    b.recessed_window_row("-Y", (-1.32, 0.96, 3.98), 2, 0.46, 0.36, 0.28, lit_seed=661, lit_ratio=1.0, include_snow=False)
    b.recessed_window_row("+Y", (-1.32, 2.16, 3.98), 2, 0.46, 0.36, 0.28, lit_seed=662, lit_ratio=1.0, include_snow=False)
    b.recessed_window_row("-X", (-1.96, 1.56, 3.98), 2, 0.44, 0.34, 0.28, lit_seed=663, lit_ratio=1.0, include_snow=False)
    b.box((-1.32, 1.56, 4.38), (1.42, 1.34, 0.12), C_CONC_LIGHT, MAT_CONC, bevel=0.02)
    b.roof_snow_cap(-1.32, 1.56, 4.44, 1.22, 1.14, thickness=0.08, seed=664)

    # Platform diesel water/fuel standpipe crane, crates & oil drums
    b.bent_pipe_run([(1.78, -1.16, 0.42), (1.78, -1.16, 1.72), (1.78, -0.68, 1.72), (1.78, -0.68, 1.46)], radius=0.075, segs=8, rgb=C_STEEL_MID, flanges=True, fluid_collar_idx=1)
    b.crate(-0.92, -1.24, 0.43, w=0.38, d=0.32, h=0.28)
    b.crate(-0.58, -1.28, 0.43, w=0.28, d=0.28, h=0.24, rot_z=0.2)
    b.drum(1.12, -1.32, 0.43, rgb=C_RUST)
    b.drum(1.38, -1.22, 0.43, rgb=C_STEEL)

    return b.finalize_and_export(ao_dist=1.8)


def build_rail_track():
    """Monumental 1.0-tile brutalist concrete armored viaduct rail bed w/ parapets, iron guardrails, sleepers & I-rails."""
    b = StudioMeshBuilder("bld_rail_track")
    # Heavy raised battered concrete ballast viaduct deck grounded strictly at Z=0.0
    b.trapezoid_box((0.0, 0.0, 0.09), 1.02, 2.08, 1.02, 1.56, 0.18, C_CONC_DARK, MAT_CONC)
    # Recessed dark gravel ballast bed running flush beneath timber sleepers
    b.box((0.0, 0.0, 0.182), (1.02, 1.24, 0.042), C_RUBBLE, MAT_CONC)
    # Thick chamfered brutalist concrete parapet curbs, riveted steel side guardrails & frost shoulders
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.74, 0.18), (1.02, 0.20, 0.20), C_CONC, MAT_CONC, bevel=0.018)
        b.box((0.0, sy * 0.74, 0.295), (1.02, 0.24, 0.042), C_CONC_LIGHT, MAT_CONC, bevel=0.010)
        b.box((0.0, sy * 0.94, 0.072), (1.02, 0.34, 0.10), C_SNOW_SHADOW, MAT_SNOW, rot=(-sy * 0.28, 0.0, 0.0), bevel=0.015)
        # Riveted dark cast-iron viaduct parapet guardrail posts + mid-rail + top coping bar
        for px in (-0.34, 0.0, 0.34):
            b.box((px, sy * 0.76, 0.38), (0.06, 0.06, 0.24), C_IRON_DARK, MAT_STEEL)
        b.box((0.0, sy * 0.76, 0.48), (1.02, 0.058, 0.048), C_STEEL, MAT_STEEL, bevel=0.008)
        b.box((0.0, sy * 0.76, 0.38), (1.02, 0.036, 0.030), C_STEEL_MID, MAT_STEEL)
    # Three heavy weathered creosote timber sleepers with bolted steel tie-plates & spike lugs
    for sx in (-0.34, 0.0, 0.34):
        b.box((sx, 0.0, 0.195), (0.17, 1.24, 0.075), C_WOOD, MAT_CONC, bevel=0.012)
        for ry in (-0.42, 0.42):
            b.box((sx, ry, 0.238), (0.20, 0.22, 0.030), C_RUST_DARK, MAT_STEEL)
    # Twin heavy I-section steel rails at y=±0.42 (seamless X = -0.51..+0.51, exact Z=0.28..0.34 railhead!)
    for ry in (-0.42, 0.42):
        b.box((0.0, ry, 0.258), (1.02, 0.125, 0.028), C_STEEL, MAT_STEEL)
        b.box((0.0, ry, 0.296), (1.02, 0.050, 0.062), C_IRON_DARK, MAT_STEEL)
        b.box((0.0, ry, 0.336), (1.02, 0.095, 0.038), C_STEEL_LIGHT, MAT_STEEL, bevel=0.008)

    return b.finalize_and_export(ao_dist=0.9)


def build_barracks():
    """Arctic garrison barracks: long concrete+olive block, guardhouse watchbox turret, radio mast, sandbags & ammo crates."""
    b = StudioMeshBuilder("bld_barracks")
    b.concrete_plinth(4.30, 3.05, h=0.28, snow_drifts=True, seed=921)
    b.box((0.0, 0.08, 1.24), (3.85, 2.25, 1.92), C_CONC, MAT_CONC, bevel=0.04)
    # Muted olive-drab armored trim frieze & vertical pilasters
    b.box((0.0, 0.08, 2.12), (3.94, 2.34, 0.24), C_OLIVE, MAT_CONC, bevel=0.02)
    for px in (-1.75, -0.88, 0.88, 1.75):
        b.box((px, -1.06, 1.22), (0.20, 0.16, 1.88), C_CONC_DARK, MAT_CONC)
        b.box((px, 1.22, 1.22), (0.20, 0.16, 1.88), C_CONC_DARK, MAT_CONC)
    b.roof_snow_cap(0.0, 0.08, 2.24, 3.68, 2.04, thickness=0.10, seed=924)

    # Front blast door + steps + canopy + flanking recessed windows + sandbag parapet!
    b.box((0.0, -1.28, 0.14), (1.06, 0.42, 0.18), C_CONC, MAT_CONC)
    b.blast_door("-Y", (0.0, -1.06, 0.28), w=0.78, h=0.88, warm_spill=True)
    b.box((0.0, -1.30, 1.22), (1.18, 0.48, 0.10), C_CONC_LIGHT, MAT_CONC)
    b.box((0.0, -1.32, 1.28), (1.06, 0.36, 0.05), C_SNOW, MAT_SNOW)
    b.recessed_window_row("-Y", (-1.18, -1.06, 1.26), 2, 0.56, 0.38, 0.46, lit_seed=925, lit_ratio=0.5, include_snow=False)
    b.recessed_window_row("-Y", (1.18, -1.06, 1.26), 2, 0.56, 0.38, 0.46, lit_seed=926, lit_ratio=0.5, include_snow=False)
    b.recessed_window_row("+Y", (0.0, 1.22, 1.38), 4, 0.72, 0.38, 0.44, lit_seed=927, lit_ratio=0.5, include_snow=False)
    b.blast_door("+Y", (-0.52, 1.22, 0.28), w=0.62, h=0.82)
    b.sandbag_wall((-1.88, -1.42), (-0.66, -1.42), 0.28, rows=3, bag_len=0.28, bag_r=0.085)
    b.sandbag_wall((0.66, -1.42), (1.88, -1.42), 0.28, rows=3, bag_len=0.28, bag_r=0.085)
    b.crate(1.52, -1.24, 0.28, w=0.34, d=0.26, h=0.24, rgb=C_OLIVE)

    # Raised corner guardhouse watchbox turret w/ narrow slit windows!
    b.box((-1.62, -0.78, 2.52), (0.98, 0.98, 0.72), C_CONC_DARK, MAT_CONC, bevel=0.03)
    b.trapezoid_box((-1.62, -0.78, 2.98), 0.96, 0.96, 1.18, 1.18, 0.36, C_OLIVE, MAT_CONC)
    b.box((-1.62, -1.32, 2.98), (0.86, 0.06, 0.14), C_WARM_WIN, MAT_WINDOW_LIT)
    b.box((-2.16, -0.78, 2.98), (0.06, 0.86, 0.14), C_GLASS_DARK, MAT_GLASS)
    b.box((-1.62, -0.78, 3.22), (1.26, 1.26, 0.10), C_CONC_LIGHT, MAT_CONC)
    b.roof_snow_cap(-1.62, -0.78, 3.26, 1.10, 1.10, thickness=0.08, seed=929)

    # Guy-free steel lattice radio mast + tip beacon (ZERO wires!) + rooftop vents
    b.truss_tower(2.24, 3.92, 0.26, 0.10, bays=3, rgb=C_STEEL_MID, cx=1.42, cy=0.54)
    b.cyl((1.42, 0.54, 4.18), 0.020, 0.012, 0.56, 6, C_IRON_DARK, MAT_STEEL)
    b.sphere((1.42, 0.54, 4.48), 0.055, 8, 6, C_RED, MAT_BEACON)
    b.box((0.28, 0.18, 2.38), (0.44, 0.38, 0.26), C_STEEL, MAT_STEEL)
    b.box((-0.42, 0.24, 2.38), (0.36, 0.34, 0.24), C_STEEL_MID, MAT_STEEL)
    return b.finalize_and_export(ao_dist=1.8)


def build_militia_armory():
    """Fortified windowless concrete armory block: vault door, crimson readiness stripe, sandbags, crates & rear wire."""
    b = StudioMeshBuilder("bld_militia_armory")
    b.concrete_plinth(3.75, 2.95, h=0.26, snow_drifts=True, seed=941)
    b.box((0.0, 0.0, 1.06), (3.15, 2.25, 1.62), C_CONC_DARK, MAT_CONC, bevel=0.04)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.trapezoid_box((sx * 1.48, sy * 1.04, 0.96), 0.42, 0.42, 0.28, 0.28, 1.44, C_CONC, MAT_CONC)
    # Overhanging riveted gunmetal steel roof parapet w/ restrained crimson readiness stripe!
    b.box((0.0, 0.0, 1.98), (3.38, 2.48, 0.32), C_STEEL, MAT_STEEL, bevel=0.03)
    b.box((0.0, -1.25, 1.98), (2.42, 0.05, 0.14), C_RED, MAT_BEACON)
    b.roof_snow_cap(0.0, 0.0, 2.14, 3.06, 2.18, thickness=0.10, seed=944)
    b.box((0.76, 0.32, 2.32), (0.58, 0.50, 0.28), C_STEEL_MID, MAT_STEEL, bevel=0.02)
    # Deep armored double steel vault door + steps + warm amber bulkhead lamp
    b.box((0.0, -1.32, 0.14), (1.28, 0.42, 0.18), C_CONC, MAT_CONC)
    b.blast_door("-Y", (0.0, -1.13, 0.26), w=1.08, h=1.18, warm_spill=False)
    b.box((0.0, -1.26, 1.66), (0.34, 0.14, 0.12), C_AMBER, MAT_BEACON)
    # Corner sandbag barricade, olive weapon crates, fuel drums & rear barbed wire
    b.sandbag_wall((0.86, -1.36), (1.68, -1.36), 0.26, rows=3, bag_len=0.28, bag_r=0.085)
    b.crate(-1.26, -1.22, 0.26, w=0.38, d=0.28, h=0.26, rgb=C_OLIVE)
    b.crate(-1.26, 0.88, 0.26, w=0.38, d=0.28, h=0.26, rgb=C_OLIVE)
    b.crate(-1.26, 0.88, 0.52, w=0.32, d=0.24, h=0.22, rgb=C_OLIVE, rot_z=0.12)
    b.drum(1.70, 0.34, 0.26, rgb=C_RUST_DARK)
    b.barbed_wire_fence((-1.72, 1.32), (1.72, 1.32), 0.26, posts=5)
    return b.finalize_and_export(ao_dist=1.6)


def build_ammo_factory():
    """Munitions hall flanked by sloped concrete blast berms, shell bay hoist, hazard stripe, chimney & lean-to crates."""
    b = StudioMeshBuilder("bld_ammo_factory")
    b.concrete_plinth(4.45, 3.30, h=0.28, snow_drifts=True, seed=961)
    # Main munitions hall + thick sloped side concrete blast-deflection berms!
    b.box((0.0, 0.08, 1.24), (3.20, 2.52, 1.94), C_CONC, MAT_CONC, bevel=0.04)
    for sx in (-1.0, 1.0):
        b.trapezoid_box((sx * 1.80, 0.08, 0.94), 0.62, 2.66, 0.24, 2.48, 1.38, C_CONC_DARK, MAT_CONC)
    # 3-bay sawtooth north-light roof
    b.sawtooth_roof(0.0, 0.08, 2.20, 3.20, 2.52, bays=3, peak_h=0.58)
    # Wide recessed shell-loading bay w/ deep dark interior, warm work-light strip, open double doors, chain hoist & hazard ochre stripe!
    b.box((0.0, -1.18, 0.96), (1.88, 0.20, 1.36), C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -1.24, 0.92), (1.68, 0.10, 1.18), (0.08, 0.09, 0.11), MAT_STEEL)
    b.box((0.0, -1.29, 1.24), (1.32, 0.04, 0.14), C_WARM_WIN, MAT_WINDOW_LIT)
    b.box((0.0, -1.32, 0.34), (1.42, 0.24, 0.06), C_WARM_DIM, MAT_WINDOW_LIT)
    b.box((0.0, -1.32, 1.68), (2.02, 0.06, 0.16), (0.76, 0.56, 0.16), MAT_CONC)
    b.box((0.0, -1.36, 1.68), (0.86, 0.04, 0.16), C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -1.38, 1.48), (0.18, 0.34, 0.16), C_STEEL, MAT_STEEL)
    b.cyl_between((0.0, -1.48, 1.42), (0.0, -1.48, 0.98), 0.018, 0.018, 5, C_IRON_DARK, MAT_STEEL)
    for sx in (-1.0, 1.0):
        b.box((sx * 0.94, -1.40, 0.92), (0.06, 0.44, 1.16), C_STEEL_MID, MAT_STEEL, rot=(0.0, 0.0, sx * 0.34))
    # Tall tapered exhaust stack + rear steam-heat pipe manifold + side lean-to crate canopy
    b.industrial_chimney(1.12, 1.06, 2.18, 2.48, 0.30, 0.21, rings=4, ladder_dir=(0.0, 1.0, 0.0))
    b.bent_pipe_run([(-1.02, 1.34, 0.28), (-1.02, 1.54, 0.28), (-1.02, 1.54, 1.52), (0.88, 1.54, 1.52), (0.88, 1.34, 1.52)], radius=0.11, segs=8, rgb=C_STEEL_MID, flanges=True, fluid_collar_idx=2)
    # Side lean-to canopy sheltering brass artillery shell crates
    b.box((2.12, 0.08, 1.26), (0.64, 1.88, 0.08), C_STEEL_MID, MAT_STEEL, rot=(0.0, 0.28, 0.0))
    b.crate(2.08, -0.34, 0.28, w=0.38, d=0.42, h=0.28, rgb=C_WOOD)
    b.crate(2.08, 0.28, 0.28, w=0.38, d=0.42, h=0.28, rgb=C_OLIVE)
    b.drum(-1.42, 1.46, 0.28, rgb=C_RUST_DARK)
    b.drum(-1.14, 1.46, 0.28, rgb=C_STEEL)
    return b.finalize_and_export(ao_dist=1.8)


def build_dual_factory():
    """Convertible Civil/Military dual-line sawtooth factory: twin open bays, amber mode bar, left gantry crane & tall chimney."""
    b = StudioMeshBuilder("bld_dual_factory")
    b.concrete_plinth(4.95, 3.65, h=0.28, snow_drifts=True, seed=981)
    b.box((0.46, 0.14, 1.38), (3.32, 2.86, 2.20), C_CONC, MAT_CONC, bevel=0.04)
    for wx in (-0.94, 0.06, 1.06, 1.96):
        b.box((wx, -1.30, 1.38), (0.14, 0.12, 2.20), C_IRON_DARK, MAT_STEEL)
        b.box((wx, 1.58, 1.38), (0.14, 0.12, 2.20), C_IRON_DARK, MAT_STEEL)
    b.sawtooth_roof(0.46, 0.14, 2.48, 3.32, 2.88, bays=3, peak_h=0.66)
    # Restrained amber/brass dual-line mode status header bar across both bays (matches MAT_FLUID switching!)
    b.box((0.46, -1.36, 1.72), (2.78, 0.07, 0.14), C_AMBER, MAT_FLUID)
    # Twin open double-door assembly bays: LEFT dark machine room, RIGHT glowing amber forge bay
    for bx, molten in ((-0.32, False), (1.20, True)):
        b.box((bx, -1.29, 0.92), (1.18, 0.18, 1.32), C_IRON_DARK, MAT_STEEL)
        b.box((bx, -1.33, 0.90), (0.98, 0.12, 1.14), C_FURNACE if molten else (0.09, 0.10, 0.12), MAT_BEACON if molten else MAT_STEEL)
        b.box((bx - 0.58, -1.49, 0.90), (0.06, 0.42, 1.14), C_STEEL_MID, MAT_STEEL, rot=(0.0, 0.0, -0.35))
        b.box((bx + 0.58, -1.49, 0.90), (0.06, 0.42, 1.14), C_STEEL_MID, MAT_STEEL, rot=(0.0, 0.0, 0.35))
        b.recessed_window_row("-Y", (bx, -1.29, 2.04), 2, 0.46, 0.38, 0.30, lit_seed=985 + int(bx * 10), lit_ratio=0.5, include_snow=False)
    b.recessed_window_row("+X", (2.12, -0.45, 1.38), 2, 0.72, 0.52, 0.62, lit_seed=988, lit_ratio=0.5, include_snow=False)
    b.blast_door("+Y", (1.36, 1.58, 0.28), w=0.66, h=0.88)
    # Towering rear blast chimney + curved flue duct + left-yard X-braced overhead gantry crane!
    b.box((1.56, 1.16, 1.44), (0.98, 0.98, 2.34), C_CONC_DARK, MAT_CONC, bevel=0.04)
    b.industrial_chimney(1.56, 1.16, 2.58, 3.16, 0.45, 0.32, rings=5, ladder_dir=(0.0, 1.0, 0.0))
    b.bent_pipe_run([(0.56, 1.16, 2.16), (0.56, 1.72, 2.16), (1.56, 1.72, 2.16), (1.56, 1.45, 2.16)], radius=0.21, segs=10, rgb=C_STEEL_MID, flanges=True)
    b.gantry_crane(-1.74, -0.15, 0.28, span_x=1.24, span_y=2.45, height=3.12)
    b.box((-1.74, -0.68, 0.36), (1.08, 0.14, 0.09), C_STEEL_LIGHT, MAT_STEEL)
    b.box((-1.74, -0.42, 0.36), (1.08, 0.14, 0.09), C_STEEL_LIGHT, MAT_STEEL)
    b.drum(-1.42, 0.72, 0.28, rgb=C_RUST)
    return b.finalize_and_export(ao_dist=2.0)


def build_rival_outpost():
    """Trench State fortified concrete citadel: battered walls, muted crimson heraldic stripes, watchtower, diesel tank & mast."""
    b = StudioMeshBuilder("bld_rival_outpost")
    b.concrete_plinth(4.05, 3.35, h=0.26, snow_drifts=True, seed=1001)
    # Battered concrete fortress casemate w/ corner buttresses & muted crimson Trench State stripes!
    b.trapezoid_box((0.0, 0.0, 1.08), 3.30, 2.66, 2.94, 2.34, 1.66, C_CONC_DARK, MAT_CONC)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.trapezoid_box((sx * 1.48, sy * 1.12, 0.96), 0.56, 0.56, 0.32, 0.32, 1.48, C_CONC, MAT_CONC)
    b.box((0.0, -1.26, 0.92), (2.78, 0.08, 0.22), C_RED, MAT_BEACON)
    b.box((0.0, 1.26, 0.92), (2.78, 0.08, 0.22), C_RED, MAT_BEACON)
    b.box((-1.54, 0.0, 0.92), (0.08, 2.08, 0.22), C_RED, MAT_BEACON)
    b.box((0.0, -1.24, 1.42), (1.82, 0.14, 0.18), C_IRON_DARK, MAT_STEEL)
    b.box((0.0, -1.30, 1.42), (1.58, 0.06, 0.09), C_RED, MAT_BEACON)
    b.roof_snow_cap(0.0, 0.0, 1.91, 2.74, 2.12, thickness=0.10, seed=1005)
    # Front sandbag apron + barbed wire + rear blast door + ammo crates
    b.sandbag_wall((-1.42, -1.52), (1.42, -1.52), 0.26, rows=3, bag_len=0.30, bag_r=0.085)
    b.barbed_wire_fence((-1.42, -1.66), (1.42, -1.66), 0.26, posts=4)
    b.blast_door("+Y", (-0.52, 1.26, 0.26), w=0.78, h=0.92)
    b.crate(0.88, 1.38, 0.26, w=0.38, d=0.28, h=0.26, rgb=C_OLIVE)
    b.crate(1.24, 1.36, 0.26, w=0.28, d=0.24, h=0.22, rgb=C_OLIVE)
    # Stepped octagonal observation watchtower w/ subtle crimson slits + wire-free lattice mast!
    b.oct_prism((-0.62, 0.42, 2.34), 0.88, 0.78, 0.88, C_CONC, MAT_CONC)
    b.oct_prism((-0.62, 0.42, 2.68), 0.80, 0.80, 0.14, C_RED, MAT_BEACON)
    b.oct_prism((-0.62, 0.42, 2.86), 0.86, 0.74, 0.24, C_CONC_DARK, MAT_CONC)
    b.truss_tower(2.96, 4.18, 0.18, 0.08, bays=3, rgb=C_STEEL_MID, cx=-0.62, cy=0.42)
    b.sphere((-0.62, 0.42, 4.30), 0.065, 8, 6, C_RED, MAT_BEACON)
    # Side riveted vertical diesel reserve tank w/ flanged pipes & brass gauge
    b.cyl((1.80, 0.34, 1.06), 0.34, 0.34, 1.28, 14, C_STEEL_MID, MAT_STEEL)
    b.sphere((1.80, 0.34, 1.70), 0.34, 12, 6, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 1.0, 0.45))
    b.cyl((1.80, 0.34, 1.06), 0.365, 0.365, 0.08, 14, C_AMBER, MAT_FLUID)
    b.bent_pipe_run([(1.38, 0.34, 1.48), (1.80, 0.34, 1.48)], radius=0.075, segs=8, rgb=C_IRON_DARK, flanges=True)
    return b.finalize_and_export(ao_dist=1.8)


def build_phase_c_heroes():
    fns = [
        build_bunker,
        build_ruined,
        build_train_station,
        build_rail_track,
    ]
    total_t, total_kb = 0, 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"PHASE_C_MIL_RAIL_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")


def build_wave_d2():
    fns = [
        build_barracks,
        build_militia_armory,
        build_ammo_factory,
        build_dual_factory,
        build_rival_outpost,
    ]
    total_t, total_kb = 0, 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"WAVE_D2_MIL_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")
