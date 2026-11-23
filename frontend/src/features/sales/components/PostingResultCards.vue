<script setup lang="ts">
import { CircleAlert, Percent, ReceiptText, TrendingDown } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard, BaseTooltip } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { COVERAGE_HINT } from '../constants'
import type { PostingDetail } from '../types'
import { formatPercent, itemsLabel } from '../utils'

const { posting } = defineProps<{ posting: PostingDetail }>()

const hasRevenue = computed(() => posting.coverage.revenue.percent !== null)
const coverage = computed(() => formatPercent(hasRevenue.value ? posting.coverage.revenue.percent : posting.coverage.units.percent))
const coverageCaption = computed(() =>
  hasRevenue.value ? `${formatPercent(posting.coverage.units.percent)} das unidades` : 'Das unidades vendidas',
)
const posted = computed(() => `${itemsLabel(posting.items.length)} ${posting.items.length === 1 ? 'baixado' : 'baixados'}`)
</script>

<template>
  <div class="@container">
    <ul data-part="result-cards" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
      <li>
        <BaseStatCard label="Consumo e custo" :value="formatMoney(posting.consumption_value)" :caption="posted" :icon="ReceiptText" tone="neutral" />
      </li>
      <li>
        <BaseTooltip :text="COVERAGE_HINT">
          <div tabindex="0" data-part="coverage" class="h-full rounded-xl focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">
            <BaseStatCard label="Cobertura da receita" :value="coverage" :caption="coverageCaption" :icon="Percent" tone="success" />
          </div>
        </BaseTooltip>
      </li>
      <li>
        <BaseStatCard
          label="Divergências"
          :value="itemsLabel(posting.shortfalls_pending)"
          caption="Pendentes de resolver"
          :icon="CircleAlert"
          tone="brand"
        />
      </li>
      <li>
        <BaseStatCard
          label="Abaixo do mínimo"
          :value="itemsLabel(posting.below_minimum.length)"
          caption="Depois desta baixa"
          :icon="TrendingDown"
          tone="amber"
        />
      </li>
    </ul>
  </div>
</template>
