import math
import os
import time
import numpy as np
import bpy
import bmesh

"""
Candy 3D — 「废铁影子雕塑」大片圆润光滑金属板群组离线 Blender 构建脚本
========================================================================
功能说明：
1. 采用高精度连续有向距离场 (280x280 Catmull-Rom 平滑样条轮廓 SDF) 构建森林雄鹿、漫步亚洲象
   与重新设计的正立展翅雄鹰三正交视觉壳体，彻底消除像素体素化锯齿边缘。
2. 在连续 3D 壳体内用 16 片大跨度波浪金属板、双曲嵌套卵壳与中央主脊梁做平滑交集 (smax 柔化倒角)，
   通过向量化 Dual Surface Nets 与 Blender Smooth 修饰器平滑处理，形成浑然天成、圆润光滑的大片金属组合雕塑。
3. 导出带有三色调拉丝金属材质的 GLB 至 public/models/shadow-sculpture-plates-raw.glb。
"""

t0 = time.time()
RES = 280


def catmull_rom_closed(ctrl, steps_per_seg=12):
    n = len(ctrl)
    pts = []
    for i in range(n):
        p0 = ctrl[(i - 1) % n]
        p1 = ctrl[i]
        p2 = ctrl[(i + 1) % n]
        p3 = ctrl[(i + 2) % n]
        for s in range(steps_per_seg):
            t = s / steps_per_seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                (2 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
            )
            pts.append((x, y))
    return pts


def make_poly_sdf(pts):
    xs = np.linspace(0.5 / RES, 1.0 - 0.5 / RES, RES)[None, :]
    ys = np.linspace(0.5 / RES, 1.0 - 0.5 / RES, RES)[:, None]
    inside = np.zeros((RES, RES), dtype=bool)
    min_d2 = np.full((RES, RES), 1e9, dtype=np.float32)
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        cond = (y1 > ys) != (y2 > ys)
        if np.any(cond):
            x_int = (x2 - x1) * (ys - y1) / (y2 - y1 + 1e-12) + x1
            inside ^= cond & (xs < x_int)
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy + 1e-10
        t = np.clip(((xs - x1) * dx + (ys - y1) * dy) / l2, 0.0, 1.0)
        d2 = (xs - (x1 + t * dx)) ** 2 + (ys - (y1 + t * dy)) ** 2
        np.minimum(min_d2, d2, out=min_d2)
    d = np.sqrt(min_d2)
    return np.where(inside, -d, d)


def union_stroke_sdf(sdf, spine_pts, r_start, r_end=None):
    if r_end is None:
        r_end = r_start
    xs = np.linspace(0.5 / RES, 1.0 - 0.5 / RES, RES)[None, :]
    ys = np.linspace(0.5 / RES, 1.0 - 0.5 / RES, RES)[:, None]
    m = len(spine_pts)
    for i in range(m - 1):
        x1, y1 = spine_pts[i]
        x2, y2 = spine_pts[i + 1]
        r = r_start + (r_end - r_start) * ((i + 0.5) / max(1, m - 1))
        pad = r + 0.03
        minx = max(0, int((min(x1, x2) - pad) * RES) - 1)
        maxx = min(RES, int((max(x1, x2) + pad) * RES) + 2)
        miny = max(0, int((min(y1, y2) - pad) * RES) - 1)
        maxy = min(RES, int((max(y1, y2) + pad) * RES) + 2)
        if minx >= maxx or miny >= maxy:
            continue
        subx = xs[:, minx:maxx]
        suby = ys[miny:maxy, :]
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy + 1e-10
        t = np.clip(((subx - x1) * dx + (suby - y1) * dy) / l2, 0.0, 1.0)
        d = np.sqrt((subx - (x1 + t * dx)) ** 2 + (suby - (y1 + t * dy)) ** 2) - r
        np.minimum(sdf[miny:maxy, minx:maxx], d, out=sdf[miny:maxy, minx:maxx])


def smin_sdf(a, b, k=0.008):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


