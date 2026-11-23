import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { RESOLVE_FAILED, SHORTFALL_GONE, salesKeys } from '../constants'
import { salesService } from '../service'
import type { Resolution } from '../types'

/** What the dialog does after a refused resolution (§6, §10). */
export interface ResolveFeedback {
  message: string
  /** The shortfall is gone: the dialog closes and the page says why. */
  close: boolean
}

/**
 * "Resolver divergência" (Sales 15 §8): one request at a time; success and an outdated row reload
 * the sales and the stock (the balance and the movements change, D6).
 */
export function useResolveShortfall() {
  const queryClient = useQueryClient()
  const resolving = ref(false)

  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: salesKeys.all })
    void queryClient.invalidateQueries({ queryKey: ['inventory'] })
  }

  async function resolve(itemId: string): Promise<{ resolution: Resolution } | { feedback: ResolveFeedback }> {
    resolving.value = true
    try {
      const resolution = await salesService.resolveShortfall(itemId)
      reload()
      return { resolution }
    } catch (failure) {
      const error = toApiError(failure)
      if (error.code === 'SHORTFALL_NOT_FOUND') {
        reload()
        return { feedback: { message: SHORTFALL_GONE, close: true } }
      }
      if (error.code === 'SHORTFALL_NOT_COVERED') {
        // The balance changed since the list: the row is read again
        reload()
        return { feedback: { message: error.message, close: false } }
      }
      return { feedback: { message: RESOLVE_FAILED, close: false } }
    } finally {
      resolving.value = false
    }
  }

  return { resolving, resolve }
}
