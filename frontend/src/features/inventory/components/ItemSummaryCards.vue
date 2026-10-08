<script setup lang="ts">
import { Activity, Package, Receipt, Wallet } from '@lucide/vue'

import { BaseIconTile, BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { VALUATION_COST_LABELS } from '../constants'
import type { Item } from '../types'
import { formatQuantity, formatUnitCost } from '../utils'
import StockLevelBadge from './StockLevelBadge.vue'

const { item, showCosts } = defineProps<{
  item: Item
  /** Cost and value: hidden from cooks (decision 16). */
  showCosts: boolean
}>()
</script>

<template>
  <div class="@container">
    <ul data-part="item-summary" :class="['grid grid-cols-1 gap-4 @xl:grid-cols-2', showCosts ? '@5xl:grid-cols-4' : '']">
      <li>
        <BaseStatCard label="Saldo atual" :value="formatQuantity(item.stock, item.unit)" :icon="Package" />
      </li>
      <li>
        <!-- Same look as BaseStatCard, which shows text only: here the value is a badge (D2) -->
        <div class="flex h-full items-center justify-between gap-4 rounded-xl border border-border/90 bg-surface p-4 shadow-field">
          <dl class="flex min-w-0 flex-col gap-2">
            <dt class="truncate text-xs font-medium text-text-muted">Nível</dt>
            <dd><StockLevelBadge :level="item.stock_level" /></dd>
          </dl>
          <BaseIconTile :icon="Activity" />
        </div>
      </li>
      <template v-if="showCosts">
        <li>
          <BaseStatCard
            :label="VALUATION_COST_LABELS[item.valuation_method]"
            :value="formatUnitCost(item.current_cost, item.unit) ?? '—'"
            :icon="Receipt"
          />
        </li>
        <li>
          <BaseStatCard label="Valor em estoque" :value="formatMoney(item.stock_value)" :icon="Wallet" tone="brand" />
        </li>
      </template>
    </ul>
  </div>
</template>
