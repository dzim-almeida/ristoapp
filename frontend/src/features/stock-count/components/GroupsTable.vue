<script setup lang="ts">
import { Layers, Plus, RefreshCw, Search, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { usePhone } from '../composables/useScreen'
import { GROUP_EDIT_ROUTE_NAME, GROUP_NEW_ROUTE_NAME } from '../constants'
import type { GroupListEntry } from '../types'
import { formatDate } from '../utils'
import GroupActionsMenu from './GroupActionsMenu.vue'

const {
  groups,
  loading = false,
  busy = false,
  error = false,
  hasFilters = false,
} = defineProps<{
  groups: GroupListEntry[]
  loading?: boolean
  busy?: boolean
  error?: boolean
  hasFilters?: boolean
}>()

const emit = defineEmits<{ retry: []; clearFilters: []; setStatus: [group: GroupListEntry, isActive: boolean] }>()

const auth = useAuthStore()
const router = useRouter()
// The stockist reads the list: no management columns, no menu, no link (D5, frame 13)
const isAdmin = computed(() => auth.hasRole('admin'))
const linksEdit = computed(() => isAdmin.value && router.hasRoute(GROUP_EDIT_ROUTE_NAME))
const canCreate = computed(() => isAdmin.value && router.hasRoute(GROUP_NEW_ROUTE_NAME))

// On tablets the list hides "Rotinas vinculadas" and "Alterado em" (frame 13)
const WIDE = 'hidden lg:table-cell'
const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Grupo' },
  { key: 'items', label: 'Insumos' },
  ...(isAdmin.value
    ? [
        { key: 'routines', label: 'Rotinas vinculadas', class: WIDE },
        { key: 'updated', label: 'Alterado em', class: WIDE },
      ]
    : []),
  { key: 'status', label: 'Situação' },
  ...(isAdmin.value ? [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' as const }] : []),
])

// Each row turns into a card on phones: name, description, item count and badge (frame 13)
const phone = usePhone()

/** Up to three names (the list brings three) and "+N" for the rest. */
function routinesText(group: GroupListEntry): string {
  if (group.routine_count === 0) return 'Sem rotina'
  const names = group.routines.map((routine) => routine.name)
  const more = group.routine_count - names.length
  return more > 0 ? [...names, `+${more}`].join(', ') : names.join(', ')
}
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <BaseTable
      :columns="columns"
      :rows="groups"
      :row-key="(group: GroupListEntry) => group.id"
      caption="Grupos de insumos"
      :loading="loading || busy"
      :row-muted="(group: GroupListEntry) => !group.is_active"
      sticky-first-column
      :stacked="phone"
    >
      <template #card="{ row }">
        <div data-part="group-card" class="flex flex-col gap-2">
          <div class="flex items-start justify-between gap-3">
            <span class="flex min-w-0 flex-col gap-0.5">
              <RouterLink
                v-if="linksEdit"
                data-part="name"
                :to="{ name: GROUP_EDIT_ROUTE_NAME, params: { groupId: row.id } }"
                class="font-semibold break-words text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >{{ row.name }}</RouterLink
              >
              <span v-else data-part="name" class="font-semibold break-words text-text">{{ row.name }}</span>
              <span v-if="row.description" data-part="description" class="line-clamp-2 text-xs text-text-muted">{{ row.description }}</span>
            </span>
            <GroupActionsMenu v-if="isAdmin" :group="row" @set-status="(group, isActive) => emit('setStatus', group, isActive)" />
          </div>
          <div class="flex flex-wrap items-center gap-3">
            <span data-part="items" class="text-sm text-text-body"
              ><span class="font-semibold text-text tabular-nums">{{ row.item_count }}</span> {{ row.item_count === 1 ? 'insumo' : 'insumos' }}</span
            >
            <BaseBadge data-part="status" :tone="row.is_active ? 'success' : 'neutral'" shape="pill" size="sm" uppercase dot>{{
              row.is_active ? 'Ativo' : 'Inativo'
            }}</BaseBadge>
          </div>
        </div>
      </template>
      <template #cell-name="{ row }">
        <span class="flex min-w-48 flex-col gap-0.5">
          <RouterLink
            v-if="linksEdit"
            data-part="name"
            :to="{ name: GROUP_EDIT_ROUTE_NAME, params: { groupId: row.id } }"
            class="font-semibold text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >{{ row.name }}</RouterLink
          >
          <span v-else data-part="name" class="font-semibold text-text">{{ row.name }}</span>
          <span v-if="row.description" data-part="description" class="line-clamp-1 text-xs text-text-muted">{{ row.description }}</span>
        </span>
      </template>
      <template #cell-items="{ row }">
        <span data-part="items" class="font-semibold text-text tabular-nums">{{ row.item_count }}</span>
      </template>
      <template #cell-routines="{ row }">
        <span data-part="routines" :class="['line-clamp-2 max-w-56', row.routine_count === 0 ? 'text-text-muted' : 'text-text-body']">{{
          routinesText(row)
        }}</span>
      </template>
      <template #cell-updated="{ row }">
        <span data-part="updated" class="whitespace-nowrap text-text-body tabular-nums">{{ formatDate(row.updated_at) }}</span>
      </template>
      <template #cell-status="{ row }">
        <BaseBadge data-part="status" :tone="row.is_active ? 'success' : 'neutral'" shape="pill" size="sm" uppercase dot>{{
          row.is_active ? 'Ativo' : 'Inativo'
        }}</BaseBadge>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <GroupActionsMenu :group="row" @set-status="(group, isActive) => emit('setStatus', group, isActive)" />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState
          v-if="error"
          title="Não foi possível carregar os grupos"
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
          title="Nenhum grupo encontrado"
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
          title="Nenhum grupo cadastrado"
          description="Agrupe insumos por local ou tipo para organizar a ordem da contagem."
          :icon="Layers"
          as="h3"
        >
          <!-- The stockist reads the orientation only (frame 10) -->
          <template v-if="canCreate" #actions>
            <BaseButton :leading-icon="Plus" @click="router.push({ name: GROUP_NEW_ROUTE_NAME })">Novo grupo</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
