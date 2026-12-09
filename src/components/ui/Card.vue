<script setup lang="ts">
import { type HTMLAttributes } from 'vue'
import { cn } from '@/lib/utils'

/**
 * shadcn-vue 风格玻璃态卡片容器
 */
const props = defineProps<{
  class?: HTMLAttributes['class']
}>()
</script>

<template>
  <div :class="cn('rounded-2xl border border-white/12 bg-zinc-950/70 backdrop-blur-xl text-card-foreground shadow-xl', props.class)">
    <slot />
  </div>
</template>
