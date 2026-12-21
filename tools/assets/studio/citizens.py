"""Wave D4: 5 sculpted dieselpunk winter citizen archetypes matching turnaround sheets 1:1.

CRITICAL GPU SHADER INVARIANTS (src/game/shaders/citizens_animated.gdshader):
  - Total height ~1.65m, grounded at Z=0, facing -Y in Blender (+Z in Godot)
  - Boots & legs strictly symmetrical at X = +-0.16 (Z = 0.0 .. 0.58) so GPU walk cycle swings cleanly!
  - Tri budget <= 1800 per citizen, white_v == 0, UV0 + UV2 BVH AO + tangents.
"""

import math
from .geo_kit import (
    StudioMeshBuilder,
    MAT_CONC, MAT_STEEL, MAT_FLUID, MAT_BEACON,
    C_CONC_DARK, C_STEEL, C_STEEL_MID, C_STEEL_LIGHT, C_IRON_DARK,
    C_RUST_DARK, C_BRASS, C_OLIVE, C_CYAN, C_RED, C_OCHRE,
    C_LEATHER, C_CLOTH_WORK, C_SKIN, C_SANDBAG, C_WOOD,
)


def _sculpt_citizen(
    name: str,
    coat_col,
    trouser_col,
    hat_kind: str,  # 'hardhat' | 'engineer' | 'aviator' | 'pot'
    hat_col,
    has_backpack: bool = False,
    has_rifle: bool = False,
    has_armband: bool = False,
    has_wrench: bool = False,
    has_cross_straps: bool = False,
):
    b = StudioMeshBuilder(name)

    # Wide-stance heavy laced boots & trousers strictly at X = +-0.16 (GPU walk cycle invariant!)
    for lx in (-0.16, 0.16):
        b.box((lx, -0.02, 0.08), (0.17, 0.24, 0.16), C_LEATHER, MAT_STEEL, bevel=0.02)
        b.box((lx, -0.10, 0.06), (0.16, 0.12, 0.11), C_IRON_DARK, MAT_STEEL)
        b.cyl((lx, 0.0, 0.34), 0.095, 0.105, 0.44, 8, trouser_col, MAT_CONC)
        # Heavy boot cuff
        b.cyl((lx, -0.01, 0.18), 0.105, 0.105, 0.08, 8, C_LEATHER, MAT_CONC)

    # Flared heavy wool winter greatcoat skirt & quilted upper torso
    b.trapezoid_box((0.0, 0.0, 0.62), 0.56, 0.38, 0.50, 0.34, 0.38, coat_col, MAT_CONC)
    b.trapezoid_box((0.0, 0.0, 0.98), 0.52, 0.34, 0.60, 0.36, 0.42, coat_col, MAT_CONC)
    # Coat front double-breasted lapel seam & center buttons
    b.box((0.0, -0.18, 0.92), (0.14, 0.04, 0.48), coat_col, MAT_CONC)
    for bz in (0.76, 0.90, 1.04):
        b.box((-0.05, -0.20, bz), (0.04, 0.03, 0.04), C_IRON_DARK, MAT_STEEL)
        b.box((0.05, -0.20, bz), (0.04, 0.03, 0.04), C_IRON_DARK, MAT_STEEL)

    # Greased leather utility belt, brass buckle & hip tool/ammo pouches
    b.box((0.0, 0.0, 0.78), (0.56, 0.38, 0.085), C_LEATHER, MAT_STEEL)
    b.box((0.0, -0.195, 0.78), (0.09, 0.03, 0.09), C_BRASS, MAT_STEEL)
    b.box((0.26, -0.10, 0.72), (0.12, 0.16, 0.18), C_RUST_DARK, MAT_STEEL)
    b.box((-0.26, -0.10, 0.72), (0.11, 0.14, 0.16), C_RUST_DARK, MAT_STEEL)

    if has_cross_straps:
        b.box((-0.14, -0.18, 1.02), (0.06, 0.04, 0.42), C_LEATHER, MAT_STEEL, rot=(0.0, 0.25, 0.0))
        b.box((0.14, -0.18, 1.02), (0.06, 0.04, 0.42), C_LEATHER, MAT_STEEL, rot=(0.0, -0.25, 0.0))

    if has_wrench:
        b.cyl((-0.18, -0.20, 0.68), 0.018, 0.018, 0.28, 6, C_STEEL_LIGHT, MAT_STEEL, rot=(0.0, 0.12, 0.0))

    # Thick knitted arctic wool scarf / sheepskin fur collar
    collar_col = C_SANDBAG if hat_kind != "engineer" else C_CONC_DARK
    b.cyl((0.0, 0.0, 1.21), 0.24, 0.22, 0.13, 10, collar_col, MAT_CONC)

    # Articulated sleeved winter arms + heavy leather mittens
    for sx in (-1.0, 1.0):
        b.cyl_between((sx * 0.30, 0.0, 1.12), (sx * 0.37, -0.04, 0.68), 0.092, 0.078, 8, coat_col, MAT_CONC)
        b.sphere((sx * 0.37, -0.05, 0.61), 0.082, 8, 6, C_LEATHER, MAT_CONC, scale=(0.9, 1.1, 1.2))
        if has_armband and sx < 0.0:
            # Muted crimson civil militia sleeve armband (left arm — NO Red Cross!)
            b.cyl((sx * 0.33, -0.015, 0.96), 0.102, 0.102, 0.12, 8, C_RED, MAT_BEACON)

    # Sculpted head, nose bridge, subtle chin & iconic archetype headgear
    b.sphere((0.0, -0.02, 1.37), 0.165, 10, 8, C_SKIN, MAT_CONC, scale=(0.95, 1.0, 1.08))
    b.box((0.0, -0.175, 1.37), (0.04, 0.05, 0.06), C_SKIN, MAT_CONC)
    if hat_kind == "hardhat":
        b.sphere((0.0, -0.02, 1.47), 0.185, 10, 6, hat_col, MAT_STEEL, scale=(1.02, 1.08, 0.72))
        b.cyl((0.0, -0.02, 1.44), 0.23, 0.20, 0.04, 10, hat_col, MAT_STEEL)
        b.box((0.0, -0.02, 1.56), (0.045, 0.28, 0.05), hat_col, MAT_STEEL)
    elif hat_kind == "engineer":
        b.sphere((0.0, -0.02, 1.47), 0.19, 10, 6, hat_col, MAT_STEEL, scale=(1.04, 1.10, 0.75))
        b.cyl((0.0, -0.02, 1.43), 0.22, 0.19, 0.05, 10, hat_col, MAT_STEEL)
        # Pushed-up brass aviator goggles across helmet forehead
        for gx in (-0.075, 0.075):
            b.cyl((gx, -0.185, 1.49), 0.052, 0.052, 0.05, 8, C_BRASS, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
            b.cyl((gx, -0.212, 1.49), 0.036, 0.036, 0.02, 8, C_CYAN, MAT_FLUID, rot=(math.pi * 0.5, 0.0, 0.0))
    elif hat_kind == "aviator":
        b.sphere((0.0, -0.02, 1.46), 0.185, 10, 6, hat_col, MAT_CONC, scale=(1.06, 1.08, 0.80))
        for sx in (-1.0, 1.0):
            b.box((sx * 0.175, -0.01, 1.35), (0.06, 0.13, 0.18), C_SANDBAG, MAT_CONC)
        for gx in (-0.072, 0.072):
            b.cyl((gx, -0.185, 1.48), 0.050, 0.050, 0.045, 8, C_BRASS, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
    elif hat_kind == "pot":
        # Flared 1940s steel infantry pot helmet
        b.sphere((0.0, -0.01, 1.48), 0.195, 10, 6, hat_col, MAT_STEEL, scale=(1.08, 1.12, 0.72))
        b.cyl((0.0, -0.01, 1.42), 0.24, 0.20, 0.06, 10, hat_col, MAT_STEEL)

    if has_backpack:
        # Cylindrical additive-diesel backpack tank w/ brass valve & muted cyan sight-glass collar!
        b.cyl((0.0, 0.26, 0.94), 0.14, 0.14, 0.48, 10, C_STEEL_MID, MAT_STEEL)
        b.sphere((0.0, 0.26, 1.18), 0.14, 10, 5, C_STEEL_LIGHT, MAT_STEEL, scale=(1.0, 1.0, 0.45))
        b.cyl((0.0, 0.26, 0.94), 0.155, 0.155, 0.08, 10, C_CYAN, MAT_FLUID)
        b.cyl((0.0, 0.26, 1.25), 0.045, 0.045, 0.09, 6, C_BRASS, MAT_STEEL)
        b.cyl((0.0, 0.26, 1.30), 0.085, 0.085, 0.03, 8, C_BRASS, MAT_STEEL)

    if has_rifle:
        # Weathered wood-stocked bolt-action rifle held diagonally across chest (facing -Y)
        b.box((-0.02, -0.23, 0.90), (0.68, 0.055, 0.075), C_WOOD, MAT_CONC, rot=(0.0, 0.42, 0.0))
        b.cyl((0.40, -0.23, 1.09), 0.020, 0.016, 0.44, 6, C_IRON_DARK, MAT_STEEL, rot=(0.0, math.pi * 0.5 + 0.42, 0.0))

    return b.finalize_and_export(ao_dist=0.9)


def build_worker():
    return _sculpt_citizen("cit_worker", C_CLOTH_WORK, C_CONC_DARK, "hardhat", C_OCHRE, has_wrench=True)


def build_engineer():
    return _sculpt_citizen("cit_engineer", (0.20, 0.34, 0.38), C_CONC_DARK, "engineer", C_STEEL_LIGHT, has_backpack=True, has_wrench=True)


def build_driver():
    return _sculpt_citizen("cit_driver", C_LEATHER, C_RUST_DARK, "aviator", C_RUST_DARK, has_cross_straps=True)


def build_soldier():
    return _sculpt_citizen("cit_soldier", C_OLIVE, C_CONC_DARK, "pot", C_STEEL, has_rifle=True, has_cross_straps=True)


def build_militia():
    return _sculpt_citizen("cit_militia", C_CONC_DARK, C_STEEL, "hardhat", C_OCHRE, has_rifle=True, has_armband=True)


def build_all():
    fns = [build_worker, build_engineer, build_driver, build_soldier, build_militia]
    total_t, total_kb = 0, 0.0
    for fn in fns:
        t, kb = fn()
        total_t += t
        total_kb += kb
    print(f"WAVE_D4_CITIZENS_DONE count={len(fns)} tris={total_t} size={total_kb:.1f} KB")
