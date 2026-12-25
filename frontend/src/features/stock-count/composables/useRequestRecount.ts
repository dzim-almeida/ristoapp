import { type MaybeRefOrGetter, toValue } from 'vue'
import { useRouter } from 'vue-router'

import { EXECUTION_ROUTE_NAME } from '../constants'
import { stockCountService } from '../service'
import { recountNotice } from '../utils'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Pedir recontagem": a new round of the item; the execution goes back to in progress, so the screen goes to the
 * progress (§9.7). With cards the recount reopens the card of each item and, with no responsible, each card keeps
 * its own (decision 195); the cook can be chosen then, and only then (Stock-Count 51 D6). No responsible on a count
 * without cards keeps the one of the execution.
 */
export function useRequestRecount(withCards: MaybeRefOrGetter<boolean> = false) {
  const router = useRouter()
  // The text of RECOUNT_RESPONSIBLE_INVALID is a getter, read when the error comes: the count (and so the rule) can
  // load after the composable is created. A spread would copy its value, so the object is built with defineProperty.
  const messages = (base: Record<string, string>): Record<string, string> =>
    Object.defineProperty({ ...base }, 'RECOUNT_RESPONSIBLE_INVALID', {
      enumerable: true,
      get: () => (toValue(withCards) ? 'Escolha um responsável ativo (administrador, estoquista ou cozinheiro).' : 'Escolha um administrador ou estoquista ativo.'),
    })
  const action = useExecutionAction(
    async (executionId: string, itemId: string, reason: string, responsibleId: string | null) => {
      const { version } = await stockCountService.getExecutionItem(executionId, itemId)
      return stockCountService.requestRecount(executionId, itemId, responsibleId ? { version, reason, responsible_id: responsibleId } : { version, reason })
    },
    messages({
      ITEM_VERSION_CONFLICT: 'Este item foi alterado. Recarregamos o resultado; confira e tente de novo.',
      RECOUNT_NOT_ALLOWED: 'Este item não pode ser recontado agora.',
    }),
  )

  /**
   * `responsibleName`: who counts now, for the notice of the progress (null: each card keeps its responsible).
   * `cardNames`: the cards that went back, in the frozen order; none on a count without cards.
   */
  async function recount(
    executionId: string,
    itemId: string,
    reason: string,
    responsibleId: string | null,
    responsibleName: string | null,
    cardNames: string[] = [],
  ): Promise<boolean> {
    if (!(await action.perform(executionId, itemId, reason, responsibleId))) return false
    await router.push({
      name: EXECUTION_ROUTE_NAME,
      params: { executionId },
      state: { notice: `Recontagem pedida. ${recountNotice(cardNames, responsibleName)}` },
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
    messages({
      ITEM_VERSION_CONFLICT: 'Algum item foi alterado. Recarregamos o resultado; confira e tente de novo.',
      RECOUNT_NOT_ALLOWED: 'Algum item não pode ser recontado agora. Tire-o da lista e tente de novo.',
    }),
  )

  /** Every item at once; the screen goes to the progress with how many were asked and which cards went back. */
  async function recountBatch(
    executionId: string,
    itemIds: string[],
    reason: string,
    responsibleId: string | null,
    responsibleName: string | null,
    cardNames: string[] = [],
  ): Promise<boolean> {
    if (!(await batchAction.perform(executionId, itemIds, reason, responsibleId))) return false
    const many = itemIds.length === 1 ? 'Recontagem de 1 item pedida.' : `Recontagem de ${itemIds.length} itens pedida.`
    await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId }, state: { notice: `${many} ${recountNotice(cardNames, responsibleName)}` } })
    return true
  }

  return { ...action, recount, batch: { ...batchAction, recount: recountBatch } }
}
