import { computed } from 'vue'

import type { PurchasesPending } from '../schemas/purchases-pending.schema'
import type { Stock } from '../schemas/stock.schema'

import { usePurchasesPending } from './usePurchasesPending'
import { useStock } from './useStock'

export interface Alert {
  key: string
  text: string
  tone: 'danger' | 'amber'
}

function plural(count: number, one: string, many: string): string {
  return count === 1 ? `${count} ${one}` : `${count} ${many}`
}

/**
 * The alerts of the strip, in the order of decision 73. Zero and missing ones are left out. The
 * numbers come from the same answers as the cards below (decision 116): the strip never shows a number
 * the cards do not.
 */
export function buildAlerts(stock: Stock | undefined, pendings: PurchasesPending['pendings'] | undefined): Alert[] {
  const alerts: Alert[] = []
  if (stock && stock.below_minimum.out_of_stock > 0) {
    alerts.push({ key: 'out', text: plural(stock.below_minimum.out_of_stock, 'insumo zerado', 'insumos zerados'), tone: 'danger' })
  }
  if (stock && stock.expiry.expired > 0) {
    alerts.push({ key: 'expired', text: plural(stock.expiry.expired, 'lote vencido', 'lotes vencidos'), tone: 'danger' })
  }
  if (pendings && pendings.counts_awaiting_validation > 0) {
    alerts.push({ key: 'validation', text: plural(pendings.counts_awaiting_validation, 'contagem a validar', 'contagens a validar'), tone: 'amber' })
  }
  if (pendings && pendings.counts_overdue > 0) {
    alerts.push({ key: 'overdue', text: plural(pendings.counts_overdue, 'contagem atrasada', 'contagens atrasadas'), tone: 'amber' })
  }
  if (pendings && pendings.incomplete_closing) {
    alerts.push({ key: 'closing', text: 'Fechamento incompleto', tone: 'amber' })
  }
  return alerts
}

/** The strip's two queries: the stock (no cycle) and the pendings without the cycle of the purchases card. */
export function useAlertStrip() {
  const stock = useStock()
  const pendings = usePurchasesPending()

  const alerts = computed(() => buildAlerts(stock.data.value, pendings.data.value?.pendings))
  const failed = computed(() => stock.isError.value || pendings.isError.value)
  const loading = computed(() => (stock.isPending.value && !stock.data.value) || (pendings.isPending.value && !pendings.data.value))

  function retry() {
    if (stock.isError.value) void stock.refetch()
    if (pendings.isError.value) void pendings.refetch()
  }

  return { alerts, failed, loading, retry, retrying: computed(() => stock.isFetching.value || pendings.isFetching.value) }
}
