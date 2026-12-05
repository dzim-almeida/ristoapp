<script setup lang="ts">
import { ArrowLeft, ArrowRight, CalendarX, EllipsisVertical, Info, Pause, Pencil, Play, RefreshCw, SearchX, TriangleAlert } from '@lucide/vue'
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseDialog,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseEmptyState,
  BaseField,
  BaseIconButton,
  BaseSelect,
  BaseSkeleton,
  BaseTableFooter,
  type SelectOption,
} from '@/shared/components'

import CancelDayDialog from '../components/CancelDayDialog.vue'
import RoutineHeaderCard from '../components/RoutineHeaderCard.vue'
import RoutineHistoryTable from '../components/RoutineHistoryTable.vue'
import { useCancelDay } from '../composables/useCancelDay'
import { useExecution } from '../composables/useExecution'
import { useHistoryFilters } from '../composables/useHistoryFilters'
import { useResponsibles } from '../composables/useResponsibles'
import { useRoutine } from '../composables/useRoutine'
import { useRoutineHistory } from '../composables/useRoutineHistory'
import { readRoutineNotice as readNotice, type RoutineNotice } from '../composables/useSaveRoutine'
import { useSetRoutineStatus } from '../composables/useSetRoutineStatus'
import { useStartOccurrence } from '../composables/useStartOccurrence'
import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, PAGE_SIZE, ROUTINE_EDIT_ROUTE_NAME } from '../constants'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const isAdmin = computed(() => auth.hasRole('admin'))
const now = new Date()

const routineId = computed(() => (typeof route.params.routineId === 'string' ? route.params.routineId : ''))
const detail = useRoutine(computed(() => routineId.value || null))
const routine = computed(() => detail.data.value ?? null)
const openExecution = useExecution(computed(() => routine.value?.open_execution?.id ?? null))

const { filters, hasActiveFilters, setFilter, setPage, clear } = useHistoryFilters()
const history = useRoutineHistory(routineId, filters, now)
const responsibles = useResponsibles(isAdmin)

const status = useSetRoutineStatus()
const starting = useStartOccurrence()
const cancelling = useCancelDay()

const success = (text: string | null): RoutineNotice | null => (text ? { text, tone: 'success' } : null)

// The notice of the form that saved, carried in the navigation state (§10); read once
// ({ text, tone } since Stock-Count 26: the routine of all items saves with an informative notice)
const notice = ref<RoutineNotice | null>(readNotice(router.options.history.state?.notice))
if (notice.value) router.options.history.replace(route.fullPath, { ...router.options.history.state, notice: null })

const notFound = computed(() => detail.isError.value && toApiError(detail.error.value).code === 'ROUTINE_NOT_FOUND')
const loadFailed = computed(() => detail.isError.value && !notFound.value)
const paused = computed(() => routine.value?.status === 'paused')
const canEdit = computed(() => isAdmin.value && router.hasRoute(ROUTINE_EDIT_ROUTE_NAME))

// --- the primary action (D3): continue the open execution, or start the startable date ------------
/** The stockist continues only the counts that are theirs (frame 13). */
const canContinue = computed(() => {
  const open = routine.value?.open_execution
  if (!open || !router.hasRoute(EXECUTION_ROUTE_NAME)) return false
  if (isAdmin.value) return true
  const responsibleId = openExecution.data.value?.responsible.id ?? routine.value?.default_responsible.id
  return responsibleId === auth.user?.id
})
const canStart = computed(() => !routine.value?.open_execution && Boolean(routine.value?.can_start && routine.value.startable_date))

function continueCount(): void {
  const open = routine.value?.open_execution
  if (open) void router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: open.id } })
}

const alert = ref<string | null>(null)
async function start(responsibleId?: string): Promise<void> {
  if (!routine.value) return
  alert.value = null
  await starting.start(routine.value, responsibleId)
  if (starting.error.value && !starting.needsResponsible.value) {
    alert.value = starting.error.value
    void detail.refetch()
  }
}

