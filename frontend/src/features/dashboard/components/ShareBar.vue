<script setup lang="ts">
import { computed, useId } from 'vue'

import { CHART_COLORS, type ChartColor } from '../constants'
import HatchPattern from './HatchPattern.vue'

export interface Share {
  key: string
  /** Decimal text; a part that is not positive leaves. */
  amount: string | null
  color: ChartColor
  hatched?: boolean
}

const { parts } = defineProps<{ parts: Share[] }>()

const id = useId()
const shares = computed(() => {
  // Geometry only: the money stays in decimal text
  const sized = parts.map((part) => ({ ...part, size: Number(part.amount) })).filter((part) => part.size > 0)
  const total = sized.reduce((sum, part) => sum + part.size, 0)
  return sized.map((part) => ({ ...part, grow: (part.size / total) * 100 }))
})
</script>

<template>
  <!-- For the eyes only: a list with the same values always comes with it -->
  <div data-part="share-bar" aria-hidden="true" class="flex gap-0.5">
    <div
      v-for="{ key, color, hatched, grow } in shares"
      :key="key"
      data-part="share"
      :class="['min-w-0.5 basis-0 overflow-hidden rounded-[3px]', !hatched && CHART_COLORS[color].bg]"
      :style="{ flexGrow: grow }"
    >
      <svg v-if="hatched" class="block size-full">
        <defs><HatchPattern :id="`${id}-${key}`" :color="color" /></defs>
        <rect width="100%" height="100%" :fill="`url(#${id}-${key})`" />
      </svg>
    </div>
  </div>
</template>
