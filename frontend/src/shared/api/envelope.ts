// Response envelopes of the API (backend Spec CORE-01). Services validate the
// whole envelope and return only `data`.
import { z } from 'zod'

export function successEnvelope<T extends z.ZodType>(schema: T) {
  return z.object({ success: z.literal(true), data: schema })
}

const paginationMetaSchema = z.object({
  page: z.number().int(),
  page_size: z.number().int(),
  total_items: z.number().int(),
  total_pages: z.number().int(),
})

export function paginatedEnvelope<T extends z.ZodType>(schema: T) {
  return z.object({ success: z.literal(true), data: z.array(schema), meta: paginationMetaSchema })
}
