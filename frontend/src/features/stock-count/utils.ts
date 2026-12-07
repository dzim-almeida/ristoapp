import type { Role } from '@/features/auth/types'
import { toApiError } from '@/shared/api/errors'
import { addDecimal, compareDecimal, formatDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'

import { EXECUTION_ROUTE_NAME, OPERATIONAL_DAY_START_HOUR, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME, TIME_ZONE, UNIT_FACTORS, UNIT_LABELS, WEEKDAY_SHORT } from './constants'
import type { Cycle, CycleRevision } from './schemas/cmv.schema'
import { potAcceptedDetailsSchema } from './schemas/event.schema'
import type { MeasurementRowValues } from './schemas/measurement-form.schema'
import type { AccuracyBand, CountWarning, Pending, ExecutionEvent, ExecutionItem, ExecutionListEntry, ResultItem, TimelineEntry, Unit, GroupProgress, GroupStatus, HistoryPeriod, ItemBadge, ItemPackage, PeriodPreset, RoutineListEntry, RoutineSituation } from './types'

// --- days (Stock-Count 07 §9.2): the day of a routine is the local one in São Paulo ---------------

const dayFormat = new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE, year: 'numeric', month: '2-digit', day: '2-digit' })
const timeFormat = new Intl.DateTimeFormat('pt-BR', { timeZone: TIME_ZONE, hour: '2-digit', minute: '2-digit', hour12: false })

/** "YYYY-MM-DD" of an instant in São Paulo. */
export function localDay(instant: Date): string {
  return dayFormat.format(instant)
}

export const localToday = (now: Date): string => localDay(now)

/** A calendar day as a UTC date, so adding days and reading the weekday never cross a time zone. */
function calendar(day: string): Date {
  return new Date(`${day}T12:00:00Z`)
}

