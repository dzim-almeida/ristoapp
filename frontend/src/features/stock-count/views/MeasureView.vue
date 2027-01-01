<script setup lang="ts">
import { ArrowLeft, ArrowRight, Info, ListChecks, RefreshCw, ScanLine, Search, SearchX, Send, TriangleAlert, UserRound } from '@lucide/vue'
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
import ExecutionHeaderCard from '../components/ExecutionHeaderCard.vue'
import ExecutionStatusBanner from '../components/ExecutionStatusBanner.vue'
import MeasureItemCard from '../components/MeasureItemCard.vue'
import ReopenCardDialog from '../components/ReopenCardDialog.vue'
import MeasureMode from '../components/MeasureMode.vue'
import MeasureModeEntry from '../components/MeasureModeEntry.vue'
import SaveIndicator from '../components/SaveIndicator.vue'
import SubmitCardDialog from '../components/SubmitCardDialog.vue'
import SubmitPendingDialog from '../components/SubmitPendingDialog.vue'
import { useAssignCard } from '../composables/useAssignCard'
import { useAssignExecution } from '../composables/useAssignExecution'
import { useExecution } from '../composables/useExecution'
import { useExecutionItems, useItemsFilters } from '../composables/useExecutionItems'
import { useReopenCard } from '../composables/useReopenCard'
import { useMeasureLeaveGuard } from '../composables/useMeasureLeaveGuard'
import { useMeasureMode } from '../composables/useMeasureMode'
import { provideSaveTracker } from '../composables/useSaveTracker'
import { usePhone } from '../composables/useScreen'
import { useSubmitCard } from '../composables/useSubmitCard'
import { ALL_ITEMS_GROUP, EXECUTION_ROUTE_NAME, ITEMS_PAGE_SIZE, MEASURE_ROUTE_NAME, OVERVIEW_ROUTE_NAME, SEARCH_MAX, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { ItemsTab } from '../types'
import { canReopenCard, canSubmitCard, cardSubmittedText, executionTitle, groupAfter, groupDone, isCardResponsible, nextToMeasure } from '../utils'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
// Phones keep the save state fixed at the top (frame 20)
const phone = usePhone()
const isAdmin = computed(() => auth.hasRole('admin'))
const now = new Date()

const executionId = computed(() => (typeof route.params.executionId === 'string' ? route.params.executionId : ''))
const groupId = computed(() => (typeof route.params.groupId === 'string' ? route.params.groupId : ALL_ITEMS_GROUP))
const detail = useExecution(computed(() => executionId.value || null))
const execution = computed(() => detail.data.value ?? null)

const { filters, searchText, setFilter, setPage } = useItemsFilters()
const { items, replaceItem } = useExecutionItems(executionId, groupId, filters)
const page = computed(() => items.data.value)

// Every card reports its save state here (§9.5); the last save of the API until the first answer
const tracker = provideSaveTracker()
watch(
  () => execution.value?.last_saved_at,
  (savedAt) => {
    if (savedAt && !tracker.lastSavedAt.value) tracker.lastSavedAt.value = savedAt
  },
  { immediate: true },
)

const notFound = computed(() => detail.isError.value && toApiError(detail.error.value).code === 'EXECUTION_NOT_FOUND')
const loadFailed = computed(() => (detail.isError.value && !notFound.value) || items.isError.value)

/** The frozen group, or every item of an execution without groups (D9). */
const group = computed(() => {
  const current = execution.value
  if (!current) return null
  if (groupId.value === ALL_ITEMS_GROUP) {
    const { total, counted, excluded } = current.progress
    return { name: 'Insumos da contagem', total, counted, excluded }
  }
  return current.groups.find((candidate) => candidate.id === groupId.value) ?? null
})
const userId = computed(() => auth.user?.id)
const isResponsible = computed(() => execution.value?.responsible.id === userId.value)
/** The real card of the route; null in a count without cards (the plain single card). */
const card = computed(() => (execution.value && groupId.value !== ALL_ITEMS_GROUP ? (execution.value.groups.find((candidate) => candidate.id === groupId.value) ?? null) : null))
const cardsCount = computed(() => execution.value?.groups.length ?? 0)
/** Who measures: the responsible of the card; in a count without cards, of the count (Stock-Count 56 §8.8). */
const isCardMine = computed(() => (card.value ? isCardResponsible(card.value, userId.value) : cardsCount.value === 0 && isResponsible.value))
const submitted = computed(() => card.value?.submitted_at != null)
const editable = computed(() => execution.value?.status === 'in_progress' && !submitted.value && isCardMine.value)
const canReopen = computed(() => execution.value !== null && card.value !== null && canReopenCard(card.value, execution.value, userId.value, isAdmin.value))
/** The banner of the card: sent, someone else's, or from before the cards (Stock-Count 56 §8.8). */
const cardBanner = computed(() => {
  const current = execution.value
  const target = card.value
  if (!current || !target) return null
  if (target.submitted_at !== null) {
    // Who may take it back, while the count is not finalized (Stock-Count 71); afterwards, the recount
    let fix = ''
    if (canReopen.value) fix = ' Para corrigir, reabra o grupo.'
    else if (current.status === 'in_progress') fix = ` Para corrigir, ${target.responsible ? `${target.responsible.name} ou ` : ''}o administrador pode reabrir o grupo.`
    else if (current.status === 'awaiting_validation') fix = ' Para corrigir, o administrador pede a recontagem.'
    return { tone: 'info' as const, text: `${cardSubmittedText(target, now) ?? 'Grupo enviado'}. O grupo está só para leitura.${fix}`, assume: false }
  }
  if (current.status !== 'in_progress' || isCardMine.value) return null
  if (target.responsible === null) {
    return {
      tone: 'neutral' as const,
      text: 'Sem responsável gravado. Este grupo é de uma contagem anterior à divisão por responsável.',
      assume: isAdmin.value,
    }
  }
  if (isAdmin.value) return { tone: 'warning' as const, text: `Este grupo é de ${target.responsible.name}. Só o responsável mede.`, assume: true }
  return {
    tone: 'warning' as const,
    text: `Este grupo é de ${target.responsible.name}. Só o responsável mede. Peça ao administrador para atribuí-lo a você.`,
    assume: false,
  }
})
const openCount = computed(() => execution.value?.modality === 'open' && execution.value.status === 'in_progress')
const blindCount = computed(() => execution.value?.modality === 'blind' && execution.value.status === 'in_progress')
// "Ler etiquetas" here too (E05b): the reading is for the whole count, from any group. It looks at every item
// of the count, not at the page in view: a filter, a search or a group without semi-prepared items must not hide it
const allItems = useQuery({
  queryKey: computed(() => stockCountKeys.allItems(executionId.value)),
  queryFn: () => stockCountService.listAllExecutionItems(executionId.value),
  enabled: computed(() => editable.value && executionId.value !== ''),
})
const canReadLabels = computed(() => editable.value && (allItems.data.value ?? []).some((item) => item.item.kind === 'semi_prepared'))
const readingOpen = ref(false)

const tabs = computed(() => {
  const current = group.value
  if (!current) return []
  const pending = Math.max(current.total - current.counted - current.excluded, 0)
  return [
    { value: 'all', label: `Todos (${current.total})` },
    { value: 'pending', label: `Pendentes (${pending})` },
    { value: 'counted', label: `Contados (${current.counted})` },
  ]
})
// The folded card is one line: who counts, how, which count and how far this group is (Figma 1881)
const stripSummary = computed(() => {
  const current = execution.value
  const target = group.value
  if (!current || !target) return ''
  const modality = current.modality === 'blind' ? 'Contagem cega' : 'Contagem aberta'
  // A count without a name has the code as title: it is said once ("CT-0042", not "CT-0042, CT-0042")
  const origin = current.name === null ? current.code : `${current.code}, ${executionTitle(current)}`
  return [current.responsible.name, modality, origin, `${target.counted} de ${target.total} insumos neste grupo`].join(' · ')
})
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`

// "Assumir contagem" of the banner (the admin)
const assigning = useAssignExecution()
const assigningCard = useAssignCard()
const submittingCard = useSubmitCard()
const reopening = useReopenCard()
const reopenOpen = ref(false)
const notice = ref<string | null>(null)
async function assume(): Promise<void> {
  if (auth.user) notice.value = await assigning.assign(executionId.value, auth.user.id)
}
/** "Assumir grupo": the admin assigns the card to himself. */
async function assumeCard(): Promise<void> {
  if (auth.user && card.value) notice.value = await assigningCard.assign(executionId.value, card.value, auth.user.id, auth.user.id)
}

// --- "Enviar grupo" at the foot of the card (Stock-Count 56 §8.8) -----------------------------------
const canSend = computed(() => execution.value !== null && card.value !== null && isCardMine.value && canSubmitCard(card.value, execution.value, userId.value, isAdmin.value))
const sendOpen = ref(false)
const pendingOpen = ref(false)
const pendingItems = useQuery({
  queryKey: computed(() => [...stockCountKeys.pendingItems(executionId.value), groupId.value] as const),
  queryFn: () => stockCountService.listExecutionItems(executionId.value, { groupId: groupId.value, status: 'pending', search: '', page: 1, pageSize: 6 }),
  enabled: pendingOpen,
})
function send(): void {
  // With items left the API is not called: the dialog names them (§8.6)
  if (groupPending.value > 0) pendingOpen.value = true
  else sendOpen.value = true
}
async function confirmSend(): Promise<void> {
  const target = card.value
  if (!target) return
  const message = await submittingCard.submit(executionId.value, target)
  sendOpen.value = false
  if (submittingCard.pendingDialog.value) {
    submittingCard.pendingDialog.value = false
    pendingOpen.value = true
    return
  }
  // The measure mode stays open: its end of the group says it was sent
  if (message && !mode.active.value) void router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: executionId.value }, state: { notice: message } })
}
async function confirmReopen(): Promise<void> {
  if (!card.value) return
  notice.value = await reopening.reopen(executionId.value, card.value)
  reopenOpen.value = false
}
const itemsCard = useTemplateRef<HTMLElement>('itemsCard')
/** The filter keeps the position (NAV-01, Revisão 8), and the dialog opens from the foot: the screen goes to the list. */
async function viewPendingItems(): Promise<void> {
  pendingOpen.value = false
  if (mode.active.value) return modeScreen.value?.measurePending()
  await setFilter({ tab: 'pending' })
  await nextTick()
  itemsCard.value?.scrollIntoView({ block: 'start' })
}

// --- the measure mode of the phone (Stock-Count 70) --------------------------------------------------
const mode = useMeasureMode(editable)
const modeScreen = useTemplateRef<InstanceType<typeof MeasureMode>>('modeScreen')
/** The group left the hands of the person with the mode open: sent, reassigned or the count moved on. */
const modeClosed = computed(() => {
  if (editable.value) return null
  if (submitted.value && card.value) return { title: 'Grupo enviado', text: `${cardSubmittedText(card.value, now) ?? 'Grupo enviado'}. O grupo está só para leitura.` }
  return { title: 'Este grupo não está mais com você', text: cardBanner.value?.text ?? 'A contagem mudou de situação.' }
})
const modeNext = computed(() => {
  const current = execution.value
  if (current?.status !== 'in_progress') return null
  return nextToMeasure(current.groups.filter((candidate) => candidate.id === groupId.value || isCardResponsible(candidate, userId.value)), groupId.value)
})
function nextInMode(): void {
  if (modeNext.value) void mode.openGroup({ name: MEASURE_ROUTE_NAME, params: { executionId: executionId.value, groupId: modeNext.value.id } })
}
// The list under the mode was read before what the mode saved
watch(mode.active, (isActive) => {
  if (!isActive) void items.refetch()
})

// --- leaving with a measurement not saved -----------------------------------------------------------
const { confirmLeave, leave } = useMeasureLeaveGuard(tracker, { param: 'groupId', mode: mode.active, commit: () => modeScreen.value?.commit(), lost: () => !editable.value })

// --- the foot of the group: the next group, once this one is done (Stock-Count 41) ----------------------
/** The group after this one in the list; none in the last group nor in a count without groups. */
const nextGroup = computed(() => (execution.value && groupId.value !== ALL_ITEMS_GROUP ? groupAfter(execution.value.groups, groupId.value) : null))
const groupPending = computed(() => (group.value ? Math.max(group.value.total - group.value.counted - group.value.excluded, 0) : 0))
const groupFinished = computed(() => (group.value ? groupDone(group.value) : false))
/** A count that cannot be edited here (read only) has nothing to finish: the next group is just a link. */
const canAdvance = computed(() => groupFinished.value || !editable.value)
function goNext(): void {
  const next = nextGroup.value
  if (next) void router.push({ name: MEASURE_ROUTE_NAME, params: { executionId: executionId.value, groupId: next.id } })
}

// Without an id (never in the app; a story before its route) the link goes to the overview
const progressRoute = computed<RouteLocationRaw>(() =>
  executionId.value ? { name: EXECUTION_ROUTE_NAME, params: { executionId: executionId.value } } : { name: OVERVIEW_ROUTE_NAME },
)
</script>

<template>
  <section aria-labelledby="measure-title" class="flex flex-col gap-6">
    <RouterLink
      :to="progressRoute"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar ao progresso
    </RouterLink>

    <template v-if="notFound || (execution && !group)">
      <h1 id="measure-title" class="sr-only">Medição</h1>
      <BaseEmptyState title="Contagem não encontrada" description="Ela pode ter sido removida ou não pertence a esta empresa." :icon="SearchX">
        <template #actions>
          <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Voltar para Contagem</BaseButton>
        </template>
      </BaseEmptyState>
    </template>

    <!-- Before the failure of the list: a reading that fails behind it does not close the mode -->
    <template v-else-if="mode.active.value && execution && group">
      <h1 id="measure-title" class="sr-only">Medição</h1>
      <MeasureMode
        ref="modeScreen"
        :key="groupId"
        :execution-id="executionId"
        :group-id="groupId"
        :group-name="group.name"
        :tracker="tracker"
        :closed="modeClosed"
        :can-send="canSend"
        :sending="submittingCard.pending.value"
        :send-error="submittingCard.error.value"
        :next-group-name="modeNext?.name ?? null"
        :on-saved="replaceItem"
        @exit="mode.exit()"
        @next-group="nextInMode"
        @send="sendOpen = true"
        @execution-changed="detail.refetch()"
      />
    </template>

    <div v-else-if="loadFailed" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="measure-title" class="sr-only">Medição</h1>
      <BaseEmptyState title="Não foi possível carregar a contagem" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="detail.refetch(), items.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="!execution || !group" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="measure-title" class="sr-only">Medição</h1>
      <BaseSkeleton width="w-72" height="h-8" />
      <BaseSkeleton width="w-full" height="h-24" />
      <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-28" />
    </div>

    <template v-else>
      <header class="flex flex-wrap items-center justify-between gap-4">
        <div class="flex flex-wrap items-center gap-3">
          <h1 id="measure-title" class="text-2xl font-bold tracking-tight text-text">{{ group.name }}</h1>
          <span data-part="code" class="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-xs text-text-body">{{ execution.code }}</span>
        </div>
        <!-- Right under the title: lower on a phone, the bar at the foot covers it (Stock-Count 70, Revisão 2) -->
        <MeasureModeEntry v-if="mode.offered.value" :focused="mode.returned.value" class="w-full" @enter="mode.enter()" />
        <div class="flex flex-wrap items-center gap-4">
          <div v-if="!phone" class="flex flex-col items-start gap-0.5 sm:items-end">
            <SaveIndicator :state="tracker.indicator.value" :saved-at="tracker.lastSavedAt.value" />
            <p class="text-xs text-text-muted">As medições são salvas automaticamente.</p>
          </div>
          <BaseButton v-if="canReadLabels || readingOpen" :variant="mode.offered.value ? 'secondary' : 'primary'" :leading-icon="ScanLine" @click="readingOpen = true">Ler etiquetas da contagem</BaseButton>
        </div>
      </header>
      <!-- Phones: the save state stays in sight under the top bar while the items scroll (frame 20) -->
      <div
        v-if="phone"
        data-part="save-bar"
        class="sticky top-16 z-10 -mx-4 flex min-h-10 flex-wrap items-center justify-between gap-x-3 gap-y-0.5 border-b border-border bg-surface/95 px-4 py-2 backdrop-blur"
      >
        <SaveIndicator :state="tracker.indicator.value" :saved-at="tracker.lastSavedAt.value" />
        <p class="text-xs text-text-muted">As medições são salvas automaticamente.</p>
      </div>

      <BaseAlert v-if="notice" floating tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="assigning.error.value ?? assigningCard.error.value ?? submittingCard.error.value ?? reopening.error.value" tone="danger" live>
        {{ assigning.error.value ?? assigningCard.error.value ?? submittingCard.error.value ?? reopening.error.value }}
      </BaseAlert>
      <ExecutionStatusBanner :execution="execution" :is-responsible="isResponsible" :is-admin="isAdmin" :user-id="userId" measure @assume="assume" />
      <BaseAlert v-if="cardBanner" data-part="card-banner" :tone="cardBanner.tone" :icon="UserRound" live>
        {{ cardBanner.text }}
        <template v-if="cardBanner.assume || canReopen" #actions>
          <BaseButton v-if="canReopen" data-part="reopen-card" variant="secondary" size="sm" @click="reopenOpen = true">Reabrir grupo</BaseButton>
          <BaseButton v-else variant="secondary" size="sm" :loading="assigningCard.pending.value" @click="assumeCard">Assumir grupo</BaseButton>
        </template>
      </BaseAlert>

      <ExecutionHeaderCard :execution="execution" :now="now" compact collapsible :summary="stripSummary">
        <template #progress>
          <span class="flex flex-col gap-1.5">
            <span data-part="group-progress" class="text-sm text-text-muted"
              ><span class="text-base font-semibold text-text">{{ group.counted }} de {{ group.total }}</span> insumos</span
            >
            <BaseProgress :value="group.counted + group.excluded" :max="group.total" size="sm" :tone="submitted ? 'success' : 'brand'" :label="`Progresso de ${group.name}`" class="w-32" />
          </span>
        </template>
      </ExecutionHeaderCard>

      <p v-if="openCount" data-part="open-notice" class="flex items-start gap-2 rounded-xl border border-info-border bg-info-soft px-4 py-3 text-sm text-info">
        <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />Contagem aberta: o estoque atual aparece em cada insumo. Cada etiqueta lida entra no insumo dela, de qualquer grupo.
      </p>
      <p v-else-if="blindCount" data-part="blind-notice" class="flex items-start gap-2 rounded-xl border border-info-border bg-info-soft px-4 py-3 text-sm text-info">
        <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />Contagem cega: o estoque atual não aparece. Cada etiqueta lida entra no insumo dela, de qualquer grupo.
      </p>
      <CountLabelReadingDialog v-if="canReadLabels || readingOpen" v-model:open="readingOpen" :execution-id="executionId" />

      <!-- One card: the tabs and the search at the top, the items under them (option B2 of the Figma,
           Stock-Count 14 item 8). The search takes all the room left in the row; on phones it goes under the tabs -->
      <section ref="itemsCard" data-part="items-card" aria-labelledby="items-title" class="flex scroll-mt-28 flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <h2 id="items-title" class="sr-only">Itens do grupo</h2>
        <div data-part="items-toolbar" class="flex flex-col gap-3 border-b border-divider p-4 md:flex-row md:items-center">
          <!-- On a phone the three tabs share the width and wrap into two lines when they must: a sideways scroll
               hid "Contados" with no sign that there was more (responsive review 2026-12-14) -->
          <div :class="phone ? 'shrink-0' : '-mx-1 shrink-0 overflow-x-auto px-1 pb-1 md:pb-0'">
            <BaseSegmentedControl
              :model-value="filters.tab"
              :options="tabs"
              legend="Itens do grupo"
              :block="phone"
              :wrap="phone"
              :class="phone ? undefined : 'w-max max-w-none!'"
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
          <BaseEmptyState
            v-else-if="filters.search"
            title="Nenhum item encontrado"
            description="Nenhum item deste grupo combina com a busca."
            :icon="Search"
            as="h3"
          />
          <BaseEmptyState
            v-else-if="filters.tab === 'pending'"
            title="Nenhum item pendente"
            description="Todos os itens deste grupo já foram contados."
            :icon="ListChecks"
            as="h3"
          >
            <template #actions>
              <BaseButton variant="secondary" @click="setFilter({ tab: 'all' })">Ver todos os itens</BaseButton>
            </template>
          </BaseEmptyState>
          <BaseEmptyState v-else-if="filters.tab === 'counted'" title="Nenhum item contado" description="Os itens medidos aparecem aqui." :icon="ListChecks" as="h3">
            <template #actions>
              <BaseButton variant="secondary" @click="setFilter({ tab: 'all' })">Ver todos os itens</BaseButton>
            </template>
          </BaseEmptyState>
          <BaseEmptyState v-else title="Nenhum item neste grupo" description="Os itens deste grupo saíram da contagem." :icon="ListChecks" as="h3" />
        </div>
      </section>

      <!-- The foot of the group: "Próximo grupo" opens once every item of this one is counted; "Voltar ao progresso" is
           the alternative. In the last group, with it done, the way back becomes the primary action (UI 18, Stock-Count 41) -->
      <BaseActionBar data-part="measure-actions" label="Ações do grupo">
        <template v-if="nextGroup || !canAdvance || canSend" #start>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="router.push(progressRoute)">Voltar ao progresso</BaseButton>
        </template>
        <template #status>
          <span data-part="item-total" class="block">{{ plural(group.total, 'item neste grupo', 'itens neste grupo') }}</span>
          <span v-if="!canAdvance" data-part="group-missing" class="block text-xs text-text-muted">
            {{ plural(groupPending, 'item pendente', 'itens pendentes') }} para concluir este grupo.
          </span>
          <!-- The name of the next group for screen readers: the title of a button is not reliably read -->
          <span v-if="nextGroup" id="next-group-name" class="sr-only">Próximo grupo: {{ nextGroup.name }}</span>
        </template>
        <template #end>
          <BaseButton
            v-if="nextGroup"
            data-part="next-group"
            size="sm"
            :variant="canSend ? 'secondary' : 'primary'"
            :trailing-icon="ArrowRight"
            :disabled="!canAdvance"
            aria-describedby="next-group-name"
            :title="nextGroup.name"
            @click="goNext"
          >
            Próximo grupo
          </BaseButton>
          <BaseButton v-else-if="canAdvance && !canSend" data-part="back-to-progress" size="sm" :leading-icon="ArrowLeft" @click="router.push(progressRoute)">
            Voltar ao progresso
          </BaseButton>
          <BaseButton v-if="canSend" data-part="submit-card" size="sm" :leading-icon="Send" :loading="submittingCard.pending.value" @click="send">
            Enviar grupo
          </BaseButton>
        </template>
      </BaseActionBar>
    </template>

    <template v-if="execution && card">
      <ReopenCardDialog v-model:open="reopenOpen" :name="card.name" :pending="reopening.pending.value" @confirm="confirmReopen" />
      <SubmitCardDialog v-model:open="sendOpen" :card="card" :pending="submittingCard.pending.value" @confirm="confirmSend" />
      <SubmitPendingDialog
        v-model:open="pendingOpen"
        subject="card"
        :pending-count="groupPending"
        :items="(pendingItems.data.value?.data ?? []).map((item) => ({ name: item.item.name, semi: item.item.kind === 'semi_prepared' }))"
        :loading="pendingItems.isPending.value"
        @view-pending="viewPendingItems"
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
