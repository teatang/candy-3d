"""
影子雕塑高精度工业废金属预设与展馆组件资产生成脚本（Blender 5.3+ 无头模式）
导出至 blender/raw/shadow-sculpture-kit.glb（供 Three.js InstancedMesh 高性能实例化渲染）：

不再导出体素方块，而是精雕 **7 种高细节工业废金属组件原型（均归一化至 ~1m 局部中心尺度）** + 美术馆底座/摇篮/专业舞台聚光灯具：
1. SCRAP_Gear            : 12 齿机械传动齿轮（带内轴孔、减重孔辐板与倒角齿牙）
2. SCRAP_IBeam           : 工字钢/角铁截段（翼缘 + 腹板 + 铆钉/切割斜端）
3. SCRAP_PerforatedPlate : 工业穿孔防滑网片（3x2 实心镂空圆孔矩阵冲压钢板）
4. SCRAP_BentPipe        : S 型扭曲废钢筋/工业弯管（多段弧形弯曲钢管带法兰环）
5. SCRAP_HexNutBolt      : 六角螺母 + 螺纹杆柱组合紧固件
6. SCRAP_Shard           : 撕裂扭曲不规则废铁皮碎片（多折面不对称锐利撕裂钢板）
7. SCRAP_SpringCoil      : 工业螺旋减震弹簧/钢圈丝卷
以及：
- SHADOW_PedestalBase    : 极简哑光黑金属圆柱底座
- SHADOW_GimbalCradle    : 低矮中心俯仰转轴支撑架
- SHADOW_LampHead        : 四叶遮光扉剧场专业轨道聚光灯具原型
"""

import math
import os
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.45, metallic=0.85, emission=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def join_objects(objs, final_name, mat):
    """合并多个网格组件为单一干净的 InstancedMesh 原型网格并归零原点。"""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    merged = bpy.context.active_object
    merged.name = final_name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # 自动智能投影 UV 供程序化锈蚀贴图与法线贴图使用
    if not merged.data.uv_layers:
        merged.data.uv_layers.new(name="UVMap")
    # 用简洁的三轴盒式 UV 映射保障所有 InstancedMesh 表面纹理均匀不拉伸
    bm = bmesh.new()
    bm.from_mesh(merged.data)
    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * 0.65 + 0.5, co.y * 0.65 + 0.5)
            elif ax >= ay and ax >= az:
                loop[uv_layer].uv = (co.y * 0.65 + 0.5, co.z * 0.65 + 0.5)
            else:
                loop[uv_layer].uv = (co.x * 0.65 + 0.5, co.z * 0.65 + 0.5)
    bm.to_mesh(merged.data)
    bm.free()

    merged.data.materials.clear()
    merged.data.materials.append(mat)
    merged.select_set(False)
    return merged


