"""
太阳系高分辨率程序化行星贴图、凹凸高度图与小行星原型生成脚本（Blender 5.3+ 无头模式运行）
升级特性：
1. 全面提升纹理分辨率（最高 2048x1024）并增加专用凹凸高度图（月球、水星、火星、地球、谷神星）
2. 彻底重构地球夜间城市灯火为自然沿海聚落与路网脉络（消除规律网格伪影）
3. 强化木星大红斑涡流、土星 2048px 环系精细环缝、海王星暗斑与卷云
4. 在 Blender 内程序化雕刻 3 种不规则陨石坑岩石小行星网格（Asteroid_0/1/2）供小行星带实例化使用
导出至 blender/raw/solar-kit.glb，并由 gltf-transform 压缩为 Draco + KTX2。
"""

import math
import os
import bpy
import bmesh
import numpy as np


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def fbm_sphere(w: int, h: int, seed: int = 42, octaves: int = 6, base_freq: float = 3.0) -> np.ndarray:
    """在球面经纬度上生成无缝 3D 分形噪声场。"""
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
        layer = np.zeros((h, w), dtype=np.float32)
        for _k in range(5):
            vec = rng.normal(size=3).astype(np.float32)
            vec /= np.linalg.norm(vec) + 1e-6
            phase = float(rng.uniform(0, 2.0 * np.pi))
            proj = (sx * vec[0] + sy * vec[1] + sz * vec[2]) * freq + phase
            layer += np.sin(proj)
        acc += (layer / 5.0) * amp
        norm += amp
        amp *= 0.52
        freq *= 2.12
    return np.clip((acc / norm) * 0.5 + 0.5, 0.0, 1.0)


def ridge_fbm_sphere(w: int, h: int, seed: int = 77, octaves: int = 5, base_freq: float = 4.0) -> np.ndarray:
    """生成山脊/城市路网与峡谷质感的多尺度脊状分形噪声（1 - |sin|）。"""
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
        layer = np.zeros((h, w), dtype=np.float32)
        for _k in range(4):
            vec = rng.normal(size=3).astype(np.float32)
            vec /= np.linalg.norm(vec) + 1e-6
            phase = float(rng.uniform(0, 2.0 * np.pi))
            proj = (sx * vec[0] + sy * vec[1] + sz * vec[2]) * freq + phase
            layer += 1.0 - np.abs(np.sin(proj))
        acc += (layer / 4.0) ** 1.6 * amp
        norm += amp
        amp *= 0.5
        freq *= 2.15
    return np.clip(acc / norm, 0.0, 1.0)


def craters_layer(w: int, h: int, count: int = 180, seed: int = 7, rays: bool = False):
    """生成多尺度环形山高度场与（可选）辐射状撞击溅射亮纹。"""
    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, np.pi, h, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)
    sx = np.sin(vv) * np.cos(uu)
    sy = np.cos(vv)
    sz = np.sin(vv) * np.sin(uu)

    field = np.zeros((h, w), dtype=np.float32)
    ejecta = np.zeros((h, w), dtype=np.float32)
    for idx in range(count):
        theta = float(rng.uniform(0, 2.0 * np.pi))
        phi = float(np.arccos(rng.uniform(-0.97, 0.97)))
        cx = np.sin(phi) * np.cos(theta)
        cy = np.cos(phi)
        cz = np.sin(phi) * np.sin(theta)
        # 幂律分布：少数大坑 + 大量中小陨石坑
        radius = float(0.012 + (rng.random() ** 2.6) * 0.13)

        dot = np.clip(sx * cx + sy * cy + sz * cz, -1.0, 1.0)
        ang = np.arccos(dot)
        dist = ang / radius

        mask = dist < 2.2
        if not np.any(mask):
            continue
        d_m = dist[mask]
        bowl = np.clip(1.0 - d_m * d_m, 0.0, 1.0)
        rim = np.exp(-((d_m - 1.0) ** 2) / 0.07) * 0.62
        field[mask] += rim - bowl * 0.85

        # 少数年轻大型环形山生成辐射亮纹（类似第谷/哥白尼环形山）
        if rays and idx < 8 and radius > 0.055:
            ray_mask = (dist >= 1.0) & (dist < 4.5)
            if np.any(ray_mask):
                az = np.arctan2(sz[ray_mask] - cz, sx[ray_mask] - cx)
                ray_pat = np.clip(np.sin(az * 13.0 + idx) * 0.5 + 0.5, 0.0, 1.0) ** 3
                ejecta[ray_mask] += ray_pat * np.exp(-(dist[ray_mask] - 1.0) * 0.85) * 0.35

    height = np.clip(field * 0.42 + 0.5, 0.0, 1.0)
    return height, np.clip(ejecta, 0.0, 0.6)


