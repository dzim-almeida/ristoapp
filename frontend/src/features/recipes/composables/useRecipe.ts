import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { recipeKeys } from '../constants'
import { useRecipesApi } from './useRecipesApi'
import type { Recipe } from '../types'

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** The recipe of the edition page; null id = a new recipe (Tech-spec 07 §5). */
export function useRecipe(recipeId: Ref<string | null>) {
  const { reader, scope } = useRecipesApi()
  const valid = computed(() => recipeId.value !== null && UUID.test(recipeId.value))
  const query = useQuery({
    queryKey: computed(() => [...scope, ...recipeKeys.recipe(recipeId.value ?? '')]),
    queryFn: () => reader.getRecipe(recipeId.value!),
    enabled: valid,
  })

  const apiError = computed(() => (query.error.value ? toApiError(query.error.value) : null))

  return {
    query,
    recipe: computed<Recipe | undefined>(() => query.data.value),
    /** An id that is not a UUID, or a recipe gone or of another company (404). */
    notFound: computed(() => (recipeId.value !== null && !valid.value) || apiError.value?.code === 'RECIPE_NOT_FOUND'),
    /** Message of another failure (network, 5xx), shown with "Tentar novamente". */
    loadError: computed(() =>
      apiError.value && apiError.value.code !== 'RECIPE_NOT_FOUND' ? apiError.value.message : null,
    ),
  }
}
