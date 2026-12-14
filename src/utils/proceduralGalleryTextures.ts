import * as THREE from 'three'

/**
 * 程序化 Canvas PBR 纹理生成器（不依赖外部位图下载）
 * 1. 废金属工业复合材质贴图：Albedo 锈蚀斑驳 + Roughness 粗糙分布 + Sobel Normal 凹凸法线
 * 2. L 型展厅微石膏墙面纹理：细腻乳白石膏肌理与法线微凹凸
 * 3. 深色水磨石地面纹理：深炭黑微反射混凝土地面混入碎石颗粒
 */

function hash2D(x: number, y: number): number {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123
  return n - Math.floor(n)
}

function valueNoise(x: number, y: number): number {
  const xi = Math.floor(x)
  const yi = Math.floor(y)
  const xf = x - xi
  const yf = y - yi
  const u = xf * xf * (3 - 2 * xf)
  const v = yf * yf * (3 - 2 * yf)
  const a = hash2D(xi, yi)
  const b = hash2D(xi + 1, yi)
  const c = hash2D(xi, yi + 1)
  const d = hash2D(xi + 1, yi + 1)
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
}

function fbm(x: number, y: number, octaves = 4): number {
  let val = 0
  let amp = 0.5
  let freq = 1
  for (let i = 0; i < octaves; i++) {
    val += amp * valueNoise(x * freq, y * freq)
    freq *= 2.02
    amp *= 0.5
  }
  return val
}

function heightfieldToNormalCanvas(heights: Float32Array, size: number, strength: number): HTMLCanvasElement {
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')!
  const img = ctx.createImageData(size, size)
  const data = img.data

  for (let y = 0; y < size; y++) {
    const ym = (y - 1 + size) % size
    const yp = (y + 1) % size
    for (let x = 0; x < size; x++) {
      const xm = (x - 1 + size) % size
      const xp = (x + 1) % size

      const hL = heights[y * size + xm]
      const hR = heights[y * size + xp]
      const hU = heights[ym * size + x]
      const hD = heights[yp * size + x]

      const dx = (hL - hR) * strength
      const dy = (hU - hD) * strength
      const len = Math.hypot(dx, dy, 1.0)

      const off = (y * size + x) * 4
      data[off] = Math.round(((dx / len) * 0.5 + 0.5) * 255)
      data[off + 1] = Math.round(((dy / len) * 0.5 + 0.5) * 255)
      data[off + 2] = Math.round(((1.0 / len) * 0.5 + 0.5) * 255)
      data[off + 3] = 255
    }
  }
  ctx.putImageData(img, 0, 0)
  return canvas
}

export interface ProceduralPBRSet {
  albedoMap: THREE.CanvasTexture
  roughnessMap: THREE.CanvasTexture
  normalMap: THREE.CanvasTexture
  bumpMap: THREE.CanvasTexture
}

/**
 * 构建圆润光滑缎面工业金属 PBR 贴图套装（1024×1024）：
 * - 光滑拉丝枪灰钢 (#464c56) + 温润青铜/古铜氧化渐变 (#6c5646) + 极细拉丝缎面高光 (#b8c2cf)
 * - 去除粗糙噪点凹坑，呈现美术馆级圆润金属雕塑质感
 */
