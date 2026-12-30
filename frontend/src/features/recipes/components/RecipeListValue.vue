<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { RECIPE_TYPE_LABELS, UNIT_LABELS } from '../constants'
import type { RecipeListItem, RecipeListValueKey } from '../types'
import { formatPercent, perUnitText, shelfLifeText } from '../utils'
import { HEALTH_CMV_CLASSES } from './health-presentation'
import MissingCostIcon from './MissingCostIcon.vue'

// One value of a recipe of the list, the same in the table cell and in the phone card
const { recipe, value } = defineProps<{ recipe: RecipeListItem; value: RecipeListValueKey }>()

const text = computed(() => {
  switch (value) {
    case 'cost':
      return formatMoney(recipe.cost_per_portion)
    case 'price':
      return formatMoney(recipe.menu_price)
    case 'cmv':
      return formatPercent(recipe.cmv_percent)
    case 'total':
      return formatMoney(recipe.consolidated_cost)
    case 'yield':
      return `${formatDecimal(recipe.yield_quantity)} ${UNIT_LABELS[recipe.yield_unit]}`
    case 'unitCost':
      return perUnitText(recipe.cost_per_unit, recipe.yield_unit)
    case 'type':
      return RECIPE_TYPE_LABELS[recipe.recipe_type].name
    default:
      return ''
  }
})

const isCost = computed(() => value === 'cost' || value === 'total' || value === 'unitCost')

// An inactive recipe keeps no color in its numbers, as an inactive item (Inventory 05 revision 3)
const tone = computed(() => {
  if (!recipe.is_active) return 'text-text-body'
  if (value === 'cmv') return recipe.health ? HEALTH_CMV_CLASSES[recipe.health] : 'text-text-muted'
  if (value === 'cost' && recipe.health === 'alert') return 'text-danger'
  return 'text-text'
})

const shelfLives = computed(() => recipe.shelf_lives ?? [])
/** The modes after the default one, in the title and for screen readers (Tech-spec 36 D3). */
const others = computed(() => shelfLives.value.slice(1).map(shelfLifeText).join(', '))
</script>

<template>
  <span v-if="value === 'shelfLife'" data-part="shelfLife" :title="others || undefined">
    <template v-if="shelfLives.length > 0">
      {{ shelfLifeText(shelfLives[0]!) }}
      <template v-if="others">
        <span data-part="more-shelf-lives" class="text-xs whitespace-nowrap text-text-muted" aria-hidden="true">+ {{ shelfLives.length - 1 }}</span>
        <span class="sr-only">Também: {{ others }}</span>
      </template>
    </template>
    <!-- A preparation without shelf life cannot be produced (production decision 56); a dish has none -->
    <BaseBadge v-else-if="recipe.recipe_type === 'sub_recipe'" tone="amber">Sem validade</BaseBadge>
    <span v-else class="text-text-muted">—</span>
  </span>
  <span v-else :data-part="value" class="inline-flex items-center gap-1.5 whitespace-nowrap tabular-nums" :class="[tone, isCost && 'font-semibold']">
    <MissingCostIcon v-if="isCost && recipe.missing_cost" />
    {{ text }}
  </span>
</template>
