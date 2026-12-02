// History of the parameters and of the company (Settings 01 and 02): the same shape
import { z } from 'zod'

export const fieldChangeSchema = z.object({ field: z.string(), previous: z.string().nullable(), new: z.string().nullable() })

export const historyItemSchema = z.object({
  id: z.uuid(),
  changed_at: z.string(),
  changed_by_name: z.string(),
  reason: z.string().nullable(),
  changes: z.array(fieldChangeSchema),
})
