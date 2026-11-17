import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { productionKeys } from '../constants'
import { PRODUCTION_OVERVIEW_ROUTE_NAME } from '../route'
import type { OperatorIdentity, OrderLinePayload } from '../types'
import { createdNotice } from '../utils'
import { useProductionApi } from './useProductionApi'

/** What the page does after a refused opening (Production 05 §10). */
export interface OpenFeedback {
  /** The message of the API, in the alert above the footer. */
  alert: string | null
  /** One line per item short of free stock (INSUFFICIENT_FREE_STOCK details). */
  details: string[]
  /** Errors of some cards, by index of the request. */
  lines: Record<number, { recipe?: string; quantity?: string }>
  /** The free stock changed between the preview and the opening. */
  reloadPreview: boolean
}

const LINE_FIELD = /^lines\.(\d+)\.(recipe_id|quantity)$/

export function toOpenFeedback(error: ApiError): OpenFeedback {
  const feedback: OpenFeedback = { alert: null, details: [], lines: {}, reloadPreview: false }
  if (error.code === 'INSUFFICIENT_FREE_STOCK') {
    return { ...feedback, alert: error.message, details: Object.values(error.fields), reloadPreview: true }
  }
  for (const [field, message] of Object.entries(error.fields)) {
    const match = LINE_FIELD.exec(field)
    if (!match) continue
    const index = Number(match[1])
    const key = match[2] === 'recipe_id' ? 'recipe' : 'quantity'
    feedback.lines[index] = { ...feedback.lines[index], [key]: message }
  }
  if (Object.keys(feedback.lines).length > 0) return feedback
  return { ...feedback, alert: error.message }
}

/**
 * Opens one order per card, all or nothing (decision 2). On success the production and stock
 * screens reload (reservations changed) and the page goes back to the overview with the codes.
 */
export function useOpenOrders() {
  const { api, key, routeName } = useProductionApi()
  const queryClient = useQueryClient()
  const router = useRouter()
  const mutation = useMutation({
    mutationFn: ({ lines, operator }: { lines: OrderLinePayload[]; operator?: OperatorIdentity }) =>
      operator ? api.openOrders(lines, operator) : api.openOrders(lines),
  })

  /** The operator: the cook declared as responsible, on the device (decision 47). */
  async function open(lines: OrderLinePayload[], operator?: OperatorIdentity): Promise<OpenFeedback | null> {
    try {
      const created = await mutation.mutateAsync({ lines, operator })
      void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
      void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
      await router.push({
        name: routeName(PRODUCTION_OVERVIEW_ROUTE_NAME),
        state: { productionNotice: createdNotice(created.map((order) => order.code)) },
      })
      return null
    } catch (error) {
      return toOpenFeedback(toApiError(error))
    }
  }

  return { open, isPending: computed(() => mutation.isPending.value) }
}
