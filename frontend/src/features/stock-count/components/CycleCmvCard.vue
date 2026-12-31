<script setup lang="ts">
// "CMV do ciclo" (G01i-1, 2064:1373; Stock-Count 34): the closed cycle as the equation saldo inicial +
// compras − saldo final = CMV total, the ring of the stock of the cycle and the ring of the composition of
// the CMV. Every value and percentage comes from the API (Stock-Count 33): the screen only draws. A count
// that closes no cycle shows only why, without a value. With the sales read, the revenue and the CMV % come
// between the equation and the rings (Stock-Count 61).
import { ChartColumn, Check, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseBadge } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { RING_TONE_CLASSES } from '../constants'
import type { Cycle } from '../schemas/cmv.schema'
import type { CycleStatus } from '../schemas/report.schema'
import { absoluteMoney, cmvComposition, dayTime, hasCostAdjustment, lowersStock, stockRing, type RingLegendLine } from '../utils'
import CmvRing from './CmvRing.vue'
import CycleSalesPanel from './CycleSalesPanel.vue'

const { cycle, status } = defineProps<{ cycle: Cycle | null; status: CycleStatus }>()

/** Stock-Count 32 §10.7: the three counts that close no cycle. */
const STATUS_TEXT: Record<Exclude<CycleStatus, 'closed'>, string> = {
  not_a_closing: 'Contagem parcial: não fecha ciclo. O CMV só fecha com uma contagem completa.',
  first_closing: 'Primeiro fechamento: o CMV começa no próximo.',
  incomplete: 'Ciclo incompleto: faltam insumos sem medição.',
}

const closed = computed(() => status === 'closed' && cycle !== null)
const period = computed(() => (cycle ? `De ${dayTime(cycle.start.cut_at)} a ${dayTime(cycle.end.cut_at)}, entre duas contagens completas.` : ''))

// Stock-Count 43: a cycle with a cost adjustment adds its block between "Compras" and "Saldo final"
const adjusted = computed(() => cycle !== null && hasCostAdjustment(cycle))

const equation = computed(() =>
  cycle
    ? [
        { key: 'opening', label: 'Saldo inicial', value: formatMoney(cycle.opening_value), operator: '+' },
        // The value of the adjustment has no sign: the operator before it says whether it adds or subtracts
        { key: 'entries', label: 'Compras', value: formatMoney(cycle.entries_value), operator: adjusted.value ? (lowersStock(cycle) ? '−' : '+') : '−' },
        ...(adjusted.value
          ? [{ key: 'adjustment', label: 'Ajuste de custo', value: absoluteMoney(cycle.cost_adjustments_value), operator: '−' }]
          : []),
        { key: 'closing', label: 'Saldo final', value: formatMoney(cycle.closing_value), operator: '=' },
        { key: 'total', label: 'CMV total', value: formatMoney(cycle.total), operator: '' },
      ]
    : [],
)

const rings = computed(() => {
  if (!cycle) return []
  const stock = stockRing(cycle)
  const composition = cmvComposition(cycle)
  return [
    {
      key: 'stock',
      title: adjusted.value ? 'Estoque do ciclo · inicial + compras + ajuste' : 'Estoque do ciclo · inicial + compras',
      total: cycle.stock_value,
      caption: 'estoque do ciclo',
      drawable: stock.drawable,
      arcs: stock.arcs,
      overlay: stock.purchases,
      legend: stock.legend,
      // The line that starts the block under the divider
      dividerAt: 'opening',
      share:
        stock.drawable && cycle.stock_cmv_percent !== null
          ? `CMV: ${formatDecimal(cycle.stock_cmv_percent, { minPlaces: 1, maxPlaces: 1 })}% do estoque do ciclo.`
          : null,
    },
    {
      key: 'composition',
      title: 'Composição do CMV',
      total: cycle.total,
      caption: 'CMV TOTAL',
      drawable: true,
      arcs: composition.arcs,
      overlay: null,
      legend: composition.legend,
      dividerAt: composition.legend.find((line) => line.reduces)?.key,
      share: null,
    },
  ]
})

const valueText = (line: RingLegendLine) => {
  if (line.value === null) return '–'
  if (line.absolute) return absoluteMoney(line.value)
  return `${line.reduces ? '− ' : ''}${formatMoney(line.value)}`
}
</script>

