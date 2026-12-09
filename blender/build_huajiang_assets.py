"""
贵州花江峡谷大桥高精度 3D 资产生成脚本（Blender 5.3+ 无头模式运行）
导出内容（blender/raw/huajiang-kit.glb，1 unit = 1m）：
- HJ_Tower: 花江峡谷大桥约 262m 超高钢筋混凝土门式主塔（四道横梁+「贵/鼎」字型冠顶+207m 外挂全透明高空玻璃观光电梯+塔顶200㎡云端咖啡屋与星空观景平台+航空信标）
- HJ_DeckSection: 40m 标准抗风钢桁加劲梁（双向四车道高速沥青面+中央护栏+深型 Warren 钢桁架+独创上下水平稳定板抗风翼+底部高空玻璃观光廊道+路灯）
- HJ_TunnelAnchorage: 六枝岸隧道式锚碇岩体洞门
- HJ_Sedan / HJ_SUV / HJ_Coach / HJ_Truck: 高速公路穿梭车辆
同时生成 1024x1024 高清花江高速路面与浅灰钢桁架材质贴图。
"""

import math
import os
import bpy
from mathutils import Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_highway_asphalt_tex(size: int = 1024) -> bpy.types.Image:
    """生成花江高速公路双向四车道沥青路面贴图（中央黄色隔离带+白虚线+应急车道标线）。"""
    img = bpy.data.images.new(name="HJ_HighwayAsphalt", width=size, height=size, alpha=False)
    px = [0.0] * (size * size * 4)
    for y in range(size):
        v = y / size
        for x in range(size):
            u = x / size
            noise = 0.90 + 0.14 * (0.5 + 0.5 * math.sin(x * 0.7 + y * 1.2))
            r, g, b = 0.14 * noise, 0.15 * noise, 0.17 * noise

            # 中央双黄线
            if 0.478 <= v <= 0.490 or 0.510 <= v <= 0.522:
                r, g, b = 0.96, 0.74, 0.15
            # 车道分界虚线
            elif abs(v - 0.28) < 0.007 or abs(v - 0.72) < 0.007:
                if (u * 8.0) % 1.0 < 0.42:
                    r, g, b = 0.94, 0.95, 0.97
            # 两侧边缘白实线
            elif 0.10 <= v <= 0.115 or 0.885 <= v <= 0.90:
                r, g, b = 0.90, 0.92, 0.95

            off = (y * size + x) * 4
            px[off], px[off + 1], px[off + 2], px[off + 3] = min(1.0, r), min(1.0, g), min(1.0, b), 1.0
    img.pixels.foreach_set(px)
    img.pack()
    return img


def make_image_mat(name: str, img: bpy.types.Image, roughness=0.80, metallic=0.06):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_pbr_mat(name: str, color, roughness=0.45, metallic=0.2, emission=None, emit_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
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


def add_cyl(parent, name, loc, radius, depth, mat, rot=(0, 0, 0), segs=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(mat)
    o.parent = parent
    return o


def add_diag(parent, name, p1, p2, thick, mat):
    dx, dy, dz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    cx, cy, cz = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, (p1[2] + p2[2]) * 0.5
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, cz))
    o = bpy.context.active_object
    o.name = name
    o.scale = (thick, thick, length)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((dx, dy, dz)).normalized().to_track_quat("Z", "Y")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(mat)
    o.parent = parent
    return o


