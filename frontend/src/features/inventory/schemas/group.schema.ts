// Item groups as they reach the inventory screens (Inventory 46 §4, Inventory 48 §6).
import { z } from 'zod'

export const GROUP_NAME_MAX = 80
export const GROUP_LIMIT = 10 // mirror of the API: companies are capped at 10 groups, the system one included
export const GROUP_CATEGORY_LIMIT = 15 // mirror of the API: categories per group

export const groupSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_system: z.boolean(),
  counts_in_cmv: z.boolean(), // Inventory 50: the group's items enter the complete count, the closing and the CMV
  category_count: z.number().int().nonnegative(),
  item_count: z.number().int().nonnegative(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

// The group of an item as the item list and detail carry it (Inventory 47 §4.4, Inventory 49 §5.1)
export const itemGroupRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_system: z.boolean() })

export const groupOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_system: z.boolean() })

export const groupCategorySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  item_count: z.number().int().nonnegative(), // items of THIS group with the category
})

export const groupDetailSchema = groupSchema.extend({ categories: z.array(groupCategorySchema) })

// Only trim here: the API also collapses inner spaces, and its name is the one shown
export const groupFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Informe o nome do grupo.')
    .max(GROUP_NAME_MAX, 'O nome pode ter no máximo 80 caracteres.'),
})
