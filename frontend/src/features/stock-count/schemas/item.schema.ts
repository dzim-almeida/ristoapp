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
  moved_during_count: z.boolean(),
  other_executions: z.array(z.object({ id: z.uuid(), code: z.string(), status: z.string() })),
})

/** ItemOpenOut: the reference balance in the display unit, for the open count only. */
export const itemOpenSchema = itemSchema.extend({ expected: decimalTextSchema })

/** The open one first: an ItemOut would drop `expected`. */
export const executionItemSchema = z.union([itemOpenSchema, itemSchema])
