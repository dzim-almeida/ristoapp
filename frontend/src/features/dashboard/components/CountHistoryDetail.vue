<script setup lang="ts">
// The touch detail of the history on small screens (Dashboard 14 §6, frame R2)
import { formatMoney } from '@/shared/utils/decimal'

import type { HistoryCycle } from '../schemas/history.schema'
import { formatCycleShort, formatPercent, formatSignedPercent } from '../utils'

defineProps<{ item: HistoryCycle }>()
</script>

<template>
  <div class="flex flex-col gap-1 rounded-lg border border-border bg-surface-muted p-3 text-sm">
    <p class="font-semibold text-text">{{ formatCycleShort(item.cycle.start_day, item.cycle.end_day) }} · CMV Real {{ formatMoney(item.value) }}</p>
    <p v-if="item.variation" class="text-text-muted">
      {{ formatSignedPercent(item.variation.change_percent ?? '0') }} vs. ciclo anterior ({{ formatMoney(item.variation.previous) }})
    </p>
    <p v-else class="text-text-muted">Sem comparação · {{ item.no_comparison === 'first_cycle' ? 'primeiro ciclo' : 'ciclo anterior incompleto' }}</p>
  </div>
</template>
