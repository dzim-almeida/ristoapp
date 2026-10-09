import { formatDecimal, multiplyDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS, UNIT_TO_BASE } from './constants'
import type { BaseUnit, SuggestedCategories, Unit } from './types'

/** "45.500" + kg → "45,5 kg" (no trailing zeros). */
export function formatQuantity(value: string, unit: Unit): string {
  return `${formatDecimal(value)} ${UNIT_LABELS[unit]}`
}

/**
 * Cost per display unit: "10.7500" + kg → "R$ 10,75 / kg"; up to 4 places because the cost
 * per gram has fractions of a cent ("R$ 0,0108 / g", Inventory 05 D8). null → null.
 */
export function formatUnitCost(value: string | null, unit: Unit): string | null {
  if (value === null) return null
  return `${formatCostAmount(value)} / ${UNIT_LABELS[unit]}`
}

/** The amount of a unit cost, without the unit: "10.7500" → "R$ 10,75" (the detail cards). */
export function formatCostAmount(value: string): string {
  return `R$ ${formatDecimal(value, { minPlaces: 2, maxPlaces: 4 })}`
}

/** "insumo" or "insumos" after the count of "Exibindo N ...". */
export function itemsNoun(count: number): string {
  return count === 1 ? 'insumo' : 'insumos'
}

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2026-10-07T13:00:00Z" → "07/10/2026", in the browser's time zone. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}

/** "categoria" or "categorias" after the count of "Exibindo N ...". */
export function categoriesNoun(count: number): string {
  return count === 1 ? 'categoria' : 'categorias'
}

/** Notice after "Usar categorias sugeridas" (Inventory 06 §9.5). */
export function suggestedNotice(result: SuggestedCategories): string {
  const created = result.created.length
  const skipped = result.skipped.length
  if (created === 0) return 'Todas as categorias sugeridas já existem.'
  const head = created === 1 ? '1 categoria sugerida foi criada.' : `${created} categorias sugeridas foram criadas.`
  if (skipped === 0) return head
  return `${head} ${skipped} já ${skipped === 1 ? 'existia' : 'existiam'}.`
}

/** Same rule as the backend normalize_name: no accents, case-folded, collapsed spaces. */
export function normalizeName(value: string): string {
  return value
    .replace(/\s+/g, ' ')
    .trim()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
}

/** "10" × "1200" in the base unit: "12.000 g". Rounded half up to 4 places, as the API. */
export function basePreview(quantity: string, factorBase: string, base: BaseUnit): string {
  return `${formatDecimal(multiplyDecimal(quantity, factorBase, 4))} ${base}`
}

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

/** "2026-10-08T17:00:37Z" → "08/10/2026, 14:00" → "08/10/2026 14:00", in the browser's time zone. */
export function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso)).replace(',', '')
}

/**
 * A quantity of one unit in another of the same quantity, as the edition shows it after
 * kg ↔ g (Inventory 08 D8): "5" kg → "5000.000" g; 3 places, rounded half up as the API.
 */
export function convertDisplayQuantity(value: string, from: Unit, to: Unit): string {
  const source = UNIT_TO_BASE[from].factor
  const target = UNIT_TO_BASE[to].factor
  const ratio = source === target ? '1' : source === '1000' ? '1000' : '0.001'
  return multiplyDecimal(value, ratio, 3)
}
