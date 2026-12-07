<script setup lang="ts">
// "Ciclos fechados" (G03a, proposal A; Stock-Count 32 §10.5): one closed cycle per row, from one closing to
// the next, with its CMV and "Revisado em" when it changed after the validation (Q2A). The note of the
// average cost shows only in a cycle with a partial count (D3). The closing opens the cycle item by item.
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { CYCLE_ROUTE_NAME } from '../constants'
import type { Cycle } from '../schemas/cmv.schema'
import { CYCLE_PARTIAL_NOTE, cycleSpan, lastRevision, shortDate } from '../utils'

const { cycles } = defineProps<{ cycles: Cycle[] }>()

const columns: TableColumn[] = [
  { key: 'span', label: 'Ciclo', sticky: true },
  { key: 'closing', label: 'Contagem' },
  { key: 'total', label: 'CMV fechado', align: 'end' },
  { key: 'situation', label: 'Situação' },
]
const rows = computed(() => cycles)
</script>

<template>
  <BaseTable :columns="columns" :rows="rows" :row-key="(row) => row.end.execution.id" caption="Ciclos fechados do período">
    <template #cell-span="{ row }">
      <span class="flex flex-col gap-0.5">
        <span data-part="cycle-span" class="font-medium text-text tabular-nums">{{ cycleSpan(row) }}</span>
        <span v-if="row.partial_counts > 0" data-part="cycle-partial-note" class="max-w-xl text-xs whitespace-normal text-text-muted">{{ CYCLE_PARTIAL_NOTE }}</span>
      </span>
    </template>
    <template #cell-closing="{ row }">
      <RouterLink
        data-part="cycle-code"
        :to="{ name: CYCLE_ROUTE_NAME, params: { executionId: row.end.execution.id } }"
        class="font-medium text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        {{ row.end.execution.code }}
      </RouterLink>
    </template>
    <template #cell-total="{ row }">
      <span data-part="cycle-total" class="font-semibold text-text tabular-nums">{{ formatMoney(row.total) }}</span>
    </template>
    <template #cell-situation="{ row }">
      <BaseBadge v-if="lastRevision(row)" data-part="cycle-situation" tone="amber" shape="pill">Revisado em {{ shortDate(lastRevision(row)!.at) }}</BaseBadge>
      <BaseBadge v-else data-part="cycle-situation" tone="success" shape="pill">Fechado</BaseBadge>
    </template>
  </BaseTable>
</template>
