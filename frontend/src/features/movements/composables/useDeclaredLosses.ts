// What the shared device's loss dialog shows after a refused write (Transactions 20; Operational 13 moves it).
// The app's losses tab and its dialogs are gone (Transactions 21): only the feedback of the refusal stays.
import type { ApiError } from '@/shared/api/errors'

import { LOSS_CLOSED, LOSS_FUTURE, LOSS_NOT_YOURS } from '../constants'

export interface LossFeedback {
  alert: string | null
  fields: Partial<Record<'itemId' | 'quantity' | 'unit' | 'when', string>>
}

const FIELDS: Record<string, keyof LossFeedback['fields']> = {
  item_id: 'itemId',
  quantity: 'quantity',
  unit: 'unit',
  occurred_at: 'when',
}

export function toLossFeedback(error: ApiError): LossFeedback {
  const feedback: LossFeedback = { alert: null, fields: {} }
  switch (error.code) {
    case 'DECLARED_LOSS_IN_FUTURE':
      return { ...feedback, fields: { when: LOSS_FUTURE } }
    case 'DECLARED_LOSS_NOT_YOURS':
      return { ...feedback, alert: LOSS_NOT_YOURS }
    case 'DECLARED_LOSS_CLOSED':
      return { ...feedback, alert: LOSS_CLOSED }
    case 'DECLARED_LOSS_QUANTITY_INVALID':
      return { ...feedback, fields: { quantity: error.message } }
    case 'DECLARED_LOSS_RAW_ONLY':
    case 'DECLARED_LOSS_NOT_FOUND':
    case 'ITEM_NOT_FOUND':
    case 'ITEM_INACTIVE':
    case 'FORBIDDEN_ROLE':
      return { ...feedback, alert: error.message }
    case 'UNIT_NOT_ALLOWED':
    case 'VALIDATION_ERROR': {
      for (const [apiField, message] of Object.entries(error.fields)) {
        const field = FIELDS[apiField]
        if (field) feedback.fields[field] ??= message
      }
      return Object.keys(feedback.fields).length > 0 ? feedback : { ...feedback, alert: error.message }
    }
    default:
      return { ...feedback, alert: 'Não foi possível salvar a perda. Tente novamente.' }
  }
}
