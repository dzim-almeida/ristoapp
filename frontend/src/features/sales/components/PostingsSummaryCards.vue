<script setup lang="ts">
import { ChartColumn, FileText, ReceiptText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { PostingsSummary } from '../types'
import { formatPercent } from '../utils'

const { summary, loading, error } = defineProps<{
  summary: PostingsSummary | null
  loading: boolean
  /** The error itself shows once, in place of the table: the cards only show "—". */
  error: boolean
}>()

const unavailable = computed(() => error || !summary)
const value = <T,>(read: (data: PostingsSummary) => T): T | string => (unavailable.value || !summary ? '—' : read(summary))
</script>

<template>
  <div class="@container">
    <!-- The three cards of the frame K01 (Sales 21): no shortfalls card, the sales only compare -->
    <ul data-part="summary" class="grid grid-cols-1 gap-4 @2xl:grid-cols-3">
      <li>
        <BaseStatCard
          label="Lançamentos no mês"
          :value="value((data) => data.month_postings)"
          :icon="FileText"
          tone="success"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Consumo esperado"
          :value="value((data) => formatMoney(data.consumption_value))"
          :icon="ReceiptText"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Faturamento com ficha ou revenda"
          :value="value((data) => formatPercent(data.last_revenue_percent))"
          :icon="ChartColumn"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
