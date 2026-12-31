<script setup lang="ts">
import { Banknote, CalendarDays, ChartColumn, ReceiptText, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard, BaseTooltip } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { COVERAGE_HINT } from '../constants'
import type { Preview } from '../types'
import { formatPercent, formatPeriod, itemsLabel } from '../utils'

const { preview, confirmed = false } = defineProps<{
  preview: Preview
  /** The admin marked that the revenue is right without the products that have no value. */
  confirmed?: boolean
}>()

const days = computed(() => `${preview.period.days} ${preview.period.days === 1 ? 'dia' : 'dias'}`)
// Without revenue in the file the coverage is only the units (§9.2)
const hasRevenue = computed(() => preview.coverage.revenue.percent !== null)
const coverage = computed(() => formatPercent(hasRevenue.value ? preview.coverage.revenue.percent : preview.coverage.units.percent))
const coverageCaption = computed(() =>
  hasRevenue.value ? `${formatPercent(preview.coverage.units.percent)} das unidades` : 'Das unidades vendidas',
)
// The first card (Sales 32 §8.4)
const revenue = computed(() => {
  if (!hasRevenue.value) return { value: '—', caption: 'Sem valor de venda' }
  const count = confirmed ? 0 : preview.missing_value.count
  const caption = count > 0 ? `A confirmar: ${count} ${count === 1 ? 'produto' : 'produtos'} sem valor` : 'Confira com o total do caixa'
  return { value: formatMoney(preview.coverage.revenue.total), caption }
})
// The recipes still count while inactive (K02): the card shows only when there are some
const inactiveRecipes = computed(() => preview.warnings.filter((warning) => warning.code === 'RECIPE_INACTIVE').length)
</script>

<template>
  <div class="@container">
    <ul
      data-part="review-cards"
      :class="['grid grid-cols-1 gap-4', inactiveRecipes > 0 ? '@xl:grid-cols-2 @3xl:grid-cols-3' : '@xl:grid-cols-2 @5xl:grid-cols-4']"
    >
      <li>
        <BaseStatCard label="Faturamento" :value="revenue.value" :caption="revenue.caption" :icon="Banknote" tone="neutral" />
      </li>
      <li>
        <BaseStatCard label="Período" :value="days" :caption="formatPeriod(preview.period.start, preview.period.end)" :icon="CalendarDays" tone="neutral" />
      </li>
      <li>
        <!-- The hint explains why "Ignorar" stays out (fluxo V3); the card is the trigger -->
        <BaseTooltip :text="COVERAGE_HINT">
          <div tabindex="0" data-part="coverage" class="h-full rounded-xl focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">
            <BaseStatCard label="Cobertura da receita" :value="coverage" :caption="coverageCaption" :icon="ChartColumn" tone="success" />
          </div>
        </BaseTooltip>
      </li>
      <li>
        <BaseStatCard
          label="Consumo esperado"
          :value="formatMoney(preview.summary.consumption_value)"
          :caption="itemsLabel(preview.summary.items)"
          :icon="ReceiptText"
          tone="neutral"
        />
      </li>
      <li v-if="inactiveRecipes > 0">
        <BaseStatCard label="Fichas inativas" :value="inactiveRecipes" caption="contam mesmo assim" :icon="TriangleAlert" tone="amber" />
      </li>
    </ul>
  </div>
</template>