def build_stag_sdf():
    sdf = make_poly_sdf(
        catmull_rom_closed(
            [
                (0.16, 0.39), (0.21, 0.48), (0.36, 0.49), (0.47, 0.48),
                (0.51, 0.56), (0.54, 0.65), (0.54, 0.72), (0.59, 0.75),
                (0.65, 0.72), (0.74, 0.69), (0.78, 0.65), (0.75, 0.61),
                (0.65, 0.61), (0.62, 0.53), (0.61, 0.39), (0.54, 0.31),
                (0.41, 0.31), (0.28, 0.32), (0.18, 0.34),
            ],
            10,
        )
    )
    s_extra = np.full_like(sdf, 1e6)
    union_stroke_sdf(s_extra, [(0.10, 0.055), (0.89, 0.055)], 0.017)
    union_stroke_sdf(s_extra, [(0.17, 0.43), (0.13, 0.47), (0.10, 0.51)], 0.017, 0.011)
    union_stroke_sdf(s_extra, [(0.55, 0.72), (0.50, 0.76), (0.46, 0.78)], 0.015, 0.010)
    for leg in [
        [(0.20, 0.36), (0.14, 0.22), (0.11, 0.06)],
        [(0.32, 0.33), (0.35, 0.20), (0.39, 0.06)],
        [(0.53, 0.34), (0.59, 0.20), (0.62, 0.06)],
        [(0.60, 0.36), (0.77, 0.22), (0.87, 0.06)],
    ]:
        union_stroke_sdf(s_extra, leg, 0.023, 0.013)
    for ant in [
        [(0.57, 0.73), (0.53, 0.80), (0.48, 0.85), (0.44, 0.88)],
        [(0.53, 0.79), (0.48, 0.82), (0.44, 0.83)],
        [(0.54, 0.81), (0.58, 0.85), (0.60, 0.88)],
        [(0.58, 0.75), (0.65, 0.79), (0.70, 0.83)],
    ]:
        union_stroke_sdf(s_extra, ant, 0.014, 0.009)
    return smin_sdf(sdf, s_extra, 0.009)


def build_elephant_sdf():
    sdf = make_poly_sdf(
        catmull_rom_closed(
            [
                (0.14, 0.37), (0.18, 0.51), (0.33, 0.60), (0.46, 0.63),
                (0.54, 0.68), (0.62, 0.70), (0.69, 0.65), (0.72, 0.56),
                (0.67, 0.44), (0.56, 0.35), (0.43, 0.31), (0.26, 0.31),
            ],
            10,
        )
    )
    s_extra = np.full_like(sdf, 1e6)
    union_stroke_sdf(s_extra, [(0.21, 0.055), (0.53, 0.055)], 0.018)
    union_stroke_sdf(s_extra, [(0.52, 0.55), (0.46, 0.64)], 0.068, 0.058)
    for leg in [
        [(0.26, 0.34), (0.25, 0.06)],
        [(0.34, 0.33), (0.35, 0.06)],
        [(0.42, 0.33), (0.43, 0.06)],
        [(0.50, 0.35), (0.50, 0.06)],
    ]:
        union_stroke_sdf(s_extra, leg, 0.034, 0.030)
    union_stroke_sdf(s_extra, [(0.19, 0.40), (0.17, 0.30), (0.17, 0.22)], 0.018, 0.013)
    union_stroke_sdf(
        s_extra, [(0.67, 0.57), (0.73, 0.66), (0.73, 0.77), (0.68, 0.85), (0.60, 0.88)], 0.035, 0.018
    )
    union_stroke_sdf(s_extra, [(0.65, 0.48), (0.73, 0.50), (0.78, 0.54)], 0.016, 0.008)
    return smin_sdf(sdf, s_extra, 0.009)


