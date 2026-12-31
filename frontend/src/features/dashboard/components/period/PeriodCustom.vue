<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'

import { BaseButton } from '@/shared/components'

import type { CountOption, PeriodChoice, Periods } from '../../types'
import { countsBetween, cyclesBetween, dayRange, fullDate, NO_RANGE, pickCount, plural, shortDate } from '../../utils'
import { moveInList } from './arrow-keys'

const { periods, footerTarget = null } = defineProps<{
  periods: Periods
  /** Where the summary and the buttons go: the fixed footer of the phone's panel. */
  footerTarget?: HTMLElement | null
}>()
const emit = defineEmits<{ apply: [choice: PeriodChoice]; back: [] }>()

const { period, first_count: first, last_count: last } = periods.selected
const range = ref(period === 'custom' ? { first: first?.id ?? null, last: last?.id ?? null } : NO_RANGE)

const between = computed(() => countsBetween(range.value, periods.counts))
const cycles = computed(() => cyclesBetween(range.value, periods.counts))
const dates = computed(() => dayRange(between.value.at(-1)!.day, between.value[0]!.day))

const fields = computed(() => {
  const text = (id: string | null) => {
    const count = periods.counts.find((each) => each.id === id)
    return count && `${count.code} · ${shortDate(count.day)}`
  }
  const picksLast = range.value.first !== null
  return [
    { label: 'Primeira contagem', value: text(range.value.first), next: !picksLast },
    { label: 'Última contagem', value: text(range.value.last), next: picksLast },
  ]
})

function endOf({ id }: CountOption): 'Primeira' | 'Última' | null {
  if (id === range.value.first) return 'Primeira'
  return id === range.value.last ? 'Última' : null
}
const isBetween = (count: CountOption): boolean => endOf(count) === null && between.value.includes(count)

function apply(): void {
  const { first, last } = range.value
  if (first && last) emit('apply', { period: 'custom', firstCountId: first, lastCountId: last })
}

const title = useTemplateRef<HTMLElement>('title')
onMounted(async () => {
  await nextTick()
  title.value?.focus()
})
</script>

<template>
  <div>
    <div class="flex items-center gap-1 pb-1.5">
      <button
        type="button"
        aria-label="Voltar para a lista"
        class="inline-flex size-9 shrink-0 items-center justify-center rounded-lg text-text-body transition-colors hover:bg-surface-subtle focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none motion-reduce:transition-none"
        @click="emit('back')"
      >
        <ArrowLeft class="size-4.5" aria-hidden="true" />
      </button>
      <h3 ref="title" tabindex="-1" class="font-heading text-base leading-[22px] font-bold text-text outline-none">Personalizado</h3>
    </div>

    <dl class="grid grid-cols-2 gap-2.5 px-2 pb-2.5">
      <div v-for="field in fields" :key="field.label" class="min-w-0">
        <dt class="mb-1 text-xs font-medium text-text-muted">{{ field.label }}</dt>
        <dd
          :class="[
            'flex h-11 items-center rounded-xl border px-3 text-sm font-medium',
            field.next ? 'border-focus-border' : 'border-border',
            field.value ? 'text-text' : 'text-text-muted',
          ]"
        >
          <span class="truncate">{{ field.value ?? 'Escolha na lista' }}</span>
        </dd>
      </div>
    </dl>

    <p class="px-3 pt-1.5 pb-1 text-2xs font-semibold tracking-[0.55px] text-text-muted uppercase">Contagens completas</p>
    <ul class="space-y-0.5 sm:max-h-80 sm:overflow-y-auto" @keydown="moveInList">
      <li v-for="count in periods.counts" :key="count.id">
        <button
          type="button"
          data-option
          :data-between="isBetween(count)"
          :disabled="!count.complete"
          :aria-pressed="endOf(count) !== null"
          :class="[
            'flex h-11 w-full items-center gap-2.5 rounded-[10px] px-3 text-left transition-colors motion-reduce:transition-none',
            'focus-visible:ring-2 focus-visible:ring-text focus-visible:outline-none focus-visible:ring-inset disabled:cursor-not-allowed',
            endOf(count) ? 'bg-primary text-white' : isBetween(count) ? 'bg-highlight text-text' : 'text-text enabled:hover:bg-surface-muted',
          ]"
          @click="range = pickCount(range, count.id, periods.counts)"
        >
          <span :class="['text-sm font-semibold tabular-nums', !count.complete && 'text-text-muted']">{{ count.code }}</span>
          <span :class="['min-w-0 flex-1 text-caption', endOf(count) ? '' : count.complete ? 'text-text-body' : 'text-text-muted']">{{
            fullDate(count.day)
          }}</span>
          <span v-if="endOf(count)" class="text-xs font-semibold">{{ endOf(count) }}</span>
          <span v-else-if="!count.complete" class="text-xs text-text-muted">Incompleta</span>
        </button>
      </li>
    </ul>

    <Teleport :to="footerTarget" :disabled="!footerTarget">
      <div>
        <div aria-live="polite" :class="['rounded-[10px] bg-surface-muted px-3 py-2.5', !footerTarget && 'mt-1.5']">
          <template v-if="cycles > 0">
            <p class="text-caption font-semibold text-text">{{ plural(cycles, 'ciclo', 'ciclos') }} · {{ dates }}</p>
            <p class="text-xs text-text-muted">O CMV vai da primeira contagem escolhida até a última.</p>
          </template>
          <p v-else class="text-xs text-text-muted">
            {{ range.last ? 'Nenhum ciclo completo entre as duas contagens.' : 'Escolha a primeira e a última contagem.' }}
          </p>
        </div>
        <div class="flex justify-end gap-2.5 px-0.5 pt-3 pb-0.5">
          <BaseButton variant="secondary" @click="emit('back')">Cancelar</BaseButton>
          <BaseButton :disabled="cycles === 0" @click="apply">Aplicar</BaseButton>
        </div>
      </div>
    </Teleport>
  </div>
</template>
