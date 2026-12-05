// The CMV of a period (Stock-Count 24 §8; backend Stock-Count 23). Values in R$ come as text; admin only.
import { z } from 'zod'

import { daySchema, instantSchema } from './common.schema'

const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

/** Exact between complete cuts, prorated with an end inside a closed week, estimated after the last cut (132). */
export const cmvSealSchema = z.enum(['exact', 'prorated', 'estimated'])

export const cmvDaySchema = z.object({
  day: daySchema,
  status: z.enum(['exact', 'prorated', 'estimated', 'none']),
  /** R$; null when "none". */
  value: decimalTextSchema.nullable(),
  /** The part with a known day (semi read, discards, returns). */
  known: decimalTextSchema.nullable(),
})

export const cmvWindowSchema = z.object({
  start: instantSchema,
  end: instantSchema,
  first_day: daySchema,
  last_day: daySchema,
  total: decimalTextSchema,
  known: decimalTextSchema,
  spread: z.enum(['sales', 'even']),
})

export const cmvPeriodSchema = z.object({
  start: daySchema,
  end: daySchema,
  /** Null: no day with a CMV. */
  seal: cmvSealSchema.nullable(),
  total: decimalTextSchema.nullable(),
  inexact_days: z.number().int(),
  inexact_value: decimalTextSchema,
  days_without_cmv: z.number().int(),
  /** Only when whole postings cover every day (135). */
  revenue: decimalTextSchema.nullable(),
  cmv_percent: decimalTextSchema.nullable(),
  days: z.array(cmvDaySchema),
  windows: z.array(cmvWindowSchema),
})

export type CmvSeal = z.infer<typeof cmvSealSchema>
export type CmvDay = z.infer<typeof cmvDaySchema>
export type CmvWindow = z.infer<typeof cmvWindowSchema>
export type PeriodCmv = z.infer<typeof cmvPeriodSchema>
