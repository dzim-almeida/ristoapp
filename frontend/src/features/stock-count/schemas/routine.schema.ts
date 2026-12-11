import { z } from 'zod'

import {
  daySchema,
  executionStatusSchema,
  frequencySchema,
  modalitySchema,
  refSchema,
  routineStatusSchema,
  timeSchema,
} from './common.schema'

/** RoutineListOut (Stock-Count 03 §5, revision 1): one row of GET /stock-count/routines. */
export const routineListSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  status: routineStatusSchema,
  modality: modalitySchema,
  frequency: frequencySchema,
  weekdays: z.array(z.number().int().min(1).max(7)).nullable(),
  month_day: z.number().int().nullable(),
  scheduled_time: timeSchema,
  timezone: z.string(),
  default_responsible: refSchema,
  /** The routine counts every item (decision 136): no groups, the composition taken at each start. */
  all_items: z.boolean(),
  groups: z.array(z.object({ id: z.uuid(), name: z.string(), is_active: z.boolean() })),
  unique_item_count: z.number().int(),
  next_date: daySchema.nullable(),
  overdue_date: daySchema.nullable(),
  startable_date: daySchema.nullable(),
  can_start: z.boolean(),
  not_performed_count: z.number().int(),
  open_execution: z.object({ id: z.uuid(), code: z.string(), status: executionStatusSchema }).nullable(),
  last_changed_by_name: z.string(),
})
