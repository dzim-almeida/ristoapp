<script setup lang="ts">
// A ring of parts of the "CMV do ciclo" card (Stock-Count 34 §10.2; G01i-1), in SVG without a library.
// Decorative: every value it draws is in the legend next to it, so the SVG is hidden from screen readers.
import { computed, useId } from 'vue'

import { RING_TONE_CLASSES } from '../constants'
import { RING_INNER, RING_OUTER, ringArcPath, type RingArc } from '../utils'

const { arcs, overlay, tickAtTop } = defineProps<{
  arcs: RingArc[]
  /** The purchases: stripes and a dashed outline over the arcs; `under` is where the CMV ends. */
  overlay: { from: number; to: number; under: number } | null
  tickAtTop: boolean
}>()

const SIZE = RING_OUTER * 2
const patternId = `ring-stripes-${useId()}`

/** A sector; a full turn is two halves, because SVG cannot draw a 360 degree arc. */
function sector(from: number, to: number): string {
  if (to - from <= 0.999) return ringArcPath(from, to)
  const middle = (from + to) / 2
  return `${ringArcPath(from, middle)} ${ringArcPath(middle, to)}`
}

/** The light blue lies only where the purchases are past the CMV: on it, the red stays visible (Q5-A). */
const background = computed(() => {
  if (!overlay) return null
  const from = Math.max(overlay.from, overlay.under)
  return overlay.to > from ? sector(from, overlay.to) : null
})
</script>

<template>
  <div class="relative size-46 shrink-0">
    <svg :viewBox="`0 0 ${SIZE} ${SIZE}`" :width="SIZE" :height="SIZE" aria-hidden="true">
      <path v-if="arcs.length === 0" data-part="ring-track" class="fill-border" :d="sector(0, 1)" />
      <path v-for="arc in arcs" :key="arc.key" data-part="ring-arc" :data-arc="arc.key" :class="RING_TONE_CLASSES[arc.tone].fill" :d="sector(arc.from, arc.to)" />
      <template v-if="overlay">
        <defs>
          <pattern :id="patternId" patternUnits="userSpaceOnUse" width="5" height="5" patternTransform="rotate(45)">
            <line x1="2.5" y1="0" x2="2.5" y2="5" class="stroke-info" stroke-width="1.2" stroke-opacity="0.7" />
          </pattern>
        </defs>
        <path v-if="background" data-part="ring-background" class="fill-sky-100" :d="background" />
        <path data-part="ring-stripes" :fill="`url(#${patternId})`" :d="sector(overlay.from, overlay.to)" />
        <path data-part="ring-outline" class="fill-none stroke-info" stroke-width="1" stroke-dasharray="3 2" :d="sector(overlay.from, overlay.to)" />
      </template>
      <line v-if="tickAtTop" data-part="ring-tick" class="stroke-surface" stroke-width="2" :x1="RING_OUTER" y1="0" :x2="RING_OUTER" :y2="RING_OUTER - RING_INNER" />
    </svg>
    <div data-part="ring-center" class="absolute inset-0 flex flex-col items-center justify-center text-center">
      <slot name="center" />
    </div>
  </div>
</template>
