// The number pad of the measure mode (Stock-Count 70 §6.2): the typed text has the pt-BR comma and no
// thousands; the API gets fixed-point text.
import { QUICK_STEPS, UNIT_FACTORS, UNIT_LABELS } from '@/features/stock-count/constants'
import type { MeasurementRowValues } from '@/features/stock-count/schemas/measurement-form.schema'
import type { ExecutionItem } from '@/features/stock-count/types'
import { addDecimal, compareDecimal, formatDecimal, multiplyDecimal } from '@/shared/utils/decimal'

export const DIGIT_KEYS = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'] as const
export type KeypadKey = (typeof DIGIT_KEYS)[number] | ',' | 'backspace'
/** The key of the pad that a key of a real keyboard stands for; the point is the comma. */
export function keypadKeyOf(key: string): KeypadKey | null {
  if (key === ',' || key === '.') return ','
  if (key === 'Backspace') return 'backspace'
  return DIGIT_KEYS.find((digit) => digit === key) ?? null
}
type Choice = Pick<MeasurementRowValues, 'unit' | 'packageId'>

// The API takes up to 99999999.999
const INTEGER_DIGITS = 8
const DECIMALS = 3

/** Grams and milliliters are whole for the API; everything else takes 3 places. */
export const takesDecimals = (choice: Choice): boolean => choice.packageId !== null || (choice.unit !== 'g' && choice.unit !== 'ml')

/** The text after one key. `replace`: a value that was there gives place to the first digit. */
export function pressKey(text: string, key: KeypadKey, { decimals = true, replace = false }: { decimals?: boolean; replace?: boolean } = {}): string {
  if (key === 'backspace') return text.slice(0, -1)
  const base = replace ? '' : text
  if (key === ',') return !decimals || base.includes(',') ? base : `${base || '0'},`
  if (base === '0') return key
  const [integer = '', fraction] = base.split(',')
  const full = fraction === undefined ? integer.length >= INTEGER_DIGITS : fraction.length >= DECIMALS
  return full ? base : base + key
}

/** "0,25" -> "0.25"; a comma with nothing after it is dropped; blank is null, never zero. */
export function toQuantity(text: string): string | null {
  if (text === '') return null
  return text.replace(/,$/, '').replace(',', '.')
}

/** "0.500" -> "0,5"; null -> "". */
export const fromQuantity = (quantity: string | null): string => (quantity === null ? '' : formatDecimal(quantity).replaceAll('.', ''))

/** The text as shown while typing: "1234,5" -> "1.234,5", the comma kept. */
export function formatTyped(text: string): string {
  if (text === '') return ''
  const [integer = '0', fraction] = text.split(',')
  return fraction === undefined ? formatDecimal(integer) : `${formatDecimal(integer)},${fraction}`
}

/** What "−" and "+" change: one package or unit, 0,1 kg or L, 50 g or ml. */
export const quickStep = (choice: Choice): string => (choice.packageId || !choice.unit ? '1' : QUICK_STEPS[choice.unit])

/** The text one step up or down; blank counts as zero, and it stops at zero and at the limit of the API. */
export function adjustTyped(text: string, step: string, direction: 1 | -1): string {
  const next = addDecimal(toQuantity(text) ?? '0', direction === 1 ? step : `-${step}`, DECIMALS)
  if (compareDecimal(next, '0') < 0) return '0'
  const result = fromQuantity(next)
  return result.split(',')[0]!.length > INTEGER_DIGITS ? text : result
}

/** The rule of the API (whole grams and milliliters in the base unit), said before sending. */
export function inexactMessage(row: MeasurementRowValues, item: ExecutionItem['item']): string | null {
  if (row.quantity === null || item.base_unit === 'un') return null
  const factor = row.packageId ? item.packages.find((pack) => pack.id === row.packageId)?.factor : row.unit ? UNIT_FACTORS[row.unit] : undefined
  if (factor === undefined) return null
  const fraction = multiplyDecimal(row.quantity, factor, DECIMALS * 3).split('.')[1] ?? ''
  return /[1-9]/.test(fraction) ? 'Use gramas ou mililitros inteiros.' : null
}

/** "3 × Caixa" or "1.250 g". An inactive package keeps the name it was saved with. */
export function partText(row: MeasurementRowValues, item: ExecutionItem): string {
  const quantity = formatDecimal(row.quantity)
  if (!row.packageId) return `${quantity} ${row.unit ? UNIT_LABELS[row.unit] : ''}`.trim()
  const name =
    item.item.packages.find((pack) => pack.id === row.packageId)?.name ?? item.measurements.find((part) => part.package?.id === row.packageId)?.package?.name ?? 'Fardo'
  return `${quantity} × ${name}`
}
