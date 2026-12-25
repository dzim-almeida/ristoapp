import { useRouter } from 'vue-router'

import { EXECUTION_ROUTE_NAME } from '../constants'
import { correctionFormSchema, toCorrectionBody } from '../schemas/correction-form.schema'
import { stockCountService } from '../service'
import type { Modality } from '../types'
import { useExecutionAction } from './useExecutionActions'

/** "Contagem corretiva" (D6): a draft linked to the completed count, opened in the progress. */
export function useCreateCorrection() {
  const router = useRouter()
  const action = useExecutionAction(
    (executionId: string, body: ReturnType<typeof toCorrectionBody>) => stockCountService.createCorrection(executionId, body),
    {
      CORRECTION_NOT_ALLOWED: 'Só uma contagem concluída pode ser corrigida.',
      SELECTION_INVALID: 'Algum item da seleção não existe ou está inativo.',
      SELECTION_EMPTY: 'Nenhum insumo ativo na seleção.',
      RESPONSIBLE_INVALID: 'Escolha um administrador ou estoquista ativo.',
      VALIDATION_ERROR: 'Dê um nome à contagem, com até 80 caracteres.',
    },
    'Não foi possível criar a contagem corretiva. Tente novamente.',
  )

  async function create(
    executionId: string,
    values: { name: string; itemIds: string[]; responsibleId: string | null; modality: Modality; instructions: string },
  ): Promise<boolean> {
    const ok = await action.perform(executionId, toCorrectionBody(correctionFormSchema.parse(values)))
    if (!ok) {
      // ALREADY_CORRECTED names the correction in the message of the server
      if (action.failure.value?.code === 'ALREADY_CORRECTED') action.error.value = action.failure.value.message
      return false
    }
    const created = action.result.value
    if (created) await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: created.id }, state: { notice: 'Contagem corretiva criada.' } })
    return true
  }

  return { ...action, create }
}
