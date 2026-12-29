// The cancellation of a posting (Sales 08 §5, Sales 20 D6): only the justification, 10 to 400
// characters, trimmed. Cancelling never touches the stock, so there is no password (Sales 21 K04).
import { z } from 'zod'

export const REVERSAL_REASON_MIN = 10
export const REVERSAL_REASON_MAX = 400
export const REVERSAL_REASON_SHORT = 'Escreva ao menos 10 caracteres.'

export const reversalSchema = z.object({
  reason: z
    .string()
    .transform((value) => value.trim())
    .pipe(
      z
        .string()
        .min(REVERSAL_REASON_MIN, REVERSAL_REASON_SHORT)
        .max(REVERSAL_REASON_MAX, 'A justificativa pode ter no máximo 400 caracteres.'),
    ),
})

/** The values of the form: the transform changes the output, so the input type. */
export type ReversalFormValues = z.input<typeof reversalSchema>
export type ReversalPayload = z.output<typeof reversalSchema>

export const reversalDefaults = (): ReversalFormValues => ({ reason: '' })
