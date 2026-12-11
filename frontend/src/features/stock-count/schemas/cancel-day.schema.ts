import { z } from 'zod'

import { REASON_MAX, REASON_MIN } from '../constants'

/** "Cancelar o dia" (Stock-Count 09 §7): a reason of 10 to 500 characters. */
export const cancelDaySchema = z.object({
  reason: z
    .string()
    .trim()
    .min(REASON_MIN, `Explique o motivo com ao menos ${REASON_MIN} caracteres.`)
    .max(REASON_MAX, `O motivo pode ter até ${REASON_MAX} caracteres.`),
})
