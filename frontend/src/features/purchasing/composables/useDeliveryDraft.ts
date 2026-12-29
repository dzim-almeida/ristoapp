import { computed, ref } from 'vue'

import type { DeliveryLineValues, PurchaseItem, SupplierOrder } from '../types'
import { orderKey } from '../utils'

/** "8.000" → "8", "1.500" → "1.5": the quantity as it is typed. */
function typed(quantity: string): string {
  return quantity.includes('.') ? quantity.replace(/0+$/, '').replace(/\.$/, '') : quantity
}

/**
 * The Pedido being received (Purchasing 08 §8.4): one at a time. `openFor` builds a line per pending item with the
 * ordered quantity, a blank value and "Não veio" off; an inactive supplier opens with "Receber sem fornecedor" on.
 */
export function useDeliveryDraft() {
  const activeKey = ref<string | null>(null)
  const order = ref<SupplierOrder | null>(null)
  const items = ref<PurchaseItem[]>([])
  const lines = ref<DeliveryLineValues[]>([])
  const withoutSupplier = ref(false)
  let initial: DeliveryLineValues[] = []
  let initialWithout = false

  function openFor(next: SupplierOrder, pending: PurchaseItem[]): void {
    activeKey.value = orderKey(next)
    order.value = next
    items.value = pending
    lines.value = pending.map((each) => ({ purchaseItemId: each.id, missed: false, quantity: typed(each.quantity), totalValue: '' }))
    initial = lines.value.map((each) => ({ ...each }))
    withoutSupplier.value = next.supplier !== null && !next.supplier.is_active
    initialWithout = withoutSupplier.value
  }

  function close(): void {
    activeKey.value = null
    order.value = null
    items.value = []
    lines.value = []
    withoutSupplier.value = false
    initial = []
  }

  const isDirty = computed(
    () =>
      activeKey.value !== null &&
      (withoutSupplier.value !== initialWithout ||
        lines.value.some((line, index) => {
          const start = initial[index]
          return line.missed || line.totalValue !== '' || line.quantity !== start?.quantity
        })),
  )

  return { activeKey, order, items, lines, withoutSupplier, isDirty, openFor, close }
}
