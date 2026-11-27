<script setup lang="ts">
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
import ExecutionHeaderCard from '../components/ExecutionHeaderCard.vue'
import ExecutionMenu from '../components/ExecutionMenu.vue'
import MovedItemsDrawer from '../components/MovedItemsDrawer.vue'
import MovedItemsNotice from '../components/MovedItemsNotice.vue'
import RecountDialog from '../components/RecountDialog.vue'
import ResultFilters from '../components/ResultFilters.vue'
import ResultSummaryCards from '../components/ResultSummaryCards.vue'
import ResultTable from '../components/ResultTable.vue'
import RoundsDrawer from '../components/RoundsDrawer.vue'
import SalesStatusNotice from '../components/SalesStatusNotice.vue'
import StatusBadge from '../components/StatusBadge.vue'
import ValidateDialog from '../components/ValidateDialog.vue'
import { useAssignExecution } from '../composables/useAssignExecution'
import { useCancelExecution } from '../composables/useCancelExecution'
import { useExcludedItems } from '../composables/useExcludedItems'
import { useExcludeItem } from '../composables/useExcludeItem'
import { useExecution } from '../composables/useExecution'
import { useExecutionEvents } from '../composables/useExecutionEvents'
import { useRequestRecount } from '../composables/useRequestRecount'
import { useResponsibles } from '../composables/useResponsibles'
import { useResult, useResultFilters, useResultItems } from '../composables/useResult'
import { useResultSummary } from '../composables/useResultSummary'
import { useReviewState } from '../composables/useReviewState'
import { useSalesStatus } from '../composables/useSalesStatus'
import { useValidateExecution } from '../composables/useValidateExecution'
import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, PAGE_SIZE, RESULT_ROUTE_NAME } from '../constants'
import { stockCountService } from '../service'
import type { ResultItem } from '../types'
import { executionOriginText } from '../utils'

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
const moved = useResultItems(executionId, 'moved', reading)
const sales = useSalesStatus(reading)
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

// --- moved items: each one accepted or recounted before the validation (D1) ------------------------
const movedItems = computed(() => moved.data.value ?? [])
const undecided = computed(() => movedItems.value.filter((item) => !state.isAccepted(item.id)).length)
const movedOpen = ref(false)
const movedFooter = computed(() => {
  const total = movedItems.value.length
  if (undecided.value === 0 || total === 0) return null
  const reviewed = total - undecided.value
  const counted = total === 1 ? `${reviewed} de 1 item movimentado revisado.` : `${reviewed} de ${total} itens movimentados revisados.`
  const rest = total === 1 ? 'Revise-o' : undecided.value === 1 ? 'Revise o outro' : 'Revise os outros'
  return `${counted} ${rest} para poder validar.`
})

// --- validation --------------------------------------------------------------------------------------
const allExcluded = computed(() => summary.data.value !== undefined && summary.data.value.items_counted === 0)
const noDivergence = computed(() => summary.data.value !== undefined && summary.data.value.items_counted > 0 && summary.data.value.items_with_difference === 0)
const validateBlocked = computed(
  () => undecided.value > 0 || allExcluded.value || (execution.value?.progress.pending ?? 0) > 0 || validateAction.pending.value || moved.isPending.value,
)
const validateOpen = ref(false)
async function validate(): Promise<void> {
  // D4: every divergent item goes with a cause, the ones of the other pages too
  let divergent: ResultItem[]
  try {
    const [shortages, surpluses] = await Promise.all([
      stockCountService.listAllResultItems(executionId.value, 'shortage'),
      stockCountService.listAllResultItems(executionId.value, 'surplus'),
    ])
    divergent = [...shortages, ...surpluses]
  } catch {
    validateAction.error.value = 'Não foi possível validar agora. Tente novamente.'
    return
  }
  await validateAction.validate(executionId.value, state.body(movedItems.value.map((item) => item.id), divergent))
}

