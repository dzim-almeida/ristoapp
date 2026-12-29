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

/** The list a purchase came from (Purchasing 11): `id` is null once the list was deleted; the name is a copy. */
export const sourceListSchema = z.object({ id: z.uuid().nullable(), name: z.string().min(1) })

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
  source_list: sourceListSchema.nullable(), // Purchasing 11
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

export const movementRefSchema = z.object({ id: z.uuid(), code: z.string() })

export const receiptSchema = z.object({
  id: z.uuid(),
  delivery_id: z.uuid(),
  status: z.enum(['active', 'reversed']),
  movement: movementRefSchema,
  quantity: decimalText,
  unit: unitSchema.nullable(),
  package: packageRefSchema.nullable(),
  quantity_display: decimalText,
  total_value: decimalText,
  unit_price: decimalText,
  supplier: supplierRefSchema.nullable(), // null = received without supplier
  received_at: isoDateTime,
  received_by_name: z.string(),
  created_at: isoDateTime,
  reversed_at: isoDateTime.nullable(),
  reversed_by_name: z.string().nullable(),
  reversal_reason: z.string().nullable(),
  reversal_movement: movementRefSchema.nullable(),
  replaces_receipt_id: z.uuid().nullable(),
})

export const deliverySchema = z.object({
  id: z.uuid(),
  received_at: isoDateTime,
  received_by_name: z.string(),
  created_at: isoDateTime,
  received_count: z.number().int().nonnegative(),
  received_total: decimalText,
})

export const supplierOrderSchema = z.object({
  supplier: z
    .object({
      id: z.uuid(),
      name: z.string().min(1),
      is_active: z.boolean(),
      primary_vendor: z.object({ name: z.string(), phone: z.string() }).nullable(),
    })
    .nullable(), // null = "Sem fornecedor"
  status: z.enum(['awaiting', 'partial', 'delivered', 'cancelled']),
  item_ids: z.array(z.uuid()),
  items_count: z.number().int().nonnegative(),
  pending_count: z.number().int().nonnegative(),
  estimated_total: decimalText,
  received_total: decimalText,
  deliveries: z.array(deliverySchema), // oldest first
})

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
  // Purchasing 04 (receiving); null or [] before the first delivery
  receipt: receiptSchema.nullable(),
  receipts: z.array(receiptSchema),
  received_quantity_display: decimalText.nullable(),
  difference_display: decimalText.nullable(),
  missed_delivery: z.object({ id: z.uuid(), received_at: isoDateTime }).nullable(),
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
  received_total: decimalText,
  active_receipts: z.number().int().nonnegative(),
  items: z.array(purchaseItemSchema),
  orders: z.array(supplierOrderSchema), // the Pedidos; [] on a draft
  source_list: sourceListSchema.nullable(), // Purchasing 11; null when the purchase did not come from a list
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
  /** The last Entrada: what the line and the list form show as "Última compra"; null for an item never bought. */
  last_purchase: z.object({ quantity_display: decimalText, unit_price: decimalText, date: isoDateTime }).nullable(),
  // The projection of the consumption, as a saved line shows it; null without a consumption base
  projected_balance: decimalText.nullable(),
  daily_consumption: decimalText.nullable(),
  coverage_days: decimalText.nullable(),
})

/** The four numbers of the month on top of the list of purchases (Purchasing 18 §7.1); `month` is not shown. */
export const purchasesSummarySchema = z.object({
  month: z.iso.date(),
  placed_count: z.number().int().nonnegative(),
  purchased_total: decimalText,
  awaiting_receipt_count: z.number().int().nonnegative(),
  draft_count: z.number().int().nonnegative(),
})
/** An option of the supplier filter: from `SupplierListOut`. */
export const supplierOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() })
