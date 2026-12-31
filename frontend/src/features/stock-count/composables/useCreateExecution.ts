import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import { EXECUTION_ROUTE_NAME, stockCountKeys } from '../constants'
import { toCardsBody, toSelectionBody, type NewCountFormOutput } from '../schemas/new-count-form.schema'
import { stockCountService, type CreateExecutionBody } from '../service'
import { NO_CMV_GROUPS_MESSAGE } from '../constants'
import { ALL_ITEMS_EMPTY_MESSAGE } from '../utils'

const SELECTION_MESSAGES: Record<string, string> = {
  SELECTION_EMPTY: 'Nenhum insumo para contar na seleção. Escolha outro grupo ou insumo.',
  SELECTION_TOO_LARGE: 'A seleção passa de 1.000 insumos. Divida em mais de uma contagem.',
}
/** SELECTION_INVALID says in `details` which part of the selection is wrong (Stock-Count 52). */
const INVALID_FIELD_MESSAGES: Record<string, string> = {
  item_group_ids: 'Algum grupo escolhido não existe mais. Atualize a página e escolha de novo.',
  item_ids: 'Algum insumo da seleção não existe ou está inativo.',
}
const CARDS_CHANGED_MESSAGE = 'Os grupos desta contagem mudaram desde a prévia. Confira os responsáveis e tente de novo.'
const NAME_MESSAGE = 'Dê um nome à contagem, com até 80 caracteres.'

/**
 * "Salvar rascunho" and "Iniciar contagem" of the new count (§9.8; Stock-Count 55 §6.3): POST /executions
 * and the progress of the new execution (D7). The stockist sends neither responsible, modality nor cards (D4).
 */
export function useCreateExecution(onCreated?: () => void) {
  const router = useRouter()
  const client = useQueryClient()

  const selectionError = ref<string | null>(null)
  const responsibleError = ref<string | null>(null)
  const nameError = ref<string | null>(null)
  const cardsError = ref<string | null>(null)
  /** A server refusal that says the preview is out of date: the screen asks it again. */
  const previewStale = ref(false)
  const alert = ref<string | null>(null)
  const saveFailed = ref(false)

  const mutation = useMutation({
    mutationFn: (body: CreateExecutionBody) => stockCountService.createExecution(body),
    onSuccess: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  async function create(values: NewCountFormOutput, start: boolean, asAdmin: boolean, cardIds: readonly string[] = [], selfId = ''): Promise<boolean> {
    selectionError.value = null
    responsibleError.value = null
    nameError.value = null
    cardsError.value = null
    previewStale.value = false
    alert.value = null
    saveFailed.value = false
    try {
      const execution = await mutation.mutateAsync({
        ...toSelectionBody(values),
        name: values.name,
        responsible_id: asAdmin ? values.responsibleId : null,
        modality: asAdmin ? values.modality : null,
        instructions: values.instructions.trim() || null,
        // The stockist cannot hand a card to anyone else (Stock-Count 52 §4.3): no `cards`
        cards: asAdmin ? toCardsBody(values, cardIds, values.responsibleId ?? selfId) : undefined,
        start,
      })
      onCreated?.()
      if (router.hasRoute(EXECUTION_ROUTE_NAME)) await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: execution.id } })
      return true
    } catch (error) {
      const code = toApiError(error).code
      // "Todos": the backend also counts the inactive items with balance (Stock-Count 25 D1)
      if (code === 'SELECTION_EMPTY' && values.scope === 'all') selectionError.value = ALL_ITEMS_EMPTY_MESSAGE
      else if (code === 'COUNT_NO_CMV_GROUPS') selectionError.value = NO_CMV_GROUPS_MESSAGE
      else if (code === 'SELECTION_INVALID') {
        const fields = toApiError(error).details.map((detail) => detail.field)
        if (fields.includes('cards')) {
          cardsError.value = CARDS_CHANGED_MESSAGE
          previewStale.value = true
        } else selectionError.value = INVALID_FIELD_MESSAGES[fields.find((field) => field && field in INVALID_FIELD_MESSAGES) ?? ''] ?? INVALID_FIELD_MESSAGES.item_ids!
      } else if (code in SELECTION_MESSAGES) selectionError.value = SELECTION_MESSAGES[code]!
      else if (code === 'CARD_RESPONSIBLE_INVALID') cardsError.value = 'Escolha um responsável ativo para cada grupo (administrador, estoquista ou cozinheiro).'
      else if (code === 'CARD_RESPONSIBLE_REQUIRED') {
        const names = toApiError(error).details.map((detail) => detail.message).filter(Boolean).join(', ')
        cardsError.value = names ? `Escolha um responsável para: ${names}.` : 'Escolha um responsável para cada grupo.'
      } else if (code === 'VALIDATION_ERROR' && toApiError(error).details.some((detail) => detail.field === 'name')) nameError.value = NAME_MESSAGE
      else if (code === 'RESPONSIBLE_INVALID') responsibleError.value = 'Escolha um responsável ativo (administrador ou estoquista).'
      else if (code === 'EXECUTION_ACTION_FORBIDDEN') alert.value = 'Você não pode fazer esta ação.'
      // The server names the open closing ("Já há um fechamento em andamento (CT-0007)..."): not a network error
      else if (code === 'CLOSING_ALREADY_OPEN') alert.value = toApiError(error).message
      else saveFailed.value = true
      return false
    }
  }

  return { create, saving: mutation.isPending, selectionError, responsibleError, nameError, cardsError, previewStale, alert, saveFailed }
}
