<script setup lang="ts">
import { computed } from 'vue'

import { BaseSkeleton } from '@/shared/components'
import { compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { MovementItem } from '../types'
import { formatUnitCost } from '../utils'

const { item, loading = false } = defineProps<{
  item: MovementItem | null
  loading?: boolean
}>()

const unit = computed(() => (item ? (UNIT_LABELS[item.unit] ?? item.unit) : ''))
/** Production orders hold part of the stock (Inventory 14): only the free part may leave by Saída. */
const hasReservations = computed(() => Boolean(item && compareDecimal(item.reserved_quantity, '0') > 0))
</script>

<template>
  <!-- The "Saldo em estoque atual" box of the Figma (317:1057, Transactions 10 §9.3) -->
  <div data-part="item-summary" class="rounded-xl border border-border/90 bg-surface-muted p-3.5">
    <div v-if="loading || !item" class="flex flex-col gap-2" aria-busy="true">
      <BaseSkeleton class="h-4 w-40" />
      <BaseSkeleton class="h-4 w-56" />
    </div>
    <div v-else class="flex flex-col gap-2">
      <p class="flex items-center justify-between gap-3 text-xs text-text-body">
        Saldo em estoque atual:
        <span
          data-part="stock"
          class="rounded-lg border border-border/80 bg-surface px-2 py-0.5 text-xs font-bold text-text tabular-nums"
        >
          {{ formatDecimal(item.stock) }} {{ unit }}
        </span>
      </p>
      <p v-if="hasReservations" data-part="reserved" class="text-2xs text-text-body">
        Reservado para produção: <strong class="font-semibold text-text">{{ formatDecimal(item.reserved_quantity) }} {{ unit }}</strong>
        · Livre: <strong class="font-semibold text-text">{{ formatDecimal(item.free_quantity) }} {{ unit }}</strong>
      </p>
      <!-- text-body: text-muted on surface-muted falls below 4.5:1 in 11 px. Last purchase on the
           same line: the Figma has no room for it (D5) -->
      <p data-part="costs" class="border-t border-border/60 pt-2 text-2xs text-text-body">
        Custo médio: <strong class="font-semibold text-text">{{ formatUnitCost(item.average_cost, unit) ?? '—' }}</strong>
        ·
        <span data-part="last-purchase">
          Última compra:
          <strong class="font-semibold text-text">{{ formatUnitCost(item.last_purchase_cost, unit) ?? 'sem compras' }}</strong>
        </span>
      </p>
    </div>
  </div>
</template>
