<script setup lang="ts">
// What nobody recorded: stripes at 45°, 4 px of color and 4 px empty. Goes in the <defs> of an SVG.
import { CHART_COLORS, type ChartColor } from '../constants'

defineProps<{ id: string; color: ChartColor }>()
</script>

<template>
  <pattern :id="id" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="4" height="8" :class="CHART_COLORS[color].fill" />
  </pattern>
</template>
