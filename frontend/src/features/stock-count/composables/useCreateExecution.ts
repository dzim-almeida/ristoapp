import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import { EXECUTION_ROUTE_NAME, stockCountKeys } from '../constants'
import { toSelectionBody, type AdHocFormOutput } from '../schemas/ad-hoc-form.schema'
import { stockCountService, type CreateExecutionBody } from '../service'
import { NO_CMV_GROUPS_MESSAGE } from '../constants'
import { ALL_ITEMS_EMPTY_MESSAGE } from '../utils'

const SELECTION_MESSAGES: Record<string, string> = {
  SELECTION_EMPTY: 'Nenhum insumo ativo na seleção. Escolha outro grupo, categoria ou item.',
  SELECTION_TOO_LARGE: 'A seleção passa de 1.000 insumos. Divida em mais de uma contagem.',
  SELECTION_INVALID: 'Algum item da seleção não existe ou está inativo.',
}

/**
 * "Salvar rascunho" and "Iniciar contagem" of the ad hoc count (§9.8): POST /executions and the
 * progress of the new execution (D7). The stockist sends neither responsible nor modality (D4).
 */
export function useCreateExecution() {
  const router = useRouter()
  const client = useQueryClient()

  const selectionError = ref<string | null>(null)
  const responsibleError = ref<string | null>(null)
  const alert = ref<string | null>(null)
  const saveFailed = ref(false)

  const mutation = useMutation({
    mutationFn: (body: CreateExecutionBody) => stockCountService.createExecution(body),
    onSuccess: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  async function create(values: AdHocFormOutput, start: boolean, asAdmin: boolean): Promise<boolean> {
    selectionError.value = null
    responsibleError.value = null
    alert.value = null
    saveFailed.value = false
    try {
      const execution = await mutation.mutateAsync({
        ...toSelectionBody(values),
        responsible_id: asAdmin ? values.responsibleId : null,
        modality: asAdmin ? values.modality : null,
        instructions: values.instructions.trim() || null,
        start,
      })
      if (router.hasRoute(EXECUTION_ROUTE_NAME)) await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: execution.id } })
      return true
    } catch (error) {
      const code = toApiError(error).code
      // "Todos": the backend also counts the inactive items with balance (Stock-Count 25 D1)
      if (code === 'SELECTION_EMPTY' && values.scope === 'all') selectionError.value = ALL_ITEMS_EMPTY_MESSAGE
      else if (code === 'COUNT_NO_CMV_GROUPS') selectionError.value = NO_CMV_GROUPS_MESSAGE
      else if (code in SELECTION_MESSAGES) selectionError.value = SELECTION_MESSAGES[code]!
      else if (code === 'RESPONSIBLE_INVALID') responsibleError.value = 'Escolha um responsável ativo (administrador ou estoquista).'
      else if (code === 'EXECUTION_ACTION_FORBIDDEN') alert.value = 'Você não pode fazer esta ação.'
      // The server names the open closing ("Já há um fechamento em andamento (CT-0007)..."): not a network error
      else if (code === 'CLOSING_ALREADY_OPEN') alert.value = toApiError(error).message
      else saveFailed.value = true
      return false
    }
  }

  return { create, saving: mutation.isPending, selectionError, responsibleError, alert, saveFailed }
}
