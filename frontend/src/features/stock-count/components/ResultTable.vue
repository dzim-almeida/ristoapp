<script setup lang="ts">
import { ChevronDown, ChevronRight, Search } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { useCompact, usePhone, useTablet } from '../composables/useScreen'
import { UNIT_LABELS } from '../constants'
import type { ResultItem, Unit } from '../types'
import { resultAlerts, type ItemAlert } from '../utils'
import ItemAlerts from './ItemAlerts.vue'
import ItemLotsRow from './ItemLotsRow.vue'
import ResultItemDrawer from './ResultItemDrawer.vue'
import ResultItemMenu from './ResultItemMenu.vue'
import SignedValue from './SignedValue.vue'

const {
  executionId,
  items,
  review = false,
  alertsOf = resultAlerts,
  expectedOf = () => null,
  loading = false,
  hasFilters = false,
  itemMenu = false,
  canExclude = true,
  recountMarked = () => false,
} = defineProps<{
  executionId: string
  items: ResultItem[]
  /** The review of the admin: the cause can change and each row has its menu. */
  review?: boolean
  /** The seals of the column "Alertas": the row's own, plus the pendings in the review (Stock-Count 19). */
  alertsOf?: (item: ResultItem) => ItemAlert[]
  /** "15 + entrada 10" when an entry after the marker entered the expected; null for the plain value. */
  expectedOf?: (item: ResultItem) => string | null
  loading?: boolean
  hasFilters?: boolean
  /** The result of the admin: each row has the menu of the item (F13; Stock-Count 20 §9.5). */
  itemMenu?: boolean
  /** False when only one item is left in the review: it cannot be excluded (pending item 13). */
  canExclude?: boolean
  /** The items marked for the recount asked together at the end (pending item 16). */
  recountMarked?: (item: ResultItem) => boolean
}>()

const emit = defineEmits<{
  recount: [item: ResultItem]
  rounds: [item: ResultItem]
  exclude: [item: ResultItem]
  /** The menu of the result: the movements of the item and its labels (Stock-Count 20 §9.5). */
  movements: [item: ResultItem]
  labels: [item: ResultItem]
  clearFilters: []
}>()

// Phones: one card per item, the difference first (frame 26). Tablets, in the review: the name opens the
// detail of the item in a drawer, since the table hides "Esperado" and "Valor est." there
const phone = usePhone()
const tablet = useTablet()
// From 640 to 767 px (a phone held sideways) the columns that stay were 6 to 16 px wider than the screen, for
// the padding of the cells alone: 8 px a side there (responsive review 2026-12-14)
const compact = useCompact()
const tight = computed(() => (compact.value && !phone.value ? 'px-2!' : ''))
const detailInDrawer = computed(() => review && tablet.value)
// The item stays set after closing: the drawer plays its exit and gives the focus back to the name
const detail = ref<ResultItem | null>(null)
const detailOpen = ref(false)
function openDetail(item: ResultItem): void {
  detail.value = item
  detailOpen.value = true
}

