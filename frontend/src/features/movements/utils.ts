import type { BadgeTone } from '@/shared/components'
import type { DeclaredLossDraft } from '@/shared/composables/useDeclaredLoss'
import { addDecimal, formatDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'

import { LOSS_CAUSE_LABELS, LOSS_SITUATION_TONES, TYPE_BADGES, UNIT_LABELS, type TypeBadge } from './constants'
import type { BaseUnit, DeclaredLoss, ItemKind, LossesSummary, Movement, MovementItem, MovementOrigin, MovementPackage, MovementType, MyMovement, Period, PeriodPreset, SavedLoss, Unit } from './types'

const startOfDay = (date: Date) => new Date(date.getFullYear(), date.getMonth(), date.getDate())
const addDays = (date: Date, days: number) => new Date(date.getFullYear(), date.getMonth(), date.getDate() + days)
/** "2026-10-01" → 00:00 of that day in the browser's time zone. */
function localDay(value: string): Date {
  const [year = 0, month = 1, day = 1] = value.split('-').map(Number)
  return new Date(year, month - 1, day)
}

/**
 * Instants of a period in the browser's time zone (decision 26), end exclusive (Transactions
 * 03 D1): "hoje" on 13/10 15:00 → 13/10 00:00 to 14/10 00:00, as ISO UTC.
 */
export function periodRange(
  preset: PeriodPreset,
  now: Date,
  custom: { from: string | null; to: string | null } = { from: null, to: null },
): Period {
  const today = startOfDay(now)
  let from = today
  let to = addDays(today, 1)
  if (preset === '7-dias') from = addDays(today, -6)
  else if (preset === 'mes') from = new Date(today.getFullYear(), today.getMonth(), 1)
  else if (preset === 'personalizado' && custom.from && custom.to) {
    from = localDay(custom.from)
    to = addDays(localDay(custom.to), 1)
  }
  // The dashboard day turns at 4 am: its instants go as they came (Transactions 21 D1)
  else if (preset === 'painel' && custom.from && custom.to) return { createdFrom: custom.from, createdTo: custom.to }
  return { createdFrom: from.toISOString(), createdTo: to.toISOString() }
}

const INSTANT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/

/** The two ends of the dashboard period: instants with a time zone, the start before the end. */
export function isInstantRange(from: string | null, to: string | null): boolean {
  if (!from || !to || !INSTANT.test(from) || !INSTANT.test(to)) return false
  const start = Date.parse(from)
  const end = Date.parse(to)
  return !Number.isNaN(start) && !Number.isNaN(end) && start < end
}

// The restaurant's time zone, as the dashboard (Transactions 21 §5)
const PANEL_INSTANT = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'America/Sao_Paulo',
})

/** "23/11, 04:00 a 30/11, 04:00": the dashboard period of the chip. */
export function panelPeriodText(from: string, to: string): string {
  return `${PANEL_INSTANT.format(new Date(from))} a ${PANEL_INSTANT.format(new Date(to))}`
}

/** Today as "YYYY-MM-DD" in the browser's time zone (the last day of the calendar). */
export function todayText(now: Date): string {
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

/**
 * "2026-10-08T17:00:37Z" → "08/10/2026 14:00", in the browser's time zone. Second copy of the
 * inventory's formatDateTime (rule between features); unify on the third (Transactions 05 D5).
 */
export function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso)).replace(',', '')
}

/** "15.000" + "kg" → "+15 kg"; "-2.450" → "-2,45 kg" (the sign is always shown). */
export function formatSignedQuantity(quantity: string, unit: string): string {
  const text = formatDecimal(quantity)
  return `${text.startsWith('-') ? '' : '+'}${text} ${unit}`
}

/** "45.500" + "kg" → "45,5 kg". */
export function formatQuantity(quantity: string, unit: string): string {
  return `${formatDecimal(quantity)} ${unit}`
}

/** The amount without the sign: the sign and the color are on the quantity (D3). */
export function formatAbsoluteMoney(value: string | null): string {
  return value === null ? '—' : formatMoney(value.replace(/^-/, ''))
}

/** A card amount with its sign before the currency: "-1500.00" → "-R$ 1.500,00". */
export function formatSignedMoney(value: string): string {
  return value.startsWith('-') ? `-${formatMoney(value.slice(1))}` : formatMoney(value)
}

/** "100.0000" + "kg" → "R$ 100,00 / kg" (up to 4 places, as the cost per gram); null → null. */
export function formatUnitCost(value: string | null, unit: string): string | null {
  if (value === null) return null
  return `R$ ${formatDecimal(value, { minPlaces: 2, maxPlaces: 4 })} / ${unit}`
}

/** "movimentação" or "movimentações" in the range of the table footer. */
export function movementsNoun(count: number): string {
  return count === 1 ? 'movimentação' : 'movimentações'
}

/** "1 estorno" / "12 estornos". */
export function reversalsText(count: number): string {
  return `${count} ${count === 1 ? 'estorno' : 'estornos'}`
}

