<script setup lang="ts">
import { ChartLine, Package, ShoppingCart, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import type { Cmv } from '../types'
import { wholeMoney } from '../utils'

const { summary } = defineProps<{
  /** undefined while it loads. */
  summary: Cmv['summary'] | undefined
}>()

const CARDS = [
  { field: 'cmv', label: 'CMV do período', icon: ChartLine, tone: 'brand' },
  { field: 'stock_value', label: 'Estoque contado', icon: Package, tone: 'neutral' },
  { field: 'purchases_value', label: 'Compras recebidas', icon: ShoppingCart, tone: 'info' },
  { field: 'losses_value', label: 'Perdas registradas', icon: TriangleAlert, tone: 'amber' },
] as const

// A number that does not exist leaves, instead of a dash (D2)
const cards = computed(() => CARDS.filter(({ field }) => !summary || summary[field] !== null))
</script>

<template>
  <ul data-part="summary" aria-label="Números do período" class="grid grid-cols-2 gap-3 sm:auto-cols-fr sm:grid-flow-col sm:grid-cols-none lg:gap-4">
    <li v-for="{ field, label, icon, tone } in cards" :key="field" class="min-w-0">
      <!-- Four in a row on a tablet: 14 px at the sides, or "Perdas registradas" is cut -->
      <BaseStatCard class="sm:max-lg:px-3.5" size="lg" fit :label="label" :icon="icon" :tone="tone" :loading="!summary" :value="summary ? wholeMoney(summary[field]) : ''" />
    </li>
  </ul>
</template>
