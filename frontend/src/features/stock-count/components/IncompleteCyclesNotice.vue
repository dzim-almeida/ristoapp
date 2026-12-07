<script setup lang="ts">
// The cycles that did not close for lack of a measurement (Stock-Count 32 §10.5, D2; decision 146): a notice
// with the count of cycles and of items, never a value. Each one links to the closing, where "Contar os que
// faltaram" completes it.
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert } from '@/shared/components'

import { RESULT_ROUTE_NAME } from '../constants'
import type { IncompleteCycle } from '../schemas/cmv.schema'

const { incomplete } = defineProps<{ incomplete: IncompleteCycle[] }>()

const missing = computed(() => incomplete.reduce((sum, cycle) => sum + cycle.missing_items, 0))
const text = computed(
  () =>
    `${incomplete.length} ${incomplete.length === 1 ? 'ciclo incompleto' : 'ciclos incompletos'} no período: faltam ${missing.value} ${missing.value === 1 ? 'insumo' : 'insumos'} sem medição.`,
)
</script>

<template>
  <BaseAlert v-if="incomplete.length > 0" data-part="cmv-incomplete" tone="warning" :icon="TriangleAlert">
    <span class="flex flex-wrap items-center gap-x-3 gap-y-1">
      <span>{{ text }}</span>
      <RouterLink
        v-for="cycle in incomplete"
        :key="cycle.end.execution.id"
        :to="{ name: RESULT_ROUTE_NAME, params: { executionId: cycle.end.execution.id } }"
        class="font-semibold underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        Ver {{ cycle.end.execution.code }}
      </RouterLink>
    </span>
  </BaseAlert>
</template>
