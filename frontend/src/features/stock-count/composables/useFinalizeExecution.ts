import { ref } from 'vue'

import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Finalizar contagem" (decision 193): the admin's step, after every card is sent. An ITEMS_PENDING of the API
 * (a count without cards) opens the same dialog as the pending count (D5); the cards not sent come in the error.
 */
export function useFinalizeExecution() {
  const action = useExecutionAction((id: string) => stockCountService.finalizeExecution(id), {
    ALL_ITEMS_EXCLUDED: 'Todos os itens foram excluídos. Cancele a contagem.',
    FORBIDDEN_ROLE: 'Só o administrador pode fazer esta ação.',
    EXECUTION_STATUS_INVALID: 'A contagem mudou de situação. Atualize a página.',
  })
  const pendingDialog = ref(false)

  async function finalize(id: string): Promise<string | null> {
    if (await action.perform(id)) return 'Contagem finalizada. Agora é com a conferência.'
    if (action.code.value === 'ITEMS_PENDING') {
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

  return { ...action, finalize, pendingDialog }
}
