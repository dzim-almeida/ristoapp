import { useMutation } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { inventoryService } from '../service'
import type { Item } from '../types'
import { useItemCache } from './useItem'
import type { Confirmation } from './useItemStatusActions'

/** What the page shows after an action of the "Ações" menu. */
export type LifecycleOutcome =
  | { notice: string; tone: 'success' | 'danger' }
  | { deleted: string }
  | { gone: true }
  | null

/** inUse: the delete was refused because a recipe uses the item; deactivating is offered. */
type Pending = 'deactivate' | 'delete' | 'inUse'

/**
 * Deactivate, reactivate and delete the item of the detail page (Inventory 08 §10.3, §10.4).
 * The composable only calls the API and the cache; the page shows the notices and navigates.
 */
export function useItemLifecycle() {
  const cache = useItemCache()
  // body: the API message of an item in use, said in place of the delete text
  const pending = ref<{ kind: Pending; item: Item; body?: string } | null>(null)
  const dialogError = ref<string | null>(null)

  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  const confirmation = computed<Confirmation | null>(() => {
    const current = pending.value
    if (!current) return null
    if (current.kind === 'deactivate') {
      // The texts of the overview (Inventory 05 §10)
      return {
        title: `Inativar ${current.item.name}?`,
        body: 'O insumo sai da lista padrão e não recebe novos lançamentos. O saldo e o histórico são mantidos.',
        confirmLabel: 'Inativar',
        tone: 'danger',
      }
    }
    const deleteTexts: Confirmation = {
      title: `Excluir ${current.item.name}?`,
      body: 'O insumo, as embalagens e o estoque inicial serão excluídos. Esta ação não pode ser desfeita.',
      confirmLabel: 'Excluir',
      tone: 'danger',
    }
    // The API message in the delete dialog, and the button deactivates instead (Inventory 13 §6.4)
    return current.kind === 'inUse'
      ? { ...deleteTexts, body: current.body ?? '', confirmLabel: 'Inativar', tone: 'neutral' }
      : deleteTexts
  })

  /** Done; the API message to show; or what ends the action (item gone, role lost). */
  async function run(
    item: Item,
    work: () => Promise<unknown>,
  ): Promise<{ ok: true } | { error: string; code: string } | { stop: LifecycleOutcome }> {
    try {
      await mutation.mutateAsync(work)
      return { ok: true }
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'FORBIDDEN_ROLE' && (await cache.lostTheRole())) return { stop: null }
      if (apiError.code === 'ITEM_NOT_FOUND') {
        pending.value = null
        await cache.refresh(item.id)
        return { stop: { gone: true } }
      }
      // ITEM_NOT_NEWLY_CREATED, ITEM_INACTIVE: the state changed while the page was open
      if (['ITEM_NOT_NEWLY_CREATED', 'ITEM_INACTIVE', 'SEMI_PREPARED_MANAGED_BY_RECIPE'].includes(apiError.code)) {
        await cache.refresh(item.id)
      }
      return { error: apiError.message, code: apiError.code }
    } finally {
      mutation.reset()
    }
  }

  function request(kind: Pending, item: Item): void {
    if (busy.value) return
    dialogError.value = null
    pending.value = { kind, item }
  }

  /** Reactivating loses nothing and is undone with one click: no confirmation (§10.3). */
  async function reactivate(item: Item): Promise<LifecycleOutcome> {
    if (busy.value) return null
    let updated: Item | undefined
    const result = await run(item, async () => (updated = await inventoryService.setItemStatus(item.id, true)))
    if ('stop' in result) return result.stop
    if ('error' in result) return { notice: result.error, tone: 'danger' }
    if (updated) cache.apply(updated)
    return { notice: `${item.name} foi reativado.`, tone: 'success' }
  }

  async function confirm(): Promise<LifecycleOutcome> {
    const current = pending.value
    if (!current || busy.value) return null
    dialogError.value = null
    const { kind, item } = current
    let updated: Item | undefined
    const result = await run(item, async () => {
      if (kind === 'delete') await inventoryService.deleteItem(item.id)
      else updated = await inventoryService.setItemStatus(item.id, false)
    })
    if ('stop' in result) return result.stop
    if ('error' in result) {
      if (result.code === 'ITEM_IN_USE' && item.is_active) pending.value = { kind: 'inUse', item, body: result.error }
      else dialogError.value = result.error
      return null
    }
    pending.value = null
    if (kind === 'delete') {
      cache.forget(item.id)
      return { deleted: item.name }
    }
    if (updated) cache.apply(updated)
    return { notice: `${item.name} foi inativado.`, tone: 'success' }
  }

  function cancel(): void {
    if (busy.value) return
    pending.value = null
    dialogError.value = null
  }

  return {
    confirmOpen: computed(() => pending.value !== null),
    confirmation,
    dialogError,
    busy,
    request,
    reactivate,
    confirm,
    cancel,
  }
}
