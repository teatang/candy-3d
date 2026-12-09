export interface BridgeCameraPreset {
  id: string
  label: string
  labelEn: string
  shortcut: string
  description: string
  descriptionEn: string
  position: [number, number, number]
  target: [number, number, number]
}

export interface BridgeTimePreset {
  id: string
  label: string
  labelEn: string
  hour: number
}

/**
 * 金门大桥 5 大经典观测机位预设（支持中英文）
 * 坐标单位：米（1 unit = 1 m），南桥塔位于 x=+640，北桥塔位于 x=-640，桥面高 y=64
 */
export const BRIDGE_CAMERA_PRESETS: BridgeCameraPreset[] = [
  {
    id: 'panorama',
    label: '海湾全景',
    labelEn: 'Bay Panorama',
    shortcut: '1',
    description: '远景俯瞰全桥悬索轮廓、马林海岬与旧金山天际线',
    descriptionEn: 'Sweeping aerial view across the full span, Marin Headlands, and SF skyline',
    position: [-1480, 390, 1480],
    target: [60, 75, 40],
  },
  {
    id: 'tower',
    label: '桥塔仰视',
    labelEn: 'Tower Look-Up',
    shortcut: '2',
    description: '近距离仰望南塔 Art Deco 阶梯钢构与主缆索鞍',
    descriptionEn: 'Dramatic upward angle on the stepped Art Deco tower and cable saddles',
    position: [430, 52, 235],
    target: [640, 145, 0],
  },
  {
    id: 'deck',
    label: '桥面车流',
    labelEn: 'Deck Traffic',
    shortcut: '3',
    description: '紧贴六车道桥面视角，近观穿梭车流与密集吊索阵列',
    descriptionEn: 'Low roadway pass watching six-lane traffic and vertical suspenders',
    position: [-165, 84, 34],
    target: [320, 68, -2],
  },
  {
    id: 'bay',
    label: '海湾航船',
    labelEn: 'Bay Vessels',
    shortcut: '4',
    description: '贴近海面仰视桥底桁架与货轮驶过留下的 V 型尾迹浪花',
    descriptionEn: 'Water-level vantage showing ships and Kelvin wakes gliding beneath the truss',
    position: [-260, 26, 490],
    target: [35, 38, -20],
  },
  {
    id: 'skyline',
    label: '远眺城市',
    labelEn: 'City Skyline',
    shortcut: '5',
    description: '以金门大桥主跨为前景，远望旧金山金融区建筑群',
    descriptionEn: 'Bridge span framed against the distant San Francisco financial district',
    position: [-1120, 185, -720],
    target: [720, 82, 420],
  },
]

/**
 * 昼夜时间快速预设（支持中英文）
 */
export const BRIDGE_TIME_PRESETS: BridgeTimePreset[] = [
  { id: 'dawn', label: '晨曦', labelEn: 'Dawn', hour: 6.2 },
  { id: 'noon', label: '晴昼', labelEn: 'Noon', hour: 13.5 },
  { id: 'sunset', label: '日落', labelEn: 'Sunset', hour: 18.2 },
  { id: 'night', label: '夜色', labelEn: 'Night', hour: 22.0 },
]