export function createScrapMetalPBRTextures(size = 1024): ProceduralPBRSet {
  const cAlbedo = document.createElement('canvas')
  const cRough = document.createElement('canvas')
  const cBump = document.createElement('canvas')
  cAlbedo.width = cRough.width = cBump.width = size
  cAlbedo.height = cRough.height = cBump.height = size

  const ctxA = cAlbedo.getContext('2d')!
  const ctxR = cRough.getContext('2d')!
  const ctxB = cBump.getContext('2d')!
  const imgA = ctxA.createImageData(size, size)
  const imgR = ctxR.createImageData(size, size)
  const imgB = ctxB.createImageData(size, size)
  const heights = new Float32Array(size * size)

  for (let y = 0; y < size; y++) {
    const v = y / size
    for (let x = 0; x < size; x++) {
      const u = x / size
      // 低频大面积柔和冷暖金属色温过渡 + 极细均匀拉丝纹理
      const wave = fbm(u * 2.8 + 0.7, v * 2.8 + 1.9, 2)
      const satinBrush = fbm(u * 120.0, v * 4.5, 2)

      const patinaMix = THREE.MathUtils.smoothstep(wave, 0.38, 0.68)
      const sheen = THREE.MathUtils.clamp((satinBrush - 0.35) * 0.5, 0, 0.35)

      // 缎面深钢灰 (#4a505a) <-> 温润青铜古铜色 (#7a5842) + 柔滑银白拉丝高光
      let r = 74 * (1 - patinaMix) + 124 * patinaMix
      let g = 80 * (1 - patinaMix) + 88 * patinaMix
      let b = 90 * (1 - patinaMix) + 68 * patinaMix

      r = r * (1 - sheen) + 210 * sheen
      g = g * (1 - sheen) + 214 * sheen
      b = b * (1 - sheen) + 222 * sheen

      const idx = y * size + x
      const off = idx * 4
      imgA.data[off] = Math.min(255, Math.round(r))
      imgA.data[off + 1] = Math.min(255, Math.round(g))
      imgA.data[off + 2] = Math.min(255, Math.round(b))
      imgA.data[off + 3] = 255

      // 光滑缎面金属粗糙度 (0.20 .. 0.34)
      const roughVal = THREE.MathUtils.clamp(
        0.24 + patinaMix * 0.08 + (satinBrush - 0.5) * 0.06,
        0.18,
        0.38,
      )
      const roughByte = Math.round(roughVal * 255)
      imgR.data[off] = roughByte
      imgR.data[off + 1] = roughByte
      imgR.data[off + 2] = roughByte
      imgR.data[off + 3] = 255

      const h = THREE.MathUtils.clamp(0.5 + (wave - 0.5) * 0.16 + (satinBrush - 0.5) * 0.08, 0, 1)
      heights[idx] = h
      const bumpByte = Math.round(h * 255)
      imgB.data[off] = bumpByte
      imgB.data[off + 1] = bumpByte
      imgB.data[off + 2] = bumpByte
      imgB.data[off + 3] = 255
    }
  }

  ctxA.putImageData(imgA, 0, 0)
  ctxR.putImageData(imgR, 0, 0)
  ctxB.putImageData(imgB, 0, 0)
  const cNorm = heightfieldToNormalCanvas(heights, size, 0.85)

  const albedoMap = new THREE.CanvasTexture(cAlbedo)
  albedoMap.colorSpace = THREE.SRGBColorSpace
  albedoMap.wrapS = albedoMap.wrapT = THREE.RepeatWrapping
  albedoMap.needsUpdate = true

  const roughnessMap = new THREE.CanvasTexture(cRough)
  roughnessMap.wrapS = roughnessMap.wrapT = THREE.RepeatWrapping
  roughnessMap.needsUpdate = true

  const bumpMap = new THREE.CanvasTexture(cBump)
  bumpMap.wrapS = bumpMap.wrapT = THREE.RepeatWrapping
  bumpMap.needsUpdate = true

  const normalMap = new THREE.CanvasTexture(cNorm)
  normalMap.wrapS = normalMap.wrapT = THREE.RepeatWrapping
  normalMap.needsUpdate = true

  return { albedoMap, roughnessMap, normalMap, bumpMap }
}

/**
 * 构建美术馆极简 L 型石膏展墙微肌理贴图
 */
