// What a cook sees of an item on the shared device (Operational 13 §7): name, unit, kind, group and category (optional).
// No stock, level nor R$ (count decision 122).
import { z } from 'zod'

import { itemKindSchema, unitSchema } from './common.schema'

export const itemCookSchema = z.object({
  id: z.string(),
  name: z.string(),
  unit: unitSchema,
  kind: itemKindSchema,
  category: z.object({ id: z.string(), name: z.string() }).nullable(),
  group: z.object({ id: z.string(), name: z.string() }),
  is_resale: z.boolean(),
})

export const categoryOptionSchema = z.object({ id: z.string(), name: z.string() })

export type ItemCook = z.infer<typeof itemCookSchema>
export type CategoryOption = z.infer<typeof categoryOptionSchema>