// "Quem conta?": the default responsible was disabled (§9.6); only the admin chooses
const chosenResponsible = ref<string | null>(null)
const responsibleOptions = computed<SelectOption[]>(() =>
  (responsibles.data.value ?? []).map((person) => ({ value: person.id, label: person.name })),
)
const askResponsible = computed({
  get: () => starting.needsResponsible.value,
  set: (value: boolean) => {
    starting.needsResponsible.value = value
    if (!value) chosenResponsible.value = null
  },
})

// --- the menu (admin): pause or resume, cancel the day -----------------------------------------
async function toggleStatus(): Promise<void> {
  if (!routine.value) return
  alert.value = null
  notice.value = success(await status.setStatus(routine.value, paused.value ? 'active' : 'paused'))
}

const cancelOpen = ref(false)
async function cancelDay(reason: string): Promise<void> {
  const current = routine.value
  if (!current?.startable_date) return
  notice.value = success(await cancelling.cancel(current.id, current.startable_date, reason))
  cancelOpen.value = false
  if (cancelling.error.value) alert.value = cancelling.error.value
}

const page = computed(() => history.data.value)
</script>

<template>
  <section aria-labelledby="routine-title" class="flex flex-col gap-6">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <h1 v-if="notFound" id="routine-title" class="sr-only">Rotina</h1>
    <BaseEmptyState
      v-if="notFound"
      title="Rotina não encontrada"
      description="A rotina pode ter sido removida do endereço ou não pertence a este restaurante."
      :icon="SearchX"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Voltar para Contagem</BaseButton>
      </template>
    </BaseEmptyState>

    <div v-else-if="loadFailed" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <h1 id="routine-title" class="sr-only">Rotina</h1>
      <BaseEmptyState
        title="Não foi possível carregar a rotina"
        description="Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador."
        :icon="TriangleAlert"
      >
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="detail.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="!routine" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="routine-title" class="sr-only">Rotina</h1>
      <BaseSkeleton width="w-72" height="h-8" />
      <BaseSkeleton width="w-full" height="h-20" />
      <BaseSkeleton width="w-full" height="h-20" />
      <BaseSkeleton width="w-full" height="h-64" />
    </div>

    <template v-else>
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-3">
            <h1 id="routine-title" class="text-2xl font-bold tracking-tight text-text">{{ routine.name }}</h1>
            <BaseBadge data-part="routine-status" :tone="paused ? 'neutral' : 'success'" shape="pill" size="sm" uppercase dot>
              {{ paused ? 'Pausada' : 'Ativa' }}
            </BaseBadge>
          </div>
          <p v-if="routine.instructions" data-part="instructions" class="mt-1 max-w-2xl text-sm whitespace-pre-line text-text-muted">
            {{ routine.instructions }}
          </p>
        </div>
        <div class="flex w-full flex-wrap items-center gap-3 sm:w-auto">
          <BaseDropdownMenu v-if="isAdmin" align="end" width="md">
            <template #trigger>
              <BaseIconButton :icon="EllipsisVertical" :label="`Ações da rotina ${routine.name}`" data-part="routine-menu" />
            </template>
            <BaseDropdownMenuItem :icon="paused ? Play : Pause" @select="toggleStatus">
              {{ paused ? 'Retomar rotina' : 'Pausar rotina' }}
            </BaseDropdownMenuItem>
            <BaseDropdownMenuItem v-if="routine.startable_date && !routine.open_execution" :icon="CalendarX" @select="cancelOpen = true">
              Cancelar o dia
            </BaseDropdownMenuItem>
          </BaseDropdownMenu>
          <BaseButton
            v-if="canEdit"
            variant="secondary"
            :leading-icon="Pencil"
            class="flex-1 whitespace-nowrap sm:flex-none"
            @click="router.push({ name: ROUTINE_EDIT_ROUTE_NAME, params: { routineId: routine.id } })"
          >
            Editar rotina
          </BaseButton>
          <BaseButton v-if="canContinue" :leading-icon="ArrowRight" class="basis-full whitespace-nowrap sm:basis-auto" @click="continueCount">Continuar contagem</BaseButton>
          <BaseButton
            v-else-if="canStart"
            :leading-icon="Play"
            :loading="starting.pending.value"
            class="basis-full whitespace-nowrap sm:basis-auto"
            @click="start()"
          >
            Iniciar
          </BaseButton>
        </div>
      </header>

      <!-- The informative notice (Stock-Count 26, L03): the blue box of the routine previews; BaseAlert has no info tone -->
      <p
        v-if="notice?.tone === 'info'"
        data-part="notice"
        role="status"
        class="flex items-start gap-2 rounded-xl border border-info-border bg-info-soft px-4 py-3 text-sm text-info"
      >
        <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />{{ notice.text }}
      </p>
      <BaseAlert v-else-if="notice" data-part="notice" tone="success" live>{{ notice.text }}</BaseAlert>
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <BaseAlert v-if="status.error.value" tone="danger" live>{{ status.error.value }}</BaseAlert>
      <BaseAlert v-if="paused" data-part="paused-notice" tone="warning" :icon="Pause">
        Rotina pausada. Nenhuma nova ocorrência será gerada; as já gravadas permanecem.
      </BaseAlert>

      <RoutineHeaderCard :routine="routine" :execution="openExecution.data.value ?? null" />

      <section aria-labelledby="history-title" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <div class="p-5">
          <h2 id="history-title" class="text-base font-semibold text-text">Histórico de contagens</h2>
          <p class="mt-0.5 text-sm text-text-muted">Contagens desta rotina, da mais recente para a mais antiga.</p>
        </div>
        <RoutineHistoryTable
          :executions="history.isError.value ? [] : (page?.data ?? [])"
          :now="now"
          :filters="filters"
          :responsibles="responsibles.data.value ?? []"
          :loading="history.isPending.value"
          :busy="history.isPlaceholderData.value"
          :error="history.isError.value"
          :has-filters="hasActiveFilters"
          @retry="history.refetch()"
          @clear-filters="clear"
          @change="setFilter"
        />
        <BaseTableFooter
          v-if="page && !history.isError.value && page.data.length > 0"
          :page="filters.page"
          :page-size="PAGE_SIZE"
          :count="page.data.length"
          :total="page.meta.total_items"
          :noun="(n: number) => (n === 1 ? 'contagem' : 'contagens')"
          @update:page="setPage"
        />
      </section>

      <CancelDayDialog
        v-if="routine.startable_date"
        v-model:open="cancelOpen"
        :routine-name="routine.name"
        :date="routine.startable_date"
        :overdue="routine.overdue_date === routine.startable_date"
        :pending="cancelling.pending.value"
        @confirm="cancelDay"
      />
      <BaseDialog v-model:open="askResponsible" title="Quem conta?" description="O responsável padrão foi desativado. Escolha outro.">
        <div class="flex flex-col gap-4">
          <BaseField label="Responsável" required>
            <BaseSelect
              :model-value="chosenResponsible"
              :options="responsibleOptions"
              placeholder="Escolha quem conta"
              @update:model-value="chosenResponsible = $event as string | null"
            />
          </BaseField>
          <BaseAlert v-if="starting.error.value" tone="danger" live>{{ starting.error.value }}</BaseAlert>
        </div>
        <template #footer>
          <BaseButton variant="secondary" @click="askResponsible = false">Cancelar</BaseButton>
          <BaseButton :disabled="!chosenResponsible" :loading="starting.pending.value" @click="start(chosenResponsible!)">Iniciar</BaseButton>
        </template>
      </BaseDialog>
    </template>
  </section>
</template>
