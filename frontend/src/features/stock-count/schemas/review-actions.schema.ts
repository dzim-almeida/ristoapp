// Exclude, recount and validate (Stock-Count 11 §7).
import { z } from 'zod'

import { REASON_MAX, REASON_MIN } from '../constants'
import type { causeCodeSchema } from './result.schema'

/** The reason of an exclusion or a recount: 10 to 500 characters. */
export const reviewReasonSchema = z
  .string()
  .trim()
  .min(REASON_MIN, `Explique o motivo com ao menos ${REASON_MIN} caracteres.`)
  .max(REASON_MAX, `O motivo pode ter até ${REASON_MAX} caracteres.`)

export interface ExcludeItemBody {
  version: number
  reason: string
}

/** No responsible_id keeps the responsible of the execution. */
export interface RecountBody {
  version: number
  reason: string
  responsible_id?: string
}

export interface ValidateBody {
  accepted_moved_item_ids: string[]
  causes: { item_id: string; cause: z.infer<typeof causeCodeSchema> }[]
}