def build_eagle_sdf():
    sdf = make_poly_sdf(
        catmull_rom_closed(
            [
                (0.51, 0.35), (0.47, 0.48), (0.46, 0.62), (0.50, 0.74),
                (0.56, 0.74), (0.60, 0.61), (0.59, 0.48), (0.57, 0.35),
            ],
            10,
        )
    )
    s_head = make_poly_sdf(
        catmull_rom_closed(
            [
                (0.49, 0.73), (0.495, 0.81), (0.54, 0.845), (0.60, 0.84),
                (0.64, 0.81), (0.635, 0.77), (0.605, 0.795), (0.575, 0.79), (0.565, 0.73),
            ],
            10,
        )
    )
    s_tail = make_poly_sdf(
        catmull_rom_closed(
            [
                (0.50, 0.38), (0.44, 0.23), (0.49, 0.25), (0.54, 0.22),
                (0.59, 0.25), (0.64, 0.23), (0.58, 0.38),
            ],
            10,
        )
    )
    s_lw = make_poly_sdf(
        catmull_rom_closed(
            [
                (0.48, 0.65), (0.37, 0.70), (0.24, 0.71), (0.15, 0.67),
                (0.20, 0.57), (0.30, 0.50), (0.40, 0.48), (0.48, 0.49),
            ],
            10,
        )
    )
    s_rw = make_poly_sdf(
        catmull_rom_closed(
            [
                (0.58, 0.65), (0.68, 0.70), (0.79, 0.71), (0.86, 0.67),
                (0.81, 0.57), (0.73, 0.50), (0.64, 0.48), (0.57, 0.49),
            ],
            10,
        )
    )
    sdf = smin_sdf(sdf, s_head, 0.008)
    sdf = smin_sdf(sdf, s_tail, 0.008)
    sdf = smin_sdf(sdf, s_lw, 0.010)
    sdf = smin_sdf(sdf, s_rw, 0.010)
    s_feathers = np.full_like(sdf, 1e6)
    for sx, sy, cx, cy, tx, ty in [
        (0.22, 0.68, 0.16, 0.70, 0.11, 0.69),
        (0.20, 0.64, 0.14, 0.65, 0.10, 0.62),
        (0.20, 0.59, 0.15, 0.59, 0.12, 0.55),
        (0.22, 0.55, 0.18, 0.52, 0.16, 0.48),
        (0.79, 0.68, 0.85, 0.70, 0.89, 0.69),
        (0.81, 0.64, 0.86, 0.65, 0.90, 0.62),
        (0.80, 0.59, 0.85, 0.59, 0.88, 0.55),
        (0.78, 0.55, 0.82, 0.52, 0.85, 0.48),
    ]:
        union_stroke_sdf(s_feathers, [(sx, sy), (cx, cy), (tx, ty)], 0.020, 0.011)
    sdf = smin_sdf(sdf, s_feathers, 0.007)
    return sdf[::-1, :].copy()


def smax_world(a, b, k=0.025):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h + k * h * (1.0 - h)


