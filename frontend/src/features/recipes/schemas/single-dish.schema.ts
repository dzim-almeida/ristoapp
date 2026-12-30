// Preview of a dish of several portions turned into a recipe of one dish (Tech-spec 28 §4).
import { z } from 'zod'

import { decimalTextSchema, unitSchema } from './common.schema'

const singleDishValuesSchema = z.object({
  labor_cost: decimalTextSchema,
  additional_costs: decimalTextSchema,
  other_fees: decimalTextSchema,
  /** Consolidated cost of one dish. */
  cost_per_dish: decimalTextSchema,
})

export const singleDishPreviewSchema = z.object({
  portions: z.number().int(),
  items: z.array(
    z.object({
      name: z.string(),
      unit_before: unitSchema,
      gross_before: decimalTextSchema,
      unit_after: unitSchema,
      gross_after: decimalTextSchema,
    }),
  ),
  before: singleDishValuesSchema,
  after: singleDishValuesSchema,
})
