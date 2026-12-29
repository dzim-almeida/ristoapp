// The late count of a closing (Stock-Count 29 §5; Stock-Count 32 §10.4). The items are the ones the closing
// left unmeasured: the server takes all of them when none is sent.
import { z } from 'zod'

import { modalitySchema } from './common.schema'
import { countNameSchema } from './new-count-form.schema'

export const lateCountFormSchema = z.object({
  name: countNameSchema,
  responsibleId: z.uuid().nullable(),
  modality: modalitySchema,
  /** "Iniciar agora": the late count starts at once instead of being a draft. */
  start: z.boolean(),
})

export type LateCountFormValues = z.input<typeof lateCountFormSchema>

export interface LateCountBody {
  name: string
  responsible_id?: string
  modality: 'blind' | 'open'
  start: boolean
}

export function toLateCountBody(values: z.output<typeof lateCountFormSchema>): LateCountBody {
  return {
    name: values.name,
    ...(values.responsibleId ? { responsible_id: values.responsibleId } : {}),
    modality: values.modality,
    start: values.start,
  }
}
