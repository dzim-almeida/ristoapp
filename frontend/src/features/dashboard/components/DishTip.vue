<script setup lang="ts">
// The dish under the pointer, or the list of the ones at the same point. `card`: under the chart, on touch screens
import { ChevronRight } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { formatMoney } from '@/shared/utils/decimal'

import { useRouteTarget } from '../composables/useRouteTarget'
import { HEALTH_COLORS } from '../constants'
import type { DishRow } from '../types'
import { dishCost, dishRoute, dishSold, percent } from '../utils'

const { dishes } = defineProps<{ dishes: DishRow[]; card?: boolean }>()

const MOST = 5

const target = useRouteTarget()
const only = computed(() => (dishes.length === 1 ? dishes[0]! : null))
const link = computed(() => only.value && target(...dishRoute(only.value)))
const rows = computed(() => dishes.slice(0, MOST).map((dish) => ({ dish, to: target(...dishRoute(dish)) })))
</script>

<template>
  <component
    :is="card && link ? RouterLink : 'div'"
    v-if="only"
    :to="card && link ? link : undefined"
    :class="[
      'flex items-center gap-2.5 rounded-xl border border-border-strong bg-surface px-3 py-2.5',
      card ? 'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none' : 'shadow-popover',
    ]"
  >
    <svg v-if="card" aria-hidden="true" viewBox="0 0 12 12" class="size-3 shrink-0"><circle cx="6" cy="6" r="6" :class="HEALTH_COLORS[only.health ?? 'balanced']" /></svg>
    <div class="min-w-0 flex-1 text-xs leading-4 text-text-body">
      <p class="text-caption leading-5 font-semibold wrap-break-word text-text">{{ only.name }}</p>
      <p>
        {{ dishCost(only) }}<template v-if="card && dishSold(only)"> · {{ dishSold(only) }}</template>
      </p>
      <p v-if="!card && dishSold(only)">{{ dishSold(only) }}</p>
      <p v-if="only.estimated">Custo estimado pela ficha de hoje</p>
    </div>
    <ChevronRight v-if="card && link" aria-hidden="true" class="size-4 shrink-0 text-text-muted" />
  </component>

  <div v-else :class="['rounded-xl border border-border-strong bg-surface px-3 py-2.5', !card && 'shadow-popover']">
    <p class="text-caption leading-5 font-semibold text-text">{{ dishes.length }} pratos neste ponto</p>
    <ul class="text-xs leading-4">
      <li v-for="{ dish, to } in rows" :key="`${dish.kind}-${dish.id}`">
        <component
          :is="to ? RouterLink : 'div'"
          :to="to ?? undefined"
          :class="['grid grid-cols-[minmax(0,1fr)_auto_2.75rem] gap-x-2 rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none', card ? 'py-2.5' : 'py-1', to && 'group']"
        >
          <span class="truncate text-text-body underline-offset-2 group-hover:underline" :title="dish.name">{{ dish.name }}</span>
          <span class="font-semibold text-text tabular-nums">{{ formatMoney(dish.cost) }}</span>
          <span class="text-right text-text-muted tabular-nums">{{ percent(dish.cmv_percent) }}</span>
        </component>
      </li>
    </ul>
    <p v-if="dishes.length > MOST" class="pt-1 text-xs leading-4 text-text-muted">mais {{ dishes.length - MOST }}</p>
  </div>
</template>
