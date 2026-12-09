# Candy 3D · 糖果3D模型

一个基于 **TresJS + Vue 3 + TypeScript + Tailwind CSS + shadcn-vue + Pinia** 构建的实时交互 3D 网页展馆，结合 **camera-controls + GSAP** 相机动画与 **Blender -> gltf-transform（Draco + KTX2）** 工业级模型压缩管线，在桌面端与移动端浏览器中呈现可自由探索的三维数字世界。

---

## 核心特色与已上线场景

### 1. 炫酷糖果 3D 首页展厅 (`/`)
- 内置实时交互 **TresJS 糖果宝石晶体 3D 展台**（由 Blender 建模并经 Draco + KTX2 压缩至 `82 KB`）。
- 作品矩阵展示已上线展馆与后续 3D 模型扩展槽位。

### 2. 金门大桥实时探索 (`/golden-gate`)
- **全要素高精度还原**：Art Deco 阶梯型国际橙桥塔（`GG_Tower`）、抛物线悬索主缆、密集垂直吊索、混凝土桥墩防撞围堰、马林海岬与旧金山半岛地形、远景旧金山天际线（含泛美金字塔、Salesforce 大厦及夜间亮窗）。
- **实时动态生态**：六车道双向穿梭车流（轿车/巴士/卡车，夜间与大雾自动亮起车灯）、穿梭海湾的集装箱货轮与帆船（附带自定义 Kelvin V 型尾迹浪花）。
- **无闪烁工程保障**：固定世界空间阴影视锥 + 波峰上方 `polygonOffset` 浪花着色器，切换远/中/近 5 大机位时阴影与浪花零闪烁，远景下依然保持锐利桥体轮廓。
- **环境与相机控制**：昼夜时间连续滑块与预设（晨曦/晴昼/日落/夜色）、海雾浓度（Karl the Fog）、车流密度、5 大机位预设与无级镜头距离滑块。

### 3. 交互太阳系 3D 模型 (`/solar-system`)
- **完整天体系统**：包含太阳、八大行星（水星、金星、地球、火星、木星、土星、天王星、海王星）以及 12 颗代表性卫星（月球、火卫一/二、伽利略四大卫星、土卫六/土卫二、天卫三、海卫一）。
- **高保真天体视觉**：
  - **地球**：自定义昼夜双贴图着色器（向阳面海洋高光、晨昏线暖橙瑞利散射、夜侧城市灯火）、独立旋转气旋云层与蔚蓝大气边缘光晕。
  - **土星**：含 C 环、B 环、卡西尼环缝、A 环与恩克环缝的高解析透光行星环，支持行星本体投影。
  - **月球与类地行星**：环形山与月海凹凸质感（`bumpMap`），忠实还原金星逆向自转、天王星 `97.77°` 躺倒自转倾角及海卫一逆行轨道。
- **交互与天文观测机位**：
  - 支持直接点击 3D 天体、分级目录选择、上一颗/下一颗切换，镜头通过 GSAP 相对位移平滑跟拍运动天体，并支持随时拖动/触控自由接管视角。
  - 提供 **受光面、晨昏线、极区、夜侧、细节机位** 5 大天文观测预设，以及暂停、速度倍率（`0.1x ~ 6.0x`）、自转、公转、轨道线与 3D 投影标签开关。
  - 右侧百科信息面板展示天体简介、物理参数、观察重点、NASA/JPL 权威资料来源，并显式注明尺寸与轨道距离的展示性比例调整。

---

## 技术栈

| 领域 | 选型 |
| :--- | :--- |
| 前端框架 | Vue 3 (`<script setup>`) + TypeScript + Vite 6 |
| 3D 渲染引擎 | TresJS (`@tresjs/core` v5 + `@tresjs/cientos`) + Three.js |
| 镜头与动画 | `camera-controls` + `GSAP` |
| UI 与样式 | Tailwind CSS v4 + `shadcn-vue` 风格组件 (`reka-ui` + `lucide-vue-next`) |
| 状态与路由 | Pinia + Vue Router 4 |
| 模型管线 | Blender 5.3（无头 Python 建模与纹理生成） -> `gltf-transform`（Draco + KTX2/BasisU 压缩） |
| 包管理器 | `pnpm` |

---

## 本地开发与模型管线

### 1. 安装依赖

```bash
pnpm install
```

### 2. 启动开发服务器

```bash
pnpm dev
```

### 3. Blender + gltf-transform 模型构建管线

本项目已内建完整的自动化建模与压缩脚本（需本机安装 `blender` 命令）：

```bash
# 调用 Blender 生成 raw GLB -> gltf-transform (Draco + KTX2) 压缩至 public/models/ -> 同步解码器
pnpm run models:build

# 仅重新执行 Draco + KTX2 压缩优化
pnpm run models:optimize

# 同步 Three.js 本地 Draco / Basis 转码器到 public/
pnpm run decoders:sync
```

当前压缩输出体积参考：
- `public/models/candy-mascot.glb`：`619.7 KB -> 81.7 KB`（缩减 86.8%，含 `KHR_draco_mesh_compression` + `KHR_texture_basisu`）
- `public/models/golden-gate-kit.glb`：`395.7 KB -> 98.6 KB`（缩减 75.1%，含 `KHR_draco_mesh_compression` + `KHR_texture_basisu`）
- `public/models/solar-kit.glb`：`1391.0 KB -> 300.0 KB`（缩减 78.4%，含 13 张高精 KTX2 行星/云层/行星环贴图）

### 4. 类型检查与生产构建

```bash
pnpm run typecheck
pnpm run build
```

---

## 交互快捷键与多端适配

- **鼠标 / 触控屏**：左键/单指旋转视角，滚轮/双指捏合缩放，右键/双指拖动平移；窄屏自动折叠 HUD 抽屉，保证 3D 画面操作空间。
- **通用键盘**：`H` 隐藏/显示控制面板 · `Space` 暂停/继续模拟 · `R` 重置当前视角 · `W/S` 或 `↑/↓` 缩放镜头。
- **金门大桥**：`1-5` 切换全景/桥塔/桥面/海湾/城市机位 · `A/D` 或 `←/→` 左右环绕。
- **太阳系**：`1-5` 切换受光面/晨昏线/极区/夜侧/细节机位 · `[` / `]` 或 `←/→` 切换上一颗/下一颗天体。

---

## 部署指南

### 部署到 Cloudflare Workers（静态资产托管）

项目根目录已配置 `wrangler.jsonc`（启用 `single-page-application` 回退）：

```bash
pnpm run build
npx wrangler deploy
```

### 部署到 GitHub Pages

项目已内置 `.github/workflows/deploy-gh-pages.yml` 工作流：
1. 将代码推送至仓库 `main` 分支；
2. 在 GitHub 仓库 `Settings -> Pages` 中将 Source 设为 **GitHub Actions**；
3. 工作流会自动注入 `VITE_BASE_PATH="/<repo>/"` 构建静态站点并生成 `404.html` SPA 回退页面完成发布。

---

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。
