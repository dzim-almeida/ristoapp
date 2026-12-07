<script setup lang="ts">
// "Valor em estoque" (Dashboard 09 §5.1): the donut by category, with the legend and the coverage of cost
import { computed } from 'vue'

import CardEmpty from './CardEmpty.vue'
import { addDecimal, formatMoney } from '@/shared/utils/decimal'

import { DONUT_COLORS } from '../constants'
import type { Stock } from '../schemas/stock.schema'
import { formatShare, groupCategories } from '../utils'

import DonutChart from './DonutChart.vue'
import TimeBasisChip from './TimeBasisChip.vue'

const props = defineProps<{ value: Stock['value'] }>()

const rows = computed(() => groupCategories(props.value.categories, (a, b) => addDecimal(a, b, 2), (a, b) => addDecimal(a, b, 1)))
const slices = computed(() =>
  rows.value.map((row, index) => ({ name: row.name, value: row.value, color: DONUT_COLORS[index] ?? 'bg-chart-grey' })),
)
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-wrap items-start justify-between gap-2">
      <div class="flex flex-col gap-1">
        <div class="flex items-center gap-2">
          <h3 class="text-[15px] font-bold text-text">Valor em estoque</h3>
          <TimeBasisChip text="Hoje" />
        </div>
        <p class="text-sm text-text-muted">Distribuição por categoria · custo médio atual</p>
      </div>
    </div>

    <div v-if="rows.length > 0" class="flex flex-col items-center gap-4 sm:flex-row sm:items-center sm:gap-5">
      <DonutChart :slices="slices" :total="formatMoney(props.value.total_value)" />
      <div class="flex w-full flex-col text-[13px]">
        <div v-for="(row, index) in rows" :key="row.name" class="grid grid-cols-[minmax(0,1fr)_auto_2.75rem] items-center gap-3 border-b border-border py-2">
          <span class="flex items-center gap-2">
            <span class="size-2.5 shrink-0 rounded-full" :class="DONUT_COLORS[index] ?? 'bg-chart-grey'" aria-hidden="true" />
            <span class="font-semibold whitespace-nowrap text-text">{{ row.name }}</span>
          </span>
          <span class="text-right whitespace-nowrap text-text-body tabular-nums">{{ formatMoney(row.value) }}</span>
          <span class="text-right text-text-muted tabular-nums">{{ formatShare(row.share_percent) }}</span>
        </div>
        <p v-if="props.value.items_without_cost > 0" class="pt-2 text-xs text-amber">
          {{ props.value.items_without_cost }} com saldo sem custo, fora do valor
        </p>
      </div>
    </div>
    <CardEmpty v-else title="Nenhum insumo com saldo" />
  </article>
</template>
