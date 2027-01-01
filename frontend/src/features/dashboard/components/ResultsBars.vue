<script setup lang="ts">
import { computed } from 'vue'

import { formatDecimal } from '@/shared/utils/decimal'

import { plotBars } from '../charts/results-plot'
import type { ResultColumn, ResultGroup } from '../utils'
import { wholeMoney } from '../utils'
import ResultsPlot from './ResultsPlot.vue'

const { columns, width, phone } = defineProps<{ columns: ResultColumn[]; groups: ResultGroup[]; width: number; phone: boolean }>()

const LABEL_WIDTH = { regular: 68, phone: 58 }
const ROUND = 4
const THOUSAND = 1000

const plot = computed(() => plotBars(columns.map(({ cmv, previous }) => ({ cmv: cmv === null ? null : Number(cmv), previous })), { width, phone }))
/** "10 mil", or "R$ 500" while the steps are smaller. */
const marks = computed(() => {
  const thousands = plot.value.marks.every(({ value }) => value % THOUSAND === 0)
  return plot.value.marks.map(({ value }) => {
    const text = formatDecimal(String(Math.abs(thousands ? value / THOUSAND : value)))
    return `${value < 0 ? '−' : ''}${thousands ? `${text} mil` : `R$ ${text}`}`
  })
})
const bars = computed(() => {
  const every = Math.ceil((phone ? LABEL_WIDTH.phone : LABEL_WIDTH.regular) / plot.value.column)
  return plot.value.bars.map((bar) => {
    // The outline of the period before stays inside the bar
    const inset = bar.previous ? 1 : 0
    const [left, right] = [bar.x + inset, bar.x + bar.width - inset]
    const [flat, end] = bar.down ? [bar.y + inset, bar.y + bar.height - inset] : [bar.y + bar.height - inset, bar.y + inset]
    const round = Math.min(ROUND, Math.abs(flat - end), (right - left) / 2) * (bar.down ? -1 : 1)
    const corner = Math.abs(round)
    const shape = `M${left} ${flat}V${end + round}Q${left} ${end} ${left + corner} ${end}H${right - corner}Q${right} ${end} ${right} ${end + round}V${flat}Z`
    const text = (columns.length - 1 - bar.index) % every === 0 ? wholeMoney(columns[bar.index]!.cmv) : ''
    return { ...bar, shape, text, center: bar.x + bar.width / 2 }
  })
})
</script>

<template>
  <ResultsPlot :plot="plot" :columns="columns" :groups="groups" :marks="marks" :phone="phone" noted missing="Sem CMV">
    <template v-for="{ index, shape, previous, text, center, labelY } in bars" :key="index">
      <path data-part="bar" :d="shape" :class="['stroke-chart-red', previous ? 'fill-surface' : 'fill-chart-red']" :stroke-width="previous ? 2 : 0" />
      <text v-if="text" data-part="value" :x="center" :y="labelY" text-anchor="middle" :class="['fill-chart-red font-bold', phone ? 'text-2xs' : 'text-caption']">{{ text }}</text>
    </template>
    <line v-if="plot.zero < plot.base" :x1="plot.left" :x2="plot.right" :y1="plot.zero" :y2="plot.zero" class="stroke-border-strong" />
  </ResultsPlot>
</template>
