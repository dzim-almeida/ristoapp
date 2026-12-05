// Values, validation and body of the ad hoc count (Stock-Count 09 §7): only the list of the scope.
import { z } from 'zod'

import { TEXT_MAX } from '../constants'
import { modalitySchema } from './common.schema'

export const SCOPE_FIELDS = { categories: 'categoryIds', groups: 'groupIds', items: 'itemIds' } as const
const EMPTY_MESSAGES = {
  categories: 'Escolha ao menos uma categoria.',
  groups: 'Escolha ao menos um grupo.',
  items: 'Escolha ao menos um insumo.',
} as const

export const adHocFormSchema = z
  .object({
    scope: z.enum(['all', 'categories', 'groups', 'items']),
    categoryIds: z.array(z.uuid()),
    groupIds: z.array(z.uuid()),
    itemIds: z.array(z.uuid()),
    /** null: the caller (the stockist always counts for themselves, D4). */
    responsibleId: z.uuid().nullable(),
    modality: modalitySchema,
    instructions: z.string().max(TEXT_MAX, `As instruções podem ter até ${TEXT_MAX} caracteres.`),
  })
  .superRefine((values, ctx) => {
    for (const [scope, field] of Object.entries(SCOPE_FIELDS) as [keyof typeof SCOPE_FIELDS, (typeof SCOPE_FIELDS)[keyof typeof SCOPE_FIELDS]][]) {
      const chosen = values[field].length
      if (scope === values.scope && chosen === 0) ctx.addIssue({ code: 'custom', path: [field], message: EMPTY_MESSAGES[scope] })
      // As the backend: only the list of the scope goes, never another one
      if (scope !== values.scope && chosen > 0) ctx.addIssue({ code: 'custom', path: [field], message: 'Esta seleção não é do escopo escolhido.' })
    }
  })

export type AdHocFormOutput = z.output<typeof adHocFormSchema>

export interface SelectionBody {
  scope: AdHocFormOutput['scope']
  category_ids?: string[]
  group_ids?: string[]
  item_ids?: string[]
}

/** The selection of POST /executions/preview and POST /executions. */
export function toSelectionBody(values: Pick<AdHocFormOutput, 'scope' | 'categoryIds' | 'groupIds' | 'itemIds'>): SelectionBody {
  if (values.scope === 'categories') return { scope: 'categories', category_ids: values.categoryIds }
  if (values.scope === 'groups') return { scope: 'groups', group_ids: values.groupIds }
  if (values.scope === 'items') return { scope: 'items', item_ids: values.itemIds }
  return { scope: 'all' }
}
