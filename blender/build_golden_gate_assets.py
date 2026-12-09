"""
金门大桥高精度模块化 3D 资产生成脚本（Blender 5.3+ 无头模式运行）
导出内容（blender/raw/golden-gate-kit.glb）：
- GG_Tower: 经典 Art Deco 阶梯型金门大桥桥塔（含三层退台塔柱、顶部横梁、X 型斜撑、索鞍、混凝土桥墩与防撞护墩）
- GG_DeckSection: 双向六车道桥面桁架标准段（含柏油路面、车道线、人行道、护栏与底部 Warren 钢桁架）
- GG_Sedan / GG_Bus / GG_Truck: 过桥车辆原型
- GG_CargoShip / GG_Sailboat: 海湾航行船只原型
同时生成 2 的幂 PBR 铆钉钢板/路面纹理贴图，供 gltf-transform 压制为 Draco + KTX2。
"""

import math
import os
import bpy


def clear_scene():
    """清空场景并初始化空环境。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ensure_collection(name: str):
    """创建或返回指定集合。"""
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def create_steel_texture(name: str = "GoldenGateSteelTex", size: int = 512) -> bpy.types.Image:
    """生成国际橙（International Orange #C0362C）工业钢板铆钉与做旧贴图。"""
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)

    # 经典国际橙基准色 (RGB 线性空间近似值)
    base_r, base_g, base_b = 0.72, 0.16, 0.11
    panel_step = size // 8

    for y in range(size):
        py = y % panel_step
        for x in range(size):
            px = x % panel_step
            # 钢板接缝阴影
            seam = 0.84 if (px < 2 or py < 2) else 1.0
            # 边缘铆钉阵列高光
            is_rivet = (px in (6, panel_step - 6) and py % 16 in (5, 6)) or (
                py in (6, panel_step - 6) and px % 16 in (5, 6)
            )
            rivet_boost = 1.12 if is_rivet else 1.0
            # 微小盐雾风化颗粒
            grain = 0.96 + 0.08 * (0.5 + 0.5 * math.sin(x * 0.27 + y * 0.41))

            factor = seam * rivet_boost * grain
            offset = (y * size + x) * 4
            pixels[offset] = min(1.0, base_r * factor)
            pixels[offset + 1] = min(1.0, base_g * factor)
            pixels[offset + 2] = min(1.0, base_b * factor)
            pixels[offset + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def create_asphalt_texture(name: str = "GoldenGateRoadTex", size: int = 512) -> bpy.types.Image:
    """生成带双黄线与白色车道标线的桥面沥青贴图（沿 X 方向行车）。"""
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)

    for y in range(size):
        v = y / size  # 横向宽度方向 (0..1)
        for x in range(size):
            u = x / size  # 纵向行车方向 (0..1)
            noise = 0.92 + 0.14 * (0.5 + 0.5 * math.sin(x * 0.8 + y * 1.1))
            r, g, b = 0.14 * noise, 0.15 * noise, 0.17 * noise

            # 中央双黄线
            if 0.482 <= v <= 0.492 or 0.508 <= v <= 0.518:
                r, g, b = 0.95, 0.72, 0.14
            # 左右行车道虚线
            elif any(abs(v - lane) < 0.006 for lane in (0.22, 0.35, 0.65, 0.78)):
                if (u * 8.0) % 1.0 < 0.45:
                    r, g, b = 0.92, 0.93, 0.95
            # 两侧路肩白线
            elif 0.08 <= v <= 0.095 or 0.905 <= v <= 0.92:
                r, g, b = 0.88, 0.89, 0.92

            offset = (y * size + x) * 4
            pixels[offset] = min(1.0, r)
            pixels[offset + 1] = min(1.0, g)
            pixels[offset + 2] = min(1.0, b)
            pixels[offset + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def make_image_material(name: str, image: bpy.types.Image, roughness: float, metallic: float):
    """构建带图像贴图的 Principled BSDF 材质。"""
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
    """构建纯色 PBR 材质。"""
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
    """创建长方体部件并挂接到指定父物体下。"""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    obj.parent = parent
    return obj


def add_diag_brace(parent, name: str, p1, p2, thickness: float, material):
    """在两点之间生成斜撑钢梁。"""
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
    # 旋转至 p1->p2 方向
    from mathutils import Vector
    direction = Vector((dx, dy, dz)).normalized()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.data.materials.append(material)
    obj.parent = parent
    return obj


def unwrap_cube_smart(obj: bpy.types.Object):
    """为桥塔或桥面网格生成 UV 坐标。"""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=12.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def build_tower_prototype(mat_steel, mat_concrete, mat_beacon):
    """
    构建金门大桥标准桥塔原型 GG_Tower（以海平面 Y/Z 对齐：Blender Z 向上，导出 glTF 后 Y 向上）：
    真实尺度比例（1 unit = 1m）：
    - 总高约 227m（海面以上约 220m，水面以下桥墩基础延伸至 -22m）
    - 两根主塔柱中心距 Z(深度方向横向桥宽): ±13.8m（总跨 27.6m），在 Blender 中沿 Y 轴对称分布 ±13.8m，桥面沿 X 轴延伸
    """
    root = bpy.data.objects.new("GG_Tower", None)
    bpy.context.collection.objects.link(root)

    # 1. 混凝土桥墩与防撞分水墩（Blender Z 向上：-24m ~ +14m）
    add_box(root, "TowerPierBase", (0, 0, -6.0), (24.0, 44.0, 36.0), mat_concrete)
    add_box(root, "TowerFenderLeft", (0, -14.2, 13.0), (14.5, 11.0, 4.5), mat_concrete)
    add_box(root, "TowerFenderRight", (0, 14.2, 13.0), (14.5, 11.0, 4.5), mat_concrete)

    # 2. 两根 Art Deco 三级阶梯退台塔柱（沿 Y 轴左右 ±13.8m）
    leg_tiers = [
        # (z_bottom, z_top, sx, sy)
        (14.0, 68.0, 10.6, 6.2),
        (68.0, 128.0, 8.8, 5.4),
        (128.0, 182.0, 7.2, 4.6),
        (182.0, 224.0, 5.8, 3.8),
    ]
    for side_idx, side_y in enumerate((-13.8, 13.8)):
        for tier_idx, (zb, zt, sx, sy) in enumerate(leg_tiers):
            h = zt - zb
            zc = (zb + zt) * 0.5
            leg = add_box(root, f"TowerLeg_{side_idx}_{tier_idx}", (0, side_y, zc), (sx, sy, h), mat_steel)
            unwrap_cube_smart(leg)
            # 塔柱外侧装饰性纵向翼肋（增强远景轮廓层次）
            rib = add_box(
                root,
                f"TowerRib_{side_idx}_{tier_idx}",
                (0, side_y + (2.3 if side_y > 0 else -2.3), zc),
                (sx * 0.58, 1.4, h),
                mat_steel,
            )
            unwrap_cube_smart(rib)

        # 塔顶主缆索鞍座（Cable Saddle）
        saddle = add_box(root, f"TowerSaddle_{side_idx}", (0, side_y, 226.0), (7.6, 4.6, 4.2), mat_steel)
        unwrap_cube_smart(saddle)
        # 航空警示信标灯座
        add_box(root, f"TowerBeacon_{side_idx}", (0, side_y, 229.2), (1.4, 1.4, 2.2), mat_beacon)

    # 3. 桥面以上 4 道经典 Art Deco 门式横梁
    portal_heights = [96.0, 136.0, 176.0, 214.0]
    for idx, pz in enumerate(portal_heights):
        beam = add_box(root, f"TowerPortal_{idx}", (0, 0, pz), (5.4, 24.5, 6.8), mat_steel)
        unwrap_cube_smart(beam)
        # 横梁内部镂空装饰竖肋
        for rib_y in (-6.5, 0.0, 6.5):
            rib = add_box(root, f"PortalSubRib_{idx}_{rib_y}", (0, rib_y, pz - 4.2), (3.8, 1.2, 2.6), mat_steel)
            unwrap_cube_smart(rib)

    # 桥面支承横梁（高度 z = 64m）
    deck_beam = add_box(root, "TowerDeckSupportBeam", (0, 0, 64.0), (8.2, 26.0, 5.0), mat_steel)
    unwrap_cube_smart(deck_beam)

    # 4. 桥面以下 X 型交叉斜撑（z = 18m ~ 62m）
    braces = [
        ((0, -11.5, 18.0), (0, 11.5, 40.0)),
        ((0, 11.5, 18.0), (0, -11.5, 40.0)),
        ((0, -11.5, 40.0), (0, 11.5, 62.0)),
        ((0, 11.5, 40.0), (0, -11.5, 62.0)),
    ]
    for b_idx, (p1, p2) in enumerate(braces):
        b = add_diag_brace(root, f"TowerXBrace_{b_idx}", p1, p2, 1.85, mat_steel)
        unwrap_cube_smart(b)

    return root


def build_deck_section_prototype(mat_steel, mat_road, mat_walkway):
    """
    构建桥面桁架标准分段 GG_DeckSection（沿 X 轴方向长度 40m，宽度 27.6m）。
    """
    root = bpy.data.objects.new("GG_DeckSection", None)
    bpy.context.collection.objects.link(root)

    # 道路面层（沿 X=40m, Y=21.0m 宽）
    road = add_box(root, "DeckRoadway", (0, 0, 0.4), (40.0, 20.6, 0.9), mat_road)
    # 定制道路 UV 使车流方向沿 U 轴重复
    mesh = road.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            uv_layer[loop_idx].uv = ((co.x + 20.0) / 40.0, (co.y + 10.3) / 20.6)

    # 两侧人行道与护栏
    for side_idx, sy in enumerate((-12.4, 12.4)):
        add_box(root, f"DeckWalkway_{side_idx}", (0, sy, 0.6), (40.0, 3.8, 0.8), mat_walkway)
        rail = add_box(root, f"DeckGuardRail_{side_idx}", (0, sy + (1.7 if sy > 0 else -1.7), 1.8), (40.0, 0.35, 1.5), mat_steel)
        unwrap_cube_smart(rail)

    # 底部 Warren 钢桁架纵梁与斜腹杆（深 7.6m）
    for side_idx, sy in enumerate((-13.4, 13.4)):
        top_chord = add_box(root, f"DeckTopChord_{side_idx}", (0, sy, -0.4), (40.0, 0.95, 1.0), mat_steel)
        bot_chord = add_box(root, f"DeckBotChord_{side_idx}", (0, sy, -7.6), (40.0, 0.95, 1.0), mat_steel)
        unwrap_cube_smart(top_chord)
        unwrap_cube_smart(bot_chord)
        # 4 个桁架斜撑单元（每 10m 一格）
        for step in range(4):
            x0 = -20.0 + step * 10.0
            x1 = x0 + 5.0
            x2 = x0 + 10.0
            d1 = add_diag_brace(root, f"DeckTrussA_{side_idx}_{step}", (x0, sy, -7.4), (x1, sy, -0.5), 0.58, mat_steel)
            d2 = add_diag_brace(root, f"DeckTrussB_{side_idx}_{step}", (x1, sy, -0.5), (x2, sy, -7.4), 0.58, mat_steel)
            unwrap_cube_smart(d1)
            unwrap_cube_smart(d2)

    # 横向底部托梁
    for step in range(5):
        xc = -20.0 + step * 10.0
        cb = add_box(root, f"DeckCrossBeam_{step}", (xc, 0, -7.4), (0.85, 26.8, 0.9), mat_steel)
        unwrap_cube_smart(cb)

    return root


def build_vehicles_and_ships(mat_steel):
    """构建过桥车辆（轿车/巴士/卡车）与海湾船只（集装箱货轮/帆船）原型，置于原点附近并通过名称索引。"""
    mat_dark = make_pbr_material("VehicleTireGlass", (0.08, 0.09, 0.11), roughness=0.35, metallic=0.2)
    mat_white = make_pbr_material("VehicleWhite", (0.92, 0.94, 0.97), roughness=0.25, metallic=0.15)
    mat_blue = make_pbr_material("VehicleBlue", (0.18, 0.48, 0.88), roughness=0.24, metallic=0.35)
    mat_gold = make_pbr_material("VehicleBusGold", (0.95, 0.68, 0.16), roughness=0.28, metallic=0.2)
    mat_hull = make_pbr_material("ShipHullDark", (0.12, 0.15, 0.21), roughness=0.42, metallic=0.25)
    mat_cargo_a = make_pbr_material("CargoTeal", (0.12, 0.58, 0.62), roughness=0.45, metallic=0.15)
    mat_cargo_b = make_pbr_material("CargoOrange", (0.88, 0.38, 0.18), roughness=0.45, metallic=0.15)

    # 1. 轿车 GG_Sedan (长 4.4m, 宽 1.9m)
    sedan = bpy.data.objects.new("GG_Sedan", None)
    bpy.context.collection.objects.link(sedan)
    add_box(sedan, "SedanBody", (0, 0, 0.65), (4.4, 1.9, 0.85), mat_blue)
    add_box(sedan, "SedanCabin", (-0.2, 0, 1.25), (2.3, 1.65, 0.65), mat_dark)

    # 2. 城市巴士 GG_Bus (长 11m, 宽 2.6m)
    bus = bpy.data.objects.new("GG_Bus", None)
    bpy.context.collection.objects.link(bus)
    add_box(bus, "BusBody", (0, 0, 1.6), (11.0, 2.55, 2.7), mat_gold)
    add_box(bus, "BusWindows", (0.2, 0, 2.05), (9.8, 2.62, 1.05), mat_dark)

    # 3. 集装箱卡车 GG_Truck (长 13m, 宽 2.6m)
    truck = bpy.data.objects.new("GG_Truck", None)
    bpy.context.collection.objects.link(truck)
    add_box(truck, "TruckCab", (4.4, 0, 1.45), (3.2, 2.45, 2.4), mat_steel)
    add_box(truck, "TruckTrailer", (-1.8, 0, 1.85), (9.0, 2.55, 2.85), mat_white)

    # 4. 远洋货轮 GG_CargoShip (长 120m, 宽 20m)
    cargo = bpy.data.objects.new("GG_CargoShip", None)
    bpy.context.collection.objects.link(cargo)
    add_box(cargo, "CargoHull", (0, 0, 2.5), (115.0, 20.0, 9.5), mat_hull)
    add_box(cargo, "CargoBow", (61.0, 0, 3.6), (18.0, 13.0, 9.0), mat_hull)
    add_box(cargo, "CargoBridge", (-38.0, 0, 14.5), (14.0, 17.0, 15.0), mat_white)
    # 堆叠集装箱
    for row_x in (-16.0, 2.0, 20.0, 38.0):
        add_box(cargo, f"CargoBoxA_{row_x}", (row_x, -4.0, 9.5), (13.0, 6.8, 4.5), mat_cargo_a)
        add_box(cargo, f"CargoBoxB_{row_x}", (row_x, 4.0, 9.5), (13.0, 6.8, 4.5), mat_cargo_b)
        add_box(cargo, f"CargoBoxTop_{row_x}", (row_x, 0.0, 13.8), (13.0, 6.8, 4.0), mat_steel)

    # 5. 海湾帆船 GG_Sailboat (长 24m)
    sail = bpy.data.objects.new("GG_Sailboat", None)
    bpy.context.collection.objects.link(sail)
    add_box(sail, "SailHull", (0, 0, 1.2), (22.0, 5.2, 2.6), mat_white)
    add_box(sail, "SailCabin", (-2.0, 0, 3.0), (8.0, 3.2, 1.6), mat_hull)
    add_box(sail, "SailMast", (1.5, 0, 13.5), (0.45, 0.45, 24.0), mat_steel)
    # 主帆与前帆（三角棱柱片）
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=7.5, depth=19.0, location=(-3.2, 0, 13.0))
    mainsail = bpy.context.active_object
    mainsail.name = "SailMain"
    mainsail.scale = (1.0, 0.06, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mainsail.data.materials.append(mat_white)
    mainsail.parent = sail


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "golden-gate-kit.glb")

    steel_tex = create_steel_texture("GoldenGateSteelTex", 512)
    road_tex = create_asphalt_texture("GoldenGateRoadTex", 512)

    mat_steel = make_image_material("GGSteelInternationalOrange", steel_tex, roughness=0.46, metallic=0.42)
    mat_road = make_image_material("GGRoadAsphalt", road_tex, roughness=0.82, metallic=0.05)
    mat_concrete = make_pbr_material("GGConcretePier", (0.52, 0.53, 0.54), roughness=0.88, metallic=0.02)
    mat_walkway = make_pbr_material("GGWalkwayConcrete", (0.42, 0.43, 0.45), roughness=0.78, metallic=0.05)
    mat_beacon = make_pbr_material("GGAviationBeacon", (1.0, 0.2, 0.12), roughness=0.2, metallic=0.1, emission=(1.0, 0.16, 0.08), emission_strength=2.5)

    build_tower_prototype(mat_steel, mat_concrete, mat_beacon)
    build_deck_section_prototype(mat_steel, mat_road, mat_walkway)
    build_vehicles_and_ships(mat_steel)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出金门大桥模块化资产包: {out_path}")


if __name__ == "__main__":
    main()
