<script setup lang="ts">
import { computed, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import { MISSING_RANGES_SHOWN } from '../constants'
import type { MissingDays, MissingRange } from '../types'
import { dayMonth, missingRangeLabel, periodDays } from '../utils'

/** The days missing in what was posted, with the action beside each range (Sales 41 §8.2). */
const { missing, canPost = false } = defineProps<{
  missing: MissingDays
  /** The upload route exists (D4). */
  canPost?: boolean
}>()

const emit = defineEmits<{ post: [range: MissingRange]; mark: [range: MissingRange] }>()

const all = ref(false)
const shown = computed(() => (all.value ? missing.ranges : missing.ranges.slice(0, MISSING_RANGES_SHOWN)))
const title = computed(() => (missing.total_days === 1 ? 'Falta 1 dia de vendas' : `Faltam ${missing.total_days} dias de vendas`))
const lineOf = (range: MissingRange) =>
  range.days === 1 ? missingRangeLabel(range) : `${missingRangeLabel(range)} · ${periodDays(range.start, range.end)}`
const spoken = ({ start, end }: MissingRange) => (start === end ? dayMonth(start) : `${dayMonth(start)} a ${dayMonth(end)}`)

// --- focus back after the dialog ----------------------------------------------------------------
const root = useTemplateRef<HTMLElement>('root')
const titleRef = useTemplateRef<HTMLElement>('titleRef')

/**
 * After "Marcar sem vendas": the dialog gives the focus back to the button, unless the range was marked
 * and the line is gone. Then the title of the block takes it, or `fallback` when the block is gone too.
 * The dialog returns the focus after its closing animation, so this waits until it is free.
 */
function restoreFocus(start: string, fallback: HTMLElement | null, tries = 10): void {
  setTimeout(() => {
    const free = !document.activeElement || document.activeElement === document.body
    if (free) (root.value?.querySelector<HTMLElement>(`[data-mark="${start}"]`) ?? titleRef.value ?? fallback)?.focus()
    else if (tries > 0) restoreFocus(start, fallback, tries - 1)
  }, 50)
}

defineExpose({ restoreFocus })
</script>

<template>
  <div v-if="missing.ranges.length" ref="root" data-part="missing-days">
    <BaseAlert tone="warning">
      <p ref="titleRef" data-part="title" tabindex="-1" class="font-heading font-bold text-text focus-visible:outline-none">{{ title }}</p>
      <p class="text-xs text-text-body">Nos últimos 90 dias, entre os lançamentos que você já fez.</p>
      <ul class="mt-3 flex flex-col divide-y divide-amber-border">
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
