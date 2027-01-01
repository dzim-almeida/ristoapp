<script setup lang="ts">
// For the eyes only: the account is written under it
import { computed } from 'vue'

import { CHART_COLORS, type ChartColor } from '../constants'

const { cmv, closing, largest } = defineProps<{
  cmv: string
  closing: string
  /** The largest CMV + final stock of the card: the whole width. */
  largest: number
  color: ChartColor
}>()

// Geometry only: the money stays in decimal text. What is negative takes no width
const bar = computed(() => {
  const out = Math.max(Number(cmv), 0)
  const left = Math.max(Number(closing), 0)
  const sum = out + left
  return sum > 0 && largest > 0 ? { width: (sum / largest) * 100, out: (out / sum) * 100, left: (left / sum) * 100 } : null
})
</script>

<template>
  <div aria-hidden="true" class="h-3.5 w-full md:max-w-112">
    <div v-if="bar" data-part="bar" class="flex h-full min-w-2.5" :style="{ width: `${bar.width}%` }">
      <div
        v-if="bar.out > 0"
        data-part="out"
        :class="['min-w-1.5 shrink-0 rounded-l-[3px]', bar.left === 0 && 'rounded-r-[3px]', CHART_COLORS[color].bg]"
        :style="{ width: `${bar.out}%` }"
      />
      <div
        v-if="bar.left > 0"
        data-part="left"
        :class="['min-w-1 flex-1 border-2 bg-surface', bar.out > 0 ? 'rounded-r-[3px] border-l-0' : 'rounded-[3px]', CHART_COLORS[color].border]"
      />
    </div>
  </div>
</template>
