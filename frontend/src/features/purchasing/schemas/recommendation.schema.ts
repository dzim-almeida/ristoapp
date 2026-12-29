// What `GET /purchasing/purchases/recommendations` answers (Purchasing 03 §4, Revision 1) and the packages of an item
// (Purchasing 07 §7). No quantity, price or package is suggested: the person types the quantity of the line.
import { z } from 'zod'

import { decimalText, isoDateTime, itemRefSchema, packageRefSchema, suggestionSourceSchema, supplierRefSchema } from './purchase.schema'

export const recommendationReasonSchema = z.enum(['coverage', 'below_min'])

export const recommendationSchema = z.object({
  item: itemRefSchema,
  category: z.string(),
  balance: decimalText,
  projected_balance: decimalText,
  daily_consumption: decimalText,
  coverage_days: decimalText,
  min_stock: decimalText.nullable(),
  max_stock: decimalText.nullable(),
  reasons: z.array(recommendationReasonSchema).min(1),
  suggested_supplier: supplierRefSchema.nullable(),
  suggested_supplier_source: suggestionSourceSchema.nullable(),
  window: z.object({
    start: isoDateTime,
    end: isoDateTime,
    days: decimalText,
    cycles: z.number().int().positive(),
    last_count_code: z.string(),
  }),
})

export const recommendationsSchema = z.object({
  generated_at: isoDateTime,
  window_min_days: z.number().int(),
  target_days: z.number().int(),
  consumption_base: z.enum(['ready', 'none']),
  total: z.number().int().nonnegative(),
  items: z.array(recommendationSchema).max(50),
})

// Lines added from a suggestion and not saved yet: only the packages of GET /inventory/items/{id}
export const itemPackagesSchema = z.object({
  packages: z.array(packageRefSchema.extend({ is_active: z.boolean() })),
})