def build_huajiang_tower(mat_conc, mat_accent_red, mat_glass, mat_cafe_glow, mat_beacon, mat_steel):
    """
    构建花江峡谷大桥门式主塔原型 HJ_Tower
    局部坐标约定：z = 0 为主塔承台基础（在场景中置于悬崖台地 y = 530m），
    桥面高 z = 95m（对应世界 y = 625m），塔顶索鞍 z = 258m（对应世界 y = 788m）
    """
    root = bpy.data.objects.new("HJ_Tower", None)
    bpy.context.collection.objects.link(root)

    # 1. 崖顶巨型钢筋混凝土承台（深入山崖以下 40m 保证峭壁稳固嵌入）
    add_box(root, "HJPierBase", (0, 0, -18.0), (22.0, 48.0, 44.0), mat_conc)

    # 2. 两根向内微倾的超高混凝土主塔柱（y = ±16.5m -> ±13.6m）
    tiers = [
        (4.0, 95.0, 11.4, 7.2, 16.5, 15.2),
        (95.0, 165.0, 9.6, 6.2, 15.2, 14.3),
        (165.0, 225.0, 8.0, 5.4, 14.3, 13.7),
        (225.0, 256.0, 6.8, 4.8, 13.7, 13.5),
    ]
    for side_idx, sgn in enumerate((-1, 1)):
        for t_idx, (zb, zt, sx, sy, yb, yt) in enumerate(tiers):
            zc = (zb + zt) * 0.5
            yc = sgn * (yb + yt) * 0.5
            h = zt - zb
            add_box(root, f"HJTowerLeg_{side_idx}_{t_idx}", (0, yc, zc), (sx, sy, h), mat_conc)
            # 塔柱外侧朱红/亮橙装饰立面槽（呼应“黔山贵水”现代识别线条）
            add_box(root, f"HJTowerAccent_{side_idx}_{t_idx}", (0, yc + sgn * (sy * 0.5 + 0.3), zc), (sx * 0.45, 0.7, h), mat_accent_red)

        # 塔顶主缆索鞍罩壳 + 航空警示灯
        add_box(root, f"HJSaddle_{side_idx}", (0, sgn * 13.5, 258.5), (8.2, 5.2, 4.8), mat_steel)
        add_box(root, f"HJBeacon_{side_idx}", (0, sgn * 13.5, 262.0), (1.6, 1.6, 2.4), mat_beacon)

    # 3. 门式横梁（下横梁承托桥面 z=87m、中横梁 z=152m、上横梁 z=206m、顶部“宝鼎”冠檐 z=248m）
    add_box(root, "HJBeamDeck", (0, 0, 87.5), (7.6, 28.5, 6.2), mat_conc)
    add_box(root, "HJBeamMid", (0, 0, 152.0), (6.2, 26.8, 5.8), mat_conc)
    add_box(root, "HJBeamUpper", (0, 0, 206.0), (5.6, 25.5, 5.8), mat_conc)
    # 顶部“宝鼎/贵字”寓意冠檐横梁
    add_box(root, "HJCrownBeam", (0, 0, 248.0), (6.0, 25.0, 7.2), mat_conc)
    add_box(root, "HJCrownTrim", (0, 0, 251.5), (6.6, 25.4, 1.5), mat_accent_red)
    for ry in (-6.5, 0.0, 6.5):
        add_box(root, f"HJCrownMullion_{ry}", (0, ry, 238.5), (3.6, 1.4, 12.0), mat_accent_red)

    # 4. 207m 外挂全透明高空玻璃观光电梯井 + 塔顶云端咖啡屋 & 200㎡星空观景平台
    # 依附于右侧主塔柱外侧（z = 38m..245m，高 207m）
    add_box(root, "HJElevatorFrame", (0, 19.6, 141.5), (4.8, 4.2, 207.0), mat_steel)
    add_box(root, "HJElevatorGlass", (0, 19.6, 141.5), (4.0, 3.6, 205.0), mat_glass)
    # 207m 顶部悬挑星空玻璃平台与云端咖啡屋（z = 247m..255m）
    add_box(root, "HJCloudDeckBase", (0, 21.5, 246.5), (15.0, 13.0, 1.6), mat_steel)
    add_box(root, "HJCloudCafeBox", (0, 21.5, 250.8), (11.5, 9.5, 6.2), mat_cafe_glow)
    add_box(root, "HJCloudCafeRoof", (0, 21.5, 254.6), (13.6, 11.4, 1.4), mat_accent_red)

    return root


