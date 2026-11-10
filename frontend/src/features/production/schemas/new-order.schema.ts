// The Nova Produção screen (Production 05 §7): the sub-recipes offered, the chosen one, the
// preview and the opening. Own schemas: features do not import each other.
import { z } from 'zod'

import { controlUnitSchema, decimalTextSchema, recipeRefSchema, unitSchema } from './order.schema'

/** A line of GET /recipes/recipes: only what the suggestion shows. */
export const subRecipeOptionSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  name: z.string().min(1),
  category: z.object({ name: z.string() }),
  /** false: no shelf life yet, the opening refuses it (V5, decision 56). */
  has_shelf_life: z.boolean().nullable(),
})

/** GET /recipes/recipes/{id}: the yield fills the volume of the card. */
export const chosenRecipeSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  name: z.string().min(1),
  category: z.object({ name: z.string() }),
  yield_quantity: decimalTextSchema,
  yield_unit: controlUnitSchema,
  is_active: z.boolean(),
  /** The first one is the default at completion ("Validade: Refrigerado 3 dias"). */
  shelf_lives: z.array(z.object({ name: z.string().min(1), shelf_life: z.object({ value: z.number().int(), unit: z.enum(['hours', 'days']) }) })),
})

export const stockStatusSchema = z.enum(['available', 'partial', 'missing'])

export const previewItemSchema = z.object({
  item: z.object({
    id: z.uuid(),
    name: z.string().min(1),
    unit: unitSchema,
    kind: z.enum(['raw', 'semi_prepared']),
    is_active: z.boolean(),
  }),
  required_quantity: decimalTextSchema,
  // Below zero when a loss cut into a reservation
  free_quantity: decimalTextSchema,
  status: stockStatusSchema,
  /** Separated valid now; semi-prepared only (V4). */
  separated_quantity: decimalTextSchema.nullable(),
})

export const previewOrderSchema = z.object({
  recipe: recipeRefSchema,
  unit: controlUnitSchema,
  quantity: decimalTextSchema,
  recipe_yield_quantity: decimalTextSchema,
  items: z.array(previewItemSchema),
  status: stockStatusSchema,
})

export const orderPreviewSchema = z.object({
  orders: z.array(previewOrderSchema),
  items: z.array(previewItemSchema),
  can_open: z.boolean(),
})

export const createdOrderSchema = z.object({ id: z.uuid(), code: z.string().min(1), recipe: recipeRefSchema })

/** The volume of a card: as the API's OrderQuantity, above zero, up to 3 places (decision 12). */
export const orderVolumeSchema = z
  .string()
  .regex(/^\d{1,6}(\.\d{1,3})?$/, 'Informe um volume maior que zero.')
  .refine((value) => /[1-9]/.test(value), 'Informe um volume maior que zero.')
