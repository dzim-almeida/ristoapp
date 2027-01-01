// GET /dashboard/purchases, /dashboard/prices and /dashboard/suppliers
import { z } from 'zod'

import { daySchema, decimalSchema, monthSchema, refSchema } from './common.schema'

const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])

const comparisonSchema = z.object({
  kind: z.enum(['previous_period', 'last_cycle', 'last_purchase', 'previous_purchase']),
  cycles: z.number().int(),
  first_month: monthSchema.nullable(),
  last_month: monthSchema.nullable(),
  year: z.number().int().nullable(),
  before_day: daySchema.nullable(),
})

export const priceRowSchema = z.object({
  item: refSchema,
  unit: unitSchema,
  previous_price: decimalSchema,
  price: decimalSchema,
  change_percent: decimalSchema,
  quantity: decimalSchema,
  /** Above zero: paid more. */
  difference: decimalSchema,
  /** Filled when "Antes" is the last purchase, and not the period before. */
  previous_date: daySchema.nullable(),
})

const overpaidItemSchema = z.object({
  item: refSchema,
  unit: unitSchema,
  supplier: refSchema,
  price: decimalSchema,
  quantity: decimalSchema,
  purchases: z.number().int(),
  reference_supplier: refSchema,
  reference_price: decimalSchema,
  /** Filled when the other supplier only sold before the period. */
  reference_date: daySchema.nullable(),
  overpaid_value: decimalSchema,
})

export const supplierRowSchema = z.object({
  /** null: "Sem fornecedor". */
  supplier: refSchema.nullable(),
  purchases_value: decimalSchema,
  percent: decimalSchema.nullable(),
  /** null: nothing to compare with. */
  overpaid_value: decimalSchema.nullable(),
  overpaid_items: z.array(overpaidItemSchema),
  overpaid_items_total: z.number().int(),
})

const otherSuppliersSchema = z.object({
  suppliers: z.number().int(),
  purchases_value: decimalSchema,
  percent: decimalSchema.nullable(),
})

export const purchasesSchema = z.object({
  prices: z
    .object({ comparison: comparisonSchema, rows: z.array(priceRowSchema), total_items: z.number().int() })
    .nullable(),
  suppliers: z
    .object({
      total: decimalSchema,
      rows: z.array(supplierRowSchema),
      others: otherSuppliersSchema.nullable(),
      without_supplier: otherSuppliersSchema.nullable(),
      overpaid_value: decimalSchema.nullable(),
      overpaid_items_total: z.number().int(),
      top_overpaid: overpaidItemSchema.nullable(),
    })
    .nullable(),
})
