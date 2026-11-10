<script setup lang="ts">
import { Printer, Tag } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseIconButton, BaseIconTile, BaseTable, type TableColumn } from '@/shared/components'

import type { LotLabel, LotLabels } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
import { PORTION_STATUS_PRESENTATION } from './lot-presentation'

const { labels, busy = false } = defineProps<{
  labels: LotLabels
  /** A print is running. */
  busy?: boolean
}>()

const emit = defineEmits<{ printAll: []; print: [label: LotLabel] }>()

const columns: TableColumn[] = [
  { key: 'label', label: 'Etiqueta' },
  { key: 'status', label: 'Situação' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
  { key: 'printed', label: 'Última impressão' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const printable = computed(() => labels.labels.filter((label) => label.printable).length)
const printsNoun = (count: number) => (count === 1 ? '1 impressão' : `${count} impressões`)
</script>

<template>
  <section aria-labelledby="lot-labels-title" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex flex-wrap items-start justify-between gap-3 p-6 pb-4">
      <div class="flex items-start gap-3">
        <BaseIconTile :icon="Tag" tone="brand" size="sm" />
        <div>
          <h2 id="lot-labels-title" class="text-base font-semibold text-text">Etiquetas</h2>
          <p class="text-xs text-text-muted">Uma por porção. A reimpressão usa as datas gravadas no lote.</p>
        </div>
      </div>
      <BaseButton variant="secondary" size="sm" :leading-icon="Printer" :disabled="printable === 0 || busy" @click="emit('printAll')">
        Imprimir Todas
      </BaseButton>
    </header>
    <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
      <BaseTable
        :columns="columns"
        :rows="labels.labels"
        :row-key="(row: LotLabel) => row.portion_id"
        caption="Etiquetas do lote"
        :row-muted="(row: LotLabel) => !row.printable"
      >
        <template #cell-label="{ row }">
          <span class="font-semibold text-text">{{ row.label }}</span>
        </template>
        <template #cell-status="{ row }">
          <BaseBadge :tone="PORTION_STATUS_PRESENTATION[row.status].tone" shape="pill" size="sm" class="whitespace-nowrap">
            {{ PORTION_STATUS_PRESENTATION[row.status].label }}
          </BaseBadge>
        </template>
        <template #cell-quantity="{ row }">
          <span class="whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.quantity, labels.unit) }}</span>
        </template>
        <template #cell-printed="{ row }">
          <template v-if="row.last_printed_at">
            <p class="text-sm whitespace-nowrap text-text">{{ formatDateTime(row.last_printed_at) }}</p>
            <p class="text-xs text-text-muted">{{ row.last_printed_by_name }} · {{ printsNoun(row.print_count) }}</p>
          </template>
          <span v-else class="text-sm text-text-muted">Nunca impressa</span>
        </template>
        <template #cell-actions="{ row }">
          <div class="flex justify-end">
            <!-- Not printable: disabled but focusable, the reason in the tooltip (decisions 61 and 80) -->
            <BaseIconButton
              :icon="Printer"
              :label="row.printable ? `Imprimir ${row.label}` : `${row.label}: ${row.not_printable_reason ?? 'não pode ser impressa'}`"
              :disabled="!row.printable || busy"
              @click="emit('print', row)"
            />
          </div>
        </template>
      </BaseTable>
    </div>
  </section>
</template>
