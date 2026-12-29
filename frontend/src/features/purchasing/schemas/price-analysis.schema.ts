import { z } from 'zod'

import { decimalText, isoDateTime, itemRefSchema, referenceSourceSchema, supplierRefSchema } from './purchase.schema'

const totalsShape = {
  estimated_total: decimalText,
  paid_total: decimalText,
  difference: decimalText,
  compared_estimated: decimalText,
  compared_paid: decimalText,
  price_impact: decimalText,
  price_impact_percent: decimalText.nullable(),
  quantity_effect: decimalText, // Purchasing 13 revision 1
  without_reference_paid: decimalText,
  not_received_estimated: decimalText,
}

export const priceAnalysisTotalsSchema = z.object(totalsShape)

export const priceAnalysisLineSchema = z.object({
  purchase_item_id: z.uuid(),
  position: z.number().int().nonnegative(),
  item: itemRefSchema,
  supplier: supplierRefSchema.nullable(),
  status: z.enum(['received', 'cancelled']),
  cancel_reason: z.string().nullable(),
  ordered_quantity_display: decimalText,
  received_quantity_display: decimalText.nullable(),
  received_at: isoDateTime.nullable(),
  received_without_supplier: z.boolean(),
  corrected: z.boolean(),
  reference_price: decimalText.nullable(),
  reference_source: referenceSourceSchema.nullable(),
  paid_unit_price: decimalText.nullable(),
  unit_difference: decimalText.nullable(),
  unit_difference_percent: decimalText.nullable(),
  estimated_total: decimalText.nullable(),
  estimated_for_received: decimalText.nullable(),
  paid_total: decimalText.nullable(),
  price_impact: decimalText.nullable(),
})

export const priceAnalysisOrderSchema = z.object({ ...totalsShape, supplier: supplierRefSchema.nullable() })

export const priceAnalysisSchema = z.object({
  purchase_id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  name: z.string().min(1),
  placed_at: isoDateTime,
  completed_at: isoDateTime,
  totals: priceAnalysisTotalsSchema,
  items_count: z.number().int().nonnegative(),
  compared_count: z.number().int().nonnegative(),
  without_reference_count: z.number().int().nonnegative(),
  cancelled_count: z.number().int().nonnegative(),
  corrected_count: z.number().int().nonnegative(),
  orders: z.array(priceAnalysisOrderSchema),
  items: z.array(priceAnalysisLineSchema),
})
