<script setup lang="ts">
import { Package, Receipt, Wallet } from '@lucide/vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { AVERAGE_COST_LABEL, LAST_PURCHASE_LABEL, UNIT_LABELS } from '../constants'
import type { Item, RecipeByItem } from '../types'
import { formatCostAmount, formatQuantity, formatUnitCost } from '../utils'

const { item, showCosts, recipe = null } = defineProps<{
  item: Item
  /** Cost and value: hidden from cooks (decision 16). */
  showCosts: boolean
  /** Recipe of a semi-prepared item: its theoretical cost goes under the average (decision 10). */
  recipe?: RecipeByItem | null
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
            :label="AVERAGE_COST_LABEL"
            :value="item.average_cost === null ? '—' : formatCostAmount(item.average_cost)"
            :suffix="item.average_cost === null ? undefined : `/ ${UNIT_LABELS[item.unit]}`"
            :icon="Receipt"
          />
        </li>
        <li>
          <BaseStatCard label="Valor em estoque" :value="formatMoney(item.stock_value)" :icon="Wallet" tone="brand" />
        </li>
      </template>
    </ul>
    <!-- Information only (ADR-001): never part of a value, so a line, not a fourth card (D1) -->
    <p v-if="showCosts" data-part="last-purchase" class="mt-2 text-xs text-text-muted">
      {{ LAST_PURCHASE_LABEL }}:
      {{ item.last_purchase_cost === null ? 'sem compras' : formatUnitCost(item.last_purchase_cost, item.unit) }}
    </p>
    <!-- null for the cook (decision 31): the line goes with the other costs -->
    <p v-if="showCosts && recipe?.cost_per_unit" data-part="theoretical-cost" class="mt-1 text-xs text-text-muted">
      Custo teórico da ficha: {{ formatUnitCost(recipe.cost_per_unit, recipe.unit) }}
    </p>
  </div>
</template>
