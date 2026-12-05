<script setup lang="ts">
// "Período desta contagem" (Stock-Count 32 §5 and §6): the period of the count and the day it closes,
// in the submission and in the validation. No frame (dashboard decision 78): the pattern of the
// dialogs of the count, with BaseOptionCardGroup. The days come from the API, never calculated here.
import { computed, useId } from 'vue'

import { BaseOptionCard, BaseOptionCardGroup } from '@/shared/components'

import type { ClosingDayChoices } from '../types'
import { closingPeriodText, dayMonth, periodStartOf, weekdayDayMonth } from '../utils'

const { choices, closingDay = null, periodStart = null, coversAllItems, mode } = defineProps<{
  /** The two days to choose from; null on a new submission, which keeps the written day. */
  choices: ClosingDayChoices | null
  /** The day already written (a new submission). */
  closingDay?: string | null
  periodStart?: string | null
  coversAllItems: boolean
  /** The validation names the second day "Dia do corte" and says the day does not change after it. */
  mode: 'submit' | 'validate'
}>()

/** The marked day; nothing is marked unless the parent says so (decision 67). */
const day = defineModel<string | null>({ default: null })

const titleId = useId()
const questionId = useId()
// Before a day is marked, the start shows when it is not after the latest choice (§6)
const start = computed(() => (choices ? periodStartOf(periodStart, day.value ?? choices.same) : null))
const coverage = computed(() => {
  if (!coversAllItems) return 'Contagem de parte dos insumos: cada um é comparado desde a própria última contagem.'
  if (periodStart === null) return 'Primeira contagem completa: não há início para comparar.'
  return null
})
const help = computed(() =>
  mode === 'validate'
    ? 'As vendas até o dia marcado entram nesta contagem. Depois de validada, o dia não muda.'
    : 'As vendas até o dia marcado entram nesta contagem. Contou antes de abrir? Marque o dia anterior.',
)
</script>

<template>
  <section data-part="closing-period" :aria-labelledby="titleId" class="flex flex-col gap-3 rounded-xl border border-border p-4">
    <div class="flex flex-col gap-1">
      <h3 :id="titleId" class="text-sm font-semibold text-text">Período desta contagem</h3>
      <p v-if="start" data-part="period-start" class="text-sm text-text-body">De {{ dayMonth(start) }}</p>
      <p v-if="!choices && closingDay" data-part="period-text" class="text-sm text-text-body">{{ closingPeriodText(periodStart, closingDay) }}</p>
      <p v-if="coverage" data-part="period-coverage" class="text-xs text-text-muted">{{ coverage }}</p>
    </div>
    <template v-if="choices">
      <p :id="questionId" class="text-sm font-medium text-text">Até que dia esta contagem vale?</p>
      <BaseOptionCardGroup v-model="day" :aria-labelledby="questionId" :columns="2" size="compact">
        <BaseOptionCard :value="choices.previous" :title="weekdayDayMonth(choices.previous)" description="Dia anterior" />
        <BaseOptionCard :value="choices.same" :title="weekdayDayMonth(choices.same)" :description="mode === 'validate' ? 'Dia do corte' : 'Hoje'" />
      </BaseOptionCardGroup>
      <p data-part="period-help" class="text-xs text-text-muted">{{ help }}</p>
    </template>
  </section>
</template>
