import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { RESULT_ROUTE_NAME } from '../constants'
import type { ValidateBody } from '../schemas/review-actions.schema'
import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

const TRY_AGAIN = 'Não foi possível validar agora. Tente novamente.'

/** "Validar contagem": the result, with "Contagem validada."; the errors stay in the dialog (§10). */
export function useValidateExecution() {
  const router = useRouter()
  /** MOVED_ITEMS_NOT_ACKNOWLEDGED: the names the API listed, marked on the screen. */
  const refusedNames = ref<string[]>([])

  const action = useExecutionAction(
    (executionId: string, body: ValidateBody) => stockCountService.validateExecution(executionId, body),
    {
      MOVED_ITEMS_NOT_ACKNOWLEDGED: 'Há itens com movimento durante a contagem. Aceite-os ou peça recontagem.',
      ITEMS_PENDING: 'Há itens sem medição. Conte todos ou peça ao administrador para excluir.',
      ALL_ITEMS_EXCLUDED: 'Todos os itens foram excluídos. Cancele a contagem; ela não pode ser validada.',
      CAUSE_ITEM_INVALID: TRY_AGAIN,
    },
    TRY_AGAIN,
  )

  async function validate(executionId: string, body: ValidateBody): Promise<boolean> {
    refusedNames.value = []
    if (await action.perform(executionId, body)) {
      if (router.hasRoute(RESULT_ROUTE_NAME)) {
        await router.push({ name: RESULT_ROUTE_NAME, params: { executionId }, state: { notice: 'Contagem validada.' } })
      }
      return true
    }
    const failure = action.failure.value
    if (failure?.code === 'MOVED_ITEMS_NOT_ACKNOWLEDGED') refusedNames.value = failure.details.map((detail) => detail.message)
    // ALREADY_CORRECTED names the correction in the message of the server
    if (failure?.code === 'ALREADY_CORRECTED') action.error.value = failure.message
    return false
  }

  return { ...action, validate, refusedNames }
}