// The value fields come only to the admin (D3): without them the column is not drawn
const withValues = computed(() => items.some((item) => item.estimated_value !== undefined))
const baseColumns = computed<TableColumn[]>(() => [
  { key: 'item', label: 'Insumos / Grupo' },
  // "Estoque atual" (Stock-Count 32 D8) and "Valor est." leave on tablets (frame 25)
  { key: 'expected', label: 'Estoque atual', align: 'end', class: 'hidden lg:table-cell' },
  { key: 'physical', label: 'Físico', align: 'end' },
  { key: 'difference', label: 'Diferença', align: 'end' },
  ...(withValues.value ? [{ key: 'value', label: 'Valor est.', align: 'end' as const, class: 'hidden lg:table-cell' }] : []),
  { key: 'alerts', label: 'Alertas' },
  // The last column has no header: the menu of the review or of the result. On tablets the review keeps
  // the actions in the drawer of the item, so the table fits 768 px (Stock-Count 13)
  ...((review && !detailInDrawer.value) || (!review && itemMenu) ? [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' as const, width: 'w-14' }] : []),
])
const columns = computed<TableColumn[]>(() => baseColumns.value.map((column) => ({ ...column, class: [column.class, tight.value].filter(Boolean).join(' ') })))

const unitLabel = (unit: string) => UNIT_LABELS[unit as Unit] ?? unit
const quantity = (value: string, unit: string) => `${formatDecimal(value)} ${unitLabel(unit)}`
const expectedText = (item: ResultItem) => {
  const withEntry = expectedOf(item)
  return withEntry ? `${withEntry} ${unitLabel(item.item.unit)}` : quantity(item.expected, item.item.unit)
}

// The lots of a semi-prepared item open under its row, read on demand (§9.4)
const opened = ref(new Set<string>())
function toggle(itemId: string): void {
  const next = new Set(opened.value)
  if (next.has(itemId)) next.delete(itemId)
  else next.add(itemId)
  opened.value = next
}
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-x-0">
    <BaseTable
      :columns="columns"
      :rows="items"
      :row-key="(item: ResultItem) => item.id"
      caption="Resultado da contagem"
      :loading="loading"
      :row-expanded="(item: ResultItem) => opened.has(item.id)"
      :stacked="phone"
    >
      <template #card="{ row }">
        <div data-part="result-card" class="flex flex-col gap-3">
          <div class="flex items-start justify-between gap-3">
            <span class="flex min-w-0 flex-col gap-0.5">
              <span data-part="item-name" class="font-semibold break-words text-text">{{ row.item.name }}</span>
              <span data-part="item-detail" class="text-xs text-text-muted">{{ row.groups.map((group) => group.name).join(', ') || row.item.category }}</span>
            </span>
            <ResultItemMenu v-if="review" :item="row" :can-exclude="canExclude" :recount-marked="recountMarked(row)" @recount="emit('recount', row)" @rounds="emit('rounds', row)" @exclude="emit('exclude', row)" />
            <ResultItemMenu v-else-if="itemMenu" :item="row" mode="result" @rounds="emit('rounds', row)" @movements="emit('movements', row)" @labels="emit('labels', row)" />
          </div>
          <div class="flex items-baseline justify-between gap-3 rounded-xl bg-surface-muted px-3 py-2">
            <span class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Diferença</span>
            <span class="flex items-baseline gap-2">
              <SignedValue data-part="difference" :value="row.difference" kind="quantity" :unit="row.item.unit" class="text-lg font-bold" />
            </span>
          </div>
          <dl class="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
            <div class="flex flex-col gap-0.5">
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Estoque atual</dt>
              <dd data-part="expected" class="text-text-body tabular-nums">{{ expectedText(row) }}</dd>
            </div>
            <div class="flex flex-col gap-0.5">
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Físico</dt>
              <dd data-part="physical" class="font-semibold text-text tabular-nums">{{ quantity(row.physical, row.item.unit) }}</dd>
            </div>
            <div v-if="withValues" class="flex flex-col gap-0.5">
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Valor est.</dt>
              <dd><SignedValue data-part="value" :value="row.estimated_value ?? null" kind="money" :cost-missing="row.cost_missing" class="font-semibold" /></dd>
            </div>
          </dl>
          <ItemAlerts :alerts="alertsOf(row)" />
          <template v-if="row.item.kind === 'semi_prepared'">
            <button
              type="button"
              data-part="toggle-lots"
              :aria-expanded="opened.has(row.id)"
              class="inline-flex w-fit items-center gap-1 text-xs font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
              @click="toggle(row.id)"
            >
              <ChevronDown :class="['size-3.5 transition-transform', opened.has(row.id) && 'rotate-180']" aria-hidden="true" />
              {{ opened.has(row.id) ? 'Ocultar lotes' : 'Ver lotes' }}
            </button>
            <ItemLotsRow v-if="opened.has(row.id)" :execution-id="executionId" :item-id="row.id" :item-name="row.item.name" />
          </template>
        </div>
      </template>
      <template #cell-item="{ row }">
        <!-- min-w-28: with the seals the actions column still fits 1280 px (Stock-Count 13) -->
        <span class="flex min-w-28 flex-col gap-0.5">
          <button
            v-if="detailInDrawer"
            type="button"
            data-part="item-name"
            aria-haspopup="dialog"
            class="inline-flex w-fit items-start gap-1 text-left font-semibold text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            @click="openDetail(row)"
          >
            {{ row.item.name }}<ChevronRight class="mt-0.5 size-4 shrink-0 text-text-muted" aria-hidden="true" />
          </button>
          <span v-else data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
          <!-- The difference and its percent live in their own column only (user, 2026-11-26) -->
          <span data-part="item-detail" class="text-xs text-text-muted">{{ row.groups.map((group) => group.name).join(', ') || row.item.category }}</span>
          <button
            v-if="row.item.kind === 'semi_prepared'"
            type="button"
            data-part="toggle-lots"
            :aria-expanded="opened.has(row.id)"
            class="inline-flex w-fit items-center gap-1 text-xs font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            @click="toggle(row.id)"
          >
            <ChevronDown :class="['size-3.5 transition-transform', opened.has(row.id) && 'rotate-180']" aria-hidden="true" />
            {{ opened.has(row.id) ? 'Ocultar lotes' : 'Ver lotes' }}
          </button>
        </span>
      </template>
      <template #cell-expected="{ row }">
        <span data-part="expected" class="whitespace-nowrap text-text-body tabular-nums">{{ expectedText(row) }}</span>
      </template>
      <template #cell-physical="{ row }">
        <span data-part="physical" class="font-semibold whitespace-nowrap text-text tabular-nums">{{ quantity(row.physical, row.item.unit) }}</span>
      </template>
      <template #cell-difference="{ row }">
        <SignedValue :value="row.difference" kind="quantity" :unit="row.item.unit" class="font-semibold" />
      </template>
      <template #cell-value="{ row }">
        <SignedValue data-part="value" :value="row.estimated_value ?? null" kind="money" :cost-missing="row.cost_missing" class="font-semibold" />
      </template>
      <template #cell-alerts="{ row }">
        <ItemAlerts :alerts="alertsOf(row)" />
      </template>
      <template #cell-actions="{ row }">
        <ResultItemMenu v-if="review" :item="row" :can-exclude="canExclude" :recount-marked="recountMarked(row)" @recount="emit('recount', row)" @rounds="emit('rounds', row)" @exclude="emit('exclude', row)" />
        <ResultItemMenu v-else-if="itemMenu" :item="row" mode="result" @rounds="emit('rounds', row)" @movements="emit('movements', row)" @labels="emit('labels', row)" />
      </template>
      <template #expanded="{ row }">
        <ItemLotsRow :execution-id="executionId" :item-id="row.id" :item-name="row.item.name" />
      </template>
      <template #empty>
        <BaseEmptyState v-if="hasFilters" title="Nenhum item encontrado" description="Nenhum resultado para os filtros aplicados." :icon="Search" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else title="Nenhum item contado" description="Os itens contados aparecem aqui." :icon="Search" as="h3" />
      </template>
    </BaseTable>
    <ResultItemDrawer
      v-if="detail"
      v-model:open="detailOpen"
      :execution-id="executionId"
      :item="detail"
      :alerts="alertsOf(detail)"
      :expected="expectedText(detail)"
      :can-exclude="canExclude"
      :recount-marked="recountMarked(detail)"
      @recount="emit('recount', detail!)"
      @rounds="emit('rounds', detail!)"
      @exclude="emit('exclude', detail!)"
    />
  </div>
</template>
