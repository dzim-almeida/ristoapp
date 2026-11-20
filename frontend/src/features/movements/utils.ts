import { addDecimal, compareDecimal, formatDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'

import { TYPE_LABELS } from './constants'
import type { BaseUnit, Movement, MovementItem, MovementLot, MovementOrigin, MovementPackage, MovementType, Period, PeriodPreset, Unit } from './types'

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
  return { createdFrom: from.toISOString(), createdTo: to.toISOString() }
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

const CREATED_LABELS: Partial<Record<Movement['movement_type'], [string, string]>> = {
  purchase: ['Entrada', 'registrada'],
  production_use: ['Saída', 'registrada'],
  waste: ['Perda', 'registrada'],
  stock_adjustment: ['Ajuste', 'registrado'],
}

/** "Entrada de 15 kg de Filé mignon registrada."; the adjustment keeps its sign (§10). */
export function createdNotice(movement: Movement): string {
  const [label, done] = CREATED_LABELS[movement.movement_type] ?? ['Lançamento', 'registrado']
  const quantity =
    movement.movement_type === 'stock_adjustment'
      ? formatSignedQuantity(movement.quantity, movement.quantity_unit)
      : formatQuantity(movement.quantity.replace(/^-/, ''), movement.quantity_unit)
  return `${label} de ${quantity} de ${movement.item.name} ${done}.`
}

// --- lots (Transactions 14) -----------------------------------------------------------------

/**
 * A stored valid lot of the same item that expires before the chosen one (decision 68): the
 * warning of the field. It never blocks (Transactions 13 D3).
 */
export function earlierExpiring(chosen: MovementLot, lots: MovementLot[]): MovementLot | null {
  const usable = lots.filter(
    (lot) =>
      lot.id !== chosen.id &&
      (lot.status === 'valid' || lot.status === 'expiring') &&
      compareDecimal(addDecimal(lot.balance, `-${lot.separated_quantity}`, 3), '0') > 0 &&
      lot.expires_at < chosen.expires_at,
  )
  return usable.sort((a, b) => a.expires_at.localeCompare(b.expires_at))[0] ?? null
}

/** The label of a type; a Saída of a production order is "Consumo em OP" (decision 72). */
export function typeLabel(type: MovementType, origin: MovementOrigin | null): string {
  return type === 'production_use' && origin === 'production' ? 'Consumo em OP' : TYPE_LABELS[type]
}

