import { computed, ref, type Ref } from 'vue'

import type { Execution, ResultItem, ResultSummary } from '../types'
import type { PendingsQuery } from './useReviewPendings'
import type { useReviewState } from './useReviewState'
import { useValidateExecution } from './useValidateExecution'

export interface ReviewValidationInput {
  executionId: Ref<string>
  execution: Ref<Execution | null>
  summary: Ref<ResultSummary | undefined>
  /** Every row of the result, to find the items marked for the recount. */
  rows: Ref<ResultItem[] | undefined>
  pendings: PendingsQuery
  unresolved: Ref<number>
  /** The preview of the discards is refused or not answered yet. */
  previewBlocked: Ref<boolean>
  state: ReturnType<typeof useReviewState>
  /** The drawer of the pendings, opened by "Ver pendências" of the dialog (F06). */
  pendingsOpen: Ref<boolean>
  /** Called before the redirect of a validated count. */
  onValidated?: () => void
}

/** "Validar e baixar" of the review: what blocks it, the hint at the foot and the dialog. */
export function useReviewValidation({ executionId, execution, summary, rows, pendings, unresolved, previewBlocked, state, pendingsOpen, onValidated }: ReviewValidationInput) {
  const validateAction = useValidateExecution(onValidated)
  const allExcluded = computed(() => summary.value !== undefined && summary.value.items_counted === 0)
  const noDivergence = computed(() => summary.value !== undefined && summary.value.items_counted > 0 && summary.value.items_with_difference === 0)
  // "Validar e baixar" waits for every pending and every label not found: a recount is never resolved on this screen
  const marked = computed(() => (rows.value ?? []).filter((row) => state.recountMarked(row.id)))
  const validateBlocked = computed(
    () =>
      marked.value.length > 0 ||
      unresolved.value > 0 ||
      allExcluded.value ||
      (execution.value?.progress.pending ?? 0) > 0 ||
      validateAction.pending.value ||
      pendings.isPending.value ||
      pendings.isError.value ||
      previewBlocked.value,
  )
  const validateHint = computed(() => {
    if (marked.value.length > 0) {
      return `${marked.value.length} ${marked.value.length === 1 ? 'item marcado' : 'itens marcados'} para recontagem. Peça a recontagem para a contagem voltar ao responsável.`
    }
    if (allExcluded.value) return 'Todos os itens foram excluídos. Cancele a contagem.'
    if (unresolved.value > 0) return `${unresolved.value} ${unresolved.value === 1 ? 'pendência' : 'pendências'} para resolver antes de validar.`
    return 'Os lançamentos só são feitos ao validar a contagem.'
  })
  const validateOpen = ref(false)
  function openValidate(): void {
    validateAction.reset()
    validateOpen.value = true
  }
  // D7: the screen has no cause column, so the body goes with no causes. The password is the one typed here (revision 4).
  const reversals = computed(() => state.reversalCount())
  async function validate(purchasesAttested: boolean, password: string): Promise<void> {
    await validateAction.validate(executionId.value, state.body(purchasesAttested, [], password))
  }
  /** F06: "Ver pendências" closes the dialog and opens the drawer, with the pendings read again. */
  function showPendings(): void {
    validateOpen.value = false
    pendingsOpen.value = true
  }

  return { validateAction, allExcluded, noDivergence, marked, validateBlocked, validateHint, validateOpen, openValidate, reversals, validate, showPendings }
}
