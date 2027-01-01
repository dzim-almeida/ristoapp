// The items of an execution (Stock-Count 05 §5). The blind count (decision 8): only ItemOpenOut has
// `expected`, and the server sends it only for an open execution in progress.
import { z } from 'zod'

import { instantSchema, refSchema } from './common.schema'

const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)
export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const baseUnitSchema = z.enum(['g', 'ml', 'un'])

export const measurementSchema = z.object({
  id: z.uuid(),
  position: z.number().int(),
  /** As typed, 3 places. */
  quantity: decimalTextSchema,
  unit: unitSchema.nullable(),
  package: refSchema.nullable(),
  /** Base units per measured unit or package, 4 places. */
  applied_factor: decimalTextSchema,
  created_by_name: z.string(),
  created_at: instantSchema,
})

/** An active package of the item, read now (not frozen). */
export const packageSchema = z.object({ id: z.uuid(), name: z.string(), factor: decimalTextSchema })

export const itemInfoSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  sku: z.string().nullable(),
  category: z.string(),
  kind: z.string(),
  /** The display unit. */
  unit: unitSchema,
  base_unit: baseUnitSchema,
  packages: z.array(packageSchema),
})

/** ItemOut: no expected balance, cost nor difference. */
export const itemSchema = z.object({
  id: z.uuid(),
  position: z.number().int(),
  item: itemInfoSchema,
  status: z.enum(['pending', 'counted', 'excluded']),
  version: z.number().int(),
  groups: z.array(refSchema),
  measurements: z.array(measurementSchema),
  /** Display unit, 3 places; null without measurements. */
  total: decimalTextSchema.nullable(),
  excluded: z.object({ reason: z.string(), by: z.string(), at: instantSchema }).nullable(),
  /** The first save (Stock-Count 15, decision 108). */
  measured_at: instantSchema.nullable(),
  /** Labels read in this round (Stock-Count 15). */
  labels_read: z.number().int(),
  /** Whole-lot labels read with a weight in this round (Stock-Count 28, decision 120). */
  pots_weighed: z.number().int(),
  moved_during_count: z.boolean(),
  other_executions: z.array(z.object({ id: z.uuid(), code: z.string(), status: z.string() })),
})

/** ItemOpenOut: the reference balance in the display unit, for the open count only. */
export const itemOpenSchema = itemSchema.extend({ expected: decimalTextSchema })

/** CookItemOut (Stock-Count 50 §5): never `expected` nor the other open counts of the item. */
export const cookItemSchema = itemSchema.omit({ other_executions: true })

/** The open one first (it keeps `expected`), then ItemOut, then the cook's: each wider one would drop a field. */
export const executionItemSchema = z.union([itemOpenSchema, itemSchema, cookItemSchema])

/** CountLabelOut (Stock-Count 15): a label in a count, never its quantity (decision 110). */
export const countLabelSchema = z.object({
  portion_id: z.uuid(),
  lot_id: z.uuid(),
  lot_code: z.string().min(1),
  label: z.string().min(1),
  label_code: z.string().min(1),
  portioning: z.enum(['whole', 'portions']),
  /** Null: expected and not read (open count only). */
  read_at: instantSchema.nullable(),
  read_by_name: z.string().nullable(),
  /** Display unit; the pot of a whole lot. */
  weight: decimalTextSchema.nullable(),
  /** Decision 112: a used label found in the fridge. */
  already_used: z.boolean(),
})

/** LabelInfoOut (GET /inventory/labels/by-code): only which item and lot a label is of. */
export const labelOwnerSchema = z.object({ lot: z.object({ code: z.string().min(1), item_name: z.string().min(1) }) })

/** CountLabelReadOut: the label and the item it went to, now counted (decision 110, revision 6). */
export const countLabelReadSchema = z.object({
  label: countLabelSchema,
  item: z.object({ id: z.uuid(), name: z.string(), status: z.enum(['pending', 'counted', 'excluded']), version: z.number().int() }),
})
