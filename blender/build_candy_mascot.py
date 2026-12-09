"""
Candy 3D 首页「简化银河系 · Stylized Barred Spiral Milky Way」模型生成脚本（Blender 5.3+ 无头模式运行）
结构设计：
1. GalacticBulge & GalacticBar：银河系标志性的棒旋中心核球与微暖金粉恒星棒结构
2. SpiralArm_Perseus / SpiralArm_Scutum / SpiralArm_Sagittarius / SpiralArm_Norma：
   四条对数螺线立体流光旋臂星带（从星系棒两端自然旋出，渐细渐薄）
3. StarClusterNodes：旋臂上的亮星团钻石晶体与猎户座支臂「太阳系坐标微标」
4. 生成 1024x1024 梦幻银河星云渐变纹理（金白银心 -> 玫瑰粉紫 -> 极光冰蓝），导出至 blender/raw/candy-mascot.glb
"""

import math
import os
import bpy
import bmesh
from mathutils import Euler, Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_galaxy_nebula_texture(name: str = "MilkyWayNebulaTex", size: int = 1024) -> bpy.types.Image:
    """生成 1024x1024 银河星云渐变纹理：银心暖金白 -> 中段粉紫星云 -> 外臂冰蓝电光。"""
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)

    for y in range(size):
        v = y / size  # 纵向沿旋臂由内到外 0..1
        for x in range(size):
            u = x / size
            # 银心到外臂色温过渡
            if v < 0.35:
                t = v / 0.35
                c0 = (1.00, 0.92, 0.72)  # 银心暖金白
                c1 = (1.00, 0.48, 0.78)  # 粉紫星云
            elif v < 0.72:
                t = (v - 0.35) / 0.37
                c0 = (1.00, 0.48, 0.78)
                c1 = (0.64, 0.42, 0.98)  # 紫罗兰星云
            else:
                t = (v - 0.72) / 0.28
                c0 = (0.64, 0.42, 0.98)
                c1 = (0.28, 0.82, 1.00)  # 外臂电光蓝

            st = t * t * (3.0 - 2.0 * t)
            # 纵横星云丝缕纹理
            filament = 0.08 * math.sin(u * math.tau * 4.0 + v * 10.0) + 0.05 * math.cos(v * math.tau * 7.0)
            spark = 0.14 if (math.sin(x * 0.63 + y * 0.97) * math.cos(x * 0.41 - y * 0.79)) > 0.86 else 0.0

            r = min(1.0, max(0.0, c0[0] * (1.0 - st) + c1[0] * st + filament + spark))
            g = min(1.0, max(0.0, c0[1] * (1.0 - st) + c1[1] * st + filament + spark))
            b = min(1.0, max(0.0, c0[2] * (1.0 - st) + c1[2] * st + filament + spark))

            off = (y * size + x) * 4
            pixels[off] = r
            pixels[off + 1] = g
            pixels[off + 2] = b
            pixels[off + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def make_galaxy_material(name: str, image: bpy.types.Image, emit_strength: float = 0.55):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Metallic"].default_value = 0.15

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_emissive_material(name: str, color, emit_color, strength: float = 1.2, roughness: float = 0.15):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.2
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def build_galactic_bulge_and_bar(mat_core, mat_bar):
    """构建银河系棒旋核心：发光扁球核球 + 贯穿核心的星系棒（Barred Spiral）。"""
    # 中央核球（略微扁平的椭球）
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, radius=0.46, location=(0, 0, 0))
    bulge = bpy.context.active_object
    bulge.name = "GalacticBulge"
    bulge.scale = (1.18, 0.92, 0.56)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bulge.data.materials.append(mat_core)
    for poly in bulge.data.polygons:
        poly.use_smooth = True

    # 银河星系棒（沿 X 轴延展约 1.5 单位）
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.34, location=(0, 0, 0))
    bar = bpy.context.active_object
    bar.name = "GalacticBar"
    bar.scale = (2.25, 0.62, 0.36)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bar.data.materials.append(mat_bar)
    for poly in bar.data.polygons:
        poly.use_smooth = True


