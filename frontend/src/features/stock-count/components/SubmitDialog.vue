<script setup lang="ts">
// "Enviar a contagem {código}?" (E03; Stock-Count 19 §9.2): the first submission is the cut of the
// week; a new one after a recount keeps the cut written (decision 119).
import { Check, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import type { ClosingDayChoices } from '../types'
import { cutText, type LabelTotals } from '../utils'
import ClosingDayChoice from './ClosingDayChoice.vue'

const {
  code,
  subtitle,
  items,
  labels = null,
  cutAt,
  now,
  choices = null,
  closingDay = null,
  periodStart = null,
  coversAllItems = true,
  pending = false,
  error = null,
} = defineProps<{
  code: string
  /** "Contagem da semana · 148 insumos". */
  subtitle: string
  items: number
  labels?: LabelTotals | null
  /** The cut written by the first submission; null before it. */
  cutAt: string | null
  now: Date
  /** The period of the count (Stock-Count 32): the two days on the first submission, else null. */
  choices?: ClosingDayChoices | null
  /** The day written by the first submission. */
  closingDay?: string | null
  periodStart?: string | null
  coversAllItems?: boolean
  pending?: boolean
  /** COUNT_CLOSING_DAY_INVALID: said in the dialog, which stays open. */
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [closingDay: string | null] }>()

// Nothing marked, each time it opens (decision 67)
const day = ref<string | null>(null)
watch(open, (isOpen) => {
  if (isOpen) day.value = null
})
const ready = computed(() => choices === null || day.value !== null)
const showPeriod = computed(() => choices !== null || closingDay !== null)

const cut = computed(() => cutText(cutAt, now))
const cards = computed(() => [
  { label: 'Insumos', value: items },
  ...(labels
    ? [
        { label: 'Etiquetas lidas', value: labels.labels },
        { label: 'Potes pesados', value: labels.pots },
      ]
    : []),
])
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Enviar a contagem ${code}?`" :description="subtitle" :icon="Check">
    <div class="flex flex-col gap-4">
      <dl data-part="submit-cards" class="grid grid-cols-3 gap-3 rounded-xl border border-border bg-surface-muted p-3">
        <div v-for="card in cards" :key="card.label" class="flex flex-col gap-1">
          <dt class="text-xs font-semibold tracking-wide text-text-muted uppercase">{{ card.label }}</dt>
          <dd class="text-lg font-bold text-text">{{ card.value }}</dd>
        </div>
      </dl>
      <ClosingDayChoice
        v-if="showPeriod"
        v-model="day"
        :choices="choices"
        :closing-day="closingDay"
        :period-start="periodStart"
        :covers-all-items="coversAllItems"
        mode="submit"
      />
      <BaseAlert tone="warning" :icon="TriangleAlert" title="O primeiro envio é o corte da semana">
        Produções, leituras, descartes e compras recebidas depois de agora são da semana seguinte. Reenviar depois de uma recontagem não muda o corte.
      </BaseAlert>
      <p data-part="cut" class="text-sm text-text-muted">Corte: <span class="font-semibold text-text">{{ cut }}</span></p>
      <BaseAlert v-if="error" data-part="submit-error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="pending" :disabled="!ready" @click="emit('confirm', choices ? day : null)">Enviar contagem</BaseButton>
    </template>
  </BaseDialog>
</template>
