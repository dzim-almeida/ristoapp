<script setup lang="ts">
import { parseDate, type DateValue } from '@internationalized/date'
import { CalendarDays, ChevronLeft, ChevronRight } from '@lucide/vue'
import {
  DateRangePickerCalendar,
  DateRangePickerCell,
  DateRangePickerCellTrigger,
  DateRangePickerContent,
  DateRangePickerGrid,
  DateRangePickerGridBody,
  DateRangePickerGridHead,
  DateRangePickerGridRow,
  DateRangePickerHeadCell,
  DateRangePickerHeader,
  DateRangePickerHeading,
  DateRangePickerNext,
  DateRangePickerPrev,
  DateRangePickerRoot,
  DateRangePickerTrigger,
  type DateRange as RekaDateRange,
} from 'reka-ui'
import { computed, inject, ref, useId } from 'vue'

import { FIELD_CONTEXT } from '../BaseField/field-context'

/** Calendar dates as "YYYY-MM-DD" (no time, no zone): the screen turns them into instants (D3). */
export interface DateRange {
  start: string | null
  end: string | null
}

const {
  modelValue,
  max,
  label,
  placeholder = 'Selecione o período',
  invalid = false,
  disabled = false,
} = defineProps<{
  modelValue: DateRange
  /** Last selectable day ("YYYY-MM-DD"); usually today. */
  max?: string
  /** Accessible name when there is no BaseField around (filters), as BaseSelect. */
  label?: string
  placeholder?: string
  invalid?: boolean
  disabled?: boolean
}>()

const emit = defineEmits<{ 'update:modelValue': [range: DateRange] }>()

const field = inject(FIELD_CONTEXT, null)
const isInvalid = computed(() => invalid || Boolean(field?.invalid.value))
const open = ref(false)
// reka-ui writes its own aria-label (the formatted period) on the trigger: the name given here
// goes by aria-labelledby, which wins, with the period after it
const labelId = useId()
const valueId = useId()

// The CalendarDate objects stay inside: in and out it is always "YYYY-MM-DD"
const toDate = (value: string | null): DateValue | undefined => (value ? parseDate(value) : undefined)
const maxValue = computed(() => toDate(max ?? null))
const value = computed<RekaDateRange>(() => ({
  start: toDate(modelValue.start),
  end: toDate(modelValue.end),
}))

function onUpdate(range: RekaDateRange): void {
  // The first click only marks the start: the period goes out with the second day
  if (!range.start || !range.end) return
  emit('update:modelValue', {
    start: range.start.toString(),
    end: range.end.toString(),
  })
  open.value = false
}

const brDate = (value: string): string => value.split('-').reverse().join('/')
const text = computed(() =>
  modelValue.start && modelValue.end ? `${brDate(modelValue.start)} – ${brDate(modelValue.end)}` : null,
)

// "dom." -> "dom": the short weekday of pt-BR comes with a dot
const weekday = (day: string): string => day.replace('.', '')
</script>

