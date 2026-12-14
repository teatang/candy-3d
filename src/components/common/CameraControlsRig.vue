<script setup lang="ts">
import { onUnmounted, watch } from 'vue'
import * as THREE from 'three'
import CameraControls from 'camera-controls'
import gsap from 'gsap'
import { useLoop, useTres } from '@tresjs/core'

/**
 * 通用 camera-controls + GSAP 相机控制组件
 * 功能特性：
 * 1. 基于 camera-controls 提供桌面鼠标与移动端双指缩放/单指旋转/双指平移完整手势支持
 * 2. 基于 GSAP 实现丝滑的机位飞行切换（flyTo）与镜头距离调节（setDistance）
 * 3. 用户一旦触碰屏幕或拖动鼠标（controlstart），立即终止 GSAP 飞行动画并交还操控权
 * 4. 支持太阳系运动天体的增量位移跟拍（applyTargetDelta），既平滑跟踪又不破坏用户当前的观察视角
 */

CameraControls.install({ THREE })

const props = withDefaults(
  defineProps<{
    initialPosition?: [number, number, number]
    initialTarget?: [number, number, number]
    minDistance?: number
    maxDistance?: number
    minPolarAngle?: number
    maxPolarAngle?: number
    enablePan?: boolean
    dampingFactor?: number
  }>(),
  {
    initialPosition: () => [0, 8, 18],
    initialTarget: () => [0, 0, 0],
    minDistance: 2,
    maxDistance: 5000,
    minPolarAngle: 0.05,
    maxPolarAngle: Math.PI - 0.05,
    enablePan: true,
    dampingFactor: 0.14,
  },
)

const emit = defineEmits<{
  /** 用户主动拖动或缩放时触发，通知外部取消预设锁定 */
  userTakeover: []
  /** 相机就绪 */
  ready: [controls: CameraControls]
  /** 镜头距离变化 */
  distanceChange: [distance: number]
}>()

const { camera, renderer } = useTres()
const { onBeforeRender } = useLoop()

let controls: CameraControls | null = null
let activeTween: gsap.core.Tween | null = null
const tmpPos = new THREE.Vector3()
const tmpTarget = new THREE.Vector3()

function stopActiveTween() {
  if (activeTween) {
    activeTween.kill()
    activeTween = null
  }
}

function initControls() {
  if (!camera.value || !renderer) return
  if (controls) {
    controls.dispose()
    controls = null
  }

  const domElement = renderer.domElement
  const ctrl = new CameraControls(camera.value as THREE.PerspectiveCamera, domElement)
  ctrl.minDistance = props.minDistance
  ctrl.maxDistance = props.maxDistance
  ctrl.minPolarAngle = props.minPolarAngle
  ctrl.maxPolarAngle = props.maxPolarAngle
  ctrl.smoothTime = props.dampingFactor
  ctrl.draggingSmoothTime = 0.08
  ctrl.dollySpeed = 0.9
  ctrl.truckSpeed = props.enablePan ? 1.8 : 0

  // 触屏双指缩放+平移，单指旋转
  ctrl.touches.one = CameraControls.ACTION.TOUCH_ROTATE
  ctrl.touches.two = props.enablePan
    ? CameraControls.ACTION.TOUCH_DOLLY_TRUCK
    : CameraControls.ACTION.TOUCH_DOLLY
  ctrl.touches.three = props.enablePan ? CameraControls.ACTION.TOUCH_TRUCK : CameraControls.ACTION.NONE

  if (!props.enablePan) {
    ctrl.mouseButtons.right = CameraControls.ACTION.NONE
  }

  ctrl.setLookAt(
    props.initialPosition[0],
    props.initialPosition[1],
    props.initialPosition[2],
    props.initialTarget[0],
    props.initialTarget[1],
    props.initialTarget[2],
    false,
  )

  ctrl.addEventListener('controlstart', () => {
    stopActiveTween()
    emit('userTakeover')
  })

  ctrl.addEventListener('update', () => {
    emit('distanceChange', ctrl.distance)
  })

  controls = ctrl
  emit('ready', ctrl)
}

watch(
  [() => camera.value, () => renderer],
  () => {
    if (camera.value && renderer && !controls) {
      initControls()
    }
  },
  { immediate: true },
)

