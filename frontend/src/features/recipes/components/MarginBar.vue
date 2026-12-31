<script setup lang="ts">
import { computed, useId } from 'vue'

import { BaseBadge, type BadgeTone } from '@/shared/components'
import { addDecimal, compareDecimal, formatMoney } from '@/shared/utils/decimal'

import type { FinalDishFinancials, MarginBand } from '../types'
import { formatPercent } from '../utils'
import { HEALTH_BADGE_TONES, HEALTH_LABELS } from './health-presentation'
import { INCOMPLETE_COST_MESSAGE, MARGIN_PRESENTATION, NO_PRICE_MESSAGE, OPPOSITE_MESSAGES } from './margin-presentation'

const { financials, incomplete = false } = defineProps<{
  /** Null while the first costing has not arrived. */
  financials: FinalDishFinancials | null
  /** Some ingredient has no cost: the API judges nothing until it does (review R1). */
  incomplete?: boolean
}>()

const titleId = useId()

const presentation = computed(() => (financials?.margin_band ? MARGIN_PRESENTATION[financials.margin_band] : null))
const marginPercent = computed(() => financials?.margin_percent ?? null)
const opposite = computed(() =>
  financials?.health && financials.margin_band ? OPPOSITE_MESSAGES[financials.health]?.[financials.margin_band] : undefined,
)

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
    segments: [
      {
        part: 'cmv',
        label: 'CMV',
        percent: f.cmv_percent,
        amount: f.cost_per_portion,
        width: cmvWidth,
        barClass: 'bg-primary',
        amountClass: 'text-text',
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
        amountClass: 'text-text',
      },
      {
        part: 'profit',
        label: 'Lucro',
        percent: f.margin_percent,
        amount: f.profit,
        width: profitWidth,
        barClass: presentation.value?.barClass ?? 'bg-success',
        amountClass: presentation.value?.textClass ?? 'text-success-text',
      },
    ],
  }
})

/** What the bar draws, for screen readers: the shares only, the amounts are in the cells. */
const barLabel = computed(() =>
  composition.value?.segments.map((segment) => `${segment.label} ${formatPercent(segment.percent)}`).join(', '),
)

const width = (value: string) => (compareDecimal(value, '0') === 0 ? '0%' : `${value}%`)

// The margin scale of the review (R9, image 4): three equal bands, 0 to 60%, and a mark at the margin
const SCALE_MAX = 60
const BADGE_TONES: Record<MarginBand, BadgeTone> = { target: 'success', regular: 'amber', critical: 'danger' }
const BANDS: { band: MarginBand; label: string; barClass: string; align: string }[] = [
  { band: 'critical', label: 'Crítico < 20%', barClass: 'bg-danger-border', align: 'text-left' },
  { band: 'regular', label: 'Regular 20–40%', barClass: 'bg-amber-border', align: 'text-center' },
  { band: 'target', label: 'Meta > 40%', barClass: 'bg-success-border', align: 'text-right' },
]

/** Where the mark sits, in % of the scale. A position only, so a float is enough. */
const markPosition = computed(() => {
  if (marginPercent.value === null) return null
  return Math.min(100, Math.max(0, (Number(marginPercent.value) / SCALE_MAX) * 100))
})
</script>

