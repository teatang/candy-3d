"""
太阳系高分辨率程序化行星贴图与基础球体资产生成脚本（Blender 5.3+ 无头模式运行）
利用 Blender 内置 NumPy 向量化合成 13 张高精细度 2 的幂行星与卫星贴图：
- 太阳光球米粒组织、水星陨石坑、金星硫酸云带
- 地球昼间海陆地形/极冠、地球夜间城市灯光、地球气旋云层
- 月球月海与环形山撞击射线
- 火星赤铁矿荒漠与极地冰盖、木星大红斑与湍流云带
- 土星淡金条纹与含卡西尼缝/恩克缝的透明行星环
- 天王星冰蓝甲烷层、海王星深海蓝暴风带
最终导出至 blender/raw/solar-kit.glb，并由 gltf-transform 压缩为 Draco + KTX2。
"""

import os
import bpy
import numpy as np


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def fbm_sphere(w: int, h: int, seed: int = 42, octaves: int = 5, base_freq: float = 3.0) -> np.ndarray:
    """在球面经纬度 (u, v) 上生成无缝周期性 3D 三角分形噪声（避免接缝伪影）。"""
    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, np.pi, h, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)
    sx = np.sin(vv) * np.cos(uu)
    sy = np.cos(vv)
    sz = np.sin(vv) * np.sin(uu)

    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.55
    freq = base_freq
    norm = 0.0
    for _ in range(octaves):
        # 叠加多方向随机波矢的干涉近似 3D 分形噪声（高速向量化且天然球面无缝）
        layer = np.zeros((h, w), dtype=np.float32)
        for _k in range(4):
            vec = rng.normal(size=3).astype(np.float32)
            vec /= np.linalg.norm(vec) + 1e-6
            phase = float(rng.uniform(0, 2.0 * np.pi))
            proj = (sx * vec[0] + sy * vec[1] + sz * vec[2]) * freq + phase
            layer += np.sin(proj)
        acc += (layer / 4.0) * amp
        norm += amp
        amp *= 0.52
        freq *= 2.07
    return (acc / norm) * 0.5 + 0.5


def craters_layer(w: int, h: int, count: int = 90, seed: int = 7) -> np.ndarray:
    """在球面坐标系生成多尺度环形山与撞击坑高度场。"""
    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, np.pi, h, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)
    sx = np.sin(vv) * np.cos(uu)
    sy = np.cos(vv)
    sz = np.sin(vv) * np.sin(uu)

    field = np.zeros((h, w), dtype=np.float32)
    for _ in range(count):
        theta = float(rng.uniform(0, 2.0 * np.pi))
        phi = float(np.arccos(rng.uniform(-0.96, 0.96)))
        cx = np.sin(phi) * np.cos(theta)
        cy = np.cos(phi)
        cz = np.sin(phi) * np.sin(theta)
        radius = float(rng.uniform(0.025, 0.14))

        dot = np.clip(sx * cx + sy * cy + sz * cz, -1.0, 1.0)
        dist = np.arccos(dot) / radius
        # 坑底凹陷 + 坑缘隆起
        bowl = np.clip(1.0 - dist * dist, 0.0, 1.0)
        rim = np.exp(-((dist - 1.0) ** 2) / 0.08) * 0.55
        field += rim - bowl * 0.75
    return np.clip(field * 0.45 + 0.5, 0.0, 1.0)


def create_image_from_rgba(name: str, rgba: np.ndarray, has_alpha: bool = False) -> bpy.types.Image:
    """将 (H, W, 4) float32 数组写入 Blender Image 并打包进工程。"""
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=has_alpha)
    img.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).ravel())
    img.pack()
    return img


def make_sun_tex():
    w, h = 512, 256
    gran = fbm_sphere(w, h, seed=11, octaves=6, base_freq=7.0)
    spots = fbm_sphere(w, h, seed=29, octaves=4, base_freq=4.0)
    mask_spot = np.clip((spots - 0.74) * 6.0, 0.0, 1.0)
    r = np.clip(0.95 + gran * 0.15 - mask_spot * 0.45, 0.25, 1.0)
    g = np.clip(0.42 + gran * 0.45 - mask_spot * 0.35, 0.08, 0.96)
    b = np.clip(0.08 + (gran ** 2) * 0.28 - mask_spot * 0.08, 0.02, 0.55)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Sun", rgba)