def surface_nets(field, span=3.0):
    G = field.shape[0]
    half = span * 0.5
    step = span / (G - 1)
    inside = field <= 0.0

    c000 = inside[:-1, :-1, :-1]; c001 = inside[:-1, :-1, 1:]
    c010 = inside[:-1, 1:, :-1]; c011 = inside[:-1, 1:, 1:]
    c100 = inside[1:, :-1, :-1]; c101 = inside[1:, :-1, 1:]
    c110 = inside[1:, 1:, :-1]; c111 = inside[1:, 1:, 1:]

    s = c000.astype(np.uint8) + c001 + c010 + c011 + c100 + c101 + c110 + c111
    active = (s > 0) & (s < 8)
    ay, az, ax = np.where(active)
    if len(ay) == 0:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 4), dtype=np.int32)

    corners_offsets = [(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1)]
    edges = [(0,1),(2,3),(4,5),(6,7),(0,2),(1,3),(4,6),(5,7),(0,4),(1,5),(2,6),(3,7)]
    vals = [field[ay + dy, az + dz, ax + dx] for (dy, dz, dx) in corners_offsets]
    sum_pos = np.zeros((len(ay), 3), dtype=np.float32)
    cnt = np.zeros(len(ay), dtype=np.float32)
    for e0, e1 in edges:
        v0 = vals[e0]
        v1 = vals[e1]
        cross = (v0 <= 0.0) != (v1 <= 0.0)
        if not np.any(cross):
            continue
        p0 = np.array(corners_offsets[e0], dtype=np.float32)
        p1 = np.array(corners_offsets[e1], dtype=np.float32)
        t = np.zeros_like(v0)
        denom = v0[cross] - v1[cross]
        safe = np.where(np.abs(denom) > 1e-8, v0[cross] / np.where(np.abs(denom) > 1e-8, denom, 1.0), 0.5)
        t[cross] = np.clip(safe, 0.0, 1.0)
        p_interp = p0 + t[:, None] * (p1 - p0)
        sum_pos[cross, 0] += p_interp[cross, 2]
        sum_pos[cross, 1] += p_interp[cross, 0]
        sum_pos[cross, 2] += p_interp[cross, 1]
        cnt[cross] += 1.0

    local = sum_pos / np.maximum(cnt[:, None], 1.0)
    verts = np.empty((len(ay), 3), dtype=np.float32)
    verts[:, 0] = (ax + local[:, 0]) * step - half
    verts[:, 1] = (ay + local[:, 1]) * step - half
    verts[:, 2] = (az + local[:, 2]) * step - half

    vid_grid = np.full((G - 1, G - 1, G - 1), -1, dtype=np.int32)
    vid_grid[ay, az, ax] = np.arange(len(ay), dtype=np.int32)

    quads = []
    ex_y, ex_z, ex_x = np.where(inside[1:-1, 1:-1, :-1] != inside[1:-1, 1:-1, 1:])
    ex_y += 1; ex_z += 1
    v00 = vid_grid[ex_y - 1, ex_z - 1, ex_x]; v10 = vid_grid[ex_y, ex_z - 1, ex_x]
    v11 = vid_grid[ex_y, ex_z, ex_x]; v01 = vid_grid[ex_y - 1, ex_z, ex_x]
    valid = (v00 >= 0) & (v10 >= 0) & (v11 >= 0) & (v01 >= 0)
    if np.any(valid):
        flip = inside[ex_y[valid], ex_z[valid], ex_x[valid]]
        q = np.stack([v00[valid], v01[valid], v11[valid], v10[valid]], axis=1)
        q[~flip] = q[~flip][:, ::-1]
        quads.append(q)

    ey_y, ey_z, ey_x = np.where(inside[:-1, 1:-1, 1:-1] != inside[1:, 1:-1, 1:-1])
    ey_z += 1; ey_x += 1
    v00 = vid_grid[ey_y, ey_z - 1, ey_x - 1]; v10 = vid_grid[ey_y, ey_z - 1, ey_x]
    v11 = vid_grid[ey_y, ey_z, ey_x]; v01 = vid_grid[ey_y, ey_z, ey_x - 1]
    valid = (v00 >= 0) & (v10 >= 0) & (v11 >= 0) & (v01 >= 0)
    if np.any(valid):
        flip = inside[ey_y[valid], ey_z[valid], ey_x[valid]]
        q = np.stack([v00[valid], v10[valid], v11[valid], v01[valid]], axis=1)
        q[~flip] = q[~flip][:, ::-1]
        quads.append(q)

    ez_y, ez_z, ez_x = np.where(inside[1:-1, :-1, 1:-1] != inside[1:-1, 1:, 1:-1])
    ez_y += 1; ez_x += 1
    v00 = vid_grid[ez_y - 1, ez_z, ez_x - 1]; v10 = vid_grid[ez_y - 1, ez_z, ez_x]
    v11 = vid_grid[ez_y, ez_z, ez_x]; v01 = vid_grid[ez_y, ez_z, ez_x - 1]
    valid = (v00 >= 0) & (v10 >= 0) & (v11 >= 0) & (v01 >= 0)
    if np.any(valid):
        flip = inside[ez_y[valid], ez_z[valid], ez_x[valid]]
        q = np.stack([v00[valid], v01[valid], v11[valid], v10[valid]], axis=1)
        q[~flip] = q[~flip][:, ::-1]
        quads.append(q)

    all_quads = np.concatenate(quads, axis=0) if quads else np.zeros((0, 4), dtype=np.int32)
    return verts, all_quads


