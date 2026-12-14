/**
 * 复古机械胶片相机（Candy M-35 35mm SLR）爆炸图零件清单、正交拆解向量、镜头机位预设与影棚布光配置
 */

export type FilmStudioTheme = 'gallery' | 'daylight' | 'darkroom'
export type FilmBodyFinish = 'silver' | 'black'

export interface CameraAssemblySpec {
  /** 零件唯一 ID */
  id: string
  /** 装配序号（01..14） */
  step: string
  /** GLB 内对应的根节点名称 */
  nodeName: string
  /** 全爆炸状态下的正交位移向量 [dx, dy, dz]（单位：cm） */
  explodeOffset: [number, number, number]
  /** 局部焦点偏移（从装配后重心微调） */
  focusOffset: [number, number, number]
  /** 2D 标注锚点三维微调偏移，错开紧邻组件投影 */
  labelNudge: [number, number, number]
  /** 中文名称与详情 */
  zh: {
    name: string
    subsystem: string
    material: string
    summary: string
  }
  /** 英文名称与详情 */
  en: {
    name: string
    subsystem: string
    material: string
    summary: string
  }
}

export interface FilmCameraPreset {
  id: string
  shortcut: string
  label: string
  labelEn: string
  description: string
  descriptionEn: string
  position: [number, number, number]
  target: [number, number, number]
}

