// Answers of the import of recipes (Tech-spec 26 §5 and 27 §5), field by field.
import { z } from 'zod'

import { decimalTextSchema, unitSchema } from './common.schema'
import { shelfLifeSchema } from './conservation-mode.schema'

export const importStatusSchema = z.enum(['ready', 'warning', 'error', 'existing'])

export const importIssueSchema = z.object({
  sheet: z.string(),
  lines: z.array(z.number().int()),
  /** Title of the column; null = the whole line. */
  field: z.string().nullable(),
  message: z.string(),
})

const importBlockSchema = z.object({
  id: z.number().int(),
  name: z.string(),
  line: z.number().int(),
  /** Its own errors; 0 = it is blocked by another production. */
  error_count: z.number().int(),
})

const importLineSchema = z.object({
  name: z.string(),
  from_file: z.boolean(),
  sheet_quantity: decimalTextSchema,
  sheet_unit: unitSchema,
  unit: unitSchema,
  gross_quantity: decimalTextSchema,
  net_quantity: decimalTextSchema,
  correction_factor: decimalTextSchema,
})

const importMoneySchema = z.object({ sheet: decimalTextSchema, value: decimalTextSchema })

const importRecipeFields = {
  id: z.number().int().positive(),
  line: z.number().int(),
  name: z.string(),
  category: z.string().nullable(),
  status: importStatusSchema,
  items_count: z.number().int(),
  items: z.array(importLineSchema),
  uses: z.array(z.number().int()),
  errors: z.array(importIssueSchema),
  blocked_by: z.array(importBlockSchema),
  warnings: z.array(importIssueSchema),
  existing: z.object({ id: z.uuid(), is_active: z.boolean() }).nullable(),
}

export const importProductionSchema = z.object({
  ...importRecipeFields,
  yield_quantity: decimalTextSchema.nullable(),
  control_unit: unitSchema.nullable(),
  portions: z.number().int().nullable(),
  shelf_lives: z.array(z.object({ mode: z.string(), shelf_life: shelfLifeSchema, is_mode_default: z.boolean() })),
  labor_cost: decimalTextSchema.nullable(),
  losses_cost: decimalTextSchema.nullable(),
  min_stock: decimalTextSchema.nullable(),
  max_stock: decimalTextSchema.nullable(),
})

export const importDishSchema = z.object({
  ...importRecipeFields,
  batch_dishes: z.number().int().nullable(),
  menu_price: decimalTextSchema.nullable(),
  markup: decimalTextSchema.nullable(),
  is_default_markup: z.boolean(),
  labor_cost: importMoneySchema.nullable(),
  additional_costs: importMoneySchema.nullable(),
})

export const importPreviewSchema = z.object({
  file_hash: z.string(),
  productions: z.array(importProductionSchema),
  dishes: z.array(importDishSchema),
  missing_items: z.array(z.object({ name: z.string(), recipes: z.array(z.string()), lines: z.array(z.number().int()) })),
  /** Lines of the file that belong to no recipe (Tech-spec 26 D4). */
  unassigned: z.array(importIssueSchema),
})

export const importResultSchema = z.object({
  productions_created: z.number().int(),
  dishes_created: z.number().int(),
  pending_limits: z.array(
    z.object({ item_id: z.uuid(), name: z.string(), missing_min: z.boolean(), missing_max: z.boolean() }),
  ),
  pending_costs: z.array(z.object({ item_id: z.uuid(), name: z.string(), recipes: z.array(z.string()) })),
})
