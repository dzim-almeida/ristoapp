<script setup lang="ts">
import { ArrowDownLeft, ArrowUpRight, RefreshCcw, TrendingDown } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import type { MovementsSummary } from '../types'
import { formatSignedMoney, reversalsText } from '../utils'

const { summary, loading, error } = defineProps<{
  summary: MovementsSummary | null
  loading: boolean
  /** A failed load shows "—": the list keeps working (§10). */
  error: boolean
}>()

const unavailable = computed(() => error || !summary)
// A negative card keeps its sign ("-R$ 1.500,00"): net of reversals on their own date (D5 of Transactions 03)
const value = (read: (data: MovementsSummary) => string): string =>
  unavailable.value || !summary ? '—' : read(summary)
</script>

<template>
  <div class="@container">
    <ul data-part="summary" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
      <li>
        <BaseStatCard
          label="Total de entradas"
          :value="value((data) => formatSignedMoney(data.purchases_value))"
          :icon="ArrowDownLeft"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Saídas"
          :value="value((data) => formatSignedMoney(data.production_use_value))"
          :icon="ArrowUpRight"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Perdas / Desperdício"
          :value="value((data) => formatSignedMoney(data.waste_value))"
          :icon="TrendingDown"
          tone="brand"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Estornos realizados"
          :value="value((data) => reversalsText(data.reversals_count))"
          :icon="RefreshCcw"
          tone="amber"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
