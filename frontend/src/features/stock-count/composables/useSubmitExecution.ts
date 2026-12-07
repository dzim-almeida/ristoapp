import { ref } from 'vue'

import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/** "Enviar contagem": an ITEMS_PENDING of the API opens the same dialog as the pending count (D5). */
export function useSubmitExecution() {
  const action = useExecutionAction((id: string) => stockCountService.submitExecution(id), {
    ALL_ITEMS_EXCLUDED: 'Todos os itens foram excluídos. Cancele a contagem.',
  })
  const pendingDialog = ref(false)

  async function submit(id: string): Promise<string | null> {
    if (await action.perform(id)) return 'Contagem enviada.'
    if (action.code.value === 'ITEMS_PENDING') {
      // Not an error line: the dialog says it
      action.error.value = null
      pendingDialog.value = true
    }
    return null
  }

  return { ...action, submit, pendingDialog }
}
