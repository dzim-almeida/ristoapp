// Values, validation and payload of the "Nova movimentação" form (Transactions 06 §6, Transactions 21):
// Entrada (Inventory 29), Saída, Perda and Ajuste (Inventory 40). Only the Entrada takes a date.
import { z } from 'zod'

import { addDecimal, compareDecimal, multiplyDecimal } from '@/shared/utils/decimal'

import { NOTES_MAX, REASON_MAX, REASON_MIN } from '../constants'
import type { BaseUnit, CreateMovementPayload, MovementPackage, Unit } from '../types'
import { inputToDisplay, isExactInBase, type MovementInput } from '../utils'

/** The four kinds of the drawer: Entrada, Saída, Perda and Ajuste (Transactions 21 §10.1). */
export type MovementKind = 'purchase' | 'production_use' | 'waste' | 'stock_adjustment'
export type CostMode = 'unit_price' | 'total'
export type Direction = 'increase' | 'decrease'

export interface MovementFormValues {
  /** The kind of the movement: the type selector of the drawer. */
  kind: MovementKind
  /** Ajuste only: up (with a price) or down (at the average cost). */
  direction: Direction
  itemId: string | null
  unit: Unit | null
  /** In place of the unit (decision 41). */
  packageId: string | null
  quantity: string | null
  costMode: CostMode
  /** Unit price (per typed unit) or total value. */
  cost: string | null
  /** The supplier of the Entrada, active and linked to the item; null = without supplier (Transactions 23). */
  supplierId: string | null
  reason: string
  notes: string
  /** When it arrived, local day and time (count decision 130, Transactions 20). */
  receivedDate: string
  receivedTime: string
}

/** What the rules need of the chosen item: its display unit and balance in it. */
export interface MovementContext {
  unit: Unit
  stock: string
  baseUnit: BaseUnit
  packages: MovementPackage[]
}

const pad = (value: number) => String(value).padStart(2, '0')

/** "03/12/2026" and "14:20" of an instant, in the browser's time zone (the masked fields). */
export function localDateTime(now: Date): { date: string; time: string } {
  return {
    date: `${pad(now.getDate())}/${pad(now.getMonth() + 1)}/${now.getFullYear()}`,
    time: `${pad(now.getHours())}:${pad(now.getMinutes())}`,
  }
}

/** The local day ("DD/MM/AAAA") and time ("HH:MM") typed → the instant; null when not a real date or time. */
export function toInstant(date: string, time: string): Date | null {
  const day = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(date)
  const clock = /^(\d{2}):(\d{2})$/.exec(time)
  if (!day || !clock) return null
  const [dd, mm, yyyy] = [Number(day[1]), Number(day[2]), Number(day[3])]
  const [hours, minutes] = [Number(clock[1]), Number(clock[2])]
  if (hours > 23 || minutes > 59) return null
  const instant = new Date(yyyy, mm - 1, dd, hours, minutes)
  // 31/02 rolls over to March: not a real date
  if (instant.getDate() !== dd || instant.getMonth() !== mm - 1) return null
  return instant
}

export const RECEIVED_AT_IN_FUTURE = 'A data do recebimento não pode estar no futuro.'

export const movementFormDefaults = (now: Date = new Date()): MovementFormValues => ({
  kind: 'purchase',
  direction: 'increase',
  itemId: null,
  unit: null,
  packageId: null,
  quantity: null,
  costMode: 'unit_price',
  cost: null,
  supplierId: null,
  reason: '',
  notes: '',
  receivedDate: localDateTime(now).date,
  receivedTime: localDateTime(now).time,
})

const isWhole = (value: string) => /^\d+(\.0*)?$/.test(value)

const CHOOSE_INPUT = 'Escolha a unidade ou a embalagem.'
const CHOOSE_UNIT = 'Escolha a unidade.'
const REASON_RANGE = `O motivo deve ter de ${REASON_MIN} a ${REASON_MAX} caracteres.`

/** Only the Entrada can take a package and a date; the others move the stock in a unit (Inventory 40). */
export const isPurchaseKind = (values: Pick<MovementFormValues, 'kind'>): boolean => values.kind === 'purchase'

/** The Ajuste that adds stock: it has a price (the average cost decides the rest). */
export const isIncreaseAdjustment = (values: Pick<MovementFormValues, 'kind' | 'direction'>): boolean =>
  values.kind === 'stock_adjustment' && values.direction === 'increase'

/** Whether the form asks for a cost: the Entrada and the Ajuste that adds stock (Inventory 40 D2). */
export const hasCost = (values: Pick<MovementFormValues, 'kind' | 'direction'>): boolean =>
  isPurchaseKind(values) || isIncreaseAdjustment(values)

/** The chosen package, only while it is still an active package of the item. */
export function activePackage(item: MovementContext, packageId: string | null): MovementPackage | null {
  return item.packages.find((option) => option.id === packageId && option.is_active) ?? null
}

/**
 * The form schema, with the chosen item read at validation time: the balance changes with
 * the item, the schema does not.
 */