def create_image_from_rgba(name: str, rgba: np.ndarray, has_alpha: bool = False) -> bpy.types.Image:
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=has_alpha)
    img.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).ravel())
    img.pack()
    return img


def make_sun_tex():
    w, h = 1024, 512
    gran = fbm_sphere(w, h, seed=11, octaves=6, base_freq=10.0)
    fine = fbm_sphere(w, h, seed=17, octaves=5, base_freq=24.0)
    spots = fbm_sphere(w, h, seed=29, octaves=4, base_freq=5.0)
    mask_spot = np.clip((spots - 0.72) * 5.8, 0.0, 1.0)
    plasma = gran * 0.65 + fine * 0.35
    r = np.clip(0.94 + plasma * 0.16 - mask_spot * 0.52, 0.22, 1.0)
    g = np.clip(0.36 + (plasma ** 1.1) * 0.55 - mask_spot * 0.42, 0.06, 0.98)
    b = np.clip(0.06 + (plasma ** 2.4) * 0.35 - mask_spot * 0.10, 0.01, 0.62)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Sun", rgba)


def make_mercury_textures():
    w, h = 1024, 512
    base = fbm_sphere(w, h, seed=101, octaves=6, base_freq=4.5)
    fine = fbm_sphere(w, h, seed=109, octaves=4, base_freq=16.0)
    cr, rays = craters_layer(w, h, count=220, seed=102, rays=True)
    height = np.clip(base * 0.35 + cr * 0.65, 0.0, 1.0)
    val = np.clip(0.24 + base * 0.28 + fine * 0.10 + (cr - 0.5) * 0.44 + rays * 0.35, 0.10, 0.90)
    rgba = np.stack([val * 1.03, val * 0.99, val * 0.94, np.ones_like(val)], axis=-1).astype(np.float32)
    bump = np.stack([height, height, height, np.ones_like(height)], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Mercury", rgba),
        create_image_from_rgba("Tex_MercuryBump", bump),
    )


def make_venus_tex():
    w, h = 1024, 512
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    turb = fbm_sphere(w, h, seed=201, octaves=6, base_freq=4.0)
    fine = fbm_sphere(w, h, seed=211, octaves=4, base_freq=11.0)
    # 经典 V 型超级旋转云带
    chevron = v * 16.0 + np.cos(u * 1.0 + turb * 2.5) * (1.2 - np.abs(v)) * 1.6 + turb * 5.2
    bands = 0.5 + 0.5 * np.sin(chevron)
    r = np.clip(0.75 + bands * 0.18 + fine * 0.07, 0.52, 0.98)
    g = np.clip(0.55 + bands * 0.22 + fine * 0.06, 0.34, 0.89)
    b = np.clip(0.26 + bands * 0.16 + fine * 0.04, 0.14, 0.62)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Venus", rgba)