<template>
  <section data-part="cycle-cmv" aria-labelledby="cycle-cmv-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex items-start justify-between gap-3 px-5 py-4.5">
      <div class="flex flex-col gap-0.5">
        <h2 id="cycle-cmv-title" class="font-semibold text-text">CMV do ciclo</h2>
        <p v-if="closed" data-part="cycle-period" class="text-xs text-text-muted">{{ period }}</p>
      </div>
      <BaseBadge v-if="closed" data-part="cycle-seal" tone="success" shape="pill" :icon="Check">CMV fechado</BaseBadge>
    </header>

    <div v-if="!closed" class="border-t border-divider p-5">
      <BaseAlert v-if="status === 'closed'" data-part="cycle-status" tone="neutral" :icon="ChartColumn">O ciclo desta contagem não está disponível.</BaseAlert>
      <BaseAlert v-else data-part="cycle-status" tone="warning" :icon="TriangleAlert">{{ STATUS_TEXT[status] }}</BaseAlert>
    </div>

    <template v-else-if="cycle">
      <div class="flex flex-col gap-3.5 border-t border-divider px-5 pt-4 pb-5">
        <p data-part="equation-title" class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Cálculo do CMV</p>
        <div data-part="cycle-equation" class="flex flex-col items-stretch gap-2 md:flex-row md:items-center">
          <template v-for="block in equation" :key="block.key">
            <div
              class="flex min-w-0 flex-1 flex-col gap-0.5 rounded-xl border px-4 py-3.5"
              :class="block.key === 'total' ? 'border-danger-border bg-danger-soft' : 'border-border bg-surface-muted'"
            >
              <span data-part="eq-label" class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ block.label }}</span>
              <span data-part="eq-value" class="text-xl font-bold tabular-nums" :class="block.key === 'total' ? 'text-primary-hover' : 'text-text'">{{ block.value }}</span>
            </div>
            <span v-if="block.operator" class="self-center text-xl font-bold text-text-muted" aria-hidden="true">{{ block.operator }}</span>
          </template>
        </div>
      </div>

      <CycleSalesPanel v-if="cycle.sales" :cycle="cycle" :sales="cycle.sales" class="px-5" />

      <div class="grid gap-4 px-5 pt-4 pb-4 lg:grid-cols-2">
        <section v-for="ring in rings" :key="ring.key" :data-part="`ring-${ring.key}`" :aria-label="ring.title" class="flex min-w-0 flex-col gap-6 rounded-xl border border-border bg-surface-muted p-4">
          <header class="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
            <h3 class="text-2xs font-bold text-text-muted uppercase">{{ ring.title }}</h3>
            <p data-part="ring-total" class="text-sm font-bold tabular-nums" :class="ring.key === 'composition' ? 'text-primary-hover' : 'text-text'">Total {{ formatMoney(ring.total) }}</p>
          </header>

          <div class="flex flex-col items-center gap-4 sm:flex-row sm:flex-wrap sm:justify-center">
            <CmvRing v-if="ring.drawable" :arcs="ring.arcs" :overlay="ring.overlay" :tick-at-top="ring.key === 'stock'">
              <template #center>
                <span class="text-sm font-bold tabular-nums" :class="ring.key === 'composition' ? 'text-primary-hover' : 'text-text'">{{ formatMoney(ring.total) }}</span>
                <span class="text-2xs text-text-muted">{{ ring.caption }}</span>
              </template>
            </CmvRing>
            <div v-else data-part="ring-empty" class="hidden" />

            <div class="flex w-full min-w-44 flex-col gap-3 sm:w-auto sm:flex-1">
              <dl class="flex flex-col gap-2.5">
                <div
                  v-for="line in ring.legend"
                  :key="line.key"
                  data-part="legend-line"
                  :data-line="line.key"
                  class="flex items-center justify-between gap-3"
                  :class="{ 'border-t border-border pt-2.5': line.key === ring.dividerAt }"
                >
                  <dt class="flex items-center gap-2 text-xs" :class="line.tone === 'muted' && !line.reduces ? 'text-text-muted' : 'font-bold text-text'">
                    <svg v-if="line.tone === 'purchases'" class="size-3 shrink-0" viewBox="0 0 12 12" aria-hidden="true">
                      <rect x="0.5" y="0.5" width="11" height="11" rx="2.5" class="fill-sky-100 stroke-info" stroke-dasharray="3 2" />
                      <path d="M 1 7 L 7 1 M 2 11 L 11 2 M 7 11 L 11 7" class="stroke-info" stroke-width="1.2" />
                    </svg>
                    <!-- Sales without comparison: the dashed marker, no slice -->
                    <span v-else-if="line.tone === 'sales' && line.value === null" class="size-3 shrink-0 rounded-xs border border-dashed border-indigo-500" aria-hidden="true" />
                    <span v-else-if="line.tone !== 'muted'" class="size-3 shrink-0 rounded-xs" :class="RING_TONE_CLASSES[line.tone].marker" aria-hidden="true" />
                    <!-- "Sobras" has no slice: the space of the marker keeps the names aligned -->
                    <span v-else-if="line.reduces" class="size-3 shrink-0" aria-hidden="true" />
                    {{ line.label }}
                  </dt>
                  <dd class="text-2xs whitespace-nowrap tabular-nums" :class="line.value === null || (line.tone === 'muted' && !line.reduces) ? 'text-text-muted' : 'text-text'">{{ valueText(line) }}</dd>
                </div>
              </dl>
              <p v-if="ring.share" data-part="stock-share" class="text-2xs font-bold text-primary-hover">{{ ring.share }}</p>
            </div>
          </div>
        </section>
      </div>

      <footer v-if="cycle.partial_counts > 0" class="border-t border-divider px-5 py-3.5">
        <p data-part="cycle-partial-note" class="text-end text-xs text-text-muted">
          Valores pelo custo médio. Uma contagem parcial no meio do ciclo pode mudar o custo médio e, com ele, o valor do CMV.
        </p>
      </footer>
    </template>
  </section>
</template>
