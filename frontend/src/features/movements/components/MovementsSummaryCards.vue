<script setup lang="ts">
import { ArrowDownLeft, ArrowUpRight, RefreshCcw, TrendingDown } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import { DEFAULT_PERIOD, PERIOD_SUFFIXES } from '../constants'
import type { MovementsSummary, PeriodPreset } from '../types'
import { formatSignedMoney, reversalsText } from '../utils'

const { summary, loading, error, period = DEFAULT_PERIOD } = defineProps<{
  summary: MovementsSummary | null
  /** The chosen period names the cards, never a fixed "no mês" (Transactions 21 D6). */
  period?: PeriodPreset
  loading: boolean
  /** A failed load shows "—": the list keeps working (§10). */
  error: boolean
}>()

const suffix = computed(() => PERIOD_SUFFIXES[period])
const unavailable = computed(() => error || !summary)
// A negative card keeps its sign ("-R$ 1.500,00"): net of reversals on their own date (D5 of Transactions 03)
const value = (read: (data: MovementsSummary) => string): string =>
  unavailable.value || !summary ? '—' : read(summary)
</script>

<template>
  <div class="@container">
    <!-- One row of four at 1280 px, as the Figma (317:1255): the content is 960 px there, below
         the 1024 px of @5xl (Transactions 10 §9.1) -->
    <ul data-part="summary" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @4xl:grid-cols-4">
      <li>
        <BaseStatCard
          :label="`Entradas ${suffix}`"
          caption="compras recebidas"
          :value="value((data) => formatSignedMoney(data.purchases_value))"
          :icon="ArrowDownLeft"
          tone="success"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          :label="`Saídas ${suffix}`"
          caption="contagem, etiqueta e OP"
          :value="value((data) => formatSignedMoney(data.production_use_value))"
          :icon="ArrowUpRight"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          :label="`Descartes ${suffix}`"
          caption="lotes descartados"
          :value="value((data) => formatSignedMoney(data.waste_value))"
          :icon="TrendingDown"
          tone="brand"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Estornos"
          :caption="suffix"
          :value="value((data) => reversalsText(data.reversals_count))"
          :icon="RefreshCcw"
          tone="neutral"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