/** "Filé mignon · PROD-0012", or the name alone. */
export function itemLabel(movement: Movement): string {
  return movement.item.sku ? `${movement.item.name} · ${movement.item.sku}` : movement.item.name
}

// --- units and costs of the modal (Transactions 06 §7.3) -----------------------------------------

/** Fixed factors to the base unit: kg and L are 1000 g and 1000 ml. */
const UNIT_FACTORS: Record<Unit, number> = { kg: 1000, g: 1, l: 1000, ml: 1, un: 1 }

/** How many `to` in one `from`: "1", "1000" or "0.001" (same quantity only). */
export function unitRatio(from: Unit, to: Unit): string {
  const ratio = UNIT_FACTORS[from] / UNIT_FACTORS[to]
  return ratio === 1 ? '1' : ratio > 1 ? '1000' : '0.001'
}

/** A quantity in another unit of the same quantity, exact to 3 places: ("500", g, kg) → "0.500". */
export function toUnit(quantity: string, from: Unit, to: Unit): string {
  return multiplyDecimal(quantity, unitRatio(from, to), 3)
}

/** What the user typed in: a unit or a package (decision 41). */
export type MovementInput = { unit: Unit } | { package: MovementPackage }

type ItemUnits = Pick<MovementItem, 'unit' | 'base_unit'>

/** A typed quantity in the item's display unit, 3 places: 2 "Caixa 12 kg" (12000 g) → "24.000". */
export function inputToDisplay(quantity: string, input: MovementInput, item: ItemUnits): string {
  if ('unit' in input) return toUnit(quantity, input.unit, item.unit)
  // The factor in the base unit is the one the API records; factor_display comes rounded
  return toUnit(multiplyDecimal(quantity, input.package.factor, 4), item.base_unit, item.unit)
}

/** How many display units one typed unit or package is worth, 7 places. For prices only. */
export function displayPerInput(input: MovementInput, item: ItemUnits): string {
  if ('unit' in input) return unitRatio(input.unit, item.unit)
  return multiplyDecimal(input.package.factor, unitRatio(item.base_unit, item.unit), 7)
}

/** Whole grams and milliliters; units with up to 3 places (same rule as the API, Transactions 08 §6.1). */
export function isExactInBase(baseQuantity: string, baseUnit: BaseUnit): boolean {
  return (baseUnit === 'un' ? /^\d+(\.\d{0,3}0*)?$/ : /^\d+(\.0*)?$/).test(baseQuantity)
}

/**
 * A shortcut added to the typed quantity: "+5" on "2" → "7". The sign of an outgoing shortcut
 * ("-1") is only its label: the quantity is always positive, as in the API (Transactions 10 D2).
 */
export function applyShortcut(quantity: string | null, step: string, places: number): string {
  return addDecimal(quantity ?? '0', step.replace(/^[+-]/, ''), places)
}

/**
 * Difference of a price from the last purchase, in whole percent (decision 35). Display only:
 * Number never takes part in money or quantities (D3).
 */
export function priceDeviation(price: string, lastPurchase: string): number {
  return Math.round((Number(price) / Number(lastPurchase) - 1) * 100)
}

/** "03/12 às 14:20" (H03, H04). */
export function shortDateTime(iso: string): string {
  const [date = '', time = ''] = formatDateTime(iso).split(' ')
  return `${date.slice(0, 5)} às ${time}`
}

/** DD/MM of an instant, in the browser's day. */
function dayMonth(iso: string): string {
  const day = new Date(iso)
  return `${String(day.getDate()).padStart(2, '0')}/${String(day.getMonth() + 1).padStart(2, '0')}`
}

/**
 * The notice of a new Entrada (J02): received up to the last validated count of its item, it
 * only shows in the next one (count decision 104).
 */
export function createdNotice(movement: Pick<Movement, 'effective_at'>, lastCountedAt: string | null): string {
  if (lastCountedAt && new Date(movement.effective_at).getTime() <= new Date(lastCountedAt).getTime()) {
    return `Entrada registrada. Ela foi recebida antes do corte de ${dayMonth(lastCountedAt)}, que já foi validado: a diferença aparece na contagem seguinte.`
  }
  return 'Entrada registrada.'
}

/** The label of a type; a Saída of a production order is "Consumo em OP" (decision 72). */
/** Label and tone of a line (J03): the origin and the kind of the item split some types. */
export function typeBadge(type: MovementType, origin: MovementOrigin | null, kind: ItemKind = 'raw'): TypeBadge {
  switch (type) {
    case 'purchase':
      return TYPE_BADGES.purchase
    case 'count_consumption':
      return kind === 'semi_prepared' ? TYPE_BADGES.withoutReading : TYPE_BADGES.countConsumption
    case 'count_surplus':
      return TYPE_BADGES.countSurplus
    case 'label_use':
      return TYPE_BADGES.labelUse
    case 'label_return':
      return TYPE_BADGES.labelReturn
    case 'production_use':
      return origin === 'production' ? TYPE_BADGES.productionUse : TYPE_BADGES.exit
    case 'production_output':
      return TYPE_BADGES.productionOutput
    case 'waste':
      return origin === 'production' ? TYPE_BADGES.discard : TYPE_BADGES.loss
    case 'reversal':
      return TYPE_BADGES.reversal
    case 'stock_adjustment':
      return TYPE_BADGES.adjustment
    case 'sale_consumption':
      return TYPE_BADGES.saleConsumption
    case 'initial_balance':
      return TYPE_BADGES.initialBalance
  }
}

