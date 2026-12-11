<script setup lang="ts">
import { CalendarDays, ChartColumn, FileText, ReceiptText } from '@lucide/vue'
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
// Both days count, as the review (Sales 05)
const days = computed(() => {
  const count = Math.round((Date.parse(posting.period_end) - Date.parse(posting.period_start)) / DAY_MS) + 1
  return `${count} ${count === 1 ? 'dia' : 'dias'}`
})
const ignored = computed(() => posting.products.filter((product) => product.target_kind === 'ignore').length)
</script>

<template>
  <div class="@container">
    <!-- The four cards of the frame K03 (Sales 21) -->
    <ul data-part="result-cards" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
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
            <BaseStatCard label="Cobertura da receita" :value="coverage" :caption="coverageCaption" :icon="ChartColumn" tone="success" />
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