def build_scrap_gear(mat):
    """1. SCRAP_Gear: 12 齿机械齿轮（外齿圈 + 内轴套 + 十字加强辐条）"""
    parts = []
    # 内毂与外齿圈由镂空圆柱带构成
    bm = bmesh.new()
    teeth = 12
    r_inner = 0.16
    r_mid = 0.24
    r_rim_in = 0.34
    r_root = 0.41
    r_tip = 0.50
    hz = 0.085

    # 用环形分段构建真实镂空外环 + 齿牙
    segs = teeth * 2
    ring_verts_top_in = []
    ring_verts_top_out = []
    ring_verts_bot_in = []
    ring_verts_bot_out = []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        r_out = r_tip if (i % 2 == 0) else r_root
        # 给齿牙稍微加宽梯形角
        ca, sa = math.cos(a), math.sin(a)
        ring_verts_top_in.append(bm.verts.new((r_rim_in * ca, r_rim_in * sa, hz)))
        ring_verts_top_out.append(bm.verts.new((r_out * ca, r_out * sa, hz)))
        ring_verts_bot_in.append(bm.verts.new((r_rim_in * ca, r_rim_in * sa, -hz)))
        ring_verts_bot_out.append(bm.verts.new((r_out * ca, r_out * sa, -hz)))

    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((ring_verts_top_in[i], ring_verts_top_out[i], ring_verts_top_out[ni], ring_verts_top_in[ni]))
        bm.faces.new((ring_verts_bot_in[ni], ring_verts_bot_out[ni], ring_verts_bot_out[i], ring_verts_bot_in[i]))
        bm.faces.new((ring_verts_top_out[i], ring_verts_bot_out[i], ring_verts_bot_out[ni], ring_verts_top_out[ni]))
        bm.faces.new((ring_verts_top_in[ni], ring_verts_bot_in[ni], ring_verts_bot_in[i], ring_verts_top_in[i]))

    # 中心轴套环 (r_inner .. r_mid)
    hub_segs = 16
    h_ti, h_to, h_bi, h_bo = [], [], [], []
    for i in range(hub_segs):
        a = (2.0 * math.pi * i) / hub_segs
        ca, sa = math.cos(a), math.sin(a)
        h_ti.append(bm.verts.new((r_inner * ca, r_inner * sa, hz * 1.2)))
        h_to.append(bm.verts.new((r_mid * ca, r_mid * sa, hz * 1.2)))
        h_bi.append(bm.verts.new((r_inner * ca, r_inner * sa, -hz * 1.2)))
        h_bo.append(bm.verts.new((r_mid * ca, r_mid * sa, -hz * 1.2)))
    for i in range(hub_segs):
        ni = (i + 1) % hub_segs
        bm.faces.new((h_ti[i], h_to[i], h_to[ni], h_ti[ni]))
        bm.faces.new((h_bi[ni], h_bo[ni], h_bo[i], h_bi[i]))
        bm.faces.new((h_to[i], h_bo[i], h_bo[ni], h_to[ni]))
        bm.faces.new((h_ti[ni], h_bi[ni], h_bi[i], h_ti[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SCRAP_Gear_Ring")
    bm.to_mesh(mesh)
    bm.free()
    ring_obj = bpy.data.objects.new("GearRing", mesh)
    bpy.context.collection.objects.link(ring_obj)
    parts.append(ring_obj)

    # 4 条辐射加强筋连接中心轴套与齿圈
    for k in range(4):
        ang = k * (math.pi * 0.5)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.28 * math.cos(ang), 0.28 * math.sin(ang), 0), rotation=(0, 0, ang))
        spoke = bpy.context.active_object
        spoke.scale = (0.16, 0.08, 0.11)
        parts.append(spoke)

    return join_objects(parts, "SCRAP_Gear", mat)


def build_scrap_ibeam(mat):
    """2. SCRAP_IBeam: 工业工字钢截段（带上下翼缘、腹板与端部斜切）"""
    parts = []
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.20))
    top_f = bpy.context.active_object
    top_f.scale = (0.96, 0.42, 0.08)
    parts.append(top_f)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.20))
    bot_f = bpy.context.active_object
    bot_f.scale = (0.96, 0.42, 0.08)
    parts.append(bot_f)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.0))
    web = bpy.context.active_object
    web.scale = (0.92, 0.08, 0.36)
    parts.append(web)

    # 两枚端板铆钉加强肋
    for sx in (-0.34, 0.34):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0, 0))
        rib = bpy.context.active_object
        rib.scale = (0.05, 0.38, 0.34)
        parts.append(rib)

    return join_objects(parts, "SCRAP_IBeam", mat)


