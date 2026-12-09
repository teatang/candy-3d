"""
太阳系高精度行星地形、法线贴图、粗糙度贴图与小行星原型生成脚本（Blender 5.3+ 无头模式运行）
全面强化星球表面细节：
1. 真实物理级地形与凹凸切线空间法线贴图（Normal Map）：
   - 地球：平坦镜面大洋 + 浅海大陆架 + 肥沃平原 + 锐利褶皱山脉（附带海洋/陆地粗糙度贴图）
   - 月球：平滑玄武岩月海 + 崎岖高地 + 带中央峰与放射亮纹的多尺度深邃陨石坑
   - 火星：水手号大峡谷裂谷、奥林帕斯盾状火山、北部平滑平原与南部陨石坑高地
   - 水星 & 谷神星：密集撞击坑、构造断崖与奥卡托盐矿亮斑
   - 木星/土星/金星/天王星/海王星：云带与大红斑/风暴涡旋微立体法线起伏
   - 木卫二 (Europa) 冰原裂隙网络 & 木卫一 (Io) 火山口熔岩地貌
2. 在 Blender 内程序化雕刻 3 种不规则陨石坑岩石小行星原型（Asteroid_0/1/2）。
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
    """生成山脉脊线、冰面裂隙与峡谷的多尺度脊状分形噪声。"""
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
        acc += (layer / 4.0) ** 1.8 * amp
        norm += amp
        amp *= 0.5
        freq *= 2.15
    return np.clip(acc / norm, 0.0, 1.0)


def craters_layer(w: int, h: int, count: int = 240, seed: int = 7, rays: bool = False):
    """生成带坑底凹陷、阶梯隆起坑缘、中央峰与辐射亮纹的高精环形山高度场。"""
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
        radius = float(0.010 + (rng.random() ** 2.7) * 0.13)

        dot = np.clip(sx * cx + sy * cy + sz * cz, -1.0, 1.0)
        ang = np.arccos(dot)
        dist = ang / radius

        mask = dist < 2.2
        if not np.any(mask):
            continue
        d_m = dist[mask]
        bowl = np.clip(1.0 - d_m * d_m, 0.0, 1.0)
        rim = np.exp(-((d_m - 1.0) ** 2) / 0.055) * 0.68
        # 大中型环形山生成中央回弹峰
        peak = np.exp(-(d_m ** 2) / 0.032) * (0.36 if radius > 0.045 else 0.0)
        field[mask] += rim - bowl * 0.92 + peak

        if rays and idx < 10 and radius > 0.05:
            ray_mask = (dist >= 1.0) & (dist < 4.8)
            if np.any(ray_mask):
                az = np.arctan2(sz[ray_mask] - cz, sx[ray_mask] - cx)
                ray_pat = np.clip(np.sin(az * 13.0 + idx) * 0.5 + 0.5, 0.0, 1.0) ** 3
                ejecta[ray_mask] += ray_pat * np.exp(-(dist[ray_mask] - 1.0) * 0.85) * 0.38

    height = np.clip(field * 0.42 + 0.5, 0.0, 1.0)
    return height, np.clip(ejecta, 0.0, 0.65)


def height_to_normal_rgba(height: np.ndarray, strength: float = 12.0) -> np.ndarray:
    """将 float32 高度场通过中心差分转换为精确切线空间 RGB 法线贴图（经向周期无缝）。"""
    h, w = height.shape
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = np.zeros_like(height)
    dy[1:-1, :] = (height[2:, :] - height[:-2, :]) * 0.5

    # 随纬度缩放经向导数以缓解极区拉伸失真
    v = np.linspace(0.08, np.pi - 0.08, h, dtype=np.float32)[:, None]
    sin_v = np.clip(np.sin(v), 0.22, 1.0)
    nx = -(dx / sin_v) * strength
    ny = dy * strength
    nz = np.ones_like(height, dtype=np.float32)

    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    r = nx * inv_len * 0.5 + 0.5
    g = ny * inv_len * 0.5 + 0.5
    b = nz * inv_len * 0.5 + 0.5
    return np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)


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
    scarps = ridge_fbm_sphere(w, h, seed=107, octaves=4, base_freq=6.0)
    fine = fbm_sphere(w, h, seed=109, octaves=4, base_freq=18.0)
    cr, rays = craters_layer(w, h, count=260, seed=102, rays=True)

    height = np.clip(base * 0.28 + scarps * 0.16 + cr * 0.56 + fine * 0.08, 0.0, 1.0)
    val = np.clip(0.22 + base * 0.28 + fine * 0.10 + (cr - 0.5) * 0.46 + rays * 0.38, 0.09, 0.92)
    rgba = np.stack([val * 1.03, val * 0.99, val * 0.94, np.ones_like(val)], axis=-1).astype(np.float32)
    normal_rgba = height_to_normal_rgba(height, strength=14.0)
    return (
        create_image_from_rgba("Tex_Mercury", rgba),
        create_image_from_rgba("Tex_MercuryNormal", normal_rgba),
    )


def make_venus_textures():
    w, h = 1024, 512
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    turb = fbm_sphere(w, h, seed=201, octaves=6, base_freq=4.0)
    fine = fbm_sphere(w, h, seed=211, octaves=4, base_freq=11.0)
    chevron = v * 16.0 + np.cos(u + turb * 2.5) * (1.2 - np.abs(v)) * 1.6 + turb * 5.2
    bands = 0.5 + 0.5 * np.sin(chevron)
    r = np.clip(0.75 + bands * 0.18 + fine * 0.07, 0.52, 0.98)
    g = np.clip(0.55 + bands * 0.22 + fine * 0.06, 0.34, 0.89)
    b = np.clip(0.26 + bands * 0.16 + fine * 0.04, 0.14, 0.62)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    cloud_h = np.clip(bands * 0.55 + turb * 0.45, 0.0, 1.0)
    return (
        create_image_from_rgba("Tex_Venus", rgba),
        create_image_from_rgba("Tex_VenusNormal", height_to_normal_rgba(cloud_h, strength=4.5)),
    )


def make_earth_textures():
    w, h = 2048, 1024
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    lat = np.abs(v)
    elev = fbm_sphere(w, h, seed=307, octaves=7, base_freq=2.4)
    ridges = ridge_fbm_sphere(w, h, seed=311, octaves=6, base_freq=5.4)
    plains_var = fbm_sphere(w, h, seed=313, octaves=5, base_freq=11.5)

    sea_level = 0.505
    is_land = elev > sea_level
    land_h = np.clip((elev - sea_level) / (1.0 - sea_level), 0.0, 1.0)
    # 平原区（低海拔）保持平缓，造山带隆起尖锐脊线山脉
    tectonic_belt = np.clip((ridges - 0.46) * 2.1, 0.0, 1.0)
    mountain = np.clip(land_h * 0.52 + tectonic_belt * (0.28 + land_h * 0.55), 0.0, 1.0)
    ocean_d = np.clip((sea_level - elev) / sea_level, 0.0, 1.0)

    # 海洋颜色：大陆架翡翠青 -> 深海幽蓝
    shelf = np.exp(-((ocean_d) ** 2) / 0.014)
    r_sea = 0.018 + shelf * 0.065
    g_sea = 0.10 + (1.0 - ocean_d) * 0.23 + shelf * 0.17
    b_sea = 0.30 + (1.0 - ocean_d) * 0.35 + shelf * 0.15

    # 陆地：草原平原 + 沙漠戈壁 + 岩石山地 + 高山雪脊
    arid = np.exp(-((lat - 0.27) ** 2) / 0.032) * plains_var
    forest = np.clip(1.0 - arid * 1.4, 0.0, 1.0)
    r_land = 0.10 * forest + 0.58 * arid + mountain * 0.38
    g_land = 0.33 * forest + 0.44 * arid + mountain * 0.27
    b_land = 0.10 * forest + 0.22 * arid + mountain * 0.24

    snow_peak = np.clip((mountain - 0.64) * 5.8, 0.0, 1.0)
    r_land = r_land * (1.0 - snow_peak) + 0.91 * snow_peak
    g_land = g_land * (1.0 - snow_peak) + 0.94 * snow_peak
    b_land = b_land * (1.0 - snow_peak) + 0.97 * snow_peak

    r = np.where(is_land, r_land, r_sea)
    g = np.where(is_land, g_land, g_sea)
    b = np.where(is_land, b_land, b_sea)

    ice_mask = np.clip((lat - (0.83 - plains_var * 0.07)) * 14.0, 0.0, 1.0)
    r = r * (1.0 - ice_mask) + 0.92 * ice_mask
    g = g * (1.0 - ice_mask) + 0.95 * ice_mask
    b = b * (1.0 - ice_mask) + 0.99 * ice_mask
    day_rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)

    # 地形真实高度场：大洋完全水平（0.0），平原柔和起伏（0.05..0.18），山脉剧烈隆起（0.25..1.0）
    terrain_h = np.where(
        is_land,
        np.clip(0.05 + land_h * 0.20 + mountain * 0.75 + plains_var * 0.04, 0.05, 1.0),
        0.0,
    )
    earth_normal = height_to_normal_rgba(terrain_h, strength=18.0)

    # 粗糙度贴图（R 通道）：大洋低粗糙度高反光 (0.16)，平原 (0.76)，高山岩石 (0.94)
    rough = np.where(is_land, np.clip(0.74 + mountain * 0.22, 0.72, 0.96), 0.16)
    rough_rgba = np.stack([rough, rough, rough, np.ones_like(rough)], axis=-1).astype(np.float32)

    # 自然有机夜间城市灯火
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
        create_image_from_rgba("Tex_EarthNormal", earth_normal),
        create_image_from_rgba("Tex_EarthRough", rough_rgba),
    )


def make_moon_textures():
    w, h = 2048, 1024
    maria_field = fbm_sphere(w, h, seed=503, octaves=6, base_freq=2.6)
    fine = fbm_sphere(w, h, seed=505, octaves=5, base_freq=22.0)
    cr, rays = craters_layer(w, h, count=380, seed=509, rays=True)

    # 区分平滑低洼玄武岩月海 (maria_field < 0.44) 与粗糙高地
    is_maria = maria_field < 0.44
    maria_blend = np.clip((maria_field - 0.38) / 0.14, 0.0, 1.0)
    albedo = 0.17 + maria_blend * 0.42 + fine * 0.08 + (cr - 0.5) * 0.42 + rays * 0.46
    val = np.clip(albedo, 0.10, 0.95)
    rgba = np.stack([val * 0.99, val * 0.98, val * 0.95, np.ones_like(val)], axis=-1).astype(np.float32)

    # 月海地形更平坦，高地保留剧烈环形山起伏
    crater_amp = 0.32 + 0.68 * maria_blend
    height = np.clip(maria_blend * 0.22 + fine * 0.10 * crater_amp + cr * 0.68 * crater_amp, 0.0, 1.0)
    normal_rgba = height_to_normal_rgba(height, strength=18.0)

    rough = np.where(is_maria, 0.72, 0.96)
    rough_rgba = np.stack([rough, rough, rough, np.ones_like(rough)], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Moon", rgba),
        create_image_from_rgba("Tex_MoonNormal", normal_rgba),
        create_image_from_rgba("Tex_MoonRough", rough_rgba),
    )


def make_mars_textures():
    w, h = 2048, 1024
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    lat = np.abs(v)
    terrain = fbm_sphere(w, h, seed=601, octaves=6, base_freq=3.4)
    canyons = ridge_fbm_sphere(w, h, seed=605, octaves=5, base_freq=6.5)
    cr, _ = craters_layer(w, h, count=190, seed=607, rays=False)

    # 水手号大峡谷裂谷 + 奥林帕斯巨型盾状火山隆起
    valles = np.exp(-((v + 0.08) ** 2) / 0.0020) * np.exp(-((u - 2.2) ** 2) / 0.24)
    olympus = np.exp(-(((v - 0.19) ** 2) / 0.006 + ((u - 4.0) ** 2) / 0.012)) * 0.55

    height = np.clip(terrain * 0.36 + canyons * 0.24 + cr * 0.36 - valles * 0.65 + olympus, 0.0, 1.0)
    base = np.clip(terrain * 0.64 + cr * 0.24 + canyons * 0.12 - valles * 0.32 + olympus * 0.25, 0.0, 1.0)
    r = np.clip(0.42 + base * 0.50, 0.22, 0.92)
    g = np.clip(0.16 + base * 0.30, 0.08, 0.54)
    b = np.clip(0.09 + base * 0.16, 0.05, 0.34)

    ice = np.clip((lat - (0.87 - terrain * 0.04)) * 16.0, 0.0, 1.0)
    r = r * (1.0 - ice) + 0.94 * ice
    g = g * (1.0 - ice) + 0.92 * ice
    b = b * (1.0 - ice) + 0.90 * ice

    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Mars", rgba),
        create_image_from_rgba("Tex_MarsNormal", height_to_normal_rgba(height, strength=16.0)),
    )


def make_jupiter_textures():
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

    du = ((u - 2.4 + np.pi) % (2.0 * np.pi)) - np.pi
    dv = v + 0.24
    dist2 = (du / 0.24) ** 2 + (dv / 0.095) ** 2
    spot = np.exp(-dist2)
    swirl_ring = np.exp(-((np.sqrt(dist2) - 0.9) ** 2) / 0.18) * (0.5 + 0.5 * np.sin(np.arctan2(dv, du) * 5.0 + dist2 * 4.0))

    r = r * (1.0 - spot * 0.88) + (0.86 + swirl_ring * 0.10) * (spot * 0.88)
    g = g * (1.0 - spot * 0.88) + (0.28 + swirl_ring * 0.14) * (spot * 0.88)
    b = b * (1.0 - spot * 0.88) + (0.17 + swirl_ring * 0.12) * (spot * 0.88)

    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    cloud_h = np.clip(bands * 0.65 + eddy * 0.25 + spot * 0.45, 0.0, 1.0)
    return (
        create_image_from_rgba("Tex_Jupiter", rgba),
        create_image_from_rgba("Tex_JupiterNormal", height_to_normal_rgba(cloud_h, strength=6.0)),
    )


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

    rw, rh = 2048, 32
    t = np.linspace(0.0, 1.0, rw, dtype=np.float32)[None, :]
    fine = 0.78 + 0.14 * np.sin(t * 420.0) + 0.08 * np.cos(t * 165.0)
    alpha = np.zeros_like(t)
    alpha = np.where((t >= 0.06) & (t < 0.25), 0.30 * fine, alpha)
    alpha = np.where((t >= 0.25) & (t < 0.60), 0.94 * fine, alpha)
    alpha = np.where((t >= 0.60) & (t < 0.652), 0.03, alpha)
    alpha = np.where((t >= 0.652) & (t < 0.93), 0.74 * fine, alpha)
    alpha = np.where((t >= 0.860) & (t < 0.876), 0.04, alpha)
    alpha = np.where((t >= 0.916) & (t < 0.922), 0.12, alpha)
    alpha = np.where((t >= 0.955) & (t < 0.972), 0.48, alpha)
    alpha = np.broadcast_to(alpha, (rh, rw)).copy()

    tint = np.broadcast_to(0.75 + 0.20 * np.sin(t * 42.0) + 0.05 * np.cos(t * 190.0), (rh, rw))
    ring_rgba = np.stack([tint * 0.97, tint * 0.89, tint * 0.74, alpha], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Saturn", planet_rgba),
        create_image_from_rgba("Tex_SaturnNormal", height_to_normal_rgba(bands * 0.8 + turb * 0.2, strength=3.8)),
        create_image_from_rgba("Tex_SaturnRing", ring_rgba, has_alpha=True),
    )


def make_uranus_textures():
    w, h = 1024, 512
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=907, octaves=4, base_freq=3.4)
    bands = 0.5 + 0.5 * np.sin(v * 10.0 + turb * 1.4)
    polar_hood = np.clip((np.abs(v) - 0.65) * 1.8, 0.0, 0.28)
    r = np.clip(0.42 + bands * 0.14 + polar_hood * 0.22, 0.34, 0.82)
    g = np.clip(0.78 + bands * 0.10 + polar_hood * 0.12, 0.64, 0.95)
    b = np.clip(0.85 + bands * 0.09 + polar_hood * 0.08, 0.72, 0.98)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    return (
        create_image_from_rgba("Tex_Uranus", rgba),
        create_image_from_rgba("Tex_UranusNormal", height_to_normal_rgba(bands * 0.7 + turb * 0.3, strength=3.0)),
    )


def make_neptune_textures():
    w, h = 1024, 512
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    turb = fbm_sphere(w, h, seed=997, octaves=6, base_freq=5.0)
    bands = 0.5 + 0.5 * np.sin(v * 16.0 + turb * 3.0)

    du = ((u - 3.6 + np.pi) % (2.0 * np.pi)) - np.pi
    dv = v + 0.20
    dark_spot = np.exp(-((du / 0.22) ** 2 + (dv / 0.10) ** 2))
    cirrus = np.clip((turb - 0.69) * 4.8, 0.0, 0.78) * np.exp(-((v - 0.12) ** 2) / 0.32)

    r = np.clip(0.12 + bands * 0.12 - dark_spot * 0.08 + cirrus * 0.72, 0.05, 0.95)
    g = np.clip(0.26 + bands * 0.19 - dark_spot * 0.12 + cirrus * 0.65, 0.10, 0.96)
    b = np.clip(0.74 + bands * 0.20 - dark_spot * 0.22 + cirrus * 0.22, 0.42, 0.99)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    cloud_h = np.clip(bands * 0.55 + cirrus * 0.45 - dark_spot * 0.3, 0.0, 1.0)
    return (
        create_image_from_rgba("Tex_Neptune", rgba),
        create_image_from_rgba("Tex_NeptuneNormal", height_to_normal_rgba(cloud_h, strength=5.0)),
    )


def make_ceres_textures():
    w, h = 1024, 512
    u = np.linspace(0.0, 2.0 * np.pi, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    base = fbm_sphere(w, h, seed=1103, octaves=5, base_freq=4.5)
    cr, _ = craters_layer(w, h, count=240, seed=1109, rays=False)
    occator = np.exp(-((((u - 1.8) / 0.09) ** 2) + ((v - 0.22) / 0.09) ** 2))
    val = np.clip(0.22 + base * 0.22 + (cr - 0.5) * 0.38 + occator * 0.65, 0.10, 0.95)
    rgba = np.stack([val * 0.98, val * 0.96, val * 0.93, np.ones_like(val)], axis=-1).astype(np.float32)
    height = np.clip(base * 0.28 + cr * 0.72, 0.0, 1.0)
    return (
        create_image_from_rgba("Tex_Ceres", rgba),
        create_image_from_rgba("Tex_CeresNormal", height_to_normal_rgba(height, strength=15.0)),
    )


def make_europa_textures():
    """木卫二（欧罗巴）交叉冰川裂隙线纹与平滑冰原纹理及法线。"""
    w, h = 1024, 512
    ice = fbm_sphere(w, h, seed=1201, octaves=5, base_freq=3.8)
    lineae = ridge_fbm_sphere(w, h, seed=1205, octaves=5, base_freq=9.5)
    cracks = np.clip((lineae - 0.62) * 3.0, 0.0, 1.0)

    r = np.clip(0.84 - cracks * 0.28 + ice * 0.08, 0.42, 0.96)
    g = np.clip(0.87 - cracks * 0.38 + ice * 0.06, 0.34, 0.97)
    b = np.clip(0.92 - cracks * 0.46 + ice * 0.05, 0.28, 0.99)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    height = np.clip(0.7 - cracks * 0.55 + ice * 0.15, 0.0, 1.0)
    return (
        create_image_from_rgba("Tex_Europa", rgba),
        create_image_from_rgba("Tex_EuropaNormal", height_to_normal_rgba(height, strength=11.0)),
    )


def make_io_textures():
    """木卫一（艾奥）火山口与硫磺熔岩平原纹理及法线。"""
    w, h = 1024, 512
    sulfur = fbm_sphere(w, h, seed=1301, octaves=5, base_freq=4.2)
    cr, _ = craters_layer(w, h, count=110, seed=1307, rays=False)
    caldera = np.clip((0.35 - cr) * 4.5, 0.0, 1.0)

    r = np.clip(0.88 + sulfur * 0.10 - caldera * 0.55, 0.15, 0.99)
    g = np.clip(0.68 + sulfur * 0.22 - caldera * 0.52, 0.08, 0.94)
    b = np.clip(0.18 + sulfur * 0.14 - caldera * 0.14, 0.04, 0.48)
    rgba = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    height = np.clip(sulfur * 0.35 + cr * 0.65, 0.0, 1.0)
    return (
        create_image_from_rgba("Tex_Io", rgba),
        create_image_from_rgba("Tex_IoNormal", height_to_normal_rgba(height, strength=13.0)),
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

    merc_col, merc_norm = make_mercury_textures()
    venus_col, venus_norm = make_venus_textures()
    earth_day, earth_night, earth_clouds, earth_norm, earth_rough = make_earth_textures()
    moon_col, moon_norm, moon_rough = make_moon_textures()
    mars_col, mars_norm = make_mars_textures()
    jup_col, jup_norm = make_jupiter_textures()
    sat_col, sat_norm, sat_ring = make_saturn_textures()
    ura_col, ura_norm = make_uranus_textures()
    nep_col, nep_norm = make_neptune_textures()
    ceres_col, ceres_norm = make_ceres_textures()
    eur_col, eur_norm = make_europa_textures()
    io_col, io_norm = make_io_textures()

    textures = [
        ("Sun", make_sun_tex(), False),
        ("Mercury", merc_col, False),
        ("MercuryNormal", merc_norm, False),
        ("Venus", venus_col, False),
        ("VenusNormal", venus_norm, False),
        ("EarthDay", earth_day, False),
        ("EarthNight", earth_night, False),
        ("EarthClouds", earth_clouds, True),
        ("EarthNormal", earth_norm, False),
        ("EarthRough", earth_rough, False),
        ("Moon", moon_col, False),
        ("MoonNormal", moon_norm, False),
        ("MoonRough", moon_rough, False),
        ("Mars", mars_col, False),
        ("MarsNormal", mars_norm, False),
        ("Jupiter", jup_col, False),
        ("JupiterNormal", jup_norm, False),
        ("Saturn", sat_col, False),
        ("SaturnNormal", sat_norm, False),
        ("SaturnRing", sat_ring, True),
        ("Uranus", ura_col, False),
        ("UranusNormal", ura_norm, False),
        ("Neptune", nep_col, False),
        ("NeptuneNormal", nep_norm, False),
        ("Ceres", ceres_col, False),
        ("CeresNormal", ceres_norm, False),
        ("Europa", eur_col, False),
        ("EuropaNormal", eur_norm, False),
        ("Io", io_col, False),
        ("IoNormal", io_norm, False),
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
    print(f"[Blender] 已导出带全套高精度地形法线与粗糙度贴图的太阳系资产包: {out_path}")


if __name__ == "__main__":
    main()
