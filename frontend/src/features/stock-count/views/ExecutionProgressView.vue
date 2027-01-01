<script setup lang="ts">
import { ArrowLeft, Check, ClipboardCheck, Play, RefreshCw, ScanLine, SearchX, TriangleAlert } from '@lucide/vue'
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseActionBar, BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import AssignCardDialog from '../components/AssignCardDialog.vue'
import AssignDialog from '../components/AssignDialog.vue'
import CancelExecutionDialog from '../components/CancelExecutionDialog.vue'
import CountLabelReadingDialog from '../components/CountLabelReadingDialog.vue'
import EventTimeline from '../components/EventTimeline.vue'
import ExecutionActions from '../components/ExecutionActions.vue'
import ExecutionHeaderCard from '../components/ExecutionHeaderCard.vue'
import ExecutionStatusBanner from '../components/ExecutionStatusBanner.vue'
import FinalizeDialog from '../components/FinalizeDialog.vue'
import GroupProgressCard from '../components/GroupProgressCard.vue'
import ReopenCardDialog from '../components/ReopenCardDialog.vue'
import OverlapNotice from '../components/OverlapNotice.vue'
import ProgressSummary from '../components/ProgressSummary.vue'
import StatusBadge from '../components/StatusBadge.vue'
import SubmitCardDialog from '../components/SubmitCardDialog.vue'
import SubmitPendingDialog from '../components/SubmitPendingDialog.vue'
import { useAssignCard } from '../composables/useAssignCard'
import { useAssignExecution } from '../composables/useAssignExecution'
import { useCancelExecution } from '../composables/useCancelExecution'
import { useExecution } from '../composables/useExecution'
import { useExecutionEvents } from '../composables/useExecutionEvents'
import { useFinalizeExecution } from '../composables/useFinalizeExecution'
import { useResponsibles } from '../composables/useResponsibles'
import { usePhone } from '../composables/useScreen'
import { useStartExecution } from '../composables/useStartExecution'
import { useReopenCard } from '../composables/useReopenCard'
import { useSubmitCard } from '../composables/useSubmitCard'
import { ALL_ITEMS_GROUP, MEASURE_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { Card } from '../types'
import { canAssignCard, canReopenCard, canSubmitCard, cardMissing, cardState, executionTitle, isCardResponsible, labelTotals, pendingCards } from '../utils'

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
// The cards also go to the cook; the same cache as the count's responsible (Stock-Count 56 §8.7)
const cardResponsibles = useResponsibles(isAdmin, { withCooks: true })
// The trail here too: the responsible changes on this screen (Stock-Count 14 §6.1)
const events = useExecutionEvents(executionId, computed(() => execution.value !== null))

const starting = useStartExecution()
const finalizing = useFinalizeExecution()
const submittingCard = useSubmitCard()
const assigningCard = useAssignCard()
const reopening = useReopenCard()
const assigning = useAssignExecution()
const cancelling = useCancelExecution()

// The notice of the screen that sent here (Stock-Count 09), read once
const initialNotice = router.options.history.state?.notice
const notice = ref<string | null>(typeof initialNotice === 'string' ? initialNotice : null)
if (notice.value) router.options.history.replace(route.fullPath, { ...router.options.history.state, notice: null })

const notFound = computed(() => detail.isError.value && toApiError(detail.error.value).code === 'EXECUTION_NOT_FOUND')
const loadFailed = computed(() => detail.isError.value && !notFound.value)

const userId = computed(() => auth.user?.id)
/** The responsible of the count: who starts it (Stock-Count 51 D5). */
const isResponsible = computed(() => execution.value?.responsible.id === userId.value)
const status = computed(() => execution.value?.status ?? null)
const working = computed(() => status.value === 'draft' || status.value === 'in_progress')
const hasCards = computed(() => (execution.value?.groups.length ?? 0) > 0)
/** "Iniciar": the responsible acts; the admin sees it disabled with the way (D6). */
const canStart = computed(() => status.value === 'draft' && (isResponsible.value || isAdmin.value))
const startDisabled = computed(() => !isResponsible.value)
/** The footer of a count in progress: the admin finalizes; the others only read how many cards are sent (193). */
const inProgress = computed(() => status.value === 'in_progress')
const canReview = computed(() => isAdmin.value && status.value === 'awaiting_validation' && router.hasRoute(REVIEW_ROUTE_NAME))
/** The stockist reads the result once the count is finalized (Stock-Count 12 §5). */
const canSeeResult = computed(
  () => !isAdmin.value && (status.value === 'awaiting_validation' || status.value === 'completed') && router.hasRoute(RESULT_ROUTE_NAME),
)
const showFooter = computed(() => canStart.value || inProgress.value || canReview.value || canSeeResult.value)
const title = computed(() => (execution.value ? executionTitle(execution.value) : ''))

// --- cards: one per frozen item group, or one for every item (D9) --------------------------------
/** The cards of the user first, then the others; each block in the frozen order (D3). */
const cards = computed<Card[]>(() => {
  const current = execution.value
  if (!current) return []
  const ordered = [...current.groups].sort((a, b) => a.position - b.position)
  return [...ordered.filter((card) => isCardResponsible(card, userId.value)), ...ordered.filter((card) => !isCardResponsible(card, userId.value))]
})
/** The single card of a count without cards: the progress of the whole count. */
const plainCard = computed(() => {
  const current = execution.value
  if (!current || hasCards.value) return null
  const { total, counted, excluded } = current.progress
  return { name: 'Insumos da contagem', total, counted, excluded }
})
/** The first card of the user still open, in the order of the list: "Continuar em {grupo}" (E02n). */
const nextCard = computed(() =>
  inProgress.value ? (cards.value.find((card) => isCardResponsible(card, userId.value) && ['pending', 'partial'].includes(cardState(card))) ?? null) : null,
)
const unsentCards = computed(() => pendingCards(execution.value?.groups ?? []))
/** "{n} de {m} grupos enviados." (the stockist also reads who finalizes). */
const cardsText = computed(() => {
  const total = execution.value?.groups.length ?? 0
  const text = unsentCards.value.length === 0 ? 'Todos os grupos foram enviados.' : `${submittedCount.value} de ${total} grupos enviados.`
  return isAdmin.value ? text : `${text} O administrador finaliza a contagem.`
})
const submittedCount = computed(() => (execution.value?.groups.length ?? 0) - unsentCards.value.length)
// --- labels: summed from the items (Stock-Count 19 §9.1) -------------------------------------------
const allItems = useQuery({
  queryKey: computed(() => stockCountKeys.allItems(executionId.value)),
  queryFn: () => stockCountService.listAllExecutionItems(executionId.value),
  enabled: computed(() => execution.value !== null && execution.value.status !== 'draft'),
})
const labels = computed(() => (allItems.data.value ? labelTotals(allItems.data.value) : null))
function cardLabels(cardId: string) {
  if (!labels.value) return null
  if (cardId === ALL_ITEMS_GROUP) return labels.value.total
  return labels.value.byGroup.get(cardId) ?? { labels: 0, pots: 0 }
}
/**
 * "Ler etiquetas": while measuring, whoever has a card not sent with a semi-prepared item (Stock-Count 56 §8.1);
 * a count without cards keeps the rule of the responsible of the count.
 */
const canReadLabels = computed(() => {
  if (!inProgress.value) return false
  const semi = (allItems.data.value ?? []).filter((item) => item.item.kind === 'semi_prepared')
  if (!hasCards.value) return isResponsible.value && semi.length > 0
  const mine = new Set((execution.value?.groups ?? []).filter((card) => card.submitted_at === null && isCardResponsible(card, userId.value)).map((card) => card.id))
  return semi.some((item) => item.groups.some((group) => mine.has(group.id)))
})
const readingOpen = ref(false)

function openGroup(groupId: string, pendingOnly = false): void {
  void router.push({ name: MEASURE_ROUTE_NAME, params: { executionId: executionId.value, groupId }, query: pendingOnly ? { aba: 'pendentes' } : {} })
}

// --- actions --------------------------------------------------------------------------------------
const assignOpen = ref(false)
// The errors of the dialogs stay in them while they are open
const submitCardTarget = ref<Card | null>(null)
const assignCardTarget = ref<Card | null>(null)
const finalizeOpen = ref(false)
const alert = computed(
  () =>
    starting.error.value ??
    finalizing.error.value ??
    submittingCard.error.value ??
    reopening.error.value ??
    cancelling.error.value ??
    (assignOpen.value ? null : assigning.error.value) ??
    (assignCardTarget.value ? null : assigningCard.error.value) ??
    null,
)

async function start(): Promise<void> {
  notice.value = await starting.start(executionId.value)
}

// D5: the pending count is known; the API is not asked to say it (count without cards)
const pendingNames = useQuery({
  queryKey: computed(() => stockCountKeys.pendingItems(executionId.value)),
  queryFn: () => stockCountService.listExecutionItems(executionId.value, { groupId: null, status: 'pending', search: '', page: 1, pageSize: 6 }),
  enabled: finalizing.pendingDialog,
})
function finalize(): void {
  if (!execution.value) return
  // A count without cards still says what is missing before the dialog; with cards the button is off until they are all sent
  if (!hasCards.value && execution.value.progress.pending > 0) {
    finalizing.pendingDialog.value = true
    return
  }
  finalizing.salesDayError.value = null
  finalizeOpen.value = true
}
async function confirmFinalize(lastSalesDay?: string | null): Promise<void> {
  notice.value = await finalizing.finalize(executionId.value, lastSalesDay)
  // A refused day stays in the dialog, with the limits read again (the action invalidates the count)
  if (!finalizing.salesDayError.value) finalizeOpen.value = false
}
function viewPending(): void {
  finalizing.pendingDialog.value = false
  const first = cards.value.find((card) => cardMissing(card) > 0) ?? cards.value[0]
  if (first) openGroup(first.id, true)
  else openGroup(ALL_ITEMS_GROUP, true)
}

async function confirmSubmitCard(): Promise<void> {
  const card = submitCardTarget.value
  if (!card) return
  notice.value = await submittingCard.submit(executionId.value, card)
  // The server found items left (the cache was old): the dialog names them instead of the alert
  if (submittingCard.pendingDialog.value) {
    submittingCard.pendingDialog.value = false
    pendingCardTarget.value = card
  }
  submitCardTarget.value = null
}
const reopenCardTarget = ref<Card | null>(null)
async function confirmReopenCard(): Promise<void> {
  if (!reopenCardTarget.value) return
  notice.value = await reopening.reopen(executionId.value, reopenCardTarget.value)
  reopenCardTarget.value = null
}
/** "Enviar grupo" on the progress card: with items left, it only names them; the API is not called (§8.6). */
const pendingCardTarget = ref<Card | null>(null)
const cardPendingNames = useQuery({
  queryKey: computed(() => [...stockCountKeys.pendingItems(executionId.value), pendingCardTarget.value?.id ?? ''] as const),
  queryFn: () =>
    stockCountService.listExecutionItems(executionId.value, { groupId: pendingCardTarget.value?.id ?? null, status: 'pending', search: '', page: 1, pageSize: 6 }),
  enabled: computed(() => pendingCardTarget.value !== null),
})
function submitCard(card: Card): void {
  if (cardMissing(card) > 0) {
    pendingCardTarget.value = card
    return
  }
  submitCardTarget.value = card
}
function viewCardPending(): void {
  const card = pendingCardTarget.value
  pendingCardTarget.value = null
  if (card) openGroup(card.id, true)
}
async function assignCard(responsibleId: string): Promise<void> {
  const card = assignCardTarget.value
  if (!card || !auth.user) return
  const result = await assigningCard.assign(executionId.value, card, responsibleId, auth.user.id)
  if (result) {
    notice.value = result
    assignCardTarget.value = null
  }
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
          <StatusBadge :status="execution.status" />
        </div>
        <div class="flex items-center gap-3">
          <BaseButton v-if="canReadLabels" variant="secondary" :leading-icon="ScanLine" @click="readingOpen = true">Ler etiquetas da contagem</BaseButton>
          <ExecutionActions :execution="execution" :is-admin="isAdmin" @assign="assignOpen = true" @cancel="cancelOpen = true" />
        </div>
      </header>

      <ProgressSummary v-if="phone" bar :progress="execution.progress" :groups="execution.groups" />
      <BaseAlert v-if="notice" floating tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <ExecutionStatusBanner :execution="execution" :is-responsible="isResponsible" :is-admin="isAdmin" :user-id="userId" @assume="assume" />

      <ExecutionHeaderCard :execution="execution" :now="now" />
      <OverlapNotice v-if="working" :overlaps="execution.overlaps" />
      <ProgressSummary
        :progress="execution.progress"
        :groups="execution.groups"
        :last-saved-at="execution.last_saved_at"
        :hide-total="phone"
        :next-group="nextCard?.name ?? null"
        @continue="nextCard && openGroup(nextCard.id)"
      />

      <section aria-labelledby="groups-title" class="flex flex-col gap-4">
        <div v-if="hasCards">
          <h2 id="groups-title" class="text-lg font-semibold text-text">Grupos</h2>
          <p class="mt-0.5 text-sm text-text-muted">
            O responsável mede e envia cada grupo. A leitura de etiquetas (no topo) vale para os seus grupos.
          </p>
        </div>
        <h2 v-else id="groups-title" class="text-lg font-semibold text-text">Insumos</h2>
        <div class="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <GroupProgressCard
            v-if="plainCard"
            :card="plainCard"
            plain
            :labels="cardLabels(ALL_ITEMS_GROUP)"
            :highlighted="false"
            :now="now"
            @open="openGroup(ALL_ITEMS_GROUP)"
          />
          <GroupProgressCard
            v-for="card in cards"
            :key="card.id"
            :card="card"
            :labels="cardLabels(card.id)"
            :highlighted="card.id === nextCard?.id"
            :mine="isCardResponsible(card, userId)"
            :can-submit="canSubmitCard(card, execution, userId, isAdmin)"
            :can-assign="canAssignCard(card, execution, isAdmin)"
            :can-reopen="canReopenCard(card, execution, userId, isAdmin)"
            :now="now"
            @open="openGroup(card.id)"
            @submit="submitCard(card)"
            @assign="assignCardTarget = card"
            @reopen="reopenCardTarget = card"
          />
        </div>
      </section>

      <EventTimeline
        :events="events.data.value?.data ?? []"
        :origin="executionTitle(execution)"
        :now="now"
        :loading="events.isPending.value"
        :error="events.isError.value"
        @retry="events.refetch()"
      />

      <!-- The primary action of the count at the foot of the page: start, finalize, review or see the result (UI 18).
           The admin finalizes; the stockist only reads how many cards are sent (Stock-Count 56 §8.1) -->
      <BaseActionBar v-if="showFooter" data-part="primary-action" label="Ações da contagem">
        <template v-if="inProgress || (canStart && startDisabled)" #status>
          <template v-if="inProgress && hasCards">
            <span data-part="submit-missing" class="block">
              {{ cardsText }}
            </span>
            <span v-if="isAdmin && unsentCards.length > 0" data-part="missing-cards" class="block text-xs text-text-muted">
              Faltam enviar: {{ unsentCards.map((card) => card.name).join(', ') }}.
            </span>
          </template>
          <span v-else-if="inProgress" data-part="submit-missing" class="block">
            {{ execution.progress.pending > 0 ? `Faltam ${execution.progress.pending} ${execution.progress.pending === 1 ? 'insumo' : 'insumos'} para finalizar a contagem.` : 'Todos os insumos estão contados.' }}
          </span>
          <span v-if="canStart && startDisabled" data-part="primary-hint" class="block text-xs text-text-muted">Assuma a contagem para iniciar.</span>
        </template>
        <template #end>
          <BaseButton v-if="canStart" size="sm" :leading-icon="Play" :disabled="startDisabled" :loading="starting.pending.value" @click="start">
            Iniciar contagem
          </BaseButton>
          <BaseButton
            v-else-if="inProgress && isAdmin"
            size="sm"
            :leading-icon="Check"
            :disabled="hasCards && unsentCards.length > 0"
            :loading="finalizing.pending.value"
            @click="finalize"
          >
            Finalizar contagem
          </BaseButton>
          <BaseButton v-else-if="canReview" size="sm" :leading-icon="ClipboardCheck" @click="router.push({ name: REVIEW_ROUTE_NAME, params: { executionId } })">
            Conferir contagem
          </BaseButton>
          <BaseButton v-else-if="canSeeResult" variant="secondary" size="sm" :leading-icon="ClipboardCheck" @click="router.push({ name: RESULT_ROUTE_NAME, params: { executionId } })">
            Ver resultado
          </BaseButton>
        </template>
      </BaseActionBar>

      <SubmitPendingDialog
        v-model:open="finalizing.pendingDialog.value"
        subject="count"
        :pending-count="execution.progress.pending"
        :items="(pendingNames.data.value?.data ?? []).map((item) => ({ name: item.item.name, semi: item.item.kind === 'semi_prepared' }))"
        :loading="pendingNames.isPending.value"
        @view-pending="viewPending"
      />
      <SubmitPendingDialog
        :open="pendingCardTarget !== null"
        subject="card"
        :pending-count="pendingCardTarget ? cardMissing(pendingCardTarget) : 0"
        :items="(cardPendingNames.data.value?.data ?? []).map((item) => ({ name: item.item.name, semi: item.item.kind === 'semi_prepared' }))"
        :loading="cardPendingNames.isPending.value"
        @update:open="(value: boolean) => { if (!value) pendingCardTarget = null }"
        @view-pending="viewCardPending"
      />
      <FinalizeDialog
        v-model:open="finalizeOpen"
        :code="execution.code"
        :subtitle="`${title} · ${execution.progress.counted} ${execution.progress.counted === 1 ? 'insumo' : 'insumos'}`"
        :items="execution.progress.counted"
        :labels="labels?.total"
        :cut-at="execution.cut_at"
        :now="now"
        :pending="finalizing.pending.value"
        :sales-day="execution.sales_day"
        :sales-day-error="finalizing.salesDayError.value"
        @confirm="confirmFinalize"
      />
      <ReopenCardDialog
        v-if="reopenCardTarget"
        :open="true"
        :name="reopenCardTarget.name"
        :pending="reopening.pending.value"
        @update:open="reopenCardTarget = null"
        @confirm="confirmReopenCard"
      />
      <SubmitCardDialog
        v-if="submitCardTarget"
        :open="true"
        :card="submitCardTarget"
        :foreign="!isCardResponsible(submitCardTarget, userId)"
        :pending="submittingCard.pending.value"
        @update:open="(value: boolean) => { if (!value) submitCardTarget = null }"
        @confirm="confirmSubmitCard"
      />
      <AssignCardDialog
        v-if="isAdmin && auth.user && assignCardTarget"
        :open="true"
        :card="assignCardTarget"
        :responsibles="cardResponsibles.data.value ?? []"
        :self-id="auth.user.id"
        :pending="assigningCard.pending.value"
        :error="assigningCard.error.value"
        @update:open="(value: boolean) => { if (!value) assignCardTarget = null }"
        @confirm="assignCard"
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
