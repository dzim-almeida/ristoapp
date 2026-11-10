<script setup lang="ts">
import { DollarSign, NotebookText, Percent } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { RecipesSummary } from '../types'
import { formatPercent } from '../utils'

const { summary, loading, error, showValues } = defineProps<{
  summary: RecipesSummary | null
  loading: boolean
  /** The error itself shows once, by the table: the cards only show "—". */
  error: boolean
  /** CMV and profit: hidden from cooks (decision 31). */
  showValues: boolean
}>()

const unavailable = computed(() => error || !summary)
</script>

<template>
  <div class="@container">
    <!-- Three cards side by side when they fit (container query, as the stock overview); the
         cook sees the count only -->
    <ul data-part="summary" :class="['grid grid-cols-1 gap-4', showValues && '@3xl:grid-cols-3']">
      <li>
        <BaseStatCard
          label="Total de receitas"
          :value="unavailable ? '—' : summary!.total_recipes"
          :icon="NotebookText"
          tone="brand"
          :loading="loading"
        />
      </li>
      <template v-if="showValues">
        <li>
          <BaseStatCard
            label="CMV do cardápio"
            :value="unavailable ? '—' : formatPercent(summary!.average_cmv_percent)"
            :icon="Percent"
            :loading="loading"
          />
        </li>
        <li>
          <!-- The name of the recipe form, so both read as the same number; it is the average of
               the dishes, said in the suffix (production review R5) -->
          <BaseStatCard
            label="Lucro líquido unitário"
            :value="unavailable || summary!.average_profit === null ? '—' : formatMoney(summary!.average_profit)"
            :suffix="unavailable || summary!.average_profit === null ? undefined : '/ porção, em média'"
            :icon="DollarSign"
            :loading="loading"
          />
        </li>
      </template>
    </ul>
  </div>
</template>
