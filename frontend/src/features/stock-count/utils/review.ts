// Review and result (Stock-Count 11 and 19): signed values, labels in the count, pendings,
// warnings and the alerts of an item.
import type {
  CountWarning,
  ExecutionEvent,
  ExecutionItem,
  Pending,
  ResultItem,
  Unit,
} from '@/features/stock-count/types'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'
import { UNIT_LABELS } from '@/features/stock-count/constants'
import { potAcceptedDetailsSchema } from '@/features/stock-count/schemas/event.schema'
import { formatDate, localDay, weekdayDay } from './days'
import { instantTime } from './executions'

const MINUS = '\u2212'

/** Shortage red, surplus green, zero neutral (§9.4): never a red value without its sign. */
export function adjustmentTone(value: string | null | undefined): 'danger' | 'success' | 'neutral' {
  if (value === null || value === undefined) return 'neutral'
  const sign = compareDecimal(value, '0')
  return sign < 0 ? 'danger' : sign > 0 ? 'success' : 'neutral'
}

/**
 * A signed value as the review shows it: "−7 un", "+3 un" or "igual"; "−14,58%"; "−R$ 87,50",
 * "+R$ 38,00" or "R$ 0,00". The minus is the typographic one.
 */
export function formatSigned(value: string, kind: 'quantity' | 'percent' | 'money', unit?: string): string {
  const sign = compareDecimal(value, '0')
  const magnitude = value.replace(/^-/, '')
  const prefix = sign < 0 ? MINUS : sign > 0 ? '+' : ''
  switch (kind) {
    case 'quantity':
      return sign === 0 ? 'igual' : `${prefix}${formatDecimal(magnitude)}${unit ? ` ${UNIT_LABELS[unit as Unit] ?? unit}` : ''}`
    case 'percent':
      return `${prefix}${formatDecimal(magnitude, { minPlaces: 2, maxPlaces: 2 })}%`
    case 'money':
      return `${prefix}${formatMoney(magnitude)}`
  }
}
/** The lots whose new label waits for its print, read from the pots accepted above their balance (Stock-Count 32 Revisão 14). */
export function pendingReprintLots(events: ExecutionEvent[]): string[] {
  const lots = events.flatMap((event) => {
    if (event.event_type !== 'pot_accepted') return []
    const details = potAcceptedDetailsSchema.safeParse(event.details)
    return details.success && details.data.reissue_label === true && details.data.label_pending === true ? [details.data.lot_code] : []
  })
  return [...new Set(lots)]
}

export interface LabelTotals {
  labels: number
  pots: number
}

/**
 * The labels read and the pots weighed of the whole count and of each group, summed from the items
 * (the execution has no such count; an item in two groups counts in both).
 */
export function labelTotals(items: Pick<ExecutionItem, 'labels_read' | 'pots_weighed' | 'groups'>[]): {
  total: LabelTotals
  byGroup: Map<string, LabelTotals>
} {
  const total: LabelTotals = { labels: 0, pots: 0 }
  const byGroup = new Map<string, LabelTotals>()
  for (const item of items) {
    total.labels += item.labels_read
    total.pots += item.pots_weighed
    for (const group of item.groups) {
      const current = byGroup.get(group.id) ?? { labels: 0, pots: 0 }
      byGroup.set(group.id, { labels: current.labels + item.labels_read, pots: current.pots + item.pots_weighed })
    }
  }
  return { total, byGroup }
}

/** "13 etiquetas · 3 potes", "28 etiquetas lidas" or "sem etiquetas" (E02b). Pots are labels too. */
export function labelsText({ labels, pots }: LabelTotals): string {
  if (labels === 0) return 'sem etiquetas'
  const read = `${labels} ${labels === 1 ? 'etiqueta' : 'etiquetas'}`
  if (pots === 0) return `${read} ${labels === 1 ? 'lida' : 'lidas'}`
  return `${read} · ${pots} ${pots === 1 ? 'pote' : 'potes'}`
}

/** The cut of the finalization (E03; decision 204): the first one is now; a new one keeps the one written. */
export function cutText(cutAt: string | null, now: Date): string {
  // F11: the first finalization writes the cut when it arrives, not when the dialog opened
  if (cutAt === null) return `ao finalizar, hoje (${formatDate(now.toISOString())})`
  return `${formatDate(cutAt)} às ${instantTime(cutAt)}`
}

// --- pendings and warnings of the review (Stock-Count 19 §9.6) ---------------------------------------

const RECOUNT_REASONS: Record<NonNullable<Pending['reason']>, string> = {
  other_count: 'o estoque mudou depois que você contou (outra contagem gravou este insumo)',
  reversal: 'o estoque mudou depois que você contou (um estorno)',
  unexplained_line: 'um movimento sem explicação mudou este insumo',
  unlotted_changed: 'o sem lote mudou durante a medição',
  no_marker: 'a medição é de antes da série: meça de novo',
}

/** The second line of a pending card (F14). */
export function pendingReason(pending: Pending, unit: string | null): string {
  switch (pending.kind) {
    case 'recount':
      return pending.reason ? RECOUNT_REASONS[pending.reason] : 'peça a recontagem deste insumo'
    case 'surplus_above_tolerance':
      return pending.tolerance === null ? 'sobra acima da tolerância' : `sobra acima da tolerância de ${quantityText(pending.tolerance, unit)}`
    case 'used_label_found':
      return 'Já usada e achada na geladeira'
    case 'pot_irregular':
      return 'peso do pote acima do saldo'
  }
}