// --- per item ------------------------------------------------------------------------------------------
const target = ref<ResultItem | null>(null)
const excludeOpen = ref(false)
const recountOpen = ref(false)
const roundsOpen = ref(false)
function openExclude(item: ResultItem): void {
  target.value = item
  excludeOpen.value = true
}
function openRecount(item: ResultItem): void {
  target.value = item
  movedOpen.value = false
  recountOpen.value = true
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
async function recount(reason: string, responsibleId: string | null, responsibleName: string): Promise<void> {
  if (!target.value) return
  const itemId = target.value.id
  // The new round starts again: its decisions go once the recount is accepted
  if (await leaveWith(() => recountAction.recount(executionId.value, itemId, reason, responsibleId, responsibleName))) state.forget(itemId)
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
const title = computed(() => (execution.value ? `${executionOriginText(execution.value)} · ${execution.value.code}` : ''))
const alert = computed(() => cancelling.error.value ?? (assignOpen.value ? null : assigning.error.value) ?? null)
</script>

<template>
  <section aria-labelledby="review-title" class="flex flex-col gap-6 pb-24 sm:pb-0">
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
            <StatusBadge kind="execution" :status="execution.status" />
          </div>
          <p class="mt-1 max-w-2xl text-sm text-text-muted">
            Confira a divergência de cada item, aceite ou peça recontagem e valide. Depois de validada, a contagem não muda mais.
          </p>
        </div>
        <div class="flex items-center gap-3">
          <ExecutionMenu :execution="execution" is-admin :is-responsible="false" @assign="assignOpen = true" @cancel="cancelOpen = true" />
          <!-- In the header from 640 px; fixed at the bottom on phones (frame 25) -->
          <div
            data-part="primary-action"
            class="fixed inset-x-0 bottom-0 z-10 flex flex-col gap-1 border-t border-border bg-surface/95 px-4 py-3 backdrop-blur sm:static sm:border-0 sm:bg-transparent sm:p-0 sm:backdrop-blur-none"
          >
            <BaseButton :leading-icon="CircleCheck" :disabled="validateBlocked" class="w-full sm:w-auto" @click="validateOpen = true">Validar contagem</BaseButton>
          </div>
        </div>
      </header>

      <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <ExecutionHeaderCard :execution="execution" :now="now" sent />
      <SalesStatusNotice :status="sales.isError.value ? null : (sales.data.value ?? null)" :started-at="execution.started_at" can-post />
      <MovedItemsNotice :total="movedItems.length" :decided="movedItems.length - undecided" @review="movedOpen = true" />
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
          :cause-of="(item) => state.causeOf(item.id, item.cause)"
          :is-accepted="state.isAccepted"
          :loading="result.isPending.value || result.isPlaceholderData.value"
          :has-filters="hasActiveFilters"
          @cause="(item, cause) => state.setCause(item.id, cause)"
          @recount="openRecount"
          @rounds="openRounds"
          @exclude="openExclude"
          @clear-filters="clear"
        />
        <div class="flex flex-wrap items-center justify-between gap-3 border-t border-divider">
          <BaseTableFooter
            v-if="page && page.data.length > 0"
            :page="filters.page"
            :page-size="PAGE_SIZE"
            :count="page.data.length"
            :total="page.meta.total_items"
            :noun="(n: number) => (n === 1 ? 'item' : 'itens')"
            class="flex-1"
            @update:page="setPage"
          />
          <p v-if="movedFooter" data-part="moved-footer" class="px-5 py-3 text-xs font-medium text-amber">{{ movedFooter }}</p>
        </div>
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

      <MovedItemsDrawer
        v-model:open="movedOpen"
        :items="movedItems"
        :is-accepted="state.isAccepted"
        :started-at="execution.started_at"
        :submitted-at="execution.submitted_at"
        @accept="(item) => state.accept(item.id)"
        @undo="(item) => state.undo(item.id)"
        @recount="openRecount"
      />
      <ExcludeItemDialog v-if="target" v-model:open="excludeOpen" :item="target" :pending="excludeAction.pending.value" :error="excludeAction.error.value" @confirm="exclude" />
      <RecountDialog
        v-if="target"
        v-model:open="recountOpen"
        :item="target"
        :current="execution.responsible"
        :responsibles="responsibles.data.value ?? []"
        :pending="recountAction.pending.value"
        :error="recountAction.error.value"
        @confirm="recount"
      />
      <RoundsDrawer v-model:open="roundsOpen" :execution-id="executionId" :item="target" />
      <ValidateDialog
        v-if="summary.data.value"
        v-model:open="validateOpen"
        :execution="execution"
        :summary="summary.data.value"
        :moved="movedItems.length"
        :accepted="movedItems.length - undecided"
        :pending="validateAction.pending.value"
        :error="validateAction.error.value"
        @confirm="validate"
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