def make_mercury_tex():
    w, h = 512, 256
    base = fbm_sphere(w, h, seed=101, octaves=5, base_freq=4.0)
    cr = craters_layer(w, h, count=120, seed=102)
    val = np.clip(0.28 + base * 0.32 + (cr - 0.5) * 0.42, 0.12, 0.85)
    rgba = np.stack([val * 1.04, val * 0.99, val * 0.93, np.ones_like(val)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Mercury", rgba)


def make_venus_tex():
    w, h = 512, 256
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=201, octaves=5, base_freq=3.5)
    bands = 0.5 + 0.5 * np.sin(v * 14.0 + turb * 4.5)
    r = np.clip(0.78 + bands * 0.18 + turb * 0.06, 0.55, 0.98)
    g = np.clip(0.58 + bands * 0.20 + turb * 0.05, 0.38, 0.88)
    b = np.clip(0.30 + bands * 0.14, 0.18, 0.60)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Venus", rgba)


def make_earth_textures():
    w, h = 1024, 512
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    lat = np.abs(v)
    elev = fbm_sphere(w, h, seed=307, octaves=6, base_freq=2.3)
    detail = fbm_sphere(w, h, seed=313, octaves=5, base_freq=6.5)

    # 大陆海岸线阈值
    sea_level = 0.51
    is_land = elev > sea_level
    land_h = np.clip((elev - sea_level) / (1.0 - sea_level), 0.0, 1.0)
    ocean_d = np.clip((sea_level - elev) / sea_level, 0.0, 1.0)

    # 海洋颜色：浅海青蓝 -> 深海靛蓝
    r_sea = 0.03 + (1.0 - ocean_d) * 0.07
    g_sea = 0.13 + (1.0 - ocean_d) * 0.28
    b_sea = 0.34 + (1.0 - ocean_d) * 0.36

    # 陆地植被/沙漠/高原过渡（带纬度气候影响）
    arid = np.exp(-((lat - 0.28) ** 2) / 0.03) * detail
    r_land = 0.14 + arid * 0.48 + land_h * 0.32
    g_land = 0.34 + arid * 0.24 + land_h * 0.14
    b_land = 0.12 + arid * 0.10 + land_h * 0.16

    r = np.where(is_land, r_land, r_sea)
    g = np.where(is_land, g_land, g_sea)
    b = np.where(is_land, b_land, b_sea)

    # 南北极冰盖
    ice_mask = np.clip((lat - (0.82 - detail * 0.08)) * 12.0, 0.0, 1.0)
    r = r * (1.0 - ice_mask) + 0.92 * ice_mask
    g = g * (1.0 - ice_mask) + 0.95 * ice_mask
    b = b * (1.0 - ice_mask) + 0.99 * ice_mask

    day_rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)

    # 夜间城市灯光（集中在沿海和中低纬度适宜居住陆地）
    habitable = is_land & (lat < 0.70)
    coast_proximity = np.exp(-((elev - sea_level) ** 2) / 0.008)
    city_noise = fbm_sphere(w, h, seed=399, octaves=5, base_freq=14.0)
    lights = np.where(habitable, np.clip((city_noise * 0.65 + coast_proximity * 0.55 - 0.72) * 4.5, 0.0, 1.0), 0.0)
    # 高频点状城市网格
    u_grid = np.linspace(0, w, w, endpoint=False)[None, :]
    v_grid = np.linspace(0, h, h, endpoint=False)[:, None]
    city_dots = 0.45 + 0.55 * np.sin(u_grid * 0.9) * np.sin(v_grid * 0.9)
    lights = np.clip(lights * city_dots * 1.4, 0.0, 1.0)
    night_rgba = np.stack([lights * 1.0, lights * 0.78, lights * 0.42, np.ones_like(lights)], axis=-1).astype(np.float32)

    # 气旋与信风云层
    clouds_raw = fbm_sphere(w, h, seed=409, octaves=6, base_freq=3.8)
    swirl = fbm_sphere(w, h, seed=419, octaves=4, base_freq=7.2)
    cloud_alpha = np.clip((clouds_raw * 0.72 + swirl * 0.28 - 0.51) * 3.4, 0.0, 0.95)
    cloud_rgba = np.stack([np.ones_like(cloud_alpha), np.ones_like(cloud_alpha), np.ones_like(cloud_alpha), cloud_alpha], axis=-1).astype(np.float32)

    return (
        create_image_from_rgba("Tex_EarthDay", day_rgba),
        create_image_from_rgba("Tex_EarthNight", night_rgba),
        create_image_from_rgba("Tex_EarthClouds", cloud_rgba, has_alpha=True),
    )


