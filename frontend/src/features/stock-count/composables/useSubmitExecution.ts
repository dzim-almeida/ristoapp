import { ref } from 'vue'

import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/** "Enviar contagem": an ITEMS_PENDING of the API opens the same dialog as the pending count (D5). */
export function useSubmitExecution() {
  const action = useExecutionAction((id: string, closingDay: string | null) => stockCountService.submitExecution(id, closingDay), {
    ALL_ITEMS_EXCLUDED: 'Todos os itens foram excluídos. Cancele a contagem.',
  })
  const pendingDialog = ref(false)

  async function submit(id: string, closingDay: string | null = null): Promise<string | null> {
    if (await action.perform(id, closingDay)) return 'Contagem enviada.'
    // The server names what is wrong with the day; the execution is read again with the new choices
    if (action.code.value === 'COUNT_CLOSING_DAY_INVALID') action.error.value = action.failure.value?.message ?? null
    if (action.code.value === 'ITEMS_PENDING') {
      // Not an error line: the dialog says it
      action.error.value = null
      pendingDialog.value = true
    }
    return null
  }

  return { ...action, submit, pendingDialog }
}
