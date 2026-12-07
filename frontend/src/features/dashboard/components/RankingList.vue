<script setup lang="ts">
// The rows of the ranking (Dashboard 10 §5.1): a bar proportional to the first row, and the quantity
// as text. The bar is drawing only (decision D4): no quantity is summed or compared here.
import { computed } from 'vue'

import type { RankingRow } from '../schemas/sales-menu.schema'
import { formatQuantity } from '../utils'

const props = defineProps<{ rows: RankingRow[] }>()

const maxQuantity = computed(() => Math.max(0, ...props.rows.map((row) => Number(row.quantity))))
const width = (row: RankingRow) => (maxQuantity.value === 0 ? 0 : (Number(row.quantity) / maxQuantity.value) * 100)
</script>

<template>
  <ol class="flex flex-col gap-3">
    <li v-for="row in props.rows" :key="`${row.kind}-${row.target_id}`" class="flex flex-col gap-1">
      <div class="flex items-center justify-between gap-3 text-sm">
        <span class="truncate text-text-body">{{ row.name }}</span>
        <span class="shrink-0 font-medium text-text">{{ formatQuantity(row.quantity) }} un.</span>
      </div>
      <div class="h-2 w-full overflow-hidden rounded-full bg-surface-subtle" aria-hidden="true">
        <div class="h-full rounded-full bg-chart-green" :style="{ width: `${width(row)}%` }" />
      </div>
    </li>
  </ol>
</template>
