<script setup lang="ts">
// "Validar e baixar o estoque?" (F05) and the pending that appeared at the validation (F06;
// Stock-Count 19 §9.7). The purchases box is required; the body is built by the review.
import { ArrowRight, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCheckbox, BaseDialog } from '@/shared/components'

import type { NewPending } from '../composables/useValidateExecution'
import type { Execution, ResultSummary } from '../types'
import { adjustmentTone, cutMoment, formatSigned, instantTime, localDay, NEW_PENDING_TEXTS, weekdayDay } from '../utils'
import ClosingDayChoice from './ClosingDayChoice.vue'

const {
  execution,
  summary,
  cutAt,
  pending = false,
  error = null,
  refusedNames = [],
  newPendings = null,
  purchasesError = null,
} = defineProps<{
  execution: Execution
  summary: ResultSummary
  cutAt: string | null
  pending?: boolean
  error?: string | null
  /** SURPLUS_WITHOUT_COST and COUNT_BALANCE_NEGATIVE: the items the API named. */
  refusedNames?: string[]
  /** VALIDATION_PENDINGS: the dialog turns into F06. */
  newPendings?: NewPending[] | null
  purchasesError?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [purchasesAttested: boolean, closingDay: string | null]; pendings: [] }>()

const attested = ref(false)
// The day declared by who submitted comes marked; it is not a suggestion (decisions 66 and 67)
const choices = computed(() => execution.closing_day_choices)
const declared = () => {
  const offered = choices.value ? [choices.value.previous, choices.value.same] : []
  return execution.closing_day !== null && offered.includes(execution.closing_day) ? execution.closing_day : null
}
const day = ref<string | null>(declared())
watch(open, (isOpen) => {
  if (!isOpen) return
  attested.value = false
  day.value = declared()
})
// A COUNT_CLOSING_DAY_INVALID reads the execution again: a day that is no longer offered goes away
watch(choices, (next) => {
  if (day.value !== null && (!next || (day.value !== next.previous && day.value !== next.same))) day.value = null
})
const ready = computed(() => attested.value && (choices.value === null || day.value !== null))

const colors = { danger: 'text-danger-text', success: 'text-success-text', neutral: 'text-text' }
const cards = computed(() => [
  { key: 'shortage', label: 'Sai', value: summary.shortage_value === undefined ? '—' : formatSigned(summary.shortage_value, 'money'), tone: adjustmentTone(summary.shortage_value) },
  { key: 'surplus', label: 'Sobras', value: summary.surplus_value === undefined ? '—' : formatSigned(summary.surplus_value, 'money'), tone: adjustmentTone(summary.surplus_value) },
  { key: 'items', label: 'Insumos', value: String(summary.items_counted), tone: 'neutral' as const },
  // F11: day and time apart, so the narrow card breaks the line instead of cutting the time
  { key: 'cut', label: 'Corte', value: cutAt ? weekdayDay(localDay(new Date(cutAt))) : '—', time: cutAt ? `· ${instantTime(cutAt)}` : null, tone: 'neutral' as const },
])
const newTexts = computed(() =>
  (newPendings ?? []).map((entry) => {
    const texts = NEW_PENDING_TEXTS[entry.kind]
    return texts ? { title: texts.title(entry.name), text: texts.text } : { title: entry.name, text: '' }
  }),
)
const title = computed(() => (newPendings ? 'Apareceu uma pendência' : 'Validar e baixar o estoque?'))
const description = computed(() =>
  newPendings
    ? 'Algo mudou desde que você abriu a conferência. Resolva antes de validar; as outras resoluções continuam guardadas.'
    : `${execution.code} · ${summary.items_counted} insumos conferidos`,
)
</script>

<template>
  <BaseDialog v-model:open="open" :title="title" :description="description" :dismissible="!pending">
    <div v-if="newPendings" data-part="new-pendings" class="flex flex-col gap-3">
      <ul class="flex flex-col gap-2">
        <li v-for="entry in newTexts" :key="entry.title" data-part="new-pending" class="flex items-start gap-3 rounded-xl border border-danger-border bg-danger-soft/40 p-3">
          <TriangleAlert class="mt-0.5 size-4 shrink-0 text-danger-text" aria-hidden="true" />
          <span class="flex flex-col">
            <span class="font-semibold text-text">{{ entry.title }}</span>
            <span v-if="entry.text" class="text-sm text-text-muted">{{ entry.text }}</span>
          </span>
        </li>
      </ul>
    </div>
    <div v-else class="flex flex-col gap-4">
      <dl data-part="validate-summary" class="grid grid-cols-2 gap-3 rounded-xl border border-border bg-surface-muted/40 p-4 sm:grid-cols-4">
        <div v-for="card in cards" :key="card.key" :data-part="`validate-${card.key}`">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ card.label }}</dt>
          <!-- prettier-ignore -->
          <dd :class="['text-lg font-bold', 'time' in card ? '' : 'whitespace-nowrap', colors[card.tone]]">{{ card.value }}<template v-if="'time' in card && card.time">{{ ' ' }}<span data-part="validate-cut-time" class="whitespace-nowrap">{{ card.time }}</span></template></dd>
        </div>
      </dl>
      <ClosingDayChoice
        v-if="choices"
        v-model="day"
        :choices="choices"
        :period-start="execution.period_start"
        :covers-all-items="execution.covers_all_items"
        mode="validate"
      />
      <div class="flex flex-col gap-1">
        <BaseCheckbox v-model="attested" data-part="purchases" :error="purchasesError ?? undefined">Todas as compras da janela estão lançadas</BaseCheckbox>
        <p data-part="window" class="text-xs text-text-muted">
          Janela: {{ cutAt ? `até ${cutMoment(cutAt)}` : 'até o corte' }}. Fica na trilha com seu nome e a hora.
        </p>
      </div>
      <BaseAlert tone="warning">
        Grava tudo ou nada: a baixa das faltas, as sobras e as etiquetas sem leitura. Depois de validada, a contagem não muda mais.
      </BaseAlert>
      <BaseAlert v-if="error" data-part="validate-error" tone="danger" live>
        {{ error }}
        <ul v-if="refusedNames.length > 0" data-part="refused-names" class="mt-1 list-disc pl-5">
          <li v-for="name in refusedNames" :key="name">{{ name }}</li>
        </ul>
        <template v-if="refusedNames.length === 0" #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" :disabled="!ready" @click="emit('confirm', attested, day)">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>
    </div>
    <template #footer>
      <template v-if="newPendings">
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
        <BaseButton :trailing-icon="ArrowRight" @click="emit('pendings')">Ver pendências</BaseButton>
      </template>
      <template v-else>
        <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
        <BaseButton :loading="pending" :disabled="!ready" @click="emit('confirm', attested, day)">Validar e baixar</BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
