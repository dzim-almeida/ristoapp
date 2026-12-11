import { z } from 'zod'

/** PreviewOut (Stock-Count 04 §5): the deduplicated summary of an ad hoc selection. */
export const selectionPreviewSchema = z.object({
  item_count: z.number().int(),
  skipped_inactive: z.number().int(),
  groups: z.array(z.object({ id: z.uuid(), name: z.string(), item_count: z.number().int() })),
  too_large: z.boolean(),
})
