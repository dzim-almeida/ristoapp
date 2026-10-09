<script setup lang="ts">
import { Package, Receipt, Wallet } from '@lucide/vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS, VALUATION_COST_LABELS } from '../constants'
import type { Item } from '../types'
import { formatCostAmount, formatQuantity } from '../utils'

const { item, showCosts } = defineProps<{
  item: Item
  /** Cost and value: hidden from cooks (decision 16). */
  showCosts: boolean
}>()
</script>

<template>
  <div class="@container">
    <!-- Three numbers in one look (Inventory 08 revision 3): the level is a status and sits by
         the name in the header. A cook sees the stock only, in the same third of the row -->
    <ul data-part="item-summary" class="grid grid-cols-1 gap-4 @xl:grid-cols-3">
      <li>
        <BaseStatCard label="Saldo atual" :value="formatQuantity(item.stock, item.unit)" :icon="Package" />
      </li>
      <template v-if="showCosts">
        <li>
          <!-- The unit as a suffix: "R$ 10,75" stays on one line -->
          <BaseStatCard
            :label="VALUATION_COST_LABELS[item.valuation_method]"
            :value="item.current_cost === null ? '—' : formatCostAmount(item.current_cost)"
            :suffix="item.current_cost === null ? undefined : `/ ${UNIT_LABELS[item.unit]}`"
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
