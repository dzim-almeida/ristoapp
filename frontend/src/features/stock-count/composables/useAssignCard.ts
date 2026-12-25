import { stockCountService } from '../service'
import type { Card } from '../types'
import { useExecutionAction } from './useExecutionActions'

/** "Atribuir" and "Assumir" a card (decision 196): assuming is assigning to oneself. */
export function useAssignCard() {
  const action = useExecutionAction(
    (executionId: string, cardId: string, responsibleId: string) => stockCountService.assignCard(executionId, cardId, responsibleId),
    {
      CARD_NOT_FOUND: 'Este cartão não existe mais nesta contagem. Atualize a página.',
      EXECUTION_STATUS_INVALID: 'A contagem mudou de situação. Atualize a página.',
      CARD_ALREADY_SUBMITTED: 'Este cartão já foi enviado. Para corrigir, peça a recontagem dos itens na conferência.',
      CARD_RESPONSIBLE_INVALID: 'Escolha um responsável ativo (administrador, estoquista ou cozinheiro).',
      FORBIDDEN_ROLE: 'Só o administrador pode fazer esta ação.',
    },
  )

  async function assign(executionId: string, card: Pick<Card, 'id' | 'name'>, responsibleId: string, selfId: string): Promise<string | null> {
    if (!(await action.perform(executionId, card.id, responsibleId))) return null
    if (responsibleId === selfId) return `Você assumiu o cartão ${card.name}.`
    const person = action.result.value?.groups.find((entry) => entry.id === card.id)?.responsible?.name
    return person ? `Cartão ${card.name} atribuído a ${person}.` : `Cartão ${card.name} atribuído.`
  }

  return { ...action, assign }
}
