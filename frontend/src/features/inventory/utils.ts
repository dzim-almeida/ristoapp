import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from './constants'
import type { Unit } from './types'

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
  return `R$ ${formatDecimal(value, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[unit]}`
}

/** "insumo" or "insumos" after the count of "Exibindo N ...". */
export function itemsNoun(count: number): string {
  return count === 1 ? 'insumo' : 'insumos'
}