export const CAMERA_ASSEMBLIES: CameraAssemblySpec[] = [
  {
    id: 'chassis',
    step: '01',
    nodeName: 'CAM_Chassis',
    explodeOffset: [0, 0, 0],
    focusOffset: [0, 0, 0],
    labelNudge: [-4.8, -2.6, 0],
    zh: {
      name: '压铸铝合金主机身',
      subsystem: '核心骨架',
      material: '硅铝合金压铸 + 镀铬片门导轨',
      summary: '全机刚性基准骨架，左右分布 35mm 胶卷仓与收片仓，中央为 36×24mm 精密胶片成像窗口。',
    },
    en: {
      name: 'Die-Cast Alloy Chassis',
      subsystem: 'Core Frame',
      material: 'Aluminum Alloy + Chrome Film Rails',
      summary: 'Rigid structural core housing dual 35mm film bays and the precision-machined 36×24mm gate.',
    },
  },
  {
    id: 'leatherette',
    step: '02',
    nodeName: 'CAM_Leatherette',
    explodeOffset: [0, 0, 2.2],
    focusOffset: [-3.2, 0, 0],
    labelNudge: [-4.6, 2.6, 0.8],
    zh: {
      name: '荔枝纹饰皮与自拍杆',
      subsystem: '机身蒙皮',
      material: '火山岩橡胶饰皮 + 镀铬定时发条臂',
      summary: '提供经典防滑握持手感，左侧集成机械发条驱动的 10 秒延迟自拍杆与闪光同步 PC 插口。',
    },
    en: {
      name: 'Vulcanite Grip & Self-Timer',
      subsystem: 'Exterior Wrap',
      material: 'Pebbled Vulcanite + Chrome Timer Arm',
      summary: 'Tactile vulcanite leatherette armor framing the clockwork mechanical self-timer and PC sync socket.',
    },
  },
  {
    id: 'shutter',
    step: '03',
    nodeName: 'CAM_ShutterUnit',
    explodeOffset: [0, 0, -2.8],
    focusOffset: [0, 0, 0],
    labelNudge: [3.2, 2.6, 0],
    zh: {
      name: '纵走钛合金焦平面快门',
      subsystem: '快门组件',
      material: '压延钛合金帘幕 + 黄铜擒纵调速齿轮',
      summary: '五片式轻量化钛合金金属叶片沿垂直导轨高速开启，配合右下角纯机械擒纵齿轮组精确控制 1s–1/1000s 曝光。',
    },
    en: {
      name: 'Titanium Focal-Plane Shutter',
      subsystem: 'Shutter Mechanism',
      material: 'Ribbed Titanium Curtain + Brass Escapement',
      summary: 'Five-blade vertical metal shutter paired with an unpowered brass escapement gear train for 1s–1/1000s.',
    },
  },
  {
    id: 'film',
    step: '04',
    nodeName: 'CAM_FilmSystem',
    explodeOffset: [0, -0.4, -5.8],
    focusOffset: [0, 0, 0],
    labelNudge: [-3.6, -2.8, 0],
    zh: {
      name: '35mm 胶卷暗盒与过片轴',
      subsystem: '输片系统',
      material: '金属防光暗盒 + 感光醋酸片基 + 齿孔滚筒',
      summary: '左侧放置 ISO 400 36 张胶卷暗盒，片基拉过片门经精密齿孔滚筒校准齿距后卷入右侧片轴。',
    },
    en: {
      name: '35mm Film Cassette & Spool',
      subsystem: 'Film Transport',
      material: '35mm Canister + Acetate Film + Sprocket Drum',
      summary: 'Draws perforated 35mm emulsion across the gate via a toothed sprocket drum onto the slotted take-up spool.',
    },
  },
  {
    id: 'backdoor',
    step: '05',
    nodeName: 'CAM_BackDoor',
    explodeOffset: [0, 0, -9.0],
    focusOffset: [0, 0, 0],
    labelNudge: [-2.4, 2.8, -0.8],
    zh: {
      name: '后背压片盖板',
      subsystem: '遮光后盖',
      material: '防反光皱纹黑漆钢板 + 弹簧压片板',
      summary: '内侧设有高平整度弹性黑漆压片板，合拢后将胶片紧压贴合于主骨架导轨平面；外侧配备胶卷片盒备忘框。',
    },
    en: {
      name: 'Hinged Back & Pressure Plate',
      subsystem: 'Light-Tight Door',
      material: 'Crinkle Steel Shell + Spring Pressure Plate',
      summary: 'Keeps film dead flat against the focal-plane rails with an exterior memo pocket for film box tabs.',
    },
  },
  {
    id: 'bottomplate',
    step: '06',
    nodeName: 'CAM_BottomPlate',
    explodeOffset: [0, -3.9, 0],
    focusOffset: [0, -3.0, 0],
    labelNudge: [0, -1.8, 1.5],
    zh: {
      name: '切削黄铜底盖',
      subsystem: '底部基座',
      material: '整体冲压黄铜（表面镀铬或黑漆）',
      summary: '厚实黄铜底盖保护底层齿轮传动连杆，集成 1/4"-20 三脚架螺孔、D 型折叠锁匙与倒片离合释放钮。',
    },
    en: {
      name: 'Machined Brass Baseplate',
      subsystem: 'Lower Cover',
      material: 'Stamped Brass (Chrome or Black Paint)',
      summary: 'Shields lower wind linkages and houses the 1/4"-20 tripod socket, folding lock key, and rewind clutch.',
    },
  },
  {
    id: 'prismmirror',
    step: '07',
    nodeName: 'CAM_PrismMirror',
    explodeOffset: [0, 4.6, 0.2],
    focusOffset: [0, 2.5, 0],
    labelNudge: [-3.4, 0.4, 0],
    zh: {
      name: '光学五棱镜与 45° 反光镜',
      subsystem: '光学取景光路',
      material: '高折射光学玻璃棱镜 + Fresnel 毛玻璃 + 前表面银镜',
      summary: '通过镜头进光后经 45° 活动反光镜向上投射至毛玻璃对焦屏，再由屋脊五棱镜三次内反射呈现正立同向影像。',
    },
    en: {
      name: 'Pentaprism & Reflex Mirror',
      subsystem: 'TTL Optical Finder',
      material: 'Optical Roof Prism + Fresnel Screen + 45° Mirror',
      summary: 'Bounces through-the-lens light off a hinged mirror onto ground glass and flips it upright via a solid pentaprism.',
    },
  },
  {
    id: 'topplate',
    step: '08',
    nodeName: 'CAM_TopPlate',
    explodeOffset: [0, 8.6, 0],
    focusOffset: [0, 3.8, 0],
    labelNudge: [3.6, 0.4, 0],
    zh: {
      name: '阶梯军舰部顶盖与热靴',
      subsystem: '顶盖护壳',
      material: 'CNC 精磨黄铜壳体 + 不锈钢热靴滑轨',
      summary: '标志性复古机械尖顶造型护卫五棱镜光学室，顶部集成中央触点热靴座，后方配有眼罩取景目镜。',
    },
    en: {
      name: 'Machined Top Deck & Hot Shoe',
      subsystem: 'Upper Housing',
      material: 'CNC Brass Crown + Stainless Hot Shoe',
      summary: 'Sculpted SLR prism crown housing the central flash hot shoe and rubberized viewfinder eyepiece.',
    },
  },
  {
    id: 'controls',
    step: '09',
    nodeName: 'CAM_Controls',
    explodeOffset: [0, 11.8, 0],
    focusOffset: [0, 4.1, 0],
    labelNudge: [-2.8, 1.6, 0],
    zh: {
      name: '机械转盘与过片扳手',
      subsystem: '顶盖操控组',
      material: '滚花不锈钢拨盘 + 单次过片卷片臂',
      summary: '无需电池即可全机械操作：右肩含快门速度盘、快门线螺孔释放钮与 120° 过片扳手；左肩为折叠倒片曲柄与 ASA 转盘。',
    },
    en: {
      name: 'Mechanical Dials & Wind Lever',
      subsystem: 'Upper Controls',
      material: 'Knurled Stainless Dials + Advance Crank',
      summary: 'Includes engraved shutter speed dial, threaded plunger, ergonomic advance lever, and angled rewind crank.',
    },
  },
  {
    id: 'mount',
    step: '10',
    nodeName: 'CAM_LensMount',
    explodeOffset: [0, 0, 4.2],
    focusOffset: [0, -0.35, 1.7],
    labelNudge: [2.8, -2.5, 0],
    zh: {
      name: '不锈钢卡口与联动拨杆',
      subsystem: '镜身接口',
      material: '高强度硬化不锈钢 + 四点精密固定螺钉',
      summary: '保证半个世纪以上千百次换镜依然零间隙法兰焦距精度，内部拨杆将机身快门瞬间耦合至镜头光圈收缩机构。',
    },
    en: {
      name: 'Stainless Bayonet Flange',
      subsystem: 'Lens Interface',
      material: 'Hardened Stainless Steel + Brass Coupler',
      summary: 'Maintains exact flange focal distance with crimson alignment dot and mechanical stop-down coupling arm.',
    },
  },
  {
    id: 'aperture',
    step: '11',
    nodeName: 'CAM_Aperture',
    explodeOffset: [0, 0, 7.2],
    focusOffset: [0, -0.35, 2.6],
    labelNudge: [-2.8, 2.8, 0],
    zh: {
      name: '黄铜螺旋镜筒与十片光圈',
      subsystem: '光圈调焦机构',
      material: '自润滑精雕黄铜双螺旋 + 哑光发黑钢片',
      summary: '由黄铜双导程螺旋推动流畅微阻尼对焦；十片式环形虹膜叶片可在 f/1.4 至 f/16 间连续围出接近正圆的高光散景焦外。',
    },
    en: {
      name: 'Brass Helicoid & 10-Blade Iris',
      subsystem: 'Diaphragm Unit',
      material: 'Machined Double-Helicoid Brass + Blued Blades',
      summary: 'Silky brass helicoid drives focus travel while 10 overlapping blades smoothly shape f/1.4–f/16 apertures.',
    },
  },
  {
    id: 'optics',
    step: '12',
    nodeName: 'CAM_Optics',
    explodeOffset: [0, 0, 10.4],
    focusOffset: [0, -0.35, 3.2],
    labelNudge: [2.4, -2.8, 2.4],
    zh: {
      name: '50mm f/1.4 镀膜光学镜片组',
      subsystem: '核心光学组',
      material: '稀土镧系光学玻璃 + 绿/紫/琥珀多层增透膜',
      summary: '经典对称双高斯结构：五枚曲面光学镜片在炸开状态下沿光轴独立展开，呈现柔和眩光抑制与锐利中心解析力。',
    },
    en: {
      name: '50mm f/1.4 Coated Glass Elements',
      subsystem: 'Optical Formula',
      material: 'Lanthanum Crown/Flint Glass + Multi-Coating',
      summary: 'Classic double-Gaussian 5-element optical array fan-expanding along the optical axis with emerald and magenta coatings.',
    },
  },
  {
    id: 'barrel',
    step: '13',
    nodeName: 'CAM_LensBarrel',
    explodeOffset: [0, 0, 18.2],
    focusOffset: [0, -0.35, 3.3],
    labelNudge: [-2.2, 2.8, 0],
    zh: {
      name: '滚花刻度外镜筒',
      subsystem: '镜筒外壳',
      material: '阳极氧化硬质黑铝 + 阴刻填漆标尺',
      summary: '立体菱纹滚花对焦环手感扎实，镜身上清晰镌刻超焦距红白景深尺、光圈档位环与对焦拨耳。',
    },
    en: {
      name: 'Knurled Focus & Aperture Barrel',
      subsystem: 'Lens Housing',
      material: 'Anodized Aluminum + Engraved Scales',
      summary: 'Precision knurled focus grip with engraved aperture f-stop ticks, DOF index bar, and chrome focus tab.',
    },
  },
  {
    id: 'hood',
    step: '14',
    nodeName: 'CAM_LensHood',
    explodeOffset: [0, 0, 21.6],
    focusOffset: [0, -0.35, 5.4],
    labelNudge: [2.2, -2.4, 0],
    zh: {
      name: '复古镂空金属遮光罩',
      subsystem: '前端遮光护环',
      material: '哑光黑氧化铝遮光罩 + 镀铬 UV 滤镜框',
      summary: '阻挡斜射杂散光进入大口径前镜片，同时物理防护前组精密镀膜免受磕碰与指纹侵蚀。',
    },
    en: {
      name: 'Vented Metal Hood & Filter Rim',
      subsystem: 'Front Shield',
      material: 'Matte Black Aluminum Hood + Chrome Rim',
      summary: 'Blocks stray off-axis flare while protecting the coated front meniscus with a slotted retro bayonet hood.',
    },
  },
]

