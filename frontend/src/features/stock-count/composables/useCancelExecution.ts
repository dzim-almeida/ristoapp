import { useRouter } from 'vue-router'

import { OVERVIEW_ROUTE_NAME } from '../constants'
import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/**
 * "Cancelar contagem": the reason, then the overview with the notice (§10). From the overview itself
 * (`redirect: false`) the screen stays where it is, with its filters.
 */
export function useCancelExecution({ redirect = true }: { redirect?: boolean } = {}) {
  const router = useRouter()
  const action = useExecutionAction((id: string, reason: string) => stockCountService.cancelExecution(id, reason), {
    EXECUTION_ACTION_FORBIDDEN: 'Você não pode cancelar esta contagem.',
  })

  async function cancel(id: string, reason: string): Promise<boolean> {
    if (!(await action.perform(id, reason))) return false
    if (redirect) await router.push({ name: OVERVIEW_ROUTE_NAME, state: { notice: 'Contagem cancelada.' } })
    return true
  }

  return { ...action, cancel }
}
