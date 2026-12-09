import * as THREE from 'three'
import type { TresRenderer } from '@tresjs/core'
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js'

/**
 * 全局 3D 模型加载器封装（Draco 几何解压 + KTX2/BasisU 纹理转码）
 * - 自动适配 Vite BASE_URL（同时兼容 Cloudflare Workers "/" 与 GitHub Pages "/<repo>/"）
 * - 复用 DRACOLoader / KTX2Loader 单例，避免重复初始化 WASM 解码器
 */

let sharedDracoLoader: DRACOLoader | null = null
let sharedKtx2Loader: KTX2Loader | null = null
const gltfCache = new Map<string, Promise<GLTF>>()

/**
 * 解析带 BASE_URL 的静态资源路径
 */
export function resolveAssetUrl(relativePath: string): string {
  const base = import.meta.env.BASE_URL || '/'
  const cleanBase = base.endsWith('/') ? base : `${base}/`
  const cleanPath = relativePath.startsWith('/') ? relativePath.slice(1) : relativePath
  return `${cleanBase}${cleanPath}`
}

/**
 * 获取或初始化共享 GLTFLoader（绑定 Draco 与 KTX2 解码器）
 */
export function createCandyGltfLoader(renderer?: TresRenderer): GLTFLoader {
  if (!sharedDracoLoader) {
    sharedDracoLoader = new DRACOLoader()
    sharedDracoLoader.setDecoderPath(resolveAssetUrl('draco/'))
    sharedDracoLoader.setDecoderConfig({ type: 'wasm' })
    sharedDracoLoader.preload()
  }

  if (!sharedKtx2Loader) {
    sharedKtx2Loader = new KTX2Loader()
    sharedKtx2Loader.setTranscoderPath(resolveAssetUrl('basis/'))
  }

  if (renderer && 'extensions' in renderer) {
    sharedKtx2Loader.detectSupport(renderer as THREE.WebGLRenderer)
  }

  const loader = new GLTFLoader()
  loader.setDRACOLoader(sharedDracoLoader)
  loader.setKTX2Loader(sharedKtx2Loader)
  return loader
}

/**
 * 加载并缓存压缩后的 GLB 资产
 * @param modelPath 相对于 public/ 的路径，例如 'models/golden-gate-kit.glb'
 * @param renderer 当前 WebGLRenderer（用于检测 GPU KTX2 支持格式）
 */
export function loadCompressedGLB(modelPath: string, renderer?: TresRenderer): Promise<GLTF> {
  const url = resolveAssetUrl(modelPath)
  const cached = gltfCache.get(url)
  if (cached) {
    return cached
  }

  const loader = createCandyGltfLoader(renderer)
  const promise = loader.loadAsync(url).catch((err) => {
    gltfCache.delete(url)
    throw err
  })
  gltfCache.set(url, promise)
  return promise
}
