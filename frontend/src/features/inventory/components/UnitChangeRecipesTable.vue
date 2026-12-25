<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import { computed } from 'vue'

import { BaseAlert, BaseBadge, BaseTable, type TableColumn } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_CHANGE_DEVIATION_PERCENT } from '../constants'
import { isCorrected, recipeError, type RecipeCorrections, type UnitChangeRecipe } from '../schemas/unit-change.schema'
import { formatQuantity } from '../utils'
import UnitChangeQuantityField from './UnitChangeQuantityField.vue'

const { recipes, disabled = false } = defineProps<{ recipes: UnitChangeRecipe[]; disabled?: boolean }>()
/** What the person typed, by recipe; the others keep the quantity of the API. */
const corrections = defineModel<RecipeCorrections>({ required: true })

const columns: TableColumn[] = [
  { key: 'recipe', label: 'Ficha', sticky: true },
  { key: 'today', label: 'Hoje' },
  { key: 'quantity', label: 'Nova quantidade', width: 'w-44' },
  { key: 'cost', label: 'Custo novo', align: 'end' },
]
// One card per recipe on a phone: the fields would be behind a sideways scroll
const phone = useMediaQuery('(max-width: 639px)')

/** Its cost moved enough to be looked at; a zeroed one has its own message. */
function deviates(recipe: UnitChangeRecipe): boolean {
  if (recipe.is_zero || recipe.deviation_percent === null) return false
  return compareDecimal(recipe.deviation_percent.replace(/^-/, ''), UNIT_CHANGE_DEVIATION_PERCENT) >= 0
}
const deviating = computed(() => recipes.filter(deviates).length)
const deviationText = (recipe: UnitChangeRecipe): string => {
  const text = formatDecimal(recipe.deviation_percent, { maxPlaces: 1 })
  return `${text.startsWith('-') ? '' : '+'}${text}%`
}

function valueOf(recipe: UnitChangeRecipe): string | null {
  if (recipe.recipe_id in corrections.value) return corrections.value[recipe.recipe_id] ?? null
  return recipe.is_zero ? null : recipe.new_quantity
}

function correct(recipe: UnitChangeRecipe, quantity: string | null): void {
  const shown = valueOf(recipe)
  // The field writes its value back in its own places when it opens: nobody typed anything
  if (quantity === shown || (quantity !== null && shown !== null && compareDecimal(quantity, shown) === 0)) return
  corrections.value = { ...corrections.value, [recipe.recipe_id]: quantity }
}

const error = (recipe: UnitChangeRecipe): string | null => recipeError(recipe, corrections.value)
const cost = (value: string | null): string => (value === null ? 'Sem custo' : formatMoney(value))
/** The API is the only one that calculates: a corrected quantity has no cost until the change (D3). */
function newCost(recipe: UnitChangeRecipe): string | null {
  if (isCorrected(recipe, corrections.value)) return 'Calculado ao trocar'
  return recipe.is_zero ? null : cost(recipe.new_line_cost)
}
const marked = (recipe: UnitChangeRecipe): boolean => deviates(recipe) && !isCorrected(recipe, corrections.value)
</script>

<template>
  <section class="flex flex-col gap-3" aria-label="Fichas que usam o insumo">
    <h2 class="font-heading text-lg font-bold text-text">Fichas</h2>
    <p v-if="recipes.length === 0" data-part="no-recipes" class="text-sm text-text-muted">Nenhuma ficha usa este insumo.</p>
    <template v-else>
      <BaseAlert v-if="deviating > 0" data-part="deviation-note" tone="warning">
        {{ deviating === 1 ? '1 ficha mudou' : `${deviating} fichas mudaram` }} de custo por causa do arredondamento. Confira se a
        quantidade faz sentido.
      </BaseAlert>
      <BaseTable :columns="columns" :rows="recipes" :row-key="(row) => row.recipe_id" caption="Fichas que usam o insumo" :stacked="phone">
        <template #card="{ row }">
          <div class="flex flex-col gap-2">
            <div class="flex flex-col gap-0.5">
              <span class="flex flex-wrap items-center gap-2 font-medium text-text">
                {{ row.name }}
                <BaseBadge v-if="!row.is_active" size="sm">Inativa</BaseBadge>
              </span>
              <span class="text-sm text-text-body tabular-nums">
                {{ row.code }} · hoje {{ formatQuantity(row.old_quantity, row.old_unit) }} · {{ cost(row.old_line_cost) }}
              </span>
            </div>
            <UnitChangeQuantityField :recipe="row" :value="valueOf(row)" :error="error(row)" :disabled="disabled" @typed="(quantity) => correct(row, quantity)" />
            <span v-if="newCost(row)" data-part="new-cost" class="flex flex-wrap items-center gap-2 text-sm text-text tabular-nums">
              Custo novo: {{ newCost(row) }}
              <BaseBadge v-if="marked(row)" tone="amber">{{ deviationText(row) }}</BaseBadge>
            </span>
          </div>
        </template>
        <template #cell-recipe="{ row }">
          <div class="flex flex-col gap-0.5">
            <span class="flex flex-wrap items-center gap-2 font-medium text-text">
              {{ row.name }}
              <BaseBadge v-if="!row.is_active" size="sm">Inativa</BaseBadge>
            </span>
            <span class="font-mono text-xs text-text-muted">{{ row.code }}</span>
          </div>
        </template>
        <template #cell-today="{ row }">
          <span class="flex flex-col gap-0.5 whitespace-nowrap text-text-body tabular-nums">
            {{ formatQuantity(row.old_quantity, row.old_unit) }}
            <span class="text-xs text-text-muted">{{ cost(row.old_line_cost) }}</span>
          </span>
        </template>
        <template #cell-quantity="{ row }">
          <UnitChangeQuantityField :recipe="row" :value="valueOf(row)" :error="error(row)" :disabled="disabled" @typed="(quantity) => correct(row, quantity)" />
        </template>
        <template #cell-cost="{ row }">
          <span data-part="new-cost" class="inline-flex flex-wrap items-center justify-end gap-2 text-text tabular-nums">
            {{ newCost(row) ?? '—' }}
            <BaseBadge v-if="marked(row)" tone="amber">{{ deviationText(row) }}</BaseBadge>
          </span>
        </template>
      </BaseTable>
    </template>
  </section>
</template>