<template>
  <div>
    <!-- reka-ui's root has no element of its own: this one takes the positioning classes -->
    <DateRangePickerRoot
      v-model:open="open"
      :model-value="value"
      :max-value="maxValue"
      locale="pt-BR"
      :week-starts-on="0"
      weekday-format="short"
      :disabled="disabled"
      @update:model-value="onUpdate"
    >
      <!-- The look of BaseSelect's trigger (UI-04): 44 px, rounded-xl, the same states -->
      <DateRangePickerTrigger
        :id="field?.inputId"
        :aria-labelledby="label ? `${labelId} ${valueId}` : undefined"
        :aria-invalid="isInvalid || undefined"
        :aria-describedby="field?.describedBy.value"
        :class="[
          'relative flex h-11 w-full items-center gap-2 rounded-xl border bg-surface-muted pr-3.5 pl-10 text-left text-sm shadow-field outline-none transition-colors',
          'focus-visible:bg-surface focus-visible:ring-4',
          'disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
          isInvalid
            ? 'border-danger text-text focus-visible:ring-danger-ring'
            : 'border-border text-text hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring',
        ]"
      >
        <CalendarDays
          :class="[
            'pointer-events-none absolute top-1/2 left-3.5 size-4.5 -translate-y-1/2',
            isInvalid ? 'text-danger' : 'text-placeholder',
          ]"
          aria-hidden="true"
        />
        <span v-if="label" :id="labelId" class="sr-only">{{ label }}</span>
        <span :id="valueId" :class="['min-w-0 flex-1 truncate', !text && 'text-text-muted']">{{ text ?? placeholder }}</span>
      </DateRangePickerTrigger>

      <DateRangePickerContent
        :side-offset="8"
        :collision-padding="8"
        align="start"
        :class="[
          'z-50 rounded-xl border border-border bg-surface p-3 shadow-popover outline-none',
          'data-[state=closed]:animate-popover-out data-[state=open]:animate-popover-in motion-reduce:animate-none',
        ]"
      >
        <!-- One month at a time; reka-ui would name the calendar "Event Date" -->
        <DateRangePickerCalendar v-slot="{ weekDays, grid }" calendar-label="Calendário do período">
          <DateRangePickerHeader class="mb-2 flex items-center justify-between gap-2">
            <DateRangePickerPrev
              aria-label="Mês anterior"
              class="flex size-9 items-center justify-center rounded-lg text-text-muted transition-colors hover:bg-surface-subtle hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >
              <ChevronLeft class="size-4" aria-hidden="true" />
            </DateRangePickerPrev>
            <DateRangePickerHeading class="text-sm font-semibold text-text" />
            <DateRangePickerNext
              aria-label="Próximo mês"
              class="flex size-9 items-center justify-center rounded-lg text-text-muted transition-colors hover:bg-surface-subtle hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >
              <ChevronRight class="size-4" aria-hidden="true" />
            </DateRangePickerNext>
          </DateRangePickerHeader>

          <DateRangePickerGrid v-for="month in grid" :key="month.value.toString()" class="border-collapse">
            <DateRangePickerGridHead>
              <DateRangePickerGridRow class="flex">
                <DateRangePickerHeadCell
                  v-for="day in weekDays"
                  :key="day"
                  class="w-9 pb-1 text-center text-xs font-medium text-text-muted"
                >
                  {{ weekday(day) }}
                </DateRangePickerHeadCell>
              </DateRangePickerGridRow>
            </DateRangePickerGridHead>
            <DateRangePickerGridBody>
              <DateRangePickerGridRow v-for="(week, index) in month.rows" :key="index" class="flex">
                <DateRangePickerCell v-for="date in week" :key="date.toString()" :date="date" class="p-0">
                  <!-- Start and end like the primary button; the days between them in the soft red;
                     today with a ring -->
                  <DateRangePickerCellTrigger
                    :day="date"
                    :month="month.value"
                    :class="[
                      'flex size-9 items-center justify-center rounded-lg text-sm text-text outline-none transition-colors',
                      'hover:bg-surface-subtle focus-visible:ring-4 focus-visible:ring-focus-ring',
                      'data-today:ring-1 data-today:ring-border-strong',
                      'data-highlighted:bg-primary-soft data-selected:bg-primary-soft',
                      'data-selection-start:bg-primary data-selection-start:text-white data-selection-end:bg-primary data-selection-end:text-white',
                      'data-disabled:cursor-not-allowed data-disabled:text-text-muted data-disabled:opacity-50 data-disabled:hover:bg-transparent',
                      'data-outside-view:text-text-muted data-outside-view:opacity-40',
                    ]"
                  />
                </DateRangePickerCell>
              </DateRangePickerGridRow>
            </DateRangePickerGridBody>
          </DateRangePickerGrid>
        </DateRangePickerCalendar>
      </DateRangePickerContent>
    </DateRangePickerRoot>
  </div>
</template>
