<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type BadgeTone, type TableColumn } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { STOCK_ITEM_ROUTE_NAME } from '../constants'
import type { Shortfall } from '../types'
import { coverageNote, formatQuantity, reasonLabel } from '../utils'

const { shortfalls, loading = false, filtered = false } = defineProps<{
  shortfalls: Shortfall[]
  loading?: boolean
  /** Empty because of the filters, not because nothing is pending. */
  filtered?: boolean
}>()

const emit = defineEmits<{ resolve: [shortfall: Shortfall]; clearFilters: [] }>()

const COLUMNS: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'pending', label: 'Pendente', align: 'end' },
  { key: 'balance', label: 'Saldo atual', align: 'end' },
  { key: 'postings', label: 'Lançamentos' },
  { key: 'reason', label: 'Motivo' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]
const TONES: Record<Shortfall['reason'], BadgeTone> = { NO_STOCK: 'danger', ONLY_EXPIRED: 'amber', MIXED: 'amber' }

const router = useRouter()
const linksStock = computed(() => router.hasRoute(STOCK_ITEM_ROUTE_NAME))
const coverable = (shortfall: Shortfall) => compareDecimal(shortfall.coverable, '0') > 0
// Only an expired lot left: the admin discards it in the stock first (decision 13)
const onlyExpired = (shortfall: Shortfall) => !coverable(shortfall) && shortfall.reason !== 'NO_STOCK'
const postingsCount = (shortfall: Shortfall) =>
  `${shortfall.postings.length} ${shortfall.postings.length === 1 ? 'lançamento' : 'lançamentos'}`
</script>

<template>
  <BaseTable :columns="COLUMNS" :rows="shortfalls" :row-key="(shortfall: Shortfall) => shortfall.item_id" :loading="loading" caption="Divergências por insumo">
    <template #cell-item="{ row }">
      <span class="font-semibold text-text">{{ row.name }}</span>
    </template>
    <template #cell-pending="{ row }">
      <span class="font-semibold whitespace-nowrap text-danger">{{ formatQuantity(row.pending, row.unit) }}</span>
    </template>
    <template #cell-balance="{ row }">
      <span :class="['whitespace-nowrap', compareDecimal(row.balance, '0') <= 0 ? 'text-danger' : 'text-text-body']">
        {{ formatQuantity(row.balance, row.unit) }}
      </span>
    </template>
    <template #cell-postings="{ row }">
      <div class="flex flex-col gap-0.5">
        <span data-part="codes" class="font-mono text-xs text-primary">{{ row.postings.map((posting) => posting.code).join(', ') }}</span>
        <span class="text-2xs text-text-muted">{{ postingsCount(row) }}</span>
      </div>
    </template>
    <template #cell-reason="{ row }">
      <BaseBadge :tone="TONES[row.reason]" shape="pill" size="sm" uppercase dot data-part="reason">{{ reasonLabel(row.reason) }}</BaseBadge>
    </template>
    <template #cell-actions="{ row }">
      <div class="flex flex-col items-end gap-1">
        <template v-if="coverable(row)">
          <BaseButton size="sm" data-part="resolve" :aria-label="`Resolver ${row.name}`" @click="emit('resolve', row)">Resolver</BaseButton>
          <span v-if="coverageNote(row)" data-part="coverage-note" class="text-2xs text-text-muted">{{ coverageNote(row) }}</span>
        </template>
        <template v-else-if="onlyExpired(row) && linksStock">
          <RouterLink v-slot="{ navigate }" :to="{ name: STOCK_ITEM_ROUTE_NAME, params: { itemId: row.item_id } }" custom>
            <BaseButton variant="secondary" size="sm" data-part="see-lot" :aria-label="`Ver lote de ${row.name}`" @click="navigate">Ver lote</BaseButton>
          </RouterLink>
          <span class="text-2xs text-text-muted">Descarte o lote e resolva</span>
        </template>
        <template v-else>
          <BaseButton size="sm" variant="secondary" disabled :aria-label="`Resolver ${row.name}`">Resolver</BaseButton>
          <span data-part="no-balance" class="text-2xs text-text-muted">Sem saldo para baixar</span>
        </template>
      </div>
    </template>
    <template #empty>
      <BaseEmptyState v-if="filtered" title="Nenhuma divergência encontrada com esses filtros." as="h2">
        <template #actions>
          <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
        </template>
      </BaseEmptyState>
      <BaseEmptyState v-else title="Nenhuma divergência pendente." description="Tudo o que foi vendido já foi baixado." as="h2" />
    </template>
  </BaseTable>
</template>
