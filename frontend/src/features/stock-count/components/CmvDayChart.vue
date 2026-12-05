<script setup lang="ts">
// "CMV por dia" (G03 to G05; Stock-Count 24 §9.4): one bar a day, the known part (dark) under the
// prorated or estimated rest (light); estimated bars dashed; no bar on a day without CMV. Drawn in
// HTML and CSS, without a chart library (D3); the table below is the accessible alternative.
import { computed } from 'vue'

import { BaseTooltip } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { PeriodCmv } from '../schemas/cmv.schema'
import { cmvDayLabel, cmvDayTitle, cmvRest } from '../utils'

const { cmv } = defineProps<{ cmv: PeriodCmv }>()

const amount = (value: string | null) => (value === null ? 0 : Math.max(Number(value), 0))
/** The top of the axis, a round number: 175 → 200, 42 → 50. */
const top = computed(() => {
  const max = Math.max(...cmv.days.map((day) => amount(day.value)), 0)
  if (max === 0) return 100
  const magnitude = 10 ** Math.floor(Math.log10(max))
  return [1, 2, 2.5, 5, 10].map((step) => step * magnitude).find((step) => step >= max)!
})
const ticks = computed(() => [top.value, top.value / 2, 0])
const largest = computed(() => cmv.days.reduce<string | null>((best, day) => (day.value !== null && (best === null || amount(day.value) > amount(cmv.days.find((entry) => entry.day === best)!.value)) ? day.day : best), null))
// A month shows the label every five days
const labelled = (index: number) => cmv.days.length <= 16 || index % 5 === 0

const bars = computed(() =>
  cmv.days.map((day, index) => {
    const value = amount(day.value)
    const known = Math.min(amount(day.known), value)
    return {
      day: day.day,
      label: labelled(index) ? cmvDayLabel(day.day) : '',
      status: day.status,
      empty: day.value === null,
      height: `${(value / top.value) * 100}%`,
      knownShare: value === 0 ? '0%' : `${(known / value) * 100}%`,
      tip: day.value === null ? `${cmvDayTitle(day.day)} · sem CMV` : `${cmvDayTitle(day.day)} · Dia conhecido ${formatMoney(day.known ?? '0.00')} · ${day.status === 'estimated' ? 'Estimado' : 'Rateado'} ${formatMoney(cmvRest(day.value, day.known))} · CMV do dia ${formatMoney(day.value)}`,
      top: day.day === largest.value ? formatMoney(day.value) : null,
    }
  }),
)
const hasEstimated = computed(() => cmv.days.some((day) => day.status === 'estimated'))
const axis = (value: number) => `R$ ${new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 }).format(value)}`
</script>

<template>
  <div data-part="cmv-chart" class="flex flex-col gap-3">
    <div role="img" :aria-label="`CMV por dia; total do período ${formatMoney(cmv.total)}`" class="grid grid-cols-[3.5rem_1fr] gap-2">
      <div class="flex h-48 flex-col justify-between text-end text-2xs text-text-muted tabular-nums" aria-hidden="true">
        <span v-for="tick in ticks" :key="tick">{{ axis(tick) }}</span>
      </div>
      <div class="flex flex-col">
        <div class="flex h-48 items-end gap-1 border-b border-divider sm:gap-2">
          <div v-for="bar in bars" :key="bar.day" data-part="cmv-bar-slot" class="flex h-full flex-1 flex-col items-center justify-end">
            <span v-if="bar.top" data-part="cmv-bar-top" class="mb-1 text-2xs font-semibold whitespace-nowrap text-text tabular-nums">{{ bar.top }}</span>
            <BaseTooltip v-if="!bar.empty" :text="bar.tip">
              <span
                data-part="cmv-bar"
                :data-status="bar.status"
                tabindex="0"
                class="flex w-full max-w-8 flex-col overflow-hidden rounded-t-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                :class="bar.status === 'estimated' ? 'border border-dashed border-primary bg-primary/20' : 'bg-primary/55'"
                :style="{ height: bar.height }"
              >
                <span class="flex-1" />
                <span data-part="cmv-bar-known" class="w-full bg-primary-active" :style="{ height: bar.knownShare }" />
              </span>
            </BaseTooltip>
          </div>
        </div>
        <div class="flex gap-1 pt-1 sm:gap-2" aria-hidden="true">
          <span v-for="bar in bars" :key="bar.day" class="flex-1 text-center text-2xs whitespace-nowrap text-text-muted">{{ bar.label }}</span>
        </div>
      </div>
    </div>
    <div class="flex flex-wrap items-center gap-4 text-xs text-text-muted" aria-hidden="true">
      <span class="flex items-center gap-1.5"><span class="size-2.5 rounded-xs bg-primary-active" />Dia conhecido</span>
      <span class="flex items-center gap-1.5"><span class="size-2.5 rounded-xs bg-primary/55" />Rateado</span>
      <span v-if="hasEstimated" class="flex items-center gap-1.5"><span class="size-2.5 rounded-xs border border-dashed border-primary bg-primary/20" />Estimado</span>
    </div>
  </div>
</template>
