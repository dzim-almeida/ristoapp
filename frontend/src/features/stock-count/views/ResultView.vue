<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { ArrowLeft, RefreshCw, SearchX, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton, BaseTableFooter } from '@/shared/components'

import CardsSummary from '../components/CardsSummary.vue'
import CorrectedNotice from '../components/CorrectedNotice.vue'
import CorrectionDialog from '../components/CorrectionDialog.vue'
import EventTimeline from '../components/EventTimeline.vue'
import ExcludedItemsBlock from '../components/ExcludedItemsBlock.vue'
import ItemLabelsDrawer from '../components/ItemLabelsDrawer.vue'
import LateCountDialog from '../components/LateCountDialog.vue'
import ReadOnlySummaryCards from '../components/ReadOnlySummaryCards.vue'
import ResultFilters from '../components/ResultFilters.vue'
import ResultHeader from '../components/ResultHeader.vue'
import ResultSummaryCards from '../components/ResultSummaryCards.vue'
import ResultTable from '../components/ResultTable.vue'
import ReversedNotice from '../components/ReversedNotice.vue'
import ReverseCountDialog from '../components/ReverseCountDialog.vue'
import ReviewHeaderCards from '../components/ReviewHeaderCards.vue'
import ReviewTableInsights from '../components/ReviewTableInsights.vue'
import RoundsDrawer from '../components/RoundsDrawer.vue'
import SalesDayCard from '../components/SalesDayCard.vue'
import SalesDayDialog from '../components/SalesDayDialog.vue'
import { useCreateCorrection } from '../composables/useCreateCorrection'
import { useCreateLateCount } from '../composables/useCreateLateCount'
import { useExcludedItems } from '../composables/useExcludedItems'
import { useExecution } from '../composables/useExecution'
import { useExecutionEvents } from '../composables/useExecutionEvents'
import { useResponsibles } from '../composables/useResponsibles'
import { useResult, useResultFilters, useResultItems } from '../composables/useResult'
import { useResultSummary } from '../composables/useResultSummary'
import { useReverseExecution } from '../composables/useReverseExecution'
import { useSetSalesDay } from '../composables/useSetSalesDay'
import { EXECUTION_ROUTE_NAME, MOVEMENTS_ROUTE_NAME, OVERVIEW_ROUTE_NAME, PAGE_SIZE, REVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import type { LateCountFormValues } from '../schemas/late-count-form.schema'
import type { ReverseCountBody } from '../schemas/review-actions.schema'
import { stockCountService } from '../service'
import type { Modality, ResultItem } from '../types'
import { executionTitle, hasCards, labelTotals, pendingReprintLots } from '../utils'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const isAdmin = computed(() => auth.hasRole('admin'))
const now = new Date()

const executionId = computed(() => (typeof route.params.executionId === 'string' ? route.params.executionId : ''))
const detail = useExecution(computed(() => executionId.value || null))
const execution = computed(() => detail.data.value ?? null)
const status = computed(() => execution.value?.status ?? null)

// The admin reviews a submitted count before its result (§5)
watch(
  status,
  (current) => {
    if (current === 'awaiting_validation' && isAdmin.value && router.hasRoute(REVIEW_ROUTE_NAME)) {
      void router.replace({ name: REVIEW_ROUTE_NAME, params: { executionId: executionId.value } })
    }
  },
  { immediate: true },
)
/** The result exists from the submission on (Stock-Count 06 D1). */
const available = computed(
  () =>
    status.value === 'completed' ||
    (status.value === 'awaiting_validation' && !isAdmin.value) ||
    (status.value === 'cancelled' && Boolean(execution.value?.submitted_at)),
)

const { filters, searchText, hasActiveFilters, setFilter, setPage, clear } = useResultFilters()
const result = useResult(executionId, filters, available)
const summary = useResultSummary(executionId, available)
const excluded = useExcludedItems(executionId, available)
const events = useExecutionEvents(executionId, available)

// The notice of the screen that sent here ("Contagem validada. O estoque foi baixado.") and the action the
// list asked ("Contagem corretiva", F13), read once
const initialNotice = router.options.history.state?.notice
const initialAction = router.options.history.state?.action
const notice = ref<string | null>(typeof initialNotice === 'string' ? initialNotice : null)
if (notice.value || initialAction) router.options.history.replace(route.fullPath, { ...router.options.history.state, notice: null, action: null })

const notFound = computed(() => detail.isError.value && toApiError(detail.error.value).code === 'EXECUTION_NOT_FOUND')
const notAvailable = computed(
  () =>
    (execution.value !== null && !available.value && !(status.value === 'awaiting_validation' && isAdmin.value)) ||
    [result.error.value, summary.error.value].some((error) => error && toApiError(error).code === 'RESULT_NOT_AVAILABLE'),
)
const loadFailed = computed(() => !notAvailable.value && !notFound.value && (detail.isError.value || result.isError.value || summary.isError.value))
const isResponsible = computed(() => execution.value?.responsible.id === auth.user?.id)
const completed = computed(() => status.value === 'completed')
// A count divided by responsible: the cards come above the table, which filters by card (Stock-Count 58)
const byCard = computed(() => execution.value !== null && hasCards(execution.value))
const reversed = computed(() => completed.value && Boolean(execution.value?.reversed_at))
// The labels read in the whole count, for the composition card (Stock-Count 19)
const countItems = useQuery({
  queryKey: computed(() => stockCountKeys.allItems(executionId.value)),
  queryFn: () => stockCountService.listAllExecutionItems(executionId.value),
  enabled: available,
})
const labels = computed(() => (countItems.data.value ? labelTotals(countItems.data.value).total.labels : null))
// Stock-Count 32 Revisão 14 (§10.4): the lots whose new label waits for its print, read again with the trail
const reprintLots = computed(() => pendingReprintLots(events.data.value?.data ?? []))
const noDivergence = computed(() => summary.data.value !== undefined && summary.data.value.items_counted > 0 && summary.data.value.items_with_difference === 0)

// --- the correction (admin) ---------------------------------------------------------------------
const correctOpen = ref(initialAction === 'correct')
const allItems = useResultItems(executionId, 'all', correctOpen)
const responsibles = useResponsibles(isAdmin)
const correcting = useCreateCorrection()
async function correct(values: { name: string; itemIds: string[]; responsibleId: string | null; modality: Modality; instructions: string }): Promise<void> {
  if (await correcting.create(executionId.value, values)) correctOpen.value = false
}

const page = computed(() => result.data.value)

// --- the late count of a closing (admin, Stock-Count 32 §10.4) -----------------------------------
// Items the closing left unmeasured, once it is validated; null for the other counts
const missingAtClosing = computed(() => execution.value?.closing_missing_items ?? null)
const lateOpen = ref(false)
const lateCounting = useCreateLateCount()
async function createLate(values: LateCountFormValues): Promise<void> {
  if (await lateCounting.create(executionId.value, values)) lateOpen.value = false
}

// --- the last day of sales of a closing (admin, Stock-Count 61 §8.3) ----------------------------------
// The API sends it only for a closing and while the sales are read; a reason of the CMV % leads here
const salesDay = computed(() => (isAdmin.value ? (execution.value?.sales_day ?? null) : null))
const salesDayOpen = ref(initialAction === 'sales-day')
const settingSalesDay = useSetSalesDay()
watch(salesDayOpen, (isOpen) => {
  if (isOpen) settingSalesDay.reset()
})
async function saveSalesDay(day: string): Promise<void> {
  const saved = await settingSalesDay.save(executionId.value, day)
  if (!saved) return
  notice.value = saved
  salesDayOpen.value = false
}

// --- the reversal (admin, Stock-Count 20 §9.3) --------------------------------------------------------
const reverseOpen = ref(initialAction === 'reverse')
const reversing = useReverseExecution()
const eventsOf = (type: string) => (events.data.value?.data ?? []).find((event) => event.event_type === type)
/** The lines the validation wrote: the warning of F08. */
const validatedLines = computed(() => {
  const lines = eventsOf('validated')?.details?.lines
  return typeof lines === 'number' ? lines : null
})
const justReversed = ref(false)
watch(reverseOpen, (isOpen) => {
  if (isOpen) reversing.reset()
})
async function reverse(body: ReverseCountBody): Promise<void> {
  if (await reversing.reverse(executionId.value, body)) {
    justReversed.value = true
    reverseOpen.value = false
  }
}
// F12: the notice waits for the trail read again, which carries the lines undone
const reversedNotice = computed(() => {
  if (!justReversed.value) return null
  const lines = eventsOf('reversed')?.details?.lines
  // F11: the red band below already says "Contagem estornada"; this one tells only the lines
  return typeof lines === 'number' ? `${lines} ${lines === 1 ? 'linha do estoque desfeita' : 'linhas do estoque desfeitas'}.` : null
})

// --- the menu of an item (F13): rounds, movements and labels ----------------------------------------
const target = ref<ResultItem | null>(null)
const roundsOpen = ref(false)
const labelsOpen = ref(false)
function openRounds(item: ResultItem): void {
  target.value = item
  roundsOpen.value = true
}
function openLabels(item: ResultItem): void {
  target.value = item
  labelsOpen.value = true
}
function openMovements(item: ResultItem): void {
  if (router.hasRoute(MOVEMENTS_ROUTE_NAME)) void router.push({ name: MOVEMENTS_ROUTE_NAME, query: { busca: item.item.name } })
}
</script>

<template>
  <section aria-labelledby="result-title" class="flex flex-col gap-6">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <template v-if="notFound">
      <h1 id="result-title" class="sr-only">Resultado</h1>
      <BaseEmptyState title="Contagem não encontrada" description="Ela pode ter sido removida ou não pertence a esta empresa." :icon="SearchX">
        <template #actions>
          <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Voltar para Contagem</BaseButton>
        </template>
      </BaseEmptyState>
    </template>

    <div v-else-if="notAvailable" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="result-title" class="sr-only">Resultado</h1>
      <BaseEmptyState
        title="Resultado ainda não disponível"
        description="O resultado só aparece depois que a contagem é finalizada. Os responsáveis enviam os cartões e o administrador finaliza a contagem."
        :icon="TriangleAlert"
      >
        <template #actions>
          <BaseButton variant="secondary" @click="router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId } })">Voltar ao progresso</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="loadFailed" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="result-title" class="sr-only">Resultado</h1>
      <BaseEmptyState title="Não foi possível carregar o resultado" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="detail.refetch(), result.refetch(), summary.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="!execution || !available" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="result-title" class="sr-only">Resultado</h1>
      <BaseSkeleton width="w-80" height="h-8" />
      <BaseSkeleton width="w-full" height="h-24" />
      <div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <BaseSkeleton v-for="n in 4" :key="n" width="w-full" height="h-28" />
      </div>
      <BaseSkeleton width="w-full" height="h-72" />
    </div>

    <template v-else>
      <ResultHeader :execution="execution" :is-admin="isAdmin" :is-responsible="isResponsible" @correct="correctOpen = true" @reverse="reverseOpen = true" />
      <BaseAlert v-if="reversedNotice" floating data-part="reversed-success" tone="success" live>{{ reversedNotice }}</BaseAlert>
      <BaseAlert v-else-if="notice" floating tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-for="lot in reprintLots" :key="lot" data-part="label-reprint" tone="warning">Imprima a nova etiqueta do lote {{ lot }}</BaseAlert>
      <ReversedNotice v-if="reversed" :reason="execution.reversal_reason" />
      <BaseAlert
        v-if="missingAtClosing !== null"
        data-part="closing-status"
        :tone="missingAtClosing === 0 ? 'success' : 'warning'"
        :title="missingAtClosing === 0 ? 'Fechamento completo' : `Faltam ${missingAtClosing} ${missingAtClosing === 1 ? 'insumo' : 'insumos'} sem medição`"
        live
      >
        <template v-if="isAdmin && completed && !reversed && missingAtClosing > 0" #actions>
          <BaseButton variant="secondary" size="sm" @click="lateOpen = true">Contar os que faltaram</BaseButton>
        </template>
      </BaseAlert>
      <ReviewHeaderCards :execution="execution" :labels="labels" />
      <SalesDayCard v-if="salesDay" :sales-day="salesDay" @edit="salesDayOpen = true" />
      <CorrectedNotice v-if="execution.corrected_by" :corrected-by="execution.corrected_by" />

      <ResultSummaryCards v-if="isAdmin" :summary="summary.data.value ?? null" :loading="summary.isPending.value" />
      <ReadOnlySummaryCards v-else :summary="summary.data.value ?? null" :loading="summary.isPending.value" />
      <BaseAlert v-if="noDivergence && !hasActiveFilters" data-part="no-divergence" tone="success" title="Nenhuma divergência">
        Todos os {{ summary.data.value!.items_counted }} itens conferidos bateram com o saldo de referência. Acuracidade de 100%.
      </BaseAlert>

      <CardsSummary v-if="byCard" :cards="execution.groups" :now="now" :active-card-id="filters.groupId" @select="(cardId) => setFilter({ groupId: cardId })" />

      <section aria-label="Itens do resultado" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <h2 class="sr-only">Itens do resultado</h2>
        <ReviewTableInsights
          v-if="summary.data.value"
          :labels-missing="summary.data.value.labels_missing"
          :items-without-difference="summary.data.value.items_without_difference"
          :items-counted="summary.data.value.items_counted"
        />
        <ResultFilters
          v-model:search-text="searchText"
          :filters="filters"
          :groups="execution.groups"
          :by-card="byCard"
          :is-admin="isAdmin"
          class="border-b border-divider bg-surface-muted/40 p-5"
          @change="setFilter"
          @clear="clear"
        />
        <ResultTable
          :execution-id="executionId"
          :items="page?.data ?? []"
          :show-cause="isAdmin"
          :item-menu="isAdmin && completed"
          :loading="result.isPending.value || result.isPlaceholderData.value"
          :has-filters="hasActiveFilters"
          @rounds="openRounds"
          @movements="openMovements"
          @labels="openLabels"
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
          <p v-if="!isAdmin" data-part="read-only-note" class="px-5 py-3 text-xs text-text-muted">
            Somente leitura. Dúvidas sobre algum item? Fale com o administrador.
          </p>
        </div>
      </section>

      <ExcludedItemsBlock :items="excluded.data.value ?? []" />
      <EventTimeline
        :events="events.data.value?.data ?? []"
        :origin="executionTitle(execution)"
        :now="now"
        :loading="events.isPending.value"
        :error="events.isError.value"
        @retry="events.refetch()"
      />

      <SalesDayDialog
        v-if="salesDay"
        v-model:open="salesDayOpen"
        :sales-day="salesDay"
        :pending="settingSalesDay.pending.value"
        :error="settingSalesDay.error.value"
        :day-error="settingSalesDay.dayError.value"
        @confirm="saveSalesDay"
      />
      <RoundsDrawer v-model:open="roundsOpen" :execution-id="executionId" :item="target" />
      <ItemLabelsDrawer v-model:open="labelsOpen" :execution-id="executionId" :item="target" />
      <ReverseCountDialog
        v-if="isAdmin && completed && !reversed"
        v-model:open="reverseOpen"
        :execution="execution"
        :name="executionTitle(execution)"
        :lines="validatedLines"
        :pending="reversing.pending.value"
        :error="reversing.error.value"
        :password-error="reversing.passwordError.value"
        :refusal="reversing.refusal.value"
        @confirm="reverse"
      />
      <LateCountDialog
        v-if="isAdmin && auth.user && completed && missingAtClosing"
        v-model:open="lateOpen"
        :code="execution.code"
        :missing="missingAtClosing"
        :responsibles="responsibles.data.value ?? []"
        :self-id="auth.user.id"
        :pending="lateCounting.pending.value"
        :error="lateCounting.error.value"
        @confirm="createLate"
      />
      <CorrectionDialog
        v-if="isAdmin && auth.user && completed"
        v-model:open="correctOpen"
        :code="execution.code"
        :items="allItems.data.value ?? []"
        :responsibles="responsibles.data.value ?? []"
        :self-id="auth.user.id"
        :pending="correcting.pending.value || allItems.isPending.value"
        :error="correcting.error.value"
        @confirm="correct"
      />
    </template>
  </section>
</template>
