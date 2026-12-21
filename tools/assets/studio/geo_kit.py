"""Studio-grade procedural hard-surface & brutalist architectural modeling toolkit (Blender 5.3.0).

Exports glTF 2.0 .glb meshes with:
  - Col (BYTE_COLOR corner RGBA): linear sRGB albedo + material class in Alpha
  - UVMap (TEXCOORD_0): clean world-scale box-projected UVs (enables tangent-space NORMAL_MAP!)
  - UVMap2 (TEXCOORD_1 / Godot UV2): real BVH-raycast Ambient Occlusion (u) & dihedral Edge Wear (v)
  - Tangents exported cleanly via MikkTSpace (export_tangents=True)

Material class alpha codes decoded by src/game/shaders/brutalist_pbr.gdshader:
  1.00 = MAT_CONC       (board-formed poured concrete / sandbags / stone)
  0.92 = MAT_SNOW       (sculpted snowdrifts & roof snow-caps — bright matte arctic snow)
  0.80 = MAT_STEEL      (oiled heavy riveted gunmetal iron / tracks / pipes)
  0.68 = MAT_GLASS      (frosted industrial glazing / dark cold reflective panes / greenhouse)
  0.55 = MAT_FLUID      (dynamic fluid gauge collar / valve ring: amber <-> cyan <-> frost <-> red)
  0.30 = MAT_WINDOW_LIT (warm-lit recessed interior windows / furnace grates)
  0.15 = MAT_BEACON     (always-on headlights / Geneva-safe amber cross / furnace core / armbands)
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")

# Material class alpha codes
MAT_CONC = 1.00
MAT_SNOW = 0.92
MAT_STEEL = 0.80
MAT_GLASS = 0.68
MAT_FLUID = 0.55
MAT_WINDOW_LIT = 0.30
MAT_WINDOW = MAT_WINDOW_LIT  # Alias
MAT_BEACON = 0.15

# Cold Crank 60-30-10 Brutalist Palette (sRGB 0..1) — restrained concrete/gunmetal + warm amber accents
C_CONC = (0.41, 0.44, 0.48)
C_CONC_DARK = (0.28, 0.31, 0.35)
C_CONC_LIGHT = (0.52, 0.56, 0.60)
C_STEEL = (0.18, 0.21, 0.24)
C_STEEL_MID = (0.26, 0.29, 0.33)
C_STEEL_LIGHT = (0.35, 0.39, 0.43)
C_IRON_DARK = (0.12, 0.14, 0.16)
C_RUST = (0.38, 0.22, 0.14)       # Crevice/accent ONLY — never full walls!
C_RUST_DARK = (0.24, 0.14, 0.09)
C_OLIVE = (0.24, 0.28, 0.23)
C_TRENCH = (0.20, 0.23, 0.26)
C_CONSORTIUM = (0.15, 0.16, 0.18)
C_BRASS = (0.58, 0.46, 0.24)
C_CYAN = (0.22, 0.78, 0.88)
C_AMBER = (0.95, 0.62, 0.22)
C_WARM_WIN = (1.00, 0.74, 0.34)
C_WARM_DIM = (0.86, 0.56, 0.22)
C_FURNACE = (1.00, 0.44, 0.09)
C_YELLOW_RAIDER = (0.96, 0.78, 0.18)
C_RED = (0.52, 0.15, 0.11)
C_GLASS_DARK = (0.14, 0.19, 0.24)
C_GLASS_GREEN = (0.30, 0.44, 0.38)
C_SANDBAG = (0.46, 0.42, 0.34)
C_WOOD = (0.31, 0.22, 0.15)
C_OCHRE = (0.72, 0.55, 0.22)
C_LEATHER = (0.29, 0.19, 0.12)
C_CLOTH_WORK = (0.27, 0.30, 0.34)
C_CLOTH_MIL = (0.24, 0.27, 0.23)
C_SKIN = (0.68, 0.54, 0.44)
C_SNOW = (0.76, 0.81, 0.87)
C_SNOW_SHADOW = (0.60, 0.67, 0.75)
C_RUBBLE = (0.27, 0.26, 0.25)
C_PLANT_GREEN = (0.28, 0.46, 0.24)
C_SOIL = (0.18, 0.13, 0.10)
C_SMOKE = (0.11, 0.12, 0.14)


def _rot_matrix(rot):
    m = Matrix.Identity(4)
    if rot[0]:
        m = m @ Matrix.Rotation(rot[0], 4, 'X')
    if rot[1]:
        m = m @ Matrix.Rotation(rot[1], 4, 'Y')
    if rot[2]:
        m = m @ Matrix.Rotation(rot[2], 4, 'Z')
    return m


def _basis_from_dir(face_dir: str):
    """Returns (normal, right, up) unit Vectors for horizontal wall faces."""
    if face_dir == "-Y":
        return Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))
    if face_dir == "+Y":
        return Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1))
    if face_dir == "+X":
        return Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    if face_dir == "-X":
        return Vector((-1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))
    raise ValueError(f"Unsupported face_dir: {face_dir}")


def _face_rot(face_dir: str):
    if face_dir == "-Y":
        return (0.0, 0.0, 0.0)
    if face_dir == "+Y":
        return (0.0, 0.0, math.pi)
    if face_dir == "+X":
        return (0.0, 0.0, math.pi * 0.5)
    if face_dir == "-X":
        return (0.0, 0.0, -math.pi * 0.5)
    return (0.0, 0.0, 0.0)


def _generate_hemisphere_dirs(count: int):
    """Deterministic cosine-weighted golden-spiral hemisphere rays around +Z."""
    dirs = []
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(count):
        z = (i + 0.5) / count
        r = math.sqrt(max(0.0, 1.0 - z * z))
        theta = golden * i
        dirs.append(Vector((math.cos(theta) * r, math.sin(theta) * r, z)).normalized())
    return dirs


_HEMI_14 = _generate_hemisphere_dirs(14)


def _ortho_basis(n: Vector):
    up = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    t = up.cross(n).normalized()
    b = n.cross(t).normalized()
    return t, b


class StudioMeshBuilder:
    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.col_layer = self.bm.loops.layers.color.new("Col")
        self.uv0_layer = self.bm.loops.layers.uv.new("UVMap")
        self.uv2_layer = self.bm.loops.layers.uv.new("UVMap2")

    def _paint_faces(self, faces, rgb, alpha):
        rgba = (
            max(0.0, min(1.0, rgb[0])),
            max(0.0, min(1.0, rgb[1])),
            max(0.0, min(1.0, rgb[2])),
            max(0.0, min(1.0, alpha)),
        )
        for f in faces:
            if not f.is_valid:
                continue
            for loop in f.loops:
                loop[self.col_layer] = rgba

    def box(self, center, size, rgb, alpha=MAT_CONC, rot=(0.0, 0.0, 0.0), bevel=0.0, bevel_segs=1):
        sx, sy, sz = size
        m = Matrix.Translation(Vector(center)) @ _rot_matrix(rot) @ Matrix.Diagonal((sx, sy, sz, 1.0))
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
                segments=bevel_segs,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
            )
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, rgb, alpha)
        return new_faces

    def box_oriented(self, center, size, right: Vector, forward: Vector, up: Vector, rgb, alpha=MAT_CONC, bevel=0.0):
        basis = Matrix((
            (right.x, forward.x, up.x, center[0]),
            (right.y, forward.y, up.y, center[1]),
            (right.z, forward.z, up.z, center[2]),
            (0.0, 0.0, 0.0, 1.0),
        )) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        prev_faces = set(self.bm.faces)
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=basis)
        if bevel > 0.0:
            edges = list({e for v in res["verts"] for e in v.link_edges})
            bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES', clamp_overlap=True)
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, rgb, alpha)
        return new_faces

    def cyl(self, center, r_bottom, r_top, height, segs, rgb, alpha=MAT_STEEL, rot=(0.0, 0.0, 0.0)):
        m = Matrix.Translation(Vector(center)) @ _rot_matrix(rot)
        prev_faces = set(self.bm.faces)
        bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r_bottom,
            radius2=r_top,
            depth=height,
            matrix=m,
        )
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, rgb, alpha)
        return new_faces

    def cyl_between(self, p0, p1, r0, r1=None, segs=8, rgb=C_STEEL, alpha=MAT_STEEL):
        if r1 is None:
            r1 = r0
        a = Vector(p0)
        b = Vector(p1)
        vec = b - a
        length = vec.length
        if length < 1e-4:
            return []
        mid = (a + b) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        prev_faces = set(self.bm.faces)
        bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r0,
            radius2=r1,
            depth=length,
            matrix=m,
        )
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, rgb, alpha)
        return new_faces

    def sphere(self, center, radius, segs, rings, rgb, alpha=MAT_STEEL, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0)):
        m = Matrix.Translation(Vector(center)) @ _rot_matrix(rot) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        prev_faces = set(self.bm.faces)
        bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=radius, matrix=m)
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, rgb, alpha)
        return new_faces

    def wedge(self, center, size, rgb, alpha=MAT_CONC, rot=(0.0, 0.0, 0.0)):
        """Right-triangular prism sloping down toward +X."""
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        pts = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (-hx, -hy, hz),
            (-hx, hy, -hz), (hx, hy, -hz), (-hx, hy, hz),
        ]
        m = Matrix.Translation(Vector(center)) @ _rot_matrix(rot)
        vs = [self.bm.verts.new(m @ Vector(p)) for p in pts]
        quads = [
            (vs[0], vs[1], vs[4], vs[3]),
            (vs[0], vs[3], vs[5], vs[2]),
            (vs[1], vs[2], vs[5], vs[4]),
            (vs[0], vs[2], vs[1]),
            (vs[3], vs[4], vs[5]),
        ]
        faces = [self.bm.faces.new(q) for q in quads]
        self._paint_faces(faces, rgb, alpha)
        return faces

    def trapezoid_box(self, center, bot_w, bot_d, top_w, top_d, height, rgb, alpha=MAT_CONC, rot=(0.0, 0.0, 0.0)):
        bx, by = bot_w * 0.5, bot_d * 0.5
        tx, ty = top_w * 0.5, top_d * 0.5
        hz = height * 0.5
        pts = [
            (-bx, -by, -hz), (bx, -by, -hz), (bx, by, -hz), (-bx, by, -hz),
            (-tx, -ty, hz), (tx, -ty, hz), (tx, ty, hz), (-tx, ty, hz),
        ]
        m = Matrix.Translation(Vector(center)) @ _rot_matrix(rot)
        vs = [self.bm.verts.new(m @ Vector(p)) for p in pts]
        quads = [
            (vs[0], vs[3], vs[2], vs[1]),
            (vs[4], vs[5], vs[6], vs[7]),
            (vs[0], vs[1], vs[5], vs[4]),
            (vs[1], vs[2], vs[6], vs[5]),
            (vs[2], vs[3], vs[7], vs[6]),
            (vs[3], vs[0], vs[4], vs[7]),
        ]
        faces = [self.bm.faces.new(q) for q in quads]
        self._paint_faces(faces, rgb, alpha)
        return faces

    def oct_prism(self, center, r_bot, r_top, height, rgb, alpha=MAT_CONC, rot_z=math.pi / 8.0):
        return self.cyl(center, r_bot, r_top, height, 8, rgb, alpha, rot=(0.0, 0.0, rot_z))

    def ring_collar(self, center, radius, thickness, height, segs=16, rgb=C_STEEL_LIGHT, alpha=MAT_STEEL, rot=(0.0, 0.0, 0.0)):
        """Hollow ring/flange collar around Z axis."""
        r_in = max(0.01, radius - thickness)
        r_out = radius + thickness * 0.5
        hz = height * 0.5
        m = Matrix.Translation(Vector(center)) @ _rot_matrix(rot)
        prev_faces = set(self.bm.faces)
        verts_in_b, verts_out_b, verts_in_t, verts_out_t = [], [], [], []
        for i in range(segs):
            a = (i / segs) * math.tau
            ca, sa = math.cos(a), math.sin(a)
            verts_in_b.append(self.bm.verts.new(m @ Vector((ca * r_in, sa * r_in, -hz))))
            verts_out_b.append(self.bm.verts.new(m @ Vector((ca * r_out, sa * r_out, -hz))))
            verts_in_t.append(self.bm.verts.new(m @ Vector((ca * r_in, sa * r_in, hz))))
            verts_out_t.append(self.bm.verts.new(m @ Vector((ca * r_out, sa * r_out, hz))))
        for i in range(segs):
            j = (i + 1) % segs
            self.bm.faces.new((verts_out_b[i], verts_out_b[j], verts_out_t[j], verts_out_t[i]))
            self.bm.faces.new((verts_in_b[j], verts_in_b[i], verts_in_t[i], verts_in_t[j]))
            self.bm.faces.new((verts_in_t[i], verts_out_t[i], verts_out_t[j], verts_in_t[j]))
            self.bm.faces.new((verts_out_b[i], verts_in_b[i], verts_in_b[j], verts_out_b[j]))
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, rgb, alpha)
        return new_faces

    def hand_wheel(self, center, radius, axis='Y', rgb=C_RED, alpha=MAT_STEEL, spokes=4):
        rot = (math.pi * 0.5, 0.0, 0.0) if axis == 'Y' else ((0.0, math.pi * 0.5, 0.0) if axis == 'X' else (0.0, 0.0, 0.0))
        self.ring_collar(center, radius, radius * 0.14, radius * 0.14, 16, rgb, alpha, rot=rot)
        c = Vector(center)
        self.cyl(c, radius * 0.18, radius * 0.18, radius * 0.28, 10, C_STEEL_LIGHT, MAT_STEEL, rot=rot)
        for i in range(spokes):
            a = (i / spokes) * math.tau
            if axis == 'Y':
                end = c + Vector((math.cos(a) * radius * 0.9, 0.0, math.sin(a) * radius * 0.9))
            elif axis == 'X':
                end = c + Vector((0.0, math.cos(a) * radius * 0.9, math.sin(a) * radius * 0.9))
            else:
                end = c + Vector((math.cos(a) * radius * 0.9, math.sin(a) * radius * 0.9, 0.0))
            self.cyl_between(c, end, radius * 0.06, radius * 0.06, 6, rgb, alpha)

    # ── Architectural & Arctic Grounding Helpers ──

    def snow_mound(self, cx, cy, z, rx, ry, rz, seed=1):
        """Organic grounded snowdrift pillow."""
        rng = random.Random(seed)
        m = Matrix.Translation(Vector((cx, cy, z + rz * 0.15))) @ Matrix.Rotation(rng.uniform(0.0, math.tau), 4, 'Z')
        prev_faces = set(self.bm.faces)
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=12, v_segments=7, radius=1.0)
        for v in res["verts"]:
            p = v.co
            if p.z < 0.0:
                p.z = 0.0
            else:
                wob = 0.85 + 0.30 * math.sin(p.x * 2.7 + seed) * math.cos(p.y * 2.3 - seed * 0.7)
                p.z *= rz * wob
            p.x *= rx * (0.9 + 0.18 * math.sin(p.y * 2.1 + seed))
            p.y *= ry * (0.9 + 0.18 * math.cos(p.x * 1.9 + seed))
            v.co = m @ p
        new_faces = [f for f in self.bm.faces if f not in prev_faces and f.is_valid]
        self._paint_faces(new_faces, C_SNOW, MAT_SNOW)
        return new_faces

    def roof_snow_cap(self, cx, cy, z, w, d, thickness=0.14, seed=1):
        rng = random.Random(seed)
        # Beveled low slab + two organic drift humps so roofs catch winter light naturally
        self.box((cx, cy, z + thickness * 0.32), (w * 0.90, d * 0.90, thickness * 0.65), C_SNOW, MAT_SNOW, bevel=min(0.08, thickness * 0.5))
        for _ in range(2):
            ox = rng.uniform(-w * 0.22, w * 0.22)
            oy = rng.uniform(-d * 0.22, d * 0.22)
            self.snow_mound(cx + ox, cy + oy, z + thickness * 0.25, w * rng.uniform(0.22, 0.34), d * rng.uniform(0.22, 0.34), thickness * rng.uniform(0.8, 1.35), seed=rng.randint(1, 999))

    def concrete_plinth(self, w, d, h=0.28, snow_drifts=True, seed=10):
        """Stepped brutalist concrete foundation pad with grounded corner snowdrifts."""
        self.box((0.0, 0.0, h * 0.35), (w + 0.22, d + 0.22, h * 0.70), C_CONC_DARK, MAT_CONC, bevel=0.05)
        self.box((0.0, 0.0, h * 0.78), (w, d, h * 0.44), C_CONC, MAT_CONC, bevel=0.04)
        if snow_drifts:
            self.snow_mound(-w * 0.42, -d * 0.46, 0.0, 0.46, 0.30, 0.18, seed + 1)
            self.snow_mound(w * 0.38, -d * 0.45, 0.0, 0.42, 0.28, 0.16, seed + 2)
            self.snow_mound(-w * 0.40, d * 0.46, 0.0, 0.50, 0.32, 0.20, seed + 3)
            self.snow_mound(w * 0.44, d * 0.42, 0.0, 0.38, 0.30, 0.17, seed + 4)

    def recessed_window_row(self, face_dir: str, origin, count: int, spacing: float, win_w: float, win_h: float, lit_seed: int = 1, lit_ratio: float = 0.38, include_snow: bool = True):
        """True 3D inset window frames with mullions, sills, lintels, snow ledges & varied lit/cold glass."""
        n, right, up = _basis_from_dir(face_dir)
        rng = random.Random(lit_seed)
        base = Vector(origin)
        half_span = (count - 1) * spacing * 0.5
        for i in range(count):
            c = base + right * (i * spacing - half_span)
            is_lit = rng.random() < lit_ratio
            pane_col = (C_WARM_WIN if rng.random() < 0.65 else C_WARM_DIM) if is_lit else C_GLASS_DARK
            pane_mat = MAT_WINDOW_LIT if is_lit else MAT_GLASS
            # Dark steel outer perimeter backing frame (depth-layered behind glass so lit panes NEVER occlude!)
            self.box_oriented(c + n * 0.020, (win_w + 0.09, 0.04, win_h + 0.09), right, n, up, C_IRON_DARK, MAT_STEEL)
            # Pane proud of backing plate, recessed inside frame rim & mullions
            self.box_oriented(c + n * 0.048, (win_w - 0.02, 0.026, win_h - 0.02), right, n, up, pane_col, pane_mat)
            # Thin perimeter border rails (real 3D recessed window casing!)
            for s in (-1.0, 1.0):
                self.box_oriented(c + right * (s * (win_w * 0.5 + 0.02)) + n * 0.068, (0.045, 0.05, win_h + 0.09), right, n, up, C_IRON_DARK, MAT_STEEL)
                self.box_oriented(c + up * (s * (win_h * 0.5 + 0.02)) + n * 0.068, (win_w + 0.04, 0.05, 0.045), right, n, up, C_IRON_DARK, MAT_STEEL)
            # Vertical & horizontal mullions
            self.box_oriented(c + n * 0.072, (0.036, 0.036, win_h), right, n, up, C_IRON_DARK, MAT_STEEL)
            self.box_oriented(c + n * 0.072, (win_w, 0.036, 0.036), right, n, up, C_IRON_DARK, MAT_STEEL)
            # Concrete projecting sill + lintel
            self.box_oriented(c - up * (win_h * 0.5 + 0.06) + n * 0.09, (win_w + 0.18, 0.14, 0.075), right, n, up, C_CONC_LIGHT, MAT_CONC)
            self.box_oriented(c + up * (win_h * 0.5 + 0.065) + n * 0.08, (win_w + 0.16, 0.12, 0.085), right, n, up, C_CONC_DARK, MAT_CONC)
            if include_snow and rng.random() < 0.72:
                self.box_oriented(c - up * (win_h * 0.5 + 0.01) + n * 0.10, (win_w + 0.10, 0.10, 0.04), right, n, up, C_SNOW, MAT_SNOW)

    def balcony_bay(self, face_dir: str, origin, w: float, depth: float, height: float, lit: bool = False):
        """Cantilevered brutalist concrete apartment balcony with iron railings & doorway behind."""
        n, right, up = _basis_from_dir(face_dir)
        c = Vector(origin)
        # Concrete floor slab
        self.box_oriented(c + n * (depth * 0.5), (w, depth, 0.11), right, n, up, C_CONC_LIGHT, MAT_CONC)
        # Side cheek wing walls
        for s in (-1.0, 1.0):
            self.box_oriented(c + right * (s * (w * 0.5 - 0.045)) + n * (depth * 0.5) + up * (height * 0.5), (0.09, depth, height), right, n, up, C_CONC, MAT_CONC)
        # Front half-concrete parapet + upper steel handrail
        self.box_oriented(c + n * (depth - 0.05) + up * 0.24, (w, 0.08, 0.38), right, n, up, C_CONC_DARK, MAT_CONC)
        self.box_oriented(c + n * (depth - 0.05) + up * 0.52, (w, 0.04, 0.04), right, n, up, C_IRON_DARK, MAT_STEEL)
        for s in (-0.33, 0.0, 0.33):
            self.box_oriented(c + right * (s * w) + n * (depth - 0.05) + up * 0.44, (0.03, 0.03, 0.18), right, n, up, C_IRON_DARK, MAT_STEEL)
        # Recessed doorway/window inside balcony
        p_col = C_WARM_WIN if lit else C_GLASS_DARK
        p_mat = MAT_WINDOW_LIT if lit else MAT_GLASS
        self.box_oriented(c + n * 0.03 + up * (height * 0.46), (w * 0.54, 0.06, height * 0.72), right, n, up, C_IRON_DARK, MAT_STEEL)
        self.box_oriented(c + n * 0.045 + up * (height * 0.46), (w * 0.44, 0.03, height * 0.64), right, n, up, p_col, p_mat)
        # Corner snow accumulation on slab
        self.box_oriented(c + n * (depth * 0.62) + up * 0.075, (w * 0.80, depth * 0.48, 0.045), right, n, up, C_SNOW, MAT_SNOW)

    def blast_door(self, face_dir: str, origin, w=0.85, h=1.05, warm_spill=False):
        n, right, up = _basis_from_dir(face_dir)
        c = Vector(origin)
        # Depth-layered concrete frame backing + projecting side jambs & overhang hood (leaves NEVER occluded!)
        self.box_oriented(c + n * 0.03 + up * (h * 0.5), (w + 0.30, 0.06, h + 0.14), right, n, up, C_CONC_DARK, MAT_CONC)
        for s in (-1.0, 1.0):
            self.box_oriented(c + right * (s * (w * 0.5 + 0.08)) + n * 0.11 + up * (h * 0.5), (0.16, 0.18, h + 0.12), right, n, up, C_CONC_DARK, MAT_CONC)
        self.box_oriented(c + n * 0.24 + up * (h + 0.14), (w + 0.46, 0.40, 0.12), right, n, up, C_CONC_LIGHT, MAT_CONC, bevel=0.02)
        self.box_oriented(c + n * 0.26 + up * (h + 0.22), (w + 0.34, 0.30, 0.05), right, n, up, C_SNOW, MAT_SNOW, bevel=0.015)
        # Twin iron leaves proud of backing plate with recessed seam, cross-ribs & optional warm interior slit
        self.box_oriented(c + n * 0.095 + up * (h * 0.48), (w, 0.09, h - 0.04), right, n, up, C_STEEL, MAT_STEEL)
        self.box_oriented(c + n * 0.148 + up * (h * 0.48), (0.042, 0.036, h - 0.06), right, n, up, C_IRON_DARK, MAT_STEEL)
        self.box_oriented(c + n * 0.148 + up * (h * 0.72), (w * 0.90, 0.036, 0.06), right, n, up, C_STEEL_LIGHT, MAT_STEEL)
        self.box_oriented(c + n * 0.148 + up * (h * 0.24), (w * 0.90, 0.036, 0.06), right, n, up, C_STEEL_LIGHT, MAT_STEEL)
        if warm_spill:
            self.box_oriented(c + n * 0.156 + up * (h * 0.58), (w * 0.30, 0.03, 0.18), right, n, up, C_FURNACE, MAT_WINDOW_LIT)

    def bent_pipe_run(self, points, radius, segs=10, rgb=C_STEEL_MID, alpha=MAT_STEEL, flanges=True, fluid_collar_idx=-1):
        pts = [Vector(p) for p in points]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            self.cyl_between(a, b, radius, radius, segs, rgb, alpha)
            if flanges:
                mid_f = a.lerp(b, 0.12)
                mid_e = a.lerp(b, 0.88)
                d = (b - a).normalized()
                self.cyl_between(mid_f - d * 0.025, mid_f + d * 0.025, radius * 1.28, radius * 1.28, segs, C_STEEL_LIGHT, MAT_STEEL)
                self.cyl_between(mid_e - d * 0.025, mid_e + d * 0.025, radius * 1.28, radius * 1.28, segs, C_STEEL_LIGHT, MAT_STEEL)
            if i == fluid_collar_idx:
                mc = a.lerp(b, 0.5)
                d = (b - a).normalized()
                self.cyl_between(mc - d * 0.075, mc + d * 0.075, radius * 1.36, radius * 1.36, segs, C_AMBER, MAT_FLUID)
        for i in range(1, len(pts) - 1):
            self.sphere(pts[i], radius * 1.06, segs, 6, rgb, alpha)

    def industrial_chimney(self, cx, cy, z0, height, r_bot, r_top, rings=4, ladder_dir=None):
        self.cyl((cx, cy, z0 + height * 0.5), r_bot, r_top, height, 14, C_STEEL, MAT_STEEL)
        # Flanged riveted base collar
        self.cyl((cx, cy, z0 + 0.18), r_bot * 1.22, r_bot * 1.12, 0.36, 12, C_IRON_DARK, MAT_STEEL)
        for i in range(1, rings + 1):
            t = i / (rings + 1)
            rr = r_bot + (r_top - r_bot) * t
            col = C_RUST if i == rings else C_STEEL_LIGHT
            self.cyl((cx, cy, z0 + height * t), rr * 1.10, rr * 1.10, 0.09, 14, col, MAT_STEEL)
        # Heavy crown rim + darkened flue interior
        self.cyl((cx, cy, z0 + height - 0.08), r_top * 1.16, r_top * 1.22, 0.22, 14, C_IRON_DARK, MAT_STEEL)
        self.cyl((cx, cy, z0 + height + 0.01), r_top * 0.78, r_top * 0.78, 0.06, 12, (0.04, 0.04, 0.05), MAT_STEEL)
        if ladder_dir is not None:
            n = Vector(ladder_dir).normalized()
            r_mid = (r_bot + r_top) * 0.5 + 0.10
            p0 = Vector((cx, cy, z0 + 0.3)) + n * (r_bot + 0.10)
            p1 = Vector((cx, cy, z0 + height - 0.3)) + n * (r_top + 0.10)
            side = n.cross(Vector((0, 0, 1))).normalized()
            self.cyl_between(p0 - side * 0.09, p1 - side * 0.09, 0.022, 0.022, 6, C_IRON_DARK, MAT_STEEL)
            self.cyl_between(p0 + side * 0.09, p1 + side * 0.09, 0.022, 0.022, 6, C_IRON_DARK, MAT_STEEL)
            steps = max(4, int(height / 0.42))
            for k in range(steps):
                tt = k / max(1, steps - 1)
                mid = p0.lerp(p1, tt)
                self.cyl_between(mid - side * 0.09, mid + side * 0.09, 0.016, 0.016, 5, C_STEEL_LIGHT, MAT_STEEL)

    def caged_ladder(self, cx, cy, z0, z1, face_dir="-Y"):
        n, right, _ = _basis_from_dir(face_dir)
        base = Vector((cx, cy, 0.0))
        self.cyl_between(base + n * 0.10 + right * -0.14 + Vector((0, 0, z0)), base + n * 0.10 + right * -0.14 + Vector((0, 0, z1)), 0.022, 0.022, 6, C_IRON_DARK, MAT_STEEL)
        self.cyl_between(base + n * 0.10 + right * 0.14 + Vector((0, 0, z0)), base + n * 0.10 + right * 0.14 + Vector((0, 0, z1)), 0.022, 0.022, 6, C_IRON_DARK, MAT_STEEL)
        steps = max(3, int((z1 - z0) / 0.34))
        for k in range(steps):
            zz = z0 + (z1 - z0) * (k / max(1, steps - 1))
            self.cyl_between(base + n * 0.10 + right * -0.14 + Vector((0, 0, zz)), base + n * 0.10 + right * 0.14 + Vector((0, 0, zz)), 0.015, 0.015, 5, C_STEEL_LIGHT, MAT_STEEL)
        hoops = max(1, int((z1 - z0 - 1.2) / 0.9))
        for k in range(hoops):
            zz = z0 + 1.1 + k * 0.9
            if zz < z1 - 0.15:
                self.ring_collar(base + n * 0.24 + Vector((0, 0, zz)), 0.23, 0.03, 0.04, 10, C_IRON_DARK, MAT_STEEL)

    def truss_tower(self, z0, z1, r_bot, r_top, bays=4, rgb=C_STEEL_MID, cx=0.0, cy=0.0):
        """True open 4-leg steel lattice tower with X-bracing & horizontal girts."""
        def corners(z):
            t = (z - z0) / max(0.01, z1 - z0)
            r = r_bot + (r_top - r_bot) * t
            return [
                Vector((cx - r, cy - r, z)),
                Vector((cx + r, cy - r, z)),
                Vector((cx + r, cy + r, z)),
                Vector((cx - r, cy + r, z)),
            ]

        c_bot = corners(z0)
        c_top = corners(z1)
        for i in range(4):
            self.cyl_between(c_bot[i], c_top[i], 0.055, 0.042, 6, rgb, MAT_STEEL)
        for b in range(bays):
            za = z0 + (z1 - z0) * (b / bays)
            zb = z0 + (z1 - z0) * ((b + 1) / bays)
            ca, cb = corners(za), corners(zb)
            for i in range(4):
                j = (i + 1) % 4
                self.cyl_between(ca[i], ca[j], 0.030, 0.030, 5, C_IRON_DARK, MAT_STEEL)
                self.cyl_between(ca[i], cb[j], 0.024, 0.024, 5, rgb, MAT_STEEL)
                self.cyl_between(ca[j], cb[i], 0.024, 0.024, 5, rgb, MAT_STEEL)
        for i in range(4):
            j = (i + 1) % 4
            self.cyl_between(c_top[i], c_top[j], 0.036, 0.036, 5, C_STEEL_LIGHT, MAT_STEEL)

    def railing_rect(self, cx, cy, z, w, d, h=0.28, posts_per_side=3):
        hx, hy = w * 0.5, d * 0.5
        corners = [
            Vector((cx - hx, cy - hy, z)),
            Vector((cx + hx, cy - hy, z)),
            Vector((cx + hx, cy + hy, z)),
            Vector((cx - hx, cy + hy, z)),
        ]
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            self.cyl_between(a + Vector((0, 0, h)), b + Vector((0, 0, h)), 0.020, 0.020, 5, C_IRON_DARK, MAT_STEEL)
            self.cyl_between(a + Vector((0, 0, h * 0.5)), b + Vector((0, 0, h * 0.5)), 0.015, 0.015, 5, C_STEEL_LIGHT, MAT_STEEL)
            for k in range(posts_per_side):
                p = a.lerp(b, k / posts_per_side)
                self.cyl_between(p, p + Vector((0, 0, h)), 0.020, 0.020, 5, C_IRON_DARK, MAT_STEEL)

    def gantry_crane(self, cx, cy, z_base, span_x, span_y, height):
        hx, hy = span_x * 0.5, span_y * 0.5
        for sx in (-1.0, 1.0):
            self.cyl_between((cx + sx * hx, cy - hy, z_base), (cx + sx * hx, cy - hy, z_base + height), 0.08, 0.07, 6, C_STEEL, MAT_STEEL)
            self.cyl_between((cx + sx * hx, cy + hy, z_base), (cx + sx * hx, cy + hy, z_base + height), 0.08, 0.07, 6, C_STEEL, MAT_STEEL)
            self.cyl_between((cx + sx * hx, cy - hy, z_base + height * 0.45), (cx + sx * hx, cy + hy, z_base + height * 0.45), 0.04, 0.04, 5, C_IRON_DARK, MAT_STEEL)
            self.cyl_between((cx + sx * hx, cy - hy, z_base), (cx + sx * hx, cy + hy, z_base + height * 0.9), 0.03, 0.03, 5, C_STEEL_LIGHT, MAT_STEEL)
        # Overhead girder & hoist trolley
        self.box((cx, cy - hy, z_base + height), (span_x + 0.30, 0.16, 0.22), C_STEEL_MID, MAT_STEEL, bevel=0.02)
        self.box((cx, cy + hy, z_base + height), (span_x + 0.30, 0.16, 0.22), C_STEEL_MID, MAT_STEEL, bevel=0.02)
        self.box((cx + 0.15, cy, z_base + height + 0.10), (0.28, span_y + 0.18, 0.22), C_RUST, MAT_STEEL, bevel=0.02)
        self.cyl_between((cx + 0.15, cy, z_base + height), (cx + 0.15, cy, z_base + height - 0.95), 0.02, 0.02, 5, C_IRON_DARK, MAT_STEEL)
        self.box((cx + 0.15, cy, z_base + height - 1.00), (0.16, 0.14, 0.16), C_AMBER, MAT_STEEL)

    def sawtooth_roof(self, cx, cy, z, w, d, bays=3, peak_h=0.58):
        bay_w = w / bays
        for i in range(bays):
            bx = cx - w * 0.5 + bay_w * (i + 0.5)
            # Right-triangular sawtooth bay sloping down toward +X
            self.wedge((bx, cy, z + peak_h * 0.5), (bay_w, d, peak_h), C_STEEL_MID, MAT_STEEL)
            # Glazed vertical north-light strip on -X face of each sawtooth!
            self.box((bx - bay_w * 0.5 + 0.015, cy, z + peak_h * 0.45), (0.04, d * 0.88, peak_h * 0.62), C_GLASS_DARK, MAT_GLASS)
            # Ribbed snow patches on angled metal slope
            self.box((bx + bay_w * 0.08, cy, z + peak_h * 0.46), (bay_w * 0.72, d * 0.86, 0.055), C_SNOW, MAT_SNOW, rot=(0.0, math.atan2(peak_h, bay_w), 0.0), bevel=0.015)

    def sandbag_wall(self, p0, p1, z, rows=3, bag_len=0.34, bag_r=0.10):
        a, b = Vector((p0[0], p0[1], z)), Vector((p1[0], p1[1], z))
        vec = b - a
        length = vec.length
        if length < 0.05:
            return
        tangent = vec.normalized()
        angle_z = math.atan2(tangent.y, tangent.x)
        count = max(2, int(length / (bag_len * 0.88)))
        for row in range(rows):
            n_row = count if row % 2 == 0 else max(1, count - 1)
            for i in range(n_row):
                u = (i + 0.5 + (0.5 if row % 2 == 1 else 0.0)) / count
                if u > 0.98:
                    continue
                pos = a.lerp(b, u) + Vector((0, 0, row * bag_r * 1.42 + bag_r * 0.78))
                col = C_SANDBAG if (i + row) % 3 != 0 else (0.40, 0.37, 0.30)
                self.sphere(pos, 1.0, 7, 4, col, MAT_CONC, scale=(bag_len * 0.54, bag_r * 1.25, bag_r * 0.85), rot=(0.0, 0.0, angle_z))

    def barbed_wire_fence(self, p0, p1, z, posts=4):
        a, b = Vector((p0[0], p0[1], z)), Vector((p1[0], p1[1], z))
        for i in range(posts):
            p = a.lerp(b, i / max(1, posts - 1))
            self.cyl_between(p, p + Vector((0, 0, 0.56)), 0.025, 0.022, 5, C_WOOD, MAT_CONC)
        for h in (0.20, 0.36, 0.50):
            self.cyl_between(a + Vector((0, 0, h)), b + Vector((0, 0, h)), 0.010, 0.010, 4, C_IRON_DARK, MAT_STEEL)
        # Coiled loops along top
        coils = max(3, int((b - a).length / 0.24))
        tangent = (b - a).normalized()
        rot_z = math.atan2(tangent.y, tangent.x)
        for i in range(coils):
            p = a.lerp(b, (i + 0.5) / coils) + Vector((0, 0, 0.38))
            self.ring_collar(p, 0.14, 0.014, 0.018, 8, C_IRON_DARK, MAT_STEEL, rot=(0.3, math.pi * 0.5, rot_z))

    def crate(self, cx, cy, z, w=0.34, d=0.28, h=0.26, rot_z=0.0, rgb=C_WOOD):
        self.box((cx, cy, z + h * 0.5), (w, d, h), rgb, MAT_CONC, rot=(0.0, 0.0, rot_z), bevel=0.015)
        self.box((cx, cy, z + h * 0.5), (w + 0.02, 0.04, h + 0.01), C_IRON_DARK, MAT_STEEL, rot=(0.0, 0.0, rot_z))

    def drum(self, cx, cy, z, r=0.14, h=0.40, rgb=C_RUST_DARK, lying=False, rot_z=0.0):
        if lying:
            self.cyl((cx, cy, z + r), r, r, h, 10, rgb, MAT_STEEL, rot=(0.0, math.pi * 0.5, rot_z))
        else:
            self.cyl((cx, cy, z + h * 0.5), r, r, h, 10, rgb, MAT_STEEL)
            self.cyl((cx, cy, z + h * 0.30), r * 1.08, r * 1.08, 0.03, 10, C_STEEL_LIGHT, MAT_STEEL)
            self.cyl((cx, cy, z + h * 0.72), r * 1.08, r * 1.08, 0.03, 10, C_STEEL_LIGHT, MAT_STEEL)

    # ── Vehicle Mechanical Assemblies ──

    def crawler_track_unit(self, side_y, x_min, x_max, z_bot, height, width, wheels=5, skirt=True):
        """Full heavy crawler assembly: outer track belt, sprockets, bogie road wheels, return rollers & armored mudguard."""
        cx = (x_min + x_max) * 0.5
        span = x_max - x_min
        r = height * 0.5
        zc = z_bot + r
        # Main recessed track hull box
        self.box((cx, side_y, zc), (max(0.2, span - height * 0.75), width, height * 0.96), C_IRON_DARK, MAT_STEEL, bevel=0.03)
        # Front idler & rear drive sprocket drums
        self.cyl((x_max - r * 0.65, side_y, zc), r * 0.95, r * 0.95, width * 1.02, 12, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
        self.cyl((x_min + r * 0.65, side_y, zc), r * 0.95, r * 0.95, width * 1.02, 12, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
        # Outer visible grouser lugs along top/bottom track belt
        grousers = max(6, int(span / 0.24))
        for i in range(grousers):
            gx = x_min + 0.14 + (span - 0.28) * (i / max(1, grousers - 1))
            self.box((gx, side_y, z_bot + 0.025), (0.06, width * 1.06, 0.05), C_STEEL, MAT_STEEL)
            self.box((gx, side_y, z_bot + height - 0.025), (0.06, width * 1.06, 0.05), C_STEEL, MAT_STEEL)
        # Recessed bogie road wheels + hubs sticking out slightly on outer flank
        out_sign = 1.0 if side_y >= 0.0 else -1.0
        wy = side_y + out_sign * (width * 0.28)
        for i in range(wheels):
            wx = x_min + r * 0.95 + (span - r * 1.90) * (i / max(1, wheels - 1))
            self.cyl((wx, wy, zc - r * 0.16), r * 0.64, r * 0.64, width * 0.56, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
            self.cyl((wx, side_y + out_sign * (width * 0.52), zc - r * 0.16), r * 0.24, r * 0.24, 0.06, 8, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
        if skirt:
            self.box((cx, side_y + out_sign * 0.02, z_bot + height + 0.07), (span + 0.16, width * 1.18, 0.10), C_STEEL_MID, MAT_STEEL, bevel=0.02)

    def wheel_pair(self, x, half_track, radius, width, tread_lugs=8):
        for s in (-1.0, 1.0):
            wy = s * half_track
            # Rubber tire
            self.cyl((x, wy, radius), radius, radius, width, 14, C_IRON_DARK, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
            # Steel rim + hub nut
            self.cyl((x, wy + s * 0.04, radius), radius * 0.55, radius * 0.55, width * 0.88, 10, C_STEEL_LIGHT, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
            self.cyl((x, wy + s * (width * 0.48), radius), radius * 0.20, radius * 0.20, 0.05, 6, C_RUST, MAT_STEEL, rot=(math.pi * 0.5, 0.0, 0.0))
            for k in range(tread_lugs):
                a = (k / tread_lugs) * math.tau
                lx = x + math.cos(a) * radius * 0.96
                lz = radius + math.sin(a) * radius * 0.96
                self.box((lx, wy, lz), (0.065, width * 1.04, 0.055), C_STEEL, MAT_STEEL, rot=(0.0, -a, 0.0))

    # ── UV0 World-Box Projection, BVH-Baked AO & Edge Wear (UV2), Export ──

    def _compute_uv0_and_bvh_ao(self, bake_ao: bool = True, ao_dist: float = 1.65):
        self.bm.normal_update()
        bvh = BVHTree.FromBMesh(self.bm) if (bake_ao and len(self.bm.faces) > 0) else None

        # Precompute vertex dihedral edge convexity wear (0=flat, 1=sharp outer ridge)
        vert_wear = {}
        for v in self.bm.verts:
            max_conv = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    ang = e.calc_face_angle(0.0)
                    # Convex outer corners catch chipped paint / worn metal
                    if e.is_convex:
                        max_conv = max(max_conv, min(1.0, ang / 1.4))
            vert_wear[v] = max_conv

        # Precompute vertex BVH ambient occlusion (raycast hemisphere + ground plane Z=0!)
        vert_ao = {}
        if bvh is not None:
            for v in self.bm.verts:
                p = v.co
                n = v.normal.normalized() if v.normal.length > 1e-4 else Vector((0, 0, 1))
                origin = p + n * 0.025
                t, b = _ortho_basis(n)
                unocc = 0.0
                for d_local in _HEMI_14:
                    ray = (t * d_local.x + b * d_local.y + n * d_local.z).normalized()
                    hit = bvh.ray_cast(origin, ray, ao_dist)
                    if hit[0] is not None:
                        frac = hit[3] / ao_dist
                        unocc += 0.15 + 0.85 * (frac * frac)
                    else:
                        # Subtle ground-plane bounce occlusion if ray points downward toward Z=0
                        if ray.z < -0.02 and origin.z > 0.0:
                            dist_g = -origin.z / ray.z
                            if dist_g < ao_dist:
                                fg = dist_g / ao_dist
                                unocc += 0.35 + 0.65 * fg
                            else:
                                unocc += 1.0
                        else:
                            unocc += 1.0
                raw_ao = unocc / len(_HEMI_14)
                # Ground-contact darkening boost for bottom vertices so assets sit heavily on snow
                g_boost = min(1.0, max(0.0, p.z / 0.85))
                vert_ao[v] = max(0.24, min(1.0, raw_ao * (0.62 + 0.38 * g_boost)))
        else:
            for v in self.bm.verts:
                vert_ao[v] = 1.0

        # Assign UV0 (world-scale box projection: 1 tile = 2.0 m) & UV2 (ao, wear)
        uv_scale = 0.50
        for f in self.bm.faces:
            fn = f.normal
            ax, ay, az = abs(fn.x), abs(fn.y), abs(fn.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    u0, v0 = co.x * uv_scale, co.y * uv_scale
                elif ax >= ay:
                    u0, v0 = co.y * uv_scale, co.z * uv_scale
                else:
                    u0, v0 = co.x * uv_scale, co.z * uv_scale
                loop[self.uv0_layer].uv = (u0, v0)
                loop[self.uv2_layer].uv = (vert_ao[loop.vert], vert_wear[loop.vert])

    def finalize_and_export(self, out_dir: str = OUT_DIR, ground_zero: bool = True, bake_ao: bool = True, ao_dist: float = 1.65):
        if ground_zero and len(self.bm.verts) > 0:
            min_z = min(v.co.z for v in self.bm.verts)
            if abs(min_z) > 1e-4:
                bmesh.ops.translate(self.bm, verts=self.bm.verts, vec=Vector((0.0, 0.0, -min_z)))

        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self._compute_uv0_and_bvh_ao(bake_ao=bake_ao, ao_dist=ao_dist)

        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()

        # Blender 5.x clean smooth-by-angle: shade curved drums/domes smoothly while keeping hard 90-deg edges crisp!
        # Since glTF exports custom split normals from flat/smooth polygons, simply enable smooth on curved cylinders/spheres via face normal check is automatic if we apply EdgeSplit!
        if hasattr(mesh, "polygons"):
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

        # Bind active UV & Color attributes + a minimal material so glTF emits TEXCOORD_0, TEXCOORD_1, COLOR_0 & TANGENT!
        if "UVMap" in mesh.uv_layers:
            mesh.uv_layers.active = mesh.uv_layers["UVMap"]
            mesh.uv_layers["UVMap"].active_render = True
        if "Col" in mesh.color_attributes:
            mesh.color_attributes.active_color = mesh.color_attributes["Col"]
            mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(mesh.color_attributes["Col"])

        # Triangulate safely before tangent computation
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        es_mod = obj.modifiers.new("EdgeSplit", 'EDGE_SPLIT')
        es_mod.split_angle = math.radians(38.0)
        es_mod.use_edge_angle = True
        bpy.ops.object.modifier_apply(modifier=es_mod.name)

        tri_mod = obj.modifiers.new("Tri", 'TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=tri_mod.name)

        # Attach minimal Principled material referencing UVMap so Blender's glTF exporter includes tangents cleanly
        mat = bpy.data.materials.new(name=f"mat_{self.name}")
        mat.use_nodes = True
        obj.data.materials.append(mat)

        # Audit white/unpainted vertex count
        col_attr = obj.data.color_attributes.get("Col")
        white_v = 0
        if col_attr is not None:
            for item in col_attr.data:
                c = item.color
                if c[0] > 0.99 and c[1] > 0.99 and c[2] > 0.99 and c[3] > 0.99:
                    white_v += 1

        tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
        out_path = os.path.join(out_dir, f"{self.name}.glb")
        os.makedirs(out_dir, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=out_path,
            export_format='GLB',
            use_selection=True,
            export_yup=True,
            export_apply=True,
            export_texcoords=True,
            export_normals=True,
            export_tangents=True,
            export_vertex_color='ACTIVE',
            export_materials='NONE',
        )
        size_kb = os.path.getsize(out_path) / 1024.0
        min_z = min((v.co.z for v in obj.data.vertices), default=0.0)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh, do_unlink=True)
        bpy.data.materials.remove(mat, do_unlink=True)
        print(f"EXPORT {self.name:24s} tris={tris:5d} white_v={white_v:3d} min_z={min_z:+.3f} size={size_kb:6.1f} KB")
        assert white_v == 0, f"Unpainted white vertices detected in {self.name}: {white_v}"
        return tris, size_kb
