# Candy 3D · 糖果3D模型

<p align="center">
  <strong>实时交互 3D 网页数字奇境展馆 · Living Interactive 3D Web Gallery</strong>
</p>

<p align="center">
  <a href="#-中文文档">中文文档</a> ·
  <a href="#-english-documentation">English Documentation</a> ·
  <a href="./LICENSE">MIT License</a>
</p>

---

## 🇨🇳 中文文档

**Candy 3D（糖果3D模型）** 是一个基于 **TresJS + Vue 3 + TypeScript + Tailwind CSS + shadcn-vue + Pinia** 构建的实时交互 3D 网页展馆，结合 **camera-controls + GSAP** 相机动画与 **Blender -> gltf-transform（Draco + KTX2）** 模型压缩管线，并支持**全站中英文实时切换**与桌面端/平板/移动端触控及键盘探索。

### 已上线 3D 展品

1. **炫酷糖果 3D 首页展厅 (`/`)**
   - 融合极光呼吸背景、GSAP 编排入场动画、鼠标聚光追踪、流光展品卡片与滚动预告彩带。
   - 右侧嵌入可实时拖动旋转、支持视差反馈的糖果宝石晶体 3D 互动展台，并预留后续更多 3D 模型扩展槽位。
2. **金门大桥实时探索 (`/golden-gate`)**
   - 还原 Art Deco 阶梯型国际橙桥塔（`GG_Tower`）、抛物线悬索主缆、密集垂直吊索、混凝土桥墩防撞围堰、马林海岬与旧金山半岛地形、远景旧金山天际线（含泛美金字塔、Salesforce 大厦与夜间亮窗）。
   - 六车道双向穿梭车流（轿车/巴士/卡车，夜间及大雾自动亮灯）与海湾航行货轮/帆船（自带 V 型 Kelvin 尾迹浪花）。
   - 固定世界空间 `2048×2048` 阴影视锥与波峰上方 `polygonOffset` 浪花着色器，切换机位时阴影与浪花零闪烁，远景依然清晰可见桥体结构。
   - 支持昼夜时间连续滑块与预设（晨曦/晴昼/日落/夜色）、海雾浓度、车流密度、5 大机位切换及镜头距离无级调节。
3. **交互太阳系 3D 模型 (`/solar-system`)**
   - 包含太阳、八大行星及 12 颗代表性卫星（共 20 颗天体），呈现自转、公转、真实轴倾角（如金星逆向自转、天王星 `97.77°` 躺倒自转、海卫一逆行轨道）。
   - 地球具备昼夜双贴图着色器（日照海洋高光、晨昏线橙红瑞利散射、夜侧城市灯火）、独立旋转气旋云层与蔚蓝大气边缘光晕；土星拥有含卡西尼环缝的多层透光环与本体投影；月球具备环形山凹凸细节。
   - 支持点击天体、点击 3D 投影标签、分级目录选择、上一颗/下一颗切换，镜头平滑跟拍且支持随时拖动自由接管；提供 **受光面、晨昏线、极区、夜侧、细节机位** 5 大视角，以及暂停、倍速、自转/公转/轨道线/标签开关与百科信息面板（含 NASA/JPL 资料来源与展示比例说明）。

### 技术栈

| 领域 | 选型 |
| :--- | :--- |
| 前端框架 | Vue 3 (`<script setup>`) + TypeScript + Vite 6 |
| 3D 渲染引擎 | TresJS (`@tresjs/core` v5 + `@tresjs/cientos`) + Three.js |
| 镜头与动画 | `camera-controls` + `GSAP` |
| UI 与样式 | Tailwind CSS v4 + `shadcn-vue` 风格组件 (`reka-ui` + `lucide-vue-next`) |
| 状态与多语言 | Pinia + Vue Router 4 + 全站中英文实时切换 |
| 模型管线 | Blender 5.3（建模与纹理烘焙） -> `gltf-transform`（Draco + KTX2/BasisU 压缩） |
| 包管理器 | `pnpm` |

### 本地运行与模型管线

```bash
# 1. 安装依赖
pnpm install

# 2. 启动开发服务器
pnpm dev

# 3. （可选）从 Blender 重新建模并执行 Draco + KTX2 压缩
pnpm run models:build

# 4. 类型检查与生产构建
pnpm run typecheck
pnpm run build
```

模型压缩产物体积：
- `public/models/candy-mascot.glb`：`619.7 KB -> 81.7 KB`（缩减 `86.8%`）
- `public/models/golden-gate-kit.glb`：`395.7 KB -> 98.6 KB`（缩减 `75.1%`）
- `public/models/solar-kit.glb`：`1391.0 KB -> 300.0 KB`（缩减 `78.4%`，含 13 张 KTX2 行星/云层/行星环贴图）

### 快捷键与操作指南

- **鼠标 / 触控**：左键/单指旋转，滚轮/双指捏合缩放，右键/双指拖动平移；点击导航栏 `EN / 中文` 随时切换语言。
- **通用键盘**：`H` 隐藏/显示控制面板 · `Space` 暂停/继续 · `R` 重置视角 · `W/S` 或 `↑/↓` 缩放镜头。
- **金门大桥**：`1-5` 切换全景/桥塔/桥面/海湾/城市机位 · `A/D` 或 `←/→` 左右环绕。
- **太阳系**：`1-5` 切换受光面/晨昏线/极区/夜侧/细节机位 · `[` / `]` 或 `←/→` 切换上一颗/下一颗天体。

