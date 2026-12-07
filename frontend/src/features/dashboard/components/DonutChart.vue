<script setup lang="ts">
// The donut of the stock by category, in SVG of its own (decision 51). The angles come from the
// shares as text and are only for the drawing (decision D3 of Dashboard 07): no value is summed here.
import { computed } from 'vue'

const props = defineProps<{ slices: { name: string; value: string; color: string }[]; total: string }>()

const RADIUS = 40
const CIRCUMFERENCE = 2 * Math.PI * RADIUS

const arcs = computed(() => {
  const sum = props.slices.reduce((acc, slice) => acc + Math.max(0, Number(slice.value)), 0)
  let offset = 0
  return props.slices
    .filter((slice) => Number(slice.value) > 0)
    .map((slice) => {
      const length = sum === 0 ? 0 : (Math.max(0, Number(slice.value)) / sum) * CIRCUMFERENCE
      const arc = { color: slice.color, dash: `${length} ${CIRCUMFERENCE - length}`, offset: -offset }
      offset += length
      return arc
    })
})
</script>

<template>
  <div class="relative size-36 shrink-0">
    <svg viewBox="0 0 100 100" class="size-full -rotate-90" role="img" :aria-label="`Valor total ${total} distribuído por categoria`">
      <circle cx="50" cy="50" :r="RADIUS" fill="none" class="stroke-surface-subtle" stroke-width="16" />
      <circle
        v-for="(arc, index) in arcs"
        :key="index"
        cx="50"
        cy="50"
        :r="RADIUS"
        fill="none"
        :stroke="`var(--rs-${arc.color.replace('bg-', '')})`"
        stroke-width="16"
        :stroke-dasharray="arc.dash"
        :stroke-dashoffset="arc.offset"
      />
    </svg>
    <div class="absolute inset-0 flex flex-col items-center justify-center text-center">
      <span class="text-[11px] text-text-muted">Valor total</span>
      <span class="text-sm font-bold text-text">{{ total }}</span>
    </div>
  </div>
</template>
