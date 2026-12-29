import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/** "Iniciar contagem" of a draft (D8). */
export function useStartExecution() {
  const action = useExecutionAction((id: string) => stockCountService.startExecution(id))
  return { ...action, start: async (id: string) => ((await action.perform(id)) ? 'Contagem iniciada.' : null) }
}
