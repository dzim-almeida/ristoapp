<script setup lang="ts">
import { CircleDollarSign } from '@lucide/vue'
import { computed } from 'vue'

import { BaseSectionHeader } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { Recipe } from '../types'
import MarginBar from './MarginBar.vue'

const { financials, missingCost = false } = defineProps<{
  financials: NonNullable<Recipe['financials']>
  /** Some ingredient has no cost: the values are lower than real. */
  missingCost?: boolean
}>()

interface Line {
  label: string
  value: string | null
  total?: boolean
}

/** Only a dish has a price: the split of the price and the margin go under the costs. */
const dish = computed(() => ('markup' in financials ? financials : null))

const lines = computed<Line[]>(() => {
  const total: Line = { label: 'Custo total', value: financials.consolidated_cost, total: true }
  const ingredients: Line = { label: 'Custo dos insumos', value: financials.ingredients_cost }
  if ('losses_cost' in financials) {
    return [
      ingredients,
      { label: 'Mão de obra do lote', value: financials.labor_cost },
      { label: 'Perdas', value: financials.losses_cost },
      total,
    ]
  }
  const markup = financials.markup === null ? '' : ` (markup ${formatDecimal(financials.markup, { maxPlaces: 2 })}x)`
  return [
    ingredients,
    { label: 'Mão de obra', value: financials.labor_cost },
    { label: 'Gastos adicionais', value: financials.additional_costs },
    // Only an old recipe has them (Tech-spec 37 §6.1)
    ...(compareDecimal(financials.other_fees, '0') > 0 ? [{ label: 'Outros valores', value: financials.other_fees }] : []),
    total,
    { label: `Preço sugerido${markup}`, value: financials.suggested_price },
  ]
})
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-costs-title">
    <BaseSectionHeader
      id="recipe-costs-title"
      :title="dish ? 'Custos e preço' : 'Custos'"
      :description="dish ? 'O que compõe o custo do prato e a margem de lucro.' : 'O que compõe o custo do lote.'"
      :icon="CircleDollarSign"
    />
    <dl class="flex flex-col divide-y divide-divider rounded-xl border border-border text-sm">
      <div
        v-for="line in lines"
        :key="line.label"
        data-part="cost-line"
        class="flex items-baseline justify-between gap-4 px-4 py-2.5"
        :class="line.total && 'bg-surface-muted font-semibold'"
      >
        <dt :class="line.total ? 'text-text' : 'text-text-body'">{{ line.label }}</dt>
        <dd class="font-mono whitespace-nowrap text-text tabular-nums">{{ formatMoney(line.value) }}</dd>
      </div>
    </dl>
    <MarginBar v-if="dish" :financials="dish" :incomplete="missingCost" />
  </section>
</template>
