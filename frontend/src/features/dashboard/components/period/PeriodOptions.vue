<script setup lang="ts">
import { ChevronRight } from '@lucide/vue'
import { computed, nextTick, onMounted, ref, useId, useTemplateRef } from 'vue'

import type { PeriodChoice, Periods } from '../../types'
import { currentMonth, dayRange, monthName, periodDates, periodTitle, shortDate } from '../../utils'
import { moveInList } from './arrow-keys'
import PeriodMonths from './PeriodMonths.vue'
import PeriodOption from './PeriodOption.vue'

const { periods, focusCustom = false, noteTarget = null } = defineProps<{
  periods: Periods
  /** Coming back from "Personalizado": the focus goes to it, and not to the option in use. */
  focusCustom?: boolean
  /** Where the note goes: the fixed footer of the phone's panel. Without it, the end of the list. */
  noteTarget?: HTMLElement | null
}>()
const emit = defineEmits<{ select: [choice: PeriodChoice]; custom: [] }>()

const id = useId()
const selected = computed(() => periods.selected)
const noCount = computed(() => selected.value.stage === 'no_count')
const isOpen = computed(() => selected.value.stage === 'open' || selected.value.stage === 'first_count')
const inUse = (period: PeriodChoice['period']): boolean => !isOpen.value && selected.value.period === period

// The grid opens in the year of the period in use
const years = computed(() => periods.years.map((each) => each.year))
const year = ref(selected.value.year ?? Number((selected.value.first_month ?? periods.months[0]?.month ?? currentMonth()).slice(0, 4)))

const hasCycles = computed(() => periods.last_cycle !== null)
const canCustomize = computed(() => periods.counts.filter((count) => count.complete).length >= 2)

const lastMonths = computed(() => {
  const range = periods.last_3_months
  return range && `${monthName(range.first_month)} a ${monthName(range.last_month).toLowerCase()}`
})

const BY_MONTH = ['month', 'last_3_months', 'year']
const note = computed(() => {
  if (noCount.value) return { title: null, text: 'Faça uma contagem completa para começar a acompanhar o CMV.' }
  const { cycles, stage, period } = selected.value
  const title = periodTitle(selected.value)
  if (isOpen.value || !BY_MONTH.includes(period)) {
    return {
      title: period === 'custom' && cycles > 0 ? `${title} ${cycles === 1 ? 'completo' : 'completos'}` : title,
      text: 'O CMV só pode ser calculado entre duas contagens completas. Por isso, o período segue as datas das contagens, e não o mês.',
    }
  }
  const rule = 'Cada ciclo entra no mês em que tem mais dias.'
  if (stage === 'empty') return { title, text: rule }
  return { title: `${title} ${cycles === 1 ? 'completo' : 'completos'}`, text: `Dados de ${periodDates(selected.value)}. ${rule}` }
})

const list = useTemplateRef<HTMLElement>('list')
onMounted(async () => {
  await nextTick() // the panel is in place, and its own first focus is over
  const target =
    (focusCustom && list.value?.querySelector<HTMLElement>('[data-custom]')) ||
    list.value?.querySelector<HTMLElement>('[aria-pressed="true"]') ||
    list.value?.querySelector<HTMLElement>('[data-option]')
  target?.focus({ preventScroll: true })
  // The popover only knows its height once it is placed, a frame later
  requestAnimationFrame(() => target?.scrollIntoView?.({ block: 'nearest' }))
})

const label = 'px-3 pt-1.5 pb-0.5 text-2xs font-semibold tracking-[0.55px] text-text-muted uppercase'
</script>

<template>
  <!-- In a low window only the options scroll: the note stays in sight, as in the panel of the phone. The height is the
       one left to the popover, without its padding and border -->
  <div :class="!noteTarget && 'flex max-h-[calc(var(--reka-popover-content-available-height)-1.375rem)] flex-col'">
    <div ref="list" data-part="options" :class="!noteTarget && '-m-1 min-h-0 overflow-y-auto p-1'" @keydown="moveInList">
      <PeriodOption v-if="noCount" title="Desde o início do uso" selected />
      <template v-else>
        <div v-if="hasCycles || canCustomize" role="group" :aria-labelledby="`${id}-cycles`">
          <p :id="`${id}-cycles`" data-part="period-label" :class="label">Por ciclo</p>
          <PeriodOption
            v-if="periods.last_cycle"
            title="Último ciclo"
            :note="dayRange(periods.last_cycle.start_day, periods.last_cycle.end_day)"
            :selected="inUse('last_cycle')"
            @click="emit('select', { period: 'last_cycle' })"
          />
          <PeriodOption
            v-if="periods.last_3_cycles && periods.last_3_cycles.cycles > 1"
            :title="`Últimos ${periods.last_3_cycles.cycles} ciclos`"
            :note="dayRange(periods.last_3_cycles.start_day, periods.last_3_cycles.end_day)"
            :selected="inUse('last_3_cycles')"
            @click="emit('select', { period: 'last_3_cycles' })"
          />
          <PeriodOption
            v-if="canCustomize"
            data-custom
            title="Personalizado"
            note="Escolha a primeira e a última contagem"
            :trailing-icon="ChevronRight"
            :selected="inUse('custom')"
            @click="emit('custom')"
          />
        </div>

        <div v-if="years.length" role="group" :aria-labelledby="`${id}-months`" class="mt-1 border-t border-divider pt-1">
          <PeriodMonths
            v-model:year="year"
            :label-id="`${id}-months`"
            :months="periods.months"
            :years="years"
            :selected="inUse('month') ? selected.first_month : null"
            @select="(month) => emit('select', { period: 'month', month })"
          />
          <PeriodOption
            v-if="lastMonths"
            title="Últimos 3 meses"
            :note="lastMonths"
            :selected="inUse('last_3_months')"
            @click="emit('select', { period: 'last_3_months' })"
          />
          <PeriodOption
            v-if="years.includes(year)"
            title="Ano"
            :note="`${year}, até a última contagem completa`"
            :selected="inUse('year') && selected.year === year"
            @click="emit('select', { period: 'year', year })"
          />
        </div>

        <div
          v-if="periods.open_since"
          role="group"
          :aria-labelledby="`${id}-open`"
          class="mt-1 border-t border-divider pt-1 first:mt-0 first:border-0 first:pt-0"
        >
          <p :id="`${id}-open`" data-part="period-label" :class="label">Ciclo em aberto</p>
          <PeriodOption
            title="Da última contagem até hoje"
            :note="`Desde ${shortDate(periods.open_since)}, sem CMV`"
            :selected="isOpen"
            @click="emit('select', { period: 'open' })"
          />
        </div>
      </template>
    </div>

    <Teleport :to="noteTarget" :disabled="!noteTarget">
      <div data-part="period-note" :class="['rounded-[10px] bg-surface-muted px-3 py-2.5', !noteTarget && 'mt-3 shrink-0']">
        <p v-if="note.title" class="text-caption font-semibold text-text">{{ note.title }}</p>
        <p class="text-xs text-text-muted">{{ note.text }}</p>
      </div>
    </Teleport>
  </div>
</template>
