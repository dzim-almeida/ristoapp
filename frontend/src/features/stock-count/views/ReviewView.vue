<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { ArrowLeft, Ban, CircleCheck, RefreshCw, SearchX, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton, BaseTableFooter } from '@/shared/components'

import AssignDialog from '../components/AssignDialog.vue'
import CancelExecutionDialog from '../components/CancelExecutionDialog.vue'
import ExcludedItemsBlock from '../components/ExcludedItemsBlock.vue'
import EventTimeline from '../components/EventTimeline.vue'
import ExcludeItemDialog from '../components/ExcludeItemDialog.vue'
import ExecutionActions from '../components/ExecutionActions.vue'
import FoundLabelDialog from '../components/FoundLabelDialog.vue'
import IrregularPotDialog from '../components/IrregularPotDialog.vue'
import PendingsDrawer from '../components/PendingsDrawer.vue'
import RecountBatchDialog from '../components/RecountBatchDialog.vue'
import UsedLabelJustifyDialog from '../components/UsedLabelJustifyDialog.vue'
import ResultFilters from '../components/ResultFilters.vue'
import ResultSummaryCards from '../components/ResultSummaryCards.vue'
import ResultTable from '../components/ResultTable.vue'
import ClosingMissingBlock from '../components/ClosingMissingBlock.vue'
import ReviewBanners from '../components/ReviewBanners.vue'
import ReviewHeaderCards from '../components/ReviewHeaderCards.vue'
import ReviewTableInsights from '../components/ReviewTableInsights.vue'
import RoundsDrawer from '../components/RoundsDrawer.vue'
import StatusBadge from '../components/StatusBadge.vue'
import ValidateDialog from '../components/ValidateDialog.vue'
import WarningsDrawer from '../components/WarningsDrawer.vue'
import { useAssignExecution } from '../composables/useAssignExecution'
import { useCancelExecution } from '../composables/useCancelExecution'
import { useExcludedItems } from '../composables/useExcludedItems'
import { useExcludeItem } from '../composables/useExcludeItem'
import { useExecution } from '../composables/useExecution'
import { useExecutionEvents } from '../composables/useExecutionEvents'
import { useItemLabels } from '../composables/useItemLabels'
import { usePendings } from '../composables/usePendings'
import { usePendingsPreview } from '../composables/usePendingsPreview'
import { useRequestRecount } from '../composables/useRequestRecount'
import { useResponsibles } from '../composables/useResponsibles'
import { useResult, useResultFilters, useResultItems } from '../composables/useResult'
import { useResultSummary } from '../composables/useResultSummary'
import { useReviewState } from '../composables/useReviewState'
import { useValidateExecution } from '../composables/useValidateExecution'
import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, PAGE_SIZE, RESULT_ROUTE_NAME, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { DiscardCause } from '../schemas/review-actions.schema'
import type { Pending, ResultItem, UnreadLabel } from '../types'
import { enteredExpected, executionOriginText, expectedWithEntry, labelTotals, pendingAlert, resultAlerts, type ItemAlert } from '../utils'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const now = new Date()

const executionId = computed(() => (typeof route.params.executionId === 'string' ? route.params.executionId : ''))
const detail = useExecution(computed(() => executionId.value || null))
const execution = computed(() => detail.data.value ?? null)
// The trail of the count, with the changes of responsible (Stock-Count 14 §6.1)
const events = useExecutionEvents(executionId, computed(() => execution.value !== null))
/**
 * A recount or a cancel takes the count out of the review: the result queries stop before the
 * invalidation of the action, or they would ask a result that no longer exists (409).
 */
const leaving = ref(false)
const reviewing = computed(() => execution.value?.status === 'awaiting_validation')
const reading = computed(() => reviewing.value && !leaving.value)
async function leaveWith(action: () => Promise<boolean>): Promise<boolean> {
  leaving.value = true
  const done = await action()
  if (!done) leaving.value = false
  return done
}

// D2: the review exists only while the count waits for the admin
watch(
  () => execution.value?.status,
  (status) => {
    if (!status || status === 'awaiting_validation') return
    const target = status === 'completed' && router.hasRoute(RESULT_ROUTE_NAME) ? RESULT_ROUTE_NAME : EXECUTION_ROUTE_NAME
    void router.replace({ name: target, params: { executionId: executionId.value } })
  },
  { immediate: true },
)

