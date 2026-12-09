export type CelestialCategory = 'star' | 'planet' | 'moon'

export type SolarViewMode = 'dayside' | 'terminator' | 'polar' | 'nightside' | 'detail'

export interface SolarViewModeOption {
  id: SolarViewMode
  label: string
  shortcut: string
  hint: string
}

export interface CelestialBodyData {
  id: string
  name: string
  enName: string
  category: CelestialCategory
  parentId?: string
  textureKey: string
  color: string
  /** 展示半径（非真实比例，经视觉可读性缩放） */
  displayRadius: number
  /** 展示轨道半径（相对太阳或所属行星中心） */
  orbitRadius: number
  /** 轨道倾角（度） */
  orbitInclinationDeg: number
  /** 轨道初始相位（弧度） */
  initialAngle: number
  /** 公转角速度（展示速率，rad/s @ 1x） */
  orbitSpeed: number
  /** 自转角速度（负值表示逆向自转，如金星） */
  rotationSpeed: number
  /** 自转轴倾角（度） */
  axialTiltDeg: number
  /** 是否有行星环 */
  hasRings?: boolean
  ringInnerScale?: number
  ringOuterScale?: number
  ringTiltOnly?: boolean
  /** 真实物理参考数据（来自 NASA / JPL / IAU） */
  stats: {
    diameter: string
    distance: string
    orbitalPeriod: string
    rotationPeriod: string
    axialTilt: string
    temperature: string
    moonsCount?: string
  }
  description: string
  observationFocus: string[]
  sources: string[]
}

/**
 * 5 大天文观测机位模式
 */
export const SOLAR_VIEW_MODES: SolarViewModeOption[] = [
  { id: 'dayside', label: '受光面', shortcut: '1', hint: '正对恒星光照方向，观察日照半球地貌与反照率' },
  { id: 'terminator', label: '晨昏线', shortcut: '2', hint: '沿昼夜交界线斜射视角，凸显陨石坑立体阴影与地球城市灯光' },
  { id: 'polar', label: '极区', shortcut: '3', hint: '垂直极轴俯瞰，观察自转轴倾角、极地冰盖与行星环全景' },
  { id: 'nightside', label: '夜侧', shortcut: '4', hint: '从背光面回望，观察地球夜光、大气散射边缘与环系透光' },
  { id: 'detail', label: '细节机位', shortcut: '5', hint: '贴近表面掠射特写，洞察大红斑、卡西尼缝与月面细节' },
]

/**
 * 太阳、八大行星及代表性卫星完整数据目录
 * 说明：为保证交互探索中所有天体同时清晰可见，展示半径与轨道间距采用了非线性压缩缩放。
 */
