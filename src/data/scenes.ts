import type { Locale } from '@/i18n/messages'

export interface SceneShowcaseLocaleContent {
  title: string
  subtitle: string
  tag: string
  description: string
  highlights: string[]
  experienceTags: string[]
}

export interface SceneShowcaseItem {
  id: string
  route: string
  status: 'live' | 'coming'
  accentFrom: string
  accentTo: string
  content: Record<Locale, SceneShowcaseLocaleContent>
}

/**
 * Candy 3D 首页作品目录配置（交互太阳系位列第一，纯体验向双语描述）
 */
export const SCENE_SHOWCASE_ITEMS: SceneShowcaseItem[] = [
  {
    id: 'solar-system',
    route: '/solar-system',
    status: 'live',
    accentFrom: '#38bdf8',
    accentTo: '#a855f7',
    content: {
      zh: {
        title: '交互太阳系 · Solar System',
        subtitle: '太阳、八大行星与卫星天体仪',
        tag: '宇宙漫游 × 天文探索',
        description:
          '踏上一场横跨八大行星、小行星带与卫星家族的深空之旅。近距离端详地球昼夜交界线上的城市灯火与云层大气、土星环细腻的环缝层次，以及月球表面凹凸起伏的环形山。',
        highlights: [
          '点击天体或通过目录/上下颗切换，镜头平滑跟拍且随时可拖动接管',
          '受光面、晨昏线、极区、夜侧与细节 5 种专属天文视角',
          '内置详尽天体档案、观察重点与权威资料出处，附比例调整说明',
        ],
        experienceTags: ['行星与卫星漫游', '昼夜云层大气', '主小行星带'],
      },
      en: {
        title: 'Interactive Solar System',
        subtitle: 'Sun, Eight Planets, Asteroid Belt & Moons',
        tag: 'Cosmic Atlas × Live Tracking',
        description:
          'Journey across the Sun, all eight planets, the Main Asteroid Belt, and their moons. Admire Earth’s glowing city lights along the twilight terminator, Saturn’s shimmering multi-band rings, and the Moon’s cratered relief up close.',
        highlights: [
          'Click any celestial body or browse the catalog for smooth live tracking',
          'Dedicated Dayside, Terminator, Polar, Nightside & Detail camera angles',
          'Rich planetary guide with observation highlights, sources & scale notes',
        ],
        experienceTags: ['Planets & Moons', 'Twilight & Rings', 'Asteroid Belt'],
      },
    },
  },
  {
    id: 'film-camera',
    route: '/film-camera',
    status: 'live',
    accentFrom: '#f59e0b',
    accentTo: '#ef4444',
    content: {
      zh: {
        title: '复古机械胶片相机 · Candy M-35',
        subtitle: '14 组精密结构实时正交爆炸图拆解',
        tag: '经典机械 × 精密拆解',
        description:
          '将 1960 年代全机械 35mm 单反胶片相机一分为十四：从压铸铝合金骨架、钛合金纵走快门、黄铜螺旋对焦筒、五枚镀膜高斯镜片到十片虹膜光圈，指尖滑出机械摄影黄金时代。',
        highlights: [
          '支持 0% 合拢到 100% 全维爆炸图无级拆解，五枚光学镜片同步同轴扇开',
          '点击按动快门体验 45° 反光镜上翻、帘幕开闭与过片扳手联动',
          '实时开合 f/1.4-f/16 光圈叶片，支持银黑/露铜涂装、3 套影棚光影及零件点选',
        ],
        experienceTags: ['14 组机械爆炸图', '动态快门与光圈', '银黑/露铜双涂装'],
      },
      en: {
        title: 'Vintage 35mm Film Camera',
        subtitle: '14-Assembly Mechanical Exploded Cutaway',
        tag: 'Precision Craft × Exploded View',
        description:
          'Deconstruct a 1960s all-mechanical 35mm SLR into 14 orthogonal assemblies: die-cast alloy chassis, titanium shutter curtains, brass double-helicoid, five multi-coated glass elements, and a live 10-blade iris.',
        highlights: [
          'Stepless 0%–100% exploded separation with coaxial 50mm f/1.4 optical element spread',
          'Fire the mechanical shutter to cycle the reflex mirror, curtain slats, and advance lever',
          'Dial live f/1.4–f/16 iris blades, toggle silver chrome vs. black brass, & click any part',
        ],
        experienceTags: ['14-Part Exploded', 'Live Shutter & Iris', 'Chrome & Black Paint'],
      },
    },
  },
  {
    id: 'shadow-sculpture',
    route: '/shadow-sculpture',
    status: 'live',
    accentFrom: '#f59e0b',
    accentTo: '#38bdf8',
    content: {
      zh: {
        title: '废金属光影雕塑 · Shadow Art',
        subtitle: '双聚光灯实时投射动物剪影奇观',
        tag: '废铁堆叠 × 光学错觉艺术',
        description:
          '乍看之下只是一堆锈蚀铁皮、青铜绿锈、齿轮碎片与弯折钢筋焊成的废金属堆；当两盏聚光灯亮起并旋转雕塑角度，两面展墙上竟同步幻化出森林雄鹿、漫步巨象与翱翔雄鹰的完整剪影。',
        highlights: [
          '两盏独立色温与亮度可调的舞台聚光灯，配空气微尘体积光束',
          '旋转金属水平转台与俯仰摇篮，在混乱废铁与三种动物剪影间瞬息转换',
          '内置微距观察视角与四幕全自动巡礼演示，零距离揭秘空间投影奥秘',
        ],
        experienceTags: ['双光源实时投影', '雄鹿/巨象/雄鹰', '废铁视觉幻术'],
      },
      en: {
        title: 'Scrap Metal Shadow Sculpture',
        subtitle: 'Dual-Lamp Anamorphic Animal Silhouettes',
        tag: 'Found-Metal Art × Optical Illusion',
        description:
          'Up close it reads as chaotic rusted plates, verdigris copper, broken gears, and bent rebar—yet under two museum spotlights, rotating the sculpture morphs wall shadows into a Noble Stag, Striding Elephant, and Soaring Eagle.',
        highlights: [
          'Two independent studio spotlights with adjustable intensity, warmth, and volumetric beams',
          'Dial horizontal yaw (0°–360°) and gimbal pitch (0°–90°) to snap shadows out of scrap chaos',
          'Includes scrap-metal macro view and automated 4-act gallery showcase demo',
        ],
        experienceTags: ['Dual Spotlights', 'Stag / Elephant / Eagle', 'Optical Scrap Illusion'],
      },
    },
  },
  {
    id: 'huajiang-bridge',
    route: '/huajiang-bridge',
    status: 'live',
    accentFrom: '#10b981',
    accentTo: '#0ea5e9',
    content: {
      zh: {
        title: '花江峡谷大桥 · Huajiang Canyon',
        subtitle: '625 米云海高空钢桁梁悬索桥',
        tag: '大国重器 × 喀斯特深谷',
        description:
          '飞跃贵州北盘江“地球裂缝”，从云海涌动的深谷仰望 1420 米主跨悬索桥、300 米跨度世界最高人造水幕瀑布、207 米外挂玻璃电梯与山体隧道锚碇。',
        highlights: [
          '还原 625m 垂直高差、300m 跨度高空人造水幕瀑布与夜间光影水幕秀',
          '支持调节昼夜光照、峡谷流动云海浓度、高速车流、瀑布与塔身泛光',
          '5 大沉浸机位穿行云端与谷底，远景依然看清主缆吊索与桁架结构',
        ],
        experienceTags: ['625m 高空水幕瀑布', '玻璃观光电梯', '峡谷云海车流'],
      },
      en: {
        title: 'Huajiang Grand Canyon Bridge',
        subtitle: '625m-High Karst Gorge Suspension Bridge',
        tag: 'Engineering Marvel × Sky Waterfall',
        description:
          'Cross Guizhou’s dramatic Beipanjiang gorge 625 meters above the emerald river. Admire the 1,420m steel truss span, 300m-wide aerial water-curtain waterfall, 207m glass elevator, and cliff tunnel anchorages.',
        highlights: [
          'Features the 300m high-altitude water-curtain waterfall & illuminated night show',
          'Control time of day, canyon cloud sea, traffic, waterfall & tower floodlights',
          '5 cinematic angles with crisp far-view cable, suspender & truss clarity',
        ],
        experienceTags: ['625m Sky Waterfall', 'Glass Sky Lift', 'Karst Cloud Sea'],
      },
    },
  },
  {
    id: 'golden-gate',
    route: '/golden-gate',
    status: 'live',
    accentFrom: '#ff5e4d',
    accentTo: '#fb923c',
    content: {
      zh: {
        title: '金门大桥 · Golden Gate',
        subtitle: '旧金山海峡实时动态奇观',
        tag: '建筑奇观 × 海湾生态',
        description:
          '置身跨越海湾的红色钢铁巨构之中，仰望 Art Deco 阶梯桥塔与悬索主缆，看六车道车流穿梭桥面、货轮渡轮破浪前行，远眺城市灯火、海峡灯塔与漫过海湾的流动海雾。',
        highlights: [
          '从晨曦到璀璨夜色，自由调节时间、海雾浓度、风浪与塔身亮灯',
          '桥面车流、航船白沫尾迹、海鸥盘旋与远处都市天际线交相辉映',
          '5 大电影感经典机位一键飞越，支持镜头距离无级调节',
        ],
        experienceTags: ['昼夜与风浪', '海雾与亮灯', '车流航船生态'],
      },
      en: {
        title: 'Golden Gate Bridge',
        subtitle: 'Living Landmark Across San Francisco Bay',
        tag: 'Monumental Span × Coastal Life',
        description:
          'Soar around the iconic International Orange towers and sweeping suspension cables. Watch six-lane traffic cross the deck, ships and ferries carve wakes beneath the span, and coastal fog drift past the distant skyline.',
        highlights: [
          'Dial sunrise to midnight with fog, ocean swell, and tower floodlights',
          'Live bridge traffic, sailing vessels, circling gulls, and glowing city towers',
          '5 curated cinematic viewpoints with smooth camera distance control',
        ],
        experienceTags: ['Day, Fog & Swell', 'Tower Lights', 'Traffic & Vessels'],
      },
    },
  },
  {
    id: 'lujiazui',
    route: '/lujiazui',
    status: 'live',
    accentFrom: '#38bdf8',
    accentTo: '#ec4899',
    content: {
      zh: {
        title: '上海陆家嘴建筑群 · Lujiazui',
        subtitle: '浦江天际线与超高层地标群',
        tag: '都市地标 × 浦江光影',
        description:
          '横跨黄浦江两岸，近观东方明珠、上海中心（632m）、环球金融中心与金茂大厦组成的天际线奇观，欣赏江面霓虹游船往来与全城璀璨灯光秀。',
        highlights: [
          '精细还原陆家嘴“三件套”、东方明珠多球体与明珠环高架天桥',
          '自由切换晨曦、晴昼、蓝调与霓虹夜色，远景轮廓依然清晰锐利',
          '内置外滩远眺、三件套仰望、浦江游船等 5 大摄影机位预设',
        ],
        experienceTags: ['昼夜灯光秀', '超高层地标群', '浦江游船倒影'],
      },
      en: {
        title: 'Shanghai Lujiazui Skyline',
        subtitle: 'Pudong Supertall Financial District',
        tag: 'Urban Skyline × River Lights',
        description:
          'Gaze across the Huangpu River toward the Oriental Pearl Tower, Shanghai Tower (632m), SWFC, and Jin Mao Tower, complete with river cruise boats, Bund heritage silhouettes, and a vivid night light show.',
        highlights: [
          'Faithful Lujiazui supertall trio, Oriental Pearl spheres, and Mingzhu Ring',
          'Switch seamlessly across Dawn, Noon, Blue Hour, and Night Light Show',
          '5 curated viewpoints plus smooth distance zoom with sharp far-view legibility',
        ],
        experienceTags: ['Night Light Show', 'Supertall Trio', 'River Cruises'],
      },
    },
  },
  {
    id: 'cyber-atelier',
    route: '',
    status: 'coming',
    accentFrom: '#f472b6',
    accentTo: '#c084fc',
    content: {
      zh: {
        title: '更多立体奇境 · Coming Soon',
        subtitle: '下一代可探索 3D 展品筹备中',
        tag: '未来展季 · 敬请期待',
        description:
          'Candy 3D 展馆还在不断生长。未来我们将带来可层层拆解的精密机械腕表、幽蓝深海潜航世界以及光影流转的东方古建飞檐。',
        highlights: ['可交互结构拆解探索', '沉浸式环境氛围切换', '更多跨时空数字地标'],
        experienceTags: ['即将上线', '持续更新', '立体互动'],
      },
      en: {
        title: 'More Worlds Ahead',
        subtitle: 'Upcoming Interactive 3D Experiences',
        tag: 'Next Collection · In Progress',
        description:
          'The Candy 3D gallery keeps expanding. Upcoming interactive destinations will invite you inside intricate mechanical timepieces, bioluminescent ocean trenches, and timeless architectural wonders.',
        highlights: [
          'Interactive layer-by-layer exploration',
          'Mood & lighting atmosphere presets',
          'New landmarks & scientific wonders',
        ],
        experienceTags: ['Coming Soon', 'New Worlds', 'Interactive Art'],
      },
    },
  },
]
