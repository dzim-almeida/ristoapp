import { z } from 'zod'

import { refSchema } from './common.schema'

/** PreviewOut (Stock-Count 52 §4.2): one card per item group, with the default responsible (the caller). */
export const selectionPreviewSchema = z.object({
  item_count: z.number().int(),
  skipped_inactive: z.number().int(),
  groups: z.array(z.object({ id: z.uuid(), name: z.string(), item_count: z.number().int(), responsible: refSchema })),
  too_large: z.boolean(),
  /** The selection covers every countable CMV item: the count will close the cycle (Stock-Count 29). */
  closing: z.boolean(),
})
