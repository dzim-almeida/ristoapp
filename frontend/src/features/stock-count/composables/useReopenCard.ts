import { stockCountService } from '../service'
import type { Card } from '../types'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Reabrir grupo" (Stock-Count 71), of the admin, the stockist and the cook: the action reads every query of the
 * module again, the cook's keys included, so the screens turn editable (or read only) without reloading.
 */
export function useReopenCard() {
  const action = useExecutionAction((executionId: string, cardId: string) => stockCountService.reopenCard(executionId, cardId), {
    CARD_NOT_FOUND: 'Este grupo não existe mais nesta contagem. Atualize a página.',
    CARD_NOT_YOURS: 'O grupo não foi reaberto: ele é de outra pessoa.',
    EXECUTION_STATUS_INVALID: 'O grupo não foi reaberto: a contagem já foi finalizada ou cancelada.',
  })

  async function reopen(executionId: string, card: Pick<Card, 'id' | 'name'>): Promise<string | null> {
    return (await action.perform(executionId, card.id)) ? `Grupo ${card.name} reaberto.` : null
  }

  return { ...action, reopen }
}