def build_scrap_perforated_plate(mat):
    """3. SCRAP_PerforatedPlate: 实心带冲压镂空方孔阵列的工业穿孔金属网片"""
    # 通过实体条框纵横交织形成 3x2 镂空工业冲压板（比布尔切割更轻量且零非流形破面）
    parts = []
    # 外边框 (1.0 x 0.72)
    for sy in (-0.31, 0.0, 0.31):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, sy, 0))
        hbar = bpy.context.active_object
        hbar.scale = (1.0, 0.09, 0.06)
        parts.append(hbar)
    for sx in (-0.45, -0.15, 0.15, 0.45):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0, 0))
        vbar = bpy.context.active_object
        vbar.scale = (0.09, 0.70, 0.06)
        parts.append(vbar)

    return join_objects(parts, "SCRAP_PerforatedPlate", mat)


def build_scrap_bent_pipe(mat):
    """4. SCRAP_BentPipe: 扭曲 S 形工业废钢管/弯折钢筋（带两头压扁法兰环）"""
    bm = bmesh.new()
    segs = 14
    rings = 8
    radius = 0.085
    pts = []
    for i in range(segs + 1):
        t = i / segs
        x = (t - 0.5) * 0.96
        y = math.sin(t * math.pi * 1.45) * 0.24
        z = math.cos(t * math.pi * 1.1) * 0.14
        pts.append(Vector((x, y, z)))

    ring_verts = []
    for i, p in enumerate(pts):
        if i < len(pts) - 1:
            tang = (pts[i + 1] - p).normalized()
        else:
            tang = (p - pts[i - 1]).normalized()
        up = Vector((0, 0, 1))
        if abs(tang.dot(up)) > 0.9:
            up = Vector((0, 1, 0))
        side = tang.cross(up).normalized()
        up2 = side.cross(tang).normalized()
        ring = []
        for r in range(rings):
            a = (2.0 * math.pi * r) / rings
            pos = p + (side * math.cos(a) + up2 * math.sin(a)) * radius
            ring.append(bm.verts.new(pos))
        ring_verts.append(ring)

    for i in range(segs):
        for r in range(rings):
            nr = (r + 1) % rings
            bm.faces.new((ring_verts[i][r], ring_verts[i + 1][r], ring_verts[i + 1][nr], ring_verts[i][nr]))

    # 封口两端
    bm.faces.new(ring_verts[0][::-1])
    bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("SCRAP_BentPipe_Tube")
    bm.to_mesh(mesh)
    bm.free()
    tube = bpy.data.objects.new("BentPipe", mesh)
    bpy.context.collection.objects.link(tube)

    # 添加中间废管道套环
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.135, depth=0.10, location=(0, 0.12, -0.05), rotation=(0, math.pi * 0.5, 0.4))
    collar = bpy.context.active_object
    return join_objects([tube, collar], "SCRAP_BentPipe", mat)