function addDays(day: string, days: number): string {
  const date = calendar(day)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

/** "Hoje" for today, otherwise "Qua 25/11". */
export function formatDay(day: string, now: Date): string {
  return day === localToday(now) ? 'Hoje' : weekdayDay(day)
}

/** "Ter 24/11", never "Hoje": the next dates of a routine (§9.2). */
export function weekdayDay(day: string): string {
  const [, month, date] = day.split('-')
  return `${WEEKDAY_SHORT[calendar(day).getUTCDay()]} ${date}/${month}`
}

/** An instant as "12/11/2026", the day in São Paulo. */
export function formatDate(instant: string): string {
  const [year, month, day] = localDay(new Date(instant)).split('-')
  return `${day}/${month}/${year}`
}

/** "08:30:00" → "08:30". */
export const formatTime = (time: string): string => time.slice(0, 5)

/** The period filter of the executions as days, today included (§9.3); the week starts on Monday. */
export function periodDays(period: PeriodPreset | null, now: Date): { dateFrom: string | null; dateTo: string | null } {
  if (period === null) return { dateFrom: null, dateTo: null }
  const today = localToday(now)
  switch (period) {
    case 'today':
      return { dateFrom: today, dateTo: today }
    case 'week':
      return { dateFrom: addDays(today, -((calendar(today).getUTCDay() + 6) % 7)), dateTo: today }
    case 'month':
      return { dateFrom: `${today.slice(0, 8)}01`, dateTo: today }
    case 'last-30':
      return { dateFrom: addDays(today, -29), dateTo: today }
  }
}

/** The period of the history of a routine as days (Stock-Count 09 §8): today included. */
export function historyDays(period: HistoryPeriod, now: Date): { dateFrom: string | null; dateTo: string | null } {
  if (period === 'all') return { dateFrom: null, dateTo: null }
  const today = localToday(now)
  return { dateFrom: addDays(today, period === 'last-30' ? -29 : -89), dateTo: today }
}

// --- routines --------------------------------------------------------------------------------------

/** The column "Ocorrência": the day, and the red overdue line under it (decision 10). */
export function occurrenceText(routine: RoutineListEntry, now: Date): { text: string; overdue: string | null } {
  if (routine.status === 'paused') return { text: '—', overdue: null }
  if (routine.overdue_date) {
    const missed = routine.not_performed_count
    const more = missed > 0 ? ` · +${missed} ${missed === 1 ? 'não realizada' : 'não realizadas'}` : ''
    return { text: formatDay(routine.overdue_date, now), overdue: `Atrasada${more}` }
  }
  const day = routine.startable_date ?? routine.next_date
  if (!day) return { text: '—', overdue: null }
  const text = formatDay(day, now)
  return { text: text === 'Hoje' ? `Hoje · ${formatTime(routine.scheduled_time)}` : text, overdue: null }
}

/** The second line of the column "Frequência": the days and the time ("Seg · 08:30"). */
export function scheduleText(routine: RoutineListEntry): string {
  const time = formatTime(routine.scheduled_time)
  switch (routine.frequency) {
    case 'daily':
      return time
    case 'weekly':
      return `${(routine.weekdays ?? []).map((weekday) => WEEKDAY_SHORT[weekday % 7]).join(', ')} · ${time}`
    case 'biweekly': {
      // The list has no anchor date: the weekday of the next occurrence stands for it
      const day = routine.overdue_date ?? routine.next_date
      return day ? `${WEEKDAY_SHORT[calendar(day).getUTCDay()]} · ${time}` : time
    }
    case 'monthly':
      // Day 31 falls on the last day of every month (decision 19)
      return routine.month_day === null || routine.month_day >= 31 ? 'Último dia' : `Dia ${routine.month_day}`
  }
}

/** The badge: paused, the open execution's status, or scheduled (an overdue routine stays scheduled). */
export function routineSituation(routine: RoutineListEntry): RoutineSituation {
  if (routine.status === 'paused') return 'paused'
  const open = routine.open_execution?.status
  if (open === 'in_progress' || open === 'awaiting_validation') return open
  return 'scheduled'
}

// --- executions ------------------------------------------------------------------------------------

export function executionOriginText(execution: ExecutionListEntry): string {
  if (execution.routine) return execution.routine.name
  return execution.origin === 'correction' ? 'Contagem corretiva' : 'Contagem avulsa'
}

/** The notes of the second line, in the order of the frame "2 · Visão Geral — Execuções". */
export function executionNotes(execution: ExecutionListEntry): string[] {
  const notes: string[] = []
  if (execution.modality === 'open') notes.push('Contagem aberta')
  if (execution.moved_count > 0) {
    notes.push(`${execution.moved_count} ${execution.moved_count === 1 ? 'item movimentado' : 'itens movimentados'}`)
  }
  if (execution.corrects) notes.push(`Corrige ${execution.corrects.code}`)
  if (execution.corrected_by) notes.push(`Corrigida por ${execution.corrected_by.code}`)
  return notes
}

const STAGES: Record<ExecutionListEntry['status'], string> = {
  draft: 'Criada',
  in_progress: 'Iniciada',
  awaiting_validation: 'Enviada',
  completed: 'Concluída',
  cancelled: 'Cancelada',
}

/** The line under the date: the last step the execution went through. */
export function executionStage(execution: ExecutionListEntry): string {
  return execution.day_cancelled ? 'Dia cancelado' : STAGES[execution.status]
}

/** The instant of the stage, read in the column "Data". */
function stageInstant(execution: ExecutionListEntry): string {
  return (
    execution.cancelled_at ?? execution.validated_at ?? execution.submitted_at ?? execution.started_at ?? execution.created_at
  )
}

/** "Hoje · 07:32" for today, otherwise the day ("Ter 17/11"); a cancelled day shows that day. */
export function executionDate(execution: ExecutionListEntry, now: Date): string {
  if (execution.day_cancelled && execution.scheduled_for) return formatDay(execution.scheduled_for, now)
  const instant = new Date(stageInstant(execution))
  const day = formatDay(localDay(instant), now)
  return day === 'Hoje' ? `Hoje · ${timeFormat.format(instant)}` : day
}

/**
 * The screen a row opens (§9.5): the progress while counting (or cancelled), the review for the admin
 * once submitted, the result otherwise. A cancelled day has nothing to show.
 */
export function executionDestination(
  execution: ExecutionListEntry,
  role: Role | null,
): { name: string; params: { executionId: string } } | null {
  if (execution.day_cancelled) return null
  const params = { executionId: execution.id }
  switch (execution.status) {
    case 'awaiting_validation':
      return { name: role === 'admin' ? REVIEW_ROUTE_NAME : RESULT_ROUTE_NAME, params }
    case 'completed':
      return { name: RESULT_ROUTE_NAME, params }
    default:
      return { name: EXECUTION_ROUTE_NAME, params }
  }
}

/** The time of an instant in São Paulo, "15:30". */
export const instantTime = (instant: string): string => timeFormat.format(new Date(instant))

/** The second line of the date in the history (frame 8): "Concluída às 15:30", or the stage alone. */
export function historyStage(execution: ExecutionListEntry, now: Date): string {
  const stage = executionStage(execution)
  if (execution.day_cancelled) return stage
  // "Hoje · 07:32" already carries the time
  if (executionDate(execution, now).startsWith('Hoje')) return stage
  return `${stage} às ${instantTime(stageInstant(execution))}`
}

/** "15 de 15", "14 de 15 · 1 excluído"; nothing for a cancelled one. */
export function historyItems(execution: ExecutionListEntry): string {
  if (execution.status === 'cancelled') return '—'
  const { counted, total, excluded } = execution.progress
  return excluded > 0 ? `${counted} de ${total} · ${excluded} ${excluded === 1 ? 'excluído' : 'excluídos'}` : `${counted} de ${total}`
}

const percentFormat = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })

