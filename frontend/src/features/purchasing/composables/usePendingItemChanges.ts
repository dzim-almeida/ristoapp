import { computed, ref } from 'vue'

import { compareDecimal } from '@/shared/utils/decimal'

import { SUPPLIER_SAVE_ITEM_CHANGES_MAX } from '../constants'
import type { PendingItemChanges, SupplierItemRef } from '../types'
import { pendingOperations } from '../utils'

function samePrice(a: string | null, b: string | null): boolean {
  if (a === null || b === null) return a === b
  return compareDecimal(a, b) === 0
}

/**
 * The local diff of links, prices and unlinks (Purchasing 04 §8.5, D1): form state, outside the query cache.
 * Each item is in one of the three lists at most; a new operation only enters while there is room
 * (100 per save), but changing the price of an item that already has one always can.
 */
export function usePendingItemChanges() {
  const changes = ref<PendingItemChanges>({ link: [], setPrice: [], unlink: [] })
  const operations = computed(() => pendingOperations(changes.value))
  const atLimit = computed(() => operations.value >= SUPPLIER_SAVE_ITEM_CHANGES_MAX)

  const isLinkPending = (itemId: string) => changes.value.link.some((pending) => pending.item.id === itemId)
  const hasOperation = (itemId: string) =>
    isLinkPending(itemId) ||
    changes.value.setPrice.some((pending) => pending.itemId === itemId) ||
    changes.value.unlink.some((pending) => pending.itemId === itemId)

  /** False when the item is already pending or there is no room. */
  function linkItem(item: SupplierItemRef, price: string | null): boolean {
    if (hasOperation(item.id) || atLimit.value) return false
    changes.value.link.push({ item, price })
    return true
  }

  /**
   * A new price for a linked row (`serverPrice` is the saved one) or for a row still to be linked.
   * The saved price again removes the operation: it went back to what it was.
   */
  function setPrice(target: { itemId: string; serverPrice: string | null }, price: string | null, page: number): boolean {
    const pendingLink = changes.value.link.find((pending) => pending.item.id === target.itemId)
    if (pendingLink) {
      pendingLink.price = price
      return true
    }
    const existing = changes.value.setPrice.findIndex((pending) => pending.itemId === target.itemId)
    if (samePrice(price, target.serverPrice)) {
      if (existing >= 0) changes.value.setPrice.splice(existing, 1)
      return true
    }
    if (existing >= 0) {
      changes.value.setPrice[existing] = { itemId: target.itemId, price, page }
      return true
    }
    if (hasOperation(target.itemId) || atLimit.value) return false
    changes.value.setPrice.push({ itemId: target.itemId, price, page })
    return true
  }

  function removeLink(itemId: string): void {
    changes.value.link = changes.value.link.filter((pending) => pending.item.id !== itemId)
  }

  /** Unlinks a saved row; its price operation goes away (the link goes, the price with it). */
  function unlink(itemId: string, page: number): boolean {
    if (changes.value.unlink.some((pending) => pending.itemId === itemId)) return true
    const hadPrice = changes.value.setPrice.some((pending) => pending.itemId === itemId)
    if (!hadPrice && atLimit.value) return false
    changes.value.setPrice = changes.value.setPrice.filter((pending) => pending.itemId !== itemId)
    changes.value.unlink.push({ itemId, page })
    return true
  }

  function undoUnlink(itemId: string): void {
    changes.value.unlink = changes.value.unlink.filter((pending) => pending.itemId !== itemId)
  }

  function clear(): void {
    changes.value = { link: [], setPrice: [], unlink: [] }
  }

  return { changes, operations, atLimit, isLinkPending, hasOperation, linkItem, setPrice, removeLink, unlink, undoUnlink, clear }
}
