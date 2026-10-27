import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import { suggestedNotice } from '../utils'

export interface SuggestedOutcome {
  message: string
  tone: 'success' | 'danger'
}

/**
 * "Usar categorias sugeridas" (decision 25): the six categories of the plan, the existing
 * ones skipped by the API. Returns the notice to show.
 */
export function useSuggestedRecipeCategories() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: () => recipesService.createSuggestedCategories(), gcTime: 0 })

  async function suggest(): Promise<SuggestedOutcome> {
    try {
      const result = await mutation.mutateAsync()
      await queryClient.invalidateQueries({ queryKey: recipeKeys.all })
      return { message: suggestedNotice(result), tone: 'success' }
    } catch (error) {
      // CATEGORY_LIMIT_REACHED, network, 5xx: the API message
      return { message: toApiError(error).message, tone: 'danger' }
    } finally {
      mutation.reset()
    }
  }

  return { suggest, pending: computed(() => mutation.isPending.value) }
}
