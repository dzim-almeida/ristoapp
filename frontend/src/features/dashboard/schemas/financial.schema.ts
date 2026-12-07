// What GET /dashboard/financial answers (Dashboard 02 §5). Money and percentages stay text: the
// screen shows them and never turns them into numbers.
import { z } from 'zod'

import { cycleRefSchema } from './context.schema'

export const variationSchema = z.object({
  previous: z.string(),
  change_percent: z.string().nullable(),
  difference: z.string().nullable(),
  direction: z.enum(['up', 'down', 'flat']),
})

export const noComparisonSchema = z.enum(['first_cycle', 'not_adjacent', 'without_value'])

export const revisionSchema = z.object({
  at: z.string(),
  reason: z.string().nullable(),
  count: z.number().int(),
})

/** One value of a top card: a variation against the previous cycle, or the reason there is none. */
const comparedSchema = z.object({
  variation: variationSchema.nullable(),
  no_comparison: noComparisonSchema.nullable(),
})

const topCardSchema = comparedSchema.extend({ value: z.string() })

export const topCardsSchema = z.object({
  cycle: cycleRefSchema,
  cmv: topCardSchema,
  stock_end: topCardSchema,
  purchases: topCardSchema,
  losses: topCardSchema.extend({ without_value_count: z.number().int() }),
})

export const cmvCalculationSchema = z.object({
  opening_value: z.string(),
  purchases_value: z.string(),
  initial_balances_value: z.string(),
  closing_value: z.string(),
})

export const cmvBlockSchema = comparedSchema.extend({
  cycle: cycleRefSchema,
  is_last_cycle: z.boolean(),
  value: z.string(),
  previous_value: z.string().nullable(),
  calculation: cmvCalculationSchema,
  revision: revisionSchema.nullable(),
})

export const lossCategorySchema = z.object({
  category: z.string(),
  value: z.string(),
  lines: z.number().int(),
  without_value_count: z.number().int(),
})

export const lossesBlockSchema = z.object({
  cycle: cycleRefSchema,
  is_last_cycle: z.boolean(),
  total_value: z.string(),
  without_value_count: z.number().int(),
  by_category: z.array(lossCategorySchema),
})

export const financialSchema = z.object({
  generated_at: z.string(),
  state: z.enum(['ready', 'no_cycle']),
  top: topCardsSchema.nullable(),
  cmv: cmvBlockSchema.nullable(),
  losses: lossesBlockSchema.nullable(),
  incomplete_closing: z.object({ execution_id: z.string().uuid(), missing_items: z.number().int() }).nullable(),
})

export type Variation = z.infer<typeof variationSchema>
export type NoComparison = z.infer<typeof noComparisonSchema>
export type Revision = z.infer<typeof revisionSchema>
export type TopCards = z.infer<typeof topCardsSchema>
export type CmvBlock = z.infer<typeof cmvBlockSchema>
export type LossesBlock = z.infer<typeof lossesBlockSchema>
export type LossCategory = z.infer<typeof lossCategorySchema>
export type Financial = z.infer<typeof financialSchema>