watch(
  () => [props.minDistance, props.maxDistance, props.minPolarAngle, props.maxPolarAngle],
  () => {
    if (!controls) return
    controls.minDistance = props.minDistance
    controls.maxDistance = props.maxDistance
    controls.minPolarAngle = props.minPolarAngle
    controls.maxPolarAngle = props.maxPolarAngle
  },
)

onBeforeRender(({ delta }) => {
  if (controls) {
    controls.update(Math.min(delta, 0.1))
  }
})

/**
 * 使用 GSAP 平滑飞行到指定机位与观察目标
 */
function flyTo(
  position: [number, number, number],
  target: [number, number, number],
  duration = 1.15,
  onComplete?: () => void,
) {
  if (!controls) return
  stopActiveTween()

  controls.getPosition(tmpPos)
  controls.getTarget(tmpTarget)

  const state = {
    px: tmpPos.x,
    py: tmpPos.y,
    pz: tmpPos.z,
    tx: tmpTarget.x,
    ty: tmpTarget.y,
    tz: tmpTarget.z,
  }

  if (duration <= 0) {
    controls.setLookAt(
      position[0],
      position[1],
      position[2],
      target[0],
      target[1],
      target[2],
      false,
    )
    onComplete?.()
    return
  }

  activeTween = gsap.to(state, {
    px: position[0],
    py: position[1],
    pz: position[2],
    tx: target[0],
    ty: target[1],
    tz: target[2],
    duration,
    ease: 'power3.inOut',
    onUpdate: () => {
      controls?.setLookAt(state.px, state.py, state.pz, state.tx, state.ty, state.tz, false)
    },
    onComplete: () => {
      activeTween = null
      onComplete?.()
    },
  })
}

/**
 * 平滑调整镜头与当前观察目标之间的距离
 */
function setDistance(distance: number, duration = 0.35) {
  if (!controls) return
  stopActiveTween()
  const clamped = Math.min(props.maxDistance, Math.max(props.minDistance, distance))
  if (duration <= 0) {
    controls.dollyTo(clamped, false)
    return
  }
  const state = { d: controls.distance }
  activeTween = gsap.to(state, {
    d: clamped,
    duration,
    ease: 'power2.out',
    onUpdate: () => {
      controls?.dollyTo(state.d, false)
    },
    onComplete: () => {
      activeTween = null
    },
  })
}

/**
 * 跟踪运动目标时的增量位移：同时平移相机位置与焦点目标，保留用户自由旋转的相对视角
 */
function applyTargetDelta(dx: number, dy: number, dz: number) {
  if (!controls) return
  if (Math.abs(dx) + Math.abs(dy) + Math.abs(dz) < 1e-7) return

  controls.getPosition(tmpPos)
  controls.getTarget(tmpTarget)
  controls.setLookAt(
    tmpPos.x + dx,
    tmpPos.y + dy,
    tmpPos.z + dz,
    tmpTarget.x + dx,
    tmpTarget.y + dy,
    tmpTarget.z + dz,
    false,
  )
}

/**
 * 键盘微调视角（旋转 / 缩放）
 */
function rotateBy(azimuthDelta: number, polarDelta: number) {
  controls?.rotate(azimuthDelta, polarDelta, true)
}

function zoomBy(deltaFactor: number) {
  if (!controls) return
  const targetDist = Math.min(
    props.maxDistance,
    Math.max(props.minDistance, controls.distance * deltaFactor),
  )
  controls.dollyTo(targetDist, true)
}

function getDistance(): number {
  return controls?.distance ?? 0
}

function isTweening(): boolean {
  return activeTween !== null
}

function setDragEnabled(enabled: boolean) {
  if (!controls) return
  controls.enabled = enabled
}

onUnmounted(() => {
  stopActiveTween()
  controls?.dispose()
  controls = null
})

defineExpose({
  flyTo,
  setDistance,
  applyTargetDelta,
  rotateBy,
  zoomBy,
  getDistance,
  isTweening,
  stopActiveTween,
  setDragEnabled,
})
</script>

<template>
  <!-- CameraControlsRig 仅负责绑定 TresCanvas 内的相机控制逻辑 -->
</template>