def make_earth_textures():
    w, h = 2048, 1024
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    lat = np.abs(v)
    elev = fbm_sphere(w, h, seed=307, octaves=7, base_freq=2.4)
    ridges = ridge_fbm_sphere(w, h, seed=311, octaves=5, base_freq=5.0)
    detail = fbm_sphere(w, h, seed=313, octaves=5, base_freq=10.5)

    sea_level = 0.505
    is_land = elev > sea_level
    land_h = np.clip((elev - sea_level) / (1.0 - sea_level), 0.0, 1.0)
    mountain = np.clip(land_h * 0.72 + ridges * 0.45 - 0.18, 0.0, 1.0)
    ocean_d = np.clip((sea_level - elev) / sea_level, 0.0, 1.0)

    # 海洋颜色：大陆架碧青 -> 深海幽蓝
    shelf = np.exp(-((ocean_d) ** 2) / 0.015)
    r_sea = 0.02 + shelf * 0.06
    g_sea = 0.11 + (1.0 - ocean_d) * 0.24 + shelf * 0.16
    b_sea = 0.32 + (1.0 - ocean_d) * 0.34 + shelf * 0.14

    # 陆地植被/草原/沙漠/雪峰
    arid = np.exp(-((lat - 0.27) ** 2) / 0.032) * detail
    forest = np.clip(1.0 - arid * 1.4, 0.0, 1.0)
    r_land = 0.10 * forest + 0.58 * arid + mountain * 0.36
    g_land = 0.32 * forest + 0.44 * arid + mountain * 0.26
    b_land = 0.10 * forest + 0.22 * arid + mountain * 0.24

    # 高山积雪
    snow_peak = np.clip((mountain - 0.68) * 6.0, 0.0, 1.0)
    r_land = r_land * (1.0 - snow_peak) + 0.90 * snow_peak
    g_land = g_land * (1.0 - snow_peak) + 0.93 * snow_peak
    b_land = b_land * (1.0 - snow_peak) + 0.96 * snow_peak

    r = np.where(is_land, r_land, r_sea)
    g = np.where(is_land, g_land, g_sea)
    b = np.where(is_land, b_land, b_sea)

    # 南北极冰盖
    ice_mask = np.clip((lat - (0.83 - detail * 0.07)) * 14.0, 0.0, 1.0)
    r = r * (1.0 - ice_mask) + 0.92 * ice_mask
    g = g * (1.0 - ice_mask) + 0.95 * ice_mask
    b = b * (1.0 - ice_mask) + 0.99 * ice_mask
    day_rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)

    # 地球地形高度凹凸图（海洋平坦 0.05，陆地山脊起伏）
    bump_val = np.where(is_land, 0.2 + mountain * 0.8, 0.05)
    earth_bump = np.stack([bump_val, bump_val, bump_val, np.ones_like(bump_val)], axis=-1).astype(np.float32)

    # 重构自然有机夜间城市灯火（沿海枢纽 + 山谷脊状交通路网，无规律像素网格）
    habitable = is_land & (lat < 0.68) & (mountain < 0.62)
    coast_band = np.exp(-((elev - sea_level) ** 2) / 0.0045)
    metro_hubs = fbm_sphere(w, h, seed=401, octaves=5, base_freq=18.0)
    road_net = ridge_fbm_sphere(w, h, seed=403, octaves=4, base_freq=28.0)
    sparkle = fbm_sphere(w, h, seed=405, octaves=3, base_freq=64.0)

    hub_glow = np.clip((metro_hubs * 0.68 + coast_band * 0.45 - 0.64) * 3.8, 0.0, 1.0)
    corridors = np.clip((road_net - 0.72) * 3.2, 0.0, 0.85) * np.clip((metro_hubs - 0.42) * 2.5, 0.0, 1.0)
    raw_lights = np.where(habitable, np.clip((hub_glow + corridors) * (0.45 + sparkle * 0.95), 0.0, 1.0), 0.0)
    night_rgba = np.stack(
        [raw_lights * 1.0, raw_lights * 0.76, raw_lights * 0.40, np.ones_like(raw_lights)],
        axis=-1,
    ).astype(np.float32)

    # 高清晰多旋涡云层
    clouds_base = fbm_sphere(w, h, seed=409, octaves=7, base_freq=4.0)
    clouds_swirl = ridge_fbm_sphere(w, h, seed=419, octaves=5, base_freq=7.8)
    cloud_alpha = np.clip((clouds_base * 0.70 + clouds_swirl * 0.30 - 0.51) * 3.6, 0.0, 0.96)
    cloud_rgba = np.stack(
        [np.ones_like(cloud_alpha), np.ones_like(cloud_alpha), np.ones_like(cloud_alpha), cloud_alpha],
        axis=-1,
    ).astype(np.float32)

    return (
        create_image_from_rgba("Tex_EarthDay", day_rgba),
        create_image_from_rgba("Tex_EarthNight", night_rgba),
        create_image_from_rgba("Tex_EarthClouds", cloud_rgba, has_alpha=True),
        create_image_from_rgba("Tex_EarthBump", earth_bump),
    )


