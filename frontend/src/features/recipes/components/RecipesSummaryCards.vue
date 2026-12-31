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
// Who sees no costs gets null here (Tech-spec 31 §5)
const incomplete = computed(() => (showValues && !unavailable.value ? (summary!.incomplete_cost ?? 0) : 0))
/** The averages only have dishes with the whole cost: how many stayed out (review R1). */
const leftOut = computed(() => {
  if (incomplete.value === 0) return undefined
  return incomplete.value === 1
    ? '1 ficha com custo incompleto ficou fora'
    : `${incomplete.value} fichas com custo incompleto ficaram fora`
})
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
          :caption="production && incomplete > 0 ? `${incomplete} com custo incompleto` : undefined"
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
            label="CMV médio dos pratos"
            :value="unavailable ? '—' : formatPercent(summary!.average_cmv_percent)"
            :caption="leftOut"
            :icon="Percent"
            :loading="loading"
          />
        </li>
        <li>
          <BaseStatCard
            label="Lucro médio por prato"
            :value="unavailable || summary!.average_profit === null ? '—' : formatMoney(summary!.average_profit)"
            :caption="leftOut"
            :icon="DollarSign"
            :loading="loading"
          />
        </li>
      </template>
    </ul>
  </div>
</template>
