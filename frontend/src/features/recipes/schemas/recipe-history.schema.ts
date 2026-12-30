// The history of a recipe card, as the API answers it (Tech-spec 32 §5).
import { z } from 'zod'

export const recipeHistoryEntrySchema = z.object({
  id: z.uuid(),
  /** As it was then. */
  actor_name: z.string(),
  // Free text: a new action or field of the API must not break the page (Tech-spec 38 §6.3)
  action: z.string(),
  /** By field; null on the registration and on a change of status. */
  changes: z.record(z.string(), z.unknown()).nullable(),
  created_at: z.iso.datetime({ offset: true }),
})

export const historyChangeSchema = z.object({ from: z.unknown(), to: z.unknown() })

const lineSchema = z.object({
  name: z.string(),
  unit: z.string(),
  gross: z.string(),
  net: z.string(),
})
export const historyItemsSchema = z.object({
  added: z.array(lineSchema),
  removed: z.array(lineSchema),
  changed: z.array(z.object({ name: z.string(), from: lineSchema, to: lineSchema })),
})

const shelfLivesSchema = z.array(z.object({ name: z.string(), hours: z.number() })).nullable()
export const historyShelfLivesSchema = z.object({ from: shelfLivesSchema, to: shelfLivesSchema })
