// Values, validation and body of "Nova Contagem" (Stock-Count 09 §7 and 55 §6.1): only the list of the scope.
import { z } from 'zod'

import { COUNT_NAME_MAX, TEXT_MAX } from '../constants'
import { modalitySchema } from './common.schema'

/** The name of a count (decision 188): 1 to 80 characters, trimmed, no suggestion. */
export const countNameSchema = z
  .string()
  .trim()
  .min(1, 'Dê um nome à contagem.')
  .max(COUNT_NAME_MAX, `O nome pode ter até ${COUNT_NAME_MAX} caracteres.`)

export const SCOPE_FIELDS = { item_groups: 'itemGroupIds', items: 'itemIds' } as const
const EMPTY_MESSAGES = {
  item_groups: 'Escolha ao menos um grupo de insumo.',
  items: 'Escolha ao menos um insumo.',
} as const

export const newCountFormSchema = z
  .object({
    name: countNameSchema,
    scope: z.enum(['all', 'item_groups', 'items']),
    itemGroupIds: z.array(z.uuid()),
    itemIds: z.array(z.uuid()),
    /** null: the caller (the stockist always counts for themselves, D4). */
    responsibleId: z.uuid().nullable(),
    /** Only the cards the admin changed: item group id → responsible id (decision 199). */
    cardResponsibles: z.record(z.uuid(), z.uuid()),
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

export type NewCountFormOutput = z.output<typeof newCountFormSchema>

export interface SelectionBody {
  scope: NewCountFormOutput['scope']
  item_group_ids?: string[]
  item_ids?: string[]
}

/** The selection of POST /executions/preview and POST /executions. */
export function toSelectionBody(values: Pick<NewCountFormOutput, 'scope' | 'itemGroupIds' | 'itemIds'>): SelectionBody {
  if (values.scope === 'item_groups') return { scope: 'item_groups', item_group_ids: values.itemGroupIds }
  if (values.scope === 'items') return { scope: 'items', item_ids: values.itemIds }
  return { scope: 'all' }
}

/**
 * `cards` of POST /executions: only the cards of this selection whose responsible differs from the
 * count's (D2). Nothing to send: the field is left out.
 */
export function toCardsBody(
  values: Pick<NewCountFormOutput, 'cardResponsibles'>,
  cardIds: readonly string[],
  countResponsibleId: string,
): { item_group_id: string; responsible_id: string }[] | undefined {
  const cards = cardIds
    .filter((id) => values.cardResponsibles[id] !== undefined && values.cardResponsibles[id] !== countResponsibleId)
    .map((id) => ({ item_group_id: id, responsible_id: values.cardResponsibles[id]! }))
  return cards.length > 0 ? cards : undefined
}
