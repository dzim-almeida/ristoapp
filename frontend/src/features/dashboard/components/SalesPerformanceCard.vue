<script setup lang="ts">
// "Desempenho de vendas" (Dashboard 10 §5.1): the most and least sold of the last closed cycle
import { computed, ref } from 'vue'

import { BaseSegmentedControl, BaseSelect } from '@/shared/components'
import CardEmpty from './CardEmpty.vue'

import type { SalesMenu, SalesPerformance } from '../schemas/sales-menu.schema'
import { formatCycleDayMonth } from '../utils'

import RankingList from './RankingList.vue'

const props = defineProps<{
  performance: SalesPerformance
  cycle: SalesMenu['cycle']
  categories: SalesMenu['category_options']
  category: string | null
}>()
const emit = defineEmits<{ 'update:category': [value: string | null] }>()

const view = ref<'top' | 'bottom'>('top')
const hasBottom = computed(() => props.performance.bottom.length > 0)
const rows = computed(() => (view.value === 'top' || !hasBottom.value ? props.performance.top : props.performance.bottom))

const categoryOptions = computed(() => [
  { value: null, label: 'Todas as categorias' },
  ...props.categories.map((category) => ({ value: category.id, label: category.name })),
  { value: 'resale', label: 'Revenda' },
])

const coverageText = computed(() => {
  const coverage = props.performance.coverage
  if (!coverage) return ''
  const leftOut = props.performance.left_out_postings
  const base = `${coverage.covered_days} de ${coverage.days} dias com vendas lançadas`
  return leftOut > 0 ? `${base} · ${leftOut} ${leftOut === 1 ? 'lançamento' : 'lançamentos'} fora do ciclo` : base
})

const withoutSales = computed(() => {
  const count = props.performance.dishes_without_sales
  if (!count) return ''
  return count === 1 ? '1 ficha ativa sem venda no ciclo' : `${count} fichas ativas sem venda no ciclo`
})
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div class="flex flex-col gap-1">
        <h3 class="text-[15px] font-bold text-text">Desempenho de vendas</h3>
        <p v-if="cycle" class="text-sm text-text-muted">Unidades vendidas · ciclo {{ formatCycleDayMonth(cycle.start_day, cycle.end_day) }}</p>
        <p v-if="coverageText" class="text-xs text-amber">{{ coverageText }}</p>
      </div>
      <BaseSelect
        :model-value="category"
        :options="categoryOptions"
        label="Categoria"
        @update:model-value="(value) => emit('update:category', value as string | null)"
      />
    </div>

    <template v-if="performance.state === 'no_sales'">
      <CardEmpty title="Nenhuma venda lançada neste ciclo" />
    </template>
    <template v-else-if="performance.state === 'no_window'">
      <CardEmpty title="Sem dia de venda neste ciclo" description="Dois fechamentos no mesmo dia: o ciclo não tem dia de venda." />
    </template>
    <template v-else>
      <BaseSegmentedControl
        v-if="hasBottom"
        v-model="view"
        legend="Ordem do ranking"
        :options="[
          { value: 'top', label: 'Mais vendidos' },
          { value: 'bottom', label: 'Menos vendidos' },
        ]"
      />
      <RankingList :rows="rows" />
      <p v-if="withoutSales" class="text-xs text-text-muted">{{ withoutSales }}</p>
    </template>
  </article>
</template>