def build_spiral_arm_ribbon(
    name: str,
    start_angle: float,
    start_r: float,
    end_r: float,
    turns: float,
    base_width: float,
    mat,
):
    """沿着对数螺线扫掠生成带有 UV 的银河系立体流光旋臂骨架。"""
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    steps = 72
    rings = []

    # 扁平菱形截面，边缘自然收薄
    prof = [
        (1.0, 0.0),
        (0.0, 1.0),
        (-1.0, 0.0),
        (0.0, -1.0),
    ]

    for i in range(steps + 1):
        t = i / steps
        angle = start_angle + t * turns * math.tau
        # 略带波浪起伏的星盘立体感
        r = start_r + (end_r - start_r) * (t ** 0.88)
        z = 0.055 * math.sin(t * math.pi * 2.5 + start_angle) * (1.0 - t * 0.4)
        center = Vector((r * math.cos(angle), r * math.sin(angle), z))

        radial = Vector((math.cos(angle), math.sin(angle), 0.0))
        up = Vector((0.0, 0.0, 1.0))

        # 旋臂宽度：头尾收尖、中段饱满
        w = base_width * math.sin(t * math.pi) ** 0.55 + 0.025
        h = 0.032 * (1.0 - t * 0.65)

        ring = []
        for px, pz in prof:
            pos = center + radial * (px * w) + up * (pz * h)
            ring.append(bm.verts.new(pos))
        rings.append((t, ring))

    n_prof = len(prof)
    for i in range(steps):
        t0, r0 = rings[i]
        t1, r1 = rings[i + 1]
        for j in range(n_prof):
            nj = (j + 1) % n_prof
            f = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            u0 = j / n_prof
            u1 = (j + 1) / n_prof
            f.loops[0][uv_layer].uv = (u0, t0)
            f.loops[1][uv_layer].uv = (u1, t0)
            f.loops[2][uv_layer].uv = (u1, t1)
            f.loops[3][uv_layer].uv = (u0, t1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def build_star_clusters_and_solar_beacon(mat_pink, mat_cyan, mat_gold):
    """沿旋臂布置若干平滑发光球形亮星团，并在猎户臂位置放置代表太阳系的冰蓝球形坐标星标。"""
    mats = [mat_pink, mat_cyan, mat_gold]
    # 沿两条主旋臂分布 12 个平滑球形亮星团
    for i in range(12):
        arm = i % 2
        t = 0.18 + (i // 2) * 0.13
        ang = arm * math.pi + t * 0.95 * math.tau
        r = 0.68 + (2.55 - 0.68) * (t ** 0.88)
        z = 0.06 * math.sin(i * 1.4)
        sz = 0.038 + (i % 3) * 0.015

        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=24,
            ring_count=16,
            radius=sz,
            location=(r * math.cos(ang), r * math.sin(ang), z),
        )
        star = bpy.context.active_object
        star.name = f"StarClusterNode_{i + 1}"
        star.data.materials.append(mats[i % len(mats)])
        for poly in star.data.polygons:
            poly.use_smooth = True

    # 猎户座支臂「太阳系坐标星标」（约距银心 55% 半径处）
    sol_ang = 0.78 * math.pi
    sol_r = 1.48
    sol_pos = Vector((sol_r * math.cos(sol_ang), sol_r * math.sin(sol_ang), 0.03))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.055, location=sol_pos)
    sol = bpy.context.active_object
    sol.name = "OrionSolarBeacon"
    sol.data.materials.append(mat_cyan)
    for poly in sol.data.polygons:
        poly.use_smooth = True

    bpy.ops.mesh.primitive_torus_add(
        major_segments=36,
        minor_segments=12,
        major_radius=0.11,
        minor_radius=0.012,
        location=sol_pos,
    )
    sol_ring = bpy.context.active_object
    sol_ring.name = "OrionSolarBeaconRing"
    sol_ring.data.materials.append(mat_gold)
    for poly in sol_ring.data.polygons:
        poly.use_smooth = True


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "candy-mascot.glb")

    nebula_tex = create_galaxy_nebula_texture("MilkyWayNebulaTex", 1024)
    mat_arm_main = make_galaxy_material("MilkyWayMainArm", nebula_tex, emit_strength=0.65)
    mat_arm_sub = make_galaxy_material("MilkyWaySubArm", nebula_tex, emit_strength=0.45)

    mat_bulge = make_emissive_material("GalacticBulgeMat", (1.0, 0.94, 0.78), (1.0, 0.88, 0.62), strength=1.8)
    mat_bar = make_emissive_material("GalacticBarMat", (1.0, 0.76, 0.72), (1.0, 0.64, 0.72), strength=1.1)
    mat_pink = make_emissive_material("ClusterPink", (1.0, 0.45, 0.80), (1.0, 0.35, 0.74), strength=1.4)
    mat_cyan = make_emissive_material("ClusterCyan", (0.35, 0.90, 1.0), (0.28, 0.85, 1.0), strength=1.6)
    mat_gold = make_emissive_material("ClusterGold", (1.0, 0.85, 0.45), (1.0, 0.78, 0.35), strength=1.5)

    build_galactic_bulge_and_bar(mat_bulge, mat_bar)

    # 两条主旋臂（英仙臂 Perseus & 盾牌-半人马臂 Scutum-Centaurus）从星系棒两端延展
    build_spiral_arm_ribbon("SpiralArm_Perseus", 0.0, 0.66, 2.65, 0.92, 0.16, mat_arm_main)
    build_spiral_arm_ribbon("SpiralArm_Scutum", math.pi, 0.66, 2.65, 0.92, 0.16, mat_arm_main)

    # 两条次级旋臂（人马臂 & 矩尺臂）交错丰富银河螺旋层次
    build_spiral_arm_ribbon("SpiralArm_Sagittarius", math.pi * 0.52, 0.56, 2.35, 0.82, 0.10, mat_arm_sub)
    build_spiral_arm_ribbon("SpiralArm_Norma", math.pi * 1.52, 0.56, 2.35, 0.82, 0.10, mat_arm_sub)

    build_star_clusters_and_solar_beacon(mat_pink, mat_cyan, mat_gold)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出简化银河系主视觉模型: {out_path}")


if __name__ == "__main__":
    main()
