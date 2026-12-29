// Responses of the purchase list routes, mirroring Purchasing 10 §5 with the Revision 2 (Purchasing 14 §7.1).
// Decimals come as text and stay text on the screen (shared/utils/decimal.ts).
import { z } from 'zod'

import { decimalText, isoDateTime, itemRefSchema, packageRefSchema, referenceSourceSchema, suggestionSourceSchema } from './purchase.schema'

export const PURCHASE_LIST_NAME_MIN = 2 // mirror of the API (PurchaseName)
export const PURCHASE_LIST_NAME_MAX = 120
export const PURCHASE_LIST_DESCRIPTION_MAX = 500
export const PURCHASE_LIST_ITEMS_MAX = 100
export const PURCHASE_LISTS_MAX = 50

const isoDate = z.iso.date() // "YYYY-MM-DD"

export const purchaseListFrequencySchema = z.enum(['daily', 'weekly', 'biweekly', 'monthly'])
export const purchaseListStatusSchema = z.enum(['active', 'inactive'])
export const purchaseListProblemSchema = z.enum(['item_inactive', 'supplier_unavailable'])

const calendarFields = {
  frequency: purchaseListFrequencySchema,
  weekdays: z.array(z.number().int().min(1).max(7)).nullable(), // ISO: 1 = Monday … 7 = Sunday
  month_day: z.number().int().min(1).max(31).nullable(),
}

/** The last purchase made from the list (Purchasing 10 Revision 2); never a draft. */
export const listLastPurchaseSchema = z.object({
  id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  status: z.enum(['placed', 'completed', 'cancelled']),
  receiving: z.boolean(),
  date: isoDateTime, // placed_at
})

export const purchaseListRowSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  ...calendarFields,
  status: purchaseListStatusSchema,
  next_dates: z.array(isoDate).max(2), // [] when inactive
  due_today: z.boolean(),
  items_count: z.number().int().nonnegative(),
  last_purchase: listLastPurchaseSchema.nullable(),
  supplier_names: z.array(z.string()).max(3),
  suppliers_count: z.number().int().nonnegative(),
  updated_at: isoDateTime,
})

/** OrderSupplierOut (Purchasing 02 §5). */
export const listSupplierSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  primary_vendor: z.object({ name: z.string(), phone: z.string() }).nullable(),
})

export const purchaseListItemSchema = z.object({
  id: z.uuid(),
  position: z.number().int().nonnegative(),
  item: itemRefSchema,
  category: z.string(),
  balance: decimalText,
  packages: z.array(packageRefSchema),
  supplier: listSupplierSchema.nullable(),
  supplier_source: suggestionSourceSchema.nullable(),
  reference_price: decimalText.nullable(), // per display unit
  reference_source: referenceSourceSchema.nullable(),
  last_purchase: z.object({ quantity_display: decimalText, unit_price: decimalText, date: isoDateTime }).nullable(),
  problem: purchaseListProblemSchema.nullable(),
  // The projection of the consumption, so "Fazer compra" shows it before the draft is saved; null without a base
  projected_balance: decimalText.nullable(),
  daily_consumption: decimalText.nullable(),
  coverage_days: decimalText.nullable(),
})

export const purchaseListDetailSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  description: z.string().nullable(),
  ...calendarFields,
  starts_on: isoDate,
  timezone: z.string(),
  status: purchaseListStatusSchema,
  next_dates: z.array(isoDate).max(2),
  due_today: z.boolean(),
  items_count: z.number().int().nonnegative(),
  items_with_problem: z.number().int().nonnegative(),
  last_purchase: listLastPurchaseSchema.nullable(),
  created_at: isoDateTime,
  created_by_name: z.string(),
  updated_at: isoDateTime, // the PATCH token
  updated_by_name: z.string(),
  items: z.array(purchaseListItemSchema),
})
