// What the device label reading writes in one go (Operational 09 §4; Operational 10 §8) and the
// labels of a lot it prints for a leftover (A12). Declared here: features do not import each other.
import { z } from 'zod'

import { decimalTextSchema, unitSchema } from './common.schema'
import { labelUseSchema, lotRefSchema, portionStatusSchema } from './label.schema'

/** The new label of a leftover. */
export const lotPortionSchema = z.object({
  id: z.uuid(),
  number: z.number().int().positive(),
  kind: z.string(),
  label: z.string().min(1),
  quantity: decimalTextSchema,
  status: portionStatusSchema,
})

export const labelBatchResultSchema = z.object({
  kind: z.enum(['use', 'return', 'leftover']),
  use: labelUseSchema,
  corrected_lot: lotRefSchema.nullable(),
  portion: lotPortionSchema.nullable(),
})

export const labelBatchSchema = z.object({ results: z.array(labelBatchResultSchema) })

/** GET /lots/{id}/labels, as the print of a leftover needs it (UI-09). */
export const printLabelsSchema = z.object({
  lot_id: z.uuid(),
  code: z.string().min(1),
  item_name: z.string().min(1),
  unit: unitSchema,
  produced_at: z.string().min(1),
  expires_at: z.string().min(1),
  conservation_mode_name: z.string().min(1),
  temperature_range: z.string(),
  responsible_name: z.string().min(1),
  lot_quantity: decimalTextSchema,
  labels: z.array(
    z
      .object({
        portion_id: z.uuid(),
        portion_number: z.number().int(),
        label: z.string().min(1),
        quantity: decimalTextSchema,
        printable: z.boolean(),
      })
      .loose(),
  ),
})
