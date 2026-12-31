<script setup lang="ts">
// "Finalizar a contagem {código}?" (E03; Stock-Count 19 §9.2; Stock-Count 56 §8.6): the finalization is the cut of
// the cycle (decision 204): each card is taken to the cut by the book. A new one after a recount keeps the cut.
// With the sales read, it also asks the last day of sales: finalizing confirms the day shown (sales decision 205).
import { Check, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import type { SalesDay } from '../schemas/execution-detail.schema'
import { cutText, initialSalesDay, type LabelTotals } from '../utils'
import SalesDayField from './SalesDayField.vue'

const { code, subtitle, items, labels = null, cutAt, now, pending = false, salesDay = null, salesDayError = null } = defineProps<{
  code: string
  /** "Contagem da semana · 3 cartões · 148 insumos". */
  subtitle: string
  items: number
  labels?: LabelTotals | null
  /** The cut written by the first finalization; null before it. */
  cutAt: string | null
  now: Date
  pending?: boolean
  /** Closings while the sales are read; null shows no field. */
  salesDay?: SalesDay | null
  /** The refusal of the day (SALES_DAY_INVALID). */
  salesDayError?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
/** Nothing when the screen has no field; null confirms no day. */
const emit = defineEmits<{ confirm: [lastSalesDay?: string | null] }>()

// The day is picked when the dialog opens: the count read again after a refusal does not change the choice,
// only a choice the new limits no longer accept
const day = ref<string | null>(null)
const reset = () => (day.value = salesDay ? initialSalesDay(salesDay) : null)
watch(open, (isOpen) => isOpen && reset(), { immediate: true })
watch(
  () => salesDay && `${salesDay.earliest} ${salesDay.latest}`,
  () => {
    if (day.value !== null && salesDay && (day.value < salesDay.earliest || day.value > salesDay.latest)) reset()
  },
)
// A new finalization without a day keeps the one already confirmed (Stock-Count 59): no "later" then
const laterLabel = computed(() => (salesDay?.confirmed === null ? 'Confirmar depois' : null))

const confirm = () => emit('confirm', ...((salesDay ? [day.value] : []) as [string | null] | []))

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
  <BaseDialog v-model:open="open" :title="`Finalizar a contagem ${code}?`" :description="subtitle" :icon="Check">
    <div class="flex flex-col gap-4">
      <dl data-part="submit-cards" class="grid grid-cols-3 gap-3 rounded-xl border border-border bg-surface-muted p-3">
        <div v-for="card in cards" :key="card.label" class="flex flex-col gap-1">
          <dt class="text-xs font-semibold tracking-wide text-text-muted uppercase">{{ card.label }}</dt>
          <dd class="text-lg font-bold text-text">{{ card.value }}</dd>
        </div>
      </dl>
      <BaseAlert tone="warning" :icon="TriangleAlert" title="A finalização é o corte do ciclo">
        Cada cartão é levado ao corte pelo livro: as compras, produções e outros lançamentos com data entre o envio do cartão e agora entram na conta. Um movimento
        que ninguém lançou aparece na próxima contagem, como falta ou sobra. Finalizar de novo, depois de uma recontagem, não muda o corte.
      </BaseAlert>
      <p data-part="cut" class="text-sm text-text-muted">Corte: <span class="font-semibold text-text">{{ cut }}</span></p>
      <template v-if="salesDay">
        <SalesDayField v-model="day" :sales-day="salesDay" :later-label="laterLabel" :error="salesDayError" :disabled="pending" />
        <p v-if="day === null && laterLabel" data-part="later-note" class="text-sm text-amber">
          Sem esse dia, o CMV % deste ciclo não aparece. Você pode confirmar no resultado da contagem.
        </p>
      </template>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="pending" @click="confirm">Finalizar contagem</BaseButton>
    </template>
  </BaseDialog>
</template>
