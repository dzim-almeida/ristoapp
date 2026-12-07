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

/** Several items recounted at once, with one reason: POST /executions/{id}/recount (pending item 16). */
export interface RecountBatchBody {
  items: { item_id: string; version: number }[]
  reason: string
  responsible_id?: string
}

/** The causes the validation takes (CauseIn of Stock-Count 16). The screen sends none (Stock-Count 32 D7). */
export const VALIDATION_CAUSES = ['breakage', 'waste', 'unlogged_consumption', 'unidentified'] as const
export type ValidationCause = (typeof VALIDATION_CAUSES)[number]

/** The unified list of the label not found that is discarded (Revision 8 D4): the label is the cause. */
export const DISCARD_CAUSES = ['Estragou', 'Queda ou quebra', 'Contaminação', 'Erro de preparo', 'Outro', 'Vencida'] as const
export type DiscardCause = (typeof DISCARD_CAUSES)[number]

/**
 * Validate and write off (Stock-Count 16 §5, Revision 8 of the agreement). The resolutions kept on the
 * screen go together (D3). `causes` stays empty: the screen has no cause column (D7).
 */
export interface ValidateBody {
  purchases_attested: boolean
  causes: { item_id: string; cause: ValidationCause }[]
  accepted_surpluses: { item_id: string; reason: string }[]
  /** "Manter o estoque atual": the positive difference is not written, with no reason (D3). */
  kept_surpluses: string[]
  found_labels: { portion_id: string; action: 'justify'; reason: string }[]
  discards: { portion_id: string; cause: string; reason: string }[]
  unread_labels: { portion_id: string }[]
  /** The pots weighed above their balance whose weight is accepted, with a new label or not (decision 153); the backend defaults it to []. */
  irregular_pots?: { portion_id: string; reason: string; reissue_label: boolean }[]
  /** The used labels whose reading is reversed; the password is checked here (D5, decision 172). */
  read_reversals: string[]
  password?: string
}

/** The reversal of a validated count (Stock-Count 20 §8): the justification and the password, as typed. */
export const reverseCountSchema = z.object({
  reason: z.string().trim().min(REASON_MIN, 'Escreva ao menos 10 caracteres.').max(REASON_MAX, 'A justificativa pode ter até 500 caracteres.'),
  password: z.string().min(1, 'Informe a sua senha.'),
})
export type ReverseCountBody = z.output<typeof reverseCountSchema>
