<script setup lang="ts">
// For the eyes only: the legend beside it has the same values. The drawing follows the size of the box.
import { computed } from 'vue'

import { ringSlices } from '../charts/ring'
import { CHART_COLORS, type ChartColor } from '../constants'

const { parts, total } = defineProps<{
  parts: { key: string; amount: string; color: ChartColor }[]
  /** As it is written in the middle. */
  total: string
}>()

const RING = { size: 156, thickness: 26 }
/** Longer totals would touch the ring. */
const LONG_TOTAL = 10

const slices = computed(() => {
  const colors = new Map(parts.map(({ key, color }) => [key, color]))
  return ringSlices(parts, RING).map((slice) => ({ ...slice, color: colors.get(slice.key)! }))
})
</script>

<template>
  <div aria-hidden="true" class="relative shrink-0">
    <svg :viewBox="`0 0 ${RING.size} ${RING.size}`" class="block size-full">
      <path
        v-for="{ key, path, color } in slices"
        :key="key"
        data-part="slice"
        :d="path"
        fill-rule="evenodd"
        :class="[CHART_COLORS[color].fill, 'stroke-surface']"
        stroke-width="2"
      />
    </svg>
    <div class="absolute inset-0 flex flex-col items-center justify-center pt-1.5 text-center">
      <p :class="['leading-5.5 font-bold text-text tabular-nums', total.length > LONG_TOTAL ? 'text-sm' : 'text-base']">{{ total }}</p>
      <p class="w-min text-2xs leading-3.5 text-text-muted">compras recebidas</p>
    </div>
  </div>
</template>
