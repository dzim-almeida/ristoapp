<script setup lang="ts">
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import { computed } from 'vue'

import type { Periods } from '../../types'
import { currentMonth, MONTHS, plural } from '../../utils'

/** The year on the screen: the "Ano" option follows it. */
const year = defineModel<number>('year', { required: true })

const { months, years, selected } = defineProps<{
  /** Months with some cycle, newest first. */
  months: Periods['months']
  /** Years with some cycle: the arrows stop at both ends. */
  years: number[]
  selected: string | null
  labelId?: string
}>()
const emit = defineEmits<{ select: [month: string] }>()

const COLUMNS = 3
const KEYS: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -COLUMNS, ArrowDown: COLUMNS }

const canGoBack = computed(() => year.value > Math.min(...years))
const canGoOn = computed(() => year.value < Math.max(...years))

const cells = computed(() => {
  const first = months.at(-1)?.month ?? ''
  const today = currentMonth()
  return MONTHS.map((name, index) => {
    const month = `${year.value}-${String(index + 1).padStart(2, '0')}`
    const cycles = months.find((each) => each.month === month)?.cycles ?? 0
    // A past month without cycles can be chosen: the page explains why there is no data (D3)
    return { month, name, cycles, disabled: month > today || month < first }
  })
})

function move(event: KeyboardEvent): void {
  const step = KEYS[event.key]
  const from = (event.target as HTMLElement).closest<HTMLElement>('[data-month]')
  if (!step || !from) return
  const buttons = [...(event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('[data-month]')]
  let index = buttons.indexOf(from as HTMLButtonElement) + step
  while (buttons[index]?.disabled) index += step
  if (!buttons[index]) return // out of the grid: the list goes on
  event.preventDefault()
  buttons[index]!.focus()
}

const arrow =
  'inline-flex size-8 items-center justify-center rounded-lg border border-border text-text-body transition-colors hover:bg-surface-muted focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none aria-disabled:cursor-not-allowed aria-disabled:text-placeholder motion-reduce:transition-none'
</script>

<template>
  <div>
    <div class="flex items-center justify-between py-1 pr-2 pl-3">
      <p :id="labelId" data-part="period-label" class="text-2xs font-semibold tracking-[0.55px] text-text-muted uppercase">Por mês</p>
      <div class="flex items-center gap-2.5">
        <button type="button" :class="arrow" aria-label="Ano anterior" :aria-disabled="!canGoBack" @click="canGoBack && year--">
          <ChevronLeft class="size-4" aria-hidden="true" />
        </button>
        <span aria-live="polite" class="text-sm font-semibold text-text tabular-nums">{{ year }}</span>
        <button type="button" :class="arrow" aria-label="Próximo ano" :aria-disabled="!canGoOn" @click="canGoOn && year++">
          <ChevronRight class="size-4" aria-hidden="true" />
        </button>
      </div>
    </div>
    <div class="grid grid-cols-3 gap-1.5 px-1 py-1" @keydown="move">
      <button
        v-for="{ month, name, cycles, disabled } in cells"
        :key="month"
        type="button"
        data-option
        :data-month="month"
        :disabled="disabled"
        :aria-pressed="month === selected"
        :class="[
          'min-w-0 rounded-[10px] border px-2.5 py-1.5 text-left transition-colors motion-reduce:transition-none',
          'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed',
          month === selected
            ? 'border-highlight-border bg-highlight text-brand'
            : cycles > 0
              ? 'border-border bg-surface text-text hover:bg-surface-muted'
              : 'border-border bg-surface-muted text-text-muted enabled:hover:bg-surface-subtle',
          disabled && 'opacity-60',
        ]"
        @click="emit('select', month)"
      >
        <span class="block truncate text-caption leading-[18px] font-medium">{{ name }}</span>
        <span class="block truncate text-2xs leading-[14px] text-text-muted">{{ cycles ? plural(cycles, 'ciclo', 'ciclos') : 'sem ciclo' }}</span>
      </button>
    </div>
  </div>
</template>
