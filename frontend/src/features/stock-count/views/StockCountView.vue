<script setup lang="ts">
import { ChartColumn, Clock, ClipboardList, Plus, Tag } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseDropdownMenu, BaseDropdownMenuItem, BaseSegmentedControl, BaseTableFooter } from '@/shared/components'

import AssignDialog from '../components/AssignDialog.vue'
import CancelDayDialog from '../components/CancelDayDialog.vue'
import CancelExecutionDialog from '../components/CancelExecutionDialog.vue'
import ExecutionsFilters from '../components/ExecutionsFilters.vue'
import ExecutionsTable from '../components/ExecutionsTable.vue'
import OverviewStatCards from '../components/OverviewStatCards.vue'
import ReverseCountDialog from '../components/ReverseCountDialog.vue'
import RoutinesFilters from '../components/RoutinesFilters.vue'
import RoutinesTable from '../components/RoutinesTable.vue'
import { useAssignExecution } from '../composables/useAssignExecution'
import { useCancelDay } from '../composables/useCancelDay'
import { useCancelExecution } from '../composables/useCancelExecution'
import { useExecutions } from '../composables/useExecutions'
import { useGroupOptions } from '../composables/useGroupOptions'
import { useOverview } from '../composables/useOverview'
import { useOverviewFilters } from '../composables/useOverviewFilters'
import { useResponsibles } from '../composables/useResponsibles'
import { useReverseExecution } from '../composables/useReverseExecution'
import { useRoutines } from '../composables/useRoutines'
import { usePhone } from '../composables/useScreen'
import { useSetRoutineStatus } from '../composables/useSetRoutineStatus'
import { useTabTotals } from '../composables/useTabTotals'
import { AD_HOC_ROUTE_NAME, CMV_ROUTE_NAME, GROUPS_ROUTE_NAME, PAGE_SIZE, RESULT_ROUTE_NAME, ROUTINE_NEW_ROUTE_NAME } from '../constants'
import type { ReverseCountBody } from '../schemas/review-actions.schema'
import { stockCountService } from '../service'
import type { ExecutionListEntry, ExecutionsQuery, OverviewTab, RoutineListEntry } from '../types'
import { cycleNoticeText, executionOriginText, periodDays } from '../utils'

const router = useRouter()
const auth = useAuthStore()
const isAdmin = computed(() => auth.hasRole('admin'))
// "Hoje", the overdue line and the period are read against the moment the page opened
const now = new Date()

const { filters, searchText, hasActiveFilters, applySearch, setTab, setRoutines, setExecutions, setPage, clear } = useOverviewFilters()
const tab = computed(() => filters.value.tab)

const overview = useOverview()
// The cycle notice of the overview (Stock-Count 32 §10.1): the last complete count, without a CMV estimate
const cycleNotice = computed(() => (overview.data.value ? cycleNoticeText(overview.data.value.last_complete_count_at, overview.data.value.today) : null))
const totals = useTabTotals()
const groupOptions = useGroupOptions()
// Only the admin reads the responsibles: the stockist has no such filter (D8)
const responsibles = useResponsibles(isAdmin)
const responsibleOptions = computed(() => (isAdmin.value ? (responsibles.data.value ?? []) : null))

const routines = useRoutines(computed(() => filters.value.routines))
const executionsQuery = computed<ExecutionsQuery>(() => {
  const { period, ...rest } = filters.value.executions
  return { ...rest, ...periodDays(period, now) }
})
const executions = useExecutions(executionsQuery)

const list = computed(() =>
  tab.value === 'routines'
    ? { page: routines.page.value, query: routines.query, noun: (n: number) => (n === 1 ? 'rotina' : 'rotinas') }
    : { page: executions.data.value, query: executions, noun: (n: number) => (n === 1 ? 'contagem' : 'contagens') },
)
const currentPage = computed(() => (tab.value === 'routines' ? filters.value.routines.page : filters.value.executions.page))
const loadError = computed(() => list.value.query.isError.value)
const firstLoad = computed(() => list.value.query.isPending.value)