/** The title of a pending card: the item, or "{porção} de {insumo}" for a label. */
export function pendingTitle(pending: Pending): string {
  return pending.kind === 'used_label_found' && pending.label ? `${pending.label.label} de ${pending.item.name}` : pending.item.name
}

/** The kinds of a pending, as the F06 says them. */
export const NEW_PENDING_TEXTS: Record<string, { title: (name: string) => string; text: string }> = {
  recount: { title: (name) => `${name}: meça de novo`, text: 'O estoque deste insumo mudou depois que você contou.' },
  surplus_above_tolerance: { title: (name) => `${name}: sobra acima da tolerância`, text: 'Resolva a sobra antes de validar.' },
  used_label_found: { title: (name) => `${name}: etiqueta usada achada`, text: 'Devolva ou justifique a etiqueta.' },
}

/** A quantity in the display unit: "0,6 kg". */
export function quantityText(value: string, unit: string | null): string {
  const text = formatDecimal(value, { maxPlaces: 3 })
  return unit ? `${text} ${UNIT_LABELS[unit as Unit] ?? unit}` : text
}

/** One warning of the review (F16): the title and the text. */
export function warningText(warning: CountWarning, cutAt: string, unit: string | null): { title: string; text: string } {
  const item = warning.item?.name ?? ''
  const order = warning.order?.code ?? ''
  switch (warning.kind) {
    case 'consumption_below_estimate':
      return {
        title: `Consumo real abaixo do estimado: ${item}`,
        text: `Saíram ${quantityText(warning.real ?? '0', unit)} e as OPs estimam ${quantityText(warning.estimated ?? '0', unit)}. Falta lançar uma compra?`,
      }
    case 'order_open_at_cut':
      return { title: `${order} aberta no corte`, text: 'O que já foi retirado aparece nesta semana e se corrige na seguinte.' }
    case 'order_completed_while_measuring':
      return { title: `${order} concluída durante a medição`, text: 'O semi produzido é da semana do corte em que a OP concluiu.' }
    case 'recounted_after_cut':
      return { title: `${item} recontado depois do corte`, text: 'A diferença depois do corte se corrige na semana seguinte.' }
    case 'purchase_after_marker':
      return { title: `Entrada lançada depois da contagem: ${item}`, text: purchaseText(warning, cutAt, unit) }
  }
}

/** "{item}, {q}, recebida antes: entra no esperado." or "recebida depois: fica para a semana seguinte." */
export function purchaseText(warning: CountWarning, cutAt: string, unit: string | null): string {
  const before = enteredExpected(warning, cutAt)
  return `${warning.item?.name ?? ''}, ${quantityText(warning.real ?? '0', unit)}, ${before ? 'recebida antes: entra no esperado.' : 'recebida depois: fica para a semana seguinte.'}`
}

/** A purchase received before the cut enters the expected of the item ("15 + entrada 10"). */
export const enteredExpected = (warning: CountWarning, cutAt: string): boolean =>
  warning.kind === 'purchase_after_marker' && warning.received_at !== null && new Date(warning.received_at) <= new Date(cutAt)

/** "15 kg + entrada 10": the expected of the marker and the entries received before the cut. */
export function expectedWithEntry(expected: string, entry: number): string {
  const marker = Number(expected) - entry
  return `${formatDecimal(marker.toFixed(3), { maxPlaces: 3 })} + entrada ${formatDecimal(entry.toFixed(3), { maxPlaces: 3 })}`
}

/** The cut of the review: "Ter 24/11 · 11:10" (F01b, F05). */
export function cutMoment(cutAt: string): string {
  return `${weekdayDay(localDay(new Date(cutAt)))} · ${instantTime(cutAt)}`
}

/** A seal of the column "Alertas" (F01b; Stock-Count 19 §9.5). */
export interface ItemAlert {
  tone: 'danger' | 'success' | 'amber' | 'neutral'
  text: string
}

/** The seals the row of the result carries by itself: the surplus status and the missing cost. */
export function resultAlerts(item: Pick<ResultItem, 'surplus_status' | 'cost_missing'>): ItemAlert[] {
  const alerts: ItemAlert[] = []
  if (item.surplus_status === 'within_tolerance') alerts.push({ tone: 'success', text: 'Dentro da tolerância' })
  if (item.surplus_status === 'accepted') alerts.push({ tone: 'success', text: 'Sobra aceita' })
  if (item.cost_missing) alerts.push({ tone: 'amber', text: 'Sem custo' })
  return alerts
}

/** The seal of a pending of the review, by its kind and its resolution on the screen. */
export function pendingAlert(pending: Pick<Pending, 'kind'>, resolved: boolean): ItemAlert {
  if (pending.kind === 'recount') return { tone: 'danger', text: 'Recontagem pendente' }
  if (pending.kind === 'surplus_above_tolerance')
    return resolved ? { tone: 'success', text: 'Sobra aceita' } : { tone: 'danger', text: 'Sobra acima da tolerância' }
  return resolved ? { tone: 'success', text: 'Etiqueta resolvida' } : { tone: 'amber', text: 'Etiqueta usada achada' }
}
