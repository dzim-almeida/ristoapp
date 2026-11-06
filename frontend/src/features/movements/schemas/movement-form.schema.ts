// Values, validation and payload of the "Nova Movimentação" form (Transactions 06 §6).
import { z } from 'zod'

import { addDecimal, compareDecimal, formatDecimal, multiplyDecimal } from '@/shared/utils/decimal'

import { REASON_MAX, REASON_MIN, NOTES_MAX, UNIT_LABELS } from '../constants'
import type { BaseUnit, CreateMovementPayload, MovementPackage, Unit } from '../types'
import { inputToDisplay, isExactInBase, type MovementInput } from '../utils'

export type MovementKind = 'purchase' | 'production_use' | 'waste' | 'stock_adjustment'
export type CostMode = 'unit_price' | 'total'
export type Direction = 'increase' | 'decrease'

export interface MovementFormValues {
  movementType: MovementKind
  itemId: string | null
  /** Only for stock_adjustment. */
  direction: Direction
  unit: Unit | null
  /** Only for purchase, in place of the unit (decision 41). */
  packageId: string | null
  quantity: string | null
  /** Only for purchase. */
  costMode: CostMode
  /** Unit price (per typed unit) or total value. */
  cost: string | null
  reason: string
  notes: string
  /** Semi-prepared, Saída and Ajuste "Acrescentar" only: the lot in hand (Transactions 13). */
  lotId: string | null
}

/** What the rules need of the chosen item: its display unit and balance in it. */
export interface MovementContext {
  unit: Unit
  stock: string
  baseUnit: BaseUnit
  packages: MovementPackage[]
  /** Held by production orders and what is left for a Saída, display unit (Inventory 14). */
  reserved: string
  free: string
  /** Semi-prepared only (Inventory 18 and 17): read for production, and in expired lots. */
  separated?: string | null
  expired?: string | null
}

export const movementFormDefaults = (): MovementFormValues => ({
  movementType: 'purchase', // as the Figma (D1)
  itemId: null,
  direction: 'increase',
  unit: null,
  packageId: null,
  quantity: null,
  costMode: 'unit_price',
  cost: null,
  reason: '',
  notes: '',
  lotId: null,
})

/** Saída, Perda and Ajuste "Retirar" take stock out at the average cost (decision 23). */
export function isOutgoing(values: Pick<MovementFormValues, 'movementType' | 'direction'>): boolean {
  if (values.movementType === 'stock_adjustment') return values.direction === 'decrease'
  return values.movementType !== 'purchase'
}

/** Entrada and Ajuste "Acrescentar" carry a price (decisions 20 and 21). */
export function takesCost(values: Pick<MovementFormValues, 'movementType' | 'direction'>): boolean {
  return values.movementType === 'purchase' || (values.movementType === 'stock_adjustment' && values.direction === 'increase')
}

/** The Saída and the Ajuste "Acrescentar" of a semi-prepared item take a lot (Transactions 14 §7.1). */
export function takesLot(values: Pick<MovementFormValues, 'movementType' | 'direction'>): boolean {
  return values.movementType === 'production_use' || (values.movementType === 'stock_adjustment' && values.direction === 'increase')
}

const isWhole = (value: string) => /^\d+(\.0*)?$/.test(value)

const CHOOSE_INPUT = 'Escolha a unidade ou a embalagem.'

/** The chosen package, only while it is still an active package of the item. */
export function activePackage(item: MovementContext, packageId: string | null): MovementPackage | null {
  return item.packages.find((option) => option.id === packageId && option.is_active) ?? null
}

/**
 * The form schema, with the chosen item read at validation time: the balance changes with
 * the item, the schema does not.
 */
