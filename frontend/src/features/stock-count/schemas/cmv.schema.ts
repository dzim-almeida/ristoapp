// The CMV by closed cycle (Stock-Count 30 §5 and Stock-Count 32 §8; backend `stock_count/schemas/cmv.py`).
// Values in R$ come as text; admin only. A cycle goes from a closing to the next one (decisions 142 and 146).
import { z } from 'zod'

import { codeRefSchema, daySchema, instantSchema, refSchema } from './common.schema'

const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

/** A closing that bounds a cycle: its count, its cut and the operational day of the cut. */
export const cycleEndSchema = z.object({
  execution: codeRefSchema,
  cut_at: instantSchema,
  day: daySchema,
})

/** R$ that left the stock, by part (decision 85). */
export const cyclePartsSchema = z.object({
  raw_counted: decimalTextSchema,
  semi_produced: decimalTextSchema,
  semi_out: decimalTextSchema,
  losses: decimalTextSchema,
  surpluses: decimalTextSchema,
  adjustments: decimalTextSchema,
  others: decimalTextSchema,
})

/** The CMV of a closed cycle as the report card shows it (Stock-Count 33):
 * unexplained + production + adjustments + losses + others − surpluses = total. */
export const cycleCompositionSchema = z.object({
  unexplained: decimalTextSchema,
  production: decimalTextSchema,
  adjustments: decimalTextSchema,
  losses: decimalTextSchema,
  others: decimalTextSchema,
  surpluses: decimalTextSchema,
})

/** Why a closed cycle changed after it was validated (Q2A). */
export const cycleRevisionSchema = z.object({
  kind: z.enum(['reversal', 'closing_reversed', 'changed_since_validation']),
  at: instantSchema,
  reason: z.string().nullable(),
  item: refSchema.nullable(),
  movement_type: z.string().nullable(),
  /** Reversal: R$ of the reversal line. Changed since validation: CMV now − CMV at the validation. */
  value: decimalTextSchema.nullable(),
})

export const cycleSchema = z.object({
  start: cycleEndSchema,
  end: cycleEndSchema,
  /** "CMV fechado" (146). */
  total: decimalTextSchema,
  parts: cyclePartsSchema,
  opening_value: decimalTextSchema,
  entries_value: decimalTextSchema,
  closing_value: decimalTextSchema,
  /** cost_adjustment lines of the cycle (Inventory 60), signed: out of the CMV (Stock-Count 42). */
  cost_adjustments_value: decimalTextSchema,
  /** opening_value + entries_value + cost_adjustments_value: the stock of the cycle. */
  stock_value: decimalTextSchema,
  /** total / stock_value × 100, one place; null without stock in the cycle. */
  stock_cmv_percent: decimalTextSchema.nullable(),
  composition: cycleCompositionSchema,
  /** Partial counts validated inside it: the screen explains the average cost (ADR-003 §3). */
  partial_counts: z.number().int(),
  /** Oldest first; empty = never revised. */
  revisions: z.array(cycleRevisionSchema),
  /** Always null while the comparison with sales is off (147); the screen does not show them. */
  revenue: decimalTextSchema.nullable(),
  cmv_percent: decimalTextSchema.nullable(),
})

/** A cycle with an item without measurement: never a value (146). */
export const incompleteCycleSchema = z.object({
  start: cycleEndSchema,
  end: cycleEndSchema,
  missing_items: z.number().int(),
})

export const cmvCyclesSchema = z.object({
  start: daySchema,
  end: daySchema,
  /** Sum of the closed cycles inside the period; null without any. */
  total: decimalTextSchema.nullable(),
  cycles: z.array(cycleSchema),
  incomplete: z.array(incompleteCycleSchema),
})

export const cycleItemSchema = z.object({
  item_id: z.uuid(),
  name: z.string(),
  unit: z.string(),
  kind: z.string(),
  opening_value: decimalTextSchema,
  entries_value: decimalTextSchema,
  /** Signed, out of the CMV (Stock-Count 42). */
  cost_adjustments_value: decimalTextSchema,
  closing_value: decimalTextSchema,
  /** opening + entries + cost adjustments − closing. */
  cmv: decimalTextSchema,
  parts: cyclePartsSchema,
  /** CMV below zero: a surplus, shown as an alert and never blocking. */
  negative: z.boolean(),
})

export const cycleDetailSchema = cycleSchema.extend({ items: z.array(cycleItemSchema) })

export type CycleEnd = z.infer<typeof cycleEndSchema>
export type CycleParts = z.infer<typeof cyclePartsSchema>
export type CycleComposition = z.infer<typeof cycleCompositionSchema>
export type CycleRevision = z.infer<typeof cycleRevisionSchema>
export type Cycle = z.infer<typeof cycleSchema>
export type IncompleteCycle = z.infer<typeof incompleteCycleSchema>
export type CmvCycles = z.infer<typeof cmvCyclesSchema>
export type CycleItem = z.infer<typeof cycleItemSchema>
export type CycleDetail = z.infer<typeof cycleDetailSchema>
