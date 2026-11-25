import { z } from 'zod'

import { daySchema } from './common.schema'

/** OverviewOut (Stock-Count 03 §5): the four cards. */
export const overviewSchema = z.object({
  today: daySchema,
  scheduled_today: z.number().int(),
  in_progress: z.number().int(),
  awaiting_validation: z.number().int(),
  completed_this_month: z.number().int(),
  overdue: z.number().int(),
})

/** GroupOptionOut (Stock-Count 02): the "Todos os grupos" filter. */
export const groupOptionSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  description: z.string().nullable(),
  item_count: z.number().int(),
})

/** ResponsibleOut (Stock-Count 03): the "Responsável" filter, admin only. */
export const responsibleSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  role: z.enum(['admin', 'stockist']),
})