// The page asked is past the end (an old link): the last one
watch(
  () => list.value.page,
  (current) => {
    const totalPages = current?.meta.total_pages ?? 0
    if (totalPages > 0 && currentPage.value > totalPages) void setPage(totalPages)
  },
)

const tabOptions = computed(() => [
  // Contagens before Rotinas (Stock-Count 14 §6.5)
  { value: 'executions', label: totals.executions.value === null ? 'Contagens' : `Contagens ${totals.executions.value}` },
  { value: 'routines', label: totals.routines.value === null ? 'Rotinas' : `Rotinas ${totals.routines.value}` },
])

function retry(): void {
  void list.value.query.refetch()
  if (overview.isError.value) void overview.refetch()
}

// Each button only once its screen exists (D4); groups and routines are the admin's (decision 13)
const showGroups = computed(() => isAdmin.value && router.hasRoute(GROUPS_ROUTE_NAME))
const showAdHoc = computed(() => router.hasRoute(AD_HOC_ROUTE_NAME))
const showNewRoutine = computed(() => isAdmin.value && router.hasRoute(ROUTINE_NEW_ROUTE_NAME))
// The period CMV is money: admin only (Stock-Count 24 D1)
const showCmv = computed(() => isAdmin.value && router.hasRoute(CMV_ROUTE_NAME))
// On phones the header buttons turn into a "+" with a menu (frame 13)
const phone = usePhone()

