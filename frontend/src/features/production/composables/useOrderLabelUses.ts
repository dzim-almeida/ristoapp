// The readings of an order (Production 21 §9.3): the ones still out (they stop the cancellation
// without use), the semi-prepared items of the recipe without any reading (the warning of C05 and
// C06), and the caption of the section.
import { computed, type Ref } from 'vue'

import { compareDecimal } from '@/shared/utils/decimal'

import type { LabelUse, Order, OrderItem } from '../types'

export interface OrderLabelUses {
  /** Read and not all given back: "Devolver" and the cancellation without use (C07). */
  active: LabelUse[]
  /** Semi-prepared items with nothing read: "Origem não informada" at completion (C05, C06). */
  unread: OrderItem[]
  /** "{n} etiquetas · cada leitura já saiu do estoque", counting the active readings. */
  caption: string
}

export function orderLabelUses(order: Pick<Order, 'items' | 'label_uses'>): OrderLabelUses {
  const active = order.label_uses.filter((use) => compareDecimal(use.remaining_quantity, '0') > 0)
  const unread = order.items.filter(
    (row) => row.item.kind === 'semi_prepared' && (row.read_quantity === null || compareDecimal(row.read_quantity, '0') <= 0),
  )
  const count = active.length
  const caption = `${count} ${count === 1 ? 'etiqueta' : 'etiquetas'} · cada leitura já saiu do estoque`
  return { active, unread, caption }
}

export function useOrderLabelUses(order: Ref<Order | null>) {
  return computed(() => (order.value ? orderLabelUses(order.value) : null))
}

/**
 * "Origem corrigida" (C09): who gave back which label and the one read in its place, from the
 * readings of the order. Null when nothing was given back after the completion.
 */
export function correctionNotice(order: Pick<Order, 'label_uses'>): string | null {
  const returned = [...order.label_uses]
    .reverse()
    .find((use) => compareDecimal(use.remaining_quantity, '0') <= 0 && use.returns.some((entry) => entry.kind === 'return'))
  if (!returned) return null
  const entry = [...returned.returns].reverse().find((line) => line.kind === 'return')!
  const replacement = order.label_uses.find(
    (use) =>
      use.id !== returned.id &&
      use.lot.item_name === returned.lot.item_name &&
      compareDecimal(use.remaining_quantity, '0') > 0 &&
      new Date(use.used_at) >= new Date(returned.used_at),
  )
  const time = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' }).format(new Date(entry.created_at))
  const read = replacement ? ` e leu a ${replacement.portion_label}` : ''
  return `${entry.actor_name} devolveu a ${returned.portion_label} do ${returned.lot.item_name} (${returned.lot.code}) às ${time}${read}. O custo e a validade impressa deste lote não mudam.`
}
