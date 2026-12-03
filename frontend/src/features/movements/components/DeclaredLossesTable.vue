<script setup lang="ts">
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { LOSS_CAUSE_LABELS } from '../constants'
import type { DeclaredLoss } from '../types'
import { formatDateTime, lossPlace, lossQuantityText, lossSituation } from '../utils'
import DeclaredLossActionsMenu from './DeclaredLossActionsMenu.vue'

/** The losses tab (H01, H06): what was declared and where it stands in the count. */
const {
  losses,
  loading = false,
  busy = false,
  error = null,
  hasFilters = false,
} = defineProps<{
  losses: DeclaredLoss[]
  loading?: boolean
  busy?: boolean
  error?: string | null
  hasFilters?: boolean
}>()

const emit = defineEmits<{
  details: [loss: DeclaredLoss]
  edit: [loss: DeclaredLoss]
  cancel: [loss: DeclaredLoss]
  clearFilters: []
  retry: []
}>()

const auth = useAuthStore()
// R$ only for the admin (decision 138): the stockist's table has no such column
const isAdmin = computed(() => auth.hasRole('admin'))

const columns = computed<TableColumn[]>(() => [
  { key: 'date', label: 'Data da perda' },
  { key: 'item', label: 'Insumo / Categoria' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
  ...(isAdmin.value ? [{ key: 'value', label: 'Valor est.', align: 'end' } as TableColumn] : []),
  { key: 'cause', label: 'Causa' },
  { key: 'actor', label: 'Declarada por' },
  { key: 'situation', label: 'Situação' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
])

const cancelled = (loss: DeclaredLoss) => loss.situation === 'cancelled'
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <BaseTable
      :columns="columns"
      :rows="losses"
      :row-key="(loss: DeclaredLoss) => loss.id"
      caption="Perdas declaradas"
      :loading="loading || busy"
    >
      <template #cell-date="{ row }">
        <span class="text-sm whitespace-nowrap text-text-body" :class="{ 'line-through': cancelled(row) }">
          {{ formatDateTime(row.occurred_at) }}
        </span>
      </template>
      <template #cell-item="{ row }">
        <span class="flex max-w-44 min-w-0 flex-col gap-0.5" :class="{ 'line-through opacity-70': cancelled(row) }">
          <span class="truncate font-semibold text-text" :title="row.item.name">{{ row.item.name }}</span>
          <span class="truncate text-xs text-text-muted">{{ row.item.category_name }}</span>
        </span>
      </template>
      <template #cell-quantity="{ row }">
        <span data-part="quantity" class="font-semibold whitespace-nowrap text-text tabular-nums" :class="{ 'line-through': cancelled(row) }">
          {{ lossQuantityText(row) }}
        </span>
      </template>
      <template #cell-value="{ row }">
        <span data-part="value" class="whitespace-nowrap text-text-body tabular-nums">
          {{ row.estimated_value != null ? formatMoney(row.estimated_value) : '—' }}
        </span>
      </template>
      <template #cell-cause="{ row }">
        <span class="text-sm text-text-body">{{ LOSS_CAUSE_LABELS[row.cause] }}</span>
      </template>
      <template #cell-actor="{ row }">
        <span class="flex flex-col gap-0.5">
          <span class="max-w-32 truncate text-sm text-text-body" :title="row.actor_name">{{ row.actor_name }}</span>
          <span data-part="place" class="text-xs text-text-muted">{{ lossPlace(row) }}</span>
        </span>
      </template>
      <template #cell-situation="{ row }">
        <BaseBadge data-part="situation" :tone="lossSituation(row).tone" size="sm">{{ lossSituation(row).label }}</BaseBadge>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <DeclaredLossActionsMenu
            :loss="row"
            @details="emit('details', $event)"
            @edit="emit('edit', $event)"
            @cancel="emit('cancel', $event)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar as perdas declaradas." :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhuma perda com estes filtros." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          title="Nenhuma perda declarada."
          description="As perdas declaradas no aparelho e no app aparecem aqui."
          as="h3"
        />
      </template>
    </BaseTable>
  </div>
</template>