const { filters, searchText, hasActiveFilters, setFilter, setPage, clear } = useResultFilters()
const result = useResult(executionId, filters, reading)
const summary = useResultSummary(executionId, reading)
const excluded = useExcludedItems(executionId, reading)
// Every row of the result: the pendings and the warnings show the expected and the counted of their item
const allResults = useResultItems(executionId, 'all', reading)
const pendings = usePendings(executionId, reading)
// The labels read in the whole count, for the composition card
const countItems = useQuery({
  queryKey: computed(() => stockCountKeys.allItems(executionId.value)),
  queryFn: () => stockCountService.listAllExecutionItems(executionId.value),
  enabled: reading,
})
const responsibles = useResponsibles(ref(true))
const state = useReviewState()

const excludeAction = useExcludeItem()
const recountAction = useRequestRecount()
const validateAction = useValidateExecution()
const assigning = useAssignExecution()
const cancelling = useCancelExecution()

const notFound = computed(() => detail.isError.value && toApiError(detail.error.value).code === 'EXECUTION_NOT_FOUND')
const notAvailable = computed(() =>
  [result.error.value, summary.error.value].some((error) => error && toApiError(error).code === 'RESULT_NOT_AVAILABLE'),
)
const loadFailed = computed(() => !notAvailable.value && (detail.isError.value || result.isError.value || summary.isError.value) && !notFound.value)
const notice = ref<string | null>(null)

// --- pendings and warnings (Stock-Count 19 §9.5, §9.6; Stock-Count 32 §10.3) -------------------------
const required = computed(() => pendings.data.value?.required ?? [])
// The labels the admin discards here (D4): the preview lists them apart, and the ones left to classify without them (Stock-Count 16, Revisão 12)
const discardIds = computed(() =>
  (pendings.data.value?.unread_labels ?? []).map((label) => label.label.portion_id).filter((portionId) => state.resolutionOfLabel(portionId)?.kind === 'discard'),
)
const preview = usePendingsPreview(executionId, discardIds, reading)
const previewed = computed(() => (discardIds.value.length > 0 ? (preview.data.value ?? null) : null))
const unreadLabels = computed(() => previewed.value?.unread_labels ?? pendings.data.value?.unread_labels ?? [])
const discardedLabels = computed(() => previewed.value?.discarded_labels ?? [])
// Every label not found of the screen, the discarded ones included
const notFoundLabels = computed(() => [...unreadLabels.value, ...discardedLabels.value])
const warnings = computed(() => pendings.data.value?.warnings ?? [])
// Stock-Count 32 §10.2: the items a closing left unmeasured; a notice, never a pending (decision 145)
const missingAtClosing = computed(() => pendings.data.value?.missing_at_closing ?? [])
const cutAt = computed(() => pendings.data.value?.cut_at ?? execution.value?.cut_at ?? null)
// A pending that left the answer loses its resolution; the others stay (§10.2)
// The portions of the labels not found that the count still has: a decision for another one is dropped (pending item 12)
const listedPortions = computed(
  () => new Set([...(pendings.data.value?.unread_labels ?? []), ...discardedLabels.value].map((label) => label.label.portion_id)),
)
watch([required, listedPortions], ([current, listed]) => {
  // Only once the pendings are read: before them nothing is listed and every decision would be dropped
  if (pendings.data.value) state.prune(current, listed)
})
// An item that left the result (excluded) leaves the marks too
watch(
  () => allResults.data.value,
  (rows) => {
    if (rows) state.pruneRecounts(new Set(rows.map((row) => row.id)))
  },
)
// The pendings and the labels not found: each one is resolved on its card (Stock-Count 32 D3, D4)
const totalPendings = computed(() => required.value.length + notFoundLabels.value.length)
// An item marked for the recount leaves its pendings to the new round: they count as resolved (pending item 16)
const resolved = computed(
  () =>
    required.value.filter((pending) => state.resolutionOf(pending) !== null || state.recountMarked(pending.item.id)).length +
    notFoundLabels.value.filter((label) => state.resolutionOfLabel(label.label.portion_id) !== null || state.recountMarked(label.item.id)).length,
)
const unresolved = computed(() => totalPendings.value - resolved.value)
/** "1 descartada · 2 saída sem leitura": the labels not found already classified (F05n-c). */
const classifiedText = computed(() => {
  const kinds = notFoundLabels.value.map((label) => state.resolutionOfLabel(label.label.portion_id)?.kind)
  const discarded = kinds.filter((kind) => kind === 'discard').length
  const unread = kinds.filter((kind) => kind === 'unread').length
  const parts = [discarded > 0 ? `${discarded} descartada${discarded > 1 ? 's' : ''}` : null, unread > 0 ? `${unread} saída${unread > 1 ? 's' : ''} sem leitura` : null]
  return parts.filter(Boolean).join(' · ') || null
})
/** The labels not found and how many are classified, for the foot of the table (F01n-3, F02n). */
const notFoundCounts = computed(() => {
  const kinds = notFoundLabels.value.map((label) => state.resolutionOfLabel(label.label.portion_id)?.kind)
  return { total: notFoundLabels.value.length, discarded: kinds.filter((kind) => kind === 'discard').length, unread: kinds.filter((kind) => kind === 'unread').length }
})
const labels = computed(() => (countItems.data.value ? labelTotals(countItems.data.value).total.labels : null))
const resultOf = (itemId: string) => allResults.data.value?.find((item) => item.id === itemId)
const unitOf = (itemId: string) => resultOf(itemId)?.item.unit ?? null