def make_moon_textures():
    w, h = 2048, 1024
    maria = fbm_sphere(w, h, seed=503, octaves=6, base_freq=2.7)
    fine = fbm_sphere(w, h, seed=505, octaves=5, base_freq=18.0)
    cr, rays = craters_layer(w, h, count=320, seed=509, rays=True)

    # 玄武岩月海暗区 + 明亮斜长岩高地 + 撞击坑溅射亮纹
    maria_factor = np.clip((maria - 0.34) * 1.15, 0.0, 0.45)
    albedo = 0.20 + maria_factor + fine * 0.08 + (cr - 0.5) * 0.42 + rays * 0.45
    val = np.clip(albedo, 0.12, 0.94)
    rgba = np.stack([val * 0.99, val * 0.98, val * 0.95, np.ones_like(val)], axis=-1).astype(np.float32)

    height = np.clip(maria * 0.25 + fine * 0.15 + cr * 0.60, 0.0, 1.0)
    bump = np.stack([height, height, height, np.ones_like(height)], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Moon", rgba),
        create_image_from_rgba("Tex_MoonBump", bump),
    )


def make_mars_textures():
    w, h = 2048, 1024
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    lat = np.abs(v)
    terrain = fbm_sphere(w, h, seed=601, octaves=6, base_freq=3.4)
    canyons = ridge_fbm_sphere(w, h, seed=605, octaves=5, base_freq=6.0)
    cr, _ = craters_layer(w, h, count=150, seed=607, rays=False)

    # 模拟水手号大峡谷长条裂谷疤痕
    valles = np.exp(-((v + 0.08) ** 2) / 0.0022) * np.exp(-((u - 2.2) ** 2) / 0.24)

    height = np.clip(terrain * 0.45 + canyons * 0.25 + cr * 0.30 - valles * 0.45, 0.0, 1.0)
    base = np.clip(terrain * 0.68 + cr * 0.22 + canyons * 0.10 - valles * 0.28, 0.0, 1.0)
    r = np.clip(0.42 + base * 0.50, 0.22, 0.92)
    g = np.clip(0.16 + base * 0.30, 0.08, 0.54)
    b = np.clip(0.09 + base * 0.16, 0.05, 0.34)

    ice = np.clip((lat - (0.87 - terrain * 0.04)) * 16.0, 0.0, 1.0)
    r = r * (1.0 - ice) + 0.94 * ice
    g = g * (1.0 - ice) + 0.92 * ice
    b = b * (1.0 - ice) + 0.90 * ice

    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    bump = np.stack([height, height, height, np.ones_like(height)], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Mars", rgba),
        create_image_from_rgba("Tex_MarsBump", bump),
    )


def make_jupiter_tex():
    w, h = 2048, 1024
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=701, octaves=6, base_freq=6.0)
    eddy = ridge_fbm_sphere(w, h, seed=709, octaves=5, base_freq=14.0)

    lat_warped = v + (turb - 0.5) * 0.11 + (eddy - 0.5) * 0.045
    bands = 0.5 + 0.42 * np.sin(lat_warped * 28.0) + 0.22 * np.cos(lat_warped * 58.0) + 0.12 * np.sin(lat_warped * 96.0)
    bands = np.clip(bands / 1.28, 0.0, 1.0)

    r = np.clip(0.54 + bands * 0.36 + eddy * 0.06, 0.35, 0.96)
    g = np.clip(0.36 + bands * 0.42 + eddy * 0.05, 0.22, 0.88)
    b = np.clip(0.24 + bands * 0.38 + eddy * 0.04, 0.14, 0.76)

    # 大红斑及周围白色旋转尾迹
    du = ((u - 2.4 + np.pi) % (2.0 * np.pi)) - np.pi
    dv = v + 0.24
    dist2 = (du / 0.24) ** 2 + (dv / 0.095) ** 2
    spot = np.exp(-dist2)
    swirl_ring = np.exp(-((np.sqrt(dist2) - 0.9) ** 2) / 0.18) * (0.5 + 0.5 * np.sin(np.arctan2(dv, du) * 5.0 + dist2 * 4.0))

    r = r * (1.0 - spot * 0.88) + (0.86 + swirl_ring * 0.10) * (spot * 0.88)
    g = g * (1.0 - spot * 0.88) + (0.28 + swirl_ring * 0.14) * (spot * 0.88)
    b = b * (1.0 - spot * 0.88) + (0.17 + swirl_ring * 0.12) * (spot * 0.88)

    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Jupiter", rgba)