def make_moon_tex():
    w, h = 512, 256
    maria = fbm_sphere(w, h, seed=503, octaves=5, base_freq=2.6)
    cr = craters_layer(w, h, count=140, seed=509)
    # 月海暗区与高地亮区
    albedo = 0.22 + np.clip((maria - 0.35) * 0.9, 0.0, 0.42) + (cr - 0.5) * 0.38
    val = np.clip(albedo, 0.14, 0.92)
    rgba = np.stack([val * 0.98, val * 0.98, val * 0.96, np.ones_like(val)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Moon", rgba)


def make_mars_tex():
    w, h = 512, 256
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    lat = np.abs(v)
    terrain = fbm_sphere(w, h, seed=601, octaves=6, base_freq=3.2)
    cr = craters_layer(w, h, count=70, seed=607)
    base = np.clip(terrain * 0.75 + cr * 0.25, 0.0, 1.0)
    r = np.clip(0.45 + base * 0.48, 0.25, 0.92)
    g = np.clip(0.18 + base * 0.28, 0.10, 0.55)
    b = np.clip(0.10 + base * 0.16, 0.06, 0.35)
    # 极地干冰帽
    ice = np.clip((lat - 0.88) * 14.0, 0.0, 1.0)
    r = r * (1.0 - ice) + 0.94 * ice
    g = g * (1.0 - ice) + 0.91 * ice
    b = b * (1.0 - ice) + 0.89 * ice
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Mars", rgba)


def make_jupiter_tex():
    w, h = 1024, 512
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=701, octaves=5, base_freq=5.2)

    # 纬向多频湍流云带
    lat_warped = v + (turb - 0.5) * 0.12
    bands = 0.5 + 0.5 * np.sin(lat_warped * 26.0) + 0.25 * np.cos(lat_warped * 52.0)
    bands = np.clip(bands / 1.25, 0.0, 1.0)

    r = 0.58 + bands * 0.32
    g = 0.40 + bands * 0.38
    b = 0.28 + bands * 0.36

    # 大红斑（南纬约 22°）
    du = ((u - 2.4 + np.pi) % (2.0 * np.pi)) - np.pi
    dv = v + 0.24
    spot = np.exp(-((du / 0.28) ** 2 + (dv / 0.11) ** 2))
    r = r * (1.0 - spot * 0.85) + 0.86 * (spot * 0.85)
    g = g * (1.0 - spot * 0.85) + 0.30 * (spot * 0.85)
    b = b * (1.0 - spot * 0.85) + 0.18 * (spot * 0.85)

    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Jupiter", rgba)


def make_saturn_textures():
    w, h = 512, 256
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=809, octaves=4, base_freq=4.0)
    bands = 0.5 + 0.5 * np.sin((v + (turb - 0.5) * 0.05) * 22.0)
    r = np.clip(0.72 + bands * 0.18, 0.55, 0.94)
    g = np.clip(0.62 + bands * 0.18, 0.45, 0.86)
    b = np.clip(0.42 + bands * 0.14, 0.28, 0.65)
    planet_rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)

    # 土星环径向贴图（U 轴代表内缘->外缘 0..1）
    rw, rh = 1024, 32
    t = np.linspace(0.0, 1.0, rw, dtype=np.float32)[None, :]
    fine = 0.82 + 0.18 * np.sin(t * 280.0) * np.cos(t * 97.0)
    # 模拟 C 环、B 环、卡西尼缝 (0.61~0.66)、A 环、恩克缝 (0.87~0.885)、F 环
    alpha = np.zeros_like(t)
    alpha = np.where((t >= 0.08) & (t < 0.26), 0.28 * fine, alpha)  # C 环（半透暗环）
    alpha = np.where((t >= 0.26) & (t < 0.60), 0.92 * fine, alpha)  # B 环（最明亮致密）
    alpha = np.where((t >= 0.60) & (t < 0.655), 0.04, alpha)        # 卡西尼环缝
    alpha = np.where((t >= 0.655) & (t < 0.93), 0.72 * fine, alpha) # A 环
    alpha = np.where((t >= 0.865) & (t < 0.88), 0.06, alpha)        # 恩克环缝
    alpha = np.where((t >= 0.955) & (t < 0.975), 0.45, alpha)       # F 环
    alpha = np.broadcast_to(alpha, (rh, rw)).copy()

    tint = np.broadcast_to(0.76 + 0.20 * np.sin(t * 36.0), (rh, rw))
    ring_rgba = np.stack([tint * 0.96, tint * 0.88, tint * 0.74, alpha], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Saturn", planet_rgba),
        create_image_from_rgba("Tex_SaturnRing", ring_rgba, has_alpha=True),
    )


