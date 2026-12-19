// Responses of the purchase routes, mirroring Purchasing 02 §5 (Purchasing 05 §7.1).
// Decimals come as text and stay text on the screen (shared/utils/decimal.ts).
import { z } from 'zod'

export const PURCHASE_NAME_MIN = 2 // mirror of the API
export const PURCHASE_NAME_MAX = 120
export const PURCHASE_DESCRIPTION_MAX = 500
export const PURCHASE_ITEMS_MAX = 100
export const REASON_MIN = 10
export const REASON_MAX = 500
export const PURCHASE_SEARCH_MAX = 120

export const decimalText = z.string().regex(/^-?\d+(\.\d+)?$/)
export const isoDateTime = z.iso.datetime({ offset: true })

export const purchaseStatusSchema = z.enum(['draft', 'placed', 'completed', 'cancelled'])
export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const baseUnitSchema = z.enum(['g', 'ml', 'un'])

/** Shared by the detail (Purchasing 06 and 08). */
export const itemRefSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  unit: unitSchema,
  base_unit: baseUnitSchema,
})
export const packageRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), factor: decimalText })
export const supplierRefSchema = z.object({ id: z.uuid(), name: z.string().min(1) })

export const purchaseListEntrySchema = z.object({
  id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  name: z.string().min(1),
  status: purchaseStatusSchema,
  receiving: z.boolean(),
  created_at: isoDateTime,
  created_by_name: z.string(),
  updated_at: isoDateTime,
  placed_at: isoDateTime.nullable(),
  completed_at: isoDateTime.nullable(),
  cancelled_at: isoDateTime.nullable(),
  estimated_total: decimalText,
  items_count: z.number().int().nonnegative(),
  supplier_names: z.array(z.string()).max(3),
  suppliers_count: z.number().int().nonnegative(),
})

export const referenceSourceSchema = z.enum(['supplier', 'last_purchase'])
export const suggestionSourceSchema = z.enum(['last_purchase', 'lowest_price', 'only_link'])
export const purchaseItemStatusSchema = z.enum(['pending', 'received', 'cancelled'])

// Revision 2 of Purchasing 02: only on a draft line (null on the others)
export const lineStockSchema = z.object({
  balance: decimalText, // display unit
  projected_balance: decimalText.nullable(), // null without a consumption base
  daily_consumption: decimalText.nullable(),
  coverage_days: decimalText.nullable(),
})
export const lastPurchaseSchema = z.object({ unit_price: decimalText, date: isoDateTime }) // per display unit

export const purchaseItemSchema = z.object({
  id: z.uuid(),
  position: z.number().int().nonnegative(),
  item: itemRefSchema,
  quantity: decimalText,
  unit: unitSchema.nullable(),
  package: packageRefSchema.nullable(),
  quantity_display: decimalText,
  supplier: supplierRefSchema.nullable(),
  reference_price: decimalText.nullable(),
  reference_source: referenceSourceSchema.nullable(),
  estimated_total: decimalText.nullable(),
  status: purchaseItemStatusSchema,
  cancelled_at: isoDateTime.nullable(),
  cancelled_by_name: z.string().nullable(),
  cancel_reason: z.string().nullable(),
  // Revision 2 (draft only)
  category: z.string().nullable(),
  stock: lineStockSchema.nullable(),
  last_purchase: lastPurchaseSchema.nullable(),
  packages: z.array(packageRefSchema).nullable(), // active packages of the item, by name
})

export const purchaseSchema = z.object({
  id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  name: z.string().min(1),
  description: z.string().nullable(),
  status: purchaseStatusSchema,
  receiving: z.boolean(),
  created_at: isoDateTime,
  created_by_name: z.string(),
  updated_at: isoDateTime, // the token of PATCH and confirm
  placed_at: isoDateTime.nullable(),
  placed_by_name: z.string().nullable(),
  completed_at: isoDateTime.nullable(),
  cancelled_at: isoDateTime.nullable(),
  cancelled_by_name: z.string().nullable(),
  cancel_reason: z.string().nullable(),
  estimated_total: decimalText,
  items_without_price: z.number().int().nonnegative(),
  items: z.array(purchaseItemSchema),
  orders: z.array(z.unknown()), // the Pedidos: typed by Purchasing 08; [] on a draft
})

export const purchaseItemOptionSchema = z.object({
  item: itemRefSchema,
  category: z.string(),
  balance: decimalText,
  packages: z.array(packageRefSchema),
  suggested_supplier: supplierRefSchema.nullable(),
  suggested_supplier_source: suggestionSourceSchema.nullable(),
  reference_price: decimalText.nullable(),
  reference_source: referenceSourceSchema.nullable(),
  last_purchase_price: decimalText.nullable(),
})