def make_saturn_textures():
    w, h = 1024, 512
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=809, octaves=5, base_freq=4.5)
    bands = 0.5 + 0.45 * np.sin((v + (turb - 0.5) * 0.045) * 26.0) + 0.15 * np.cos(v * 58.0)
    bands = np.clip(bands / 1.12, 0.0, 1.0)
    r = np.clip(0.70 + bands * 0.20, 0.52, 0.95)
    g = np.clip(0.60 + bands * 0.20, 0.44, 0.87)
    b = np.clip(0.40 + bands * 0.16, 0.26, 0.68)
    planet_rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)

    # 2048px 高精细土星环径向贴图（C 环、B 环、卡西尼缝、A 环、恩克缝、基勒缝、F 环）
    rw, rh = 2048, 32
    t = np.linspace(0.0, 1.0, rw, dtype=np.float32)[None, :]
    fine = 0.78 + 0.14 * np.sin(t * 420.0) + 0.08 * np.cos(t * 165.0)
    alpha = np.zeros_like(t)
    alpha = np.where((t >= 0.06) & (t < 0.25), 0.30 * fine, alpha)   # C 环
    alpha = np.where((t >= 0.25) & (t < 0.60), 0.94 * fine, alpha)   # B 环
    alpha = np.where((t >= 0.60) & (t < 0.652), 0.03, alpha)         # 卡西尼环缝
    alpha = np.where((t >= 0.652) & (t < 0.93), 0.74 * fine, alpha)  # A 环
    alpha = np.where((t >= 0.860) & (t < 0.876), 0.04, alpha)        # 恩克环缝
    alpha = np.where((t >= 0.916) & (t < 0.922), 0.12, alpha)        # 基勒缝
    alpha = np.where((t >= 0.955) & (t < 0.972), 0.48, alpha)        # F 环
    alpha = np.broadcast_to(alpha, (rh, rw)).copy()

    tint = np.broadcast_to(0.75 + 0.20 * np.sin(t * 42.0) + 0.05 * np.cos(t * 190.0), (rh, rw))
    ring_rgba = np.stack([tint * 0.97, tint * 0.89, tint * 0.74, alpha], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Saturn", planet_rgba),
        create_image_from_rgba("Tex_SaturnRing", ring_rgba, has_alpha=True),
    )


def make_uranus_tex():
    w, h = 1024, 512
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=907, octaves=4, base_freq=3.4)
    bands = 0.5 + 0.5 * np.sin(v * 10.0 + turb * 1.4)
    polar_hood = np.clip((np.abs(v) - 0.65) * 1.8, 0.0, 0.28)
    r = np.clip(0.42 + bands * 0.14 + polar_hood * 0.22, 0.34, 0.82)
    g = np.clip(0.78 + bands * 0.10 + polar_hood * 0.12, 0.64, 0.95)
    b = np.clip(0.85 + bands * 0.09 + polar_hood * 0.08, 0.72, 0.98)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Uranus", rgba)


def make_neptune_tex():
    w, h = 1024, 512
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=997, octaves=6, base_freq=5.0)
    bands = 0.5 + 0.5 * np.sin(v * 16.0 + turb * 3.0)

    du = ((u - 3.6 + np.pi) % (2.0 * np.pi)) - np.pi
    dv = v + 0.20
    dark_spot = np.exp(-((du / 0.22) ** 2 + (dv / 0.10) ** 2))
    # 高空白色甲烷卷云条纹
    cirrus = np.clip((turb - 0.69) * 4.8, 0.0, 0.78) * np.exp(-((v - 0.12) ** 2) / 0.32)

    r = np.clip(0.12 + bands * 0.12 - dark_spot * 0.08 + cirrus * 0.72, 0.05, 0.95)
    g = np.clip(0.26 + bands * 0.19 - dark_spot * 0.12 + cirrus * 0.65, 0.10, 0.96)
    b = np.clip(0.74 + bands * 0.20 - dark_spot * 0.22 + cirrus * 0.22, 0.42, 0.99)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return create_image_from_rgba("Tex_Neptune", rgba)


