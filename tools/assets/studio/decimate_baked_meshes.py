#!/usr/bin/env python3
"""Deterministic Blender 5.3.0 decimation pipeline for all 39 baked-PBR GLBs.

Reads pristine enhanced backups from --backup-dir (defaults to scratch/glb_backup_enhanced)
so repeated runs are 100% idempotent, and writes optimized GLBs to src/game/assets/meshes/.

Targets:
  - bld_valve: 2,400 tris
  - other baked bld_*: 5,200 tris
  - baked veh_*: 4,800 tris
  - baked cit_*: 1,400 tris

Preserves embedded 2K PBR images, UVMap (TEXCOORD_0), UVMap2 (TEXCOORD_1 AO+curvature),
Col (COLOR_0), MikkTSpace tangents, and grounded pivots (-0.20 <= min_y <= 0.15).
Run with: blender --background --python-exit-code 1 --python tools/assets/studio/decimate_baked_meshes.py
"""

import argparse
import os
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MESH_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "meshes")
DEFAULT_BACKUP = "/Users/jonathanperis/.t3/userdata/providers/antigravity/ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32/antigravity-acp/brain/dfdf1874-9479-4f1e-ba64-018b5cb81d1c/scratch/glb_backup_enhanced"

PROCEDURAL_SKIP = {
    "bld_pipe", "bld_heated_pipe", "bld_rail_track",
    "part_radar_dish", "part_halftrack_turret", "part_raider_turret",
    "part_pipe_segment", "part_fire_plume", "part_smoke_puff", "part_tank_turret",
}


def target_tris_for(stem: str) -> int:
    if stem == "bld_valve":
        return 2400
    if stem.startswith("bld_"):
        return 5200
    if stem.startswith("veh_"):
        return 4800
    if stem.startswith("cit_"):
        return 1400
    return 4000


def count_tris(mesh_objs) -> int:
    total = 0
    for obj in mesh_objs:
        me = obj.data
        me.calc_loop_triangles()
        total += len(me.loop_triangles)
    return total


def bake_uv2_ao_curvature(obj):
    me = obj.data
    if len(me.uv_layers) == 0:
        me.uv_layers.new(name="UVMap")
    uv2 = me.uv_layers.get("UVMap2")
    if uv2 is None:
        uv2 = me.uv_layers.new(name="UVMap2")

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm, epsilon=0.0005)

    # 12 deterministic hemisphere sample directions (Fibonacci spiral)
    dirs = []
    n_rays = 12
    golden = 2.399963229728653
    for i in range(n_rays):
        z = (i + 0.5) / n_rays
        r = max(0.0, 1.0 - z * z) ** 0.5
        th = i * golden
        dirs.append(Vector((r * (0.0 + __import__("math").cos(th)), r * __import__("math").sin(th), z)))

    # Bounds span for adaptive ray distance
    if len(bm.verts) == 0:
        bm.free()
        return
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1.0)
    ray_dist = span * 0.35

    vert_ao = [1.0] * len(bm.verts)
    vert_curv = [0.0] * len(bm.verts)
    for vi, v in enumerate(bm.verts):
        n = v.normal
        if n.length_squared < 1e-6:
            continue
        n = n.normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        t1 = n.cross(up).normalized()
        t2 = n.cross(t1).normalized()
        orig = v.co + n * (span * 0.004)
        occ = 0.0
        for d in dirs:
            wd = (t1 * d.x + t2 * d.y + n * d.z).normalized()
            hit = bvh.ray_cast(orig, wd, ray_dist)
            if hit[0] is not None:
                occ += 1.0 - (hit[3] / ray_dist) * 0.5
        vert_ao[vi] = max(0.25, min(1.0, 1.0 - (occ / n_rays) * 0.82))

        max_ang = 0.0
        for e in v.link_edges:
            if len(e.link_faces) == 2:
                f0, f1 = e.link_faces
                dot = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                if dot < 0.96:
                    ang = (1.0 - dot) * 0.5
                    if ang > max_ang:
                        max_ang = ang
        vert_curv[vi] = max(0.0, min(1.0, max_ang * 1.8))

    uv_layer = bm.loops.layers.uv.get("UVMap2")
    if uv_layer is None:
        uv_layer = bm.loops.layers.uv.new("UVMap2")
    for f in bm.faces:
        for lp in f.loops:
            vi = lp.vert.index
            lp[uv_layer].uv = (vert_ao[vi], vert_curv[vi])
    bm.to_mesh(me)
    bm.free()
    me.update()


