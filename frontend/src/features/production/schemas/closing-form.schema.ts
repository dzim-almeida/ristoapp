// The completion and cancellation dialogs (Production 06 §7). The same rules as the API
// (Production 02 §5): the screen refuses before sending.
import { z } from 'zod'

import { orderVolumeSchema } from './new-order.schema'
import { lossCauseSchema } from './order.schema'

export const JUSTIFICATION_MIN = 10
export const JUSTIFICATION_MAX = 400

export const completeFormSchema = z.object({
  actualQuantity: z.string({ error: 'Informe o rendimento real.' }).pipe(orderVolumeSchema),
})

export const cancelFormSchema = z
  .object({
    kind: z.enum(['unused', 'loss'], { error: 'Escolha o que aconteceu.' }).nullable(),
    // The five causes of a declared loss (Production 20)
    category: lossCauseSchema.nullable(),
    justification: z.string(),
  })
  .superRefine((values, ctx) => {
    if (values.kind === null) ctx.addIssue({ code: 'custom', path: ['kind'], message: 'Escolha o que aconteceu.' })
    if (values.kind === 'loss' && values.category === null) {
      ctx.addIssue({ code: 'custom', path: ['category'], message: 'Escolha o motivo da perda.' })
    }
    const justification = values.justification.trim()
    if (justification.length < JUSTIFICATION_MIN) {
      ctx.addIssue({ code: 'custom', path: ['justification'], message: 'Escreva ao menos 10 caracteres.' })
    } else if (justification.length > JUSTIFICATION_MAX) {
      ctx.addIssue({ code: 'custom', path: ['justification'], message: `Use no máximo ${JUSTIFICATION_MAX} caracteres.` })
    }
  })

export type CancelFormValues = z.input<typeof cancelFormSchema>
