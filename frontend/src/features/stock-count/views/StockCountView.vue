<script setup lang="ts">
import { ChartColumn, Clock, Plus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseDropdownMenu, BaseDropdownMenuItem, BaseTableFooter } from '@/shared/components'

import AssignDialog from '../components/AssignDialog.vue'
import CancelExecutionDialog from '../components/CancelExecutionDialog.vue'
import ExecutionsFilters from '../components/ExecutionsFilters.vue'
import ExecutionsTable from '../components/ExecutionsTable.vue'
import OverviewStatCards from '../components/OverviewStatCards.vue'
import ReverseCountDialog from '../components/ReverseCountDialog.vue'
import { useAssignExecution } from '../composables/useAssignExecution'
import { useCancelExecution } from '../composables/useCancelExecution'
import { useExecutions } from '../composables/useExecutions'
import { useOverview } from '../composables/useOverview'
import { useOverviewFilters } from '../composables/useOverviewFilters'
import { useResponsibles } from '../composables/useResponsibles'
import { useReverseExecution } from '../composables/useReverseExecution'
import { usePhone } from '../composables/useScreen'
import { NEW_COUNT_ROUTE_NAME, CMV_ROUTE_NAME, PAGE_SIZE, RESULT_ROUTE_NAME } from '../constants'
import type { ReverseCountBody } from '../schemas/review-actions.schema'
import { stockCountService } from '../service'
import type { ExecutionListEntry, ExecutionsQuery } from '../types'
import { cycleNoticeText, executionTitle, periodDays } from '../utils'

const router = useRouter()
const auth = useAuthStore()
const isAdmin = computed(() => auth.hasRole('admin'))
// "Hoje" and the period are read against the moment the page opened
const now = new Date()

const { filters, searchText, hasActiveFilters, applySearch, setFilters, setPage, clear } = useOverviewFilters()

const overview = useOverview()
// The cycle notice of the overview (Stock-Count 32 §10.1): the last complete count, without a CMV estimate
const cycleNotice = computed(() => (overview.data.value ? cycleNoticeText(overview.data.value.last_complete_count_at, overview.data.value.today) : null))
// Only the admin reads the responsibles: the stockist has no such filter (D8)
const responsibles = useResponsibles(isAdmin)
const responsibleOptions = computed(() => (isAdmin.value ? (responsibles.data.value ?? []) : null))

const executionsQuery = computed<ExecutionsQuery>(() => {
  const { period, ...rest } = filters.value
  return { ...rest, ...periodDays(period, now) }
})
const executions = useExecutions(executionsQuery)

const loadError = computed(() => executions.isError.value)
const firstLoad = computed(() => executions.isPending.value)
const page = computed(() => executions.data.value)

// The page asked is past the end (an old link): the last one
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

function retry(): void {
  void executions.refetch()
  if (overview.isError.value) void overview.refetch()
}

// Each button only once its screen exists (D4); the new count is the only way to open one (decision 187)
const showNewCount = computed(() => router.hasRoute(NEW_COUNT_ROUTE_NAME))
// The period CMV is money: admin only (Stock-Count 24 D1)
const showCmv = computed(() => isAdmin.value && router.hasRoute(CMV_ROUTE_NAME))
// On phones the header buttons turn into a "+" with a menu (frame 13)
const phone = usePhone()

const notice = ref<string | null>(null)

// The menu of a completed count (F13; Stock-Count 20 D4): the reversal here, the correction on its result
const reverseTarget = ref<ExecutionListEntry | null>(null)
const reverseOpen = ref(false)
const reversing = useReverseExecution()
function openReverse(execution: ExecutionListEntry): void {
  reversing.reset()
  reverseTarget.value = execution
  reverseOpen.value = true
}
async function reverse(body: ReverseCountBody): Promise<void> {
  const execution = reverseTarget.value
  if (!execution || !(await reversing.reverse(execution.id, body))) return
  reverseOpen.value = false
  // F12: the lines undone come with the event of the reversal
  const events = await stockCountService.listExecutionEvents(execution.id).catch(() => null)
  const lines = events?.data.find((event) => event.event_type === 'reversed')?.details?.lines
  notice.value = typeof lines === 'number' ? `Contagem estornada. ${lines} ${lines === 1 ? 'linha desfeita' : 'linhas desfeitas'}.` : 'Contagem estornada.'
}
// Assign and cancel straight from the row of an open count (no need to enter it)
const assignTarget = ref<ExecutionListEntry | null>(null)
const assignOpen = ref(false)
const assigning = useAssignExecution()
function openAssign(execution: ExecutionListEntry): void {
  assignTarget.value = execution
  assignOpen.value = true
}
async function assign(responsibleId: string): Promise<void> {
  const execution = assignTarget.value
  if (!execution) return
  const result = await assigning.assign(execution.id, responsibleId)
  if (!result) return
  assignOpen.value = false
  notice.value = result
}
const cancelExecutionTarget = ref<ExecutionListEntry | null>(null)
const cancelExecutionOpen = ref(false)
const cancellingExecution = useCancelExecution({ redirect: false })
function openCancelExecution(execution: ExecutionListEntry): void {
  cancelExecutionTarget.value = execution
  cancelExecutionOpen.value = true
}
async function cancelExecution(reason: string): Promise<void> {
  const execution = cancelExecutionTarget.value
  if (!execution) return
  // A refusal goes to the alert at the top, with the list read again
  const done = await cancellingExecution.cancel(execution.id, reason)
  cancelExecutionOpen.value = false
  if (done) notice.value = 'Contagem cancelada.'
}
function correct(execution: ExecutionListEntry): void {
  if (router.hasRoute(RESULT_ROUTE_NAME)) void router.push({ name: RESULT_ROUTE_NAME, params: { executionId: execution.id }, state: { action: 'correct' } })
}
</script>

