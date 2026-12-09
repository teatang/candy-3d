export interface HuajiangCameraPreset {
  id: string
  label: string
  labelEn: string
  shortcut: string
  description: string
  descriptionEn: string
  position: [number, number, number]
  target: [number, number, number]
}

export interface HuajiangTimePreset {
  id: string
  label: string
  labelEn: string
  hour: number
}

/**
 * 贵州花江峡谷大桥 5 大经典机位预设（1 unit = 1m，桥面海拔高度 y = 625，北盘江面 y = 0）
 */
export const HUAJIANG_CAMERA_PRESETS: HuajiangCameraPreset[] = [
  {
    id: 'panorama',
    label: '峡谷全景',
    labelEn: 'Canyon Panorama',
    shortcut: '1',
    description: '远景纵览 1420 米主跨悬索桥横跨北盘江“地球裂缝”，主缆、吊索与喀斯特峰林清晰锐利',
    descriptionEn:
      'Far-view vista of the 1,420 m main span crossing the deep karst gorge 625 m above the river',
    position: [-175, 795, 1340],
    target: [0, 505, 0],
  },
  {
    id: 'abyss',
    label: '625m 谷底仰望',
    labelEn: '625m Abyss View',
    shortcut: '2',
    description: '立足碧绿北盘江水面之上，穿透山谷云海仰望 625 米高空的钢桁梁桥面与主塔',
    descriptionEn:
      'Dramatic upward gaze from the Beipanjiang River through canyon clouds toward the 625 m deck',
    position: [75, 42, 420],
    target: [0, 520, 0],
  },
  {
    id: 'elevator',
    label: '云端电梯主塔',
    labelEn: 'Sky Lift & Café',
    shortcut: '3',
    description: '近观 262 米主塔、207 米外挂全透明玻璃观光电梯、山字塔顶与“云渡咖啡厅”平台',
    descriptionEn:
      'Close-up of the 262 m tower, 207 m exterior glass sightseeing elevator, and Cloud Café summit',
    position: [515, 745, 295],
    target: [710, 725, 0],
  },
  {
    id: 'deck',
    label: '云海桥面穿行',
    labelEn: 'Cloud Deck Drive',
    shortcut: '4',
    description: '沿高速桥面与下层观光步道穿行，体验风翼稳定板桁架与双向车流穿梭云海',
    descriptionEn:
      'Follow expressway traffic across the wind-stabilized truss deck and lower skywalk gallery',
    position: [-530, 650, 48],
    target: [120, 632, 0],
  },
  {
    id: 'cliff',
    label: '远景隧道锚',
    labelEn: 'Far Cliff Vista',
    shortcut: '5',
    description: '高空远眺两岸山体隧道锚碇、悬索主缆线形与V型大峡谷地貌',
    descriptionEn:
      'High-altitude far perspective highlighting the cliff tunnel anchorages and catenary profile',
    position: [240, 885, -1480],
    target: [0, 535, 0],
  },
]

export const HUAJIANG_TIME_PRESETS: HuajiangTimePreset[] = [
  { id: 'dawn', label: '云海晨曦', labelEn: 'Cloud Dawn', hour: 6.4 },
  { id: 'noon', label: '晴空正午', labelEn: 'Clear Noon', hour: 13.0 },
  { id: 'sunset', label: '峡谷暮色', labelEn: 'Canyon Dusk', hour: 18.2 },
  { id: 'night', label: '山谷星夜', labelEn: 'Starry Night', hour: 21.8 },
]