export function movementFormSchema(context: () => MovementContext | null, now: () => Date = () => new Date()) {
  return z.custom<MovementFormValues>().superRefine((values, ctx) => {
    const issue = (path: keyof MovementFormValues, message: string) => ctx.addIssue({ code: 'custom', path: [path], message })
    if (!values.itemId) issue('itemId', 'Escolha o insumo.')

    const { quantity, unit, packageId } = values
    const purchase = isPurchaseKind(values)
    const item = context()
    const chosen = item && purchase ? activePackage(item, packageId) : null
    if (item && purchase && packageId && !chosen) issue('packageId', CHOOSE_INPUT)
    if (item && !unit && (!purchase || !packageId)) issue('unit', purchase ? CHOOSE_INPUT : CHOOSE_UNIT)

    if (quantity === null || compareDecimal(quantity, '0') <= 0) issue('quantity', 'Informe a quantidade.')
    else if (purchase && packageId) {
      // Whole packages, and a base quantity the API keeps exact (decision 41)
      if (!isWhole(quantity)) issue('quantity', 'Informe a quantidade de embalagens sem casas decimais.')
      else if (item && chosen && !isExactInBase(multiplyDecimal(quantity, chosen.factor, 4), item.baseUnit)) {
        issue('quantity', 'Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade.')
      }
    } else if ((unit === 'g' || unit === 'ml') && !isWhole(quantity)) {
      issue('quantity', 'Em g e ml, informe a quantidade sem casas decimais.')
    }

    if (hasCost(values) && (values.cost === null || compareDecimal(values.cost, '0') <= 0)) {
      issue('cost', values.costMode === 'total' ? 'Informe o valor total.' : 'Informe o preço por unidade.')
    }

    // Only the Entrada is dated by the person: the others are dated now (Transactions 21 D2)
    if (purchase) {
      const received = toInstant(values.receivedDate, values.receivedTime)
      if (!received) issue('receivedDate', 'Informe a data e a hora do recebimento.')
      else if (received.getTime() > now().getTime()) issue('receivedDate', RECEIVED_AT_IN_FUTURE)
    }

    const reason = values.reason.trim()
    if (!purchase && (reason.length < REASON_MIN || reason.length > REASON_MAX)) issue('reason', REASON_RANGE)
    else if (reason.length > REASON_MAX) issue('reason', `O motivo pode ter até ${REASON_MAX} caracteres.`)
    if (values.notes.length > NOTES_MAX) issue('notes', `As observações podem ter até ${NOTES_MAX} caracteres.`)
  })
}

/**
 * The body of the movement the drawer sends (Transactions 02 §4.1, Inventory 29 and 40); empty texts
 * are left out. The Entrada takes the date of the receipt; Saída, Perda and Ajuste are in a unit.
 */
export function toCreateMovementPayload(values: MovementFormValues): CreateMovementPayload {
  const reason = values.reason.trim()
  const notes = values.notes.trim()
  const cost = values.cost ?? '0'
  const common = {
    item_id: values.itemId ?? '',
    quantity: values.quantity ?? '0',
    ...(notes ? { notes } : {}),
  }
  if (isPurchaseKind(values)) {
    return {
      movement_type: 'purchase',
      ...common,
      ...(values.packageId ? { package_id: values.packageId } : { unit: values.unit as Unit }),
      cost: values.costMode === 'total' ? { total_value: cost } : { unit_price: cost },
      ...(values.supplierId ? { supplier_id: values.supplierId } : {}),
      ...(reason ? { reason } : {}),
      received_at: (toInstant(values.receivedDate, values.receivedTime) ?? new Date()).toISOString(),
    }
  }
  const unit = values.unit as Unit
  if (values.kind === 'stock_adjustment') {
    return {
      movement_type: 'stock_adjustment',
      ...common,
      unit,
      direction: values.direction,
      // The price only goes up: a decrease leaves at the average cost (Inventory 40, decision 21)
      ...(isIncreaseAdjustment(values) ? { unit_price: cost } : {}),
      reason,
    }
  }
  // Saída and Perda have the same body; the kind says which one it is (Inventory 40)
  const movementType: 'production_use' | 'waste' = values.kind === 'waste' ? 'waste' : 'production_use'
  return { movement_type: movementType, ...common, unit, reason }
}

/** New balance in the item's display unit: stock + quantity converted (the preview, §9.4). */
export function previewBalance(values: MovementFormValues, item: MovementContext): string | null {
  const input = movementInput(values, item)
  if (!input || values.quantity === null) return null
  const moved = inputToDisplay(values.quantity, input, { unit: item.unit, base_unit: item.baseUnit })
  return addDecimal(item.stock, moved, 3)
}

/** The typed unit or the chosen package; null before the choice. */
export function movementInput(values: Pick<MovementFormValues, 'unit' | 'packageId'>, item: MovementContext): MovementInput | null {
  const chosen = activePackage(item, values.packageId)
  if (chosen) return { package: chosen }
  return values.unit ? { unit: values.unit } : null
}
