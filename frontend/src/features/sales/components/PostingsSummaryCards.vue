<script setup lang="ts">
import { ChartColumn, FileText, ReceiptText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { PostingsSummary } from '../types'
import { formatPercent, formatShortPeriod } from '../utils'

const { summary, loading, error } = defineProps<{
  summary: PostingsSummary | null
  loading: boolean
  /** The error itself shows once, in place of the table: the cards only show "—". */
  error: boolean
}>()

const unavailable = computed(() => error || !summary)
const value = <T,>(read: (data: PostingsSummary) => T): T | string => (unavailable.value || !summary ? '—' : read(summary))
const caption = (read: (data: PostingsSummary) => string | undefined): string | undefined =>
  unavailable.value || !summary ? undefined : read(summary)
</script>

<template>
  <div class="@container">
    <!-- The three cards of the frame K01 (Sales 21): no shortfalls card, the sales only compare -->
    <ul data-part="summary" class="grid grid-cols-1 gap-4 @2xl:grid-cols-3">
      <li>
        <BaseStatCard
          label="Lançamentos no mês"
          :value="value((data) => data.month_postings)"
          :caption="
            caption((data) =>
              data.last_period_start && data.last_period_end
                ? `último: ${formatShortPeriod(data.last_period_start, data.last_period_end)}`
                : undefined,
            )
          "
          :icon="FileText"
          tone="success"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Consumo esperado"
          :value="value((data) => formatMoney(data.consumption_value))"
          :caption="caption(() => 'pelas fichas, no custo da época')"
          :icon="ReceiptText"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Cobertura da receita"
          :value="value((data) => formatPercent(data.last_revenue_percent))"
          :caption="caption(() => 'último lançamento')"
          :icon="ChartColumn"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
