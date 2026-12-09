/**
 * 将 Three.js 自带的 Draco 与 Basis/KTX2 解码器同步到 public/ 目录，
 * 确保部署到 Cloudflare Workers 或 GitHub Pages 后可以完全离线/自托管解码，
 * 避免依赖第三方 CDN 引起的网络不稳定。
 */
import { cpSync, existsSync, mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

const root = process.cwd()
const dracoSrc = resolve(root, 'node_modules/three/examples/jsm/libs/draco/gltf')
const basisSrc = resolve(root, 'node_modules/three/examples/jsm/libs/basis')
const dracoDest = resolve(root, 'public/draco')
const basisDest = resolve(root, 'public/basis')

mkdirSync(dracoDest, { recursive: true })
mkdirSync(basisDest, { recursive: true })

if (existsSync(dracoSrc)) {
  cpSync(dracoSrc, dracoDest, { recursive: true })
  console.log('[decoders:sync] 已同步 Draco 解码器到 public/draco')
} else {
  console.warn('[decoders:sync] 未找到 Three.js Draco 解码器目录:', dracoSrc)
}

if (existsSync(basisSrc)) {
  cpSync(basisSrc, basisDest, { recursive: true })
  console.log('[decoders:sync] 已同步 Basis/KTX2 转码器到 public/basis')
} else {
  console.warn('[decoders:sync] 未找到 Three.js Basis 转码器目录:', basisSrc)
}
