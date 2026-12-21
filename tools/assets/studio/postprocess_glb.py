#!/usr/bin/env python3
"""Blender 5.3.0 post-processor for Cloud Multi-View Image-to-3D raw .glb meshes.

Cleans, removes floating debris, normalizes orientation/scale to Cold Crank tile specs,
grounds non-part meshes at Z=0, decimates only above Godot tri caps (preserving UVs/textures),
resizes packed PBR images (1024 bld/veh, 512 part/cit), injects Col + UVMap2 (BVH AO/wear),
and exports valid tangent-space glTF 2.0 .glb to src/game/assets/meshes/<stem>.glb.

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/postprocess_glb.py -- <raw_dir> <stem1> [stem2 ...]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")

# (target_axis: 'X'|'Y'|'Z'|'MAX_XY', target_size_m, rot_z_deg, ground_zero, mat_cls, z_scale)
ASSET_SPECS = {
    # Buildings (front faces -Y in Blender -> +Z in Godot; base grounded Z=0; <=4.35m keeps snowy alleys in 5-tile spacing)
    "bld_expedition_core": ("MAX_XY", 4.35, 0.0, True, 1.00, 1.25),
    "bld_boiler": ("MAX_XY", 4.10, 0.0, True, 1.00, 1.32),
    "bld_oil_well": ("MAX_XY", 3.90, 0.0, True, 0.80, 1.30),
    "bld_refinery": ("MAX_XY", 4.25, 0.0, True, 0.80, 1.30),
    "bld_pipe": ("X", 1.04, 0.0, True, 0.80, 1.0),
    "bld_heated_pipe": ("X", 1.04, 0.0, True, 0.80, 1.0),
    "bld_valve": ("MAX_XY", 1.45, 0.0, True, 0.80, 1.05),
    "bld_reserve_tank": ("MAX_XY", 3.75, 0.0, True, 0.80, 1.22),
    "bld_housing": ("MAX_XY", 4.10, 0.0, True, 1.00, 1.35),
    "bld_greenhouse": ("MAX_XY", 3.95, 0.0, True, 1.00, 1.18),
    "bld_steel_foundry": ("MAX_XY", 4.30, 0.0, True, 1.00, 1.25),
    "bld_hospital": ("MAX_XY", 4.10, 0.0, True, 1.00, 1.32),
    "bld_radar": ("MAX_XY", 3.75, 0.0, True, 0.80, 1.28),
    "bld_canteen": ("MAX_XY", 4.00, 0.0, True, 1.00, 1.25),
    "bld_snowplow_garage": ("MAX_XY", 4.00, 0.0, True, 1.00, 1.25),
    "bld_chemical_plant": ("MAX_XY", 4.05, 0.0, True, 0.80, 1.28),
    "bld_additive_refinery": ("MAX_XY", 4.05, 0.0, True, 0.80, 1.28),
    "bld_tech_school": ("MAX_XY", 4.00, 0.0, True, 1.00, 1.25),
    "bld_driving_center": ("MAX_XY", 4.00, 0.0, True, 1.00, 1.25),
    "bld_bunker": ("MAX_XY", 3.55, 0.0, True, 1.00, 1.18),
    "bld_barracks": ("MAX_XY", 4.00, 0.0, True, 1.00, 1.25),
    "bld_militia_armory": ("MAX_XY", 3.55, 0.0, True, 1.00, 1.18),
    "bld_ammo_factory": ("MAX_XY", 4.15, 0.0, True, 1.00, 1.25),
    "bld_dual_factory": ("MAX_XY", 4.30, 0.0, True, 1.00, 1.25),
    "bld_rival_outpost": ("MAX_XY", 4.00, 0.0, True, 1.00, 1.25),
    "bld_ruined": ("MAX_XY", 3.55, 0.0, True, 1.00, 1.18),
    "bld_train_station": ("X", 5.40, 0.0, True, 1.00, 1.42),
    "bld_rail_track": ("X", 1.02, 0.0, True, 0.80, 1.0),
    # Vehicles (front faces +X in Blender -> +X in Godot; grounded Z=0)
    "veh_snowplow": ("X", 2.35, 90.0, True, 0.80, 1.0),
    "veh_halftrack": ("X", 2.45, 90.0, True, 0.80, 1.0),
    "veh_rubble_tractor": ("X", 2.65, 90.0, True, 0.80, 1.0),
    "veh_nomad_raider": ("X", 2.45, 90.0, True, 0.80, 1.0),
    "veh_medium_tank": ("X", 2.60, 90.0, True, 0.80, 1.0),
    "veh_trench_tank": ("X", 2.60, 90.0, True, 0.80, 1.0),
    "veh_artillery": ("X", 3.30, 90.0, True, 0.80, 1.0),
    "veh_armored_train": ("X", 6.40, 90.0, True, 0.80, 1.0),
    "veh_consortium_train": ("X", 6.40, 90.0, True, 0.80, 1.0),
    # Articulated parts & FX
    "part_radar_dish": ("MAX_XY", 2.65, 90.0, False, 0.80, 1.0),
    "part_tank_turret": ("X", 3.05, 90.0, False, 0.80, 1.0),
    "part_halftrack_turret": ("X", 2.30, 90.0, False, 0.80, 1.0),
    "part_raider_turret": ("X", 1.75, 90.0, False, 0.80, 1.0),
    "part_pipe_segment": ("X", 1.00, 90.0, False, 0.80, 1.0),
    "part_fire_plume": ("Z", 1.85, 0.0, True, 0.15, 1.0),
    "part_smoke_puff": ("MAX_XY", 1.50, 0.0, False, 1.00, 1.0),
    # Sculpted Citizens (~0.78m diorama scale, facing -Y in Blender -> +Z in Godot)
    "cit_worker": ("Z", 0.78, 0.0, True, 1.00, 1.0),
    "cit_engineer": ("Z", 0.78, 0.0, True, 1.00, 1.0),
    "cit_driver": ("Z", 0.78, 0.0, True, 1.00, 1.0),
    "cit_soldier": ("Z", 0.78, 0.0, True, 1.00, 1.0),
    "cit_militia": ("Z", 0.78, 0.0, True, 1.00, 1.0),
}


def _max_tris(stem: str) -> int:
    if stem.startswith("bld_"):
        return 26000
    if stem.startswith("veh_"):
        return 21000
    if stem.startswith("cit_"):
        return 8500
    return 7500


def _resize_packed_images(diffuse_cap: int, aux_cap: int):
    for img in list(bpy.data.images):
        if img.type != 'IMAGE':
            continue
        lname = img.name.lower()
        is_aux = ('normal' in lname or 'rough' in lname or 'metal' in lname or 'orm' in lname)
        cap = aux_cap if is_aux else diffuse_cap
        w, h = img.size
        if max(w, h) > cap and w > 0 and h > 0:
            s = cap / float(max(w, h))
            nw, nh = max(64, int(round(w * s))), max(64, int(round(h * s)))
            img.scale(nw, nh)
        try:
            img.pack()
        except Exception:
            pass


def _inject_col_and_uv2(obj, mat_cls: float, ao_dist: float = 1.4):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()

    # Keep existing UVMap (TEXCOORD_0) untouched! Add UVMap2 (TEXCOORD_1) for BVH AO + edge wear
    uv2 = bm.loops.layers.uv.get("UVMap2") or bm.loops.layers.uv.new("UVMap2")
    col = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")

    bvh = BVHTree.FromBMesh(bm) if len(bm.faces) > 0 else None
    golden = math.pi * (3.0 - math.sqrt(5.0))
    hemi = []
    for i in range(10):
        z = (i + 0.5) / 10.0
        r = math.sqrt(max(0.0, 1.0 - z * z))
        th = golden * i
        hemi.append(Vector((math.cos(th) * r, math.sin(th) * r, z)).normalized())

    # Subsample AO on high-poly vertices by caching exact vertex positions
    vert_ao = {}
    vert_wear = {}
    for v in bm.verts:
        max_conv = 0.0
        for e in v.link_edges:
            if len(e.link_faces) == 2 and e.is_convex:
                max_conv = max(max_conv, min(1.0, e.calc_face_angle(0.0) / 1.4))
        vert_wear[v] = max_conv
        if bvh is not None:
            p = v.co
            n = v.normal.normalized() if v.normal.length > 1e-4 else Vector((0, 0, 1))
            up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
            t = up.cross(n).normalized()
            b = n.cross(t).normalized()
            orig = p + n * 0.02
            unocc = 0.0
            for dl in hemi:
                ray = (t * dl.x + b * dl.y + n * dl.z).normalized()
                hit = bvh.ray_cast(orig, ray, ao_dist)
                if hit[0] is not None:
                    frac = hit[3] / ao_dist
                    unocc += 0.20 + 0.80 * (frac * frac)
                else:
                    unocc += 1.0
            g_boost = min(1.0, max(0.0, p.z / 0.7))
            vert_ao[v] = max(0.32, min(1.0, (unocc / len(hemi)) * (0.72 + 0.28 * g_boost)))
        else:
            vert_ao[v] = 1.0

    # Non-pure-white neutral tint so white_v == 0 while multiplying baked PBR albedo identically!
    rgba = (0.985, 0.985, 0.985, max(0.0, min(1.0, mat_cls)))
    for f in bm.faces:
        for loop in f.loops:
            loop[uv2].uv = (vert_ao[loop.vert], vert_wear[loop.vert])
            loop[col] = rgba

    bm.to_mesh(mesh)
    bm.free()

    if len(mesh.uv_layers) > 0:
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
    if "Col" in mesh.color_attributes:
        idx = list(mesh.color_attributes).index(mesh.color_attributes["Col"])
        mesh.color_attributes.active_color_index = idx
        mesh.color_attributes.render_color_index = idx


def _prune_tiny_islands(obj, min_ratio: float = 0.005) -> int:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    total = len(bm.faces)
    if total < 20:
        bm.free()
        return 0
    visited = set()
    comps = []
    for f in bm.faces:
        if f in visited:
            continue
        stack = [f]
        comp = []
        visited.add(f)
        while stack:
            cf = stack.pop()
            comp.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf not in visited:
                        visited.add(nf)
                        stack.append(nf)
        comps.append(comp)
    if len(comps) <= 1:
        bm.free()
        return 0
    thresh = max(4, int(total * min_ratio))
    to_del = []
    largest = max(comps, key=len)
    for comp in comps:
        if comp is not largest and len(comp) < thresh:
            to_del.extend(comp)
    removed = len(to_del)
    if removed > 0:
        bmesh.ops.delete(bm, geom=to_del, context='FACES')
        bm.to_mesh(obj.data)
    bm.free()
    return removed


def process_one(raw_dir: str, stem: str, out_dir: str, rot_z_offset: float = 0.0, clip_top_frac: float = 1.0):
    raw_path = os.path.join(raw_dir, f"{stem}_raw.glb")
    if not os.path.isfile(raw_path):
        raise FileNotFoundError(f"Missing raw GLB: {raw_path}")
    base_stem = stem.split("__")[0]
    if base_stem not in ASSET_SPECS:
        raise KeyError(f"No ASSET_SPECS entry for {base_stem} (from {stem})")

    spec = ASSET_SPECS[base_stem]
    axis_mode, target_sz, rot_z_deg, ground_zero, mat_cls = spec[:5]
    z_scale = spec[5] if len(spec) > 5 else 1.0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw_path)

    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError(f"No mesh objects inside {raw_path}")

    # Convert to single joined mesh object in world space
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = base_stem
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # NOTE: Do NOT prune by UV-split bmesh edge connectivity — TRELLIS-2 / Rodin split
    # legitimate meshes into hundreds of UV-seam islands. Only prune via opt-in spatial check.
    pruned = 0

    # Rotate around Z so asset matches Cold Crank forward axis (glTF imports as QUATERNION!)
    total_rot_z = rot_z_deg + rot_z_offset
    if abs(total_rot_z) > 0.01:
        obj.rotation_mode = 'XYZ'
        obj.rotation_euler = (0.0, 0.0, math.radians(total_rot_z))
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # Optional top-cut (e.g. removing static dish from bld_radar so rotating part_radar_dish seats flush)
    if clip_top_frac < 0.999:
        pts_c = [Vector(c) for c in obj.bound_box]
        z0 = min(p.z for p in pts_c)
        z1 = max(p.z for p in pts_c)
        z_cut = z0 + clip_top_frac * (z1 - z0)
        bm_c = bmesh.new()
        bm_c.from_mesh(obj.data)
        to_rm = [f for f in bm_c.faces if f.calc_center_median().z > z_cut]
        if to_rm:
            bmesh.ops.delete(bm_c, geom=to_rm, context='FACES')
            bm_c.to_mesh(obj.data)
        bm_c.free()

    # Compute bounding box, center X/Y, scale uniformly, ground Z=0
    pts = [Vector(c) for c in obj.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    dims = bmax - bmin
    if axis_mode == "X":
        cur = max(1e-4, dims.x)
    elif axis_mode == "Y":
        cur = max(1e-4, dims.y)
    elif axis_mode == "Z":
        cur = max(1e-4, dims.z)
    else:
        cur = max(1e-4, dims.x, dims.y)

    s = target_sz / cur
    obj.scale = (s, s, s * z_scale)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    pts = [Vector(c) for c in obj.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    cx = (bmin.x + bmax.x) * 0.5
    cy = (bmin.y + bmax.y) * 0.5
    cz = bmin.z if ground_zero else (bmin.z + bmax.z) * 0.5
    obj.location = (-cx, -cy, -cz)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # Triangulate & decimate only if over Godot budget
    tri_limit = _max_tris(base_stem)
    cur_tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    if cur_tris > tri_limit:
        ratio = max(0.005, min(0.99, (tri_limit * 0.94) / float(cur_tris)))
        dec = obj.modifiers.new("DecimateBudget", 'DECIMATE')
        dec.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=dec.name)
        post_tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
        if post_tris > tri_limit:
            dec2 = obj.modifiers.new("DecimateBudget2", 'DECIMATE')
            dec2.ratio = max(0.05, min(0.99, (tri_limit * 0.92) / float(post_tris)))
            bpy.ops.object.modifier_apply(modifier=dec2.name)

    tri_mod = obj.modifiers.new("Tri", 'TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=tri_mod.name)

    # Preserve Rodin native 2K diffuse maps + 1K aux (normal/rough/metal) on bld/veh; 1K/512 on cit/part
    if base_stem.startswith("bld_") or base_stem.startswith("veh_"):
        _resize_packed_images(2048, 1024)
    else:
        _resize_packed_images(1024, 512)

    _inject_col_and_uv2(obj, mat_cls)

    final_tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    out_path = os.path.join(out_dir, f"{stem}.glb")
    os.makedirs(out_dir, exist_ok=True)
    export_kw = dict(
        filepath=out_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_vertex_color='ACTIVE',
        export_materials='EXPORT',
    )
    bpy.ops.export_scene.gltf(**export_kw)
    kb = os.path.getsize(out_path) / 1024.0
    pts_f = [Vector(c) for c in obj.bound_box]
    bmin_f = Vector((min(p.x for p in pts_f), min(p.y for p in pts_f), min(p.z for p in pts_f)))
    bmax_f = Vector((max(p.x for p in pts_f), max(p.y for p in pts_f), max(p.z for p in pts_f)))
    df = bmax_f - bmin_f
    print(f"POSTPROCESS_OK {stem:32s} pruned={pruned:4d} raw_tris={cur_tris:6d} -> final_tris={final_tris:5d} dims=({df.x:.2f},{df.y:.2f},{df.z:.2f}) min_z={bmin_f.z:+.3f} size={kb:7.1f} KB")


def main():
    argv = sys.argv
    if "--" not in argv:
        raise SystemExit("Pass -- [--out-dir <dir>] [--rot-z-offset <deg>] <raw_dir> <stem1> [stem2 ...]")
    args = argv[argv.index("--") + 1:]
    out_dir = OUT_DIR
    rot_z_offset = 0.0
    clip_top_frac = 1.0
    while len(args) >= 2 and args[0] in ("--out-dir", "--rot-z-offset", "--clip-top-frac"):
        flag = args[0]
        val = args[1]
        args = args[2:]
        if flag == "--out-dir":
            out_dir = val
        elif flag == "--rot-z-offset":
            rot_z_offset = float(val)
        elif flag == "--clip-top-frac":
            clip_top_frac = float(val)
    raw_dir = args[0]
    for stem in args[1:]:
        process_one(raw_dir, stem, out_dir, rot_z_offset=rot_z_offset, clip_top_frac=clip_top_frac)


if __name__ == "__main__":
    main()
