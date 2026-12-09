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
 * Candy 3D 首页作品目录配置（纯体验向双语描述，不暴露底层技术实现细节）
 */
export const SCENE_SHOWCASE_ITEMS: SceneShowcaseItem[] = [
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
          '置身跨越海湾的红色钢铁巨构之中，仰望 Art Deco 阶梯桥塔与悬索主缆，看六车道车流穿梭桥面、货轮帆影破浪前行，远眺城市灯火与漫过海峡的流动海雾。',
        highlights: [
          '从晨曦到璀璨夜色，自由拨动时间与海雾浓度',
          '桥面车流、航船白沫尾迹与远处都市天际线交相辉映',
          '5 大电影感经典机位一键飞越，支持镜头距离无级调节',
        ],
        experienceTags: ['昼夜变换', '海雾模拟', '动态车流与航船'],
      },
      en: {
        title: 'Golden Gate Bridge',
        subtitle: 'Living Landmark Across San Francisco Bay',
        tag: 'Monumental Span × Coastal Life',
        description:
          'Soar around the iconic International Orange towers and sweeping suspension cables. Watch six-lane traffic cross the deck, ships carve glowing wakes beneath the span, and coastal fog drift toward the city skyline.',
        highlights: [
          'Dial seamlessly from golden sunrise to illuminated midnight',
          'Live bridge traffic, sailing vessels, and glowing city towers',
          '5 curated cinematic viewpoints with smooth camera distance control',
        ],
        experienceTags: ['Day & Night', 'Coastal Fog', 'Live Traffic & Ships'],
      },
    },
  },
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
          '踏上一场横跨八大行星与卫星家族的深空之旅。近距离端详地球昼夜交界线上的城市灯火与云层大气、土星环细腻的环缝层次，以及月球表面凹凸起伏的环形山。',
        highlights: [
          '点击天体或通过目录/上下颗切换，镜头平滑跟拍且随时可拖动接管',
          '受光面、晨昏线、极区、夜侧与细节 5 种专属天文视角',
          '内置详尽天体档案、观察重点与权威资料出处，附比例调整说明',
        ],
        experienceTags: ['行星与卫星漫游', '昼夜云层大气', '5 大观测视角'],
      },
      en: {
        title: 'Interactive Solar System',
        subtitle: 'Sun, Eight Planets & Iconic Moons',
        tag: 'Cosmic Atlas × Live Tracking',
        description:
          'Journey across the Sun, all eight planets, and their moons. Admire Earth’s glowing city lights along the twilight terminator, Saturn’s shimmering multi-band rings, and the Moon’s cratered relief up close.',
        highlights: [
          'Click any celestial body or browse the catalog for smooth live tracking',
          'Dedicated Dayside, Terminator, Polar, Nightside & Detail camera angles',
          'Rich planetary guide with observation highlights, sources & scale notes',
        ],
        experienceTags: ['Planets & Moons', 'Twilight & Rings', '5 Astro Angles'],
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
