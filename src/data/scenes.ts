export interface SceneShowcaseItem {
  id: string
  title: string
  subtitle: string
  route: string
  status: 'live' | 'coming'
  tag: string
  accentFrom: string
  accentTo: string
  description: string
  highlights: string[]
  techSpecs: string[]
}

/**
 * Candy 3D 首页作品目录配置
 * 当前上线「金门大桥」与「交互太阳系」两大 3D 网页，并预留后续更多 3D 模型扩展槽位
 */
export const SCENE_SHOWCASE_ITEMS: SceneShowcaseItem[] = [
  {
    id: 'golden-gate',
    title: '金门大桥 · Golden Gate',
    subtitle: '旧金山海峡实时动态奇观',
    route: '/golden-gate',
    status: 'live',
    tag: '建筑工程 × 海湾生态',
    accentFrom: '#ff5e4d',
    accentTo: '#fb923c',
    description:
      '高精度还原 Art Deco 阶梯桥塔、悬索主缆、密集吊索、混凝土桥墩、双向六车道车流、海湾波涛、航船尾迹浪花与远景旧金山天际线。',
    highlights: [
      '昼夜光影连续渐变与海雾浓度实时调节',
      '桥面车流密度、航船尾流浪花与远景轮廓清晰可见',
      '5 大经典机位平滑切换 + 镜头距离无级控制',
    ],
    techSpecs: ['Blender 建模', 'Draco + KTX2', '自定义水体/尾流着色器'],
  },
  {
    id: 'solar-system',
    title: '交互太阳系 · Solar System',
    subtitle: '太阳、八大行星与卫星天体仪',
    route: '/solar-system',
    status: 'live',
    tag: '天文模拟 × 实时追踪',
    accentFrom: '#38bdf8',
    accentTo: '#a855f7',
    description:
      '涵盖太阳、八大行星及主要卫星，完整呈现实体自转、轨道公转、真实轴倾角、地球昼夜城市灯光与大气云层、土星环系及月面环形山细节。',
    highlights: [
      '点击天体/目录/上下颗切换，镜头平滑跟拍并支持随时拖动接管',
      '受光面、晨昏线、极区、夜侧与细节 5 种天文观测机位',
      '专业天体百科面板，附 NASA/JPL 资料来源与展示比例说明',
    ],
    techSpecs: ['Earth 昼夜大气 Shader', 'KTX2 球面纹理', 'GSAP + camera-controls'],
  },
  {
    id: 'cyber-atelier',
    title: '赛博机械工坊 · Cyber Atelier',
    subtitle: '下一代交互 3D 模型展品筹备中',
    route: '',
    status: 'coming',
    tag: '即将推出 · Series 03',
    accentFrom: '#f472b6',
    accentTo: '#c084fc',
    description:
      '未来 Candy 3D 还将持续扩充更多可实时拆解、物理模拟与光线交互的 3D 网页专题，涵盖精密机械表芯、深海潜航器与国风古建飞檐。',
    highlights: ['爆炸视图拆解', '实时材质实验室', 'HDR 环境反射切换'],
    techSpecs: ['敬请期待', 'Blender 烘焙管线', 'TresJS WebGL'],
  },
]
