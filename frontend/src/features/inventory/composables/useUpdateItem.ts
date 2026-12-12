import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { toUpdateItemPayload } from '../schemas/item-edit.schema'
import { inventoryService } from '../service'
import type { Item, ItemFormValues } from '../types'
import { reloadChoices, toFeedback, type ItemFeedback } from './useCreateItem'
import { useItemCache } from './useItem'

/** The saved item; what to show; or nothing to show (gone: the page shows "not found"). */
export type ItemSaveResult = { item: Item } | { feedback: ItemFeedback } | { gone: true } | null

/** Save the registration data (Inventory 08 §10.1). */
export function useUpdateItem() {
  const cache = useItemCache()
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: (run: () => Promise<Item>) => run(), gcTime: 0 })

  async function run(itemId: string, work: () => Promise<Item>): Promise<ItemSaveResult> {
    try {
      const item = await mutation.mutateAsync(work)
      cache.apply(item)
      return { item }
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'FORBIDDEN_ROLE' && (await cache.lostTheRole())) return null
      if (apiError.code === 'ITEM_NOT_FOUND') {
        await cache.refresh(itemId)
        return { gone: true }
      }
      // The item became a recipe's semi-prepared item meanwhile: the page shows it locked
      if (apiError.code === 'SEMI_PREPARED_MANAGED_BY_RECIPE') await cache.refresh(itemId)
      reloadChoices(queryClient, apiError.code)
      return { feedback: toFeedback(apiError) }
    } finally {
      mutation.reset()
    }
  }

  /** Only what changed goes (§7.1); the view does not call it without a change. */
  function save(item: Item, values: ItemFormValues): Promise<ItemSaveResult> {
    return run(item.id, () => inventoryService.updateItem(item.id, toUpdateItemPayload(item, values)))
  }

  return { save, isPending: computed(() => mutation.isPending.value) }
}
