<script setup lang="ts">
import { ClipboardCheck, ClipboardList, LayoutGrid, Package, Plus, RefreshCw, Search, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseAvatar, BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { usePhone } from '../composables/useScreen'
import { AD_HOC_ROUTE_NAME, FREQUENCY_LABELS, ROUTINE_NEW_ROUTE_NAME, ROUTINE_ROUTE_NAME } from '../constants'
import type { RoutineListEntry } from '../types'
import { occurrenceText, routineSituation, scheduleText } from '../utils'
import RoutineRowMenu from './RoutineRowMenu.vue'
import StatusBadge from './StatusBadge.vue'

const {
  routines,
  now,
  loading = false,
  busy = false,
  error = false,
  hasFilters = false,
} = defineProps<{
  routines: RoutineListEntry[]
  /** "Hoje" and the overdue line are read against it. */
  now: Date
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** The list failed: the error state of frame 9. */
  error?: boolean
  hasFilters?: boolean
}>()

const emit = defineEmits<{ retry: []; clearFilters: []; toggleStatus: [routine: RoutineListEntry]; cancelDay: [routine: RoutineListEntry] }>()

const auth = useAuthStore()
const router = useRouter()
const isAdmin = computed(() => auth.hasRole('admin'))
// The routine screens arrive with Stock-Count 09: no link to a missing route (D4)
const linksRoutine = computed(() => router.hasRoute(ROUTINE_ROUTE_NAME))
const canAdHoc = computed(() => router.hasRoute(AD_HOC_ROUTE_NAME))
const canCreate = computed(() => isAdmin.value && router.hasRoute(ROUTINE_NEW_ROUTE_NAME))

// What it counts, frequency and responsible leave on tablets and phones (frame 13)
const WIDE = 'hidden lg:table-cell'
const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Rotina / Insumos' },
  { key: 'scope', label: 'O que conta', class: WIDE },
  { key: 'frequency', label: 'Frequência', class: WIDE },
  { key: 'responsible', label: 'Responsável', class: WIDE },
  { key: 'status', label: 'Situação' },
  { key: 'occurrence', label: 'Ocorrência' },
  // The stockist reads the list: no actions (decision 13)
  ...(isAdmin.value ? [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' as const }] : []),
])

// Each row turns into a card on phones (frame 13): name, badge and date
const phone = usePhone()

const itemCount = (count: number) => `${count} ${count === 1 ? 'insumo' : 'insumos'}`
const groupNames = (routine: RoutineListEntry) => routine.groups.map((group) => group.name).join(', ')

/** "O que conta" (Stock-Count 26 §6.3): every item, or the groups with their unique items. */
function scope(routine: RoutineListEntry) {
  if (routine.all_items) return { tone: 'success' as const, icon: Package, text: `Todos os insumos · ${routine.unique_item_count}`, title: undefined }
  const groups = routine.groups.length
  return {
    tone: 'neutral' as const,
    icon: LayoutGrid,
    text: `${groups} ${groups === 1 ? 'grupo' : 'grupos'} · ${itemCount(routine.unique_item_count)}`,
    title: groupNames(routine),
  }
}
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="routines"
      :row-key="(routine: RoutineListEntry) => routine.id"
      caption="Rotinas de contagem"
      :loading="loading || busy"
      sticky-first-column
      :stacked="phone"
    >
      <template #card="{ row }">
        <div data-part="routine-card" class="flex flex-col gap-2">
          <div class="flex items-start justify-between gap-3">
            <span class="flex min-w-0 flex-col gap-0.5">
              <RouterLink
                v-if="linksRoutine"
                data-part="name"
                :to="{ name: ROUTINE_ROUTE_NAME, params: { routineId: row.id } }"
                class="font-semibold break-words text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >{{ row.name }}</RouterLink
              >
              <span v-else data-part="name" class="font-semibold break-words text-text">{{ row.name }}</span>
              <span class="mt-1">
                <BaseBadge data-part="scope" :tone="scope(row).tone" :icon="scope(row).icon" shape="pill" :title="scope(row).title">{{
                  scope(row).text
                }}</BaseBadge>
              </span>
            </span>
            <RoutineRowMenu v-if="isAdmin" :routine="row" @toggle-status="emit('toggleStatus', $event)" @cancel-day="emit('cancelDay', $event)" />
          </div>
          <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
            <StatusBadge kind="routine" :status="routineSituation(row)" />
            <span v-if="row.open_execution && row.status === 'active'" data-part="open-code" class="font-mono text-2xs text-text-muted">{{
              row.open_execution.code
            }}</span>
          </div>
          <p class="flex flex-wrap items-baseline gap-x-2 text-sm">
            <span data-part="occurrence" :class="occurrenceText(row, now).overdue ? 'font-semibold text-danger' : 'text-text-body'">{{
              occurrenceText(row, now).text
            }}</span>
            <span v-if="occurrenceText(row, now).overdue" data-part="overdue" class="text-2xs font-semibold text-danger">{{ occurrenceText(row, now).overdue }}</span>
          </p>
        </div>
      </template>
      <template #cell-name="{ row }">
        <span class="flex min-w-40 flex-col gap-0.5">
          <RouterLink
            v-if="linksRoutine"
            data-part="name"
            :to="{ name: ROUTINE_ROUTE_NAME, params: { routineId: row.id } }"
            class="font-semibold text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >{{ row.name }}</RouterLink
          >
          <span v-else data-part="name" class="font-semibold text-text">{{ row.name }}</span>
          <span data-part="items" class="text-xs text-text-muted">{{ itemCount(row.unique_item_count) }}</span>
        </span>
      </template>
      <template #cell-scope="{ row }">
        <BaseBadge data-part="scope" :tone="scope(row).tone" :icon="scope(row).icon" shape="pill" class="whitespace-nowrap" :title="scope(row).title">{{
          scope(row).text
        }}</BaseBadge>
      </template>
      <template #cell-frequency="{ row }">
        <!-- The schedule may break in two lines: with long names the actions column must still fit 1280 px (Stock-Count 13) -->
        <span class="flex min-w-24 flex-col gap-0.5">
          <span data-part="frequency" class="whitespace-nowrap text-text-body">{{ FREQUENCY_LABELS[row.frequency] }}</span>
          <span data-part="schedule" class="text-xs text-text-muted">{{ scheduleText(row) }}</span>
        </span>
      </template>
      <template #cell-responsible="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.default_responsible.name" size="sm" />
          <span data-part="responsible" class="line-clamp-2 max-w-24 break-words text-text-body" :title="row.default_responsible.name">{{
            row.default_responsible.name
          }}</span>
        </span>
      </template>
      <template #cell-status="{ row }">
        <span class="flex flex-col items-start gap-1">
          <StatusBadge kind="routine" :status="routineSituation(row)" />
          <span v-if="row.open_execution && row.status === 'active'" data-part="open-code" class="font-mono text-2xs text-text-muted">{{
            row.open_execution.code
          }}</span>
        </span>
      </template>
      <template #cell-occurrence="{ row }">
        <span class="flex flex-col gap-0.5 whitespace-nowrap">
          <span
            data-part="occurrence"
            :class="occurrenceText(row, now).overdue ? 'font-semibold text-danger' : 'text-text-body'"
            >{{ occurrenceText(row, now).text }}</span
          >
          <!-- Overdue keeps the badge "Programada": the delay is said here, in red (decision 10) -->
          <span v-if="occurrenceText(row, now).overdue" data-part="overdue" class="text-2xs font-semibold text-danger">{{
            occurrenceText(row, now).overdue
          }}</span>
        </span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <RoutineRowMenu :routine="row" @toggle-status="emit('toggleStatus', $event)" @cancel-day="emit('cancelDay', $event)" />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState
          v-if="error"
          title="Não foi possível carregar as rotinas"
          description="Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador."
          :icon="TriangleAlert"
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="hasFilters"
          title="Nenhuma rotina encontrada"
          description="Nenhum resultado para os filtros aplicados. Ajuste a busca ou limpe os filtros."
          :icon="Search"
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          title="Nenhuma rotina cadastrada"
          description="Crie a primeira rotina para programar as contagens de estoque do restaurante."
          :icon="ClipboardCheck"
          as="h3"
        >
          <!-- The stockist reads the orientation only, without buttons (frame 9) -->
          <template v-if="isAdmin && (canAdHoc || canCreate)" #actions>
            <div data-part="empty-actions" class="flex flex-wrap justify-center gap-3">
              <BaseButton v-if="canAdHoc" variant="secondary" :leading-icon="ClipboardList" @click="router.push({ name: AD_HOC_ROUTE_NAME })">
                Nova contagem
              </BaseButton>
              <BaseButton v-if="canCreate" :leading-icon="Plus" @click="router.push({ name: ROUTINE_NEW_ROUTE_NAME })">Nova rotina</BaseButton>
            </div>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
