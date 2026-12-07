<script setup lang="ts">
// "Desvio de rendimento" (Dashboard 11 §5.1): how many completed orders of the cycle yielded less than planned
import { BaseEmptyState } from '@/shared/components'

import type { ProductionCount } from '../schemas/production-count.schema'
import { formatCycleShort } from '../utils'

import YieldBar from './YieldBar.vue'

const props = defineProps<{ data: ProductionCount['yield'] }>()
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-col gap-1">
      <h3 class="text-base font-semibold text-text">Desvio de rendimento</h3>
      <p v-if="props.data.cycle" class="text-sm text-text-muted">
        Ordens concluídas no ciclo · {{ formatCycleShort(props.data.cycle.start_day, props.data.cycle.end_day) }}
      </p>
    </div>

    <BaseEmptyState v-if="props.data.state === 'no_cycle'" title="Aparece depois da segunda contagem completa" />
    <BaseEmptyState v-else-if="props.data.state === 'no_orders'" title="Nenhuma ordem concluída no ciclo" />
    <template v-else>
      <p class="flex flex-wrap items-baseline gap-x-2 text-text">
        <span class="text-3xl font-bold">{{ props.data.below_planned }} de {{ props.data.total }}</span>
        <span class="text-sm text-text-muted">ordens renderam menos que o planejado</span>
      </p>
      <YieldBar :low="props.data.low" :slightly-below="props.data.slightly_below" :on-target="props.data.on_target" />
    </template>
  </article>
</template>
