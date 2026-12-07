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

  // The batch asked from the review (pending item 16): one reason, one request, all or none
  const batchAction = useExecutionAction(
    async (executionId: string, itemIds: string[], reason: string, responsibleId: string | null) => {
      const versions = await Promise.all(itemIds.map((itemId) => stockCountService.getExecutionItem(executionId, itemId)))
      const items = versions.map(({ version }, index) => ({ item_id: itemIds[index]!, version }))
      return stockCountService.requestRecountBatch(executionId, responsibleId ? { items, reason, responsible_id: responsibleId } : { items, reason })
    },
    {
      ITEM_VERSION_CONFLICT: 'Algum item foi alterado. Recarregamos o resultado; confira e tente de novo.',
      RECOUNT_NOT_ALLOWED: 'Algum item não pode ser recontado agora. Tire-o da lista e tente de novo.',
      RECOUNT_RESPONSIBLE_INVALID: 'Escolha um administrador ou estoquista ativo.',
    },
  )

  /** Every item at once; the screen goes to the progress with how many were asked. */
  async function recountBatch(executionId: string, itemIds: string[], reason: string, responsibleId: string | null, responsibleName: string): Promise<boolean> {
    if (!(await batchAction.perform(executionId, itemIds, reason, responsibleId))) return false
    const many = itemIds.length === 1 ? 'Recontagem de 1 item pedida.' : `Recontagem de ${itemIds.length} itens pedida.`
    await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId }, state: { notice: `${many} A contagem voltou para ${responsibleName}.` } })
    return true
  }

  return { ...action, recount, batch: { ...batchAction, recount: recountBatch } }
}
