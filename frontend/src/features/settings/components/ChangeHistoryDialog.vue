<script setup lang="ts">
import { History } from '@lucide/vue'
import { computed, toRef } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BasePagination, BaseSkeleton, BaseTable, type TableColumn } from '@/shared/components'
import { toApiError } from '@/shared/api/errors'

import { useChangeHistory } from '../composables/useChangeHistory'
import { HISTORY_PAGE_SIZE } from '../service'
import type { HistoryKind } from '../types'
import { formatChangedAt, formatHistoryValue, historyFieldLabel } from '../utils'

const props = defineProps<{
  kind: HistoryKind
  /** Name of the restaurant, in the subtitle. */
  restaurant: string
}>()

const open = defineModel<boolean>('open', { default: false })
const { page, history } = useChangeHistory(props.kind, toRef(() => open.value))

const title = computed(() => (props.kind === 'parameters' ? 'Histórico de auditoria' : 'Histórico de alterações'))
const COLUMNS: TableColumn[] = [
  { key: 'who', label: 'Quem alterou' },
  { key: 'when', label: 'Data e hora' },
  { key: 'field', label: 'Campo' },
  { key: 'previous', label: 'Anterior' },
  { key: 'next', label: 'Novo' },
]

interface HistoryRow {
  key: string
  who: string
  when: string
  field: string
  previous: string
  next: string
  /** The reason of the version, under its last line. */
  reason: string | null
}

/** One line per changed field; a version without fields is the confirmation (Settings 05 §4.5). */
const rows = computed<HistoryRow[]>(() =>
  (history.data.value?.items ?? []).flatMap((version) => {
    const base = { who: version.changed_by_name, when: formatChangedAt(version.changed_at) }
    const lines =
      version.changes.length === 0
        ? [{ ...base, key: version.id, field: 'Parâmetros confirmados', previous: '', next: '', reason: null }]
        : version.changes.map((change) => ({
            ...base,
            key: `${version.id}:${change.field}`,
            field: historyFieldLabel(change.field),
            previous: formatHistoryValue(change.field, change.previous),
            next: formatHistoryValue(change.field, change.new),
            reason: null as string | null,
          }))
    lines[lines.length - 1]!.reason = version.reason
    return lines
  }),
)

const loadError = computed(() => (history.error.value ? toApiError(history.error.value).message : null))
</script>

<template>
  <BaseDialog v-model:open="open" :title="title" :description="`Alterações registradas para ${restaurant}.`" :icon="History" size="lg">
    <div class="flex flex-col gap-4">
      <BaseSkeleton v-if="history.isPending.value" class="h-40 w-full" />
      <BaseAlert v-else-if="loadError" tone="danger" live>{{ loadError }}</BaseAlert>
      <p v-else-if="history.data.value?.items.length === 0" class="text-sm text-text-muted">Nenhuma alteração registrada.</p>

      <BaseTable v-else :columns="COLUMNS" :rows="rows" :row-key="(row) => row.key" :row-expanded="(row) => row.reason !== null" caption="Alterações registradas">
        <template #cell-field="{ row }"><span data-part="change" class="font-medium text-text">{{ row.field }}</span></template>
        <template #expanded="{ row }"><p data-part="reason" class="text-xs text-text-muted">Motivo: {{ row.reason }}</p></template>
      </BaseTable>

      <BasePagination
        v-if="history.data.value"
        v-model:page="page"
        :page-size="HISTORY_PAGE_SIZE"
        :total="history.data.value.totalItems"
        label="Páginas do histórico"
      />
    </div>
    <template #footer>
      <BaseButton variant="secondary" size="sm" @click="open = false">Fechar</BaseButton>
    </template>
  </BaseDialog>
</template>
