// Categories as they reach the inventory screens (Inventory 01 §4, Inventory 06 §7).
import { z } from 'zod'

export const categoryRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() })
export const categoryOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1) })

export const categorySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  item_count: z.number().int().nonnegative(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const suggestedCategoriesSchema = z.object({
  created: z.array(categorySchema),
  skipped: z.array(z.string()),
})

export const CATEGORY_NAME_MAX = 80

// Only trim here: the backend also collapses inner spaces, and its name is the one shown
export const categoryFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Informe o nome da categoria.')
    .max(CATEGORY_NAME_MAX, 'O nome pode ter no máximo 80 caracteres.'),
})
