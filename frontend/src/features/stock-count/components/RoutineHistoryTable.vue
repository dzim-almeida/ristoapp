<script setup lang="ts">
import { EllipsisVertical, History, RefreshCw, Search, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseAvatar, BaseButton, BaseEmptyState, BaseIconButton, BaseSelect, BaseTable, type SelectOption, type TableColumn } from '@/shared/components'

import { EXECUTION_STATUS_OPTIONS, HISTORY_PERIOD_OPTIONS } from '../constants'
import type { ExecutionListEntry, ExecutionStatus, HistoryFilters, HistoryPeriod, Responsible } from '../types'
import { accuracyText, executionDate, executionDestination, historyItems, historyStage } from '../utils'
import StatusBadge from './StatusBadge.vue'

const {
  executions,
  now,
  filters,
  responsibles = [],
  loading = false,
  busy = false,
  error = false,
  hasFilters = false,
} = defineProps<{
  executions: ExecutionListEntry[]
  now: Date
  filters: HistoryFilters
  /** Admin only: the stockist has no responsible filter (case 21). */
  responsibles?: Responsible[]
  loading?: boolean
  busy?: boolean
  error?: boolean
  hasFilters?: boolean
}>()

const emit = defineEmits<{ retry: []; clearFilters: []; change: [change: Partial<HistoryFilters>] }>()

const auth = useAuthStore()
const router = useRouter()
const isAdmin = computed(() => auth.hasRole('admin'))

/** The screen of the row, once its route exists; a cancelled day opens nothing (§3 e). */
function destination(execution: ExecutionListEntry) {
  const target = executionDestination(execution, auth.role)
  return target && router.hasRoute(target.name) ? target : null
}

const columns = computed<TableColumn[]>(() => [
  { key: 'code', label: 'Código' },
  { key: 'date', label: 'Data' },
  { key: 'responsible', label: 'Responsável', class: 'hidden md:table-cell' },
  { key: 'status', label: 'Situação' },
  // "Itens" leaves on tablets (frame 13)
  { key: 'items', label: 'Itens', class: 'hidden lg:table-cell' },
  // The accuracy of every row is for the admin only (§3 d)
  ...(isAdmin.value ? [{ key: 'accuracy', label: 'Acurácia' }] : []),
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' as const, width: 'w-14' },
])

const responsibleOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Responsável' },
  ...responsibles.map((person) => ({ value: person.id, label: person.name })),
])
</script>

<template>
  <div class="flex flex-col">
    <div data-part="history-filters" class="flex flex-wrap gap-3 px-5 pb-4">
      <BaseSelect
        :model-value="filters.period"
        :options="HISTORY_PERIOD_OPTIONS"
        label="Filtrar por período"
        :highlighted="filters.period !== 'last-30'"
        class="w-full sm:w-44"
        @update:model-value="emit('change', { period: $event as HistoryPeriod })"
      />
      <BaseSelect
        v-if="isAdmin"
        :model-value="filters.responsibleId"
        :options="responsibleOptions"
        label="Filtrar por responsável"
        :highlighted="filters.responsibleId !== null"
        class="w-full sm:w-44"
        @update:model-value="emit('change', { responsibleId: $event as string | null })"
      />
      <BaseSelect
        :model-value="filters.status"
        :options="EXECUTION_STATUS_OPTIONS"
        label="Filtrar por situação"
        :highlighted="filters.status !== null"
        class="w-full sm:w-44"
        @update:model-value="emit('change', { status: $event as ExecutionStatus | null })"
      />
    </div>

    <div class="[&>div]:rounded-none [&>div]:border-x-0 [&>div]:border-b-0">
      <BaseTable
        :columns="columns"
        :rows="executions"
        :row-key="(execution: ExecutionListEntry) => execution.id"
        caption="Histórico de execuções da rotina"
        :loading="loading || busy"
      >
        <template #cell-code="{ row }">
          <span data-part="code" class="font-mono text-sm whitespace-nowrap text-text-muted">{{ row.code }}</span>
        </template>
        <template #cell-date="{ row }">
          <span class="flex flex-col gap-0.5 whitespace-nowrap">
            <span data-part="date" class="font-semibold text-text">{{ executionDate(row, now) }}</span>
            <span data-part="stage" class="text-2xs text-text-muted">{{ historyStage(row, now) }}</span>
          </span>
        </template>
        <template #cell-responsible="{ row }">
          <span class="flex items-center gap-2">
            <BaseAvatar :name="row.responsible.name" size="sm" />
            <span data-part="responsible" class="max-w-32 truncate text-text-body" :title="row.responsible.name">{{ row.responsible.name }}</span>
          </span>
        </template>
        <template #cell-status="{ row }">
          <StatusBadge kind="execution" :status="row.status" />
        </template>
        <template #cell-items="{ row }">
          <span data-part="items" class="whitespace-nowrap text-text-body">{{ historyItems(row) }}</span>
        </template>
        <template #cell-accuracy="{ row }">
          <span data-part="accuracy" class="font-semibold text-text">{{ accuracyText(row.accuracy) }}</span>
        </template>
        <template #cell-actions="{ row }">
          <BaseIconButton
            v-if="destination(row)"
            :icon="EllipsisVertical"
            :label="`Abrir a contagem ${row.code}`"
            data-part="open"
            @click="router.push(destination(row)!)"
          />
        </template>
        <template #empty>
          <BaseEmptyState
            v-if="error"
            title="Não foi possível carregar o histórico"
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
            title="Nenhuma execução encontrada"
            description="Nenhum resultado para os filtros aplicados. Ajuste ou limpe os filtros."
            :icon="Search"
            as="h3"
          >
            <template #actions>
              <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
            </template>
          </BaseEmptyState>
          <BaseEmptyState
            v-else
            title="Nenhuma execução ainda"
            description="As contagens desta rotina aparecem aqui assim que a primeira for iniciada."
            :icon="History"
            as="h3"
          />
        </template>
      </BaseTable>
    </div>
  </div>
</template>
