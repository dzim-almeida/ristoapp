<script setup lang="ts">
import { BaseBadge } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { PostingListEntry } from '../types'
import { formatPercent } from '../utils'

/** The revenue of one posting of the history: the cell of the table and the line of the card. */
const { posting } = defineProps<{ posting: PostingListEntry }>()
</script>

<template>
  <span class="flex flex-col items-end gap-0.5">
    <!-- An API before Sales 31 sends no revenue: only the part with a recipe or a resale item -->
    <span v-if="posting.total_revenue === undefined" data-part="revenue" class="font-semibold text-text tabular-nums">
      {{ formatPercent(posting.revenue_percent) }}
    </span>
    <template v-else>
      <span data-part="revenue" class="font-semibold whitespace-nowrap text-text tabular-nums">
        {{ formatMoney(posting.total_revenue) }}
      </span>
      <BaseBadge v-if="posting.value_pending" data-part="value-pending" tone="amber" shape="pill" size="sm">A confirmar</BaseBadge>
      <span data-part="coverage" class="max-w-28 text-right text-2xs text-text-muted">
        {{ posting.total_revenue === null ? 'sem valor' : `${formatPercent(posting.revenue_percent)} com ficha ou revenda` }}
      </span>
    </template>
  </span>
</template>
