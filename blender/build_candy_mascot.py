"""
Candy 3D 首页主视觉糖果晶体模型生成脚本（Blender 5.3+ 无头模式运行）
功能：
1. 生成切面宝石糖果核心、环绕糖霜扭转丝带与悬浮糖珠簇；
2. 生成 UV 展开并合成高质量糖果渐变/条纹程序化贴图（用于后续 gltf-transform KTX2 压缩）；
3. 导出原始 GLB 到 blender/raw/candy-mascot.glb。
"""

import math
import os
import bpy
import bmesh
from mathutils import Euler, Vector


def clear_scene():
    """清空 Blender 默认场景中的所有物体、网格与材质。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_candy_texture(name: str, size: int = 512) -> bpy.types.Image:
    """在 Blender 中程序化生成糖果彩虹条纹 PBR 基础色贴图（2 的幂尺寸以适配 KTX2）。"""
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)

    # 糖果色板：草莓粉 -> 香芋紫 -> 蜜桃橙 -> 薄荷青 -> 天空蓝
    palette = [
        (1.00, 0.32, 0.62),
        (0.74, 0.36, 0.98),
        (1.00, 0.62, 0.32),
        (0.24, 0.88, 0.78),
        (0.32, 0.68, 1.00),
    ]

    for y in range(size):
        v = y / size
        for x in range(size):
            u = x / size
            # 斜向糖果旋涡波纹
            wave = (u * 2.0 + v * 3.0 + 0.14 * math.sin(u * math.tau * 3.0)) % 1.0
            scaled = wave * len(palette)
            idx0 = int(scaled) % len(palette)
            idx1 = (idx0 + 1) % len(palette)
            t = scaled - int(scaled)
            # 平滑插值
            smooth_t = t * t * (3.0 - 2.0 * t)
            c0 = palette[idx0]
            c1 = palette[idx1]

            # 细微糖晶闪粉颗粒高光
            sparkle = 0.08 * (0.5 + 0.5 * math.sin((x * 13.7 + y * 29.3) * 0.35))
            r = min(1.0, c0[0] * (1.0 - smooth_t) + c1[0] * smooth_t + sparkle)
            g = min(1.0, c0[1] * (1.0 - smooth_t) + c1[1] * smooth_t + sparkle)
            b = min(1.0, c0[2] * (1.0 - smooth_t) + c1[2] * smooth_t + sparkle)

            offset = (y * size + x) * 4
            pixels[offset] = r
            pixels[offset + 1] = g
            pixels[offset + 2] = b
            pixels[offset + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def make_textured_material(name: str, image: bpy.types.Image, roughness: float = 0.16, metallic: float = 0.18):
    """创建带图像贴图的 Principled BSDF 材质，确保 glTF 导出内嵌纹理供 KTX2 压缩。"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.05

    tex_node = nodes.new("ShaderNodeTexImage")
    tex_node.image = image
    tex_node.location = (-320, 260)
    links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def create_solid_material(name: str, color, roughness: float = 0.2, metallic: float = 0.1, emission=None):
    """创建高光糖果纯色材质。"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.45
    return mat


def unwrap_box_uv(obj: bpy.types.Object):
    """为生成的网格自动生成整洁的智能 UV 投影。"""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def build_candy_core(mat):
    """构建中央切面糖果水晶核心（倒角二十面体 + 扭曲造型）。"""
    mesh = bpy.data.meshes.new("CandyCoreMesh")
    obj = bpy.data.objects.new("CandyCore", mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.05)
    # 轻微拉长形成宝石糖果比例
    for v in bm.verts:
        v.co.y *= 1.18
        twist = v.co.y * 0.45
        c, s = math.cos(twist), math.sin(twist)
        nx = v.co.x * c - v.co.z * s
        nz = v.co.x * s + v.co.z * c
        v.co.x, v.co.z = nx, nz
    bm.to_mesh(mesh)
    bm.free()

    unwrap_box_uv(obj)
    obj.data.materials.append(mat)
    # 使用平坦着色凸显宝石切面质感
    for poly in obj.data.polygons:
        poly.use_smooth = False
    return obj


def build_swirl_ring(name: str, radius: float, tube_radius: float, tilt: tuple, mat):
    """构建环绕糖果核心的螺旋丝带圆环。"""
    bpy.ops.mesh.primitive_torus_add(
        major_segments=64,
        minor_segments=20,
        major_radius=radius,
        minor_radius=tube_radius,
        location=(0, 0, 0),
    )
    ring = bpy.context.active_object
    ring.name = name
    ring.rotation_euler = Euler(tilt, "XYZ")

    # 沿环面添加波浪起伏使其更具糖果丝带动感
    for v in ring.data.vertices:
        ang = math.atan2(v.co.y, v.co.x)
        v.co.z += 0.11 * math.sin(ang * 4.0)

    unwrap_box_uv(ring)
    ring.data.materials.append(mat)
    for poly in ring.data.polygons:
        poly.use_smooth = True
    return ring


def build_sugar_pearls(mat_pink, mat_cyan, mat_gold):
    """在糖果周围布置悬浮糖珠与迷你菱形晶体。"""
    mats = [mat_pink, mat_cyan, mat_gold]
    orbit_specs = [
        (1.95, 0.20, 0.16, 0.35),
        (2.15, 0.14, 0.12, 1.45),
        (1.85, -0.32, 0.15, 2.55),
        (2.25, 0.42, 0.11, 3.65),
        (1.90, -0.18, 0.18, 4.70),
        (2.10, 0.12, 0.13, 5.55),
    ]
    for idx, (r, y_off, sz, angle) in enumerate(orbit_specs):
        pos = Vector((r * math.cos(angle), y_off, r * math.sin(angle)))
        if idx % 2 == 0:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=sz, location=pos)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=sz * 1.15, location=pos)
        pearl = bpy.context.active_object
        pearl.name = f"SugarPearl_{idx + 1}"
        pearl.data.materials.append(mats[idx % len(mats)])
        for poly in pearl.data.polygons:
            poly.use_smooth = idx % 2 == 0


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "candy-mascot.glb")

    candy_tex = create_candy_texture("CandySwirlAlbedo", 512)
    mat_core = make_textured_material("CandyCoreMat", candy_tex, roughness=0.14, metallic=0.12)
    mat_ring_a = make_textured_material("CandyRibbonMat", candy_tex, roughness=0.18, metallic=0.22)
    mat_pink = create_solid_material("PearlPink", (1.0, 0.35, 0.66), roughness=0.12, metallic=0.15, emission=(1.0, 0.25, 0.55))
    mat_cyan = create_solid_material("PearlCyan", (0.22, 0.88, 0.96), roughness=0.12, metallic=0.15, emission=(0.15, 0.78, 0.95))
    mat_gold = create_solid_material("PearlGold", (1.0, 0.76, 0.32), roughness=0.16, metallic=0.35, emission=(1.0, 0.65, 0.2))

    build_candy_core(mat_core)
    build_swirl_ring("CandyRingPrimary", 1.56, 0.085, (math.radians(66), math.radians(18), 0), mat_ring_a)
    build_swirl_ring("CandyRingSecondary", 1.76, 0.048, (math.radians(-58), math.radians(32), 0), mat_cyan)
    build_sugar_pearls(mat_pink, mat_cyan, mat_gold)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出首页糖果模型: {out_path}")


if __name__ == "__main__":
    main()
