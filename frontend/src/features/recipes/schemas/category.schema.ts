// Recipe categories as they reach the screens (Tech-spec 01 §4, Tech-spec 05 §8).
import { z } from 'zod'

export const RECIPE_GROUPS = ['dish', 'production'] as const // order of the API: dish first
export const recipeGroupSchema = z.enum(RECIPE_GROUPS)
export const RECIPE_GROUP_CATEGORY_LIMIT = 15 // mirror of the API (Tech-spec 20 decision 2)

export const recipeCategoryOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1) })

export const recipeCategorySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  /** Active and inactive recipes of the category (Tech-spec 02 §6.8). */
  recipe_count: z.number().int().nonnegative(),
  /** The fixed groups the category is linked to, dish first (Tech-spec 20 §4). */
  groups: z.array(recipeGroupSchema),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const suggestedRecipeCategoriesSchema = z.object({
  created: z.array(recipeCategorySchema),
  skipped: z.array(z.string()),
})

export const RECIPE_CATEGORY_NAME_MAX = 80

// Only trim here: the backend also collapses inner spaces, and its name is the one shown
export const recipeCategoryFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Informe o nome da categoria.')
    .max(RECIPE_CATEGORY_NAME_MAX, 'O nome pode ter no máximo 80 caracteres.'),
})
