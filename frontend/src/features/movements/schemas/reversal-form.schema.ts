// The reversal form (Transactions 07 §6): justification of 10 to 500 characters and the password.
import { z } from 'zod'

export const REVERSAL_REASON_MIN = 10
export const REVERSAL_REASON_MAX = 500

export const reversalFormSchema = z.object({
  reason: z
    .string()
    .transform((value) => value.trim())
    .pipe(
      z
        .string()
        .min(REVERSAL_REASON_MIN, 'A justificativa precisa de pelo menos 10 caracteres.')
        .max(REVERSAL_REASON_MAX, 'A justificativa pode ter até 500 caracteres.'),
    ),
  password: z.string().min(1, 'Informe sua senha.').max(128),
})

/** Values of the form: the transform changes the output, so the input type (frontend rule §4). */
export type ReversalFormValues = z.input<typeof reversalFormSchema>
export type ReversalPayload = z.output<typeof reversalFormSchema>

export const reversalFormDefaults = (): ReversalFormValues => ({ reason: '', password: '' })
