import { useRouter } from 'vue-router'

import { EXECUTION_ROUTE_NAME } from '../constants'
import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Pedir recontagem": a new round of the item; the execution goes back to in progress, so the
 * screen goes to the progress (§9.7). No responsible keeps the one of the execution.
 */
export function useRequestRecount() {
  const router = useRouter()
  const action = useExecutionAction(
    async (executionId: string, itemId: string, reason: string, responsibleId: string | null) => {
      const { version } = await stockCountService.getExecutionItem(executionId, itemId)
      return stockCountService.requestRecount(executionId, itemId, responsibleId ? { version, reason, responsible_id: responsibleId } : { version, reason })
    },
    {
      ITEM_VERSION_CONFLICT: 'Este item foi alterado. Recarregamos o resultado; confira e tente de novo.',
      RECOUNT_NOT_ALLOWED: 'Este item não pode ser recontado agora.',
      RECOUNT_RESPONSIBLE_INVALID: 'Escolha um administrador ou estoquista ativo.',
    },
  )

  /** `responsibleName`: who counts now, for the notice of the progress. */
  async function recount(executionId: string, itemId: string, reason: string, responsibleId: string | null, responsibleName: string): Promise<boolean> {
    if (!(await action.perform(executionId, itemId, reason, responsibleId))) return false
    await router.push({
      name: EXECUTION_ROUTE_NAME,
      params: { executionId },
      state: { notice: `Recontagem pedida. A contagem voltou para ${responsibleName}.` },
    })
    return true
  }

  return { ...action, recount }
}
