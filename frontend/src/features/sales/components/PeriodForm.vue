<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge, BaseDateRangePicker, BaseField, type DateRange } from '@/shared/components'

import type { PostingPeriod } from '../types'
import { periodDays } from '../utils'

const {
  period,
  max,
  suggested = null,
  error = null,
} = defineProps<{
  period: PostingPeriod | null
  /** Tomorrow: the last day the backend takes. */
  max: string
  /** "Sugerido a partir do último lançamento: de 10/11 até ontem." (null without a posting). */
  suggested?: string | null
  /** The rule broken, from the screen or from the server. */
  error?: string | null
}>()

const emit = defineEmits<{ 'update:period': [period: PostingPeriod | null] }>()

const range = computed<DateRange>(() => ({ start: period?.start ?? null, end: period?.end ?? null }))

function choose(next: DateRange): void {
  emit('update:period', next.start && next.end ? { start: next.start, end: next.end } : null)
}
</script>

<template>
  <div class="flex flex-col gap-4 sm:flex-row sm:items-start">
    <div class="flex min-w-0 flex-1 flex-col gap-1.5">
      <BaseField label="Período" :error="error ?? undefined" required>
        <BaseDateRangePicker :model-value="range" :max="max" placeholder="Escolha o período" :invalid="Boolean(error)" @update:model-value="choose" />
      </BaseField>
      <p v-if="suggested" data-part="suggestion" class="text-xs text-text-muted">{{ suggested }}</p>
    </div>
    <div v-if="period" class="flex flex-col gap-1.5">
      <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Duração</p>
      <BaseBadge shape="pill" data-part="duration">{{ periodDays(period.start, period.end) }}</BaseBadge>
    </div>
  </div>
</template>
