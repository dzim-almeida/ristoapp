// Categories as they reach the inventory screens (Inventory 01 §4).
import { z } from 'zod'

export const categoryRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() })
export const categoryOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1) })
