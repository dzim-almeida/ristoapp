<script setup lang="ts">
// "Dia a dia" (G03 to G05; Stock-Count 24 §9.5): the days with a CMV, the known part, the rest and the seal.
import { computed } from 'vue'

import { BaseBadge, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { CmvDay } from '../schemas/cmv.schema'
import { cmvDayLabel, cmvDaySeal, cmvRest } from '../utils'

const { days } = defineProps<{ days: CmvDay[] }>()

const rows = computed(() => days.filter((day) => day.value !== null))
const columns: TableColumn[] = [
  { key: 'day', label: 'Dia', sticky: true },
  { key: 'known', label: 'Dia conhecido', align: 'end' },
  { key: 'rest', label: 'Rateado ou estimado', align: 'end' },
  { key: 'value', label: 'CMV do dia', align: 'end' },
  { key: 'seal', label: 'Selo' },
]
const TONES = { Estimado: 'amber', 'Parte conhecida': 'info', Rateado: 'info' } as const
</script>

<template>
  <BaseTable :columns="columns" :rows="rows" :row-key="(row) => row.day" caption="CMV de cada dia do período">
    <template #cell-day="{ row }"><span data-part="cmv-day" class="font-medium text-text">{{ cmvDayLabel(row.day) }}</span></template>
    <template #cell-known="{ row }"><span data-part="cmv-day-known" class="tabular-nums">{{ formatMoney(row.known ?? '0.00') }}</span></template>
    <template #cell-rest="{ row }"><span data-part="cmv-day-rest" class="tabular-nums">{{ formatMoney(cmvRest(row.value!, row.known)) }}</span></template>
    <template #cell-value="{ row }"><span data-part="cmv-day-value" class="font-semibold text-text tabular-nums">{{ formatMoney(row.value) }}</span></template>
    <template #cell-seal="{ row }">
      <BaseBadge v-if="cmvDaySeal(row)" data-part="cmv-day-seal" :tone="TONES[cmvDaySeal(row)!]">{{ cmvDaySeal(row) }}</BaseBadge>
    </template>
  </BaseTable>
</template>