export function createGalleryPlasterTextures(size = 512): ProceduralPBRSet {
  const cAlbedo = document.createElement('canvas')
  const cRough = document.createElement('canvas')
  cAlbedo.width = cRough.width = size
  cAlbedo.height = cRough.height = size
  const ctxA = cAlbedo.getContext('2d')!
  const ctxR = cRough.getContext('2d')!
  const imgA = ctxA.createImageData(size, size)
  const imgR = ctxR.createImageData(size, size)
  const heights = new Float32Array(size * size)

  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = x / size
      const v = y / size
      const plaster = fbm(u * 14, v * 14, 3)
      const tone = Math.round(234 + (plaster - 0.5) * 16)
      const idx = y * size + x
      const off = idx * 4
      imgA.data[off] = Math.min(255, tone + 2)
      imgA.data[off + 1] = Math.min(255, tone)
      imgA.data[off + 2] = Math.min(255, tone - 4)
      imgA.data[off + 3] = 255

      const roughByte = Math.round((0.86 + (plaster - 0.5) * 0.12) * 255)
      imgR.data[off] = roughByte
      imgR.data[off + 1] = roughByte
      imgR.data[off + 2] = roughByte
      imgR.data[off + 3] = 255

      heights[idx] = plaster
    }
  }
  ctxA.putImageData(imgA, 0, 0)
  ctxR.putImageData(imgR, 0, 0)
  const cNorm = heightfieldToNormalCanvas(heights, size, 1.15)

  const albedoMap = new THREE.CanvasTexture(cAlbedo)
  albedoMap.colorSpace = THREE.SRGBColorSpace
  albedoMap.wrapS = albedoMap.wrapT = THREE.RepeatWrapping
  albedoMap.repeat.set(3, 2)

  const roughnessMap = new THREE.CanvasTexture(cRough)
  roughnessMap.wrapS = roughnessMap.wrapT = THREE.RepeatWrapping
  roughnessMap.repeat.set(3, 2)

  const normalMap = new THREE.CanvasTexture(cNorm)
  normalMap.wrapS = normalMap.wrapT = THREE.RepeatWrapping
  normalMap.repeat.set(3, 2)

  const bumpMap = new THREE.CanvasTexture(cRough)
  bumpMap.wrapS = bumpMap.wrapT = THREE.RepeatWrapping
  bumpMap.repeat.set(3, 2)

  return { albedoMap, roughnessMap, normalMap, bumpMap }
}

/**
 * 构建深色水磨石/磨砂混凝土地面纹理
 */
export function createTerrazzoFloorTextures(size = 512): {
  albedoMap: THREE.CanvasTexture
  roughnessMap: THREE.CanvasTexture
} {
  const cA = document.createElement('canvas')
  const cR = document.createElement('canvas')
  cA.width = cR.width = size
  cA.height = cR.height = size
  const ctxA = cA.getContext('2d')!
  const ctxR = cR.getContext('2d')!

  ctxA.fillStyle = '#1e2026'
  ctxA.fillRect(0, 0, size, size)
  ctxR.fillStyle = '#7c7c7c'
  ctxR.fillRect(0, 0, size, size)

  // 添加细密水磨石矿物骨料斑点
  const specks = ['#383c46', '#4a4e5a', '#2c2f38', '#686258', '#15171c']
  for (let i = 0; i < 2400; i++) {
    const x = hash2D(i, 1.3) * size
    const y = hash2D(i, 7.9) * size
    const rad = 0.8 + hash2D(i, 13.7) * 2.4
    ctxA.fillStyle = specks[i % specks.length]
    ctxA.beginPath()
    ctxA.arc(x, y, rad, 0, Math.PI * 2)
    ctxA.fill()

    ctxR.fillStyle = i % 3 === 0 ? '#525252' : '#969696'
    ctxR.beginPath()
    ctxR.arc(x, y, rad, 0, Math.PI * 2)
    ctxR.fill()
  }

  const albedoMap = new THREE.CanvasTexture(cA)
  albedoMap.colorSpace = THREE.SRGBColorSpace
  albedoMap.wrapS = albedoMap.wrapT = THREE.RepeatWrapping
  albedoMap.repeat.set(7, 7)

  const roughnessMap = new THREE.CanvasTexture(cR)
  roughnessMap.wrapS = roughnessMap.wrapT = THREE.RepeatWrapping
  roughnessMap.repeat.set(7, 7)

  return { albedoMap, roughnessMap }
}
