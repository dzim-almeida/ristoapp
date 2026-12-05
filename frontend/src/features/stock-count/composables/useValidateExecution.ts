import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { RESULT_ROUTE_NAME } from '../constants'
import type { ValidateBody } from '../schemas/review-actions.schema'
import { stockCountService } from '../service'
import type { Pending } from '../types'
import { useExecutionAction } from './useExecutionActions'

const TRY_AGAIN = 'Não foi possível validar agora. Tente novamente.'

/** A pending that appeared at the validation (F06): its kind and what it is about. */
export interface NewPending {
  kind: Pending['kind'] | string
  name: string
}

/**
 * "Validar e baixar" (Stock-Count 19 §9.7): the result, with "Contagem validada. O estoque foi baixado."; the errors stay in
 * the dialog. Every failure reads the screen again (the pendings included).
 */
export function useValidateExecution() {
  const router = useRouter()
  /** SURPLUS_WITHOUT_COST and COUNT_BALANCE_NEGATIVE: the names the API listed. */
  const refusedNames = ref<string[]>([])
  /** VALIDATION_PENDINGS: the dialog turns into F06. */
  const newPendings = ref<NewPending[] | null>(null)
  /** PURCHASES_NOT_ATTESTED: under the box. */
  const purchasesError = ref<string | null>(null)

  const action = useExecutionAction(
    (executionId: string, body: ValidateBody) => stockCountService.validateExecution(executionId, body),
    {
      ITEMS_PENDING: 'Há itens sem medição. Conte todos ou peça ao administrador para excluir.',
      ALL_ITEMS_EXCLUDED: 'Todos os itens foram excluídos. Cancele a contagem; ela não pode ser validada.',
      CAUSE_ITEM_INVALID: TRY_AGAIN,
      SURPLUS_WITHOUT_COST: 'Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.',
      COUNT_BALANCE_NEGATIVE: 'A baixa deixaria o estoque negativo. Peça a recontagem dos insumos.',
    },
    TRY_AGAIN,
  )

  function reset(): void {
    refusedNames.value = []
    newPendings.value = null
    purchasesError.value = null
    action.error.value = null
  }

  async function validate(executionId: string, body: ValidateBody): Promise<boolean> {
    reset()
    if (await action.perform(executionId, body)) {
      if (router.hasRoute(RESULT_ROUTE_NAME)) {
        await router.push({ name: RESULT_ROUTE_NAME, params: { executionId }, state: { notice: 'Contagem validada. O estoque foi baixado.' } })
      }
      return true
    }
    const failure = action.failure.value
    switch (failure?.code) {
      case 'PURCHASES_NOT_ATTESTED':
        purchasesError.value = failure.message
        action.error.value = null
        break
      case 'VALIDATION_PENDINGS':
        newPendings.value = failure.details.map((detail) => ({ kind: detail.field ?? '', name: detail.message }))
        action.error.value = null
        break
      case 'SURPLUS_WITHOUT_COST':
      case 'COUNT_BALANCE_NEGATIVE':
        refusedNames.value = failure.details.map((detail) => detail.message)
        break
      // All three name what went wrong in the message of the server; a refused day reads the
      // execution again (onSettled), with the new choices (Stock-Count 32)
      case 'COUNT_CLOSING_DAY_INVALID':
      case 'PENDING_ITEM_INVALID':
      case 'ALREADY_CORRECTED':
        action.error.value = failure.message
        break
    }
    return false
  }

  return { ...action, validate, reset, refusedNames, newPendings, purchasesError }
}