### 部署（Cloudflare Workers & GitHub Pages）

- **Cloudflare Workers**：根目录已配置 `wrangler.jsonc`（启用 SPA 回退），构建后执行 `npx wrangler deploy`。
- **GitHub Pages**：已内置 `.github/workflows/deploy-gh-pages.yml`，推送至 `main` 分支后自动注入 `VITE_BASE_PATH="/<repo>/"` 构建并生成 `dist/404.html` 完成发布。

---

## 🇺🇸 English Documentation

**Candy 3D** is a real-time interactive 3D web gallery built with **TresJS + Vue 3 + TypeScript + Tailwind CSS + shadcn-vue + Pinia**, powered by **camera-controls + GSAP** cinematography and an automated **Blender -> gltf-transform (Draco + KTX2)** compression pipeline. It features **full bilingual (Chinese / English) switching**, responsive layouts across desktop/tablet/mobile, touch gestures, and keyboard shortcuts.

### Featured Interactive Exhibits

1. **Candy 3D Gallery Homepage (`/`)**
   - Showcases an interactive 3D faceted crystal centerpiece inside a sleek aurora-lit stage with GSAP entrance choreography, mouse spotlight tracking, shimmer hover cards, and a kinetic upcoming-worlds marquee—crafted purely around visual wonder without exposing low-level engineering jargon.
2. **Golden Gate Bridge Explorer (`/golden-gate`)**
   - Detailed recreation of the stepped Art Deco International Orange towers (`GG_Tower`), catenary main cables, vertical suspenders, concrete piers, six-lane steel truss deck, Marin Headlands, San Francisco Peninsula, and distant SF skyline (including Transamerica Pyramid, Salesforce Tower, and illuminated night windows).
   - Live multi-lane traffic (sedans, buses, trucks with automatic night/fog headlights) and bay vessels (cargo ships & sailboats) carving Kelvin V-wakes across animated ocean waves.
   - Engineered with a stationary world-space shadow frustum and wave-crest-elevated `polygonOffset` wake shaders so **shadows and wakes never flicker** when switching between viewpoints, while keeping the bridge silhouette crisp from afar.
   - Interactive controls for time of day (`0–24h` + Dawn/Noon/Sunset/Night presets), coastal fog (Karl the Fog), traffic density, camera distance, and 5 scenic presets.
3. **Interactive 3D Solar System (`/solar-system`)**
   - Includes the Sun, all 8 planets, and 12 representative moons (20 celestial bodies total), displaying spin direction, orbital revolution, true axial tilts (e.g., Venus retrograde, Uranus `97.77°` sideways tilt, Triton retrograde orbit).
   - Custom shaders for Earth’s day/night city lights, Rayleigh twilight rim, and moving cloud layer; Saturn’s multi-band rings (C, B, Cassini Division, A) with planet shadow projection; and Moon crater relief.
   - Supports clicking 3D bodies or projected labels, hierarchical catalog selection, Prev/Next body switching, smooth GSAP relative-offset camera tracking with instant drag takeover, 5 astronomy angles (**Dayside, Terminator, Polar, Nightside, Detail**), simulation toggles (Pause, Speed, Spin, Orbit, Paths, Labels), and a detailed info panel with NASA/JPL sources and display-scale adjustment notes.

### Tech Stack

| Layer | Technology |
| :--- | :--- |
| Frontend | Vue 3 (`<script setup>`) + TypeScript + Vite 6 |
| 3D Engine | TresJS (`@tresjs/core` v5 + `@tresjs/cientos`) + Three.js |
| Camera & Motion | `camera-controls` + `GSAP` |
| UI & Styling | Tailwind CSS v4 + `shadcn-vue` style primitives (`reka-ui` + `lucide-vue-next`) |
| State & i18n | Pinia + Vue Router 4 + Reactive Chinese/English Switcher |
| Asset Pipeline | Blender 5.3 -> `gltf-transform` (Draco + KTX2/BasisU compression) |
| Package Manager | `pnpm` |

### Local Development & Asset Pipeline

```bash
# Install dependencies
pnpm install

# Start development server
pnpm dev

# (Optional) Regenerate Blender models & compress with Draco + KTX2
pnpm run models:build

# Typecheck & production build
pnpm run typecheck
pnpm run build
```

### Controls & Shortcuts

- **Mouse / Touch**: Left-drag / 1-finger to orbit, scroll / 2-finger pinch to zoom, right-drag / 2-finger pan; toggle **EN / 中文** anytime from the top navbar.
- **Global Keys**: `H` toggle HUD · `Space` pause/play · `R` reset view · `W/S` or `↑/↓` zoom.
- **Golden Gate**: `1-5` switch camera presets · `A/D` or `←/→` orbit horizontally.
- **Solar System**: `1-5` switch astronomy angles · `[` / `]` or `←/→` previous/next celestial body.

### Deployment (Cloudflare Workers & GitHub Pages)

- **Cloudflare Workers**: Configured via `wrangler.jsonc` with `single-page-application` routing. Run `pnpm run build && npx wrangler deploy`.
- **GitHub Pages**: Configured via `.github/workflows/deploy-gh-pages.yml`, automatically setting `VITE_BASE_PATH="/<repo>/"` and copying `dist/404.html` on push to `main`.

---

## 📄 License

Released under the [MIT License](./LICENSE).