def build_huajiang_deck_section(mat_steel, mat_road, mat_glass, mat_accent_red):
    """
    构建 40m 标准高空抗风钢桁加劲梁 HJ_DeckSection
    包含：双向四车道高速路面 + 上下水平抗风稳定板（花江核心抗风科技）+ 深型 Warren 桁架 + 下弦高空玻璃观光廊道
    """
    root = bpy.data.objects.new("HJ_DeckSection", None)
    bpy.context.collection.objects.link(root)

    # 高速路面（宽 23.0m，长 40m）
    road = add_box(root, "HJRoadway", (0, 0, 0.4), (40.0, 22.8, 0.9), mat_road)
    mesh = road.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            uv_layer[loop_idx].uv = ((co.x + 20.0) / 40.0, (co.y + 11.4) / 22.8)

    # 中央高速护栏 & 两侧防撞护栏
    add_box(root, "HJMedianBarrier", (0, 0, 1.2), (40.0, 0.5, 0.85), mat_steel)
    for sy_s in (-1, 1):
        add_box(root, f"HJSideBarrier_{sy_s}", (0, sy_s * 11.6, 1.4), (40.0, 0.45, 1.2), mat_accent_red)

    # 上、下水平抗风稳定翼板（翼缘突出主桁架外侧以消除峡谷紊流颤振）
    for sy_s in (-1, 1):
        add_box(root, f"HJWindPlateTop_{sy_s}", (0, sy_s * 14.8, -0.3), (40.0, 3.2, 0.35), mat_steel)
        add_box(root, f"HJWindPlateBot_{sy_s}", (0, sy_s * 14.5, -10.8), (40.0, 2.8, 0.35), mat_steel)

    # 深型 Warren 主钢桁架（深 10.8m，宽 27.0m）
    for s_idx, sy in enumerate((-13.5, 13.5)):
        add_box(root, f"HJTopChord_{s_idx}", (0, sy, -0.4), (40.0, 1.05, 1.1), mat_steel)
        add_box(root, f"HJBotChord_{s_idx}", (0, sy, -10.8), (40.0, 1.05, 1.1), mat_steel)
        for step in range(4):
            x0 = -20.0 + step * 10.0
            x1 = x0 + 5.0
            x2 = x0 + 10.0
            add_diag(root, f"HJTrussA_{s_idx}_{step}", (x0, sy, -10.6), (x1, sy, -0.5), 0.65, mat_steel)
            add_diag(root, f"HJTrussB_{s_idx}_{step}", (x1, sy, -0.5), (x2, sy, -10.6), 0.65, mat_steel)
            add_box(root, f"HJVertPost_{s_idx}_{step}", (x0, sy, -5.6), (0.62, 0.72, 10.2), mat_steel)

    # 底部横梁与下弦高空玻璃观光廊道（游客悬空步行栈道）
    for step in range(5):
        xc = -20.0 + step * 10.0
        add_box(root, f"HJCrossBeam_{step}", (xc, 0, -10.6), (0.9, 27.2, 0.95), mat_steel)
    add_box(root, "HJSkywalkFloor", (0, 0, -10.1), (40.0, 5.2, 0.45), mat_glass)
    for sy_s in (-1, 1):
        add_box(root, f"HJSkywalkRail_{sy_s}", (0, sy_s * 2.5, -9.1), (40.0, 0.25, 1.5), mat_accent_red)

    return root


