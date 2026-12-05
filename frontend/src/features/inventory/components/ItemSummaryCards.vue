<script setup lang="ts">
import { Package, Receipt, Wallet } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { AVERAGE_COST_LABEL, LAST_PURCHASE_LABEL } from '../constants'
import type { Item, RecipeByItem } from '../types'
import { displayUnitCost, formatQuantity, formatUnitCost } from '../utils'
import CountedAgo from './CountedAgo.vue'

const { item, showCosts, recipe = null } = defineProps<{
  item: Item
  /** Cost and value: hidden from cooks (decision 16). */
  showCosts: boolean
  /** Recipe of a semi-prepared item: its theoretical cost goes under the average (decision 10). */
  recipe?: RecipeByItem | null
}>()

const averageCost = computed(() => (item.average_cost === null ? null : displayUnitCost(item.average_cost, item.unit)))
</script>

<template>
  <div class="@container">
    <!-- Three numbers in one look (Inventory 08 revision 3): the level is a status and sits by
         the name in the header. A cook sees the stock only, in the same third of the row -->
    <ul data-part="item-summary" class="grid grid-cols-1 items-start gap-4 @xl:grid-cols-3">
      <!-- "contado há X dias" sits under the card inside the cell, with the color of its tone
           (Inventory 32 §11.4): the card caption is grey only. The grid aligns the cells at the
           top, so the other cards keep the card's height instead of the cell's -->
      <li class="flex flex-col gap-2">
        <BaseStatCard label="Saldo atual" :value="formatQuantity(item.stock, item.unit)" :icon="Package" />
        <CountedAgo :at="item.last_counted_at" class="px-1" />
      </li>
      <template v-if="showCosts">
        <li>
          <!-- The unit as a suffix: "R$ 10,75" stays on one line -->
          <BaseStatCard
            :label="AVERAGE_COST_LABEL"
            :value="averageCost?.amount ?? '—'"
            :suffix="averageCost ? `/ ${averageCost.unit}` : undefined"
            :icon="Receipt"
            caption="média das entradas"
          />
        </li>
        <li>
          <BaseStatCard
            label="Valor em estoque"
            :value="formatMoney(item.stock_value)"
            :icon="Wallet"
            tone="brand"
            caption="saldo × custo médio"
          />
        </li>
      </template>
    </ul>
    <!-- Information only (ADR-001): never part of a value, so a line, not a fourth card (D1).
         A semi-prepared item is never bought: it shows the theoretical cost instead (review R4) -->
    <p v-if="showCosts && item.kind === 'raw'" data-part="last-purchase" class="mt-2 text-xs text-text-muted">
      {{ LAST_PURCHASE_LABEL }}:
      {{ item.last_purchase_cost === null ? 'sem compras' : formatUnitCost(item.last_purchase_cost, item.unit) }}
    </p>
    <!-- null for the cook (decision 31): the line goes with the other costs -->
    <p v-if="showCosts && recipe?.cost_per_unit" data-part="theoretical-cost" class="mt-1 text-xs text-text-muted">
      Custo teórico da ficha: {{ formatUnitCost(recipe.cost_per_unit, recipe.unit) }}
    </p>
  </div>
</template>
