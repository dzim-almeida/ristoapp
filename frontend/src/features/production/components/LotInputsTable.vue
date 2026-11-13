<script setup lang="ts">
import { Box } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseIconTile, BaseTable, type TableColumn } from '@/shared/components'

import { LOT_ROUTE_NAME } from '../route'
import type { LotInput } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { inputs, loading = false } = defineProps<{ inputs: LotInput[]; loading?: boolean }>()

const columns: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'kind', label: 'Tipo' },
  { key: 'origin', label: 'Lote de origem' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
]

const dateOnly = (iso: string) => formatDateTime(iso).split(' ')[0]
</script>

<template>
  <section aria-labelledby="lot-inputs-title" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex items-start gap-3 p-6 pb-4">
      <BaseIconTile :icon="Box" tone="brand" size="sm" />
      <div>
        <h2 id="lot-inputs-title" class="text-base font-semibold text-text">Insumos Utilizados</h2>
        <p class="text-xs text-text-muted">De onde veio este lote. Semi-preparados mostram o lote consumido.</p>
      </div>
    </header>
    <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="columns" :rows="inputs" :row-key="(row: LotInput) => row.item.id" caption="Insumos utilizados" :loading="loading">
        <template #cell-item="{ row }">
          <p class="font-medium text-text">{{ row.item.name }}</p>
          <p class="text-xs text-text-muted">{{ row.item.category_name }}</p>
        </template>
        <template #cell-kind="{ row }">
          <BaseBadge :tone="row.kind === 'semi_prepared' ? 'violet' : 'neutral'" shape="pill" class="whitespace-nowrap">
            {{ row.kind === 'semi_prepared' ? 'Semi-preparado' : 'Insumo' }}
          </BaseBadge>
        </template>
        <template #cell-origin="{ row }">
          <!-- A raw item has no lot; a semi-prepared one shows each lot it came from (Inventory 19 D4) -->
          <span v-if="row.lots.length === 0" class="text-sm text-text-muted">Sem lote</span>
          <ul v-else class="flex flex-col gap-1.5">
            <li v-for="(source, index) in row.lots" :key="source.lot?.id ?? `none-${index}`" data-part="origin-lot">
              <template v-if="source.lot">
                <RouterLink
                  :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: source.lot.id } }"
                  class="font-mono text-xs font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >
                  {{ source.lot.code }}
                </RouterLink>
                <p class="text-xs text-text-muted">vence {{ dateOnly(source.lot.expires_at) }} · {{ formatQuantity(source.quantity, row.item.unit) }}</p>
              </template>
              <p v-else class="text-sm text-text-muted">Sem lote · {{ formatQuantity(source.quantity, row.item.unit) }}</p>
            </li>
          </ul>
        </template>
        <template #cell-quantity="{ row }">
          <span class="font-semibold whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.quantity, row.item.unit) }}</span>
        </template>
      </BaseTable>
    </div>
  </section>
</template>
