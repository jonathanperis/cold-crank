#!/usr/bin/env python3
"""Depth-buffered, normal-weighted multi-view camera projector (Option A).

Projects 4 pixel-locked Nano Banana 3 orthographic gouache paintings (front, right, back, left)
onto the clean hard-surface bld_boiler v2 UVMap, using exact float32 orthographic depth maps
for zero ghosting behind pipes/buttresses, normal cosine^4 weighting for zero grazing smears,
smooth fallback to v2 Cycles albedo in occluded crevices/flat roofs, and hard protection for
the glowing FireUV firebox & upright DialUV pressure gauges.

Usage:
  1. Run pure-Python projection + albedo blend:
     python3 tools/assets/studio/project_multiview_boiler.py --project <bench_dir>
  2. Pack projected albedo into bld_boiler_optA.glb via Blender:
     blender --background --factory-startup --python-exit-code 1 --python tools/assets/studio/project_multiview_boiler.py -- --export <bench_dir>
"""

import json
import os
import sys
import numpy as np


def _bilinear_sample(img: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    x0 = np.clip(np.floor(px).astype(np.int32), 0, w - 1)
    y0 = np.clip(np.floor(py).astype(np.int32), 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    fx = np.clip(px - x0, 0.0, 1.0)[..., None]
    fy = np.clip(py - y0, 0.0, 1.0)[..., None]
    c00 = img[y0, x0]
    c10 = img[y0, x1]
    c01 = img[y1, x0]
    c11 = img[y1, x1]
    return (c00 * (1 - fx) + c10 * fx) * (1 - fy) + (c01 * (1 - fx) + c11 * fx) * fy


def _bbox_from_mask(mask: np.ndarray):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def run_project(bench_dir: str):
    from PIL import Image, ImageFilter

    cam_meta = json.load(open(os.path.join(bench_dir, "ortho_cams.json"), "r", encoding="utf-8"))
    res = int(cam_meta["res"])
    ortho_scale = float(cam_meta["ortho_scale"])

    # Load UV-space geometry buffers (row-0 = BOTTOM matching Blender UV!)
    pos = np.load(os.path.join(bench_dir, "bake_pos.npy"))      # (H, W, 3)
    nrm = np.load(os.path.join(bench_dir, "bake_nrm.npy"))      # (H, W, 3)
    valid = np.load(os.path.join(bench_dir, "bake_valid.npy"))  # (H, W) bool
    bh, bw = pos.shape[:2]

    # Normalize normals safely
    nlen = np.linalg.norm(nrm, axis=2, keepdims=True)
    nrm_u = np.where(nlen > 1e-4, nrm / np.maximum(nlen, 1e-4), 0.0)

    # Load v2 albedo & emit (PIL row-0 = TOP -> flip vertically to match bake_pos/nrm!)
    v2_albedo_path = os.path.join(bench_dir, "v2_maps", "bld_boiler_albedo.jpg")
    v2_emit_path = os.path.join(bench_dir, "v2_maps", "bld_boiler_emit.png")
    v2_alb_srgb = np.array(Image.open(v2_albedo_path).convert("RGB").resize((bw, bh), Image.LANCZOS), dtype=np.float32) / 255.0
    v2_alb_lin = np.power(np.clip(v2_alb_srgb[::-1], 0.0, 1.0), 2.2)

    emit_srgb = np.array(Image.open(v2_emit_path).convert("RGB").resize((bw, bh), Image.LANCZOS), dtype=np.float32) / 255.0
    emit_mask = emit_srgb[::-1].max(axis=2) > 0.08

    # Protect both crisp upright enamel pressure gauges (front + side)
    g_front = np.array([-0.64, -1.45, 1.16], dtype=np.float32)
    g_side = np.array([1.17, -0.44, 1.32], dtype=np.float32)
    d_gf = np.linalg.norm(pos - g_front, axis=2)
    d_gs = np.linalg.norm(pos - g_side, axis=2)
    gauge_mask = (d_gf < 0.145) | (d_gs < 0.135)

    # Protect front_bulkhead behind firebox from orange-bar bleed (non-emissive cavity faces)
    firebox_cavity_mask = (
        (pos[:, :, 1] >= -1.46)
        & (pos[:, :, 1] <= -1.36)
        & (np.abs(pos[:, :, 0]) < 0.48)
        & (pos[:, :, 2] >= 0.20)
        & (pos[:, :, 2] <= 0.88)
        & (~emit_mask)
    )

    # Mild cross-view midtone RGB luminance matching anchored to "front" so 90° edges blend seamlessly!
    acc_rgb = np.zeros((bh, bw, 3), dtype=np.float32)
    acc_w = np.zeros((bh, bw), dtype=np.float32)
    anchor_med = None
    view_names = ("front", "right", "back", "left", "top")

    report = {}
    for vname in view_names:
        vinfo = cam_meta["views"][vname]
        paint_path = os.path.join(bench_dir, f"paint_{vname}.jpg")
        if not os.path.isfile(paint_path):
            paint_path = os.path.join(bench_dir, f"paint_{vname}.png")
        if not os.path.isfile(paint_path):
            raise FileNotFoundError(f"Missing painted view: paint_{vname}.jpg/.png in {bench_dir}")

        depth = np.load(os.path.join(bench_dir, f"ortho_depth_{vname}.npy"))  # row-0 = TOP
        alpha = np.load(os.path.join(bench_dir, f"ortho_alpha_{vname}.npy"))  # row-0 = TOP
        clay_mask = alpha >= 0.5
        tb = _bbox_from_mask(clay_mask)

        pim = Image.open(paint_path).convert("RGB")
        # Resize first to square matching ortho aspect? Crop tight to foreground bbox first!
        parr = np.array(pim, dtype=np.float32)
        # Non-white foreground mask (tolerant of slight off-white studio tints)
        corners = np.concatenate([parr[:12, :12].reshape(-1, 3), parr[:12, -12:].reshape(-1, 3),
                                  parr[-12:, :12].reshape(-1, 3), parr[-12:, -12:].reshape(-1, 3)], axis=0)
        bg = np.median(corners, axis=0)
        diff = np.linalg.norm(parr - bg[None, None, :], axis=2)
        # Use conservative threshold so snow edges stay included via slight gray contrast
        pmask = diff > 14.0
        # Strip isolated 1-2px dust via min->max morphological opening
        pmask_img = Image.fromarray((pmask.astype(np.uint8) * 255)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
        pb = _bbox_from_mask(np.array(pmask_img) > 127)
        if pb is None or tb is None:
            raise RuntimeError(f"Empty foreground bbox for view {vname}")

        # Rectify painted bbox onto exact clay foreground bbox
        cropped = pim.crop(pb)
        rect_w = tb[2] - tb[0]
        rect_h = tb[3] - tb[1]
        resized = cropped.resize((rect_w, rect_h), Image.LANCZOS)
        canvas = Image.new("RGB", (res, res), (255, 255, 255))
        canvas.paste(resized, (tb[0], tb[1]))
        rect_path = os.path.join(bench_dir, f"paint_{vname}_rect.jpg")
        canvas.save(rect_path, quality=94, optimize=True)

        # Compute mask IoU after bbox rectification
        carr = np.array(canvas, dtype=np.float32)
        cmask = np.linalg.norm(carr - bg[None, None, :], axis=2) > 14.0
        inter = float((cmask & clay_mask).sum())
        union = float((cmask | clay_mask).sum())
        iou = inter / max(1.0, union)

        # Save quick red/cyan alignment overlay for inspection
        ov = np.zeros((res, res, 3), dtype=np.uint8)
        ov[clay_mask] = [0, 180, 220]
        ov[cmask] = [240, 80, 40]
        ov[clay_mask & cmask] = [235, 235, 235]
        Image.fromarray(ov).save(os.path.join(bench_dir, f"iou_{vname}.png"))

        # Erode clay mask by 1px so background white never leaks onto silhouette rims
        eroded = np.array(Image.fromarray((clay_mask.astype(np.uint8) * 255)).filter(ImageFilter.MinFilter(3))) > 127

        # Cross-view midtone linear RGB normalization anchored to "front"
        lin_paint = np.power(np.clip(carr / 255.0, 0.0, 1.0), 2.2)
        luma = 0.2126 * lin_paint[:, :, 0] + 0.7152 * lin_paint[:, :, 1] + 0.0722 * lin_paint[:, :, 2]
        mid_mask = eroded & (luma > 0.04) & (luma < 0.55)
        gain = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        if mid_mask.sum() > 200:
            med_rgb = np.median(lin_paint[mid_mask], axis=0)
            if vname == "front":
                anchor_med = med_rgb
            elif anchor_med is not None:
                gain = np.clip(anchor_med / np.maximum(med_rgb, 1e-4), 0.82, 1.22).astype(np.float32)
                # Blend gain cleanly in midtones (protect pure snow highlights from yellowing!)
                snow_keep = _smoothstep(0.55, 0.82, luma)[..., None]
                eff_gain = gain[None, None, :] * (1.0 - snow_keep) + snow_keep
                lin_paint = np.clip(lin_paint * eff_gain, 0.0, 1.0)

        # Project all 2048x2048 world texels into this orthographic camera
        cam_pos = np.array(vinfo["location"], dtype=np.float32)
        cam_dir = np.array(vinfo["dir"], dtype=np.float32)
        cam_dir /= max(1e-6, np.linalg.norm(cam_dir))
        cam_right = np.array(vinfo["right"], dtype=np.float32)
        cam_up = np.array(vinfo["up"], dtype=np.float32)

        rel = pos - cam_pos[None, None, :]
        d = np.einsum("ijk,k->ij", rel, cam_dir)
        u_cam = np.einsum("ijk,k->ij", rel, cam_right) / ortho_scale + 0.5
        v_cam = 0.5 - np.einsum("ijk,k->ij", rel, cam_up) / ortho_scale
        px_f = u_cam * (res - 1)
        py_f = v_cam * (res - 1)
        in_frame = (px_f >= 1.0) & (px_f <= res - 2.0) & (py_f >= 1.0) & (py_f <= res - 2.0)
        px_i = np.clip(np.round(px_f).astype(np.int32), 0, res - 1)
        py_i = np.clip(np.round(py_f).astype(np.int32), 0, res - 1)

        vis = in_frame & eroded[py_i, px_i] & (d <= depth[py_i, px_i] + 0.048) & (~firebox_cavity_mask)
        ndot = np.maximum(0.0, np.einsum("ijk,k->ij", nrm_u, -cam_dir))
        sampled = _bilinear_sample(lin_paint, px_f, py_f)
        # Normal cosine^3 gives clean transitions while improving grazing coverage
        w_v = np.where(valid & vis & (ndot > 0.10), np.power(ndot, 3.0), 0.0)

        # Tighten white-background leak suppression so painted snow caps on top/ledges project cleanly!
        samp_luma = sampled.max(axis=2)
        v2_luma = v2_alb_lin.max(axis=2)
        leak_mask = (samp_luma > 0.94) & (v2_luma < 0.16)
        w_v = np.where(leak_mask, 0.0, w_v)

        acc_rgb += sampled * w_v[..., None]
        acc_w += w_v
        report[vname] = {
            "iou": round(iou, 4),
            "paint_bbox": pb,
            "clay_bbox": tb,
            "tone_gain": [round(float(g), 3) for g in gain],
            "covered_texels": int((w_v > 0.05).sum()),
        }
        print(f"[PROJ] {vname:5s} iou={iou:.4f} gain={[round(float(g), 3) for g in gain]} paint_bbox={pb} clay_bbox={tb} covered={(w_v > 0.05).sum()}")

    # Blend projected painting smoothly into tone-matched v2 Cycles albedo fallback
    proj_rgb = acc_rgb / np.maximum(acc_w[..., None], 1e-6)
    blend = _smoothstep(0.04, 0.28, acc_w)
    # Protect glowing firebox, crisp upright pressure gauges, and bulkhead behind firebox!
    blend = np.where(emit_mask | gauge_mask | firebox_cavity_mask, 0.0, blend)

    v2_luma_lin = 0.2126 * v2_alb_lin[:, :, 0] + 0.7152 * v2_alb_lin[:, :, 1] + 0.0722 * v2_alb_lin[:, :, 2]
    proj_luma_lin = 0.2126 * proj_rgb[:, :, 0] + 0.7152 * proj_rgb[:, :, 1] + 0.0722 * proj_rgb[:, :, 2]
    proj_mid = (
        valid
        & (blend > 0.5)
        & (~emit_mask)
        & (~gauge_mask)
        & (~firebox_cavity_mask)
        & (v2_luma_lin > 0.04)
        & (v2_luma_lin < 0.55)
        & (proj_luma_lin > 0.04)
        & (proj_luma_lin < 0.55)
    )
    v2_fallback_gain = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    if proj_mid.sum() > 200:
        v2_fallback_gain = np.clip(
            np.median(proj_rgb[proj_mid], axis=0) / np.maximum(np.median(v2_alb_lin[proj_mid], axis=0), 1e-4),
            0.85,
            1.30,
        ).astype(np.float32)
    snow_keep_v2 = _smoothstep(0.55, 0.82, v2_luma_lin)[..., None]
    eff_v2_gain = v2_fallback_gain[None, None, :] * (1.0 - snow_keep_v2) + snow_keep_v2
    v2_matched_lin = np.where(
        (emit_mask | gauge_mask)[..., None],
        v2_alb_lin,
        np.clip(v2_alb_lin * eff_v2_gain, 0.0, 1.0),
    )

    out_lin = v2_matched_lin * (1.0 - blend[..., None]) + proj_rgb * blend[..., None]

    # Deepen clerestory roof lid midtones to dark weathered charcoal-gunmetal (protecting frost rim highlights)
    lid_2k = (
        valid
        & (pos[:, :, 2] > 2.02)
        & (np.abs(pos[:, :, 0]) < 0.54)
        & (np.abs(pos[:, :, 1] + 0.05) < 0.64)
        & (nrm_u[:, :, 2] > 0.72)
    )
    if lid_2k.sum() > 0:
        lid_luma = 0.2126 * out_lin[:, :, 0] + 0.7152 * out_lin[:, :, 1] + 0.0722 * out_lin[:, :, 2]
        lid_snow_keep = _smoothstep(0.52, 0.80, lid_luma)
        lid_mult = 0.80 * (1.0 - lid_snow_keep) + lid_snow_keep
        out_lin = np.where(lid_2k[..., None], np.clip(out_lin * lid_mult[..., None], 0.0, 1.0), out_lin)

    out_srgb = np.clip(np.power(np.clip(out_lin, 0.0, 1.0), 1.0 / 2.2) * 255.0, 0, 255).astype(np.uint8)
    out_srgb_f = out_srgb.astype(np.float32) / 255.0
    front_bulkhead_max_rb = float((out_srgb_f[firebox_cavity_mask, 0] - out_srgb_f[firebox_cavity_mask, 2]).max()) if firebox_cavity_mask.sum() > 0 else 0.0

    # Calibrate matte upward-facing ORM (keeping R=AO untouched) to eliminate clerestory lid sky/key glare
    v2_orm_path = os.path.join(bench_dir, "v2_maps", "bld_boiler_orm.png")
    orm_img = np.array(Image.open(v2_orm_path).convert("RGB"), dtype=np.float32)[::-1] / 255.0
    oh, ow = orm_img.shape[:2]
    step_y = max(1, bh // oh)
    step_x = max(1, bw // ow)
    pos_o = pos[::step_y, ::step_x][:oh, :ow]
    nrm_o = nrm_u[::step_y, ::step_x][:oh, :ow]
    val_o = valid[::step_y, ::step_x][:oh, :ow]
    emit_o = emit_mask[::step_y, ::step_x][:oh, :ow]
    gauge_o = gauge_mask[::step_y, ::step_x][:oh, :ow]

    up_mask = val_o & (~emit_o) & (~gauge_o)
    top_up = _smoothstep(0.62, 0.90, nrm_o[:, :, 2])
    lid_o = (
        up_mask
        & (pos_o[:, :, 2] > 2.02)
        & (np.abs(pos_o[:, :, 0]) < 0.54)
        & (np.abs(pos_o[:, :, 1] + 0.05) < 0.64)
        & (nrm_o[:, :, 2] > 0.72)
    )
    g = orm_img[:, :, 1].copy()
    b = orm_img[:, :, 2].copy()
    g = np.where(up_mask, np.maximum(g, g + (0.86 - g) * top_up * 0.85), g)
    g = np.where(lid_o, np.maximum(g, 0.91), g)
    b = np.where(up_mask, b * (1.0 - 0.62 * top_up), b)
    b = np.where(lid_o, np.minimum(b, 0.04), b)
    orm_out = orm_img.copy()
    orm_out[:, :, 1] = np.clip(g, 0.0, 1.0)
    orm_out[:, :, 2] = np.clip(b, 0.0, 1.0)
    lid_orm_median = [round(float(v), 4) for v in np.median(orm_out[lid_o], axis=0)] if lid_o.sum() > 0 else [0.0, 0.0, 0.0]

    opt_maps_dir = os.path.join(bench_dir, "optA_maps")
    os.makedirs(opt_maps_dir, exist_ok=True)
    opt_orm_path = os.path.join(opt_maps_dir, "bld_boiler_orm.png")
    Image.fromarray(np.clip(orm_out[::-1] * 255.0, 0, 255).astype(np.uint8)).save(opt_orm_path)

    # Flip vertically back to top-down PIL image coordinates!
    out_path = os.path.join(bench_dir, "optA_albedo.jpg")
    Image.fromarray(out_srgb[::-1]).save(out_path, quality=92, optimize=True)
    cov_pct = float((blend[valid] > 0.5).mean() * 100.0)
    fb_gain_list = [round(float(x), 3) for x in v2_fallback_gain]
    print(
        f"[PROJ] saved {out_path} projected_coverage={cov_pct:.1f}% "
        f"v2_fallback_gain={fb_gain_list} lid_orm_median={lid_orm_median} "
        f"front_bulkhead_max_rb={front_bulkhead_max_rb:.4f} (cavity_texels={int(firebox_cavity_mask.sum())})"
    )
    print(f"[PROJ] saved {opt_orm_path} report={json.dumps(report)}")
    with open(os.path.join(bench_dir, "optA_report.json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "coverage_pct": round(cov_pct, 2),
                "v2_fallback_gain": fb_gain_list,
                "lid_orm_median": lid_orm_median,
                "front_bulkhead_max_rb": round(front_bulkhead_max_rb, 4),
                "views": report,
            },
            f,
            indent=2,
        )


def run_export(bench_dir: str):
    import bpy

    blend_path = os.path.join(bench_dir, "bld_boiler_v2_base.blend")
    albedo_path = os.path.join(bench_dir, "optA_albedo.jpg")
    maps_dir = os.path.join(bench_dir, "v2_maps")
    norm_path = os.path.join(maps_dir, "bld_boiler_normal.png")
    opt_orm_path = os.path.join(bench_dir, "optA_maps", "bld_boiler_orm.png")
    orm_path = opt_orm_path if os.path.isfile(opt_orm_path) else os.path.join(maps_dir, "bld_boiler_orm.png")
    emit_path = os.path.join(maps_dir, "bld_boiler_emit.png")

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    obj.name = "bld_boiler_optA"

    # Rename UVMap.001 back to UVMap2 if glTF import renamed it
    if len(obj.data.uv_layers) >= 1:
        obj.data.uv_layers[0].name = "UVMap"
        obj.data.uv_layers.active_index = 0
        obj.data.uv_layers[0].active_render = True
    if len(obj.data.uv_layers) >= 2:
        obj.data.uv_layers[1].name = "UVMap2"

    obj.data.materials.clear()
    mat = bpy.data.materials.new("StudioHero_bld_boiler_optA")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    ta = nt.nodes.new("ShaderNodeTexImage")
    ia = bpy.data.images.load(albedo_path)
    ia.colorspace_settings.name = "sRGB"
    ia.pack()
    ta.image = ia
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tn = nt.nodes.new("ShaderNodeTexImage")
    inrm = bpy.data.images.load(norm_path)
    inrm.colorspace_settings.name = "Non-Color"
    inrm.pack()
    tn.image = inrm
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85
    nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    to = nt.nodes.new("ShaderNodeTexImage")
    iorm = bpy.data.images.load(orm_path)
    iorm.colorspace_settings.name = "Non-Color"
    iorm.pack()
    to.image = iorm
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    gltf_ng = bpy.data.node_groups.new("glTF Settings", "ShaderNodeTree")
    gltf_ng.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gltf_n = nt.nodes.new("ShaderNodeGroup")
    gltf_n.node_tree = gltf_ng
    gltf_n.name = "glTF Material Output"
    nt.links.new(sep.outputs["Red"], gltf_n.inputs["Occlusion"])

    if os.path.isfile(emit_path):
        te = nt.nodes.new("ShaderNodeTexImage")
        iem = bpy.data.images.load(emit_path)
        iem.colorspace_settings.name = "sRGB"
        iem.pack()
        te.image = iem
        nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0

    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0

    out_glb = os.path.join(bench_dir, "bld_boiler_optA.glb")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",
        export_image_format="AUTO",
    )
    print(f"[PROJ] exported {out_glb} size_kb={os.path.getsize(out_glb) / 1024.0:.1f}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if "--project" in argv:
        idx = argv.index("--project")
        run_project(argv[idx + 1])
    elif "--export" in argv:
        idx = argv.index("--export")
        run_export(argv[idx + 1])
    else:
        raise SystemExit("Usage: --project <bench_dir> | -- --export <bench_dir>")
