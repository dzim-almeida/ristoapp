<script setup lang="ts">
// The cards of the review (F01b; Stock-Count 19 §9.5): responsible, cut, composition and origin.
import { CalendarClock, Check, CircleDashed, Repeat } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAvatar } from '@/shared/components'

import type { Execution, Pendings } from '../types'
import { countPeriodText, cutMoment, weekdayDay } from '../utils'

const { execution, pendings = null, labels = null } = defineProps<{
  execution: Execution
  /** The review reads the composition here; a validated count has it in the execution. */
  pendings?: Pendings | null
  /** The labels read in the count; null while the items load. */
  labels?: number | null
}>()

const cutAt = computed(() => pendings?.cut_at ?? execution.cut_at)
const completeness = computed(() => pendings?.completeness ?? execution.completeness)
const missingItems = computed(() => pendings?.missing_items ?? execution.missing_items ?? 0)
const complete = computed(() => completeness.value === 'complete')
const composition = computed(() => {
  if (!completeness.value) return null
  const items = `${execution.progress.counted} ${execution.progress.counted === 1 ? 'insumo' : 'insumos'}`
  const parts = [items, labels === null ? null : `${labels} ${labels === 1 ? 'etiqueta' : 'etiquetas'}`]
  if (completeness.value === 'partial') parts.push(`${missingItems.value} ${missingItems.value === 1 ? 'insumo fora' : 'insumos fora'}`)
  return parts.filter(Boolean).join(' · ')
})
// F10: only the validation writes the composition; before it, the stockist (no pendings) is told so
const completenessText = computed(() => {
  if (completeness.value) return complete.value ? 'Completa' : 'Parcial'
  return execution.status === 'awaiting_validation' ? 'Definida na validação' : '—'
})
const origin = computed(() => {
  if (execution.origin === 'correction') return { title: 'Contagem corretiva', detail: execution.corrects ? `Corrige ${execution.corrects.code}` : '' }
  if (execution.origin === 'ad_hoc') return { title: 'Contagem avulsa', detail: '' }
  return { title: execution.routine?.name ?? 'Rotina', detail: execution.scheduled_for ? `Prevista ${weekdayDay(execution.scheduled_for)}` : '' }
})
const LABEL = 'text-2xs font-semibold tracking-wide text-text-muted uppercase'
</script>

<template>
  <dl data-part="review-cards" class="grid grid-cols-1 divide-y divide-divider overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
    <div class="flex flex-col gap-1.5 p-5">
      <dt :class="LABEL">Responsável</dt>
      <dd class="flex items-center gap-2">
        <BaseAvatar :name="execution.responsible.name" size="sm" />
        <span data-part="responsible" class="font-semibold text-text">{{ execution.responsible.name }}</span>
      </dd>
    </div>
    <div class="flex flex-col gap-1.5 p-5">
      <dt :class="LABEL">Corte</dt>
      <dd class="flex items-center gap-2">
        <CalendarClock class="size-5 shrink-0 text-text-muted" aria-hidden="true" />
        <span class="flex flex-col">
          <span data-part="cut" class="font-semibold text-text">{{ cutAt ? cutMoment(cutAt) : '—' }}</span>
          <span class="text-xs text-text-muted">primeiro envio</span>
          <span v-if="execution.closing_day" data-part="period" class="text-xs text-text-body">{{ countPeriodText(execution.period_start, execution.closing_day) }}</span>
        </span>
      </dd>
    </div>
    <div class="flex flex-col gap-1.5 p-5">
      <dt :class="LABEL">Composição</dt>
      <dd class="flex items-center gap-2">
        <component :is="complete ? Check : CircleDashed" class="size-5 shrink-0 text-text-muted" aria-hidden="true" />
        <span class="flex flex-col">
          <span data-part="completeness" class="font-semibold text-text">{{ completenessText }}</span>
          <span v-if="composition" data-part="composition" class="text-xs text-text-muted">{{ composition }}</span>
        </span>
      </dd>
    </div>
    <div class="flex flex-col gap-1.5 p-5">
      <dt :class="LABEL">Origem</dt>
      <dd class="flex items-center gap-2">
        <Repeat class="size-5 shrink-0 text-text-muted" aria-hidden="true" />
        <span class="flex flex-col">
          <span data-part="origin" class="font-semibold text-text">{{ origin.title }}</span>
          <span v-if="origin.detail" class="text-xs text-text-muted">{{ origin.detail }}</span>
        </span>
      </dd>
    </div>
  </dl>
</template>