/** "93%", "93,3%"; "—" before the submission. */
/** The band of an accuracy for its color (Stock-Count 14 §6.4): ≥ 98, ≥ 95, ≥ 90 and below; none without a value. */
export function accuracyBand(accuracy: string | null): AccuracyBand | null {
  if (accuracy === null) return null
  const value = Number(accuracy)
  return value >= 98 ? 'good' : value >= 95 ? 'attention' : value >= 90 ? 'low' : 'critical'
}

export const accuracyText = (accuracy: string | null): string => (accuracy === null ? '—' : `${percentFormat.format(Number(accuracy))}%`)

// --- occurrences ----------------------------------------------------------------------------------

/** SELECTION_EMPTY of a count of every item: nothing active, nor inactive with balance (Stock-Count 26). */
export const ALL_ITEMS_EMPTY_MESSAGE = 'Não há insumos ativos, nem inativos com saldo, para contar.'

/** The state errors of "Iniciar" and "Cancelar o dia" (§6): the alert at the top; the screen reloads. */
export function occurrenceError(error: unknown): string {
  const apiError = toApiError(error)
  switch (apiError.code) {
    case 'ROUTINE_PAUSED':
      return 'A rotina está pausada. Retome-a para iniciar.'
    // The server names the open execution ("Conclua ou cancele a contagem CT-0031...")
    case 'OCCURRENCE_BLOCKED_BY_OPEN':
    case 'CLOSING_ALREADY_OPEN':
      return apiError.message
    case 'OCCURRENCE_INVALID_DATE':
      return 'Esta data não pode ser iniciada.'
    case 'OCCURRENCE_ALREADY_STARTED':
      return 'Este dia já foi iniciado e não pode ser cancelado.'
    case 'OCCURRENCE_CANCELLED':
      return 'Este dia foi cancelado.'
    case 'ROUTINE_NO_ACTIVE_GROUPS':
      return 'A rotina não tem grupo ativo. Revise a rotina.'
    // The routine of all items (Stock-Count 26 §7)
    case 'COUNT_TOO_MANY_ITEMS':
      return 'A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina.'
    case 'SELECTION_EMPTY':
      return ALL_ITEMS_EMPTY_MESSAGE
    case 'ROUTINE_NOT_FOUND':
      return 'Rotina não encontrada.'
    default:
      return 'Não foi possível concluir a ação. Verifique sua conexão e tente novamente.'
  }
}

// --- measurement (Stock-Count 10) --------------------------------------------------------------

/**
 * The total of the rows in the display unit (D7), as the backend: each row to the base with 4
 * places (to_base), the sum to the display unit with 3 (to_display). null while a row is blank.
 */
export function toDisplayTotal(rows: MeasurementRowValues[], item: { unit: ExecutionItem['item']['unit']; packages: ItemPackage[] }): string | null {
  let base = '0'
  for (const row of rows) {
    if (row.quantity === null || row.quantity === '') return null
    const factor = row.packageId ? item.packages.find((pack) => pack.id === row.packageId)?.factor : row.unit ? UNIT_FACTORS[row.unit] : undefined
    if (factor === undefined) return null
    base = addDecimal(base, multiplyDecimal(row.quantity, factor, 4), 4)
  }
  // The display factors are 1 or 1000: dividing is multiplying by 0.001
  return multiplyDecimal(base, UNIT_FACTORS[item.unit] === '1' ? '1' : '0.001', 3)
}

