<script setup lang="ts">
// "Pendências" (Dashboard 12 §5.2): what asks for action today. Zero counts go away; the links wait
// for the shortcuts step (deferred, as in Dashboard 08).
import { computed } from 'vue'

import { BaseEmptyState } from '@/shared/components'

import type { PurchasesPending } from '../schemas/purchases-pending.schema'
import { formatLocalDayMonth } from '../utils'

import TimeBasisChip from './TimeBasisChip.vue'

const props = defineProps<{ pendings: PurchasesPending['pendings'] }>()

const cells = computed(() =>
  [
    { key: 'out', label: 'Insumos zerados', count: props.pendings.items_out_of_stock, tone: 'text-danger-text' },
    { key: 'expired', label: 'Lotes vencidos', count: props.pendings.lots_expired, tone: 'text-danger-text' },
    { key: 'validation', label: 'Contagens aguardando validação', count: props.pendings.counts_awaiting_validation, tone: 'text-amber' },
    { key: 'overdue', label: 'Contagens atrasadas', count: props.pendings.counts_overdue, tone: 'text-amber' },
    { key: 'cost', label: 'Insumos com saldo sem custo', count: props.pendings.items_without_cost, tone: 'text-amber' },
  ].filter((cell) => cell.count > 0),
)
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-col gap-1">
      <div class="flex items-center gap-2">
        <h3 class="text-base font-semibold text-text">Pendências</h3>
        <TimeBasisChip text="Hoje" />
      </div>
      <p class="text-sm text-text-muted">O que pede ação hoje, {{ formatLocalDayMonth(props.pendings.as_of) }}</p>
    </div>

    <p v-if="props.pendings.incomplete_closing" class="rounded-lg bg-amber-soft p-3 text-sm text-amber">
      Ciclo sem fechamento completo: faltam {{ props.pendings.incomplete_closing.missing_items }}
      {{ props.pendings.incomplete_closing.missing_items === 1 ? 'insumo' : 'insumos' }}
    </p>

    <BaseEmptyState v-if="props.pendings.total === 0 && !props.pendings.incomplete_closing" title="Nenhuma pendência" />
    <div v-else class="grid grid-cols-2 gap-3">
      <div v-for="cell in cells" :key="cell.key" class="flex items-center justify-between gap-2 rounded-lg border border-border p-3">
        <div class="flex flex-col gap-1">
          <span class="text-xs text-text-muted">{{ cell.label }}</span>
          <span class="text-xl font-bold" :class="cell.tone">{{ cell.count }}</span>
        </div>
      </div>
    </div>
  </article>
</template>
