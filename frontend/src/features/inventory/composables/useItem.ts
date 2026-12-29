import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { Item } from '../types'

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** An id that is not a UUID is "not found" without asking the API (Inventory 08 §5). */
export const isItemId = (value: string): boolean => UUID.test(value)

/** The item of the detail page (Inventory 08 §8.2). `enabled` is off for the cook (Inventory 41). */
export function useItem(itemId: Ref<string>, enabled: Ref<boolean> = computed(() => true)) {
  const valid = computed(() => isItemId(itemId.value))
  const query = useQuery({
    queryKey: computed(() => inventoryKeys.item(itemId.value)),
    queryFn: () => inventoryService.getItem(itemId.value),
    enabled: computed(() => valid.value && enabled.value),
  })

  const apiError = computed(() => (query.error.value ? toApiError(query.error.value) : null))

  return {
    query,
    item: computed<Item | undefined>(() => query.data.value),
    /** Invalid id, or the item is gone (also after an action found it gone). */
    notFound: computed(() => !valid.value || apiError.value?.code === 'ITEM_NOT_FOUND'),
    /** Message of another failure (network, 5xx), shown with "Tentar novamente". */
    loadError: computed(() => (apiError.value && apiError.value.code !== 'ITEM_NOT_FOUND' ? apiError.value.message : null)),
  }
}

/** What every write of the detail does with the cache and the session (Inventory 08 §8.2). */
export function useItemCache() {
  const queryClient = useQueryClient()
  const router = useRouter()
  const auth = useAuthStore()

  const historyKey = (itemId: string) => [...inventoryKeys.item(itemId), 'history']

  /** A write that answers the item: no flash on the page, the history shows it at once. */
  function apply(item: Item): void {
    queryClient.setQueryData(inventoryKeys.item(item.id), item)
    // The lists and the summary refetch when the overview mounts again
    void queryClient.invalidateQueries({ queryKey: inventoryKeys.all, refetchType: 'none' })
    void queryClient.invalidateQueries({ queryKey: historyKey(item.id) })
  }

  /** A write without body, or a state that changed meanwhile: ask the item again. */
  async function refresh(itemId: string): Promise<void> {
    void queryClient.invalidateQueries({ queryKey: inventoryKeys.all, refetchType: 'none' })
    await queryClient.invalidateQueries({ queryKey: inventoryKeys.item(itemId) })
  }

  /** The item was deleted: nothing of it stays in the cache. */
  function forget(itemId: string): void {
    queryClient.removeQueries({ queryKey: inventoryKeys.item(itemId) })
    void queryClient.invalidateQueries({ queryKey: inventoryKeys.all, refetchType: 'none' })
  }

  /** 403 FORBIDDEN_ROLE: a fresh session tells; true when the screen must stop (as Inventory 07). */
  async function lostTheRole(): Promise<boolean> {
    try {
      await auth.refresh()
    } catch {
      return true // the session dropped: the auth guard goes to the login
    }
    if (auth.hasRole('admin', 'stockist')) return false
    await router.replace({ name: 'forbidden' })
    return true
  }

  return { apply, refresh, forget, lostTheRole }
}
