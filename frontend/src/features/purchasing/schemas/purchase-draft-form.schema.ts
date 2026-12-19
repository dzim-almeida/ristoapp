// The form of the draft (Purchasing 06 §7.3): name, description and the lines
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

import {
  itemRefSchema,
  lastPurchaseSchema,
  lineStockSchema,
  packageRefSchema,
  PURCHASE_DESCRIPTION_MAX,
  PURCHASE_ITEMS_MAX,
  PURCHASE_NAME_MAX,
  PURCHASE_NAME_MIN,
  referenceSourceSchema,
} from './purchase.schema'

const NAME_MESSAGE = 'Informe o nome da compra, com 2 a 120 caracteres.'
const WHOLE_UNITS = new Set(['g', 'ml', 'un'])

export const draftLineSchema = z.object({
  key: z.string(), // the item id: one item per purchase
  item: itemRefSchema,
  category: z.string().nullable(),
  quantity: z.string(), // as typed in BaseDecimalInput, '' when blank
  measure: z.string(), // 'unit:kg' | 'package:<uuid>'
  supplierId: z.string().nullable(),
  supplierName: z.string().nullable(), // what the summary shows; not sent
  // what the screen shows and estimates with; refreshed by the API on save
  referencePrice: z.string().nullable(), // per display unit
  referenceSource: referenceSourceSchema.nullable(),
  packages: z.array(packageRefSchema).nullable(), // null = not read yet (line from a suggestion, Purchasing 07)
  stock: lineStockSchema.nullable(),
  lastPurchase: lastPurchaseSchema.nullable(),
  lastPurchasePrice: z.string().nullable(), // fallback when the supplier has no price
})

export const purchaseDraftFormSchema = z
  .object({
    name: z.string().trim().min(PURCHASE_NAME_MIN, NAME_MESSAGE).max(PURCHASE_NAME_MAX, NAME_MESSAGE),
    description: z.string().max(PURCHASE_DESCRIPTION_MAX, 'Use no máximo 500 caracteres.'),
    lines: z.array(draftLineSchema).max(PURCHASE_ITEMS_MAX, 'Limite de 100 insumos por compra.'),
  })
  .superRefine((values, ctx) => {
    values.lines.forEach((line, index) => {
      const quantity = line.quantity.trim()
      if (quantity === '' || !/^\d+(\.\d+)?$/.test(quantity) || compareDecimal(quantity, '0') <= 0) {
        ctx.addIssue({ code: 'custom', path: ['lines', index, 'quantity'], message: 'Informe a quantidade.' })
        return
      }
      const decimals = quantity.split('.')[1]?.replace(/0+$/, '') ?? ''
      const isPackage = line.measure.startsWith('package:')
      const unit = line.measure.startsWith('unit:') ? line.measure.slice(5) : null
      if (decimals.length > 3) {
        ctx.addIssue({ code: 'custom', path: ['lines', index, 'quantity'], message: 'Use no máximo 3 casas decimais.' })
      } else if (decimals.length > 0 && (isPackage || (unit !== null && WHOLE_UNITS.has(unit)))) {
        const noun = isPackage ? 'embalagens' : unit
        ctx.addIssue({ code: 'custom', path: ['lines', index, 'quantity'], message: `Use um número inteiro de ${noun}.` })
      }
    })
  })

export type PurchaseDraftInput = z.input<typeof purchaseDraftFormSchema>