// The menu of a routine row: pause, resume and cancel the day (Stock-Count 09 §12)
const status = useSetRoutineStatus()
const cancelling = useCancelDay()
const notice = ref<string | null>(null)
async function toggleStatus(routine: RoutineListEntry): Promise<void> {
  cancelling.error.value = null
  notice.value = await status.setStatus(routine, routine.status === 'paused' ? 'active' : 'paused')
}
const cancelTarget = ref<RoutineListEntry | null>(null)
const cancelOpen = computed({
  get: () => cancelTarget.value !== null,
  set: (open: boolean) => {
    if (!open) cancelTarget.value = null
  },
})
async function cancelDay(reason: string): Promise<void> {
  const routine = cancelTarget.value
  if (!routine?.startable_date) return
  status.error.value = null
  notice.value = await cancelling.cancel(routine.id, routine.startable_date, reason)
  cancelTarget.value = null
}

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
        <p data-part="module" class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <ClipboardList class="size-3.5" aria-hidden="true" />
          Módulo de auditoria e estoque
        </p>
        <h1 id="stock-count-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Visão Geral de Contagem</h1>
        <p class="mt-1 text-sm text-text-muted">Organize rotinas, acompanhe as contagens e valide os resultados.</p>
      </div>
      <BaseDropdownMenu v-if="phone && (showGroups || showAdHoc || showNewRoutine || showCmv)" align="end" width="md">
        <template #trigger>
          <BaseButton :leading-icon="Plus" data-part="header-menu" aria-label="Ações da contagem" />
        </template>
        <BaseDropdownMenuItem v-if="showCmv" :icon="ChartColumn" :to="{ name: CMV_ROUTE_NAME }">CMV por período</BaseDropdownMenuItem>
        <BaseDropdownMenuItem v-if="showGroups" :icon="Tag" :to="{ name: GROUPS_ROUTE_NAME }">Gerenciar grupos</BaseDropdownMenuItem>
        <BaseDropdownMenuItem v-if="showAdHoc" :icon="ClipboardList" :to="{ name: AD_HOC_ROUTE_NAME }">Nova contagem</BaseDropdownMenuItem>
        <BaseDropdownMenuItem v-if="showNewRoutine" :icon="Plus" :to="{ name: ROUTINE_NEW_ROUTE_NAME }">Nova rotina</BaseDropdownMenuItem>
      </BaseDropdownMenu>
      <div v-else-if="showGroups || showAdHoc || showNewRoutine || showCmv" data-part="header-actions" class="flex w-full flex-wrap gap-3 sm:w-auto">
        <BaseButton v-if="showCmv" data-part="period-cmv" variant="secondary" :leading-icon="ChartColumn" class="w-full sm:w-auto" @click="router.push({ name: CMV_ROUTE_NAME })">
          CMV por período
        </BaseButton>
        <BaseButton v-if="showGroups" variant="secondary" :leading-icon="Tag" class="w-full sm:w-auto" @click="router.push({ name: GROUPS_ROUTE_NAME })">
          Gerenciar grupos
        </BaseButton>
        <BaseButton v-if="showAdHoc" variant="secondary" :leading-icon="ClipboardList" class="w-full sm:w-auto" @click="router.push({ name: AD_HOC_ROUTE_NAME })">
          Nova contagem
        </BaseButton>
        <BaseButton v-if="showNewRoutine" :leading-icon="Plus" class="w-full sm:w-auto" @click="router.push({ name: ROUTINE_NEW_ROUTE_NAME })">
          Nova rotina
        </BaseButton>
      </div>
    </header>

    <!-- The tabs scroll sideways on a phone instead of wrapping (frame 13) -->
    <div data-part="tabs" class="max-w-full overflow-x-auto">
      <BaseSegmentedControl
        :model-value="tab"
        :options="tabOptions"
        legend="Lista da visão geral"
        tone="brand"
        @update:model-value="setTab($event as OverviewTab)"
      />
    </div>

    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
    <BaseAlert v-if="cancellingExecution.error.value && !cancelExecutionOpen" tone="danger" live>{{ cancellingExecution.error.value }}</BaseAlert>
    <BaseAlert v-if="status.error.value || cancelling.error.value" tone="danger" live>{{ status.error.value ?? cancelling.error.value }}</BaseAlert>

    <BaseAlert v-if="cycleNotice" data-part="cycle-notice" tone="warning" :icon="Clock">
      <span class="font-semibold">{{ cycleNotice.title }}</span>
      <span class="block">{{ cycleNotice.text }}</span>
      <template #actions>
        <BaseButton variant="secondary" size="sm" @click="router.push({ name: CMV_ROUTE_NAME })">Ver CMV</BaseButton>
      </template>
    </BaseAlert>

    <OverviewStatCards :overview="overview.data.value ?? null" :loading="overview.isPending.value" :error="overview.isError.value" />

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 class="sr-only">{{ tab === 'routines' ? 'Rotinas' : 'Contagens' }}</h2>
      <RoutinesFilters
        v-if="tab === 'routines'"
        v-model:search-text="searchText"
        :filters="filters.routines"
        :groups="groupOptions.data.value ?? []"
        :responsibles="responsibleOptions"
        :disabled="firstLoad"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @change="setRoutines"
        @clear="clear"
      />
      <ExecutionsFilters
        v-else
        v-model:search-text="searchText"
        :filters="filters.executions"
        :responsibles="responsibleOptions"
        :disabled="firstLoad"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @change="setExecutions"
        @clear="clear"
      />
      <RoutinesTable
        v-if="tab === 'routines'"
        :routines="loadError ? [] : (routines.page.value?.data ?? [])"
        :now="now"
        :loading="firstLoad"
        :busy="routines.query.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        @retry="retry"
        @clear-filters="clear"
        @toggle-status="toggleStatus"
        @cancel-day="cancelTarget = $event"
      />
      <ExecutionsTable
        v-else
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
        v-if="list.page && !loadError && list.page.data.length > 0"
        :page="list.page.meta.page"
        :page-size="list.page.meta.page_size || PAGE_SIZE"
        :count="list.page.data.length"
        :total="list.page.meta.total_items"
        :noun="list.noun"
        @update:page="setPage"
      />
    </div>

    <CancelDayDialog
      v-if="cancelTarget?.startable_date"
      v-model:open="cancelOpen"
      :routine-name="cancelTarget.name"
      :date="cancelTarget.startable_date"
      :overdue="cancelTarget.overdue_date === cancelTarget.startable_date"
      :pending="cancelling.pending.value"
      @confirm="cancelDay"
    />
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
      :name="executionOriginText(reverseTarget)"
      :pending="reversing.pending.value"
      :error="reversing.error.value"
      :password-error="reversing.passwordError.value"
      :refusal="reversing.refusal.value"
      @confirm="reverse"
    />
  </section>
</template>
