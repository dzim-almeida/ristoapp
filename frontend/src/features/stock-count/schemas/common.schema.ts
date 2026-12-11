// Pieces shared by the stock-count schemas (Stock-Count 07 §7): the API sends snake_case,
// decimals and dates as text and instants as ISO with an offset.
import { z } from 'zod'

export const daySchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)
/** Local time of a routine, "08:30:00" (or "08:30"). */
export const timeSchema = z.string().regex(/^\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/)
export const instantSchema = z.iso.datetime({ offset: true })
export const refSchema = z.object({ id: z.uuid(), name: z.string() })
export const codeRefSchema = z.object({ id: z.uuid(), code: z.string() })

export const frequencySchema = z.enum(['daily', 'weekly', 'biweekly', 'monthly'])
export const modalitySchema = z.enum(['blind', 'open'])
export const routineStatusSchema = z.enum(['active', 'paused'])
export const executionStatusSchema = z.enum(['draft', 'in_progress', 'awaiting_validation', 'completed', 'cancelled'])
export const executionOriginSchema = z.enum(['routine', 'ad_hoc', 'correction'])
export const executionScopeSchema = z.enum(['routine', 'all', 'categories', 'groups', 'items'])
