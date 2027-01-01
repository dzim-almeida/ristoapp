// GET /dashboard/periods: the options of the period field and the period chosen
import { z } from 'zod'

import { countRefSchema, daySchema, incompleteCountSchema, monthSchema } from './common.schema'

const cyclesOptionSchema = z.object({ cycles: z.number().int(), start_day: daySchema, end_day: daySchema })

export const selectedPeriodSchema = z.object({
  period: z.enum(['last_cycle', 'last_3_cycles', 'custom', 'month', 'last_3_months', 'year', 'open']),
  stage: z.enum(['closed', 'empty', 'open', 'first_count', 'no_count']),
  first_month: monthSchema.nullable(),
  last_month: monthSchema.nullable(),
  year: z.number().int().nullable(),
  start_day: daySchema.nullable(),
  end_day: daySchema.nullable(),
  cycles: z.number().int(),
  first_count: countRefSchema.nullable(),
  last_count: countRefSchema.nullable(),
  /** Cycles left out of every number, around a count with items not measured. */
  excluded: z.array(cyclesOptionSchema.extend({ counts: z.array(incompleteCountSchema) })),
})

export const periodsSchema = z.object({
  selected: selectedPeriodSchema,
  last_cycle: cyclesOptionSchema.nullable(),
  last_3_cycles: cyclesOptionSchema.nullable(),
  months: z.array(z.object({ month: monthSchema, cycles: z.number().int(), excluded_cycles: z.number().int() })),
  last_3_months: z.object({ first_month: monthSchema, last_month: monthSchema, cycles: z.number().int() }).nullable(),
  years: z.array(z.object({ year: z.number().int(), cycles: z.number().int() })),
  open_since: daySchema.nullable(),
  counts: z.array(countRefSchema.extend({ complete: z.boolean(), closes_cycle: z.boolean() })),
})
