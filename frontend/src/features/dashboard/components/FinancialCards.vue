<script setup lang="ts">
// The four cards of the top (Dashboard 08 §7.2, frame D1): they all talk about the last closed cycle
import { Boxes, TrendingUp, TriangleAlert, Wallet } from '@lucide/vue'

import { BaseIconTile } from '@/shared/components'

import type { Financial, TopCards } from '../schemas/financial.schema'
import { formatSignedMoney } from '../utils'

import MetricCard from './MetricCard.vue'
import VariationLine from './VariationLine.vue'

const props = defineProps<{ top: TopCards; incomplete: Financial['incomplete_closing'] }>()

const missing = (count: number) => (count === 1 ? 'Falta 1 insumo no fechamento' : `Faltam ${count} insumos no fechamento`)
</script>

<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <MetricCard label="CMV do período" :value="formatSignedMoney(props.top.cmv.value)" :icon="TrendingUp" value-class="text-chart-real">
      <p v-if="props.incomplete" class="text-sm text-amber">{{ missing(props.incomplete.missing_items) }}</p>
      <VariationLine v-else :variation="props.top.cmv.variation" :no-comparison="props.top.cmv.no_comparison" label="vs. ciclo anterior" />
    </MetricCard>

    <MetricCard label="Estoque no fim" :value="formatSignedMoney(props.top.stock_end.value)" :icon="Boxes">
      <VariationLine :variation="props.top.stock_end.variation" :no-comparison="props.top.stock_end.no_comparison" label="vs. ciclo anterior" />
    </MetricCard>

    <MetricCard label="Compras recebidas" :value="formatSignedMoney(props.top.purchases.value)" :icon="Wallet">
      <VariationLine :variation="props.top.purchases.variation" :no-comparison="props.top.purchases.no_comparison" label="vs. ciclo anterior" />
    </MetricCard>

    <MetricCard label="Perdas declaradas" :value="formatSignedMoney(props.top.losses.value)" :icon="TriangleAlert">
      <VariationLine
        :variation="props.top.losses.variation"
        :no-comparison="props.top.losses.no_comparison"
        :without-value-count="props.top.losses.without_value_count"
        label="vs. ciclo anterior"
      />
    </MetricCard>
  </div>
</template>
