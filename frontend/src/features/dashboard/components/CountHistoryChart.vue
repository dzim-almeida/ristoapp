<script setup lang="ts">
// The bars of the history (Dashboard 14 §6): one bar per closed cycle, the oldest on the left.
// Always 8 places (4 on small screens); the places before the first cycle are empty boxes.
import { computed, ref } from 'vue'

import { BaseBadge } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { HistoryCycle } from '../schemas/history.schema'
import { axisStep, barHeights, formatCompactMoney, formatCycleShort, formatLocalDayMonth, formatSignedPercent } from '../utils'

const props = defineProps<{ cycles: HistoryCycle[]; compact: boolean; selected: number }>()
const emit = defineEmits<{ select: [index: number] }>()

const places = computed(() => (props.compact ? 4 : 8))
const shown = computed(() => props.cycles.slice(-places.value))
const emptyPlaces = computed(() => places.value - shown.value.length)

const top = computed(() => axisStep(Math.max(0, ...shown.value.map((item) => Number(item.value)))) * 3)
const step = computed(() => top.value / 3)
const heights = computed(() => barHeights(shown.value.map((item) => item.value), top.value))
const ticks = computed(() => [3, 2, 1, 0].map((index) => index * step.value))
const axisLabel = (value: number) => (value === 0 ? 'R$ 0' : `R$ ${value / 1000} mil`)

const hovered = ref<number | null>(null)
// Index of the column in `cycles` (the whole history), so the parent and the chart talk about the same cycle
const offset = computed(() => props.cycles.length - shown.value.length)

function describe(item: HistoryCycle): string {
  const change = item.variation ? formatSignedPercent(item.variation.change_percent ?? '0') : 'sem comparação'
  return `${formatCycleShort(item.cycle.start_day, item.cycle.end_day)}, CMV Real ${formatMoney(item.value)}, ${change}`
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <div class="relative flex gap-2 sm:gap-3" :class="compact ? 'h-48' : 'h-64'" @keydown.esc="hovered = null">
      <!-- Axis and grid lines -->
      <div class="pointer-events-none absolute inset-y-0 left-0 flex w-16 flex-col justify-between pb-6 text-xs text-text-muted" aria-hidden="true">
        <span v-for="tick in ticks" :key="tick">{{ axisLabel(tick) }}</span>
      </div>
      <div class="ml-16 flex flex-1 flex-col justify-between pb-6" aria-hidden="true">
        <span v-for="tick in ticks" :key="tick" class="h-0 border-t border-divider" />
      </div>

      <ol class="absolute inset-y-0 right-0 left-16 flex items-end gap-2 pb-6 sm:gap-3">
        <li v-for="index in emptyPlaces" :key="`empty-${index}`" class="flex flex-1 flex-col items-center justify-end gap-1" aria-hidden="true">
          <span class="h-6 w-full rounded-sm border border-dashed border-border" />
          <span class="text-xs text-text-muted">—</span>
        </li>

        <li v-for="(item, index) in shown" :key="item.cycle.execution_id" class="relative flex h-full flex-1 flex-col items-center justify-end gap-1">
          <button
            type="button"
            class="group flex h-full w-full flex-col items-center justify-end gap-1 rounded-md focus-visible:outline-2 focus-visible:outline-offset-2"
            :aria-label="describe(item)"
            :aria-pressed="compact ? selected === offset + index : undefined"
            @mouseenter="hovered = index"
            @mouseleave="hovered = null"
            @focus="hovered = index"
            @blur="hovered = null"
            @click="compact ? emit('select', offset + index) : undefined"
          >
            <span class="text-xs font-semibold text-text">{{ formatCompactMoney(item.value) }}</span>
            <span class="flex w-full flex-1 items-end">
              <span class="w-full rounded-t-md bg-chart-real transition-[height]" :style="{ height: `${heights[index] * 100}%` }" />
            </span>
          </button>
          <span class="text-xs text-text-muted">{{ formatCycleShort(item.cycle.start_day, item.cycle.end_day) }}</span>
          <span class="text-xs" :class="item.variation ? 'text-text-body' : 'text-text-muted'">
            {{ item.variation ? formatSignedPercent(item.variation.change_percent ?? '0') : 'sem comparação' }}
          </span>
          <BaseBadge v-if="item.revision" tone="amber" size="sm">revisado em {{ formatLocalDayMonth(item.revision.at) }}</BaseBadge>
          <BaseBadge v-if="item.is_last_cycle" tone="neutral" size="sm">último ciclo</BaseBadge>

          <!-- Tip on hover and focus (mouse or keyboard); Esc closes it -->
          <div
            v-if="hovered === index && !compact"
            role="tooltip"
            class="absolute bottom-full z-10 mb-2 w-56 rounded-lg border border-border bg-surface p-3 text-left text-xs shadow-md"
          >
            <p class="font-semibold text-text">{{ formatCycleShort(item.cycle.start_day, item.cycle.end_day) }}</p>
            <p class="text-text-body">CMV Real {{ formatMoney(item.value) }}</p>
            <p class="text-text-muted">
              {{ item.variation ? `${formatSignedPercent(item.variation.change_percent ?? '0')} · ciclo anterior ${formatMoney(item.variation.previous)}` : 'Sem comparação' }}
            </p>
            <p v-if="item.revision?.reason" class="text-text-muted">revisado em {{ formatLocalDayMonth(item.revision.at) }}: {{ item.revision.reason }}</p>
          </div>
        </li>
      </ol>
    </div>
    <p v-if="compact" class="text-xs text-text-muted">Toque numa coluna para ver o detalhe</p>
  </div>
</template>