def has_valid_uv2(me) -> bool:
    uv2 = me.uv_layers.get("UVMap2")
    if uv2 is None or len(uv2.data) == 0:
        return False
    step = max(1, len(uv2.data) // 64)
    nonzero = sum(1 for i in range(0, len(uv2.data), step) if uv2.data[i].uv.x > 0.02)
    return nonzero >= 2


def ensure_vertex_color(me):
    if len(me.color_attributes) == 0:
        attr = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        for i in range(len(attr.data)):
            attr.data[i].color = (1.0, 1.0, 1.0, 1.0)
    me.color_attributes.active_color_index = 0
    me.color_attributes.render_color_index = 0


def ground_mesh_objs(mesh_objs):
    min_z = min((obj.matrix_world @ Vector(b)).z for obj in mesh_objs for b in obj.bound_box)
    if min_z < -0.18 or min_z > 0.14:
        for obj in mesh_objs:
            obj.location.z -= min_z
        bpy.context.view_layer.update()


def apply_decimate(obj, target_tris: int, use_uv_delimit: bool):
    me = obj.data
    me.calc_loop_triangles()
    cur = len(me.loop_triangles)
    if cur <= target_tris:
        return
    ratio = max(0.05, min(1.0, float(target_tris) / float(cur)))
    mod = obj.modifiers.new(name="DecimateOpt", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    mod.delimit = {"UV"} if use_uv_delimit else set()
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)


def process_one(src_path: str, dst_path: str, stem: str):
    target = target_tris_for(stem)

    def load_fresh():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=src_path)
        objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        return objs

    objs = load_fresh()
    orig_tris = count_tris(objs)
    if orig_tris == 0:
        raise RuntimeError(f"No triangles in {src_path}")

    # Pass 1: preserve UV chart boundaries cleanly
    for obj in objs:
        per_target = max(120, int(round(target * (len(obj.data.polygons) / max(1, sum(len(x.data.polygons) for x in objs))))))
        apply_decimate(obj, per_target, use_uv_delimit=True)
    post_tris = count_tris(objs)

    # Pass 2: if fragmented photogrammetry UV seams blocked decimation, reload and collapse cleanly with interpolated UVs
    if post_tris > int(target * 1.30):
        objs = load_fresh()
        for obj in objs:
            per_target = max(120, int(round(target * (len(obj.data.polygons) / max(1, sum(len(x.data.polygons) for x in objs))))))
            apply_decimate(obj, per_target, use_uv_delimit=False)
        post_tris = count_tris(objs)
        mode = "FREE_UV"
    else:
        mode = "DELIM_UV"

    for obj in objs:
        me = obj.data
        ensure_vertex_color(me)
        if not has_valid_uv2(me):
            bake_uv2_ao_curvature(obj)
        # Ensure primary UVMap is active for export
        if len(me.uv_layers) > 0:
            me.uv_layers[0].active = True
            me.uv_layers[0].active_render = True

    ground_mesh_objs(objs)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=dst_path,
        export_format="GLB",
        use_selection=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
    )
    print(f"DECIMATED {stem:24s} {orig_tris:6d} -> {post_tris:5d} tris (target={target:4d}, mode={mode})")
    return orig_tris, post_tris


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--backup-dir", default=DEFAULT_BACKUP)
    parser.add_argument("--only", default="")
    args = parser.parse_args(argv)

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    files = sorted(f for f in os.listdir(args.backup_dir) if f.endswith(".glb"))
    total_before = 0
    total_after = 0
    count = 0
    for fn in files:
        stem = os.path.splitext(fn)[0]
        if stem in PROCEDURAL_SKIP:
            continue
        if only and stem not in only:
            continue
        b, a = process_one(os.path.join(args.backup_dir, fn), os.path.join(MESH_DIR, fn), stem)
        total_before += b
        total_after += a
        count += 1
    pct = (1.0 - (total_after / max(1, total_before))) * 100.0
    print(f"DECIMATE_DONE count={count} total={total_before} -> {total_after} tris (-{pct:.1f}%)")


if __name__ == "__main__":
    main()
