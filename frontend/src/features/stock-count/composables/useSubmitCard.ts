import { ref } from 'vue'

import { stockCountService } from '../service'
import type { Card } from '../types'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Enviar cartão" (decision 194): the responsible, or an admin in his place (196). An ITEMS_PENDING opens the
 * pending dialog with the names the server sends in `details`, with no query of ours (Stock-Count 56 §7).
 */
export function useSubmitCard() {
  const action = useExecutionAction((executionId: string, cardId: string) => stockCountService.submitCard(executionId, cardId), {
    CARD_NOT_FOUND: 'Este cartão não existe mais nesta contagem. Atualize a página.',
    EXECUTION_STATUS_INVALID: 'A contagem mudou de situação. Atualize a página.',
    FORBIDDEN_ROLE: 'Só o administrador pode fazer esta ação.',
  })
  const pendingDialog = ref(false)
  const pendingNames = ref<string[]>([])

  async function submit(executionId: string, card: Pick<Card, 'id' | 'name'>): Promise<string | null> {
    pendingDialog.value = false
    if (await action.perform(executionId, card.id)) return `Cartão ${card.name} enviado.`
    if (action.code.value === 'ITEMS_PENDING') {
      // Not an error line: the dialog says it
      action.error.value = null
      pendingNames.value = (action.failure.value?.details ?? []).map((detail) => detail.message)
      pendingDialog.value = true
    } else if (action.code.value === 'CARD_NOT_YOURS') {
      action.error.value = action.failure.value?.message ?? null
    }
    return null
  }

  return { ...action, submit, pendingDialog, pendingNames }
}
