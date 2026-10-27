<script setup lang="ts">
import { computed, useId } from 'vue'

import { addDecimal, compareDecimal, formatMoney } from '@/shared/utils/decimal'

import type { FinalDishFinancials } from '../types'
import { formatPercent } from '../utils'
import { MARGIN_PRESENTATION, NO_PRICE_MESSAGE } from './margin-presentation'

const { financials } = defineProps<{
  /** Null while the first costing has not arrived. */
  financials: FinalDishFinancials | null
}>()

const titleId = useId()

const presentation = computed(() => (financials?.margin_band ? MARGIN_PRESENTATION[financials.margin_band] : null))
const marginPercent = computed(() => financials?.margin_percent ?? null)

function subtract(a: string, b: string, places: number): string {
  return addDecimal(a, b.startsWith('-') ? b.slice(1) : `-${b}`, places)
}

/** "0" up to "100", for a width. */
function clamp(value: string): string {
  if (compareDecimal(value, '0') <= 0) return '0'
  return compareDecimal(value, '100') >= 0 ? '100' : value
}

/**
 * The menu price split into CMV, the other costs and the profit (manual test 2026-10-26, item 9).
 * The other costs are what the CMV and the margin leave of the price, so the three add up to
 * 100%; when the costs pass the price the bar fills with costs and the profit stays empty.
 */
const composition = computed(() => {
  const f = financials
  if (!f || f.menu_price === null || f.cmv_percent === null || f.margin_percent === null || f.profit === null) return null
  const othersPercent = subtract(subtract('100', f.cmv_percent, 1), f.margin_percent, 1)
  const cmvWidth = clamp(f.cmv_percent)
  const profitWidth = clamp(f.margin_percent)
  const othersWidth = clamp(subtract(subtract('100', cmvWidth, 1), profitWidth, 1))
  return {
    price: f.menu_price,
    segments: [
      {
        part: 'cmv',
        label: 'CMV',
        percent: f.cmv_percent,
        amount: f.cost_per_portion,
        width: cmvWidth,
        barClass: 'bg-primary',
      },
      {
        part: 'others',
        label: 'Outros custos',
        percent: othersPercent,
        amount:
          f.consolidated_cost_per_portion === null || f.cost_per_portion === null
            ? null
            : subtract(f.consolidated_cost_per_portion, f.cost_per_portion, 2),
        width: othersWidth,
        barClass: 'bg-border-strong',
      },
      {
        part: 'profit',
        label: 'Lucro',
        percent: f.margin_percent,
        amount: f.profit,
        width: profitWidth,
        barClass: presentation.value?.barClass ?? 'bg-success',
      },
    ],
  }
})

/** What the bar draws, for screen readers: the shares only, the amounts are in the legend. */
const barLabel = computed(() =>
  composition.value?.segments.map((segment) => `${segment.label} ${formatPercent(segment.percent)}`).join(', '),
)

const width = (value: string) => (compareDecimal(value, '0') === 0 ? '0%' : `${value}%`)
</script>

<template>
  <!-- Figma 398:921, renamed after the manual test (2026-10-26): the bar is the split of the menu
       price, and the margin is the profit part of it, read below with its band -->
  <section data-part="margin-bar" :aria-labelledby="titleId" class="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4">
    <div class="flex items-center justify-between gap-3">
      <h3 :id="titleId" class="text-xs font-bold text-text">Composição do Preço no Cardápio</h3>
      <p data-part="price" class="font-mono text-xs font-semibold text-text">{{ formatMoney(composition?.price ?? null) }}</p>
    </div>

    <div
      v-if="composition"
      class="flex h-3 overflow-hidden rounded-full bg-surface-subtle"
      role="img"
      :aria-label="barLabel"
    >
      <div
        v-for="segment in composition.segments"
        :key="segment.part"
        :data-part="`segment-${segment.part}`"
        class="h-full transition-[width] motion-reduce:transition-none"
        :class="segment.barClass"
        :style="{ width: width(segment.width) }"
      />
    </div>
    <div v-else class="h-3 rounded-full bg-surface-subtle" aria-hidden="true" />

    <ul v-if="composition" data-part="composition-legend" class="flex flex-wrap gap-x-4 gap-y-1 text-2xs text-text-body">
      <li v-for="segment in composition.segments" :key="segment.part" class="flex items-center gap-1.5">
        <span class="size-2 rounded-full" :class="segment.barClass" aria-hidden="true" />
        <span class="font-mono">{{ segment.label }} {{ formatPercent(segment.percent) }} · {{ formatMoney(segment.amount) }}</span>
      </li>
    </ul>

    <!-- The margin and its band: the bands as text, no longer marks under the bar -->
    <div class="flex flex-col gap-1.5 border-t border-divider pt-3">
      <div class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
        <p class="flex items-center gap-2 text-xs">
          <span class="size-2.5 rounded-full" :class="presentation?.barClass ?? 'bg-border-strong'" aria-hidden="true" />
          <span data-part="margin-label" class="font-bold text-text">Margem de lucro real</span>
          <span data-part="margin-value" class="font-mono font-semibold" :class="presentation?.textClass ?? 'text-text-muted'">
            <template v-if="presentation && marginPercent !== null">{{ formatPercent(marginPercent) }} ({{ presentation.label }})</template>
            <template v-else>—</template>
          </span>
        </p>
        <p data-part="margin-bands" class="text-2xs text-text-muted">
          Crítico &lt; 20% · Regular 20% a 40% ·
          <span :class="financials?.margin_band === 'target' ? `font-semibold ${presentation?.textClass}` : undefined">{{
            presentation?.target ?? 'Meta > 40%'
          }}</span>
        </p>
      </div>
      <p data-part="margin-message" class="text-xs text-text-body">
        <template v-if="presentation">
          <strong class="font-bold" :class="presentation.textClass">{{ presentation.lead }}</strong> {{ presentation.message }}
        </template>
        <template v-else>{{ NO_PRICE_MESSAGE }}</template>
      </p>
    </div>
  </section>
</template>
