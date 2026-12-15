<script setup lang="ts">
import { ArrowLeft, Check, ClipboardCheck, Play, RefreshCw, ScanLine, SearchX, TriangleAlert } from '@lucide/vue'
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import AssignDialog from '../components/AssignDialog.vue'
import CancelExecutionDialog from '../components/CancelExecutionDialog.vue'
import CountLabelReadingDialog from '../components/CountLabelReadingDialog.vue'
import EventTimeline from '../components/EventTimeline.vue'
import ExecutionHeaderCard from '../components/ExecutionHeaderCard.vue'
import ExecutionActions from '../components/ExecutionActions.vue'
import ExecutionStatusBanner from '../components/ExecutionStatusBanner.vue'
import GroupProgressCard from '../components/GroupProgressCard.vue'
import OverlapNotice from '../components/OverlapNotice.vue'
import ProgressSummary from '../components/ProgressSummary.vue'
import StatusBadge from '../components/StatusBadge.vue'
import SubmitDialog from '../components/SubmitDialog.vue'
import SubmitPendingDialog from '../components/SubmitPendingDialog.vue'
import { useAssignExecution } from '../composables/useAssignExecution'
import { useCancelExecution } from '../composables/useCancelExecution'
import { useExecution } from '../composables/useExecution'
import { useExecutionEvents } from '../composables/useExecutionEvents'
import { useResponsibles } from '../composables/useResponsibles'
import { usePhone } from '../composables/useScreen'
import { useStartExecution } from '../composables/useStartExecution'
import { useSubmitExecution } from '../composables/useSubmitExecution'
import { ALL_ITEMS_GROUP, MEASURE_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import { executionOriginText, groupStatus, labelTotals } from '../utils'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
// Phones: the total turns into a bar fixed at the top (frame 20)
const phone = usePhone()
const isAdmin = computed(() => auth.hasRole('admin'))
const now = new Date()

const executionId = computed(() => (typeof route.params.executionId === 'string' ? route.params.executionId : ''))
const detail = useExecution(computed(() => executionId.value || null))
const execution = computed(() => detail.data.value ?? null)
const responsibles = useResponsibles(isAdmin)
// The trail here too: the responsible changes on this screen (Stock-Count 14 §6.1)
const events = useExecutionEvents(executionId, computed(() => execution.value !== null))

const starting = useStartExecution()
const submitting = useSubmitExecution()
const assigning = useAssignExecution()
const cancelling = useCancelExecution()

// The notice of the screen that sent here (Stock-Count 09), read once
const initialNotice = router.options.history.state?.notice
const notice = ref<string | null>(typeof initialNotice === 'string' ? initialNotice : null)
if (notice.value) router.options.history.replace(route.fullPath, { ...router.options.history.state, notice: null })

const notFound = computed(() => detail.isError.value && toApiError(detail.error.value).code === 'EXECUTION_NOT_FOUND')
const loadFailed = computed(() => detail.isError.value && !notFound.value)

const isResponsible = computed(() => execution.value?.responsible.id === auth.user?.id)
const status = computed(() => execution.value?.status ?? null)
const working = computed(() => status.value === 'draft' || status.value === 'in_progress')
/** "Enviar" or "Iniciar": the responsible acts; the admin sees it disabled with the way (D6). */
const showPrimary = computed(() => working.value && (isResponsible.value || isAdmin.value))
const primaryDisabled = computed(() => !isResponsible.value)
const canReview = computed(() => isAdmin.value && status.value === 'awaiting_validation' && router.hasRoute(REVIEW_ROUTE_NAME))
/** The stockist reads the result once the count is sent (Stock-Count 12 §5). */
const canSeeResult = computed(
  () => !isAdmin.value && (status.value === 'awaiting_validation' || status.value === 'completed') && router.hasRoute(RESULT_ROUTE_NAME),
)
const title = computed(() => (execution.value ? executionOriginText(execution.value) : ''))

// --- groups: one card per frozen group, or one for every item (D9) --------------------------------
/** The next category still open, measured in the order of the list: "Continuar em {categoria}" (E02n). */
const nextGroup = computed(() => (execution.value?.status === 'in_progress' ? execution.value.groups.find((group) => groupStatus(group) !== 'complete') ?? null : null))
const groups = computed(() => {
  const current = execution.value
  if (!current) return []
  if (current.groups.length > 0) return [...current.groups].sort((a, b) => a.position - b.position)
  const { total, counted, excluded } = current.progress
  return [{ id: ALL_ITEMS_GROUP, name: 'Insumos da contagem', position: 1, total, counted, excluded }]
})
// --- labels: summed from the items (Stock-Count 19 §9.1) -------------------------------------------
const allItems = useQuery({
  queryKey: computed(() => stockCountKeys.allItems(executionId.value)),
  queryFn: () => stockCountService.listAllExecutionItems(executionId.value),
  enabled: computed(() => execution.value !== null && execution.value.status !== 'draft'),
})
const labels = computed(() => (allItems.data.value ? labelTotals(allItems.data.value) : null))
function groupLabels(groupId: string) {
  if (!labels.value) return null
  if (groupId === ALL_ITEMS_GROUP) return labels.value.total
  return labels.value.byGroup.get(groupId) ?? { labels: 0, pots: 0 }
}
/** "Ler etiquetas": the responsible, while measuring, with a semi-prepared item in the count. */
const canReadLabels = computed(
  () => isResponsible.value && status.value === 'in_progress' && (allItems.data.value ?? []).some((item) => item.item.kind === 'semi_prepared'),
)
const readingOpen = ref(false)

function openGroup(groupId: string, pendingOnly = false): void {
  void router.push({ name: MEASURE_ROUTE_NAME, params: { executionId: executionId.value, groupId }, query: pendingOnly ? { aba: 'pendentes' } : {} })
}

// --- actions --------------------------------------------------------------------------------------
const assignOpen = ref(false)
// The errors of the dialogs stay in them while they are open
const alert = computed(
  () => starting.error.value ?? submitting.error.value ?? cancelling.error.value ?? (assignOpen.value ? null : assigning.error.value) ?? null,
)

async function start(): Promise<void> {
  notice.value = await starting.start(executionId.value)
}

// D5: the pending count is known; the API is not asked to say it
const pendingNames = useQuery({
  queryKey: computed(() => stockCountKeys.pendingItems(executionId.value)),
  queryFn: () => stockCountService.listExecutionItems(executionId.value, { groupId: null, status: 'pending', search: '', page: 1, pageSize: 6 }),
  enabled: submitting.pendingDialog,
})
const submitOpen = ref(false)
function submit(): void {
  if (!execution.value) return
  if (execution.value.progress.pending > 0) {
    submitting.pendingDialog.value = true
    return
  }
  submitOpen.value = true
}
async function confirmSubmit(): Promise<void> {
  notice.value = await submitting.submit(executionId.value)
  submitOpen.value = false
}
function viewPending(): void {
  submitting.pendingDialog.value = false
  const first = groups.value.find((group) => groupStatus(group) !== 'complete') ?? groups.value[0]
  if (first) openGroup(first.id, true)
}

async function assign(responsibleId: string): Promise<void> {
  const result = await assigning.assign(executionId.value, responsibleId)
  if (result) {
    notice.value = result
    assignOpen.value = false
  }
}
/** "Assumir contagem" of the banner: the admin assigns it to himself. */
async function assume(): Promise<void> {
  if (auth.user) notice.value = await assigning.assign(executionId.value, auth.user.id)
}

const cancelOpen = ref(false)
async function cancel(reason: string): Promise<void> {
  await cancelling.cancel(executionId.value, reason)
  // A refusal goes to the alert at the top, with the execution read again
  cancelOpen.value = false
}
</script>

<template>
  <section aria-labelledby="execution-title" class="flex flex-col gap-6 pb-24 sm:pb-0">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <template v-if="notFound">
      <h1 id="execution-title" class="sr-only">Progresso</h1>
      <BaseEmptyState title="Contagem não encontrada" description="Ela pode ter sido removida ou não pertence a esta empresa." :icon="SearchX">
        <template #actions>
          <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Voltar para Contagem</BaseButton>
        </template>
      </BaseEmptyState>
    </template>

    <div v-else-if="loadFailed" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="execution-title" class="sr-only">Progresso</h1>
      <BaseEmptyState title="Não foi possível carregar a contagem" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="detail.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="!execution" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="execution-title" class="sr-only">Progresso</h1>
      <BaseSkeleton width="w-72" height="h-8" />
      <BaseSkeleton width="w-full" height="h-24" />
      <BaseSkeleton width="w-full" height="h-32" />
      <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
        <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-40" />
      </div>
    </div>

    <template v-else>
      <header class="flex flex-wrap items-center justify-between gap-4">
        <div class="flex flex-wrap items-center gap-3">
          <h1 id="execution-title" class="text-2xl font-bold tracking-tight text-text">{{ title }}</h1>
          <span data-part="code" class="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-xs text-text-body">{{ execution.code }}</span>
          <StatusBadge kind="execution" :status="execution.status" />
        </div>
        <div class="flex items-center gap-3">
          <BaseButton v-if="canReadLabels" variant="secondary" :leading-icon="ScanLine" @click="readingOpen = true">Ler etiquetas da contagem</BaseButton>
          <ExecutionActions :execution="execution" :is-admin="isAdmin" :is-responsible="isResponsible" @assign="assignOpen = true" @cancel="cancelOpen = true" />
          <!-- The primary action: in the header from 640 px, fixed at the bottom on phones -->
          <div
            v-if="showPrimary || canReview || canSeeResult"
            data-part="primary-action"
            class="fixed inset-x-0 bottom-0 z-10 flex flex-col gap-1 border-t border-border bg-surface/95 px-4 py-3 backdrop-blur sm:static sm:items-end sm:border-0 sm:bg-transparent sm:p-0 sm:backdrop-blur-none"
          >
            <template v-if="showPrimary">
              <BaseButton
                v-if="execution.status === 'draft'"
                :leading-icon="Play"
                :disabled="primaryDisabled"
                :loading="starting.pending.value"
                class="w-full sm:w-auto"
                @click="start"
              >
                Iniciar contagem
              </BaseButton>
              <p v-if="primaryDisabled && execution.status === 'draft'" data-part="primary-hint" class="text-xs text-text-muted">Assuma a contagem para iniciar.</p>
            </template>
            <BaseButton
              v-else-if="canReview"
              :leading-icon="ClipboardCheck"
              class="w-full sm:w-auto"
              @click="router.push({ name: REVIEW_ROUTE_NAME, params: { executionId } })"
            >
              Conferir contagem
            </BaseButton>
            <BaseButton v-else variant="secondary" :leading-icon="ClipboardCheck" class="w-full sm:w-auto" @click="router.push({ name: RESULT_ROUTE_NAME, params: { executionId } })">
              Ver resultado
            </BaseButton>
          </div>
        </div>
      </header>

      <ProgressSummary v-if="phone" bar :progress="execution.progress" :groups="execution.groups" />
      <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <ExecutionStatusBanner :execution="execution" :is-responsible="isResponsible" :is-admin="isAdmin" @assume="assume" />

      <ExecutionHeaderCard :execution="execution" :now="now" />
      <OverlapNotice v-if="working" :overlaps="execution.overlaps" />
      <ProgressSummary
        :progress="execution.progress"
        :groups="execution.groups"
        :last-saved-at="execution.last_saved_at"
        :hide-total="phone"
        :next-group="nextGroup?.name ?? null"
        @continue="nextGroup && openGroup(nextGroup.id)"
      />

      <section aria-labelledby="groups-title" class="flex flex-col gap-4">
        <div>
          <h2 id="groups-title" class="text-lg font-semibold text-text">{{ execution.groups.length > 0 ? 'Categorias' : 'Grupos' }}</h2>
          <p class="mt-0.5 text-sm text-text-muted">
            {{ execution.groups.length > 0 ? 'Abra uma categoria para medir os insumos. A leitura de etiquetas (no topo) vale para a contagem inteira.' : 'Abra um grupo para medir os insumos. "Ler etiquetas" vale para a contagem inteira.' }}
          </p>
        </div>
        <div class="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <GroupProgressCard
            v-for="group in groups"
            :key="group.id"
            :group="group"
            :labels="groupLabels(group.id)"
            :highlighted="group.id === nextGroup?.id"
            @open="openGroup(group.id)"
          />
        </div>
      </section>

      <!-- The submission sits at the foot of the categories (E02n): the pending count says what is left -->
      <footer
        v-if="showPrimary && execution.status !== 'draft'"
        data-part="submit-footer"
        class="flex flex-wrap items-center justify-between gap-3"
      >
        <p data-part="submit-missing" class="text-sm text-text-muted">
          {{ execution.progress.pending > 0 ? `Faltam ${execution.progress.pending} ${execution.progress.pending === 1 ? 'insumo' : 'insumos'} para enviar a contagem.` : 'Todos os insumos estão contados.' }}
        </p>
        <div class="flex flex-col items-end gap-1">
          <BaseButton :leading-icon="Check" :disabled="primaryDisabled" :loading="submitting.pending.value" class="w-full sm:w-auto" @click="submit">Enviar contagem</BaseButton>
          <p v-if="primaryDisabled" data-part="primary-hint" class="text-xs text-text-muted">Assuma a contagem para enviar.</p>
        </div>
      </footer>

      <EventTimeline
        :events="events.data.value?.data ?? []"
        :origin="executionOriginText(execution)"
        :now="now"
        :loading="events.isPending.value"
        :error="events.isError.value"
        @retry="events.refetch()"
      />

      <SubmitPendingDialog
        v-model:open="submitting.pendingDialog.value"
        :pending-count="execution.progress.pending"
        :items="(pendingNames.data.value?.data ?? []).map((item) => ({ name: item.item.name, semi: item.item.kind === 'semi_prepared' }))"
        :loading="pendingNames.isPending.value"
        @view-pending="viewPending"
      />
      <SubmitDialog
        v-model:open="submitOpen"
        :code="execution.code"
        :subtitle="`${title} · ${execution.progress.counted} ${execution.progress.counted === 1 ? 'insumo' : 'insumos'}`"
        :items="execution.progress.counted"
        :labels="labels?.total"
        :cut-at="execution.cut_at"
        :now="now"
        :pending="submitting.pending.value"
        @confirm="confirmSubmit"
      />
      <CountLabelReadingDialog v-if="canReadLabels || readingOpen" v-model:open="readingOpen" :execution-id="executionId" />
      <AssignDialog
        v-if="isAdmin && auth.user"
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