/** The badge of a group: by counted plus excluded against the total (§9.1). */
export function groupStatus(group: Pick<GroupProgress, 'total' | 'counted' | 'excluded'>): GroupStatus {
  const done = group.counted + group.excluded
  if (done === 0) return 'pending'
  return done >= group.total ? 'complete' : 'partial'
}

/** The badge of an item: excluded, pending, zero (total 0) or counted. */
export function itemBadge(item: Pick<ExecutionItem, 'status' | 'total'>): ItemBadge {
  if (item.status === 'excluded') return 'excluded'
  if (item.status === 'pending') return 'pending'
  // A semi-prepared item counted by its labels (or "Não há etiquetas") has no total of parts (F1)
  if (item.total === null) return 'counted'
  return Number(item.total) === 0 ? 'zero' : 'counted'
}

/** "Hoje, 07:32" or "Ter 24/11, 07:32", an instant in São Paulo. */
export function startedText(instant: string, now: Date): string {
  const date = new Date(instant)
  const day = formatDay(localDay(date), now)
  return `${day}, ${timeFormat.format(date)}`
}

/** "há 2 horas", "há 5 minutos", "agora", "há 3 dias". */
export function relativeText(instant: string, now: Date): string {
  const minutes = Math.max(Math.floor((now.getTime() - new Date(instant).getTime()) / 60000), 0)
  if (minutes < 1) return 'agora'
  if (minutes < 60) return `há ${minutes} ${minutes === 1 ? 'minuto' : 'minutos'}`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `há ${hours} ${hours === 1 ? 'hora' : 'horas'}`
  const days = Math.floor(hours / 24)
  return `há ${days} ${days === 1 ? 'dia' : 'dias'}`
}

// --- review and result (Stock-Count 11) ------------------------------------------------------------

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

// --- result (Stock-Count 12) ---------------------------------------------------------------------

const detailNumber = (details: ExecutionEvent['details'], key: string): number => Number(details?.[key] ?? 0)
const detailText = (details: ExecutionEvent['details'], key: string): string => String(details?.[key] ?? '')
const itemName = (event: ExecutionEvent): string => event.item?.name ?? detailText(event.details, 'name')

/** The title and the detail of an event (§9.4); an unknown type is "Evento registrado" (D5). */
export function eventText(event: ExecutionEvent, origin: string): { title: string; detail: string } {
  const details = event.details
  switch (event.event_type) {
    case 'started': {
      // The responsible from Stock-Count 14 on: older events have no such key
      const responsible = detailText(details, 'responsible')
      const modality = detailText(details, 'modality') === 'open' ? 'aberta' : 'cega'
      return { title: 'Contagem iniciada', detail: `${origin}, modalidade ${modality}.${responsible ? ` Responsável: ${responsible}.` : ''}` }
    }
    case 'submitted': {
      const items = detailNumber(details, 'items')
      const excluded = detailNumber(details, 'excluded')
      return { title: 'Contagem enviada', detail: `${items} ${items === 1 ? 'item' : 'itens'}, ${excluded} ${excluded === 1 ? 'excluído' : 'excluídos'}.` }
    }
    case 'assigned':
      return { title: 'Responsável alterado', detail: `De ${detailText(details, 'from')} para ${detailText(details, 'to')}.` }
    case 'item_excluded':
      return { title: 'Item excluído', detail: `${itemName(event)}: "${event.reason ?? ''}"` }
    case 'recount_requested':
      return { title: 'Recontagem pedida', detail: `${itemName(event)}: "${event.reason ?? ''}" Rodada ${detailNumber(details, 'round')}.` }
    case 'validated': {
      // Before Stock-Count 16 the validation wrote nothing: the old events keep their text
      if (details && 'lines' in details) {
        const lines = detailNumber(details, 'lines')
        return { title: 'Contagem validada', detail: `Atestado: todas as compras da janela estão lançadas. ${lines} ${lines === 1 ? 'linha gravada' : 'linhas gravadas'}.` }
      }
      const accepted = detailNumber(details, 'accepted_moved')
      return { title: 'Contagem validada', detail: `${accepted} ${accepted === 1 ? 'item movimentado aceito' : 'itens movimentados aceitos'}.` }
    }
    case 'reversed': {
      const lines = detailNumber(details, 'lines')
      return { title: 'Contagem estornada', detail: `"${event.reason ?? ''}". ${lines} ${lines === 1 ? 'linha desfeita' : 'linhas desfeitas'}.` }
    }
    case 'surplus_accepted':
      return {
        title: 'Sobra aceita sem explicação',
        detail: `${itemName(event)}: "${event.reason ?? ''}" Sobra de ${quantityText(detailText(details, 'difference'), detailText(details, 'unit') || null)}.`,
      }
    case 'label_returned':
      return {
        title: 'Etiqueta devolvida pela contagem',
        detail: `${itemName(event)}: ${detailText(details, 'label')}, lote ${detailText(details, 'lot_code')} (${quantityText(detailText(details, 'quantity') || '0', detailText(details, 'unit') || null)}).`,
      }
    case 'cancelled':
      return { title: 'Contagem cancelada', detail: event.reason ?? '' }
    case 'day_cancelled':
      return { title: 'Dia cancelado', detail: event.reason ?? '' }
    default:
      return { title: 'Evento registrado', detail: event.reason ?? '' }
  }
}