export const FILM_CAMERA_PRESETS: FilmCameraPreset[] = [
  {
    id: 'exploded',
    shortcut: '1',
    label: '全维爆炸图',
    labelEn: 'Full Exploded',
    description: '经典 3/4 轴测视角全景呈现 14 大机械总成与同轴展开镜头镜片',
    descriptionEn: 'Hero 3/4 isometric view spanning all 14 assemblies and fanned lens elements',
    position: [48, 22, 52],
    target: [5.5, 2.5, 4.5],
  },
  {
    id: 'optics',
    shortcut: '2',
    label: '光学与光圈',
    labelEn: 'Optics & Iris',
    description: '微距特写五枚多层镀膜镜片、十片虹膜光圈叶片与黄铜对焦螺旋',
    descriptionEn: 'Close inspection of the 5 multi-coated elements, 10-blade iris, and brass helicoid',
    position: [15.5, 4.2, 22.0],
    target: [0, -0.3, 12.0],
  },
  {
    id: 'pentaprism',
    shortcut: '3',
    label: '五棱镜与快门',
    labelEn: 'Prism & Shutter',
    description: '俯瞰光学五棱镜、毛玻璃对焦屏、45° 反光镜与机械快门齿轮组',
    descriptionEn: 'Elevated cut looking through the pentaprism, reflex mirror, and titanium shutter',
    position: [-19.5, 16.5, 11.0],
    target: [0.4, 5.4, -0.5],
  },
  {
    id: 'filmback',
    shortcut: '4',
    label: '胶卷与压片盖',
    labelEn: '35mm Film & Back',
    description: '绕到机身斜后方端详 35mm 胶卷暗盒、穿孔片基、齿孔轴与弹簧压片板',
    descriptionEn: '3/4 rear angle highlighting the 35mm cassette, sprockets, and pressure plate',
    position: [-21.0, 9.5, -24.5],
    target: [0, 0.2, -5.2],
  },
  {
    id: 'portrait',
    shortcut: '5',
    label: '正面经典构图',
    labelEn: 'Front Portrait',
    description: '正向居中欣赏经典机械机身比例、顶盖拨盘与大口径镜头',
    descriptionEn: 'Balanced front hero silhouette showcasing proportions, top dials, and fast glass',
    position: [8.8, 5.4, 31.5],
    target: [3.2, 1.2, 2.0],
  },
]

