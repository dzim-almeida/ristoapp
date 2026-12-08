<script setup lang="ts">
import { TrendingDown } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseBadge, BaseLink, BaseTable, type BadgeTone, type TableColumn } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { LEVEL_LABELS, STOCK_ITEM_ROUTE_NAME } from '../constants'
import type { PostingItem, StockLevel } from '../types'
import { formatQuantity } from '../utils'

const { items } = defineProps<{ items: PostingItem[] }>()

const COLUMNS: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'balance', label: 'Saldo', align: 'end' },
  { key: 'minimum', label: 'Mínimo', align: 'end' },
  { key: 'level', label: 'Nível' },
  { key: 'link', label: 'Ver no estoque', hideLabel: true, align: 'end' },
]
// Local level badges: a feature never imports another (D5)
const TONES: Record<StockLevel, BadgeTone> = { out_of_stock: 'danger', critical: 'danger', low: 'amber', ideal: 'success', excess: 'info', pending_limits: 'amber' }

const router = useRouter()
const linksStock = computed(() => router.hasRoute(STOCK_ITEM_ROUTE_NAME))
const subtitle = (item: PostingItem) => (item.kind === 'semi_prepared' ? 'Semi-preparado' : item.category)
</script>

<template>
  <section aria-labelledby="below-minimum-title" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <div class="flex items-center justify-between gap-3 p-5">
      <h2 id="below-minimum-title" class="flex items-center gap-2 text-base font-bold text-text">
        <TrendingDown class="size-4.5 text-amber" aria-hidden="true" />
        Insumos abaixo do mínimo
      </h2>
      <p class="text-xs text-text-muted">
        Exibindo <strong class="font-bold text-text">{{ items.length }}</strong> {{ items.length === 1 ? 'insumo' : 'insumos' }}
      </p>
    </div>
    <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="COLUMNS" :rows="items" :row-key="(item: PostingItem) => item.item_id" caption="Insumos abaixo do mínimo">
        <template #cell-item="{ row }">
          <div class="flex min-w-0 flex-col gap-0.5">
            <span class="font-semibold text-text">{{ row.name }}</span>
            <span class="text-2xs text-text-muted">{{ subtitle(row) }}</span>
          </div>
        </template>
        <template #cell-balance="{ row }">
          <span :class="['font-semibold whitespace-nowrap', compareDecimal(row.balance_now, '0') <= 0 ? 'text-danger' : 'text-text']">
            {{ formatQuantity(row.balance_now, row.unit) }}
          </span>
        </template>
        <template #cell-minimum="{ row }">
          <span class="whitespace-nowrap text-text-muted">{{ row.min_stock === null ? '—' : formatQuantity(row.min_stock, row.unit) }}</span>
        </template>
        <template #cell-level="{ row }">
          <BaseBadge :tone="TONES[row.level_now]" shape="pill" size="sm" uppercase dot data-part="level">{{ LEVEL_LABELS[row.level_now] }}</BaseBadge>
        </template>
        <template #cell-link="{ row }">
          <BaseLink v-if="linksStock" :to="{ name: STOCK_ITEM_ROUTE_NAME, params: { itemId: row.item_id } }" size="sm" :aria-label="`Ver no estoque: ${row.name}`">
            Ver no estoque
          </BaseLink>
        </template>
      </BaseTable>
    </div>
  </section>
</template>
