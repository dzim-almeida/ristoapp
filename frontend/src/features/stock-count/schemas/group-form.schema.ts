// Values, validation and body of the group form (Stock-Count 08 §7).
import { z } from 'zod'

import { GROUP_DESCRIPTION_MAX, GROUP_ITEMS_MAX, GROUP_NAME_MAX } from '../constants'

/** An item of the ordered list, with what the row shows. */
export const groupFormItemSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  category: z.string(),
  unit: z.string(),
  isActive: z.boolean(),
})

export const INACTIVE_ITEM_MESSAGE = 'Insumo inativo: remova para salvar'
export const EMPTY_LIST_MESSAGE = 'Adicione ao menos um insumo para salvar o grupo.'

export const groupFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Informe o nome do grupo.')
    .min(2, 'O nome precisa ter ao menos 2 caracteres.')
    .max(GROUP_NAME_MAX, `O nome pode ter até ${GROUP_NAME_MAX} caracteres.`),
  description: z.string().max(GROUP_DESCRIPTION_MAX, `A descrição pode ter até ${GROUP_DESCRIPTION_MAX} caracteres.`),
  items: z
    .array(groupFormItemSchema)
    .min(1, EMPTY_LIST_MESSAGE)
    .max(GROUP_ITEMS_MAX, `O grupo pode ter até ${GROUP_ITEMS_MAX} insumos.`)
    .refine((items) => new Set(items.map((item) => item.id)).size === items.length, 'Há insumos repetidos no grupo.')
    // The same rule as the server (decision 36): an inactive item blocks the save
    .refine((items) => items.every((item) => item.isActive), INACTIVE_ITEM_MESSAGE),
})

export type GroupFormOutput = z.output<typeof groupFormSchema>

export interface GroupBody {
  name: string
  description: string | null
  item_ids: string[]
}

/** The body of POST /groups: the items in the order of the list, a blank description as null. */
export function toGroupBody(values: GroupFormOutput): GroupBody {
  const description = values.description.trim()
  return { name: values.name, description: description || null, item_ids: values.items.map((item) => item.id) }
}
