<script setup lang="ts">
import { ChartPie, CircleDollarSign, Scale, Tag, TrendingUp, Utensils } from '@lucide/vue'
import { computed, type Component } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { divideDecimal } from '../composition'
import { UNIT_LABELS } from '../constants'
import type { Recipe } from '../types'
import { formatPercent } from '../utils'

const { recipe, showValues } = defineProps<{
  recipe: Recipe
  /** The cook sees the yield of a preparation only (decision 31). */
  showValues: boolean
}>()

interface Card {
  label: string
  value: string
  icon: Component
  suffix?: string
  caption?: string
}

const unit = computed(() => UNIT_LABELS[recipe.yield_unit])

/** "10 porções de 0,25 kg" */
const portionsText = computed(() => {
  const each = compareDecimal(recipe.yield_quantity, '0') > 0 ? divideDecimal(recipe.yield_quantity, String(recipe.portions), 3) : null
  const count = recipe.portions === 1 ? '1 porção' : `${recipe.portions} porções`
  return each === null ? count : `${count} de ${formatDecimal(each)} ${unit.value}`
})

const cards = computed<Card[]>(() => {
  const values = showValues ? recipe.financials : null
  const partial = recipe.missing_cost ? 'Falta custo de insumo' : undefined
  if (values && 'markup' in values) {
    return [
      { label: 'Custo do prato (CMV)', value: formatMoney(values.cost_per_portion), icon: CircleDollarSign, caption: partial ?? 'Só os insumos' },
      { label: 'Preço de venda', value: formatMoney(values.menu_price), icon: Tag },
      { label: 'CMV %', value: formatPercent(values.cmv_percent), icon: ChartPie, caption: 'Insumos sobre o preço' },
      { label: 'Margem de lucro', value: formatPercent(values.margin_percent), icon: TrendingUp, caption: 'Lucro sobre o preço' },
    ]
  }
  if (recipe.recipe_type === 'final_dish') return []
  const yieldCard: Card = { label: 'Rendimento', value: formatDecimal(recipe.yield_quantity), suffix: unit.value, icon: Scale, caption: portionsText.value }
  if (!values || !('losses_cost' in values)) return [yieldCard]
  return [
    { label: 'Custo total', value: formatMoney(values.consolidated_cost), icon: CircleDollarSign, caption: partial ?? 'Lote inteiro' },
    yieldCard,
    // The unit beside the value, not in the uppercase label: "kg" has one spelling (Tech-spec 37 §6.4)
    { label: 'Custo por unidade', value: formatMoney(values.cost_per_unit), suffix: values.cost_per_unit ? `/ ${unit.value}` : undefined, icon: Tag },
    { label: 'Custo por porção', value: formatMoney(values.cost_per_dose), icon: Utensils },
  ]
})
</script>

<template>
  <div v-if="cards.length > 0" class="@container">
    <ul class="grid grid-cols-1 gap-4 @md:grid-cols-2 @4xl:grid-cols-4">
      <li v-for="card in cards" :key="card.label" data-part="recipe-card">
        <BaseStatCard v-bind="card" />
      </li>
    </ul>
  </div>
</template>
