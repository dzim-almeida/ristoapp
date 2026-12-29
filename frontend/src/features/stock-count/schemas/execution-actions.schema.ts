import { z } from 'zod'

import { REASON_MAX, REASON_MIN } from '../constants'

/** "Cancelar contagem" (Stock-Count 10 §7): a reason of 10 to 500 characters, as the day. */
export const cancelExecutionSchema = z.object({
  reason: z
    .string()
    .trim()
    .min(REASON_MIN, `Explique o motivo com ao menos ${REASON_MIN} caracteres.`)
    .max(REASON_MAX, `O motivo pode ter até ${REASON_MAX} caracteres.`),
})

/** "Quem conta?": oneself (assume) or another active admin or stockist. */
export const assignSchema = z.object({ responsibleId: z.uuid('Escolha o novo responsável.') })
