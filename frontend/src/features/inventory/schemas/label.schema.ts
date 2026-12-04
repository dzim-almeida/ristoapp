// What the label reading reads and writes (Inventory 30 §5; Inventory 32 §8.1). No balance and no
// R$ (count decision 122). The lot of a lot by code is declared here: features do not import each
// other (frontend rule §3).
import { z } from 'zod'

import { decimalTextSchema, unitSchema } from './common.schema'
import { lotSituationSchema } from './lot.schema'

// No "separated" since Stock-Count 22: the separation left with its table
export const portionStatusSchema = z.enum(['label_pending', 'stored', 'used', 'replaced'])

export const lotRefSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  item_name: z.string().min(1),
  expires_at: z.string().min(1),
})

export const labelReturnEntrySchema = z.object({
  kind: z.enum(['return', 'leftover']),
  quantity: decimalTextSchema,
  actor_name: z.string().min(1),
  justification: z.string().nullable(),
  created_at: z.string().min(1),
})

export const labelUseSchema = z.object({
  id: z.uuid(),
  lot: lotRefSchema,
  portion_number: z.number().int().positive(),
  portion_label: z.string().min(1),
  unit: unitSchema,
  quantity: decimalTextSchema,
  returned_quantity: decimalTextSchema,
  remaining_quantity: decimalTextSchema,
  actor_name: z.string().min(1),
  used_at: z.string().min(1),
  /** The order it was read in. */
  reference: z.object({ id: z.uuid(), code: z.string() }).nullable(),
  returns: z.array(labelReturnEntrySchema),
  can_return: z.boolean(),
  needs_password: z.boolean(),
  return_refusal: z.string().nullable(),
  can_label_leftover: z.boolean(),
})

export const labelInfoSchema = z.object({
  lot: lotRefSchema,
  lot_status: lotSituationSchema,
  item: z.object({ id: z.uuid(), name: z.string().min(1), category_name: z.string(), unit: unitSchema }),
  portioning: z.enum(['portions', 'whole']),
  portion_number: z.number().int().positive(),
  portion_label: z.string().min(1),
  label_code: z.string().min(1),
  status: portionStatusSchema,
  /** null on a whole lot (decision 122). */
  quantity: decimalTextSchema.nullable(),
  needs_quantity: z.boolean(),
  can_use: z.boolean(),
  use_refusal: z.string().nullable(),
  /** With something left to return, newest first. */
  uses: z.array(labelUseSchema),
})

export const labelReturnResultSchema = z.object({ use: labelUseSchema, corrected_lot: lotRefSchema.nullable() })

export const labelLeftoverResultSchema = z.object({
  use: labelUseSchema,
  portion: z.object({ id: z.uuid(), number: z.number().int(), label: z.string() }).loose(),
})

/** GET /lots/by-code: the admin and the cook get different bodies; the dialog reads what both have. */
export const lotByCodeSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  item: z.object({ id: z.uuid(), name: z.string().min(1), unit: unitSchema }).loose(),
  expires_at: z.string().min(1),
  status: lotSituationSchema,
  conservation_mode: z.object({ name: z.string().min(1), temperature_range: z.string() }).loose(),
  portioning: z.enum(['portions', 'whole']),
  portions: z.array(
    z.object({
      number: z.number().int().positive(),
      kind: z.string(),
      label: z.string(),
      // null on the pot of a whole lot, for the cook
      quantity: decimalTextSchema.nullable(),
      status: portionStatusSchema,
    }),
  ),
})
