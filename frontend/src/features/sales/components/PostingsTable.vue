<script setup lang="ts">
import { CalendarDays, CircleX, EllipsisVertical, Eye, Plus } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import {
  BaseAvatar,
  BaseBadge,
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseEmptyState,
  BaseIconButton,
  BaseTable,
  type TableColumn,
} from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { POSTING_ROUTE_NAME } from '../constants'
import type { PostingListEntry } from '../types'
import { formatDateTime, formatPercent, formatPeriod, originLabel } from '../utils'
import PostingStatusBadge from './PostingStatusBadge.vue'

const {
  postings,
  loading = false,
  busy = false,
  error = null,
  hasFilters = false,
  canPost = false,
} = defineProps<{
  postings: PostingListEntry[]
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
  /** The upload route exists (Sales 11): the empty history offers "Novo Lançamento" (D4). */
  canPost?: boolean
}>()

const emit = defineEmits<{
  open: [posting: PostingListEntry]
  /** "Cancelar lançamento" of the row menu (Sales 21 D2): only a confirmed posting. */
  cancel: [posting: PostingListEntry]
  newPosting: []
  clearFilters: []
  retry: []
}>()

// The posting page arrives with Sales 14: a link to a missing route throws (D4)
const router = useRouter()
const linksPosting = computed(() => router.hasRoute(POSTING_ROUTE_NAME))

const columns: TableColumn[] = [
  { key: 'code', label: 'Lançamento' },
  { key: 'period', label: 'Período' },
  { key: 'revenue', label: 'Faturamento', align: 'end' },
  { key: 'items', label: 'Insumos', align: 'end' },
  { key: 'status', label: 'Situação' },
  { key: 'actor', label: 'Responsável' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="postings"
      :row-key="(posting: PostingListEntry) => posting.id"
      caption="Histórico de lançamentos"
      :loading="loading || busy"
    >
      <template #cell-code="{ row }">
        <span class="flex flex-col gap-0.5">
          <RouterLink
            v-if="linksPosting"
            data-part="posting-link"
            :to="{ name: POSTING_ROUTE_NAME, params: { postingId: row.id } }"
            class="font-mono text-sm font-semibold whitespace-nowrap text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            <span data-part="code">{{ row.code }}</span>
          </RouterLink>
          <!-- The code in mono and the brand color, as Movimentações and Produções (user request 2026-11-20) -->
          <span v-else data-part="code" class="font-mono text-sm font-semibold whitespace-nowrap text-primary">{{ row.code }}</span>
          <span data-part="confirmed-at" class="text-2xs whitespace-nowrap text-text-muted">{{ formatDateTime(row.confirmed_at) }}</span>
        </span>
      </template>
      <template #cell-period="{ row }">
        <span class="flex flex-col gap-0.5">
          <span class="flex items-center gap-1.5 text-text-body">
            <CalendarDays class="size-3.5 shrink-0 text-text-muted" aria-hidden="true" />
            <span data-part="period" class="whitespace-nowrap">{{ formatPeriod(row.period_start, row.period_end) }}</span>
          </span>
          <span data-part="origin" class="text-2xs whitespace-nowrap text-text-muted">{{ originLabel(row) }}</span>
        </span>
      </template>
      <template #cell-revenue="{ row }">
        <span class="flex flex-col items-end gap-0.5">
          <!-- An API before Sales 31 sends no revenue: only the part with a recipe or a resale item -->
          <span v-if="row.total_revenue === undefined" data-part="revenue" class="font-semibold text-text tabular-nums">
            {{ formatPercent(row.revenue_percent) }}
          </span>
          <template v-else>
            <span data-part="revenue" class="font-semibold whitespace-nowrap text-text tabular-nums">{{ formatMoney(row.total_revenue) }}</span>
            <BaseBadge v-if="row.value_pending" data-part="value-pending" tone="amber" shape="pill" size="sm">A confirmar</BaseBadge>
            <span data-part="coverage" class="max-w-28 text-right text-2xs text-text-muted">
              {{ row.total_revenue === null ? 'sem valor' : `${formatPercent(row.revenue_percent)} com ficha ou revenda` }}
            </span>
          </template>
        </span>
      </template>
      <template #cell-items="{ row }">
        <span data-part="items" class="font-semibold text-text tabular-nums">{{ row.items_count }}</span>
      </template>
      <template #cell-status="{ row }">
        <PostingStatusBadge :status="row.status" />
      </template>
      <template #cell-actor="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.created_by_name" size="sm" />
          <span class="max-w-32 truncate text-text-body" :title="row.created_by_name">{{ row.created_by_name }}</span>
        </span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <BaseDropdownMenu v-if="linksPosting" align="end" width="md">
            <template #trigger>
              <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${row.code}`" />
            </template>
            <BaseDropdownMenuItem :icon="Eye" @select="emit('open', row)">Ver lançamento</BaseDropdownMenuItem>
            <BaseDropdownMenuItem v-if="row.status === 'confirmed'" :icon="CircleX" @select="emit('cancel', row)">
              Cancelar lançamento
            </BaseDropdownMenuItem>
          </BaseDropdownMenu>
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar os lançamentos." :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhum lançamento encontrado com esses filtros." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          title="Nenhum lançamento ainda."
          description="Lance as vendas do caixa para a contagem comparar o consumo."
          as="h3"
        >
          <template v-if="canPost" #actions>
            <BaseButton :leading-icon="Plus" @click="emit('newPosting')">Novo Lançamento</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
