<script setup lang="ts">
// "Maiores compras do período" (Dashboard 12 §5.1): the five items with the biggest value received in
// the chosen cycle. The bar is drawing only (decision D4 of Dashboard 10): values stay text.
import { computed } from 'vue'

import { BaseEmptyState } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { PurchasesPending } from '../schemas/purchases-pending.schema'
import type { CycleRef } from '../types'

import CycleSelect from './CycleSelect.vue'

const props = defineProps<{ purchases: PurchasesPending['purchases']; cycles: CycleRef[] }>()
const emit = defineEmits<{ select: [executionId: string | undefined] }>()

const maxValue = computed(() => Math.max(0, ...props.purchases.top.map((row) => Number(row.value))))
const width = (value: string) => (maxValue.value === 0 ? 0 : (Number(value) / maxValue.value) * 100)
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex items-start justify-between gap-3">
      <div class="flex flex-col gap-1">
        <h3 class="text-base font-semibold text-text">Maiores compras do período</h3>
        <p v-if="props.purchases.cycle" class="text-sm text-text-muted">
          Recebido no ciclo, estornos descontados · total de {{ formatMoney(props.purchases.total_value) }}
        </p>
      </div>
      <CycleSelect
        v-if="props.purchases.cycle && props.cycles.length > 0"
        :cycles="props.cycles"
        :selected="props.purchases.cycle.execution_id"
        @select="(id) => emit('select', id)"
      />
    </div>

    <BaseEmptyState v-if="props.purchases.state === 'no_cycle'" title="Aparece depois da segunda contagem completa" />
    <BaseEmptyState v-else-if="props.purchases.state === 'no_purchases'" title="Nenhuma compra neste ciclo" />
    <ol v-else class="flex flex-col gap-3">
      <li v-for="row in props.purchases.top" :key="row.stock_item_id" class="flex flex-col gap-1">
        <div class="flex items-center justify-between gap-3 text-sm">
          <span class="truncate text-text-body">{{ row.name }}</span>
          <span class="shrink-0 font-medium text-text">{{ formatMoney(row.value) }}</span>
        </div>
        <div class="h-2 w-full overflow-hidden rounded-full bg-surface-subtle" aria-hidden="true">
          <div class="h-full rounded-full bg-chart-green" :style="{ width: `${width(row.value)}%` }" />
        </div>
      </li>
    </ol>
  </article>
</template>
