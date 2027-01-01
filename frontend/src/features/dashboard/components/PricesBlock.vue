<script setup lang="ts">
import { computed } from 'vue'

import { BaseLink, BaseSkeleton } from '@/shared/components'

import { useRouteTarget } from '../composables/useRouteTarget'
import { NO_PRICES, ROUTES } from '../constants'
import { toPeriodQuery } from '../schemas/period-query.schema'
import type { PeriodChoice, Purchases } from '../types'
import { pricesDescription } from '../utils'
import BlockCard from './BlockCard.vue'
import PriceRow from './PriceRow.vue'
import { FOOT_TAP } from './tap-area'

const { prices, period } = defineProps<{
  /** undefined while they load. */
  prices: NonNullable<Purchases['prices']> | undefined
  period: PeriodChoice | null
}>()

/** As many rows as the API sends: fewer spread over the height of the card, which is the one of the suppliers. */
const FULL = 5

const target = useRouteTarget()
const all = computed(() => target(ROUTES.allPrices, { query: toPeriodQuery(period) }))
const largest = computed(() => Math.max(0, ...(prices?.rows ?? []).map(({ difference }) => Math.abs(Number(difference)))))
</script>

<template>
  <BlockCard title="Preço dos insumos" :description="prices && pricesDescription(prices.comparison)" :aria-busy="!prices" class="flex flex-col">
    <div v-if="!prices" class="flex flex-col gap-4.5 px-5 pb-4.5"><BaseSkeleton v-for="row in 5" :key="row" height="h-14" /></div>
    <p v-else-if="!prices.rows.length" class="px-5 pb-4.5 text-caption leading-5 text-text-body">{{ NO_PRICES }}</p>
    <template v-else>
      <ul
        aria-label="Preço dos insumos"
        :class="['flex flex-1 flex-col gap-4.5 px-5 pt-0.5 pb-4.5 lg:min-h-95 lg:gap-2.75', prices.rows.length < FULL && 'lg:justify-evenly']"
      >
        <PriceRow v-for="row in prices.rows" :key="row.item.id" :row="row" :largest="largest" />
      </ul>
      <footer v-if="all" class="border-t border-divider px-5 py-3.25 leading-4.5"><BaseLink :to="all" size="sm" :class="FOOT_TAP">Ver todos os preços ›</BaseLink></footer>
    </template>
  </BlockCard>
</template>
