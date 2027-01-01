<script setup lang="ts">
import { computed, toRef } from 'vue'

import { BaseLink, BaseSkeleton } from '@/shared/components'
import { usePhone } from '@/shared/composables/useScreen'

import { useDishChart } from '../composables/useDishChart'
import { useRouteTarget } from '../composables/useRouteTarget'
import { ROUTES } from '../constants'
import { toPeriodQuery } from '../schemas/period-query.schema'
import type { PeriodChoice } from '../types'
import { plural } from '../utils'
import BlockCard from './BlockCard.vue'
import BlockError from './BlockError.vue'
import DishesChart from './DishesChart.vue'
import SizeLegend from './SizeLegend.vue'
import { FOOT_TAP } from './tap-area'

const props = defineProps<{ period: PeriodChoice | null }>()

const { data, isError, isFetching, refetch } = useDishChart(toRef(() => props.period))
const phone = usePhone()

const sized = computed(() => data.value?.source === 'sales')
const description = computed(() => {
  if (!data.value) return undefined
  const { source, cycles, cycles_with_sales: compared } = data.value
  if (source === 'recipes') return 'Todos os pratos ativos, com os valores das fichas de hoje'
  return compared < cycles ? `Todos os pratos ativos, com vendas de ${compared} de ${plural(cycles, 'ciclo', 'ciclos')}` : 'Todos os pratos ativos'
})
const cut = computed(() => {
  const { dishes = [], dishes_total: found = 0 } = data.value ?? {}
  return dishes.length < found ? `Mostrando ${dishes.length} de ${plural(found, 'prato', 'pratos')}.` : null
})
const out = computed(() => {
  const count = data.value?.out_of_chart ?? 0
  return count > 0 ? `${plural(count, 'prato', 'pratos')} fora do gráfico, sem custo ou sem preço próprio.` : null
})

const target = useRouteTarget()
const all = computed(() => target(ROUTES.allDishes, { query: toPeriodQuery(props.period) }))
const which = computed(() => target(ROUTES.allDishes, { query: { ...toPeriodQuery(props.period), fora: '1' } }))
</script>

<template>
  <BlockCard v-if="data" title="Pratos" :description="description">
    <template v-if="sized && !phone && data.dishes.length" #aside><SizeLegend /></template>
    <p v-if="!data.dishes.length" class="px-5 pb-4.5 text-caption leading-5 text-text-body">Nenhum prato com custo e preço para mostrar.</p>
    <DishesChart v-else :dishes="data.dishes" :sized="sized" class="px-5 pb-3.5" />
    <footer v-if="all || cut || out" class="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 border-t border-divider px-5 py-3.25 max-sm:flex-col max-sm:items-start">
      <BaseLink v-if="all" :to="all" size="sm" :class="FOOT_TAP">Ver todos os pratos ›</BaseLink>
      <div v-if="cut || out" class="flex flex-wrap items-center gap-x-2 gap-y-1.5 text-xs leading-4 text-text-muted max-sm:flex-col max-sm:items-start">
        <p v-if="cut">{{ cut }}</p>
        <p v-if="out">{{ out }}</p>
        <BaseLink v-if="out && which" :to="which" size="sm" :class="FOOT_TAP">Ver quais ›</BaseLink>
      </div>
    </footer>
  </BlockCard>
  <BlockError v-else-if="isError" :retrying="isFetching" @retry="refetch()" />
  <BlockCard v-else title="Pratos" aria-busy="true">
    <div class="px-5 pb-4.5"><BaseSkeleton height="h-80" /></div>
  </BlockCard>
</template>
