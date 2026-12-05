<script setup lang="ts">
import { Box } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseIconTile, BaseTable, type TableColumn } from '@/shared/components'

import { LOT_ROUTE_NAME } from '../route'
import type { OrderItem } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { items, loading = false } = defineProps<{
  /** The items of the order that made the lot (Production 21, D05): what the recipe asked for. */
  items: OrderItem[]
  loading?: boolean
}>()

const columns: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'origin', label: 'Lote de origem' },
  { key: 'quantity', label: 'Quantidade da receita', align: 'end' },
]

const semi = (row: OrderItem) => row.item.kind === 'semi_prepared'
</script>

<template>
  <!-- "Insumos da receita" (D05): the raw items have no lot, they leave by the counts; a
       semi-prepared one shows the lots read in the order -->
  <section aria-labelledby="lot-inputs-title" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex items-start gap-3 p-6 pb-4">
      <BaseIconTile :icon="Box" tone="brand" size="sm" />
      <div>
        <h2 id="lot-inputs-title" class="text-base font-semibold text-text">Insumos da receita</h2>
        <p class="text-xs text-text-muted">De onde veio este lote. Semi-preparados mostram o lote lido na produção.</p>
      </div>
    </header>
    <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="columns" :rows="items" :row-key="(row: OrderItem) => row.item.id" caption="Insumos da receita" :loading="loading">
        <template #cell-item="{ row }">
          <p class="font-medium text-text">{{ row.item.name }}</p>
          <p data-part="input-kind" class="text-xs text-text-muted">{{ semi(row) ? 'Semi-preparado' : 'Insumo' }}</p>
        </template>
        <template #cell-origin="{ row }">
          <ul v-if="semi(row) && row.consumed_lots.length > 0" class="flex flex-col gap-1.5">
            <li v-for="(source, index) in row.consumed_lots" :key="source.lot?.id ?? `none-${index}`" data-part="origin-lot">
              <template v-if="source.lot">
                <RouterLink
                  :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: source.lot.id } }"
                  class="font-mono text-xs font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >
                  {{ source.lot.code }}
                </RouterLink>
                <p class="text-xs text-text-muted">vence {{ formatDateTime(source.lot.expires_at) }}</p>
              </template>
              <p v-else class="text-sm text-text-muted">Sem lote</p>
            </li>
          </ul>
          <!-- A semi-prepared item without any reading closed with "Origem não informada" (C09) -->
          <span v-else-if="semi(row)" data-part="origin-lot" class="text-xs font-semibold text-amber">Origem não informada</span>
          <span v-else data-part="origin-lot" class="text-sm text-text-muted">Sem lote</span>
        </template>
        <template #cell-quantity="{ row }">
          <span class="font-semibold whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.required_quantity, row.item.unit) }}</span>
        </template>
      </BaseTable>
    </div>
  </section>
</template>
