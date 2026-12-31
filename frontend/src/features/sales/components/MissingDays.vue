<script setup lang="ts">
import { computed, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import { MISSING_RANGES_SHOWN } from '../constants'
import type { MissingDays, MissingRange } from '../types'
import { dayMonth, daysAgoLabel, focusWhenFree, missingRangeLabel, periodDays } from '../utils'

/** The days missing in what was posted, with the action beside each range (Sales 41 §8.2). */
const { missing, late = null, canPost = false } = defineProps<{
  missing: MissingDays
  /** Behind too: the delay is the first line here, instead of a second warning above this one. */
  late?: { until: string; days: number; frequency: string } | null
  /** The upload route exists (D4). */
  canPost?: boolean
}>()

const emit = defineEmits<{ post: [range: MissingRange]; mark: [range: MissingRange]; postLate: [] }>()

const all = ref(false)
const shown = computed(() => (all.value ? missing.ranges : missing.ranges.slice(0, MISSING_RANGES_SHOWN)))
const title = computed(() => {
  if (late) return 'Faltam vendas para lançar'
  return missing.total_days === 1 ? 'Falta 1 dia de vendas' : `Faltam ${missing.total_days} dias de vendas`
})
const between = computed(() => {
  if (!late) return 'Nos últimos 90 dias, entre os lançamentos que você já fez.'
  const days = missing.total_days === 1 ? 'E 1 dia' : `E ${missing.total_days} dias`
  return `${days} entre os lançamentos que você já fez, nos últimos 90 dias:`
})
const lineOf = (range: MissingRange) =>
  range.days === 1 ? missingRangeLabel(range) : `${missingRangeLabel(range)} · ${periodDays(range.start, range.end)}`
const spoken = ({ start, end }: MissingRange) => (start === end ? dayMonth(start) : `${dayMonth(start)} a ${dayMonth(end)}`)

// --- focus back after the dialog ----------------------------------------------------------------
const root = useTemplateRef<HTMLElement>('root')
const titleRef = useTemplateRef<HTMLElement>('titleRef')

/**
 * After "Marcar sem vendas": the dialog gives the focus back to the button. Without `start` (the range was
 * marked, and its line goes away) the title of the block takes it, or `fallback` when the block is gone too.
 */
function restoreFocus(start: string | null, fallback: HTMLElement | null): void {
  focusWhenFree(() => (start && root.value?.querySelector<HTMLElement>(`[data-mark="${start}"]`)) || titleRef.value || fallback)
}

defineExpose({ restoreFocus })
</script>

<template>
  <div v-if="missing.ranges.length" ref="root" data-part="missing-days">
    <BaseAlert tone="warning">
      <p ref="titleRef" data-part="title" tabindex="-1" class="font-heading font-bold text-text focus-visible:outline-none">{{ title }}</p>
      <div v-if="late" data-part="late" class="mt-2 mb-3 flex flex-col gap-2 border-b border-amber-border pb-3 sm:flex-row sm:items-center sm:justify-between">
        <span>
          <span class="font-semibold text-text">Vendas lançadas até {{ dayMonth(late.until) }}, {{ daysAgoLabel(late.days) }}</span>
          <span class="block text-xs text-text-body">Sua frequência é {{ late.frequency }}.</span>
        </span>
        <BaseButton v-if="canPost" variant="secondary" size="sm" class="self-start sm:self-auto" @click="emit('postLate')">Lançar o que falta</BaseButton>
      </div>
      <p class="text-xs text-text-body">{{ between }}</p>
      <ul class="mt-1 flex flex-col divide-y divide-amber-border">
        <li v-for="range in shown" :key="range.start" class="flex flex-col gap-2 py-2 sm:flex-row sm:items-center sm:justify-between">
          <span data-part="range-line" class="font-semibold text-text">{{ lineOf(range) }}</span>
          <span class="flex flex-wrap gap-2">
            <BaseButton
              v-if="canPost"
              variant="secondary"
              size="sm"
              :aria-label="`Lançar vendas de ${spoken(range)}`"
              @click="emit('post', range)"
            >
              Lançar
            </BaseButton>
            <BaseButton
              variant="secondary"
              size="sm"
              :data-mark="range.start"
              :aria-label="`Marcar sem vendas de ${spoken(range)}`"
              @click="emit('mark', range)"
            >
              Marcar sem vendas
            </BaseButton>
          </span>
        </li>
      </ul>
      <BaseButton v-if="!all && missing.ranges.length > MISSING_RANGES_SHOWN" variant="secondary" size="sm" class="mt-2" @click="all = true">
        Ver todos ({{ missing.ranges.length }})
      </BaseButton>
    </BaseAlert>
  </div>
</template>
