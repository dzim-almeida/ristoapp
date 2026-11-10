// Lots, labels, history and origin as the inventory API answers them (Inventory 17 to 19 §5;
// Production 08 §7). Decimals as text, dates as ISO; no values in R$.
import { z } from 'zod'

import { decimalTextSchema, lotRefSchema, unitSchema } from './order.schema'

export const lotStatusSchema = z.enum(['valid', 'expiring', 'expired', 'depleted'])
export const portionStatusSchema = z.enum(['stored', 'separated', 'used', 'replaced', 'label_pending'])
export const portionKindSchema = z.enum(['whole', 'portion', 'remainder', 'leftover'])

const shelfLifeSchema = z.object({ value: z.number().int(), unit: z.enum(['hours', 'days']), hours: z.number().int() })

export const lotItemSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  category_name: z.string(),
  unit: unitSchema,
})

export const lotModeSchema = z.object({
  name: z.string().min(1),
  /** Printed on the label ("até 4 °C"). */
  temperature_range: z.string(),
  shelf_life: shelfLifeSchema,
})

export { lotRefSchema }

export const lotListItemSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  item: lotItemSchema,
  produced_at: z.string().min(1),
  expires_at: z.string().min(1),
  status: lotStatusSchema,
  conservation_mode: lotModeSchema,
  initial_quantity: decimalTextSchema,
  balance: decimalTextSchema,
  label_count: z.number().int().nonnegative(),
  /** "Menor prazo" (decision 54). */
  limited_by_shorter_expiry: z.boolean(),
  created_by_name: z.string().min(1),
  separated_quantity: decimalTextSchema,
})

export const lotPortionSchema = z.object({
  id: z.uuid(),
  number: z.number().int(),
  kind: portionKindSchema,
  label: z.string().min(1),
  quantity: decimalTextSchema,
  status: portionStatusSchema,
})

export const lotSchema = lotListItemSchema.extend({
  stored_quantity: decimalTextSchema,
  /** The production order. */
  reference_id: z.uuid(),
  portioning: z.enum(['whole', 'portions']),
  portion_quantity: decimalTextSchema.nullable(),
  portion_count: z.number().int().nullable(),
  remainder_quantity: decimalTextSchema.nullable(),
  /** "Origem sem lote" (decision 54). */
  origin_unlotted: z.boolean(),
  limited_by: lotRefSchema.nullable(),
  portions: z.array(lotPortionSchema),
})

export const lotsSummarySchema = z.object({
  valid_count: z.number().int().nonnegative(),
  expiring_count: z.number().int().nonnegative(),
  expired_with_balance_count: z.number().int().nonnegative(),
  /** Semi-prepared items with "Sem lote" balance (decision 49). */
  unlotted_items_count: z.number().int().nonnegative(),
})

export const lotLabelSchema = z.object({
  portion_id: z.uuid(),
  /** Goes in the QR link (decision 79). */
  portion_number: z.number().int(),
  label: z.string().min(1),
  quantity: decimalTextSchema,
  status: portionStatusSchema,
  printable: z.boolean(),
  not_printable_reason: z.string().nullable(),
  last_printed_at: z.string().nullable(),
  last_printed_by_name: z.string().nullable(),
  print_count: z.number().int().nonnegative(),
})

export const lotLabelsSchema = z.object({
  lot_id: z.uuid(),
  code: z.string().min(1),
  item_name: z.string().min(1),
  unit: unitSchema,
  produced_at: z.string().min(1),
  expires_at: z.string().min(1),
  conservation_mode_name: z.string().min(1),
  temperature_range: z.string(),
  responsible_name: z.string().min(1),
  /** Initial quantity ("Lote 9,5 L"). */
  lot_quantity: decimalTextSchema,
  labels: z.array(lotLabelSchema),
})

export const lotMovementSchema = z.object({
  created_at: z.string().min(1),
  actor_name: z.string().min(1),
  movement_type: z.string().min(1),
  /** "Entrada de produção", "Consumo em OP", "Saída", "Perda", "Ajuste", "Estorno" (decision 72). */
  label: z.string().min(1),
  movement_code: z.string().min(1),
  reference: z.object({ id: z.uuid(), code: z.string().min(1) }).nullable(),
  reason: z.string().nullable(),
  /** Signed, from this lot. */
  quantity: decimalTextSchema,
  lot_balance_after: decimalTextSchema,
})

export const lotInputSchema = z.object({
  item: lotItemSchema,
  kind: z.enum(['raw', 'semi_prepared']),
  quantity: decimalTextSchema,
  /** Semi-prepared: the lots it came from (null = "Sem lote"); raw: empty. */
  lots: z.array(z.object({ lot: lotRefSchema.nullable(), quantity: decimalTextSchema })),
})

/** An inventory category of the filter (GET /inventory/categories/options). */
export const itemCategoryOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1) })
