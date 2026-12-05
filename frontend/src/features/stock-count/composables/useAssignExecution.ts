import { stockCountService } from '../service'
import { useExecutionAction } from './useExecutionActions'

/** "Assumir ou atribuir": assuming is assigning to oneself. */
export function useAssignExecution() {
  const action = useExecutionAction((id: string, responsibleId: string) => stockCountService.assignExecution(id, responsibleId), {
    RESPONSIBLE_INVALID: 'Escolha um administrador ou estoquista ativo.',
  })
  return { ...action, assign: async (id: string, responsibleId: string) => ((await action.perform(id, responsibleId)) ? 'Responsável atualizado.' : null) }
}