<template>
  <section aria-labelledby="stock-count-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-center justify-between gap-4 max-sm:flex-nowrap max-sm:items-start">
      <div class="min-w-0">
        <h1 id="stock-count-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Visão Geral de Contagem</h1>
        <p class="mt-1 text-sm text-text-muted">Acompanhe as contagens e valide os resultados.</p>
      </div>
      <BaseDropdownMenu v-if="phone && (showNewCount || showCmv)" align="end" width="md">
        <template #trigger>
          <BaseButton :leading-icon="Plus" data-part="header-menu" aria-label="Ações da contagem" />
        </template>
        <BaseDropdownMenuItem v-if="showCmv" :icon="ChartColumn" :to="{ name: CMV_ROUTE_NAME }">CMV por período</BaseDropdownMenuItem>
        <BaseDropdownMenuItem v-if="showNewCount" :icon="Plus" :to="{ name: NEW_COUNT_ROUTE_NAME }">Nova contagem</BaseDropdownMenuItem>
      </BaseDropdownMenu>
      <div v-else-if="showNewCount || showCmv" data-part="header-actions" class="flex w-full flex-wrap gap-3 sm:w-auto">
        <BaseButton v-if="showCmv" data-part="period-cmv" variant="secondary" :leading-icon="ChartColumn" class="w-full sm:w-auto" @click="router.push({ name: CMV_ROUTE_NAME })">
          CMV por período
        </BaseButton>
        <BaseButton v-if="showNewCount" :leading-icon="Plus" class="w-full sm:w-auto" @click="router.push({ name: NEW_COUNT_ROUTE_NAME })">
          Nova contagem
        </BaseButton>
      </div>
    </header>

    <BaseAlert v-if="notice" floating tone="success" live>{{ notice }}</BaseAlert>
    <BaseAlert v-if="cancellingExecution.error.value && !cancelExecutionOpen" tone="danger" live>{{ cancellingExecution.error.value }}</BaseAlert>

    <BaseAlert v-if="cycleNotice" data-part="cycle-notice" tone="warning" :icon="Clock">
      <span class="font-semibold">{{ cycleNotice.title }}</span>
      <span class="block">{{ cycleNotice.text }}</span>
      <template #actions>
        <BaseButton variant="secondary" size="sm" @click="router.push({ name: CMV_ROUTE_NAME })">Ver CMV</BaseButton>
      </template>
    </BaseAlert>

    <OverviewStatCards :overview="overview.data.value ?? null" :loading="overview.isPending.value" :error="overview.isError.value" />

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 class="sr-only">Contagens</h2>
      <ExecutionsFilters
        v-model:search-text="searchText"
        :filters="filters"
        :responsibles="responsibleOptions"
        :disabled="firstLoad"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @change="setFilters"
        @clear="clear"
      />
      <ExecutionsTable
        :executions="loadError ? [] : (executions.data.value?.data ?? [])"
        :now="now"
        :loading="firstLoad"
        :busy="executions.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        @retry="retry"
        @clear-filters="clear"
        @correct="correct"
        @reverse="openReverse"
        @assign="openAssign"
        @cancel="openCancelExecution"
      />
      <BaseTableFooter
        v-if="page && !loadError && page.data.length > 0"
        :page="page.meta.page"
        :page-size="page.meta.page_size || PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="(n: number) => (n === 1 ? 'contagem' : 'contagens')"
        @update:page="setPage"
      />
    </div>

    <AssignDialog
      v-if="isAdmin && auth.user && assignTarget"
      v-model:open="assignOpen"
      :execution="assignTarget"
      :responsibles="responsibles.data.value ?? []"
      :self-id="auth.user.id"
      :pending="assigning.pending.value"
      :error="assigning.error.value"
      @confirm="assign"
    />
    <CancelExecutionDialog
      v-if="cancelExecutionTarget"
      v-model:open="cancelExecutionOpen"
      :execution="cancelExecutionTarget"
      :pending="cancellingExecution.pending.value"
      @confirm="cancelExecution"
    />
    <ReverseCountDialog
      v-if="reverseTarget"
      v-model:open="reverseOpen"
      :execution="reverseTarget"
      :name="executionTitle(reverseTarget)"
      :pending="reversing.pending.value"
      :error="reversing.error.value"
      :password-error="reversing.passwordError.value"
      :refusal="reversing.refusal.value"
      @confirm="reverse"
    />
  </section>
</template>
