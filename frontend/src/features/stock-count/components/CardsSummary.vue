<script setup lang="ts">
// The "Cartões" block of the review and of the result (Stock-Count 58 §8.1): who measured and who sent each card of
// the count. A click filters the table by the card; the validation stays one, for the whole count (decision 195).
import { computed } from 'vue'

import type { Card } from '../types'
import { cardResponsibleText, cardSubmittedText } from '../utils'

const { cards, now, activeCardId = null } = defineProps<{
  cards: Card[]
  now: Date
  /** The card the table is filtered by (the `?grupo=` of the URL), or null. */
  activeCardId?: string | null
}>()

const emit = defineEmits<{ select: [cardId: string | null] }>()

const ordered = computed(() => [...cards].sort((a, b) => a.position - b.position))
const toggle = (card: Card) => emit('select', card.id === activeCardId ? null : card.id)
</script>

<template>
  <section data-part="cards-summary" aria-labelledby="cards-summary-title" class="flex flex-col gap-3 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <div>
      <h2 id="cards-summary-title" class="text-base font-semibold text-text">Cartões</h2>
      <p class="mt-0.5 text-sm text-text-muted">Cada cartão foi medido e enviado pelo seu responsável. A validação vale para a contagem inteira.</p>
    </div>
    <ul class="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
      <li v-for="card in ordered" :key="card.id">
        <button
          type="button"
          data-part="summary-card"
          :aria-pressed="card.id === activeCardId"
          :class="[
            'flex h-full w-full cursor-pointer flex-col gap-1 rounded-xl border p-4 text-left hover:border-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
            card.id === activeCardId ? 'border-primary bg-primary/5' : 'border-border/90 bg-surface',
          ]"
          @click="toggle(card)"
        >
          <span data-part="summary-name" class="font-semibold text-text">{{ card.name }}</span>
          <span class="text-sm text-text-body">{{ cardResponsibleText(card) }}</span>
          <span class="text-sm text-text-muted">{{ cardSubmittedText(card, now) ?? 'Não enviado' }}</span>
          <span class="text-sm text-text-muted"><span class="font-semibold text-text">{{ card.counted }} de {{ card.total }}</span> insumos</span>
        </button>
      </li>
    </ul>
  </section>
</template>
