<script setup lang="ts">
// "Aviso · Contagem parcial" (G02n; Stock-Count 32 §10.7): a partial count closes no cycle, so the notice has no
// value. It says which items the consumption below is of: the ones counted in this count.
import { Info } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

const { items } = defineProps<{
  /** The counted items of the report, the ones the consumption table lists. */
  items: number
}>()

const itemsText = computed(() => {
  if (items === 0) return ''
  return items === 1 ? ' Abaixo, o consumo do item contado.' : ` Abaixo, o consumo dos ${items} itens contados.`
})
</script>

<template>
  <BaseAlert data-part="partial-notice" title="Contagem parcial: não fecha ciclo" :icon="Info">
    O CMV só fecha com uma contagem completa.{{ itemsText }}
  </BaseAlert>
</template>
