<script setup lang="ts">
// "CMV unitário do cardápio" (Dashboard 10 §5.2): the five dishes with the highest CMV% of the current sheet
import { CircleAlert } from '@lucide/vue'

import { BaseBadge } from '@/shared/components'
import CardEmpty from './CardEmpty.vue'
import { formatMoney } from '@/shared/utils/decimal'

import { HEALTH_LABELS, HEALTH_TONES } from '../constants'
import type { SalesMenu } from '../schemas/sales-menu.schema'
import { formatCmvPercent } from '../utils'

import TimeBasisChip from './TimeBasisChip.vue'

defineProps<{ menu: SalesMenu['menu_costs'] }>()
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-col gap-1">
      <div class="flex items-center gap-2">
        <h3 class="text-[15px] font-bold text-text">CMV unitário do cardápio</h3>
        <TimeBasisChip text="Ficha atual" />
      </div>
      <p class="text-sm text-text-muted">Custo e preço por porção</p>
    </div>

    <CardEmpty v-if="menu.total_dishes === 0" title="Nenhuma ficha com preço" />
    <template v-else>
      <div class="overflow-x-auto">
        <table class="w-full min-w-[480px] text-sm">
          <thead>
            <tr class="border-b border-divider text-left text-xs tracking-wide text-text-muted uppercase">
              <th class="py-2 font-semibold">Prato</th>
              <th class="py-2 text-right font-semibold">Custo</th>
              <th class="py-2 text-right font-semibold">Preço</th>
              <th class="py-2 text-right font-semibold">Lucro</th>
              <th class="py-2 text-right font-semibold">CMV%</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="dish in menu.dishes" :key="dish.recipe_id" class="border-b border-divider last:border-0">
              <td class="py-2.5 text-text">
                <span class="flex items-center gap-2">
                  {{ dish.name }}
                  <CircleAlert v-if="dish.missing_cost" class="size-4 text-amber" aria-label="Custo incompleto" role="img" />
                </span>
                <span class="text-xs text-text-muted">{{ dish.category_name }}</span>
              </td>
              <td class="py-2.5 text-right text-text-body">{{ formatMoney(dish.cost_per_portion) }}</td>
              <td class="py-2.5 text-right text-text-body">{{ formatMoney(dish.menu_price) }}</td>
              <td class="py-2.5 text-right text-text-body">{{ formatMoney(dish.profit) }}</td>
              <td class="py-2.5 text-right">
                <BaseBadge :tone="HEALTH_TONES[dish.health]" size="sm">
                  {{ formatCmvPercent(dish.cmv_percent) }} · {{ HEALTH_LABELS[dish.health] }}
                </BaseBadge>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="menu.missing_cost_count > 0" class="text-xs text-text-muted">
        {{ menu.missing_cost_count }} {{ menu.missing_cost_count === 1 ? 'ficha com custo incompleto' : 'fichas com custo incompleto' }}
        · um insumo sem custo conta como zero, e o CMV% pode estar menor que o real.
      </p>
    </template>
  </article>
</template>
