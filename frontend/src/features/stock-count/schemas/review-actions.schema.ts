// Exclude, recount and validate (Stock-Count 11 §7).
import { z } from 'zod'

import { REASON_MAX, REASON_MIN } from '../constants'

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

/** The causes the validation takes (CauseIn of Stock-Count 16). */
export const VALIDATION_CAUSES = ['breakage', 'waste', 'unlogged_consumption', 'unidentified'] as const
export type ValidationCause = (typeof VALIDATION_CAUSES)[number]

/** Validate and write off (Stock-Count 16 §5): the resolutions kept on the screen go together (D3). */
export interface ValidateBody {
  purchases_attested: boolean
  causes: { item_id: string; cause: ValidationCause }[]
  accepted_surpluses: { item_id: string; reason: string }[]
  found_labels: { portion_id: string; action: 'return' | 'justify'; reason?: string }[]
}
