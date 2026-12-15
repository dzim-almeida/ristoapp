<script setup lang="ts">
import { Ellipsis, Printer, ScanLine, Tag, Undo2 } from '@lucide/vue'
import { computed } from 'vue'

import {
  BaseBadge,
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseIconButton,
  BaseIconTile,
  BaseTable,
  type TableColumn,
} from '@/shared/components'

import type { LabelUse, LotLabel, LotLabels } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
import { PORTION_STATUS_PRESENTATION } from './lot-presentation'

const {
  labels,
  busy = false,
  lastUses = new Map<number, LabelUse>(),
  canRead = false,
  canReverse = false,
  highlight = null,
} = defineProps<{
  labels: LotLabels
  /** A print is running. */
  busy?: boolean
  /** "Última leitura" by portion number (D6); empty on the device. */
  lastUses?: Map<number, LabelUse>
  /** "Ler esta etiqueta": the app with the reading host (D2). */
  canRead?: boolean
  /** "Estornar leitura": the admin (decision 152). */
  canReverse?: boolean
  /** The portion of the QR link (D07). */
  highlight?: number | null
}>()

// The page prints, reads and gives back (frontend rule §2)
const emit = defineEmits<{ printAll: []; print: [label: LotLabel]; read: [label: LotLabel]; reverse: [use: LabelUse] }>()

// D05: "Uma por porção, com quem leu por último."
const columns: TableColumn[] = [
  { key: 'label', label: 'Etiqueta' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
  { key: 'status', label: 'Situação' },
  { key: 'lastUse', label: 'Última leitura' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const printable = computed(() => labels.labels.filter((label) => label.printable).length)
const readable = (label: LotLabel) => canRead && (label.status === 'stored' || label.status === 'label_pending')
/** The last reading can still be reversed by the admin (Production 23 §10.5); a reversed one shows "Estornada". */
function reversible(label: LotLabel): LabelUse | null {
  const use = lastUses.get(label.portion_number)
  return canReverse && use?.can_reverse && !use.reversed ? use : null
}
</script>

<template>
  <section aria-labelledby="lot-labels-title" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex flex-wrap items-start justify-between gap-3 p-6 pb-4">
      <div class="flex items-start gap-3">
        <BaseIconTile :icon="Tag" tone="brand" size="sm" />
        <div>
          <h2 id="lot-labels-title" class="text-base font-semibold text-text">Etiquetas</h2>
          <p class="text-xs text-text-muted">Uma por porção, com quem leu por último.</p>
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
        :row-muted="(row: LotLabel) => row.status === 'used' || row.status === 'replaced'"
      >
        <template #cell-label="{ row }">
          <span
            :data-part="row.portion_number === highlight ? 'highlighted-label' : 'label'"
            :class="['font-semibold text-text', row.portion_number === highlight ? 'rounded-md bg-primary-soft px-1.5 py-0.5 text-primary' : '']"
          >
            {{ row.label }}
          </span>
        </template>
        <template #cell-quantity="{ row }">
          <span class="whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.quantity, labels.unit) }}</span>
        </template>
        <template #cell-status="{ row }">
          <BaseBadge :tone="PORTION_STATUS_PRESENTATION[row.status].tone" shape="pill" size="sm" class="whitespace-nowrap">
            {{ PORTION_STATUS_PRESENTATION[row.status].label }}
          </BaseBadge>
        </template>
        <template #cell-lastUse="{ row }">
          <template v-if="lastUses.get(row.portion_number)">
            <p data-part="last-use" class="text-sm whitespace-nowrap text-text">{{ lastUses.get(row.portion_number)!.actor_name }}</p>
            <p class="text-xs whitespace-nowrap text-text-muted">
              {{ formatDateTime(lastUses.get(row.portion_number)!.used_at) }}
              <template v-if="lastUses.get(row.portion_number)!.reference"> · {{ lastUses.get(row.portion_number)!.reference!.code }}</template>
            </p>
            <BaseBadge v-if="lastUses.get(row.portion_number)!.reversed" data-part="reversed" tone="neutral" shape="pill" size="sm">Estornada</BaseBadge>
          </template>
          <span v-else data-part="last-use" class="text-sm text-text-muted">—</span>
        </template>
        <template #cell-actions="{ row }">
          <div class="flex justify-end">
            <BaseDropdownMenu align="end" width="md">
              <template #trigger>
                <BaseIconButton :icon="Ellipsis" :label="`Ações para ${row.label}`" />
              </template>
              <BaseDropdownMenuItem v-if="readable(row)" :icon="ScanLine" @select="emit('read', row)">Ler esta etiqueta</BaseDropdownMenuItem>
              <BaseDropdownMenuItem v-if="reversible(row)" :icon="Undo2" @select="emit('reverse', reversible(row)!)">Estornar leitura</BaseDropdownMenuItem>
              <!-- Not printable: disabled, the reason in its text (decisions 61 and 80) -->
              <BaseDropdownMenuItem :icon="Printer" :disabled="!row.printable || busy" @select="emit('print', row)">
                {{ row.printable ? 'Reimprimir' : `Reimprimir: ${row.not_printable_reason ?? 'não pode ser impressa'}` }}
              </BaseDropdownMenuItem>
            </BaseDropdownMenu>
          </div>
        </template>
      </BaseTable>
    </div>
  </section>
</template>