export const CELESTIAL_BODIES: CelestialBodyData[] = [
  {
    id: 'sun',
    name: '太阳',
    enName: 'Sun',
    category: 'star',
    textureKey: 'Sun',
    color: '#ff9d2e',
    displayRadius: 11.5,
    orbitRadius: 0,
    orbitInclinationDeg: 0,
    initialAngle: 0,
    orbitSpeed: 0,
    rotationSpeed: 0.16,
    axialTiltDeg: 7.25,
    stats: {
      diameter: '1,392,700 km（地球的 109 倍）',
      distance: '太阳系质心（0 AU）',
      orbitalPeriod: '约 2.25 亿年（绕银河系中心）',
      rotationPeriod: '25.05 天（赤道）/ 34.4 天（两极）',
      axialTilt: '7.25°（相对黄道面）',
      temperature: '5,772 K（光球层有效温度）',
      moonsCount: '8 颗主要行星',
    },
    description:
      '太阳是太阳系中心的 G2V 型黄矮星，占据了太阳系总质量的 99.86%。其核心每秒将约 6 亿吨氢聚变为氦，释放出驱动行星气候与生命的光热辐射。',
    observationFocus: [
      '光球表面对流米粒组织与暗色太阳黑子活动区',
      '日冕等离子体边缘辉光及向全太阳系投射的径向光照',
    ],
    sources: ['NASA Solar System Exploration · Sun', 'IAU Working Group on Cartographic Coordinates'],
  },
  {
    id: 'mercury',
    name: '水星',
    enName: 'Mercury',
    category: 'planet',
    textureKey: 'Mercury',
    color: '#a8a29e',
    displayRadius: 1.35,
    orbitRadius: 21,
    orbitInclinationDeg: 7.0,
    initialAngle: 0.6,
    orbitSpeed: 0.42,
    rotationSpeed: 0.08,
    axialTiltDeg: 0.03,
    stats: {
      diameter: '4,879 km',
      distance: '0.387 AU（5,790 万 km）',
      orbitalPeriod: '87.97 地球日',
      rotationPeriod: '58.65 地球日（3:2 自旋轨道共振）',
      axialTilt: '0.034°',
      temperature: '-180°C ~ +430°C',
      moonsCount: '0 颗',
    },
    description:
      '距离太阳最近且体积最小的类地行星。由于几乎没有大气层保温，水星表面遍布古老撞击坑与皱脊，昼夜温差超过 600°C。',
    observationFocus: [
      '切换「晨昏线」机位可清晰分辨布满玄武岩表面的多层环形山阴影',
      '极小（0.03°）的自转轴倾角使水星几乎垂直黄道面公转',
    ],
    sources: ['NASA MESSENGER Mission Fact Sheet', 'JPL Horizons Ephemeris'],
  },
  {
    id: 'venus',
    name: '金星',
    enName: 'Venus',
    category: 'planet',
    textureKey: 'Venus',
    color: '#eab308',
    displayRadius: 2.15,
    orbitRadius: 31,
    orbitInclinationDeg: 3.39,
    initialAngle: 1.9,
    orbitSpeed: 0.30,
    rotationSpeed: -0.05,
    axialTiltDeg: 177.36,
    stats: {
      diameter: '12,104 km',
      distance: '0.723 AU（1.082 亿 km）',
      orbitalPeriod: '224.7 地球日',
      rotationPeriod: '-243.02 地球日（逆向自转）',
      axialTilt: '177.36°（自转倒置）',
      temperature: '约 +464°C（温室效应）',
      moonsCount: '0 颗',
    },
    description:
      '大小与质量最接近地球的“姊妹星”，却拥有极浓密的二氧化碳大气与硫酸云层，产生失控温室效应使其成为太阳系最炽热的行星。',
    observationFocus: [
      '注意金星独特的顺时针逆向自转（自转轴倾角 177.4°）',
      '浓密淡金琥珀色超级旋转云带包裹行星全貌',
    ],
    sources: ['NASA Venus Overview', 'ESA Venus Express Science Archive'],
  },
  {
    id: 'earth',
    name: '地球',
    enName: 'Earth',
    category: 'planet',
    textureKey: 'EarthDay',
    color: '#38bdf8',
    displayRadius: 2.45,
    orbitRadius: 45,
    orbitInclinationDeg: 0.0,
    initialAngle: 3.35,
    orbitSpeed: 0.22,
    rotationSpeed: 0.68,
    axialTiltDeg: 23.44,
    stats: {
      diameter: '12,742 km',
      distance: '1.000 AU（1.496 亿 km）',
      orbitalPeriod: '365.256 日（1 回归年）',
      rotationPeriod: '23 小时 56 分 4 秒',
      axialTilt: '23.44°',
      temperature: '平均 +15°C',
      moonsCount: '1 颗天然卫星（月球）',
    },
    description:
      '太阳系已知唯一孕育生命与液态海洋的行星。23.44° 的黄赤交角带来四季更替，氮氧大气与地磁场守护着蓝色家园。',
    observationFocus: [
      '切换「晨昏线」或「夜侧」机位，欣赏背光面闪烁的都市灯光与暖橙色晨昏散射带',
      '观察独立漂浮的气旋云层与表面外围蔚蓝色的瑞利大气散射光晕',
    ],
    sources: ['NASA Earth Observatory · Blue Marble & Black Marble', 'JPL Planetary Fact Sheet'],
  },
  {
    id: 'moon',
    name: '月球',
    enName: 'Moon',
    category: 'moon',
    parentId: 'earth',
    textureKey: 'Moon',
    color: '#d4d4d8',
    displayRadius: 0.72,
    orbitRadius: 5.5,
    orbitInclinationDeg: 5.14,
    initialAngle: 0.9,
    orbitSpeed: 1.45,
    rotationSpeed: 1.45,
    axialTiltDeg: 6.68,
    stats: {
      diameter: '3,474 km',
      distance: '距地球 384,400 km',
      orbitalPeriod: '27.32 地球日（潮汐锁定）',
      rotationPeriod: '27.32 地球日（同步自转）',
      axialTilt: '6.68°（相对月球轨道面）',
      temperature: '-173°C ~ +127°C',
    },
    description:
      '地球唯一的天然卫星。因潮汐锁定永远以同一面朝向地球，月表由暗色玄武岩质“月海”与密布环形山的明亮高地构成。',
    observationFocus: [
      '使用「晨昏线」和「细节机位」观察月海平原与环形山坑壁的凹凸立体质感',
      '观察月球与地球之间的同步绕转与倾斜 5.14° 的白道面',
    ],
    sources: ['NASA Lunar Reconnaissance Orbiter (LRO)', 'USGS Astrogeology Science Center'],
  },
  {
    id: 'mars',
    name: '火星',
    enName: 'Mars',
    category: 'planet',
    textureKey: 'Mars',
    color: '#ef4444',
    displayRadius: 1.75,
    orbitRadius: 62,
    orbitInclinationDeg: 1.85,
    initialAngle: 4.5,
    orbitSpeed: 0.16,
    rotationSpeed: 0.65,
    axialTiltDeg: 25.19,
    stats: {
      diameter: '6,779 km',
      distance: '1.524 AU（2.279 亿 km）',
      orbitalPeriod: '686.98 地球日',
      rotationPeriod: '24 小时 37 分 22 秒',
      axialTilt: '25.19°',
      temperature: '平均 -63°C',
      moonsCount: '2 颗（火卫一、火卫二）',
    },
    description:
      '因表土富含氧化铁而呈现赤红光泽的“红色星球”，拥有太阳系最高的奥林帕斯山与最深广的水手号峡谷，以及南北两极干冰冠。',
    observationFocus: [
      '切换「极区」机位查看火星南北极地白色水冰与干冰冠',
      '观察围绕火星高速低轨飞行的不规则小卫星火卫一与火卫二',
    ],
    sources: ['NASA Mars Exploration Program', 'Mars Reconnaissance Orbiter'],
  },
  {
    id: 'phobos',
    name: '火卫一',
    enName: 'Phobos',
    category: 'moon',
    parentId: 'mars',
    textureKey: 'Mercury',
    color: '#a89f91',
    displayRadius: 0.34,
    orbitRadius: 3.2,
    orbitInclinationDeg: 1.1,
    initialAngle: 0.4,
    orbitSpeed: 2.8,
    rotationSpeed: 2.8,
    axialTiltDeg: 0,
    stats: {
      diameter: '22.2 km（不规则椭球）',
      distance: '距火星中心 9,376 km',
      orbitalPeriod: '7 小时 39 分（快于火星自转）',
      rotationPeriod: '7 小时 39 分（潮汐锁定）',
      axialTilt: '0°',
      temperature: '-40°C（向阳面）',
    },
    description:
      '火星两颗卫星中较大且轨道极低的一颗，公转周期仅 7 小时 39 分，甚至比火星自转还快，在火星表面看它是“西升东落”。',
    observationFocus: ['贴近火星的极速公转轨道与暗灰色碳质岩石表层'],
    sources: ['NASA Mars Moons Fact Sheet'],
  },
  {
    id: 'deimos',
    name: '火卫二',
    enName: 'Deimos',
    category: 'moon',
    parentId: 'mars',
    textureKey: 'Moon',
    color: '#b8b2a6',
    displayRadius: 0.26,
    orbitRadius: 4.5,
    orbitInclinationDeg: 1.8,
    initialAngle: 2.9,
    orbitSpeed: 1.5,
    rotationSpeed: 1.5,
    axialTiltDeg: 0,
    stats: {
      diameter: '12.4 km',
      distance: '距火星中心 23,463 km',
      orbitalPeriod: '30 小时 18 分',
      rotationPeriod: '30 小时 18 分',
      axialTilt: '0°',
      temperature: '约 -40°C',
    },
    description:
      '太阳系已知最小的行星天然卫星之一，外形小巧圆润，表面覆盖着厚厚的风化层尘埃。',
    observationFocus: ['与内侧火卫一形成速度反差的外层小卫星轨道'],
    sources: ['NASA Mars Moons Fact Sheet'],
  },
  {
    id: 'jupiter',
    name: '木星',
    enName: 'Jupiter',
    category: 'planet',
    textureKey: 'Jupiter',
    color: '#f59e0b',
    displayRadius: 5.4,
    orbitRadius: 88,
    orbitInclinationDeg: 1.31,
    initialAngle: 0.25,
    orbitSpeed: 0.09,
    rotationSpeed: 1.45,
    axialTiltDeg: 3.13,
    stats: {
      diameter: '139,820 km（地球的 11 倍）',
      distance: '5.204 AU（7.785 亿 km）',
      orbitalPeriod: '11.86 地球年',
      rotationPeriod: '9 小时 55 分（八大行星最快）',
      axialTilt: '3.13°',
      temperature: '-110°C（1 bar 云顶）',
      moonsCount: '95 颗（含伽利略四大卫星）',
    },
    description:
      '太阳系质量与体积最大的气态巨行星，质量是其余七大行星总和的 2.5 倍。极快自转拉出绚丽的纬向氨冰云带与持续数百年的“大红斑”反气旋风暴。',
    observationFocus: [
      '使用「细节机位」追踪南纬标志性的深红椭圆大红斑与高动态条纹自转',
      '观察木卫一、木卫二、木卫三、木卫四构成的经典“迷你太阳系”',
    ],
    sources: ['NASA Juno Mission · Jupiter', 'JPL Solar System Dynamics'],
  },
  {
    id: 'io',
    name: '木卫一 (Io)',
    enName: 'Io',
    category: 'moon',
    parentId: 'jupiter',
    textureKey: 'Venus',
    color: '#facc15',
    displayRadius: 0.62,
    orbitRadius: 8.2,
    orbitInclinationDeg: 0.05,
    initialAngle: 0.5,
    orbitSpeed: 1.9,
    rotationSpeed: 1.9,
    axialTiltDeg: 0,
    stats: {
      diameter: '3,643 km',
      distance: '距木星中心 421,700 km',
      orbitalPeriod: '1.769 地球日',
      rotationPeriod: '1.769 地球日（同步）',
      axialTilt: '0°',
      temperature: '-143°C（火山口超 1600°C）',
    },
    description:
      '太阳系地质与火山活动最剧烈的天体，木星强大潮汐力揉捏其内部岩浆，表面遍布硫磺黄色熔岩平原。',
    observationFocus: ['紧邻木星的橙黄硫质地貌与高频率拉普拉斯轨道共振'],
    sources: ['NASA Galilean Moons · Io'],
  },
  {
    id: 'europa',
    name: '木卫二 (Europa)',
    enName: 'Europa',
    category: 'moon',
    parentId: 'jupiter',
    textureKey: 'Uranus',
    color: '#bae6fd',
    displayRadius: 0.54,
    orbitRadius: 10.4,
    orbitInclinationDeg: 0.47,
    initialAngle: 2.1,
    orbitSpeed: 1.3,
    rotationSpeed: 1.3,
    axialTiltDeg: 0.1,
    stats: {
      diameter: '3,121 km',
      distance: '距木星中心 670,900 km',
      orbitalPeriod: '3.551 地球日',
      rotationPeriod: '3.551 地球日',
      axialTilt: '0.1°',
      temperature: '-171°C',
    },
    description:
      '光滑冰壳之下潜藏着深达百公里的全球性咸水海洋，被天体生物学家视为太阳系最有可能存在地外生命的世界之一。',
    observationFocus: ['高反照率浅蓝冰原外壳与与木卫一、木卫三间的 4:2:1 轨道共振'],
    sources: ['NASA Europa Clipper Mission'],
  },
  {
    id: 'ganymede',
    name: '木卫三 (Ganymede)',
    enName: 'Ganymede',
    category: 'moon',
    parentId: 'jupiter',
    textureKey: 'Moon',
    color: '#cbd5e1',
    displayRadius: 0.85,
    orbitRadius: 12.8,
    orbitInclinationDeg: 0.2,
    initialAngle: 4.1,
    orbitSpeed: 0.85,
    rotationSpeed: 0.85,
    axialTiltDeg: 0.2,
    stats: {
      diameter: '5,268 km（大过水星）',
      distance: '距木星中心 1,070,400 km',
      orbitalPeriod: '7.155 地球日',
      rotationPeriod: '7.155 地球日',
      axialTilt: '0.2°',
      temperature: '-163°C',
    },
    description:
      '太阳系体积最大的卫星，直径甚至超过水星，也是已知唯一拥有自身内禀磁场的卫星。',
    observationFocus: ['对比其比水星更庞大的体积以及暗色古老沟槽地貌'],
    sources: ['ESA JUICE / NASA Ganymede Overview'],
  },
  {
    id: 'callisto',
    name: '木卫四 (Callisto)',
    enName: 'Callisto',
    category: 'moon',
    parentId: 'jupiter',
    textureKey: 'Mercury',
    color: '#94a3b8',
    displayRadius: 0.78,
    orbitRadius: 15.6,
    orbitInclinationDeg: 0.19,
    initialAngle: 5.5,
    orbitSpeed: 0.52,
    rotationSpeed: 0.52,
    axialTiltDeg: 0,
    stats: {
      diameter: '4,820 km',
      distance: '距木星中心 1,882,700 km',
      orbitalPeriod: '16.69 地球日',
      rotationPeriod: '16.69 地球日',
      axialTilt: '0°',
      temperature: '-139°C',
    },
    description:
      '伽利略卫星中最外侧的一颗，也是太阳系陨石坑密度最高、地质历史最古老的冰岩天体之一。',
    observationFocus: ['极高密度的古老撞击坑表层与最外围伽利略轨道'],
    sources: ['NASA Callisto Overview'],
  },
  {
    id: 'saturn',
    name: '土星',
    enName: 'Saturn',
    category: 'planet',
    textureKey: 'Saturn',
    color: '#fde047',
    displayRadius: 4.6,
    orbitRadius: 122,
    orbitInclinationDeg: 2.49,
    initialAngle: 2.45,
    orbitSpeed: 0.06,
    rotationSpeed: 1.32,
    axialTiltDeg: 26.73,
    hasRings: true,
    ringInnerScale: 1.28,
    ringOuterScale: 2.45,
    stats: {
      diameter: '116,460 km（不含环）',
      distance: '9.583 AU（14.34 亿 km）',
      orbitalPeriod: '29.45 地球年',
      rotationPeriod: '10 小时 33 分',
      axialTilt: '26.73°',
      temperature: '-140°C（1 bar 云顶）',
      moonsCount: '146 颗（含土卫六泰坦等）',
    },
    description:
      '以壮观明亮的冰晶行星环闻名的气态巨行星，平均密度甚至低于液态水。26.73° 的轴倾角让我们得以在不同季节从上下角度端详其多层环系。',
    observationFocus: [
      '切换「细节机位」与「极区」机位，清晰辨认半透明 C 环、明亮 B 环、深邃的卡西尼环缝与 A 环',
      '观察行星本体与环面在阳光下的光影投影层次',
    ],
    sources: ['NASA Cassini-Huygens Mission', 'JPL Saturn Rings Archive'],
  },
  {
    id: 'titan',
    name: '土卫六 (Titan)',
    enName: 'Titan',
    category: 'moon',
    parentId: 'saturn',
    textureKey: 'Venus',
    color: '#fbbf24',
    displayRadius: 0.84,
    orbitRadius: 13.8,
    orbitInclinationDeg: 0.35,
    initialAngle: 1.3,
    orbitSpeed: 0.65,
    rotationSpeed: 0.65,
    axialTiltDeg: 0.3,
    stats: {
      diameter: '5,149 km',
      distance: '距土星中心 1,221,870 km',
      orbitalPeriod: '15.95 地球日',
      rotationPeriod: '15.95 地球日',
      axialTilt: '0.3°',
      temperature: '-179°C',
    },
    description:
      '土星最大卫星，太阳系唯一拥有浓厚氮气大气层以及液态甲烷/乙烷湖泊河流的卫星，呈琥珀橙色霾雾外观。',
    observationFocus: ['琥珀金色浓厚大气外观与在土星环平面外侧绕行的轨迹'],
    sources: ['NASA Dragonfly / Cassini Titan Science'],
  },
  {
    id: 'enceladus',
    name: '土卫二 (Enceladus)',
    enName: 'Enceladus',
    category: 'moon',
    parentId: 'saturn',
    textureKey: 'Uranus',
    color: '#e0f2fe',
    displayRadius: 0.36,
    orbitRadius: 11.6,
    orbitInclinationDeg: 0.02,
    initialAngle: 4.7,
    orbitSpeed: 1.25,
    rotationSpeed: 1.25,
    axialTiltDeg: 0,
    stats: {
      diameter: '504 km',
      distance: '距土星中心 238,020 km',
      orbitalPeriod: '1.37 地球日',
      rotationPeriod: '1.37 地球日',
      axialTilt: '0°',
      temperature: '-198°C',
    },
    description:
      '被纯净新雪覆盖的高反照率冰冻卫星，南极“虎斑纹”不断向太空喷射冰水羽流，喂养着土星最外侧的 E 环。',
    observationFocus: ['纯白冰晶反照率与土星环外缘的紧密伴随'],
    sources: ['NASA Cassini Enceladus Plumes'],
  },
  {
    id: 'uranus',
    name: '天王星',
    enName: 'Uranus',
    category: 'planet',
    textureKey: 'Uranus',
    color: '#67e8f9',
    displayRadius: 3.3,
    orbitRadius: 154,
    orbitInclinationDeg: 0.77,
    initialAngle: 4.95,
    orbitSpeed: 0.038,
    rotationSpeed: -0.92,
    axialTiltDeg: 97.77,
    hasRings: true,
    ringInnerScale: 1.45,
    ringOuterScale: 1.85,
    ringTiltOnly: true,
    stats: {
      diameter: '50,724 km',
      distance: '19.19 AU（28.71 亿 km）',
      orbitalPeriod: '84.02 地球年',
      rotationPeriod: '-17 小时 14 分',
      axialTilt: '97.77°（躺倒公转）',
      temperature: '-195°C（太阳系最冷大气）',
      moonsCount: '28 颗',
    },
    description:
      '第一颗用望远镜发现的冰巨星。甲烷大气吸收红光呈清透冰青色，更奇特的是它拥有 97.77° 极端轴倾角，仿佛侧卧着在轨道上“翻滚”前进。',
    observationFocus: [
      '观察接近直角的 97.77° 极端躺倒自转轴与近乎竖直的暗弱细环',
      '天卫三随之绕赤道面在垂直方向公转',
    ],
    sources: ['NASA Voyager 2 Uranus Encounter', 'JPL Ice Giants Data'],
  },
  {
    id: 'titania',
    name: '天卫三 (Titania)',
    enName: 'Titania',
    category: 'moon',
    parentId: 'uranus',
    textureKey: 'Moon',
    color: '#cbd5e1',
    displayRadius: 0.48,
    orbitRadius: 6.8,
    orbitInclinationDeg: 0.34,
    initialAngle: 1.1,
    orbitSpeed: 0.95,
    rotationSpeed: 0.95,
    axialTiltDeg: 0,
    stats: {
      diameter: '1,577 km',
      distance: '距天王星中心 435,910 km',
      orbitalPeriod: '8.71 地球日',
      rotationPeriod: '8.71 地球日',
      axialTilt: '0°',
      temperature: '-203°C',
    },
    description:
      '天王星体积最大的卫星，由约一半水冰和一半岩石组成，表面切开长达上千公里的冰川峡谷。',
    observationFocus: ['跟随天王星极端倾角在近乎垂直黄道面的赤道平面绕行'],
    sources: ['NASA Uranus Moons Overview'],
  },
  {
    id: 'neptune',
    name: '海王星',
    enName: 'Neptune',
    category: 'planet',
    textureKey: 'Neptune',
    color: '#3b82f6',
    displayRadius: 3.18,
    orbitRadius: 184,
    orbitInclinationDeg: 1.77,
    initialAngle: 0.85,
    orbitSpeed: 0.028,
    rotationSpeed: 0.96,
    axialTiltDeg: 28.32,
    stats: {
      diameter: '49,244 km',
      distance: '30.07 AU（44.95 亿 km）',
      orbitalPeriod: '164.8 地球年',
      rotationPeriod: '16 小时 6 分',
      axialTilt: '28.32°',
      temperature: '-201°C',
      moonsCount: '16 颗（含海卫一）',
    },
    description:
      '太阳系最外侧的深蓝冰巨星，也是首颗通过数学计算预测存在后被观测证实的行星。大气层刮着高达 2,100 km/h 的太阳系最强超音速风暴。',
    observationFocus: [
      '深钴蓝色甲烷大气与高空白色甲烷卷云条纹、大黑斑旋涡',
      '观察海卫一独特的逆向斜轨道公转方向',
    ],
    sources: ['NASA Voyager 2 Neptune Archive', 'Hubble & JWST Outer Planets'],
  },
  {
    id: 'triton',
    name: '海卫一 (Triton)',
    enName: 'Triton',
    category: 'moon',
    parentId: 'neptune',
    textureKey: 'Moon',
    color: '#e2e8f0',
    displayRadius: 0.56,
    orbitRadius: 6.4,
    orbitInclinationDeg: 23.0,
    initialAngle: 2.3,
    orbitSpeed: -1.1,
    rotationSpeed: -1.1,
    axialTiltDeg: 0,
    stats: {
      diameter: '2,706 km',
      distance: '距海王星中心 354,759 km',
      orbitalPeriod: '5.877 地球日（逆行）',
      rotationPeriod: '5.877 地球日',
      axialTilt: '0°',
      temperature: '-235°C（氮冰地表）',
    },
    description:
      '海王星最大卫星，是太阳系中唯一呈逆行轨道运转的大型卫星，科学家推测它是被海王星引力捕获的柯伊伯带矮行星。',
    observationFocus: ['逆向绕转且大幅倾斜 23° 的捕获轨道特性'],
    sources: ['NASA Triton Exploration Overview'],
  },
]
