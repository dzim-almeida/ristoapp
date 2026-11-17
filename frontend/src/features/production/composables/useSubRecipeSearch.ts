import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import type { ComboboxOption } from '@/shared/components'

import { productionKeys, RECIPE_SEARCH_MIN, SEARCH_DEBOUNCE_MS } from '../constants'
import type { SubRecipeOption } from '../types'
import { useProductionApi } from './useProductionApi'

/** "Molho de Tomate Rústico" with "REC-001 · Bases, Molhos & Caldos" under it (§9.2). */
export function toComboboxOption(recipe: SubRecipeOption): ComboboxOption {
  // Without shelf life the opening refuses it (V5): the suggestion says so before the choice
  const blocked = recipe.has_shelf_life === false ? ' · Sem validade' : ''
  return { value: recipe.id, label: recipe.name, description: `${recipe.code} · ${recipe.category.name}${blocked}` }
}

/**
 * Active sub-recipes after a 300 ms pause, from 2 letters on (Production 05 §8). The recipes
 * already chosen leave the suggestions: a repeated one never enters the selection.
 */
export function useSubRecipeSearch(term: Ref<string>, chosenIds: Ref<string[]>) {
  const { api, key } = useProductionApi()
  const debounced = refDebounced(computed(() => term.value.trim()), SEARCH_DEBOUNCE_MS)
  const enabled = computed(() => debounced.value.length >= RECIPE_SEARCH_MIN)
  const query = useQuery({
    queryKey: computed(() => key(productionKeys.subRecipeSearch(debounced.value))),
    queryFn: () => api.searchSubRecipes(debounced.value),
    enabled,
    placeholderData: keepPreviousData,
  })
  return {
    /** The suggestions without shelf life, by id: the screen refuses them with the warning (V5). */
    withoutShelfLife: computed(
      () => new Map((query.data.value ?? []).filter((recipe) => recipe.has_shelf_life === false).map((recipe) => [recipe.id, recipe.name])),
    ),
    options: computed(() =>
      enabled.value
        ? (query.data.value ?? []).filter((recipe) => !chosenIds.value.includes(recipe.id)).map(toComboboxOption)
        : [],
    ),
    // Also while the pause runs: the list says "Buscando..." instead of the old results
    loading: computed(
      () => term.value.trim().length >= RECIPE_SEARCH_MIN && (term.value.trim() !== debounced.value || query.isFetching.value),
    ),
  }
}
