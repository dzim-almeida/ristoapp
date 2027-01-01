<script setup lang="ts">
// The card of the cook (Stock-Count 57 §8.3): the measurement of his own card, always blind, the label reading and the
// submission. No balance, difference, cost nor responsible of other cards (decisions 190 and 192).
import { ArrowLeft, ListChecks, RefreshCw, ScanLine, Search, SearchX, Send, TriangleAlert, UserRound } from '@lucide/vue'
import { useQuery } from '@tanstack/vue-query'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { RouterLink, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import {
  BaseActionBar,
  BaseAlert,
  BaseButton,
  BaseConfirmDialog,
  BaseEmptyState,
  BaseInput,
  BaseProgress,
  BaseSegmentedControl,
  BaseSkeleton,
  BaseTableFooter,
} from '@/shared/components'

import CountLabelReadingDialog from '../components/CountLabelReadingDialog.vue'
import MeasureItemCard from '../components/MeasureItemCard.vue'
import ReopenCardDialog from '../components/ReopenCardDialog.vue'
import MeasureMode from '../components/MeasureMode.vue'
import MeasureModeEntry from '../components/MeasureModeEntry.vue'
import SaveIndicator from '../components/SaveIndicator.vue'
import SubmitCardDialog from '../components/SubmitCardDialog.vue'
import SubmitPendingDialog from '../components/SubmitPendingDialog.vue'
import { useCookExecution } from '../composables/useCookExecution'
import { useExecutionItems, useItemsFilters } from '../composables/useExecutionItems'
import { useReopenCard } from '../composables/useReopenCard'
import { useMeasureLeaveGuard } from '../composables/useMeasureLeaveGuard'
import { useMeasureMode } from '../composables/useMeasureMode'
import { provideSaveTracker } from '../composables/useSaveTracker'
import { useSubmitCookCard } from '../composables/useSubmitCookCard'
import { COOK_CARD_ROUTE_NAME, ITEMS_PAGE_SIZE, MY_COUNTS_ROUTE_NAME, SEARCH_MAX, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { ItemsTab } from '../types'
import { cardMissing, cardState, cookCardSubmittedText, nextToMeasure } from '../utils'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const now = new Date()

const executionId = computed(() => (typeof route.params.executionId === 'string' ? route.params.executionId : ''))
const cardId = computed(() => (typeof route.params.cardId === 'string' ? route.params.cardId : ''))
const detail = useCookExecution(computed(() => executionId.value || null))
const execution = computed(() => detail.data.value ?? null)
const card = computed(() => execution.value?.cards.find((candidate) => candidate.id === cardId.value) ?? null)

const { filters, searchText, setFilter, setPage } = useItemsFilters()
const { items, replaceItem } = useExecutionItems(executionId, cardId, filters)
const page = computed(() => items.data.value)
const submitting = useSubmitCookCard()

// Every item reports its save state here, as in the measurement of the others
const tracker = provideSaveTracker()

const errorCode = (error: unknown) => toApiError(error).code
const notFound = computed(
  () =>
    (detail.isError.value && errorCode(detail.error.value) === 'EXECUTION_NOT_FOUND') ||
    (items.isError.value && errorCode(items.error.value) === 'EXECUTION_NOT_FOUND'),
)
/** The card left the cook: the detail does not have it, or the server refused it (§8.5). */
const notYours = computed(
  () => submitting.notYours.value || (items.isError.value && errorCode(items.error.value) === 'CARD_NOT_YOURS') || (execution.value !== null && card.value === null),
)
const loadFailed = computed(() => (detail.isError.value || items.isError.value) && !notFound.value && !notYours.value)

const sent = computed(() => card.value?.submitted_at != null)
const editable = computed(() => execution.value?.status === 'in_progress' && card.value !== null && !sent.value)
const canReopen = computed(() => execution.value?.status === 'in_progress' && sent.value)
const missing = computed(() => (card.value ? cardMissing(card.value) : 0))
const sentText = computed(() => (card.value ? cookCardSubmittedText(card.value, auth.user?.name, now) : null))
const state = computed(() => (card.value ? cardState(card.value) : 'pending'))
const stateBadge = computed(() => {
  if (state.value === 'submitted') return 'ENVIADO'
  if (state.value === 'counted') return 'CONTADO'
  return `FALTAM ${missing.value}`
})

const tabs = computed(() => {
  const current = card.value
  if (!current) return []
  return [
    { value: 'all', label: `Todos (${current.total})` },
    { value: 'pending', label: `Pendentes (${missing.value})` },
  ]
})

// "Ler etiquetas": the items of the card, to know whether there is a semi-prepared one (Q8A: the camera only)
const cardItems = useQuery({
  queryKey: computed(() => [...stockCountKeys.allItems(executionId.value), cardId.value] as const),
  queryFn: () => stockCountService.listExecutionItems(executionId.value, { groupId: cardId.value, status: null, search: '', page: 1, pageSize: 100 }),
  enabled: computed(() => editable.value && executionId.value !== '' && cardId.value !== ''),
})
const canReadLabels = computed(() => editable.value && (cardItems.data.value?.data ?? []).some((item) => item.item.kind === 'semi_prepared'))
const readingOpen = ref(false)

// --- sending the card --------------------------------------------------------------------------------
const notice = ref<string | null>(null)
const sendOpen = ref(false)
const reopening = useReopenCard()
const reopenOpen = ref(false)
async function confirmReopen(): Promise<void> {
  if (!card.value) return
  notice.value = await reopening.reopen(executionId.value, card.value)
  reopenOpen.value = false
}
const pendingOpen = ref(false)
const pendingItems = useQuery({
  queryKey: computed(() => [...stockCountKeys.pendingItems(executionId.value), cardId.value] as const),
  queryFn: () => stockCountService.listExecutionItems(executionId.value, { groupId: cardId.value, status: 'pending', search: '', page: 1, pageSize: 6 }),
  enabled: pendingOpen,
})
function send(): void {
  // With items left the API is not called: the dialog names them (Stock-Count 56 §8.6)
  if (missing.value > 0) pendingOpen.value = true
  else sendOpen.value = true
}
async function confirmSend(): Promise<void> {
  const target = card.value
  if (!target) return
  const message = await submitting.submit(executionId.value, target)
  sendOpen.value = false
  if (submitting.pendingDialog.value) {
    submitting.pendingDialog.value = false
    pendingOpen.value = true
    return
  }
  // The measure mode says it in its end of the group
  if (message && !mode.active.value) notice.value = message
}
const itemsCard = useTemplateRef<HTMLElement>('itemsCard')
/** The filter keeps the position (NAV-01, Revisão 8), and the dialog opens from the foot: the screen goes to the list. */
async function viewPending(): Promise<void> {
  pendingOpen.value = false
  if (mode.active.value) return modeScreen.value?.measurePending()
  await setFilter({ tab: 'pending' })
  await nextTick()
  itemsCard.value?.scrollIntoView({ block: 'start' })
}

// --- the measure mode of the phone (Stock-Count 70) --------------------------------------------------
const mode = useMeasureMode(editable)
const modeScreen = useTemplateRef<InstanceType<typeof MeasureMode>>('modeScreen')
const modeClosed = computed(() => {
  if (editable.value) return null
  if (sent.value) return { title: 'Grupo enviado', text: `${sentText.value}. O grupo está só para leitura.` }
  return { title: 'Contagem enviada', text: 'Contagem enviada ao administrador. As medições não podem mais ser alteradas.' }
})
const modeNext = computed(() => (execution.value?.status === 'in_progress' ? nextToMeasure(execution.value.cards, cardId.value) : null))
function nextInMode(): void {
  if (modeNext.value) void mode.openGroup({ name: COOK_CARD_ROUTE_NAME, params: { executionId: executionId.value, cardId: modeNext.value.id } })
}
// The list under the mode was read before what the mode saved
watch(mode.active, (isActive) => {
  if (!isActive) void items.refetch()
})

// --- leaving with a measurement not saved -----------------------------------------------------------
const { confirmLeave, leave } = useMeasureLeaveGuard(tracker, { param: 'cardId', mode: mode.active, commit: () => modeScreen.value?.commit(), lost: () => !editable.value })
const backRoute: RouteLocationRaw = { name: MY_COUNTS_ROUTE_NAME }
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <section aria-labelledby="cook-card-title" class="flex flex-col gap-6 pb-24 sm:pb-0">
    <RouterLink
      :to="backRoute"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Minhas contagens
    </RouterLink>

    <template v-if="notFound">
      <h1 id="cook-card-title" class="sr-only">Grupo da contagem</h1>
      <BaseEmptyState
        title="Esta contagem não está mais com você"
        description="Ela pode ter sido finalizada, cancelada ou validada, ou o grupo foi atribuído a outra pessoa."
        :icon="SearchX"
      >
        <template #actions>
          <BaseButton variant="secondary" @click="router.push(backRoute)">Voltar para Minhas contagens</BaseButton>
        </template>
      </BaseEmptyState>
    </template>

    <template v-else-if="notYours">
      <h1 id="cook-card-title" class="sr-only">Grupo da contagem</h1>
      <BaseEmptyState
        title="Este grupo não está com você"
        description="O administrador atribuiu este grupo a outra pessoa. Seus grupos estão em Minhas contagens."
        :icon="UserRound"
      >
        <template #actions>
          <BaseButton variant="secondary" @click="router.push(backRoute)">Voltar para Minhas contagens</BaseButton>
        </template>
      </BaseEmptyState>
    </template>

    <!-- Before the failure of the list: a reading that fails behind it does not close the mode -->
    <template v-else-if="mode.active.value && execution && card">
      <h1 id="cook-card-title" class="sr-only">Grupo da contagem</h1>
      <MeasureMode
        ref="modeScreen"
        :key="cardId"
        :execution-id="executionId"
        :group-id="cardId"
        :group-name="card.name"
        :tracker="tracker"
        :closed="modeClosed"
        :can-send="editable"
        :sending="submitting.pending.value"
        :send-error="submitting.error.value"
        :next-group-name="modeNext?.name ?? null"
        :on-saved="replaceItem"
        @exit="mode.exit()"
        @next-group="nextInMode"
        @send="sendOpen = true"
        @execution-changed="detail.refetch()"
      />
    </template>

    <div v-else-if="loadFailed" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="cook-card-title" class="sr-only">Grupo da contagem</h1>
      <BaseEmptyState title="Não foi possível carregar o grupo" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="detail.refetch(), items.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="!execution || !card" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="cook-card-title" class="sr-only">Grupo da contagem</h1>
      <BaseSkeleton width="w-72" height="h-8" />
      <BaseSkeleton width="w-full" height="h-24" />
      <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-28" />
    </div>

    <template v-else>
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="flex min-w-0 flex-col gap-1">
          <div class="flex flex-wrap items-center gap-3">
            <h1 id="cook-card-title" class="text-2xl font-bold tracking-tight text-text">{{ card.name }}</h1>
            <span
              data-part="card-state"
              :class="['rounded-md border px-2 py-0.5 text-xs font-semibold', sent ? 'border-success-border bg-success-soft text-success-text' : 'border-border bg-surface-muted text-text-body']"
              >{{ stateBadge }}</span
            >
          </div>
          <p data-part="count-title" class="text-sm text-text-muted">{{ execution.display_name }} · {{ execution.code }}</p>
        </div>
        <!-- Right under the title: lower on a phone, the bar at the foot covers it (Stock-Count 70, Revisão 2) -->
        <MeasureModeEntry v-if="mode.offered.value" :focused="mode.returned.value" class="w-full" @enter="mode.enter()" />
        <div class="flex flex-wrap items-center gap-4">
          <div class="flex flex-col items-start gap-0.5 sm:items-end">
            <SaveIndicator :state="tracker.indicator.value" :saved-at="tracker.lastSavedAt.value" />
            <p v-if="editable" class="text-xs text-text-muted">As medições são salvas automaticamente.</p>
          </div>
          <BaseButton v-if="canReadLabels || readingOpen" :variant="mode.offered.value ? 'secondary' : 'primary'" :leading-icon="ScanLine" @click="readingOpen = true">Ler etiquetas</BaseButton>
        </div>
      </header>

      <BaseAlert v-if="notice" floating tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="submitting.error.value ?? reopening.error.value" tone="danger" live>{{ submitting.error.value ?? reopening.error.value }}</BaseAlert>
      <BaseAlert v-if="execution.instructions" data-part="instructions" tone="info" title="Instruções">{{ execution.instructions }}</BaseAlert>
      <BaseAlert v-if="sent" data-part="sent-banner" tone="info">
        {{ sentText }}. O grupo está só para leitura.{{ canReopen ? ' Para corrigir, reabra o grupo.' : '' }}
        <template v-if="canReopen" #actions>
          <BaseButton data-part="reopen-card" variant="secondary" size="sm" @click="reopenOpen = true">Reabrir grupo</BaseButton>
        </template>
      </BaseAlert>
      <BaseAlert v-else-if="execution.status !== 'in_progress'" data-part="status-banner" tone="info">
        Contagem enviada ao administrador. As medições não podem mais ser alteradas.
      </BaseAlert>

      <div class="flex flex-col gap-1.5">
        <p data-part="card-progress" class="text-sm text-text-muted">
          <span class="text-base font-semibold text-text">{{ card.counted }} de {{ card.total }}</span> insumos
        </p>
        <BaseProgress :value="card.counted + card.excluded" :max="card.total" size="sm" :tone="sent ? 'success' : 'brand'" :label="`Progresso de ${card.name}`" class="w-full max-w-xs" />
      </div>

      <section ref="itemsCard" data-part="items-card" aria-labelledby="items-title" class="flex scroll-mt-28 flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <h2 id="items-title" class="sr-only">Itens do grupo</h2>
        <div data-part="items-toolbar" class="flex flex-col gap-3 border-b border-divider p-4 md:flex-row md:items-center">
          <div class="shrink-0">
            <BaseSegmentedControl
              :model-value="filters.tab === 'counted' ? 'all' : filters.tab"
              :options="tabs"
              legend="Itens do grupo"
              block
              wrap
              @update:model-value="setFilter({ tab: $event as ItemsTab })"
            />
          </div>
          <BaseInput
            v-model="searchText"
            type="search"
            :leading-icon="Search"
            :maxlength="SEARCH_MAX"
            placeholder="Buscar por nome ou código..."
            aria-label="Buscar itens"
            clearable
            clear-label="Limpar busca"
            class="w-full min-w-0 md:flex-1"
          />
        </div>
        <div class="flex flex-col gap-3 p-4">
          <div v-if="items.isPending.value" class="flex flex-col gap-3" aria-busy="true">
            <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-28" />
          </div>
          <template v-else-if="page && page.data.length > 0">
            <div class="flex flex-col gap-3" :aria-busy="items.isPlaceholderData.value">
              <MeasureItemCard
                v-for="item in page.data"
                :key="item.id"
                :execution-id="executionId"
                :item="item"
                :editable="editable"
                :on-saved="replaceItem"
                @execution-changed="detail.refetch()"
              />
            </div>
            <BaseTableFooter
              v-if="page.meta.total_pages > 1"
              :page="filters.page"
              :page-size="ITEMS_PAGE_SIZE"
              :count="page.data.length"
              :total="page.meta.total_items"
              :noun="(n: number) => (n === 1 ? 'item' : 'itens')"
              @update:page="setPage"
            />
          </template>
          <BaseEmptyState v-else-if="filters.search" title="Nenhum item encontrado" description="Nenhum item deste grupo combina com a busca." :icon="Search" as="h3" />
          <BaseEmptyState
            v-else-if="filters.tab === 'pending'"
            title="Nenhum item pendente"
            description="Todos os itens deste grupo já foram medidos."
            :icon="ListChecks"
            as="h3"
          >
            <template #actions>
              <BaseButton variant="secondary" @click="setFilter({ tab: 'all' })">Ver todos os itens</BaseButton>
            </template>
          </BaseEmptyState>
          <BaseEmptyState v-else title="Nenhum item neste grupo" description="Os itens deste grupo saíram da contagem." :icon="ListChecks" as="h3" />
        </div>
      </section>

      <BaseActionBar v-if="editable" data-part="cook-card-footer" label="Ações do grupo">
        <template #status>
          <span data-part="card-missing" class="block">{{ missing > 0 ? `Faltam ${plural(missing, 'insumo', 'insumos')}.` : 'Todos os insumos estão medidos.' }}</span>
        </template>
        <template #end>
          <BaseButton data-part="submit-card" size="sm" :leading-icon="Send" :loading="submitting.pending.value" @click="send">Enviar grupo</BaseButton>
        </template>
      </BaseActionBar>

      <CountLabelReadingDialog v-if="canReadLabels || readingOpen" v-model:open="readingOpen" :execution-id="executionId" />
    </template>

    <template v-if="execution && card">
      <ReopenCardDialog v-model:open="reopenOpen" :name="card.name" :pending="reopening.pending.value" @confirm="confirmReopen" />
      <SubmitCardDialog v-model:open="sendOpen" :card="card" :pending="submitting.pending.value" @confirm="confirmSend" />
      <SubmitPendingDialog
        v-model:open="pendingOpen"
        subject="card"
        :pending-count="missing"
        :items="(pendingItems.data.value?.data ?? []).map((item) => ({ name: item.item.name, semi: item.item.kind === 'semi_prepared' }))"
        :loading="pendingItems.isPending.value"
        @view-pending="viewPending"
      />
    </template>

    <BaseConfirmDialog
      v-model:open="confirmLeave"
      title="Há medições que ainda não foram salvas. Sair mesmo assim?"
      confirm-label="Sair"
      cancel-label="Continuar medindo"
      tone="danger"
      @confirm="leave"
    >
      O que não foi salvo se perde.
    </BaseConfirmDialog>
  </section>
</template>
