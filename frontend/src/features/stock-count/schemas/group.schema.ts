import { z } from 'zod'

import { instantSchema, refSchema } from './common.schema'

/** GroupListOut (Stock-Count 02 §5, revision 1): a row of GET /stock-count/groups. */
export const groupListSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  description: z.string().nullable(),
  is_active: z.boolean(),
  item_count: z.number().int(),
  /** Up to 3 in the list; all of them in the detail. */
  routines: z.array(refSchema),
  routine_count: z.number().int(),
  last_changed_by_name: z.string(),
  created_at: instantSchema,
  updated_at: instantSchema,
})

/** GroupItemOut: an item of the group, in its order. */
export const groupItemSchema = z.object({
  item_id: z.uuid(),
  position: z.number().int(),
  name: z.string(),
  sku: z.string().nullable(),
  category: z.string(),
  kind: z.enum(['raw', 'semi_prepared']),
  unit: z.string(),
  is_active: z.boolean(),
})

/** GroupOut: GET /stock-count/groups/{id} and the answer of the writes. */
export const groupSchema = groupListSchema.extend({
  active_item_count: z.number().int(),
  items: z.array(groupItemSchema),
})