export const STUDIO_THEMES: Record<
  FilmStudioTheme,
  {
    labelZh: string
    labelEn: string
    bgTop: string
    bgBottom: string
    glowColor: string
    keyColor: string
    keyIntensity: number
    fillColor: string
    fillIntensity: number
    rimColor: string
    rimIntensity: number
    floorColor: string
    lineColor: string
  }
> = {
  gallery: {
    labelZh: '博物馆暖光',
    labelEn: 'Gallery Warm',
    bgTop: '#242129',
    bgBottom: '#100e14',
    glowColor: '#453528',
    keyColor: '#fff1db',
    keyIntensity: 3.1,
    fillColor: '#9ecbff',
    fillIntensity: 1.35,
    rimColor: '#fbbf24',
    rimIntensity: 2.3,
    floorColor: '#1a161c',
    lineColor: '#fbbf24',
  },
  daylight: {
    labelZh: '工业白棚',
    labelEn: 'Clean Studio',
    bgTop: '#334155',
    bgBottom: '#162032',
    glowColor: '#475569',
    keyColor: '#ffffff',
    keyIntensity: 3.4,
    fillColor: '#bae6fd',
    fillIntensity: 1.65,
    rimColor: '#e0f2fe',
    rimIntensity: 2.1,
    floorColor: '#222e42',
    lineColor: '#38bdf8',
  },
  darkroom: {
    labelZh: '暗房红蓝',
    labelEn: 'Darkroom Neon',
    bgTop: '#221329',
    bgBottom: '#0b0a17',
    glowColor: '#42182d',
    keyColor: '#fecdd3',
    keyIntensity: 2.8,
    fillColor: '#60a5fa',
    fillIntensity: 1.55,
    rimColor: '#fb7185',
    rimIntensity: 2.6,
    floorColor: '#140f1d',
    lineColor: '#fb7185',
  },
}

export const APERTURE_STOPS = [1.4, 2, 2.8, 4, 5.6, 8, 11, 16] as const