def remove_tiny_islands(obj, min_verts=120):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    to_delete = []
    for v in bm.verts:
        if v.index in visited:
            continue
        comp = []
        stack = [v]
        visited.add(v.index)
        while stack:
            curr = stack.pop()
            comp.append(curr)
            for e in curr.link_edges:
                nb = e.other_vert(curr)
                if nb.index not in visited:
                    visited.add(nb.index)
                    stack.append(nb)
        if len(comp) < min_verts:
            to_delete.extend(comp)
    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="VERTS")
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    sdf_z = build_stag_sdf()
    sdf_x = build_elephant_sdf()
    sdf_y = build_eagle_sdf()

    G = 120
    span = 3.0
    idx = np.clip((np.linspace(0, RES - 1, G)).astype(int), 0, RES - 1)
    sz_w = sdf_z[np.ix_(idx, idx)] * span
    sx_w = sdf_x[np.ix_(idx, idx)] * span
    sy_w = sdf_y[np.ix_(idx, idx)] * span

    hull_w = smax_world(smax_world(sz_w[:, None, :], sx_w[:, :, None], 0.028), sy_w[None, :, :], 0.028)
    lin = np.linspace(-span * 0.5, span * 0.5, G, dtype=np.float32)
    WY, WZ, WX = np.meshgrid(lin, lin, lin, indexing="ij")

    plates = []
    for r_target, t_r in [(0.34, 0.15), (0.72, 0.15), (1.12, 0.145)]:
        dist_c = np.sqrt((WX - 0.05) ** 2 + (WY + 0.04) ** 2 + (WZ - 0.04) ** 2) + 0.08 * np.sin(
            WX * 2.2 + WZ * 1.8
        )
        plates.append(np.abs(dist_c - r_target) - t_r)
    for off in np.linspace(-1.05, 1.05, 6):
        s = (0.58 * WX + 0.56 * WY + 0.59 * WZ) - off - 0.22 * np.sin(WX * 1.8 - WY * 1.5)
        plates.append(np.abs(s) - 0.125)
    for off in np.linspace(-1.05, 1.05, 6):
        s = (-0.56 * WX + 0.60 * WY + 0.57 * WZ) - off + 0.22 * np.cos(WZ * 1.8 + WY * 1.4)
        plates.append(np.abs(s) - 0.125)
    wing_arch = np.abs(WY - 0.18 + 0.35 * WZ - 0.18 * np.cos(WX * 1.6)) - 0.145
    plates.append(wing_arch)
    spine_r = np.sqrt((WX - 0.08 * np.sin(WY * 1.4)) ** 2 + (WZ - 0.06 * np.cos(WY * 1.3)) ** 2) - 0.23
    plates.append(spine_r)

    def make_mat(name, col, rough):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.90
        bsdf.inputs["Roughness"].default_value = rough
        return m

    mats = [
        make_mat("SH_SculptGunmetal", (0.29, 0.33, 0.39), 0.20),
        make_mat("SH_SculptTitanium", (0.50, 0.54, 0.60), 0.16),
        make_mat("SH_SculptBronze", (0.43, 0.36, 0.30), 0.22),
    ]

    root = bpy.data.objects.new("SHADOW_SculpturePlatesRoot", None)
    bpy.context.collection.objects.link(root)

    for i, shell_sdf in enumerate(plates):
        plate_sdf = smax_world(hull_w, shell_sdf, 0.024)
        if not np.any(plate_sdf <= 0.0):
            continue
        verts, quads = surface_nets(plate_sdf, span)
        if len(verts) < 16 or len(quads) < 12:
            continue

        mesh = bpy.data.meshes.new(f"PlateMesh_{i:02d}")
        bl_verts = np.stack([verts[:, 0], -verts[:, 2], verts[:, 1]], axis=1)
        mesh.from_pydata(bl_verts.tolist(), [], quads.tolist())
        mesh.update()

        obj = bpy.data.objects.new(f"SculptPlate_{i:02d}", mesh)
        bpy.context.collection.objects.link(obj)
        remove_tiny_islands(obj, 120)
        if len(obj.data.vertices) < 35:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue

        obj.data.materials.append(mats[i % 3])
        mod_sm = obj.modifiers.new("Smooth", "SMOOTH")
        mod_sm.factor = 0.62
        mod_sm.iterations = 10
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_smooth()
        bpy.ops.object.convert(target="MESH")
        obj.select_set(False)
        obj.parent = root

    out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    out_raw = os.path.join(out_dir, "shadow-sculpture-plates-raw.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_raw,
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_normals=True,
        export_apply=True,
    )
    print(f"[build_shadow_sculpture_plates] Exported {out_raw} in {time.time() - t0:.2f}s")


if __name__ == "__main__":
    build()
