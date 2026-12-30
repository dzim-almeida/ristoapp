<script setup lang="ts">
import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { formatShelfLife } from '../schemas/conservation-mode.schema'
import type { ConservationMode, ConservationModeAction } from '../types'
import ConservationModeActionsMenu from './ConservationModeActionsMenu.vue'

const {
  modes,
  loading = false,
  busy = false,
  actionsDisabled = false,
  error = null,
  hasFilters = false,
  suggesting = false,
} = defineProps<{
  modes: ConservationMode[]
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Another action is running. */
  actionsDisabled?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
  /** "Usar modos sugeridos" is running. */
  suggesting?: boolean
}>()

const emit = defineEmits<{
  request: [action: ConservationModeAction, mode: ConservationMode]
  clearFilters: []
  retry: []
  suggest: []
  create: []
}>()

// No icons and no RDC quote on screen (V8)
const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Modo' },
  { key: 'range', label: 'Faixa na etiqueta' },
  { key: 'default', label: 'Prazo padrão', align: 'end' },
  { key: 'max', label: 'Teto do prazo', align: 'end' },
  { key: 'recipes', label: 'Fichas', align: 'end' },
  { key: 'status', label: 'Situação', align: 'center' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="COLUMNS"
      :rows="modes"
      :row-key="(mode: ConservationMode) => mode.id"
      caption="Modos de conservação"
      :loading="loading || busy"
      :row-muted="(mode: ConservationMode) => !mode.is_active"
    >
      <template #cell-name="{ row }">
        <span class="block max-w-60 truncate font-semibold" :class="row.is_active ? 'text-text' : 'text-text-body'" :title="row.name">
          {{ row.name }}
        </span>
      </template>
      <template #cell-range="{ row }">
        <span class="whitespace-nowrap text-text-body">{{ row.temperature_range }}</span>
      </template>
      <template #cell-default="{ row }">
        <span class="whitespace-nowrap text-text tabular-nums">{{ formatShelfLife(row.default_shelf_life) }}</span>
      </template>
      <template #cell-max="{ row }">
        <span class="whitespace-nowrap tabular-nums" :class="row.max_shelf_life ? 'text-text' : 'text-text-muted'">
          {{ formatShelfLife(row.max_shelf_life) }}
        </span>
      </template>
      <template #cell-recipes="{ row }">
        <span class="text-text tabular-nums">{{ row.recipe_count }}</span>
      </template>
      <template #cell-status="{ row }">
        <BaseBadge :tone="row.is_active ? 'success' : 'neutral'" size="sm">{{ row.is_active ? 'Ativo' : 'Inativo' }}</BaseBadge>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <ConservationModeActionsMenu
            :mode="row"
            :disabled="actionsDisabled"
            @request="(action, mode) => emit('request', action, mode)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar os modos" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhum modo encontrado" description="Ajuste a busca ou o filtro." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <!-- A new restaurant starts from the suggested modes (decision 52) -->
        <BaseEmptyState
          v-else
          title="Nenhum modo de conservação cadastrado."
          description="Comece por Refrigerado, Congelado e Quente, com os prazos e tetos sugeridos, ou crie os seus."
          as="h3"
        >
          <template #actions>
            <BaseButton :loading="suggesting" @click="emit('suggest')">Usar modos sugeridos</BaseButton>
            <BaseButton variant="secondary" @click="emit('create')">Novo modo</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
