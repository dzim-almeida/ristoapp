<script setup lang="ts">
import { Lock } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { GROUP_DETAIL_ROUTE_NAME } from '../route'
import type { Group, GroupAction } from '../types'
import { formatDate } from '../utils'
import CmvBadge from './CmvBadge.vue'
import GroupActionsMenu from './GroupActionsMenu.vue'

const {
  groups,
  canWrite = false,
  loading = false,
  busy = false,
  actionsDisabled = false,
  error = null,
  hasFilters = false,
} = defineProps<{
  groups: Group[]
  /** Admin: has the "Ações" column and the create button of the empty state. */
  canWrite?: boolean
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Another action is running. */
  actionsDisabled?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
}>()

const emit = defineEmits<{
  request: [action: GroupAction, group: Group]
  clearFilters: []
  retry: []
  create: []
}>()

const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Grupo' },
  { key: 'cmv', label: 'CMV', class: 'hidden md:table-cell' },
  { key: 'categories', label: 'Categorias', align: 'end' },
  { key: 'items', label: 'Insumos', align: 'end' },
  { key: 'createdAt', label: 'Criado em', class: 'hidden md:table-cell' },
  ...(canWrite ? [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' } satisfies TableColumn] : []),
])
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable :columns="columns" :rows="groups" :row-key="(group: Group) => group.id" caption="Grupos de insumo" :loading="loading || busy">
      <template #cell-name="{ row }">
        <div class="min-w-0 max-w-80">
          <p class="flex min-w-0 items-center gap-2">
            <RouterLink
              :to="{ name: GROUP_DETAIL_ROUTE_NAME, params: { groupId: row.id } }"
              class="truncate rounded font-semibold text-text hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
              :title="row.name"
            >
              {{ row.name }}
            </RouterLink>
            <BaseBadge v-if="row.is_system" size="sm" :icon="Lock">Sistema</BaseBadge>
          </p>
          <p v-if="row.is_system" class="mt-0.5 text-xs text-text-muted">Insumos produzidos pelas fichas de produção</p>
          <!-- Small screens hide the CMV column: the badge goes under the name -->
          <CmvBadge :counts-in-cmv="row.counts_in_cmv" class="mt-1 md:hidden" />
        </div>
      </template>
      <template #cell-cmv="{ row }">
        <CmvBadge :counts-in-cmv="row.counts_in_cmv" />
      </template>
      <template #cell-categories="{ row }">
        <span class="text-text tabular-nums">{{ row.category_count }}</span>
      </template>
      <template #cell-items="{ row }">
        <span class="text-text tabular-nums">{{ row.item_count }}</span>
      </template>
      <template #cell-createdAt="{ row }">
        <time :datetime="row.created_at" class="text-xs text-text-muted">{{ formatDate(row.created_at) }}</time>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <span v-if="row.is_system" class="flex size-9 items-center justify-center text-text-muted">
            <Lock class="size-4" role="img" aria-label="Grupo mantido pelo sistema" />
          </span>
          <GroupActionsMenu v-else :group="row" :disabled="actionsDisabled" @request="(action, group) => emit('request', action, group)" />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar os grupos" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhum grupo encontrado" description="Ajuste a busca ou os filtros." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="canWrite"
          title="Nenhum grupo cadastrado"
          description="Crie o primeiro grupo para organizar os insumos, como Carnes e Aves, Hortifruti ou Bebidas."
          as="h3"
        >
          <template #actions>
            <BaseButton @click="emit('create')">Novo Grupo</BaseButton>
          </template>
        </BaseEmptyState>
        <!-- Stockist and cook: no frame, proposed text (D12) -->
        <BaseEmptyState v-else title="Nenhum grupo cadastrado" description="Peça ao administrador para cadastrar os grupos." as="h3" />
      </template>
    </BaseTable>
  </div>
</template>
