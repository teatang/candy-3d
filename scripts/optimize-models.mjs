/**
 * 模型压缩优化脚本：
 * 使用 gltf-transform 对 Blender 导出的原始 GLB 执行：
 * 1. dedup / prune 清理冗余数据
 * 2. Draco 网格几何压缩（KHR_draco_mesh_compression）
 * 3. KTX2 (BasisU) 纹理超压缩（KHR_texture_basisu）
 * 输出到 public/models/*.glb
 */
import { existsSync, mkdirSync, readdirSync, statSync } from 'node:fs'
import { basename, resolve } from 'node:path'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, draco, prune } from '@gltf-transform/functions'
import draco3d from 'draco3dgltf'
import { ktx2 } from 'ktx2-encoder/gltf-transform'
import { PNG } from 'pngjs'

/**
 * Node.js 环境下用于 KTX2 编码前的 PNG 图像解码器，
 * 返回标准 RGBA 原始像素缓冲及尺寸。
 */
async function decodeImageToRGBA(buffer) {
  const png = PNG.sync.read(Buffer.from(buffer))
  return {
    width: png.width,
    height: png.height,
    data: new Uint8Array(png.data),
  }
}

const root = process.cwd()
const rawDir = resolve(root, 'blender/raw')
const outDir = resolve(root, 'public/models')

mkdirSync(outDir, { recursive: true })

if (!existsSync(rawDir)) {
  console.error('[optimize-models] 未找到 blender/raw 目录，请先运行 Blender 导出脚本。')
  process.exit(1)
}

const only = process.argv.slice(2)
const files = readdirSync(rawDir).filter(
  (f) => f.endsWith('.glb') && (only.length === 0 || only.includes(f)),
)
if (files.length === 0) {
  console.warn('[optimize-models] blender/raw 中没有 .glb 文件。')
  process.exit(0)
}

// 初始化带 Draco 编解码与全扩展支持的 NodeIO
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({
    'draco3d.decoder': await draco3d.createDecoderModule(),
    'draco3d.encoder': await draco3d.createEncoderModule(),
  })

for (const file of files) {
  const inputPath = resolve(rawDir, file)
  const outputPath = resolve(outDir, basename(file))
  const beforeBytes = statSync(inputPath).size

  console.log(`[optimize-models] 正在压缩 ${file} ...`)
  const doc = await io.read(inputPath)

  // 执行去重、裁剪、法线贴图高精度 UASTC KTX2 压缩、色彩贴图 ETC1S KTX2 压缩以及 Draco 几何压缩
  await doc.transform(
    dedup(),
    prune(),
    ktx2({
      pattern: /Normal/i,
      isUASTC: true,
      needSupercompression: true,
      uastcLDRQualityLevel: 1,
      enableRDO: true,
      rdoQualityLevel: 2.2,
      isNormalMap: true,
      isPerceptual: false,
      isSetKTX2SRGBTransferFunc: false,
      generateMipmap: true,
      enableDebug: false,
      imageDecoder: decodeImageToRGBA,
    }),
    ktx2({
      pattern: /Rough/i,
      isUASTC: false,
      qualityLevel: 220,
      isNormalMap: false,
      isPerceptual: false,
      isSetKTX2SRGBTransferFunc: false,
      generateMipmap: true,
      enableDebug: false,
      imageDecoder: decodeImageToRGBA,
    }),
    ktx2({
      isUASTC: false,
      qualityLevel: 235,
      generateMipmap: true,
      enableDebug: false,
      imageDecoder: decodeImageToRGBA,
    }),
    draco({
      method: 'edgebreaker',
      encodeSpeed: 5,
      decodeSpeed: 5,
    }),
  )

  await io.write(outputPath, doc)
  const afterBytes = statSync(outputPath).size
  const ratio = ((1 - afterBytes / beforeBytes) * 100).toFixed(1)
  const extensionsUsed = doc
    .getRoot()
    .listExtensionsUsed()
    .map((e) => e.extensionName)

  console.log(
    `[optimize-models] 完成 ${file}: ${(beforeBytes / 1024).toFixed(1)} KB -> ${(afterBytes / 1024).toFixed(1)} KB (缩减 ${ratio}%) | 扩展: [${extensionsUsed.join(', ')}]`,
  )
}
