import { ref } from 'vue'

import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/** Confirms or corrects the last day of sales of a finalized closing (Stock-Count 61 §9). */
export function useSetSalesDay() {
  const action = useExecutionAction((id: string, day: string) => stockCountService.setSalesDay(id, day), {
    EXECUTION_STATUS_INVALID: 'A contagem mudou de situação. Atualize a página.',
  })
  /** The refusal of the day itself, shown in the field. */
  const dayError = ref<string | null>(null)

  function reset(): void {
    dayError.value = null
    action.error.value = null
  }

  async function save(id: string, day: string): Promise<string | null> {
    reset()
    if (await action.perform(id, day)) return 'Dia de vendas salvo.'
    if (action.code.value === 'SALES_DAY_INVALID') {
      dayError.value = action.failure.value?.message ?? null
      action.error.value = null
    }
    return null
  }

  return { save, reset, pending: action.pending, error: action.error, dayError }
}
