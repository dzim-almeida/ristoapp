import { z } from 'zod'

import { MANUAL_LINES_MAX, MANUAL_QUANTITY_MAX, MANUAL_QUANTITY_PLACES } from '../constants'

export const QUANTITY_REQUIRED = 'Informe a quantidade.'
const QUANTITY_POSITIVE = 'A quantidade deve ser maior que zero.'
const QUANTITY_PLACES = 'Use no máximo 3 casas decimais.'
const QUANTITY_MAX = 'Quantidade acima do permitido.'

/**
 * The quantity of a manual line (§7): decimal text, "6,5" or the "6.500" of the field, above zero,
 * up to 3 places and the backend limit. Empty is "Informe a quantidade.".
 */
export const manualQuantitySchema = z
  .string()
  .nullable()
  .superRefine((raw, ctx) => {
    const text = (raw ?? '').trim().replace(',', '.')
    const fail = (message: string) => ctx.addIssue({ code: 'custom', message })
    if (!/^-?\d+(\.\d+)?$/.test(text)) return fail(QUANTITY_REQUIRED)
    const value = Number(text)
    if (value <= 0) return fail(QUANTITY_POSITIVE)
    // Trailing zeros of the field ("6.500") are not places the user typed
    const places = (text.split('.')[1] ?? '').replace(/0+$/, '').length
    if (places > MANUAL_QUANTITY_PLACES) return fail(QUANTITY_PLACES)
    if (value > MANUAL_QUANTITY_MAX) return fail(QUANTITY_MAX)
  })

const REVENUE_POSITIVE = 'Informe um valor maior que zero ou deixe em branco.'
const REVENUE_MAX = 'Valor acima do permitido.'
/** The backend limit of the total of a manual entry (Sales 25). */
const MANUAL_REVENUE_MAX = 999_999_999_999.99

/** The total sold in the period (Sales 29 §6): blank is fine, zero is not (Sales 25 D2). */
export const manualRevenueSchema = z
  .string()
  .nullable()
  .superRefine((raw, ctx) => {
    const text = (raw ?? '').trim().replace(',', '.')
    if (!text) return
    const value = Number(text)
    if (!(value > 0)) ctx.addIssue({ code: 'custom', message: REVENUE_POSITIVE })
    else if (value > MANUAL_REVENUE_MAX) ctx.addIssue({ code: 'custom', message: REVENUE_MAX })
  })

const manualLineSchema = z.object({
  key: z.string(),
  kind: z.enum(['recipe', 'resale_item']),
  id: z.string(),
  quantity: manualQuantitySchema,
})

/** 1 to 200 lines, never the same destination twice (§7; Sales 05 MANUAL_LINES_MAX). */
export const manualLinesSchema = z
  .array(manualLineSchema)
  .min(1, 'Adicione ao menos um item.')
  .max(MANUAL_LINES_MAX, `Use no máximo ${MANUAL_LINES_MAX} itens.`)
  .superRefine((lines, ctx) => {
    const keys = lines.map((line) => line.key)
    if (new Set(keys).size !== keys.length) ctx.addIssue({ code: 'custom', message: 'Este item já foi adicionado.' })
  })
