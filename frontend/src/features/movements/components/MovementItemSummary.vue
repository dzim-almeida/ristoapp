<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge, BaseSkeleton } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { MovementItem } from '../types'
import { formatUnitCost } from '../utils'

const { item, loading = false } = defineProps<{
  item: MovementItem | null
  loading?: boolean
}>()

const unit = computed(() => (item ? (UNIT_LABELS[item.unit] ?? item.unit) : ''))
</script>

<template>
  <div data-part="item-summary" class="rounded-xl border border-border bg-surface-subtle px-4 py-3 text-sm">
    <div v-if="loading || !item" class="flex flex-col gap-2" aria-busy="true">
      <BaseSkeleton class="h-4 w-40" />
      <BaseSkeleton class="h-4 w-56" />
    </div>
    <div v-else class="flex flex-col gap-1.5">
      <p class="flex items-center justify-between gap-3">
        <span class="text-text-body">Saldo em estoque</span>
        <BaseBadge size="sm" data-part="stock">{{ formatDecimal(item.stock) }} {{ unit }}</BaseBadge>
      </p>
      <!-- text-body: text-muted on surface-subtle is 4.34:1, below AA -->
      <p class="text-text-body">Custo médio: {{ formatUnitCost(item.average_cost, unit) ?? '—' }}</p>
      <p class="text-text-body" data-part="last-purchase">
        Última compra: {{ formatUnitCost(item.last_purchase_cost, unit) ?? 'sem compras' }}
      </p>
    </div>
  </div>
</template>
