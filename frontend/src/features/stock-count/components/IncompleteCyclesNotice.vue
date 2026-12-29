<script setup lang="ts">
// The cycles that did not close for lack of a measurement (Stock-Count 32 §10.5, D2; decision 146; G06n
// "Ciclo incompleto (insumo sem medição)"): one notice per cycle, with its days and the count of items, never
// a value. Each one links to the closing, where "Contar os que faltaram" completes it.
import { TriangleAlert } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseAlert } from '@/shared/components'

import { RESULT_ROUTE_NAME } from '../constants'
import type { IncompleteCycle } from '../schemas/cmv.schema'
import { cycleDates } from '../utils'

const { incomplete } = defineProps<{ incomplete: IncompleteCycle[] }>()

const itemsText = (count: number) => `${count} ${count === 1 ? 'insumo' : 'insumos'} sem medição no fechamento`
</script>

<template>
  <BaseAlert v-for="cycle in incomplete" :key="cycle.end.execution.id" data-part="cmv-incomplete" tone="warning" :icon="TriangleAlert">
    <span class="flex flex-wrap items-center gap-x-3 gap-y-1">
      <span>O ciclo de {{ cycleDates(cycle) }} fica fora do relatório: {{ itemsText(cycle.missing_items) }}. Uma contagem tardia completa o ciclo.</span>
      <RouterLink
        :to="{ name: RESULT_ROUTE_NAME, params: { executionId: cycle.end.execution.id } }"
        class="font-semibold underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        Ver {{ cycle.end.execution.code }}
      </RouterLink>
    </span>
  </BaseAlert>
</template>
