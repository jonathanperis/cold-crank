#!/usr/bin/env python3
"""Unified Cold Crank Studio 3D Asset Kit Builder (Blender 5.3.0).

Run headless:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/build_brutalist_kit.py

Deterministically exports ALL 49 brutalist dieselpunk .glb assets to src/game/assets/meshes/:
  - 28 buildings  (bld_thermal 8 + bld_civic_t2 11 + bld_military_rail 9)
  -  9 vehicles   (veh_and_parts)
  -  7 parts/FX   (veh_and_parts)
  -  5 citizens   (citizens — X=+-0.16 leg walk-cycle invariant, facing -Y -> +Z)
Every exported GLB carries:
  COLOR_0 (albedo + material class alpha, white_v == 0),
  TEXCOORD_0 (world-scale UVMap),
  TEXCOORD_1 (BVH-raycast AO + dihedral edge wear UVMap2),
  valid MikkTSpace tangents.
"""

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from studio import bld_thermal, bld_civic_t2, bld_military_rail, veh_and_parts, citizens  # noqa: E402
from studio.geo_kit import OUT_DIR  # noqa: E402


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    bld_thermal.build_all()
    bld_civic_t2.build_phase_c_heroes()
    bld_civic_t2.build_wave_d1()
    bld_military_rail.build_phase_c_heroes()
    bld_military_rail.build_wave_d2()
    veh_and_parts.build_phase_c_heroes()
    veh_and_parts.build_wave_d3()
    citizens.build_all()

    glbs = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".glb"))
    total_kb = sum(os.path.getsize(os.path.join(OUT_DIR, f)) for f in glbs) / 1024.0
    print(f"STUDIO_KIT_COMPLETE count={len(glbs)} total_size={total_kb:.1f} KB out={OUT_DIR}")
    assert len(glbs) == 49, f"Expected 49 GLBs, found {len(glbs)}"


if __name__ == "__main__":
    main()