def make_uranus_tex():
    w, h = 512, 256
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=907, octaves=4, base_freq=3.0)
    bands = 0.5 + 0.5 * np.sin(v * 8.0 + turb * 1.5)
    r = np.clip(0.45 + bands * 0.14, 0.35, 0.72)
    g = np.clip(0.80 + bands * 0.10, 0.65, 0.94)
    b = np.clip(0.86 + bands * 0.08, 0.72, 0.96)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Uranus", rgba)


def make_neptune_tex():
    w, h = 512, 256
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=997, octaves=5, base_freq=4.2)
    bands = 0.5 + 0.5 * np.sin(v * 14.0 + turb * 2.8)
    # 大黑斑与白色高空卷云条纹
    du = ((u - 3.6 + np.pi) % (2.0 * np.pi)) - np.pi
    dv = v + 0.20
    dark_spot = np.exp(-((du / 0.24) ** 2 + (dv / 0.11) ** 2))
    cirrus = np.clip((turb - 0.72) * 4.5, 0.0, 0.65)

    r = np.clip(0.14 + bands * 0.12 - dark_spot * 0.08 + cirrus * 0.65, 0.06, 0.92)
    g = np.clip(0.28 + bands * 0.18 - dark_spot * 0.12 + cirrus * 0.58, 0.12, 0.95)
    b = np.clip(0.76 + bands * 0.18 - dark_spot * 0.20 + cirrus * 0.22, 0.45, 0.98)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Neptune", rgba)


def attach_swatch(name: str, image: bpy.types.Image, idx: int, alpha_blend: bool = False):
    """将贴图绑定到一个轻量化 UV 球体节点，使 glTF 导出时所有 KTX2 纹理均有明确节点索引。"""
    bpy.ops.mesh.primitive_plane_add(size=0.2, location=(idx * 0.3, 0, 0))
    obj = bpy.context.active_object
    obj.name = f"Swatch_{name}"

    mat = bpy.data.materials.new(name=f"Mat_{name}")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha_blend:
        links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    obj.data.materials.append(mat)


def main():
    clear_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "solar-kit.glb")

    earth_day, earth_night, earth_clouds = make_earth_textures()
    saturn, saturn_ring = make_saturn_textures()
    textures = [
        ("Sun", make_sun_tex(), False),
        ("Mercury", make_mercury_tex(), False),
        ("Venus", make_venus_tex(), False),
        ("EarthDay", earth_day, False),
        ("EarthNight", earth_night, False),
        ("EarthClouds", earth_clouds, True),
        ("Moon", make_moon_tex(), False),
        ("Mars", make_mars_tex(), False),
        ("Jupiter", make_jupiter_tex(), False),
        ("Saturn", saturn, False),
        ("SaturnRing", saturn_ring, True),
        ("Uranus", make_uranus_tex(), False),
        ("Neptune", make_neptune_tex(), False),
    ]

    for idx, (name, img, has_alpha) in enumerate(textures):
        attach_swatch(name, img, idx, alpha_blend=has_alpha)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出太阳系高精纹理资产包: {out_path}")


if __name__ == "__main__":
    main()
