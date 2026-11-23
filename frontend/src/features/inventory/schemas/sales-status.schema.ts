// The state of the sales postings (Sales 09 §5), read by the stock for the stale balance notice
// (Inventory 26). Its own schema: a feature never imports another (D1).
import { z } from 'zod'

const daySchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)

export const salesStatusSchema = z.object({
  posted_until: daySchema.nullable(),
  last_confirmed_at: z.iso.datetime({ offset: true }).nullable(),
  rhythm: z.enum(['daily', 'weekly', 'monthly']),
  today: daySchema,
  days_behind: z.number().int().min(0).nullable(),
  overdue: z.boolean(),
})
