<script setup lang="ts">
import { ArrowLeft, RefreshCw, SearchX, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton, BaseTableFooter } from '@/shared/components'

import CorrectedNotice from '../components/CorrectedNotice.vue'
import CorrectionDialog from '../components/CorrectionDialog.vue'
import EventTimeline from '../components/EventTimeline.vue'
import ExcludedItemsBlock from '../components/ExcludedItemsBlock.vue'
import ExecutionHeaderCard from '../components/ExecutionHeaderCard.vue'
import ReadOnlySummaryCards from '../components/ReadOnlySummaryCards.vue'
import ResultFilters from '../components/ResultFilters.vue'
import ResultHeader from '../components/ResultHeader.vue'
import ResultSummaryCards from '../components/ResultSummaryCards.vue'
import ResultTable from '../components/ResultTable.vue'
import SalesStatusNotice from '../components/SalesStatusNotice.vue'
import { useAdjustStock } from '../composables/useAdjustStock'
import { useCreateCorrection } from '../composables/useCreateCorrection'
import { useExcludedItems } from '../composables/useExcludedItems'
import { useExecution } from '../composables/useExecution'
import { useExecutionEvents } from '../composables/useExecutionEvents'
import { useResponsibles } from '../composables/useResponsibles'
import { useResult, useResultFilters, useResultItems } from '../composables/useResult'
import { useResultSummary } from '../composables/useResultSummary'
import { useSalesStatus } from '../composables/useSalesStatus'
import { usePhone } from '../composables/useScreen'
import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, PAGE_SIZE, REVIEW_ROUTE_NAME } from '../constants'
import type { Modality } from '../types'
import { executionOriginText } from '../utils'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const phone = usePhone()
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
const sales = useSalesStatus(computed(() => available.value && isAdmin.value))

// The notice of the screen that sent here ("Contagem validada."), read once
const initialNotice = router.options.history.state?.notice
const notice = ref<string | null>(typeof initialNotice === 'string' ? initialNotice : null)
if (notice.value) router.options.history.replace(route.fullPath, { ...router.options.history.state, notice: null })

const notFound = computed(() => detail.isError.value && toApiError(detail.error.value).code === 'EXECUTION_NOT_FOUND')
const notAvailable = computed(
  () =>
    (execution.value !== null && !available.value && !(status.value === 'awaiting_validation' && isAdmin.value)) ||
    [result.error.value, summary.error.value].some((error) => error && toApiError(error).code === 'RESULT_NOT_AVAILABLE'),
)
const loadFailed = computed(() => !notAvailable.value && !notFound.value && (detail.isError.value || result.isError.value || summary.isError.value))
const isResponsible = computed(() => execution.value?.responsible.id === auth.user?.id)
const completed = computed(() => status.value === 'completed')
const noDivergence = computed(() => summary.data.value !== undefined && summary.data.value.items_counted > 0 && summary.data.value.items_with_difference === 0)

// --- the correction (admin) ---------------------------------------------------------------------
const correctOpen = ref(false)
const allItems = useResultItems(executionId, 'all', correctOpen)
const responsibles = useResponsibles(isAdmin)
const correcting = useCreateCorrection()
async function correct(values: { itemIds: string[]; responsibleId: string | null; modality: Modality; instructions: string }): Promise<void> {
  if (await correcting.create(executionId.value, values)) correctOpen.value = false
}

const page = computed(() => result.data.value)

// --- "Ajustar estoque": the movements panel on this screen (Stock-Count 14 §6.3) -------------------
const adjusting = useAdjustStock()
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
        description="O resultado só aparece depois que a contagem é enviada. Termine as medições e envie a contagem. O resultado fica disponível logo em seguida."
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
      <ResultHeader :execution="execution" :is-admin="isAdmin" :is-responsible="isResponsible" @correct="correctOpen = true" />
      <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="adjusting.notice.value" data-part="adjust-notice" tone="success" live>{{ adjusting.notice.value }}</BaseAlert>
      <ExecutionHeaderCard :execution="execution" :now="now" sent />
      <CorrectedNotice v-if="execution.corrected_by" :corrected-by="execution.corrected_by" />
      <SalesStatusNotice
        v-if="isAdmin"
        :status="sales.isError.value ? null : (sales.data.value ?? null)"
        :started-at="execution.started_at"
        can-post
      />

      <ResultSummaryCards v-if="isAdmin" :summary="summary.data.value ?? null" :loading="summary.isPending.value" />
      <ReadOnlySummaryCards v-else :summary="summary.data.value ?? null" :loading="summary.isPending.value" />
      <BaseAlert v-if="noDivergence && !hasActiveFilters" data-part="no-divergence" tone="success" title="Nenhuma divergência">
        Todos os {{ summary.data.value!.items_counted }} itens conferidos bateram com o saldo de referência. Acuracidade de 100%.
      </BaseAlert>

      <section aria-label="Itens do resultado" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <h2 class="sr-only">Itens do resultado</h2>
        <ResultFilters
          v-model:search-text="searchText"
          :filters="filters"
          :groups="execution.groups"
          :is-admin="isAdmin"
          class="border-b border-divider bg-surface-muted/40 p-5"
          @change="setFilter"
          @clear="clear"
        />
        <ResultTable
          :execution-id="executionId"
          :items="page?.data ?? []"
          :show-cause="isAdmin"
          :adjust-code="completed ? execution.code : null"
          :loading="result.isPending.value || result.isPlaceholderData.value"
          :has-filters="hasActiveFilters"
          @adjust="(item) => execution && adjusting.adjust(item, execution.code)"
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
          <p v-else-if="completed" data-part="adjust-note" class="px-5 py-3 text-xs text-text-muted">
            <!-- Phones show "Ajustar estoque" as a button on each card, not three dots (Stock-Count 13) -->
            {{ phone ? '"Ajustar estoque" abre a Nova Movimentação aqui mesmo, já preenchida.' : 'Os três pontos abrem a Nova Movimentação aqui mesmo, já preenchida.' }}
            A contagem nunca altera o saldo sozinha.
          </p>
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
