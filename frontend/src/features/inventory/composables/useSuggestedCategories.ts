import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import { suggestedNotice } from '../utils'

export interface SuggestedOutcome {
  message: string
  tone: 'success' | 'danger'
}

/**
 * "Usar categorias sugeridas" (decision 13): the 6 categories of the plan, the existing ones
 * skipped by the API. Used by the category screen and by the empty select of the item
 * registration (Inventory 07). Returns the notice to show.
 */
export function useSuggestedCategories() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: () => inventoryService.createSuggestedCategories(), gcTime: 0 })

  async function suggest(): Promise<SuggestedOutcome> {
    try {
      const result = await mutation.mutateAsync()
      await queryClient.invalidateQueries({ queryKey: inventoryKeys.all })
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
