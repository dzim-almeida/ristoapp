<script setup lang="ts">
import { CalendarDays, Repeat } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref, watch } from 'vue'

import { BaseCard, BaseChipGroup, BaseField, BaseInput, BaseSectionHeader, BaseSegmentedControl, BaseSelect } from '@/shared/components'

import { FREQUENCY_OPTIONS, LIST_WEEKDAY_CHIPS, MONTH_DAY_OPTIONS } from '../constants'
import type { PurchaseListFrequency, PurchaseListStatus } from '../types'
import { nextDatesText } from '../utils'

const { frequency, weekdays, monthDay, startsOn, preview, today, status = 'active', weekdaysError, monthDayError, startsOnError, disabled = false } = defineProps<{
  frequency: PurchaseListFrequency
  weekdays: number[]
  monthDay: number | null
  /** `YYYY-MM-DD`, or `null` while the typed text is not a real day. */
  startsOn: string | null
  /** The next dates calculated on the screen (Purchasing 16 D3); `[]` while the calendar is incomplete. */
  preview: string[]
  /** Today in the time zone of the lists: the first date of the preview is "hoje" when it is today. */
  today: string
  status?: PurchaseListStatus
  weekdaysError?: string
  monthDayError?: string
  startsOnError?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:frequency': [value: PurchaseListFrequency]
  'update:weekdays': [value: number[]]
  'update:monthDay': [value: number | null]
  'update:startsOn': [value: string | null]
}>()

const phone = useMediaQuery('(max-width: 639px)')

// "Começa em" is typed as dd/mm/aaaa (BaseInput has no date type) and handed back as YYYY-MM-DD
const toText = (day: string | null) => (day ? day.split('-').reverse().join('/') : '')
const startsOnText = ref(toText(startsOn))
// Only a real day comes back to the text: a half typed or impossible one stays as typed
watch(
  () => startsOn,
  (day) => {
    if (day !== null) startsOnText.value = toText(day)
  },
)
function typeStartsOn(text: string): void {
  startsOnText.value = text
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(text)
  const day = match ? `${match[3]}-${match[2]}-${match[1]}` : null
  // An impossible day (31/02) is not a day
  const valid = day !== null && new Date(`${day}T12:00:00Z`).toISOString().startsWith(day)
  emit('update:startsOn', valid ? day : null)
}

const previewText = computed(() => {
  if (status === 'inactive') return 'Lista inativa: fora do calendário.'
  const text = nextDatesText({ next_dates: preview, due_today: preview[0] === today })
  return text ? `Próxima compra: ${text}` : 'Escolha os dias para ver a próxima compra.'
})
</script>

<template>
  <BaseCard>
    <BaseSectionHeader title="Quando comprar" :icon="CalendarDays" />
    <div class="mt-5 flex flex-col gap-5">
      <!-- The frequency, with the weekdays beside it on a weekly list (they wrap under it when the card is narrow) -->
      <div data-part="frequency-row" class="grid gap-x-8 gap-y-5 sm:items-start" :class="frequency === 'weekly' ? 'sm:grid-cols-[auto_minmax(0,1fr)]' : ''">
        <BaseField label="Frequência" required data-field="frequency" class="min-w-0">
          <!-- Four options do not fit a phone (390 px) without cutting the labels: a select takes their place -->
          <BaseSelect
            v-if="phone"
            :model-value="frequency"
            :options="[...FREQUENCY_OPTIONS]"
            :disabled="disabled"
            @update:model-value="emit('update:frequency', $event as PurchaseListFrequency)"
          />
          <BaseSegmentedControl
            v-else
            :model-value="frequency"
            :options="[...FREQUENCY_OPTIONS]"
            legend="Frequência"
            tone="brand"
            :disabled="disabled"
            @update:model-value="emit('update:frequency', $event as PurchaseListFrequency)"
          />
        </BaseField>

        <fieldset v-if="frequency === 'weekly'" class="flex min-w-0 flex-col gap-2" data-field="weekdays">
          <legend class="mb-2 text-xs font-semibold tracking-wider text-text-body uppercase">Dias da semana <span aria-hidden="true">*</span></legend>
          <BaseChipGroup
            :model-value="weekdays.map(String)"
            :options="LIST_WEEKDAY_CHIPS"
            legend="Dias da semana"
            :invalid="Boolean(weekdaysError)"
            :disabled="disabled"
            @update:model-value="emit('update:weekdays', $event.map(Number))"
          />
          <p v-if="weekdaysError" class="text-sm text-danger-text" role="alert">{{ weekdaysError }}</p>
        </fieldset>
      </div>

      <BaseField
        v-if="frequency === 'monthly'"
        label="Dia do mês"
        hint="Em meses mais curtos, vale o último dia."
        :error="monthDayError"
        required
        data-field="monthDay"
        class="sm:max-w-xs"
      >
        <BaseSelect
          :model-value="monthDay === null ? null : String(monthDay)"
          :options="MONTH_DAY_OPTIONS"
          placeholder="Escolha o dia"
          :invalid="Boolean(monthDayError)"
          :disabled="disabled"
          @update:model-value="emit('update:monthDay', $event === null ? null : Number($event))"
        />
      </BaseField>

      <BaseField label="Começa em" :error="startsOnError" required data-field="startsOn" class="min-w-0 sm:max-w-56">
        <BaseInput
          :model-value="startsOnText"
          name="purchase-list-starts-on"
          mask="##/##/####"
          inputmode="numeric"
          placeholder="dd/mm/aaaa"
          :leading-icon="CalendarDays"
          :invalid="Boolean(startsOnError)"
          :disabled="disabled"
          @update:model-value="typeStartsOn($event ?? '')"
        />
      </BaseField>

      <p data-part="preview" class="flex items-start gap-2 text-sm text-text-body" aria-live="polite">
        <Repeat class="mt-0.5 size-4 shrink-0 text-text-muted" aria-hidden="true" /><span>{{ previewText }}</span>
      </p>
    </div>
  </BaseCard>
</template>
