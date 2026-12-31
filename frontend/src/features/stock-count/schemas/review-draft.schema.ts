import { z } from 'zod'

// The draft of the decisions of the review (Stock-Count 64 §4): a password is never part of it.
export const reviewDraftSchema = z.object({
  surpluses: z.array(z.object({ item_id: z.string(), kind: z.enum(['entry', 'kept']), reason: z.string().nullish() })),
  labels: z.array(
    z.object({ portion_id: z.string(), kind: z.enum(['justify', 'reversal', 'discard', 'unread']), reason: z.string().nullish(), cause: z.string().nullish() }),
  ),
  pots: z.array(z.object({ portion_id: z.string(), reason: z.string(), reissue_label: z.boolean() })),
  recounts: z.array(z.string()),
})
export const reviewDraftOutSchema = z.object({
  version: z.number().int(),
  draft: reviewDraftSchema,
  updated_at: z.string().nullable(),
  updated_by_name: z.string().nullable(),
})

export type ReviewDraft = z.infer<typeof reviewDraftSchema>
export type ReviewDraftOut = z.infer<typeof reviewDraftOutSchema>
/** `version` is the one read; 0 when there was no draft. */
export interface ReviewDraftBody {
  version: number
  draft: ReviewDraft
}