const cutTitle = (text: { title: string; detail: string }, isCut: boolean) => (isCut ? { ...text, title: `${text.title} (corte)` } : text)

/** The lines of the trail: the time of today ("10:02"), with the day otherwise ("23/11 10:02"). */
export function timelineEntries(events: ExecutionEvent[], origin: string, now: Date): TimelineEntry[] {
  const today = localToday(now)
  // Newest first: the last "submitted" of the list is the first submission, the cut (Stock-Count 20 §9.4)
  const cut = events.map((event) => event.event_type).lastIndexOf('submitted')
  return events.map((event, index) => {
    const instant = new Date(event.created_at)
    const day = localDay(instant)
    const time = timeFormat.format(instant)
    return {
      id: event.id,
      time: day === today ? time : `${day.slice(8, 10)}/${day.slice(5, 7)} ${time}`,
      ...cutTitle(eventText(event, origin), index === cut),
      actor: event.actor_name,
    }
  })
}

// --- labels in the count (Stock-Count 19) -----------------------------------------------------------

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

/** The cut of the submission (E03): the first one is now; a new submission keeps the one written. */
export function cutText(cutAt: string | null, now: Date): string {
  // F11: the first submission writes the cut when it arrives, not when the dialog opened
  if (cutAt === null) return `ao enviar, hoje (${formatDate(now.toISOString())})`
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

// --- the report of the count (Stock-Count 21) ------------------------------------------------------

/** The class of an item in the report: how the recipes use it (count decision 118). */
export const REPORT_USE_LABELS: Record<'direct' | 'sub_recipe_only', string> = {
  direct: 'Uso direto em prato',
  sub_recipe_only: 'Só em sub-receita',
}

const SALES_GAP_TEXTS: Record<string, string> = {
  missing_days: 'faltam vendas de alguns dias',
  empty_window: 'sem um dia inteiro entre as contagens',
  crossing_posting: 'um lançamento de vendas cruza a contagem',
}

/** Why the sales are not compared; a code the screen does not know is the generic text (§8). */
export function salesGapText(gap: string | undefined): string {
  return (gap && SALES_GAP_TEXTS[gap]) || 'sem vendas para comparar'
}

/** "27.83" → "27,8%". */
export const percentText = (value: string): string => `${formatDecimal(value, { maxPlaces: 1 })}%`

/** Exact sum of values in R$, 2 places. */
export const sumMoney = (values: string[]): string => values.reduce((total, value) => addDecimal(total, value, 2), '0.00')

/** "22/11 às 22:40". */
export const dayTime = (instant: string): string => `${formatDate(instant).slice(0, 5)} às ${instantTime(instant)}`

/** A line of the week cascade (G01f): what it adds or takes, in R$. */
export interface CascadeLine {
  key: string
  label: string
  caption: string
  /** The value with the sign it has in the total. */
  value: string
}

// --- the period CMV (Stock-Count 24) ---------------------------------------------------------------

export type CmvMode = 'dia' | 'semana' | 'quinzena' | 'mes' | 'livre'
export interface CmvPeriod {
  start: string
  end: string
}

const MONTHS = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']

/** The operational day of an instant: the local day of São Paulo, turning at 4 a.m. (131). */
export function operationalDay(instant: Date): string {
  return localDay(new Date(instant.getTime() - OPERATIONAL_DAY_START_HOUR * 3_600_000))
}

/** Days from start to end, both included. */
export const daysBetween = (start: string, end: string): number => Math.round((calendar(end).getTime() - calendar(start).getTime()) / 86_400_000) + 1

const lastOfMonth = (day: string): string => {
  const date = calendar(`${day.slice(0, 7)}-01`)
  date.setUTCMonth(date.getUTCMonth() + 1, 0)
  return date.toISOString().slice(0, 10)
}

/** The fixed period that holds a day: the day, the week (Monday to Sunday), the fortnight (1–15, 16–end) or the month. */
export function periodOf(mode: Exclude<CmvMode, 'livre'>, day: string): CmvPeriod {
  if (mode === 'dia') return { start: day, end: day }
  if (mode === 'semana') {
    const monday = addDays(day, -((calendar(day).getUTCDay() + 6) % 7))
    return { start: monday, end: addDays(monday, 6) }
  }
  const month = day.slice(0, 7)
  if (mode === 'quinzena') return Number(day.slice(8)) <= 15 ? { start: `${month}-01`, end: `${month}-15` } : { start: `${month}-16`, end: lastOfMonth(day) }
  return { start: `${month}-01`, end: lastOfMonth(day) }
}

/** The period before (‹) or after (›) the one shown. */
export function shiftPeriod(mode: Exclude<CmvMode, 'livre'>, period: CmvPeriod, direction: -1 | 1): CmvPeriod {
  return periodOf(mode, direction < 0 ? addDays(period.start, -1) : addDays(period.end, 1))
}

/** "29/11/2026", "23/11 a 29/11/2026" or "Novembro de 2026". */
export function periodLabel(mode: CmvMode, period: CmvPeriod): string {
  const short = (day: string) => `${day.slice(8, 10)}/${day.slice(5, 7)}`
  const full = (day: string) => `${short(day)}/${day.slice(0, 4)}`
  if (mode === 'mes') return `${MONTHS[Number(period.start.slice(5, 7)) - 1]} de ${period.start.slice(0, 4)}`
  if (period.start === period.end) return full(period.start)
  return period.start.slice(0, 4) === period.end.slice(0, 4) ? `${short(period.start)} a ${full(period.end)}` : `${full(period.start)} a ${full(period.end)}`
}

/** "Seg 23": a day of the chart and of the table. */
export const cmvDayLabel = (day: string): string => `${WEEKDAY_SHORT[calendar(day).getUTCDay()]} ${day.slice(8, 10)}`

/** "Ter 24/11" for the dica of a bar. */
export const cmvDayTitle = (day: string): string => weekdayDay(day)

/** What the day adds beyond the known part: the prorated or estimated rest, in R$. */
export const cmvRest = (value: string, known: string | null): string =>
  addDecimal(value, known ? (known.startsWith('-') ? known.slice(1) : `-${known}`) : '0', 2)

/** The seal of a day in "Dia a dia" (G03 to G05): estimated, a known part with a rest, or only prorated. */
export function cmvDaySeal(day: { status: string; value: string | null; known: string | null }): 'Estimado' | 'Parte conhecida' | 'Rateado' | null {
  if (day.value === null) return null
  if (day.status === 'estimated') return 'Estimado'
  const known = day.known !== null && compareDecimal(day.known, '0') !== 0
  const rest = compareDecimal(cmvRest(day.value, day.known), '0') !== 0
  if (known && rest) return 'Parte conhecida'
  return rest ? 'Rateado' : null
}

// --- the CMV by closed cycle (Stock-Count 32 §10.5 and §10.7) -----------------------------------------

/** "22/11 22:40": the cut of a closing, as the table of cycles shows it. */
export const cycleStamp = (instant: string): string => `${formatDate(instant).slice(0, 5)} ${instantTime(instant)}`

/** "22/11 22:40 a 29/11 22:48". */
export const cycleSpan = (cycle: Pick<Cycle, 'start' | 'end'>): string => `${cycleStamp(cycle.start.cut_at)} a ${cycleStamp(cycle.end.cut_at)}`

/** "06/12", the day of an instant in São Paulo. */
export const shortDate = (instant: string): string => formatDate(instant).slice(0, 5)

/** "22/11 a 29/11", the days of a cycle, without the time (G06n). */
export const cycleDates = (cycle: Pick<Cycle, 'start' | 'end'>): string => `${shortDate(cycle.start.cut_at)} a ${shortDate(cycle.end.cut_at)}`

/** "30/11/2026", a day of the period (G06n). */
export const dayDate = (day: string): string => `${day.slice(8, 10)}/${day.slice(5, 7)}/${day.slice(0, 4)}`

/** ADR-003 §8 (1): shown only in a cycle with a partial count (Stock-Count 32 D3). */
export const CYCLE_PARTIAL_NOTE =
  'Este ciclo teve contagem parcial. Com custo médio, a parcial muda o custo das saídas seguintes, e o valor do ciclo pode ser diferente do que seria sem ela. A conta (saldo inicial + entradas − saldo final) continua fechando.'

/** What changed, after "O ciclo de ... (CT-NNNN)": the reversal, the reversed closing or the item that moved (Q2A). */
export function cycleRevisionTail(revision: CycleRevision): string {
  const reason = revision.reason ? `: ${revision.reason}` : ''
  if (revision.kind === 'closing_reversed') return `teve o fechamento estornado${reason}`
  if (revision.kind === 'changed_since_validation') return `mudou desde a validação${revision.item ? ` (${revision.item.name})` : ''}${reason}`
  return `foi corrigido por estorno${revision.item ? ` de ${revision.item.name}` : ''}${reason}`
}

/** The revision that counts for the chip "Revisado em {data}": the latest one (they come oldest first). */
export const lastRevision = (cycle: Pick<Cycle, 'revisions'>): CycleRevision | null => cycle.revisions[cycle.revisions.length - 1] ?? null

/** G06n: "O ciclo de 22/11 a 29/11 foi revisado em 06/12." and, below it, what changed. */
export function cycleRevisionNotice(cycle: Cycle): { title: string; text: string } | null {
  const last = lastRevision(cycle)
  if (!last) return null
  const tails = cycle.revisions.map(cycleRevisionTail).join('; ')
  // "Era R$ ..": only when the API gives the difference since the validation (changed_since_validation)
  const changed = cycle.revisions.filter((revision) => revision.kind === 'changed_since_validation' && revision.value !== null)
  const moved = changed.reduce((sum, revision) => addDecimal(sum, revision.value!, 2), '0.00')
  const was = changed.length > 0 ? ` Era ${formatMoney(addDecimal(cycle.total, moved.startsWith('-') ? moved.slice(1) : `-${moved}`, 2))} na validação.` : ''
  const sentence = tails.charAt(0).toUpperCase() + tails.slice(1)
  return { title: `O ciclo de ${cycleDates(cycle)} foi revisado em ${shortDate(last.at)}.`, text: `${sentence}.${was}` }
}

/** Share of the CMV of the cycle, in percent with one place; 0 when the cycle has no CMV. */
export function cmvShare(value: string, total: string): number {
  const base = Number(total)
  return base > 0 ? Math.max(Math.min((Number(value) / base) * 100, 100), 0) : 0
}

/**
 * The kind of a count, as the list says it (Stock-Count 32 §10.1): the closing that closes the cycle,
 * the partial that does not, and the late count of a closing (dated at its cut, decision 145).
 */
export function executionKindChip(execution: Pick<ExecutionListEntry, 'kind' | 'closing'>): { label: string; tone: 'success' | 'neutral' } {
  if (execution.kind === 'closing') return { label: 'Fecha o ciclo', tone: 'success' }
  if (execution.kind === 'late') return { label: `Tardia de ${execution.closing?.code ?? ''}`.trim(), tone: 'neutral' }
  return { label: 'Parcial · não fecha', tone: 'neutral' }
}

/** Monday of the week of a calendar day (the reference of the cycle, decision 142). */
function mondayOf(day: string): string {
  const offset = (calendar(day).getUTCDay() + 6) % 7
  return addDays(day, -offset)
}

/**
 * The cycle notice of the overview (Stock-Count 32 §10.1, E01n): shown when the last complete count is
 * before the Monday of this week. `null` when this week's cycle already closed or there is no count yet.
 */
export function cycleNoticeText(lastCompleteAt: string | null, today: string): { title: string; text: string } | null {
  if (!lastCompleteAt) return null
  const lastDay = localDay(new Date(lastCompleteAt))
  if (lastDay >= mondayOf(today)) return null
  const days = Math.round((calendar(today).getTime() - calendar(lastDay).getTime()) / 86_400_000)
  return {
    title: `O ciclo da semana ainda não fechou: a última contagem completa foi há ${days} ${days === 1 ? 'dia' : 'dias'}.`,
    text: 'Uma contagem completa de todos os insumos fecha o ciclo. O CMV fechado só aparece no relatório depois disso.',
  }
}
