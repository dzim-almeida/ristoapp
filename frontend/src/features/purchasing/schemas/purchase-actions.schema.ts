// Forms of the closing and adjusting actions (Purchasing 09 §7): a reason, a reason and the password, a correction.
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

export const REASON_MIN = 10
export const REASON_MAX = 500

const reason = z
  .string()
  .trim()
  .min(REASON_MIN, 'Informe o motivo, com pelo menos 10 caracteres.')
  .max(REASON_MAX, 'Use no máximo 500 caracteres.')
const password = z.string().min(1, 'Informe a sua senha.') // never trimmed

export const reasonFormSchema = z.object({ reason }) // close and cancel the purchase
export const cancelReceiptFormSchema = z.object({ reason, password })

const positive = (text: string): boolean => /^\d+(\.\d+)?$/.test(text.trim()) && compareDecimal(text.trim(), '0') > 0

/** `shape` says whether the quantity must be whole (g, ml, un and packages) and how to call the unit. */
export function correctReceiptFormSchema(shape: { whole: boolean; noun: string }) {
  return z
    .object({ quantity: z.string(), totalValue: z.string(), withoutSupplier: z.boolean(), reason, password })
    .superRefine((values, ctx) => {
      const quantity = values.quantity.trim()
      if (!positive(quantity)) {
        ctx.addIssue({ code: 'custom', path: ['quantity'], message: 'Informe a quantidade recebida.' })
      } else if (shape.whole && /\.(?!0+$)\d+$/.test(quantity)) {
        ctx.addIssue({ code: 'custom', path: ['quantity'], message: `Use um número inteiro de ${shape.noun}.` })
      }
      if (!positive(values.totalValue)) {
        ctx.addIssue({ code: 'custom', path: ['totalValue'], message: 'Informe o valor total pago.' })
      }
    })
}

export type ReasonFormValues = z.input<typeof reasonFormSchema>
export type CancelReceiptFormValues = z.input<typeof cancelReceiptFormSchema>
export type CorrectReceiptFormValues = z.input<ReturnType<typeof correctReceiptFormSchema>>