def make_ceres_textures():
    """生成矮行星谷神星（小行星带最大天体）暗碳质地表与奥卡托亮斑纹理。"""
    w, h = 1024, 512
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    base = fbm_sphere(w, h, seed=1103, octaves=5, base_freq=4.5)
    cr, _ = craters_layer(w, h, count=210, seed=1109, rays=False)
    # 奥卡托环形山盐矿亮斑（Occator Bright Spots）
    occator = np.exp(-((((u - 1.8) / 0.09) ** 2) + ((v - 0.22) / 0.09) ** 2))
    val = np.clip(0.22 + base * 0.22 + (cr - 0.5) * 0.36 + occator * 0.65, 0.10, 0.95)
    rgba = np.stack([val * 0.98, val * 0.96, val * 0.93, np.ones_like(val)], axis=-1).astype(np.float32)
    height = np.clip(base * 0.3 + cr * 0.7, 0.0, 1.0)
    bump = np.stack([height, height, height, np.ones_like(height)], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Ceres", rgba),
        create_image_from_rgba("Tex_CeresBump", bump),
    )


def build_asteroid_prototypes():
    """在 Blender 内程序化生成 3 种高低起伏、带撞击凹坑的不规则岩石小行星原型。"""
    mat = bpy.data.materials.new(name="Mat_AsteroidRock")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.62, 0.59, 0.55, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Metallic"].default_value = 0.08

    for idx in range(3):
        mesh = bpy.data.meshes.new(f"AsteroidMesh_{idx}")
        obj = bpy.data.objects.new(f"Asteroid_{idx}", mesh)
        bpy.context.collection.objects.link(obj)

        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        rng = np.random.default_rng(4200 + idx * 37)

        # 随机轴向拉伸 + 岩石褶皱 + 2~3 个大撞击凹坑
        axes = rng.uniform(0.68, 1.28, size=3)
        craters = []
        for _ in range(3):
            dir_v = rng.normal(size=3)
            dir_v /= np.linalg.norm(dir_v) + 1e-6
            craters.append((dir_v, float(rng.uniform(0.45, 0.8))))

        for vert in bm.verts:
            p = np.array([vert.co.x, vert.co.y, vert.co.z], dtype=np.float64)
            n = p / (np.linalg.norm(p) + 1e-6)
            disp = (
                1.0
                + 0.16 * math.sin(n[0] * (3.2 + idx) + idx) * math.cos(n[1] * 4.1)
                + 0.10 * math.cos(n[2] * 5.7 - n[0] * 3.1)
            )
            for c_dir, c_rad in craters:
                dot = float(np.clip(np.dot(n, c_dir), -1.0, 1.0))
                ang = math.acos(dot) / c_rad
                if ang < 1.25:
                    disp -= 0.22 * max(0.0, 1.0 - ang * ang)
            vert.co.x = p[0] * axes[0] * disp
            vert.co.y = p[1] * axes[1] * disp
            vert.co.z = p[2] * axes[2] * disp

        bm.to_mesh(mesh)
        bm.free()
        for poly in obj.data.polygons:
            poly.use_smooth = False
        obj.data.materials.append(mat)
        obj.location = (idx * 3.0, -5.0, 0.0)


def attach_swatch(name: str, image: bpy.types.Image, idx: int, alpha_blend: bool = False):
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

    merc_col, merc_bump = make_mercury_textures()
    earth_day, earth_night, earth_clouds, earth_bump = make_earth_textures()
    moon_col, moon_bump = make_moon_textures()
    mars_col, mars_bump = make_mars_textures()
    saturn_col, saturn_ring = make_saturn_textures()
    ceres_col, ceres_bump = make_ceres_textures()

    textures = [
        ("Sun", make_sun_tex(), False),
        ("Mercury", merc_col, False),
        ("MercuryBump", merc_bump, False),
        ("Venus", make_venus_tex(), False),
        ("EarthDay", earth_day, False),
        ("EarthNight", earth_night, False),
        ("EarthClouds", earth_clouds, True),
        ("EarthBump", earth_bump, False),
        ("Moon", moon_col, False),
        ("MoonBump", moon_bump, False),
        ("Mars", mars_col, False),
        ("MarsBump", mars_bump, False),
        ("Jupiter", make_jupiter_tex(), False),
        ("Saturn", saturn_col, False),
        ("SaturnRing", saturn_ring, True),
        ("Uranus", make_uranus_tex(), False),
        ("Neptune", make_neptune_tex(), False),
        ("Ceres", ceres_col, False),
        ("CeresBump", ceres_bump, False),
    ]

    for idx, (name, img, has_alpha) in enumerate(textures):
        attach_swatch(name, img, idx, alpha_blend=has_alpha)

    build_asteroid_prototypes()

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[Blender] 已导出升级版太阳系资产包: {out_path}")


if __name__ == "__main__":
    main()
