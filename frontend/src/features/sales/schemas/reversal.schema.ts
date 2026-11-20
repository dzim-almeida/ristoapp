// The reversal of a posting (Sales 08 §5): justification of 10 to 400 characters, trimmed, and
// the account password as typed (D2). The backend writes "Estorno de VD-2026-007: " before the
// text, so its limit is 400, not the 500 of the movements (D4).
import { z } from 'zod'

export const REVERSAL_REASON_MIN = 10
export const REVERSAL_REASON_MAX = 400

export const reversalSchema = z.object({
  reason: z
    .string()
    .transform((value) => value.trim())
    .pipe(
      z
        .string()
        .min(1, 'Informe a justificativa.')
        .min(REVERSAL_REASON_MIN, 'A justificativa deve ter pelo menos 10 caracteres.')
        .max(REVERSAL_REASON_MAX, 'A justificativa pode ter no máximo 400 caracteres.'),
    ),
  password: z.string().min(1, 'Informe a sua senha.'),
})

/** The values of the form: the transform changes the output, so the input type. */
export type ReversalFormValues = z.input<typeof reversalSchema>
export type ReversalPayload = z.output<typeof reversalSchema>

export const reversalDefaults = (): ReversalFormValues => ({ reason: '', password: '' })
