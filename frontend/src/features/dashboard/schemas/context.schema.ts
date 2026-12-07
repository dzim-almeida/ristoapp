// What GET /dashboard/context answers (Dashboard 01 §5). Dates and cuts stay text: they go back to
// the API verbatim (from_at and to_at have microseconds that a Date would lose).
import { z } from 'zod'

export const cycleRefSchema = z.object({
  execution_id: z.string().uuid(),
  code: z.string(),
  start_day: z.string(), // "2026-11-22": the operational day of the start cut
  end_day: z.string(),
  start_cut_at: z.string(),
  end_cut_at: z.string(),
  from_at: z.string(), // +1 µs applied by the backend: pass back verbatim
  to_at: z.string(),
  revised_at: z.string().nullable(),
})

export const closingSchema = z.object({
  execution_id: z.string().uuid(),
  code: z.string(),
  cut_at: z.string(),
  day: z.string(),
  complete: z.boolean(),
  missing_items: z.number().int(),
  reversed: z.boolean(),
})

export const contextSchema = z.object({
  generated_at: z.string(),
  cycles: z.array(cycleRefSchema), // newest first, up to 8
  latest_closing: closingSchema.nullable(),
})

export type CycleRef = z.infer<typeof cycleRefSchema>
export type Closing = z.infer<typeof closingSchema>
export type Context = z.infer<typeof contextSchema>
