// The correction of a completed count (Stock-Count 12 §7): a new count linked to it, with its own name (Stock-Count 55).
import { z } from 'zod'

import { TEXT_MAX } from '../constants'
import { modalitySchema } from './common.schema'
import { countNameSchema } from './new-count-form.schema'

export const correctionFormSchema = z.object({
  name: countNameSchema,
  /** Count items of the original (ResultItem.id), at least one. */
  itemIds: z.array(z.uuid()).min(1, 'Escolha ao menos um item.'),
  responsibleId: z.uuid().nullable(),
  modality: modalitySchema,
  instructions: z.string().max(TEXT_MAX, `As instruções podem ter até ${TEXT_MAX} caracteres.`),
})

export type CorrectionFormValues = z.input<typeof correctionFormSchema>

export interface CorrectionBody {
  name: string
  item_ids: string[]
  responsible_id?: string
  modality: 'blind' | 'open'
  instructions: string | null
  /** D6: born a draft, started from the progress. */
  start: false
}

export function toCorrectionBody(values: z.output<typeof correctionFormSchema>): CorrectionBody {
  return {
    name: values.name,
    item_ids: values.itemIds,
    ...(values.responsibleId ? { responsible_id: values.responsibleId } : {}),
    modality: values.modality,
    instructions: values.instructions.trim() || null,
    start: false,
  }
}
