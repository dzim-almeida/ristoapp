import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { Card } from '../types'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Enviar cartão" of the cook (Stock-Count 57 §7). Success: the answer goes into the cache of the detail and the
 * list is read again. ITEMS_PENDING opens the pending dialog with the names of `details`; CARD_NOT_YOURS and
 * CARD_NOT_FOUND say the card is not his any more (`notYours`).
 */
export function useSubmitCookCard() {
  const client = useQueryClient()
  const action = useExecutionAction((executionId: string, cardId: string) => stockCountService.submitCookCard(executionId, cardId), {
    EXECUTION_STATUS_INVALID: 'A contagem mudou de situação. Atualize a página.',
  })
  const pendingDialog = ref(false)
  const pendingNames = ref<string[]>([])
  /** The card left the cook: the screen shows "Este cartão não está com você". */
  const notYours = ref(false)

  async function submit(executionId: string, card: Pick<Card, 'id' | 'name'>): Promise<string | null> {
    pendingDialog.value = false
    notYours.value = false
    if (await action.perform(executionId, card.id)) {
      client.setQueryData(stockCountKeys.cookExecution(executionId), action.result.value)
      return `Cartão ${card.name} enviado.`
    }
    if (action.code.value === 'ITEMS_PENDING') {
      // Not an error line: the dialog says it
      action.error.value = null
      pendingNames.value = (action.failure.value?.details ?? []).map((detail) => detail.message)
      pendingDialog.value = true
    } else if (action.code.value === 'CARD_NOT_YOURS' || action.code.value === 'CARD_NOT_FOUND') {
      action.error.value = null
      notYours.value = true
      void client.invalidateQueries({ queryKey: stockCountKeys.cookExecutions })
    }
    return null
  }

  return { ...action, submit, pendingDialog, pendingNames, notYours }
}