<template>
  <!-- Figma 398:921, redrawn by the production review (R9, image 4): the split of the menu price
       in a bar and three cells, then the margin with its band and the scale of the bands -->
  <section data-part="margin-bar" :aria-labelledby="titleId" class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
      <h3 :id="titleId" class="text-sm font-bold text-text">Composição do Preço de Venda</h3>
      <p class="flex items-baseline gap-2">
        <span class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Preço de venda</span>
        <span data-part="price" class="text-lg font-bold text-text tabular-nums">{{ formatMoney(financials?.menu_price ?? null) }}</span>
      </p>
    </div>

    <div v-if="composition" class="flex h-2.5 gap-0.5 overflow-hidden rounded-full" role="img" :aria-label="barLabel">
      <div
        v-for="segment in composition.segments"
        :key="segment.part"
        :data-part="`segment-${segment.part}`"
        class="h-full transition-[width] motion-reduce:transition-none"
        :class="segment.barClass"
        :style="{ width: width(segment.width) }"
      />
    </div>
    <div v-else class="h-2.5 rounded-full bg-surface-subtle" aria-hidden="true" />

    <ul
      v-if="composition"
      data-part="composition-legend"
      class="grid grid-cols-1 divide-y divide-divider rounded-xl border border-border sm:grid-cols-3 sm:divide-x sm:divide-y-0"
    >
      <li v-for="segment in composition.segments" :key="segment.part" :data-part="`cell-${segment.part}`" class="flex flex-col gap-0.5 px-4 py-3">
        <p class="flex items-center gap-2 text-2xs font-semibold tracking-wider text-text-muted uppercase">
          <span class="size-2 rounded-full" :class="segment.barClass" aria-hidden="true" />
          {{ segment.label }}
        </p>
        <p class="text-base font-bold tabular-nums" :class="segment.amountClass">{{ formatMoney(segment.amount) }}</p>
        <p class="text-xs text-text-muted tabular-nums">{{ formatPercent(segment.percent) }} do preço</p>
      </li>
    </ul>

    <div class="flex flex-col gap-4 border-t border-divider pt-4 lg:flex-row lg:items-center lg:justify-between">
      <div class="flex min-w-0 flex-col gap-1">
        <p class="flex flex-wrap items-center gap-x-2.5 gap-y-1">
          <span data-part="margin-label" class="text-sm font-semibold text-text">Margem de lucro</span>
          <span data-part="margin-value" class="text-xl font-bold tabular-nums" :class="presentation?.textClass ?? 'text-text-muted'">
            {{ presentation && marginPercent !== null ? formatPercent(marginPercent) : '—' }}
          </span>
          <BaseBadge
            v-if="presentation && financials?.margin_band"
            data-part="margin-band"
            :tone="BADGE_TONES[financials.margin_band]"
            shape="pill"
            uppercase
          >
            {{ presentation.label }}
          </BaseBadge>
          <BaseBadge v-if="financials?.health" data-part="cmv-health" :tone="HEALTH_BADGE_TONES[financials.health]" shape="pill">
            CMV {{ formatPercent(financials.cmv_percent) }} · {{ HEALTH_LABELS[financials.health] }}
          </BaseBadge>
        </p>
        <p data-part="margin-message" class="text-xs text-text-body">
          <template v-if="opposite">{{ opposite }}</template>
          <template v-else-if="presentation">
            <strong class="font-bold" :class="presentation.textClass">{{ presentation.lead }}</strong> {{ presentation.message }}
          </template>
          <template v-else>{{ incomplete ? INCOMPLETE_COST_MESSAGE : NO_PRICE_MESSAGE }}</template>
        </p>
      </div>

      <!-- The scale repeats what the value and the band already say: hidden from screen readers -->
      <div data-part="margin-scale" class="w-full shrink-0 lg:w-72" aria-hidden="true">
        <div class="relative">
          <div class="flex h-2 gap-0.5 overflow-hidden rounded-full">
            <div v-for="band in BANDS" :key="band.band" class="h-full flex-1" :class="band.barClass" />
          </div>
          <span
            v-if="markPosition !== null"
            data-part="margin-mark"
            class="absolute top-1/2 h-4 w-1 -translate-x-1/2 -translate-y-1/2 rounded-full bg-text"
            :style="{ left: `${markPosition}%` }"
          />
        </div>
        <ul data-part="margin-bands" class="mt-1.5 flex text-2xs text-text-muted">
          <li
            v-for="band in BANDS"
            :key="band.band"
            class="flex-1"
            :class="[band.align, financials?.margin_band === band.band && `font-bold ${presentation?.textClass}`]"
          >
            {{ band.label }}
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>
