<script setup lang="ts">
import { type HTMLAttributes, computed } from 'vue'
import { SliderRange, SliderRoot, SliderThumb, SliderTrack } from 'reka-ui'
import { cn } from '@/lib/utils'

/**
 * 基于 reka-ui 的 shadcn-vue 滑动条组件
 * 支持触控拖动与键盘精细调节
 */
const props = withDefaults(
  defineProps<{
    modelValue: number
    min?: number
    max?: number
    step?: number
    class?: HTMLAttributes['class']
    ariaLabel?: string
  }>(),
  {
    min: 0,
    max: 100,
    step: 1,
    ariaLabel: '数值调节滑块',
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: number]
}>()

const arrayValue = computed({
  get: () => [props.modelValue],
  set: (vals: number[]) => {
    if (typeof vals[0] === 'number') {
      emit('update:modelValue', vals[0])
    }
  },
})
</script>

<template>
  <SliderRoot
    v-model="arrayValue"
    :min="min"
    :max="max"
    :step="step"
    :aria-label="ariaLabel"
    :class="cn('relative flex w-full touch-none select-none items-center py-1.5 cursor-pointer', props.class)"
  >
    <SliderTrack class="relative h-1.5 w-full grow overflow-hidden rounded-full bg-white/15">
      <SliderRange class="absolute h-full bg-gradient-to-r from-pink-500 via-purple-400 to-sky-400" />
    </SliderTrack>
    <SliderThumb
      class="block h-4 w-4 rounded-full border-2 border-white bg-pink-400 shadow-md shadow-pink-500/40 transition-transform hover:scale-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
    />
  </SliderRoot>
</template>
