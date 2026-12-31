<script setup lang="ts">
// What the row is, leading to it when there is where to go
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { CHART_COLORS, type ChartColor } from '../../constants'

defineProps<{ name: string; to: RouteLocationRaw | null; color?: ChartColor }>()
</script>

<template>
  <span class="flex min-w-0 items-center gap-2 font-semibold text-text">
    <span v-if="color" aria-hidden="true" :class="['size-2.5 shrink-0 rounded-[3px]', CHART_COLORS[color].bg]" />
    <RouterLink
      v-if="to"
      :to="to"
      :title="name"
      class="truncate rounded-sm underline-offset-2 hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      {{ name }}
    </RouterLink>
    <span v-else class="truncate" :title="name">{{ name }}</span>
  </span>
</template>
