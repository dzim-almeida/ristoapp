// Pieces shared by the stock-count schemas (Stock-Count 07 §7): the API sends snake_case,
// decimals and dates as text and instants as ISO with an offset.
import { z } from 'zod'

export const daySchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)
export const instantSchema = z.iso.datetime({ offset: true })
export const refSchema = z.object({ id: z.uuid(), name: z.string() })
export const codeRefSchema = z.object({ id: z.uuid(), code: z.string() })

export const modalitySchema = z.enum(['blind', 'open'])
export const executionStatusSchema = z.enum(['draft', 'in_progress', 'awaiting_validation', 'completed', 'cancelled'])
export const executionOriginSchema = z.enum(['routine', 'ad_hoc', 'correction'])
export const executionScopeSchema = z.enum(['routine', 'all', 'categories', 'groups', 'item_groups', 'items'])
