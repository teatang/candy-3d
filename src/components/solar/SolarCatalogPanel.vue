<script setup lang="ts">
import { computed } from 'vue'
import { ChevronLeft, ChevronRight, ListTree, Orbit, Sparkles, Sun } from 'lucide-vue-next'
import { CELESTIAL_BODIES } from '@/data/solarSystemData'
import { useSolarStore } from '@/stores/solar'
import { useLocaleStore } from '@/stores/locale'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'

/**
 * 太阳系天体目录侧边栏（支持中英文）
 * 支持太阳、八大行星及其卫星分级选择与「上一颗 / 下一颗」快速切换
 */
const solarStore = useSolarStore()
const localeStore = useLocaleStore()

const catalogTree = computed(() => {
  const primaries = CELESTIAL_BODIES.filter((b) => b.category !== 'moon')
  return primaries.map((body) => ({
    body,
    moons: CELESTIAL_BODIES.filter((m) => m.parentId === body.id),
  }))
})
</script>

<template>
  <Card class="flex flex-col overflow-hidden p-3.5">
    <div class="flex items-center justify-between gap-2 pb-2.5 border-b border-white/10">
      <div class="flex items-center gap-2">
        <ListTree class="h-4 w-4 text-sky-400" />
        <span class="text-xs font-bold tracking-wide text-white">
          {{ localeStore.t.solar.catalogTitle }}
        </span>
      </div>
      <Badge variant="secondary">
        {{ CELESTIAL_BODIES.length }} {{ localeStore.t.solar.bodiesCountUnit }}
      </Badge>
    </div>

    <!-- 上一颗 / 下一颗快速切换 -->
    <div class="mt-2.5 grid grid-cols-2 gap-1.5">
      <Button variant="secondary" size="sm" class="text-xs" @click="solarStore.prevBody()">
        <ChevronLeft class="h-3.5 w-3.5" />
        {{ localeStore.t.solar.prevBody }}
      </Button>
      <Button variant="secondary" size="sm" class="text-xs" @click="solarStore.nextBody()">
        {{ localeStore.t.solar.nextBody }}
        <ChevronRight class="h-3.5 w-3.5" />
      </Button>
    </div>

    <!-- 分级天体列表 -->
    <div class="mt-2.5 max-h-[34vh] sm:max-h-[48vh] space-y-1 overflow-y-auto pr-1">
      <div v-for="group in catalogTree" :key="group.body.id" class="space-y-0.5">
        <button
          type="button"
          class="flex w-full items-center justify-between rounded-xl px-2.5 py-1.5 text-left text-xs transition-all cursor-pointer"
          :class="
            solarStore.selectedBodyId === group.body.id
              ? 'bg-gradient-to-r from-sky-500/25 to-purple-500/25 text-white border border-sky-400/40'
              : 'text-zinc-300 hover:bg-white/8'
          "
          @click="solarStore.selectBody(group.body.id, true)"
        >
          <span class="flex items-center gap-2 font-medium">
            <Sun v-if="group.body.category === 'star'" class="h-3.5 w-3.5 text-amber-400" />
            <span
              v-else-if="group.body.category === 'dwarf'"
              class="h-2.5 w-2.5 rotate-45 rounded-[2px] border border-white/40 shadow-sm"
              :style="{ backgroundColor: group.body.color }"
            />
            <span
              v-else
              class="h-2.5 w-2.5 rounded-full shadow-sm"
              :style="{ backgroundColor: group.body.color }"
            />
            {{ localeStore.isZh ? group.body.name : group.body.enName }}
          </span>
          <span class="text-[10px] text-zinc-400">
            {{ localeStore.isZh ? group.body.enName : group.body.name }}
          </span>
        </button>

        <!-- 下属卫星 -->
        <div v-if="group.moons.length > 0" class="ml-4 space-y-0.5 border-l border-white/10 pl-2">
          <button
            v-for="moon in group.moons"
            :key="moon.id"
            type="button"
            class="flex w-full items-center justify-between rounded-lg px-2 py-1 text-left text-[11px] transition-all cursor-pointer"
            :class="
              solarStore.selectedBodyId === moon.id
                ? 'bg-pink-500/20 text-pink-100 border border-pink-400/35'
                : 'text-zinc-400 hover:bg-white/8 hover:text-zinc-200'
            "
            @click="solarStore.selectBody(moon.id, true)"
          >
            <span class="flex items-center gap-1.5">
              <Orbit class="h-2.5 w-2.5 opacity-70" />
              {{ localeStore.isZh ? moon.name : moon.enName }}
            </span>
            <Sparkles
              v-if="solarStore.selectedBodyId === moon.id"
              class="h-3 w-3 text-pink-300"
            />
          </button>
        </div>
      </div>
    </div>
  </Card>
</template>