function alertsOf(item: ResultItem): ItemAlert[] {
  const marked = state.recountMarked(item.id)
  const own = required.value.filter((pending) => pending.item.id === item.id).map((pending) => pendingAlert(pending, state.resolutionOf(pending) !== null || marked))
  const base = resultAlerts(item)
  const alerts = [...own, ...base.filter((alert) => !own.some((other) => other.text === alert.text))]
  return marked ? [{ tone: 'amber', text: 'Recontagem marcada' }, ...alerts] : alerts
}
/** "15 + entrada 10" when purchases received before the cut entered the expected of the item. */
function expectedOf(item: ResultItem): string | null {
  if (!cutAt.value) return null
  const entry = warnings.value
    .filter((warning) => warning.item?.id === item.id && enteredExpected(warning, cutAt.value!))
    .reduce((total, warning) => total + Number(warning.real ?? 0), 0)
  return entry > 0 ? expectedWithEntry(item.expected, entry) : null
}

const pendingsOpen = ref(false)
const warningsOpen = ref(false)
// "Recontagem" only marks the item: the request goes once, for all of them, from the foot of the screen (pending item 16)
function toggleRecount(itemId: string): void {
  if (state.recountMarked(itemId)) state.unmarkRecount(itemId)
  else if (resultOf(itemId)) state.markRecount(itemId)
}
function recountPending(pending: Pending): void {
  toggleRecount(pending.item.id)
}
function recountItem(itemId: string): void {
  toggleRecount(itemId)
}
// The used label: the reversal of the reading (D06c-3b) or the justification (F04n), each one a dialog
const reversalTarget = ref<Pending | null>(null)
const reversalOpen = ref(false)
const justifyTarget = ref<Pending | null>(null)
const justifyOpen = ref(false)
function openReversal(pending: Pending): void {
  reversalTarget.value = pending
  reversalOpen.value = true
}
function openJustify(pending: Pending): void {
  justifyTarget.value = pending
  justifyOpen.value = true
}
function confirmReversal(reason: string): void {
  if (reversalTarget.value?.label) state.registerReversal(reversalTarget.value.label.portion_id, reason)
  reversalOpen.value = false
}
function confirmJustify(reason: string): void {
  if (justifyTarget.value?.label) state.justifyUsed(justifyTarget.value.label.portion_id, reason)
  justifyOpen.value = false
}
// The pot weighed above its balance (decision 153): its weight comes from the label read in the count
const potTarget = ref<Pending | null>(null)
const potOpen = ref(false)
const potLabels = useItemLabels(
  executionId,
  computed(() => potTarget.value?.item.id ?? ''),
  computed(() => potTarget.value !== null),
)
const potWeight = computed(() => potLabels.labels.data.value?.find((label) => label.portion_id === potTarget.value?.label?.portion_id)?.weight ?? null)
function openPot(pending: Pending): void {
  potTarget.value = pending
  potOpen.value = true
}
function acceptPot(reason: string, reissueLabel: boolean): void {
  if (potTarget.value?.label && state.acceptPot(potTarget.value.label.portion_id, reason, reissueLabel)) potOpen.value = false
}
function recountPot(): void {
  potOpen.value = false
  if (potTarget.value && !state.recountMarked(potTarget.value.item.id)) recountPending(potTarget.value)
}
/** A surplus above the tolerance resolved on its card: "Entrada na sobra" needs a reason (the backend's rule). */
function enterSurplus(pending: Pending, reason: string): void {
  state.resolveSurplusEntry(pending.item.id, reason)
}
function keepSurplus(pending: Pending): void {
  state.resolveSurplusKept(pending.item.id)
}
function discardLabel(label: UnreadLabel, cause: DiscardCause, reason: string): void {
  state.resolveDiscard(label.label.portion_id, cause, reason)
}
function leaveLabel(label: UnreadLabel): void {
  state.resolveUnread(label.label.portion_id)
}

