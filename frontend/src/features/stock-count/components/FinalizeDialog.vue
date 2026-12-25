<script setup lang="ts">
// "Finalizar a contagem {código}?" (E03; Stock-Count 19 §9.2; Stock-Count 56 §8.6): the finalization is the cut of
// the cycle (decision 204): each card is taken to the cut by the book. A new one after a recount keeps the cut.
import { Check, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import { cutText, type LabelTotals } from '../utils'

const { code, subtitle, items, labels = null, cutAt, now, pending = false } = defineProps<{
  code: string
  /** "Contagem da semana · 3 cartões · 148 insumos". */
  subtitle: string
  items: number
  labels?: LabelTotals | null
  /** The cut written by the first finalization; null before it. */
  cutAt: string | null
  now: Date
  pending?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [] }>()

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
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="pending" @click="emit('confirm')">Finalizar contagem</BaseButton>
    </template>
  </BaseDialog>
</template>
