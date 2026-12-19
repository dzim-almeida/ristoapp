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
