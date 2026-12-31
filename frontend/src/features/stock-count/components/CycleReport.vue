<script setup lang="ts">
// The tab "Ciclo" of the count report (Stock-Count 67): the CMV of the cycle this count closes and the
// consumption of each item (G01i-1; Stock-Count 32 §10.7). Sales only while they are read (Stock-Count 61).
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

import type { CountReport } from '../schemas/report.schema'
import CycleCmvCard from './CycleCmvCard.vue'
import ReportConsumptionTable from './ReportConsumptionTable.vue'

const { report } = defineProps<{ report: CountReport }>()

const costMissing = computed(() => report.items.some((item) => item.cost_missing))
</script>

<template>
  <div data-part="cycle-report" class="flex flex-col gap-6">
    <CycleCmvCard :cycle="report.cycle" :status="report.cycle_status" />
    <BaseAlert v-if="costMissing" data-part="cost-missing" tone="warning" :icon="TriangleAlert">Há insumo sem custo médio: o CMV pode estar menor.</BaseAlert>
    <ReportConsumptionTable v-if="report.cycle_status === 'closed' && report.cycle" :items="report.items" :cycle="report.cycle" />
  </div>
</template>
