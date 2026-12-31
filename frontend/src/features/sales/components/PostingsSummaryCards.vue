<script setup lang="ts">
import { ChartColumn, CircleDollarSign, FileText, ReceiptText } from '@lucide/vue'
import { computed, useId } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { PostingsSummary } from '../types'
import { formatPercent } from '../utils'

/** The four cards of one range of sales days, and which range it is (Sales 41 §8.4). */
const { summary, loading, error, title, filtered } = defineProps<{
  summary: PostingsSummary | null
  loading: boolean
  /** The error itself shows once, in place of the table: the cards only show "—". */
  error: boolean
  /** "Vendas de dezembro/2026". */
  title: string
  /** A period is chosen: a posting that crosses its edges enters whole. */
  filtered: boolean
}>()

const titleId = useId()
const unavailable = computed(() => error || !summary)
const value = <T,>(read: (data: PostingsSummary) => T): T | string => (unavailable.value || !summary ? '—' : read(summary))

const revenueNote = computed(() => {
  if (unavailable.value || !summary) return undefined
  const { postings_value_pending: pending, postings_without_value: without } = summary
  const notes = [
    pending ? `${pending} ${pending === 1 ? 'lançamento' : 'lançamentos'} a confirmar` : '',
    without ? `${without} sem faturamento` : '',
  ].filter(Boolean)
  return notes.join(' · ') || undefined
})
</script>

<template>
  <section :aria-labelledby="titleId" class="flex flex-col gap-3">
    <h2 :id="titleId" data-part="summary-title" aria-live="polite" class="text-sm font-bold text-text">{{ title }}</h2>
    <ul data-part="summary" class="grid grid-cols-2 gap-3 xl:grid-cols-4">
      <li>
        <BaseStatCard
          label="Faturamento"
          :value="value((data) => formatMoney(data.total_revenue))"
          :icon="CircleDollarSign"
          :loading="loading"
          compact
          fit
        >
          <template v-if="revenueNote" #caption><p class="text-text-muted">{{ revenueNote }}</p></template>
        </BaseStatCard>
      </li>
      <li>
        <BaseStatCard
          label="Consumo esperado"
          :value="value((data) => formatMoney(data.consumption_value))"
          :icon="ReceiptText"
          :loading="loading"
          compact
          fit
        >
          <template #caption><p class="text-text-muted">Pelas fichas do dia de cada lançamento</p></template>
        </BaseStatCard>
      </li>
      <li>
        <BaseStatCard
          label="Com ficha ou revenda"
          :value="value((data) => formatPercent(data.covered_percent))"
          :icon="ChartColumn"
          :loading="loading"
          compact
        >
          <template #caption><p class="text-text-muted">do faturamento</p></template>
        </BaseStatCard>
      </li>
      <li>
        <BaseStatCard label="Lançamentos" :value="value((data) => data.postings)" :icon="FileText" tone="success" :loading="loading" compact>
          <template #caption><p class="text-text-muted">Confirmados</p></template>
        </BaseStatCard>
      </li>
    </ul>
    <p v-if="filtered" data-part="whole-postings" class="text-xs text-text-muted">
      Lançamentos que começam antes ou terminam depois entram inteiros.
    </p>
  </section>
</template>
