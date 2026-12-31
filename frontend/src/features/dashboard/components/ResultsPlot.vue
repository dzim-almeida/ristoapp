<script setup lang="ts">
// What the lines and the bars of the cycles share: the shade of each period, the marks, the names and what is missing.
import { computed } from 'vue'

import type { Plot } from '../charts/results-plot'
import type { ResultColumn, ResultGroup } from '../utils'

const { plot, columns, groups, missing, phone, noted } = defineProps<{
  plot: Plot
  columns: ResultColumn[]
  groups: ResultGroup[]
  /** Text of each mark, in the order of `plot.marks`. */
  marks: string[]
  /** Title of the box of a column without a value. */
  missing: string
  phone: boolean
  /** Whether the second line under each column fits the chart. */
  noted: boolean
}>()
defineSlots<{ default(): unknown }>()

/** Width of a character of the 11 px labels: enough to know what fits. */
const CHARACTER = 6
const boxGap = computed(() => (phone ? 3 : 6))
/** The reason fits in a box from here on, and the title alone from the other. */
const WIDE_BOX = 140
const TITLE_BOX = 56

const widthOf = (text: string): number => text.length * CHARACTER

const bands = computed(() =>
  groups.map(({ from, to, name, short, previous, shaded }) => {
    const width = (to - from) * plot.column
    const padding = phone ? 6 : 12
    const text = [name, short].find((each) => widthOf(each) + padding <= width) ?? ''
    return { x: plot.left + from * plot.column, width, padding, text, previous, shaded }
  }),
)
const names = computed(() => {
  const whole = !phone && columns.every(({ name }) => widthOf(name) + 6 <= plot.column)
  const texts = columns.map(({ name, shortName }) => (whole ? name : shortName))
  // Too many columns for a phone: one name every two or three, always with the last one
  const every = Math.max(1, Math.ceil(Math.max(...texts.map(widthOf)) / plot.column))
  return columns.map(({ key, note, previous }, index) => {
    const shown = (columns.length - 1 - index) % every === 0
    return { key, x: plot.centers[index]!, text: shown ? texts[index] : '', note: shown && noted && widthOf(note) <= plot.column * every ? note : '', previous }
  })
})
const title = computed(() => (plot.column >= TITLE_BOX ? missing.replace(' %', '\u00a0%') : '—'))
const boxes = computed(() =>
  columns.flatMap(({ key, gap }, index) =>
    gap === null
      ? []
      : [{ key, text: !phone && plot.column >= WIDE_BOX ? gap : '', left: `${plot.left + index * plot.column + boxGap.value}px`, width: `${plot.column - 2 * boxGap.value}px` }],
  ),
)
</script>

<template>
  <div aria-hidden="true" class="relative">
    <svg :height="plot.height" class="block w-full overflow-visible text-2xs">
      <rect v-for="{ x, width } in bands.filter(({ shaded }) => shaded)" :key="x" data-part="shade" :x="x" y="0" :width="width" :height="plot.shade" rx="10" class="fill-surface-muted" />
      <g v-for="({ value, y }, index) in plot.marks" :key="value" data-part="mark">
        <line :x1="plot.left" :x2="plot.right" :y1="y" :y2="y" :class="index === 0 ? 'stroke-border-strong' : 'stroke-border'" />
        <text :x="plot.left - 8" :y="y + 4" text-anchor="end" class="fill-text-muted">{{ marks[index] }}</text>
      </g>
      <text v-for="{ x, padding, text, previous } in bands" :key="x" data-part="group" :x="x + padding" y="20" :class="['font-semibold', previous ? 'fill-text-muted' : 'fill-text']">{{ text }}</text>
      <g v-for="{ key, x, text, note, previous } in names" :key="key" data-part="column" text-anchor="middle" :class="phone && 'text-[10px]'">
        <text :x="x" :y="plot.base + 20" :class="previous ? 'fill-text-muted' : 'fill-text'">{{ text }}</text>
        <text v-if="note" :x="x" :y="plot.base + (phone ? 33 : 36)" class="fill-text-muted">{{ note }}</text>
      </g>
      <slot />
    </svg>
    <div
      v-for="{ key, text, left, width } in boxes"
      :key="key"
      data-part="missing"
      :style="{ left, width }"
      :class="['absolute rounded-[10px] border border-dashed border-border-strong bg-surface text-center', phone ? 'top-24 py-2' : 'top-27.5 p-2']"
    >
      <p :class="['font-semibold text-text-body', phone ? 'text-[10px] leading-3.5' : 'text-xs leading-4']">{{ title }}</p>
      <p v-if="text" class="text-2xs leading-3.75 text-text-muted">{{ text }}</p>
    </div>
  </div>
</template>