def build_vehicles_and_anchors(mat_conc, mat_accent_red):
    """构建山体隧道锚洞门原型与高速行驶车辆。"""
    mat_dark = make_pbr_mat("HJVehicleDark", (0.08, 0.09, 0.12), roughness=0.32, metallic=0.25)
    mat_white = make_pbr_mat("HJVehicleWhite", (0.93, 0.95, 0.98), roughness=0.26, metallic=0.15)
    mat_blue = make_pbr_mat("HJVehicleBlue", (0.18, 0.50, 0.92), roughness=0.25, metallic=0.35)
    mat_coach = make_pbr_mat("HJCoachTurquoise", (0.12, 0.74, 0.76), roughness=0.28, metallic=0.2)

    # 隧道锚山体洞门 HJ_TunnelAnchorage
    anch = bpy.data.objects.new("HJ_TunnelAnchorage", None)
    bpy.context.collection.objects.link(anch)
    add_box(anch, "AnchPortalWall", (0, 0, 8.0), (16.0, 38.0, 26.0), mat_conc)
    add_box(anch, "AnchArchTop", (4.0, 0, 19.5), (10.0, 34.0, 5.0), mat_accent_red)
    for sy in (-13.5, 13.5):
        add_box(anch, f"AnchCableBlock_{sy}", (6.0, sy, 6.0), (14.0, 7.5, 14.0), mat_conc)

    # 高速车辆
    sedan = bpy.data.objects.new("HJ_Sedan", None)
    bpy.context.collection.objects.link(sedan)
    add_box(sedan, "SBody", (0, 0, 0.68), (4.6, 1.92, 0.78), mat_blue)
    add_box(sedan, "SCabin", (-0.2, 0, 1.28), (2.4, 1.65, 0.62), mat_dark)
    for wx in (-1.35, 1.35):
        for wy in (-0.92, 0.92):
            add_cyl(sedan, f"SW_{wx}_{wy}", (wx, wy, 0.36), 0.36, 0.26, mat_dark, rot=(math.pi / 2, 0, 0))

    coach = bpy.data.objects.new("HJ_Coach", None)
    bpy.context.collection.objects.link(coach)
    add_box(coach, "CBody", (0, 0, 1.72), (11.6, 2.58, 2.7), mat_coach)
    add_box(coach, "CWin", (0.2, 0, 2.15), (10.4, 2.64, 1.05), mat_dark)
    for wx in (-3.6, 3.6):
        for wy in (-1.25, 1.25):
            add_cyl(coach, f"CW_{wx}_{wy}", (wx, wy, 0.48), 0.48, 0.32, mat_dark, rot=(math.pi / 2, 0, 0))

    truck = bpy.data.objects.new("HJ_Truck", None)
    bpy.context.collection.objects.link(truck)
    add_box(truck, "TCab", (4.5, 0, 1.55), (3.3, 2.48, 2.35), mat_accent_red)
    add_box(truck, "TTrailer", (-1.8, 0, 1.95), (9.2, 2.58, 2.85), mat_white)
    for wx in (-4.8, -3.2, 4.4):
        for wy in (-1.26, 1.26):
            add_cyl(truck, f"TW_{wx}_{wy}", (wx, wy, 0.50), 0.50, 0.34, mat_dark, rot=(math.pi / 2, 0, 0))


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "huajiang-kit.glb")

    road_tex = create_highway_asphalt_tex(1024)
    mat_road = make_image_mat("HJRiverRoad", road_tex, roughness=0.80, metallic=0.05)
    mat_conc = make_pbr_mat("HJConcreteTower", (0.82, 0.83, 0.85), roughness=0.78, metallic=0.04)
    mat_steel = make_pbr_mat("HJTrussSteel", (0.26, 0.33, 0.40), roughness=0.44, metallic=0.58)
    mat_accent_red = make_pbr_mat("HJGuizhouVermilion", (0.78, 0.20, 0.16), roughness=0.42, metallic=0.35)
    mat_glass = make_pbr_mat("HJGlassSkywalk", (0.45, 0.82, 0.96), roughness=0.10, metallic=0.25, alpha=0.55)
    mat_cafe_glow = make_pbr_mat("HJCloudCafe", (0.98, 0.82, 0.52), roughness=0.25, metallic=0.1, emission=(1.0, 0.78, 0.40), emit_strength=1.2)
    mat_beacon = make_pbr_mat("HJBeacon", (1.0, 0.22, 0.14), roughness=0.2, metallic=0.1, emission=(1.0, 0.18, 0.1), emit_strength=2.5)

    build_huajiang_tower(mat_conc, mat_accent_red, mat_glass, mat_cafe_glow, mat_beacon, mat_steel)
    build_huajiang_deck_section(mat_steel, mat_road, mat_glass, mat_accent_red)
    build_vehicles_and_anchors(mat_conc, mat_accent_red)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出贵州花江峡谷大桥高精度资产包: {out_path}")


if __name__ == "__main__":
    main()
