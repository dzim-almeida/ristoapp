// The delivery of a Pedido typed on the screen (Purchasing 08 §7.2): what came, how much was paid, and when.
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

import { toInstant } from '../utils'

export const deliveryLineSchema = z.object({
  purchaseItemId: z.uuid(),
  missed: z.boolean(), // "Não veio"
  quantity: z.string(), // BaseDecimalInput text; prefilled with the ordered quantity
  totalValue: z.string(), // R$, '' when blank
})

/** Where the quantity of a line must be whole: g, ml, un and packages. */
export interface DeliveryLineShape {
  whole: boolean
  noun: string // 'g', 'ml', 'un' or 'embalagens'
}

export const NO_LINE_CAME_MESSAGE = 'Marque ao menos um insumo como recebido. Se nada chegou, não registre a entrega.'

const positive = (text: string): boolean => /^\d+(\.\d+)?$/.test(text.trim()) && compareDecimal(text.trim(), '0') > 0

/** `shapes` is by line index; the schema stays free of the purchase itself. */
export function deliveryLinesSchema(shapes: DeliveryLineShape[]) {
  return z.array(deliveryLineSchema).superRefine((lines, ctx) => {
    if (lines.length > 0 && lines.every((line) => line.missed)) {
      ctx.addIssue({ code: 'custom', path: [], message: NO_LINE_CAME_MESSAGE })
    }
    lines.forEach((line, index) => {
      if (line.missed) return
      const quantity = line.quantity.trim()
      if (!positive(quantity)) {
        ctx.addIssue({ code: 'custom', path: [index, 'quantity'], message: 'Informe a quantidade recebida.' })
      } else if (shapes[index]?.whole && /\.(?!0+$)\d+$/.test(quantity)) {
        ctx.addIssue({ code: 'custom', path: [index, 'quantity'], message: `Use um número inteiro de ${shapes[index]!.noun}.` })
      }
      if (!positive(line.totalValue)) {
        ctx.addIssue({ code: 'custom', path: [index, 'totalValue'], message: 'Informe o valor total pago.' })
      }
    })
  })
}

export const deliveryWhenSchema = z
  .object({ date: z.string(), time: z.string() })
  .superRefine((value, ctx) => {
    const instant = toInstant(value.date, value.time)
    if (instant === null) {
      ctx.addIssue({ code: 'custom', path: ['date'], message: 'Informe a data e a hora do recebimento.' })
    } else if (instant.getTime() > Date.now()) {
      ctx.addIssue({ code: 'custom', path: ['date'], message: 'A data do recebimento não pode ser no futuro.' })
    }
  })
