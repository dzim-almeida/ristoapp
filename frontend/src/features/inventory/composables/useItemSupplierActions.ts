import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { inventoryKeys, ITEM_SUPPLIER_NOTICES, ITEM_SUPPLIER_SAVE_ERROR } from '../constants'
import { inventoryService } from '../service'
import type { Item, ItemSupplier } from '../types'
import { useItemCache } from './useItem'
import type { Confirmation } from './useItemStatusActions'

/** A notice for the page, or nothing (the role was lost, or the screen is leaving). */
export type SupplierOutcome = { notice: string; tone: 'success' | 'danger' } | null

/** `outcome`: it ended, the dialog closes. `error`: it stays open. `fields`: a message under the price. */
export type SupplierResult =
  | { outcome: SupplierOutcome }
  | { error: string; dropSupplier?: boolean }
  | { fields: { price?: string } }

const danger = (notice: string): { outcome: SupplierOutcome } => ({ outcome: { notice, tone: 'danger' } })

/** Link, change the price of and unlink a supplier of the item, one at a time (Inventory 56 §8.5). */
export function useItemSupplierActions() {
  const queryClient = useQueryClient()
  const cache = useItemCache()
  const mutation = useMutation({ mutationFn: (write: () => Promise<void>) => write(), gcTime: 0 })
  const running = ref(false)

  const target = ref<{ item: Item; row: ItemSupplier } | null>(null)
  const dialogError = ref<string | null>(null)

  /** The list shows what the server has: it is read again after a write and after a changed state (D5). */
  async function reload(itemId: string): Promise<void> {
    await queryClient.invalidateQueries({ queryKey: inventoryKeys.itemSuppliers(itemId) })
  }

  async function handle(item: Item, error: unknown): Promise<SupplierResult> {
    const api = toApiError(error)
    switch (api.code) {
      case 'FORBIDDEN_ROLE':
        return (await cache.lostTheRole()) ? { outcome: null } : { error: api.message }
      case 'ITEM_NOT_FOUND':
        // The page turns into "Insumo não encontrado"
        await cache.refresh(item.id)
        return { outcome: null }
      case 'SUPPLIER_NOT_FOUND':
        await reload(item.id)
        return danger(ITEM_SUPPLIER_NOTICES.supplierGone)
      case 'SUPPLIER_ITEM_ALREADY_LINKED':
        await reload(item.id)
        return danger(ITEM_SUPPLIER_NOTICES.alreadyLinked)
      case 'SUPPLIER_ITEM_NOT_FOUND':
        await reload(item.id)
        return danger(ITEM_SUPPLIER_NOTICES.notLinked)
      case 'ITEM_SUPPLIER_LIMIT_REACHED':
        await reload(item.id)
        return danger(api.message)
      case 'ITEM_INACTIVE':
      case 'SEMI_PREPARED_SUPPLIER_NOT_ALLOWED':
        await Promise.all([cache.refresh(item.id), reload(item.id)])
        return danger(api.message)
      case 'SUPPLIER_INACTIVE':
        return { error: api.message, dropSupplier: true }
      case 'VALIDATION_ERROR':
        return api.fields.price ? { fields: { price: api.fields.price } } : { error: api.message }
      default:
        return { error: ITEM_SUPPLIER_SAVE_ERROR }
    }
  }

  async function perform(item: Item, write: () => Promise<void>, notice: string): Promise<SupplierResult> {
    if (running.value) return { outcome: null } // one action at a time
    running.value = true
    try {
      await mutation.mutateAsync(write)
      await reload(item.id)
      return { outcome: { notice, tone: 'success' } }
    } catch (error) {
      return await handle(item, error)
    } finally {
      running.value = false
    }
  }

  const link = (item: Item, supplierId: string, price: string | null) =>
    perform(item, () => inventoryService.linkSupplier(supplierId, item.id, price), ITEM_SUPPLIER_NOTICES.linked)

  const setPrice = (item: Item, row: ItemSupplier, price: string | null) =>
    perform(item, () => inventoryService.setSupplierPrice(row.supplier.id, item.id, price), ITEM_SUPPLIER_NOTICES.priceSaved)

  // --- unlink, with a confirmation (D4) -----------------------------------------------------

  function request(item: Item, row: ItemSupplier): void {
    dialogError.value = null
    target.value = { item, row }
  }

  function cancel(): void {
    target.value = null
    dialogError.value = null
  }

  const confirmation = computed<Confirmation | null>(() =>
    target.value
      ? {
          title: `Desvincular ${target.value.row.supplier.name}?`,
          body: 'O insumo deixa de aparecer nas Entradas e nas compras deste fornecedor. O histórico de preços fica guardado.',
          confirmLabel: 'Desvincular',
          tone: 'danger',
        }
      : null,
  )

  async function confirm(): Promise<SupplierOutcome> {
    const current = target.value
    if (!current) return null
    const { item, row } = current
    const result = await perform(item, () => inventoryService.unlinkSupplier(row.supplier.id, item.id), ITEM_SUPPLIER_NOTICES.unlinked)
    if ('outcome' in result) {
      cancel()
      return result.outcome
    }
    dialogError.value = 'error' in result ? result.error : ITEM_SUPPLIER_SAVE_ERROR
    return null
  }

  return {
    link,
    setPrice,
    request,
    confirm,
    cancel,
    confirmation,
    dialogError,
    busy: computed(() => running.value),
  }
}
