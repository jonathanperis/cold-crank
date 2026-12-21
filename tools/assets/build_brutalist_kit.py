#!/usr/bin/env python3
"""Procedural Brutalist Dieselpunk .glb Asset Kit for Cold Crank (Milestone 4).

Run headless via Blender 5.3+:
  blender --background --factory-startup --python tools/assets/build_brutalist_kit.py

Exports 40 lowercase snake_case .glb meshes to src/game/assets/meshes/:
  - 25 brutalist buildings (1 tile = 1 unit, grounded min Z=0 -> Godot min Y=0)
  - 4 vehicles (facing +X in Blender -> +X in Godot)
  - 6 articulated/FX parts (radar dish, turrets, flanged pipe, fire core, smoke puff)
  - 5 sculpted human citizen archetypes (diorama scale ~1.65m, legs at X=+-0.16, facing -Y -> +Z)

Vertex color encoding (BYTE_COLOR on CORNER, active attribute "Col"):
  RGB = sRGB surface albedo
  A   = material class decoded by src/game/shaders/brutalist_pbr.gdshader:
        1.00 = concrete/stone/snow-catching matte
        0.80 = oiled heavy steel/iron/tracks
        0.55 = dynamic fluid/state indicator (amber common <-> cyan additive <-> frost <-> red)
        0.30 = warm window/furnace/headlight emissive (dims when starved/frozen)
        0.15 = always-on beacon/emblem/fire/raider yellow headlight/armband
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")

# Material class alpha codes
MAT_CONC = 1.00
MAT_STEEL = 0.80
MAT_FLUID = 0.55
MAT_WINDOW = 0.30
MAT_BEACON = 0.15

# Cold Crank 60-30-10 Brutalist Palette (sRGB 0..1)
C_CONC = (0.37, 0.40, 0.44)
C_CONC_DARK = (0.25, 0.28, 0.31)
C_CONC_LIGHT = (0.49, 0.53, 0.57)
C_STEEL = (0.17, 0.19, 0.22)
C_STEEL_LIGHT = (0.28, 0.31, 0.35)
C_RUST = (0.44, 0.25, 0.16)
C_RUST_DARK = (0.28, 0.16, 0.11)
C_OLIVE = (0.25, 0.30, 0.23)
C_TEAL = (0.14, 0.28, 0.33)
C_CYAN = (0.25, 0.82, 0.91)
C_AMBER = (0.95, 0.62, 0.24)
C_WARM_WIN = (1.00, 0.78, 0.40)
C_YELLOW_RAIDER = (0.99, 0.86, 0.20)
C_RED = (0.85, 0.22, 0.16)
C_ORANGE_FIRE = (0.99, 0.42, 0.08)
C_SANDBAG = (0.45, 0.41, 0.33)
C_WOOD = (0.34, 0.24, 0.16)
C_OCHRE = (0.76, 0.60, 0.24)
C_LEATHER = (0.32, 0.21, 0.13)
C_SKIN = (0.68, 0.54, 0.44)
C_GLASS_GREEN = (0.34, 0.48, 0.42)
C_SMOKE = (0.12, 0.13, 0.15)
C_RUBBLE = (0.24, 0.23, 0.22)
C_WHITE_PLATE = (0.82, 0.85, 0.88)


class MeshBuilder:
    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.col_layer = self.bm.loops.layers.color.new("Col")

    def _paint_faces(self, faces, rgb, alpha):
        rgba = (
            max(0.0, min(1.0, rgb[0])),
            max(0.0, min(1.0, rgb[1])),
            max(0.0, min(1.0, rgb[2])),
            max(0.0, min(1.0, alpha)),
        )
        for f in faces:
            for loop in f.loops:
                loop[self.col_layer] = rgba

    def box(self, center, size, rgb, alpha=MAT_CONC, rot=(0.0, 0.0, 0.0), bevel=0.0):
        sx, sy, sz = size
        m = Matrix.Translation(Vector(center))
        if rot[0]:
            m = m @ Matrix.Rotation(rot[0], 4, 'X')
        if rot[1]:
            m = m @ Matrix.Rotation(rot[1], 4, 'Y')
        if rot[2]:
            m = m @ Matrix.Rotation(rot[2], 4, 'Z')
        m = m @ Matrix.Diagonal((sx, sy, sz, 1.0))
        prev_faces = set(self.bm.faces)
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        verts = res["verts"]
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(
                self.bm,
                geom=edges,
                offset=bevel,
                offset_type='OFFSET',
                segments=1,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
            )
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, rgb, alpha)
        return verts

    def cyl(self, center, r_bottom, r_top, height, segs, rgb, alpha=MAT_STEEL, rot=(0.0, 0.0, 0.0)):
        m = Matrix.Translation(Vector(center))
        if rot[0]:
            m = m @ Matrix.Rotation(rot[0], 4, 'X')
        if rot[1]:
            m = m @ Matrix.Rotation(rot[1], 4, 'Y')
        if rot[2]:
            m = m @ Matrix.Rotation(rot[2], 4, 'Z')
        res = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r_bottom,
            radius2=r_top,
            depth=height,
            matrix=m,
        )
        verts = res["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        self._paint_faces(faces, rgb, alpha)
        return verts

    def sphere(self, center, radius, segs, rings, rgb, alpha=MAT_STEEL, scale=(1.0, 1.0, 1.0)):
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=radius, matrix=m)
        verts = res["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        self._paint_faces(faces, rgb, alpha)
        return verts

    def wedge(self, center, size, rgb, alpha=MAT_CONC, rot=(0.0, 0.0, 0.0)):
        """Right-triangular prism sloping down toward +X."""
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        pts = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (-hx, -hy, hz),
            (-hx, hy, -hz), (hx, hy, -hz), (-hx, hy, hz),
        ]
        m = Matrix.Translation(Vector(center))
        if rot[0]:
            m = m @ Matrix.Rotation(rot[0], 4, 'X')
        if rot[1]:
            m = m @ Matrix.Rotation(rot[1], 4, 'Y')
        if rot[2]:
            m = m @ Matrix.Rotation(rot[2], 4, 'Z')
        vs = [self.bm.verts.new(m @ Vector(p)) for p in pts]
        quads = [
            (vs[0], vs[1], vs[2]),
            (vs[5], vs[4], vs[3]),
            (vs[0], vs[3], vs[4], vs[1]),
            (vs[0], vs[2], vs[5], vs[3]),
            (vs[1], vs[4], vs[5], vs[2]),
        ]
        faces = []
        for q in quads:
            faces.append(self.bm.faces.new(q))
        self._paint_faces(faces, rgb, alpha)

    def ground_to_zero(self):
        if not self.bm.verts:
            return
        min_z = min(v.co.z for v in self.bm.verts)
        bmesh.ops.translate(self.bm, vec=(0.0, 0.0, -min_z), verts=self.bm.verts)

    def export_glb(self, out_dir: str):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()

        if mesh.color_attributes:
            mesh.color_attributes.active_color_index = 0
            mesh.color_attributes.render_color_index = 0

        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)

        # Ensure vertex color passes into glTF cleanly without needing textures.
        mat = bpy.data.materials.new(name=f"mat_{self.name}")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        vcol = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Col"
        if bsdf is not None:
            mat.node_tree.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
        obj.data.materials.append(mat)

        out_path = os.path.join(out_dir, f"{self.name}.glb")
        bpy.ops.export_scene.gltf(
            filepath=out_path,
            export_format='GLB',
            use_selection=True,
            export_yup=True,
            export_apply=True,
            export_normals=True,
            export_vertex_color='ACTIVE',
            export_active_vertex_color_when_no_material=True,
            export_materials='EXPORT',
        )
        tris = sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)
        size_kb = os.path.getsize(out_path) / 1024.0
        print(f"EXPORTED {self.name}.glb  tris={tris:4d}  size={size_kb:5.1f} KB")
        return tris


# ---------------------------------------------------------------------------
# 25 Brutalist Dieselpunk Buildings (docs/concepts/05-key-buildings-sheet.jpg)
# ---------------------------------------------------------------------------

def build_boiler():
    b = MeshBuilder("bld_boiler")
    # Heavy foundation plinth
    b.box((0, 0, 0.25), (3.8, 3.8, 0.50), C_CONC_DARK, MAT_CONC, bevel=0.06)
    # Main iron-banded boiler hall + brutalist corner buttresses & parapet coping
    b.box((0, -0.1, 1.85), (3.4, 3.0, 2.7), C_CONC, MAT_CONC, bevel=0.12)
    b.box((0, -0.1, 3.35), (3.24, 2.84, 0.45), C_STEEL, MAT_STEEL, bevel=0.06)
    b.box((0, -0.1, 3.62), (3.32, 2.92, 0.14), C_CONC_DARK, MAT_CONC)
    for bx in (-1.62, 1.62):
        for by in (-1.42, 1.22):
            b.box((bx, by, 1.15), (0.38, 0.42, 1.9), C_CONC_DARK, MAT_CONC, bevel=0.04)
    # External steel reinforcement ribs
    for x in (-1.35, -0.45, 0.45, 1.35):
        b.box((x, -0.1, 1.85), (0.18, 3.22, 2.72), C_STEEL, MAT_STEEL)
    # Twin tapering cylindrical smokestacks with rim flanges
    for x in (-0.85, 0.85):
        b.cyl((x, 0.72, 5.1), 0.56, 0.42, 4.1, 12, C_STEEL_LIGHT, MAT_STEEL)
        b.cyl((x, 0.72, 7.05), 0.52, 0.52, 0.24, 12, C_STEEL, MAT_STEEL)
        b.cyl((x, 0.72, 3.7), 0.64, 0.64, 0.22, 12, C_STEEL, MAT_STEEL)
    # Glowing lower furnace grates (front & back)
    for y in (-1.66, 1.46):
        b.box((0, y, 1.15), (1.95, 0.14, 0.95), C_AMBER, MAT_WINDOW)
        for gx in (-0.65, -0.22, 0.22, 0.65):
            b.box((gx, y - (0.06 if y < 0 else -0.06), 1.15), (0.08, 0.08, 0.98), C_STEEL, MAT_STEEL)
    # Heavy side feed manifold pipes + fluid indicator collars
    for x in (-1.8, 1.8):
        b.cyl((x, 0.1, 1.4), 0.26, 0.26, 2.4, 8, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi / 2, 0, 0))
        b.cyl((x, -0.4, 1.4), 0.31, 0.31, 0.22, 8, C_AMBER, MAT_FLUID, rot=(math.pi / 2, 0, 0))
    return b


def build_expedition_core():
    b = MeshBuilder("bld_expedition_core")
    b.box((0, 0, 0.3), (4.2, 4.2, 0.6), C_CONC_DARK, MAT_CONC, bevel=0.08)
    b.cyl((0, 0, 2.1), 2.1, 1.85, 3.0, 8, C_CONC, MAT_CONC)
    b.cyl((0, 0, 3.95), 1.45, 1.25, 0.9, 8, C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((0, 0, 4.75), 0.45, 0.38, 1.2, 10, C_STEEL, MAT_STEEL)
    # Command windows around upper octagon
    for i in range(4):
        ang = i * (math.pi / 2) + math.pi / 4
        b.box((math.cos(ang) * 1.48, math.sin(ang) * 1.48, 3.0), (0.95, 0.18, 0.55), C_WARM_WIN, MAT_WINDOW, rot=(0, 0, ang + math.pi / 2))
    # Rear reinforced entry hatch & beacon
    b.box((0, -1.95, 1.2), (1.4, 0.5, 1.4), C_STEEL, MAT_STEEL, bevel=0.05)
    b.box((0, -2.22, 1.35), (0.9, 0.08, 0.55), C_AMBER, MAT_WINDOW)
    b.cyl((0, 0, 5.45), 0.20, 0.18, 0.25, 8, C_AMBER, MAT_FLUID)
    return b


def build_oil_well():
    b = MeshBuilder("bld_oil_well")
    b.box((0, 0, 0.22), (3.1, 3.1, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.06)
    # 4-leg tapered steel truss derrick tower
    leg_offs = [(-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85)]
    for lx, ly in leg_offs:
        rx = -0.11 if ly > 0 else 0.11
        ry = 0.11 if lx > 0 else -0.11
        b.box((lx * 0.78, ly * 0.78, 3.15), (0.20, 0.20, 5.5), C_STEEL, MAT_STEEL, rot=(rx, ry, 0))
    # Cross tiers
    for z, s in ((1.8, 1.55), (3.4, 1.22), (5.0, 0.88)):
        b.box((0, -s * 0.5, z), (s, 0.14, 0.14), C_STEEL_LIGHT, MAT_STEEL)
        b.box((0, s * 0.5, z), (s, 0.14, 0.14), C_STEEL_LIGHT, MAT_STEEL)
        b.box((-s * 0.5, 0, z), (0.14, s, 0.14), C_STEEL_LIGHT, MAT_STEEL)
        b.box((s * 0.5, 0, z), (0.14, s, 0.14), C_STEEL_LIGHT, MAT_STEEL)
    # Top crown block + walking-beam pumpjack head
    b.box((0, 0, 5.9), (1.1, 1.1, 0.38), C_STEEL, MAT_STEEL, bevel=0.04)
    b.box((0.2, 0, 6.25), (2.2, 0.36, 0.32), C_RUST, MAT_STEEL, rot=(0, -0.18, 0))
    b.cyl((0.95, 0, 1.0), 0.55, 0.55, 1.3, 10, C_RUST_DARK, MAT_STEEL)
    b.cyl((0.95, 0, 1.0), 0.59, 0.59, 0.20, 10, C_AMBER, MAT_FLUID)
    return b


def build_refinery():
    b = MeshBuilder("bld_refinery")
    b.box((0, 0, 0.22), (4.3, 3.3, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.06)
    # 3 stepped cylindrical distillation towers with flanged rings
    towers = [(-1.3, 0.45, 0.55, 4.4), (-0.1, 0.35, 0.68, 5.8), (1.1, 0.50, 0.48, 3.9)]
    for tx, ty, r, h in towers:
        b.cyl((tx, ty, 0.44 + h * 0.5), r, r * 0.92, h, 12, C_STEEL_LIGHT, MAT_STEEL)
        for rz in (1.4, 2.7, 4.0):
            if rz < h + 0.2:
                b.cyl((tx, ty, rz), r + 0.08, r + 0.08, 0.18, 12, C_STEEL, MAT_STEEL)
    # Overhead connecting pipes
    b.cyl((-0.7, 0.4, 4.2), 0.18, 0.18, 1.4, 8, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.cyl((0.5, 0.4, 3.6), 0.18, 0.18, 1.4, 8, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    # Horizontal condenser tank + control shack
    b.cyl((0.55, -0.95, 1.35), 0.56, 0.56, 2.2, 10, C_RUST, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.cyl((0.55, -0.95, 1.35), 0.60, 0.60, 0.26, 10, C_AMBER, MAT_FLUID, rot=(0, math.pi / 2, 0))
    b.box((-1.35, -0.95, 1.1), (1.35, 1.05, 1.5), C_CONC, MAT_CONC, bevel=0.06)
    b.box((-1.35, -1.5, 1.25), (0.9, 0.08, 0.42), C_WARM_WIN, MAT_WINDOW)
    return b


def build_pipe():
    b = MeshBuilder("bld_pipe")
    # Steel H-frame support gantry
    for x in (-0.42, 0.42):
        b.box((x, 0, 0.58), (0.20, 1.15, 1.16), C_STEEL, MAT_STEEL)
    b.box((0, 0, 1.25), (1.15, 0.85, 0.85), C_STEEL_LIGHT, MAT_STEEL, bevel=0.05)
    b.cyl((0, 0, 1.25), 0.46, 0.46, 1.2, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.cyl((0, 0, 1.25), 0.53, 0.53, 0.22, 10, C_AMBER, MAT_FLUID, rot=(0, math.pi / 2, 0))
    return b


def build_heated_pipe():
    b = MeshBuilder("bld_heated_pipe")
    for x in (-0.45, 0.45):
        b.box((x, 0, 0.60), (0.24, 1.28, 1.20), C_CONC_DARK, MAT_CONC)
    b.cyl((0, 0, 1.25), 0.54, 0.54, 1.25, 10, C_RUST, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.box((0, 0, 1.72), (1.1, 0.42, 0.16), C_AMBER, MAT_WINDOW)
    b.cyl((0, 0, 1.25), 0.59, 0.59, 0.22, 10, C_AMBER, MAT_FLUID, rot=(0, math.pi / 2, 0))
    return b


def build_valve():
    b = MeshBuilder("bld_valve")
    b.box((0, 0, 0.22), (1.85, 1.85, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.06)
    b.box((0, 0, 1.05), (1.25, 1.25, 1.3), C_CONC, MAT_CONC, bevel=0.07)
    # Flanged pipe tee
    b.cyl((0, 0, 1.25), 0.42, 0.42, 1.8, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(0, math.pi / 2, 0))
    # Upright circular steel handwheel
    b.cyl((0, -0.68, 1.85), 0.12, 0.12, 0.72, 8, C_STEEL, MAT_STEEL)
    b.cyl((0, -0.68, 2.25), 0.52, 0.52, 0.12, 12, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi / 2, 0, 0))
    # Tall status indicator beacon
    b.cyl((0, 0.25, 2.1), 0.14, 0.14, 0.9, 8, C_STEEL, MAT_STEEL)
    b.sphere((0, 0.25, 2.75), 0.34, 10, 8, C_AMBER, MAT_FLUID)
    return b


def build_reserve_tank():
    b = MeshBuilder("bld_reserve_tank")
    b.box((0, 0, 0.20), (3.4, 3.2, 0.40), C_CONC_DARK, MAT_CONC, bevel=0.05)
    # Bund curb walls
    b.box((0, -1.5, 0.52), (3.4, 0.22, 0.52), C_CONC, MAT_CONC)
    b.box((0, 1.5, 0.52), (3.4, 0.22, 0.52), C_CONC, MAT_CONC)
    # Twin horizontal cylindrical tanks with domes & level bands
    for ty in (-0.72, 0.72):
        b.cyl((0, ty, 1.72), 0.76, 0.76, 2.6, 12, C_STEEL_LIGHT, MAT_STEEL, rot=(0, math.pi / 2, 0))
        for sx in (-1.3, 1.3):
            b.sphere((sx, ty, 1.72), 0.74, 10, 8, C_STEEL_LIGHT, MAT_STEEL, scale=(0.45, 1.0, 1.0))
        for sx in (-0.75, 0.75):
            b.cyl((sx, ty, 1.72), 0.80, 0.80, 0.16, 12, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
        b.cyl((0, ty, 1.72), 0.81, 0.81, 0.30, 12, C_AMBER, MAT_FLUID, rot=(0, math.pi / 2, 0))
        # Cradle legs
        for sx in (-0.9, 0.9):
            b.box((sx, ty, 0.82), (0.28, 1.05, 0.95), C_CONC_DARK, MAT_CONC)
    return b


def build_housing():
    b = MeshBuilder("bld_housing")
    b.box((0, 0, 0.22), (4.2, 2.9, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0, 2.25), (3.95, 2.55, 3.8), C_CONC, MAT_CONC, bevel=0.08)
    # Protruding brutalist balcony slabs
    for z in (1.35, 2.35, 3.35):
        b.box((0, -1.35, z), (3.8, 0.32, 0.14), C_CONC_LIGHT, MAT_CONC)
        b.box((0, 1.35, z), (3.8, 0.32, 0.14), C_CONC_LIGHT, MAT_CONC)
    # Recessed warm apartment window rows
    for z in (1.72, 2.72, 3.68):
        for wx in (-1.25, 0.0, 1.25):
            b.box((wx, -1.30, z), (0.85, 0.08, 0.42), C_WARM_WIN, MAT_WINDOW)
            b.box((wx, 1.30, z), (0.85, 0.08, 0.42), C_WARM_WIN, MAT_WINDOW)
    # Roof stairwell penthouse & vents
    b.box((1.05, 0.35, 4.48), (1.3, 1.1, 0.85), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.cyl((-1.2, 0.6, 4.55), 0.16, 0.14, 0.95, 8, C_STEEL, MAT_STEEL)
    b.cyl((-0.8, 0.6, 4.45), 0.14, 0.14, 0.72, 8, C_STEEL, MAT_STEEL)
    return b


def build_greenhouse():
    b = MeshBuilder("bld_greenhouse")
    b.box((0, 0, 0.20), (4.1, 3.2, 0.40), C_CONC_DARK, MAT_CONC, bevel=0.05)
    # Buttressed concrete dwarf walls
    b.box((0, -1.35, 0.78), (3.95, 0.42, 0.85), C_CONC, MAT_CONC, bevel=0.04)
    b.box((0, 1.35, 0.78), (3.95, 0.42, 0.85), C_CONC, MAT_CONC, bevel=0.04)
    # Arched barrel vault glass shell (warm interior grow glow)
    b.cyl((0, 0, 1.05), 1.38, 1.38, 3.65, 14, C_GLASS_GREEN, MAT_WINDOW, rot=(0, math.pi / 2, 0))
    # Heavy steel structural ribs over barrel vault
    for rx in (-1.75, -0.88, 0.0, 0.88, 1.75):
        b.cyl((rx, 0, 1.05), 1.46, 1.46, 0.18, 14, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    # Entry frame & twin steam vents
    b.box((1.95, 0, 1.1), (0.35, 1.25, 1.45), C_CONC_LIGHT, MAT_CONC, bevel=0.04)
    b.box((2.15, 0, 1.0), (0.08, 0.72, 0.95), C_STEEL, MAT_STEEL)
    for vx in (-0.9, 0.9):
        b.cyl((vx, 0, 2.62), 0.22, 0.22, 0.55, 8, C_STEEL_LIGHT, MAT_STEEL)
    return b


def build_canteen():
    b = MeshBuilder("bld_canteen")
    b.box((0, 0, 0.18), (3.5, 2.9, 0.36), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0, 1.35), (3.25, 2.55, 2.1), C_CONC, MAT_CONC, bevel=0.08)
    # Slight pitched corrugated steel roof
    b.wedge((0, 0, 2.62), (3.45, 2.75, 0.55), C_STEEL_LIGHT, MAT_STEEL, rot=(0, 0, math.pi / 2))
    # Kitchen chimney + glowing serving windows + awning
    b.cyl((1.05, 0.85, 3.25), 0.28, 0.24, 1.65, 10, C_STEEL, MAT_STEEL)
    b.box((0, -1.32, 1.25), (2.25, 0.10, 0.58), C_WARM_WIN, MAT_WINDOW)
    b.box((0, -1.52, 1.68), (2.5, 0.45, 0.12), C_STEEL, MAT_STEEL)
    return b


def build_steel_foundry():
    b = MeshBuilder("bld_steel_foundry")
    b.box((0, 0, 0.24), (4.5, 3.7, 0.48), C_CONC_DARK, MAT_CONC, bevel=0.06)
    b.box((0, 0, 1.75), (4.15, 3.25, 2.65), C_CONC_DARK, MAT_CONC, bevel=0.10)
    # Sawtooth roof ridges
    for rx in (-1.2, 0.0, 1.2):
        b.wedge((rx, 0, 3.45), (1.18, 3.25, 0.88), C_STEEL_LIGHT, MAT_STEEL)
    # Tall blast furnace stack + glowing molten doorway
    b.cyl((1.45, 1.05, 4.4), 0.58, 0.42, 4.6, 12, C_RUST_DARK, MAT_STEEL)
    b.cyl((1.45, 1.05, 6.65), 0.54, 0.54, 0.25, 12, C_STEEL, MAT_STEEL)
    b.box((-0.4, -1.68, 1.15), (1.8, 0.14, 1.15), C_ORANGE_FIRE, MAT_WINDOW)
    return b


def build_snowplow_garage():
    b = MeshBuilder("bld_snowplow_garage")
    b.box((0, 0, 0.18), (4.3, 3.5, 0.36), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0.1, 1.65), (4.0, 3.0, 2.7), C_CONC, MAT_CONC, bevel=0.09)
    b.box((0, 0.1, 3.12), (4.2, 3.2, 0.32), C_STEEL, MAT_STEEL, bevel=0.04)
    # Dual heavy steel garage doors + overhead warm floodlight bar
    for bx in (-1.0, 1.0):
        b.box((bx, -1.42, 1.15), (1.45, 0.16, 1.75), C_STEEL_LIGHT, MAT_STEEL)
    b.box((0, -1.52, 2.38), (3.1, 0.18, 0.24), C_WARM_WIN, MAT_WINDOW)
    # Fuel drum rack on side
    for dy in (-0.6, 0.0, 0.6):
        b.cyl((2.05, dy, 0.62), 0.22, 0.22, 0.72, 8, C_RUST, MAT_STEEL)
    return b


def build_chemical_plant():
    b = MeshBuilder("bld_chemical_plant")
    b.box((0, 0, 0.22), (4.2, 3.4, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.06)
    # Twin cyan pressurized spheres
    b.sphere((-1.0, -0.35, 1.85), 0.88, 12, 10, C_CYAN, MAT_FLUID)
    b.sphere((0.75, -0.35, 1.65), 0.72, 12, 10, C_TEAL, MAT_STEEL)
    b.cyl((0.75, -0.35, 1.65), 0.76, 0.76, 0.22, 12, C_CYAN, MAT_BEACON)
    # Rear scrubbing tower + steel catwalk
    b.cyl((1.2, 0.85, 3.0), 0.52, 0.44, 5.1, 12, C_STEEL_LIGHT, MAT_STEEL)
    b.box((-0.4, 0.85, 1.6), (2.2, 1.15, 2.4), C_CONC, MAT_CONC, bevel=0.06)
    b.box((0.0, -0.35, 2.75), (2.8, 0.42, 0.14), C_STEEL, MAT_STEEL)
    return b


def build_additive_refinery():
    b = MeshBuilder("bld_additive_refinery")
    b.box((0, 0, 0.22), (4.4, 3.4, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.06)
    # Tall cyan cracking column
    b.cyl((-1.15, 0.25, 3.2), 0.62, 0.48, 5.6, 12, C_TEAL, MAT_STEEL)
    for rz in (1.8, 3.4, 5.0):
        b.cyl((-1.15, 0.25, rz), 0.68, 0.68, 0.22, 12, C_CYAN, MAT_BEACON)
    # Twin horizontal additive blending cylinders
    for ty in (-0.85, 0.85):
        b.cyl((0.85, ty, 1.65), 0.56, 0.56, 2.2, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(0, math.pi / 2, 0))
        b.cyl((0.85, ty, 1.65), 0.61, 0.61, 0.34, 10, C_CYAN, MAT_BEACON, rot=(0, math.pi / 2, 0))
    b.box((0.85, -1.55, 2.1), (1.8, 0.12, 0.45), C_CYAN, MAT_WINDOW)
    return b


def build_hospital():
    """Geneva-compliant industrial medical shelter: amber/white geometric emblem on dark steel plate (NO Red Cross!)."""
    b = MeshBuilder("bld_hospital")
    b.box((0, 0, 0.20), (3.95, 3.3, 0.40), C_CONC_DARK, MAT_CONC, bevel=0.05)
    # Stepped 2-wing brutalist block
    b.box((-0.65, 0.15, 1.95), (2.45, 2.65, 3.2), C_CONC_LIGHT, MAT_CONC, bevel=0.08)
    b.box((1.05, 0.15, 1.48), (1.45, 2.45, 2.25), C_CONC_LIGHT, MAT_CONC, bevel=0.08)
    # Covered ambulance portico
    b.box((1.05, -1.35, 1.15), (1.25, 0.65, 0.22), C_CONC, MAT_CONC)
    # Warm ward windows
    for z in (1.35, 2.45):
        b.box((-0.65, -1.20, z), (1.85, 0.08, 0.42), C_WARM_WIN, MAT_WINDOW)
    # Dark steel roof emblem plate + original amber/white industrial plus/chevron (NO Red Cross!)
    b.box((-0.65, 0.15, 3.65), (1.65, 1.65, 0.18), C_STEEL, MAT_STEEL)
    b.box((-0.65, 0.15, 3.78), (1.15, 0.34, 0.10), C_AMBER, MAT_BEACON)
    b.box((-0.65, 0.15, 3.78), (0.34, 1.15, 0.10), C_AMBER, MAT_BEACON)
    return b


def build_radar():
    """Octagonal bunker base + tapered lattice tower (rotating dish is separate part_radar_dish.glb)."""
    b = MeshBuilder("bld_radar")
    b.cyl((0, 0, 0.72), 1.65, 1.45, 1.44, 8, C_CONC, MAT_CONC)
    b.box((0, -1.48, 0.62), (0.72, 0.16, 0.95), C_STEEL, MAT_STEEL)
    # 4-leg tapered lattice mast
    for lx, ly in [(-0.72, -0.72), (0.72, -0.72), (0.72, 0.72), (-0.72, 0.72)]:
        rx = -0.075 if ly > 0 else 0.075
        ry = 0.075 if lx > 0 else -0.075
        b.box((lx * 0.72, ly * 0.72, 3.85), (0.16, 0.16, 5.1), C_STEEL_LIGHT, MAT_STEEL, rot=(rx, ry, 0))
    for z, s in ((2.6, 1.25), (4.2, 0.98), (5.8, 0.74)):
        b.box((0, -s * 0.5, z), (s, 0.12, 0.12), C_STEEL, MAT_STEEL)
        b.box((0, s * 0.5, z), (s, 0.12, 0.12), C_STEEL, MAT_STEEL)
        b.box((-s * 0.5, 0, z), (0.12, s, 0.12), C_STEEL, MAT_STEEL)
        b.box((s * 0.5, 0, z), (0.12, s, 0.12), C_STEEL, MAT_STEEL)
    # Upper gallery collar
    b.cyl((0, 0, 6.42), 0.95, 0.95, 0.28, 8, C_STEEL, MAT_STEEL)
    b.cyl((0, 0, 6.72), 0.24, 0.24, 0.55, 8, C_STEEL_LIGHT, MAT_STEEL)
    return b


def build_tech_school():
    b = MeshBuilder("bld_tech_school")
    b.box((0, 0, 0.18), (3.9, 2.9, 0.36), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0, 1.7), (3.65, 2.55, 2.7), C_CONC, MAT_CONC, bevel=0.08)
    for rx in (-0.95, 0.45):
        b.wedge((rx, 0, 3.35), (1.35, 2.4, 0.65), C_STEEL_LIGHT, MAT_STEEL)
    b.box((0, -1.32, 1.85), (2.75, 0.08, 0.55), C_CYAN, MAT_FLUID)
    b.cyl((1.35, 0.75, 4.1), 0.08, 0.05, 1.9, 6, C_STEEL_LIGHT, MAT_STEEL)
    return b


def build_driving_center():
    b = MeshBuilder("bld_driving_center")
    b.box((0, 0, 0.18), (4.1, 3.1, 0.36), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0.1, 1.48), (3.8, 2.65, 2.3), C_CONC, MAT_CONC, bevel=0.08)
    b.box((0, -1.26, 1.05), (2.8, 0.14, 1.5), C_STEEL_LIGHT, MAT_STEEL)
    b.box((0, -1.36, 2.15), (2.9, 0.16, 0.25), C_WARM_WIN, MAT_WINDOW)
    # Exterior hoist gantry
    for gx in (-1.5, 1.5):
        b.box((gx, -1.4, 1.55), (0.16, 0.16, 2.6), C_RUST, MAT_STEEL)
    b.box((0, -1.4, 2.85), (3.2, 0.22, 0.22), C_RUST, MAT_STEEL)
    return b


def build_bunker():
    b = MeshBuilder("bld_bunker")
    b.box((0, 0, 0.18), (3.1, 3.1, 0.36), C_CONC_DARK, MAT_CONC, bevel=0.05)
    # Sloped heavy pillbox
    b.cyl((0, 0, 1.05), 1.68, 1.38, 1.55, 8, C_CONC, MAT_CONC)
    b.cyl((0, 0, 1.95), 1.42, 1.28, 0.32, 8, C_CONC_DARK, MAT_CONC)
    # Firing embrasure slit with warm interior flash
    b.box((0, -1.48, 1.25), (1.75, 0.18, 0.32), C_AMBER, MAT_WINDOW)
    # Perimeter sandbag stacks
    for sx in (-1.2, -0.4, 0.4, 1.2):
        b.box((sx, -1.68, 0.42), (0.72, 0.38, 0.44), C_SANDBAG, MAT_CONC, bevel=0.07)
    # Ammo crate & antennas
    b.box((1.35, 0.9, 0.45), (0.65, 0.52, 0.48), C_OLIVE, MAT_STEEL)
    b.cyl((-0.7, 0.7, 2.65), 0.04, 0.02, 1.25, 6, C_STEEL_LIGHT, MAT_STEEL)
    return b


def build_barracks():
    b = MeshBuilder("bld_barracks")
    b.box((0, 0, 0.20), (4.1, 3.1, 0.40), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0.08, 1.58), (3.85, 2.75, 2.45), C_OLIVE, MAT_CONC, bevel=0.09)
    # Guardhouse + radio mast + sandbag wall
    b.box((-1.35, -1.2, 2.85), (1.05, 0.95, 1.2), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.cyl((1.55, 0.85, 4.3), 0.08, 0.05, 3.2, 6, C_STEEL_LIGHT, MAT_STEEL)
    b.box((0.2, -1.32, 1.28), (2.25, 0.10, 0.42), C_WARM_WIN, MAT_WINDOW)
    b.box((0, -1.62, 0.42), (3.2, 0.36, 0.48), C_SANDBAG, MAT_CONC, bevel=0.07)
    return b


def build_militia_armory():
    b = MeshBuilder("bld_militia_armory")
    b.box((0, 0, 0.18), (3.5, 2.7, 0.36), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0, 1.48), (3.25, 2.45, 2.3), C_CONC_DARK, MAT_CONC, bevel=0.08)
    b.box((0, 0, 2.72), (3.45, 2.65, 0.30), C_STEEL, MAT_STEEL)
    # Crimson readiness stripe (always visible emblem)
    b.box((0, -1.26, 2.05), (2.85, 0.12, 0.28), C_RED, MAT_BEACON)
    b.box((0, -1.25, 0.95), (1.4, 0.12, 1.2), C_STEEL_LIGHT, MAT_STEEL)
    return b


def build_ammo_factory():
    b = MeshBuilder("bld_ammo_factory")
    b.box((0, 0, 0.22), (4.3, 3.3, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0, 0, 1.65), (3.75, 2.75, 2.55), C_CONC, MAT_CONC, bevel=0.09)
    # Protective concrete blast berms
    b.box((-2.02, 0, 1.05), (0.34, 3.05, 1.65), C_CONC_DARK, MAT_CONC, bevel=0.04)
    b.box((2.02, 0, 1.05), (0.34, 3.05, 1.65), C_CONC_DARK, MAT_CONC, bevel=0.04)
    # Tall exhaust stack + orange warning strip
    b.cyl((1.15, 0.85, 4.2), 0.42, 0.32, 3.8, 10, C_STEEL, MAT_STEEL)
    b.box((-0.3, -1.42, 1.25), (2.1, 0.12, 0.65), C_AMBER, MAT_WINDOW)
    return b


def build_dual_factory():
    """Iconic sawtooth factory + exterior overhead gantry crane (docs/concepts/05-key-buildings-sheet.jpg)."""
    b = MeshBuilder("bld_dual_factory")
    b.box((0, 0, 0.22), (4.7, 3.7, 0.44), C_CONC_DARK, MAT_CONC, bevel=0.05)
    b.box((0.25, 0.1, 1.68), (3.95, 3.15, 2.6), C_CONC, MAT_CONC, bevel=0.08)
    # 3-bay sawtooth industrial roof
    for rx in (-0.85, 0.25, 1.35):
        b.wedge((rx, 0.1, 3.35), (1.08, 3.15, 0.82), C_STEEL_LIGHT, MAT_STEEL)
    # Tall rear masonry chimney
    b.cyl((1.75, 1.15, 4.25), 0.50, 0.36, 4.5, 12, C_RUST_DARK, MAT_CONC)
    # Exterior steel overhead gantry crane along left side
    for gy in (-1.45, 1.55):
        b.box((-2.02, gy, 2.35), (0.22, 0.22, 4.2), C_STEEL, MAT_STEEL)
    b.box((-1.55, 0.05, 4.42), (1.2, 3.35, 0.28), C_STEEL_LIGHT, MAT_STEEL)
    # Twin open glowing assembly bays
    for bx in (-0.45, 1.05):
        b.box((bx, -1.52, 1.05), (1.15, 0.14, 1.45), C_WARM_WIN, MAT_WINDOW)
    # Mode indicator bar (Amber civil <-> Cyan/Red military)
    b.box((0.25, -1.56, 2.35), (3.1, 0.14, 0.26), C_AMBER, MAT_FLUID)
    return b


def build_ruined():
    b = MeshBuilder("bld_ruined")
    b.box((0, 0, 0.18), (3.4, 2.9, 0.36), C_RUBBLE, MAT_CONC)
    # Jagged broken concrete wall stubs
    b.box((-1.15, 0.72, 1.15), (0.48, 1.35, 1.95), C_CONC_DARK, MAT_CONC, rot=(0.08, -0.06, 0.05))
    b.box((-0.65, 1.12, 0.92), (1.35, 0.42, 1.55), C_CONC, MAT_CONC, rot=(-0.05, 0.08, 0.0))
    # Tilted collapsed roof slab + rubble mound
    b.box((0.55, -0.35, 0.62), (1.85, 1.45, 0.36), C_CONC_LIGHT, MAT_CONC, rot=(0.24, -0.32, 0.2))
    for rx, ry, rs in [(-0.4, -0.8, 0.65), (1.1, 0.75, 0.78), (0.2, 0.35, 0.55), (-1.2, -0.5, 0.50)]:
        b.box((rx, ry, 0.36), (rs, rs * 0.85, rs * 0.6), C_RUBBLE, MAT_CONC, rot=(0.2, 0.3, rx))
    # Exposed rebar/steel girder spikes
    for gx, gy in [(-1.05, 0.85), (-0.7, 1.15), (0.95, 0.65)]:
        b.cyl((gx, gy, 1.65), 0.04, 0.03, 1.35, 5, C_RUST_DARK, MAT_STEEL, rot=(0.18, -0.22, 0))
    return b


# ---------------------------------------------------------------------------
# 4 Vehicles + 6 Articulated/FX Parts (facing +X in Blender -> +X in Godot)
# ---------------------------------------------------------------------------

def build_snowplow():
    b = MeshBuilder("veh_snowplow")
    # Twin heavy caterpillar track pods
    for ty in (-0.82, 0.82):
        b.box((-0.1, ty, 0.46), (2.35, 0.48, 0.68), C_STEEL, MAT_STEEL, bevel=0.08)
    # Armored engine hood & raised cab
    b.box((0.35, 0, 0.92), (1.55, 1.35, 0.78), C_OCHRE, MAT_STEEL, bevel=0.06)
    b.box((-0.55, 0, 1.38), (1.15, 1.38, 1.05), C_STEEL_LIGHT, MAT_STEEL, bevel=0.08)
    # Twin warm headlights + exhaust stack
    for hy in (-0.48, 0.48):
        b.box((1.16, hy, 1.08), (0.12, 0.24, 0.22), C_WARM_WIN, MAT_WINDOW)
    b.cyl((0.45, 0.72, 1.55), 0.10, 0.09, 0.95, 8, C_STEEL, MAT_STEEL)
    # Massive curved front V-blade snowplow
    b.box((1.42, -0.58, 0.62), (0.36, 1.25, 1.02), C_STEEL_LIGHT, MAT_STEEL, rot=(0, -0.18, -0.34), bevel=0.04)
    b.box((1.42, 0.58, 0.62), (0.36, 1.25, 1.02), C_STEEL_LIGHT, MAT_STEEL, rot=(0, -0.18, 0.34), bevel=0.04)
    return b


def build_halftrack():
    b = MeshBuilder("veh_halftrack")
    # Front wheels + rear track pods
    for wy in (-0.84, 0.84):
        b.cyl((0.95, wy, 0.42), 0.42, 0.42, 0.32, 10, C_STEEL, MAT_STEEL, rot=(math.pi / 2, 0, 0))
        b.box((-0.65, wy, 0.42), (1.65, 0.42, 0.60), C_STEEL, MAT_STEEL, bevel=0.06)
    # Sloped armored hull & cab
    b.box((0.0, 0, 0.92), (2.75, 1.48, 0.72), C_CONC, MAT_STEEL, bevel=0.07)
    b.box((0.65, 0, 1.38), (1.05, 1.35, 0.65), C_STEEL_LIGHT, MAT_STEEL, bevel=0.06)
    # Turret ring collar (separate part_halftrack_turret.glb pivots at z=1.55)
    b.cyl((-0.42, 0, 1.42), 0.58, 0.54, 0.28, 12, C_STEEL, MAT_STEEL)
    # Twin warm headlights + additive indicator band
    for hy in (-0.48, 0.48):
        b.box((1.42, hy, 0.96), (0.10, 0.22, 0.18), C_WARM_WIN, MAT_WINDOW)
    b.box((-1.38, 0, 1.02), (0.10, 0.95, 0.18), C_CYAN, MAT_FLUID)
    return b


def build_rubble_tractor():
    b = MeshBuilder("veh_rubble_tractor")
    for ty in (-0.86, 0.86):
        b.box((-0.05, ty, 0.46), (2.25, 0.50, 0.70), C_STEEL, MAT_STEEL, bevel=0.07)
    b.box((0.25, 0, 0.95), (1.35, 1.28, 0.82), C_OCHRE, MAT_STEEL, bevel=0.06)
    # Steel roll-cage cab
    for cx, cy in [(-0.92, -0.58), (-0.92, 0.58), (-0.12, -0.58), (-0.12, 0.58)]:
        b.box((cx, cy, 1.48), (0.10, 0.10, 1.15), C_STEEL, MAT_STEEL)
    b.box((-0.52, 0, 2.02), (0.98, 1.30, 0.12), C_OCHRE, MAT_STEEL)
    # Heavy front toothed dozer blade
    b.box((1.45, 0, 0.62), (0.32, 2.55, 1.08), C_STEEL_LIGHT, MAT_STEEL, rot=(0, -0.15, 0), bevel=0.04)
    # Rear ripper claw
    b.box((-1.35, 0, 0.55), (0.48, 0.24, 0.65), C_STEEL, MAT_STEEL, rot=(0, 0.45, 0))
    b.sphere((-0.52, 0, 2.22), 0.16, 8, 6, C_AMBER, MAT_BEACON)
    return b


def build_nomad_raider():
    b = MeshBuilder("veh_nomad_raider")
    for wy in (-0.78, 0.78):
        b.cyl((0.88, wy, 0.38), 0.38, 0.38, 0.28, 10, C_RUST_DARK, MAT_STEEL, rot=(math.pi / 2, 0, 0))
        b.box((-0.58, wy, 0.38), (1.45, 0.38, 0.55), C_RUST_DARK, MAT_STEEL, bevel=0.05)
    # Welded rusted hull
    b.box((0.0, 0, 0.85), (2.45, 1.38, 0.68), C_RUST, MAT_STEEL, bevel=0.05)
    b.box((0.45, 0, 1.28), (0.95, 1.22, 0.55), C_RUST_DARK, MAT_STEEL, bevel=0.04)
    # Serrated steel ram bumper
    b.box((1.36, 0, 0.55), (0.32, 1.75, 0.52), C_STEEL, MAT_STEEL, rot=(0, 0.22, 0))
    # Bright aggressive yellow twin headlights (always-on beacon signature!)
    for hy in (-0.52, 0.52):
        b.sphere((1.28, hy, 0.96), 0.16, 8, 6, C_YELLOW_RAIDER, MAT_BEACON)
    return b


def build_part_radar_dish():
    b = MeshBuilder("part_radar_dish")
    b.box((0, 0, 0.22), (0.45, 0.45, 0.44), C_STEEL, MAT_STEEL)
    # Tilted parabolic dish built from stepped rings
    b.cyl((0.18, 0, 0.88), 0.45, 1.45, 0.48, 14, C_CONC_LIGHT, MAT_STEEL, rot=(0, 1.15, 0))
    # Feed horn boom + tip beacon
    b.cyl((0.95, 0, 1.22), 0.05, 0.05, 1.35, 6, C_STEEL, MAT_STEEL, rot=(0, 1.15, 0))
    b.sphere((1.55, 0, 1.48), 0.14, 8, 6, C_CYAN, MAT_BEACON)
    return b


def build_part_halftrack_turret():
    b = MeshBuilder("part_halftrack_turret")
    b.cyl((0, 0, 0.28), 0.62, 0.50, 0.56, 8, C_STEEL_LIGHT, MAT_STEEL)
    b.cyl((0.95, 0, 0.34), 0.10, 0.08, 1.65, 8, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.box((-0.15, 0, 0.62), (0.34, 0.34, 0.16), C_CYAN, MAT_FLUID)
    return b


def build_part_raider_turret():
    b = MeshBuilder("part_raider_turret")
    b.box((-0.05, 0, 0.26), (0.78, 0.85, 0.48), C_RUST, MAT_STEEL, bevel=0.04)
    b.cyl((0.75, 0, 0.30), 0.09, 0.07, 1.25, 8, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    return b


def build_part_pipe_segment():
    """Unit-length X=[-0.5..+0.5] cylindrical flanged pipe with slim industrial pressure gauge collar."""
    b = MeshBuilder("part_pipe_segment")
    b.cyl((0, 0, 0), 0.22, 0.22, 1.0, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(0, math.pi / 2, 0))
    for fx in (-0.46, -0.09, 0.09, 0.46):
        b.cyl((fx, 0, 0), 0.30, 0.30, 0.06, 10, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.cyl((0, 0, 0), 0.27, 0.27, 0.10, 10, C_AMBER, MAT_FLUID, rot=(0, math.pi / 2, 0))
    return b


def build_part_fire_plume():
    b = MeshBuilder("part_fire_plume")
    b.cyl((0, 0, 0.9), 0.72, 0.12, 1.8, 7, C_ORANGE_FIRE, MAT_BEACON)
    b.cyl((0.18, -0.1, 0.72), 0.48, 0.08, 1.45, 6, C_YELLOW_RAIDER, MAT_BEACON)
    return b


def build_part_smoke_puff():
    b = MeshBuilder("part_smoke_puff")
    b.sphere((0, 0, 0), 0.75, 8, 6, C_SMOKE, MAT_CONC, scale=(1.1, 0.95, 0.85))
    b.sphere((0.42, 0.18, 0.22), 0.52, 7, 5, C_SMOKE, MAT_CONC)
    return b


# ---------------------------------------------------------------------------
# 9 Milestone 5 Frontier Warfare & Rail Meshes (40 -> 49 .glb total)
# ---------------------------------------------------------------------------

def build_train_station():
    b = MeshBuilder("bld_train_station")
    # Heavy elevated platform plinth straddling the rail corridor
    b.box((0, 0, 0.16), (4.2, 3.6, 0.32), C_CONC_DARK, MAT_CONC, bevel=0.05)
    # Recessed steel rails running across X axis through the platform
    for ry in (-0.42, 0.42):
        b.box((0, ry, 0.34), (4.2, 0.14, 0.14), C_STEEL_LIGHT, MAT_STEEL)
    # Brutalist arched/stepped concrete shed columns & overhead vault roof
    for px in (-1.65, -0.55, 0.55, 1.65):
        b.box((px, -1.35, 1.75), (0.34, 0.38, 3.0), C_CONC, MAT_CONC, bevel=0.03)
        b.box((px, 1.35, 1.75), (0.34, 0.38, 3.0), C_CONC, MAT_CONC, bevel=0.03)
    b.box((0, 0, 3.35), (4.1, 3.1, 0.45), C_CONC_LIGHT, MAT_CONC, bevel=0.07)
    b.box((0, 0, 3.72), (3.4, 1.7, 0.38), C_STEEL, MAT_STEEL, bevel=0.04)
    # Control tower cab + warm glowing concourse windows + diesel refuel tank
    b.box((-1.3, 1.35, 4.45), (1.1, 0.95, 1.25), C_CONC_DARK, MAT_CONC, bevel=0.04)
    b.box((-1.3, 0.85, 4.55), (0.85, 0.10, 0.42), C_WARM_WIN, MAT_WINDOW)
    b.cyl((1.35, 1.45, 2.2), 0.48, 0.48, 1.6, 10, C_RUST, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.cyl((1.35, 1.45, 2.2), 0.52, 0.52, 0.22, 10, C_AMBER, MAT_FLUID, rot=(0, math.pi / 2, 0))
    b.box((0, -1.56, 2.75), (2.4, 0.12, 0.34), C_WARM_WIN, MAT_WINDOW)
    return b


def build_rail_track():
    """Seamless 1.0-tile armored rail segment running along X axis."""
    b = MeshBuilder("bld_rail_track")
    b.box((0, 0, 0.06), (1.02, 1.48, 0.12), C_CONC_DARK, MAT_CONC)
    # Heavy timber/concrete sleepers
    for sx in (-0.34, 0.0, 0.34):
        b.box((sx, 0, 0.14), (0.16, 1.34, 0.09), C_WOOD, MAT_CONC)
    # Twin heavy steel flanged rails
    for ry in (-0.42, 0.42):
        b.box((0, ry, 0.24), (1.02, 0.14, 0.15), C_STEEL_LIGHT, MAT_STEEL)
    return b


def build_rival_outpost():
    """Fortified Trench State concrete command citadel with crimson identification plates."""
    b = MeshBuilder("bld_rival_outpost")
    b.box((0, 0, 0.24), (3.8, 3.8, 0.48), C_CONC_DARK, MAT_CONC, bevel=0.06)
    b.box((0, 0, 1.65), (3.2, 3.1, 2.4), C_CONC, MAT_CONC, bevel=0.09)
    # Stepped watchtower & command bunker
    b.cyl((-0.7, 0.6, 3.65), 1.05, 0.92, 1.75, 8, C_CONC_DARK, MAT_CONC)
    b.box((-0.7, -0.25, 3.85), (1.0, 0.14, 0.30), C_RED, MAT_BEACON)
    # Distinct crimson Trench State banner stripes
    b.box((0, -1.58, 1.7), (2.7, 0.12, 0.42), C_RED, MAT_BEACON)
    b.box((0, 1.58, 1.7), (2.7, 0.12, 0.42), C_RED, MAT_BEACON)
    # Side diesel reserve tank & radio mast
    b.cyl((1.35, 0.7, 1.7), 0.56, 0.56, 1.9, 10, C_RUST_DARK, MAT_STEEL)
    b.cyl((1.35, 0.7, 2.1), 0.60, 0.60, 0.22, 10, C_AMBER, MAT_FLUID)
    b.cyl((0.8, -0.8, 4.1), 0.06, 0.03, 2.8, 6, C_STEEL_LIGHT, MAT_STEEL)
    b.sphere((0.8, -0.8, 5.55), 0.14, 6, 5, C_RED, MAT_BEACON)
    # Sandbag firing apron
    for sx in (-1.2, -0.4, 0.4, 1.2):
        b.box((sx, -1.85, 0.46), (0.68, 0.36, 0.44), C_SANDBAG, MAT_CONC, bevel=0.05)
    return b


def _build_tank_hull(name, hull_col, stripe_col=None, stripe_alpha=MAT_BEACON):
    b = MeshBuilder(name)
    # Wide armored crawler tracks
    for ty in (-0.98, 0.98):
        b.box((0, ty, 0.42), (3.1, 0.52, 0.78), C_STEEL, MAT_STEEL, bevel=0.08)
    # Sloped heavy armor hull
    b.box((-0.05, 0, 0.88), (2.85, 1.65, 0.78), hull_col, MAT_STEEL, bevel=0.10)
    b.wedge((1.55, 0, 0.72), (0.72, 1.56, 0.52), hull_col, MAT_STEEL)
    # Engine deck louvers & twin exhausts
    b.box((-0.95, 0, 1.32), (0.85, 1.28, 0.16), C_CONC_DARK, MAT_STEEL)
    for ey in (-0.48, 0.48):
        b.cyl((-1.25, ey, 1.28), 0.10, 0.08, 0.65, 6, C_STEEL_LIGHT, MAT_STEEL, rot=(0, -0.5, 0))
    # Armored headlights
    for hy in (-0.55, 0.55):
        b.box((1.55, hy, 0.98), (0.14, 0.22, 0.16), C_WARM_WIN, MAT_WINDOW)
    if stripe_col is not None:
        for sy in (-0.86, 0.86):
            b.box((0.2, sy, 0.92), (1.9, 0.08, 0.22), stripe_col, stripe_alpha)
        b.box((1.22, 0, 0.98), (0.28, 1.15, 0.08), stripe_col, stripe_alpha)
    return b


def build_medium_tank():
    return _build_tank_hull("veh_medium_tank", C_OLIVE, C_CYAN, MAT_FLUID)


def build_trench_tank():
    return _build_tank_hull("veh_trench_tank", C_CONC_DARK, C_RED, MAT_BEACON)


def build_part_tank_turret():
    """Articulated tank turret with long 76mm cannon barrel pointing along +X."""
    b = MeshBuilder("part_tank_turret")
    b.box((-0.08, 0, 0.30), (1.32, 1.16, 0.58), C_STEEL_LIGHT, MAT_STEEL, bevel=0.10)
    b.cyl((-0.32, 0.22, 0.64), 0.24, 0.22, 0.18, 8, C_STEEL, MAT_STEEL)
    b.cyl((1.18, 0, 0.32), 0.11, 0.08, 2.05, 8, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    b.cyl((2.16, 0, 0.32), 0.15, 0.15, 0.24, 8, C_STEEL_LIGHT, MAT_STEEL, rot=(0, math.pi / 2, 0))
    return b


def build_artillery():
    b = MeshBuilder("veh_artillery")
    # Heavy tracked SPG chassis + rear recoil spades
    for ty in (-0.98, 0.98):
        b.box((0, ty, 0.42), (3.3, 0.54, 0.78), C_STEEL, MAT_STEEL, bevel=0.08)
        b.box((-1.82, ty * 0.75, 0.32), (0.55, 0.32, 0.58), C_CONC_DARK, MAT_STEEL, rot=(0, 0.4, 0))
    b.box((-0.1, 0, 0.88), (2.95, 1.62, 0.74), C_OLIVE, MAT_STEEL, bevel=0.08)
    # Armored gun casemate shield & elevated long howitzer barrel
    b.box((0.15, 0, 1.48), (1.55, 1.44, 0.68), C_CONC, MAT_STEEL, bevel=0.06)
    b.cyl((1.15, 0, 2.15), 0.15, 0.12, 2.85, 8, C_STEEL_LIGHT, MAT_STEEL, rot=(0, 1.05, 0))
    b.cyl((2.32, 0, 2.85), 0.20, 0.20, 0.28, 8, C_STEEL, MAT_STEEL, rot=(0, 1.05, 0))
    # Rear ammo bustle box with amber badge
    b.box((-1.15, 0, 1.42), (0.85, 1.28, 0.52), C_RUST_DARK, MAT_STEEL)
    b.box((-1.60, 0, 1.44), (0.08, 0.44, 0.24), C_AMBER, MAT_FLUID)
    return b


def _build_train_base(name, body_col, accent_col, accent_alpha, is_consortium=False):
    b = MeshBuilder(name)
    # Heavy wheeled armored bogie undercarriage
    b.box((0, 0, 0.34), (4.6, 1.52, 0.58), C_STEEL, MAT_STEEL, bevel=0.05)
    # Massive armored locomotive boiler hull & rear cab
    b.box((-0.3, 0, 1.28), (3.85, 1.78, 1.45), body_col, MAT_STEEL, bevel=0.10)
    b.box((-1.55, 0, 1.95), (1.42, 1.92, 1.15), C_CONC_DARK, MAT_STEEL, bevel=0.07)
    # Twin stub smokestacks
    for sx in (0.45, 1.15):
        b.cyl((sx, 0, 2.28), 0.28, 0.22, 0.85, 10, C_STEEL_LIGHT, MAT_STEEL)
    # Heavy angled V-snowplow cowcatcher on nose (+X)
    b.wedge((2.25, 0, 0.72), (1.12, 1.92, 1.18), C_STEEL_LIGHT, MAT_STEEL)
    # Warm cab viewport slit + bright headlight
    b.box((-0.82, 0, 2.15), (0.12, 1.45, 0.28), C_WARM_WIN, MAT_WINDOW)
    b.cyl((1.72, 0, 1.55), 0.24, 0.24, 0.22, 8, C_YELLOW_RAIDER if is_consortium else C_WARM_WIN, MAT_BEACON, rot=(0, math.pi / 2, 0))
    # Distinct faction identification stripe / turret
    for sy in (-0.92, 0.92):
        b.box((-0.1, sy, 1.35), (3.2, 0.08, 0.32), accent_col, accent_alpha)
    if is_consortium:
        # Pressurized incendiary fuel tanks flanking boiler + hazard black-yellow stripes
        for ty in (-0.98, 0.98):
            b.cyl((0.55, ty, 1.15), 0.28, 0.28, 1.85, 8, C_ORANGE_FIRE, MAT_BEACON, rot=(0, math.pi / 2, 0))
        b.box((-0.25, -0.94, 0.92), (1.4, 0.09, 0.20), C_YELLOW_RAIDER, MAT_BEACON)
        b.box((-0.25, 0.94, 0.92), (1.4, 0.09, 0.20), C_YELLOW_RAIDER, MAT_BEACON)
    else:
        # Roof rail-defense cupola turret
        b.cyl((0.0, 0, 2.15), 0.56, 0.48, 0.46, 8, C_STEEL_LIGHT, MAT_STEEL)
        b.cyl((0.88, 0, 2.18), 0.10, 0.08, 1.35, 8, C_STEEL, MAT_STEEL, rot=(0, math.pi / 2, 0))
    return b


def build_armored_train():
    return _build_train_base("veh_armored_train", C_CONC, C_CYAN, MAT_FLUID, is_consortium=False)


def build_consortium_train():
    return _build_train_base("veh_consortium_train", C_STEEL, C_YELLOW_RAIDER, MAT_BEACON, is_consortium=True)


# ---------------------------------------------------------------------------
# 5 Sculpted Human Citizen Archetypes (diorama scale ~1.65m, facing -Y -> +Z)
# ---------------------------------------------------------------------------

def _build_citizen_base(name, coat_col, helmet_col, helmet_alpha=MAT_STEEL, has_backpack=False, has_rifle=False, has_armband=False):
    b = MeshBuilder(name)
    # Wide-stance boots & legs (X = +-0.16 so GPU shader swings left/right along Z!)
    for lx in (-0.16, 0.16):
        b.box((lx, 0.0, 0.28), (0.18, 0.22, 0.56), C_CONC_DARK, MAT_CONC, bevel=0.03)
        b.box((lx, -0.02, 0.10), (0.20, 0.26, 0.18), C_LEATHER, MAT_STEEL, bevel=0.02)
    # Heavy quilted winter greatcoat torso + belt & pouch
    b.box((0, 0, 0.88), (0.58, 0.36, 0.70), coat_col, MAT_CONC, bevel=0.06)
    b.box((0, 0, 0.68), (0.62, 0.40, 0.09), C_LEATHER, MAT_STEEL)
    b.box((0.26, -0.18, 0.64), (0.14, 0.12, 0.16), C_RUST_DARK, MAT_STEEL)
    # Fur/wool arctic scarf collar
    b.cyl((0, 0.0, 1.24), 0.27, 0.25, 0.14, 8, C_SANDBAG, MAT_CONC)
    # Arms + winter gloves
    for ax in (-0.36, 0.36):
        b.box((ax, -0.04, 0.88), (0.17, 0.20, 0.58), coat_col, MAT_CONC, bevel=0.03)
        b.box((ax, -0.05, 0.56), (0.15, 0.18, 0.14), C_LEATHER, MAT_CONC)
    # Head + brutalist industrial helmet
    b.sphere((0, -0.02, 1.38), 0.19, 8, 6, C_SKIN, MAT_CONC)
    b.cyl((0, -0.02, 1.50), 0.25, 0.18, 0.20, 10, helmet_col, helmet_alpha)
    b.box((0, -0.20, 1.44), (0.34, 0.14, 0.05), helmet_col, helmet_alpha)
    if has_backpack:
        # Engineer cylindrical cyan additive backpack tank!
        b.cyl((0, 0.26, 0.92), 0.15, 0.15, 0.54, 8, C_CYAN, MAT_BEACON)
        b.cyl((0, 0.26, 1.22), 0.08, 0.08, 0.12, 6, C_STEEL, MAT_STEEL)
    if has_rifle:
        # Rifle held across chest (facing -Y)
        b.box((0.05, -0.26, 0.92), (0.72, 0.08, 0.10), C_WOOD, MAT_STEEL, rot=(0, -0.25, 0))
        b.box((0.46, -0.26, 1.02), (0.38, 0.05, 0.05), C_STEEL, MAT_STEEL, rot=(0, -0.25, 0))
    if has_armband:
        # Militia bright crimson sleeve armband!
        b.box((-0.37, -0.04, 1.02), (0.20, 0.23, 0.14), C_RED, MAT_BEACON)
    return b


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    builders = [
        # 25 Buildings
        build_boiler(),
        build_expedition_core(),
        build_oil_well(),
        build_refinery(),
        build_pipe(),
        build_heated_pipe(),
        build_valve(),
        build_reserve_tank(),
        build_housing(),
        build_greenhouse(),
        build_canteen(),
        build_steel_foundry(),
        build_snowplow_garage(),
        build_chemical_plant(),
        build_additive_refinery(),
        build_hospital(),
        build_radar(),
        build_tech_school(),
        build_driving_center(),
        build_bunker(),
        build_barracks(),
        build_militia_armory(),
        build_ammo_factory(),
        build_dual_factory(),
        build_ruined(),
        # 4 Vehicles
        build_snowplow(),
        build_halftrack(),
        build_rubble_tractor(),
        build_nomad_raider(),
        # 6 Articulated / FX Parts
        build_part_radar_dish(),
        build_part_halftrack_turret(),
        build_part_raider_turret(),
        build_part_pipe_segment(),
        build_part_fire_plume(),
        build_part_smoke_puff(),
        # 5 Sculpted Citizens
        _build_citizen_base("cit_worker", C_CONC_DARK, C_OCHRE, MAT_STEEL),
        _build_citizen_base("cit_engineer", C_TEAL, C_STEEL_LIGHT, MAT_STEEL, has_backpack=True),
        _build_citizen_base("cit_driver", C_LEATHER, C_RUST_DARK, MAT_STEEL),
        _build_citizen_base("cit_soldier", C_OLIVE, C_STEEL, MAT_STEEL, has_rifle=True),
        _build_citizen_base("cit_militia", C_CONC_DARK, C_OCHRE, MAT_STEEL, has_rifle=True, has_armband=True),
        # 9 Milestone 5 Frontier Warfare & Rail Meshes
        build_train_station(),
        build_rail_track(),
        build_rival_outpost(),
        build_medium_tank(),
        build_trench_tank(),
        build_part_tank_turret(),
        build_artillery(),
        build_armored_train(),
        build_consortium_train(),
    ]

    total_tris = 0
    for mb in builders:
        # Parts (pipe/fire/smoke/turrets/dish) keep their intentional local pivot;
        # all buildings, vehicles, and citizens sit grounded at Z=0!
        if not mb.name.startswith("part_"):
            mb.ground_to_zero()
        total_tris += mb.export_glb(OUT_DIR)

    total_kb = sum(
        os.path.getsize(os.path.join(OUT_DIR, f))
        for f in os.listdir(OUT_DIR)
        if f.endswith(".glb")
    ) / 1024.0
    print(f"KIT_DONE count={len(builders)} total_tris={total_tris} total_size={total_kb:.1f} KB out={OUT_DIR}")


if __name__ == "__main__":
    main()
