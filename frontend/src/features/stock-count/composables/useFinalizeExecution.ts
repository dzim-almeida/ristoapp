import { ref } from 'vue'

import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Finalizar contagem" (decision 193): the admin's step, after every card is sent. An ITEMS_PENDING of the API
 * (a count without cards) opens the same dialog as the pending count (D5); the cards not sent come in the error.
 */
export function useFinalizeExecution() {
  const run = (id: string, lastSalesDay?: string | null) =>
    lastSalesDay === undefined ? stockCountService.finalizeExecution(id) : stockCountService.finalizeExecution(id, lastSalesDay)
  const action = useExecutionAction(run, {
    ALL_ITEMS_EXCLUDED: 'Todos os itens foram excluídos. Cancele a contagem.',
    FORBIDDEN_ROLE: 'Só o administrador pode fazer esta ação.',
    EXECUTION_STATUS_INVALID: 'A contagem mudou de situação. Atualize a página.',
  })
  const pendingDialog = ref(false)

  /** The refusal of the day of sales, shown in the field of the dialog, which stays open. */
  const salesDayError = ref<string | null>(null)

  async function finalize(id: string, lastSalesDay?: string | null): Promise<string | null> {
    salesDayError.value = null
    if (await action.perform(id, lastSalesDay)) return 'Contagem finalizada. Agora é com a conferência.'
    if (action.code.value === 'SALES_DAY_INVALID') {
      salesDayError.value = action.failure.value?.message ?? null
      action.error.value = null
    } else if (action.code.value === 'ITEMS_PENDING') {
      // Not an error line: the dialog says it
      action.error.value = null
      pendingDialog.value = true
    } else if (action.code.value === 'COUNT_NOT_ALL_CARDS_SENT') {
      const names = (action.failure.value?.details ?? []).map((detail) => detail.message).filter(Boolean).join(', ')
      action.error.value = names
        ? `Ainda há cartões não enviados: ${names}. Finalize depois que todos forem enviados.`
        : 'Ainda há cartões não enviados. Finalize depois que todos forem enviados.'
    }
    return null
  }

  return { ...action, finalize, pendingDialog, salesDayError }
}
