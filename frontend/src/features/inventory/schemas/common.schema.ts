// Values shared by the inventory responses (Inventory 05 §7.1).
import { z } from 'zod'

/** Fixed-point decimal text, as the API sends it (api-contract §3). Never parsed into Number. */
export const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const baseUnitSchema = z.enum(['g', 'ml', 'un'])
export const valuationMethodSchema = z.enum(['moving_average', 'last_purchase'])
export const stockLevelSchema = z.enum(['out_of_stock', 'critical', 'low', 'ideal', 'excess'])
/** The level filter of the list: a level or the "below minimum" group (decision 21). */
export const stockLevelFilterSchema = z.enum(['below_minimum', ...stockLevelSchema.options])