// --- validation --------------------------------------------------------------------------------------
const allExcluded = computed(() => summary.data.value !== undefined && summary.data.value.items_counted === 0)
const noDivergence = computed(() => summary.data.value !== undefined && summary.data.value.items_counted > 0 && summary.data.value.items_with_difference === 0)
// "Validar e baixar" waits for every pending and every label not found: a recount is never resolved on this screen
const marked = computed(() => (allResults.data.value ?? []).filter((row) => state.recountMarked(row.id)))
const validateBlocked = computed(
  () =>
    marked.value.length > 0 ||
    unresolved.value > 0 ||
    allExcluded.value ||
    (execution.value?.progress.pending ?? 0) > 0 ||
    validateAction.pending.value ||
    pendings.isPending.value ||
    pendings.isError.value,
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

// --- per item ------------------------------------------------------------------------------------------
const target = ref<ResultItem | null>(null)
const excludeOpen = ref(false)
const recountBatchOpen = ref(false)
const roundsOpen = ref(false)
function openExclude(item: ResultItem): void {
  target.value = item
  excludeOpen.value = true
}
function openRounds(item: ResultItem): void {
  target.value = item
  roundsOpen.value = true
}
async function exclude(reason: string): Promise<void> {
  if (!target.value) return
  const done = await excludeAction.exclude(executionId.value, target.value.id, reason)
  if (done) {
    state.forget(target.value.id)
    notice.value = done
    excludeOpen.value = false
  }
}
function openRecountBatch(): void {
  recountBatchOpen.value = true
}
async function recountBatch(reason: string, responsibleId: string | null, responsibleName: string): Promise<void> {
  const ids = marked.value.map((row) => row.id)
  if (ids.length === 0) return
  // The new rounds start again: the decisions of those items go once the recount is accepted
  if (await leaveWith(() => recountAction.batch.recount(executionId.value, ids, reason, responsibleId, responsibleName))) state.clearRecounts()
}

// --- the menu of the count ---------------------------------------------------------------------------
const assignOpen = ref(false)
async function assign(responsibleId: string): Promise<void> {
  const done = await assigning.assign(executionId.value, responsibleId)
  if (done) {
    notice.value = done
    assignOpen.value = false
  }
}
const cancelOpen = ref(false)
async function cancel(reason: string): Promise<void> {
  await leaveWith(() => cancelling.cancel(executionId.value, reason))
  cancelOpen.value = false
}

const page = computed(() => result.data.value)
const title = computed(() => (execution.value ? executionOriginText(execution.value) : ''))
// F01n / F02n: the lead of the screen follows what is left to resolve
const subtitle = computed(() => {
  const rest = 'confira o que vai ser gravado e valide. Ao validar, o estoque é baixado.'
  if (totalPendings.value === 0) return `Confira o que vai ser gravado e valide. Ao validar, o estoque é baixado.`
  if (unresolved.value === 0) return `Tudo resolvido. Confira o que vai ser gravado e valide. Ao validar, o estoque é baixado.`
  return notFoundLabels.value.length > 0 ? `Resolva as pendências, classifique as etiquetas não encontradas, ${rest}` : `Resolva as pendências, ${rest}`
})
const alert = computed(() => cancelling.error.value ?? (assignOpen.value ? null : assigning.error.value) ?? null)
</script>

<template>
  <section aria-labelledby="review-title" class="flex flex-col gap-6">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <template v-if="notFound">
      <h1 id="review-title" class="sr-only">Conferência</h1>
      <BaseEmptyState title="Contagem não encontrada" description="Ela pode ter sido removida ou não pertence a esta empresa." :icon="SearchX">
        <template #actions>
          <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Voltar para Contagem</BaseButton>
        </template>
      </BaseEmptyState>
    </template>

    <div v-else-if="notAvailable" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="review-title" class="sr-only">Conferência</h1>
      <BaseEmptyState
        title="Resultado ainda não disponível"
        description="O resultado só aparece depois que a contagem é enviada. Termine as medições e envie a contagem. O resultado fica disponível logo em seguida."
        :icon="TriangleAlert"
      >
        <template #actions>
          <BaseButton variant="secondary" @click="router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId } })">Voltar ao progresso</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="loadFailed" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="review-title" class="sr-only">Conferência</h1>
      <BaseEmptyState title="Não foi possível carregar o resultado" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="detail.refetch(), result.refetch(), summary.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="!execution || !reviewing" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="review-title" class="sr-only">Conferência</h1>
      <BaseSkeleton width="w-80" height="h-8" />
      <BaseSkeleton width="w-full" height="h-24" />
      <div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <BaseSkeleton v-for="n in 4" :key="n" width="w-full" height="h-28" />
      </div>
      <BaseSkeleton width="w-full" height="h-72" />
    </div>

    <template v-else>
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-3">
            <h1 id="review-title" class="text-2xl font-bold tracking-tight text-text">{{ title }}</h1>
            <span data-part="code" class="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-xs text-text-body">{{ execution.code }}</span>
            <StatusBadge kind="execution" :status="execution.status" />
          </div>
          <p data-part="subtitle" class="mt-1 max-w-2xl text-sm text-text-muted">{{ subtitle }}</p>
        </div>
        <!-- Assign and cancel on the screen, not in the three dots (pending item 6) -->
        <ExecutionActions :execution="execution" is-admin :is-responsible="false" @assign="assignOpen = true" @cancel="cancelOpen = true" />
      </header>

      <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <ReviewHeaderCards :execution="execution" :pendings="pendings.data.value ?? null" :labels="labels" />
      <BaseAlert v-if="pendings.isError.value" data-part="pendings-error" tone="danger" live>
        Não foi possível carregar as pendências. Sem elas, a contagem não pode ser validada.
        <template #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="pendings.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>
      <ReviewBanners :pendings="totalPendings" :resolved="resolved" :warnings="warnings.length" @pendings="pendingsOpen = true" @warnings="warningsOpen = true" />
      <ClosingMissingBlock :items="missingAtClosing" />
      <BaseAlert v-if="allExcluded" data-part="all-excluded" tone="danger" :icon="Ban" live>
        Todos os itens foram excluídos. Cancele a contagem; ela não pode ser validada.
        <template #actions>
          <BaseButton variant="secondary" size="sm" @click="cancelOpen = true">Cancelar contagem</BaseButton>
        </template>
      </BaseAlert>

      <ResultSummaryCards :summary="summary.data.value ?? null" :loading="summary.isPending.value" />
      <BaseAlert v-if="noDivergence && !hasActiveFilters" data-part="no-divergence" tone="success" :icon="CircleCheck" title="Nenhuma divergência">
        Todos os {{ summary.data.value!.items_counted }} itens conferidos bateram com o saldo de referência. Acuracidade de 100%.
      </BaseAlert>

      <section aria-label="Itens do resultado" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <h2 class="sr-only">Itens do resultado</h2>
        <ReviewTableInsights
          v-if="summary.data.value"
          review
          :not-found="notFoundCounts"
          :labels-missing="summary.data.value.labels_missing"
          :items-without-difference="summary.data.value.items_without_difference"
          :items-counted="summary.data.value.items_counted"
        />
        <ResultFilters
          v-model:search-text="searchText"
          :filters="filters"
          :groups="execution.groups"
          is-admin
          class="border-b border-divider bg-surface-muted/40 p-5"
          @change="setFilter"
          @clear="clear"
        />
        <ResultTable
          :execution-id="executionId"
          :items="page?.data ?? []"
          review
          :alerts-of="alertsOf"
          :can-exclude="(summary.data.value?.items_counted ?? 0) > 1"
          :expected-of="expectedOf"
          :loading="result.isPending.value || result.isPlaceholderData.value"
          :has-filters="hasActiveFilters"
          :recount-marked="(item: ResultItem) => state.recountMarked(item.id)"
          @recount="(item: ResultItem) => toggleRecount(item.id)"
          @rounds="openRounds"
          @exclude="openExclude"
          @clear-filters="clear"
        />
        <BaseTableFooter
          v-if="page && page.data.length > 0"
          :page="filters.page"
          :page-size="PAGE_SIZE"
          :count="page.data.length"
          :total="page.meta.total_items"
          :noun="(n: number) => (n === 1 ? 'item' : 'itens')"
          class="border-t border-divider"
          @update:page="setPage"
        />
      </section>

      <ExcludedItemsBlock :items="excluded.data.value ?? []" />
      <EventTimeline
        :events="events.data.value?.data ?? []"
        :origin="executionOriginText(execution)"
        :now="now"
        :loading="events.isPending.value"
        :error="events.isError.value"
        @retry="events.refetch()"
      />

      <!-- "Validar e baixar" closes the screen: a bar fixed at the foot (pending item 4) -->
      <div
        data-part="primary-action"
        class="sticky bottom-0 z-10 -mx-4 flex flex-wrap items-center justify-between gap-3 border-t border-border bg-surface/95 px-4 py-3 backdrop-blur sm:-mx-6 sm:px-6 lg:-mx-8 lg:px-8"
      >
        <p data-part="validate-hint" class="text-sm text-text-muted">{{ validateHint }}</p>
        <BaseButton v-if="marked.length > 0" data-part="request-recount" :leading-icon="RefreshCw" class="w-full sm:w-auto" @click="openRecountBatch">
          Pedir recontagem ({{ marked.length }})
        </BaseButton>
        <BaseButton v-else :leading-icon="CircleCheck" :disabled="validateBlocked" class="w-full sm:w-auto" @click="openValidate">Validar e baixar</BaseButton>
      </div>

      <PendingsDrawer
        v-model:open="pendingsOpen"
        :pendings="required"
        :unread-labels="unreadLabels"
        :discarded-labels="discardedLabels"
        :result-of="resultOf"
        :resolution-of="state.resolutionOf"
        :label-resolution-of="state.resolutionOfLabel"
        :recount-marked="state.recountMarked"
        @recount="recountPending"
        @recount-item="recountItem"
        @unmark-recount="state.unmarkRecount"
        @entry="enterSurplus"
        @kept="keepSurplus"
        @pot="openPot"
        @reverse="openReversal"
        @justify="openJustify"
        @undo="state.undo"
        @discard="discardLabel"
        @unread="leaveLabel"
        @undo-label="state.undoLabel"
      />
      <WarningsDrawer v-if="cutAt" v-model:open="warningsOpen" :warnings="warnings" :cut-at="cutAt" :unit-of="unitOf" />
      <FoundLabelDialog
        v-if="reversalTarget"
        v-model:open="reversalOpen"
        :pending="reversalTarget"
        :unit="unitOf(reversalTarget.item.id)"
        @confirm="confirmReversal"
      />
      <IrregularPotDialog
        v-if="potTarget"
        v-model:open="potOpen"
        :pending="potTarget"
        :unit="unitOf(potTarget.item.id)"
        :weight="potWeight"
        @accept="acceptPot"
        @recount="recountPot"
      />
      <UsedLabelJustifyDialog
        v-if="justifyTarget"
        v-model:open="justifyOpen"
        :title="`${justifyTarget.label?.label ?? 'Porção'} já foi usada`"
        :subtitle="`${justifyTarget.item.name} · ${justifyTarget.label?.lot_code ?? ''}`"
        @confirm="confirmJustify"
      />
      <ExcludeItemDialog v-if="target" v-model:open="excludeOpen" :item="target" :pending="excludeAction.pending.value" :error="excludeAction.error.value" @confirm="exclude" />
      <RecountBatchDialog
        v-model:open="recountBatchOpen"
        :items="marked"
        :current="execution.responsible"
        :responsibles="responsibles.data.value ?? []"
        :pending="recountAction.batch.pending.value"
        :error="recountAction.batch.error.value"
        @confirm="recountBatch"
        @remove="state.unmarkRecount"
      />
      <RoundsDrawer v-model:open="roundsOpen" :execution-id="executionId" :item="target" />
      <ValidateDialog
        v-if="summary.data.value"
        v-model:open="validateOpen"
        :execution="execution"
        :summary="summary.data.value"
        :cut-at="cutAt"
        :unresolved="unresolved"
        :classified="classifiedText"
        :pending="validateAction.pending.value"
        :error="validateAction.error.value"
        :refused-names="validateAction.refusedNames.value"
        :new-pendings="validateAction.newPendings.value"
        :purchases-error="validateAction.purchasesError.value"
        :reversals="reversals"
        :password-error="validateAction.passwordError.value"
        @confirm="validate"
        @pendings="showPendings"
      />
      <AssignDialog
        v-if="auth.user"
        v-model:open="assignOpen"
        :execution="execution"
        :responsibles="responsibles.data.value ?? []"
        :self-id="auth.user.id"
        :pending="assigning.pending.value"
        :error="assigning.error.value"
        @confirm="assign"
      />
      <CancelExecutionDialog v-model:open="cancelOpen" :execution="execution" :pending="cancelling.pending.value" @confirm="cancel" />
    </template>
  </section>
</template>
