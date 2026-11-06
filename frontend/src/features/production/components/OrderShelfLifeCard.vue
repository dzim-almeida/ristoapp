<script setup lang="ts">
import { Snowflake } from '@lucide/vue'
import { computed } from 'vue'

import type { OrderShelfLife } from '../types'

const { shelfLives } = defineProps<{ shelfLives: OrderShelfLife[] }>()

const period = (line: OrderShelfLife) => {
  const { value, unit } = line.shelf_life
  return `${value} ${unit === 'days' ? (value === 1 ? 'dia' : 'dias') : value === 1 ? 'hora' : 'horas'}`
}
const first = computed(() => shelfLives[0] ?? null)
const others = computed(() => shelfLives.slice(1).map((line) => `${line.name} · ${period(line)}`).join(', '))
</script>

<template>
  <!-- Preview "Ordem de Produção Pendente": the shelf life copied at the opening (decision 57) -->
  <section data-part="shelf-life-card" aria-labelledby="order-shelf-life-title" class="flex flex-col gap-1 rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <h2 id="order-shelf-life-title" class="text-2xs font-semibold tracking-wider text-text-muted uppercase">
      Validade da ficha <span class="font-normal tracking-normal normal-case">· copiada na abertura</span>
    </h2>
    <template v-if="first">
      <p class="flex items-center gap-1.5 text-sm font-semibold text-text">
        <Snowflake class="size-4 text-info" aria-hidden="true" />
        {{ first.name }} · {{ period(first) }}
      </p>
      <p v-if="others" class="text-xs text-text-muted">Também aceita: {{ others }}</p>
    </template>
    <p v-else class="text-sm text-text-muted">Ordem aberta antes dos lotes: a validade vem da ficha na conclusão.</p>
  </section>
</template>
