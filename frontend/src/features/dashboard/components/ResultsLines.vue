<script setup lang="ts">
import { computed } from 'vue'

import { plotLines } from '../charts/results-plot'
import type { ResultColumn, ResultGroup } from '../utils'
import { percent } from '../utils'
import ResultsPlot from './ResultsPlot.vue'

const { columns, width, phone } = defineProps<{ columns: ResultColumn[]; groups: ResultGroup[]; width: number; phone: boolean }>()

const LABEL_WIDTH = { regular: 42, phone: 36 }

const number = (value: string | null): number | null => (value === null ? null : Number(value))
const plot = computed(() =>
  plotLines(columns.map(({ cmvPercent, forecastPercent, previous }) => ({ cmv: number(cmvPercent), forecast: number(forecastPercent), previous })), { width, phone }),
)
const marks = computed(() => plot.value.marks.map(({ value }) => `${value}%`))
/** The values of too many columns would touch: one every two or three, always with the last one. */
const labels = computed(() => {
  const every = Math.ceil((phone ? LABEL_WIDTH.phone : LABEL_WIDTH.regular) / plot.value.column)
  return plot.value.dots
    .filter(({ index }) => (columns.length - 1 - index) % every === 0)
    .map((dot) => ({ ...dot, cmvText: percent(columns[dot.index]!.cmvPercent), forecastText: percent(columns[dot.index]!.forecastPercent) }))
})
</script>

<template>
  <ResultsPlot :plot="plot" :columns="columns" :groups="groups" :marks="marks" :phone="phone" :noted="!phone" missing="Sem CMV %">
    <path v-if="plot.area" data-part="area" :d="plot.area" class="fill-chart-red" fill-opacity="0.18" />
    <line v-for="{ x, y1, y2 } in plot.stems" :key="x" data-part="stem" :x1="x" :x2="x" :y1="y1" :y2="y2" class="stroke-chart-red" stroke-width="2" />
    <line
      v-for="{ key, line, dashed, ...ends } in plot.segments"
      :key="key"
      :data-part="line"
      v-bind="ends"
      :class="line === 'cmv' ? 'stroke-chart-red' : 'stroke-chart-green'"
      stroke-width="2.5"
      :stroke-dasharray="dashed ? '7 5' : undefined"
    />
    <g v-for="{ index, x, cmv, forecast } in plot.dots" :key="index" data-part="dots" class="stroke-surface" stroke-width="2">
      <circle v-if="forecast" :cx="x" :cy="forecast.y" r="5" class="fill-chart-green" />
      <circle :cx="x" :cy="cmv.y" r="5" class="fill-chart-red" />
    </g>
    <g v-for="{ index, x, cmv, forecast, previous, cmvText, forecastText } in labels" :key="index" data-part="values" text-anchor="middle">
      <text :x="x" :y="cmv.labelY" :class="['fill-chart-red font-bold', phone ? 'text-2xs' : 'text-caption']">{{ cmvText }}</text>
      <text v-if="forecast" :x="x" :y="forecast.labelY" :class="['font-semibold', phone ? 'text-2xs' : 'text-xs', previous ? 'fill-text-muted' : 'fill-success-text']">{{ forecastText }}</text>
    </g>
  </ResultsPlot>
</template>
