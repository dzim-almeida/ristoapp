<script setup lang="ts">
import { useElementSize } from '@vueuse/core'
import { computed, useTemplateRef } from 'vue'

import { BaseLink, BaseSkeleton } from '@/shared/components'
import { usePhone } from '@/shared/composables/useScreen'

import { useRouteTarget } from '../composables/useRouteTarget'
import { ROUTES } from '../constants'
import type { Cmv, SelectedPeriod } from '../types'
import { resultColumns, resultGroups, resultLines, resultNotes, type Results, resultSummary } from '../utils'
import BlockCard from './BlockCard.vue'
import ResultsBars from './ResultsBars.vue'
import ResultsLines from './ResultsLines.vue'
import ResultsTable from './ResultsTable.vue'
import { FOOT_TAP } from './tap-area'

const { results, sales, selected } = defineProps<{
  /** undefined while they load. */
  results: Results | undefined
  sales: Cmv['sales'] | undefined
  selected: SelectedPeriod | undefined
}>()

/** The width of the main frames until the chart is measured. */
const WIDTH = { phone: 316, regular: 918 }

const phone = usePhone()
const { width: measured } = useElementSize(useTemplateRef<HTMLElement>('box'))
const width = computed(() => measured.value || (phone.value ? WIDTH.phone : WIDTH.regular))

const target = useRouteTarget()
const link = target(ROUTES.periodCmv)

const money = computed(() => results?.chart_unit === 'money')
const monthly = computed(() => results?.chart_by === 'month')
const title = computed(() => (monthly.value ? 'Resultado por mês' : 'Resultado por ciclo'))
const description = computed(() => {
  if (!results) return undefined
  const each = monthly.value ? 'mês' : 'ciclo'
  return money.value ? `CMV de cada ${each}, em R$. Os ciclos têm durações diferentes.` : `Em % do faturamento de cada ${each}`
})
const columns = computed(() => (results ? resultColumns(results) : []))
// A month is under its own column: there is nothing to name over it
const groups = computed(() => (monthly.value ? [] : resultGroups(columns.value, selected?.period)))
const lines = computed(() => (results ? resultLines(results, selected?.period) : []))
const notes = computed(() => (results ? resultNotes(results, sales ?? null) : []))
</script>

<template>
  <BlockCard :title="title" :description="description" :aria-busy="!results" class="overflow-hidden">
    <template v-if="results && !money" #aside>
      <div aria-hidden="true" class="flex shrink-0 gap-x-4 text-xs leading-4 text-text-muted max-sm:gap-x-2.5 max-sm:pt-1">
        <span class="flex items-center gap-1.5"><span class="h-0.75 w-4 rounded-xs bg-chart-red" />CMV %</span>
        <span class="flex items-center gap-1.5"><span class="h-0.75 w-4 rounded-xs bg-chart-green" />{{ phone ? 'Previsto' : 'Previsto pelas fichas' }}</span>
        <span class="flex items-center gap-1.5"><span class="size-3 rounded-xs bg-chart-red/18" />Acima do previsto</span>
      </div>
    </template>

    <div v-if="!results" class="flex flex-col gap-4 px-5 pb-4.5">
      <BaseSkeleton shape="block" height="h-70" />
      <BaseSkeleton v-for="row in 2" :key="row" height="h-5" />
    </div>
    <template v-else>
      <div class="px-5 pb-4">
        <div ref="box">
          <component :is="money ? ResultsBars : ResultsLines" :columns="columns" :groups="groups" :width="width" :phone="phone" />
        </div>
        <p class="sr-only">{{ resultSummary(results) }}</p>
      </div>
      <ResultsTable :lines="lines" :money="money" :monthly="monthly" />
      <div v-if="notes.length" data-part="notes" class="flex flex-col gap-1 border-t border-divider px-5 py-3 text-xs leading-4 text-text-muted">
        <p v-for="note in notes" :key="note">{{ note }}</p>
      </div>
      <footer v-if="link" class="border-t border-divider px-5 py-3.25 leading-4.5"><BaseLink :to="link" size="sm" :class="FOOT_TAP">Ver CMV por período ›</BaseLink></footer>
    </template>
  </BlockCard>
</template>
