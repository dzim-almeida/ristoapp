import { computed, ref } from 'vue'

import { SUPPLIERS_PER_ITEM_MAX } from '../constants'
import type { NewItemSupplier, SupplierOption } from '../types'

/**
 * The suppliers chosen on the registration form (Inventory 58 §8.1). Local state of the screen, outside the
 * TanStack Form: a list of objects found by a search is not a field, and `ItemFormValues` also serves the
 * edition and the base unit change (D2).
 */
export function useNewItemSuppliers() {
  const rows = ref<NewItemSupplier[]>([])
  const atLimit = computed(() => rows.value.length >= SUPPLIERS_PER_ITEM_MAX)

  /** False when the supplier is already there or the list is full. */
  function add(option: SupplierOption): boolean {
    if (atLimit.value || rows.value.some((row) => row.supplierId === option.id)) return false
    rows.value = [...rows.value, { supplierId: option.id, name: option.name, vendorName: option.primary_vendor?.name ?? null, price: null }]
    return true
  }

  function remove(supplierId: string): void {
    rows.value = rows.value.filter((row) => row.supplierId !== supplierId)
  }

  function setPrice(supplierId: string, price: string | null): void {
    rows.value = rows.value.map((row) => (row.supplierId === supplierId ? { ...row, price } : row))
  }

  /** The unit changed: a price per kg is not a price per g. True when a typed price was cleared. */
  function clearPrices(): boolean {
    const had = rows.value.some((row) => row.price !== null)
    if (had) rows.value = rows.value.map((row) => ({ ...row, price: null }))
    return had
  }

  function clear(): void {
    rows.value = []
  }

  return { rows, atLimit, add, remove, setPrice, clearPrices, clear }
}
