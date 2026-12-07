<script setup lang="ts">
// The three bands of the yield (Dashboard 11 §5.1): one continuous bar, the legend keeps the zeros.
// The widths come from the counts (whole numbers), only for the drawing.
import { computed } from 'vue'

const props = defineProps<{ low: number; slightlyBelow: number; onTarget: number }>()

const total = computed(() => props.low + props.slightlyBelow + props.onTarget)
const bands = computed(() => [
  { key: 'low', label: 'Rendimento baixo (mais de 20% a menos)', count: props.low, color: 'bg-chart-real' },
  { key: 'slightly', label: 'Um pouco abaixo (até 20% a menos)', count: props.slightlyBelow, color: 'bg-chart-mustard' },
  { key: 'target', label: 'No planejado ou acima', count: props.onTarget, color: 'bg-chart-green' },
])
const width = (count: number) => (total.value === 0 ? 0 : (count / total.value) * 100)
const plural = (count: number) => (count === 1 ? '1 ordem' : `${count} ordens`)
const summary = computed(() => bands.value.map((band) => `${band.label}: ${band.count}`).join('; '))
</script>

<template>
  <div class="flex flex-col gap-3">
    <div class="flex h-3 w-full overflow-hidden rounded-full bg-surface-subtle" role="img" :aria-label="summary">
      <div v-for="band in bands.filter((item) => item.count > 0)" :key="band.key" :class="band.color" :style="{ width: `${width(band.count)}%` }" />
    </div>
    <ul class="flex flex-col gap-1.5 text-sm">
      <li v-for="band in bands" :key="band.key" class="flex items-center justify-between gap-3">
        <span class="flex items-center gap-2 text-text-body">
          <span class="size-2.5 rounded-full" :class="band.color" aria-hidden="true" />
          {{ band.label }}
        </span>
        <span class="font-medium text-text">{{ plural(band.count) }}</span>
      </li>
    </ul>
  </div>
</template>
