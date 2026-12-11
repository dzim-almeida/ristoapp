import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

const CONFLICT = 'Este item foi alterado. Recarregamos o resultado; confira e tente de novo.'

/** "Excluir item": the result has no version, so the item is read just before (§6). */
export function useExcludeItem() {
  const action = useExecutionAction(
    async (executionId: string, itemId: string, reason: string) => {
      const { version } = await stockCountService.getExecutionItem(executionId, itemId)
      return stockCountService.excludeItem(executionId, itemId, { version, reason })
    },
    { ITEM_VERSION_CONFLICT: CONFLICT },
  )
  return { ...action, exclude: async (executionId: string, itemId: string, reason: string) => ((await action.perform(executionId, itemId, reason)) ? 'Item excluído.' : null) }
}
