"""
金门大桥超精细模块化 3D 资产生成脚本（Blender 5.3+ 无头模式运行）
导出内容（blender/raw/golden-gate-kit.glb）：
- GG_Tower: 精细 Art Deco 阶梯型金门大桥桥塔（含四级退台塔柱、角柱翼肋、门式拱形斜托与竖肋横梁、索鞍盖板、塔顶检修走廊、航空信标及分水尖混凝土桥墩）
- GG_DeckSection: 超精细六车道桥面桁架标准段（含中央隔离护栏、人行道观景凸台、Art Deco 弯臂路灯柱、垂直腹杆+底面抗风交叉斜撑）
- GG_Sedan / GG_Bus / GG_Truck: 带车轮、车窗与轮廓细化的过桥车辆
- GG_CargoShip / GG_Sailboat / GG_Ferry: 带甲板吊机、雷达桅杆、前帆与双层客舱的旧金山海湾船只
同时生成 1024x1024 高清国际橙铆钉钢板与双黄线沥青道路贴图，供 gltf-transform 压缩为 Draco + KTX2。
"""

import math
import os
import bpy
from mathutils import Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_steel_texture(name: str = "GoldenGateSteelTex", size: int = 1024) -> bpy.types.Image:
    """生成 1024x1024 国际橙（International Orange #C0362C）精密钢板、接缝与铆钉阵列贴图。"""
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)

    base_r, base_g, base_b = 0.74, 0.165, 0.105
    panel_step = size // 8

    for y in range(size):
        py = y % panel_step
        for x in range(size):
            px = x % panel_step
            seam = 0.80 if (px < 3 or py < 3) else (1.06 if (px == 4 or py == 4) else 1.0)
            is_rivet = (px in (9, panel_step - 9) and py % 16 in (6, 7)) or (
                py in (9, panel_step - 9) and px % 16 in (6, 7)
            )
            rivet_boost = 1.16 if is_rivet else 1.0
            grain = 0.95 + 0.09 * (0.5 + 0.5 * math.sin(x * 0.23 + y * 0.37))

            factor = seam * rivet_boost * grain
            offset = (y * size + x) * 4
            pixels[offset] = min(1.0, base_r * factor)
            pixels[offset + 1] = min(1.0, base_g * factor)
            pixels[offset + 2] = min(1.0, base_b * factor)
            pixels[offset + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def create_asphalt_texture(name: str = "GoldenGateRoadTex", size: int = 1024) -> bpy.types.Image:
    """生成 1024x1024 带中央双黄线、六车道白虚线与微颗粒路面的高清沥青贴图。"""
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)

    for y in range(size):
        v = y / size
        for x in range(size):
            u = x / size
            noise = 0.90 + 0.16 * (0.5 + 0.5 * math.sin(x * 0.7 + y * 1.3))
            r, g, b = 0.13 * noise, 0.14 * noise, 0.16 * noise

            # 中央双黄线
            if 0.480 <= v <= 0.491 or 0.509 <= v <= 0.520:
                r, g, b = 0.96, 0.74, 0.14
            # 左右行车道虚线
            elif any(abs(v - lane) < 0.0055 for lane in (0.21, 0.345, 0.655, 0.79)):
                if (u * 8.0) % 1.0 < 0.42:
                    r, g, b = 0.93, 0.94, 0.96
            # 路缘实线
            elif 0.075 <= v <= 0.090 or 0.910 <= v <= 0.925:
                r, g, b = 0.89, 0.90, 0.92

            offset = (y * size + x) * 4
            pixels[offset] = min(1.0, r)
            pixels[offset + 1] = min(1.0, g)
            pixels[offset + 2] = min(1.0, b)
            pixels[offset + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def make_image_material(name: str, image: bpy.types.Image, roughness: float, metallic: float):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.location = (-320, 260)
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_pbr_material(name: str, color, roughness: float = 0.45, metallic: float = 0.2, emission=None, emission_strength: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_box(parent, name: str, location, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    obj.parent = parent
    return obj


def add_cyl(parent, name: str, location, radius: float, depth: float, material, rot=(0, 0, 0), segs: int = 12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=location, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.data.materials.append(material)
    obj.parent = parent
    return obj


def add_diag_brace(parent, name: str, p1, p2, thickness: float, material):
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    dz = p2[2] - p1[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    cx = (p1[0] + p2[0]) * 0.5
    cy = (p1[1] + p2[1]) * 0.5
    cz = (p1[2] + p2[2]) * 0.5

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, cz))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (thickness, thickness, length)
    direction = Vector((dx, dy, dz)).normalized()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.data.materials.append(material)
    obj.parent = parent
    return obj


def unwrap_cube_smart(obj: bpy.types.Object):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=12.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def build_tower_prototype(mat_steel, mat_concrete, mat_beacon, mat_dark_steel):
    """
    构建超精细金门大桥桥塔原型 GG_Tower（Blender Z 向上 -> glTF Y 向上）
    """
    root = bpy.data.objects.new("GG_Tower", None)
    bpy.context.collection.objects.link(root)

    # 1. 混凝土防撞分水桥墩与围堰护墙
    add_box(root, "TowerPierBase", (0, 0, -6.0), (24.0, 44.0, 36.0), mat_concrete)
    # 桥墩前后流线型分水尖角
    for px_sign in (-1, 1):
        add_box(root, f"TowerPierCutwater_{px_sign}", (px_sign * 13.5, 0, -4.0), (7.0, 26.0, 32.0), mat_concrete)
    # 墩顶防波堤围沿与护墩
    add_box(root, "TowerFenderLeft", (0, -14.2, 13.2), (16.5, 12.0, 4.8), mat_concrete)
    add_box(root, "TowerFenderRight", (0, 14.2, 13.2), (16.5, 12.0, 4.8), mat_concrete)
    add_box(root, "TowerPierRim", (0, 0, 12.6), (25.5, 45.5, 1.4), mat_concrete)

    # 2. 两根 Art Deco 四级阶梯退台塔柱 + 多重角柱翼肋与基座法兰
    leg_tiers = [
        (14.0, 68.0, 10.8, 6.4),
        (68.0, 128.0, 9.0, 5.5),
        (128.0, 182.0, 7.4, 4.7),
        (182.0, 224.0, 5.9, 3.9),
    ]
    for side_idx, side_y in enumerate((-13.8, 13.8)):
        # 塔脚底座钢板靴座
        base_shoe = add_box(root, f"TowerBaseShoe_{side_idx}", (0, side_y, 15.8), (12.6, 8.2, 3.6), mat_steel)
        unwrap_cube_smart(base_shoe)

        for tier_idx, (zb, zt, sx, sy) in enumerate(leg_tiers):
            h = zt - zb
            zc = (zb + zt) * 0.5
            leg = add_box(root, f"TowerLeg_{side_idx}_{tier_idx}", (0, side_y, zc), (sx, sy, h), mat_steel)
            unwrap_cube_smart(leg)

            # 退台转折处的水平装饰挑檐（Cornice Collar）
            collar = add_box(root, f"TowerCollar_{side_idx}_{tier_idx}", (0, side_y, zt - 0.6), (sx + 1.1, sy + 1.0, 1.3), mat_steel)
            unwrap_cube_smart(collar)

            # 外侧、内侧与前后壁三向纵肋（凸显 Art Deco 垂直线条感）
            rib_out = add_box(
                root,
                f"TowerRibOut_{side_idx}_{tier_idx}",
                (0, side_y + (sy * 0.5 + 0.55 if side_y > 0 else -(sy * 0.5 + 0.55)), zc),
                (sx * 0.52, 1.35, h),
                mat_steel,
            )
            unwrap_cube_smart(rib_out)
            for fx in (-1, 1):
                rib_face = add_box(
                    root,
                    f"TowerRibFace_{side_idx}_{tier_idx}_{fx}",
                    (fx * (sx * 0.5 + 0.35), side_y, zc),
                    (0.85, sy * 0.45, h),
                    mat_steel,
                )
                unwrap_cube_smart(rib_face)

        # 塔顶主缆索鞍座 + 螺栓压盖 + 检修平台
        saddle = add_box(root, f"TowerSaddle_{side_idx}", (0, side_y, 226.2), (8.2, 4.8, 4.4), mat_steel)
        saddle_cap = add_box(root, f"TowerSaddleCap_{side_idx}", (0, side_y, 228.5), (6.4, 3.8, 1.0), mat_dark_steel)
        unwrap_cube_smart(saddle)
        unwrap_cube_smart(saddle_cap)
        add_box(root, f"TowerBeacon_{side_idx}", (0, side_y, 230.2), (1.4, 1.4, 2.4), mat_beacon)

    # 塔顶跨中检修猫道连接梁
    top_catwalk = add_box(root, "TowerSummitCatwalk", (0, 0, 223.8), (2.4, 24.5, 1.2), mat_steel)
    unwrap_cube_smart(top_catwalk)

    # 3. 桥面以上 4 道精致 Art Deco 门式横梁（主梁 + 拱肩斜托 + 5 根立柱隔栅）
    portal_heights = [96.0, 136.0, 176.0, 214.0]
    for idx, pz in enumerate(portal_heights):
        beam = add_box(root, f"TowerPortal_{idx}", (0, 0, pz), (5.6, 24.6, 6.4), mat_steel)
        top_ledge = add_box(root, f"TowerPortalLedge_{idx}", (0, 0, pz + 3.4), (6.4, 24.8, 1.1), mat_steel)
        unwrap_cube_smart(beam)
        unwrap_cube_smart(top_ledge)
        # 5 道镂空竖肋
        for rib_y in (-8.4, -4.2, 0.0, 4.2, 8.4):
            rib = add_box(root, f"PortalSubRib_{idx}_{rib_y}", (0, rib_y, pz - 4.4), (3.8, 1.1, 3.2), mat_steel)
            unwrap_cube_smart(rib)
        # 两侧 Art Deco 阶梯斜角托架
        for sy_sign in (-1, 1):
            b1 = add_diag_brace(
                root,
                f"PortalBracket_{idx}_{sy_sign}",
                (0, sy_sign * 10.8, pz - 9.5),
                (0, sy_sign * 6.5, pz - 2.6),
                1.35,
                mat_steel,
            )
            unwrap_cube_smart(b1)

    # 桥面支承横梁 + 下弦加强翼板
    deck_beam = add_box(root, "TowerDeckSupportBeam", (0, 0, 63.6), (8.6, 26.2, 5.2), mat_steel)
    unwrap_cube_smart(deck_beam)

    # 4. 桥面以下双层 X 型交叉斜撑 + 中间水平系杆
    mid_strut = add_box(root, "TowerLowerMidStrut", (0, 0, 40.0), (4.6, 24.0, 2.8), mat_steel)
    unwrap_cube_smart(mid_strut)
    braces = [
        ((0, -11.5, 17.5), (0, 11.5, 39.5)),
        ((0, 11.5, 17.5), (0, -11.5, 39.5)),
        ((0, -11.5, 40.5), (0, 11.5, 62.5)),
        ((0, 11.5, 40.5), (0, -11.5, 62.5)),
    ]
    for b_idx, (p1, p2) in enumerate(braces):
        b = add_diag_brace(root, f"TowerXBrace_{b_idx}", p1, p2, 1.9, mat_steel)
        unwrap_cube_smart(b)

    return root


def build_deck_section_prototype(mat_steel, mat_road, mat_walkway, mat_dark_steel):
    """
    构建超精细 40m 标准桥面桁架段 GG_DeckSection（含人行观景台、中央隔离栏、弯臂路灯与全套风荷载桁架）
    """
    root = bpy.data.objects.new("GG_DeckSection", None)
    bpy.context.collection.objects.link(root)

    # 道路沥青面层
    road = add_box(root, "DeckRoadway", (0, 0, 0.4), (40.0, 20.6, 0.9), mat_road)
    mesh = road.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            uv_layer[loop_idx].uv = ((co.x + 20.0) / 40.0, (co.y + 10.3) / 20.6)

    # 中央可移动防撞隔离护栏
    add_box(root, "DeckMedianBarrier", (0, 0, 1.15), (40.0, 0.45, 0.8), mat_dark_steel)

    # 两侧人行道、观景凸台、安全立柱栏杆
    for side_idx, sy in enumerate((-12.4, 12.4)):
        add_box(root, f"DeckWalkway_{side_idx}", (0, sy, 0.6), (40.0, 3.8, 0.8), mat_walkway)
        # 观景凸台（每 40m 一个对称挑台）
        add_box(root, f"DeckBay_{side_idx}", (0, sy + (1.95 if sy > 0 else -1.95), 0.6), (7.5, 1.8, 0.8), mat_walkway)
        # 顶部扶手与中部护栏
        rail_top = add_box(root, f"DeckRailTop_{side_idx}", (0, sy + (1.72 if sy > 0 else -1.72), 2.05), (40.0, 0.25, 0.25), mat_steel)
        rail_mid = add_box(root, f"DeckRailMid_{side_idx}", (0, sy + (1.72 if sy > 0 else -1.72), 1.45), (40.0, 0.2, 0.2), mat_steel)
        unwrap_cube_smart(rail_top)
        unwrap_cube_smart(rail_mid)
        for post_x in (-15.0, -5.0, 5.0, 15.0):
            post = add_box(root, f"DeckRailPost_{side_idx}_{post_x}", (post_x, sy + (1.72 if sy > 0 else -1.72), 1.4), (0.24, 0.24, 1.5), mat_steel)
            unwrap_cube_smart(post)

        # Art Deco 路灯柱（每 40m 两侧各 1 座）
        pole_y = sy + (-1.5 if sy > 0 else 1.5)
        pole = add_box(root, f"DeckLampPost_{side_idx}", (0, pole_y, 4.4), (0.28, 0.28, 6.8), mat_steel)
        arm = add_box(root, f"DeckLampArm_{side_idx}", (0, pole_y + (-0.9 if sy > 0 else 0.9), 7.6), (0.24, 2.1, 0.24), mat_steel)
        unwrap_cube_smart(pole)
        unwrap_cube_smart(arm)

    # 底部 Warren 钢桁架纵梁、垂直立柱、斜腹杆及底面 X 型抗风斜撑
    for side_idx, sy in enumerate((-13.4, 13.4)):
        top_chord = add_box(root, f"DeckTopChord_{side_idx}", (0, sy, -0.4), (40.0, 0.98, 1.05), mat_steel)
        bot_chord = add_box(root, f"DeckBotChord_{side_idx}", (0, sy, -7.8), (40.0, 0.98, 1.05), mat_steel)
        unwrap_cube_smart(top_chord)
        unwrap_cube_smart(bot_chord)
        for step in range(4):
            x0 = -20.0 + step * 10.0
            x1 = x0 + 5.0
            x2 = x0 + 10.0
            d1 = add_diag_brace(root, f"DeckTrussA_{side_idx}_{step}", (x0, sy, -7.6), (x1, sy, -0.5), 0.58, mat_steel)
            d2 = add_diag_brace(root, f"DeckTrussB_{side_idx}_{step}", (x1, sy, -0.5), (x2, sy, -7.6), 0.58, mat_steel)
            vpost = add_box(root, f"DeckVertPost_{side_idx}_{step}", (x0, sy, -4.1), (0.55, 0.65, 7.2), mat_steel)
            unwrap_cube_smart(d1)
            unwrap_cube_smart(d2)
            unwrap_cube_smart(vpost)

    # 横向底部托梁与抗风交叉斜撑
    for step in range(5):
        xc = -20.0 + step * 10.0
        cb = add_box(root, f"DeckCrossBeam_{step}", (xc, 0, -7.6), (0.85, 26.8, 0.92), mat_steel)
        unwrap_cube_smart(cb)
        if step < 4:
            wb1 = add_diag_brace(root, f"DeckWindBraceA_{step}", (xc, -13.0, -7.6), (xc + 10.0, 13.0, -7.6), 0.42, mat_steel)
            wb2 = add_diag_brace(root, f"DeckWindBraceB_{step}", (xc, 13.0, -7.6), (xc + 10.0, -13.0, -7.6), 0.42, mat_steel)
            unwrap_cube_smart(wb1)
            unwrap_cube_smart(wb2)

    return root


def build_vehicles_and_ships(mat_steel):
    """构建细节更丰富的轿车/巴士/卡车，以及集装箱货轮、帆船与海湾观光渡轮。"""
    mat_dark = make_pbr_material("VehicleTireGlass", (0.07, 0.08, 0.11), roughness=0.30, metallic=0.25)
    mat_white = make_pbr_material("VehicleWhite", (0.93, 0.95, 0.98), roughness=0.25, metallic=0.15)
    mat_blue = make_pbr_material("VehicleBlue", (0.16, 0.46, 0.90), roughness=0.24, metallic=0.35)
    mat_gold = make_pbr_material("VehicleBusGold", (0.96, 0.68, 0.16), roughness=0.28, metallic=0.2)
    mat_hull = make_pbr_material("ShipHullDark", (0.11, 0.14, 0.21), roughness=0.40, metallic=0.25)
    mat_cargo_a = make_pbr_material("CargoTeal", (0.12, 0.58, 0.62), roughness=0.45, metallic=0.15)
    mat_cargo_b = make_pbr_material("CargoOrange", (0.88, 0.38, 0.18), roughness=0.45, metallic=0.15)
    mat_ferry_blue = make_pbr_material("FerryBlue", (0.12, 0.36, 0.72), roughness=0.35, metallic=0.2)

    # 1. 轿车 GG_Sedan（含 4 车轮、车身与车窗）
    sedan = bpy.data.objects.new("GG_Sedan", None)
    bpy.context.collection.objects.link(sedan)
    add_box(sedan, "SedanBody", (0, 0, 0.68), (4.5, 1.92, 0.78), mat_blue)
    add_box(sedan, "SedanCabin", (-0.2, 0, 1.28), (2.35, 1.64, 0.62), mat_dark)
    for wx in (-1.35, 1.35):
        for wy in (-0.92, 0.92):
            add_cyl(sedan, f"SedanWheel_{wx}_{wy}", (wx, wy, 0.36), 0.36, 0.26, mat_dark, rot=(math.pi / 2, 0, 0), segs=12)

    # 2. 城市巴士 GG_Bus
    bus = bpy.data.objects.new("GG_Bus", None)
    bpy.context.collection.objects.link(bus)
    add_box(bus, "BusBody", (0, 0, 1.68), (11.2, 2.58, 2.65), mat_gold)
    add_box(bus, "BusWindows", (0.2, 0, 2.08), (10.1, 2.64, 1.05), mat_dark)
    add_box(bus, "BusACPod", (-1.5, 0, 3.12), (4.2, 1.6, 0.26), mat_white)
    for wx in (-3.6, 3.6):
        for wy in (-1.25, 1.25):
            add_cyl(bus, f"BusWheel_{wx}_{wy}", (wx, wy, 0.48), 0.48, 0.32, mat_dark, rot=(math.pi / 2, 0, 0), segs=12)

    # 3. 重型卡车 GG_Truck
    truck = bpy.data.objects.new("GG_Truck", None)
    bpy.context.collection.objects.link(truck)
    add_box(truck, "TruckCab", (4.5, 0, 1.55), (3.3, 2.48, 2.35), mat_steel)
    add_box(truck, "TruckWindshield", (5.55, 0, 1.95), (1.3, 2.52, 0.85), mat_dark)
    add_box(truck, "TruckTrailer", (-1.8, 0, 1.95), (9.2, 2.58, 2.85), mat_white)
    for wx in (-4.8, -3.2, 4.4):
        for wy in (-1.26, 1.26):
            add_cyl(truck, f"TruckWheel_{wx}_{wy}", (wx, wy, 0.50), 0.50, 0.34, mat_dark, rot=(math.pi / 2, 0, 0), segs=12)

    # 4. 远洋集装箱货轮 GG_CargoShip（含吊机、雷达桅杆、多层舰桥）
    cargo = bpy.data.objects.new("GG_CargoShip", None)
    bpy.context.collection.objects.link(cargo)
    add_box(cargo, "CargoHull", (0, 0, 2.5), (118.0, 20.5, 9.6), mat_hull)
    add_box(cargo, "CargoBow", (63.0, 0, 3.8), (19.0, 13.5, 9.2), mat_hull)
    add_box(cargo, "CargoDeckRim", (0, 0, 7.6), (116.0, 20.8, 0.8), mat_steel)
    add_box(cargo, "CargoBridge", (-39.0, 0, 15.0), (14.5, 17.5, 15.5), mat_white)
    add_box(cargo, "CargoBridgeWin", (-33.0, 0, 19.5), (4.5, 18.0, 2.2), mat_dark)
    add_box(cargo, "CargoRadarMast", (-41.0, 0, 26.5), (1.6, 1.6, 8.5), mat_white)
    add_box(cargo, "CargoFunnel", (-47.0, 0, 19.0), (5.0, 4.2, 8.0), mat_steel)
    for row_x in (-16.0, 2.0, 20.0, 38.0):
        add_box(cargo, f"CargoBoxA_{row_x}", (row_x, -4.2, 9.8), (13.2, 7.0, 4.6), mat_cargo_a)
        add_box(cargo, f"CargoBoxB_{row_x}", (row_x, 4.2, 9.8), (13.2, 7.0, 4.6), mat_cargo_b)
        add_box(cargo, f"CargoBoxTop_{row_x}", (row_x, 0.0, 14.2), (13.2, 7.0, 4.2), mat_steel)
    # 船载克令吊
    for cx in (-7.0, 29.0):
        add_box(cargo, f"CargoCranePost_{cx}", (cx, 0, 14.0), (2.2, 2.2, 12.0), mat_gold)
        add_diag_brace(cargo, f"CargoCraneBoom_{cx}", (cx, 0, 19.5), (cx + 12.0, 0, 25.0), 1.0, mat_gold)

    # 5. 海湾帆船 GG_Sailboat（主帆 + 前三角帆 + 横桁）
    sail = bpy.data.objects.new("GG_Sailboat", None)
    bpy.context.collection.objects.link(sail)
    add_box(sail, "SailHull", (0, 0, 1.2), (22.5, 5.4, 2.6), mat_white)
    add_box(sail, "SailStripe", (0, 0, 2.1), (22.8, 5.5, 0.45), mat_ferry_blue)
    add_box(sail, "SailCabin", (-2.0, 0, 3.0), (8.2, 3.2, 1.6), mat_hull)
    add_box(sail, "SailMast", (1.4, 0, 13.8), (0.45, 0.45, 24.5), mat_steel)
    add_box(sail, "SailBoom", (-3.5, 0, 4.8), (9.5, 0.35, 0.35), mat_steel)

    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=7.5, depth=19.0, location=(-3.2, 0, 13.4))
    mainsail = bpy.context.active_object
    mainsail.name = "SailMain"
    mainsail.scale = (1.0, 0.06, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mainsail.data.materials.append(mat_white)
    mainsail.parent = sail

    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=4.8, depth=16.5, location=(5.2, 0, 12.2))
    jib = bpy.context.active_object
    jib.name = "SailJib"
    jib.scale = (1.0, 0.05, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    jib.data.materials.append(mat_white)
    jib.parent = sail

    # 6. 旧金山海湾双层观光渡轮 GG_Ferry
    ferry = bpy.data.objects.new("GG_Ferry", None)
    bpy.context.collection.objects.link(ferry)
    add_box(ferry, "FerryHull", (0, 0, 1.8), (48.0, 12.6, 4.4), mat_ferry_blue)
    add_box(ferry, "FerryBow", (25.5, 0, 2.2), (7.0, 9.2, 4.2), mat_ferry_blue)
    add_box(ferry, "FerryLowerDeck", (-1.5, 0, 5.4), (36.0, 11.2, 3.2), mat_white)
    add_box(ferry, "FerryLowerGlass", (-0.5, 0, 5.6), (31.0, 11.4, 1.4), mat_dark)
    add_box(ferry, "FerryUpperDeck", (-3.5, 0, 8.4), (27.0, 9.8, 2.8), mat_white)
    add_box(ferry, "FerryBridge", (6.5, 0, 10.6), (7.5, 8.2, 2.2), mat_white)
    add_box(ferry, "FerryBridgeGlass", (8.2, 0, 10.8), (4.6, 8.4, 1.1), mat_dark)
    add_box(ferry, "FerryFunnel", (-11.0, 0, 11.2), (3.2, 2.4, 3.6), mat_steel)
    add_box(ferry, "FerryRadar", (4.0, 0, 13.5), (0.6, 0.6, 4.0), mat_white)


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "golden-gate-kit.glb")

    steel_tex = create_steel_texture("GoldenGateSteelTex", 1024)
    road_tex = create_asphalt_texture("GoldenGateRoadTex", 1024)

    mat_steel = make_image_material("GGSteelInternationalOrange", steel_tex, roughness=0.45, metallic=0.44)
    mat_road = make_image_material("GGRoadAsphalt", road_tex, roughness=0.82, metallic=0.05)
    mat_concrete = make_pbr_material("GGConcretePier", (0.54, 0.55, 0.56), roughness=0.88, metallic=0.02)
    mat_walkway = make_pbr_material("GGWalkwayConcrete", (0.43, 0.44, 0.46), roughness=0.78, metallic=0.05)
    mat_dark_steel = make_pbr_material("GGDarkSteel", (0.20, 0.22, 0.26), roughness=0.52, metallic=0.55)
    mat_beacon = make_pbr_material("GGAviationBeacon", (1.0, 0.2, 0.12), roughness=0.2, metallic=0.1, emission=(1.0, 0.16, 0.08), emission_strength=2.6)

    build_tower_prototype(mat_steel, mat_concrete, mat_beacon, mat_dark_steel)
    build_deck_section_prototype(mat_steel, mat_road, mat_walkway, mat_dark_steel)
    build_vehicles_and_ships(mat_steel)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出超精细金门大桥模块化资产包: {out_path}")


if __name__ == "__main__":
    main()
