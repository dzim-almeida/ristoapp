<script setup lang="ts">
import { CalendarDays, CircleAlert, Percent, ReceiptText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard, BaseTooltip } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { COVERAGE_HINT } from '../constants'
import type { Preview } from '../types'
import { formatPercent, formatPeriod, itemsLabel, lowCount, problemCount } from '../utils'

const { preview } = defineProps<{ preview: Preview }>()

const days = computed(() => `${preview.period.days} ${preview.period.days === 1 ? 'dia' : 'dias'}`)
// Without revenue in the file the coverage is only the units (§9.2)
const hasRevenue = computed(() => preview.coverage.revenue.percent !== null)
const coverage = computed(() => formatPercent(hasRevenue.value ? preview.coverage.revenue.percent : preview.coverage.units.percent))
const coverageCaption = computed(() =>
  hasRevenue.value ? `${formatPercent(preview.coverage.units.percent)} das unidades` : 'Das unidades vendidas',
)
const problems = computed(() => problemCount(preview.items))
const shortfalls = computed(() => problems.value - lowCount(preview.items))
const attentionCaption = computed(() =>
  problems.value === 0
    ? 'Nenhum insumo com problema'
    : `${shortfalls.value} ${shortfalls.value === 1 ? 'divergência' : 'divergências'} · ${lowCount(preview.items)} ${lowCount(preview.items) === 1 ? 'baixo' : 'baixos'}`,
)
</script>

<template>
  <div class="@container">
    <ul data-part="review-cards" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
      <li>
        <BaseStatCard label="Período" :value="days" :caption="formatPeriod(preview.period.start, preview.period.end)" :icon="CalendarDays" tone="neutral" />
      </li>
      <li>
        <!-- The hint explains why "Ignorar" stays out (fluxo V3); the card is the trigger -->
        <BaseTooltip :text="COVERAGE_HINT">
          <div tabindex="0" data-part="coverage" class="h-full rounded-xl focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">
            <BaseStatCard label="Cobertura da receita" :value="coverage" :caption="coverageCaption" :icon="Percent" tone="success" />
          </div>
        </BaseTooltip>
      </li>
      <li>
        <BaseStatCard
          label="Consumo e custo"
          :value="formatMoney(preview.summary.consumption_value)"
          :caption="`${itemsLabel(preview.summary.items)} ${preview.summary.items === 1 ? 'será baixado' : 'serão baixados'}`"
          :icon="ReceiptText"
          tone="neutral"
        />
      </li>
      <li>
        <BaseStatCard label="Atenção" :value="itemsLabel(problems)" :caption="attentionCaption" :icon="CircleAlert" tone="amber" />
      </li>
    </ul>
  </div>
</template>