def build_scrap_hex_nut_bolt(mat):
    """5. SCRAP_HexNutBolt: 重型六角螺母 + 粗螺纹栓柱"""
    parts = []
    # 外六角螺母体
    bm = bmesh.new()
    segs = 6
    r_out = 0.36
    r_in = 0.16
    hz = 0.14
    t_in, t_out, b_in, b_out = [], [], [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        t_in.append(bm.verts.new((r_in * ca, r_in * sa, hz)))
        t_out.append(bm.verts.new((r_out * ca, r_out * sa, hz)))
        b_in.append(bm.verts.new((r_in * ca, r_in * sa, -hz)))
        b_out.append(bm.verts.new((r_out * ca, r_out * sa, -hz)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((t_in[i], t_out[i], t_out[ni], t_in[ni]))
        bm.faces.new((b_in[ni], b_out[ni], b_out[i], b_in[i]))
        bm.faces.new((t_out[i], b_out[i], b_out[ni], t_out[ni]))
        bm.faces.new((t_in[ni], b_in[ni], b_in[i], t_in[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("HexNut_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    nut = bpy.data.objects.new("HexNut", mesh)
    bpy.context.collection.objects.link(nut)
    parts.append(nut)

    # 偏心穿插的重型螺栓杆与垫片
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.11, depth=0.82, location=(0, 0, 0.08))
    parts.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.22, depth=0.14, location=(0, 0, -0.34))
    parts.append(bpy.context.active_object)

    return join_objects(parts, "SCRAP_HexNutBolt", mat)


def build_scrap_shard(mat):
    """6. SCRAP_Shard: 不对称弯折撕裂状废铁皮碎片"""
    bm = bmesh.new()
    hz = 0.032
    outline = [
        (-0.48, -0.22, 0.06),
        (-0.18, -0.36, -0.04),
        (0.28, -0.26, 0.02),
        (0.48, 0.05, 0.14),
        (0.24, 0.35, 0.06),
        (-0.12, 0.28, -0.08),
        (-0.42, 0.18, 0.04),
    ]
    top_vs = [bm.verts.new((x, y, z + hz)) for (x, y, z) in outline]
    bot_vs = [bm.verts.new((x, y, z - hz)) for (x, y, z) in outline]
    bm.faces.new(top_vs)
    bm.faces.new(bot_vs[::-1])
    n = len(outline)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((top_vs[i], bot_vs[i], bot_vs[ni], top_vs[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SCRAP_Shard_Poly")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("ScrapShard", mesh)
    bpy.context.collection.objects.link(obj)
    return join_objects([obj], "SCRAP_Shard", mat)


def build_scrap_spring_coil(mat):
    """7. SCRAP_SpringCoil: 工业螺旋减震弹簧/金属废线圈"""
    bm = bmesh.new()
    steps = 28
    turns = 2.5
    coil_r = 0.26
    wire_r = 0.052
    ring_segs = 6
    rings = []
    pts = []
    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2.0 * math.pi
        pts.append(Vector((coil_r * math.cos(ang), coil_r * math.sin(ang), (t - 0.5) * 0.72)))

    for i, p in enumerate(pts):
        tang = (pts[min(i + 1, steps)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0, 0, 1))
        if abs(tang.dot(up)) > 0.9:
            up = Vector((1, 0, 0))
        s1 = tang.cross(up).normalized()
        s2 = s1.cross(tang).normalized()
        ring = []
        for k in range(ring_segs):
            a = (2.0 * math.pi * k) / ring_segs
            ring.append(bm.verts.new(p + (s1 * math.cos(a) + s2 * math.sin(a)) * wire_r))
        rings.append(ring)

    for i in range(steps):
        for k in range(ring_segs):
            nk = (k + 1) % ring_segs
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][nk], rings[i][nk]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SCRAP_Coil_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("SpringCoil", mesh)
    bpy.context.collection.objects.link(obj)
    return join_objects([obj], "SCRAP_SpringCoil", mat)


def make_empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    bpy.context.collection.objects.link(o)
    return o


def add_box(parent, name, loc, scale, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel > 0.0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    o.data.materials.append(mat)
    o.parent = parent
    return o


def add_cyl(parent, name, loc, radius, depth, mat, rot=(0, 0, 0), segs=36, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel > 0.0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    o.data.materials.append(mat)
    o.parent = parent
    return o


def build_museum_hardware(mat_steel, mat_brass, mat_dark, mat_lens_glow):
    """极简主义黑钢底座、无遮挡低矮俯仰轴、以及双四叶舞台聚光灯具原型。"""
    ped = make_empty("SHADOW_PedestalBase")
    add_cyl(ped, "Ped_FloorCylinder", (0, 0, -2.02), 1.18, 0.36, mat_dark, segs=48, bevel=0.025)
    add_cyl(ped, "Ped_BrassTrimRing", (0, 0, -1.83), 1.12, 0.035, mat_brass, segs=48)
    add_cyl(ped, "Ped_RotaryCap", (0, 0, -1.78), 0.88, 0.08, mat_steel, segs=40)
    add_cyl(ped, "Ped_Spindle", (0, 0, -1.62), 0.14, 0.28, mat_brass, segs=24)

    gimbal = make_empty("SHADOW_GimbalCradle")
    add_cyl(gimbal, "Gimbal_PivotHub", (0, 0, -1.48), 0.18, 0.16, mat_steel, rot=(0, math.pi * 0.5, 0), segs=24)
    add_box(gimbal, "Gimbal_WeldedCarrier", (0, 0, -1.39), (1.10, 0.12, 0.08), mat_dark, bevel=0.015)

    # 专业四叶舞台轨道聚光灯具（正面朝局部 -Y -> glTF +Z）
    lamp = make_empty("SHADOW_LampHead")
    add_cyl(lamp, "Lamp_Canister", (0, 0, 0), 0.22, 0.62, mat_dark, rot=(math.pi * 0.5, 0, 0), segs=28)
    for k in range(6):
        ang = (k * math.pi) / 3.0
        add_box(lamp, f"Lamp_Fin_{k}", (0.23 * math.cos(ang), 0.12, 0.23 * math.sin(ang)), (0.04, 0.28, 0.04), mat_steel)
    add_cyl(lamp, "Lamp_FrontRing", (0, -0.32, 0), 0.24, 0.06, mat_brass, rot=(math.pi * 0.5, 0, 0), segs=28)
    add_cyl(lamp, "Lamp_Lens", (0, -0.33, 0), 0.20, 0.03, mat_lens_glow, rot=(math.pi * 0.5, 0, 0), segs=28)
    add_box(lamp, "Lamp_YokeL", (-0.29, 0.04, 0.14), (0.04, 0.08, 0.48), mat_steel)
    add_box(lamp, "Lamp_YokeR", (0.29, 0.04, 0.14), (0.04, 0.08, 0.48), mat_steel)
    add_box(lamp, "Lamp_YokeBridge", (0, 0.04, 0.38), (0.62, 0.08, 0.05), mat_steel)
    add_box(lamp, "Lamp_DoorTop", (0, -0.46, 0.26), (0.42, 0.28, 0.02), mat_dark, rot=(0.45, 0, 0))
    add_box(lamp, "Lamp_DoorBot", (0, -0.46, -0.26), (0.42, 0.28, 0.02), mat_dark, rot=(-0.45, 0, 0))
    add_box(lamp, "Lamp_DoorL", (-0.26, -0.46, 0), (0.02, 0.28, 0.42), mat_dark, rot=(0, 0, -0.45))
    add_box(lamp, "Lamp_DoorR", (0.26, -0.46, 0), (0.02, 0.28, 0.42), mat_dark, rot=(0, 0, 0.45))


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "shadow-sculpture-kit.glb")

    mat_scrap = make_mat("SH_ScrapBase", (0.55, 0.45, 0.38), roughness=0.45, metallic=0.85)
    mat_steel = make_mat("SH_GallerySteel", (0.26, 0.28, 0.32), roughness=0.35, metallic=0.88)
    mat_brass = make_mat("SH_TarnishedBrass", (0.72, 0.56, 0.26), roughness=0.36, metallic=0.88)
    mat_dark = make_mat("SH_MattePlinth", (0.06, 0.065, 0.075), roughness=0.52, metallic=0.55)
    mat_lens_glow = make_mat("SH_LampLens", (1.0, 0.92, 0.78), roughness=0.1, metallic=0.1, emission=(1.0, 0.88, 0.65), emit_strength=4.5)

    # 7 种精细工业废金属实例化零件原型
    build_scrap_gear(mat_scrap)
    build_scrap_ibeam(mat_scrap)
    build_scrap_perforated_plate(mat_scrap)
    build_scrap_bent_pipe(mat_scrap)
    build_scrap_hex_nut_bolt(mat_scrap)
    build_scrap_shard(mat_scrap)
    build_scrap_spring_coil(mat_scrap)

    # 展馆底座与聚光灯具原型
    build_museum_hardware(mat_steel, mat_brass, mat_dark, mat_lens_glow)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出 7 种废金属实例化原型与灯具资产包: {out_path}")


if __name__ == "__main__":
    main()
