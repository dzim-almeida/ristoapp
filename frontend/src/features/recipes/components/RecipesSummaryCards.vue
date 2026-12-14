<script setup lang="ts">
import { DollarSign, NotebookText, Percent, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { RECIPE_TYPE_LABELS } from '../constants'
import type { RecipesSummary, RecipeType } from '../types'
import { formatPercent } from '../utils'

const { summary, loading, error, showValues, type } = defineProps<{
  summary: RecipesSummary | null
  loading: boolean
  /** The error itself shows once, by the table: the cards only show "—". */
  error: boolean
  /** CMV and profit: hidden from cooks (decision 31). */
  showValues: boolean
  /** The tab: its own cards (Tech-spec 21 §7.2). */
  type: RecipeType
}>()

const unavailable = computed(() => error || !summary)
const production = computed(() => type === 'sub_recipe')
// Final dishes: three cards, the money ones only for who sees costs. Production: two, neither is a cost
const columns = computed(() => (production.value ? '@xl:grid-cols-2' : showValues ? '@3xl:grid-cols-3' : ''))
</script>

<template>
  <div class="@container">
    <!-- Cards by the width they get (container query, as the stock overview) -->
    <ul data-part="summary" :class="['grid grid-cols-1 gap-4', columns]">
      <li>
        <BaseStatCard
          :label="RECIPE_TYPE_LABELS[type].total"
          :value="unavailable ? '—' : summary!.total_recipes"
          :icon="NotebookText"
          tone="brand"
          :loading="loading"
        />
      </li>
      <template v-if="production">
        <li>
          <!-- Active sub-recipes with no shelf life: they cannot be produced (production decision 56) -->
          <BaseStatCard
            label="Sem validade"
            :value="unavailable || summary!.without_shelf_life === null ? '—' : summary!.without_shelf_life"
            caption="Não podem ser produzidos"
            :icon="TriangleAlert"
            tone="amber"
            :loading="loading"
          />
        </li>
      </template>
      <template v-else-if="showValues">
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