// --- declared losses (Transactions 20) ---------------------------------------------------------

/** "0,5 kg": the quantity as typed, in its unit. */
export function lossQuantityText(loss: Pick<DeclaredLoss, 'quantity' | 'unit'>): string {
  return formatQuantity(loss.quantity, UNIT_LABELS[loss.unit] ?? loss.unit)
}

/** "Em aberto", "Na contagem · CT-0041 validada"... and the tone of the badge (H01). */
export function lossSituation(loss: Pick<DeclaredLoss, 'situation' | 'count'>): { label: string; tone: BadgeTone } {
  const tone = LOSS_SITUATION_TONES[loss.situation]
  const counted = loss.count ? ` · ${loss.count.code} validada` : ''
  switch (loss.situation) {
    case 'open':
      return { label: 'Em aberto', tone }
    case 'counted':
      return { label: `Na contagem${counted}`, tone }
    case 'exceeds':
      return { label: `Maior que a saída${counted}`, tone }
    case 'cancelled':
      return { label: 'Cancelada', tone }
  }
}

/** "Aparelho" or "App": where the loss was declared; the device name is not read yet (Inventory 35 §2). */
export function lossPlace(loss: Pick<DeclaredLoss, 'from_device'>): string {
  return loss.from_device ? 'Aparelho' : 'App'
}

/** "desde o corte de 29/11", or "desde sempre" before any validated count (H01). */
export function lossesSinceText(summary: Pick<LossesSummary, 'since'>): string {
  return summary.since ? `desde o corte de ${dayMonth(summary.since)}` : 'desde sempre'
}

const MONTHS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

/** "2026-11" → "em novembro". */
export function monthText(month: string): string {
  const index = Number(month.split('-')[1]) - 1
  return MONTHS[index] ? `em ${MONTHS[index]}` : ''
}

/** "perda" / "perdas", for the table footer. */
export function lossesNoun(count: number): string {
  return count === 1 ? 'perda' : 'perdas'
}

/** "2 kg de Tomate": the quantity and the item of a saved loss, for the notices (§5.5). */
export function savedLossText(loss: SavedLoss): string {
  return `${lossQuantityText(loss)} de ${loss.item.name}`
}

/** A row of the tab as the dialog takes it; the count code only once a count explained it. */
export function toLossDraft(loss: DeclaredLoss): DeclaredLossDraft {
  return {
    id: loss.id,
    item: { id: loss.item.id, name: loss.item.name, unit: loss.item.unit },
    quantity: loss.quantity,
    unit: loss.unit,
    cause: loss.cause,
    occurredAt: loss.occurred_at,
    actorName: loss.actor_name,
    createdAt: loss.created_at,
    countCode: loss.situation === 'counted' || loss.situation === 'exceeds' ? (loss.count?.code ?? null) : null,
  }
}

// --- Minhas movimentações (Inventory 34) --------------------------------------------------------

/** The local day of an instant, as a key: "2026-12-03". */
export function localDayKey(iso: string): string {
  const day = new Date(iso)
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
}

/** "Hoje, 03/12", "Ontem, 02/12" or "01/12" (B11), in the browser's day. */
export function dayHeading(iso: string, now: Date = new Date()): string {
  const day = startOfDay(new Date(iso)).getTime()
  if (day === startOfDay(now).getTime()) return `Hoje, ${dayMonth(iso)}`
  if (day === addDays(now, -1).getTime()) return `Ontem, ${dayMonth(iso)}`
  return dayMonth(iso)
}

/** The two lines of the item: "{item} · {porção}" and the lot, the order or the cause (§11.3). */
export function myMovementItemText(row: MyMovement): { title: string; detail: string | null } {
  const title = row.label ? `${row.item.name} · ${row.label}` : row.item.name
  if (row.kind === 'production') return { title, detail: row.reference_code }
  if (row.kind === 'declared_loss') return { title, detail: row.cause ? LOSS_CAUSE_LABELS[row.cause] : null }
  return { title, detail: row.lot_code }
}

/**
 * A declared loss of the cook's list as the dialog takes it (§11.6): the row has no created_at,
 * so the description says the day of the loss (D2); editable means no count explained it (106).
 */
export function toKitchenLossDraft(row: MyMovement): DeclaredLossDraft {
  return {
    id: row.loss_id ?? row.id,
    item: { id: row.item.id, name: row.item.name, unit: row.item.unit },
    quantity: row.quantity,
    unit: row.item.unit,
    cause: row.cause ?? 'other',
    occurredAt: row.occurred_at,
    actorName: row.actor_name,
    createdAt: row.occurred_at,
    countCode: null,
  }
}
