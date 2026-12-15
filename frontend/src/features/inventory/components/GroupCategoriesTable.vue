<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import type { GroupCategory, GroupCategoryAction } from '../types'
import GroupCategoryActionsMenu from './GroupCategoryActionsMenu.vue'

const {
  categories,
  canWrite = false,
  isSystem = false,
  loading = false,
  actionsDisabled = false,
  hasFilters = false,
} = defineProps<{
  /** Already filtered by the screen (D8). */
  categories: GroupCategory[]
  /** Admin: has the create button of the empty state. */
  canWrite?: boolean
  /** The system group (Produção): read only for everyone. */
  isSystem?: boolean
  loading?: boolean
  /** Another action is running. */
  actionsDisabled?: boolean
  /** A search or status filter is on: an empty table means "no match". */
  hasFilters?: boolean
}>()

const emit = defineEmits<{
  request: [action: GroupCategoryAction, category: GroupCategory]
  clearFilters: []
  create: []
}>()

/** The write column exists only for the admin outside the system group. */
const showActions = computed(() => canWrite && !isSystem)

const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Categoria' },
  { key: 'items', label: 'Insumos no grupo', align: 'end' },
  ...(showActions.value ? [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' } satisfies TableColumn] : []),
])
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="categories"
      :row-key="(category: GroupCategory) => category.id"
      caption="Categorias do grupo"
      :loading="loading"
      :row-muted="(category: GroupCategory) => !category.is_active"
    >
      <template #cell-name="{ row }">
        <p class="flex max-w-80 min-w-0 items-center gap-2">
          <span class="truncate font-semibold" :class="row.is_active ? 'text-text' : 'text-text-body'" :title="row.name">
            {{ row.name }}
          </span>
          <BaseBadge v-if="!row.is_active" size="sm">Inativa</BaseBadge>
        </p>
      </template>
      <template #cell-items="{ row }">
        <span class="text-text tabular-nums">{{ row.item_count }}</span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <GroupCategoryActionsMenu
            :category="row"
            :disabled="actionsDisabled"
            @request="(action, category) => emit('request', action, category)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="hasFilters" title="Nenhuma categoria encontrada" description="Ajuste a busca ou o filtro." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="isSystem"
          title="Nenhuma categoria neste grupo"
          description="As categorias deste grupo vêm das fichas técnicas de produção."
          as="h3"
        />
        <BaseEmptyState
          v-else-if="canWrite"
          title="Nenhuma categoria neste grupo"
          description="Adicione categorias para classificar os insumos do grupo. No cadastro do insumo, a categoria é opcional."
          as="h3"
        >
          <template #actions>
            <BaseButton @click="emit('create')">Adicionar Categoria</BaseButton>
          </template>
        </BaseEmptyState>
        <!-- Stockist and cook: no frame, proposed text (D12) -->
        <BaseEmptyState
          v-else
          title="Nenhuma categoria neste grupo"
          description="O administrador ainda não adicionou categorias a este grupo."
          as="h3"
        />
      </template>
    </BaseTable>
  </div>
</template>
