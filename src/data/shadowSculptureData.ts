/**
 * 光影废弃金属雕塑（Shadow Scrap Art Sculpture）旋转姿态、动物剪影识别与双光源预设配置
 */

export interface ShadowAnglePreset {
  id: string
  shortcut: string
  yawDeg: number
  pitchDeg: number
  lampAOn: boolean
  lampBOn: boolean
  label: string
  labelEn: string
  description: string
  descriptionEn: string
  wallAnimalZh: string
  wallAnimalEn: string
  sideAnimalZh: string
  sideAnimalEn: string
  cameraPos: [number, number, number]
  cameraTarget: [number, number, number]
}

export const SHADOW_ANGLE_PRESETS: ShadowAnglePreset[] = [
  {
    id: 'dual-magic',
    shortcut: '1',
    yawDeg: 0,
    pitchDeg: 0,
    lampAOn: true,
    lampBOn: true,
    label: '0° 鹿象双影',
    labelEn: '0° Stag & Elephant',
    description: '双聚光灯齐照 0° 角：暖光主墙显出森林雄鹿，冷光侧墙同步投出漫步亚洲象',
    descriptionEn: 'Dual lamps reveal both the Noble Stag (back wall) and Striding Elephant (left wall) at once',
    wallAnimalZh: '森林雄鹿 (Stag)',
    wallAnimalEn: 'Noble Stag',
    sideAnimalZh: '漫步巨象 (Elephant)',
    sideAnimalEn: 'Striding Elephant',
    cameraPos: [8.8, 3.2, 9.6],
    cameraTarget: [-1.4, 0.2, -1.4],
  },
  {
    id: 'rotate-90',
    shortcut: '2',
    yawDeg: 90,
    pitchDeg: 0,
    lampAOn: true,
    lampBOn: true,
    label: '90° 象跃主墙',
    labelEn: '90° Elephant Swap',
    description: '废弃金属旋转 90° 后，巨象跃上暖光主墙，雄鹿随光影转入冷光侧墙',
    descriptionEn: 'Rotating the scrap 90° swaps both silhouettes cleanly across the two gallery walls',
    wallAnimalZh: '漫步巨象 (Elephant)',
    wallAnimalEn: 'Striding Elephant',
    sideAnimalZh: '森林雄鹿 (Stag)',
    sideAnimalEn: 'Noble Stag',
    cameraPos: [8.6, 3.0, 9.8],
    cameraTarget: [-1.3, 0.2, -1.3],
  },
  {
    id: 'eagle-tilt',
    shortcut: '3',
    yawDeg: 0,
    pitchDeg: 90,
    lampAOn: true,
    lampBOn: true,
    label: '俯仰 90° 雄鹰',
    labelEn: '90° Pitch Eagle',
    description: '俯仰摇篮翻转 90°，展开指状飞羽、锐利弯喙与扇形尾羽的翱翔雄鹰剪影惊艳浮现',
    descriptionEn: 'Pitching the cradle 90° reveals a soaring eagle with hooked beak, fanned tail & primary feathers',
    wallAnimalZh: '翱翔雄鹰 (Eagle)',
    wallAnimalEn: 'Soaring Eagle',
    sideAnimalZh: '抽象羽翼残影',
    sideAnimalEn: 'Abstract Wing Study',
    cameraPos: [7.6, 2.8, 12.2],
    cameraTarget: [1.65, 0.25, -2.0],
  },
  {
    id: 'scrap-chaos',
    shortcut: '4',
    yawDeg: 38,
    pitchDeg: 22,
    lampAOn: true,
    lampBOn: true,
    label: '混沌废铁态',
    labelEn: 'Scrap Chaos',
    description: '任意错位偏转角下，雕塑与两面墙影全部退化为杂乱焊接废钢与工业废铁堆',
    descriptionEn: 'Off-axis rotation breaks both silhouettes back into pure unrecognizable welded junk',
    wallAnimalZh: '无序废铁残影',
    wallAnimalEn: 'Chaotic Scrap Study',
    sideAnimalZh: '交错工业剪影',
    sideAnimalEn: 'Abstract Iron Shadow',
    cameraPos: [7.6, 2.6, 8.6],
    cameraTarget: [-0.8, 0.1, -1.0],
  },
  {
    id: 'macro-scrap',
    shortcut: '5',
    yawDeg: 24,
    pitchDeg: 8,
    lampAOn: true,
    lampBOn: true,
    label: '近距雕塑曲线',
    labelEn: 'Sculpture Macro',
    description: '近距离欣赏大片圆润弧形金属片、卵壳圆盘、光滑弯管与缎面拉丝高光交织质感',
    descriptionEn: 'Macro inspection of the broad curved metal panels, smooth discs, arcs, and satin brushed sheen',
    wallAnimalZh: '半成型阴影',
    wallAnimalEn: 'Shifting Shadow',
    sideAnimalZh: '弧面金属光泽',
    sideAnimalEn: 'Satin Metal Highlights',
    cameraPos: [3.6, 1.4, 4.0],
    cameraTarget: [0, 0.0, 0],
  },
]
