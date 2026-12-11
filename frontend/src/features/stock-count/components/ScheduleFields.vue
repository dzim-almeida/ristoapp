<script setup lang="ts">
import { CalendarDays, Clock } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseChipGroup, BaseField, BaseIconTile, BaseInput, BaseSelect } from '@/shared/components'

import { FREQUENCY_FORM_OPTIONS, MONTH_DAY_OPTIONS, TIME_ZONE_LABEL, WEEKDAY_CHIPS } from '../constants'
import type { Frequency, RoutinePreview } from '../types'
import { weekdayDay } from '../utils'

const { preview, startsOn } = defineProps<{
  frequency: Frequency
  weekdays: number[]
  monthDay: number | null
  startsOn: string | null
  scheduledTime: string
  /** The next dates of the server (D2); null while the schedule is incomplete. */
  preview: RoutinePreview | null
  frequencyError?: string
  weekdaysError?: string
  monthDayError?: string
  startsOnError?: string
  scheduledTimeError?: string
}>()

const emit = defineEmits<{
  'update:frequency': [value: Frequency]
  'update:weekdays': [value: number[]]
  'update:monthDay': [value: number | null]
  'update:startsOn': [value: string | null]
  'update:scheduledTime': [value: string]
  blur: [field: 'weekdays' | 'monthDay' | 'startsOn' | 'scheduledTime']
}>()

// F15: the time comes filled (08:00); on focus it is selected, so what is typed replaces it
function selectAll(event: FocusEvent): void {
  ;(event.target as HTMLInputElement).select()
}

// "A partir de" is typed as dd/mm/aaaa (BaseInput has no date type) and handed back as YYYY-MM-DD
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

const nextDates = computed(() =>
  preview && preview.next_dates.length > 0
    ? `Próximas ocorrências: ${preview.next_dates.map(weekdayDay).join(' · ')}. O horário só ordena a lista do dia; o atraso conta por dia.`
    : 'Preencha a frequência para ver as próximas ocorrências.',
)
</script>

<template>
  <section aria-labelledby="schedule-title" class="flex flex-col gap-5">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="Clock" size="sm" />
      <div>
        <h2 id="schedule-title" class="text-base font-semibold text-text">Frequência e programação</h2>
        <p class="mt-0.5 text-sm text-text-muted">Quando a contagem deve abrir.</p>
      </div>
    </div>

    <!-- Two columns on tablets (frequency and time, the time zone below), three from 1024 px (frame 13) -->
    <div data-part="schedule-grid" class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <BaseField label="Frequência" :error="frequencyError" required data-field="frequency">
        <BaseSelect
          :model-value="frequency"
          :options="FREQUENCY_FORM_OPTIONS"
          :invalid="Boolean(frequencyError)"
          @update:model-value="emit('update:frequency', $event as Frequency)"
        />
      </BaseField>
      <BaseField label="Horário previsto" :error="scheduledTimeError" required data-field="scheduledTime">
        <BaseInput
          :model-value="scheduledTime"
          mask="##:##"
          inputmode="numeric"
          placeholder="08:30"
          :invalid="Boolean(scheduledTimeError)"
          @update:model-value="emit('update:scheduledTime', $event ?? '')"
          @focus="selectAll"
          @blur="emit('blur', 'scheduledTime')"
        />
      </BaseField>
      <BaseField label="Fuso horário" data-field="timezone">
        <BaseInput :model-value="TIME_ZONE_LABEL" readonly disabled />
      </BaseField>
    </div>

    <fieldset v-if="frequency === 'weekly'" class="flex flex-col gap-2" data-field="weekdays">
      <legend id="weekdays-legend" class="mb-2 text-xs font-semibold tracking-wider text-text-body uppercase">Dias da semana</legend>
      <BaseChipGroup
        :model-value="weekdays.map(String)"
        :options="WEEKDAY_CHIPS"
        legend="Dias da semana"
        :invalid="Boolean(weekdaysError)"
        @update:model-value="
          emit('update:weekdays', $event.map(Number));
          emit('blur', 'weekdays')
        "
      />
      <p v-if="weekdaysError" class="text-sm text-danger-text" role="alert">{{ weekdaysError }}</p>
    </fieldset>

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
        @update:model-value="
          emit('update:monthDay', $event === null ? null : Number($event));
          emit('blur', 'monthDay')
        "
      />
    </BaseField>

    <BaseField
      v-if="frequency === 'biweekly'"
      label="A partir de"
      hint="A cada 14 dias a partir desta data."
      :error="startsOnError"
      required
      data-field="startsOn"
      class="sm:max-w-xs"
    >
      <BaseInput
        :model-value="startsOnText"
        mask="##/##/####"
        inputmode="numeric"
        placeholder="dd/mm/aaaa"
        :invalid="Boolean(startsOnError)"
        @update:model-value="typeStartsOn($event ?? '')"
        @blur="emit('blur', 'startsOn')"
      />
    </BaseField>

    <p
      data-part="next-dates"
      class="flex items-start gap-2 rounded-xl border border-info-border bg-info-soft px-4 py-3 text-sm text-info"
      aria-live="polite"
    ><CalendarDays class="mt-0.5 size-4 shrink-0" aria-hidden="true" /><span>{{ nextDates }}</span></p>
  </section>
</template>
