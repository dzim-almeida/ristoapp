<script setup lang="ts">
import { CalendarDays, ClipboardCheck, Eye, EyeOff, FileText, Repeat } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAvatar } from '@/shared/components'

import { MODALITY_LABELS } from '../constants'
import type { Execution } from '../types'
import { relativeText, startedText, weekdayDay } from '../utils'

const { execution, now, compact = false } = defineProps<{
  execution: Execution
  now: Date
  /** The measurement: responsible, modality, the progress of the group (slot) and the count. */
  compact?: boolean
}>()

defineSlots<{ progress?(): unknown }>()

const blind = computed(() => execution.modality === 'blind')
const origin = computed(() => {
  if (execution.origin === 'correction') return { title: 'Contagem corretiva', detail: execution.corrects ? `Corrige ${execution.corrects.code}` : '' }
  if (execution.origin === 'ad_hoc') return { title: 'Contagem avulsa', detail: '' }
  return {
    title: execution.routine?.name ?? 'Rotina',
    detail: execution.scheduled_for ? `Prevista ${weekdayDay(execution.scheduled_for)}` : '',
  }
})
</script>

<template>
  <div data-part="execution-card" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <dl class="grid grid-cols-1 divide-y divide-divider sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
      <div class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Responsável</dt>
        <dd class="flex items-center gap-2">
          <BaseAvatar :name="execution.responsible.name" size="sm" />
          <span data-part="responsible" class="font-semibold text-text">{{ execution.responsible.name }}</span>
        </dd>
      </div>
      <div class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Modalidade</dt>
        <dd class="flex items-center gap-2">
          <component :is="blind ? EyeOff : Eye" class="size-5 shrink-0 text-text-muted" aria-hidden="true" />
          <span class="flex flex-col">
            <span data-part="modality" class="font-semibold text-text">{{ MODALITY_LABELS[execution.modality] }}</span>
            <span class="text-xs text-text-muted">{{ blind ? 'Sem saldo na tela' : 'Saldo esperado visível' }}</span>
          </span>
        </dd>
      </div>
      <div v-if="compact" class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Progresso do grupo</dt>
        <dd><slot name="progress" /></dd>
      </div>
      <div v-else class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Iniciada</dt>
        <dd class="flex items-center gap-2">
          <CalendarDays class="size-5 shrink-0 text-text-muted" aria-hidden="true" />
          <span v-if="execution.started_at" class="flex flex-col">
            <span data-part="started" class="font-semibold text-text">{{ startedText(execution.started_at, now) }}</span>
            <span class="text-xs text-text-muted">{{ relativeText(execution.started_at, now) }}</span>
          </span>
          <span v-else data-part="started" class="font-semibold text-text-muted">Ainda não iniciada</span>
        </dd>
      </div>
      <div class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ compact ? 'Contagem' : 'Origem' }}</dt>
        <dd class="flex items-center gap-2">
          <component :is="compact ? ClipboardCheck : Repeat" class="size-5 shrink-0 text-text-muted" aria-hidden="true" />
          <span class="flex flex-col">
            <span data-part="origin" class="font-semibold text-text">{{ origin.title }}</span>
            <span v-if="compact" class="text-xs text-text-muted">{{ execution.code }}</span>
            <span v-else-if="origin.detail" class="text-xs text-text-muted">{{ origin.detail }}</span>
          </span>
        </dd>
      </div>
    </dl>
    <p v-if="execution.instructions" data-part="instructions" class="flex items-start gap-2 border-t border-divider bg-surface-muted/40 px-5 py-3 text-sm text-text-body">
      <FileText class="mt-0.5 size-4 shrink-0 text-text-muted" aria-hidden="true" />
      <span><span class="mr-2 text-2xs font-semibold tracking-wide text-text-muted uppercase">Instruções</span>{{ execution.instructions }}</span>
    </p>
  </div>
</template>
