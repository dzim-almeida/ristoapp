// GET /dashboard/cmv: everything that comes from the cycles
import { z } from 'zod'

import { countRefSchema, daySchema, decimalSchema, flowSchema, groupRefSchema, incompleteCountSchema, monthSchema } from './common.schema'

const dayRangeSchema = z.object({ start: daySchema, end: daySchema })
const codeRefSchema = z.object({ id: z.uuid(), code: z.string() })
const salesPostingSchema = codeRefSchema.extend({ period_start: daySchema, period_end: daySchema })

/** What keeps a cycle, or the period, without a CMV %. A new reason of the API does not break the screen. */
const salesGapsSchema = z.object({
  reasons: z.array(z.string()),
  missing_days: z.array(dayRangeSchema),
  unconfirmed_closings: z.array(codeRefSchema),
  crossing_postings: z.array(salesPostingSchema),
  overlaps: z.array(z.object({ first: salesPostingSchema, second: salesPostingSchema })),
  postings_without_value: z.array(salesPostingSchema),
  postings_incomplete_value: z.array(salesPostingSchema),
})

const stockSchema = z.object({
  count: countRefSchema,
  total: decimalSchema,
  groups: z.array(z.object({ group: groupRefSchema, value: decimalSchema, percent: decimalSchema.nullable() })),
})

const pathSchema = z.object({
  /** null: the form without sales ("Saída sem registro"). */
  sales: decimalSchema.nullable(),
  production: decimalSchema,
  losses: decimalSchema,
  adjustments: decimalSchema,
  unexplained: decimalSchema,
  total: decimalSchema,
})

const lossesSchema = z.object({
  total: decimalSchema,
  causes: z.array(z.object({ cause: z.string(), value: decimalSchema })),
})

const groupsSchema = z.object({
  rows: z.array(flowSchema.extend({ group: groupRefSchema, items: z.number().int(), in_block: z.boolean() })),
  others: z.object({ groups: z.number().int(), cmv: decimalSchema, cmv_percent: decimalSchema.nullable() }).nullable(),
  total: flowSchema,
  outside: z.array(z.object({ group: groupRefSchema, counts_in_cmv: z.boolean(), purchases_value: decimalSchema })),
  outside_purchases_value: decimalSchema,
})

const periodSalesSchema = salesGapsSchema.extend({
  status: z.enum(['off', 'never_posted', 'incomplete', 'complete']),
  cycles: z.number().int(),
  cycles_with_quantities: z.number().int(),
  cycles_with_revenue: z.number().int(),
  missing_days_count: z.number().int(),
  ignored_products: z.number().int(),
  missing_cost_products: z.number().int(),
})

const ratesSchema = z.object({
  cmv_percent: decimalSchema.nullable(),
  forecast_percent: decimalSchema.nullable(),
  above_forecast_percent: decimalSchema.nullable(),
})

const cycleResultSchema = ratesSchema.extend({
  count: countRefSchema,
  start_day: daySchema,
  end_day: daySchema,
  days: z.number().int(),
  month: monthSchema,
  /** Of the period before: only in the chart. */
  previous: z.boolean(),
  excluded: z.boolean(),
  missing_at: incompleteCountSchema.nullable(),
  stock_value: decimalSchema.nullable(),
  cmv: decimalSchema.nullable(),
  sales: salesGapsSchema
    .extend({ start: daySchema.nullable(), end: daySchema.nullable(), covered_percent: decimalSchema.nullable() })
    .nullable(),
})

const sumResultSchema = ratesSchema.extend({
  cycles: z.number().int(),
  stock_value: decimalSchema,
  cmv: decimalSchema,
  cycles_with_revenue: z.number().int(),
  cycles_with_quantities: z.number().int(),
})

const resultsSchema = z.object({
  chart_by: z.enum(['cycle', 'month']),
  chart_unit: z.enum(['percent', 'money']),
  cycles: z.array(cycleResultSchema),
  months: z.array(sumResultSchema.extend({ month: monthSchema, previous: z.boolean() })),
  total: sumResultSchema,
})

export const cmvSchema = z.object({
  summary: z.object({
    cmv: decimalSchema.nullable(),
    stock_value: decimalSchema.nullable(),
    purchases_value: decimalSchema.nullable(),
    losses_value: decimalSchema.nullable(),
  }),
  stock: stockSchema.nullable(),
  path: pathSchema.nullable(),
  losses: lossesSchema.nullable(),
  groups: groupsSchema.nullable(),
  sales: periodSalesSchema.nullable(),
  results: resultsSchema.nullable(),
})
