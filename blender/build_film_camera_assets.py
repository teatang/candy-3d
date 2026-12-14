"""
复古机械胶片相机（Candy M-35 Mechanical 35mm）旗舰级高精度多组件爆炸图 3D 资产生成脚本
在 Blender 5.3+ 无头模式下运行，导出至 blender/raw/film-camera-kit.glb（尺度约定：1 unit = 1 cm）：

全面精雕细节升级版：
1.  真实圆角跑道形复古机身轮廓（Leica M3 / Nikon FM2 经典双圆端机身：Chassis / TopPlate / BottomPlate / BackDoor / Leatherette）
2.  多级切削倒角单反军舰部 + 正面高精度「CANDY · M-35」复古刻字铭牌 + 金属双轨热靴与目镜护圈
3.  实体 3D 滚花棱纹拨盘与镜筒对焦环 + 像素级字体栅格化刻度纹理（快门速度 1000..B、光圈 1.4..16、对焦米制刻度、35mm 胶卷 DX 暗盒与齿孔胶片带、Fresnel 裂像毛玻璃、机械红宝石轴承擒纵齿轮）
4.  14 个严格正交无穿插装配总成，确保 Three.js 无级爆炸图与十片光圈、快门/反光镜/过片联动动画精美绝伦
"""

import math
import os
import bpy
import bmesh
from mathutils import Euler, Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# 3x5 极简高清晰像素点阵字库（用于高对比雕刻文字烘焙到镜头光圈尺、快门速度盘、顶盖铭牌与 35mm 胶片编号）
PIXEL_FONT_3X5 = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "001", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["111", "100", "100", "100", "111"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["111", "100", "101", "101", "111"],
    "I": ["111", "010", "010", "010", "111"],
    "K": ["101", "101", "110", "101", "101"],
    "M": ["101", "111", "101", "101", "101"],
    "N": ["101", "111", "111", "111", "101"],
    "O": ["111", "101", "101", "101", "111"],
    "P": ["111", "101", "111", "100", "100"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["111", "100", "111", "001", "111"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "-": ["000", "000", "111", "000", "000"],
    ".": ["000", "000", "000", "000", "010"],
    ":": ["000", "010", "000", "010", "000"],
    " ": ["000", "000", "000", "000", "000"],
}


def draw_text(buf, w, h, text, x0, y0, scale, color):
    """在浮点 RGBA 像素数组上绘制锐利像素雕刻文字。"""
    cx = int(x0)
    cy = int(y0)
    for ch in text:
        glyph = PIXEL_FONT_3X5.get(ch.upper(), PIXEL_FONT_3X5[" "])
        for row_idx, row_str in enumerate(glyph):
            for col_idx, bit in enumerate(row_str):
                if bit != "1":
                    continue
                for sy in range(scale):
                    py = cy + (4 - row_idx) * scale + sy
                    if py < 0 or py >= h:
                        continue
                    for sx in range(scale):
                        px = cx + col_idx * scale + sx
                        if 0 <= px < w:
                            off = (py * w + px) * 4
                            buf[off] = color[0]
                            buf[off + 1] = color[1]
                            buf[off + 2] = color[2]
                            buf[off + 3] = 1.0
        cx += 4 * scale


def create_leather_textures(size: int = 512):
    """生成高级细粒荔枝纹火山岩饰皮色彩与粗糙度贴图。"""
    img_col = bpy.data.images.new(name="CAM_LeatherAlbedo", width=size, height=size, alpha=False)
    img_rough = bpy.data.images.new(name="CAM_LeatherRough", width=size, height=size, alpha=False)
    px_c = [0.0] * (size * size * 4)
    px_r = [0.0] * (size * size * 4)

    for y in range(size):
        for x in range(size):
            n1 = math.sin(x * 0.56 + math.cos(y * 0.48) * 1.5)
            n2 = math.cos(y * 0.59 - math.sin(x * 0.41) * 1.4)
            n3 = math.sin((x - y) * 0.92) * 0.38
            pebble = 0.5 + 0.5 * ((n1 * n2 + n3) / 1.38)
            grain = max(0.0, min(1.0, pebble))

            # 微带深炭灰高光的温润颗粒皮革
            base = 0.055 + 0.075 * (grain ** 1.45)
            rough = 0.36 + 0.48 * (1.0 - grain)

            off = (y * size + x) * 4
            px_c[off : off + 4] = [base, base * 1.01, base * 1.04, 1.0]
            px_r[off : off + 4] = [rough, rough, rough, 1.0]

    img_col.pixels.foreach_set(px_c)
    img_col.pack()
    img_rough.pixels.foreach_set(px_r)
    img_rough.pack()
    return img_col, img_rough


def create_nameplate_texture(width: int = 512, height: int = 128):
    """生成军舰部前额深黑金属铭牌纹理：雕刻银白「CANDY M-35」经典字样与镶嵌金属边线。"""
    img = bpy.data.images.new(name="CAM_NameplateTex", width=width, height=height, alpha=False)
    px = [0.0] * (width * height * 4)
    for y in range(height):
        for x in range(width):
            border = x < 8 or x >= width - 8 or y < 8 or y >= height - 8
            r, g, b = (0.76, 0.78, 0.82) if border else (0.045, 0.048, 0.055)
            off = (y * width + x) * 4
            px[off : off + 4] = [r, g, b, 1.0]

    draw_text(px, width, height, "CANDY  M-35", 56, 36, 10, (0.94, 0.95, 0.98))
    img.pixels.foreach_set(px)
    img.pack()
    return img


def create_lens_scale_texture(width: int = 1024, height: int = 512):
    """生成带真实刻度文字（1.4..16 光圈值、0.45..10 对焦米标、红白景深线）的 50mm f/1.4 镜筒纹理。"""
    img = bpy.data.images.new(name="CAM_LensScaleTex", width=width, height=height, alpha=False)
    px = [0.0] * (width * height * 4)

    for y in range(height):
        v = y / height
        for x in range(width):
            u = x / width
            lathe = 0.93 + 0.07 * math.sin(y * 1.1)
            r, g, b = 0.065 * lathe, 0.068 * lathe, 0.075 * lathe

            # 1) 光圈环槽与挡位细线 (0.10 <= v <= 0.29)
            if 0.10 <= v <= 0.29:
                if abs(v - 0.10) < 0.008 or abs(v - 0.29) < 0.008:
                    r, g, b = 0.72, 0.74, 0.78
                elif abs(v - 0.145) < 0.012 and (u * 16.0) % 1.0 < 0.08:
                    r, g, b = 0.92, 0.93, 0.96

            # 2) 中央镀铬景深指示环与居中红线 (0.31 <= v <= 0.45)
            elif 0.31 <= v <= 0.45:
                r, g, b = 0.76, 0.78, 0.82
                du = abs(u - 0.50)
                if du < 0.006 and 0.33 <= v <= 0.43:
                    r, g, b = 0.92, 0.16, 0.14
                elif du < 0.14 and abs((du * 36.0) % 1.0) < 0.14 and 0.33 <= v <= 0.41:
                    r, g, b = (0.14, 0.14, 0.16) if du < 0.08 else (0.16, 0.46, 0.78)

            # 3) 对焦环细密暗纹与米标区 (0.48 <= v <= 0.82)
            elif 0.48 <= v <= 0.82:
                knurl = 0.5 + 0.5 * math.sin(u * math.pi * 216.0)
                v_band = 0.045 + 0.065 * knurl
                r, g, b = v_band, v_band, v_band * 1.05
                if 0.50 <= v <= 0.62:
                    r, g, b = 0.05, 0.055, 0.065

            # 4) 前端细银压边 (v >= 0.89)
            elif v >= 0.89:
                r, g, b = 0.78, 0.80, 0.84

            off = (y * width + x) * 4
            px[off : off + 4] = [min(1.0, r), min(1.0, g), min(1.0, b), 1.0]

    # 绘制真实数字刻度：光圈数字带 (y ~ 92..118) & 对焦距离刻度 (y ~ 268..296)
    fstops = [("1.4", (0.98, 0.62, 0.18)), ("2", (0.94, 0.95, 0.98)), ("2.8", (0.94, 0.95, 0.98)),
              ("4", (0.36, 0.88, 0.66)), ("5.6", (0.94, 0.95, 0.98)), ("8", (0.94, 0.95, 0.98)),
              ("11", (0.96, 0.76, 0.25)), ("16", (0.94, 0.95, 0.98))]
    for idx, (lbl, col) in enumerate(fstops):
        draw_text(px, width, height, lbl, 90 + idx * 112, 92, 5, col)

    dists = ["0.45", "0.6", "0.8", "1.2", "2.0", "5.0", "10", "30"]
    for idx, lbl in enumerate(dists):
        draw_text(px, width, height, lbl, 84 + idx * 115, 272, 4, (0.96, 0.68, 0.24) if idx == 0 else (0.92, 0.94, 0.97))

    img.pixels.foreach_set(px)
    img.pack()
    return img


def create_film_cassette_texture(width: int = 512, height: int = 512):
    """生成复古 35mm 柯达金/红黑经典暗盒贴图（含 ISO 400 · 36 EXP 文字与 DX 金属编码格）。"""
    img = bpy.data.images.new(name="CAM_FilmCanisterTex", width=width, height=height, alpha=False)
    px = [0.0] * (width * height * 4)
    for y in range(height):
        v = y / height
        for x in range(width):
            u = x / width
            if v < 0.14 or v > 0.86:
                r, g, b = 0.075, 0.075, 0.085
            elif 0.60 <= v <= 0.78:
                r, g, b = 0.78, 0.16, 0.12
            elif 0.22 <= v <= 0.56:
                if 0.68 <= u <= 0.90 and 0.25 <= v <= 0.53:
                    cx_cell = int((u - 0.68) * 18.0)
                    cy_cell = int((v - 0.25) * 16.0)
                    is_silver = (cx_cell + cy_cell * 2) % 3 == 0
                    r, g, b = (0.85, 0.87, 0.90) if is_silver else (0.09, 0.09, 0.11)
                else:
                    r, g, b = 0.95, 0.70, 0.14
            else:
                r, g, b = 0.92, 0.64, 0.12
            off = (y * width + x) * 4
            px[off : off + 4] = [r, g, b, 1.0]

    draw_text(px, width, height, "ISO 400", 38, 200, 6, (0.10, 0.10, 0.12))
    draw_text(px, width, height, "35MM 36", 38, 145, 5, (0.76, 0.14, 0.10))
    img.pixels.foreach_set(px)
    img.pack()
    return img


def create_shutter_dial_texture(size: int = 512):
    """生成顶盖快门速度刻度盘贴图（radial ticks + 经典 1000..B 刻度数字与红标 60X）。"""
    img = bpy.data.images.new(name="CAM_ShutterDialTex", width=size, height=size, alpha=False)
    px = [0.0] * (size * size * 4)
    cx = size * 0.5
    cy = size * 0.5
    for y in range(size):
        for x in range(size):
            dx = (x - cx) / cx
            dy = (y - cy) / cy
            rad = math.sqrt(dx * dx + dy * dy)
            ang = (math.atan2(dy, dx) + math.pi) / (2.0 * math.pi)
            r, g, b = 0.09, 0.095, 0.105
            if rad > 0.88:
                r, g, b = 0.74, 0.76, 0.80
            elif 0.44 <= rad <= 0.86:
                step = (ang * 12.0) % 1.0
                if step < 0.075 and rad > 0.66:
                    if 0.40 <= ang <= 0.48:
                        r, g, b = 0.96, 0.22, 0.16
                    elif 0.88 <= ang <= 0.96:
                        r, g, b = 0.98, 0.65, 0.18
                    else:
                        r, g, b = 0.94, 0.95, 0.98
                elif 0.46 <= rad <= 0.51:
                    r, g, b = 0.28, 0.30, 0.34
            elif rad < 0.24:
                r, g, b = 0.74, 0.76, 0.80
            off = (y * size + x) * 4
            px[off : off + 4] = [r, g, b, 1.0]

    # 在圆周上环排数字标记
    speeds = ["1000", "500", "250", "125", "60", "30", "15", "8", "4", "2", "1", "B"]
    for i, sp in enumerate(speeds):
        theta = (i / len(speeds)) * 2.0 * math.pi
        tx = int(cx + math.cos(theta) * (size * 0.28) - len(sp) * 6)
        ty = int(cy + math.sin(theta) * (size * 0.28) - 8)
        col = (0.98, 0.24, 0.18) if sp == "60" else ((0.98, 0.65, 0.18) if sp == "B" else (0.94, 0.95, 0.98))
        draw_text(px, size, size, sp, tx, ty, 3, col)

    img.pixels.foreach_set(px)
    img.pack()
    return img


def create_ground_glass_texture(size: int = 512):
    """生成带 Fresnel 同心环微纹与中央水平裂像对焦环的毛玻璃对焦屏贴图。"""
    img = bpy.data.images.new(name="CAM_GroundGlassTex", width=size, height=size, alpha=False)
    px = [0.0] * (size * size * 4)
    cx = size * 0.5
    cy = size * 0.5
    for y in range(size):
        for x in range(size):
            dx = (x - cx) / cx
            dy = (y - cy) / cy
            rad = math.sqrt(dx * dx + dy * dy)
            fresnel = 0.5 + 0.5 * math.sin(rad * 145.0)
            r, g, b = 0.72 + 0.12 * fresnel, 0.80 + 0.12 * fresnel, 0.86 + 0.10 * fresnel

            # 外微棱环
            if 0.22 <= rad <= 0.31:
                prism = 0.5 + 0.5 * math.sin((x + y) * 1.4)
                r, g, b = 0.58 + 0.28 * prism, 0.68 + 0.24 * prism, 0.78 + 0.20 * prism
            # 中央裂像圆环与水平分割线
            if abs(rad - 0.18) < 0.015 or (rad < 0.18 and abs(dy) < 0.012):
                r, g, b = 0.22, 0.28, 0.34

            off = (y * size + x) * 4
            px[off : off + 4] = [r, g, b, 1.0]
    img.pixels.foreach_set(px)
    img.pack()
    return img


def create_film_strip_texture(width: int = 1024, height: int = 256):
    """生成 35mm 琥珀醋酸片基与上下精密齿孔边缘胶片纹理。"""
    img = bpy.data.images.new(name="CAM_FilmStripTex", width=width, height=height, alpha=True)
    px = [0.0] * (width * height * 4)
    for y in range(height):
        v = y / height
        for x in range(width):
            u = x / width
            r, g, b, a = 0.54, 0.26, 0.10, 0.86

            # 上下齿孔带 (0.06..0.19 与 0.81..0.94)
            is_perf_row = (0.06 <= v <= 0.19) or (0.81 <= v <= 0.94)
            if is_perf_row:
                cell_u = (u * 24.0) % 1.0
                if 0.28 <= cell_u <= 0.72:
                    # 镂空齿孔（近乎全透明深暗）
                    r, g, b, a = 0.06, 0.04, 0.03, 0.14
            # 中央 24x36 成像画幅隐约曝光框
            elif 0.24 <= v <= 0.76:
                frame_u = (u * 2.5) % 1.0
                if frame_u < 0.05 or frame_u > 0.95:
                    r, g, b, a = 0.38, 0.17, 0.07, 0.92
                else:
                    r, g, b, a = 0.46, 0.22, 0.09, 0.78

            off = (y * width + x) * 4
            px[off : off + 4] = [r, g, b, a]

    draw_text(px, width, height, "34A", 140, 232, 3, (0.98, 0.76, 0.28))
    draw_text(px, width, height, "35", 490, 232, 3, (0.98, 0.76, 0.28))
    draw_text(px, width, height, "35A", 820, 232, 3, (0.98, 0.76, 0.28))
    img.pixels.foreach_set(px)
    img.pack()
    return img


def make_pbr_mat(name, color, roughness=0.35, metallic=0.85, emission=None, emit_strength=0.0, alpha=1.0, coat=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_textured_mat(name, albedo_img, rough_img=None, roughness=0.45, metallic=0.25, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha

    tex_c = nodes.new("ShaderNodeTexImage")
    tex_c.image = albedo_img
    links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha < 1.0:
        links.new(tex_c.outputs["Alpha"], bsdf.inputs["Alpha"])

    if rough_img is not None:
        tex_r = nodes.new("ShaderNodeTexImage")
        tex_r.image = rough_img
        links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def make_empty(name, location=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = location
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(parent, name, loc, scale, mat, rot=(0, 0, 0), bevel_width=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel_width > 0.0:
        bev = o.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = 3
        bpy.ops.object.modifier_apply(modifier="Bevel")
    o.data.materials.append(mat)
    o.parent = parent
    return o


def add_stadium_plate(parent, name, loc, straight_w, radius, height, mat, bevel=0.04):
    """构建两侧为平滑半圆柱弧的复古 Leica/Nikon 跑道椭圆机身轮廓壳体。"""
    cx, cy, cz = loc
    add_box(parent, f"{name}_Core", (cx, cy, cz), (straight_w, radius * 2.0, height), mat, bevel_width=bevel)
    add_cyl(parent, f"{name}_CapL", (cx - straight_w * 0.5, cy, cz), radius, height, mat, segs=32, bevel_width=bevel)
    add_cyl(parent, f"{name}_CapR", (cx + straight_w * 0.5, cy, cz), radius, height, mat, segs=32, bevel_width=bevel)


def add_cyl(parent, name, loc, radius, depth, mat, rot=(0, 0, 0), segs=32, bevel_width=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel_width > 0.0:
        bev = o.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    o.data.materials.append(mat)
    o.parent = parent
    return o


def add_knurled_dial(parent, name, loc, radius, depth, mat, teeth=28, rot=(0, 0, 0)):
    """构建带真实 3D 凹凸滚花齿纹的机械金属拨盘。"""
    grp = make_empty(name, location=loc, parent=parent)
    add_cyl(grp, f"{name}_Core", (0, 0, 0), radius * 0.94, depth, mat, rot=rot, segs=36, bevel_width=0.025)
    for i in range(teeth):
        a = (2.0 * math.pi * i) / teeth
        tx = radius * 0.95 * math.cos(a)
        ty = radius * 0.95 * math.sin(a)
        add_box(grp, f"{name}_Rib_{i}", (tx, ty, 0), (radius * 0.11, radius * 0.09, depth * 0.86), mat, rot=(0, 0, a))
    return grp


def add_toothed_gear(parent, name, loc, radius, depth, teeth, mat, jewel_mat=None):
    """构建真实齿牙与中央红宝石轴承点的精密机械齿轮。"""
    grp = make_empty(name, location=loc, parent=parent)
    add_cyl(grp, f"{name}_Disc", (0, 0, 0), radius * 0.82, depth, mat, rot=(math.pi * 0.5, 0, 0), segs=24)
    for i in range(teeth):
        a = (2.0 * math.pi * i) / teeth
        gx = radius * 0.90 * math.cos(a)
        gz = radius * 0.90 * math.sin(a)
        add_box(grp, f"{name}_Tooth_{i}", (gx, 0, gz), (radius * 0.24, depth * 0.92, radius * 0.13), mat, rot=(0, -a, 0))
    if jewel_mat is not None:
        add_cyl(grp, f"{name}_Jewel", (0, depth * 0.48, 0), radius * 0.22, 0.05, jewel_mat, rot=(math.pi * 0.5, 0, 0), segs=16)
    return grp


def add_torus(parent, name, loc, major_r, minor_r, mat, rot=(0, 0, 0), major_segs=48, minor_segs=14):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=major_segs,
        minor_segments=minor_segs,
        location=loc,
        rotation=rot,
    )
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(mat)
    o.parent = parent
    return o


def add_tube_ring(parent, name, loc, outer_r, inner_r, depth, mat, segs=56, axis="Y"):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    verts = []
    faces = []
    hz = depth * 0.5
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        verts.append((outer_r * ca, outer_r * sa, hz))
        verts.append((inner_r * ca, inner_r * sa, hz))
        verts.append((inner_r * ca, inner_r * sa, -hz))
        verts.append((outer_r * ca, outer_r * sa, -hz))

    for i in range(segs):
        ni = (i + 1) % segs
        b0 = i * 4
        b1 = ni * 4
        faces.append((b0 + 0, b1 + 0, b1 + 1, b0 + 1))
        faces.append((b0 + 3, b0 + 2, b1 + 2, b1 + 3))
        faces.append((b0 + 0, b0 + 3, b1 + 3, b1 + 0))
        faces.append((b0 + 1, b1 + 1, b1 + 2, b0 + 2))

    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            vx, vy, vz = verts[v_idx]
            u = (math.atan2(vy, vx) + math.pi) / (2.0 * math.pi)
            v = (vz + hz) / max(depth, 1e-5)
            uv_layer.data[loop_idx].uv = (u, v)

    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    if axis == "Y":
        obj.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.select_set(False)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def add_optical_glass_element(parent, name, loc, radius, center_thick, edge_thick, front_bulge, back_bulge, mat, segs=44, rings=10):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    verts = []
    faces = []
    front_center_idx = len(verts)
    verts.append((0.0, -center_thick * 0.5 - front_bulge, 0.0))
    back_center_idx = len(verts)
    verts.append((0.0, center_thick * 0.5 + back_bulge, 0.0))

    front_rings = []
    back_rings = []
    for r_idx in range(1, rings + 1):
        t = r_idx / rings
        rr = radius * t
        f_y = -edge_thick * 0.5 - front_bulge * (1.0 - t * t) - (center_thick - edge_thick) * 0.5 * (1.0 - t * t)
        b_y = edge_thick * 0.5 + back_bulge * (1.0 - t * t) + (center_thick - edge_thick) * 0.5 * (1.0 - t * t)
        fr_ring = []
        bk_ring = []
        for s_idx in range(segs):
            a = (2.0 * math.pi * s_idx) / segs
            x = rr * math.cos(a)
            z = rr * math.sin(a)
            fr_ring.append(len(verts))
            verts.append((x, f_y, z))
            bk_ring.append(len(verts))
            verts.append((x, b_y, z))
        front_rings.append(fr_ring)
        back_rings.append(bk_ring)

    for s in range(segs):
        ns = (s + 1) % segs
        faces.append((front_center_idx, front_rings[0][ns], front_rings[0][s]))
        faces.append((back_center_idx, back_rings[0][s], back_rings[0][ns]))

    for r in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            faces.append((front_rings[r][s], front_rings[r][ns], front_rings[r + 1][ns], front_rings[r + 1][s]))
            faces.append((back_rings[r][s], back_rings[r + 1][s], back_rings[r + 1][ns], back_rings[r][ns]))

    outer_f = front_rings[-1]
    outer_b = back_rings[-1]
    for s in range(segs):
        ns = (s + 1) % segs
        faces.append((outer_f[s], outer_f[ns], outer_b[ns], outer_b[s]))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def add_sculpted_pentaprism_housing(parent, loc, mat_chrome, mat_nameplate, mat_black, mat_prism_glass):
    """构建精雕阶梯倒角 SLR 军舰部顶盖外壳（代替简单棱锥，展现经典尼康 F / 宾得机顶梯形肩线）。"""
    # 底层肩台
    add_box(parent, "Top_PrismShoulder", (loc[0], loc[1] + 0.08, loc[2] + 0.0), (4.85, 3.28, 0.72), mat_chrome, bevel_width=0.06)
    # 中段微收窄梯形棱镜室（前后双坡面）
    mesh = bpy.data.meshes.new("Top_PrismCap_Mesh")
    # 局部顶点 (x, y, z)
    hw_bot = 2.24
    hw_top = 1.28
    verts = [
        # 下底框 (z = +0.34)
        (-hw_bot, -1.62, 0.34), (hw_bot, -1.62, 0.34), (hw_bot, 1.66, 0.34), (-hw_bot, 1.66, 0.34),
        # 上收口平台 (z = +1.76)
        (-hw_top, -1.16, 1.76), (hw_top, -1.16, 1.76), (hw_top, 1.44, 1.76), (-hw_top, 1.44, 1.76),
    ]
    faces = [
        (0, 1, 2, 3),
        (7, 6, 5, 4),
        (0, 4, 5, 1),
        (1, 5, 6, 2),
        (2, 6, 7, 3),
        (3, 7, 4, 0),
    ]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    cap_obj = bpy.data.objects.new("Top_SculptedCrown", mesh)
    cap_obj.location = loc
    bpy.context.collection.objects.link(cap_obj)
    bev = cap_obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = 0.08
    bev.segments = 3
    bpy.context.view_layer.objects.active = cap_obj
    bpy.ops.object.modifier_apply(modifier="Bevel")
    cap_obj.data.materials.append(mat_chrome)
    cap_obj.parent = parent

    # 正面倾斜黑底银字铭牌「CANDY M-35」（精确正交 UV 映射确保字样锐利正面可见）
    np_mesh = bpy.data.meshes.new("Top_NameplateBed_Mesh")
    nw, nh, nt = 1.42, 0.34, 0.08
    np_verts = [
        (-nw, -nt, -nh), (nw, -nt, -nh), (nw, -nt, nh), (-nw, -nt, nh),  # 前面 0,1,2,3 (-Y)
        (-nw, nt, -nh), (nw, nt, -nh), (nw, nt, nh), (-nw, nt, nh),      # 背面 4,5,6,7 (+Y)
    ]
    np_faces = [
        (0, 1, 2, 3),  # Front face facing -Y (glTF +Z)
        (5, 4, 7, 6),
        (4, 0, 3, 7),
        (1, 5, 6, 2),
        (3, 2, 6, 7),
        (4, 5, 1, 0),
    ]
    np_mesh.from_pydata(np_verts, [], np_faces)
    uv_np = np_mesh.uv_layers.new(name="UVMap")
    front_uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for poly in np_mesh.polygons:
        for li in poly.loop_indices:
            vi = np_mesh.loops[li].vertex_index
            if poly.index == 0 and vi < 4:
                uv_np.data[li].uv = front_uvs[vi]
            else:
                uv_np.data[li].uv = (0.02, 0.02)
    np_mesh.update()
    np_obj = bpy.data.objects.new("Top_NameplateBed", np_mesh)
    np_obj.location = (loc[0], loc[1] - 1.44, loc[2] + 0.92)
    np_obj.rotation_euler = Euler((-0.30, 0.0, 0.0), "XYZ")
    bpy.context.collection.objects.link(np_obj)
    np_obj.data.materials.append(mat_nameplate)
    np_obj.parent = parent
    # 热靴座 + 双不锈钢弹片 + 中央触点
    add_box(parent, "Top_HotShoeBase", (loc[0], loc[1] + 0.16, loc[2] + 1.82), (1.92, 1.98, 0.14), mat_black)
    add_box(parent, "Top_HotShoeRailL", (loc[0] - 0.84, loc[1] + 0.16, loc[2] + 1.94), (0.26, 1.92, 0.15), mat_chrome)
    add_box(parent, "Top_HotShoeRailR", (loc[0] + 0.84, loc[1] + 0.16, loc[2] + 1.94), (0.26, 1.92, 0.15), mat_chrome)
    add_cyl(parent, "Top_HotShoeCenter", (loc[0], loc[1] + 0.16, loc[2] + 1.92), 0.19, 0.07, mat_chrome, segs=18)
    # 后部精致橡胶眼罩 + 镀铬压圈 + 内部蓝膜目镜镜片
    add_torus(parent, "Top_ViewfinderRubber", (loc[0], loc[1] + 1.78, loc[2] + 0.44), 0.72, 0.17, mat_black, rot=(math.pi * 0.5, 0, 0), major_segs=32, minor_segs=14)
    add_torus(parent, "Top_ViewfinderTrim", (loc[0], loc[1] + 1.66, loc[2] + 0.44), 0.62, 0.07, mat_chrome, rot=(math.pi * 0.5, 0, 0), major_segs=32, minor_segs=10)
    add_cyl(parent, "Top_ViewfinderLens", (loc[0], loc[1] + 1.62, loc[2] + 0.44), 0.54, 0.14, mat_prism_glass, rot=(math.pi * 0.5, 0, 0), segs=24)


def add_pentaprism_block(parent, name, loc, mat_glass, mat_silver):
    """构建真实屋脊光学五棱镜晶体与镀银防反射顶部护罩。"""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    hw = 1.66
    profile = [
        (-1.45, -1.02),
        (1.64, -0.76),
        (1.86, 0.56),
        (0.14, 1.82),
        (-1.54, 0.90),
    ]
    verts = [(-hw, y, z) for y, z in profile] + [(hw, y, z) for y, z in profile]
    faces = [
        (0, 1, 2, 3, 4),
        (9, 8, 7, 6, 5),
        (0, 5, 6, 1),
        (1, 6, 7, 2),
        (2, 7, 8, 3),
        (3, 8, 9, 4),
        (4, 9, 5, 0),
    ]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_glass)
    obj.parent = parent

    add_box(parent, f"{name}_RoofShield", (loc[0], loc[1] + 0.08, loc[2] + 1.48), (3.40, 2.02, 0.20), mat_silver, rot=(0.24, 0, 0))
    return obj


def build_all_camera_assemblies():
    leather_c, leather_r = create_leather_textures(512)
    nameplate_tex = create_nameplate_texture(512, 128)
    lens_scale_tex = create_lens_scale_texture(1024, 512)
    film_tex = create_film_cassette_texture(512, 512)
    dial_tex = create_shutter_dial_texture(512)
    ground_glass_tex = create_ground_glass_texture(512)
    film_strip_tex = create_film_strip_texture(1024, 256)

    mat_chassis_alu = make_pbr_mat("CAM_ChassisAlu", (0.62, 0.64, 0.68), roughness=0.38, metallic=0.88)
    mat_chrome = make_pbr_mat("CAM_SilverChrome", (0.89, 0.90, 0.92), roughness=0.16, metallic=0.95)
    mat_stainless = make_pbr_mat("CAM_StainlessMount", (0.80, 0.82, 0.85), roughness=0.20, metallic=0.94)
    mat_brass = make_pbr_mat("CAM_MachinedBrass", (0.88, 0.69, 0.28), roughness=0.22, metallic=0.93)
    mat_anodized_black = make_pbr_mat("CAM_AnodizedBlack", (0.075, 0.078, 0.088), roughness=0.34, metallic=0.68)
    mat_crinkle_black = make_pbr_mat("CAM_CrinkleBlack", (0.055, 0.058, 0.065), roughness=0.68, metallic=0.28)
    mat_titanium = make_pbr_mat("CAM_TitaniumCurtain", (0.28, 0.29, 0.33), roughness=0.30, metallic=0.88)
    mat_blued_steel = make_pbr_mat("CAM_BluedSteel", (0.16, 0.30, 0.62), roughness=0.22, metallic=0.90)
    mat_red_dot = make_pbr_mat("CAM_CrimsonIndex", (0.90, 0.14, 0.12), roughness=0.24, metallic=0.15)
    mat_ruby = make_pbr_mat("CAM_RubyJewel", (0.88, 0.08, 0.26), roughness=0.10, metallic=0.25, coat=1.0)

    mat_leather = make_textured_mat("CAM_LeatheretteMat", leather_c, leather_r, roughness=0.68, metallic=0.06)
    mat_nameplate = make_textured_mat("CAM_NameplateMat", nameplate_tex, None, roughness=0.28, metallic=0.55)
    mat_lens_scale = make_textured_mat("CAM_LensScaleMat", lens_scale_tex, None, roughness=0.34, metallic=0.65)
    mat_film_can = make_textured_mat("CAM_FilmCanisterMat", film_tex, None, roughness=0.30, metallic=0.48)
    mat_shutter_dial = make_textured_mat("CAM_ShutterDialMat", dial_tex, None, roughness=0.28, metallic=0.72)
    mat_ground_glass = make_textured_mat("CAM_GroundGlassMat", ground_glass_tex, None, roughness=0.36, metallic=0.08, alpha=0.68)
    mat_film_strip = make_textured_mat("CAM_FilmStripMat", film_strip_tex, None, roughness=0.16, metallic=0.12, alpha=0.88)

    mat_mirror_silver = make_pbr_mat("CAM_ReflexMirrorMat", (0.95, 0.97, 1.0), roughness=0.03, metallic=0.99)
    mat_prism_glass = make_pbr_mat("CAM_PrismOpticalGlass", (0.76, 0.90, 0.99), roughness=0.04, metallic=0.10, alpha=0.58, coat=1.0)
    mat_lens_green = make_pbr_mat("CAM_GlassARGreen", (0.42, 0.95, 0.80), roughness=0.04, metallic=0.12, alpha=0.42, coat=1.0)
    mat_lens_magenta = make_pbr_mat("CAM_GlassARMagenta", (0.88, 0.48, 0.96), roughness=0.04, metallic=0.12, alpha=0.44, coat=1.0)
    mat_lens_amber = make_pbr_mat("CAM_GlassARAmber", (0.98, 0.78, 0.42), roughness=0.04, metallic=0.12, alpha=0.40, coat=1.0)

    # =====================================================================
    # 01. CAM_Chassis: 压铸铝合金圆角跑道主机身骨架
    # =====================================================================
    chassis = make_empty("CAM_Chassis")
    add_box(chassis, "Chassis_TopBridge", (0, 0.12, 2.52), (11.2, 2.86, 0.62), mat_chassis_alu, bevel_width=0.04)
    add_box(chassis, "Chassis_BotBridge", (0, 0.12, -2.52), (11.2, 2.86, 0.62), mat_chassis_alu, bevel_width=0.04)
    # 两侧半圆柱形暗盒包络框（与底盖/顶盖跑道外廓无缝贴合）
    add_cyl(chassis, "Chassis_LeftCylinder", (-5.45, 0.12, 0.0), 1.44, 5.42, mat_chassis_alu, segs=32)
    add_cyl(chassis, "Chassis_RightCylinder", (5.45, 0.12, 0.0), 1.44, 5.42, mat_chassis_alu, segs=32)
    add_box(chassis, "Chassis_GateFrameL", (-2.25, 0.12, 0.0), (0.68, 2.68, 4.70), mat_crinkle_black)
    add_box(chassis, "Chassis_GateFrameR", (2.25, 0.12, 0.0), (0.68, 2.68, 4.70), mat_crinkle_black)
    add_tube_ring(chassis, "Chassis_MirrorBoxThroat", (0, -1.25, -0.35), 2.76, 2.02, 0.44, mat_crinkle_black, segs=44)
    add_box(chassis, "Chassis_RailTop", (0, 1.46, 1.65), (7.6, 0.12, 0.34), mat_chrome)
    add_box(chassis, "Chassis_RailBot", (0, 1.46, -1.65), (7.6, 0.12, 0.34), mat_chrome)
    add_cyl(chassis, "Chassis_LeftBayShell", (-4.25, 0.12, 0.0), 1.32, 4.65, mat_crinkle_black, segs=24)
    add_cyl(chassis, "Chassis_RightBayShell", (4.25, 0.12, 0.0), 1.32, 4.65, mat_crinkle_black, segs=24)
    for sx in (-6.98, 6.98):
        add_cyl(chassis, f"Chassis_StrapPost_{sx}", (sx, 0.10, 1.76), 0.24, 0.48, mat_stainless, rot=(0, math.pi * 0.5, 0), segs=18)
        add_torus(chassis, f"Chassis_StrapRing_{sx}", (sx + (0.28 if sx > 0 else -0.28), 0.10, 1.76), 0.46, 0.08, mat_stainless, rot=(0, math.pi * 0.42, 0), major_segs=26, minor_segs=10)

    # =====================================================================
    # 02. CAM_Leatherette: 环绕圆弧荔枝纹饰皮护甲与经典发条自拍杆
    # =====================================================================
    leather = make_empty("CAM_Leatherette")
    add_box(leather, "Leather_FrontLeft", (-3.85, -1.44, 0.0), (3.40, 0.24, 5.06), mat_leather, bevel_width=0.06)
    add_box(leather, "Leather_FrontRight", (3.85, -1.44, 0.0), (3.40, 0.24, 5.06), mat_leather, bevel_width=0.06)
    add_cyl(leather, "Leather_RoundEndL", (-5.46, 0.12, 0.0), 1.56, 5.04, mat_leather, segs=32)
    add_cyl(leather, "Leather_RoundEndR", (5.46, 0.12, 0.0), 1.56, 5.04, mat_leather, segs=32)
    # 自拍拨杆与小红点锁扣 + 双 PC 闪光插孔
    add_cyl(leather, "Front_SelfTimerHub", (-3.45, -1.64, -0.45), 0.40, 0.28, mat_chrome, rot=(math.pi * 0.5, 0, 0), segs=24)
    add_box(leather, "Front_SelfTimerArm", (-3.45, -1.78, 0.34), (0.30, 0.14, 1.50), mat_chrome, rot=(0, 0.15, 0), bevel_width=0.03)
    add_cyl(leather, "Front_SelfTimerButton", (-3.22, -1.78, 0.92), 0.16, 0.16, mat_stainless, rot=(math.pi * 0.5, 0, 0), segs=16)
    add_cyl(leather, "Front_SyncSocket", (3.65, -1.62, 1.38), 0.22, 0.26, mat_stainless, rot=(math.pi * 0.5, 0, 0), segs=16)
    add_cyl(leather, "Front_DOFPreviewBtn", (3.65, -1.62, -0.92), 0.28, 0.26, mat_chrome, rot=(math.pi * 0.5, 0, 0), segs=18)

    # =====================================================================
    # 03. CAM_ShutterUnit: 纵走钛合金焦平面快门与红宝石轴承擒纵齿轮组
    # =====================================================================
    shutter = make_empty("CAM_ShutterUnit")
    add_box(shutter, "Shutter_FrameTop", (0, 1.08, 1.52), (4.35, 0.16, 0.55), mat_brass)
    add_box(shutter, "Shutter_FrameBot", (0, 1.08, -1.52), (4.35, 0.16, 0.55), mat_brass)
    add_box(shutter, "Shutter_FrameL", (-2.02, 1.08, 0), (0.42, 0.16, 3.55), mat_brass)
    add_box(shutter, "Shutter_FrameR", (2.02, 1.08, 0), (0.42, 0.16, 3.55), mat_brass)

    curtain_grp = make_empty("CAM_ShutterCurtain", parent=shutter)
    for idx in range(5):
        z_slat = -1.04 + idx * 0.52
        add_box(curtain_grp, f"Shutter_Slat_{idx}", (0, 1.12, z_slat), (3.68, 0.06, 0.49), mat_titanium, bevel_width=0.01)

    add_cyl(shutter, "Shutter_RollerL", (-2.10, 0.92, 0), 0.24, 3.6, mat_stainless, segs=16)
    add_cyl(shutter, "Shutter_RollerR", (2.10, 0.92, 0), 0.24, 3.6, mat_stainless, segs=16)
    gears_grp = make_empty("CAM_EscapementGear", (2.68, 0.95, -1.25), parent=shutter)
    add_toothed_gear(gears_grp, "Gear_MainBrass", (0, 0, 0), 0.56, 0.16, 16, mat_brass, mat_ruby)
    add_toothed_gear(gears_grp, "Gear_PinionBlue", (0.66, 0.06, 0.44), 0.36, 0.18, 12, mat_blued_steel, mat_ruby)
    add_toothed_gear(gears_grp, "Gear_EscapeWheel", (-0.42, 0.08, 0.62), 0.40, 0.13, 14, mat_brass, mat_ruby)

    # =====================================================================
    # 04. CAM_FilmSystem: 35mm 胶卷暗盒、穿孔片条与齿孔片轴
    # =====================================================================
    film = make_empty("CAM_FilmSystem")
    add_cyl(film, "Film_Canister", (-4.30, 0.22, 0.0), 1.12, 3.55, mat_film_can, segs=36)
    add_cyl(film, "Film_CapTop", (-4.30, 0.22, 1.82), 1.18, 0.14, mat_anodized_black, segs=36)
    add_cyl(film, "Film_CapBot", (-4.30, 0.22, -1.82), 1.18, 0.14, mat_anodized_black, segs=36)
    add_cyl(film, "Film_SpoolShaft", (-4.30, 0.22, 2.02), 0.38, 0.52, mat_anodized_black, segs=18)

    add_box(film, "Film_WebSpan", (0.0, 1.28, 0.0), (8.2, 0.04, 3.38), mat_film_strip)
    sprocket = make_empty("CAM_SprocketDrum", (4.30, 0.22, 0.0), parent=film)
    add_cyl(sprocket, "Takeup_SpoolCore", (0, 0, 0), 0.92, 3.58, mat_anodized_black, segs=28)
    add_cyl(sprocket, "Takeup_FlangeTop", (0, 0, 1.72), 1.16, 0.10, mat_chrome, segs=28)
    add_cyl(sprocket, "Takeup_FlangeBot", (0, 0, -1.72), 1.16, 0.10, mat_chrome, segs=28)
    add_cyl(sprocket, "Sprocket_FeedShaft", (-1.35, 0.88, 0), 0.34, 3.48, mat_stainless, segs=18)

    # =====================================================================
    # 05. CAM_BackDoor: 圆角包边后背压片盖板
    # =====================================================================
    back_door = make_empty("CAM_BackDoor")
    add_box(back_door, "Back_OuterShell", (0, 1.76, 0.0), (11.4, 0.34, 5.20), mat_crinkle_black, bevel_width=0.06)
    add_cyl(back_door, "Back_HingeEnd", (5.55, 1.56, 0.0), 0.42, 5.18, mat_crinkle_black, segs=24)
    add_cyl(back_door, "Back_LatchEnd", (-5.55, 1.56, 0.0), 0.42, 5.18, mat_crinkle_black, segs=24)
    add_box(back_door, "Back_PressurePlate", (0, 1.54, 0.0), (4.60, 0.12, 3.35), mat_anodized_black, bevel_width=0.02)
    add_box(back_door, "Back_MemoFrame", (0, 1.97, -0.15), (3.15, 0.09, 2.35), mat_chrome, bevel_width=0.02)
    add_box(back_door, "Back_MemoInsert", (0, 1.98, -0.15), (2.75, 0.10, 1.95), mat_crinkle_black)
    add_cyl(back_door, "Back_HingeBar", (5.92, 1.62, 0.0), 0.14, 4.90, mat_chrome, segs=16)
    add_box(back_door, "Back_LatchTab", (-5.92, 1.66, 0.20), (0.28, 0.32, 1.25), mat_chrome)

    # =====================================================================
    # 06. CAM_BottomPlate: 黄铜圆角跑道形底盖
    # =====================================================================
    bottom = make_empty("CAM_BottomPlate")
    add_stadium_plate(bottom, "Base_MainPlate", (0, 0.12, -3.02), 10.95, 1.64, 0.46, mat_chrome, bevel=0.06)
    add_cyl(bottom, "Base_TripodRing", (0.0, 0.12, -3.27), 0.72, 0.16, mat_brass, segs=28)
    add_cyl(bottom, "Base_TripodHole", (0.0, 0.12, -3.29), 0.34, 0.18, mat_anodized_black, segs=18)
    add_cyl(bottom, "Base_LockKeyDisk", (-4.40, 0.12, -3.27), 0.86, 0.14, mat_stainless, segs=28)
    add_box(bottom, "Base_LockFlipTab", (-4.40, 0.12, -3.36), (1.35, 0.18, 0.16), mat_chrome, bevel_width=0.02)
    add_cyl(bottom, "Base_RewindRelease", (2.65, 0.12, -3.28), 0.32, 0.16, mat_stainless, segs=18)
    add_cyl(bottom, "Base_BatteryCoinCap", (4.55, 0.12, -3.27), 0.68, 0.14, mat_brass, segs=28)

    # =====================================================================
    # 07. CAM_TopPlate: 跑道圆角切削顶盖 + 精雕梯形军舰部 + CANDY M-35 铭牌
    # =====================================================================
    top_plate = make_empty("CAM_TopPlate")
    add_stadium_plate(top_plate, "Top_ShoulderBar", (0, 0.12, 3.22), 10.92, 1.64, 0.92, mat_chrome, bevel=0.07)
    add_sculpted_pentaprism_housing(top_plate, (0, 0.08, 4.02), mat_chrome, mat_nameplate, mat_anodized_black, mat_prism_glass)

    # =====================================================================
    # 08. CAM_Controls: 3D 滚花齿轮拨盘 + 带红色快门螺帽释放钮 + 过片扳手 + 倒片曲柄
    # =====================================================================
    controls = make_empty("CAM_Controls")
    adv_lever = make_empty("CAM_AdvanceLever", (4.85, 0.12, 3.88), parent=controls)
    add_cyl(adv_lever, "Adv_PivotBoss", (0, 0, 0), 0.70, 0.38, mat_chrome, segs=28, bevel_width=0.03)
    add_box(adv_lever, "Adv_ArmBar", (0.62, 0.68, 0.12), (0.48, 1.75, 0.22), mat_chrome, rot=(0, 0, -0.45), bevel_width=0.04)
    add_box(adv_lever, "Adv_ThumbTip", (1.28, 1.25, 0.12), (0.62, 1.05, 0.28), mat_anodized_black, rot=(0, 0, -0.35), bevel_width=0.05)

    shutter_btn = make_empty("CAM_ShutterButton", (5.12, -0.58, 3.88), parent=controls)
    add_knurled_dial(shutter_btn, "Shutter_Collar", (0, 0, -0.10), 0.54, 0.32, mat_chrome, teeth=20)
    add_cyl(shutter_btn, "Shutter_Plunger", (0, 0, 0.24), 0.35, 0.44, mat_red_dot, segs=24, bevel_width=0.03)
    add_cyl(controls, "Ctrl_FrameCounterWin", (4.85, 0.12, 4.10), 0.32, 0.10, mat_prism_glass, segs=18)

    # 3D 滚花快门速度盘（外壳实体齿纹 + 顶部刻度数字表面）
    add_knurled_dial(controls, "Ctrl_ShutterKnurl", (3.08, -0.10, 3.96), 0.94, 0.56, mat_anodized_black, teeth=28)
    add_cyl(controls, "Ctrl_ShutterDialTop", (3.08, -0.10, 4.16), 0.86, 0.28, mat_shutter_dial, segs=36)

    add_knurled_dial(controls, "Ctrl_ASACollar", (-4.82, 0.12, 3.88), 0.94, 0.36, mat_anodized_black, teeth=28)
    add_knurled_dial(controls, "Ctrl_RewindKnob", (-4.82, 0.12, 4.28), 0.70, 0.44, mat_chrome, teeth=24)
    add_box(controls, "Ctrl_RewindCrankArm", (-4.82, -0.32, 4.56), (0.28, 0.92, 0.14), mat_chrome, bevel_width=0.02)
    add_cyl(controls, "Ctrl_RewindHandleTip", (-4.82, -0.78, 4.72), 0.14, 0.36, mat_chrome, segs=14)

    # =====================================================================
    # 09. CAM_PrismMirror: 五棱镜晶体、裂像 Fresnel 毛玻璃对焦屏与 45° 反光镜
    # =====================================================================
    prism_mirror = make_empty("CAM_PrismMirror")
    add_pentaprism_block(prism_mirror, "Optic_Pentaprism", (0, 0.10, 3.50), mat_prism_glass, mat_anodized_black)
    add_box(prism_mirror, "Optic_FocusingScreen", (0, -0.05, 1.98), (3.45, 2.38, 0.12), mat_ground_glass)
    add_box(prism_mirror, "Optic_ScreenFrame", (0, -0.05, 1.98), (3.72, 2.62, 0.10), mat_brass)
    mirror_pivot = make_empty("CAM_ReflexMirror", (0, 0.82, 1.32), parent=prism_mirror)
    add_box(mirror_pivot, "Mirror_CarrierCradle", (0, -0.92, -0.92), (3.15, 2.35, 0.08), mat_anodized_black, rot=(-math.pi * 0.25, 0, 0))
    add_box(mirror_pivot, "Mirror_SilverGlass", (0, -0.95, -0.88), (2.96, 2.20, 0.06), mat_mirror_silver, rot=(-math.pi * 0.25, 0, 0))

    # =====================================================================
    # 10. CAM_LensMount: 不锈钢三爪镜头卡口法兰与机械光圈拨杆
    # =====================================================================
    lens_mount = make_empty("CAM_LensMount")
    add_tube_ring(lens_mount, "Mount_SteelFlange", (0, -1.68, -0.35), 2.95, 2.15, 0.36, mat_stainless, segs=56)
    add_cyl(lens_mount, "Mount_RedDot", (-1.55, -1.87, 1.72), 0.14, 0.07, mat_red_dot, rot=(math.pi * 0.5, 0, 0), segs=18)
    for ang_deg in (38, 142, 218, 322):
        ar = math.radians(ang_deg)
        sx = 2.55 * math.cos(ar)
        sz = -0.35 + 2.55 * math.sin(ar)
        add_cyl(lens_mount, f"Mount_Screw_{ang_deg}", (sx, -1.86, sz), 0.11, 0.06, mat_chrome, rot=(math.pi * 0.5, 0, 0), segs=14)
    add_box(lens_mount, "Mount_ApertureLever", (1.82, -1.55, -0.35), (0.28, 0.65, 0.24), mat_brass)

    # =====================================================================
    # 11. CAM_Aperture: 黄铜双螺旋对焦机构与真实月牙弧形十片虹膜光圈叶片
    # =====================================================================
    aperture_grp = make_empty("CAM_Aperture")
    add_tube_ring(aperture_grp, "Aperture_BrassHelicoid", (0, -2.55, -0.35), 2.56, 2.04, 0.92, mat_brass, segs=56)
    add_tube_ring(aperture_grp, "Aperture_ActuatorRing", (0, -2.65, -0.35), 2.38, 1.66, 0.28, mat_anodized_black, segs=56)

    num_blades = 10
    ring_r = 1.88

    # 构建专业 35mm 单反弯曲月牙光圈叶片截面：
    # - 处于全开 (0°) 时严格隐匿于 1.63..2.22 沟槽内不遮挡通光孔径
    # - 收小光圈 (最大 +0.64 rad) 时十片叶片平滑交叠围成密不透光的十边形光孔，绝不向外穿出黄铜环
    pts_outer = []
    pts_inner = []
    n_arc = 20
    for j in range(n_arc + 1):
        t = j / n_arc
        phi = -0.06 + t * 1.50
        heel_taper = min(1.0, t / 0.14)
        r_out = 2.04 + 0.22 * heel_taper - 0.14 * (t ** 2.6)
        pts_outer.append((r_out * math.cos(phi) - ring_r, r_out * math.sin(phi)))
    for j in range(n_arc, -1, -1):
        t = j / n_arc
        phi = -0.06 + t * 1.50
        r_in = 1.63 - 0.15 * math.sin(t * math.pi)
        pts_inner.append((r_in * math.cos(phi) - ring_r, r_in * math.sin(phi)))
    blade_poly = pts_outer + pts_inner

    for i in range(num_blades):
        a = (2.0 * math.pi * i) / num_blades
        px = ring_r * math.cos(a)
        pz = -0.35 + ring_r * math.sin(a)

        # 黄铜定位销钉
        add_cyl(aperture_grp, f"Aperture_PivotPin_{i}", (px, -2.65, pz), 0.045, 0.20, mat_brass, rot=(math.pi * 0.5, 0, 0), segs=12)

        blade_pivot = make_empty(f"CAM_Blade_{i}", (px, -2.65, pz), parent=aperture_grp)
        # 绕 Blender +Y 轴旋转 -a，使局部 +X 严格指向径向外部、局部 +Z 指向切线逆时针方向
        blade_pivot.rotation_euler = Euler((0.0, -a, 0.0), "XYZ")

        bm = bmesh.new()
        y0 = -0.055 + i * 0.011
        y1 = y0 + 0.012
        v_bot = [bm.verts.new((lx, y0, lz)) for lx, lz in blade_poly]
        v_top = [bm.verts.new((lx, y1, lz)) for lx, lz in blade_poly]
        f1 = bm.faces.new(v_bot[::-1])
        f2 = bm.faces.new(v_top)
        m_pts = len(blade_poly)
        for k in range(m_pts):
            kn = (k + 1) % m_pts
            bm.faces.new((v_bot[k], v_bot[kn], v_top[kn], v_top[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=[f1, f2])

        blade_mesh = bpy.data.meshes.new(f"BladeMesh_{i}")
        bm.to_mesh(blade_mesh)
        bm.free()

        leaf_obj = bpy.data.objects.new(f"Blade_Leaf_{i}", blade_mesh)
        leaf_obj.parent = blade_pivot
        leaf_obj.data.materials.append(mat_anodized_black)
        bpy.context.collection.objects.link(leaf_obj)

    # =====================================================================
    # 12. CAM_Optics: 六片四组 Gauss 50mm f/1.4 镀膜光学玻璃镜片组
    # =====================================================================
    optics = make_empty("CAM_Optics")
    g0 = make_empty("CAM_Glass_0", (0, -1.98, -0.35), parent=optics)
    add_optical_glass_element(g0, "Glass_Elem_0", (0, 0, 0), 1.62, 0.42, 0.20, 0.16, 0.12, mat_lens_green)
    add_tube_ring(g0, "Spacer_0", (0, 0, 0), 1.82, 1.58, 0.24, mat_anodized_black, segs=44)

    g1 = make_empty("CAM_Glass_1", (0, -2.42, -0.35), parent=optics)
    add_optical_glass_element(g1, "Glass_Elem_1", (0, 0, 0), 1.58, 0.16, 0.36, -0.08, -0.06, mat_lens_magenta)
    add_tube_ring(g1, "Spacer_1", (0, 0, 0), 1.80, 1.54, 0.28, mat_brass, segs=44)

    g2 = make_empty("CAM_Glass_2", (0, -3.12, -0.35), parent=optics)
    add_optical_glass_element(g2, "Glass_Elem_2", (0, 0, 0), 1.72, 0.48, 0.22, 0.24, -0.08, mat_lens_amber)
    add_tube_ring(g2, "Spacer_2", (0, 0, 0), 1.94, 1.68, 0.26, mat_anodized_black, segs=44)

    g3 = make_empty("CAM_Glass_3", (0, -3.68, -0.35), parent=optics)
    add_optical_glass_element(g3, "Glass_Elem_3", (0, 0, 0), 1.95, 0.52, 0.20, 0.26, 0.12, mat_lens_green)
    add_tube_ring(g3, "Spacer_3", (0, 0, 0), 2.18, 1.90, 0.28, mat_anodized_black, segs=48)

    g4 = make_empty("CAM_Glass_4", (0, -4.22, -0.35), parent=optics)
    add_optical_glass_element(g4, "Glass_Elem_4", (0, 0, 0), 2.15, 0.56, 0.24, 0.34, -0.10, mat_lens_magenta)
    add_tube_ring(g4, "Lens_NameRing", (0, -0.14, 0), 2.46, 2.08, 0.14, mat_anodized_black, segs=52)

    # =====================================================================
    # 13. CAM_LensBarrel: 高清数字标尺 + 真实 3D 滚花棱纹外镜筒
    # =====================================================================
    barrel = make_empty("CAM_LensBarrel")
    add_tube_ring(barrel, "Barrel_ScaleShell", (0, -3.28, -0.35), 2.94, 2.48, 2.95, mat_lens_scale, segs=64)
    # 36 条实体 3D 机械对焦棱纹滚花（真实几何剪影高光）
    for k in range(36):
        ang = (2.0 * math.pi * k) / 36.0
        rx = 2.96 * math.cos(ang)
        rz = -0.35 + 2.96 * math.sin(ang)
        add_box(barrel, f"Barrel_KnurlRib_{k}", (rx, -3.72, rz), (0.09, 0.88, 0.12), mat_anodized_black, rot=(0, -ang, 0))
    add_box(barrel, "Barrel_FocusTab", (0, -3.45, -3.30), (1.08, 0.56, 0.40), mat_chrome, bevel_width=0.05)

    # =====================================================================
    # 14. CAM_LensHood: 复古镂空金属遮光罩与前镀铬滤镜压环
    # =====================================================================
    hood = make_empty("CAM_LensHood")
    add_tube_ring(hood, "Hood_ChromeFilterRim", (0, -4.85, -0.35), 2.86, 2.38, 0.42, mat_chrome, segs=56)
    add_tube_ring(hood, "Hood_SlottedFront", (0, -5.58, -0.35), 3.16, 2.84, 1.18, mat_anodized_black, segs=56)
    for deg in (45, 135, 225, 315):
        r = math.radians(deg)
        add_box(hood, f"Hood_Rib_{deg}", (3.06 * math.cos(r), -5.55, -0.35 + 3.06 * math.sin(r)), (0.24, 1.15, 0.32), mat_anodized_black, rot=(0, -r, 0))


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "film-camera-kit.glb")

    build_all_camera_assemblies()

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出旗舰精雕复古机械胶片相机资产: {out_path}")


if __name__ == "__main__":
    main()