export function movementFormSchema(context: () => MovementContext | null) {
  return z.custom<MovementFormValues>().superRefine((values, ctx) => {
    const issue = (path: keyof MovementFormValues, message: string) => ctx.addIssue({ code: 'custom', path: [path], message })
    if (!values.itemId) issue('itemId', 'Escolha o insumo.')

    const { quantity, unit, packageId } = values
    const item = context()
    const chosen = item ? activePackage(item, packageId) : null
    if (item && packageId && !chosen) issue('packageId', CHOOSE_INPUT)
    if (item && !unit && !packageId) issue('unit', CHOOSE_INPUT)

    if (quantity === null || compareDecimal(quantity, '0') <= 0) issue('quantity', 'Informe a quantidade.')
    else if (packageId) {
      // Whole packages, and a base quantity the API keeps exact (decision 41)
      if (!isWhole(quantity)) issue('quantity', 'Informe a quantidade de embalagens sem casas decimais.')
      else if (item && chosen && !isExactInBase(multiplyDecimal(quantity, chosen.factor, 4), item.baseUnit)) {
        issue('quantity', 'Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade.')
      }
    } else if ((unit === 'g' || unit === 'ml') && !isWhole(quantity)) {
      issue('quantity', 'Em g e ml, informe a quantidade sem casas decimais.')
    } else if (item && unit && isOutgoing(values)) {
      const moved = inputToDisplay(quantity, { unit }, { unit: item.unit, base_unit: item.baseUnit })
      const label = UNIT_LABELS[item.unit]
      const separated = item.separated ?? '0'
      const stored = addDecimal(item.stock, `-${separated}`, 3)
      if (compareDecimal(moved, item.stock) > 0) {
        issue('quantity', `Saldo insuficiente: disponível ${formatDecimal(item.stock)} ${label}`)
      } else if (compareDecimal(moved, stored) > 0) {
        // Manual lines only touch the stored part: the same message as the API (decision 62)
        issue('quantity', `${formatDecimal(separated)} ${label} separados. Devolva ou registre a perda na tela de Separação.`)
      } else if (values.movementType === 'production_use' && compareDecimal(moved, item.free) > 0) {
        const expired = addDecimal(stored, `-${item.free}`, 3)
        if (compareDecimal(item.reserved, '0') === 0 && compareDecimal(expired, '0') > 0) {
          // Without reservations the free stock is the stored valid one (decision 70)
          const verb = compareDecimal(expired, '1') === 0 ? 'está vencido' : 'estão vencidos'
          issue('quantity', `Só ${formatDecimal(item.free)} ${label} válido. ${formatDecimal(expired)} ${label} ${verb}: descarte antes de usar.`)
        } else {
          // Only the Saída respects the reservations; Perda and Ajuste record physical facts (decision 5)
          issue(
            'quantity',
            `Saldo livre insuficiente: livre ${formatDecimal(item.free)} ${label} (${formatDecimal(item.reserved)} ${label} reservados para produção)`,
          )
        }
      }
    }

    if (takesCost(values) && (values.cost === null || compareDecimal(values.cost, '0') <= 0)) {
      issue('cost', values.movementType === 'purchase' && values.costMode === 'total' ? 'Informe o valor total.' : 'Informe o preço por unidade.')
    }

    const reason = values.reason.trim()
    if (values.movementType !== 'purchase' && reason.length < REASON_MIN) {
      issue('reason', 'Informe o motivo (mínimo de 3 caracteres).')
    }
    if (reason.length > REASON_MAX) issue('reason', `O motivo pode ter até ${REASON_MAX} caracteres.`)
    if (values.notes.length > NOTES_MAX) issue('notes', `As observações podem ter até ${NOTES_MAX} caracteres.`)
  })
}

/** The body of Transactions 02 §4.1 for the chosen type; empty texts are left out. */
export function toCreateMovementPayload(values: MovementFormValues): CreateMovementPayload {
  const base = {
    item_id: values.itemId ?? '',
    quantity: values.quantity ?? '0',
    ...(values.notes.trim() ? { notes: values.notes.trim() } : {}),
  }
  const unit = { unit: values.unit as Unit }
  const reason = values.reason.trim()
  const cost = values.cost ?? '0'
  if (values.movementType === 'purchase') {
    return {
      movement_type: 'purchase',
      ...base,
      ...(values.packageId ? { package_id: values.packageId } : unit),
      cost: values.costMode === 'total' ? { total_value: cost } : { unit_price: cost },
      ...(reason ? { reason } : {}),
    }
  }
  // Only the Saída and the Ajuste "Acrescentar" take a lot (Transactions 13 D1)
  const lot = values.lotId && takesLot(values) ? { lot_id: values.lotId } : {}
  if (values.movementType === 'stock_adjustment') {
    return {
      movement_type: 'stock_adjustment',
      ...base,
      ...unit,
      direction: values.direction,
      ...(values.direction === 'increase' ? { unit_price: cost } : {}),
      ...lot,
      reason,
    }
  }
  return { movement_type: values.movementType, ...base, ...unit, ...lot, reason }
}

/** New balance in the item's display unit: stock ± quantity converted (the preview, §9.4). */
export function previewBalance(values: MovementFormValues, item: MovementContext): string | null {
  const input = movementInput(values, item)
  if (!input || values.quantity === null) return null
  const moved = inputToDisplay(values.quantity, input, { unit: item.unit, base_unit: item.baseUnit })
  return addDecimal(item.stock, isOutgoing(values) ? `-${moved}` : moved, 3)
}

/** The typed unit or the chosen package; null before the choice. */
export function movementInput(values: Pick<MovementFormValues, 'unit' | 'packageId'>, item: MovementContext): MovementInput | null {
  const chosen = activePackage(item, values.packageId)
  if (chosen) return { package: chosen }
  return values.unit ? { unit: values.unit } : null
}
