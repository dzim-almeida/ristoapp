<script setup lang="ts">
import { CalendarDays, ChevronDown, ClipboardCheck, Eye, EyeOff, FileText, Repeat } from '@lucide/vue'
import { computed, ref, useId } from 'vue'

import { BaseAvatar, BaseButton } from '@/shared/components'

import { MODALITY_LABELS } from '../constants'
import type { Execution } from '../types'
import { relativeText, startedText, weekdayDay } from '../utils'

const { execution, now, compact = false, sent = false, collapsible = false, summary = '' } = defineProps<{
  execution: Execution
  now: Date
  /** The measurement: responsible, modality, the progress of the group (slot) and the count. */
  compact?: boolean
  /** The review and the result: when it was sent instead of when it started (frame 21). */
  sent?: boolean
  /** Folded to the responsible and the progress, opened by "Mostrar detalhes" (the measurement on tablets and phones, frame 20). */
  collapsible?: boolean
  /** One line shown instead of the cards while folded: "CONTAGEM  Marcos Silva · Contagem cega · ..." (Figma 1881). */
  summary?: string
}>()

const expanded = ref(false)
const open = computed(() => !collapsible || expanded.value)
/** Folded with a summary: the one-line strip replaces the cards. */
const strip = computed(() => collapsible && !expanded.value && summary !== '')
const detailsId = useId()

defineSlots<{ progress?(): unknown }>()

const SCOPE_TEXTS: Record<Execution['scope'], string> = {
  all: 'Completa',
  categories: 'Por categorias',
  items: 'Insumos escolhidos',
  groups: 'Grupos escolhidos',
  item_groups: 'Grupos de insumo',
  routine: '',
}

const blind = computed(() => execution.modality === 'blind')
/** The last stage the card names: validated (by whom), sent, or started (frames 21 and 23). */
const validated = computed(() => sent && execution.validated_at !== null)
const moment = computed(() => (validated.value ? execution.validated_at : sent ? execution.submitted_at : execution.started_at))
const origin = computed(() => {
  if (execution.origin === 'correction') return { title: 'Contagem corretiva', detail: execution.corrects ? `Corrige ${execution.corrects.code}` : '' }
  if (execution.origin === 'ad_hoc') return { title: 'Contagem avulsa', detail: SCOPE_TEXTS[execution.scope] }
  return {
    title: execution.routine?.name ?? 'Rotina',
    detail: execution.scheduled_for ? `Prevista ${weekdayDay(execution.scheduled_for)}` : '',
  }
})
</script>

<template>
  <div data-part="execution-card" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <div v-if="strip" data-part="execution-strip" class="flex items-center gap-3 px-4 py-2.5 text-sm text-text-body">
      <FileText class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
      <p :id="detailsId" class="min-w-0 flex-1 truncate">
        <span class="mr-2 text-2xs font-semibold tracking-wide text-text-muted uppercase">Contagem</span>{{ summary }}
      </p>
      <BaseButton variant="ghost" size="sm" data-part="toggle-details" :aria-expanded="false" :aria-controls="detailsId" @click="expanded = true">
        Mostrar detalhes
        <ChevronDown class="size-4" aria-hidden="true" />
      </BaseButton>
    </div>
    <dl v-else :id="detailsId" class="grid grid-cols-1 divide-y divide-divider sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
      <div class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Responsável da contagem</dt>
        <dd class="flex items-center gap-2">
          <BaseAvatar :name="execution.responsible.name" size="sm" />
          <span data-part="responsible" class="font-semibold text-text">{{ execution.responsible.name }}</span>
        </dd>
      </div>
      <div v-if="open" class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Modalidade</dt>
        <dd class="flex items-center gap-2">
          <component :is="blind ? EyeOff : Eye" class="size-9 shrink-0 rounded-lg border border-border bg-surface-muted p-2 text-text-muted" aria-hidden="true" />
          <span class="flex flex-col">
            <span data-part="modality" class="font-semibold text-text">{{ MODALITY_LABELS[execution.modality] }}</span>
            <span class="text-xs text-text-muted">{{ blind ? (sent ? 'Resultado só depois do envio' : 'Sem saldo na tela') : 'Saldo esperado visível' }}</span>
          </span>
        </dd>
      </div>
      <div v-if="compact" class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Progresso do grupo</dt>
        <dd><slot name="progress" /></dd>
      </div>
      <div v-else class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ validated ? 'Validada' : sent ? 'Enviada' : 'Iniciada' }}</dt>
        <dd class="flex items-center gap-2">
          <CalendarDays class="size-9 shrink-0 rounded-lg border border-border bg-surface-muted p-2 text-text-muted" aria-hidden="true" />
          <span v-if="moment" class="flex flex-col">
            <span data-part="started" class="font-semibold text-text">{{ startedText(moment, now) }}</span>
            <span class="text-xs text-text-muted">{{ validated ? `por ${execution.validated_by_name}` : relativeText(moment, now) }}</span>
          </span>
          <span v-else data-part="started" class="font-semibold text-text-muted">{{ sent ? '—' : 'Ainda não iniciada' }}</span>
        </dd>
      </div>
      <div v-if="open" class="flex flex-col gap-1.5 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ compact ? 'Contagem' : 'Origem' }}</dt>
        <dd class="flex items-center gap-2">
          <component :is="compact ? ClipboardCheck : Repeat" class="size-9 shrink-0 rounded-lg border border-border bg-surface-muted p-2 text-text-muted" aria-hidden="true" />
          <span class="flex flex-col">
            <span data-part="origin" class="font-semibold text-text">{{ origin.title }}</span>
            <span v-if="compact" class="text-xs text-text-muted">{{ execution.code }}</span>
            <span v-else-if="origin.detail" class="text-xs text-text-muted">{{ origin.detail }}</span>
          </span>
        </dd>
      </div>
    </dl>
    <p v-if="execution.instructions && open && !strip" data-part="instructions" class="flex items-start gap-2 border-t border-divider bg-surface-muted/40 px-5 py-3 text-sm text-text-body">
      <FileText class="mt-0.5 size-4 shrink-0 text-text-muted" aria-hidden="true" />
      <span><span class="mr-2 text-2xs font-semibold tracking-wide text-text-muted uppercase">Instruções</span>{{ execution.instructions }}</span>
    </p>
    <div v-if="collapsible && !strip" class="border-t border-divider px-3 py-1.5">
      <BaseButton
        variant="ghost"
        size="sm"
        data-part="toggle-details"
        :aria-expanded="expanded"
        :aria-controls="detailsId"
        @click="expanded = !expanded"
      >
        <ChevronDown :class="['size-4 transition-transform motion-reduce:transition-none', expanded && 'rotate-180']" aria-hidden="true" />
        {{ expanded ? 'Ocultar detalhes' : 'Mostrar detalhes' }}
      </BaseButton>
    </div>
  </div>
</template>
