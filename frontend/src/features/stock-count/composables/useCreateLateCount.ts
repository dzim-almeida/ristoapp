import { useRouter } from 'vue-router'

import { EXECUTION_ROUTE_NAME } from '../constants'
import { lateCountFormSchema, toLateCountBody, type LateCountFormValues } from '../schemas/late-count-form.schema'
import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/** The refusals of the late count, with the text of the server (Stock-Count 32 §11). */
const SERVER_TEXT_CODES = ['LATE_COUNT_NOT_ALLOWED', 'LATE_COUNT_ALREADY_OPEN', 'LATE_ITEM_COUNTED_AFTER'] as const

/** "Contar os que faltaram" (Stock-Count 32 §10.4): a late count of the closing, opened in its progress. */
export function useCreateLateCount() {
  const router = useRouter()
  const action = useExecutionAction(
    (closingId: string, values: LateCountFormValues) => stockCountService.createLateCount(closingId, toLateCountBody(lateCountFormSchema.parse(values))),
    { VALIDATION_ERROR: 'Dê um nome à contagem, com até 80 caracteres.' },
  )

  async function create(closingId: string, values: LateCountFormValues): Promise<boolean> {
    const ok = await action.perform(closingId, values)
    if (!ok) {
      const failure = action.failure.value
      if (failure && (SERVER_TEXT_CODES as readonly string[]).includes(failure.code)) {
        // LATE_ITEM_COUNTED_AFTER lists the names of the items counted after the closing
        const names = failure.details.map((detail) => detail.message).join(', ')
        action.error.value = names ? `${failure.message} ${names}` : failure.message
      }
      return false
    }
    const created = action.result.value
    if (created) await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: created.id }, state: { notice: 'Contagem tardia criada.' } })
    return true
  }

  return { ...action, create }
}
