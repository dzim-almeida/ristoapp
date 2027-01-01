<script setup lang="ts">
import { ArrowDown, ArrowUp } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge } from '@/shared/components'

import { useRouteTarget } from '../composables/useRouteTarget'
import { CHART_COLORS, ROUTES } from '../constants'
import type { PriceRow } from '../types'
import { priceChange, priceDifference, priceVariation, wentUp } from '../utils'
import { ROW_TAP } from './tap-area'

const { row, largest } = defineProps<{
  row: PriceRow
  /** The largest difference of the card, up or down: its bar is the whole width. */
  largest: number
}>()

const target = useRouteTarget()
const link = computed(() => target(ROUTES.item, { params: { itemId: row.item.id } }))
const up = computed(() => wentUp(row))
// Geometry only: the difference that is written stays in decimal text
const width = computed(() => `${(Math.abs(Number(row.difference)) / largest) * 100}%`)
</script>

<template>
  <li class="relative flex flex-col gap-1.5">
    <div class="flex items-center gap-2">
      <span class="min-w-0 truncate text-sm leading-5 font-semibold text-text" :title="row.item.name">
        <RouterLink v-if="link" :to="link" :class="[ROW_TAP, 'rounded-sm underline-offset-2 hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none']">
          {{ row.item.name }}
        </RouterLink>
        <template v-else>{{ row.item.name }}</template>
      </span>
      <BaseBadge :tone="up ? 'danger' : 'success'" shape="pill" :icon="up ? ArrowUp : ArrowDown" class="shrink-0 gap-1! font-semibold! [&>svg]:stroke-[2.5]">
        <span><span class="sr-only">{{ up ? 'Subiu ' : 'Baixou ' }}</span>{{ priceVariation(row) }}</span>
      </BaseBadge>
      <span class="ml-auto shrink-0 text-caption leading-5 font-bold text-text tabular-nums">{{ priceDifference(row) }}</span>
    </div>
    <div aria-hidden="true" class="h-2 overflow-hidden rounded-full bg-divider">
      <div data-part="bar" :class="['h-full min-w-2 rounded-full', CHART_COLORS[up ? 'red' : 'green'].bg]" :style="{ width }" />
    </div>
    <p class="text-xs leading-4 text-text-muted">{{ priceChange(row) }}</p>
  </li>
</template>
