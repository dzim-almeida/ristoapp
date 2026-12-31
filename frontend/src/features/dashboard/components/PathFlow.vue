<script setup lang="ts">
import { useId } from 'vue'

import { type Band, bandPath, FLOW_WIDTH } from '../charts/flow'
import { CHART_COLORS } from '../constants'
import type { PathLine } from '../utils'
import HatchPattern from './HatchPattern.vue'

defineProps<{
  lines: PathLine[]
  /** One per line, in the same order. */
  bands: (Band | null)[]
  height: number
}>()

const id = useId()
</script>

<template>
  <!-- For the eyes only: the list beside it says the same -->
  <svg data-part="flow" aria-hidden="true" :width="FLOW_WIDTH" :height="height" :viewBox="`0 0 ${FLOW_WIDTH} ${height}`" class="shrink-0">
    <defs>
      <template v-for="{ key, color, hatched } in lines" :key="key">
        <HatchPattern v-if="hatched" :id="`${id}-${key}`" :color="color" />
      </template>
    </defs>
    <template v-for="({ key, color, hatched }, index) in lines" :key="key">
      <path
        v-if="bands[index]"
        data-part="band"
        :d="bandPath(bands[index])"
        :class="!hatched && CHART_COLORS[color].fill"
        :fill="hatched ? `url(#${id}-${key})` : undefined"
      />
    </template>
  </svg>
</template>
