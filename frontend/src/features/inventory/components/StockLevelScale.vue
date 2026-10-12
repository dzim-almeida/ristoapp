<script setup lang="ts">
import { computed, useId } from 'vue'

import { compareDecimal, formatDecimal, multiplyDecimal } from '@/shared/utils/decimal'

import type { StockLevel, Unit } from '../types'
import { formatQuantity } from '../utils'
import StockLevelBadge from './StockLevelBadge.vue'

// The levels of decision 11 with the numbers of this item (Inventory 07 revision 5): the
// user sees where each level starts while choosing the minimum and the maximum
const { min, max, unit } = defineProps<{
  min: string | null
  max: string | null
  unit: Unit | null
}>()

const titleId = useId()

const levels = computed<{ level: StockLevel; range: string }[] | null>(() => {
  // Only a valid range has levels: the form shows the errors of the fields themselves
  if (min === null || max === null || unit === null || compareDecimal(max, min) <= 0) return null
  const quantity = (value: string) => formatQuantity(value, unit)
  // Critical is "up to 50% of the minimum", exact (4 places cover half of 3 places)
  const half = multiplyDecimal(min, '0.5', 4)
  return [
    { level: 'out_of_stock', range: quantity('0') },
    { level: 'critical', range: `até ${quantity(half)}` },
    { level: 'low', range: `abaixo de ${quantity(min)}` },
    { level: 'ideal', range: `de ${formatDecimal(min)} a ${quantity(max)}` },
    { level: 'excess', range: `acima de ${quantity(max)}` },
  ]
})
</script>

<template>
  <div class="rounded-xl border border-border bg-surface-muted p-4">
    <p :id="titleId" class="mb-3 text-xs font-semibold tracking-wider text-text-body uppercase">Níveis de estoque</p>
    <ul v-if="levels" :aria-labelledby="titleId" class="grid grid-cols-1 gap-3 sm:grid-cols-5">
      <!-- A row on the phone (badge, then the range at the right); a column from 640 px -->
      <li
        v-for="{ level, range } in levels"
        :key="level"
        class="flex items-center justify-between gap-2 sm:flex-col sm:items-start sm:justify-start"
      >
        <StockLevelBadge :level="level" />
        <span class="text-sm text-text-body">{{ range }}</span>
      </li>
    </ul>
    <p v-else class="text-sm text-text-muted">Informe o mínimo e o máximo para ver os níveis de estoque.</p>
  </div>
</template>
