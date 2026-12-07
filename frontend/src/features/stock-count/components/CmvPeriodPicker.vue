<script setup lang="ts">
// The period of the CMV (G03a; Stock-Count 24 §9.1 and 32 §10.5): the four modes (a cycle never lasts a day) and, for the fixed ones, "‹ {label} ›".
// "Datas livres" opens the range picker, up to today and 366 days.
import { Calendar, ChevronLeft, ChevronRight } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseDateRangePicker, BaseField, BaseIconButton, BaseSegmentedControl, type DateRange, type SegmentedOption } from '@/shared/components'

import { freePeriodError, type CmvFilters } from '../schemas/cmv-filters.schema'
import { periodLabel, periodOf, shiftPeriod, type CmvMode } from '../utils'

const { filters, today, apiError = null } = defineProps<{
  filters: CmvFilters
  /** The operational day of now. */
  today: string
  /** CMV_PERIOD_INVALID from the API, as a reserve of the check made here. */
  apiError?: string | null
}>()
const emit = defineEmits<{ change: [filters: CmvFilters] }>()

const MODES: SegmentedOption[] = [
  { value: 'semana', label: 'Semana' },
  { value: 'quinzena', label: 'Quinzena' },
  { value: 'mes', label: 'Mês' },
  { value: 'livre', label: 'Datas livres' },
]

const mode = computed({
  get: () => filters.mode,
  set: (next: string) => {
    const chosen = next as CmvMode
    if (chosen === filters.mode) return
    // The reference day is the end of the period shown, never after today
    if (chosen === 'livre') emit('change', { mode: 'livre', start: filters.start, end: filters.end > today ? today : filters.end })
    else emit('change', { mode: chosen, ...periodOf(chosen, filters.end > today ? today : filters.end) })
  },
})

const fixed = computed(() => (filters.mode === 'livre' ? null : filters.mode))
const label = computed(() => periodLabel(filters.mode, filters))
const nextBlocked = computed(() => fixed.value === null || shiftPeriod(fixed.value, filters, 1).start > today)
function move(direction: -1 | 1): void {
  if (fixed.value) emit('change', { mode: fixed.value, ...shiftPeriod(fixed.value, filters, direction) })
}

// --- free dates ------------------------------------------------------------------------------------
const range = ref<DateRange>({ start: filters.start, end: filters.end })
watch(
  () => [filters.start, filters.end],
  ([start, end]) => (range.value = { start: start!, end: end! }),
)
const rangeError = ref<string | null>(null)
function pick(next: DateRange): void {
  range.value = next
  rangeError.value = null
  if (!next.start || !next.end) return
  const period = { start: next.start, end: next.end }
  rangeError.value = freePeriodError(period, today)
  if (!rangeError.value) emit('change', { mode: 'livre', ...period })
}
</script>

<template>
  <div data-part="cmv-picker" class="flex flex-col gap-3 lg:flex-row lg:items-start">
    <BaseSegmentedControl v-model="mode" :options="MODES" legend="Período do CMV" tone="brand" />
    <div v-if="fixed" class="flex items-center gap-1 rounded-xl border border-border bg-surface px-2 py-1 shadow-field">
      <BaseIconButton :icon="ChevronLeft" label="Período anterior" data-part="period-previous" @click="move(-1)" />
      <span data-part="period-label" class="flex min-w-44 items-center justify-center gap-2 px-2 text-sm font-semibold text-text tabular-nums">
        <Calendar class="size-4 text-text-muted" aria-hidden="true" />{{ label }}
      </span>
      <BaseIconButton :icon="ChevronRight" label="Próximo período" data-part="period-next" :disabled="nextBlocked" @click="move(1)" />
    </div>
    <BaseField v-else label="Datas" :error="rangeError ?? apiError ?? undefined" class="min-w-72">
      <BaseDateRangePicker :model-value="range" :max="today" data-part="period-range" @update:model-value="pick" />
    </BaseField>
  </div>
</template>
