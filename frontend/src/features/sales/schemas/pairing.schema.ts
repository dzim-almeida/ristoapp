// Responses of the pairing (Sales 03 §5) and of the target search (Sales 04 §5).
import { z } from 'zod'

import { decimalTextSchema } from './posting.schema'

export const linkTargetKindSchema = z.enum(['recipe', 'resale_item', 'ignore'])

export const recipeTargetSchema = z.object({ id: z.uuid(), code: z.string(), name: z.string(), is_active: z.boolean() })
export const itemTargetSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  unit: z.enum(['kg', 'g', 'l', 'ml', 'un']),
  is_active: z.boolean(),
})

export const linkSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  key: z.string(),
  name: z.string(),
  target_kind: linkTargetKindSchema,
  recipe: recipeTargetSchema.nullable(),
  item: itemTargetSchema.nullable(),
  /** The link keeps working (decision 12); the screen shows the warning. */
  warning: z.enum(['RECIPE_INACTIVE', 'ITEM_INACTIVE', 'ITEM_NOT_RESALE']).nullable(),
})

export const suggestionSchema = z.object({
  // `resale_item` arrives with Sales 34: a new value of an enum refuses the whole answer (D4)
  kind: z.enum(['recipe', 'resale_item', 'ignore']),
  recipe: recipeTargetSchema.nullable(),
  item: itemTargetSchema.nullable().default(null),
  similarity: decimalTextSchema.nullable(),
  confidence: z.enum(['high', 'review']),
  reason: z.enum(['SAME_NAME', 'SIMILAR_NAME', 'PLACEHOLDER_PRICE', 'PLACEHOLDER_NAME']),
})

export const pairingProductSchema = z.object({
  code: z.string(),
  key: z.string(),
  name: z.string(),
  quantity: decimalTextSchema,
  unit_price: decimalTextSchema.nullable(),
  revenue: decimalTextSchema.nullable(),
  /** No unit price and no revenue: "sem valor de venda". */
  no_value: z.boolean(),
  status: z.enum(['linked', 'ignored', 'suggested', 'pending']),
  link: linkSchema.nullable(),
  suggestion: suggestionSchema.nullable(),
  /** An inactive dish with this name (Sales 34); absent in an API before it. */
  inactive_recipe: recipeTargetSchema.nullable().default(null),
})

const coverageShareSchema = z.object({
  covered: decimalTextSchema,
  total: decimalTextSchema,
  percent: decimalTextSchema.nullable(),
})

export const coverageSchema = z.object({ revenue: coverageShareSchema, units: coverageShareSchema })

export const pairingCountsSchema = z.object({
  total: z.number().int(),
  linked: z.number().int(),
  ignored: z.number().int(),
  suggested: z.number().int(),
  pending: z.number().int(),
})

export const resolveSchema = z.object({
  products: z.array(pairingProductSchema),
  coverage: coverageSchema,
  counts: pairingCountsSchema,
})

export const acceptedSchema = z.object({ applied: z.number().int(), result: resolveSchema })

export const recipeOptionSchema = z.object({ id: z.uuid(), code: z.string(), name: z.string(), category: z.string() })
export const itemOptionSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  sku: z.string().nullable(),
  category: z.string(),
  unit: z.enum(['kg', 'g', 'l', 'ml', 'un']),
  is_resale: z.boolean(),
})

export const productOptionsSchema = z.object({
  recipes: z.array(recipeOptionSchema),
  resale_items: z.array(itemOptionSchema),
  unmarked_items: z.array(itemOptionSchema),
})
