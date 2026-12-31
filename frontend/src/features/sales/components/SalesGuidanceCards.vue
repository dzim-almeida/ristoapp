<script setup lang="ts">
import { Info } from '@lucide/vue'

// The two notes at the foot of the history: true with the sales compared by the count or not (decision 259)
const NOTES = [
  'Cancelar um lançamento pede só a justificativa: o estoque não muda.',
  'O consumo esperado é o que as fichas pedem para o que foi vendido. Quem baixa o estoque é a contagem e a leitura das etiquetas.',
]
</script>

<template>
  <ul data-part="guidance" class="grid grid-cols-1 gap-4 md:grid-cols-2">
    <li
      v-for="note in NOTES"
      :key="note"
      class="flex items-start gap-3 rounded-2xl border border-border bg-surface-subtle p-5 text-sm leading-relaxed text-text-body"
    >
      <Info class="mt-0.5 size-4.5 shrink-0 text-text-muted" aria-hidden="true" />
      <p>{{ note }}</p>
    </li>
  </ul>
</template>
