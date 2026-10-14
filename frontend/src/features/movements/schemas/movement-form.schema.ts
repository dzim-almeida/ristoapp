// Values, validation and payload of the "Nova Movimentação" form (Transactions 06 §6).
import { z } from 'zod'

import { addDecimal, compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { REASON_MAX, REASON_MIN, NOTES_MAX, UNIT_LABELS } from '../constants'
import type { CreateMovementPayload, Unit } from '../types'
import { toUnit } from '../utils'

export type MovementKind = 'purchase' | 'production_use' | 'waste' | 'stock_adjustment'
export type CostMode = 'unit_price' | 'total'
export type Direction = 'increase' | 'decrease'

export interface MovementFormValues {
  movementType: MovementKind
  itemId: string | null
  /** Only for stock_adjustment. */
  direction: Direction
  unit: Unit | null
  quantity: string | null
  /** Only for purchase. */
  costMode: CostMode
  /** Unit price (per typed unit) or total value. */
  cost: string | null
  reason: string
  notes: string
}

/** What the rules need of the chosen item: its display unit and balance in it. */
export interface MovementContext {
  unit: Unit
  stock: string
}

export const movementFormDefaults = (): MovementFormValues => ({
  movementType: 'purchase', // as the Figma (D1)
  itemId: null,
  direction: 'increase',
  unit: null,
  quantity: null,
  costMode: 'unit_price',
  cost: null,
  reason: '',
  notes: '',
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

const isWhole = (value: string) => /^\d+(\.0*)?$/.test(value)

/**
 * The form schema, with the chosen item read at validation time: the balance changes with
 * the item, the schema does not.
 */
export function movementFormSchema(context: () => MovementContext | null) {
  return z.custom<MovementFormValues>().superRefine((values, ctx) => {
    const issue = (path: keyof MovementFormValues, message: string) => ctx.addIssue({ code: 'custom', path: [path], message })
    if (!values.itemId) issue('itemId', 'Escolha o insumo.')

    const { quantity, unit } = values
    if (quantity === null || compareDecimal(quantity, '0') <= 0) issue('quantity', 'Informe a quantidade.')
    else if ((unit === 'g' || unit === 'ml') && !isWhole(quantity)) {
      issue('quantity', 'Em g e ml, informe a quantidade sem casas decimais.')
    } else {
      const item = context()
      if (item && unit && isOutgoing(values) && compareDecimal(toUnit(quantity, unit, item.unit), item.stock) > 0) {
        issue('quantity', `Saldo insuficiente: disponível ${formatDecimal(item.stock)} ${UNIT_LABELS[item.unit]}`)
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
    unit: values.unit as Unit,
    ...(values.notes.trim() ? { notes: values.notes.trim() } : {}),
  }
  const reason = values.reason.trim()
  const cost = values.cost ?? '0'
  if (values.movementType === 'purchase') {
    return {
      movement_type: 'purchase',
      ...base,
      cost: values.costMode === 'total' ? { total_value: cost } : { unit_price: cost },
      ...(reason ? { reason } : {}),
    }
  }
  if (values.movementType === 'stock_adjustment') {
    return {
      movement_type: 'stock_adjustment',
      ...base,
      direction: values.direction,
      ...(values.direction === 'increase' ? { unit_price: cost } : {}),
      reason,
    }
  }
  return { movement_type: values.movementType, ...base, reason }
}

/** New balance in the item's display unit: stock ± quantity converted (the preview, §9.4). */
export function previewBalance(values: MovementFormValues, item: MovementContext): string | null {
  if (!values.unit || values.quantity === null) return null
  const moved = toUnit(values.quantity, values.unit, item.unit)
  return addDecimal(item.stock, isOutgoing(values) ? `-${moved}` : moved, 3)
}
