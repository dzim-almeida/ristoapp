// The forms of the lot actions (Production 23 §8): "Registrar perda", "Descartar vencido" and the
// reversal of a reading. The same bounds as the API (Inventory 39 and 38): the screen refuses before sending.
import { z } from 'zod'

import { lossCauseSchema } from './order.schema'

export const LOT_JUSTIFICATION_MIN = 10
export const LOT_JUSTIFICATION_MAX = 500

const justificationSchema = z
  .string()
  .trim()
  .min(LOT_JUSTIFICATION_MIN, { error: 'Escreva ao menos 10 caracteres.' })
  .max(LOT_JUSTIFICATION_MAX, { error: `Use no máximo ${LOT_JUSTIFICATION_MAX} caracteres.` })

/** "Registrar perda": the cause and the justification; a portioned lot needs the labels chosen (decision 162). */
export function lotLossFormSchema(portioned: boolean) {
  return z
    .object({
      cause: lossCauseSchema.nullable(),
      justification: justificationSchema,
      portionNumbers: z.array(z.number().int()),
    })
    .superRefine((values, ctx) => {
      if (values.cause === null) ctx.addIssue({ code: 'custom', path: ['cause'], message: 'Escolha a causa da perda.' })
      if (portioned && values.portionNumbers.length === 0) {
        ctx.addIssue({ code: 'custom', path: ['portionNumbers'], message: 'Escolha ao menos uma etiqueta.' })
      }
    })
}

/** "Descartar vencido": only the justification (decision 163). */
export const discardFormSchema = z.object({ justification: justificationSchema })

/** "Estornar leitura" (admin): the password and the reason (decision 152). */
export const reverseReadingSchema = z.object({
  password: z.string().min(1, { error: 'Informe sua senha.' }),
  reason: justificationSchema,
})

export type LotLossFormValues = z.input<ReturnType<typeof lotLossFormSchema>>
