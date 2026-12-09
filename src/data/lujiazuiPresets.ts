export interface LujiazuiCameraPreset {
  id: string
  label: string
  labelEn: string
  shortcut: string
  description: string
  descriptionEn: string
  position: [number, number, number]
  target: [number, number, number]
}

export interface LujiazuiTimePreset {
  id: string
  label: string
  labelEn: string
  hour: number
}

/**
 * 上海陆家嘴建筑群 5 大经典机位预设（1 unit = 1m）
 */
export const LUJIAZUI_CAMERA_PRESETS: LujiazuiCameraPreset[] = [
  {
    id: 'bund',
    label: '外滩远眺',
    labelEn: 'Bund Panorama',
    shortcut: '1',
    description: '隔黄浦江望向陆家嘴全景，东方明珠与超高层“三件套”轮廓一目了然',
    descriptionEn: 'Classic Huangpu riverfront vista framing the Oriental Pearl and Lujiazui Trio',
    position: [-1180, 285, -135],
    target: [165, 205, 20],
  },
  {
    id: 'trio',
    label: '三件套仰望',
    labelEn: 'Trio Look-Up',
    shortcut: '2',
    description: '近距离仰望上海中心（632m）、环球金融中心（492m）与金茂大厦（420.5m）',
    descriptionEn: 'Dramatic upward look at Shanghai Tower (632m), SWFC (492m) & Jin Mao (420.5m)',
    position: [-30, 38, 420],
    target: [285, 295, 145],
  },
  {
    id: 'pearl',
    label: '明珠与天桥',
    labelEn: 'Pearl & Ring',
    shortcut: '3',
    description: '近观东方明珠广播电视塔（468m）多球体结构与明珠环高架天桥',
    descriptionEn: 'Close-up of the Oriental Pearl Tower (468m) and Mingzhu Circular Skywalk',
    position: [-300, 96, -440],
    target: [-65, 165, -210],
  },
  {
    id: 'river',
    label: '浦江游船',
    labelEn: 'River Cruise',
    shortcut: '4',
    description: '贴近黄浦江面，欣赏震旦大屏、滨江大道天际线与游船霓虹倒影',
    descriptionEn: 'Water-level riverfront perspective with glowing cruise boats and Aurora screen',
    position: [-465, 48, 430],
    target: [95, 160, -25],
  },
  {
    id: 'aerial',
    label: '高空航拍',
    labelEn: 'Aerial Skyline',
    shortcut: '5',
    description: '高空俯瞰整个陆家嘴金融半岛，远景下全建筑群依然清晰锐利',
    descriptionEn: 'High-altitude overview across the entire Lujiazui financial peninsula',
    position: [1060, 760, 1080],
    target: [100, 175, -35],
  },
]

export const LUJIAZUI_TIME_PRESETS: LujiazuiTimePreset[] = [
  { id: 'dawn', label: '晨曦', labelEn: 'Dawn', hour: 6.2 },
  { id: 'noon', label: '晴昼', labelEn: 'Noon', hour: 13.5 },
  { id: 'sunset', label: '蓝调', labelEn: 'Blue Hour', hour: 18.6 },
  { id: 'night', label: '夜景', labelEn: 'Night', hour: 21.5 },
]
