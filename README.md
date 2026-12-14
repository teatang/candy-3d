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
   - 融合极光呼吸背景、GSAP 编排入场动画、鼠标聚光追踪、流光展品卡片与滚动预告彩带，并将**交互太阳系**置顶为首要推荐展品。
   - 右侧嵌入可实时拖动旋转的简化银河系 3D 互动舞台，并预留后续更多 3D 模型扩展槽位。
2. **交互太阳系 3D 模型 (`/solar-system`)** *(首页展品 #1)*
   - 包含太阳、八大行星、位于火木之间的**谷神星与 2,100 颗 3D 岩石主小行星带**，以及 12 颗代表性卫星（共 21 颗可聚焦天体），呈现自转、公转、真实轴倾角（如金星逆向自转、天王星 `97.77°` 躺倒自转、海卫一逆行轨道）。
   - 2K 级高精细贴图与凹凸法线立体质感：地球具备有机沿海城市灯火与路网脉络、山脊法线凹凸阴影、独立旋转气旋云层与蔚蓝瑞利大气光晕；行星普遍配备定制大气边缘散射外壳；土星拥有 2048px 精度多层透光环与本体投影；月球、水星、火星、谷神星具备撞击坑凹凸起伏，火卫一/二采用不规则岩石雕刻轮廓。
   - 支持点击天体、点击 3D 投影标签、分级目录选择、上一颗/下一颗切换，镜头平滑跟拍且支持随时拖动自由接管；提供 **受光面、晨昏线、极区、夜侧、细节机位** 5 大视角，以及暂停、倍速、自转/公转/轨道线/标签/小行星带开关与百科信息面板（含 NASA/JPL 资料来源与展示比例说明）。
3. **复古机械胶片相机爆炸图 (`/film-camera`)** *(首页展品 #2)*
   - 通过 Blender 精细构建 1960s 经典 35mm 全机械单反相机（Candy M-35）14 大独立正交机械总成：**圆角跑道形压铸铝合金机身骨架、荔枝纹饰皮与发条自拍杆、纵走钛合金焦平面快门与红宝石轴承擒纵齿轮组、35mm 胶卷暗盒（含 DX 金属格与 ISO 400 标识）及穿孔胶片片基、圆角弹簧压片后背、黄铜跑道底盖、精雕梯形军舰部顶盖与 `CANDY M-35` 铭牌、3D 滚花刻度转盘与红色快门释放钮、光学五棱镜与裂像 Fresnel 毛玻璃对焦屏及 45° 反光镜、不锈钢三爪卡口、黄铜双螺旋与内藏式十片虹膜光圈、50mm f/1.4 五枚多层镀膜玻璃镜片组、实体 3D 滚花刻度镜筒以及开槽遮光罩**。
   - 内置 **6 幕全自动一键演示模式（快捷键 `P`）**：自动串行呈现 `0%` 合拢整机巡礼、`100%` 正交爆炸展开、`f/1.4–f/16` 光圈呼吸、五棱镜与快门/反光镜/过片联动、35mm 胶卷后背及黑漆露铜暗房终曲；随时拖动或点击即可接管。支持 `0%–100%` 无级爆炸拆解、十片光圈实时调节、银黑熊猫/黑漆露铜双涂装、3 套高对比影棚布光与点击 3D 零件/编号胶囊聚焦详情。
4. **废金属光影雕塑 3D 展馆 (`/shadow-sculpture`)** *(首页展品 #3)*
   - 采用 Blender 离线构建的 **16 片大跨度圆润光滑曲面金属板**（`blender/build_shadow_sculpture_plates.py` 基于 `280×280` 连续 Catmull-Rom 样条有向距离场 + 向量化 Dual Surface Nets 与 Blender Smooth 修饰器精雕，枪灰钢 / 亮钛银 / 香槟青铜三色调清漆金属质感），彻底消除碎屑杂乱感并实现 **无锯齿、流畅顺滑的墙面动物剪影边缘**。
   - 极简主义 L 型微石膏投影白墙 + 深色水磨石地面 + `0.15` 暗调 Chiaroscuro 环境光 + 双 `2048×2048 PCFSoftShadowMap` 聚光灯（**#ffdfa8 暖琥珀** + **#b8dcff 冷月光**），支持直接滑屏/拖拽转动雕塑：`0°` 显现**森林雄鹿 × 漫步巨象**，`90°` 双影换墙，俯仰 `90°` 显现**高昂锐利钩喙、阔展双翼与分指飞羽的正立翱翔雄鹰**，错位角呈现纯抽象流线金属形态，支持 **4 幕一键光影巡礼 (`P`)**。
5. **花江峡谷大桥实时探索 (`/huajiang-bridge`)** *(首页展品 #4)*
   - 真实尺度还原贵州北盘江花江峡谷特大桥：主跨 `1,420m` 钢桁梁悬索桥、全长 `2,890m`、桥面距江面垂直高差 `625m`、两座 `262m` 门式主塔（含 `207m` 外挂全透明玻璃观光电梯与山字形「云渡咖啡厅」塔顶）、上下水平风翼稳定板、下层观光廊道、**`300m` 跨度高空人造水幕瀑布与夜间光影水幕秀**、山体隧道锚碇与 V 型喀斯特绝壁峡谷。
   - 控制台支持昼夜光照、峡谷流动云海与雾气浓度、四车道高速车流密度、高空人造水幕瀑布开关、夜间桥塔泛光开关、5 大机位切换与镜头距离控制，固定 `2048×2048` 阴影视锥确保切换视角与云海流动时零闪烁且远景清晰。
6. **金门大桥实时探索 (`/golden-gate`)** *(首页展品 #5)*
   - 还原精细 Art Deco 四级阶梯型国际橙桥塔（含角柱翼肋、门式拱形斜托与索鞍盖板）、抛物线悬索主缆、铸钢索夹与双股平行吊索、带中央隔离栏/观景凸台/弯臂路灯柱的六车道桥面、南塔椭圆防撞围堰、福特堡钢拱与红砖堡垒、马林海岬旋转探照灯塔、恶魔岛及远景旧金山天际线。
   - 六车道双向穿梭车流（带车轮与夜间车灯的轿车/巴士/卡车）、海湾航行货轮/帆船/双层观光渡轮（自带 V 型 Kelvin 尾迹浪花）与海峡盘旋海鸥群。
   - 固定世界空间 `2048×2048` 阴影视锥与波峰上方 `polygonOffset` 浪花着色器，切换机位与调节风浪时阴影与浪花零闪烁。
   - 实时环境控制台支持昼夜时间（滑块+预设）、海雾浓度、海湾风浪强度、车流密度、航船速度、桥塔亮灯与灯塔开关、海湾海鸥开关、5 大机位切换及镜头距离调节。
7. **上海陆家嘴建筑群 3D 探索 (`/lujiazui`)** *(首页展品 #6)*
   - 精细建模还原上海浦东陆家嘴核心天际线：东方明珠广播电视塔 (`468m` 三球结构与旋转霓虹灯效)、上海中心大厦 (`632m` `120°` 螺旋塔身)、上海环球金融中心 (`492m` 镂空倒梯形风洞)、金茂大厦 (`420.5m` 13 级密檐塔冠)、国金中心双子塔 (IFC)、震旦国际大楼（幕墙 LED 屏）、花旗大厦、中银大厦、交银金融大厦与明珠环高架天桥，并辅以外滩万国建筑群剪影及黄浦江霓虹游船尾迹。
   - 提供昼夜时间滑块与预设（晨曦/晴昼/蓝调/夜景）、浦江薄雾、夜景灯光秀开关、5 大机位预设与镜头距离滑块；远景视距下建筑轮廓与玻璃幕墙高光依然清晰锐利。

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
- `public/models/candy-mascot.glb`：简化银河系（棒旋银心 + 四旋臂 + 猎户臂太阳系标 + 1024px KTX2 星云纹理）
- `public/models/golden-gate-kit.glb`：`266 KB`（Draco + 1024px KTX2 钢板铆钉与沥青路面纹理，含精细桥塔/桥面/车辆/货轮/渡轮/帆船）
- `public/models/lujiazui-kit.glb`：`168 KB`（Draco + 1024px KTX2 玻璃幕墙纹理，含东方明珠/上海中心/环球金融中心/金茂大厦/IFC/震旦/中银/交银/明珠环与游船）
- `public/models/huajiang-kit.glb`：`104 KB`（Draco 压缩，含 `262m` 门式主塔与 `207m` 玻璃电梯、风翼钢桁桥面、隧道锚碇与高速车辆）
- `public/models/film-camera-kit.glb`：`559 KB`（Draco + KTX2 压缩，含圆角机身 14 组机械总成、3D 滚花对焦环/拨盘、红宝石擒纵齿轮、`CANDY M-35` 铭牌、裂像毛玻璃及十片光圈叶片）
- `public/models/shadow-sculpture-kit.glb`：`29 KB`（Draco 压缩，含极简黑钢底座、中心俯仰摇篮与双四叶舞台轨道聚光灯具）
- `public/models/shadow-sculpture-plates.glb`：`521 KB`（Draco 压缩，含 16 片 Blender 连续样条 SDF + Surface Nets 精雕大片光滑曲面金属板）
- `public/models/solar-kit.glb`：`16374.5 KB -> 6705.5 KB`（含 30 张高精 KTX2 色彩/RDO-UASTC 地形法线/粗糙度/云层/行星环贴图与 3 种 Blender 雕刻岩石小行星原型）

### 快捷键与操作指南

- **鼠标 / 触控**：左键/单指旋转，滚轮/双指捏合缩放，右键/双指拖动平移；点击导航栏 `EN / 中文` 随时切换语言。
- **通用键盘**：`H` 隐藏/显示控制面板 · `Space` 暂停/继续 · `R` 重置视角 · `W/S` 或 `↑/↓` 缩放镜头。
- **太阳系**：`1-5` 切换受光面/晨昏线/极区/夜侧/细节机位 · `[` / `]` 或 `←/→` 切换上一颗/下一颗天体。
- **复古机械胶片相机**：`P` 开启/停止 6 幕一键演示 · `1-5` 切换全维爆炸/光学光圈/五棱镜/胶卷后盖/正面机位 · `Space` 按动快门与过片 · `E` 一键全拆/合拢 · 点击 3D 零件或序号胶囊聚焦详情。
- **废金属影子雕塑**：直接在废金属上按住滑动即可旋转其水平与俯仰角 · 空白处拖拽环绕展厅 · `P` 开启/停止 4 幕光影巡礼 · `Q/E` 步进水平旋转 · `1-5` 切换预设。
- **上海陆家嘴**：`1-5` 切换外滩远眺/三件套仰望/明珠与天桥/浦江游船/高空航拍机位 · `A/D` 或 `←/→` 左右环绕。
- **花江峡谷大桥**：`1-5` 切换峡谷全景/谷底仰望/云端电梯主塔/云海桥面/远景隧道锚机位 · `A/D` 或 `←/→` 左右环绕。
- **金门大桥**：`1-5` 切换全景/桥塔/桥面/海湾/城市机位 · `A/D` 或 `←/→` 左右环绕。

### 部署与版本发布（Release-it + GitHub Actions）

#### 1. 自动化版本发布 (`release-it`)
项目已集成 `release-it` 与 `@release-it/conventional-changelog`（配置文件：`.release-it.ts`）：

```bash
# 交互式向导发布（自动运行 typecheck + build -> 更新版本号与 CHANGELOG.md -> 提交并推送 v* 标签）
pnpm run release

# 预演发布流程（不产生任何实际提交或推送）
pnpm run release:dry

# 快捷递增补丁 / 次要 / 主版本号并自动推送标签
pnpm run release:patch
pnpm run release:minor
pnpm run release:major
```

当推送 `v*` 标签或直接在 GitHub Actions 界面手动触发 **Release Candy 3D**（`.github/workflows/release.yml`）时，将自动执行：
1. 运行 TypeScript 校验并构建通用版及 GitHub Pages 子路径版静态产物；
2. 自动生成 Release Notes 并发布带构建压缩包的 **GitHub Release**；
3. 联动触发 **Deploy Candy 3D to GitHub Pages** 完成站点上线。

#### 2. 部署到 GitHub Pages

项目已内置 `.github/workflows/deploy-gh-pages.yml` 工作流：
1. 将代码推送至仓库 `main` 分支（或发布新版本 Release）；
2. 在 GitHub 仓库 `Settings -> Pages` 中将 Source 设为 **GitHub Actions**；
3. 工作流会通过 `actions/configure-pages` 自动识别是否绑定了自定义域名（`CNAME` 或根域名自动注入 `VITE_BASE_PATH="/"`，默认项目页自动注入 `VITE_BASE_PATH="/<repo>/"`），构建静态站点并生成 `dist/404.html` SPA 回退页面完成发布。

---

## 🇺🇸 English Documentation

**Candy 3D** is a real-time interactive 3D web gallery built with **TresJS + Vue 3 + TypeScript + Tailwind CSS + shadcn-vue + Pinia**, powered by **camera-controls + GSAP** cinematography and an automated **Blender -> gltf-transform (Draco + KTX2)** compression pipeline. It features **full bilingual (Chinese / English) switching**, responsive layouts across desktop/tablet/mobile, touch gestures, and keyboard shortcuts.

### Featured Interactive Exhibits

1. **Candy 3D Gallery Homepage (`/`)**
   - Showcases an interactive stylized barred-spiral Milky Way galaxy centerpiece inside a sleek aurora-lit stage with GSAP entrance choreography, mouse spotlight tracking, shimmer hover cards, and a kinetic upcoming-worlds marquee—featuring **Interactive Solar System** as the primary #1 exhibit.
2. **Interactive 3D Solar System (`/solar-system`)** *(Homepage Exhibit #1)*
   - Includes the Sun, all 8 planets, **Ceres and a 2,100-asteroid 3D Main Asteroid Belt** orbiting between Mars and Jupiter, plus 12 representative moons (21 focusable bodies total), displaying spin direction, orbital revolution, true axial tilts (e.g., Venus retrograde, Uranus `97.77°` sideways tilt, Triton retrograde orbit).
   - High-resolution up-to-2K planetary textures, tangent-space normal & roughness relief, atmospheric Fresnel rim shells across major worlds, sculpted rocky silhouettes for Phobos/Deimos & asteroids, organic metropolitan night lights on Earth, Saturn’s 2048px multi-band rings (C, B, Cassini Division, A) with planet shadow projection, and detailed lunar crater relief.
   - Supports clicking 3D bodies or projected labels, hierarchical catalog selection, Prev/Next body switching, smooth GSAP relative-offset camera tracking with instant drag takeover, 5 astronomy angles (**Dayside, Terminator, Polar, Nightside, Detail**), simulation toggles (Pause, Speed, Spin, Orbit, Paths, Labels, Asteroid Belt), and a detailed info panel with NASA/JPL sources and display-scale adjustment notes.
3. **Vintage 35mm Film Camera Exploded View (`/film-camera`)** *(Homepage Exhibit #2)*
   - A 14-assembly interactive exploded cutaway of a 1960s all-mechanical 35mm SLR sculpted in Blender: **rounded-end die-cast alloy chassis, pebbled vulcanite leatherette & self-timer, titanium vertical focal-plane shutter with ruby-jeweled toothed brass escapement gears, 35mm ISO 400 canister & perforated acetate film web, hinged spring-plate back, brass baseplate, sculpted trapezoid top crown with engraved `CANDY M-35` nameplate, 3D knurled dials with crimson shutter plunger & advance lever, optical pentaprism, split-image Fresnel ground glass & 45° reflex mirror, stainless bayonet mount, brass double-helicoid with recessed 10-blade iris diaphragm, 50mm f/1.4 5-element multi-coated Gauss optics, 3D knurled scale barrel, and slotted metal hood**.
   - Includes a **6-Act Choreographed One-Click Demo (`P`)** cycling through assembled hero silhouette, `100%` exploded separation, live `f/1.4–f/16` iris sweep, pentaprism & mechanical shutter/wind firing, 35mm film transport, and collector black-brass darkroom finale (yielding immediately on any drag or manual input), alongside stepless `0%–100%` exploded view, **Silver Chrome vs. Black Brass** finishes, 3 high-contrast studio lighting setups, orthogonal guide lines, and click-to-inspect 3D parts.
4. **Scrap Metal Shadow Sculpture (`/shadow-sculpture`)** *(Homepage Exhibit #3)*
   - Built offline in Blender (`blender/build_shadow_sculpture_plates.py`) using **280×280 continuous Catmull-Rom spline Signed Distance Fields + vectorized Dual Surface Nets + Blender Smooth modifiers**, shaping **16 large, sweeping liquid-metal curved sheets** (`gunmetal`, `titanium`, and `warm bronze` clearcoat PBR finishes) with **razor-smooth, jag-free wall silhouette edges**.
   - Features **Direct Sculpture Drag** (drag directly on the sculpture to rotate Yaw/Pitch; drag walls/floor to orbit the room) inside an L-shaped gallery with terrazzo flooring, `0.15` chiaroscuro ambient, and two `2048×2048 PCFSoftShadowMap` spotlights (`#ffdfa8` & `#b8dcff`): `0°` casts **Noble Stag + Striding Elephant**, `90°` swaps walls, `90°` pitch unveils the redesigned **Soaring Eagle** (proud hooked raptor beak elevated clearly above wing shoulders, separated wingtip feathers & fanned tail), plus a 4-act Light Tour (`P`).
5. **Huajiang Grand Canyon Bridge (`/huajiang-bridge`)** *(Homepage Exhibit #4)*
   - Monumental suspension bridge across Guizhou’s Beipanjiang gorge: `1,420m` main truss span, `2,890m` total length, `625m` deck height above the river, `262m` main portal towers with the `207m` exterior glass sightseeing elevator and summit Cloud Café deck, upper/lower horizontal wind-stabilizing plates, lower skywalk gallery, **`300m` high-altitude artificial water-curtain waterfall & illuminated night water screen**, cliff tunnel anchorages, and sheer V-shaped karst canyon peaks.
   - Real-time console for Time of Day, Canyon Cloud Sea & Fog, Expressway Traffic, Water-Curtain Waterfall toggle, Tower Floodlights, Camera Distance, and 5 presets with stationary `2048×2048` shadows and flicker-free cloud sheets.
6. **Golden Gate Bridge Explorer (`/golden-gate`)** *(Homepage Exhibit #5)*
   - Finely detailed Art Deco stepped International Orange towers (with chamfered pilasters, portal arch brackets, and summit catwalks), catenary main cables with cast-steel clamp collars and twin parallel suspenders, six-lane truss deck with center barrier, sidewalk viewing bays, and curved Art Deco lamp posts, South Pier elliptical fender, Fort Point steel arch & brick bastion, rotating coastal lighthouse beam, Alcatraz Island, and distant SF skyline.
   - Live multi-lane traffic (sedans, buses, trucks), bay vessels (cargo ships, double-deck ferries, sailboats carving Kelvin V-wakes), and circling bay seagulls.
   - Engineered with a stationary world-space shadow frustum and wave-crest-elevated `polygonOffset` wake shaders so **shadows and wakes never flicker** when switching viewpoints or adjusting swell.
   - Expanded Environment Console with Time of Day (`0–24h` + presets), Coastal Fog, Bay Swell & Wind, Traffic Density, Vessel Cruise Speed, Tower Floodlights & Beacon toggle, Circling Bay Gulls toggle, Camera Distance, and 5 scenic presets.
7. **Shanghai Lujiazui Skyline (`/lujiazui`)** *(Homepage Exhibit #6)*
   - Detailed architectural ensemble of Pudong Lujiazui: Oriental Pearl Tower (`468m`), twisted `120°` Shanghai Tower (`632m`), SWFC (`492m` with open portal), Jin Mao Tower (`420.5m` 13-tier pagoda), IFC Twin Towers, Aurora Plaza LED screen, Citigroup, BOC, BOCOM, and the Mingzhu Circular Skywalk, set along the Huangpu River with Bund heritage silhouettes and animated neon cruise boats.
   - Controls for Time of Day (`0–24h` + Dawn/Noon/Blue Hour/Night presets), River Haze, Night Light Show toggle, Camera Distance, and 5 scenic viewpoints with crisp far-view clarity.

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
- **Solar System**: `1-5` switch astronomy angles · `[` / `]` or `←/→` previous/next celestial body.
- **Vintage Film Camera**: `P` starts/stops 6-act Auto Demo · `1-5` switch presets · `Space` fires shutter & wind cycle · `E` toggles 0%/100% explosion · click any 3D assembly or numbered badge to inspect details.
- **Shadow Sculpture**: Drag directly on the sculpture to spin Yaw/Pitch · drag gallery walls/floor to orbit · `P` starts/stops 4-act Light Tour · `Q/E` steps yaw · `1-5` presets · `Space` toggles auto spin.
- **Lujiazui Skyline**: `1-5` switch Bund / Trio / Pearl / Cruise / Aerial presets · `A/D` or `←/→` orbit horizontally.
- **Huajiang Canyon Bridge**: `1-5` switch Panorama / Abyss / Sky Lift / Deck / Far Cliff presets · `A/D` or `←/→` orbit horizontally.
- **Golden Gate**: `1-5` switch camera presets · `A/D` or `←/→` orbit horizontally.

### Automated Releases & Deployment (`release-it` + GitHub Actions)

#### 1. Version Releases (`release-it`)
Configured via `.release-it.ts` with `@release-it/conventional-changelog`:

```bash
# Interactive release wizard (runs typecheck + build -> bumps version & CHANGELOG.md -> tags & pushes v*)
pnpm run release

# Dry-run release check (no commits or tags pushed)
pnpm run release:dry

# One-command SemVer bumps
pnpm run release:patch
pnpm run release:minor
pnpm run release:major
```

Pushing any `v*` tag (or dispatching **Release Candy 3D** from GitHub Actions UI via `.github/workflows/release.yml`) automatically:
1. Runs `typecheck` and builds both root and GitHub Pages archives;
2. Creates a **GitHub Release** with auto-generated release notes and attached `.zip` build artifacts;
3. Triggers **Deploy Candy 3D to GitHub Pages** when the release is published.

#### 2. Deployment (GitHub Pages)

The repository includes `.github/workflows/deploy-gh-pages.yml`:
1. Push your code to the `main` branch (or publish a new GitHub Release);
2. Set `Settings -> Pages -> Source` to **GitHub Actions** in your GitHub repository;
3. The workflow automatically detects custom domains (`CNAME`) via `actions/configure-pages` (using `VITE_BASE_PATH="/"` for custom domains or root sites, and `"/<repo>/"` for standard project subpaths), builds the static site, and generates `dist/404.html` for SPA routing.

---

## 📄 License

Released under the [MIT License](./LICENSE).
