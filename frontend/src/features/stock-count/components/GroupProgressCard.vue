<script setup lang="ts">
// A card of the count (E02n; Stock-Count 32 §10.8; Stock-Count 56 §8.2): an `article` with the area that opens the
// measurement (a button) and the actions outside it (a button inside a button is not valid HTML, D5). The labels
// read in the card are one line under the count.
import { ChevronRight, RotateCcw, Send, Tag, UserRound, UserRoundCog } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseProgress } from '@/shared/components'

import type { Card } from '../types'
import { cardMissing, cardResponsibleText, cardState, cardSubmittedText, firstName, type LabelTotals, labelsText } from '../utils'

const {
  card,
  labels = null,
  highlighted = false,
  mine = false,
  canSubmit = false,
  canAssign = false,
  canReopen = false,
  plain = false,
  now = new Date(),
} = defineProps<{
  card: Pick<Card, 'name' | 'total' | 'counted' | 'excluded'> & Partial<Pick<Card, 'responsible' | 'submitted_at' | 'submitted_by_name'>>
  /** The labels read in the card (E02b); null while the items load. */
  labels?: LabelTotals | null
  /** The next card to measure ("Continuar em ..."): red border (Figma 1880). */
  highlighted?: boolean
  /** The user is the responsible of the card: "Seu grupo". */
  mine?: boolean
  canSubmit?: boolean
  canAssign?: boolean
  canReopen?: boolean
  /** The single card of a count without cards: no responsible, no submission, no actions. */
  plain?: boolean
  now?: Date
}>()

const emit = defineEmits<{ open: []; submit: []; assign: []; reopen: [] }>()

const full = computed(() => ({ responsible: null, submitted_at: null, submitted_by_name: null, ...card }) as Card & { id?: string; position?: number })
const state = computed(() => cardState(full.value))
const chip = computed(() => {
  if (state.value === 'submitted') return { label: 'ENVIADO', tone: 'success' as const }
  if (state.value === 'counted') return { label: 'CONTADO', tone: 'success' as const }
  return { label: `FALTAM ${cardMissing(card)}`, tone: 'amber' as const }
})
const submittedText = computed(() => cardSubmittedText(full.value, now))
const submitLabel = computed(() =>
  !mine && card.responsible ? `Enviar no lugar de ${firstName(card.responsible.name)}` : 'Enviar grupo',
)
</script>

<template>
  <article
    data-part="group-card"
    :class="[
      'flex w-full flex-col gap-3 rounded-2xl border bg-surface p-5 text-left shadow-field focus-within:ring-4 focus-within:ring-focus-ring',
      highlighted ? 'border-primary' : 'border-border/90',
    ]"
  >
    <button
      type="button"
      data-part="card-open"
      :aria-label="`${card.name}: ${chip.label.toLowerCase()}`"
      class="flex w-full cursor-pointer flex-col gap-3 rounded-lg text-left hover:text-primary focus-visible:outline-none"
      @click="emit('open')"
    >
      <span class="flex items-start justify-between gap-3">
        <span class="font-semibold text-text">{{ card.name }}</span>
        <BaseBadge data-part="group-status" :tone="chip.tone" shape="pill" size="sm" uppercase dot class="shrink-0">{{ chip.label }}</BaseBadge>
      </span>
      <span data-part="group-count" class="flex flex-wrap items-baseline gap-x-2 text-sm text-text-muted">
        <span class="text-xl font-bold text-text">{{ card.counted }} de {{ card.total }}</span> insumos
      </span>
      <BaseProgress :value="card.counted + card.excluded" :max="card.total" size="sm" :tone="state === 'submitted' ? 'success' : 'brand'" :label="`Progresso de ${card.name}: ${card.counted} de ${card.total} insumos`" />
      <span class="flex items-center justify-between gap-3">
        <span v-if="labels" data-part="group-labels" class="inline-flex min-w-0 items-center gap-1.5 text-sm text-text-body">
          <Tag class="size-4 shrink-0 text-text-muted" aria-hidden="true" />{{ labelsText(labels) }}
        </span>
        <ChevronRight class="ml-auto size-5 shrink-0 text-text-muted" aria-hidden="true" />
      </span>
    </button>

    <template v-if="!plain">
      <div class="flex flex-wrap items-center gap-2">
        <p data-part="card-responsible" class="inline-flex min-w-0 items-center gap-1.5 text-sm text-text-body">
          <UserRound class="size-4 shrink-0 text-text-muted" aria-hidden="true" />{{ cardResponsibleText(full) }}
        </p>
        <BaseBadge v-if="mine" data-part="card-mine" tone="brand" shape="pill" size="sm">Seu grupo</BaseBadge>
      </div>
      <p v-if="submittedText" data-part="card-submitted" class="text-sm font-medium text-success-text">{{ submittedText }}</p>
      <div v-if="canSubmit || canAssign || canReopen" data-part="card-actions" class="flex flex-wrap items-center gap-2">
        <BaseButton v-if="canReopen" variant="secondary" size="sm" :leading-icon="RotateCcw" @click="emit('reopen')">Reabrir grupo</BaseButton>
        <BaseButton v-if="canSubmit" variant="secondary" size="sm" :leading-icon="Send" @click="emit('submit')">{{ submitLabel }}</BaseButton>
        <BaseButton v-if="canAssign" variant="ghost" size="sm" :leading-icon="UserRoundCog" @click="emit('assign')">Atribuir</BaseButton>
      </div>
    </template>
  </article>
</template>
