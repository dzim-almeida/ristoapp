import { useMutation } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { toBaseUnitChangePayload } from '../schemas/base-unit-change.schema'
import { inventoryService } from '../service'
import type { Item, ItemFormValues } from '../types'
import { toFeedback, type ItemFeedback } from './useCreateItem'
import { useItemCache } from './useItem'

/**
 * The changed item; field errors; the item can no longer change its base (the page shows the
 * message and "Voltar para o insumo"); or nothing (the role was lost).
 */
export type BaseUnitChangeResult = { item: Item } | { feedback: ItemFeedback } | { blocked: string } | null

/** Sends the base unit change (Inventory 08 §9.7). */
export function useBaseUnitChange() {
  const cache = useItemCache()
  const mutation = useMutation({
    mutationFn: ({ itemId, values }: { itemId: string; values: ItemFormValues }) =>
      inventoryService.changeBaseUnit(itemId, toBaseUnitChangePayload(values)),
    gcTime: 0,
  })

  async function submit(itemId: string, values: ItemFormValues): Promise<BaseUnitChangeResult> {
    try {
      const item = await mutation.mutateAsync({ itemId, values })
      cache.apply(item)
      return { item }
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'FORBIDDEN_ROLE' && (await cache.lostTheRole())) return null
      if (['ITEM_NOT_NEWLY_CREATED', 'ITEM_INACTIVE', 'ITEM_NOT_FOUND'].includes(apiError.code)) {
        // The state changed while the page was open: the detail asks the item again
        await cache.refresh(itemId)
        return { blocked: apiError.message }
      }
      return { feedback: toFeedback(apiError) }
    } finally {
      mutation.reset()
    }
  }

  return { submit, isPending: computed(() => mutation.isPending.value) }
}
