<script setup lang="ts">
import { Banknote, CalendarDays, ChartColumn, FileText, ReceiptText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard, BaseTooltip } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { COVERAGE_HINT } from '../constants'
import type { PostingDetail } from '../types'
import { formatPercent, formatPeriod, itemsLabel } from '../utils'

const { posting } = defineProps<{ posting: PostingDetail }>()

const DAY_MS = 24 * 60 * 60 * 1000

const hasRevenue = computed(() => posting.coverage.revenue.percent !== null)
const coverage = computed(() => formatPercent(hasRevenue.value ? posting.coverage.revenue.percent : posting.coverage.units.percent))
const coverageCaption = computed(() =>
  hasRevenue.value ? `${formatPercent(posting.coverage.units.percent)} das unidades` : 'Das unidades vendidas',
)
// The first card (Sales 32 §8.4)
const revenue = computed(() => {
  if (!hasRevenue.value) return { value: '—', caption: 'Sem valor de venda' }
  const count = posting.value_pending ? posting.missing_value_products : 0
  const caption = count > 0 ? `A confirmar: ${count} ${count === 1 ? 'produto' : 'produtos'} sem valor` : undefined
  return { value: formatMoney(posting.coverage.revenue.total), caption }
})
// Both days count, as the review (Sales 05)
const days = computed(() => {
  const count = Math.round((Date.parse(posting.period_end) - Date.parse(posting.period_start)) / DAY_MS) + 1
  return `${count} ${count === 1 ? 'dia' : 'dias'}`
})
const ignored = computed(() => posting.products.filter((product) => product.target_kind === 'ignore').length)
</script>

<template>
  <div class="@container">
    <!-- The revenue (Sales 32) and the four cards of the frame K03 (Sales 21) -->
    <ul data-part="result-cards" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @3xl:grid-cols-3">
      <li>
        <BaseStatCard label="Faturamento" :value="revenue.value" :caption="revenue.caption" :icon="Banknote" tone="neutral" />
      </li>
      <li>
        <BaseStatCard
          label="Consumo esperado"
          :value="formatMoney(posting.consumption_value)"
          :caption="itemsLabel(posting.items.length)"
          :icon="ReceiptText"
          tone="neutral"
        />
      </li>
      <li>
        <BaseTooltip :text="COVERAGE_HINT">
          <div tabindex="0" data-part="coverage" class="h-full rounded-xl focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">
            <BaseStatCard label="Faturamento com ficha ou revenda" :value="coverage" :caption="coverageCaption" :icon="ChartColumn" tone="success" />
          </div>
        </BaseTooltip>
      </li>
      <li>
        <BaseStatCard
          label="Período"
          :value="days"
          :caption="formatPeriod(posting.period_start, posting.period_end)"
          :icon="CalendarDays"
          tone="neutral"
        />
      </li>
      <li>
        <BaseStatCard
          label="Produtos do caixa"
          :value="posting.products.length"
          :caption="`${ignored} ${ignored === 1 ? 'ignorado' : 'ignorados'}`"
          :icon="FileText"
          tone="neutral"
        />
      </li>
    </ul>
  </div>
</template>
