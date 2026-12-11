<script setup lang="ts">
import { Info } from '@lucide/vue'

// The two notes at the foot of the frame K01 (Sales 21): the sales only compare, the count writes off
const NOTES = [
  'Cancelar um lançamento pede só a justificativa: o estoque não muda. O relatório da contagem deixa de comparar com essas vendas.',
  'As vendas mostram o consumo esperado pelas fichas. Quem baixa o bruto é a contagem; o semi-preparado sai na leitura da etiqueta.',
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
