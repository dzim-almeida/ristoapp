<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { INVENTORY_ITEM_ROUTE_NAME } from '../constants'
import { RECIPE_ROUTE_NAME } from '../route'
import type { CompositionLineValues } from '../types'

const { line, subRecipeId = null, missingCost = false, linked = true } = defineProps<{
  line: CompositionLineValues
  /** Recipe of a preparation: from the saved line, or from the preview for a line just added. */
  subRecipeId?: string | null
  missingCost?: boolean
  /** Who edits may open the ingredient; the cook only reads its name. */
  linked?: boolean
}>()

/** The recipe of a preparation, the stock item of a bought ingredient; null while the recipe is unknown. */
const to = computed<RouteLocationRaw | null>(() => {
  if (!linked) return null
  if (line.kind === 'raw') return { name: INVENTORY_ITEM_ROUTE_NAME, params: { itemId: line.itemId } }
  return subRecipeId ? { name: RECIPE_ROUTE_NAME, params: { recipeId: subRecipeId } } : null
})
</script>

<template>
  <div data-part="composition-name" class="flex min-w-40 flex-col gap-0.5">
    <!-- A new tab: the same one would ask to discard what is typed (Tech-spec 37 D2) -->
    <RouterLink
      v-if="to"
      :to="to"
      target="_blank"
      rel="noopener"
      class="w-fit rounded text-sm font-medium text-text hover:text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      {{ line.itemName }}<span class="sr-only"> (abre em nova aba)</span>
    </RouterLink>
    <span v-else class="text-sm font-medium text-text">{{ line.itemName }}</span>
    <!-- The detail line of the Figma ("(Shimeji/Paris)") carries the kind and the warnings (D7) -->
    <p data-part="line-detail" class="flex flex-wrap gap-x-2 text-2xs">
      <span v-if="line.kind === 'semi_prepared'" class="text-text-muted">Preparo</span>
      <span v-if="!line.isActive" class="font-semibold text-danger">Insumo inativo</span>
      <span v-if="missingCost" class="font-semibold text-amber">Sem custo registrado</span>
    </p>
  </div>
</template>
