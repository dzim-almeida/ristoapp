// The separation as the inventory API answers it (Inventory 18 §5; Production 09 §7).
import { z } from 'zod'

import { lotItemSchema, lotPortionSchema, lotSchema, lotStatusSchema } from './lot.schema'
import { decimalTextSchema, lotRefSchema, unitSchema } from './order.schema'

export const separationEntrySchema = z.object({
  /** null = "Sem lote". */
  lot: lotRefSchema.nullable(),
  /** "Porções 1 e 2 de 4"; null for unlotted or a quantity. */
  portions_label: z.string().nullable(),
  /** Remaining separated. */
  quantity: decimalTextSchema,
  /** valid · expiring · expired; null for unlotted. */
  status: lotStatusSchema.nullable(),
  /** The entry an order consumes first ("Use primeiro"). */
  use_first: z.boolean(),
  separated_at: z.string().min(1),
  created_by_name: z.string().min(1),
})

export const separationGroupSchema = z.object({
  item: lotItemSchema,
  separated_valid: decimalTextSchema,
  /** Active reservations of the item (pending orders). */
  requested: decimalTextSchema,
  requested_by: z.array(z.string()),
  missing: decimalTextSchema,
  /** Unlotted first, then by expiry (PVPS). */
  entries: z.array(separationEntrySchema),
})

export const separationsSummarySchema = z.object({
  items_count: z.number().int().nonnegative(),
  short_items_count: z.number().int().nonnegative(),
  expired_count: z.number().int().nonnegative(),
})

export const separationResultSchema = z.object({
  separation_ids: z.array(z.uuid()),
  lot: lotSchema.nullable(),
  item_separated_quantity: decimalTextSchema,
})

export const returnResultSchema = z.object({
  lot: lotSchema.nullable(),
  /** New portions in "Etiqueta pendente" (decision 80). */
  leftovers: z.array(lotPortionSchema),
})

/** A semi-prepared item of the list (GET /inventory/items?kind=semi_prepared): no lot figures. */
export const semiPreparedRowSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  unit: unitSchema,
  stock: decimalTextSchema,
})

/** A semi-prepared item of the "Sem lote" tab, from its detail (GET /inventory/items/{id}):
 * what is still stored without lot, after what was already separated (Production 12). */
export const unlottedItemSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  unit: unitSchema,
  unlotted_stored_quantity: decimalTextSchema.nullable(),
})
