<script setup lang="ts">
import { ChevronDown, Search } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { CAUSE_LABELS, UNIT_LABELS } from '../constants'
import type { CauseCode, ResultItem, Unit } from '../types'
import { adjustmentTone, formatSigned } from '../utils'
import CauseSelect from './CauseSelect.vue'
import ItemAlerts from './ItemAlerts.vue'
import ItemLotsRow from './ItemLotsRow.vue'
import ResultItemMenu from './ResultItemMenu.vue'
import SignedValue from './SignedValue.vue'

const {
  executionId,
  items,
  review = false,
  causeOf = (item: ResultItem) => item.cause ?? 'unidentified',
  isAccepted = () => false,
  loading = false,
  hasFilters = false,
} = defineProps<{
  executionId: string
  items: ResultItem[]
  /** The review of the admin: the cause can change and each row has its menu. */
  review?: boolean
  causeOf?: (item: ResultItem) => CauseCode
  isAccepted?: (itemId: string) => boolean
  loading?: boolean
  hasFilters?: boolean
}>()

const emit = defineEmits<{
  cause: [item: ResultItem, cause: CauseCode]
  recount: [item: ResultItem]
  rounds: [item: ResultItem]
  exclude: [item: ResultItem]
  clearFilters: []
}>()

// The value fields come only to the admin (D3): without them the column is not drawn
const withValues = computed(() => items.some((item) => item.estimated_value !== undefined))
const columns = computed<TableColumn[]>(() => [
  { key: 'item', label: 'Insumo' },
  // "Esperado" and "Valor est." leave on tablets (frame 25)
  { key: 'expected', label: 'Esperado', align: 'end', class: 'hidden lg:table-cell' },
  { key: 'physical', label: 'Físico', align: 'end' },
  { key: 'difference', label: 'Diferença', align: 'end' },
  ...(withValues.value ? [{ key: 'value', label: 'Valor est.', align: 'end' as const, class: 'hidden lg:table-cell' }] : []),
  { key: 'cause', label: 'Causa' },
  { key: 'alerts', label: 'Alertas' },
  ...(review ? [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' as const, width: 'w-14' }] : []),
])

const unitLabel = (unit: string) => UNIT_LABELS[unit as Unit] ?? unit
const quantity = (value: string, unit: string) => `${formatDecimal(value)} ${unitLabel(unit)}`
const diverges = (item: ResultItem) => adjustmentTone(item.difference) !== 'neutral'
const badgeTone = (item: ResultItem) => (adjustmentTone(item.difference) === 'danger' ? 'danger' : 'success')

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
    >
      <template #cell-item="{ row }">
        <span class="flex min-w-36 flex-col gap-0.5">
          <span class="flex flex-wrap items-center gap-2">
            <span data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
            <BaseBadge v-if="diverges(row)" data-part="difference-badge" :tone="badgeTone(row)" shape="pill" size="sm">
              {{ formatSigned(row.difference, 'quantity', row.item.unit) }}
            </BaseBadge>
          </span>
          <span data-part="item-detail" class="text-xs text-text-muted">
            {{ [row.groups.map((group) => group.name).join(', ') || row.item.category, row.percent === null ? '—' : formatSigned(row.percent, 'percent')].join(' · ') }}
          </span>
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
        <span data-part="expected" class="whitespace-nowrap text-text-body tabular-nums">{{ quantity(row.expected, row.item.unit) }}</span>
      </template>
      <template #cell-physical="{ row }">
        <span data-part="physical" class="font-semibold whitespace-nowrap text-text tabular-nums">{{ quantity(row.physical, row.item.unit) }}</span>
      </template>
      <template #cell-difference="{ row }">
        <span class="flex flex-col items-end">
          <SignedValue :value="row.difference" kind="quantity" :unit="row.item.unit" class="font-semibold" />
          <span v-if="diverges(row)" class="text-2xs text-text-muted">{{ row.percent === null ? '—' : formatSigned(row.percent, 'percent') }}</span>
        </span>
      </template>
      <template #cell-value="{ row }">
        <SignedValue data-part="value" :value="row.estimated_value ?? null" kind="money" :cost-missing="row.cost_missing" class="font-semibold" />
      </template>
      <template #cell-cause="{ row }">
        <CauseSelect v-if="review && diverges(row)" :cause="causeOf(row)" :item-name="row.item.name" @change="emit('cause', row, $event)" />
        <span v-else data-part="cause" class="text-sm text-text-body">{{ diverges(row) ? CAUSE_LABELS[causeOf(row)] : '—' }}</span>
      </template>
      <template #cell-alerts="{ row }">
        <ItemAlerts :moved="row.moved_during_count" :accepted="isAccepted(row.id)" :cost-missing="row.cost_missing === true" />
      </template>
      <template #cell-actions="{ row }">
        <ResultItemMenu :item="row" @recount="emit('recount', row)" @rounds="emit('rounds', row)" @exclude="emit('exclude', row)" />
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
  </div>
</template>
