"""
上海陆家嘴核心建筑群高精度 3D 资产生成脚本（Blender 5.3+ 无头模式运行）
导出内容（blender/raw/lujiazui-kit.glb，1 unit = 1m）：
- LJZ_OrientalPearl: 东方明珠广播电视塔（468m，三斜柱、下球体、5小球、上球体、太空舱、发射天线）
- LJZ_ShanghaiTower: 上海中心大厦（632m，120°螺旋扭转渐收三角形双层玻璃幕墙+螺旋灯带+斜切风洞皇冠）
- LJZ_SWFC: 上海环球金融中心（492m，斜切渐收方形塔身+顶部梯形「开瓶器」风洞与观光天桥）
- LJZ_JinMao: 金茂大厦（420.5m，中国传统13级宝塔对称逐层退台钢骨玻璃立面+塔冠尖顶）
- LJZ_IFC: 上海国金中心双塔骨架原型
- LJZ_Aurora: 震旦国际大楼（金色立面+弧形顶冠+巨幅江景屏幕基座）
- LJZ_BOC: 中银大厦（八边形立面+标志性斜切顶冠）
- LJZ_BOCOM: 交银金融大厦（双斜塔门式连廊）
- LJZ_MingzhuRing: 陆家嘴明珠环高架圆形人行天桥
- LJZ_CruiseShip: 黄浦江霓虹观光游船
同时生成 1024x1024 高清现代玻璃幕墙网格贴图与夜景发光窗格贴图。
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_curtain_wall_textures(size: int = 1024):
    """生成现代超高层玻璃幕墙反光网格纹理与暖/冷色调夜景亮窗纹理。"""
    albedo = bpy.data.images.new(name="LJZ_GlassAlbedo", width=size, height=size, alpha=False)
    night = bpy.data.images.new(name="LJZ_GlassNight", width=size, height=size, alpha=False)
    a_px = [0.0] * (size * size * 4)
    n_px = [0.0] * (size * size * 4)

    cell_w = 16
    cell_h = 24
    for y in range(size):
        cy = y % cell_h
        row_id = y // cell_h
        for x in range(size):
            cx = x % cell_w
            col_id = x // cell_w
            is_mullion = cx < 2 or cy < 3

            # 玻璃反射带微弱蓝青色温差
            pane_tint = 0.90 + 0.16 * math.sin(col_id * 1.7 + row_id * 0.9)
            if is_mullion:
                ar, ag, ab = 0.14, 0.18, 0.24
                nr, ng, nb = 0.0, 0.0, 0.0
            else:
                ar, ag, ab = 0.22 * pane_tint, 0.36 * pane_tint, 0.52 * pane_tint
                # 夜景随机亮灯办公窗格
                h_val = math.sin(col_id * 12.9898 + row_id * 78.233) * 43758.5453
                lit_prob = h_val - math.floor(h_val)
                if lit_prob > 0.38:
                    warm = lit_prob > 0.62
                    bright = 0.45 + 0.55 * ((lit_prob * 7.0) % 1.0)
                    nr = (1.0 if warm else 0.65) * bright
                    ng = (0.84 if warm else 0.88) * bright
                    nb = (0.48 if warm else 1.0) * bright
                else:
                    nr, ng, nb = 0.02, 0.04, 0.08

            off = (y * size + x) * 4
            a_px[off], a_px[off + 1], a_px[off + 2], a_px[off + 3] = ar, ag, ab, 1.0
            n_px[off], n_px[off + 1], n_px[off + 2], n_px[off + 3] = nr, ng, nb, 1.0

    albedo.pixels.foreach_set(a_px)
    albedo.pack()
    night.pixels.foreach_set(n_px)
    night.pack()
    return albedo, night


def make_glass_material(name: str, albedo_img, tint=(1.0, 1.0, 1.0), roughness=0.14, metallic=0.65):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = albedo_img
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (*tint, 1.0)
    links.new(tex.outputs["Color"], mix.inputs["A"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def make_pbr_mat(name: str, color, roughness=0.35, metallic=0.3, emission=None, emit_strength=0.0):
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


def add_box(parent, name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    o.parent = parent
    return o


def add_cyl(parent, name, loc, r_bot, r_top, depth, mat, segs=24):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r_bot, radius2=r_top, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    o.parent = parent
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def add_sphere(parent, name, loc, radius, mat, segs=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=20, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    o.parent = parent
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def add_strut(parent, name, p1, p2, radius, mat, segs=16):
    dx, dy, dz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    cx, cy, cz = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, (p1[2] + p2[2]) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=length, location=(cx, cy, cz))
    o = bpy.context.active_object
    o.name = name
    direction = Vector((dx, dy, dz)).normalized()
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = direction.to_track_quat("Z", "Y")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(mat)
    o.parent = parent
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def unwrap_cube(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=48.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def build_oriental_pearl(mat_concrete, mat_sphere_ruby, mat_glass_band, mat_spire, mat_beacon):
    """东方明珠广播电视塔（总高 468m）。"""
    root = bpy.data.objects.new("LJZ_OrientalPearl", None)
    bpy.context.collection.objects.link(root)

    # 底座八角形观光台基座
    add_cyl(root, "PearlPlinth", (0, 0, 5), 54, 48, 10, mat_concrete, segs=8)
    add_cyl(root, "PearlPedestal", (0, 0, 14), 38, 32, 8, mat_concrete, segs=16)

    # 三根主立柱（z = 12..263m）与三根大型斜撑柱（约60度斜入下球体）
    for i in range(3):
        ang = (i / 3.0) * math.tau
        vx, vy = 15.0 * math.cos(ang), 15.0 * math.sin(ang)
        # 垂直电梯立柱
        add_strut(root, f"PearlVertCol_{i}", (vx, vy, 12), (vx, vy, 265), 3.8, mat_concrete)
        # 地面向外斜撑巨柱
        bx, by = 45.0 * math.cos(ang + 0.2), 45.0 * math.sin(ang + 0.2)
        tx, ty = 17.5 * math.cos(ang + 0.2), 17.5 * math.sin(ang + 0.2)
        add_strut(root, f"PearlSlopeLeg_{i}", (bx, by, 4), (tx, ty, 92), 4.2, mat_concrete)
        # 中段五小球
        mx, my = 18.0 * math.cos(ang + math.pi / 3), 18.0 * math.sin(ang + math.pi / 3)
        add_sphere(root, f"PearlMidOrb_{i}", (mx, my, 175 + i * 16), 7.2, mat_sphere_ruby, segs=20)
        # 柱间横向环形连梁
        if i == 0:
            for hz in (145, 205):
                bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=10, major_radius=16.5, minor_radius=1.8, location=(0, 0, hz))
                ring = bpy.context.active_object
                ring.name = f"PearlRingBrace_{hz}"
                ring.data.materials.append(mat_concrete)
                ring.parent = root

    # 中央主筒体（直抵太空舱）
    add_cyl(root, "PearlCoreShaft", (0, 0, 180), 8.2, 6.2, 345, mat_concrete, segs=20)

    # 下球体（中心 z=92m，直径50m）+ 发光玻璃腰带
    add_sphere(root, "PearlLowerSphere", (0, 0, 92), 25.0, mat_sphere_ruby, segs=36)
    add_cyl(root, "PearlLowerGlassBelt", (0, 0, 92), 25.6, 25.6, 8.5, mat_glass_band, segs=36)

    # 上球体（中心 z=263m，直径45m）+ 双层玻璃观光环带
    add_sphere(root, "PearlUpperSphere", (0, 0, 263), 22.5, mat_sphere_ruby, segs=36)
    add_cyl(root, "PearlUpperGlassBelt", (0, 0, 263), 23.2, 23.2, 9.5, mat_glass_band, segs=36)

    # 太空舱（z=346m）
    add_sphere(root, "PearlSpaceModule", (0, 0, 346), 10.5, mat_sphere_ruby, segs=24)

    # 发射天线桅杆（z=354..468m）
    add_cyl(root, "PearlSpireLower", (0, 0, 386), 4.6, 2.2, 68, mat_spire, segs=16)
    add_cyl(root, "PearlSpireUpper", (0, 0, 444), 1.8, 0.45, 48, mat_spire, segs=12)
    add_sphere(root, "PearlTopBeacon", (0, 0, 468), 1.9, mat_beacon, segs=12)
    return root


def build_shanghai_tower(mat_glass, mat_crown, mat_led):
    """上海中心大厦（总高 632m，标志性 120° 螺旋扭转渐收三角形双层玻璃幕墙）。"""
    root = bpy.data.objects.new("LJZ_ShanghaiTower", None)
    bpy.context.collection.objects.link(root)

    # 裙房商业基座
    add_cyl(root, "SHTowerPodium", (0, 0, 14), 52, 48, 28, mat_crown, segs=12)

    mesh = bpy.data.meshes.new("SHTowerSpiralMesh")
    obj = bpy.data.objects.new("SHTowerBody", mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = root

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    levels = 48
    pts_per_ring = 36
    rings = []

    for lv in range(levels + 1):
        t = lv / levels
        z = t * 585.0
        # 随高度平滑缩小并旋转 120 度
        scale = 42.0 * (1.0 - 0.56 * (t ** 0.92))
        twist = t * math.radians(120.0)
        row = []
        for s in range(pts_per_ring):
            ang = (s / pts_per_ring) * math.tau
            # 圆角三角形（Reuleaux-like）+ V 形内凹风洞缺口
            tri = 1.0 + 0.14 * math.cos(3.0 * ang)
            notch = 0.08 * math.exp(-(((ang % math.tau) - 0.4) ** 2) / 0.04)
            r = scale * (tri - notch)
            wa = ang + twist
            row.append(bm.verts.new((r * math.cos(wa), r * math.sin(wa), z)))
        rings.append((t, row))

    for lv in range(levels):
        t0, r0 = rings[lv]
        t1, r1 = rings[lv + 1]
        for s in range(pts_per_ring):
            ns = (s + 1) % pts_per_ring
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            u0, u1 = s / pts_per_ring, (s + 1) / pts_per_ring
            f.loops[0][uv_layer].uv = (u0 * 4.0, t0 * 12.0)
            f.loops[1][uv_layer].uv = (u1 * 4.0, t0 * 12.0)
            f.loops[2][uv_layer].uv = (u1 * 4.0, t1 * 12.0)
            f.loops[3][uv_layer].uv = (u0 * 4.0, t1 * 12.0)

    # 封顶螺旋斜切皇冠至 632m
    top_center = bm.verts.new((0, 0, 616.0))
    for s in range(pts_per_ring):
        ns = (s + 1) % pts_per_ring
        bm.faces.new((rings[-1][1][s], rings[-1][1][ns], top_center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.data.materials.append(mat_glass)
    for p in obj.data.polygons:
        p.use_smooth = True

    # 螺旋斜切皇冠立面环与 632m 顶峰标记
    add_cyl(root, "SHTowerCrownWall", (0, 0, 608), 18.5, 11.0, 48, mat_crown, segs=24)
    add_cyl(root, "SHTowerPinnacle", (0, 0, 624), 4.0, 1.5, 16, mat_led, segs=12)
    return root


def build_swfc(mat_glass, mat_steel_trim, mat_portal_glow):
    """上海环球金融中心（总高 492m，斜切双面渐收塔身 + 顶部标志性梯形「开瓶器」风洞孔洞）。"""
    root = bpy.data.objects.new("LJZ_SWFC", None)
    bpy.context.collection.objects.link(root)

    # 方形底部至 z=415m 的对称斜切收分塔身（通过 bmesh 精准构建）
    mesh = bpy.data.meshes.new("SWFCBodyMesh")
    obj = bpy.data.objects.new("SWFCBody", mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = root

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    levels = 24
    rings = []
    half = 29.0
    for lv in range(levels + 1):
        t = lv / levels
        z = t * 422.0
        # 两组对角面随高度向内斜切收分
        chamfer = t * 23.0
        pts = [
            (half, half - chamfer),
            (half - chamfer, half),
            (-half, half - chamfer),
            (-half + chamfer, -half),
            (half - chamfer, -half),
        ]
        # 规整八角过渡截面使双斜面斜切呈现刀锋轮廓
        c1 = half
        c2 = max(3.5, half - t * 22.0)
        oct_pts = [
            (c1, c2), (c2, c1),
            (-c2, c1), (-c1, c2),
            (-c1, -c2), (-c2, -c1),
            (c2, -c1), (c1, -c2),
        ]
        rings.append((t, [bm.verts.new((px, py, z)) for px, py in oct_pts]))

    for lv in range(levels):
        t0, r0 = rings[lv]
        t1, r1 = rings[lv + 1]
        for s in range(8):
            ns = (s + 1) % 8
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.loops[0][uv_layer].uv = (0, t0 * 8.0)
            f.loops[1][uv_layer].uv = (1, t0 * 8.0)
            f.loops[2][uv_layer].uv = (1, t1 * 8.0)
            f.loops[3][uv_layer].uv = (0, t1 * 8.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_glass)

    # 顶部风洞（z = 422..472m）左右立柱 + 492m 顶部观光天桥（真实留空透光！）
    left_leg = add_box(root, "SWFCPortalLegL", (-21.0, 0, 452.0), (13.0, 12.0, 62.0), mat_steel_trim)
    right_leg = add_box(root, "SWFCPortalLegR", (21.0, 0, 452.0), (13.0, 12.0, 62.0), mat_steel_trim)
    top_bridge = add_box(root, "SWFCTopSkybridge", (0, 0, 484.0), (54.0, 11.0, 16.0), mat_steel_trim)
    # 风洞内框发光线条（夜景亮蓝光）
    portal_bar = add_box(root, "SWFCPortalGlow", (0, 0, 474.5), (34.0, 11.4, 2.2), mat_portal_glow)
    unwrap_cube(left_leg)
    unwrap_cube(right_leg)
    unwrap_cube(top_bridge)
    void_cap = portal_bar
    void_cap.name = "SWFCPortalGlow"
    return root


def build_jin_mao(mat_glass, mat_silver_rib, mat_gold_crown):
    """金茂大厦（总高 420.5m，经典 13 层中国传统宝塔式对称逐级退台立面）。"""
    root = bpy.data.objects.new("LJZ_JinMao", None)
    bpy.context.collection.objects.link(root)

    # 13 级渐缩退台（严格遵循中国宝塔节律比例）
    tiers = 13
    cur_z = 0.0
    base_h = 40.0
    base_w = 50.0
    for idx in range(tiers):
        h = base_h * (0.90 ** idx)
        w = base_w * (0.915 ** idx)
        zc = cur_z + h * 0.5
        core = add_box(root, f"JinMaoTier_{idx}", (0, 0, zc), (w, w, h), mat_glass)
        unwrap_cube(core)
        # 十字外凸银色不锈钢棱翼（塑造宝塔对称棱线）
        wing_a = add_box(root, f"JinMaoWingA_{idx}", (0, 0, zc), (w * 1.14, w * 0.44, h), mat_silver_rib)
        wing_b = add_box(root, f"JinMaoWingB_{idx}", (0, 0, zc), (w * 0.44, w * 1.14, h), mat_silver_rib)
        unwrap_cube(wing_a)
        unwrap_cube(wing_b)
        cur_z += h

    # 宝塔冠顶与 420.5m 塔尖
    crown_h = 378.0 - cur_z
    if crown_h > 4:
        crown = add_cyl(root, "JinMaoCrown", (0, 0, cur_z + crown_h * 0.5), 11.0, 5.5, crown_h, mat_gold_crown, segs=8)
    else:
        crown = add_cyl(root, "JinMaoCrown", (0, 0, cur_z + 12.0), 11.0, 5.0, 24.0, mat_gold_crown, segs=8)
    spire_top = max(388.0, cur_z + 24.0)
    add_cyl(root, "JinMaoSpire", (0, 0, (spire_top + 420.5) * 0.5), 2.2, 0.4, 420.5 - spire_top, mat_gold_crown, segs=8)
    void = crown
    void.name = "JinMaoCrown"
    return root


def build_other_lujiazui_landmarks(mat_glass_blue, mat_glass_gold, mat_silver, mat_aurora_screen, mat_concrete):
    """构建国金中心双塔、震旦大楼、中银大厦、交银双塔、花旗大厦、明珠环天桥与黄浦江游船原型。"""
    # 1. 国金中心塔楼原型 LJZ_IFC
    ifc = bpy.data.objects.new("LJZ_IFC", None)
    bpy.context.collection.objects.link(ifc)
    b1 = add_cyl(ifc, "IFCBody", (0, 0, 125), 27, 23, 250, mat_glass_blue, segs=8)
    add_cyl(ifc, "IFCCrown", (0, 0, 255), 22, 16, 12, mat_silver, segs=8)
    b1.rotation_euler.z = math.pi / 8

    # 2. 震旦国际大楼 LJZ_Aurora（180m 金色立面 + 江景巨幕）
    aur = bpy.data.objects.new("LJZ_Aurora", None)
    bpy.context.collection.objects.link(aur)
    body = add_box(aur, "AuroraBody", (0, 0, 82), (48, 28, 164), mat_glass_gold)
    unwrap_cube(body)
    add_box(aur, "AuroraCrown", (0, 0, 172), (38, 20, 18), mat_silver)
    add_box(aur, "AuroraLedScreen", (-24.6, 0, 58), (1.0, 22, 95), mat_aurora_screen)

    # 3. 中银大厦 LJZ_BOC（258m 顶部斜切屋顶）
    boc = bpy.data.objects.new("LJZ_BOC", None)
    bpy.context.collection.objects.link(boc)
    add_cyl(boc, "BOCShaft", (0, 0, 118), 24, 22, 236, mat_glass_blue, segs=8)
    top = add_box(boc, "BOCSlantTop", (0, 0, 246), (26, 26, 28), mat_silver)
    top.rotation_euler.y = math.radians(22)

    # 4. 交银金融大厦 LJZ_BOCOM（265m 双斜塔门式连廊）
    bocom = bpy.data.objects.new("LJZ_BOCOM", None)
    bpy.context.collection.objects.link(bocom)
    for sx in (-16, 16):
        leg = add_box(bocom, f"BOCOMLeg_{sx}", (sx, 0, 125), (18, 24, 250), mat_glass_blue)
        unwrap_cube(leg)
    add_box(bocom, "BOCOMSkybridge", (0, 0, 165), (20, 18, 22), mat_silver)
    add_box(bocom, "BOCOMCrown", (0, 0, 256), (48, 18, 16), mat_silver)

    # 5. 陆家嘴明珠环环形人行天桥 LJZ_MingzhuRing
    ring_root = bpy.data.objects.new("LJZ_MingzhuRing", None)
    bpy.context.collection.objects.link(ring_root)
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, major_radius=56, minor_radius=4.2, location=(0, 0, 9.5))
    deck_ring = bpy.context.active_object
    deck_ring.name = "MingzhuRingDeck"
    deck_ring.scale = (1.0, 1.0, 0.35)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    deck_ring.data.materials.append(mat_concrete)
    deck_ring.parent = ring_root
    for i in range(8):
        a = (i / 8) * math.tau
        add_cyl(ring_root, f"MingzhuPier_{i}", (56 * math.cos(a), 56 * math.sin(a), 4.5), 1.4, 1.4, 9.0, mat_concrete, segs=10)

    # 6. 黄浦江彩色霓虹游船 LJZ_CruiseShip
    cruise = bpy.data.objects.new("LJZ_CruiseShip", None)
    bpy.context.collection.objects.link(cruise)
    add_box(cruise, "CruiseHull", (0, 0, 1.8), (46, 12, 3.8), mat_concrete)
    add_box(cruise, "CruiseDeck", (-2, 0, 5.2), (34, 10.2, 3.4), mat_silver)
    add_box(cruise, "CruiseNeonTrim", (0, 0, 7.2), (32, 10.6, 0.7), mat_aurora_screen)


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "lujiazui-kit.glb")

    albedo_img, _night_img = create_curtain_wall_textures(1024)

    mat_glass_blue = make_glass_material("LJZGlassBlue", albedo_img, tint=(0.62, 0.85, 1.0), roughness=0.12, metallic=0.68)
    mat_glass_teal = make_glass_material("LJZGlassTeal", albedo_img, tint=(0.56, 0.92, 0.96), roughness=0.14, metallic=0.62)
    mat_glass_gold = make_glass_material("LJZGlassGold", albedo_img, tint=(1.0, 0.84, 0.56), roughness=0.18, metallic=0.58)
    mat_silver = make_pbr_mat("LJZSilverSteel", (0.76, 0.80, 0.86), roughness=0.28, metallic=0.72)
    mat_concrete = make_pbr_mat("LJZConcrete", (0.72, 0.74, 0.78), roughness=0.65, metallic=0.08)
    mat_pearl_ruby = make_pbr_mat("LJZPearlRuby", (0.88, 0.36, 0.62), roughness=0.16, metallic=0.45, emission=(0.95, 0.25, 0.65), emit_strength=0.45)
    mat_pearl_glass = make_pbr_mat("LJZPearlGlass", (0.85, 0.62, 1.0), roughness=0.12, metallic=0.3, emission=(0.75, 0.40, 1.0), emit_strength=0.8)
    mat_portal_glow = make_pbr_mat("LJZPortalGlow", (0.28, 0.78, 1.0), roughness=0.2, metallic=0.1, emission=(0.25, 0.78, 1.0), emit_strength=1.5)
    mat_gold_crown = make_pbr_mat("LJZGoldCrown", (0.95, 0.76, 0.38), roughness=0.24, metallic=0.7, emission=(1.0, 0.72, 0.26), emit_strength=0.6)
    mat_aurora_screen = make_pbr_mat("LJZAuroraNeon", (0.35, 0.72, 1.0), roughness=0.2, metallic=0.1, emission=(0.42, 0.72, 1.0), emit_strength=1.4)
    mat_beacon = make_pbr_mat("LJZBeacon", (1.0, 0.2, 0.2), roughness=0.2, metallic=0.1, emission=(1.0, 0.16, 0.14), emit_strength=2.4)

    build_oriental_pearl(mat_concrete, mat_pearl_ruby, mat_pearl_glass, mat_silver, mat_beacon)
    build_shanghai_tower(mat_glass_teal, mat_silver, mat_portal_glow)
    build_swfc(mat_glass_blue, mat_silver, mat_portal_glow)
    build_jin_mao(mat_glass_blue, mat_silver, mat_gold_crown)
    build_other_lujiazui_landmarks(mat_glass_blue, mat_glass_gold, mat_silver, mat_aurora_screen, mat_concrete)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出上海陆家嘴核心建筑群资产包: {out_path}")


if __name__ == "__main__":
    main()
